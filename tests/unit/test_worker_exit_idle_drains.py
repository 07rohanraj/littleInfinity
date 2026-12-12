from __future__ import annotations

import os
import unittest
from tempfile import TemporaryDirectory

from littleinfinity.jobs import registry
from littleinfinity.jobs.service import create_job, get_job, mark_cancel_requested
from littleinfinity.jobs.worker import run_worker_forever
from littleinfinity.storage.database import db_session, get_engine, reset_engine_for_tests
from littleinfinity.storage.models import Base


class WorkerExitWhenIdleDrainsTests(unittest.TestCase):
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

    def test_exit_when_idle_drains_cancel_pending_then_exits(self) -> None:
        def handler(session, job):
            return None

        registry.register_handler("ok.job", handler)
        with db_session() as session:
            c = create_job(session, job_type="ok.job", idempotency_key="k-cancel")
            mark_cancel_requested(session, c)
            r = create_job(session, job_type="ok.job", idempotency_key="k-run")
            cid, rid = c.id, r.id
        run_worker_forever(poll_interval_seconds=0.01, exit_when_idle=True)
        with db_session() as session:
            c2 = get_job(session, cid)
            r2 = get_job(session, rid)
            assert c2 is not None and r2 is not None
            self.assertEqual(c2.status, "failed")
            self.assertEqual(c2.last_error_code, "cancel_requested")
            self.assertEqual(r2.status, "done")
