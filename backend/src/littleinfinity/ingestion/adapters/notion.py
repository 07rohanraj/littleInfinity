"""Notion Markdown adapter. CSV evidence remains explicitly unmapped."""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Iterator

from littleinfinity.domain.documents import DocumentCandidate
from littleinfinity.ingestion.readers.capture import CaptureEntry, CaptureReader


PAGE_ID = re.compile(r"(?:^|[ /])([0-9a-fA-F]{32})\.md$")
ADAPTER_VERSION = "notion-markdown-v1"


@dataclass(frozen=True)
class NotionOutcome:
    entry: CaptureEntry
    disposition: str
    document: DocumentCandidate | None = None


def validate_inventory(entries: tuple[CaptureEntry, ...]) -> None:
    page_ids: set[str] = set()
    for entry in entries:
        if PurePosixPath(entry.selector).suffix.lower() != ".md":
            continue
        match = PAGE_ID.search(entry.selector)
        if not match:
            raise ValueError("notion_invalid_page_id")
        page_id = match.group(1).lower()
        if page_id in page_ids:
            raise ValueError("notion_duplicate_page_id")
        page_ids.add(page_id)
    if not page_ids:
        raise ValueError("notion_ambiguous_source")


def inventory_outcomes(reader: CaptureReader) -> Iterator[NotionOutcome]:
    entries = reader.inventory()
    validate_inventory(entries)
    for entry in entries:
        raw = reader.read(entry)
        if PurePosixPath(entry.selector).suffix.lower() != ".md":
            yield NotionOutcome(entry, "unsupported_preserved")
            continue
        match = PAGE_ID.search(entry.selector)
        assert match is not None
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            raise ValueError("notion_invalid_encoding") from None
        title = next((line[2:].strip() for line in text.splitlines() if line.startswith("# ")), "")
        document = DocumentCandidate(
            source_family="notion", source_key=match.group(1).lower(), selector=entry.selector,
            sha256=entry.sha256, raw_bytes=raw, text=text, title=title,
            adapter_version=ADAPTER_VERSION,
        )
        yield NotionOutcome(entry, "empty_preserved" if not text.strip() else "document", document)


def stream_documents(reader: CaptureReader) -> Iterator[DocumentCandidate]:
    for outcome in inventory_outcomes(reader):
        if outcome.document is not None:
            yield outcome.document
