from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import pytest
from sqlalchemy import func, select

from littleinfinity.jobs import registry
from littleinfinity.jobs.errors import LostJobClaim, RetryableJobError
from littleinfinity.jobs.handlers.health_ping import handle_health_ping
from littleinfinity.jobs.service import (
    claim_next_job, create_job, mark_cancel_requested, mark_job_done, mark_job_failed,
    mark_job_retryable, renew_job_lease,
)
from littleinfinity.jobs.worker import run_once
from littleinfinity.storage.database import db_session, get_engine, reset_engine_for_tests
from littleinfinity.storage.models import Base, HealthPingRecord, Job


@pytest.fixture
def job_database(tmp_path, monkeypatch):
    monkeypatch.setenv("LI_TEST_DATABASE", "1")
    monkeypatch.setenv("LI_DATABASE_URL", f"sqlite:///{tmp_path / 'jobs.db'}")
    reset_engine_for_tests()
    Base.metadata.create_all(get_engine())
    yield
    reset_engine_for_tests()


def expire(job_id):
    with db_session() as session:
        job = session.get(Job, job_id)
        job.lease_expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
        session.commit()


def test_expired_attempt_cannot_renew_finish_retry_fail_or_commit_effect(job_database):
    with db_session() as session:
        create_job(session, job_type="jobs.health_ping", idempotency_key="expired")
        job = claim_next_job(session, worker_id="worker", lease_seconds=30)
        job_id, token = job.id, job.claim_token
    expire(job_id)
    for transition in [mark_job_done, mark_job_failed, mark_job_retryable, renew_job_lease]:
        with db_session() as session:
            kwargs = dict(worker_id="worker", claim_token=token)
            if transition in (mark_job_failed, mark_job_retryable):
                kwargs["error_code"] = "retry"
            if transition is renew_job_lease:
                kwargs["lease_seconds"] = 30
            assert transition(session, job_id, **kwargs) is None
    with db_session() as session:
        with pytest.raises(LostJobClaim):
            handle_health_ping(session, session.get(Job, job_id))
    with db_session() as session:
        assert session.scalar(select(func.count()).select_from(HealthPingRecord)) == 0


@pytest.mark.parametrize("failure", [None, "retry", "exception"])
def test_old_worker_does_not_borrow_new_token_even_with_same_worker_name(job_database, failure):
    with db_session() as session:
        job_id = create_job(session, job_type="reclaim", idempotency_key="reclaim").id
    next_token = []

    def handler(session, job):
        expire(job.id)
        with db_session() as other:
            next_token.append(claim_next_job(other, worker_id="same", lease_seconds=30).claim_token)
        if failure == "retry":
            raise RetryableJobError("rate_limited")
        if failure == "exception":
            raise RuntimeError("synthetic private message")

    registry.register_handler("reclaim", handler)
    with patch("littleinfinity.jobs.worker._start_lease_heartbeat"):
        result = run_once(worker_id="same")
    assert result in {"lost_claim", "not_marked_done"}
    with db_session() as session:
        current = session.get(Job, job_id)
        assert current.status == "running"
        assert current.claim_token == next_token[0]


def test_retryable_exception_code_cannot_leak_arbitrary_text(job_database, caplog):
    secret = "SYNTHETIC_SECRET_IN_ERROR_CODE"

    def handler(session, job):
        raise RetryableJobError(secret, secret)

    registry.register_handler("retry", handler)
    with db_session() as session:
        job_id = create_job(session, job_type="retry", idempotency_key="retry").id
    with patch("littleinfinity.jobs.worker._start_lease_heartbeat"):
        assert run_once(worker_id="worker") == "retryable"
    with db_session() as session:
        job = session.get(Job, job_id)
        assert job.last_error_code == "retryable"
        assert job.last_error_detail is None
    assert secret not in caplog.text


def test_missing_token_cannot_mutate_claimed_job(job_database):
    with db_session() as session:
        create_job(session, job_type="jobs.health_ping", idempotency_key="missing-token")
        job = claim_next_job(session, worker_id="worker", lease_seconds=30)
        job_id, token = job.id, job.claim_token
    for transition in [mark_job_done, mark_job_failed, mark_job_retryable, renew_job_lease]:
        with db_session() as session:
            kwargs = dict(worker_id="worker")
            if transition in (mark_job_failed, mark_job_retryable):
                kwargs["error_code"] = "retry"
            if transition is renew_job_lease:
                kwargs["lease_seconds"] = 30
            assert transition(session, job_id, **kwargs) is None
    with db_session() as session:
        current = session.get(Job, job_id)
        assert current.status == "running" and current.claim_token == token


def test_cancel_does_not_mutate_job_completed_after_stale_read(job_database):
    with db_session() as session:
        job = create_job(session, job_type="jobs.health_ping", idempotency_key="cancel-race")
        claim_next_job(session, worker_id="worker", lease_seconds=30)
        job_id = job.id
    with db_session() as stale:
        snapshot = stale.get(Job, job_id)
        with db_session() as current:
            active = current.get(Job, job_id)
            mark_job_done(current, job_id, worker_id="worker", claim_token=active.claim_token)
        result = mark_cancel_requested(stale, snapshot)
        assert result.status == "done"
        assert result.cancel_requested_at is None


def test_expired_exhausted_job_does_not_hide_later_runnable_job(job_database):
    with db_session() as session:
        first = create_job(session, job_type="first", idempotency_key="first", max_attempts=1)
        claim_next_job(session, worker_id="old", lease_seconds=30)
        first_id = first.id
        second_id = create_job(session, job_type="second", idempotency_key="second").id
    expire(first_id)
    with db_session() as session:
        claimed = claim_next_job(session, worker_id="new", lease_seconds=30)
        assert claimed is not None and claimed.id == second_id
        assert session.get(Job, first_id).status == "failed"


def test_service_error_code_cannot_retain_arbitrary_text(job_database):
    with db_session() as session:
        job_id = create_job(session, job_type="test", idempotency_key="safe-code").id
        failed = mark_job_failed(session, job_id, error_code="SYNTHETIC_SECRET_CODE")
        assert failed.last_error_code == "unknown_error"


def test_pending_job_cannot_be_marked_done_without_execution(job_database):
    with db_session() as session:
        job = create_job(session, job_type="test", idempotency_key="no-fake-completion")
        assert mark_job_done(session, job.id) is None
        assert job.status == "pending"
