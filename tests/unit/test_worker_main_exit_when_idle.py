from __future__ import annotations

import os
import unittest
from tempfile import TemporaryDirectory

from littleinfinity.jobs.worker import main
from littleinfinity.storage.database import get_engine, reset_engine_for_tests
from littleinfinity.storage.models import Base


class WorkerMainExitWhenIdleTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = TemporaryDirectory()
        os.environ["LI_DATABASE_URL"] = f"sqlite:///{self.temp_dir.name}/test.db"
        os.environ["LI_TEST_DATABASE"] = "1"
        os.environ["LI_WORKER_EXIT_WHEN_IDLE"] = "1"
        os.environ["LI_WORKER_POLL_SECONDS"] = "0.01"
        reset_engine_for_tests()
        Base.metadata.create_all(get_engine())

    def tearDown(self) -> None:
        reset_engine_for_tests()
        for name in ("LI_DATABASE_URL", "LI_TEST_DATABASE", "LI_WORKER_EXIT_WHEN_IDLE", "LI_WORKER_POLL_SECONDS"):
            os.environ.pop(name, None)
        self.temp_dir.cleanup()

    def test_main_exits_when_idle(self) -> None:
        main()  # should return promptly when no jobs
