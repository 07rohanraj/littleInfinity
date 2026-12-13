"""Job helpers (minimal, DB-agnostic over SQLAlchemy Session)."""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Literal

from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from littleinfinity.storage.models import Job
from littleinfinity.jobs.errors import safe_job_error_code


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class IdempotencyConflict(ValueError):
    pass


def _job_request_matches(
    job: Job,
    *,
    job_type: str,
    scope_type: str | None,
    scope_id: str | None,
    policy_version: str | None,
    max_attempts: int,
) -> bool:
    return (
        job.job_type == job_type
        and job.scope_type == scope_type
        and job.scope_id == scope_id
        and job.policy_version == policy_version
        and job.max_attempts == max_attempts
    )


def create_job(
    session: Session,
    *,
    job_type: str,
    idempotency_key: str,
    scope_type: str | None = None,
    scope_id: str | None = None,
    policy_version: str | None = None,
    max_attempts: int = 3,
    checkpoint_json: dict[str, Any] | None = None,
) -> Job:
    existing = session.execute(select(Job).where(Job.idempotency_key == idempotency_key)).scalar_one_or_none()
    if existing is not None:
        if not _job_request_matches(
            existing,
            job_type=job_type,
            scope_type=scope_type,
            scope_id=scope_id,
            policy_version=policy_version,
            max_attempts=max_attempts,
        ):
            raise IdempotencyConflict("idempotency_key_conflict")
        return existing
    job = Job(
        id=str(uuid.uuid4()),
        job_type=job_type,
        scope_type=scope_type,
        scope_id=scope_id,
        policy_version=policy_version,
        idempotency_key=idempotency_key,
        status="pending",
        max_attempts=max_attempts,
        checkpoint_json=checkpoint_json,
    )
    session.add(job)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        existing = session.execute(
            select(Job).where(Job.idempotency_key == idempotency_key)
        ).scalar_one_or_none()
        if existing is not None:
            if not _job_request_matches(
                existing,
                job_type=job_type,
                scope_type=scope_type,
                scope_id=scope_id,
                policy_version=policy_version,
                max_attempts=max_attempts,
            ):
                raise IdempotencyConflict("idempotency_key_conflict")
            return existing
        raise
    session.refresh(job)
    return job


def get_job(session: Session, job_id: str) -> Job | None:
    return session.get(Job, job_id)


def guard_job_effects(session: Session, job_id: str, *, worker_id: str, claim_token: str) -> None:
    """Serialize a bounded effect commit against reclaim/cancel on the same job.

    Call before adding effects, in their transaction. No commit is performed here.
    This is an ownership guard; personal-data handlers also need the privacy guard.
    """
    from littleinfinity.jobs.errors import LostJobClaim

    now = _utcnow()
    result = session.execute(
        Job.__table__.update().where(
            Job.id == job_id,
            Job.status == "running",
            Job.claimed_by == worker_id,
            Job.claim_token == claim_token,
            Job.lease_expires_at > now,
            Job.cancel_requested_at.is_(None),
        ).values(updated_at=now)
    )
    if result.rowcount != 1:
        session.rollback()
        raise LostJobClaim("lost_job_claim")


def mark_cancel_requested(session: Session, job: Job) -> Job:
    # Compare against committed state, not a potentially stale ORM snapshot.
    now = _utcnow()
    session.execute(
        Job.__table__.update().where(
            Job.id == job.id,
            Job.status.in_(["pending", "running"]),
            Job.cancel_requested_at.is_(None),
        ).values(cancel_requested_at=now, updated_at=now)
    )
    session.commit()
    session.refresh(job)
    return job


