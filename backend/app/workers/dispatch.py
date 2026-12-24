"""Distribution Celery ou exécution locale bornée pour le développement."""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from functools import lru_cache
from threading import Lock

from sqlalchemy import select, update

from app.core.config import settings
from app.db.models import Document, now
from app.db.session import factory
from app.services.audit import record

_lock = Lock()
_pending = set()


@lru_cache
def pool():
    """Réutilise le groupe local de threads."""
    return ThreadPoolExecutor(max_workers=settings().worker_concurrency, thread_name_prefix="docuflow")


def dispatch(doc_id: str, attempt: int) -> bool:
    """Distribue un job identifié par document et tentative."""
    from app.workers.tasks import process, run_document

    if settings().queue_mode == "celery":
        try:
            process.apply_async(args=[doc_id, attempt], retry=False)
        except Exception:
            return False
    else:
        key = (doc_id, attempt)

        def local():
            try:
                run_document(*key)
            finally:
                with _lock:
                    _pending.discard(key)

        with _lock:
            if key not in _pending:
                _pending.add(key)
                pool().submit(local)
    return True


def recover():
    """Redistribue les jobs en attente et récupère les baux abandonnés."""
    cutoff = now() - timedelta(minutes=5)
    with factory()() as db:
        stale = list(
            db.scalars(select(Document).where(Document.status == "processing", Document.updated_at < cutoff).limit(50))
        )
        for doc in stale:
            attempt = doc.attempt
            changed = db.execute(
                update(Document)
                .where(
                    Document.id == doc.id,
                    Document.attempt == attempt,
                    Document.status == "processing",
                    Document.updated_at < cutoff,
                )
                .values(
                    status="queued",
                    attempt=attempt + 1,
                    errors=[*doc.errors, {"attempt": attempt, "message": "Worker interrompu, tentative redistribuée"}],
                )
            )
            if changed.rowcount:
                record(db, doc.owner_id, "processing.recovered", doc.id, attempt=attempt + 1)
        db.commit()
        jobs = list(db.execute(select(Document.id, Document.attempt).where(Document.status == "queued").limit(200)))
    for doc_id, attempt in jobs:
        dispatch(doc_id, attempt)
