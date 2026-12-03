from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from typing import Any
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend" / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from littleinfinity.ingestion.adapters.instagram_json import (  # noqa: E402
    PARSER_VERSION,
    WRITER_POLICY_VERSION,
    preview_export,
)
from littleinfinity.ingestion.adapters.instagram_outcome_sink import (  # noqa: E402
    DEFAULT_MAX_MEDIA_REFS_PER_MESSAGE,
    DEFAULT_MAX_MESSAGE_ROWS_PER_PART,
    DEFAULT_MAX_SELECTED_ROWS,
    DiscardOutcomeSink,
    FileOutcomeSink,
    MediaReferenceLimitExceeded,
    RowLimitExceeded,
)
from littleinfinity.ingestion.instagram_preview_bundle import (  # noqa: E402
    BUNDLE_ARTIFACTS,
    BUNDLE_MARKER,
    BUNDLE_MARKER_VERSION,
    BUNDLE_WRITER_POLICY_VERSION,
)
import instagram_export_preview as cli  # noqa: E402

FIXTURES = ROOT / "tests" / "fixtures" / "synthetic" / "instagram"
SCRIPT = ROOT / "scripts" / "instagram_export_preview.py"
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
    "Synthetic owner note with a long enough sentence for the thirty character check.",
    "Synthetic incoming context for attribution review.",
    "Synthetic owner comment with enough text for review.",
    "Synthetic reel comment.",
    "Synthetic comment with an invalid time type.",
    "Synthetic valid comment text.",
    "Synthetic media owner.",
    "Synthetic evidence comment.",
)


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [
        json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line
    ]


def seed_old_targets(destination: Path) -> dict[str, str]:
    destination.mkdir(parents=True, exist_ok=True)
    contents = {name: f"old:{name}" for name in cli.PRIVATE_FILENAMES}
    for name, text in contents.items():
        (destination / name).write_text(text, encoding="utf-8")
    return contents


