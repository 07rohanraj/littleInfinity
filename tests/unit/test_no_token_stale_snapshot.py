"""Committed SQL predicates must fence callers with stale pending snapshots."""
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine, update
from sqlalchemy.orm import Session

from littleinfinity.jobs.service import (
    claim_next_job, create_job, mark_job_done, mark_job_failed,
    mark_job_retryable, renew_job_lease, mark_cancel_requested,
)
from littleinfinity.storage.models import Base, Job


@pytest.fixture
def engine():
    engine = create_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.mark.parametrize("transition", [mark_job_failed, mark_job_retryable])
@pytest.mark.parametrize("worker_context", [None, "same-worker"])
def test_stale_unclaimed_snapshot_cannot_change_new_attempt(engine, transition, worker_context):
    with Session(engine) as session:
        jid = create_job(session, job_type="synthetic", idempotency_key="stale-pending").id
    with Session(engine) as stale:
        snapshot = stale.get(Job, jid)
        assert snapshot.status == "pending" and snapshot.claim_token is None
        with Session(engine) as active:
            claimed = claim_next_job(active, worker_id="same-worker", lease_seconds=60)
            token = claimed.claim_token
        assert transition(stale, jid, worker_id=worker_context, error_code="retry") is None
    with Session(engine) as verify:
        current = verify.get(Job, jid)
        assert current.status == "running" and current.claim_token == token
        assert current.claimed_by == "same-worker"


def test_stale_pending_snapshot_cannot_renew_or_complete_new_attempt(engine):
    with Session(engine) as session:
        jid = create_job(session, job_type="synthetic", idempotency_key="stale-pending").id
    with Session(engine) as stale:
        snapshot = stale.get(Job, jid)
        assert snapshot.claim_token is None
        with Session(engine) as active:
            claimed = claim_next_job(active, worker_id="same-worker", lease_seconds=60)
            token, expiry = claimed.claim_token, claimed.lease_expires_at
        assert renew_job_lease(stale, jid, worker_id="same-worker", lease_seconds=300) is None
        assert mark_job_done(stale, jid) is None
    with Session(engine) as verify:
        current = verify.get(Job, jid)
        assert current.status == "running" and current.claim_token == token
        assert current.lease_expires_at == expiry


def test_null_token_running_row_is_not_successful_execution(engine):
    with Session(engine) as session:
        job = create_job(session, job_type="synthetic", idempotency_key="unowned-running")
        job.status = "running"
        job.lease_expires_at = datetime.now(timezone.utc) + timedelta(minutes=1)
        session.commit()
        assert mark_job_done(session, job.id) is None
        assert session.get(Job, job.id).status == "running"


def test_administrative_pending_failure_remains_available(engine):
    with Session(engine) as session:
        job = create_job(session, job_type="synthetic", idempotency_key="pending-failure")
        assert mark_job_failed(session, job.id, error_code="handler_exception").status == "failed"


def test_claim_refreshes_cached_attempt_count_before_reclaim(engine):
    with Session(engine) as session:
        jid = create_job(session, job_type="synthetic", idempotency_key="cached-attempt", max_attempts=1).id
    with Session(engine) as stale:
        snapshot = stale.get(Job, jid)
        assert snapshot.status == "pending" and snapshot.attempts == 0
        with Session(engine) as active:
            claim_next_job(active, worker_id="first", lease_seconds=60)
            active.execute(update(Job).where(Job.id == jid).values(
                lease_expires_at=datetime.now(timezone.utc) - timedelta(seconds=1)))
            active.commit()
        assert claim_next_job(stale, worker_id="late", lease_seconds=60) is None
    with Session(engine) as verify:
        current = verify.get(Job, jid)
        assert current.status == "failed" and current.last_error_code == "max_attempts_exhausted"
        assert current.attempts == 1


def test_claim_refreshes_cached_cancellation(engine):
    with Session(engine) as session:
        jid = create_job(session, job_type="synthetic", idempotency_key="cached-cancel").id
    with Session(engine) as stale:
        snapshot = stale.get(Job, jid)
        assert snapshot.cancel_requested_at is None
        with Session(engine) as active:
            mark_cancel_requested(active, active.get(Job, jid))
        claimed = claim_next_job(stale, worker_id="late", lease_seconds=60)
        assert claimed is not None and claimed.cancel_requested_at is not None
