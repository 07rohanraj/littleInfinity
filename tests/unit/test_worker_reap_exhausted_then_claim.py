from __future__ import annotations

import os
import unittest
from tempfile import TemporaryDirectory

from littleinfinity.jobs import registry
from littleinfinity.jobs.service import claim_next_job, create_job, get_job, mark_job_retryable
from littleinfinity.jobs.worker import run_once
from littleinfinity.storage.database import db_session, get_engine, reset_engine_for_tests
from littleinfinity.storage.models import Base


class ReapExhaustedThenClaimTests(unittest.TestCase):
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

    def test_run_once_reaps_exhausted_then_processes_next_job(self) -> None:
        calls = {"n": 0}

        def handler(session, job):
            calls["n"] += 1

        registry.register_handler("ok.job", handler)
        with db_session() as session:
            # create an exhausted pending zombie (defensive case)
            exhausted = create_job(session, job_type="ok.job", idempotency_key="k-exhausted", max_attempts=1)
            exhausted.attempts = 1
            exhausted.status = "pending"
            session.add(exhausted)
            session.commit()
            exhausted_id = exhausted.id
            runnable = create_job(session, job_type="ok.job", idempotency_key="k-runnable2")
            runnable_id = runnable.id

        result = run_once(worker_id="w1", lease_seconds=30)
        self.assertEqual(result, "done")
        self.assertEqual(calls["n"], 1)
        with db_session() as session:
            e = get_job(session, exhausted_id)
            r = get_job(session, runnable_id)
            assert e is not None and r is not None
            self.assertEqual(e.status, "failed")
            self.assertEqual(e.last_error_code, "max_attempts_exhausted")
            self.assertEqual(r.status, "done")
