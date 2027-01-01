"""Coordonne les étapes de traitement et persiste les résultats et durées."""

import hashlib
import json
from time import perf_counter

from sqlalchemy.exc import IntegrityError

from app.ai import ocr, ollama, providers, rules
from app.core.config import settings
from app.db.models import Cache
from app.services.audit import record
from app.services.index import check_lease, rebuild
from app.services.validation import business, duplicates


def _key(doc):
    cfg = settings()
    tesseract = ocr.tesseract_info(cfg.tesseract_cmd)
    config = (
        doc.sha256,
        ocr.pymupdf.VersionBind,
        ocr.cv2.__version__,
        cfg.ocr_provider,
        cfg.ocr_profile,
        cfg.ocr_languages,
        tesseract,
        "ocr-v2",
    )
    return hashlib.sha256(json.dumps(config, sort_keys=True).encode()).hexdigest()


def refresh_fields(doc, kind, full):
    """Remplace l'extraction avec les règles ou le LLM validé."""
    fields, warnings = rules.extract(kind, "\n\n".join(page["text"] for page in doc.pages))
    provider = {"provider": "rules", "status": "used", "version": rules.RULE_VERSION}
    if full:
        generated, provider = ollama.extract_with_model(kind, doc.pages)
        if generated is not None:
            fields = {name: value if value is not None else fields.get(name) for name, value in generated.items()}
    doc.kind = kind
    doc.fields = fields
    doc.evidence = rules.evidence(fields, doc.pages)
    doc.providers = doc.providers | {"extraction": provider}
    doc.flags = warnings


def process_document(db, doc):
    """Extrait, classe, vérifie et indexe une tentative acquise."""
    start = perf_counter()
    timings = {}
    key = _key(doc) if settings().ocr_provider == "tesseract" else None
    cached = db.get(Cache, key) if key else None
    doc.pages = cached.pages if cached else ocr.read_pages(doc)
    page_errors = [
        {"attempt": doc.attempt, "page": page["number"], "message": reason}
        for page in doc.pages
        for reason in page["errors"]
    ]
    doc.errors = [*doc.errors, *page_errors]
    timings["ocr"] = round((perf_counter() - start) * 1000)
    doc.providers = {"ocr_cache": bool(cached), "ocr": [page["ocr"] for page in doc.pages]}
    if not any(page["text"].strip() for page in doc.pages):
        check_lease(db, doc)
        doc.status = "failed"
        doc.errors = [*doc.errors, {"attempt": doc.attempt, "message": "Aucun texte exploitable détecté"}]
        doc.timings = timings | {"total": timings["ocr"]}
        record(db, doc.owner_id, "processing.failed", doc.id, reason="no_text", attempt=doc.attempt)
        db.commit()
        return
    stamp = perf_counter()
    kind = rules.classify("\n".join(page["text"] for page in doc.pages))
    layout = providers.layout_info()
    classifier = {"provider": "rules", "version": rules.RULE_VERSION, "layout_ready": layout["ready"]}
    if layout["ready"]:
        try:
            predicted = providers.layout_classify(doc, doc.pages, layout)
            if predicted != "unknown" and kind in {"unknown", predicted}:
                kind = predicted
                classifier = {"provider": "layoutlmv3", **layout}
            else:
                classifier["layout_prediction"] = predicted
        except Exception as exc:
            classifier["fallback"] = type(exc).__name__
    doc.providers = doc.providers | {"classification": classifier}
    timings["classification"] = round((perf_counter() - stamp) * 1000)
    stamp = perf_counter()
    refresh_fields(doc, kind, doc.mode == "full")
    timings["extraction"] = round((perf_counter() - stamp) * 1000)
    stamp = perf_counter()
    entries, embedding = rebuild(db, doc, doc.mode == "full")
    doc.providers = doc.providers | {"index": embedding}
    timings["index"] = round((perf_counter() - stamp) * 1000)
    if key and not cached and not page_errors:
        try:
            with db.begin_nested():
                db.add(Cache(key=key, pages=doc.pages))
                db.flush()
        except IntegrityError:
            pass
    stamp = perf_counter()
    doc.flags = doc.flags + business(doc.kind, doc.fields, doc.evidence) + duplicates(db, doc, entries)
    timings["validation"] = round((perf_counter() - stamp) * 1000)
    timings["total"] = round((perf_counter() - start) * 1000)
    doc.timings = timings
    doc.status = "review"
    record(
        db,
        doc.owner_id,
        "processing.completed",
        doc.id,
        attempt=doc.attempt,
        kind=doc.kind,
        timings=timings,
        providers={
            key: value.get("provider") if isinstance(value, dict) else value
            for key, value in doc.providers.items()
            if key in {"classification", "extraction"}
        },
        degraded=bool(
            page_errors
            or (
                doc.mode == "full"
                and (doc.providers["extraction"]["provider"] != "ollama" or embedding["status"] != "ready")
            )
        ),
    )
    db.commit()
    from app.workflows.engine import on_processed

    on_processed(db, doc)