class InstagramOutcomeSinkTests(unittest.TestCase):
    def assert_redacted(self, serialized: str) -> None:
        for value in FORBIDDEN_VALUES:
            self.assertNotIn(value, serialized)

    def assert_old_targets_intact(
        self, destination: Path, contents: dict[str, str]
    ) -> None:
        self.assertEqual(
            {path.name for path in destination.iterdir()}, set(cli.PRIVATE_FILENAMES)
        )
        for name, text in contents.items():
            self.assertEqual((destination / name).read_text(encoding="utf-8"), text)
        self.assertEqual(list(destination.glob(".instagram-preview-*.tmp")), [])

    def test_collector_and_file_sink_are_redacted_and_balanced(self) -> None:
        with tempfile.TemporaryDirectory(prefix="littleinfinity-sink-parity-") as tmp:
            jsonl_path = Path(tmp) / "outcomes.jsonl"
            with jsonl_path.open("w", encoding="utf-8") as stream:
                sink = FileOutcomeSink(stream)
                sink_result = preview_export(
                    FIXTURES / "preview_core", outcome_sink=sink
                )
                sink.finish()
            collector_result = preview_export(FIXTURES / "preview_core")
            jsonl_text = jsonl_path.read_text(encoding="utf-8")
            file_outcomes = read_jsonl(jsonl_path)

        self.assertEqual(file_outcomes, collector_result[5])
        self.assertEqual(len(jsonl_text.splitlines()), len(collector_result[5]))
        self.assertEqual(sink_result[5], [])
        self.assertEqual(
            sink_result[6]["warning_counts"], collector_result[6]["warning_counts"]
        )
        self.assertEqual(
            sink_result[6]["outcome_counts"], collector_result[6]["outcome_counts"]
        )
        self.assertEqual(
            sink_result[6]["parser_version"], PARSER_VERSION
        )
        self.assertEqual(
            sink_result[6]["policy_versions"]["writer"], WRITER_POLICY_VERSION
        )
        self.assert_redacted(jsonl_text)

    def test_discard_sink_keeps_counters_without_outcomes(self) -> None:
        sink = DiscardOutcomeSink()
        result = preview_export(FIXTURES / "preview_core", outcome_sink=sink)
        collector = preview_export(FIXTURES / "preview_core")
        self.assertEqual(result[5], [])
        self.assertEqual(result[6]["warning_counts"], collector[6]["warning_counts"])
        self.assertEqual(result[6]["outcome_counts"], collector[6]["outcome_counts"])
        self.assertEqual(sink.selected_rows, len(collector[5]))

    def test_cli_writes_versioned_generation_and_marker_last(self) -> None:
        with tempfile.TemporaryDirectory(prefix="littleinfinity-sink-cli-") as tmp:
            destination = Path(tmp) / "private"
            result = subprocess.run(
                [
                    sys.executable, str(SCRIPT), str(FIXTURES / "preview_core"),
                    "--private-output-dir", str(destination),
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            generations = sorted((destination / "generations").iterdir())
            self.assertEqual(len(generations), 1)
            generation = generations[0]
            self.assertEqual(
                {path.name for path in generation.iterdir()},
                {*BUNDLE_ARTIFACTS, BUNDLE_MARKER},
            )
            outcomes_text = (generation / "outcomes.jsonl").read_text(
                encoding="utf-8"
            )
            reconciliation = json.loads(
                (generation / "reconciliation.json").read_text(encoding="utf-8")
            )
            marker = json.loads(
                (generation / BUNDLE_MARKER).read_text(encoding="utf-8")
            )
            expected_count = len(preview_export(FIXTURES / "preview_core")[5])
            self.assertEqual(len(outcomes_text.splitlines()), expected_count)
            self.assertEqual(reconciliation["phase"], "selected_rows_partial")
            self.assertEqual(
                reconciliation["policy_versions"]["writer"],
                BUNDLE_WRITER_POLICY_VERSION,
            )
            self.assertEqual(
                reconciliation["completion_marker"], BUNDLE_MARKER_VERSION
            )
            self.assertEqual(set(marker["artifacts"]), set(BUNDLE_ARTIFACTS))
            self.assertEqual(marker["generation"], generation.name)
            self.assertEqual(list(destination.glob(".staging/*")), [])
            self.assert_redacted(result.stdout)
            self.assert_redacted(outcomes_text)

    def test_cli_without_private_directory_writes_no_files(self) -> None:
        with tempfile.TemporaryDirectory(prefix="littleinfinity-no-output-") as tmp:
            cwd = Path(tmp)
            result = subprocess.run(
                [sys.executable, str(SCRIPT), str(FIXTURES / "preview_core")],
                cwd=cwd,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(list(cwd.iterdir()), [])
            self.assert_redacted(result.stdout)

    def test_row_limit_failures_keep_old_targets_and_remove_temps(self) -> None:
        failures = (
            {"max_message_rows_per_part": 2},
            {"max_selected_rows": 2},
        )
        for limits in failures:
            with self.subTest(limits=limits):
                with tempfile.TemporaryDirectory(prefix="littleinfinity-row-limit-") as tmp:
                    destination = Path(tmp) / "private"
                    contents = seed_old_targets(destination)
                    with self.assertRaises(RowLimitExceeded) as raised:
                        cli.write_preview_outputs(
                            FIXTURES / "preview_core", destination, **limits
                        )
                    self.assertEqual(raised.exception.code, "row_limit_reached")
                    self.assert_old_targets_intact(destination, contents)

    def test_media_ref_limit_keeps_old_targets_and_removes_temps(self) -> None:
        with tempfile.TemporaryDirectory(prefix="littleinfinity-media-limit-") as tmp:
            destination = Path(tmp) / "private"
            contents = seed_old_targets(destination)
            with self.assertRaises(MediaReferenceLimitExceeded) as raised:
                cli.write_preview_outputs(
                    FIXTURES / "preview_media_paths",
                    destination,
                    max_media_refs_per_message=2,
                )
            self.assertEqual(raised.exception.code, "media_ref_limit_reached")
            self.assert_old_targets_intact(destination, contents)

    def test_staging_failure_keeps_old_targets_and_removes_temps(self) -> None:
        with tempfile.TemporaryDirectory(prefix="littleinfinity-stage-failure-") as tmp:
            destination = Path(tmp) / "private"
            contents = seed_old_targets(destination)
            with self.assertRaises(OSError):
                cli.write_preview_outputs(
                    FIXTURES / "preview_core", destination, fail_after_stage=True
                )
            self.assert_old_targets_intact(destination, contents)

    def test_cli_row_limit_error_is_fixed_and_redacted(self) -> None:
        for exception, expected_code in (
            (RowLimitExceeded(), "row_limit_reached"),
            (MediaReferenceLimitExceeded(), "media_ref_limit_reached"),
        ):
            with self.subTest(code=expected_code):
                stderr = StringIO()
                stdout = StringIO()
                with patch.object(cli, "preview_export", side_effect=exception), \
                        patch.object(sys, "argv", [str(SCRIPT), str(FIXTURES / "preview_core")]):
                    with redirect_stderr(stderr), redirect_stdout(stdout):
                        with self.assertRaises(SystemExit) as raised:
                            cli.main()
                self.assertEqual(raised.exception.code, 2)
                self.assertEqual(
                    json.loads(stderr.getvalue()),
                    {"status": "error", "code": expected_code},
                )
                self.assertEqual(stdout.getvalue(), "")

    def test_sink_defaults_match_scaling_decision(self) -> None:
        sink = DiscardOutcomeSink()
        self.assertEqual(sink.max_message_rows_per_part, DEFAULT_MAX_MESSAGE_ROWS_PER_PART)
        self.assertEqual(sink.max_selected_rows, DEFAULT_MAX_SELECTED_ROWS)
        self.assertEqual(DEFAULT_MAX_MESSAGE_ROWS_PER_PART, 25_000)
        self.assertEqual(DEFAULT_MAX_SELECTED_ROWS, 250_000)
        self.assertEqual(DEFAULT_MAX_MEDIA_REFS_PER_MESSAGE, 1_000)


if __name__ == "__main__":
    unittest.main()
