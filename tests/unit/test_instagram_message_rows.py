from __future__ import annotations

import json
import os
import subprocess
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
import sys
from typing import Any
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend" / "src"))

from littleinfinity.ingestion.adapters.instagram_json import (
    MEDIA_POLICY_VERSION,
    MESSAGE_ROWS_POLICY_VERSION,
    PARSER_VERSION,
    _media_ref_status,
    preview_export,
)
from littleinfinity.ingestion.adapters.instagram_outcome_sink import (
    MediaReferenceLimitExceeded,
    RowLimitExceeded,
)

FIXTURES = ROOT / "tests" / "fixtures" / "synthetic" / "instagram"
SCRIPT = ROOT / "scripts" / "instagram_export_preview.py"
OWNER_NAME = "Fixture Owner"
UNOWNED_NAME = "Known Sender"
PRIVATE_CONTENT = "Synthetic private message that must not appear in outcomes."


def _utc_label(seconds: int, milliseconds: int = 0) -> str:
    instant = datetime.fromtimestamp(seconds, timezone.utc).replace(
        microsecond=milliseconds * 1000
    )
    return instant.isoformat().replace("+00:00", "Z")


def _seed_parts(
    root: Path,
    parts: dict[str, list[object]],
    *,
    profile_users: list[dict[str, Any]] | None = None,
) -> Path:
    activity = root / "your_instagram_activity"
    thread = activity / "messages" / "inbox" / "thread_alpha"
    thread.mkdir(parents=True, exist_ok=True)
    for name, messages in parts.items():
        (thread / name).write_text(json.dumps({"messages": messages}), encoding="utf-8")
    (activity / "likes").mkdir(parents=True, exist_ok=True)
    (activity / "likes" / "liked_posts.json").write_text("[]", encoding="utf-8")
    (activity / "saved").mkdir(parents=True, exist_ok=True)
    (activity / "saved" / "saved_posts.json").write_text("[]", encoding="utf-8")
    (activity / "saved" / "saved_collections.json").write_text("[]", encoding="utf-8")
    (activity / "comments").mkdir(parents=True, exist_ok=True)
    (activity / "comments" / "post_comments_1.json").write_text("[]", encoding="utf-8")
    (activity / "comments" / "reels_comments.json").write_text(
        json.dumps({"comments_reels_comments": []}), encoding="utf-8"
    )
    profile = root / "personal_information" / "personal_information" / "personal_information.json"
    profile.parent.mkdir(parents=True)
    if profile_users is None:
        profile_users = [{"string_map_data": {"Name": {"value": OWNER_NAME}}}]
    profile.write_text(json.dumps({"profile_user": profile_users}), encoding="utf-8")
    return root


def _seed_root(
    root: Path,
    messages: list[object],
    *,
    profile_users: list[dict[str, Any]] | None = None,
) -> Path:
    return _seed_parts(
        root, {"message_1.json": messages}, profile_users=profile_users
    )


