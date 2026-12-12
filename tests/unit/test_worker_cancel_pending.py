from __future__ import annotations

import os
import unittest
from tempfile import TemporaryDirectory

from littleinfinity.jobs import registry
from littleinfinity.jobs.service import create_job, get_job, mark_cancel_requested
from littleinfinity.jobs.worker import run_once
from littleinfinity.storage.database import db_session, get_engine, reset_engine_for_tests
from littleinfinity.storage.models import Base


class WorkerCancelPendingTests(unittest.TestCase):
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

    def test_run_once_terminalizes_pending_cancel_requested_without_handler(self) -> None:
        calls = {"n": 0}

        def handler(session, job):
            calls["n"] += 1

        registry.register_handler("cancel.pending", handler)
        with db_session() as session:
            job = create_job(session, job_type="cancel.pending", idempotency_key="k-cancel-pending-run")
            mark_cancel_requested(session, job)
            job_id = job.id
        result = run_once(worker_id="w1", lease_seconds=30)
        self.assertEqual(result, "cancelled")
        self.assertEqual(calls["n"], 0)
        with db_session() as session:
            job2 = get_job(session, job_id)
            assert job2 is not None
            self.assertEqual(job2.status, "failed")
            self.assertEqual(job2.last_error_code, "cancel_requested")
