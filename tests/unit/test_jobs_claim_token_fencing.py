from __future__ import annotations

import os
import unittest
from datetime import datetime, timedelta, timezone
from tempfile import TemporaryDirectory

from littleinfinity.jobs.service import (
    claim_next_job,
    create_job,
    mark_job_failed,
    mark_job_retryable,
    mark_job_done,
    renew_job_lease,
)
from littleinfinity.storage.database import db_session, reset_engine_for_tests
from littleinfinity.storage.models import Base, Job


class ClaimTokenFencingTests(unittest.TestCase):
    def _setup(self, td: str) -> None:
        os.environ["LI_TEST_DATABASE"] = "1"
        os.environ["LI_DATABASE_URL"] = f"sqlite:///{td}/t.db"
        reset_engine_for_tests()

    def _teardown(self) -> None:
        reset_engine_for_tests()
        os.environ.pop("LI_TEST_DATABASE", None)
        os.environ.pop("LI_DATABASE_URL", None)

    def test_stale_claim_token_cannot_renew_or_mark_done(self) -> None:
        with TemporaryDirectory() as td:
            self._setup(td)
            try:
                with db_session() as session:
                    Base.metadata.create_all(session.get_bind())
                    create_job(session, job_type="health_ping", idempotency_key="k1", max_attempts=1)
                with db_session() as session:
                    claimed = claim_next_job(session, worker_id="w1", lease_seconds=300)
                    assert claimed is not None
                    job_id = claimed.id
                    token = claimed.claim_token
                    assert token

                with db_session() as session:
                    assert renew_job_lease(session, job_id, worker_id="w1", claim_token="wrong", lease_seconds=300) is None
                with db_session() as session:
                    assert mark_job_done(session, job_id, worker_id="w1", claim_token="wrong") is None

                with db_session() as session:
                    assert renew_job_lease(session, job_id, worker_id="w1", claim_token=token, lease_seconds=300) is not None
                    done2 = mark_job_done(session, job_id, worker_id="w1", claim_token=token)
                    assert done2 is not None
                    assert done2.status == "done"
                    assert done2.claim_token is None
            finally:
                self._teardown()

    def test_stale_worker_cannot_transition_after_reclaim(self) -> None:
        with TemporaryDirectory() as td:
            self._setup(td)
            try:
                with db_session() as session:
                    Base.metadata.create_all(session.get_bind())
                    create_job(session, job_type="health_ping", idempotency_key="k2", max_attempts=3)
                with db_session() as session:
                    first = claim_next_job(session, worker_id="w1", lease_seconds=300)
                    assert first is not None
                    job_id = first.id
                    stale_token = first.claim_token
                # expire lease so another worker can reclaim
                with db_session() as session:
                    job = session.get(Job, job_id)
                    assert job is not None
                    job.lease_expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
                    session.add(job)
                    session.commit()
                with db_session() as session:
                    second = claim_next_job(session, worker_id="w2", lease_seconds=300)
                    assert second is not None
                    assert second.claimed_by == "w2"
                    assert second.claim_token != stale_token
                    new_token = second.claim_token

                # stale worker cannot mutate
                with db_session() as session:
                    assert mark_job_retryable(session, job_id, error_code="x", worker_id="w1", claim_token=stale_token) is None
                with db_session() as session:
                    assert mark_job_failed(session, job_id, error_code="x", worker_id="w1", claim_token=stale_token) is None
                with db_session() as session:
                    assert mark_job_done(session, job_id, worker_id="w1", claim_token=stale_token) is None

                # owner with correct token can finish
                with db_session() as session:
                    done = mark_job_done(session, job_id, worker_id="w2", claim_token=new_token)
                    assert done is not None
                    assert done.status == "done"
            finally:
                self._teardown()
