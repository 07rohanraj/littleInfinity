from __future__ import annotations

import os
import unittest
from tempfile import TemporaryDirectory

from littleinfinity.jobs import registry
from littleinfinity.jobs.service import create_job, get_job
from littleinfinity.jobs.worker import run_worker_forever
from littleinfinity.storage.database import db_session, get_engine, reset_engine_for_tests
from littleinfinity.storage.models import Base


class WorkerRunForeverMaxJobsTests(unittest.TestCase):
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

    def test_run_worker_forever_exits_after_max_jobs(self) -> None:
        def handler(session, job):
            return None

        registry.register_handler("loop.ok", handler)
        with db_session() as session:
            ids = []
            for i in range(3):
                j = create_job(session, job_type="loop.ok", idempotency_key=f"k-loop-{i}")
                ids.append(j.id)
        run_worker_forever(poll_interval_seconds=0.01, max_jobs=2)
        with db_session() as session:
            statuses = [get_job(session, jid).status for jid in ids]  # type: ignore[union-attr]
            self.assertEqual(sorted(statuses), ["done", "done", "pending"])
