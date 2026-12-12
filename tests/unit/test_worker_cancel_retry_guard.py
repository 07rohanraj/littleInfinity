from __future__ import annotations

import os
import unittest
from tempfile import TemporaryDirectory

from littleinfinity.jobs import registry
from littleinfinity.jobs.errors import RetryableJobError
from littleinfinity.jobs.service import create_job, get_job, mark_cancel_requested
from littleinfinity.jobs.worker import run_once
from littleinfinity.storage.database import db_session, get_engine, reset_engine_for_tests
from littleinfinity.storage.models import Base


class WorkerSafetyTests(unittest.TestCase):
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

    def test_cancel_requested_job_not_executed(self) -> None:
        calls = {"n": 0}

        def handler(session, job):
            calls["n"] += 1

        name = "test.cancel.guard"
        registry.register_handler(name, handler)
        with db_session() as session:
            job = create_job(session, job_type=name, idempotency_key="k-cancel")
            mark_cancel_requested(session, job)
            job_id = job.id
        result = run_once(worker_id="t", lease_seconds=30)
        self.assertEqual(result, "cancelled")
        self.assertEqual(calls["n"], 0)
        with db_session() as session:
            job2 = get_job(session, job_id)
            assert job2 is not None
            self.assertEqual(job2.status, "failed")
            self.assertEqual(job2.last_error_code, "cancel_requested")

    def test_retryable_exhaustion_marks_failed(self) -> None:
        def handler(session, job):
            raise RetryableJobError("temp")

        name = "test.retry.exhaust"
        registry.register_handler(name, handler)
        with db_session() as session:
            job = create_job(session, job_type=name, idempotency_key="k-exhaust", max_attempts=1)
            job_id = job.id
        r1 = run_once(worker_id="t", lease_seconds=30)
        self.assertEqual(r1, "failed")
        with db_session() as session:
            job2 = get_job(session, job_id)
            assert job2 is not None
            self.assertEqual(job2.status, "failed")
            self.assertEqual(job2.last_error_code, "temp")


if __name__ == "__main__":
    unittest.main()
