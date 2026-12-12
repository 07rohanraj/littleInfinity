from __future__ import annotations

import os
import unittest

from littleinfinity.jobs import registry
from littleinfinity.jobs.worker import register_configured_handlers


class WorkerHandlerOptInTests(unittest.TestCase):
    def setUp(self) -> None:
        if hasattr(registry, "_HANDLERS"):
            registry._HANDLERS.clear()  # type: ignore[attr-defined]
        os.environ.pop("LI_ENABLE_HEALTH_PING_HANDLER", None)

    def tearDown(self) -> None:
        os.environ.pop("LI_ENABLE_HEALTH_PING_HANDLER", None)
        if hasattr(registry, "_HANDLERS"):
            registry._HANDLERS.clear()  # type: ignore[attr-defined]

    def test_health_ping_not_registered_by_default(self) -> None:
        register_configured_handlers()
        self.assertNotIn("jobs.health_ping", registry.registered_job_types())

    def test_health_ping_registered_only_when_enabled(self) -> None:
        os.environ["LI_ENABLE_HEALTH_PING_HANDLER"] = "1"
        register_configured_handlers()
        self.assertIn("jobs.health_ping", registry.registered_job_types())
