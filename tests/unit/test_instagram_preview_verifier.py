from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend" / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from littleinfinity.ingestion.instagram_preview_verifier import (  # noqa: E402
    PreviewVerificationError,
    verify_preview_outputs,
)
import instagram_export_preview as cli  # noqa: E402

FIXTURES = ROOT / "tests" / "fixtures" / "synthetic" / "instagram"
VERIFY_SCRIPT = ROOT / "scripts" / "verify_instagram_preview.py"
FORBIDDEN_VALUES = (
    "https://",
    "http://",
    "example.invalid",
    "Fixture Owner",
    "Fixture Board",
    "Creator Alpha",
    "Creator Bravo",
    "Synthetic creator caption",
    "Synthetic title",
    "Synthetic incoming context for attribution review.",
    "Synthetic owner comment with enough text for review.",
    "Synthetic reel comment.",
    "Synthetic media owner.",
)


class InstagramPreviewVerifierTests(unittest.TestCase):
    def write_preview(self, fixture: str) -> Path:
        temporary = tempfile.TemporaryDirectory(
            prefix="littleinfinity-verify-preview-"
        )
        self.addCleanup(temporary.cleanup)
        destination = Path(temporary.name) / "preview"
        cli.write_preview_outputs(FIXTURES / fixture, destination)
        return destination

    def read_json(self, path: Path) -> dict[str, Any]:
        return json.loads(path.read_text(encoding="utf-8"))

    def write_json(self, path: Path, value: dict[str, Any]) -> None:
        path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")

    def mutate_json(
        self, path: Path, mutate: Callable[[dict[str, Any]], None]
    ) -> None:
        value = self.read_json(path)
        mutate(value)
        self.write_json(path, value)

    def read_outcomes(self, path: Path) -> list[dict[str, Any]]:
        return [
            json.loads(line)
            for line in path.read_text(encoding="utf-8").splitlines()
            if line
        ]

    def write_outcomes(self, path: Path, outcomes: list[dict[str, Any]]) -> None:
        path.write_text(
            "".join(
                json.dumps(outcome, separators=(",", ":")) + "\n"
                for outcome in outcomes
            ),
            encoding="utf-8",
        )

    def assert_rejected(self, destination: Path, code: str) -> None:
        with self.assertRaises(PreviewVerificationError) as raised:
            verify_preview_outputs(destination)
        self.assertEqual(raised.exception.code, code)

    def assert_redacted(self, serialized: str) -> None:
        for value in FORBIDDEN_VALUES:
            self.assertNotIn(value, serialized)

    def test_valid_preview_core_verifies_without_import_claim(self) -> None:
        destination = self.write_preview("preview_core")
        report = verify_preview_outputs(destination)
        serialized = json.dumps(report)

        self.assertEqual(report["status"], "verified")
        self.assertEqual(report["artifact_kind"], "read_only_preview")
        self.assertEqual(report["phase"], "read_only_preview_verification")
        self.assertEqual(report["counts"]["selected_files"], 8)
        self.assertGreater(report["counts"]["attempted_outcomes"], 0)
        self.assertNotIn("vault_import", serialized)
        self.assert_redacted(serialized)

    def test_unavailable_selected_file_with_null_counts_verifies(self) -> None:
        destination = self.write_preview("preview_absent_likes")
        report = verify_preview_outputs(destination)
        reconciliation = self.read_json(destination / "reconciliation.json")

        self.assertEqual(report["status"], "verified")
        self.assertEqual(report["counts"]["unavailable_file_outcomes"], 1)
        self.assertIsNone(reconciliation["candidate_counts"]["post_liked_candidates"])
        self.assertIsNone(
            reconciliation["categories"]["liked_posts"]["ledgers"]["top_level"][
                "attempted"
            ]
        )

    def test_missing_outcome_line_is_rejected(self) -> None:
        destination = self.write_preview("preview_core")
        path = destination / "outcomes.jsonl"
        outcomes = self.read_outcomes(path)
        self.write_outcomes(path, outcomes[1:])
        self.assert_rejected(destination, "outcome_count_mismatch")

    def test_media_preview_verifies(self) -> None:
        destination = self.write_preview("preview_media_paths")
        report = verify_preview_outputs(destination)
        self.assertEqual(report["status"], "verified")
        self.assertEqual(report["counts"]["selected_files"], 9)

    def test_altered_outcome_checksum_reference_is_rejected(self) -> None:
        destination = self.write_preview("preview_core")
        path = destination / "outcomes.jsonl"
        outcomes = self.read_outcomes(path)
        target = next(
            outcome
            for outcome in outcomes
            if outcome["source_sha256_ref"] is not None
        )
        target["source_sha256_ref"] = "FILE-999999.source_sha256"
        self.write_outcomes(path, outcomes)
        self.assert_rejected(destination, "outcome_checksum_ref_mismatch")

    def test_altered_outcome_disposition_is_rejected(self) -> None:
        destination = self.write_preview("preview_core")
        path = destination / "outcomes.jsonl"
        outcomes = self.read_outcomes(path)
        target = next(
            outcome
            for outcome in outcomes
            if outcome["outcome"] == "attempted"
            and outcome["terminal_disposition"] == "eligible"
        )
        target["terminal_disposition"] = "failed"
        target["reason_code"] = "tampered"
        self.write_outcomes(path, outcomes)
        self.assert_rejected(destination, "ledger_mismatch")

    def test_mismatched_manifest_checksum_is_rejected(self) -> None:
        destination = self.write_preview("preview_core")

        def mutate(manifest: dict[str, Any]) -> None:
            entry = next(
                item
                for item in manifest["files"]
                if item["checksum_status"] == "computed"
            )
            entry["source_sha256"] = "sha256:not-a-hex-digest"

        self.mutate_json(destination / "manifest.json", mutate)
        self.assert_rejected(destination, "manifest_checksum_mismatch")

    def test_incorrect_ledger_count_is_rejected(self) -> None:
        destination = self.write_preview("preview_core")

        def mutate(reconciliation: dict[str, Any]) -> None:
            ledger = reconciliation["categories"]["saved_posts"]["ledgers"][
                "top_level"
            ]
            ledger["attempted"] += 1

        self.mutate_json(destination / "reconciliation.json", mutate)
        self.assert_rejected(destination, "ledger_mismatch")

    def test_altered_candidate_count_is_rejected(self) -> None:
        destination = self.write_preview("preview_core")

        def mutate(reconciliation: dict[str, Any]) -> None:
            reconciliation["candidate_counts"]["post_saved_candidates"] += 1

        self.mutate_json(destination / "reconciliation.json", mutate)
        self.assert_rejected(destination, "candidate_count_mismatch")

    def test_altered_warning_count_is_rejected(self) -> None:
        destination = self.write_preview("preview_core")

        def mutate(reconciliation: dict[str, Any]) -> None:
            warning = next(iter(reconciliation["warning_counts"]))
            reconciliation["warning_counts"][warning] += 1

        self.mutate_json(destination / "reconciliation.json", mutate)
        self.assert_rejected(destination, "warning_count_mismatch")

    def test_unavailable_zero_disguise_is_rejected(self) -> None:
        destination = self.write_preview("preview_absent_likes")

        def mutate(reconciliation: dict[str, Any]) -> None:
            ledger = reconciliation["categories"]["liked_posts"]["ledgers"][
                "top_level"
            ]
            for key in ("attempted", "eligible", "intentionally_skipped", "failed"):
                ledger[key] = 0
            ledger["balanced"] = True

        self.mutate_json(destination / "reconciliation.json", mutate)
        self.assert_rejected(destination, "unavailable_count_not_null")

    def test_missing_artifact_is_rejected(self) -> None:
        destination = self.write_preview("preview_core")
        (destination / "outcomes.jsonl").unlink()
        self.assert_rejected(destination, "artifact_missing")

    def test_completion_marker_is_rejected(self) -> None:
        destination = self.write_preview("preview_core")
        (destination / "COMPLETE.json").write_text("{}\n", encoding="utf-8")
        self.assert_rejected(destination, "completion_marker_present")

    def test_cli_accepts_valid_preview_and_rejects_redacted(self) -> None:
        valid = self.write_preview("preview_core")
        accepted = subprocess.run(
            [sys.executable, str(VERIFY_SCRIPT), str(valid)],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(accepted.returncode, 0, accepted.stderr)
        self.assertEqual(json.loads(accepted.stdout)["status"], "verified")

        invalid = self.write_preview("preview_absent_likes")

        def mutate(reconciliation: dict[str, Any]) -> None:
            ledger = reconciliation["categories"]["liked_posts"]["ledgers"][
                "top_level"
            ]
            for key in ("attempted", "eligible", "intentionally_skipped", "failed"):
                ledger[key] = 0
            ledger["balanced"] = True

        self.mutate_json(invalid / "reconciliation.json", mutate)
        rejected = subprocess.run(
            [sys.executable, str(VERIFY_SCRIPT), str(invalid)],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(rejected.returncode, 2)
        self.assertEqual(rejected.stdout, "")
        self.assertEqual(
            json.loads(rejected.stderr),
            {
                "status": "rejected",
                "artifact_kind": "read_only_preview",
                "code": "unavailable_count_not_null",
            },
        )
        self.assertNotIn(str(invalid), rejected.stderr)


if __name__ == "__main__":
    unittest.main()
