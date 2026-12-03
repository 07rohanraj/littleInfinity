from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend" / "src"))

from littleinfinity.ingestion.instagram_preview_bundle import (  # noqa: E402
    BUNDLE_ARTIFACTS,
    BUNDLE_ARTIFACT_KIND,
    BUNDLE_MARKER,
    BUNDLE_MARKER_VERSION,
    PreviewBundleError,
    verify_preview_bundle,
    verify_preview_generation,
    write_preview_bundle,
)
from littleinfinity.ingestion.instagram_preview_verifier import (  # noqa: E402
    PreviewVerificationError,
)

FIXTURES = ROOT / "tests" / "fixtures" / "synthetic" / "instagram"
EXPORT_SCRIPT = ROOT / "scripts" / "instagram_export_preview.py"
VERIFY_SCRIPT = ROOT / "scripts" / "verify_instagram_preview.py"


class InstagramPreviewBundleTests(unittest.TestCase):
    def make_bundle(
        self,
        fixture: str = "preview_core",
        *,
        generation_id: str | None = None,
        fail_before_marker: bool = False,
    ) -> Path:
        temporary = tempfile.TemporaryDirectory(
            prefix="littleinfinity-preview-bundle-"
        )
        self.addCleanup(temporary.cleanup)
        destination = Path(temporary.name) / "private"
        write_preview_bundle(
            FIXTURES / fixture,
            destination,
            generation_id=generation_id,
            fail_before_marker=fail_before_marker,
        )
        return destination

    def generations(self, destination: Path) -> list[Path]:
        return sorted((destination / "generations").iterdir())

    def read_marker(self, generation: Path) -> dict[str, Any]:
        return json.loads((generation / BUNDLE_MARKER).read_text(encoding="utf-8"))

    def assert_rejected(self, path: Path, code: str) -> None:
        with self.assertRaises(PreviewVerificationError) as raised:
            verify_preview_bundle(path)
        self.assertEqual(raised.exception.code, code)

    def test_bundle_publishes_one_verified_generation(self) -> None:
        destination = self.make_bundle()
        generation = self.generations(destination)[0]
        marker = self.read_marker(generation)
        report = verify_preview_bundle(destination)

        self.assertEqual(
            {path.name for path in generation.iterdir()},
            {*BUNDLE_ARTIFACTS, BUNDLE_MARKER},
        )
        self.assertEqual(marker["marker_version"], BUNDLE_MARKER_VERSION)
        self.assertEqual(marker["artifact_kind"], BUNDLE_ARTIFACT_KIND)
        self.assertEqual(marker["generation"], generation.name)
        self.assertEqual(set(marker["artifacts"]), set(BUNDLE_ARTIFACTS))
        self.assertEqual(report["status"], "verified")
        self.assertEqual(report["artifact_kind"], BUNDLE_ARTIFACT_KIND)
        self.assertEqual(report["generation"], generation.name)
        self.assertEqual(report["counts"]["selected_files"], 8)

    def test_interrupted_before_marker_keeps_previous_generation(self) -> None:
        destination = self.make_bundle(
            generation_id="preview-20260101T000000000000Z-old"
        )
        old = self.generations(destination)[0]
        with self.assertRaises(OSError):
            write_preview_bundle(
                FIXTURES / "preview_core",
                destination,
                generation_id="preview-20260102T000000000000Z-new",
                fail_before_marker=True,
            )
        self.assertEqual(self.generations(destination), [old])
        self.assertEqual(verify_preview_generation(old)["status"], "verified")
        self.assertEqual(list((destination / ".staging").iterdir()), [])

    def test_old_generations_are_not_deleted_and_latest_is_verified(self) -> None:
        destination = self.make_bundle(
            generation_id="preview-20260101T000000000000Z-old"
        )
        write_preview_bundle(
            FIXTURES / "preview_media_paths",
            destination,
            generation_id="preview-20260102T000000000000Z-new",
        )
        generations = self.generations(destination)
        self.assertEqual(len(generations), 2)
        self.assertEqual(
            verify_preview_generation(generations[0])["counts"]["selected_files"],
            8,
        )
        report = verify_preview_bundle(destination)
        self.assertEqual(report["generation"], generations[1].name)
        self.assertEqual(report["counts"]["selected_files"], 9)

    def test_altered_artifact_is_rejected(self) -> None:
        destination = self.make_bundle()
        generation = self.generations(destination)[0]
        with (generation / "preview.json").open("a", encoding="utf-8") as stream:
            stream.write(" ")
        self.assert_rejected(destination, "bundle_checksum_mismatch")

    def test_missing_artifact_is_rejected(self) -> None:
        destination = self.make_bundle()
        generation = self.generations(destination)[0]
        (generation / "outcomes.jsonl").unlink()
        self.assert_rejected(destination, "bundle_artifact_missing")

    def test_missing_marker_is_rejected(self) -> None:
        destination = self.make_bundle()
        generation = self.generations(destination)[0]
        (generation / BUNDLE_MARKER).unlink()
        self.assert_rejected(destination, "bundle_marker_missing")

    def test_marker_generation_mismatch_is_rejected(self) -> None:
        destination = self.make_bundle()
        generation = self.generations(destination)[0]
        marker = self.read_marker(generation)
        marker["generation"] = "preview-other"
        (generation / BUNDLE_MARKER).write_text(
            json.dumps(marker, indent=2) + "\n",
            encoding="utf-8",
        )
        self.assert_rejected(destination, "bundle_marker_invalid")

    def test_repository_destination_requires_private_workspace(self) -> None:
        with self.assertRaises(PreviewBundleError) as raised:
            write_preview_bundle(
                FIXTURES / "preview_core",
                ROOT / "private_output_probe",
            )
        self.assertEqual(
            raised.exception.code,
            "private_output_location_not_allowed",
        )

    def test_duplicate_generation_id_is_rejected(self) -> None:
        destination = self.make_bundle(
            generation_id="preview-20260101T000000000000Z-fixed"
        )
        with self.assertRaises(PreviewBundleError) as raised:
            write_preview_bundle(
                FIXTURES / "preview_core",
                destination,
                generation_id="preview-20260101T000000000000Z-fixed",
            )
        self.assertEqual(raised.exception.code, "bundle_generation_exists")

    def test_cli_bundle_and_verifier_auto_detection(self) -> None:
        with tempfile.TemporaryDirectory(prefix="littleinfinity-bundle-cli-") as tmp:
            destination = Path(tmp) / "private"
            created = subprocess.run(
                [
                    sys.executable,
                    str(EXPORT_SCRIPT),
                    str(FIXTURES / "preview_core"),
                    "--private-output-dir",
                    str(destination),
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(created.returncode, 0, created.stderr)
            accepted = subprocess.run(
                [sys.executable, str(VERIFY_SCRIPT), str(destination)],
                cwd=ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(accepted.returncode, 0, accepted.stderr)
            self.assertEqual(
                json.loads(accepted.stdout)["artifact_kind"],
                BUNDLE_ARTIFACT_KIND,
            )
            generation = self.generations(destination)[0]
            with (generation / "preview.json").open("a", encoding="utf-8") as stream:
                stream.write(" ")
            rejected = subprocess.run(
                [sys.executable, str(VERIFY_SCRIPT), str(destination)],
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
                    "artifact_kind": BUNDLE_ARTIFACT_KIND,
                    "code": "bundle_checksum_mismatch",
                },
            )
            self.assertNotIn(str(destination), rejected.stderr)


if __name__ == "__main__":
    unittest.main()
