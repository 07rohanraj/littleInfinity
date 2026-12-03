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

from littleinfinity.ingestion.adapters.instagram_json import (
    ACTION_ROWS_POLICY_VERSION,
    INVENTORY_POLICY_VERSION,
    MEDIA_POLICY_VERSION,
    MESSAGE_ROWS_POLICY_VERSION,
    PARSER_VERSION,
    TEXT_ROWS_POLICY_VERSION,
    WRITER_POLICY_VERSION,
    _unavailable_reason,
    preview_export,
)

FIXTURES = ROOT / "tests" / "fixtures" / "synthetic" / "instagram"
FORBIDDEN_VALUES = (
    "https://",
    "http://",
    "example.invalid",
    "Synthetic creator caption",
    "Synthetic title",
    "Fixture Board",
    "Creator Alpha",
    "Creator Bravo",
    "not-a-url",
    "UNKNOWNTIME",
    "Fixture Owner",
    "Synthetic owner comment with enough text for review.",
    "Synthetic reel comment.",
    "Synthetic comment with an invalid time type.",
)


def find_outcomes(
    outcomes: list[dict[str, Any]],
    *,
    category: str,
    ledger: str | None = None,
    disposition: str | None = None,
) -> list[dict[str, Any]]:
    return [
        item for item in outcomes
        if item["category"] == category
        and (ledger is None or item["ledger"] == ledger)
        and (disposition is None or item["terminal_disposition"] == disposition)
    ]


def write_empty_text_rows(root: Path) -> None:
    profile = root / "personal_information" / "personal_information" / "personal_information.json"
    profile.parent.mkdir(parents=True, exist_ok=True)
    profile.write_text(json.dumps({"profile_user": []}), encoding="utf-8")
    post_comments = root / "your_instagram_activity" / "comments" / "post_comments_1.json"
    post_comments.parent.mkdir(parents=True, exist_ok=True)
    post_comments.write_text("[]", encoding="utf-8")
    reel_comments = root / "your_instagram_activity" / "comments" / "reels_comments.json"
    reel_comments.parent.mkdir(parents=True, exist_ok=True)
    reel_comments.write_text(
        json.dumps({"comments_reels_comments": []}), encoding="utf-8"
    )


