from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum
from typing import Any, Mapping

from .time import TimePrecision, TimezoneStatus, TemporalValue
from .validation import (
    reject_unknown_fields,
    require_bool,
    require_id,
    require_int,
    require_list,
    require_mapping,
    require_present,
    require_string,
    require_string_map,
)

SCHEMA_VERSION = 1
EVENT_TYPES = frozenset({"message_sent"})
OWNER_ACTOR = "self"
NAMESPACE_RE = re.compile(r"^[a-z0-9]+(?:\.[a-z0-9_-]+)+$")
SOURCE_ORIGIN_EVIDENCE_INVARIANT = (
    "every referenced evidence item must match the event source_id and source_record_id; "
    "cross-record links require an explicit separate relationship"
)


class RecordKind(str, Enum):
    EVENT = "event"


class AuthorRole(str, Enum):
    USER = "user"
    ASSISTANT = "assistant"
    OTHER = "other"


def _parse_enum(enum_type: type[Enum], raw: Any, *, field: str) -> Enum:
    text = require_string(raw, field=field)
    try:
        return enum_type(text)
    except ValueError as exc:
        allowed = [item.value for item in enum_type]
        raise ValueError(f"{field} must be one of {allowed}; got {text!r}") from exc


def _validate_json_value(value: Any, *, field: str) -> None:
    if value is None or isinstance(value, (bool, int, float, str)):
        return
    if isinstance(value, list):
        for index, item in enumerate(value):
            _validate_json_value(item, field=f"{field}[{index}]")
        return
    raw = require_mapping(value, field=field)
    for key, item in raw.items():
        name = require_string(key, field=f"{field} key")
        _validate_json_value(item, field=f"{field}.{name}")


def _parse_extension(raw: Any, *, field: str) -> dict[str, Any]:
    source = require_mapping(raw, field=field)
    result: dict[str, Any] = {}
    for key, item in source.items():
        name = require_string(key, field=f"{field} key")
        if not NAMESPACE_RE.fullmatch(name):
            raise ValueError(
                f"{field} key must be namespaced with at least one dot; got {name!r}"
            )
        _validate_json_value(item, field=f"{field}.{name}")
        result[name] = item
    return result


@dataclass(frozen=True)
class SourceProvenance:
    parser: str
    parser_version: str
    source_checksum: str | None

    @classmethod
    def from_dict(cls, raw: Any, *, field: str) -> "SourceProvenance":
        source = require_mapping(raw, field=field)
        reject_unknown_fields(
            source,
            {"parser", "parser_version", "source_checksum"},
            field=field,
        )
        checksum_raw = source.get("source_checksum")
        checksum = None
        if checksum_raw is not None:
            checksum = require_string(checksum_raw, field=f"{field}.source_checksum")
        return cls(
            require_string(
                require_present(source, "parser", field=field),
                field=f"{field}.parser",
            ),
            require_string(
                require_present(source, "parser_version", field=field),
                field=f"{field}.parser_version",
            ),
            checksum,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "parser": self.parser,
            "parser_version": self.parser_version,
            "source_checksum": self.source_checksum,
        }


@dataclass(frozen=True)
class Privacy:
    local_search: bool
    local_analysis: bool
    external_ai: bool

    @classmethod
    def from_dict(cls, raw: Any, *, field: str) -> "Privacy":
        source = require_mapping(raw, field=field)
        reject_unknown_fields(
            source,
            {"local_search", "local_analysis", "external_ai"},
            field=field,
        )
        return cls(
            require_bool(
                require_present(source, "local_search", field=field),
                field=f"{field}.local_search",
            ),
            require_bool(
                require_present(source, "local_analysis", field=field),
                field=f"{field}.local_analysis",
            ),
            require_bool(
                require_present(source, "external_ai", field=field),
                field=f"{field}.external_ai",
            ),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "local_search": self.local_search,
            "local_analysis": self.local_analysis,
            "external_ai": self.external_ai,
        }


