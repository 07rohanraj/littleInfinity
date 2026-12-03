from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend" / "src"))

from littleinfinity.domain.records import AuthorRole, Bundle
from littleinfinity.domain.time import TimePrecision, TimezoneStatus


class CanonicalRecordContractTests(unittest.TestCase):
    fixture_path = ROOT / "tests" / "fixtures" / "synthetic" / "minimal_bundle.json"
    example_path = ROOT / "contracts" / "examples" / "canonical_record_v1.json"

    def load_fixture(self) -> dict:
        return json.loads(self.fixture_path.read_text(encoding="utf-8"))

    def parsed_bundle(self) -> Bundle:
        return Bundle.from_dict(self.load_fixture())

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


if __name__ == "__main__":
    unittest.main()
