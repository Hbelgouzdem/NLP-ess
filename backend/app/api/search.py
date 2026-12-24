"""Recherche hybride et assistant sur le corpus autorisé."""

from fastapi import APIRouter

from app.core.security import DB, Actor, document
from app.schemas.contracts import Search
from app.services.index import answer, retrieve

router = APIRouter(prefix="/api", tags=["search"])


@router.post("/search")
def search(body: Search, db: DB, actor: Actor):
    """Retourne des fragments authentifiés, avec pages et mode de recherche."""
    if body.document_id:
        document(db, actor, body.document_id)
    return retrieve(db, actor, body)


@router.post("/ask")
def ask(body: Search, db: DB, actor: Actor):
    """Sélectionne et vérifie des citations aptes à répondre à la question."""
    if body.document_id:
        document(db, actor, body.document_id)
    return answer(db, actor, body)
