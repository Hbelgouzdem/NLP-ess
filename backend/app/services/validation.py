"""Contrôles métier explicables et candidats doublons."""

from decimal import Decimal

from sqlalchemy import select

from app.ai.rules import normalized
from app.core.config import settings
from app.db.models import Chunk, Document

REQUIRED = {
    "invoice": ("supplier", "invoice_number", "total", "currency", "date"),
    "receipt": ("merchant", "total", "date"),
    "contract": ("parties",),
    "cv": ("name",),
    "form": ("requester", "reference"),
    "administrative": (),
    "unknown": (),
}


def _flag(code, field, detail):
    return {"code": code, "field": field, "detail": detail}


def business(kind, fields, evidence):
    """Vérifie la complétude, le support des valeurs et les cohérences numériques."""
    flags = [_flag("missing", key, "Champ attendu absent") for key in REQUIRED[kind] if not fields.get(key)]
    flags.extend(
        _flag("evidence_" + info["support"], key, "Valeur à contrôler sur l'original")
        for key, info in evidence.items()
        if info["support"] != "supported"
    )
    tolerance = Decimal(".02")
    subtotal, tax, total = [
        Decimal(fields[key]) if fields.get(key) is not None else None for key in ("subtotal", "tax", "total")
    ]
    if all(value is not None for value in (subtotal, tax, total)) and abs(subtotal + tax - total) > tolerance:
        flags.append(
            _flag("amount_mismatch", "total", f"Sous-total + taxe ({subtotal + tax}) diffère du total ({total})")
        )
    amounts = []
    for index, item in enumerate(fields.get("items") or [], 1):
        quantity, unit, amount = [
            Decimal(item[key]) if item.get(key) is not None else None for key in ("quantity", "unit_price", "amount")
        ]
        if amount is not None:
            amounts.append(amount)
        if all(value is not None for value in (quantity, unit, amount)) and abs(quantity * unit - amount) > tolerance:
            flags.append(
                _flag("line_mismatch", "items", f"Ligne {index} : quantité × prix unitaire diffère du montant")
            )
    if (
        subtotal is not None
        and amounts
        and len(amounts) == len(fields["items"])
        and abs(sum(amounts) - subtotal) > tolerance
    ):
        flags.append(_flag("line_sum_mismatch", "subtotal", "La somme des lignes diffère du sous-total"))
    for first, last in (("date", "due_date"), ("start_date", "end_date")):
        if fields.get(first) and fields.get(last) and fields[first] > fields[last]:
            flags.append(_flag("date_order", last, "La date de fin précède la date de début"))
    return flags


def duplicates(db, doc, indexed=()):
    """Compare uniquement les documents du même propriétaire."""
    peers = select(Document).where(Document.owner_id == doc.owner_id, Document.id != doc.id)
    flags = []
    if db.scalar(peers.where(Document.sha256 == doc.sha256).limit(1)):
        flags.append(_flag("duplicate_hash", None, "Un autre document du propriétaire a la même empreinte SHA-256"))
    number, supplier = doc.fields.get("invoice_number"), doc.fields.get("supplier")
    if number and supplier:
        for other in db.scalars(peers.where(Document.kind == "invoice")):
            if normalized(other.fields.get("invoice_number")) == normalized(number) and normalized(
                other.fields.get("supplier")
            ) == normalized(supplier):
                flags.append(_flag("duplicate_invoice", "invoice_number", "Même fournisseur et numéro de facture"))
                break
    signatures = [(chunk.vector, chunk.model) for chunk in indexed if chunk.vector][:8]
    if signatures:
        model = signatures[0][1]
        candidates = db.scalars(
            select(Chunk)
            .where(Chunk.document_id.in_(peers.with_only_columns(Document.id)), Chunk.model == model)
            .limit(4000)
        )
        scores = [
            sum(a * b for a, b in zip(vector, item.vector))
            for item in candidates
            if item.vector
            for vector, _ in signatures
            if len(vector) == len(item.vector)
        ]
        if scores and max(scores) >= settings().similarity_threshold:
            flags.append(
                _flag(
                    "duplicate_semantic",
                    None,
                    f"Fragment similaire (cosinus {max(scores):.2f}), à vérifier sur les originaux",
                )
            )
    return flags
