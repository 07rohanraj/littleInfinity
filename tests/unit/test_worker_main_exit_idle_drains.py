from __future__ import annotations

import os
import unittest
from tempfile import TemporaryDirectory

from littleinfinity.jobs import registry
from littleinfinity.jobs.service import create_job, get_job
from littleinfinity.jobs.worker import main
from littleinfinity.storage.database import db_session, get_engine, reset_engine_for_tests
from littleinfinity.storage.models import Base


class WorkerMainExitIdleDrainsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = TemporaryDirectory()
        os.environ["LI_DATABASE_URL"] = f"sqlite:///{self.temp_dir.name}/test.db"
        os.environ["LI_TEST_DATABASE"] = "1"
        os.environ["LI_WORKER_EXIT_WHEN_IDLE"] = "1"
        os.environ["LI_WORKER_POLL_SECONDS"] = "0.01"
        reset_engine_for_tests()
        Base.metadata.create_all(get_engine())
        if hasattr(registry, "_HANDLERS"):
            registry._HANDLERS.clear()  # type: ignore[attr-defined]

    def tearDown(self) -> None:
        if hasattr(registry, "_HANDLERS"):
            registry._HANDLERS.clear()  # type: ignore[attr-defined]
        reset_engine_for_tests()
        for name in ("LI_DATABASE_URL", "LI_TEST_DATABASE", "LI_WORKER_EXIT_WHEN_IDLE", "LI_WORKER_POLL_SECONDS"):
            os.environ.pop(name, None)
        self.temp_dir.cleanup()

    def test_main_exit_when_idle_drains_jobs_then_exits(self) -> None:
        def handler(session, job):
            return None

        registry.register_handler("drain.ok", handler)
        with db_session() as session:
            ids = [create_job(session, job_type="drain.ok", idempotency_key=f"k-{i}").id for i in range(2)]
        main()
        with db_session() as session:
            self.assertEqual([get_job(session, i).status for i in ids], ["done", "done"])  # type: ignore[union-attr]
