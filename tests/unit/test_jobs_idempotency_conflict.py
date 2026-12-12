from __future__ import annotations

import os
import unittest
from tempfile import TemporaryDirectory

from littleinfinity.jobs.service import IdempotencyConflict, create_job
from littleinfinity.storage.database import db_session, get_engine, reset_engine_for_tests
from littleinfinity.storage.models import Base


class IdempotencyConflictTests(unittest.TestCase):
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

    def test_same_idempotency_key_different_payload_conflicts(self) -> None:
        with db_session() as session:
            create_job(session, job_type="a", idempotency_key="k1", max_attempts=3)
        with db_session() as session:
            with self.assertRaises(IdempotencyConflict):
                create_job(session, job_type="b", idempotency_key="k1", max_attempts=3)

    def test_same_idempotency_key_same_payload_returns_existing(self) -> None:
        with db_session() as session:
            j1 = create_job(session, job_type="a", idempotency_key="k2", max_attempts=3)
        with db_session() as session:
            j2 = create_job(session, job_type="a", idempotency_key="k2", max_attempts=3)
            self.assertEqual(j1.id, j2.id)
