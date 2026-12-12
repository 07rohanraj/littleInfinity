from __future__ import annotations

import os
import unittest

from tests.integration.pg_gate_guard import UnsafeTestDatabaseTarget, assert_disposable_postgres_test_target


class PgGateGuardTests(unittest.TestCase):
    def setUp(self) -> None:
        os.environ.pop("LI_ALLOW_DESTRUCTIVE_DB_TESTS", None)

    def tearDown(self) -> None:
        os.environ.pop("LI_ALLOW_DESTRUCTIVE_DB_TESTS", None)

    def test_requires_url(self) -> None:
        with self.assertRaises(UnsafeTestDatabaseTarget):
            assert_disposable_postgres_test_target(None)

    def test_requires_postgres_url(self) -> None:
        os.environ["LI_ALLOW_DESTRUCTIVE_DB_TESTS"] = "1"
        with self.assertRaises(UnsafeTestDatabaseTarget):
            assert_disposable_postgres_test_target("sqlite:///tmp/test.db")

    def test_requires_allow_env(self) -> None:
        with self.assertRaises(UnsafeTestDatabaseTarget):
            assert_disposable_postgres_test_target("postgresql+psycopg://u:p@127.0.0.1:5432/li_test")

    def test_rejects_non_test_db_name(self) -> None:
        os.environ["LI_ALLOW_DESTRUCTIVE_DB_TESTS"] = "1"
        with self.assertRaises(UnsafeTestDatabaseTarget):
            assert_disposable_postgres_test_target("postgresql+psycopg://u:p@127.0.0.1:5432/littleinfinity")

    def test_accepts_marked_test_db_with_sentinel(self) -> None:
        os.environ["LI_ALLOW_DESTRUCTIVE_DB_TESTS"] = "1"
        url = "postgresql+psycopg://u:p@127.0.0.1:5432/littleinfinity_gate_test"
        self.assertEqual(assert_disposable_postgres_test_target(url), url)