def mark_exhausted_jobs_failed(session: Session, *, now: datetime | None = None, limit: int = 100) -> int:
    """Mark pending non-cancelled jobs that exhausted attempts as failed. Commits."""
    if now is None:
        now = _utcnow()
    stmt = (
        select(Job)
        .where(
            Job.status == "pending",
            Job.cancel_requested_at.is_(None),
            Job.attempts >= Job.max_attempts,
        )
        .order_by(Job.created_at, Job.id)
        .limit(limit)
    )
    if session.get_bind().dialect.name == "postgresql":
        stmt = stmt.with_for_update(skip_locked=True)
    rows = session.execute(stmt.execution_options(populate_existing=True)).scalars().all()
    if not rows:
        return 0
    for job in rows:
        job.status = "failed"
        job.claimed_by = None
        job.claim_token = None
        job.lease_expires_at = None
        job.heartbeat_at = None
        job.last_error_code = "max_attempts_exhausted"
        job.last_error_at = now
        job.updated_at = now
        session.add(job)
    session.commit()
    return len(rows)


def mark_cancel_requested_pending_failed(
    session: Session, *, now: datetime | None = None, limit: int = 100
) -> int:
    """Terminalize pending jobs that were cancel-requested but never claimed. Commits."""
    if now is None:
        now = _utcnow()
    stmt = (
        select(Job)
        .where(
            Job.status == "pending",
            Job.cancel_requested_at.is_not(None),
        )
        .order_by(Job.created_at, Job.id)
        .limit(limit)
    )
    if session.get_bind().dialect.name == "postgresql":
        stmt = stmt.with_for_update(skip_locked=True)
    rows = session.execute(stmt.execution_options(populate_existing=True)).scalars().all()
    if not rows:
        return 0
    for job in rows:
        job.status = "failed"
        job.claimed_by = None
        job.claim_token = None
        job.lease_expires_at = None
        job.heartbeat_at = None
        job.last_error_code = "cancel_requested"
        job.last_error_at = now
        job.updated_at = now
        session.add(job)
    session.commit()
    return len(rows)


def claim_next_job(
    session: Session,
    *,
    worker_id: str,
    lease_seconds: int,
    now: datetime | None = None,
) -> Job | None:
    """Drain expired exhausted candidates before reporting the queue idle."""
    while True:
        job = _claim_candidate(session, worker_id=worker_id, lease_seconds=lease_seconds, now=now)
        if job is not False:
            return job


def _claim_candidate(
    session: Session,
    *,
    worker_id: str,
    lease_seconds: int,
    now: datetime | None = None,
) -> Job | None | Literal[False]:
    """Claim the next runnable job (transactional). Commits on success.

    Uses FOR UPDATE SKIP LOCKED on PostgreSQL. No fake completion.
    """
    if now is None:
        now = _utcnow()
    stmt = (
        select(Job)
        .where(
            or_(
                (Job.status == "pending")
                & (
                    (Job.attempts < Job.max_attempts)
                    | (Job.cancel_requested_at.is_not(None))
                ),
                (Job.status == "running")
                & (Job.lease_expires_at.is_not(None))
                & (Job.lease_expires_at < now),
            ),
        )
        .order_by(Job.created_at, Job.id)
        .limit(1)
    )
    bind = session.get_bind()
    dialect = bind.dialect.name if bind is not None else ""
    if dialect == "postgresql":
        stmt = stmt.with_for_update(skip_locked=True)
    job = session.execute(stmt.execution_options(populate_existing=True)).scalar_one_or_none()
    if job is None:
        return None
    lease_expires_at = job.lease_expires_at
    if lease_expires_at is not None and lease_expires_at.tzinfo is None:
        lease_expires_at = lease_expires_at.replace(tzinfo=timezone.utc)
    if job.status == "running" and lease_expires_at is not None and lease_expires_at < now:
        if (job.attempts or 0) >= (job.max_attempts or 0) and job.cancel_requested_at is None:
            job.status = "failed"
            job.claimed_by = None
            job.claim_token = None
            job.lease_expires_at = None
            job.heartbeat_at = None
            job.last_error_code = "max_attempts_exhausted"
            job.last_error_at = now
            job.updated_at = now
            session.add(job)
            session.commit()
            return False
        # expired running: reclaim for retry/terminalization; cancel_requested is handled by worker.
    job.status = "running"
    job.claimed_by = worker_id
    job.claim_token = uuid.uuid4().hex
    job.lease_expires_at = now + timedelta(seconds=lease_seconds)
    job.heartbeat_at = now
    job.attempts = (job.attempts or 0) + 1
    job.updated_at = now
    session.add(job)
    session.commit()
    session.refresh(job)
    return job


