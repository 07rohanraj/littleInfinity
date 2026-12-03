from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "demo_synthetic_read.py"
FIXTURE = ROOT / "tests" / "fixtures" / "synthetic" / "minimal_bundle.json"


class SyntheticReadDemoTests(unittest.TestCase):
    def run_demo(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_demo_links_evidence_and_shows_timeline(self) -> None:
        result = self.run_demo()
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertTrue(payload["synthetic_demo"])
        self.assertEqual(payload["semantic_search"], "unavailable")
        self.assertTrue(FIXTURE.is_file())

        hits = payload["search_hits"]
        self.assertTrue(hits)
        hit = hits[0]
        self.assertTrue(hit["evidence_ids"])
        self.assertTrue(hit["excerpts"])
        excerpt = hit["excerpts"][0]
        self.assertIn(excerpt["evidence_id"], hit["evidence_ids"])
        self.assertEqual(excerpt["source_id"], hit["source_id"])
        self.assertEqual(excerpt["source_record_id"], hit["source_record_id"])
        self.assertTrue(excerpt["text"])
        self.assertTrue(excerpt["source_selector"])

        groups = payload["timeline_groups"]
        self.assertTrue(groups)
        self.assertTrue(groups[0]["key"])
        self.assertTrue(groups[0]["entries"])
        self.assertIn("2026-01-15", {group["key"] for group in groups})

        self.assertNotIn("rec_synth_excluded_001", result.stdout)
        self.assertNotIn("ev_synth_excluded_001", result.stdout)
        self.assertNotIn("Synthetic excluded phrase should never appear.", result.stdout)

    def test_filters_and_invalid_values(self) -> None:
        filtered = self.run_demo(
            "watercolor",
            "--source",
            "src_synth_note",
            "--date",
            "2026-01-15",
            "--author",
            "user",
        )
        self.assertEqual(filtered.returncode, 0, filtered.stderr)
        payload = json.loads(filtered.stdout)
        self.assertEqual(
            tuple(hit["record_id"] for hit in payload["search_hits"]),
            ("rec_synth_note_001",),
        )

        for args in (
            ("--source", "src_unknown"),
            ("--date", "2026-99-99"),
            ("--author", "unknown"),
        ):
            invalid = self.run_demo(*args)
            self.assertNotEqual(invalid.returncode, 0)
            self.assertTrue(invalid.stderr.strip())


if __name__ == "__main__":
    unittest.main()
