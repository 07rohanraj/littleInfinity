from __future__ import annotations

import os
import unittest

from littleinfinity.jobs.worker import _exit_when_idle, _lease_seconds, _max_jobs, _poll_seconds


class WorkerEnvConfigTests(unittest.TestCase):
    def tearDown(self) -> None:
        for name in ("LI_JOB_LEASE_SECONDS", "LI_WORKER_POLL_SECONDS", "LI_WORKER_MAX_JOBS", "LI_WORKER_EXIT_WHEN_IDLE"):
            os.environ.pop(name, None)

    def test_lease_seconds_defaults_and_bounds(self) -> None:
        os.environ.pop("LI_JOB_LEASE_SECONDS", None)
        self.assertEqual(_lease_seconds(), 300)
        os.environ["LI_JOB_LEASE_SECONDS"] = "90"
        self.assertEqual(_lease_seconds(), 90)
        os.environ["LI_JOB_LEASE_SECONDS"] = "bad"
        self.assertEqual(_lease_seconds(), 300)

    def test_poll_seconds_defaults_and_bounds(self) -> None:
        os.environ.pop("LI_WORKER_POLL_SECONDS", None)
        self.assertEqual(_poll_seconds(), 2.0)
        os.environ["LI_WORKER_POLL_SECONDS"] = "0"
        self.assertEqual(_poll_seconds(), 0.1)
        os.environ["LI_WORKER_POLL_SECONDS"] = "1.5"
        self.assertEqual(_poll_seconds(), 1.5)
        os.environ["LI_WORKER_POLL_SECONDS"] = "bad"
        self.assertEqual(_poll_seconds(), 2.0)
    def test_max_jobs_defaults_and_bounds(self) -> None:
        os.environ.pop("LI_WORKER_MAX_JOBS", None)
        self.assertEqual(_max_jobs(), 0)
        os.environ["LI_WORKER_MAX_JOBS"] = "-1"
        self.assertEqual(_max_jobs(), 0)
        os.environ["LI_WORKER_MAX_JOBS"] = "3"
        self.assertEqual(_max_jobs(), 3)
        os.environ["LI_WORKER_MAX_JOBS"] = "bad"
        self.assertEqual(_max_jobs(), 0)
    def test_exit_when_idle_env(self) -> None:
        os.environ.pop("LI_WORKER_EXIT_WHEN_IDLE", None)
        self.assertFalse(_exit_when_idle())
        os.environ["LI_WORKER_EXIT_WHEN_IDLE"] = "1"
        self.assertTrue(_exit_when_idle())
        os.environ["LI_WORKER_EXIT_WHEN_IDLE"] = "0"
        self.assertFalse(_exit_when_idle())