def mark_job_done(session: Session, job_id: str, *, worker_id: str | None = None, claim_token: str | None = None) -> Job | None:
    """Mark job done. Caller must have committed all handler effects first."""
    job = session.get(Job, job_id)
    if job is None:
        return None
    if job.status in ("done", "failed"):
        return job
    if not claim_token:
        return None
    if job.cancel_requested_at is not None:
        return None
    now = _utcnow()
    fenced = worker_id is not None or claim_token is not None or job.claim_token is not None
    if job.claim_token is not None and claim_token is None:
        return None
    conditions = [
        Job.id == job_id,
        Job.cancel_requested_at.is_(None),
        Job.status == "running",
        Job.lease_expires_at > now,
    ]
    if worker_id is not None:
        conditions.append(Job.claimed_by == worker_id)
    if claim_token is not None:
        conditions.append(Job.claim_token == claim_token)
    else:
        conditions.append(Job.claim_token.is_(None))
    stmt = (
        Job.__table__.update()
        .where(*conditions)
        .values(
            status="done",
            claimed_by=None,
            claim_token=None,
            lease_expires_at=None,
            heartbeat_at=None,
            cancel_requested_at=None,
            last_error_code=None,
            last_error_detail=None,
            last_error_at=None,
            updated_at=now,
        )
    )
    result = session.execute(stmt)
    if result.rowcount != 1:
        current = session.get(Job, job_id)
        if current is not None and current.status in ("done", "failed"):
            return current
        return None
    session.commit()
    return session.get(Job, job_id)


def mark_job_failed(
    session: Session,
    job_id: str,
    *,
    error_code: str,
    error_detail: str | None = None,
    worker_id: str | None = None,
    claim_token: str | None = None,
) -> Job | None:
    """Mark job permanently failed (redacted fields). Commits."""
    job = session.get(Job, job_id)
    if job is None:
        return None
    if job.status in ("done", "failed"):
        return job
    now = _utcnow()
    fenced = worker_id is not None or claim_token is not None or job.claim_token is not None
    if job.claim_token is not None and claim_token is None:
        return None
    conditions = [
        Job.id == job_id,
        Job.status.notin_(["done", "failed"]),
    ]
    # Administrative failure is only valid while the committed job is still
    # unclaimed/pending. A cached pending ORM row must not authorize a write to
    # an attempt claimed by another session after that row was read.
    if claim_token is None:
        conditions.append(Job.claim_token.is_(None))
    if not fenced:
        conditions.append(Job.status == "pending")
    if fenced:
        conditions.extend([Job.status == "running", Job.lease_expires_at > now])
        if worker_id is not None:
            conditions.append(Job.claimed_by == worker_id)
        if claim_token is not None:
            conditions.append(Job.claim_token == claim_token)
        elif job.claim_token is None:
            conditions.append(Job.claim_token.is_(None))
    stmt = (
        Job.__table__.update()
        .where(*conditions)
        .values(
            status="failed",
            claimed_by=None,
            claim_token=None,
            lease_expires_at=None,
            heartbeat_at=None,
            last_error_code=safe_job_error_code(error_code),
            last_error_detail=None,
            last_error_at=now,
            updated_at=now,
        )
    )
    result = session.execute(stmt)
    if result.rowcount != 1:
        current = session.get(Job, job_id)
        if current is not None and current.status in ("done", "failed"):
            return current
        return None
    session.commit()
    return session.get(Job, job_id)


