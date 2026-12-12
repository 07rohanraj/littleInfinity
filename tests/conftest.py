from __future__ import annotations

import sys
from pathlib import Path

import pytest

# Ensure backend/src is importable for tests without installing the package.
_repo_root = Path(__file__).resolve().parents[1]
_backend_src = _repo_root / "backend" / "src"
if _backend_src.is_dir():
    p = str(_backend_src)
    if p not in sys.path:
        sys.path.insert(0, p)


@pytest.fixture(autouse=True)
def _reset_job_registry():
    """Ensure handler registry isolation across tests (synthetic-only)."""
    from littleinfinity.jobs import registry

    handlers = getattr(registry, "_HANDLERS", None)
    if isinstance(handlers, dict):
        handlers.clear()
    try:
        yield
    finally:
        handlers = getattr(registry, "_HANDLERS", None)
        if isinstance(handlers, dict):
            handlers.clear()