@dataclass(frozen=True)
class Evidence:
    evidence_id: str
    source_id: str
    source_record_id: str
    retained_text: str
    source_selector: str
    provenance: SourceProvenance
    source_extension: dict[str, Any]

    @classmethod
    def from_dict(cls, raw: Any, *, field: str) -> "Evidence":
        source = require_mapping(raw, field=field)
        reject_unknown_fields(
            source,
            {
                "evidence_id",
                "source_id",
                "source_record_id",
                "retained_text",
                "source_selector",
                "provenance",
                "source_extension",
            },
            field=field,
        )
        return cls(
            require_id(
                require_present(source, "evidence_id", field=field),
                field=f"{field}.evidence_id",
            ),
            require_id(
                require_present(source, "source_id", field=field),
                field=f"{field}.source_id",
            ),
            require_id(
                require_present(source, "source_record_id", field=field),
                field=f"{field}.source_record_id",
            ),
            require_string(
                require_present(source, "retained_text", field=field),
                field=f"{field}.retained_text",
            ),
            require_string(
                require_present(source, "source_selector", field=field),
                field=f"{field}.source_selector",
            ),
            SourceProvenance.from_dict(
                require_present(source, "provenance", field=field),
                field=f"{field}.provenance",
            ),
            _parse_extension(
                require_present(source, "source_extension", field=field),
                field=f"{field}.source_extension",
            ),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "evidence_id": self.evidence_id,
            "source_id": self.source_id,
            "source_record_id": self.source_record_id,
            "retained_text": self.retained_text,
            "source_selector": self.source_selector,
            "provenance": self.provenance.to_dict(),
            "source_extension": dict(self.source_extension),
        }


@dataclass(frozen=True)
class EventRecord:
    schema_version: int
    record_id: str
    record_kind: RecordKind
    event_type: str
    source_id: str
    source_record_id: str
    import_batch_id: str
    actor_id: str
    author_role: AuthorRole
    occurred_at: TemporalValue
    recorded_at: TemporalValue
    imported_at: TemporalValue
    language: str
    title: str
    content: str
    evidence_ids: tuple[str, ...]
    privacy: Privacy
    metadata: dict[str, str]

    @classmethod
    def from_dict(cls, raw: Any, *, field: str) -> "EventRecord":
        source = require_mapping(raw, field=field)
        reject_unknown_fields(
            source,
            {
                "schema_version",
                "record_id",
                "record_kind",
                "event_type",
                "source_id",
                "source_record_id",
                "import_batch_id",
                "actor_id",
                "author_role",
                "occurred_at",
                "recorded_at",
                "imported_at",
                "language",
                "title",
                "content",
                "evidence_ids",
                "privacy",
                "metadata",
            },
            field=field,
        )

        version = require_int(
            require_present(source, "schema_version", field=field),
            field=f"{field}.schema_version",
        )
        if version != SCHEMA_VERSION:
            raise ValueError(
                f"{field}.schema_version must be {SCHEMA_VERSION}; got {version}"
            )

        kind = _parse_enum(
            RecordKind,
            require_present(source, "record_kind", field=field),
            field=f"{field}.record_kind",
        )
        if kind is not RecordKind.EVENT:
            raise ValueError(f"{field}.record_kind must be 'event'")

        event_type = require_string(
            require_present(source, "event_type", field=field),
            field=f"{field}.event_type",
        )
        if event_type not in EVENT_TYPES:
            raise ValueError(
                f"{field}.event_type must be one of {sorted(EVENT_TYPES)}; got {event_type!r}"
            )

        actor_id = require_id(
            require_present(source, "actor_id", field=field),
            field=f"{field}.actor_id",
        )
        author_role = _parse_enum(
            AuthorRole,
            require_present(source, "author_role", field=field),
            field=f"{field}.author_role",
        )
        if author_role is AuthorRole.ASSISTANT and actor_id == OWNER_ACTOR:
            raise ValueError(
                f"{field}: assistant-authored record must not use owner actor {OWNER_ACTOR!r}"
            )

        occurred_at = TemporalValue.from_dict(
            require_present(source, "occurred_at", field=field),
            field=f"{field}.occurred_at",
        )
        recorded_at = TemporalValue.from_dict(
            require_present(source, "recorded_at", field=field),
            field=f"{field}.recorded_at",
        )
        imported_at = TemporalValue.from_dict(
            require_present(source, "imported_at", field=field),
            field=f"{field}.imported_at",
        )
        if (
            imported_at.precision is not TimePrecision.SECOND
            or imported_at.timezone_status is not TimezoneStatus.EXPLICIT_OFFSET
        ):
            raise ValueError(
                f"{field}.imported_at must be a known timestamp with an explicit offset"
            )

        raw_ids = require_list(
            require_present(source, "evidence_ids", field=field),
            field=f"{field}.evidence_ids",
        )
        if not raw_ids:
            raise ValueError(f"{field}.evidence_ids must not be empty")
        evidence_ids = tuple(
            require_id(item, field=f"{field}.evidence_ids[{index}]")
            for index, item in enumerate(raw_ids)
        )
        if len(set(evidence_ids)) != len(evidence_ids):
            raise ValueError(f"{field}.evidence_ids must not contain duplicates")

        return cls(
            version,
            require_id(
                require_present(source, "record_id", field=field),
                field=f"{field}.record_id",
            ),
            kind,
            event_type,
            require_id(
                require_present(source, "source_id", field=field),
                field=f"{field}.source_id",
            ),
            require_id(
                require_present(source, "source_record_id", field=field),
                field=f"{field}.source_record_id",
            ),
            require_id(
                require_present(source, "import_batch_id", field=field),
                field=f"{field}.import_batch_id",
            ),
            actor_id,
            author_role,
            occurred_at,
            recorded_at,
            imported_at,
            require_string(
                require_present(source, "language", field=field),
                field=f"{field}.language",
            ),
            require_string(
                require_present(source, "title", field=field),
                field=f"{field}.title",
            ),
            require_string(
                require_present(source, "content", field=field),
                field=f"{field}.content",
            ),
            evidence_ids,
            Privacy.from_dict(
                require_present(source, "privacy", field=field),
                field=f"{field}.privacy",
            ),
            require_string_map(
                require_present(source, "metadata", field=field),
                field=f"{field}.metadata",
            ),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "record_id": self.record_id,
            "record_kind": self.record_kind.value,
            "event_type": self.event_type,
            "source_id": self.source_id,
            "source_record_id": self.source_record_id,
            "import_batch_id": self.import_batch_id,
            "actor_id": self.actor_id,
            "author_role": self.author_role.value,
            "occurred_at": self.occurred_at.to_dict(),
            "recorded_at": self.recorded_at.to_dict(),
            "imported_at": self.imported_at.to_dict(),
            "language": self.language,
            "title": self.title,
            "content": self.content,
            "evidence_ids": list(self.evidence_ids),
            "privacy": self.privacy.to_dict(),
            "metadata": dict(self.metadata),
        }


