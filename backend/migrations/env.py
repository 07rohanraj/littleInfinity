"""Alembic environment using the application's explicit database URL."""
from __future__ import annotations

from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, pool

from littleinfinity.storage.database import database_url
from littleinfinity.storage.models import Base
from littleinfinity.storage import vault  # noqa: F401 - register vault mappings
from littleinfinity.storage import identity  # noqa: F401 - canonical identity mappings
from littleinfinity.storage import processing  # noqa: F401 - incremental processing mappings
from littleinfinity.storage import knowledge  # noqa: F401 - typed statement query projection

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(url=database_url(), target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    engine = create_engine(database_url(), poolclass=pool.NullPool)
    try:
        with engine.connect() as connection:
            context.configure(connection=connection, target_metadata=target_metadata)
            with context.begin_transaction():
                context.run_migrations()
    finally:
        engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
