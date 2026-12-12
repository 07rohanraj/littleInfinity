from __future__ import annotations

import io
import os
import unittest
from contextlib import redirect_stdout
from tempfile import TemporaryDirectory

from littleinfinity.jobs.worker import main
from littleinfinity.storage.database import get_engine, reset_engine_for_tests
from littleinfinity.storage.models import Base


class WorkerMainRunOnceNoJobTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = TemporaryDirectory()
        os.environ["LI_DATABASE_URL"] = f"sqlite:///{self.temp_dir.name}/test.db"
        os.environ["LI_TEST_DATABASE"] = "1"
        os.environ["LI_WORKER_RUN_ONCE"] = "1"
        reset_engine_for_tests()
        Base.metadata.create_all(get_engine())

    def tearDown(self) -> None:
        reset_engine_for_tests()
        for name in ("LI_DATABASE_URL", "LI_TEST_DATABASE", "LI_WORKER_RUN_ONCE"):
            os.environ.pop(name, None)
        self.temp_dir.cleanup()

    def test_main_run_once_no_job(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            main()
        self.assertIn("no_job", buf.getvalue())
