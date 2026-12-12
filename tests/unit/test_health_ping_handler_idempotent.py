from __future__ import annotations

import os
import unittest
from tempfile import TemporaryDirectory

from sqlalchemy import select

from littleinfinity.jobs.handlers.health_ping import handle_health_ping
from littleinfinity.jobs.service import claim_next_job, create_job
from littleinfinity.storage.database import db_session, get_engine, reset_engine_for_tests
from littleinfinity.storage.models import Base, HealthPingRecord


class HealthPingIdempotentTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = TemporaryDirectory()
        os.environ["LI_DATABASE_URL"] = f"sqlite:///{self.temp_dir.name}/test.db"
        os.environ["LI_TEST_DATABASE"] = "1"
        reset_engine_for_tests()
        Base.metadata.create_all(get_engine())

    def tearDown(self) -> None:
        reset_engine_for_tests()
        for name in ("LI_DATABASE_URL", "LI_TEST_DATABASE"):
            os.environ.pop(name, None)
        self.temp_dir.cleanup()

    def test_health_ping_handler_is_idempotent_per_job(self) -> None:
        with db_session() as session:
            job = create_job(session, job_type="jobs.health_ping", idempotency_key="hp-idem")
            job_id = job.id
            claim_next_job(session, worker_id="test", lease_seconds=300)
        with db_session() as session:
            job = session.get(type(job), job_id)
            assert job is not None
            handle_health_ping(session, job)
        with db_session() as session:
            job = session.get(type(job), job_id)
            assert job is not None
            handle_health_ping(session, job)
        with db_session() as session:
            rows = session.execute(select(HealthPingRecord).where(HealthPingRecord.job_id == job_id)).scalars().all()
            self.assertEqual(len(rows), 1)
