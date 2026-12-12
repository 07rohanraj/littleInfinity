from __future__ import annotations

import os
import unittest
from datetime import datetime, timedelta, timezone
from tempfile import TemporaryDirectory

from sqlalchemy import select

from littleinfinity.jobs import registry
from littleinfinity.jobs.handlers.health_ping import handle_health_ping
from littleinfinity.jobs.service import claim_next_job, create_job, get_job
from littleinfinity.jobs.worker import run_once
from littleinfinity.storage.database import db_session, reset_engine_for_tests
from littleinfinity.storage.models import Base, HealthPingRecord, Job


class HealthPingCrashAfterEffectReclaimTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = TemporaryDirectory()
        os.environ["LI_DATABASE_URL"] = f"sqlite:///{self.temp_dir.name}/test.db"
        os.environ["LI_TEST_DATABASE"] = "1"
        reset_engine_for_tests()
        with db_session() as session:
            Base.metadata.create_all(session.get_bind())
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

    def test_crash_after_effect_then_reclaim_results_in_single_record_and_done(self) -> None:
        with db_session() as session:
            job = create_job(session, job_type="jobs.health_ping", idempotency_key="k-crash-effect", max_attempts=2)
            job_id = job.id

        # Simulate attempt 1: handler effect committed, but worker crashed before mark_job_done.
        with db_session() as session:
            claimed = claim_next_job(session, worker_id="w1", lease_seconds=30)
            assert claimed is not None
            claimed_job = session.get(Job, job_id)
            assert claimed_job is not None
            handle_health_ping(session, claimed_job)  # commits effect
            # crash: no mark_job_done; leave running lease expired
            claimed_job.lease_expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
            session.add(claimed_job)
            session.commit()

        # Reclaim/retry should run handler again but not duplicate effect.
        result = run_once(worker_id="w2", lease_seconds=30)
        self.assertEqual(result, "done")

        with db_session() as session:
            done = get_job(session, job_id)
            assert done is not None
            self.assertEqual(done.status, "done")
            rows = session.execute(select(HealthPingRecord).where(HealthPingRecord.job_id == job_id)).scalars().all()
            self.assertEqual(len(rows), 1)