class InstagramActionRowsTests(unittest.TestCase):
    def preview(self, root_name: str) -> tuple[Any, ...]:
        return preview_export(FIXTURES / root_name)

    def assert_redacted(self, serialized: str) -> None:
        for value in FORBIDDEN_VALUES:
            self.assertNotIn(value, serialized)

    def test_core_ledgers_and_redacted_outcomes(self) -> None:
        summary, overlap, saved_library, collection_rows, manifest, outcomes, report = self.preview(
            "preview_core"
        )

        self.assertEqual(summary["actions"]["liked"]["records"], 3)
        self.assertEqual(summary["actions"]["saved"]["records"], 3)
        self.assertEqual(summary["saved_collections"]["records"], 1)
        self.assertEqual(len(overlap), 2)
        self.assertEqual(len(saved_library), 2)
        self.assertEqual(len(collection_rows), 1)
        self.assertEqual(manifest["phase"], "inventory_only")
        self.assertEqual(summary["parser_version"], PARSER_VERSION)
        self.assertEqual(manifest["parser_version"], PARSER_VERSION)
        self.assertEqual(report["parser_version"], PARSER_VERSION)
        self.assertEqual(manifest["inventory_policy_version"], INVENTORY_POLICY_VERSION)
        self.assertEqual(report["policy_versions"], {
            "inventory": INVENTORY_POLICY_VERSION,
            "action_rows": ACTION_ROWS_POLICY_VERSION,
            "text_rows": TEXT_ROWS_POLICY_VERSION,
            "message_rows": MESSAGE_ROWS_POLICY_VERSION,
            "media": MEDIA_POLICY_VERSION,
            "writer": WRITER_POLICY_VERSION,
        })
        self.assertTrue(all(
            entry["parser_version"] == PARSER_VERSION
            and entry["policy_versions"] == {"inventory": INVENTORY_POLICY_VERSION}
            for entry in manifest["files"]
            if entry["selection"] == "selected_for_preview"
        ))

        self.assertEqual(report["phase"], "selected_rows_partial")
        self.assertEqual(report["status"], "partial")
        self.assertEqual(
            report["categories"]["liked_posts"]["ledgers"]["top_level"],
            {"attempted": 3, "eligible": 2, "intentionally_skipped": 0, "failed": 1,
             "balanced": True},
        )
        self.assertEqual(
            report["categories"]["saved_posts"]["ledgers"]["top_level"],
            {"attempted": 3, "eligible": 2, "intentionally_skipped": 0, "failed": 1,
             "balanced": True},
        )
        self.assertEqual(
            report["categories"]["saved_collections"]["ledgers"]["top_level"],
            {"attempted": 1, "eligible": 1, "intentionally_skipped": 0, "failed": 0,
             "balanced": True},
        )
        self.assertEqual(
            report["categories"]["saved_collections"]["ledgers"]["nested_media_refs"],
            {"attempted": 2, "eligible": 1, "intentionally_skipped": 0, "failed": 1,
             "balanced": True},
        )
        self.assertEqual(
            report["totals_by_ledger"]["top_level"],
            {"attempted": 20, "eligible": 18, "intentionally_skipped": 0, "failed": 2,
             "balanced": True},
        )
        self.assertEqual(
            report["totals_by_ledger"]["nested_media_refs"],
            {"attempted": 2, "eligible": 1, "intentionally_skipped": 0, "failed": 1,
             "balanced": True},
        )
        self.assertEqual(report["candidate_counts"]["post_liked_candidates"], 2)
        self.assertEqual(report["candidate_counts"]["post_saved_candidates"], 2)
        self.assertEqual(report["candidate_counts"]["collection_snapshot_candidates"], 1)
        self.assertEqual(report["candidate_counts"]["collection_membership_candidates"], 1)

        attempted = [item for item in outcomes if item["outcome"] == "attempted"]
        self.assertEqual(len(attempted), 22)
        self.assertTrue(all(
            item["parser_version"] == PARSER_VERSION
            and item["policy_version"] == (
                TEXT_ROWS_POLICY_VERSION
                if item["category"] in {"profile", "post_comments", "reel_comments"}
                else MESSAGE_ROWS_POLICY_VERSION
                if item["category"] == "messages"
                else ACTION_ROWS_POLICY_VERSION
            )
            for item in attempted
        ))
        self.assertEqual(len({item["source_row_key"] for item in attempted}), 14 + 8)
        self.assertTrue(all(item["source_row_key"].startswith("ROW-") for item in attempted))
        self.assertTrue(all(item["source_row_key_scope"] == "batch_local" for item in attempted))
        self.assertTrue(all(item["source_sha256_ref"].startswith("FILE-") for item in attempted))

        liked_failed = find_outcomes(outcomes, category="liked_posts", disposition="failed")
        self.assertEqual([item["selector"] for item in liked_failed], ["#/2"])
        self.assertEqual(liked_failed[0]["reason_code"], "invalid_post_url")
        saved_failed = find_outcomes(outcomes, category="saved_posts", disposition="failed")
        self.assertEqual([item["selector"] for item in saved_failed], ["#/2"])
        self.assertEqual(saved_failed[0]["reason_code"], "invalid_post_url")
        parent = find_outcomes(
            outcomes, category="saved_collections", ledger="top_level",
            disposition="eligible",
        )
        self.assertEqual([item["selector"] for item in parent], ["#/0"])
        nested = find_outcomes(
            outcomes, category="saved_collections", ledger="nested_media_refs"
        )
        self.assertEqual(
            [item["selector"] for item in nested],
            ["#/0/label_values/4/dict/0", "#/0/label_values/4/dict/1"],
        )
        self.assertEqual(
            [item["terminal_disposition"] for item in nested], ["eligible", "failed"]
        )
        self.assert_redacted(json.dumps(outcomes))
        self.assert_redacted(json.dumps(summary))

    def test_absent_and_wrong_shape_likes_are_unavailable_with_null_counts(self) -> None:
        for root_name, reason, status in (
            ("preview_absent_likes", "absent", "absent"),
            ("preview_unreadable_likes", "unknown_shape", "unavailable"),
        ):
            with self.subTest(root_name=root_name):
                summary, _, _, _, _, outcomes, report = self.preview(root_name)
                self.assertEqual(summary["actions"]["liked"]["status"], status)
                liked = report["categories"]["liked_posts"]
                self.assertEqual(liked["availability"], "unavailable")
                self.assertEqual(liked["unavailable_reason"], reason)
                for key in ("attempted", "eligible", "intentionally_skipped", "failed",
                            "balanced"):
                    self.assertIsNone(liked["ledgers"]["top_level"][key])
                for key in ("attempted", "eligible", "intentionally_skipped", "failed"):
                    self.assertEqual(liked["ledgers"]["nested_media_refs"][key], 0)
                self.assertTrue(liked["ledgers"]["nested_media_refs"]["balanced"])
                for key in ("attempted", "eligible", "intentionally_skipped", "failed",
                            "balanced"):
                    self.assertIsNone(report["totals_by_ledger"]["top_level"][key])
                self.assertEqual(
                    report["totals_by_ledger"]["nested_media_refs"],
                    {
                        "attempted": 2,
                        "eligible": 1,
                        "intentionally_skipped": 0,
                        "failed": 1,
                        "balanced": True,
                    },
                )
                self.assertIsNone(report["candidate_counts"]["post_liked_candidates"])
                self.assertEqual(report["status"], "incomplete")

                file_outcomes = find_outcomes(outcomes, category="liked_posts")
                self.assertEqual(len(file_outcomes), 1)
                item = file_outcomes[0]
                self.assertEqual(item["outcome"], "unavailable_file")
                self.assertEqual(item["ledger"], "top_level")
                self.assertIsNone(item["source_row_key"])
                self.assertIsNone(item["source_row_key_scope"])
                self.assertIsNone(item["selector"])
                self.assertIsNone(item["terminal_disposition"])
                self.assertEqual(item["reason_code"], reason)
                self.assertEqual(
                    item["relative_path"],
                    "your_instagram_activity/likes/liked_posts.json",
                )
                if reason == "absent":
                    self.assertIsNone(item["source_sha256_ref"])
                else:
                    self.assertTrue(item["source_sha256_ref"].startswith("FILE-"))
                self.assert_redacted(json.dumps(outcomes))

    def test_json_null_action_roots_are_unavailable(self) -> None:
        with tempfile.TemporaryDirectory(prefix="littleinfinity-null-roots-") as tmp:
            root = Path(tmp)
            activity = root / "your_instagram_activity"
            for relative in (
                Path("likes/liked_posts.json"),
                Path("saved/saved_posts.json"),
                Path("saved/saved_collections.json"),
            ):
                path = activity / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("null", encoding="utf-8")
            write_empty_text_rows(root)
            summary, _, _, _, _, outcomes, report = preview_export(root)

        for category in ("liked", "saved"):
            self.assertEqual(summary["actions"][category]["status"], "unavailable")
        self.assertEqual(summary["saved_collections"]["status"], "unavailable")
        self.assertEqual(
            set(report["unavailable_files"]),
            {"liked_posts", "saved_posts", "saved_collections"},
        )
        self.assertEqual(report["status"], "incomplete")
        file_outcomes = [item for item in outcomes if item["outcome"] == "unavailable_file"]
        self.assertEqual(len(file_outcomes), 3)
        self.assertTrue(all(item["reason_code"] == "unknown_shape" for item in file_outcomes))
        self.assertTrue(all(item["source_row_key"] is None for item in file_outcomes))
        for category in ("liked_posts", "saved_posts"):
            top_level = report["categories"][category]["ledgers"]["top_level"]
            self.assertTrue(all(value is None for value in top_level.values()))
            nested = report["categories"][category]["ledgers"]["nested_media_refs"]
            self.assertEqual(nested["attempted"], 0)
            self.assertEqual(nested["eligible"], 0)
            self.assertEqual(nested["intentionally_skipped"], 0)
            self.assertEqual(nested["failed"], 0)
            self.assertTrue(nested["balanced"])
        for ledger in ("top_level", "nested_media_refs"):
            self.assertTrue(all(
                value is None
                for value in report["categories"]["saved_collections"]["ledgers"][ledger].values()
            ))
        for ledger in ("top_level", "nested_media_refs"):
            self.assertTrue(all(
                value is None
                for value in report["totals_by_ledger"][ledger].values()
            ))

    def test_valid_post_with_invalid_action_time_is_eligible_with_unknown_time(self) -> None:
        with tempfile.TemporaryDirectory(prefix="littleinfinity-unknown-time-") as tmp:
            root = Path(tmp)
            likes = root / "your_instagram_activity" / "likes" / "liked_posts.json"
            saves = root / "your_instagram_activity" / "saved" / "saved_posts.json"
            collections = root / "your_instagram_activity" / "saved" / "saved_collections.json"
            likes.parent.mkdir(parents=True, exist_ok=True)
            saves.parent.mkdir(parents=True, exist_ok=True)
            write_empty_text_rows(root)
            row = {
                "timestamp": "not-a-time",
                "label_values": [
                    {"label": "URL", "value": "https://www.instagram.com/p/UNKNOWNTIME1/"},
                    {"label": "Caption", "value": "Synthetic caption with unknown time."},
                ],
            }
            likes.write_text(json.dumps([row]), encoding="utf-8")
            saves.write_text(json.dumps([row]), encoding="utf-8")
            collections.write_text("[]", encoding="utf-8")
            _, _, saved_library, _, _, outcomes, report = preview_export(root)

        eligible = [
            item for item in outcomes
            if item["outcome"] == "attempted"
            and item["terminal_disposition"] == "eligible"
        ]
        self.assertEqual(len(eligible), 2)
        self.assertTrue(all(item["warnings"] == ["unknown_time"] for item in eligible))
        self.assertTrue(all(item["time_status"] == "unknown" for item in eligible))
        self.assertTrue(all(item["reason_code"] is None for item in eligible))
        self.assert_redacted(json.dumps(outcomes))
        self.assertEqual(report["warning_counts"], {"unknown_time": 2})
        self.assertEqual(len(saved_library), 1)
        self.assertEqual(saved_library[0]["saved_at_seconds"], "not-a-time")
        self.assertIsNone(saved_library[0]["saved_at_utc"])
        self.assertEqual(saved_library[0]["time_status"], "unknown")
        self.assertEqual(saved_library[0]["warnings"], ["unknown_time"])

    def test_cli_writes_private_outcomes_and_reconciliation_outside_repository(self) -> None:
        with tempfile.TemporaryDirectory(prefix="littleinfinity-private-") as tmp:
            destination = Path(tmp)
            self.assertFalse(destination.resolve().is_relative_to(ROOT))
            result = subprocess.run(
                [
                    sys.executable, str(ROOT / "scripts" / "instagram_export_preview.py"),
                    str(FIXTURES / "preview_core"),
                    "--private-output-dir", str(destination),
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            generation = next((destination / "generations").iterdir())
            names = {path.name for path in generation.iterdir()}
            self.assertIn("outcomes.jsonl", names)
            self.assertIn("reconciliation.json", names)
            self.assertIn("manifest.json", names)
            self.assertIn("COMPLETE.json", names)
            outcomes_text = (generation / "outcomes.jsonl").read_text(encoding="utf-8")
            outcomes = [json.loads(line) for line in outcomes_text.splitlines() if line]
            self.assertEqual(len(outcomes), 14 + 8)
            recon = json.loads((generation / "reconciliation.json").read_text(encoding="utf-8"))
            manifest = json.loads((generation / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(recon["phase"], "selected_rows_partial")
            self.assertEqual(manifest["phase"], "inventory_only")
            self.assert_redacted(result.stdout)
            self.assert_redacted(outcomes_text)

    def test_invalid_time_and_invalid_url_is_failed_with_traceable_warning(self) -> None:
        with tempfile.TemporaryDirectory(prefix="littleinfinity-bad-time-url-") as tmp:
            root = Path(tmp)
            likes = root / "your_instagram_activity" / "likes" / "liked_posts.json"
            saves = root / "your_instagram_activity" / "saved" / "saved_posts.json"
            collections = root / "your_instagram_activity" / "saved" / "saved_collections.json"
            likes.parent.mkdir(parents=True, exist_ok=True)
            saves.parent.mkdir(parents=True, exist_ok=True)
            write_empty_text_rows(root)
            row = {
                "timestamp": "not-a-time",
                "label_values": [
                    {"label": "URL", "value": "https://example.invalid/p/BADTIMEURL/"},
                    {"label": "Caption", "value": "Synthetic caption with bad time and URL."},
                ],
            }
            likes.write_text(json.dumps([row]), encoding="utf-8")
            saves.write_text("[]", encoding="utf-8")
            collections.write_text("[]", encoding="utf-8")
            _, _, _, _, _, outcomes, report = preview_export(root)

        failed = find_outcomes(
            outcomes, category="liked_posts", ledger="top_level", disposition="failed"
        )
        self.assertEqual(len(failed), 1)
        self.assertEqual(failed[0]["selector"], "#/0")
        self.assertEqual(failed[0]["reason_code"], "invalid_post_url")
        self.assertEqual(failed[0]["warnings"], ["unknown_time"])
        self.assertEqual(failed[0]["time_status"], "unknown")
        self.assertEqual(report["warning_counts"], {"unknown_time": 1})
        self.assertEqual(
            report["categories"]["liked_posts"]["ledgers"]["top_level"],
            {"attempted": 1, "eligible": 0, "intentionally_skipped": 0, "failed": 1,
             "balanced": True},
        )
        self.assert_redacted(json.dumps(outcomes))

    def test_unavailable_reason_prefers_inventory_status_over_path_existence(self) -> None:
        with tempfile.TemporaryDirectory(prefix="littleinfinity-reason-precedence-") as tmp:
            missing = Path(tmp) / "missing.json"
            self.assertFalse(missing.exists())
            cases = (
                ({"inventory_status": "non_regular", "discovery": "discovered"}, "non_regular"),
                ({"inventory_status": "path_escape", "discovery": "discovered"}, "path_escape"),
                ({"inventory_status": "oversize", "discovery": "discovered"}, "oversize"),
                ({"inventory_status": "unavailable", "discovery": "discovered"}, "unreadable"),
                ({"inventory_status": "absent", "discovery": "expected_selected_missing"}, "absent"),
            )
            for entry, expected in cases:
                with self.subTest(entry=entry):
                    self.assertEqual(
                        _unavailable_reason(missing, ValueError("ignored"), entry),
                        expected,
                    )
            self.assertEqual(
                _unavailable_reason(missing, ValueError("ignored"), None), "absent"
            )

    def test_malformed_media_container_is_unavailable_without_fabricated_count(self) -> None:
        with tempfile.TemporaryDirectory(prefix="littleinfinity-bad-media-container-") as tmp:
            root = Path(tmp)
            likes = root / "your_instagram_activity" / "likes" / "liked_posts.json"
            saves = root / "your_instagram_activity" / "saved" / "saved_posts.json"
            collections = root / "your_instagram_activity" / "saved" / "saved_collections.json"
            likes.parent.mkdir(parents=True, exist_ok=True)
            saves.parent.mkdir(parents=True, exist_ok=True)
            write_empty_text_rows(root)
            collection_row = {
                "label_values": [
                    {"label": "Name", "value": "Fixture Board"},
                    {"label": "Update time", "timestamp_value": 1708000500},
                    {"title": "Media", "dict": {"unexpected": "shape"}},
                    {
                        "title": "Media",
                        "dict": [
                            {
                                "dict": [
                                    {"label": "URL", "value": "https://instagram.com/p/GOODMEDIA1/"}
                                ]
                            }
                        ],
                    },
                ]
            }
            likes.write_text("[]", encoding="utf-8")
            saves.write_text("[]", encoding="utf-8")
            collections.write_text(json.dumps([collection_row]), encoding="utf-8")
            _, _, _, _, _, outcomes, report = preview_export(root)

        parent = find_outcomes(
            outcomes, category="saved_collections", ledger="top_level",
            disposition="eligible",
        )
        self.assertEqual([item["selector"] for item in parent], ["#/0"])
        containers = [
            item for item in outcomes
            if item["outcome"] == "unavailable_nested_container"
        ]
        self.assertEqual(len(containers), 1)
        container = containers[0]
        self.assertEqual(container["selector"], "#/0/label_values/2")
        self.assertEqual(container["category"], "saved_collections")
        self.assertEqual(container["ledger"], "nested_media_refs")
        self.assertIsNone(container["source_row_key"])
        self.assertIsNone(container["source_row_key_scope"])
        self.assertIsNone(container["terminal_disposition"])
        self.assertEqual(container["reason_code"], "nested_container_unavailable")
        visited = find_outcomes(
            outcomes, category="saved_collections", ledger="nested_media_refs",
            disposition="eligible",
        )
        self.assertEqual(
            [item["selector"] for item in visited], ["#/0/label_values/3/dict/0"]
        )
        self.assertEqual(report["unavailable_nested_containers"], 1)
        self.assertEqual(report["nested_media_refs_coverage"], "incomplete")
        self.assertEqual(report["status"], "incomplete")
        self.assertEqual(report["outcome_counts"]["unavailable_nested_container"], 1)
        self.assertEqual(
            report["categories"]["saved_collections"]["ledgers"]["nested_media_refs"],
            {"attempted": 1, "eligible": 1, "intentionally_skipped": 0, "failed": 0,
             "balanced": True},
        )
        self.assert_redacted(json.dumps(outcomes))

    def test_parsed_empty_action_arrays_are_observed_zero(self) -> None:
        with tempfile.TemporaryDirectory(prefix="littleinfinity-empty-arrays-") as tmp:
            root = Path(tmp)
            likes = root / "your_instagram_activity" / "likes" / "liked_posts.json"
            saves = root / "your_instagram_activity" / "saved" / "saved_posts.json"
            collections = root / "your_instagram_activity" / "saved" / "saved_collections.json"
            likes.parent.mkdir(parents=True, exist_ok=True)
            saves.parent.mkdir(parents=True, exist_ok=True)
            write_empty_text_rows(root)
            likes.write_text("[]", encoding="utf-8")
            saves.write_text("[]", encoding="utf-8")
            collections.write_text("[]", encoding="utf-8")
            _, _, _, _, _, outcomes, report = preview_export(root)

        for category in ("liked_posts", "saved_posts", "saved_collections"):
            for ledger in ("top_level", "nested_media_refs"):
                self.assertEqual(
                    report["categories"][category]["ledgers"][ledger],
                    {"attempted": 0, "eligible": 0, "intentionally_skipped": 0,
                     "failed": 0, "balanced": True},
                )
        for ledger in ("top_level", "nested_media_refs"):
            self.assertEqual(
                report["totals_by_ledger"][ledger],
                {"attempted": 0, "eligible": 0, "intentionally_skipped": 0,
                 "failed": 0, "balanced": True},
            )
        self.assertEqual(report["status"], "partial")
        self.assertEqual(report["nested_media_refs_coverage"], "complete")
        self.assertEqual(report["unavailable_nested_containers"], 0)
        self.assertEqual(report["warning_counts"], {})
        self.assertEqual(outcomes, [])

    def test_selected_json_directories_are_inventoried_as_non_regular(self) -> None:
        with tempfile.TemporaryDirectory(prefix="littleinfinity-json-directories-") as tmp:
            root = Path(tmp)
            likes = root / "your_instagram_activity" / "likes" / "liked_posts.json"
            saves = root / "your_instagram_activity" / "saved" / "saved_posts.json"
            collections = root / "your_instagram_activity" / "saved" / "saved_collections.json"
            message_dir = (
                root / "your_instagram_activity" / "messages" / "thread"
                / "message_1.json"
            )
            likes.mkdir(parents=True)
            (likes / "child.txt").write_text("synthetic child", encoding="utf-8")
            saves.parent.mkdir(parents=True)
            write_empty_text_rows(root)
            saves.write_text("[]", encoding="utf-8")
            collections.write_text("[]", encoding="utf-8")
            message_dir.mkdir(parents=True)
            (message_dir / "child.txt").write_text("synthetic child", encoding="utf-8")
            summary, _, _, _, manifest, outcomes, report = preview_export(root)

        entries = {item["relative_path"]: item for item in manifest["files"]}
        likes_entry = entries[likes.relative_to(root).as_posix()]
        self.assertEqual(likes_entry["discovery"], "discovered")
        self.assertEqual(likes_entry["selection"], "selected_for_preview")
        self.assertEqual(likes_entry["inventory_status"], "non_regular")
        self.assertIn(
            {"category": "liked_posts", "code": "non_regular"},
            likes_entry["diagnostics"],
        )
        likes_child = entries[(likes / "child.txt").relative_to(root).as_posix()]
        self.assertEqual(likes_child["selection"], "excluded_by_policy")
        self.assertEqual(likes_child["inventory_status"], "available")
        message_entry = entries[message_dir.relative_to(root).as_posix()]
        self.assertEqual(message_entry["category"], "messages")
        self.assertEqual(message_entry["selection"], "selected_for_preview")
        self.assertEqual(message_entry["inventory_status"], "non_regular")
        message_child = entries[(message_dir / "child.txt").relative_to(root).as_posix()]
        self.assertEqual(message_child["selection"], "excluded_by_policy")
        self.assertEqual(message_child["inventory_status"], "available")

        file_outcomes = find_outcomes(outcomes, category="liked_posts")
        self.assertEqual(len(file_outcomes), 1)
        item = file_outcomes[0]
        self.assertEqual(item["outcome"], "unavailable_file")
        self.assertEqual(item["reason_code"], "non_regular")
        self.assertIsNone(item["source_sha256_ref"])
        self.assertEqual(
            item["relative_path"], "your_instagram_activity/likes/liked_posts.json"
        )
        self.assertEqual(
            report["categories"]["liked_posts"]["unavailable_reason"], "non_regular"
        )
        self.assertTrue(all(
            value is None
            for value in report["categories"]["liked_posts"]["ledgers"]["top_level"].values()
        ))
        self.assertEqual(report["unavailable_files"]["liked_posts"], "non_regular")
        self.assertEqual(summary["actions"]["liked"]["status"], "unavailable")
        self.assertEqual(summary["actions"]["liked"]["source_files_found"], 1)
        self.assertEqual(report["status"], "incomplete")
        self.assert_redacted(json.dumps(outcomes))
        self.assert_redacted(json.dumps(report))


if __name__ == "__main__":
    unittest.main()
