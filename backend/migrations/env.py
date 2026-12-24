"""Exécute les migrations contre la base configurée."""

from alembic import context
from sqlalchemy.engine import make_url

from app.core.config import settings
from app.db.models import Base
from app.db.session import factory

if context.is_offline_mode():
    context.configure(
        url=settings().database_url,
        target_metadata=Base.metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()
else:
    with factory().kw["bind"].connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=Base.metadata,
            render_as_batch=make_url(settings().database_url).get_backend_name() == "sqlite",
        )
        with context.begin_transaction():
            context.run_migrations()
