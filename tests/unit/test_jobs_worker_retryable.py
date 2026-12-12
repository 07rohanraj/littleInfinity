"""Unit test: worker.run_once retryable path."""
from __future__ import annotations

import os
import unittest
from tempfile import TemporaryDirectory

from littleinfinity.jobs import registry
from littleinfinity.jobs.errors import RetryableJobError
from littleinfinity.jobs.service import create_job, get_job
from littleinfinity.jobs.worker import run_once
from littleinfinity.storage.database import get_engine, reset_engine_for_tests
from littleinfinity.storage.models import Base


class JobsWorkerRetryableTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = TemporaryDirectory()
        os.environ["LI_DATABASE_URL"] = f"sqlite:///{self.temp_dir.name}/test.db"
        os.environ["LI_TEST_DATABASE"] = "1"
        reset_engine_for_tests()
        Base.metadata.create_all(get_engine())
        if hasattr(registry, "_HANDLERS"):
            registry._HANDLERS.clear()  # type: ignore[attr-defined]

    def tearDown(self) -> None:
        if hasattr(registry, "_HANDLERS"):
            registry._HANDLERS.clear()  # type: ignore[attr-defined]
        reset_engine_for_tests()
        for name in ("LI_DATABASE_URL", "LI_TEST_DATABASE"):
            os.environ.pop(name, None)
        self.temp_dir.cleanup()

    def test_run_once_retryable_marks_pending(self) -> None:
        from littleinfinity.storage.database import db_session

        def handler(session, job):  # noqa: ANN001
            raise RetryableJobError("rate_limited", "try again later")

        registry.register_handler("retry.handler", handler)
        with db_session() as session:
            job = create_job(session, job_type="retry.handler", idempotency_key="r1")
        status = run_once(worker_id="wtest")
        self.assertEqual(status, "retryable")
        with db_session() as session:
            j = get_job(session, job.id)
            self.assertIsNotNone(j)
            assert j is not None
            self.assertEqual(j.status, "pending")
            self.assertEqual(j.last_error_code, "rate_limited")
            self.assertEqual(j.claimed_by, None)


if __name__ == "__main__":
    unittest.main()
