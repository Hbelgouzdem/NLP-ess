"""Fabrique de sessions pour FastAPI, les workers et Alembic."""

from functools import lru_cache
from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import NullPool

from app.core.config import settings


@lru_cache
def factory():
    """Ouvre le moteur à la première utilisation."""
    url = make_url(settings().database_url)
    sqlite = url.get_backend_name() == "sqlite"
    if sqlite and url.database not in (None, ":memory:"):
        Path(url.database).parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(
        url, pool_pre_ping=True, **({"poolclass": NullPool} if sqlite and url.database != ":memory:" else {})
    )
    if sqlite:

        @event.listens_for(engine, "connect")
        def configure_sqlite(connection, _):
            connection.execute("PRAGMA foreign_keys=ON")
            connection.execute("PRAGMA busy_timeout=5000")

        with engine.connect() as connection:
            connection.exec_driver_sql("PRAGMA journal_mode=WAL")
    return sessionmaker(engine, expire_on_commit=False)


def session():
    """Fournit une session par requête."""
    with factory()() as db:
        yield db
