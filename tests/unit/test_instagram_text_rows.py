from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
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
    preview_export,
)

FIXTURES = ROOT / "tests" / "fixtures" / "synthetic" / "instagram"
FORBIDDEN_VALUES = (
    "Fixture Owner",
    "Synthetic owner comment with enough text for review.",
    "Synthetic reel comment.",
    "Synthetic comment with an invalid time type.",
    "Synthetic valid comment text.",
    "Synthetic media owner.",
    "Synthetic evidence comment.",
)


def find_outcomes(
    outcomes: list[dict[str, Any]],
    *,
    category: str,
    disposition: str | None = None,
) -> list[dict[str, Any]]:
    return [
        item for item in outcomes
        if item["category"] == category
        and (disposition is None or item["terminal_disposition"] == disposition)
    ]


def write_empty_action_rows(root: Path) -> None:
    activity = root / "your_instagram_activity"
    likes = activity / "likes" / "liked_posts.json"
    saves = activity / "saved" / "saved_posts.json"
    collections = activity / "saved" / "saved_collections.json"
    likes.parent.mkdir(parents=True, exist_ok=True)
    saves.parent.mkdir(parents=True, exist_ok=True)
    likes.write_text("[]", encoding="utf-8")
    saves.write_text("[]", encoding="utf-8")
    collections.write_text("[]", encoding="utf-8")


def write_profile(root: Path, users: list[Any]) -> None:
    path = (
        root / "personal_information" / "personal_information"
        / "personal_information.json"
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"profile_user": users}), encoding="utf-8")


def write_empty_comments(root: Path) -> None:
    post = root / "your_instagram_activity" / "comments" / "post_comments_1.json"
    reel = root / "your_instagram_activity" / "comments" / "reels_comments.json"
    post.parent.mkdir(parents=True, exist_ok=True)
    post.write_text("[]", encoding="utf-8")
    reel.write_text(json.dumps({"comments_reels_comments": []}), encoding="utf-8")


