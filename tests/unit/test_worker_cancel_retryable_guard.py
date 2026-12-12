from __future__ import annotations

import os
import unittest
from tempfile import TemporaryDirectory

from littleinfinity.jobs import registry
from littleinfinity.jobs.errors import RetryableJobError
from littleinfinity.jobs.service import create_job, get_job
from littleinfinity.jobs.worker import run_once
from littleinfinity.storage.database import db_session, get_engine, reset_engine_for_tests
from littleinfinity.storage.models import Base


class CancelRetryableGuardTests(unittest.TestCase):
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

    def test_retryable_does_not_override_cancel_requested(self) -> None:
        def handler(session, job):
            job.cancel_requested_at = job.heartbeat_at
            session.add(job)
            session.commit()
            raise RetryableJobError("temp")

        registry.register_handler("cancel.then.retry", handler)
        with db_session() as session:
            job = create_job(session, job_type="cancel.then.retry", idempotency_key="k-cr")
            job_id = job.id
        result = run_once(worker_id="w1", lease_seconds=30)
        self.assertEqual(result, "cancelled")
        with db_session() as session:
            job2 = get_job(session, job_id)
            assert job2 is not None
            self.assertEqual(job2.status, "failed")
            self.assertEqual(job2.last_error_code, "cancel_requested")
