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
from littleinfinity.storage.models import Base, HealthPingRecord
from sqlalchemy import select


class WorkerMainRunOnceHealthPingTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = TemporaryDirectory()
        os.environ["LI_DATABASE_URL"] = f"sqlite:///{self.temp_dir.name}/test.db"
        os.environ["LI_TEST_DATABASE"] = "1"
        os.environ["LI_WORKER_RUN_ONCE"] = "1"
        os.environ["LI_ENABLE_HEALTH_PING_HANDLER"] = "1"
        reset_engine_for_tests()
        Base.metadata.create_all(get_engine())
        if hasattr(registry, "_HANDLERS"):
            registry._HANDLERS.clear()  # type: ignore[attr-defined]

    def tearDown(self) -> None:
        if hasattr(registry, "_HANDLERS"):
            registry._HANDLERS.clear()  # type: ignore[attr-defined]
        reset_engine_for_tests()
        for name in (
            "LI_DATABASE_URL",
            "LI_TEST_DATABASE",
            "LI_WORKER_RUN_ONCE",
            "LI_ENABLE_HEALTH_PING_HANDLER",
        ):
            os.environ.pop(name, None)
        self.temp_dir.cleanup()

    def test_main_run_once_registers_and_runs_health_ping(self) -> None:
        with db_session() as session:
            job = create_job(session, job_type="jobs.health_ping", idempotency_key="k-hp-once")
            job_id = job.id
        buf = io.StringIO()
        with redirect_stdout(buf):
            main()
        self.assertIn("done", buf.getvalue())
        with db_session() as session:
            row = get_job(session, job_id)
            assert row is not None
            self.assertEqual(row.status, "done")
            pings = session.execute(select(HealthPingRecord).where(HealthPingRecord.job_id == job_id)).scalars().all()
            self.assertEqual(len(pings), 1)
