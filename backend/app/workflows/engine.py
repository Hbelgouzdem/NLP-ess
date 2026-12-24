"""Exécution persistée, branchements et reprise après revue."""

import os
import tempfile
from contextlib import contextmanager
from threading import Lock
from weakref import WeakValueDictionary

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.core.config import settings
from app.db.models import Document, Run, Workflow, WorkflowVersion
from app.services.audit import record
from app.workflows.graph import Graph, traversal
from app.workflows.integrations import once, send_email, webhook

_locks = WeakValueDictionary()
_guard = Lock()


@contextmanager
def _locked(db, run_id):
    with _guard:
        lock = _locks.setdefault(run_id, Lock())
    with lock:
        engine = db.get_bind()
        if engine.dialect.name == "postgresql":
            # Un verrou de session survit aux commits réservant un effet externe.
            from sqlalchemy import text

            key = int(run_id[:16], 16) - 2**63
            with engine.connect() as conn:
                conn.execute(text("SELECT pg_advisory_lock(:key)"), {"key": key})
                try:
                    yield
                finally:
                    conn.execute(text("SELECT pg_advisory_unlock(:key)"), {"key": key})
        else:
            yield


def notify_review(db, doc):
    """Envoie au plus un avis de revue pour cette tentative."""
    cfg = settings()
    if cfg.private_mode or not cfg.review_email:
        return
    try:
        once(
            db,
            f"review:{doc.id}:{doc.attempt}",
            lambda: send_email(
                cfg.review_email,
                "DocuFlow AI · revue demandée",
                "Un document attend une décision. Ouvrez votre file de revue DocuFlow AI.",
            ),
        )
        record(db, doc.owner_id, "review.notification_sent", doc.id)
        db.commit()
    except Exception as exc:
        db.rollback()
        record(db, doc.owner_id, "review.notification_unavailable", doc.id, error=type(exc).__name__)
        db.commit()


def on_processed(db, doc):
    """Démarre les workflows publiés du propriétaire et annonce la revue."""
    for flow in list(db.scalars(select(Workflow).where(Workflow.owner_id == doc.owner_id, Workflow.enabled.is_(True)))):
        start(db, flow, doc)
    if doc.status in {"review", "correction"}:
        notify_review(db, doc)


def start(db, flow, doc):
    """Crée ou retrouve l'exécution idempotente pour cette version."""
    query = select(Run).where(
        Run.workflow_id == flow.id, Run.version == flow.version, Run.document_id == doc.id, Run.attempt == doc.attempt
    )
    run = db.scalar(query)
    if not run:
        run = Run(workflow_id=flow.id, version=flow.version, document_id=doc.id, attempt=doc.attempt)
        db.add(run)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            run = db.scalar(query)
    return execute(db, run)


def resume(db, doc):
    """Reprend toutes les exécutions de la tentative dès la décision."""
    for run in list(
        db.scalars(
            select(Run).where(
                Run.document_id == doc.id, Run.attempt == doc.attempt, Run.status.in_(["waiting", "running"])
            )
        )
    ):
        execute(db, run)


def _step(db, run, doc, node, index):
    if node.type in {"trigger", "classification"}:
        return {"branch": "always", "kind": doc.kind}
    if node.type == "condition":
        return {"branch": "yes" if doc.kind == node.kind else "no"}
    if node.type == "review":
        return {"branch": doc.status} if doc.status in {"approved", "rejected"} else None
    if node.type == "archive":
        doc.archived = True
    if node.type == "export":
        from app.api.review import export_content

        folder = settings().storage_dir.parent / "exports" / run.id
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"{index}.{node.format}"
        with tempfile.NamedTemporaryFile(dir=folder, delete=False) as temporary:
            temporary.write(export_content(doc, node.format))
        try:
            os.replace(temporary.name, path)
        finally:
            if os.path.exists(temporary.name):
                os.unlink(temporary.name)
        return {"branch": "always", "artifact": path.name}
    if node.type in {"notification", "webhook"}:
        if doc.status == "rejected":
            return {"branch": "blocked", "reason": "Document rejeté"}
        if doc.status != "approved":
            return None
        if settings().private_mode:
            return {"branch": "always", "integration": "disabled_private"}
        key = f"workflow:{run.id}:{index}"
        if node.type == "notification":
            once(
                db,
                key,
                lambda: send_email(
                    settings().review_email,
                    "DocuFlow AI · revue terminée",
                    "Une étape d'automatisation a été exécutée après approbation.",
                ),
            )
        else:
            once(db, key, lambda: webhook(node.url, key, {"event": "document.approved", "run_id": run.id}))
    return {"branch": "always"}


def execute(db, run, retry=False):
    """Exécute les branches actives, puis persiste progression et erreur éventuelle."""
    with _locked(db, run.id):
        db.refresh(run)
        if run.status in {"completed", "superseded"} or (run.status == "failed" and not retry):
            return run
        doc = db.get(Document, run.document_id, populate_existing=True)
        if doc.attempt != run.attempt:
            run.status = "superseded"
            db.commit()
            return run
        try:
            version = db.get(WorkflowVersion, (run.workflow_id, run.version))
            graph = Graph.model_validate(version.graph)
            order, parents = traversal(graph)
            steps = dict(run.steps)
            nodes = {node.id: node for node in graph.nodes}
            run.status = "running"
            steps.pop("$error", None)
            for index, key in enumerate(order):
                if steps.get(key, {}).get("state") in {"done", "skipped"}:
                    continue
                incoming = parents[key]
                if incoming and any(
                    steps.get(edge.source, {}).get("state") not in {"done", "skipped"} for edge in incoming
                ):
                    continue
                active = not incoming or any(
                    steps[edge.source]["state"] == "done"
                    and steps[edge.source].get("branch") != "blocked"
                    and edge.branch in ("always", steps[edge.source].get("branch"))
                    for edge in incoming
                )
                if not active:
                    steps[key] = {"state": "skipped"}
                else:
                    result = _step(db, run, doc, nodes[key], index)
                    steps[key] = {"state": "waiting"} if result is None else {"state": "done", **result}
                run.steps = dict(steps)
                db.commit()
            run.status = (
                "completed"
                if all(steps.get(key, {}).get("state") in {"done", "skipped"} for key in order)
                else "waiting"
            )
            record(db, doc.owner_id, f"workflow.{run.status}", doc.id, run_id=run.id, version=run.version)
            db.commit()
        except Exception as exc:
            db.rollback()
            run.status = "failed"
            run.steps = dict(run.steps) | {
                "$error": {"state": "failed", "reason": str(exc) if isinstance(exc, ValueError) else type(exc).__name__}
            }
            record(db, doc.owner_id, "workflow.failed", doc.id, run_id=run.id)
            db.commit()
        return run
