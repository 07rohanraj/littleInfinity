"""Unit test: jobs.health_ping handler via worker.run_once (synthetic SQLite)."""
from __future__ import annotations

import os
import unittest
from tempfile import TemporaryDirectory

from littleinfinity.jobs import registry
from littleinfinity.jobs.handlers.health_ping import handle_health_ping
from littleinfinity.jobs.service import create_job, get_job
from littleinfinity.jobs.worker import run_once
from littleinfinity.storage.database import get_engine, reset_engine_for_tests
from littleinfinity.storage.models import Base, HealthPingRecord
from sqlalchemy import select


class HealthPingWorkerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = TemporaryDirectory()
        os.environ["LI_DATABASE_URL"] = f"sqlite:///{self.temp_dir.name}/test.db"
        os.environ["LI_TEST_DATABASE"] = "1"
        reset_engine_for_tests()
        Base.metadata.create_all(get_engine())
        if hasattr(registry, "_HANDLERS"):
            registry._HANDLERS.clear()  # type: ignore[attr-defined]
        registry.register_handler("jobs.health_ping", handle_health_ping)

    def tearDown(self) -> None:
        if hasattr(registry, "_HANDLERS"):
            registry._HANDLERS.clear()  # type: ignore[attr-defined]
        reset_engine_for_tests()
        for name in ("LI_DATABASE_URL", "LI_TEST_DATABASE"):
            os.environ.pop(name, None)
        self.temp_dir.cleanup()

    def test_health_ping_runs_once_and_records(self) -> None:
        from littleinfinity.storage.database import db_session

        with db_session() as session:
            job = create_job(session, job_type="jobs.health_ping", idempotency_key="hp-1")
        status = run_once(worker_id="wtest")
        self.assertEqual(status, "done")
        with db_session() as session:
            j = get_job(session, job.id)
            self.assertIsNotNone(j)
            assert j is not None
            self.assertEqual(j.status, "done")
            rows = session.execute(select(HealthPingRecord).where(HealthPingRecord.job_id == job.id)).scalars().all()
            self.assertEqual(len(rows), 1)


if __name__ == "__main__":
    unittest.main()
