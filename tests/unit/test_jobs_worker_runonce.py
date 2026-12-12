"""Unit test for jobs.worker.run_once (synthetic SQLite)."""
from __future__ import annotations

import os
import unittest
from tempfile import TemporaryDirectory

from littleinfinity.jobs import registry
from littleinfinity.jobs.service import create_job, get_job
from littleinfinity.jobs.worker import run_once
from littleinfinity.storage.database import get_engine, reset_engine_for_tests
from littleinfinity.storage.models import Base


class JobsWorkerRunOnceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = TemporaryDirectory()
        os.environ["LI_DATABASE_URL"] = f"sqlite:///{self.temp_dir.name}/test.db"
        os.environ["LI_TEST_DATABASE"] = "1"
        reset_engine_for_tests()
        Base.metadata.create_all(get_engine())
        # Clear any handlers from other tests if registry is global (private; test-only reset).
        if hasattr(registry, "_HANDLERS"):
            registry._HANDLERS.clear()  # type: ignore[attr-defined]

    def tearDown(self) -> None:
        if hasattr(registry, "_HANDLERS"):
            registry._HANDLERS.clear()  # type: ignore[attr-defined]
        reset_engine_for_tests()
        for name in ("LI_DATABASE_URL", "LI_TEST_DATABASE"):
            os.environ.pop(name, None)
        self.temp_dir.cleanup()

    def test_run_once_no_job(self) -> None:
        self.assertEqual(run_once(worker_id="wtest"), "no_job")

    def test_run_once_unknown_type_fails(self) -> None:
        from littleinfinity.storage.database import db_session

        with db_session() as session:
            job = create_job(session, job_type="no.such.handler", idempotency_key="k-unknown")
            job_id = job.id
        status = run_once(worker_id="wtest")
        self.assertEqual(status, "no_handler")
        with db_session() as session:
            j = get_job(session, job_id)
            self.assertIsNotNone(j)
            assert j is not None
            self.assertEqual(j.status, "failed")
            self.assertEqual(j.last_error_code, "no_handler")

    def test_run_once_success_handler_commits_effect(self) -> None:
        from littleinfinity.storage.database import db_session

        def handler(session, job):  # noqa: ANN001
            job.checkpoint_json = {"ran": True}
            session.add(job)

        registry.register_handler("ok.handler", handler)
        with db_session() as session:
            job = create_job(session, job_type="ok.handler", idempotency_key="k-ok")
        status = run_once(worker_id="wtest")
        self.assertEqual(status, "done")
        with db_session() as session:
            j = get_job(session, job.id)
            self.assertIsNotNone(j)
            assert j is not None
            self.assertEqual(j.status, "done")
            self.assertEqual((j.checkpoint_json or {}).get("ran"), True)


if __name__ == "__main__":
    unittest.main()

