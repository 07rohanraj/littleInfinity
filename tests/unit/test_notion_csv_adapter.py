from __future__ import annotations

import hashlib
import sqlite3
import zlib
from pathlib import Path

import pytest

from littleinfinity.domain.records import Bundle, TableRowObservationRecord
from littleinfinity.ingestion.adapters.notion_csv import (
    candidate_row_identity,
    canonical_table_rows,
    inventory_notion_csv,
    inventory_notion_csv_files,
    parse_notion_csv,
    plan_canonical_table,
    row_fingerprint,
    row_fingerprints,
)


def test_preserves_positional_duplicate_headers_and_ragged_rows() -> None:
    raw = b"Name,Name,Notes\nA,B,x\nC\n\nD,E,extra,more\nA,B,x\n"
    table = parse_notion_csv(raw, "Export/Table.csv")
    assert table.headers == ("Name", "Name", "Notes")
    assert [row.cells for row in table.rows] == [
        ("A", "B", "x"),
        ("C",),
        (),
        ("D", "E", "extra", "more"),
        ("A", "B", "x"),
    ]
    assert [row.row_number for row in table.rows] == [2, 3, 4, 5, 6]
    assert table.title == "A"
    inventory = inventory_notion_csv_files([("Export/Table.csv", raw)])
    assert inventory.coverage.duplicate_row_count == 1
    assert inventory.coverage.row_count == 5


def test_header_only_and_empty_tables_are_accepted() -> None:
    header_only = inventory_notion_csv_files([("a.csv", b"Name,Notes\n")])
    assert header_only.tables[0].headers == ("Name", "Notes")
    assert header_only.tables[0].rows == ()
    assert header_only.coverage.table_count == 1
    assert header_only.coverage.row_count == 0

    empty = inventory_notion_csv_files([("b.csv", b"")])
    assert empty.tables[0].headers == ()
    assert empty.tables[0].rows == ()
    assert empty.coverage.table_count == 1
    assert empty.coverage.identity_unlinked_row_count == 0


def test_unicode_and_dates_are_preserved_without_inference() -> None:
    raw = ("ID,Title,When\n0123456789ABCDEF0123456789ABCDEF,नमस्ते 👋,2026-12-13\n").encode()
    row = parse_notion_csv(raw, "unicode.csv").rows[0]
    assert row.cells == ("0123456789ABCDEF0123456789ABCDEF", "नमस्ते 👋", "2026-12-13")
    assert row.page_id == "0123456789abcdef0123456789abcdef"
    assert row.identity == "explicit_id"


def test_title_alone_never_links_and_same_title_can_stay_separate() -> None:
    linked = "ID,Title\n0123456789abcdef0123456789abcdef,Shared title\n"
    unlinked = "Title,Notes\nShared title,no id column\n"
    inventory = inventory_notion_csv_files([("one.csv", linked.encode()), ("two.csv", unlinked.encode())])
    assert [table.title for table in inventory.tables] == ["Shared title", "Shared title"]
    assert inventory.tables[0].rows[0].page_id == "0123456789abcdef0123456789abcdef"
    assert inventory.tables[1].rows[0].page_id is None
    assert inventory.coverage.identity_linked_row_count == 1
    assert inventory.coverage.identity_unlinked_row_count == 1


def test_dashed_uuid_is_normalised_and_missing_id_cell_stays_unlinked() -> None:
    raw = b"Page ID,Title\n01234567-89ab-cdef-0123-456789abcdef,With id\n\n"
    table = parse_notion_csv(raw, "rows.csv")
    assert table.rows[0].page_id == "0123456789abcdef0123456789abcdef"
    assert table.rows[1].page_id is None


def test_malformed_id_encoding_and_selector_fail_closed() -> None:
    with pytest.raises(ValueError, match="^notion_csv_invalid_page_id$"):
        parse_notion_csv(b"ID,Title\nnot-an-id,x\n", "a.csv")
    with pytest.raises(ValueError, match="^notion_csv_invalid_encoding$"):
        parse_notion_csv(b"Name\n\xff\n", "a.csv")
    with pytest.raises(ValueError, match="^notion_csv_invalid_selector$"):
        parse_notion_csv(b"Name\nx\n", "")


