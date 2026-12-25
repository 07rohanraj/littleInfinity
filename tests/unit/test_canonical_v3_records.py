from __future__ import annotations

import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend" / "src"))

from littleinfinity.domain.records import (
    Bundle,
    DocumentRecord,
    EventRecord,
    RecordKind,
    TableRowObservationRecord,
)
from littleinfinity.domain.time import TimePrecision, TimezoneStatus


class CanonicalV3RecordContractTests(unittest.TestCase):
    v3_fixture_path = (
        ROOT / "tests" / "fixtures" / "synthetic" / "canonical_bundle_v3.json"
    )
    v2_fixture_path = (
        ROOT / "tests" / "fixtures" / "synthetic" / "canonical_bundle_v2.json"
    )
    v3_example_path = ROOT / "contracts" / "examples" / "canonical_bundle_v3.json"

    def load_v3_fixture(self) -> dict:
        return json.loads(self.v3_fixture_path.read_text(encoding="utf-8"))

    def load_v2_fixture(self) -> dict:
        return json.loads(self.v2_fixture_path.read_text(encoding="utf-8"))

    def parsed_v3_bundle(self) -> Bundle:
        return Bundle.from_dict(self.load_v3_fixture())

    def day(self, value: str) -> dict:
        return {
            "value": value,
            "precision": "day",
            "timezone_status": "date_only",
            "original": value,
        }

    def instant(self, value: str) -> dict:
        return {
            "value": value,
            "precision": "second",
            "timezone_status": "explicit_offset",
            "original": value,
        }

    def local_instant(self, value: str) -> dict:
        return {
            "value": value,
            "precision": "second",
            "timezone_status": "unknown",
            "original": value,
        }

    def record_by_id(self, bundle: Bundle, record_id: str):
        for record in bundle.records:
            if record.record_id == record_id:
                return record
        self.fail(f"missing synthetic record {record_id}")

    def test_v3_round_trip_preserves_coexisting_kinds(self) -> None:
        raw = self.load_v3_fixture()
        bundle = Bundle.from_dict(raw)
        self.assertEqual(bundle.schema_version, 3)
        self.assertEqual(len(bundle.records), 4)
        self.assertIsInstance(bundle.records[0], DocumentRecord)
        self.assertIsInstance(bundle.records[1], TableRowObservationRecord)
        self.assertIsInstance(bundle.records[2], EventRecord)
        self.assertIsInstance(bundle.records[3], TableRowObservationRecord)
        self.assertEqual(bundle.to_dict(), raw)

    def test_public_example_matches_synthetic_fixture(self) -> None:
        example = json.loads(self.v3_example_path.read_text(encoding="utf-8"))
        self.assertEqual(example, self.load_v3_fixture())
        self.assertEqual(Bundle.from_dict(example).to_dict(), example)

    def test_v2_bundle_still_parses_after_v3_extension(self) -> None:
        raw = self.load_v2_fixture()
        bundle = Bundle.from_dict(raw)
        self.assertEqual(bundle.schema_version, 2)
        self.assertTrue(
            all(record.record_kind is not RecordKind.DOCUMENT for record in bundle.records)
        )
        self.assertEqual(bundle.to_dict(), raw)

    def test_document_preserves_original_and_normalized_text(self) -> None:
        bundle = self.parsed_v3_bundle()
        document = self.record_by_id(bundle, "rec_v3_document_001")
        self.assertIsInstance(document, DocumentRecord)
        self.assertEqual(document.record_kind, RecordKind.DOCUMENT)
        self.assertEqual(document.title, "Synthetic reading notes")
        self.assertEqual(document.original_text, document.content)
        self.assertEqual(document.media_type, "text/markdown")
        self.assertEqual(document.source_id, "src_v3_notion")
        self.assertEqual(document.metadata, {"retention": "local_only"})

    def test_table_row_measurements_are_typed_with_explicit_windows(self) -> None:
        bundle = self.parsed_v3_bundle()
        row = self.record_by_id(bundle, "rec_v3_phone_row_001")
        self.assertIsInstance(row, TableRowObservationRecord)
        self.assertEqual(row.record_kind, RecordKind.TABLE_ROW_OBSERVATION)
        self.assertEqual(row.row_number, 2)
        self.assertEqual(row.headers, ("date", "steps", "sleep"))
        self.assertEqual(row.cells, ("2026-02-03", "8123", "6.4"))
        self.assertEqual(row.page_key, "0123456789abcdef0123456789abcdef")
        steps, sleep = row.measurements
        self.assertEqual(steps.metric, "activity.steps")
        self.assertEqual(steps.value, 8123)
        self.assertEqual(steps.unit, "count")
        self.assertIsNotNone(steps.window_start)
        self.assertEqual(steps.window_start.precision, TimePrecision.DAY)
        self.assertEqual(sleep.value, 6.4)
        self.assertEqual(sleep.unit, "hour")

    def test_source_task_row_preserves_text_without_inference(self) -> None:
        bundle = self.parsed_v3_bundle()
        row = self.record_by_id(bundle, "rec_v3_task_row_001")
        self.assertIsInstance(row, TableRowObservationRecord)
        self.assertEqual(row.cells, ("Draft synthetic tasks", "In progress", "2026-02-10"))
        self.assertEqual(row.measurements, ())
        self.assertIsNone(row.page_key)
        self.assertIsNone(row.observed_at.value)
        self.assertEqual(row.observed_at.precision, TimePrecision.UNKNOWN)

    def test_unknown_time_is_preserved_without_inference(self) -> None:
        raw = self.load_v3_fixture()
        row = raw["records"][1]
        row["observed_at"] = {
            "value": None,
            "precision": "unknown",
            "timezone_status": "absent",
            "original": None,
        }
        for measurement in row["measurements"]:
            measurement.pop("window_start", None)
            measurement.pop("window_end", None)
        bundle = Bundle.from_dict(raw)
        parsed = self.record_by_id(bundle, "rec_v3_phone_row_001")
        self.assertIsNone(parsed.observed_at.value)
        self.assertEqual(parsed.observed_at.precision, TimePrecision.UNKNOWN)
        self.assertEqual(parsed.observed_at.timezone_status, TimezoneStatus.ABSENT)
        self.assertTrue(
            all(
                measurement.window_start is None and measurement.window_end is None
                for measurement in parsed.measurements
            )
        )

    def test_title_alone_does_not_create_page_identity(self) -> None:
        raw = self.load_v3_fixture()
        raw["records"][1].pop("page_key")
        bundle = Bundle.from_dict(raw)
        row = self.record_by_id(bundle, "rec_v3_phone_row_001")
        self.assertIsNone(row.page_key)
        self.assertEqual(row.table_title, "Synthetic phone health")

    def test_document_rejects_mismatched_normalized_text(self) -> None:
        raw = self.load_v3_fixture()
        raw["records"][0]["content"] = "different normalized text"
        with self.assertRaisesRegex(ValueError, "document_text_mismatch"):
            Bundle.from_dict(raw)

    def test_measurement_rejects_string_value(self) -> None:
        raw = self.load_v3_fixture()
        raw["records"][1]["measurements"][0]["value"] = "8123"
        with self.assertRaisesRegex(ValueError, "must be a finite number"):
            Bundle.from_dict(raw)

    def test_measurement_window_requires_both_bounds(self) -> None:
        raw = self.load_v3_fixture()
        raw["records"][1]["measurements"][0].pop("window_end")
        with self.assertRaisesRegex(ValueError, "supplied together"):
            Bundle.from_dict(raw)

    def test_assistant_authored_owner_actor_rejected(self) -> None:
        raw = self.load_v3_fixture()
        raw["records"][0]["author_role"] = "assistant"
        raw["records"][0]["actor_id"] = "self"
        with self.assertRaisesRegex(ValueError, "must not use owner actor"):
            Bundle.from_dict(raw)

    def test_v3_only_kind_rejected_in_v2_bundle(self) -> None:
        raw = self.load_v2_fixture()
        document = copy.deepcopy(self.load_v3_fixture()["records"][0])
        raw["schema_version"] = 2
        document["schema_version"] = 2
        raw["records"].append(document)
        raw["evidence"].append(self.load_v3_fixture()["evidence"][0])
        with self.assertRaisesRegex(ValueError, "must be 3 for document"):
            Bundle.from_dict(raw)

    def test_document_unknown_field_rejected(self) -> None:
        raw = self.load_v3_fixture()
        raw["records"][0]["fabricated_time"] = "2026-02-03T00:00:00Z"
        with self.assertRaisesRegex(ValueError, "unknown field"):
            Bundle.from_dict(raw)

    def test_same_day_window_is_zero_duration_and_accepted(self) -> None:
        raw = self.load_v3_fixture()
        measurement = raw["records"][1]["measurements"][0]
        measurement["window_start"] = self.day("2026-02-03")
        measurement["window_end"] = self.day("2026-02-03")
        bundle = Bundle.from_dict(raw)
        row = self.record_by_id(bundle, "rec_v3_phone_row_001")
        self.assertEqual(row.measurements[0].window_start.value, "2026-02-03")

    def test_reversed_date_window_rejected(self) -> None:
        raw = self.load_v3_fixture()
        measurement = raw["records"][1]["measurements"][1]
        measurement["window_start"] = self.day("2026-02-04")
        measurement["window_end"] = self.day("2026-02-03")
        with self.assertRaisesRegex(ValueError, "window_start must not be after"):
            Bundle.from_dict(raw)

    def test_reversed_instant_window_rejected(self) -> None:
        raw = self.load_v3_fixture()
        measurement = raw["records"][1]["measurements"][0]
        measurement["window_start"] = self.instant("2026-02-03T10:00:00+00:00")
        measurement["window_end"] = self.instant("2026-02-03T09:00:00+00:00")
        with self.assertRaisesRegex(ValueError, "window_start must not be after"):
            Bundle.from_dict(raw)

    def test_window_ordering_compares_instants_not_strings(self) -> None:
        raw = self.load_v3_fixture()
        measurement = raw["records"][1]["measurements"][0]
        start = "2026-02-04T01:00:00+02:00"
        end = "2026-02-03T23:00:00-05:00"
        measurement["window_start"] = self.instant(start)
        measurement["window_end"] = self.instant(end)
        bundle = Bundle.from_dict(raw)
        row = self.record_by_id(bundle, "rec_v3_phone_row_001")
        self.assertEqual(row.measurements[0].window_start.original, start)

        raw = self.load_v3_fixture()
        measurement = raw["records"][1]["measurements"][0]
        measurement["window_start"] = self.instant(end)
        measurement["window_end"] = self.instant(start)
        with self.assertRaisesRegex(ValueError, "window_start must not be after"):
            Bundle.from_dict(raw)

    def test_incompatible_window_bound_types_rejected(self) -> None:
        raw = self.load_v3_fixture()
        measurement = raw["records"][1]["measurements"][0]
        measurement["window_start"] = self.day("2026-02-03")
        measurement["window_end"] = self.instant("2026-02-03T10:00:00+00:00")
        with self.assertRaisesRegex(ValueError, "incompatible precision or timezone"):
            Bundle.from_dict(raw)

    def test_ordinary_forward_instant_window_accepted(self) -> None:
        raw = self.load_v3_fixture()
        measurement = raw["records"][1]["measurements"][0]
        measurement["window_start"] = self.instant("2026-02-03T09:00:00+00:00")
        measurement["window_end"] = self.instant("2026-02-03T10:00:00+00:00")
        bundle = Bundle.from_dict(raw)
        row = self.record_by_id(bundle, "rec_v3_phone_row_001")
        self.assertEqual(row.measurements[0].window_end.value,
                         "2026-02-03T10:00:00+00:00")

    def test_same_instant_window_is_zero_duration_and_accepted(self) -> None:
        raw = self.load_v3_fixture()
        measurement = raw["records"][1]["measurements"][0]
        stamp = self.instant("2026-02-03T10:00:00+00:00")
        measurement["window_start"] = stamp
        measurement["window_end"] = stamp
        bundle = Bundle.from_dict(raw)
        row = self.record_by_id(bundle, "rec_v3_phone_row_001")
        self.assertEqual(row.measurements[0].window_start.value,
                         "2026-02-03T10:00:00+00:00")

    def test_naive_window_bounds_compare_without_inventing_timezone(self) -> None:
        raw = self.load_v3_fixture()
        measurement = raw["records"][1]["measurements"][0]
        measurement["window_start"] = self.local_instant("2026-02-03T10:00:00")
        measurement["window_end"] = self.local_instant("2026-02-03T11:00:00")
        bundle = Bundle.from_dict(raw)
        row = self.record_by_id(bundle, "rec_v3_phone_row_001")
        self.assertEqual(row.measurements[0].window_start.timezone_status,
                         TimezoneStatus.UNKNOWN)

        raw = self.load_v3_fixture()
        measurement = raw["records"][1]["measurements"][0]
        measurement["window_start"] = self.local_instant("2026-02-03T11:00:00")
        measurement["window_end"] = self.local_instant("2026-02-03T10:00:00")
        with self.assertRaisesRegex(ValueError, "window_start must not be after"):
            Bundle.from_dict(raw)

    def test_aware_and_naive_window_bounds_rejected(self) -> None:
        raw = self.load_v3_fixture()
        measurement = raw["records"][1]["measurements"][0]
        measurement["window_start"] = self.instant("2026-02-03T10:00:00+00:00")
        measurement["window_end"] = self.local_instant("2026-02-03T11:00:00")
        with self.assertRaisesRegex(ValueError, "incompatible precision or timezone"):
            Bundle.from_dict(raw)

    def test_table_row_preserves_duplicate_headers_and_ragged_cells(self) -> None:
        raw = self.load_v3_fixture()
        row = raw["records"][1]
        row["headers"] = ["date", "date", "steps"]
        row["cells"] = ["2026-02-03", "8123"]
        bundle = Bundle.from_dict(raw)
        parsed = self.record_by_id(bundle, "rec_v3_phone_row_001")
        self.assertEqual(parsed.headers, ("date", "date", "steps"))
        self.assertEqual(parsed.cells, ("2026-02-03", "8123"))
        self.assertEqual(bundle.to_dict(), raw)

    def test_measurement_value_must_be_bounded_finite_number(self) -> None:
        for value in (float("nan"), float("inf"), float("-inf"), True):
            with self.subTest(value=value):
                raw = self.load_v3_fixture()
                raw["records"][1]["measurements"][0]["value"] = value
                with self.assertRaisesRegex(ValueError, "finite number"):
                    Bundle.from_dict(raw)

    def test_oversized_integer_is_a_validation_error(self) -> None:
        raw = self.load_v3_fixture()
        raw["records"][1]["measurements"][0]["value"] = 10**1000
        with self.assertRaisesRegex(ValueError, "too large to represent"):
            Bundle.from_dict(raw)

    def test_imported_at_must_be_known_with_offset(self) -> None:
        raw = self.load_v3_fixture()
        raw["records"][0]["imported_at"] = {
            "value": None,
            "precision": "unknown",
            "timezone_status": "absent",
            "original": None,
        }
        with self.assertRaisesRegex(
            ValueError, "must be a known timestamp with an explicit offset"
        ):
            Bundle.from_dict(raw)

    def test_record_version_must_match_bundle(self) -> None:
        raw = self.load_v3_fixture()
        raw["records"][0]["schema_version"] = 2
        with self.assertRaisesRegex(ValueError, "must match bundle schema_version 3"):
            Bundle.from_dict(raw)

    def test_duplicate_v3_record_ids_rejected(self) -> None:
        raw = self.load_v3_fixture()
        raw["records"][1]["record_id"] = raw["records"][3]["record_id"]
        with self.assertRaisesRegex(ValueError, "duplicate identifiers"):
            Bundle.from_dict(raw)

    def test_table_row_invalid_page_key_rejected(self) -> None:
        raw = self.load_v3_fixture()
        raw["records"][1]["page_key"] = "not-a-page-id"
        with self.assertRaisesRegex(ValueError, "explicit validated page ID"):
            Bundle.from_dict(raw)

    def test_table_row_record_version_must_match_bundle(self) -> None:
        raw = self.load_v3_fixture()
        raw["records"][1]["schema_version"] = 2
        with self.assertRaisesRegex(ValueError, "must match bundle schema_version 3"):
            Bundle.from_dict(raw)

    def test_table_row_evidence_must_match_source(self) -> None:
        raw = self.load_v3_fixture()
        raw["records"][1]["source_record_id"] = "table_other"
        with self.assertRaisesRegex(ValueError, "expected"):
            Bundle.from_dict(raw)

    def test_table_row_requires_evidence_ids(self) -> None:
        raw = self.load_v3_fixture()
        raw["records"][1]["evidence_ids"] = []
        with self.assertRaisesRegex(ValueError, "must contain at least one item"):
            Bundle.from_dict(raw)

    def test_document_imported_at_rejects_naive_timestamp(self) -> None:
        raw = self.load_v3_fixture()
        raw["records"][0]["imported_at"] = {
            "value": "2026-12-13T00:00:00",
            "precision": "second",
            "timezone_status": "unknown",
            "original": "2026-12-13T00:00:00",
        }
        with self.assertRaisesRegex(
            ValueError, "must be a known timestamp with an explicit offset"
        ):
            Bundle.from_dict(raw)

    def test_measurement_metric_must_be_a_typed_name(self) -> None:
        raw = self.load_v3_fixture()
        raw["records"][1]["measurements"][0]["metric"] = "steps walked"
        with self.assertRaisesRegex(ValueError, "typed metric name"):
            Bundle.from_dict(raw)

    def test_table_row_number_must_be_positive(self) -> None:
        raw = self.load_v3_fixture()
        raw["records"][1]["row_number"] = 0
        with self.assertRaisesRegex(ValueError, "must be >= 1"):
            Bundle.from_dict(raw)

    def test_document_long_source_id_is_not_rejected_as_a_candidate(self) -> None:
        raw = self.load_v3_fixture()
        source_id = "src_" + "a" * 96
        raw["records"][0]["source_id"] = source_id
        raw["evidence"][0]["source_id"] = source_id
        bundle = Bundle.from_dict(raw)
        document = self.record_by_id(bundle, "rec_v3_document_001")
        self.assertEqual(document.source_id, source_id)

    def test_document_unsupported_media_type_rejected(self) -> None:
        raw = self.load_v3_fixture()
        raw["records"][0]["media_type"] = "application/pdf"
        with self.assertRaisesRegex(ValueError, "document_unsupported_media_type"):
            Bundle.from_dict(raw)

    def test_document_lone_surrogate_is_a_validation_error(self) -> None:
        raw = self.load_v3_fixture()
        raw["records"][0]["content"] = "\ud800"
        raw["records"][0]["original_text"] = "\ud800"
        with self.assertRaisesRegex(ValueError, "document_invalid_encoding"):
            Bundle.from_dict(raw)

    def test_v3_rejects_v2_collection_snapshot_with_clear_scope_error(self) -> None:
        raw = self.load_v3_fixture()
        raw["records"].append(copy.deepcopy(self.load_v2_fixture()["records"][5]))
        with self.assertRaisesRegex(
            ValueError, "collection_snapshot.*schema_version 2"
        ):
            Bundle.from_dict(raw)

    def test_v3_rejects_v2_collection_membership_with_clear_scope_error(self) -> None:
        raw = self.load_v3_fixture()
        raw["records"].append(copy.deepcopy(self.load_v2_fixture()["records"][6]))
        with self.assertRaisesRegex(
            ValueError, "collection_membership.*schema_version 2"
        ):
            Bundle.from_dict(raw)

    def test_source_extension_rejects_non_finite_numbers(self) -> None:
        for value in (float("nan"), float("inf"), float("-inf")):
            with self.subTest(value=value):
                raw = self.load_v3_fixture()
                raw["records"][0]["source_extension"] = {"li.synthetic.bad": value}
                with self.assertRaisesRegex(ValueError, "finite JSON number"):
                    Bundle.from_dict(raw)

    def test_nested_source_extension_rejects_non_finite_numbers(self) -> None:
        raw = self.load_v3_fixture()
        raw["records"][0]["source_extension"] = {
            "li.synthetic.bad": {"nested": [1, float("inf")]}
        }
        with self.assertRaisesRegex(ValueError, "finite JSON number"):
            Bundle.from_dict(raw)

    def test_nested_source_extension_is_isolated_from_input_and_output(self) -> None:
        raw = self.load_v3_fixture()
        raw["records"][0]["source_extension"]["li.synthetic.nested"] = {
            "values": [1, 2]
        }
        bundle = Bundle.from_dict(raw)
        document = self.record_by_id(bundle, "rec_v3_document_001")
        expected = {"values": [1, 2]}

        raw["records"][0]["source_extension"]["li.synthetic.nested"]["values"].append(3)
        self.assertEqual(document.source_extension["li.synthetic.nested"], expected)

        exported = bundle.to_dict()
        exported["records"][0]["source_extension"]["li.synthetic.nested"][
            "values"
        ].append(4)
        self.assertEqual(document.source_extension["li.synthetic.nested"], expected)


    def test_bundle_document_and_table_row_accessors(self) -> None:
        bundle = self.parsed_v3_bundle()
        self.assertEqual(len(bundle.documents), 1)
        self.assertEqual(bundle.documents[0].record_id, "rec_v3_document_001")
        self.assertEqual(len(bundle.table_rows), 2)
        self.assertEqual(
            [record.record_id for record in bundle.table_rows],
            ["rec_v3_phone_row_001", "rec_v3_task_row_001"],
        )
        v2 = Bundle.from_dict(self.load_v2_fixture())
        self.assertEqual(v2.documents, ())
        self.assertEqual(v2.table_rows, ())


    def test_bundle_summary_counts_kinds_and_measurements(self) -> None:
        summary = self.parsed_v3_bundle().summary()
        self.assertEqual(summary["evidence_count"], 4)
        self.assertEqual(summary["record_count"], 4)
        self.assertEqual(summary["event_count"], 1)
        self.assertEqual(summary["document_count"], 1)
        self.assertEqual(summary["table_row_count"], 2)
        self.assertEqual(summary["measurement_count"], 2)
        self.assertEqual(summary["collection_snapshot_count"], 0)
        self.assertEqual(summary["collection_membership_count"], 0)


    def test_dashed_page_key_is_normalized(self) -> None:
        raw = self.load_v3_fixture()
        raw["records"][1]["page_key"] = "01234567-89AB-CDEF-0123-456789ABCDEF"
        bundle = Bundle.from_dict(raw)
        row = self.record_by_id(bundle, "rec_v3_phone_row_001")
        self.assertEqual(row.page_key, "0123456789abcdef0123456789abcdef")
        self.assertEqual(
            bundle.to_dict()["records"][1]["page_key"],
            "0123456789abcdef0123456789abcdef",
        )


if __name__ == "__main__":
    unittest.main()
