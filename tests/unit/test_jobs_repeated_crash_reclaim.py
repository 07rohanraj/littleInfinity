from __future__ import annotations

import os
import unittest
from datetime import datetime, timedelta, timezone
from tempfile import TemporaryDirectory

from littleinfinity.jobs.service import claim_next_job, create_job, get_job
from littleinfinity.storage.database import db_session, reset_engine_for_tests
from littleinfinity.storage.models import Base, Job


class RepeatedCrashReclaimTests(unittest.TestCase):
    def _setup(self, td: str) -> None:
        os.environ["LI_TEST_DATABASE"] = "1"
        os.environ["LI_DATABASE_URL"] = f"sqlite:///{td}/t.db"
        reset_engine_for_tests()

    def _teardown(self) -> None:
        reset_engine_for_tests()
        os.environ.pop("LI_TEST_DATABASE", None)
        os.environ.pop("LI_DATABASE_URL", None)

    def test_expired_running_reclaims_until_max_attempts_then_terminalizes(self) -> None:
        with TemporaryDirectory() as td:
            self._setup(td)
            try:
                with db_session() as session:
                    Base.metadata.create_all(session.get_bind())
                    create_job(session, job_type="health_ping", idempotency_key="k-crash", max_attempts=2)

                # attempt 1: claim then crash (leave running) and expire
                with db_session() as session:
                    j1 = claim_next_job(session, worker_id="w1", lease_seconds=30)
                    assert j1 is not None
                    assert j1.attempts == 1
                    job_id = j1.id
                with db_session() as session:
                    job = session.get(Job, job_id)
                    assert job is not None
                    job.lease_expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
                    session.add(job)
                    session.commit()

                # attempt 2: reclaim (allowed because attempts < max? after first claim attempts==1, max==2 => 1<2)
                with db_session() as session:
                    j2 = claim_next_job(session, worker_id="w2", lease_seconds=30)
                    assert j2 is not None
                    assert j2.attempts == 2
                    assert j2.status == "running"
                # crash again, expire
                with db_session() as session:
                    job = session.get(Job, job_id)
                    assert job is not None
                    job.lease_expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
                    session.add(job)
                    session.commit()

                # no third claim: exhausted expired running must be terminalized, not reclaimed
                with db_session() as session:
                    j3 = claim_next_job(session, worker_id="w3", lease_seconds=30)
                    assert j3 is None
                with db_session() as session:
                    job = get_job(session, job_id)
                    assert job is not None
                    assert job.status == "failed"
                    assert job.last_error_code == "max_attempts_exhausted"
                    assert job.claimed_by is None
                    assert job.claim_token is None
            finally:
                self._teardown()
