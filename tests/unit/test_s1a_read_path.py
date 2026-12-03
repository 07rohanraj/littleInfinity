from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend" / "src"))

from littleinfinity.domain.records import AuthorRole, Bundle
from littleinfinity.retrieval.lexical import search_exact
from littleinfinity.retrieval.timeline import UNKNOWN_DATE_KEY, project_timeline


class SyntheticReadPathTests(unittest.TestCase):
    fixture_path = ROOT / "tests" / "fixtures" / "synthetic" / "minimal_bundle.json"

    def parsed_bundle(self) -> Bundle:
        raw = json.loads(self.fixture_path.read_text(encoding="utf-8"))
        return Bundle.from_dict(raw)

    def group_by_key(self, bundle: Bundle, key: str):
        for group in project_timeline(bundle):
            if group.key == key:
                return group
        self.fail(f"missing timeline group {key}")

    def test_exact_phrase_search_is_case_insensitive_and_stable(self) -> None:
        bundle = self.parsed_bundle()
        hits = search_exact(bundle, "WATERCOLOR")
        self.assertEqual(
            tuple(hit.record_id for hit in hits),
            (
                "rec_synth_assistant_001",
                "rec_synth_note_001",
                "rec_synth_user_001",
            ),
        )
        first = hits[0]
        self.assertEqual(first.author_role, "assistant")
        self.assertEqual(first.actor_id, "agent_synth")
        self.assertEqual(first.time_precision, "second")
        self.assertEqual(first.timezone_status, "explicit_offset")
        self.assertEqual(first.evidence_ids, ("ev_synth_assistant_001",))
        self.assertEqual(hits[1].occurred_on, "2026-01-15")
        self.assertEqual(hits[1].timezone_status, "explicit_offset")

    def test_source_filter(self) -> None:
        bundle = self.parsed_bundle()
        hits = search_exact(bundle, "watercolor", source_id="src_synth_note")
        self.assertEqual(tuple(hit.record_id for hit in hits), ("rec_synth_note_001",))

    def test_author_filter(self) -> None:
        bundle = self.parsed_bundle()
        hits = search_exact(bundle, "watercolor", author_role=AuthorRole.ASSISTANT)
        self.assertEqual(tuple(hit.record_id for hit in hits), ("rec_synth_assistant_001",))

    def test_date_filter_uses_declared_local_date(self) -> None:
        bundle = self.parsed_bundle()
        hits = search_exact(bundle, "watercolor", date="2026-01-15")
        self.assertEqual(tuple(hit.record_id for hit in hits), ("rec_synth_note_001",))

    def test_local_search_excluded_records_are_not_matched(self) -> None:
        bundle = self.parsed_bundle()
        hits = search_exact(bundle, "excluded phrase")
        self.assertEqual(hits, ())
        self.assertNotIn(
            "rec_synth_excluded_001",
            {entry.record_id for group in project_timeline(bundle) for entry in group.entries},
        )

    def test_evidence_resolution(self) -> None:
        bundle = self.parsed_bundle()
        hits = search_exact(bundle, "want to learn watercolor painting")
        self.assertEqual(len(hits), 1)
        hit = hits[0]
        self.assertEqual(hit.record_id, "rec_synth_user_001")
        self.assertEqual(hit.evidence_ids, ("ev_synth_user_001",))
        self.assertEqual(len(hit.excerpts), 1)
        excerpt = hit.excerpts[0]
        self.assertEqual(excerpt.evidence_id, "ev_synth_user_001")
        self.assertEqual(excerpt.source_id, "src_synth_chat")
        self.assertEqual(excerpt.source_record_id, "msg_synth_001")
        self.assertEqual(excerpt.text, "I want to learn watercolor painting.")
        self.assertEqual(excerpt.source_selector, "conversation[demo]/message[3]")

    def test_timeline_uses_original_local_calendar_date(self) -> None:
        bundle = self.parsed_bundle()
        group = self.group_by_key(bundle, "2026-01-15")
        self.assertEqual(group.date, "2026-01-15")
        self.assertEqual(
            tuple(entry.record_id for entry in group.entries),
            ("rec_synth_note_001",),
        )
        entry = group.entries[0]
        self.assertEqual(entry.source_id, "src_synth_note")
        self.assertEqual(entry.author_role, "user")
        self.assertEqual(entry.evidence_ids, ("ev_synth_note_001",))
        self.assertEqual(entry.time_precision, "second")
        self.assertEqual(entry.timezone_status, "explicit_offset")

    def test_timeline_groups_date_only_records(self) -> None:
        bundle = self.parsed_bundle()
        group = self.group_by_key(bundle, "2026-01-12")
        self.assertEqual(group.date, "2026-01-12")
        self.assertEqual(
            tuple(entry.record_id for entry in group.entries),
            ("rec_synth_date_only",),
        )
        entry = group.entries[0]
        self.assertEqual(entry.time_precision, "day")
        self.assertEqual(entry.timezone_status, "date_only")
        self.assertEqual(entry.evidence_ids, ("ev_synth_date_only",))

    def test_timeline_groups_unknown_offset_records(self) -> None:
        bundle = self.parsed_bundle()
        group = self.group_by_key(bundle, "2026-01-13")
        self.assertEqual(group.date, "2026-01-13")
        self.assertEqual(
            tuple(entry.record_id for entry in group.entries),
            ("rec_synth_unknown_zone",),
        )
        entry = group.entries[0]
        self.assertEqual(entry.time_precision, "second")
        self.assertEqual(entry.timezone_status, "unknown")
        self.assertEqual(entry.evidence_ids, ("ev_synth_unknown_zone",))

    def test_timeline_uses_unknown_bucket_for_null_occurrence(self) -> None:
        bundle = self.parsed_bundle()
        group = self.group_by_key(bundle, UNKNOWN_DATE_KEY)
        self.assertIsNone(group.date)
        self.assertEqual(
            tuple(entry.record_id for entry in group.entries),
            ("rec_synth_unknown_time",),
        )
        entry = group.entries[0]
        self.assertIsNone(entry.occurred_on)
        self.assertEqual(entry.time_precision, "unknown")
        self.assertEqual(entry.timezone_status, "absent")
        self.assertEqual(entry.evidence_ids, ("ev_synth_unknown_time",))

    def test_v2_bundle_read_path_ignores_non_event_records(self) -> None:
        path = (
            ROOT
            / "tests"
            / "fixtures"
            / "synthetic"
            / "canonical_bundle_v2.json"
        )
        bundle = Bundle.from_dict(json.loads(path.read_text(encoding="utf-8")))
        hits = search_exact(bundle, "Synthetic message with millisecond time.")
        self.assertEqual(
            tuple(hit.record_id for hit in hits),
            ("rec_v2_msg_001", "rec_v2_msg_002"),
        )
        group = self.group_by_key(bundle, "2026-02-01")
        record_ids = {entry.record_id for entry in group.entries}
        self.assertIn("rec_v2_msg_001", record_ids)
        self.assertIn("rec_v2_comment_001", record_ids)
        self.assertNotIn("rec_v2_collection_snapshot_001", record_ids)
        self.assertNotIn("rec_v2_collection_member_001", record_ids)


if __name__ == "__main__":
    unittest.main()