def make_capture(path: Path, files: list[tuple[str, bytes]]) -> None:
    db = sqlite3.connect(path)
    try:
        db.executescript('''
            CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT);
            CREATE TABLE file(id INTEGER PRIMARY KEY,selector TEXT,size INTEGER,sha256 TEXT);
            CREATE TABLE chunk(file_id INTEGER,seq INTEGER,raw_size INTEGER,data BLOB,PRIMARY KEY(file_id,seq));
        ''')
        db.executemany("INSERT INTO metadata VALUES (?,?)", [
            ("parser_version", "personal-export-capture-v1"), ("verified", "true"), ("source", "notion")])
        for fid, (selector, raw) in enumerate(files, 1):
            db.execute("INSERT INTO file VALUES (?,?,?,?)", (fid, selector, len(raw), hashlib.sha256(raw).hexdigest()))
            if raw:
                db.execute("INSERT INTO chunk VALUES (?,0,?,?)", (fid, len(raw), zlib.compress(raw)))
        db.commit()
    finally:
        db.close()


def test_capture_inventory_uses_only_csv_entries(tmp_path: Path) -> None:
    from littleinfinity.ingestion.readers.capture import CaptureReader

    path = tmp_path / "capture.sqlite"
    make_capture(path, [
        ("Table.csv", b"ID,Title\n0123456789abcdef0123456789abcdef,Row\n"),
        ("Page 0123456789abcdef0123456789abcdef.md", b"# Page\n"),
    ])
    with CaptureReader(path) as reader:
        inventory = inventory_notion_csv(reader)
    assert [table.selector for table in inventory.tables] == ["Table.csv"]
    assert inventory.coverage.table_count == 1
    assert inventory.coverage.identity_linked_row_count == 1


def canonical_base(
    table,
    *,
    selector: str | None = None,
    headers: tuple[str, ...] | None = None,
    title: str | None = None,
) -> TableRowObservationRecord:
    raw = {
        "schema_version": 3,
        "record_id": "rec_base",
        "record_kind": "table_row_observation",
        "source_id": "src_notion",
        "source_record_id": "table_1",
        "import_batch_id": "batch_1",
        "actor_id": "self",
        "author_role": "user",
        "observed_at": {
            "value": None,
            "precision": "unknown",
            "timezone_status": "absent",
            "original": None,
        },
        "imported_at": {
            "value": "2026-12-13T00:00:00+00:00",
            "precision": "second",
            "timezone_status": "explicit_offset",
            "original": "2026-12-13T00:00:00+00:00",
        },
        "table_selector": table.selector if selector is None else selector,
        "table_title": table.title if title is None else title,
        "row_number": 1,
        "headers": list(table.headers if headers is None else headers),
        "cells": [],
        "evidence_ids": ["ev_1"],
        "privacy": {
            "local_search": True,
            "local_analysis": True,
            "external_ai": False,
        },
        "metadata": {},
    }
    return TableRowObservationRecord.from_dict(raw, field="base", version=3)


def test_canonical_mapping_preserves_rows_without_inference() -> None:
    table = parse_notion_csv(b"Name,Name,Notes\nA,B,x\nC\n", "Table.csv")
    records = canonical_table_rows(
        table, base=canonical_base(table), record_id=lambda row: f"rec_row_{row.row_number}"
    )
    assert [row.record_id for row in records] == ["rec_row_2", "rec_row_3"]
    assert records[0].headers == ("Name", "Name", "Notes")
    assert records[0].cells == ("A", "B", "x")
    assert records[1].cells == ("C",)
    assert all(row.measurements == () for row in records)
    assert all(row.page_key is None for row in records)
    assert all(row.table_selector == "Table.csv" for row in records)
    assert all(row.table_title == "A" for row in records)


def test_canonical_mapping_normalises_explicit_page_id() -> None:
    raw = b"ID,Title\n01234567-89ab-cdef-0123-456789abcdef,With id\n"
    table = parse_notion_csv(raw, "rows.csv")
    records = canonical_table_rows(
        table, base=canonical_base(table), record_id=lambda row: "rec_linked"
    )
    assert records[0].page_key == "0123456789abcdef0123456789abcdef"
    assert records[0].cells == ("01234567-89ab-cdef-0123-456789abcdef", "With id")


