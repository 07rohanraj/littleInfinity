"""Postgres-gated integration checks for CORE-DB-JOBS-C1.

Run only when LI_TEST_DATABASE_URL points to an explicitly disposable isolated
PostgreSQL test database and LI_ALLOW_DESTRUCTIVE_DB_TESTS=1 is set.
Uses Alembic migrations (no create_all).
"""
from __future__ import annotations

import os
import subprocess
import sys
import unittest
from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from tests.integration.pg_gate_guard import UnsafeTestDatabaseTarget, assert_disposable_postgres_test_target


ROOT = Path(__file__).resolve().parents[2]
PG_URL = os.environ.get("LI_TEST_DATABASE_URL") or os.environ.get("LI_DATABASE_URL")


def _pg_target_or_skip() -> str | None:
    if not PG_URL or not PG_URL.startswith(("postgresql://", "postgresql+psycopg://")):
        return None
    try:
        return assert_disposable_postgres_test_target(PG_URL)
    except UnsafeTestDatabaseTarget as exc:
        raise unittest.SkipTest(str(exc))


class CoreDbJobsPostgresGateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.url = _pg_target_or_skip()
        if not cls.url:
            raise unittest.SkipTest("set LI_TEST_DATABASE_URL to isolated Postgres")

    def setUp(self) -> None:
        self.url = type(self).url
        env = os.environ.copy()
        env["LI_DATABASE_URL"] = self.url
        env["LI_ALLOW_DESTRUCTIVE_DB_TESTS"] = "1"
        subprocess.run([sys.executable, "-m", "alembic", "-c", "backend/alembic.ini", "upgrade", "head"], cwd=ROOT, env=env, check=True, capture_output=True, text=True)
        self.engine = create_engine(self.url, future=True)
        self.Session = sessionmaker(bind=self.engine, future=True)

    def tearDown(self) -> None:
        env = os.environ.copy()
        env["LI_DATABASE_URL"] = self.url
        env["LI_ALLOW_DESTRUCTIVE_DB_TESTS"] = "1"
        with self.engine.begin() as conn:
            conn.execute(text("DROP SCHEMA IF EXISTS public CASCADE; CREATE SCHEMA public;"))
        self.engine.dispose()
        subprocess.run([sys.executable, "-m", "alembic", "-c", "backend/alembic.ini", "upgrade", "head"], cwd=ROOT, env=env, check=True, capture_output=True, text=True)

    def test_idempotency_unique_constraint(self) -> None:
        from littleinfinity.jobs.service import create_job

        with self.Session() as session:
            j1 = create_job(session, job_type="t", idempotency_key="pg-k1")
            j2 = create_job(session, job_type="t", idempotency_key="pg-k1")
            self.assertEqual(j1.id, j2.id)
        with self.engine.connect() as conn:
            n = conn.execute(text("select count(*) from jobs where idempotency_key='pg-k1'")).scalar_one()
            self.assertEqual(n, 1)

    def test_claim_marks_running_and_lease(self) -> None:
        from littleinfinity.jobs.service import claim_next_job, create_job

        with self.Session() as session:
            create_job(session, job_type="t", idempotency_key="pg-claim")
            claimed = claim_next_job(session, worker_id="w1", lease_seconds=30)
            self.assertIsNotNone(claimed)
            assert claimed is not None
            self.assertEqual(claimed.status, "running")
            self.assertEqual(claimed.claimed_by, "w1")
            self.assertIsNotNone(claimed.claim_token)
            self.assertIsNotNone(claimed.lease_expires_at)

    def test_migrations_upgrade_downgrade_upgrade(self) -> None:
        env = os.environ.copy()
        env["LI_DATABASE_URL"] = self.url
        subprocess.run(
            [sys.executable, "-m", "alembic", "-c", "backend/alembic.ini", "downgrade", "base"],
            cwd=ROOT,
            env=env,
            check=True,
            capture_output=True,
            text=True,
        )
        with self.engine.connect() as conn:
            tables = conn.execute(
                text("select tablename from pg_tables where schemaname='public'")
            ).scalars().all()
            self.assertNotIn("jobs", tables)
        subprocess.run(
            [sys.executable, "-m", "alembic", "-c", "backend/alembic.ini", "upgrade", "head"],
            cwd=ROOT,
            env=env,
            check=True,
            capture_output=True,
            text=True,
        )
        with self.engine.connect() as conn:
            tables = conn.execute(
                text("select tablename from pg_tables where schemaname='public'")
            ).scalars().all()
            self.assertIn("jobs", tables)

    def test_expired_lease_reclaim_and_cancel_terminalization(self) -> None:
        from datetime import datetime, timedelta, timezone

        from littleinfinity.jobs.service import claim_next_job, create_job, mark_cancel_requested

        with self.Session() as session:
            create_job(session, job_type="t", idempotency_key="pg-reclaim")
            claimed = claim_next_job(session, worker_id="w1", lease_seconds=30)
            assert claimed is not None
            claimed.lease_expires_at = datetime.now(timezone.utc) - timedelta(seconds=5)
            session.add(claimed)
            session.commit()
            mark_cancel_requested(session, claimed)
            job_id = claimed.id
        with self.Session() as session:
            reclaimed = claim_next_job(session, worker_id="w2", lease_seconds=30)
            self.assertIsNotNone(reclaimed)
            assert reclaimed is not None
            self.assertEqual(reclaimed.id, job_id)
            self.assertIsNotNone(reclaimed.cancel_requested_at)

    def test_worker_run_once_processes_health_ping_with_committed_effect(self) -> None:
        from sqlalchemy import select

        from littleinfinity.jobs import registry
        from littleinfinity.jobs.handlers.health_ping import handle_health_ping
        from littleinfinity.jobs.service import create_job, get_job
        from littleinfinity.jobs.worker import run_once
        from littleinfinity.storage.database import db_session, reset_engine_for_tests
        from littleinfinity.storage.models import HealthPingRecord

        prev_url = os.environ.get("LI_DATABASE_URL")
        prev_test = os.environ.get("LI_TEST_DATABASE")
        os.environ["LI_DATABASE_URL"] = self.url
        os.environ["LI_TEST_DATABASE"] = "1"
        reset_engine_for_tests()
        if hasattr(registry, "_HANDLERS"):
            registry._HANDLERS.clear()  # type: ignore[attr-defined]
        registry.register_handler("jobs.health_ping", handle_health_ping)
        try:
            with db_session() as session:
                job = create_job(session, job_type="jobs.health_ping", idempotency_key="pg-hp")
                job_id = job.id
            result = run_once(worker_id="pg-worker", lease_seconds=30)
            self.assertEqual(result, "done")
            with db_session() as session:
                done = get_job(session, job_id)
                self.assertIsNotNone(done)
                assert done is not None
                self.assertEqual(done.status, "done")
                rows = session.execute(
                    select(HealthPingRecord).where(HealthPingRecord.job_id == job_id)
                ).scalars().all()
                self.assertEqual(len(rows), 1)
        finally:
            if hasattr(registry, "_HANDLERS"):
                registry._HANDLERS.clear()  # type: ignore[attr-defined]
            reset_engine_for_tests()
            if prev_url is None:
                os.environ.pop("LI_DATABASE_URL", None)
            else:
                os.environ["LI_DATABASE_URL"] = prev_url
            if prev_test is None:
                os.environ.pop("LI_TEST_DATABASE", None)
            else:
                os.environ["LI_TEST_DATABASE"] = prev_test
