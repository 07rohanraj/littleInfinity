"""Shared database configuration for API, worker, and migrations."""
from __future__ import annotations

import os
from contextlib import contextmanager
from typing import Iterator

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

_engine: Engine | None = None
_session_factory: sessionmaker[Session] | None = None


def database_url() -> str:
    url = os.environ.get("LI_DATABASE_URL")
    if not url:
        raise RuntimeError("LI_DATABASE_URL is required")
    if url.startswith(("postgresql+psycopg://", "postgresql://")):
        return url
    if os.environ.get("LI_TEST_DATABASE") == "1" and url.startswith("sqlite"):
        return url
    raise RuntimeError("LI_DATABASE_URL must use PostgreSQL")


def get_engine() -> Engine:
    global _engine
    if _engine is None:
        _engine = create_engine(database_url(), future=True, hide_parameters=True)
    return _engine


def get_session_factory() -> sessionmaker[Session]:
    global _session_factory
    if _session_factory is None:
        _session_factory = sessionmaker(bind=get_engine(), autoflush=False, future=True)
    return _session_factory


@contextmanager
def db_session() -> Iterator[Session]:
    with get_session_factory()() as session:
        assert_database_ready(session.connection())
        yield session


def assert_database_ready(connection) -> None:
    if connection.dialect.name == "postgresql":
        # Inspect the live database setting, not just the value inherited when a
        # pooled connection was opened before restore began.
        blocked = connection.scalar(text("""SELECT EXISTS (
            SELECT 1 FROM pg_db_role_setting
            WHERE setdatabase=(SELECT oid FROM pg_database WHERE datname=current_database())
            AND setrole=0 AND 'li.recovery_quarantined=1'=ANY(setconfig))"""))
        if blocked or connection.scalar(text("SELECT current_setting('li.recovery_quarantined', true)")) == "1":
            raise RuntimeError("vault_restore_quarantined")


def reset_engine_for_tests() -> None:
    global _engine, _session_factory
    if _engine is not None:
        _engine.dispose()
    _engine = None
    _session_factory = None
