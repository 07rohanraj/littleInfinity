from __future__ import annotations

import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend" / "src"))

from littleinfinity.domain.records import (
    AuthorRole,
    Bundle,
    CollectionMembershipRecord,
    CollectionSnapshotRecord,
    EventRecord,
    RecordKind,
    SourceTimeUnit,
    TextRole,
)
from littleinfinity.domain.time import TimePrecision, TimezoneStatus


class CanonicalRecordContractTests(unittest.TestCase):
    fixture_path = ROOT / "tests" / "fixtures" / "synthetic" / "minimal_bundle.json"
    example_path = ROOT / "contracts" / "examples" / "canonical_record_v1.json"
    v2_fixture_path = (
        ROOT / "tests" / "fixtures" / "synthetic" / "canonical_bundle_v2.json"
    )
    v2_example_path = ROOT / "contracts" / "examples" / "canonical_record_v2.json"

    def load_fixture(self) -> dict:
        return json.loads(self.fixture_path.read_text(encoding="utf-8"))

    def load_v2_fixture(self) -> dict:
        return json.loads(self.v2_fixture_path.read_text(encoding="utf-8"))

    def parsed_bundle(self) -> Bundle:
        return Bundle.from_dict(self.load_fixture())

    def parsed_v2_bundle(self) -> Bundle:
        return Bundle.from_dict(self.load_v2_fixture())

    def record_by_id(self, bundle: Bundle, record_id: str):
        for record in bundle.records:
            if record.record_id == record_id:
                return record
        self.fail(f"missing synthetic record {record_id}")

    def test_valid_round_trip(self) -> None:
        raw = self.load_fixture()
        bundle = Bundle.from_dict(raw)
        self.assertEqual(bundle.to_dict(), raw)
        example = json.loads(self.example_path.read_text(encoding="utf-8"))
        self.assertEqual(len(Bundle.from_dict(example).records), 1)

    def test_missing_evidence_rejected(self) -> None:
        raw = self.load_fixture()
        raw["records"][0]["evidence_ids"] = ["ev_missing"]
        with self.assertRaisesRegex(ValueError, "missing evidence id"):
            Bundle.from_dict(raw)

    def test_mismatched_evidence_source_rejected(self) -> None:
        raw = self.load_fixture()
        raw["evidence"][0]["source_id"] = "src_synth_other"
        with self.assertRaisesRegex(ValueError, "source_id 'src_synth_other'"):
            Bundle.from_dict(raw)

    def test_mismatched_source_record_rejected(self) -> None:
        raw = self.load_fixture()
        raw["evidence"][0]["source_record_id"] = "msg_synth_other"
        with self.assertRaisesRegex(ValueError, "source_record_id 'msg_synth_other'"):
            Bundle.from_dict(raw)

    def test_absent_recording_time_allowed(self) -> None:
        record = self.record_by_id(self.parsed_bundle(), "rec_synth_unknown_time")
        self.assertIsNone(record.recorded_at.value)
        self.assertIs(record.recorded_at.precision, TimePrecision.UNKNOWN)
        self.assertIs(record.recorded_at.timezone_status, TimezoneStatus.ABSENT)
        self.assertIs(record.imported_at.precision, TimePrecision.SECOND)
        self.assertIs(record.imported_at.timezone_status, TimezoneStatus.EXPLICIT_OFFSET)

    def test_unknown_import_time_rejected(self) -> None:
        raw = self.load_fixture()
        raw["records"][0]["imported_at"] = {
            "value": None,
            "precision": "unknown",
            "timezone_status": "absent",
            "original": None,
        }
        with self.assertRaisesRegex(ValueError, "imported_at must be a known timestamp"):
            Bundle.from_dict(raw)

    def test_date_only_preserved(self) -> None:
        record = self.record_by_id(self.parsed_bundle(), "rec_synth_date_only")
        self.assertEqual(record.occurred_at.value, "2026-01-12")
        self.assertIs(record.occurred_at.precision, TimePrecision.DAY)
        self.assertIs(record.occurred_at.timezone_status, TimezoneStatus.DATE_ONLY)
        self.assertNotIn("T", record.occurred_at.value)

    def test_unknown_timezone_preserved(self) -> None:
        record = self.record_by_id(self.parsed_bundle(), "rec_synth_unknown_zone")
        self.assertEqual(record.occurred_at.value, "2026-01-13T09:15:00")
        self.assertIs(record.occurred_at.timezone_status, TimezoneStatus.UNKNOWN)
        self.assertEqual(record.occurred_at.original, "2026-01-13T09:15:00")

    def test_distinct_event_record_import_times(self) -> None:
        record = self.record_by_id(self.parsed_bundle(), "rec_synth_user_001")
        self.assertEqual(record.occurred_at.value, "2026-01-10T10:00:00+00:00")
        self.assertEqual(record.occurred_at.original, "2026-01-10T10:00:00Z")
        self.assertEqual(record.recorded_at.value, "2026-01-10T10:05:00+00:00")
        self.assertEqual(record.imported_at.value, "2026-11-27T03:00:00+00:00")
        self.assertEqual(
            len({record.occurred_at.value, record.recorded_at.value, record.imported_at.value}),
            3,
        )
        self.assertEqual(
            set(record.to_dict()["occurred_at"]),
            {"value", "precision", "timezone_status", "original"},
        )

    def test_assistant_attribution(self) -> None:
        bundle = self.parsed_bundle()
        record = self.record_by_id(bundle, "rec_synth_assistant_001")
        self.assertIs(record.author_role, AuthorRole.ASSISTANT)
        self.assertEqual(record.actor_id, "agent_synth")
        self.assertNotEqual(record.actor_id, "self")
        raw = self.load_fixture()
        for item in raw["records"]:
            if item["record_id"] == "rec_synth_assistant_001":
                item["actor_id"] = "self"
        with self.assertRaisesRegex(ValueError, "assistant-authored"):
            Bundle.from_dict(raw)

    def test_unknown_occurrence_allowed(self) -> None:
        record = self.record_by_id(self.parsed_bundle(), "rec_synth_unknown_time")
        self.assertIsNone(record.occurred_at.value)
        self.assertIs(record.occurred_at.precision, TimePrecision.UNKNOWN)
        self.assertIs(record.occurred_at.timezone_status, TimezoneStatus.ABSENT)

    def test_unknown_fields_rejected(self) -> None:
        raw = self.load_fixture()
        raw["records"][0]["unexpected"] = "value"
        with self.assertRaisesRegex(ValueError, "unknown field"):
            Bundle.from_dict(raw)

    def test_extension_namespaces_validated(self) -> None:
        raw = self.load_fixture()
        raw["evidence"][0]["source_extension"] = {"not_namespaced": 1}
        with self.assertRaisesRegex(ValueError, "namespaced"):
            Bundle.from_dict(raw)

    def test_contradictory_time_rejected(self) -> None:
        raw = self.load_fixture()
        raw["records"][0]["occurred_at"]["timezone_status"] = "date_only"
        with self.assertRaisesRegex(ValueError, "unsupported precision/timezone_status"):
            Bundle.from_dict(raw)

    def test_v2_round_trip(self) -> None:
        raw = self.load_v2_fixture()
        bundle = Bundle.from_dict(raw)
        self.assertEqual(bundle.to_dict(), raw)
        example = json.loads(self.v2_example_path.read_text(encoding="utf-8"))
        self.assertEqual(len(Bundle.from_dict(example).records), 2)

    def test_v2_typed_actions_and_collection_records(self) -> None:
        bundle = self.parsed_v2_bundle()
        events = bundle.events
        self.assertEqual(
            {record.event_type for record in events},
            {"message_sent", "comment_posted", "post_liked", "post_saved"},
        )
        like = self.record_by_id(bundle, "rec_v2_like_001")
        save = self.record_by_id(bundle, "rec_v2_save_001")
        self.assertIs(like.record_kind, RecordKind.EVENT)
        self.assertEqual(like.event_type, "post_liked")
        self.assertEqual(save.event_type, "post_saved")
        self.assertEqual(like.post.key, save.post.key)
        snapshot = self.record_by_id(bundle, "rec_v2_collection_snapshot_001")
        membership = self.record_by_id(bundle, "rec_v2_collection_member_001")
        self.assertIsInstance(snapshot, CollectionSnapshotRecord)
        self.assertIsInstance(membership, CollectionMembershipRecord)
        self.assertEqual(snapshot.collection_key, membership.collection_key)
        self.assertEqual(membership.post.key, save.post.key)

    def test_v2_millisecond_and_unknown_times_preserved(self) -> None:
        bundle = self.parsed_v2_bundle()
        message = self.record_by_id(bundle, "rec_v2_msg_001")
        self.assertIsInstance(message, EventRecord)
        self.assertIs(message.occurred_at.precision, TimePrecision.MILLISECOND)
        self.assertEqual(message.occurred_at.value, "2026-02-01T10:00:00.123+00:00")
        self.assertEqual(message.occurred_at.original, "2026-02-01T10:00:00.123Z")
        self.assertIs(message.source_time.unit, SourceTimeUnit.MILLISECOND)
        self.assertEqual(message.source_time.value, 1770026400123)
        like = self.record_by_id(bundle, "rec_v2_like_001")
        self.assertIsNone(like.occurred_at.value)
        self.assertIs(like.occurred_at.precision, TimePrecision.UNKNOWN)
        self.assertIs(like.source_time.unit, SourceTimeUnit.UNKNOWN)
        self.assertIsNone(like.source_time.value)

    def test_v2_roles_and_media_metadata(self) -> None:
        bundle = self.parsed_v2_bundle()
        message = self.record_by_id(bundle, "rec_v2_msg_001")
        comment = self.record_by_id(bundle, "rec_v2_comment_001")
        self.assertIs(message.text_role, TextRole.OWNER_CANDIDATE)
        self.assertIs(comment.text_role, TextRole.OTHER_MESSAGE)
        self.assertIs(comment.author_role, AuthorRole.OTHER)
        self.assertEqual(len(message.media), 1)
        self.assertEqual(message.media[0].availability.value, "web_only")
        self.assertFalse(message.media[0].retained)

    def test_v2_owner_confirmed_requires_self_and_user(self) -> None:
        raw = self.load_v2_fixture()
        for record in raw["records"]:
            if record["record_id"] == "rec_v2_msg_001":
                record["text_role"] = "owner_confirmed"
                record["actor_id"] = "other_v2"
                record["author_role"] = "user"
        with self.assertRaisesRegex(ValueError, "owner_confirmed text requires actor_id"):
            Bundle.from_dict(raw)
        raw = self.load_v2_fixture()
        for record in raw["records"]:
            if record["record_id"] == "rec_v2_msg_001":
                record["text_role"] = "owner_confirmed"
                record["actor_id"] = "self"
                record["author_role"] = "other"
        with self.assertRaisesRegex(ValueError, "owner_confirmed text requires actor_id"):
            Bundle.from_dict(raw)

    def test_v2_repeated_occurrences_remain_distinct(self) -> None:
        bundle = self.parsed_v2_bundle()
        first = self.record_by_id(bundle, "rec_v2_msg_001")
        second = self.record_by_id(bundle, "rec_v2_msg_002")
        self.assertNotEqual(first.record_id, second.record_id)
        self.assertNotEqual(first.source_record_id, second.source_record_id)
        self.assertEqual(first.content, second.content)
        self.assertEqual(first.occurred_at.value, second.occurred_at.value)
        self.assertEqual((first.occurrence_index, second.occurrence_index), (1, 2))

    def test_v2_action_requires_post(self) -> None:
        raw = self.load_v2_fixture()
        for record in raw["records"]:
            if record["record_id"] == "rec_v2_like_001":
                record["post"] = None
        with self.assertRaisesRegex(ValueError, "post is required"):
            Bundle.from_dict(raw)

    def test_v2_comment_posted_allows_missing_post(self) -> None:
        raw = self.load_v2_fixture()
        for record in raw["records"]:
            if record["record_id"] == "rec_v2_comment_001":
                record["post"] = None
        bundle = Bundle.from_dict(raw)
        comment = None
        for record in bundle.records:
            if record.record_id == "rec_v2_comment_001":
                comment = record
        self.assertIsNotNone(comment)
        self.assertEqual(comment.event_type, "comment_posted")
        self.assertIsNone(comment.post)

    def test_v2_message_rejects_post_reference(self) -> None:
        raw = self.load_v2_fixture()
        for record in raw["records"]:
            if record["record_id"] == "rec_v2_msg_001":
                record["post"] = copy.deepcopy(raw["records"][3]["post"])
        with self.assertRaisesRegex(ValueError, "post is not valid for message_sent"):
            Bundle.from_dict(raw)

    def test_v2_action_rejects_text_role(self) -> None:
        raw = self.load_v2_fixture()
        for record in raw["records"]:
            if record["record_id"] == "rec_v2_like_001":
                record["text_role"] = "owner_candidate"
        with self.assertRaisesRegex(ValueError, "text_role is not valid"):
            Bundle.from_dict(raw)

    def test_v2_missing_source_time_rejected(self) -> None:
        raw = self.load_v2_fixture()
        del raw["records"][0]["source_time"]
        with self.assertRaisesRegex(ValueError, "source_time is required"):
            Bundle.from_dict(raw)

    def test_v2_millisecond_precision_mismatch_rejected(self) -> None:
        raw = self.load_v2_fixture()
        raw["records"][0]["occurred_at"]["precision"] = "second"
        with self.assertRaisesRegex(ValueError, "fractional seconds"):
            Bundle.from_dict(raw)

    def test_v2_collection_membership_has_no_fabricated_date(self) -> None:
        raw = self.load_v2_fixture()
        for record in raw["records"]:
            if record["record_id"] == "rec_v2_collection_member_001":
                record["member_added_at"] = {
                    "value": "2026-02-02",
                    "precision": "day",
                    "timezone_status": "date_only",
                    "original": "2026-02-02",
                }
        with self.assertRaisesRegex(ValueError, "unknown field"):
            Bundle.from_dict(raw)

    def test_v2_collection_snapshot_member_count_validated(self) -> None:
        raw = self.load_v2_fixture()
        for record in raw["records"]:
            if record["record_id"] == "rec_v2_collection_snapshot_001":
                record["member_count"] = -1
        with self.assertRaisesRegex(ValueError, "must not be negative"):
            Bundle.from_dict(raw)

    def test_v2_media_availability_validated(self) -> None:
        raw = self.load_v2_fixture()
        raw["records"][0]["media"][0]["availability"] = "remote"
        with self.assertRaisesRegex(ValueError, "availability must be one of"):
            Bundle.from_dict(raw)

    def test_v2_source_extension_namespace_validated(self) -> None:
        raw = self.load_v2_fixture()
        raw["records"][0]["source_extension"] = {"not_namespaced": 1}
        with self.assertRaisesRegex(ValueError, "namespaced"):
            Bundle.from_dict(raw)

    def test_v2_record_version_must_match_bundle(self) -> None:
        raw = self.load_v2_fixture()
        raw["records"][0]["schema_version"] = 1
        with self.assertRaisesRegex(ValueError, "must match bundle schema_version 2"):
            Bundle.from_dict(raw)

    def test_v1_is_not_reinterpreted_with_v2_fields(self) -> None:
        raw = self.load_fixture()
        raw["records"][0]["text_role"] = "owner_candidate"
        with self.assertRaisesRegex(ValueError, "unknown field"):
            Bundle.from_dict(raw)

    def test_v1_rejects_v2_event_type(self) -> None:
        raw = self.load_fixture()
        raw["records"][0]["event_type"] = "post_liked"
        with self.assertRaisesRegex(ValueError, "event_type must be one of"):
            Bundle.from_dict(raw)

    def test_unknown_schema_version_rejected(self) -> None:
        raw = self.load_v2_fixture()
        raw["schema_version"] = 3
        with self.assertRaisesRegex(ValueError, "schema_version must be one of"):
            Bundle.from_dict(raw)

    def test_v2_evidence_source_mismatch_rejected(self) -> None:
        raw = self.load_v2_fixture()
        raw["evidence"][0]["source_id"] = "src_v2_other"
        with self.assertRaisesRegex(ValueError, "source_id 'src_v2_other'"):
            Bundle.from_dict(raw)


if __name__ == "__main__":
    unittest.main()
