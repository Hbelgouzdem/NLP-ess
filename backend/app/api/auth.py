"""Authentification et gestion des comptes."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.core.security import DB, Actor, authenticate, hasher, require
from app.db.models import User
from app.schemas.contracts import CreateUser
from app.services.audit import record, serialize

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/login")
def login(form: Annotated[OAuth2PasswordRequestForm, Depends()], db: DB):
    """Échange les identifiants contre un jeton Bearer."""
    return {"access_token": authenticate(db, form.username, form.password), "token_type": "bearer"}


@router.get("/me")
def me(actor: Actor):
    """Expose l'identité et le rôle courants."""
    return serialize(actor, ("password_hash",))


@router.get("/users")
def users(db: DB, actor: Actor):
    """Liste les comptes nominatifs pour l'administration."""
    require(actor, "admin")
    return [serialize(row, ("password_hash",)) for row in db.scalars(select(User).order_by(User.username))]


@router.post("/users", status_code=201)
def create_user(body: CreateUser, db: DB, actor: Actor):
    """Ajoute un compte dont le mot de passe est stocké sous forme Argon2."""
    require(actor, "admin")
    user = User(username=body.username, password_hash=hasher.hash(body.password), role=body.role)
    db.add(user)
    record(db, actor.id, "user.created")
    try:
        db.commit()
    except IntegrityError as exc:
        raise HTTPException(409, "Nom de compte déjà utilisé") from exc
    return serialize(user, ("password_hash",))
