from __future__ import annotations

import os
import unittest
from tempfile import TemporaryDirectory

from littleinfinity.jobs.service import claim_next_job, create_job, mark_job_done, renew_job_lease
from littleinfinity.storage.database import db_session, reset_engine_for_tests
from littleinfinity.storage.models import Base


class ClaimTokenFencingTests(unittest.TestCase):
    def test_stale_claim_token_cannot_renew_or_mark_done(self) -> None:
        with TemporaryDirectory() as td:
            os.environ["LI_TEST_DATABASE"] = "1"
            os.environ["LI_DATABASE_URL"] = f"sqlite:///{td}/t.db"
            reset_engine_for_tests()
            try:
                with db_session() as session:
                    Base.metadata.create_all(session.get_bind())
                    create_job(session, job_type="health_ping", idempotency_key="k1", max_attempts=1)
                with db_session() as session:
                    claimed = claim_next_job(session, worker_id="w1", lease_seconds=300)
                    assert claimed is not None
                    assert claimed.claim_token
                    job_id = claimed.id
                    token = claimed.claim_token

                with db_session() as session:
                    assert renew_job_lease(session, job_id, worker_id="w1", claim_token="wrong", lease_seconds=300) is None
                with db_session() as session:
                    assert mark_job_done(session, job_id, worker_id="w1", claim_token="wrong") is None

                with db_session() as session:
                    assert renew_job_lease(session, job_id, worker_id="w1", claim_token=token, lease_seconds=300) is not None
                    done2 = mark_job_done(session, job_id, worker_id="w1", claim_token=token)
                    assert done2 is not None
                    assert done2.status == "done"
                    assert done2.claim_token is None
            finally:
                reset_engine_for_tests()
                os.environ.pop("LI_TEST_DATABASE", None)
                os.environ.pop("LI_DATABASE_URL", None)