@dataclass(frozen=True)
class Bundle:
    schema_version: int
    evidence: tuple[Evidence, ...]
    records: tuple[EventRecord, ...]

    @classmethod
    def from_dict(cls, raw: Any, *, field: str = "bundle") -> "Bundle":
        source = require_mapping(raw, field=field)
        reject_unknown_fields(source, {"schema_version", "evidence", "records"}, field=field)

        version = require_int(
            require_present(source, "schema_version", field=field),
            field=f"{field}.schema_version",
        )
        if version != SCHEMA_VERSION:
            raise ValueError(
                f"{field}.schema_version must be {SCHEMA_VERSION}; got {version}"
            )

        raw_evidence = require_list(
            require_present(source, "evidence", field=field),
            field=f"{field}.evidence",
        )
        raw_records = require_list(
            require_present(source, "records", field=field),
            field=f"{field}.records",
        )
        if not raw_evidence:
            raise ValueError(f"{field}.evidence must contain at least one item")
        if not raw_records:
            raise ValueError(f"{field}.records must contain at least one item")

        evidence = tuple(
            Evidence.from_dict(item, field=f"{field}.evidence[{index}]")
            for index, item in enumerate(raw_evidence)
        )
        records = tuple(
            EventRecord.from_dict(item, field=f"{field}.records[{index}]")
            for index, item in enumerate(raw_records)
        )

        evidence_ids = [item.evidence_id for item in evidence]
        record_ids = [item.record_id for item in records]
        for name, ids in (("evidence", evidence_ids), ("records", record_ids)):
            if len(set(ids)) != len(ids):
                raise ValueError(f"{field}.{name} contains duplicate identifiers")

        evidence_by_id = {item.evidence_id: item for item in evidence}
        for record in records:
            missing = [item for item in record.evidence_ids if item not in evidence_by_id]
            if missing:
                raise ValueError(
                    f"record {record.record_id} references missing evidence id(s): "
                    f"{', '.join(missing)}"
                )
            for evidence_id in record.evidence_ids:
                linked = evidence_by_id[evidence_id]
                if linked.source_id != record.source_id:
                    raise ValueError(
                        f"record {record.record_id}: evidence {evidence_id} has "
                        f"source_id {linked.source_id!r}, expected {record.source_id!r}. "
                        f"v1 invariant: {SOURCE_ORIGIN_EVIDENCE_INVARIANT}"
                    )
                if linked.source_record_id != record.source_record_id:
                    raise ValueError(
                        f"record {record.record_id}: evidence {evidence_id} has "
                        f"source_record_id {linked.source_record_id!r}, expected "
                        f"{record.source_record_id!r}. "
                        f"v1 invariant: {SOURCE_ORIGIN_EVIDENCE_INVARIANT}"
                    )

        return cls(version, evidence, records)

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "evidence": [item.to_dict() for item in self.evidence],
            "records": [item.to_dict() for item in self.records],
        }
