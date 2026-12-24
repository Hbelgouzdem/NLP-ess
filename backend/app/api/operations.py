"""Indicateurs, audit, état et configuration des fournisseurs."""

import csv
import io
from collections import Counter, defaultdict
from statistics import mean
from time import perf_counter

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import Response
from pydantic import Field
from sqlalchemy import func, or_, select

from app.ai import ocr, ollama, providers
from app.api.review import safe_cell
from app.core.config import ai_overrides, settings, update_ai_overrides
from app.core.security import DB, Actor, require, scope
from app.db.models import Audit, Document, Run, now
from app.schemas.contracts import ContractModel
from app.services.audit import record, serialize
from app.services.vectors import status as vector_status

router = APIRouter(prefix="/api", tags=["operations"])


def _audit_query(actor):
    query = select(Audit)
    if actor.role != "admin":
        ids = scope(actor).with_only_columns(Document.id)
        query = query.where(or_(Audit.document_id.in_(ids), (Audit.document_id.is_(None) & (Audit.actor == actor.id))))
    return query


def _audit_output(row):
    # Les valeurs complètes restent dans l'historique authentifié de la pièce.
    detail = {key: value for key, value in row.detail.items() if key not in {"before", "after"}}
    return serialize(row) | {"detail": detail}


@router.get("/audit")
def audit(db: DB, actor: Actor, event: str = "", offset: int = Query(0, ge=0)):
    """Retourne l'activité autorisée, triée et paginée."""
    query = _audit_query(actor)
    if event:
        query = query.where(Audit.event.icontains(event, autoescape=True))
    return [_audit_output(row) for row in db.scalars(query.order_by(Audit.created_at.desc()).offset(offset).limit(100))]


@router.get("/audit.csv")
def export_audit(db: DB, actor: Actor):
    """Exporte les métadonnées d'audit accessibles en CSV."""
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["utc", "event", "actor", "document", "detail"])
    for raw in db.scalars(_audit_query(actor).order_by(Audit.created_at.desc()).limit(10000)):
        row = _audit_output(raw)
        writer.writerow([safe_cell(row[key]) for key in ("created_at", "event", "actor", "document_id", "detail")])
    return Response(
        buffer.getvalue().encode("utf-8-sig"),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="audit.csv"'},
    )


@router.get("/analytics")
def analytics(db: DB, actor: Actor):
    """Agrège les mesures des documents et exécutions visibles."""
    query = scope(actor)
    result = db.execute(
        query.with_only_columns(
            Document.status,
            Document.kind,
            Document.synthetic,
            Document.timings,
            Document.fields,
            Document.evidence,
            Document.providers,
        )
    )
    statuses, kinds, days, models = Counter(), Counter(), Counter(), Counter()
    providers_total, stages = Counter(), defaultdict(list)
    totals = defaultdict(list)
    supported = measured = synthetic_count = 0
    from datetime import timedelta
    from decimal import Decimal

    days.update({(now().date() - timedelta(days=i)).isoformat(): 0 for i in range(6, -1, -1)})
    for status, kind, synthetic, timings, fields, proofs, used in result:
        statuses[status] += 1
        synthetic_count += synthetic
        if timings and status != "failed":
            kinds[kind] += 1
        for stage, duration in timings.items():
            stages[stage].append(duration)
        measured += len(proofs)
        supported += sum(proof.get("support") == "supported" for proof in proofs.values())
        extraction = used.get("extraction", {})
        if extraction:
            name = extraction.get("model") or extraction.get("requested") or extraction.get("provider", "rules")
            providers_total[name] += 1
            models[(name, extraction.get("status", "unknown"))] += 1
        if status == "approved" and fields.get("total") is not None and fields.get("currency"):
            totals[fields["currency"]].append(Decimal(fields["total"]))
    ids = query.with_only_columns(Document.id)
    from datetime import datetime, timezone

    since = datetime.fromisoformat(min(days)).replace(tzinfo=timezone.utc)
    activity = db.scalars(
        select(Audit.created_at).where(
            Audit.document_id.in_(ids), Audit.event == "processing.completed", Audit.created_at >= since
        )
    )
    for stamp in activity:
        day = stamp.date().isoformat()
        if day in days:
            days[day] += 1
    workflow_counts = list(
        db.execute(select(Run.status, func.count()).where(Run.document_id.in_(ids)).group_by(Run.status))
    )
    corrections = db.scalar(
        _audit_query(actor)
        .where(Audit.event == "review.fields_changed")
        .with_only_columns(func.count())
        .select_from(Audit)
    )
    completed = sum(kinds.values())
    average = round(mean(stages["total"])) if stages["total"] else None
    return {
        "documents": sum(statuses.values()),
        "synthetic": synthetic_count,
        "status": dict(statuses),
        "kinds": dict(kinds),
        "throughput": [{"day": day, "count": days[day]} for day in sorted(days)],
        "pending_review": statuses["review"] + statuses["correction"],
        "completed": completed,
        "average_ms": average,
        "coverage": supported / measured if measured else None,
        "verified_fields": supported,
        "measured_fields": measured,
        "estimated_saved_seconds": max(0, round(completed * settings().baseline_seconds - sum(stages["total"]) / 1000)),
        "baseline_seconds": settings().baseline_seconds,
        "approved_totals": {key: str(sum(values)) for key, values in totals.items()},
        "latencies_ms": {key: round(mean(values)) for key, values in stages.items() if values},
        "corrections": corrections,
        "workflows": dict(workflow_counts),
        "providers": [
            {"name": name, "status": state, "count": count, "total": providers_total[name]}
            for (name, state), count in sorted(models.items())
        ],
    }