class InstagramTextRowsTests(unittest.TestCase):
    def assert_redacted(self, serialized: str) -> None:
        for value in FORBIDDEN_VALUES:
            self.assertNotIn(value, serialized)

    def test_core_profile_and_comment_rows_are_redacted_and_balanced(self) -> None:
        summary, _, _, _, manifest, outcomes, report = preview_export(
            FIXTURES / "preview_core"
        )

        self.assertEqual(summary["parser_version"], PARSER_VERSION)
        self.assertEqual(manifest["parser_version"], PARSER_VERSION)
        self.assertEqual(report["parser_version"], PARSER_VERSION)
        self.assertEqual(report["policy_versions"], {
            "inventory": INVENTORY_POLICY_VERSION,
            "action_rows": ACTION_ROWS_POLICY_VERSION,
            "text_rows": TEXT_ROWS_POLICY_VERSION,
            "message_rows": MESSAGE_ROWS_POLICY_VERSION,
            "media": MEDIA_POLICY_VERSION,
            "writer": WRITER_POLICY_VERSION,
        })
        attempted = [item for item in outcomes if item["outcome"] == "attempted"]
        self.assertTrue(all(
            item["parser_version"] == PARSER_VERSION for item in attempted
        ))
        self.assertTrue(all(
            item["policy_version"] == (
                TEXT_ROWS_POLICY_VERSION
                if item["category"] in {"profile", "post_comments", "reel_comments"}
                else MESSAGE_ROWS_POLICY_VERSION
                if item["category"] == "messages"
                else ACTION_ROWS_POLICY_VERSION
            )
            for item in attempted
        ))

        self.assertEqual(report["phase"], "selected_rows_partial")
        self.assertEqual(report["status"], "partial")
        self.assertEqual(
            report["covered_categories"],
            [
                "liked_posts", "saved_posts", "saved_collections",
                "profile", "post_comments", "reel_comments", "messages",
            ],
        )
        self.assertEqual(report["not_yet_evaluated_selected_categories"], [])
        self.assertEqual(report["policy_versions"]["text_rows"], TEXT_ROWS_POLICY_VERSION)
        self.assertEqual(report["policy_versions"]["message_rows"], MESSAGE_ROWS_POLICY_VERSION)
        self.assertEqual(report["candidate_counts"]["alias_candidates"], 1)
        self.assertEqual(report["candidate_counts"]["comment_event_candidates"], 4)
        self.assertEqual(report["candidate_counts"]["comment_text_candidates"], 3)
        self.assertEqual(report["candidate_counts"]["message_event_candidates"], 8)
        self.assertEqual(report["candidate_counts"]["message_content_candidates"], 8)
        self.assertEqual(report["candidate_counts"]["message_share_candidates"], 1)
        self.assertEqual(report["candidate_counts"]["message_media_candidates"], 0)
        self.assertEqual(
            report["warning_counts"], {"empty_text": 1, "unknown_time": 2, "unknown_sender": 1}
        )
        msg_count = [item for item in outcomes if item["category"] == "messages"]
        self.assertEqual(len(msg_count), 8)
        self.assertIn("messages", {item["category"] for item in outcomes})

        profile = find_outcomes(outcomes, category="profile")
        self.assertEqual(len(profile), 1)
        self.assertEqual(profile[0]["selector"], "#/profile_user/0")
        self.assertEqual(profile[0]["terminal_disposition"], "eligible")
        self.assertIsNone(profile[0]["reason_code"])
        self.assertEqual(profile[0]["policy_version"], TEXT_ROWS_POLICY_VERSION)
        self.assertEqual(profile[0]["payload_roles"], [])

        post_comments = find_outcomes(outcomes, category="post_comments")
        self.assertEqual(
            [item["selector"] for item in post_comments], ["#/0", "#/1", "#/2"]
        )
        self.assertTrue(all(
            item["terminal_disposition"] == "eligible" for item in post_comments
        ))
        self.assertEqual(
            [item["warnings"] for item in post_comments],
            [[], ["empty_text"], ["unknown_time"]],
        )
        self.assertEqual(
            [item["time_status"] for item in post_comments],
            ["known", "known", "unknown"],
        )
        self.assertEqual(
            [item["payload_roles"] for item in post_comments],
            [["comment_content_unreviewed"], [], ["comment_content_unreviewed"]],
        )

        reel_comments = find_outcomes(outcomes, category="reel_comments")
        self.assertEqual(len(reel_comments), 1)
        self.assertEqual(
            reel_comments[0]["selector"], "#/comments_reels_comments/0"
        )
        self.assertEqual(reel_comments[0]["terminal_disposition"], "eligible")
        self.assertEqual(reel_comments[0]["warnings"], [])

        self.assertEqual(summary["profile"]["eligible"], 1)
        self.assertEqual(summary["profile"]["alias_candidates"], 1)
        self.assertEqual(summary["comments"]["post_comments"]["eligible"], 3)
        self.assertEqual(summary["comments"]["reel_comments"]["eligible"], 1)
        self.assert_redacted(json.dumps(outcomes))
        self.assert_redacted(json.dumps(summary))
        self.assert_redacted(json.dumps(report))

    def test_second_profile_row_is_audited_without_confirming_alias(self) -> None:
        with tempfile.TemporaryDirectory(prefix="littleinfinity-profile-rows-") as tmp:
            root = Path(tmp)
            write_empty_action_rows(root)
            write_empty_comments(root)
            write_profile(root, [
                {"string_map_data": {"Name": {"value": "Fixture Owner"}}},
                42,
                {"string_map_data": {}},
            ])
            _, _, _, _, _, outcomes, report = preview_export(root)

        profile = find_outcomes(outcomes, category="profile")
        self.assertEqual(
            [item["selector"] for item in profile],
            ["#/profile_user/0", "#/profile_user/1", "#/profile_user/2"],
        )
        self.assertEqual(
            [item["terminal_disposition"] for item in profile],
            ["eligible", "failed", "failed"],
        )
        self.assertEqual(
            [item["reason_code"] for item in profile],
            [None, "invalid_item", "missing_name"],
        )
        self.assertEqual(
            report["categories"]["profile"]["ledgers"]["top_level"],
            {"attempted": 3, "eligible": 1, "intentionally_skipped": 0,
             "failed": 2, "balanced": True},
        )
        self.assertEqual(report["candidate_counts"]["alias_candidates"], 1)
        self.assert_redacted(json.dumps(outcomes))
        self.assert_redacted(json.dumps(report))

    def test_non_string_comment_with_time_is_event_only_and_valid_text_stays_unreviewed(self) -> None:
        with tempfile.TemporaryDirectory(prefix="littleinfinity-comment-text-") as tmp:
            root = Path(tmp)
            write_empty_action_rows(root)
            write_profile(root, [])
            write_empty_comments(root)
            post = root / "your_instagram_activity" / "comments" / "post_comments_1.json"
            post.write_text(json.dumps([
                {
                    "string_map_data": {
                        "Comment": {"value": 123},
                        "Time": {"timestamp": 1707000000},
                    }
                },
                {
                    "string_map_data": {
                        "Comment": {"value": "Synthetic valid comment text."},
                        "Time": {"timestamp": 1707000100},
                    }
                },
            ]), encoding="utf-8")
            summary, _, _, _, _, outcomes, report = preview_export(root)

        post_comments = find_outcomes(outcomes, category="post_comments")
        self.assertEqual([item["selector"] for item in post_comments], ["#/0", "#/1"])
        self.assertEqual(
            [item["terminal_disposition"] for item in post_comments],
            ["eligible", "eligible"],
        )
        self.assertEqual([item["reason_code"] for item in post_comments], [None, None])
        self.assertEqual(
            [item["warnings"] for item in post_comments],
            [["invalid_comment_text"], []],
        )
        self.assertEqual(
            [item["payload_roles"] for item in post_comments],
            [[], ["comment_content_unreviewed"]],
        )
        self.assertEqual(
            report["categories"]["post_comments"]["ledgers"]["top_level"],
            {"attempted": 2, "eligible": 2, "intentionally_skipped": 0,
             "failed": 0, "balanced": True},
        )
        self.assertEqual(report["candidate_counts"]["comment_event_candidates"], 2)
        self.assertEqual(report["candidate_counts"]["comment_text_candidates"], 1)
        self.assertEqual(summary["comments"]["post_comments"]["invalid_comment_text"], 1)
        self.assertEqual(report["warning_counts"], {"invalid_comment_text": 1})
        self.assert_redacted(json.dumps(outcomes))
        self.assert_redacted(json.dumps(summary))
        self.assert_redacted(json.dumps(report))

    def test_comment_evidence_cases_are_redacted_and_balanced(self) -> None:
        with tempfile.TemporaryDirectory(prefix="littleinfinity-comment-evidence-") as tmp:
            root = Path(tmp)
            write_empty_action_rows(root)
            write_profile(root, [])
            write_empty_comments(root)
            post = root / "your_instagram_activity" / "comments" / "post_comments_1.json"
            post.write_text(json.dumps([
                {"string_map_data": {"Time": {"timestamp": 1707000000}}},
                {
                    "string_map_data": {
                        "Comment": {"value": 123},
                        "Time": {"timestamp": 1707000100},
                    }
                },
                {"string_map_data": {}},
                {
                    "string_map_data": {
                        "Comment": {"value": ""},
                        "Time": {"timestamp": 1707000300},
                    }
                },
                {
                    "string_map_data": {
                        "Media Owner": {"value": "Synthetic media owner."}
                    }
                },
                {
                    "string_map_data": {
                        "Comment": {"value": "Synthetic evidence comment."},
                        "Time": {"timestamp": 1707000500},
                    }
                },
            ]), encoding="utf-8")
            summary, _, _, _, _, outcomes, report = preview_export(root)

        post_comments = find_outcomes(outcomes, category="post_comments")
        self.assertEqual(
            [item["selector"] for item in post_comments],
            ["#/0", "#/1", "#/2", "#/3", "#/4", "#/5"],
        )
        self.assertEqual(
            [item["terminal_disposition"] for item in post_comments],
            ["eligible", "eligible", "failed", "eligible", "eligible", "eligible"],
        )
        self.assertEqual(
            [item["reason_code"] for item in post_comments],
            [None, None, "missing_comment_evidence", None, None, None],
        )
        self.assertEqual(
            [item["warnings"] for item in post_comments],
            [
                ["missing_comment_text"],
                ["invalid_comment_text"],
                ["unknown_time"],
                ["empty_text"],
                ["missing_comment_text", "unknown_time"],
                [],
            ],
        )
        self.assertEqual(
            [item["time_status"] for item in post_comments],
            ["known", "known", "unknown", "known", "unknown", "known"],
        )
        self.assertEqual(
            [item["payload_roles"] for item in post_comments],
            [[], [], [], [], [], ["comment_content_unreviewed"]],
        )
        comment_summary = summary["comments"]["post_comments"]
        self.assertEqual(comment_summary["records"], 6)
        self.assertEqual(comment_summary["missing_comment_text"], 2)
        self.assertEqual(comment_summary["invalid_comment_text"], 1)
        self.assertEqual(comment_summary["missing_comment_evidence"], 1)
        self.assertEqual(comment_summary["empty_text"], 1)
        self.assertEqual(comment_summary["invalid_time"], 2)
        self.assertEqual(comment_summary["status"], "partial")
        self.assertEqual(
            report["categories"]["post_comments"]["ledgers"]["top_level"],
            {"attempted": 6, "eligible": 5, "intentionally_skipped": 0,
             "failed": 1, "balanced": True},
        )
        self.assertEqual(report["candidate_counts"]["comment_event_candidates"], 5)
        self.assertEqual(report["candidate_counts"]["comment_text_candidates"], 1)
        warning_totals = Counter(
            warning for item in outcomes for warning in item["warnings"]
        )
        self.assertEqual(dict(warning_totals), report["warning_counts"])
        self.assert_redacted(json.dumps(outcomes))
        self.assert_redacted(json.dumps(summary))
        self.assert_redacted(json.dumps(report))

    def test_unavailable_text_files_null_top_level_but_keep_nested_observed(self) -> None:
        with tempfile.TemporaryDirectory(prefix="littleinfinity-text-files-") as tmp:
            root = Path(tmp)
            shutil.copytree(FIXTURES / "preview_core", root, dirs_exist_ok=True)
            (root / "personal_information" / "personal_information"
             / "personal_information.json").unlink()
            post = root / "your_instagram_activity" / "comments" / "post_comments_1.json"
            reel = root / "your_instagram_activity" / "comments" / "reels_comments.json"
            post.write_text("null", encoding="utf-8")
            reel.write_text("{}", encoding="utf-8")
            summary, _, _, _, _, outcomes, report = preview_export(root)

        for category, reason, status in (
            ("profile", "absent", "absent"),
            ("post_comments", "unknown_shape", "unavailable"),
            ("reel_comments", "unknown_shape", "unavailable"),
        ):
            with self.subTest(category=category):
                if category == "profile":
                    self.assertEqual(summary["profile"]["status"], status)
                else:
                    self.assertEqual(summary["comments"][category]["status"], status)
                item = report["categories"][category]
                self.assertEqual(item["availability"], "unavailable")
                self.assertEqual(item["unavailable_reason"], reason)
                ledger = item["ledgers"]["top_level"]
                self.assertTrue(all(value is None for value in ledger.values()))

        file_outcomes = [
            item for item in outcomes if item["outcome"] == "unavailable_file"
        ]
        self.assertEqual(
            {item["category"] for item in file_outcomes},
            {"profile", "post_comments", "reel_comments"},
        )
        self.assertTrue(all(item["selector"] is None for item in file_outcomes))
        self.assertTrue(all(item["source_row_key"] is None for item in file_outcomes))
        self.assertTrue(all(
            value is None for value in report["totals_by_ledger"]["top_level"].values()
        ))
        self.assertEqual(
            report["totals_by_ledger"]["nested_media_refs"],
            {"attempted": 2, "eligible": 1, "intentionally_skipped": 0,
             "failed": 1, "balanced": True},
        )
        self.assertEqual(report["status"], "incomplete")
        self.assert_redacted(json.dumps(outcomes))
        self.assert_redacted(json.dumps(report))

    def test_cli_keeps_profile_and_comment_values_out_of_private_outcomes(self) -> None:
        with tempfile.TemporaryDirectory(prefix="littleinfinity-text-cli-") as tmp:
            destination = Path(tmp)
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
            outcomes_text = (generation / "outcomes.jsonl").read_text(encoding="utf-8")
            reconciliation = (generation / "reconciliation.json").read_text(
                encoding="utf-8"
            )
            self.assertIn("COMPLETE.json", {path.name for path in generation.iterdir()})
            self.assert_redacted(result.stdout)
            self.assert_redacted(outcomes_text)
            self.assert_redacted(reconciliation)


if __name__ == "__main__":
    unittest.main()
