"""Guardrail: jobs.health_ping must not be auto-registered on import."""
from __future__ import annotations

import unittest

from littleinfinity.jobs import registry


class JobsRegistryGuardTests(unittest.TestCase):
    def setUp(self) -> None:
        if hasattr(registry, "_HANDLERS"):
            registry._HANDLERS.clear()  # type: ignore[attr-defined]

    def tearDown(self) -> None:
        if hasattr(registry, "_HANDLERS"):
            registry._HANDLERS.clear()  # type: ignore[attr-defined]

    def test_health_ping_not_registered_by_default(self) -> None:
        self.assertNotIn("jobs.health_ping", registry.registered_job_types())
        self.assertIsNone(registry.get_handler("jobs.health_ping"))

    def test_register_duplicate_raises(self) -> None:
        if hasattr(registry, "_HANDLERS"):
            registry._HANDLERS.clear()  # type: ignore[attr-defined]
        try:

            def h(session, job):  # noqa: ANN001
                return None

            registry.register_handler("t.dup", h)
            with self.assertRaises(ValueError):
                registry.register_handler("t.dup", h)
        finally:
            if hasattr(registry, "_HANDLERS"):
                registry._HANDLERS.clear()  # type: ignore[attr-defined]


if __name__ == "__main__":
    unittest.main()