class AIConfig(ContractModel):
    """Paramètres modifiables dans le centre de modèles."""

    ocr_provider: str = Field(pattern=r"^(tesseract|paddle)$")
    ocr_profile: str = Field(pattern=r"^(speed|quality)$")
    ocr_languages: str = Field(pattern=r"^[a-z_]+(?:\+[a-z_]+)*$", max_length=80)
    llm_model: str = Field(min_length=1, max_length=150, pattern=r"^[\w./:-]+$")
    embedding_model: str = Field(min_length=1, max_length=150, pattern=r"^[\w./:-]+$")
    similarity_threshold: float = Field(ge=0, le=1)
    baseline_seconds: int = Field(ge=0, le=86400)


@router.get("/models")
def models(actor: Actor):
    """Présente les sondes, configuration active et limites des fournisseurs."""
    cfg = settings()
    catalog = ollama.catalog()
    tesseract = ocr.tesseract_info(cfg.tesseract_cmd)
    selected = {key: getattr(cfg, key) for key in AIConfig.model_fields}
    tesseract = tesseract | {
        "missing_languages": sorted(set(cfg.ocr_languages.split("+")) - set(tesseract["languages"]))
    }
    return {
        "settings": selected,
        "override": bool(ai_overrides()),
        "queue": cfg.queue_mode,
        "private_mode": cfg.private_mode,
        "smtp_configured": bool(cfg.smtp_host and cfg.smtp_from and cfg.review_email),
        "tesseract": tesseract,
        "paddle": providers.paddle_info(),
        "layout": providers.layout_info(),
        "ollama": catalog,
        "llm_ready": ollama.model_tag(cfg.llm_model) in catalog["models"],
        "embedding_ready": ollama.model_tag(cfg.embedding_model) in catalog["models"],
        "chroma": vector_status(),
    }


@router.put("/models/settings")
def configure_models(body: AIConfig, db: DB, actor: Actor):
    """Persiste les paramètres lus par l'API et le worker sur le volume commun."""
    require(actor, "admin")
    update_ai_overrides(body.model_dump())
    record(db, actor.id, "models.configured")
    db.commit()
    return models(actor)


@router.post("/models/probe/{provider}")
def probe_model(provider: str, actor: Actor):
    """Exécute une petite sonde d'inférence avec un texte synthétique."""
    require(actor, "admin")
    started = perf_counter()
    try:
        if provider == "llm":
            from app.schemas.contracts import Form

            result = ollama.generate(
                Form, "Extract the reference from the supplied example.", {"text": "Reference: TEST-42"}
            )
            output = {"supported": result.reference == "TEST-42", "reference": result.reference}
        elif provider == "embedding":
            vectors, model = ollama.embed(["DocuFlow, exemple synthétique"])
            if not vectors:
                raise ValueError
            output = {"dimensions": len(vectors[0]), "model": model}
        else:
            raise HTTPException(404, "Fournisseur inconnu")
    except (ValueError, ollama.httpx.HTTPError, KeyError) as exc:
        raise HTTPException(503, "Inférence indisponible. Vérifiez Ollama, le modèle et la mémoire.") from exc
    return output | {"duration_ms": round((perf_counter() - started) * 1000)}


@router.post("/settings/test-email")
def test_email(db: DB, actor: Actor):
    """Vérifie le relais SMTP sur le destinataire administratif préconfiguré."""
    require(actor, "admin")
    from app.workflows.integrations import send_email

    try:
        send_email(settings().review_email, "DocuFlow AI · test SMTP", "Ce message vérifie le relais configuré.")
    except Exception as exc:
        raise HTTPException(
            503, "Test SMTP indisponible. Vérifiez le mode privé, le relais et le destinataire."
        ) from exc
    record(db, actor.id, "smtp.test_sent")
    db.commit()
    return {"sent": True}