def mark_job_retryable(
    session: Session,
    job_id: str,
    *,
    error_code: str,
    error_detail: str | None = None,
    worker_id: str | None = None,
    claim_token: str | None = None,
) -> Job | None:
    """Return job to pending for retry (after attempt already incremented at claim). Commits."""
    job = session.get(Job, job_id)
    if job is None:
        return None
    if job.status in ("done", "failed"):
        return job
    now = _utcnow()
    fenced = worker_id is not None or claim_token is not None or job.claim_token is not None
    if job.claim_token is not None and claim_token is None:
        return None
    base = [
        Job.id == job_id,
        Job.status.notin_(["done", "failed"]),
    ]
    if claim_token is None:
        base.append(Job.claim_token.is_(None))
    if not fenced:
        base.append(Job.status == "pending")
    if fenced:
        base.extend([Job.status == "running", Job.lease_expires_at > now])
        if worker_id is not None:
            base.append(Job.claimed_by == worker_id)
        if claim_token is not None:
            base.append(Job.claim_token == claim_token)
        elif job.claim_token is None:
            base.append(Job.claim_token.is_(None))

    if job.cancel_requested_at is not None:
        stmt = (
            Job.__table__.update()
            .where(*base, Job.cancel_requested_at.is_not(None))
            .values(
                status="failed",
                claimed_by=None,
                claim_token=None,
                lease_expires_at=None,
                heartbeat_at=None,
                last_error_code="cancel_requested",
                last_error_detail=None,
                last_error_at=now,
                updated_at=now,
            )
        )
    elif job.attempts >= job.max_attempts:
        stmt = (
            Job.__table__.update()
            .where(*base, Job.attempts >= Job.max_attempts)
            .values(
                status="failed",
                claimed_by=None,
                claim_token=None,
                lease_expires_at=None,
                heartbeat_at=None,
                last_error_code="max_attempts_exhausted",
                last_error_detail=None,
                last_error_at=now,
                updated_at=now,
            )
        )
    else:
        stmt = (
            Job.__table__.update()
            .where(*base, Job.cancel_requested_at.is_(None), Job.attempts < Job.max_attempts)
            .values(
                status="pending",
                claimed_by=None,
                claim_token=None,
                lease_expires_at=None,
                heartbeat_at=None,
                last_error_code=safe_job_error_code(error_code, fallback="retry"),
                last_error_detail=None,
                last_error_at=now,
                updated_at=now,
            )
        )
    result = session.execute(stmt)
    if result.rowcount != 1:
        current = session.get(Job, job_id)
        if current is None:
            return None
        if current.status in ("done", "failed"):
            return current
        return None
    session.commit()
    return session.get(Job, job_id)


def renew_job_lease(
    session: Session,
    job_id: str,
    *,
    worker_id: str,
    claim_token: str | None = None,
    lease_seconds: int,
    now: datetime | None = None,
) -> Job | None:
    """Renew lease/heartbeat for a running job owned by worker_id. Commits."""
    if now is None:
        now = _utcnow()
    job = session.get(Job, job_id)
    if job is None:
        return None
    # Fenced path: if caller provides identity/token context or job is token-claimed,
    # require matching token and unexpired lease.
    if claim_token is None and job.claim_token is not None:
        return None
    conditions = [
        Job.id == job_id,
        Job.status == "running",
        Job.claimed_by == worker_id,
        Job.cancel_requested_at.is_(None),
        Job.lease_expires_at > now,
    ]
    if claim_token is not None:
        conditions.append(Job.claim_token == claim_token)
    elif job.claim_token is None:
        conditions.append(Job.claim_token.is_(None))
    stmt = (
        Job.__table__.update()
        .where(*conditions)
        .values(
            heartbeat_at=now,
            lease_expires_at=now + timedelta(seconds=lease_seconds),
            updated_at=now,
        )
    )
    result = session.execute(stmt)
    if result.rowcount != 1:
        return None
    session.commit()
    return session.get(Job, job_id)



