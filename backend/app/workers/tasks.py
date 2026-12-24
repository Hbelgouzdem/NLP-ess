"""Entrées des tâches persistées et acquisition atomique d'une tentative."""

import logging
from contextlib import contextmanager
from threading import Event, Thread

from sqlalchemy import update

from app.db.models import Document, now
from app.db.session import factory
from app.services.audit import record
from app.workers.celery_app import celery

logger = logging.getLogger(__name__)


@contextmanager
def heartbeat(doc_id: str, attempt: int):
    """Rafraîchit le bail pendant les étapes d'OCR et d'inférence longues."""
    stopped = Event()

    def renew():
        while not stopped.wait(30):
            try:
                with factory()() as db:
                    changed = db.execute(
                        update(Document)
                        .where(Document.id == doc_id, Document.attempt == attempt, Document.status == "processing")
                        .values(updated_at=now())
                    )
                    db.commit()
                    if not changed.rowcount:
                        return
            except Exception as exc:
                logger.warning("Bail %s : %s", doc_id, type(exc).__name__)

    thread = Thread(target=renew, name="processing-lease", daemon=True)
    thread.start()
    try:
        yield
    finally:
        stopped.set()
        thread.join(timeout=1)


def run_document(doc_id: str, attempt: int):
    """Acquiert un job afin qu'un seul worker écrive ses résultats."""
    with factory()() as db:
        result = db.execute(
            update(Document)
            .where(Document.id == doc_id, Document.attempt == attempt, Document.status == "queued")
            .values(status="processing")
        )
        if not result.rowcount:
            return
        doc = db.get(Document, doc_id, populate_existing=True)
        record(db, doc.owner_id, "processing.started", doc.id, attempt=attempt)
        db.commit()
        try:
            from app.services.pipeline import process_document

            with heartbeat(doc_id, attempt):
                process_document(db, doc)
        except Exception as exc:
            db.rollback()
            doc = db.get(Document, doc_id)
            if doc.status == "processing" and doc.attempt == attempt:
                from app.ai.ocr import ProcessingError

                message = (
                    str(exc) if isinstance(exc, ProcessingError) else f"Échec du traitement ({type(exc).__name__})"
                )
                doc.status = "failed"
                doc.errors = [*doc.errors, {"attempt": attempt, "message": message}]
                record(db, doc.owner_id, "processing.failed", doc.id, attempt=attempt, error=type(exc).__name__)
                db.commit()
            logger.error("Traitement %s/%s : %s", doc_id, attempt, type(exc).__name__)


@celery.task(name="docuflow.process")
def process(doc_id: str, attempt: int):
    """Point d'entrée distribué du traitement."""
    run_document(doc_id, attempt)


@celery.task(name="docuflow.recover")
def recover_pending():
    """Relance la distribution des entrées en attente."""
    from app.workers.dispatch import recover

    recover()
