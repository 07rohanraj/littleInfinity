from __future__ import annotations

import os
import re
from urllib.parse import urlsplit


class UnsafeTestDatabaseTarget(ValueError):
    pass


def _db_name(url: str) -> str:
    path = urlsplit(url).path or ""
    return path.lstrip("/")


def assert_disposable_postgres_test_target(url: str | None, *, allow_env: str = "LI_ALLOW_DESTRUCTIVE_DB_TESTS") -> str:
    if not url:
        raise UnsafeTestDatabaseTarget(f"set LI_TEST_DATABASE_URL to an isolated PostgreSQL test database (and {allow_env}=1)")
    if not url.startswith(("postgresql://", "postgresql+psycopg://")):
        raise UnsafeTestDatabaseTarget("LI_TEST_DATABASE_URL must be a PostgreSQL URL")
    if os.environ.get(allow_env) != "1":
        raise UnsafeTestDatabaseTarget(f"refusing destructive DB gate without {allow_env}=1")
    name = _db_name(url)
    if not name:
        raise UnsafeTestDatabaseTarget("database name is required in LI_TEST_DATABASE_URL")
    lowered = name.lower()
    if lowered in {"postgres", "template0", "template1", "littleinfinity", "production"}:
        raise UnsafeTestDatabaseTarget("refusing destructive DB gate against a non-test database name")
    if not re.search(r"(^|[^a-z0-9])(test|gate)([^a-z0-9]|$)", lowered):
        raise UnsafeTestDatabaseTarget("database name must contain an explicit test/gate marker")
    return url
