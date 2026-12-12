from __future__ import annotations

import os
import unittest
from tempfile import TemporaryDirectory

from sqlalchemy.exc import IntegrityError

from littleinfinity.jobs.service import IdempotencyConflict, create_job
from littleinfinity.storage.database import db_session, get_engine, get_session_factory, reset_engine_for_tests
from littleinfinity.storage.models import Base


class CreateJobRaceTests(unittest.TestCase):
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

    def test_integrity_error_race_conflicts_on_different_payload(self) -> None:
        with db_session() as session:
            create_job(session, job_type="t", idempotency_key="k-race")
        Session = get_session_factory()
        with Session() as session:
            def boom():
                raise IntegrityError("insert", {}, Exception("dup"))

            session.commit = boom  # type: ignore[method-assign]
            with self.assertRaises(IdempotencyConflict):
                create_job(session, job_type="t2", idempotency_key="k-race")

    def test_integrity_error_race_returns_existing_for_same_payload(self) -> None:
        with db_session() as session:
            existing = create_job(session, job_type="t", idempotency_key="k-race2", max_attempts=3)
        Session = get_session_factory()
        with Session() as session:
            def boom():
                raise IntegrityError("insert", {}, Exception("dup"))

            session.commit = boom  # type: ignore[method-assign]
            got = create_job(session, job_type="t", idempotency_key="k-race2", max_attempts=3)
        self.assertEqual(got.id, existing.id)


if __name__ == "__main__":
    unittest.main()
