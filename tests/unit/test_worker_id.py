from __future__ import annotations

import os
import socket
import unittest

from littleinfinity.jobs.worker import _worker_id


class WorkerIdTests(unittest.TestCase):
    def tearDown(self) -> None:
        os.environ.pop("LI_WORKER_ID", None)

    def test_worker_id_uses_env_when_set(self) -> None:
        os.environ["LI_WORKER_ID"] = "w-env"
        self.assertEqual(_worker_id(), "w-env")

    def test_worker_id_default_is_uniqueish_per_process(self) -> None:
        os.environ.pop("LI_WORKER_ID", None)
        a = _worker_id()
        b = _worker_id()
        self.assertEqual(a, b)
        self.assertNotEqual(a, "worker-local")
        self.assertIn(str(os.getpid()), a)
        self.assertIn(socket.gethostname(), a)