def test_canonical_mapping_requires_matching_base_metadata() -> None:
    table = parse_notion_csv(b"Title\nX\n", "one.csv")
    other = parse_notion_csv(b"Title\nX\n", "two.csv")
    with pytest.raises(ValueError, match="notion_csv_base_table_selector_mismatch"):
        canonical_table_rows(table, base=canonical_base(other), record_id=lambda row: "rec")
    with pytest.raises(ValueError, match="notion_csv_base_headers_mismatch"):
        canonical_table_rows(
            table, base=canonical_base(table, headers=("Other",)), record_id=lambda row: "rec"
        )
    with pytest.raises(ValueError, match="notion_csv_base_title_mismatch"):
        canonical_table_rows(
            table, base=canonical_base(table, title="Other"), record_id=lambda row: "rec"
        )


def test_canonical_mapping_header_only_table_returns_no_records() -> None:
    table = parse_notion_csv(b"Name,Notes\n", "header.csv")
    assert canonical_table_rows(table, base=canonical_base(table), record_id=lambda row: "rec") == ()


def test_canonical_mapping_records_form_a_valid_v3_bundle() -> None:
    table = parse_notion_csv(b"Name,Notes\nA,x\nB\n", "Table.csv")
    records = canonical_table_rows(
        table, base=canonical_base(table), record_id=lambda row: f"rec_row_{row.row_number}"
    )
    raw = {
        "schema_version": 3,
        "evidence": [
            {
                "evidence_id": "ev_1",
                "source_id": "src_notion",
                "source_record_id": "table_1",
                "retained_text": "Name,Notes\nA,x\nB\n",
                "source_selector": "Table.csv",
                "provenance": {
                    "parser": "notion_csv",
                    "parser_version": "notion-csv-v1",
                    "source_checksum": "sha256:synthetic",
                },
                "source_extension": {"li.synthetic.notion.csv": "table"},
            }
        ],
        "records": [record.to_dict() for record in records],
    }
    bundle = Bundle.from_dict(raw)
    assert len(bundle.records) == 2
    assert bundle.to_dict() == raw


def test_row_fingerprint_is_stable_and_shape_sensitive() -> None:
    table = parse_notion_csv(b"Name,Notes\nA,x\n", "Table.csv")
    fingerprint = row_fingerprint(table, table.rows[0])
    assert fingerprint == row_fingerprint(table, table.rows[0])
    assert len(fingerprint) == 64
    changed_cells = parse_notion_csv(b"Name,Notes\nB,x\n", "Table.csv")
    assert row_fingerprint(changed_cells, changed_cells.rows[0]) != fingerprint
    changed_headers = parse_notion_csv(b"Name,Tag\nA,x\n", "Table.csv")
    assert row_fingerprint(changed_headers, changed_headers.rows[0]) != fingerprint
    changed_table = parse_notion_csv(b"Name,Notes\nA,x\n", "Other.csv")
    assert row_fingerprint(changed_table, changed_table.rows[0]) != fingerprint


def test_row_fingerprints_number_duplicate_rows() -> None:
    table = parse_notion_csv(b"Name,Notes\nA,x\nA,x\nB,y\n", "Table.csv")
    fingerprints = row_fingerprints(table)
    assert len(fingerprints) == 3
    assert fingerprints[0][0] == fingerprints[1][0]
    assert (fingerprints[0][1], fingerprints[1][1]) == (0, 1)
    assert fingerprints[2][0] != fingerprints[0][0]
    assert fingerprints[2][1] == 0


def test_candidate_row_identity_prefers_explicit_page_id() -> None:
    raw = b"ID,Title\n01234567-89ab-cdef-0123-456789abcdef,With id\n"
    table = parse_notion_csv(raw, "rows.csv")
    assert (
        candidate_row_identity(table, table.rows[0], occurrence=7)
        == "page_0123456789abcdef0123456789abcdef"
    )


