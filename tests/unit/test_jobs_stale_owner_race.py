from __future__ import annotations

import os
import unittest
from datetime import datetime, timedelta, timezone
from tempfile import TemporaryDirectory

from littleinfinity.jobs.service import (
    claim_next_job,
    create_job,
    mark_job_done,
    mark_job_failed,
    mark_job_retryable,
    renew_job_lease,
)
from littleinfinity.storage.database import db_session, reset_engine_for_tests
from littleinfinity.storage.models import Base, Job


class StaleOwnerRaceTests(unittest.TestCase):
    def _setup(self, td: str) -> None:
        os.environ["LI_TEST_DATABASE"] = "1"
        os.environ["LI_DATABASE_URL"] = f"sqlite:///{td}/t.db"
        reset_engine_for_tests()

    def _teardown(self) -> None:
        reset_engine_for_tests()
        os.environ.pop("LI_TEST_DATABASE", None)
        os.environ.pop("LI_DATABASE_URL", None)

    def _expire_running(self, session, job_id: str) -> None:
        job = session.get(Job, job_id)
        assert job is not None
        job.lease_expires_at = datetime.now(timezone.utc) - timedelta(seconds=5)
        session.add(job)
        session.commit()

    def test_a_expired_b_reclaimed_a_late_heartbeat_rejected(self) -> None:
        with TemporaryDirectory() as td:
            self._setup(td)
            try:
                with db_session() as session:
                    Base.metadata.create_all(session.get_bind())
                    create_job(session, job_type="health_ping", idempotency_key="k-hb", max_attempts=3)
                with db_session() as session:
                    a = claim_next_job(session, worker_id="worker-a", lease_seconds=30)
                    assert a is not None
                    job_id, a_token = a.id, a.claim_token
                with db_session() as session:
                    self._expire_running(session, job_id)
                with db_session() as session:
                    b = claim_next_job(session, worker_id="worker-b", lease_seconds=30)
                    assert b is not None
                    assert b.claimed_by == "worker-b"
                    b_token = b.claim_token
                with db_session() as session:
                    assert renew_job_lease(session, job_id, worker_id="worker-a", claim_token=a_token, lease_seconds=30) is None
                with db_session() as session:
                    job = session.get(Job, job_id)
                    assert job is not None
                    assert job.claimed_by == "worker-b"
                    assert job.claim_token == b_token
                    assert job.status == "running"
            finally:
                self._teardown()

    def test_a_expired_b_reclaimed_a_late_completion_rejected(self) -> None:
        with TemporaryDirectory() as td:
            self._setup(td)
            try:
                with db_session() as session:
                    Base.metadata.create_all(session.get_bind())
                    create_job(session, job_type="health_ping", idempotency_key="k-done", max_attempts=3)
                with db_session() as session:
                    a = claim_next_job(session, worker_id="worker-a", lease_seconds=30)
                    assert a is not None
                    job_id, a_token = a.id, a.claim_token
                with db_session() as session:
                    self._expire_running(session, job_id)
                with db_session() as session:
                    b = claim_next_job(session, worker_id="worker-b", lease_seconds=30)
                    assert b is not None
                    b_token = b.claim_token
                with db_session() as session:
                    assert mark_job_done(session, job_id, worker_id="worker-a", claim_token=a_token) is None
                with db_session() as session:
                    job = session.get(Job, job_id)
                    assert job is not None
                    assert job.status == "running"
                    assert job.claimed_by == "worker-b"
                    assert job.claim_token == b_token
            finally:
                self._teardown()

    def test_a_expired_b_reclaimed_a_late_failure_rejected(self) -> None:
        with TemporaryDirectory() as td:
            self._setup(td)
            try:
                with db_session() as session:
                    Base.metadata.create_all(session.get_bind())
                    create_job(session, job_type="health_ping", idempotency_key="k-fail", max_attempts=3)
                with db_session() as session:
                    a = claim_next_job(session, worker_id="worker-a", lease_seconds=30)
                    assert a is not None
                    job_id, a_token = a.id, a.claim_token
                with db_session() as session:
                    self._expire_running(session, job_id)
                with db_session() as session:
                    b = claim_next_job(session, worker_id="worker-b", lease_seconds=30)
                    assert b is not None
                    b_token = b.claim_token
                with db_session() as session:
                    assert mark_job_failed(session, job_id, error_code="handler_exception", worker_id="worker-a", claim_token=a_token) is None
                    assert mark_job_retryable(session, job_id, error_code="retry", worker_id="worker-a", claim_token=a_token) is None
                with db_session() as session:
                    job = session.get(Job, job_id)
                    assert job is not None
                    assert job.status == "running"
                    assert job.claimed_by == "worker-b"
                    assert job.claim_token == b_token
            finally:
                self._teardown()
