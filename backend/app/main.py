"""Application FastAPI, démarrage contrôlé et sondes de disponibilité."""

import asyncio
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.api import auth, documents, lab, operations, review, search, workflows
from app.core.config import settings
from app.core.security import bootstrap
from app.db.session import factory
from app.workers.dispatch import recover


@asynccontextmanager
async def lifespan(_app):
    """Valide les secrets, initialise le compte et reprend la file locale."""
    bootstrap()
    task = None
    if settings().queue_mode == "local":

        async def recover_periodically():
            while True:
                await asyncio.to_thread(recover)
                await asyncio.sleep(45)

        task = asyncio.create_task(recover_periodically())
    try:
        yield
    finally:
        if task:
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task


app = FastAPI(title="DocuFlow AI", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings().cors_origins.split(","),
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)
app.include_router(auth.router)
app.include_router(documents.router)
app.include_router(review.router)
app.include_router(search.router)
app.include_router(workflows.router)
app.include_router(operations.router)
app.include_router(lab.router)


@app.get("/health")
def health():
    """Sonde de vie du processus HTTP."""
    return {"status": "ok"}


@app.get("/ready")
def ready():
    """Sonde des dépendances nécessaires à la file configurée."""
    try:
        with factory()() as db:
            db.execute(text("SELECT 1 FROM users LIMIT 1"))
        if settings().queue_mode == "celery":
            from redis import Redis

            with Redis.from_url(settings().redis_url, socket_connect_timeout=2, socket_timeout=2) as redis:
                redis.ping()
    except Exception:
        return JSONResponse({"status": "unavailable"}, status_code=503)
    return {"status": "ready", "queue": settings().queue_mode}
