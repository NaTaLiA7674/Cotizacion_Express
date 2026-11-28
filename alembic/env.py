from alembic import context
from sqlalchemy import pool

from app.infrastructure.db.base import metadata
from app.infrastructure.db.session import engine

config = context.config
target_metadata = metadata


def run_migrations_online() -> None:
    with engine.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
            render_as_batch=True,
        )
        with context.begin_transaction():
            context.run_migrations()


run_migrations_online()
