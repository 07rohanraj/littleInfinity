"""Safety checks for the API while durable job processing is incomplete."""
from __future__ import annotations

import os
import unittest
from tempfile import TemporaryDirectory

from fastapi.testclient import TestClient
from sqlalchemy import inspect

from littleinfinity.api.app import create_app
from littleinfinity.api.security import hash_passphrase
from littleinfinity.storage.database import get_engine, reset_engine_for_tests
from littleinfinity.storage.models import Base


class JobsApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = TemporaryDirectory()
        os.environ["LI_DATABASE_URL"] = f"sqlite:///{self.temp_dir.name}/test.db"
        os.environ["LI_TEST_DATABASE"] = "1"
        os.environ["LI_OWNER_PASSPHRASE_HASH"] = hash_passphrase("testpassphrase")
        reset_engine_for_tests()

    def tearDown(self) -> None:
        reset_engine_for_tests()
        for name in ("LI_DATABASE_URL", "LI_TEST_DATABASE", "LI_OWNER_PASSPHRASE_HASH"):
            os.environ.pop(name, None)
        self.temp_dir.cleanup()

    def test_startup_rejects_unmigrated_database_without_creating_tables(self) -> None:
        engine = get_engine()
        with self.assertRaisesRegex(RuntimeError, "run Alembic migrations"):
            with TestClient(create_app(), base_url="http://127.0.0.1"):
                pass
        self.assertFalse(inspect(engine).has_table("jobs"))

    def test_job_create_requires_auth_and_csrf_then_reports_unavailable(self) -> None:
        Base.metadata.create_all(get_engine())  # Explicit synthetic test setup only.
        with TestClient(create_app(), base_url="http://127.0.0.1") as client:
            payload = {"job_type": "test", "idempotency_key": "one"}
            self.assertEqual(client.post("/api/v1/jobs", json=payload).status_code, 401)
            login = client.post("/api/v1/session", json={"passphrase": "testpassphrase"})
            self.assertEqual(login.status_code, 200)
            self.assertEqual(client.post("/api/v1/jobs", json=payload).status_code, 403)
            response = client.post(
                "/api/v1/jobs", json=payload, headers={"X-LI-CSRF": login.json()["csrf_token"]}
            )
            self.assertEqual(response.status_code, 503)
            self.assertEqual(response.json()["detail"], "Job processing is not available")
            self.assertEqual(client.get("/api/v1/jobs").json()["items"], [])

    def test_no_dev_job_completion_route(self) -> None:
        Base.metadata.create_all(get_engine())
        with TestClient(create_app(), base_url="http://127.0.0.1") as client:
            self.assertEqual(client.post("/api/v1/dev/jobs/process-one").status_code, 404)


if __name__ == "__main__":
    unittest.main()