class InstagramMessageRowsTests(unittest.TestCase):
    def test_message_rows_from_core_fixture_are_redacted_and_roleful(self) -> None:
        _, _, _, _, _, outcomes, report = preview_export(FIXTURES / "preview_core")
        messages = [item for item in outcomes if item["category"] == "messages"]
        self.assertEqual(len(messages), 8)
        self.assertTrue(all(item["policy_version"] == MESSAGE_ROWS_POLICY_VERSION for item in messages))
        self.assertTrue(all(item["parser_version"] == PARSER_VERSION for item in messages))
        self.assertTrue(all(item["sender_status"] in {"owner_candidate", "other_sender", "unknown_sender"} for item in messages))
        self.assertTrue(all(item["time_status"] in {"known", "unknown"} for item in messages))
        selectors = {item["selector"] for item in messages}
        self.assertIn("messages/0", selectors)
        self.assertIn("messages/4", selectors)
        self.assertEqual(report["categories"]["messages"]["availability"], "evaluated")
        self.assertIsNotNone(report["categories"]["messages"]["ledgers"]["top_level"]["balanced"])

    def test_message_file_unavailable_is_incomplete_and_nulls_ledger(self) -> None:
        with tempfile.TemporaryDirectory(prefix="littleinfinity-msg-unavailable-") as tmp:
            root = Path(tmp)
            # copy minimal structure with absent messages dir behavior not needed; simulate wrong root file
            (root / "your_instagram_activity" / "messages" / "inbox" / "thread_alpha").mkdir(parents=True)
            (root / "your_instagram_activity" / "messages" / "inbox" / "thread_alpha" / "message_1.json").write_text(
                json.dumps({"not_messages": []}), encoding="utf-8"
            )
            (root / "your_instagram_activity" / "likes").mkdir(parents=True)
            (root / "your_instagram_activity" / "likes" / "liked_posts.json").write_text("[]", encoding="utf-8")
            (root / "your_instagram_activity" / "saved").mkdir(parents=True)
            (root / "your_instagram_activity" / "saved" / "saved_posts.json").write_text("[]", encoding="utf-8")
            (root / "your_instagram_activity" / "saved" / "saved_collections.json").write_text("[]", encoding="utf-8")
            (root / "your_instagram_activity" / "comments").mkdir(parents=True)
            (root / "your_instagram_activity" / "comments" / "post_comments_1.json").write_text("[]", encoding="utf-8")
            (root / "your_instagram_activity" / "comments" / "reels_comments.json").write_text(json.dumps({"comments_reels_comments": []}), encoding="utf-8")
            (root / "personal_information" / "personal_information").mkdir(parents=True)
            (root / "personal_information" / "personal_information" / "personal_information.json").write_text(json.dumps({"profile_user": []}), encoding="utf-8")
            _, _, _, _, _, outcomes, report = preview_export(root)
        messages = [item for item in outcomes if item["category"] == "messages"]
        unavailable = [item for item in messages if item["outcome"] == "unavailable_file"]
        self.assertEqual(len(unavailable), 1)
        self.assertEqual(unavailable[0]["reason_code"], "unknown_shape")
        self.assertIsNone(unavailable[0]["selector"])
        self.assertIsNone(unavailable[0]["terminal_disposition"])
        self.assertEqual(report["categories"]["messages"]["availability"], "unavailable")
        self.assertEqual(report["categories"]["messages"]["ledgers"]["top_level"], {
            "attempted": None, "eligible": None, "intentionally_skipped": None, "failed": None, "balanced": None,
        })
        self.assertEqual(report["status"], "incomplete")
        self.assertIn("messages", report["unavailable_files"])

    def test_message_window_uses_instant_order_and_established_keys(self) -> None:
        messages = [
            {"sender_name": OWNER_NAME, "timestamp_ms": 1710000000123, "content": PRIVATE_CONTENT},
            {"sender_name": OWNER_NAME, "timestamp": 1710000000, "content": PRIVATE_CONTENT},
            {"sender_name": OWNER_NAME, "timestamp_ms": 1710000000001, "content": PRIVATE_CONTENT},
            {"sender_name": OWNER_NAME, "timestamp": 1709999999, "content": PRIVATE_CONTENT},
        ]
        with tempfile.TemporaryDirectory(prefix="littleinfinity-msg-window-") as tmp:
            summary, _, _, _, _, outcomes, report = preview_export(_seed_root(Path(tmp), messages))
        window = summary["messages"]["window"]
        self.assertEqual(set(window), {"first_utc", "last_utc"})
        self.assertEqual(window["first_utc"], _utc_label(1709999999))
        self.assertEqual(window["last_utc"], _utc_label(1710000000, 123))
        self.assertNotIn("earliest_utc", window)
        self.assertNotIn("latest_utc", window)
        self.assertEqual(summary["parser_version"], PARSER_VERSION)
        self.assertEqual(report["parser_version"], PARSER_VERSION)
        self.assertEqual(report["policy_versions"]["message_rows"], MESSAGE_ROWS_POLICY_VERSION)
        serialized = json.dumps([summary, report, outcomes])
        for value in (OWNER_NAME, PRIVATE_CONTENT):
            self.assertNotIn(value, serialized)

    def test_malformed_message_is_failed_but_not_an_event_candidate(self) -> None:
        messages = [
            {"sender_name": OWNER_NAME, "timestamp_ms": 1710000000000, "content": PRIVATE_CONTENT},
            "not-an-object",
            {"sender_name": OWNER_NAME, "timestamp_ms": 1710000001000, "content": PRIVATE_CONTENT},
        ]
        with tempfile.TemporaryDirectory(prefix="littleinfinity-msg-malformed-") as tmp:
            _, _, _, _, _, outcomes, report = preview_export(_seed_root(Path(tmp), messages))
        ledger = report["categories"]["messages"]["ledgers"]["top_level"]
        self.assertEqual(ledger, {
            "attempted": 3,
            "eligible": 2,
            "intentionally_skipped": 0,
            "failed": 1,
            "balanced": True,
        })
        self.assertEqual(report["candidate_counts"]["message_event_candidates"], 2)
        self.assertEqual(report["totals_by_ledger"]["top_level"]["balanced"], True)
        failed = [
            item for item in outcomes
            if item["category"] == "messages" and item["selector"] == "messages/1"
        ]
        self.assertEqual(len(failed), 1)
        self.assertEqual(failed[0]["terminal_disposition"], "failed")
        self.assertEqual(failed[0]["reason_code"], "invalid_item")

    def test_missing_owner_candidate_keeps_known_sender_unknown_and_redacted(self) -> None:
        messages = [
            {"sender_name": UNOWNED_NAME, "timestamp_ms": 1710000000000, "content": PRIVATE_CONTENT}
        ]
        with tempfile.TemporaryDirectory(prefix="littleinfinity-msg-no-owner-") as tmp:
            root = _seed_root(Path(tmp) / "export", messages, profile_users=[])
            summary, _, _, _, _, outcomes, report = preview_export(root)
            destination = Path(tmp) / "private"
            result = subprocess.run(
                [sys.executable, str(SCRIPT), str(root), "--private-output-dir", str(destination)],
                cwd=ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
            generation = next((destination / "generations").iterdir())
            outcomes_text = (generation / "outcomes.jsonl").read_text(encoding="utf-8")
        message_outcomes = [item for item in outcomes if item["category"] == "messages"]
        self.assertEqual(len(message_outcomes), 1)
        self.assertEqual(message_outcomes[0]["sender_status"], "unknown_sender")
        self.assertIn("unknown_sender", message_outcomes[0]["warnings"])
        self.assertNotIn("other_sender", json.dumps(message_outcomes))
        self.assertEqual(summary["messages"]["owner_match_basis"], "unavailable")
        self.assertEqual(report["warning_counts"]["unknown_sender"], 1)
        self.assertEqual(result.returncode, 0, result.stderr)
        serialized = outcomes_text + result.stdout + json.dumps(report)
        for value in (UNOWNED_NAME, PRIVATE_CONTENT):
            self.assertNotIn(value, serialized)
    def test_split_parts_and_repeated_payloads_keep_exact_selectors_and_keys(self) -> None:
        _, _, _, _, _, outcomes, report = preview_export(FIXTURES / "preview_core")
        messages = [item for item in outcomes if item["category"] == "messages"]
        by_part: dict[str, list[dict[str, Any]]] = {}
        for item in messages:
            by_part.setdefault(item["relative_path"], []).append(item)
        part_one = "your_instagram_activity/messages/inbox/thread_alpha/message_1.json"
        part_two = "your_instagram_activity/messages/inbox/thread_alpha/message_2.json"
        self.assertEqual(set(by_part), {part_one, part_two})
        self.assertEqual(
            [item["selector"] for item in by_part[part_one]],
            ["messages/0", "messages/1", "messages/2"],
        )
        self.assertEqual(
            [item["selector"] for item in by_part[part_two]],
            ["messages/0", "messages/1", "messages/2", "messages/3", "messages/4"],
        )
        repeated = [
            item for item in by_part[part_two]
            if item["selector"] in {"messages/3", "messages/4"}
        ]
        self.assertEqual(len({item["source_row_key"] for item in repeated}), 2)
        self.assertTrue(all(item["source_row_key_scope"] == "batch_local" for item in messages))
        serialized = json.dumps([messages, report])
        for token in ("owner_confirmed", "confirmed_owner"):
            self.assertNotIn(token, serialized)

    def test_share_only_media_only_and_missing_fields_have_fixed_status_codes(self) -> None:
        parts = {
            "message_1.json": [
                {
                    "sender_name": OWNER_NAME,
                    "timestamp_ms": 1710000000000,
                    "share": {"link": "https://example.invalid/shared"},
                },
                {
                    "timestamp_ms": 1710000001000,
                    "photos": [{"uri": "https://example.invalid/photo"}],
                },
                {"sender_name": "Other Person"},
            ]
        }
        with tempfile.TemporaryDirectory(prefix="littleinfinity-msg-roles-") as tmp:
            _, _, _, _, _, outcomes, report = preview_export(_seed_parts(Path(tmp), parts))
        messages = [item for item in outcomes if item["category"] == "messages"]
        self.assertEqual(
            [item["selector"] for item in messages],
            ["messages/0", "messages/1", "messages/2"],
        )
        self.assertTrue(all(item["terminal_disposition"] == "eligible" for item in messages))
        self.assertTrue(all(item["reason_code"] is None for item in messages))
        self.assertEqual(messages[0]["payload_roles"], ["shared_content"])
        self.assertEqual(messages[0]["sender_status"], "owner_candidate")
        self.assertEqual(messages[0]["time_status"], "known")
        self.assertEqual(messages[0]["warnings"], [])
        self.assertEqual(messages[1]["payload_roles"], ["media_ref"])
        self.assertEqual(messages[1]["sender_status"], "unknown_sender")
        self.assertEqual(messages[1]["time_status"], "known")
        self.assertEqual(messages[1]["warnings"], ["unknown_sender"])
        self.assertEqual(messages[2]["payload_roles"], [])
        self.assertEqual(messages[2]["sender_status"], "other_sender")
        self.assertEqual(messages[2]["time_status"], "unknown")
        self.assertEqual(messages[2]["warnings"], ["unknown_time"])
        self.assertEqual(report["candidate_counts"]["message_media_candidates"], 1)
        self.assertEqual(
            report["warning_counts"], {"unknown_sender": 1, "unknown_time": 1}
        )
        serialized = json.dumps([outcomes, report])
        for token in ("owner_confirmed", "confirmed_owner", "https://", "example.invalid"):
            self.assertNotIn(token, serialized)

    def test_message_row_caps_fail_closed_with_fixed_code(self) -> None:
        parts = {
            "message_1.json": [
                {"sender_name": OWNER_NAME, "timestamp_ms": 1710000000000, "content": PRIVATE_CONTENT},
                {"sender_name": OWNER_NAME, "timestamp_ms": 1710000001000, "content": PRIVATE_CONTENT},
                {"sender_name": OWNER_NAME, "timestamp_ms": 1710000002000, "content": PRIVATE_CONTENT},
            ]
        }
        with tempfile.TemporaryDirectory(prefix="littleinfinity-msg-caps-") as tmp:
            root = _seed_parts(Path(tmp), parts)
            failures = (
                {"max_message_rows_per_part": 2},
                {"max_selected_rows": 2},
            )
            for limits in failures:
                with self.subTest(limits=limits):
                    with self.assertRaises(RowLimitExceeded) as raised:
                        preview_export(root, **limits)
                    self.assertEqual(raised.exception.code, "row_limit_reached")
    def test_media_ref_cap_fails_closed_with_fixed_code(self) -> None:
        refs = [{"uri": "https://example.invalid/a"} for _ in range(4)]
        parts = {
            "message_1.json": [
                {
                    "sender_name": OWNER_NAME,
                    "timestamp_ms": 1710000000000,
                    "photos": refs,
                }
            ]
        }
        with tempfile.TemporaryDirectory(prefix="littleinfinity-msg-media-cap-") as tmp:
            root = _seed_parts(Path(tmp), parts)
            with self.assertRaises(MediaReferenceLimitExceeded) as raised:
                preview_export(root, max_media_refs_per_message=3)
        self.assertEqual(raised.exception.code, "media_ref_limit_reached")

    def test_media_paths_fixture_reports_redacted_availability(self) -> None:
        summary, _, _, _, _, outcomes, report = preview_export(
            FIXTURES / "preview_media_paths"
        )
        expected = {"local": 1, "web_only": 1, "missing": 1, "unsafe": 0}
        self.assertEqual(summary["messages"]["media_availability"], expected)
        self.assertEqual(summary["messages"]["media_availability_policy"], MEDIA_POLICY_VERSION)
        self.assertEqual(report["categories"]["messages"]["media_availability"], expected)
        self.assertEqual(report["policy_versions"]["media"], MEDIA_POLICY_VERSION)
        media_rows = [
            item for item in outcomes
            if item["category"] == "messages"
            and item["relative_path"].endswith("message_3.json")
        ]
        self.assertEqual(len(media_rows), 1)
        self.assertEqual(
            media_rows[0]["media_availability"], ["local", "web_only", "missing"]
        )
        self.assertEqual(
            media_rows[0]["media_ref_selectors"],
            ["messages/0/photos/0", "messages/0/videos/0", "messages/0/files/0"],
        )
        serialized = json.dumps([summary, report, outcomes])
        for token in (
            "https://", "example.invalid", "local_photo.jpg", "missing_file.jpg", "video.mp4"
        ):
            self.assertNotIn(token, serialized)

    def test_unsafe_media_refs_are_counted_without_uri_or_copy(self) -> None:
        parts = {
            "message_1.json": [
                {
                    "sender_name": OWNER_NAME,
                    "timestamp_ms": 1710000000000,
                    "photos": [{"uri": "../outside.jpg"}],
                    "videos": [{"uri": "/absolute/path.jpg"}],
                    "files": [{"uri": "http://example.invalid/bad"}],
                }
            ]
        }
        with tempfile.TemporaryDirectory(prefix="littleinfinity-msg-unsafe-media-") as tmp:
            root = _seed_parts(Path(tmp), parts)
            self.assertEqual(_media_ref_status(root, "../outside.jpg"), "unsafe")
            self.assertEqual(_media_ref_status(root, "/absolute/path.jpg"), "unsafe")
            self.assertEqual(_media_ref_status(root, "https://example.invalid/a.mp4"), "web_only")
            self.assertEqual(_media_ref_status(root, "http://example.invalid/bad"), "web_only")
            self.assertEqual(_media_ref_status(root, "http://[::1"), "unsafe")
            with patch.object(Path, "resolve", side_effect=RuntimeError("loop")):
                self.assertEqual(
                    _media_ref_status(
                        root, "your_instagram_activity/media/photos/local_photo.jpg"
                    ),
                    "unsafe",
                )
            with patch.object(Path, "is_symlink", return_value=True):
                self.assertEqual(
                    _media_ref_status(
                        root, "your_instagram_activity/media/photos/local_photo.jpg"
                    ),
                    "unsafe",
                )
            outside_dir = Path(tmp) / "outside_dir"
            outside_dir.mkdir()
            self.assertEqual(_media_ref_status(root, "outside_dir"), "unsafe")
            with patch.object(Path, "resolve", side_effect=ValueError("escape")):
                self.assertEqual(_media_ref_status(root, "photos/missing.jpg"), "unsafe")
            summary, _, _, _, _, outcomes, report = preview_export(root)
        self.assertEqual(
            summary["messages"]["media_availability"],
            {"local": 0, "web_only": 1, "missing": 0, "unsafe": 2},
        )
        self.assertEqual(summary["messages"]["unsafe_media_refs"], 2)
        message_outcomes = [item for item in outcomes if item["category"] == "messages"]
        self.assertEqual(message_outcomes[0]["media_availability"], ["unsafe", "unsafe", "web_only"])
        self.assertEqual(
            message_outcomes[0]["media_ref_selectors"],
            ["messages/0/photos/0", "messages/0/videos/0", "messages/0/files/0"],
        )
        self.assertIn("unsafe_media_ref", message_outcomes[0]["warnings"])
        self.assertEqual(report["warning_counts"]["unsafe_media_ref"], 1)
        serialized = json.dumps([summary, report, outcomes])
        for token in ("../outside.jpg", "/absolute/path.jpg", "owner_confirmed", "confirmed_owner"):
            self.assertNotIn(token, serialized)

    def test_symlink_escape_via_junction_is_unsafe(self) -> None:
        if os.name != "nt":
            self.skipTest("junction probe is Windows-specific")
        with tempfile.TemporaryDirectory(prefix="littleinfinity-msg-symlink-") as tmp:
            root = Path(tmp) / "root"
            root.mkdir()
            target = Path(tmp) / "outside_target"
            target.mkdir()
            (target / "secret.txt").write_text("synthetic", encoding="utf-8")
            link = root / "link"
            result = subprocess.run(
                ["cmd", "/c", "mklink", "/J", str(link), str(target)],
                text=True,
                capture_output=True,
            )
            if result.returncode != 0 or not link.exists():
                self.skipTest("junction creation unavailable")
            self.assertEqual(_media_ref_status(root, "link/secret.txt"), "unsafe")


if __name__ == "__main__":
    unittest.main()
