from __future__ import annotations

import os
import unittest
from tempfile import TemporaryDirectory

from sqlalchemy import select

from littleinfinity.jobs.service import create_job, mark_job_done, mark_job_failed, mark_job_retryable
from littleinfinity.storage.database import db_session, get_engine, reset_engine_for_tests
from littleinfinity.storage.models import Base, Job


class TerminalGuardTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = TemporaryDirectory()
        os.environ["LI_DATABASE_URL"] = f"sqlite:///{self.temp_dir.name}/test.db"
        os.environ["LI_TEST_DATABASE"] = "1"
        reset_engine_for_tests()
        Base.metadata.create_all(get_engine())

    def tearDown(self) -> None:
        reset_engine_for_tests()
        for name in ("LI_DATABASE_URL", "LI_TEST_DATABASE"):
            os.environ.pop(name, None)
        self.temp_dir.cleanup()

    def test_done_not_overwritten_by_failed_or_retryable(self) -> None:
        with db_session() as session:
            create_job(session, job_type="t", idempotency_key="k-term")
            job_id = session.execute(select(Job.id)).scalar_one()
        with db_session() as session:
            from littleinfinity.jobs.service import claim_next_job
            claim_next_job(session, worker_id="fixture-worker", lease_seconds=60)
            self.assertIsNotNone(mark_job_done(session, job_id, claim_token=session.get(Job, job_id).claim_token))
        with db_session() as session:
            out = mark_job_failed(session, job_id, error_code="x", claim_token=session.get(Job, job_id).claim_token)
            self.assertIsNotNone(out)
            self.assertEqual(out.status, "done")
        with db_session() as session:
            out = mark_job_retryable(session, job_id, error_code="x", claim_token=session.get(Job, job_id).claim_token)
            self.assertIsNotNone(out)
            self.assertEqual(out.status, "done")
