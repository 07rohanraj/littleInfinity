from __future__ import annotations

import os
import unittest
from tempfile import TemporaryDirectory

from littleinfinity.jobs.service import create_job, get_job, mark_job_failed, mark_job_retryable
from littleinfinity.storage.database import db_session, get_engine, reset_engine_for_tests
from littleinfinity.storage.models import Base


class RetryableTerminalGuardTests(unittest.TestCase):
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

    def test_retryable_does_not_overwrite_failed(self) -> None:
        with db_session() as session:
            job = create_job(session, job_type="t", idempotency_key="k-failed-retry")
            job_id = job.id
            mark_job_failed(session, job_id, error_code="boom")
        with db_session() as session:
            out = mark_job_retryable(session, job_id, error_code="temp")
            assert out is not None
            self.assertEqual(out.status, "failed")
            self.assertEqual(out.last_error_code, "boom")
