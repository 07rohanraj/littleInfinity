"""Shared database configuration for API, worker, and migrations."""
from __future__ import annotations

import os
from contextlib import contextmanager
from typing import Iterator

from sqlalchemy import create_engine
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
        _engine = create_engine(database_url(), future=True)
    return _engine


def get_session_factory() -> sessionmaker[Session]:
    global _session_factory
    if _session_factory is None:
        _session_factory = sessionmaker(bind=get_engine(), autoflush=False, future=True)
    return _session_factory


@contextmanager
def db_session() -> Iterator[Session]:
    with get_session_factory()() as session:
        yield session


def reset_engine_for_tests() -> None:
    global _engine, _session_factory
    if _engine is not None:
        _engine.dispose()
    _engine = None
    _session_factory = None
