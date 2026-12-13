"""Static source-neutral dispatch for the document-candidate contract.

Adapters validate structure and cover every input. No executable plugin is loaded
from a capture. Conversation trees and measurements use different canonical
contracts; they must not be flattened into this document lane.
"""
from dataclasses import dataclass
from typing import Callable, Iterable, Protocol

from littleinfinity.domain.documents import DocumentCandidate
from littleinfinity.ingestion.readers.capture import CaptureEntry, CaptureReader


class AdapterOutcome(Protocol):
    entry: CaptureEntry
    disposition: str
    document: DocumentCandidate | None


@dataclass(frozen=True)
class DocumentAdapter:
    family: str
    version: str
    validate_inventory: Callable[[tuple[CaptureEntry, ...]], None]
    outcomes: Callable[[CaptureReader], Iterable[AdapterOutcome]]


@dataclass(frozen=True)
class VerifiedDocumentUnit:
    entry: CaptureEntry
    disposition: str
    raw_bytes: bytes
    document: DocumentCandidate | None


def available_document_adapters() -> tuple[DocumentAdapter, ...]:
    from littleinfinity.ingestion.adapters import notion
    return (DocumentAdapter('notion',notion.ADAPTER_VERSION,notion.validate_inventory,notion.inventory_outcomes),)


def select_document_adapter(reader: CaptureReader) -> DocumentAdapter:
    matches=[]
    for adapter in available_document_adapters():
        try:adapter.validate_inventory(reader.inventory())
        except ValueError:continue
        matches.append(adapter)
    if len(matches)!=1:raise ValueError('capture_source_unsupported_or_ambiguous')
    adapter=matches[0]
    if reader.metadata.get('source')!=adapter.family:raise ValueError('capture_source_label_mismatch')
    return adapter


def verified_document_units(reader: CaptureReader, adapter: DocumentAdapter) -> Iterable[VerifiedDocumentUnit]:
    expected={entry.id:entry for entry in reader.inventory()}
    seen=set()
    for outcome in adapter.outcomes(reader):
        entry=outcome.entry
        if not isinstance(entry,CaptureEntry) or expected.get(entry.id)!=entry or entry.id in seen:
            raise ValueError('capture_adapter_invalid_coverage')
        seen.add(entry.id)
        raw=reader.read(entry)
        document=outcome.document
        if document is not None:
            if (not isinstance(document,DocumentCandidate) or document.source_family!=adapter.family
                    or document.adapter_version!=adapter.version or document.selector!=entry.selector
                    or document.sha256!=entry.sha256 or document.raw_bytes!=raw):
                raise ValueError('capture_adapter_contract_mismatch')
            disposition='document' if document.text.strip() else 'empty_preserved'
        else:disposition='unsupported_preserved' if raw else 'empty_preserved'
        yield VerifiedDocumentUnit(entry,disposition,raw,document)
    if seen!=set(expected):raise ValueError('capture_adapter_incomplete_coverage')
