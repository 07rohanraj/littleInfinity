from __future__ import annotations

import os
import unittest
from tempfile import TemporaryDirectory

from littleinfinity.jobs.service import claim_next_job, create_job, mark_exhausted_jobs_failed, mark_job_retryable
from littleinfinity.storage.database import db_session, get_engine, reset_engine_for_tests
from littleinfinity.storage.models import Base


class ExhaustedReaperTests(unittest.TestCase):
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

    def test_reaper_marks_exhausted_pending_as_failed(self) -> None:
        # Defensive: if a pending exhausted row exists (legacy/manual), reaper cleans it up.
        with db_session() as session:
            job = create_job(session, job_type="t", idempotency_key="k-exh", max_attempts=1)
            job.attempts = 1
            job.status = "pending"
            session.add(job)
            session.commit()
            job_id = job.id
        with db_session() as session:
            n = mark_exhausted_jobs_failed(session)
            self.assertEqual(n, 1)
        with db_session() as session:
            from littleinfinity.jobs.service import get_job

            job = get_job(session, job_id)
            assert job is not None
            self.assertEqual(job.status, "failed")
            self.assertEqual(job.last_error_code, "max_attempts_exhausted")
