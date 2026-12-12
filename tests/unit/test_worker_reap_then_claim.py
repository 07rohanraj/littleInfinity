from __future__ import annotations

import os
import unittest
from tempfile import TemporaryDirectory

from littleinfinity.jobs import registry
from littleinfinity.jobs.service import create_job, get_job, mark_cancel_requested
from littleinfinity.jobs.worker import run_once
from littleinfinity.storage.database import db_session, get_engine, reset_engine_for_tests
from littleinfinity.storage.models import Base


class ReapThenClaimTests(unittest.TestCase):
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

    def test_run_once_reaps_cancel_pending_then_processes_next_job(self) -> None:
        calls = {"n": 0}

        def handler(session, job):
            calls["n"] += 1

        registry.register_handler("ok.job", handler)
        with db_session() as session:
            cancelled = create_job(session, job_type="ok.job", idempotency_key="k-cancelled")
            mark_cancel_requested(session, cancelled)
            cancelled_id = cancelled.id
            runnable = create_job(session, job_type="ok.job", idempotency_key="k-runnable")
            runnable_id = runnable.id
        result = run_once(worker_id="w1", lease_seconds=30)
        self.assertEqual(result, "done")
        self.assertEqual(calls["n"], 1)
        with db_session() as session:
            c = get_job(session, cancelled_id)
            r = get_job(session, runnable_id)
            assert c is not None and r is not None
            self.assertEqual(c.status, "failed")
            self.assertEqual(c.last_error_code, "cancel_requested")
            self.assertEqual(r.status, "done")
