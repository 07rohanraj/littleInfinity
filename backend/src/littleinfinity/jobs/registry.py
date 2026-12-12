"""Handler registry for durable jobs (scaffold)."""
from __future__ import annotations

from typing import Callable, Protocol

from sqlalchemy.orm import Session

from littleinfinity.storage.models import Job


class JobHandler(Protocol):
    def __call__(self, session: Session, job: Job) -> None: ...


_HANDLERS: dict[str, JobHandler] = {}


def register_handler(job_type: str, handler: JobHandler) -> None:
    if job_type in _HANDLERS:
        raise ValueError(f"handler already registered for job_type={job_type!r}")
    _HANDLERS[job_type] = handler


def get_handler(job_type: str) -> JobHandler | None:
    return _HANDLERS.get(job_type)


def registered_job_types() -> tuple[str, ...]:
    return tuple(sorted(_HANDLERS.keys()))
