"""Argon2, jetons d'accès et contrôle des rôles et des documents."""

from datetime import timedelta
from typing import Annotated

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.models import Document, Grant, User, now
from app.db.session import factory, session

DB = Annotated[Session, Depends(session)]
bearer = OAuth2PasswordBearer(tokenUrl="/api/auth/login")
hasher = PasswordHasher()
dummy_hash = hasher.hash("comparaison sans compte")


def bootstrap():
    """Inscrit l'administrateur à la première ouverture si configuré."""
    cfg = settings()
    if len(cfg.jwt_secret) < 32 or (cfg.admin_password and len(cfg.admin_password) < 12):
        raise RuntimeError("JWT_SECRET: 32 caractères minimum. ADMIN_PASSWORD: 12 minimum.")
    with factory()() as db:
        if cfg.admin_password and not db.scalar(select(User).where(User.username == cfg.admin_username)):
            db.add(User(username=cfg.admin_username, role="admin", password_hash=hasher.hash(cfg.admin_password)))
            try:
                db.commit()
            except IntegrityError:
                db.rollback()


def authenticate(db, username: str, password: str) -> str:
    """Vérifie le compte et retourne un JWT à durée limitée."""
    user = db.scalar(select(User).where(User.username == username))
    try:
        hasher.verify(user.password_hash if user else dummy_hash, password)
    except VerificationError:
        user = None
    if user is None:
        raise HTTPException(401, "Identifiants incorrects", headers={"WWW-Authenticate": "Bearer"})
    return jwt.encode(
        {"sub": user.id, "iat": now(), "exp": now() + timedelta(hours=8)}, settings().jwt_secret, algorithm="HS256"
    )


def current_user(db: DB, token: Annotated[str, Depends(bearer)]) -> User:
    """Résout l'identité depuis le jeton signé."""
    try:
        claims = jwt.decode(token, settings().jwt_secret, algorithms=["HS256"], options={"require": ["sub", "exp"]})
        user = db.get(User, claims["sub"])
    except jwt.PyJWTError:
        user = None
    if not user:
        raise HTTPException(401, "Session expirée ou invalide", headers={"WWW-Authenticate": "Bearer"})
    return user


Actor = Annotated[User, Depends(current_user)]


def require(user: User, *roles: str):
    """Refuse une mutation si le rôle n'est pas autorisé."""
    if user.role not in roles:
        raise HTTPException(403, "Droits insuffisants")


def scope(user: User):
    """Construit la requête des documents accessibles à ce compte."""
    query = select(Document)
    if user.role != "admin":
        query = query.where(
            or_(
                Document.owner_id == user.id, Document.id.in_(select(Grant.document_id).where(Grant.user_id == user.id))
            )
        )
    return query


def document(db, user: User, doc_id: str) -> Document:
    """Retourne un document autorisé sans révéler les documents privés."""
    result = db.scalar(scope(user).where(Document.id == doc_id))
    if result is None:
        raise HTTPException(404, "Document introuvable")
    return result
