"""Écritures et sérialisation des événements d'audit."""

from app.db.models import Audit


def record(db, actor: str, event: str, doc: str | None = None, **detail):
    """Ajoute un événement à la transaction courante."""
    db.add(Audit(actor=actor, event=event, document_id=doc, detail=detail))


def serialize(row, exclude=()):
    """Expose les colonnes d'une ligne, sauf celles exclues par l'appelant."""
    return {column.key: getattr(row, column.key) for column in row.__table__.columns if column.key not in exclude}
