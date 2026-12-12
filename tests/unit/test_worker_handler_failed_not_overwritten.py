from __future__ import annotations

from littleinfinity.storage.models import Job

import os
import unittest
from tempfile import TemporaryDirectory

from littleinfinity.jobs import registry
from littleinfinity.jobs.service import create_job, get_job, mark_job_failed
from littleinfinity.jobs.worker import run_once
from littleinfinity.storage.database import db_session, get_engine, reset_engine_for_tests
from littleinfinity.storage.models import Base


class WorkerHandlerMarksFailedTests(unittest.TestCase):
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

    def test_handler_failed_not_overwritten_by_done(self) -> None:
        def handler(session, job):
            mark_job_failed(session, job.id, error_code="handler_failed", claim_token=session.get(Job, job.id).claim_token)
        registry.register_handler("h.fail", handler)
        with db_session() as session:
            job = create_job(session, job_type="h.fail", idempotency_key="k-hf")
            job_id = job.id
        result = run_once(worker_id="w1", lease_seconds=30)
        with db_session() as session:
            row = get_job(session, job_id)
            assert row is not None
            self.assertEqual(row.status, "failed")
            self.assertEqual(row.last_error_code, "handler_failed")
        self.assertNotEqual(result, "done")
