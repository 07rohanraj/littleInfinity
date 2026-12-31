"""Notion CSV table-candidate adapter.

The reader preserves CSV evidence as ``unsupported_preserved`` until a reviewed
canonical table extension is wired into reviewed import. This helper converts
already-verified capture bytes into positional, lossless row candidates: headers
and cells keep their original order and duplicates, ragged rows are never padded
or dropped, and page identity comes only from an explicit validated ID column.
Table titles are reported for review but never used as identity. A caller with a
validated base record can map a table into canonical v3 row observations without
inferring dates, metrics, or page identity. A versioned fingerprint helper supports
reimport identity for rows without an explicit page ID.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import re
from dataclasses import dataclass, replace
from pathlib import PurePosixPath
from typing import Callable, Iterable

from littleinfinity.domain.records import TableRowObservationRecord
from littleinfinity.domain.validation import require_id
from littleinfinity.ingestion.readers.capture import CaptureReader


ADAPTER_VERSION = "notion-csv-v1"
ID_HEADERS = {"id", "page id"}
TITLE_HEADERS = {"title", "name"}
_ID = re.compile(
    r"^(?:[0-9a-fA-F]{32}|[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}"
    r"-[0-9a-fA-F]{4}-[0-9a-fA-F]{12})$"
)


@dataclass(frozen=True)
class NotionCsvRow:
    table_selector: str
    row_number: int
    cells: tuple[str, ...]
    page_id: str | None

    @property
    def identity(self) -> str:
        return "explicit_id" if self.page_id is not None else "unlinked"


@dataclass(frozen=True)
class NotionCsvTable:
    selector: str
    headers: tuple[str, ...]
    rows: tuple[NotionCsvRow, ...]
    title: str = ""


@dataclass(frozen=True)
class NotionCsvCoverage:
    table_count: int
    row_count: int
    identity_linked_row_count: int
    identity_unlinked_row_count: int
    duplicate_row_count: int


@dataclass(frozen=True)
class NotionCsvInventory:
    tables: tuple[NotionCsvTable, ...]
    coverage: NotionCsvCoverage


@dataclass(frozen=True)
class NotionCsvRowPlan:
    row_number: int
    candidate_id: str
    fingerprint: str
    occurrence: int
    explicit_page_id: bool


@dataclass(frozen=True)
class NotionCsvTablePlan:
    table_selector: str
    table_title: str
    rows: tuple[NotionCsvRowPlan, ...]
    records: tuple[TableRowObservationRecord, ...]
    linked_row_count: int
    unlinked_row_count: int
    duplicate_row_count: int

    @property
    def row_count(self) -> int:
        return len(self.rows)

    def summary(self) -> dict[str, int | str]:
        return {
            "table_selector": self.table_selector,
            "table_title": self.table_title,
            "row_count": self.row_count,
            "linked_row_count": self.linked_row_count,
            "unlinked_row_count": self.unlinked_row_count,
            "duplicate_row_count": self.duplicate_row_count,
        }


def _normalise_header(value: str) -> str:
    return " ".join(value.strip().lower().replace("_", " ").replace("-", " ").split())


def _column(headers: tuple[str, ...], aliases: set[str]) -> int | None:
    for index, header in enumerate(headers):
        if _normalise_header(header) in aliases:
            return index
    return None


def _validated_page_id(value: str) -> str | None:
    value = value.strip()
    if not value:
        return None
    if not _ID.fullmatch(value):
        raise ValueError("notion_csv_invalid_page_id")
    return value.replace("-", "").lower()


def _validate_selector(selector: str) -> None:
    if not isinstance(selector, str) or not selector or len(selector) > 4096 or "\x00" in selector:
        raise ValueError("notion_csv_invalid_selector")


def parse_notion_csv(raw: bytes, selector: str) -> NotionCsvTable:
    """Parse one CSV evidence file without inferring identity, dates or status."""
    _validate_selector(selector)
    if not isinstance(raw, bytes):
        raise ValueError("notion_csv_invalid_content")
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ValueError("notion_csv_invalid_encoding") from None
    try:
        parsed = list(csv.reader(io.StringIO(text), strict=True))
    except csv.Error:
        raise ValueError("notion_csv_malformed") from None
    if not parsed:
        return NotionCsvTable(selector=selector, headers=(), rows=())
    headers = tuple(parsed[0])
    id_column = _column(headers, ID_HEADERS)
    title_column = _column(headers, TITLE_HEADERS)
    rows: list[NotionCsvRow] = []
    for offset, cells in enumerate(parsed[1:], start=2):
        page_id = None
        if id_column is not None and id_column < len(cells):
            page_id = _validated_page_id(cells[id_column])
        rows.append(NotionCsvRow(selector, offset, tuple(cells), page_id))
    title = ""
    if rows and title_column is not None and title_column < len(rows[0].cells):
        title = rows[0].cells[title_column].strip()
    return NotionCsvTable(selector, headers, tuple(rows), title)


def _summarise(tables: Iterable[NotionCsvTable]) -> NotionCsvInventory:
    kept: list[NotionCsvTable] = []
    row_count = linked = duplicates = 0
    for table in tables:
        kept.append(table)
        seen: set[tuple[str, ...]] = set()
        for row in table.rows:
            row_count += 1
            linked += int(row.page_id is not None)
            duplicates += int(row.cells in seen)
            seen.add(row.cells)
    return NotionCsvInventory(
        tables=tuple(kept),
        coverage=NotionCsvCoverage(
            table_count=len(kept),
            row_count=row_count,
            identity_linked_row_count=linked,
            identity_unlinked_row_count=row_count - linked,
            duplicate_row_count=duplicates,
        ),
    )


def inventory_notion_csv(reader: CaptureReader) -> NotionCsvInventory:
    """Read only ``.csv`` entries through the verified capture reader."""
    tables = (
        parse_notion_csv(reader.read(entry), entry.selector)
        for entry in reader.inventory()
        if PurePosixPath(entry.selector).suffix.lower() == ".csv"
    )
    return _summarise(tables)


def inventory_notion_csv_files(files: Iterable[tuple[str, bytes]]) -> NotionCsvInventory:
    """Inventory CSV tables from synthetic ``(selector, bytes)`` pairs."""
    tables = (
        parse_notion_csv(raw, selector)
        for selector, raw in files
        if PurePosixPath(selector).suffix.lower() == ".csv"
    )
    return _summarise(tables)


def canonical_table_rows(
    table: NotionCsvTable,
    *,
    base: TableRowObservationRecord,
    record_id: Callable[[NotionCsvRow], str],
) -> tuple[TableRowObservationRecord, ...]:
    """Map verified CSV rows onto a validated canonical-v3 base record.

    The base record supplies source, batch, attribution, time, evidence, privacy
    and extension context. Row-specific fields come only from the verified table
    and row. Measurements stay empty: CSV cells are preserved as text rather than
    guessed into typed dates or metrics.
    """
    if base.table_selector != table.selector:
        raise ValueError("notion_csv_base_table_selector_mismatch")
    if base.headers != table.headers:
        raise ValueError("notion_csv_base_headers_mismatch")
    if base.table_title != table.title:
        raise ValueError("notion_csv_base_title_mismatch")
    records: list[TableRowObservationRecord] = []
    for row in table.rows:
        identifier = require_id(
            record_id(row), field=f"record_id for row {row.row_number}"
        )
        records.append(
            replace(
                base,
                record_id=identifier,
                row_number=row.row_number,
                cells=row.cells,
                page_key=row.page_id,
                measurements=(),
            )
        )
    return tuple(records)


ROW_FINGERPRINT_VERSION = "notion-csv-row-v1"


def row_fingerprint(table: NotionCsvTable, row: NotionCsvRow) -> str:
    """Fingerprint a row's table/header/cell shape, not its position or title.

    This is not a replacement for an explicit page ID. Callers that need row
    identity add a deterministic occurrence number for repeated fingerprints
    and keep edited or ambiguous matches reviewable.
    """
    payload = json.dumps(
        {
            "version": ROW_FINGERPRINT_VERSION,
            "table_selector": table.selector,
            "headers": list(table.headers),
            "cells": list(row.cells),
        },
        ensure_ascii=False,
        separators=(",", ":"),
        sort_keys=True,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def row_fingerprints(table: NotionCsvTable) -> tuple[tuple[str, int], ...]:
    """Return ``(fingerprint, zero-based occurrence)`` for rows in source order."""
    counts: dict[str, int] = {}
    result: list[tuple[str, int]] = []
    for row in table.rows:
        fingerprint = row_fingerprint(table, row)
        occurrence = counts.get(fingerprint, 0)
        counts[fingerprint] = occurrence + 1
        result.append((fingerprint, occurrence))
    return tuple(result)


def candidate_row_identity(
    table: NotionCsvTable, row: NotionCsvRow, *, occurrence: int = 0
) -> str:
    """Return a deterministic candidate ID, not a final persisted identity.

    An explicit validated page ID takes precedence. Otherwise the identity is the
    versioned fingerprint plus a caller-supplied zero-based occurrence number, so
    duplicate rows stay distinct and edited cells change the fingerprint. A
    coordinator must still treat changed or ambiguous rows as reviewable.
    """
    if row.page_id is not None:
        return "page_" + row.page_id
    if type(occurrence) is not int or occurrence < 0:
        raise ValueError("notion_csv_invalid_occurrence")
    return f"row_{row_fingerprint(table, row)}_{occurrence}"


def plan_canonical_table(
    table: NotionCsvTable, *, base: TableRowObservationRecord
) -> NotionCsvTablePlan:
    """Build a validated, non-persistent plan for one verified CSV table.

    Candidate identities make duplicate unlinked rows distinct by occurrence.
    Repeated explicit page IDs are ambiguous, so the plan fails closed instead
    of returning records that could not share a valid bundle.
    """
    fingerprints = row_fingerprints(table)
    rows = tuple(
        NotionCsvRowPlan(
            row_number=row.row_number,
            candidate_id=candidate_row_identity(
                table, row, occurrence=occurrence
            ),
            fingerprint=fingerprint,
            occurrence=occurrence,
            explicit_page_id=row.page_id is not None,
        )
        for row, (fingerprint, occurrence) in zip(
            table.rows, fingerprints, strict=True
        )
    )
    identities = [row.candidate_id for row in rows]
    if len(set(identities)) != len(identities):
        raise ValueError("notion_csv_duplicate_candidate_identity")
    identity_by_row = {row.row_number: row.candidate_id for row in rows}
    records = canonical_table_rows(
        table,
        base=base,
        record_id=lambda row: identity_by_row[row.row_number],
    )
    linked = sum(row.explicit_page_id for row in rows)
    duplicates = sum(row.occurrence > 0 for row in rows)
    return NotionCsvTablePlan(
        table_selector=table.selector,
        table_title=table.title,
        rows=rows,
        records=records,
        linked_row_count=linked,
        unlinked_row_count=len(rows) - linked,
        duplicate_row_count=duplicates,
    )
