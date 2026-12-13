from __future__ import annotations

import os
import unittest
from tempfile import TemporaryDirectory

from fastapi.testclient import TestClient

from littleinfinity.api.app import create_app
from littleinfinity.api.security import hash_passphrase
from littleinfinity.storage.database import get_engine, reset_engine_for_tests
from littleinfinity.storage.models import Base


class JobApiEnqueueGuardTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = TemporaryDirectory()
        os.environ["LI_DATABASE_URL"] = f"sqlite:///{self.temp_dir.name}/test.db"
        os.environ["LI_TEST_DATABASE"] = "1"
        os.environ["LI_OWNER_PASSPHRASE_HASH"] = hash_passphrase("testpassphrase")
        reset_engine_for_tests()
        Base.metadata.create_all(get_engine())
        from littleinfinity.jobs import registry

        if hasattr(registry, "_HANDLERS"):
            registry._HANDLERS.clear()  # type: ignore[attr-defined]

    def tearDown(self) -> None:
        from littleinfinity.jobs import registry

        if hasattr(registry, "_HANDLERS"):
            registry._HANDLERS.clear()  # type: ignore[attr-defined]
        reset_engine_for_tests()
        for name in (
            "LI_DATABASE_URL",
            "LI_TEST_DATABASE",
            "LI_OWNER_PASSPHRASE_HASH",
            "LI_ENABLE_JOB_CREATION",
            "LI_ENABLE_HEALTH_PING_HANDLER",
        ):
            os.environ.pop(name, None)
        self.temp_dir.cleanup()

    def test_create_disabled_by_default(self) -> None:
        with TestClient(create_app(), base_url="http://127.0.0.1") as client:
            login = client.post("/api/v1/session", json={"passphrase": "testpassphrase"})
            resp = client.post(
                "/api/v1/jobs",
                json={"job_type": "jobs.health_ping", "idempotency_key": "k1"},
                headers={"X-LI-CSRF": login.json()["csrf_token"]},
            )
            self.assertEqual(resp.status_code, 503)

    def test_create_rejects_unsupported_type_when_enabled(self) -> None:
        os.environ["LI_ENABLE_JOB_CREATION"] = "1"
        with TestClient(create_app(), base_url="http://127.0.0.1") as client:
            login = client.post("/api/v1/session", json={"passphrase": "testpassphrase"})
            resp = client.post(
                "/api/v1/jobs",
                json={"job_type": "nope", "idempotency_key": "k2"},
                headers={"X-LI-CSRF": login.json()["csrf_token"]},
            )
            self.assertEqual(resp.status_code, 400)

    def test_create_allows_registered_opt_in_handler(self) -> None:
        os.environ["LI_ENABLE_JOB_CREATION"] = "1"
        os.environ["LI_ENABLE_HEALTH_PING_HANDLER"] = "1"
        with TestClient(create_app(), base_url="http://127.0.0.1") as client:
            login = client.post("/api/v1/session", json={"passphrase": "testpassphrase"})
            headers = {"X-LI-CSRF": login.json()["csrf_token"]}
            resp = client.post(
                "/api/v1/jobs",
                json={"job_type": "jobs.health_ping", "idempotency_key": "k3"},
                headers=headers,
            )
            self.assertEqual(resp.status_code, 200)
            body = resp.json()
            self.assertEqual(body["job_type"], "jobs.health_ping")
            self.assertEqual(body["status"], "pending")
            resp2 = client.post(
                "/api/v1/jobs",
                json={"job_type": "jobs.health_ping", "idempotency_key": "k3"},
                headers=headers,
            )
            self.assertEqual(resp2.status_code, 200)
            self.assertEqual(resp2.json()["job_id"], body["job_id"])
