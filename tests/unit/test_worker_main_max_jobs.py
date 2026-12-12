from __future__ import annotations

import io
import os
import unittest
from contextlib import redirect_stdout
from tempfile import TemporaryDirectory

from littleinfinity.jobs import registry
from littleinfinity.jobs.service import create_job, get_job
from littleinfinity.jobs.worker import main
from littleinfinity.storage.database import db_session, get_engine, reset_engine_for_tests
from littleinfinity.storage.models import Base


class WorkerMainMaxJobsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = TemporaryDirectory()
        os.environ["LI_DATABASE_URL"] = f"sqlite:///{self.temp_dir.name}/test.db"
        os.environ["LI_TEST_DATABASE"] = "1"
        os.environ["LI_WORKER_MAX_JOBS"] = "1"
        os.environ["LI_WORKER_POLL_SECONDS"] = "0.1"
        reset_engine_for_tests()
        Base.metadata.create_all(get_engine())
        if hasattr(registry, "_HANDLERS"):
            registry._HANDLERS.clear()  # type: ignore[attr-defined]

    def tearDown(self) -> None:
        if hasattr(registry, "_HANDLERS"):
            registry._HANDLERS.clear()  # type: ignore[attr-defined]
        reset_engine_for_tests()
        for name in ("LI_DATABASE_URL", "LI_TEST_DATABASE", "LI_WORKER_MAX_JOBS", "LI_WORKER_POLL_SECONDS"):
            os.environ.pop(name, None)
        self.temp_dir.cleanup()

    def test_main_exits_after_max_jobs(self) -> None:
        def handler(session, job):
            return None

        registry.register_handler("max.ok", handler)
        with db_session() as session:
            j1 = create_job(session, job_type="max.ok", idempotency_key="k-max-1")
            j2 = create_job(session, job_type="max.ok", idempotency_key="k-max-2")
            j1_id, j2_id = j1.id, j2.id
        main()  # should exit after 1 processed job
        with db_session() as session:
            first = get_job(session, j1_id)
            second = get_job(session, j2_id)
            assert first is not None and second is not None
            statuses = sorted([first.status, second.status])
            self.assertEqual(statuses, ["done", "pending"])
