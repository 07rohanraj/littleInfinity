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
from littleinfinity.jobs.errors import LostJobClaim
from littleinfinity.jobs.service import guard_job_effects


def handle_health_ping(session: Session, job: Job) -> None:
    """Execute health ping job; commits its own effect idempotently."""
    if not job.claimed_by or not job.claim_token:
        raise LostJobClaim("lost_job_claim")
    guard_job_effects(session, job.id, worker_id=job.claimed_by, claim_token=job.claim_token)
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
        # Only the known duplicate effect is idempotent success. Other constraint
        # errors must not be mistaken for successful execution.
        existing = session.execute(
            select(HealthPingRecord.id).where(HealthPingRecord.job_id == job.id)
        ).scalar_one_or_none()
        if existing is None:
            raise