def test_candidate_row_identity_uses_fingerprint_and_occurrence() -> None:
    table = parse_notion_csv(b"Name\nA\nA\n", "Table.csv")
    fingerprints = row_fingerprints(table)
    first = candidate_row_identity(table, table.rows[0], occurrence=0)
    second = candidate_row_identity(table, table.rows[1], occurrence=1)
    assert first == f"row_{fingerprints[0][0]}_0"
    assert second == f"row_{fingerprints[1][0]}_1"
    assert first != second
    with pytest.raises(ValueError, match="notion_csv_invalid_occurrence"):
        candidate_row_identity(table, table.rows[0], occurrence=-1)


def test_canonical_table_plan_distinguishes_duplicate_unlinked_rows() -> None:
    table = parse_notion_csv(b"Name\nA\nA\nB\n", "Table.csv")
    plan = plan_canonical_table(table, base=canonical_base(table))
    assert plan.row_count == 3
    assert plan.duplicate_row_count == 1
    assert plan.linked_row_count == 0
    assert plan.unlinked_row_count == 3
    assert plan.rows[0].fingerprint == plan.rows[1].fingerprint
    assert plan.rows[0].candidate_id != plan.rows[1].candidate_id
    assert [record.record_id for record in plan.records] == [
        row.candidate_id for row in plan.rows
    ]


def test_canonical_table_plan_links_unique_explicit_page_ids() -> None:
    raw = (
        b"ID,Title\n"
        b"00000000000000000000000000000001,A\n"
        b"00000000000000000000000000000002,B\n"
    )
    table = parse_notion_csv(raw, "rows.csv")
    plan = plan_canonical_table(table, base=canonical_base(table, title="A"))
    assert plan.linked_row_count == 2
    assert plan.unlinked_row_count == 0
    assert plan.duplicate_row_count == 0
    assert [row.candidate_id for row in plan.rows] == [
        "page_00000000000000000000000000000001",
        "page_00000000000000000000000000000002",
    ]


def test_canonical_table_plan_fails_closed_on_duplicate_explicit_ids() -> None:
    raw = (
        b"ID,Title\n"
        b"00000000000000000000000000000001,A\n"
        b"00000000000000000000000000000001,B\n"
    )
    table = parse_notion_csv(raw, "rows.csv")
    with pytest.raises(ValueError, match="notion_csv_duplicate_candidate_identity"):
        plan_canonical_table(table, base=canonical_base(table))


def test_canonical_table_plan_header_only_is_empty() -> None:
    table = parse_notion_csv(b"Name,Notes\n", "header.csv")
    plan = plan_canonical_table(table, base=canonical_base(table))
    assert plan.row_count == 0
    assert plan.records == ()


def test_canonical_mapping_rejects_invalid_record_id() -> None:
    table = parse_notion_csv(b"Name\nA\n", "Table.csv")
    with pytest.raises(ValueError, match="stable identifier"):
        canonical_table_rows(table, base=canonical_base(table), record_id=lambda row: "bad id")


def test_candidate_row_identity_rejects_boolean_occurrence() -> None:
    table = parse_notion_csv(b"Name\nA\n", "Table.csv")
    with pytest.raises(ValueError, match="notion_csv_invalid_occurrence"):
        candidate_row_identity(table, table.rows[0], occurrence=True)


def test_canonical_table_plan_rejects_mismatched_base() -> None:
    table = parse_notion_csv(b"Title\nX\n", "one.csv")
    other = parse_notion_csv(b"Title\nX\n", "two.csv")
    with pytest.raises(ValueError, match="notion_csv_base_table_selector_mismatch"):
        plan_canonical_table(table, base=canonical_base(other))


def test_canonical_table_plan_summary_is_redaction_safe() -> None:
    table = parse_notion_csv(b"Name\nA\nA\nB\n", "Table.csv")
    summary = plan_canonical_table(table, base=canonical_base(table)).summary()
    assert summary == {
        "table_selector": "Table.csv",
        "table_title": "A",
        "row_count": 3,
        "linked_row_count": 0,
        "unlinked_row_count": 3,
        "duplicate_row_count": 1,
    }
    assert "A" not in {summary["table_selector"]}
