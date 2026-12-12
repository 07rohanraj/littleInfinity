"""jobs.health_ping handler.

Minimal committed effect: insert a HealthPingRecord for observability/testing.
No personal data; safe for synthetic tests.
"""
from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from littleinfinity.storage.models import HealthPingRecord, Job


def handle_health_ping(session: Session, job: Job) -> None:
    """Execute health ping job; commits its own effect idempotently."""
    existing = session.execute(
        select(HealthPingRecord.id).where(HealthPingRecord.job_id == job.id)
    ).scalar_one_or_none()
    if existing is not None:
        return
    rec = HealthPingRecord(id=str(uuid.uuid4()), job_id=job.id)
    session.add(rec)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        # Another worker/attempt already recorded this job; treat as idempotent success.
        return
