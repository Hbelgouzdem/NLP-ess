"""Mutations de revue, historique des corrections et export."""

import csv
import io
import json
from html import escape

import pymupdf
from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
from pydantic import ValidationError
from sqlalchemy import select

from app.ai.rules import evidence
from app.core.security import DB, Actor, document, require
from app.db.models import Audit, Document
from app.schemas.contracts import SCHEMAS, Review
from app.services.audit import record, serialize
from app.services.pipeline import refresh_fields
from app.services.validation import business, duplicates

router = APIRouter(prefix="/api/documents", tags=["review"])


def safe_cell(value):
    """Neutralise les cellules interprétables comme des formules de tableur."""
    text = (
        json.dumps(value, ensure_ascii=False)
        if isinstance(value, (list, dict))
        else ""
        if value is None
        else str(value)
    )
    return "'" + text if text.lstrip().startswith(("=", "+", "-", "@")) else text


def export_content(doc: Document, format: str):
    """Sérialise les champs corrigés, preuves, pages et statut."""
    if format == "json":
        return json.dumps(serialize(doc), ensure_ascii=False, default=str, indent=2).encode()
    if format == "pdf":
        fields = []
        for key, value in doc.fields.items():
            if value is not None:
                text = (
                    json.dumps(value, ensure_ascii=False, default=str)
                    if isinstance(value, (list, dict))
                    else str(value)
                )
                fields.append(f"<p><b>{escape(key)}</b><br>{escape(text)}</p>")
        body = "".join(fields) or "<p>Aucun champ extrait.</p>"
        story = pymupdf.Story(
            f"<h1>Résultat documentaire</h1><p>{escape(doc.name)}</p><p>Type · {escape(doc.kind)}</p>{body}",
            user_css="body {font-size: 11pt; overflow-wrap: anywhere} h1 {color: #11665d; font-size: 19pt}",
        )
        buffer = io.BytesIO()
        writer = pymupdf.DocumentWriter(buffer)
        page = pymupdf.paper_rect("a4")
        content = page + (44, 44, -44, -44)
        story.write(writer, lambda _number, _filled: (page, content, None))
        writer.close()
        return buffer.getvalue()
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["field", "value", "support", "pages"])
    for key, value in doc.fields.items():
        proof = doc.evidence.get(key, {})
        writer.writerow(
            [
                key,
                safe_cell(value),
                proof.get("support", ""),
                ",".join(str(page) for page in sorted({ref["page"] for ref in proof.get("references", [])})),
            ]
        )
    return buffer.getvalue().encode("utf-8-sig")


@router.get("/{doc_id}/export/{format}")
def export_document(doc_id: str, format: str, db: DB, actor: Actor):
    """Exporte un document auquel le compte a accès."""
    doc = document(db, actor, doc_id)
    media = {"csv": "text/csv", "json": "application/json", "pdf": "application/pdf"}
    if format not in media:
        raise HTTPException(404, "Format d'export inconnu")
    record(db, actor.id, "document.exported", doc.id, format=format)
    db.commit()
    return Response(
        export_content(doc, format),
        media_type=media[format],
        headers={
            "Content-Disposition": f'attachment; filename="{doc.id}.{format}"',
            "Cache-Control": "private, no-store",
        },
    )


@router.get("/{doc_id}/history")
def history(doc_id: str, db: DB, actor: Actor):
    """Expose l'historique du document à ses lecteurs autorisés."""
    doc = document(db, actor, doc_id)
    return [
        serialize(row)
        for row in db.scalars(
            select(Audit).where(Audit.document_id == doc.id).order_by(Audit.created_at.desc()).limit(100)
        )
    ]


@router.post("/{doc_id}/review")
def review(doc_id: str, body: Review, db: DB, actor: Actor):
    """Applique une correction ou décision et reprend le workflow associé."""
    doc = document(db, actor, doc_id)
    if body.action in {"approve", "reject", "request_correction"}:
        require(actor, "admin", "reviewer")
    else:
        require(actor, "admin", "reviewer", "operator")
        if actor.role == "operator" and doc.owner_id != actor.id:
            raise HTTPException(403, "Correction réservée au propriétaire ou au réviseur")
    doc = db.scalar(
        select(Document).where(Document.id == doc.id).with_for_update().execution_options(populate_existing=True)
    )
    if doc.status not in {"review", "correction", "approved", "rejected"} or (
        body.attempt is not None and body.attempt != doc.attempt
    ):
        raise HTTPException(409, "Le document a changé ou attend encore son traitement")
    if doc.status == "approved" and body.action == "approve":
        if body.fields is not None and body.fields != doc.fields:
            raise HTTPException(409, "Réouvrez la revue avant de modifier un document approuvé")
        from app.workflows.engine import resume

        resume(db, doc)
        return serialize(doc)
    changed = []
    if body.action in {"refresh", "reclassify"} or body.fields is not None:
        previous, previous_kind = doc.fields.copy(), doc.kind
        if body.action in {"refresh", "reclassify"}:
            if body.action == "reclassify" and not body.kind:
                raise HTTPException(422, "Type documentaire requis")
            refresh_fields(doc, body.kind if body.action == "reclassify" else doc.kind, doc.mode == "full")
        else:
            try:
                doc.fields = SCHEMAS[doc.kind].model_validate(body.fields).model_dump(mode="json")
            except ValidationError as exc:
                raise HTTPException(
                    422,
                    [
                        {"field": ".".join(map(str, error["loc"])), "msg": error["msg"]}
                        for error in exc.errors(include_input=False)
                    ],
                ) from exc
            doc.evidence = evidence(doc.fields, doc.pages)
            doc.flags = []
        doc.flags = doc.flags + business(doc.kind, doc.fields, doc.evidence) + duplicates(db, doc)
        changed = [key for key in previous.keys() | doc.fields.keys() if previous.get(key) != doc.fields.get(key)]
        if changed or previous_kind != doc.kind:
            record(
                db,
                actor.id,
                "review.fields_changed",
                doc.id,
                before=previous,
                after=doc.fields,
                fields=sorted(changed),
                old_kind=previous_kind,
                kind=doc.kind,
            )
    old_status = doc.status
    doc.status = {"approve": "approved", "reject": "rejected", "request_correction": "correction"}.get(
        body.action, "review"
    )
    doc.review_note = body.note
    record(
        db,
        actor.id,
        f"review.{body.action}",
        doc.id,
        previous_status=old_status,
        status=doc.status,
        changed=len(changed),
    )
    db.commit()
    from app.workflows.engine import resume

    if doc.status in {"approved", "rejected"}:
        resume(db, doc)
    return serialize(doc)
