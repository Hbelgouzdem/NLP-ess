"""Téléversement, listes, téléchargement authentifié et opérations sur les lots."""

from typing import Annotated, Literal

from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse, Response
from sqlalchemy import select, update

from app.core.security import DB, Actor, document, require, scope
from app.db.models import Batch, Document, Grant, User, identifier
from app.services.audit import record, serialize
from app.services.storage import InvalidUpload, filename, original, store
from app.workers.dispatch import dispatch

router = APIRouter(prefix="/api", tags=["documents"])
SUMMARY = ("pages", "fields", "evidence")


@router.post("/batches", status_code=202)
async def upload(
    db: DB,
    actor: Actor,
    files: Annotated[list[UploadFile], File()],
    mode: Annotated[Literal["quick", "full"], Form()] = "quick",
    collection: Annotated[str, Form(max_length=100)] = "",
    synthetic: Annotated[bool, Form()] = False,
):
    """Enregistre les fichiers valides indépendamment des refus du lot."""
    require(actor, "admin", "operator")
    if not 1 <= len(files) <= 50:
        raise HTTPException(422, "Un lot accepte entre 1 et 50 fichiers")
    owner = actor.id
    batch = Batch(id=identifier(), owner_id=owner)
    db.rollback()
    docs, errors = [], []
    try:
        for file in files:
            try:
                doc = await store(file, owner, batch.id, mode, collection.strip(), synthetic)
                docs.append(doc)
            except InvalidUpload as exc:
                errors.append({"name": filename(file.filename), "error": str(exc)})
            finally:
                await file.close()
        batch.errors = errors
        db.add(batch)
        db.flush()
        db.add_all(docs)
        db.flush()
        for doc in docs:
            record(db, owner, "document.uploaded", doc.id, batch=batch.id)
        db.commit()
    except Exception:
        db.rollback()
        for doc in docs:
            original(doc.id).unlink(missing_ok=True)
        raise
    jobs = [dispatch(doc.id, doc.attempt) for doc in docs]
    return {
        "id": batch.id,
        "documents": [serialize(doc, SUMMARY) for doc in docs],
        "errors": errors,
        "dispatch_pending": jobs.count(False),
    }


@router.get("/documents")
def list_documents(
    db: DB,
    actor: Actor,
    q: str = "",
    status: str = "",
    kind: str = "",
    collection: str = "",
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
):
    """Liste filtrée et paginée des documents autorisés."""
    query = scope(actor)
    if q:
        query = query.where(Document.name.icontains(q, autoescape=True))
    for value, column in ((status, Document.status), (kind, Document.kind), (collection, Document.collection)):
        if value:
            query = query.where(column == value)
    return [
        serialize(doc, SUMMARY)
        for doc in db.scalars(query.order_by(Document.created_at.desc(), Document.id).offset(offset).limit(limit))
    ]


@router.get("/batches")
def batches(db: DB, actor: Actor, offset: Annotated[int, Query(ge=0)] = 0):
    """Présente l'état réel et les refus des lots visibles."""
    query = select(Batch)
    if actor.role != "admin":
        query = query.where(Batch.owner_id == actor.id)
    rows = list(db.scalars(query.order_by(Batch.created_at.desc()).offset(offset).limit(50)))
    grouped = {row.id: [] for row in rows}
    for doc in db.scalars(scope(actor).where(Document.batch_id.in_(grouped))):
        grouped[doc.batch_id].append(serialize(doc, SUMMARY))
    return [serialize(row) | {"documents": grouped[row.id]} for row in rows]


@router.get("/documents/{doc_id}")
def get_document(doc_id: str, db: DB, actor: Actor):
    """Retourne les pages, champs et preuves du document."""
    return serialize(document(db, actor, doc_id))


@router.get("/documents/{doc_id}/original")
def download(doc_id: str, db: DB, actor: Actor):
    """Télécharge l'original après vérification de l'accès."""
    doc = document(db, actor, doc_id)
    path = original(doc.id)
    if not path.is_file():
        raise HTTPException(404, "Original indisponible")
    return FileResponse(
        path,
        media_type=doc.media_type,
        filename=doc.name,
        headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "private, no-store"},
    )


@router.get("/documents/{doc_id}/pages/{number}/preview")
def preview(doc_id: str, number: int, db: DB, actor: Actor, thumbnail: bool = False):
    """Rend une seule page avec une résolution adaptée à la vue."""
    from app.ai.ocr import ProcessingError, render_page

    doc = document(db, actor, doc_id)
    try:
        content = render_page(doc, number, 360 if thumbnail else 1600)
    except (IndexError, FileNotFoundError, ProcessingError) as exc:
        raise HTTPException(404, "Page indisponible") from exc
    return Response(content, media_type="image/jpeg", headers={"Cache-Control": "private, max-age=60"})


@router.post("/documents/{doc_id}/jobs/{action}")
def job(doc_id: str, action: Literal["cancel", "retry"], db: DB, actor: Actor):
    """Annule un traitement en attente ou relance une tentative terminée."""
    require(actor, "admin", "operator")
    doc = document(db, actor, doc_id)
    if doc.owner_id != actor.id and actor.role != "admin":
        raise HTTPException(403, "Modification réservée au propriétaire")
    allowed = ["queued"] if action == "cancel" else ["failed", "cancelled"]
    values = {"status": "cancelled"} if action == "cancel" else {"status": "queued", "attempt": doc.attempt + 1}
    result = db.execute(
        update(Document)
        .where(Document.id == doc.id, Document.status.in_(allowed), Document.attempt == doc.attempt)
        .values(**values)
    )
    if not result.rowcount:
        raise HTTPException(409, "Action incompatible avec l'état courant")
    record(db, actor.id, f"job.{action}", doc.id)
    db.commit()
    if action == "retry":
        dispatch(doc.id, doc.attempt)
    return serialize(doc, SUMMARY)


@router.put("/documents/{doc_id}/share/{user_id}")
def share(doc_id: str, user_id: str, db: DB, actor: Actor):
    """Accorde explicitement l'accès à un document."""
    doc = document(db, actor, doc_id)
    if doc.owner_id != actor.id and actor.role != "admin":
        raise HTTPException(403, "Partage réservé au propriétaire")
    if not db.get(User, user_id):
        raise HTTPException(404, "Compte introuvable")
    if not db.scalar(select(Grant).where(Grant.document_id == doc.id, Grant.user_id == user_id)):
        db.add(Grant(document_id=doc.id, user_id=user_id))
        record(db, actor.id, "document.shared", doc.id, user_id=user_id)
        db.commit()
    return {"shared": True}


@router.delete("/documents/{doc_id}/share/{user_id}", status_code=204)
def unshare(doc_id: str, user_id: str, db: DB, actor: Actor):
    """Révoque un accès accordé précédemment."""
    doc = document(db, actor, doc_id)
    if doc.owner_id != actor.id and actor.role != "admin":
        raise HTTPException(403, "Partage réservé au propriétaire")
    grant = db.scalar(select(Grant).where(Grant.document_id == doc.id, Grant.user_id == user_id))
    if grant:
        db.delete(grant)
        record(db, actor.id, "document.unshared", doc.id, user_id=user_id)
        db.commit()
