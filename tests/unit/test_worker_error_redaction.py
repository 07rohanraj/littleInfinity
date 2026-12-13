from __future__ import annotations

import os
import unittest
from tempfile import TemporaryDirectory

from fastapi.testclient import TestClient

from littleinfinity.api.app import create_app
from littleinfinity.api.security import hash_passphrase
from littleinfinity.jobs import registry
from littleinfinity.jobs.service import create_job, get_job
from littleinfinity.jobs.worker import run_once
from littleinfinity.storage.database import db_session, reset_engine_for_tests
from littleinfinity.storage.models import Base


class WorkerErrorRedactionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = TemporaryDirectory()
        os.environ["LI_DATABASE_URL"] = f"sqlite:///{self.temp_dir.name}/test.db"
        os.environ["LI_TEST_DATABASE"] = "1"
        os.environ["LI_JOBS_API_ENABLED"] = "1"
        os.environ["LI_OWNER_PASSPHRASE_HASH"] = hash_passphrase("testpassphrase")
        reset_engine_for_tests()
        with db_session() as session:
            Base.metadata.create_all(session.get_bind())
        if hasattr(registry, "_HANDLERS"):
            registry._HANDLERS.clear()  # type: ignore[attr-defined]

    def tearDown(self) -> None:
        reset_engine_for_tests()
        for name in ("LI_DATABASE_URL", "LI_TEST_DATABASE", "LI_JOBS_API_ENABLED", "LI_OWNER_PASSPHRASE_HASH"):
            os.environ.pop(name, None)
        self.temp_dir.cleanup()
        if hasattr(registry, "_HANDLERS"):
            registry._HANDLERS.clear()  # type: ignore[attr-defined]

    def test_exception_secret_marker_not_persisted_or_returned(self) -> None:
        secret = "SYNTH_SECRET_MARKER_12345"

        def handler(session, job):  # noqa: ANN001
            raise RuntimeError(f"boom {secret}")

        registry.register_handler("leak.test", handler)
        with db_session() as session:
            job = create_job(session, job_type="leak.test", idempotency_key="k-leak", max_attempts=1)
            job_id = job.id

        with self.assertLogs("littleinfinity.jobs.worker", level="ERROR") as cm:
            result = run_once(worker_id="w-redact", lease_seconds=30)
        self.assertEqual(result, "failed")
        joined = "\n".join(cm.output)
        self.assertNotIn(secret, joined)
        self.assertNotIn("boom", joined)
        self.assertIn("error_type=RuntimeError", joined)

        with db_session() as session:
            failed = get_job(session, job_id)
            assert failed is not None
            self.assertEqual(failed.status, "failed")
            self.assertEqual(failed.last_error_code, "handler_exception")
            self.assertIsNone(failed.last_error_detail)

        client = TestClient(create_app(), base_url="http://127.0.0.1")
        login = client.post("/api/v1/session", json={"passphrase": "testpassphrase"})
        self.assertEqual(login.status_code, 200)
        resp = client.get("/api/v1/jobs")
        self.assertEqual(resp.status_code, 200)
        body = resp.text
        self.assertNotIn(secret, body)
        self.assertNotIn("boom", body)


if __name__ == "__main__":
    unittest.main()
