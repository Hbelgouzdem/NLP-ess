"""Tables ORM des comptes, documents, lots, index et workflows."""

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import JSON, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def now():
    """Retourne l'instant courant en UTC."""
    return datetime.now(timezone.utc)


def identifier():
    """Crée un identifiant opaque."""
    return uuid4().hex


class Base(DeclarativeBase):
    """Registre des tables."""


class User(Base):
    """Compte à rôle unique."""

    __tablename__ = "users"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=identifier)
    username: Mapped[str] = mapped_column(String(100), unique=True)
    password_hash: Mapped[str] = mapped_column(Text)
    role: Mapped[str] = mapped_column(String(12))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Batch(Base):
    """Un lot peut contenir des refus de téléversement indépendants."""

    __tablename__ = "batches"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=identifier)
    owner_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    errors: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Document(Base):
    """Métadonnées privées et état courant du traitement ou de la revue."""

    __tablename__ = "documents"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=identifier)
    owner_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    batch_id: Mapped[str] = mapped_column(ForeignKey("batches.id"), index=True)
    name: Mapped[str] = mapped_column(String(255))
    media_type: Mapped[str] = mapped_column(String(50))
    sha256: Mapped[str] = mapped_column(String(64), index=True)
    size: Mapped[int] = mapped_column(Integer)
    mode: Mapped[str] = mapped_column(String(8))
    status: Mapped[str] = mapped_column(String(24), default="queued", index=True)
    kind: Mapped[str] = mapped_column(String(24), default="unknown", index=True)
    collection: Mapped[str] = mapped_column(String(100), default="", index=True)
    synthetic: Mapped[bool] = mapped_column(default=False)
    archived: Mapped[bool] = mapped_column(default=False)
    attempt: Mapped[int] = mapped_column(default=1)
    pages: Mapped[list] = mapped_column(JSON, default=list)
    fields: Mapped[dict] = mapped_column(JSON, default=dict)
    evidence: Mapped[dict] = mapped_column(JSON, default=dict)
    flags: Mapped[list] = mapped_column(JSON, default=list)
    timings: Mapped[dict] = mapped_column(JSON, default=dict)
    providers: Mapped[dict] = mapped_column(JSON, default=dict)
    errors: Mapped[list] = mapped_column(JSON, default=list)
    review_note: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)


class Grant(Base):
    """Partage explicite d'un document avec un lecteur ou un réviseur."""

    __tablename__ = "grants"
    __table_args__ = (UniqueConstraint("document_id", "user_id"),)
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=identifier)
    document_id: Mapped[str] = mapped_column(ForeignKey("documents.id"), index=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)


class Chunk(Base):
    """Fragment indexé d'une page, avec représentation optionnelle versionnée."""

    __tablename__ = "chunks"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=identifier)
    document_id: Mapped[str] = mapped_column(ForeignKey("documents.id"), index=True)
    page: Mapped[int]
    offset: Mapped[int]
    text: Mapped[str] = mapped_column(Text)
    model: Mapped[str] = mapped_column(String(150), default="")
    vector: Mapped[list | None] = mapped_column(JSON, nullable=True)
    norm: Mapped[float] = mapped_column(Float, default=0.0)


class Cache(Base):
    """Résultat OCR réutilisable pour un même contenu et une même configuration."""

    __tablename__ = "processing_cache"
    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    pages: Mapped[list] = mapped_column(JSON)


class Audit(Base):
    """Événement horodaté, avec métadonnées et sans texte du document."""

    __tablename__ = "audit"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=identifier)
    actor: Mapped[str] = mapped_column(String(32), index=True)
    document_id: Mapped[str | None] = mapped_column(ForeignKey("documents.id"), index=True)
    event: Mapped[str] = mapped_column(String(60), index=True)
    detail: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, index=True)


class Workflow(Base):
    """Identité stable d'un workflow et référence à sa version publiée."""

    __tablename__ = "workflows"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=identifier)
    owner_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    name: Mapped[str] = mapped_column(String(100))
    version: Mapped[int] = mapped_column(default=1)
    enabled: Mapped[bool] = mapped_column(default=False)


class WorkflowVersion(Base):
    """Graphe immuable utilisé par les exécutions."""

    __tablename__ = "workflow_versions"
    workflow_id: Mapped[str] = mapped_column(ForeignKey("workflows.id"), primary_key=True)
    version: Mapped[int] = mapped_column(primary_key=True)
    graph: Mapped[dict] = mapped_column(JSON)


class Run(Base):
    """Exécution liée à une version et à une tentative de document."""

    __tablename__ = "workflow_runs"
    __table_args__ = (UniqueConstraint("workflow_id", "version", "document_id", "attempt"),)
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=identifier)
    workflow_id: Mapped[str] = mapped_column(ForeignKey("workflows.id"), index=True)
    version: Mapped[int]
    document_id: Mapped[str] = mapped_column(ForeignKey("documents.id"), index=True)
    attempt: Mapped[int]
    status: Mapped[str] = mapped_column(String(24), default="running")
    steps: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)


class Delivery(Base):
    """Réservation durable d'un effet externe pour limiter les doublons."""

    __tablename__ = "deliveries"
    key: Mapped[str] = mapped_column(String(120), primary_key=True)
    status: Mapped[str] = mapped_column(String(24))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)
