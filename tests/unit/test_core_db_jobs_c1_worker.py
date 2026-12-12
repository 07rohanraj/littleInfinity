"""Worker durable-job tests (not implemented yet).

Planned coverage is documented in opencode/CORE_DB_JOBS_C1_WORKER_TEST_PLAN.md.
These are skipped until a real worker + transactional claim/lease semantics exist
(without fake completion).
"""
from __future__ import annotations

import unittest


class CoreDbJobsC1WorkerTests(unittest.TestCase):
    @unittest.skip("CORE-DB-JOBS-C1: implement worker/claim semantics first; see opencode/CORE_DB_JOBS_C1_WORKER_TEST_PLAN.md")
    def test_placeholder(self) -> None:
        self.fail("not implemented")


if __name__ == "__main__":
    unittest.main()
