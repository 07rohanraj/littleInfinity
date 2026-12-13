from __future__ import annotations

import os
import unittest
from tempfile import TemporaryDirectory

from fastapi.testclient import TestClient

from littleinfinity.api.app import create_app
from littleinfinity.api.security import hash_passphrase
from littleinfinity.storage.database import get_engine, reset_engine_for_tests
from littleinfinity.storage.models import Base


class JobApiIdempotencyConflictTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = TemporaryDirectory()
        os.environ["LI_DATABASE_URL"] = f"sqlite:///{self.temp_dir.name}/test.db"
        os.environ["LI_TEST_DATABASE"] = "1"
        os.environ["LI_OWNER_PASSPHRASE_HASH"] = hash_passphrase("testpassphrase")
        os.environ["LI_ENABLE_JOB_CREATION"] = "1"
        os.environ["LI_ENABLE_HEALTH_PING_HANDLER"] = "1"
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
            "LI_DATABASE_URL", "LI_TEST_DATABASE", "LI_OWNER_PASSPHRASE_HASH",
            "LI_ENABLE_JOB_CREATION", "LI_ENABLE_HEALTH_PING_HANDLER",
        ):
            os.environ.pop(name, None)
        self.temp_dir.cleanup()

    def test_same_idempotency_key_different_payload_returns_409(self) -> None:
        with TestClient(create_app(), base_url="http://127.0.0.1") as client:
            login = client.post("/api/v1/session", json={"passphrase": "testpassphrase"})
            headers = {"X-LI-CSRF": login.json()["csrf_token"]}
            r1 = client.post("/api/v1/jobs", json={"job_type": "jobs.health_ping", "idempotency_key": "k1", "max_attempts": 3}, headers=headers)
            self.assertEqual(r1.status_code, 200)
            # same key but different canonical field (scope_type) should conflict
            r2 = client.post("/api/v1/jobs", json={"job_type": "jobs.health_ping", "idempotency_key": "k1", "max_attempts": 3, "scope_type": "other"}, headers=headers)
            self.assertEqual(r2.status_code, 409)
