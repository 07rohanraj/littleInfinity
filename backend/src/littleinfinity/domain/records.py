from __future__ import annotations

from copy import deepcopy
import math
import re
from dataclasses import dataclass, field
from datetime import date, datetime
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

SCHEMA_VERSION = 3
SUPPORTED_SCHEMA_VERSIONS = frozenset({1, 2, 3})
LEGACY_SCHEMA_VERSION = 1
EVENT_TYPES_V1 = frozenset({"message_sent"})
EVENT_TYPES_V2 = frozenset(
    {"message_sent", "comment_posted", "post_liked", "post_saved"}
)
EVENT_TYPES = EVENT_TYPES_V2
OWNER_ACTOR = "self"
NAMESPACE_RE = re.compile(r"^[a-z0-9]+(?:\.[a-z0-9_-]+)+$")
METRIC_RE = re.compile(r"^[a-z0-9]+(?:[._-][a-z0-9]+)*$")
PAGE_KEY_RE = re.compile(
    r"^(?:[0-9a-fA-F]{32}|[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}"
    r"-[0-9a-fA-F]{4}-[0-9a-fA-F]{12})$"
)
SOURCE_ORIGIN_EVIDENCE_INVARIANT = (
    "every referenced evidence item must match the event source_id and source_record_id; "
    "cross-record links require an explicit separate relationship"
)


class RecordKind(str, Enum):
    EVENT = "event"
    COLLECTION_SNAPSHOT = "collection_snapshot"
    COLLECTION_MEMBERSHIP = "collection_membership"
    DOCUMENT = "document"
    TABLE_ROW_OBSERVATION = "table_row_observation"


class AuthorRole(str, Enum):
    USER = "user"
    ASSISTANT = "assistant"
    OTHER = "other"


class TextRole(str, Enum):
    OWNER_CANDIDATE = "owner_candidate"
    OWNER_CONFIRMED = "owner_confirmed"
    OTHER_MESSAGE = "other_message"
    SHARED_CONTENT = "shared_content"
    CREATOR_CAPTION = "creator_caption"
    SOURCE_METADATA = "source_metadata"
    EMPTY = "empty"


class SourceTimeUnit(str, Enum):
    SECOND = "second"
    MILLISECOND = "millisecond"
    ISO8601 = "iso8601"
    DATE = "date"
    UNKNOWN = "unknown"


class MediaType(str, Enum):
    IMAGE = "image"
    VIDEO = "video"
    AUDIO = "audio"
    UNKNOWN = "unknown"


class MediaAvailability(str, Enum):
    LOCAL = "local"
    WEB_ONLY = "web_only"
    MISSING = "missing"
    UNSAFE = "unsafe"
    UNKNOWN = "unknown"


def _parse_enum(enum_type: type[Enum], raw: Any, *, field: str) -> Enum:
    text = require_string(raw, field=field)
    try:
        return enum_type(text)
    except ValueError as exc:
        allowed = [item.value for item in enum_type]
        raise ValueError(f"{field} must be one of {allowed}; got {text!r}") from exc


def _validate_json_value(value: Any, *, field: str) -> None:
    if value is None or isinstance(value, (bool, int, str)):
        return
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError(f"{field} must be a finite JSON number")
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
        result[name] = deepcopy(item)
    return result


def _parse_id_list(raw: Any, *, field: str) -> tuple[str, ...]:
    raw_ids = require_list(raw, field=field)
    if not raw_ids:
        raise ValueError(f"{field} must not be empty")
    ids = tuple(
        require_id(item, field=f"{field}[{index}]")
        for index, item in enumerate(raw_ids)
    )
    if len(set(ids)) != len(ids):
        raise ValueError(f"{field} must not contain duplicates")
    return ids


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
class SourceTime:
    value: int | str | None
    unit: SourceTimeUnit
    field: str

    @classmethod
    def from_dict(cls, raw: Any, *, field: str) -> "SourceTime":
        source = require_mapping(raw, field=field)
        reject_unknown_fields(
            source,
            {"value", "unit", "field"},
            field=field,
        )
        unit = _parse_enum(
            SourceTimeUnit,
            require_present(source, "unit", field=field),
            field=f"{field}.unit",
        )
        value = require_present(source, "value", field=field)
        if unit in (SourceTimeUnit.SECOND, SourceTimeUnit.MILLISECOND):
            raw_value = require_int(value, field=f"{field}.value")
            if raw_value < 0:
                raise ValueError(f"{field}.value must not be negative")
            parsed_value: int | str | None = raw_value
        elif unit in (SourceTimeUnit.ISO8601, SourceTimeUnit.DATE):
            parsed_value = require_string(value, field=f"{field}.value")
        else:
            if isinstance(value, bool) or not (
                value is None or isinstance(value, (int, str))
            ):
                raise ValueError(
                    f"{field}.value with unit 'unknown' must be null, an integer, or a string"
                )
            parsed_value = value
        return cls(
            parsed_value,
            unit,
            require_string(
                require_present(source, "field", field=field),
                field=f"{field}.field",
            ),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "value": self.value,
            "unit": self.unit.value,
            "field": self.field,
        }


@dataclass(frozen=True)
class PostReference:
    entity_kind: str
    key: str
    canonical_url: str
    shortcode: str | None

    @classmethod
    def from_dict(cls, raw: Any, *, field: str) -> "PostReference":
        source = require_mapping(raw, field=field)
        reject_unknown_fields(
            source,
            {"entity_kind", "key", "canonical_url", "shortcode"},
            field=field,
        )
        entity_kind = require_string(
            require_present(source, "entity_kind", field=field),
            field=f"{field}.entity_kind",
        )
        if entity_kind != "post":
            raise ValueError(f"{field}.entity_kind must be 'post'")
        shortcode_raw = require_present(source, "shortcode", field=field)
        shortcode = None
        if shortcode_raw is not None:
            shortcode = require_string(
                shortcode_raw,
                field=f"{field}.shortcode",
            )
        return cls(
            entity_kind,
            require_id(
                require_present(source, "key", field=field),
                field=f"{field}.key",
            ),
            require_string(
                require_present(source, "canonical_url", field=field),
                field=f"{field}.canonical_url",
            ),
            shortcode,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "entity_kind": self.entity_kind,
            "key": self.key,
            "canonical_url": self.canonical_url,
            "shortcode": self.shortcode,
        }


@dataclass(frozen=True)
class MediaReference:
    media_id: str
    media_type: MediaType
    source_selector: str
    availability: MediaAvailability
    retained: bool

    @classmethod
    def from_dict(cls, raw: Any, *, field: str) -> "MediaReference":
        source = require_mapping(raw, field=field)
        reject_unknown_fields(
            source,
            {
                "media_id",
                "media_type",
                "source_selector",
                "availability",
                "retained",
            },
            field=field,
        )
        return cls(
            require_id(
                require_present(source, "media_id", field=field),
                field=f"{field}.media_id",
            ),
            _parse_enum(
                MediaType,
                require_present(source, "media_type", field=field),
                field=f"{field}.media_type",
            ),
            require_string(
                require_present(source, "source_selector", field=field),
                field=f"{field}.source_selector",
            ),
            _parse_enum(
                MediaAvailability,
                require_present(source, "availability", field=field),
                field=f"{field}.availability",
            ),
            require_bool(
                require_present(source, "retained", field=field),
                field=f"{field}.retained",
            ),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "media_id": self.media_id,
            "media_type": self.media_type.value,
            "source_selector": self.source_selector,
            "availability": self.availability.value,
            "retained": self.retained,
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
            "source_extension": deepcopy(self.source_extension),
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
    text_role: TextRole | None = None
    source_time: SourceTime | None = None
    post: PostReference | None = None
    media: tuple[MediaReference, ...] = ()
    occurrence_index: int | None = None
    source_extension: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(
        cls, raw: Any, *, field: str, version: int | None = None
    ) -> "EventRecord":
        source = require_mapping(raw, field=field)
        record_version = require_int(
            require_present(source, "schema_version", field=field),
            field=f"{field}.schema_version",
        )
        if version is not None and record_version != version:
            raise ValueError(
                f"{field}.schema_version must match bundle schema_version {version}; "
                f"got {record_version}"
            )
        if record_version not in SUPPORTED_SCHEMA_VERSIONS:
            raise ValueError(
                f"{field}.schema_version must be one of "
                f"{sorted(SUPPORTED_SCHEMA_VERSIONS)}; got {record_version}"
            )
        version = record_version
        allowed_fields = {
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
        }
        if version >= 2:
            allowed_fields |= {
                "text_role",
                "source_time",
                "post",
                "media",
                "occurrence_index",
                "source_extension",
            }
        reject_unknown_fields(source, allowed_fields, field=field)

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
        allowed_event_types = EVENT_TYPES_V1 if version == 1 else EVENT_TYPES_V2
        if event_type not in allowed_event_types:
            raise ValueError(
                f"{field}.event_type must be one of "
                f"{sorted(allowed_event_types)}; got {event_type!r}"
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

        evidence_ids = _parse_id_list(
            require_present(source, "evidence_ids", field=field),
            field=f"{field}.evidence_ids",
        )

        text_role: TextRole | None = None
        source_time: SourceTime | None = None
        post: PostReference | None = None
        media: tuple[MediaReference, ...] = ()
        occurrence_index: int | None = None
        source_extension: dict[str, Any] = {}

        if version >= 2:
            source_time = SourceTime.from_dict(
                require_present(source, "source_time", field=field),
                field=f"{field}.source_time",
            )
            text_role_raw = source.get("text_role")
            if text_role_raw is not None:
                text_role = _parse_enum(
                    TextRole,
                    text_role_raw,
                    field=f"{field}.text_role",
                )
            if text_role is TextRole.OWNER_CONFIRMED:
                if actor_id != OWNER_ACTOR or author_role is not AuthorRole.USER:
                    raise ValueError(
                        f"{field}: owner_confirmed text requires actor_id "
                        f"{OWNER_ACTOR!r} and author_role 'user'"
                    )
            post_raw = source.get("post")
            if post_raw is not None:
                post = PostReference.from_dict(post_raw, field=f"{field}.post")
            media_raw = source.get("media", [])
            raw_media = require_list(media_raw, field=f"{field}.media")
            media = tuple(
                MediaReference.from_dict(item, field=f"{field}.media[{index}]")
                for index, item in enumerate(raw_media)
            )
            occurrence_index_raw = source.get("occurrence_index")
            if occurrence_index_raw is not None:
                occurrence_index = require_int(
                    occurrence_index_raw,
                    field=f"{field}.occurrence_index",
                )
                if occurrence_index < 1:
                    raise ValueError(f"{field}.occurrence_index must be >= 1")
            extension_raw = source.get("source_extension")
            if extension_raw is not None:
                source_extension = _parse_extension(
                    extension_raw,
                    field=f"{field}.source_extension",
                )

            if event_type == "message_sent":
                if text_role is None:
                    raise ValueError(
                        f"{field}.text_role is required for message_sent"
                    )
                if text_role in (
                    TextRole.CREATOR_CAPTION,
                    TextRole.SOURCE_METADATA,
                ):
                    raise ValueError(
                        f"{field}.text_role {text_role.value!r} is not valid "
                        "for message_sent"
                    )
                if post is not None:
                    raise ValueError(f"{field}.post is not valid for message_sent")
            elif event_type == "comment_posted":
                if text_role is None:
                    raise ValueError(
                        f"{field}.text_role is required for comment_posted"
                    )
                if text_role in (
                    TextRole.SHARED_CONTENT,
                    TextRole.CREATOR_CAPTION,
                    TextRole.SOURCE_METADATA,
                ):
                    raise ValueError(
                        f"{field}.text_role {text_role.value!r} is not valid "
                        "for comment_posted"
                    )
            else:
                if text_role is not None:
                    raise ValueError(
                        f"{field}.text_role is not valid for {event_type}"
                    )
                if post is None:
                    raise ValueError(f"{field}.post is required for {event_type}")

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
                allow_empty=version >= 2,
            ),
            require_string(
                require_present(source, "content", field=field),
                field=f"{field}.content",
                allow_empty=version >= 2,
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
            text_role,
            source_time,
            post,
            media,
            occurrence_index,
            source_extension,
        )

    def to_dict(self) -> dict[str, Any]:
        result = {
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
        if self.schema_version >= 2:
            result.update(
                {
                    "text_role": (
                        self.text_role.value if self.text_role is not None else None
                    ),
                    "source_time": (
                        self.source_time.to_dict()
                        if self.source_time is not None
                        else None
                    ),
                    "post": self.post.to_dict() if self.post is not None else None,
                    "media": [item.to_dict() for item in self.media],
                    "occurrence_index": self.occurrence_index,
                    "source_extension": deepcopy(self.source_extension),
                }
            )
        return result


@dataclass(frozen=True)
class CollectionSnapshotRecord:
    schema_version: int
    record_id: str
    record_kind: RecordKind
    source_id: str
    source_record_id: str
    import_batch_id: str
    collection_key: str
    name: str
    collection_type: str
    privacy_label: str
    updated_at: TemporalValue
    member_count: int
    evidence_ids: tuple[str, ...]
    privacy: Privacy
    source_extension: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(
        cls, raw: Any, *, field: str, version: int | None = None
    ) -> "CollectionSnapshotRecord":
        source = require_mapping(raw, field=field)
        record_version = require_int(
            require_present(source, "schema_version", field=field),
            field=f"{field}.schema_version",
        )
        if version is not None and record_version != version:
            raise ValueError(
                f"{field}.schema_version must match bundle schema_version {version}; "
                f"got {record_version}"
            )
        if record_version != 2:
            raise ValueError(
                f"{field}.schema_version must be 2 for collection_snapshot; "
                f"got {record_version}"
            )
        reject_unknown_fields(
            source,
            {
                "schema_version",
                "record_id",
                "record_kind",
                "source_id",
                "source_record_id",
                "import_batch_id",
                "collection_key",
                "name",
                "collection_type",
                "privacy_label",
                "updated_at",
                "member_count",
                "evidence_ids",
                "privacy",
                "source_extension",
            },
            field=field,
        )
        kind = _parse_enum(
            RecordKind,
            require_present(source, "record_kind", field=field),
            field=f"{field}.record_kind",
        )
        if kind is not RecordKind.COLLECTION_SNAPSHOT:
            raise ValueError(f"{field}.record_kind must be 'collection_snapshot'")
        member_count = require_int(
            require_present(source, "member_count", field=field),
            field=f"{field}.member_count",
        )
        if member_count < 0:
            raise ValueError(f"{field}.member_count must not be negative")
        extension_raw = source.get("source_extension", {})
        return cls(
            record_version,
            require_id(
                require_present(source, "record_id", field=field),
                field=f"{field}.record_id",
            ),
            kind,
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
            require_id(
                require_present(source, "collection_key", field=field),
                field=f"{field}.collection_key",
            ),
            require_string(
                require_present(source, "name", field=field),
                field=f"{field}.name",
            ),
            require_string(
                require_present(source, "collection_type", field=field),
                field=f"{field}.collection_type",
            ),
            require_string(
                require_present(source, "privacy_label", field=field),
                field=f"{field}.privacy_label",
            ),
            TemporalValue.from_dict(
                require_present(source, "updated_at", field=field),
                field=f"{field}.updated_at",
            ),
            member_count,
            _parse_id_list(
                require_present(source, "evidence_ids", field=field),
                field=f"{field}.evidence_ids",
            ),
            Privacy.from_dict(
                require_present(source, "privacy", field=field),
                field=f"{field}.privacy",
            ),
            _parse_extension(extension_raw, field=f"{field}.source_extension"),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "record_id": self.record_id,
            "record_kind": self.record_kind.value,
            "source_id": self.source_id,
            "source_record_id": self.source_record_id,
            "import_batch_id": self.import_batch_id,
            "collection_key": self.collection_key,
            "name": self.name,
            "collection_type": self.collection_type,
            "privacy_label": self.privacy_label,
            "updated_at": self.updated_at.to_dict(),
            "member_count": self.member_count,
            "evidence_ids": list(self.evidence_ids),
            "privacy": self.privacy.to_dict(),
            "source_extension": deepcopy(self.source_extension),
        }


@dataclass(frozen=True)
class CollectionMembershipRecord:
    schema_version: int
    record_id: str
    record_kind: RecordKind
    source_id: str
    source_record_id: str
    import_batch_id: str
    collection_key: str
    post: PostReference
    source_selector: str
    evidence_ids: tuple[str, ...]
    privacy: Privacy
    source_extension: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(
        cls, raw: Any, *, field: str, version: int | None = None
    ) -> "CollectionMembershipRecord":
        source = require_mapping(raw, field=field)
        record_version = require_int(
            require_present(source, "schema_version", field=field),
            field=f"{field}.schema_version",
        )
        if version is not None and record_version != version:
            raise ValueError(
                f"{field}.schema_version must match bundle schema_version {version}; "
                f"got {record_version}"
            )
        if record_version != 2:
            raise ValueError(
                f"{field}.schema_version must be 2 for collection_membership; "
                f"got {record_version}"
            )
        reject_unknown_fields(
            source,
            {
                "schema_version",
                "record_id",
                "record_kind",
                "source_id",
                "source_record_id",
                "import_batch_id",
                "collection_key",
                "post",
                "source_selector",
                "evidence_ids",
                "privacy",
                "source_extension",
            },
            field=field,
        )
        kind = _parse_enum(
            RecordKind,
            require_present(source, "record_kind", field=field),
            field=f"{field}.record_kind",
        )
        if kind is not RecordKind.COLLECTION_MEMBERSHIP:
            raise ValueError(f"{field}.record_kind must be 'collection_membership'")
        extension_raw = source.get("source_extension", {})
        return cls(
            record_version,
            require_id(
                require_present(source, "record_id", field=field),
                field=f"{field}.record_id",
            ),
            kind,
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
            require_id(
                require_present(source, "collection_key", field=field),
                field=f"{field}.collection_key",
            ),
            PostReference.from_dict(
                require_present(source, "post", field=field),
                field=f"{field}.post",
            ),
            require_string(
                require_present(source, "source_selector", field=field),
                field=f"{field}.source_selector",
            ),
            _parse_id_list(
                require_present(source, "evidence_ids", field=field),
                field=f"{field}.evidence_ids",
            ),
            Privacy.from_dict(
                require_present(source, "privacy", field=field),
                field=f"{field}.privacy",
            ),
            _parse_extension(extension_raw, field=f"{field}.source_extension"),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "record_id": self.record_id,
            "record_kind": self.record_kind.value,
            "source_id": self.source_id,
            "source_record_id": self.source_record_id,
            "import_batch_id": self.import_batch_id,
            "collection_key": self.collection_key,
            "post": self.post.to_dict(),
            "source_selector": self.source_selector,
            "evidence_ids": list(self.evidence_ids),
            "privacy": self.privacy.to_dict(),
            "source_extension": deepcopy(self.source_extension),
        }


def _require_finite_number(value: Any, *, field: str) -> int | float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{field} must be a finite number")
    try:
        finite = math.isfinite(value)
    except OverflowError:
        raise ValueError(
            f"{field} is too large to represent as a finite measurement"
        ) from None
    if not finite:
        raise ValueError(f"{field} must be a finite number")
    return value


def _window_order_key(value: TemporalValue) -> tuple[str, date | datetime] | None:
    if value.value is None:
        return None
    if value.precision is TimePrecision.DAY:
        return ("date", date.fromisoformat(value.value))
    if value.precision in (TimePrecision.SECOND, TimePrecision.MILLISECOND):
        text = value.value[:-1] + "+00:00" if value.value.endswith("Z") else value.value
        if value.timezone_status is TimezoneStatus.EXPLICIT_OFFSET:
            return ("instant", datetime.fromisoformat(text))
        if value.timezone_status is TimezoneStatus.UNKNOWN:
            return ("local_instant", datetime.fromisoformat(text))
    return None


def _validate_window_order(
    start: TemporalValue | None,
    end: TemporalValue | None,
    *,
    field: str,
) -> None:
    if start is None or end is None:
        return
    start_key = _window_order_key(start)
    end_key = _window_order_key(end)
    if start_key is None or end_key is None:
        return
    if start_key[0] != end_key[0]:
        raise ValueError(
            f"{field}: window_start and window_end have incompatible "
            "precision or timezone"
        )
    if start_key[1] > end_key[1]:
        raise ValueError(f"{field}: window_start must not be after window_end")


@dataclass(frozen=True)
class Measurement:
    metric: str
    value: int | float
    unit: str
    window_start: TemporalValue | None = None
    window_end: TemporalValue | None = None

    @classmethod
    def from_dict(cls, raw: Any, *, field: str) -> "Measurement":
        source = require_mapping(raw, field=field)
        reject_unknown_fields(
            source,
            {"metric", "value", "unit", "window_start", "window_end"},
            field=field,
        )
        metric = require_string(
            require_present(source, "metric", field=field),
            field=f"{field}.metric",
        )
        if not METRIC_RE.fullmatch(metric):
            raise ValueError(f"{field}.metric must be a typed metric name; got {metric!r}")
        value = _require_finite_number(
            require_present(source, "value", field=field),
            field=f"{field}.value",
        )
        unit = require_string(
            require_present(source, "unit", field=field),
            field=f"{field}.unit",
        )
        start_raw = source.get("window_start")
        end_raw = source.get("window_end")
        if (start_raw is None) != (end_raw is None):
            raise ValueError(f"{field}: window_start and window_end must be supplied together")
        start = (
            TemporalValue.from_dict(start_raw, field=f"{field}.window_start")
            if start_raw is not None
            else None
        )
        end = (
            TemporalValue.from_dict(end_raw, field=f"{field}.window_end")
            if end_raw is not None
            else None
        )
        _validate_window_order(start, end, field=f"{field}.window")
        return cls(metric, value, unit, start, end)

    def to_dict(self) -> dict[str, Any]:
        result: dict[str, Any] = {
            "metric": self.metric,
            "value": self.value,
            "unit": self.unit,
        }
        if self.window_start is not None and self.window_end is not None:
            result["window_start"] = self.window_start.to_dict()
            result["window_end"] = self.window_end.to_dict()
        return result


DOCUMENT_MEDIA_TYPES = frozenset({"text/markdown", "text/plain"})


def _validate_document_text(
    *, content: str, original_text: str, media_type: str
) -> None:
    if media_type not in DOCUMENT_MEDIA_TYPES:
        raise ValueError("document_unsupported_media_type")
    try:
        decoded = original_text.encode("utf-8").decode("utf-8-sig")
    except UnicodeError:
        raise ValueError("document_invalid_encoding") from None
    if decoded != content:
        raise ValueError("document_text_mismatch")


@dataclass(frozen=True)
class DocumentRecord:
    schema_version: int
    record_id: str
    record_kind: RecordKind
    source_id: str
    source_record_id: str
    import_batch_id: str
    actor_id: str
    author_role: AuthorRole
    recorded_at: TemporalValue
    imported_at: TemporalValue
    language: str
    title: str
    content: str
    original_text: str
    media_type: str
    evidence_ids: tuple[str, ...]
    privacy: Privacy
    metadata: dict[str, str]
    source_time: SourceTime | None = None
    source_extension: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, raw: Any, *, field: str, version: int | None = None) -> "DocumentRecord":
        source = require_mapping(raw, field=field)
        record_version = require_int(
            require_present(source, "schema_version", field=field),
            field=f"{field}.schema_version",
        )
        if version is not None and record_version != version:
            raise ValueError(
                f"{field}.schema_version must match bundle schema_version {version}; "
                f"got {record_version}"
            )
        if record_version != 3:
            raise ValueError(f"{field}.schema_version must be 3 for document")
        reject_unknown_fields(
            source,
            {
                "schema_version", "record_id", "record_kind", "source_id",
                "source_record_id", "import_batch_id", "actor_id", "author_role",
                "recorded_at", "imported_at", "language", "title", "content",
                "original_text", "media_type", "evidence_ids", "privacy", "metadata",
                "source_time", "source_extension",
            },
            field=field,
        )
        kind = _parse_enum(
            RecordKind,
            require_present(source, "record_kind", field=field),
            field=f"{field}.record_kind",
        )
        if kind is not RecordKind.DOCUMENT:
            raise ValueError(f"{field}.record_kind must be 'document'")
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
        title = require_string(
            require_present(source, "title", field=field),
            field=f"{field}.title", allow_empty=True,
        )
        content = require_string(
            require_present(source, "content", field=field),
            field=f"{field}.content", allow_empty=True,
        )
        original_text = require_string(
            require_present(source, "original_text", field=field),
            field=f"{field}.original_text", allow_empty=True,
        )
        media_type = require_string(
            require_present(source, "media_type", field=field),
            field=f"{field}.media_type",
        )
        _validate_document_text(
            content=content,
            original_text=original_text,
            media_type=media_type,
        )
        raw_evidence = require_list(
            require_present(source, "evidence_ids", field=field),
            field=f"{field}.evidence_ids",
        )
        if not raw_evidence:
            raise ValueError(f"{field}.evidence_ids must contain at least one item")
        source_time_raw = source.get("source_time")
        source_time = (
            SourceTime.from_dict(source_time_raw, field=f"{field}.source_time")
            if source_time_raw is not None
            else None
        )
        return cls(
            record_version,
            require_id(require_present(source, "record_id", field=field), field=f"{field}.record_id"),
            kind,
            _source_id_from(source, field),
            _source_record_id_from(source, field),
            require_id(require_present(source, "import_batch_id", field=field), field=f"{field}.import_batch_id"),
            actor_id,
            author_role,
            TemporalValue.from_dict(require_present(source, "recorded_at", field=field), field=f"{field}.recorded_at"),
            _require_imported_at(require_present(source, "imported_at", field=field), field=f"{field}.imported_at"),
            require_string(require_present(source, "language", field=field), field=f"{field}.language"),
            title,
            content,
            original_text,
            media_type,
            tuple(
                require_id(item, field=f"{field}.evidence_ids[{index}]")
                for index, item in enumerate(raw_evidence)
            ),
            Privacy.from_dict(require_present(source, "privacy", field=field), field=f"{field}.privacy"),
            require_string_map(require_present(source, "metadata", field=field), field=f"{field}.metadata"),
            source_time,
            _parse_extension(source.get("source_extension", {}), field=f"{field}.source_extension"),
        )

    def to_dict(self) -> dict[str, Any]:
        result: dict[str, Any] = {
            "schema_version": self.schema_version,
            "record_id": self.record_id,
            "record_kind": self.record_kind.value,
            "source_id": self.source_id,
            "source_record_id": self.source_record_id,
            "import_batch_id": self.import_batch_id,
            "actor_id": self.actor_id,
            "author_role": self.author_role.value,
            "recorded_at": self.recorded_at.to_dict(),
            "imported_at": self.imported_at.to_dict(),
            "language": self.language,
            "title": self.title,
            "content": self.content,
            "original_text": self.original_text,
            "media_type": self.media_type,
            "evidence_ids": list(self.evidence_ids),
            "privacy": self.privacy.to_dict(),
            "metadata": dict(self.metadata),
            "source_extension": deepcopy(self.source_extension),
        }
        if self.source_time is not None:
            result["source_time"] = self.source_time.to_dict()
        return result


@dataclass(frozen=True)
class TableRowObservationRecord:
    schema_version: int
    record_id: str
    record_kind: RecordKind
    source_id: str
    source_record_id: str
    import_batch_id: str
    actor_id: str
    author_role: AuthorRole
    observed_at: TemporalValue
    imported_at: TemporalValue
    table_selector: str
    table_title: str
    row_number: int
    headers: tuple[str, ...]
    cells: tuple[str, ...]
    evidence_ids: tuple[str, ...]
    privacy: Privacy
    metadata: dict[str, str]
    page_key: str | None = None
    measurements: tuple[Measurement, ...] = ()
    source_time: SourceTime | None = None
    source_extension: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, raw: Any, *, field: str, version: int | None = None) -> "TableRowObservationRecord":
        source = require_mapping(raw, field=field)
        record_version = require_int(
            require_present(source, "schema_version", field=field),
            field=f"{field}.schema_version",
        )
        if version is not None and record_version != version:
            raise ValueError(
                f"{field}.schema_version must match bundle schema_version {version}; "
                f"got {record_version}"
            )
        if record_version != 3:
            raise ValueError(f"{field}.schema_version must be 3 for table_row_observation")
        reject_unknown_fields(
            source,
            {
                "schema_version", "record_id", "record_kind", "source_id",
                "source_record_id", "import_batch_id", "actor_id", "author_role",
                "observed_at", "imported_at", "table_selector", "table_title",
                "row_number", "headers", "cells", "page_key", "measurements",
                "evidence_ids", "privacy", "metadata", "source_time", "source_extension",
            },
            field=field,
        )
        kind = _parse_enum(
            RecordKind,
            require_present(source, "record_kind", field=field),
            field=f"{field}.record_kind",
        )
        if kind is not RecordKind.TABLE_ROW_OBSERVATION:
            raise ValueError(f"{field}.record_kind must be 'table_row_observation'")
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
        row_number = require_int(
            require_present(source, "row_number", field=field),
            field=f"{field}.row_number",
        )
        if row_number < 1:
            raise ValueError(f"{field}.row_number must be >= 1")
        headers_raw = require_list(
            require_present(source, "headers", field=field),
            field=f"{field}.headers",
        )
        cells_raw = require_list(
            require_present(source, "cells", field=field),
            field=f"{field}.cells",
        )
        page_key_raw = source.get("page_key")
        page_key = None
        if page_key_raw is not None:
            page_key = require_string(page_key_raw, field=f"{field}.page_key")
            if not PAGE_KEY_RE.fullmatch(page_key):
                raise ValueError(f"{field}.page_key must be an explicit validated page ID")
            page_key = page_key.replace("-", "").lower()
        measurements_raw = require_list(source.get("measurements", []), field=f"{field}.measurements")
        raw_evidence = require_list(
            require_present(source, "evidence_ids", field=field),
            field=f"{field}.evidence_ids",
        )
        if not raw_evidence:
            raise ValueError(f"{field}.evidence_ids must contain at least one item")
        source_time_raw = source.get("source_time")
        source_time = (
            SourceTime.from_dict(source_time_raw, field=f"{field}.source_time")
            if source_time_raw is not None
            else None
        )
        return cls(
            record_version,
            require_id(require_present(source, "record_id", field=field), field=f"{field}.record_id"),
            kind,
            _source_id_from(source, field),
            _source_record_id_from(source, field),
            require_id(require_present(source, "import_batch_id", field=field), field=f"{field}.import_batch_id"),
            actor_id,
            author_role,
            TemporalValue.from_dict(require_present(source, "observed_at", field=field), field=f"{field}.observed_at"),
            _require_imported_at(require_present(source, "imported_at", field=field), field=f"{field}.imported_at"),
            require_string(require_present(source, "table_selector", field=field), field=f"{field}.table_selector"),
            require_string(source.get("table_title", ""), field=f"{field}.table_title", allow_empty=True),
            row_number,
            tuple(require_string(item, field=f"{field}.headers[{index}]", allow_empty=True) for index, item in enumerate(headers_raw)),
            tuple(require_string(item, field=f"{field}.cells[{index}]", allow_empty=True) for index, item in enumerate(cells_raw)),
            tuple(require_id(item, field=f"{field}.evidence_ids[{index}]") for index, item in enumerate(raw_evidence)),
            Privacy.from_dict(require_present(source, "privacy", field=field), field=f"{field}.privacy"),
            require_string_map(require_present(source, "metadata", field=field), field=f"{field}.metadata"),
            page_key,
            tuple(Measurement.from_dict(item, field=f"{field}.measurements[{index}]") for index, item in enumerate(measurements_raw)),
            source_time,
            _parse_extension(source.get("source_extension", {}), field=f"{field}.source_extension"),
        )

    def to_dict(self) -> dict[str, Any]:
        result: dict[str, Any] = {
            "schema_version": self.schema_version,
            "record_id": self.record_id,
            "record_kind": self.record_kind.value,
            "source_id": self.source_id,
            "source_record_id": self.source_record_id,
            "import_batch_id": self.import_batch_id,
            "actor_id": self.actor_id,
            "author_role": self.author_role.value,
            "observed_at": self.observed_at.to_dict(),
            "imported_at": self.imported_at.to_dict(),
            "table_selector": self.table_selector,
            "table_title": self.table_title,
            "row_number": self.row_number,
            "headers": list(self.headers),
            "cells": list(self.cells),
            "measurements": [item.to_dict() for item in self.measurements],
            "evidence_ids": list(self.evidence_ids),
            "privacy": self.privacy.to_dict(),
            "metadata": dict(self.metadata),
            "source_extension": deepcopy(self.source_extension),
        }
        if self.page_key is not None:
            result["page_key"] = self.page_key
        if self.source_time is not None:
            result["source_time"] = self.source_time.to_dict()
        return result


def _require_imported_at(raw: Any, *, field: str) -> TemporalValue:
    imported_at = TemporalValue.from_dict(raw, field=field)
    if (
        imported_at.value is None
        or imported_at.precision is not TimePrecision.SECOND
        or imported_at.timezone_status is not TimezoneStatus.EXPLICIT_OFFSET
    ):
        raise ValueError(f"{field} must be a known timestamp with an explicit offset")
    return imported_at


def _source_id_from(source: Mapping[str, Any], field: str) -> str:
    return require_id(
        require_present(source, "source_id", field=field),
        field=f"{field}.source_id",
    )


def _source_record_id_from(source: Mapping[str, Any], field: str) -> str:
    return require_string(
        require_present(source, "source_record_id", field=field),
        field=f"{field}.source_record_id",
    )


CanonicalRecord = (
    EventRecord
    | CollectionSnapshotRecord
    | CollectionMembershipRecord
    | DocumentRecord
    | TableRowObservationRecord
)


@dataclass(frozen=True)
class Bundle:
    schema_version: int
    evidence: tuple[Evidence, ...]
    records: tuple[CanonicalRecord, ...]

    @property
    def events(self) -> tuple[EventRecord, ...]:
        return tuple(
            item for item in self.records if isinstance(item, EventRecord)
        )

    @property
    def collection_snapshots(self) -> tuple[CollectionSnapshotRecord, ...]:
        return tuple(
            item
            for item in self.records
            if isinstance(item, CollectionSnapshotRecord)
        )

    @property
    def collection_memberships(self) -> tuple[CollectionMembershipRecord, ...]:
        return tuple(
            item
            for item in self.records
            if isinstance(item, CollectionMembershipRecord)
        )

    @property
    def documents(self) -> tuple[DocumentRecord, ...]:
        return tuple(
            item for item in self.records if isinstance(item, DocumentRecord)
        )

    @property
    def table_rows(self) -> tuple[TableRowObservationRecord, ...]:
        return tuple(
            item
            for item in self.records
            if isinstance(item, TableRowObservationRecord)
        )

    def summary(self) -> dict[str, int]:
        return {
            "evidence_count": len(self.evidence),
            "record_count": len(self.records),
            "event_count": len(self.events),
            "document_count": len(self.documents),
            "table_row_count": len(self.table_rows),
            "collection_snapshot_count": len(self.collection_snapshots),
            "collection_membership_count": len(self.collection_memberships),
            "measurement_count": sum(
                len(record.measurements) for record in self.table_rows
            ),
        }

    @classmethod
    def from_dict(cls, raw: Any, *, field: str = "bundle") -> "Bundle":
        source = require_mapping(raw, field=field)
        reject_unknown_fields(
            source,
            {"schema_version", "evidence", "records"},
            field=field,
        )

        version = require_int(
            require_present(source, "schema_version", field=field),
            field=f"{field}.schema_version",
        )
        if version not in SUPPORTED_SCHEMA_VERSIONS:
            raise ValueError(
                f"{field}.schema_version must be one of "
                f"{sorted(SUPPORTED_SCHEMA_VERSIONS)}; got {version}"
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
        records: list[CanonicalRecord] = []
        for index, item in enumerate(raw_records):
            record_field = f"{field}.records[{index}]"
            raw_record = require_mapping(item, field=record_field)
            kind = _parse_enum(
                RecordKind,
                require_present(raw_record, "record_kind", field=record_field),
                field=f"{record_field}.record_kind",
            )
            if version == LEGACY_SCHEMA_VERSION:
                if kind is not RecordKind.EVENT:
                    raise ValueError(
                        f"{record_field}.record_kind must be 'event' "
                        f"for schema_version {LEGACY_SCHEMA_VERSION}"
                    )
                records.append(
                    EventRecord.from_dict(item, field=record_field, version=version)
                )
            elif kind is RecordKind.EVENT:
                records.append(
                    EventRecord.from_dict(item, field=record_field, version=version)
                )
            elif kind is RecordKind.COLLECTION_SNAPSHOT:
                if version != 2:
                    raise ValueError(
                        f"{record_field}.record_kind 'collection_snapshot' is "
                        f"supported only for schema_version 2"
                    )
                records.append(
                    CollectionSnapshotRecord.from_dict(
                        item, field=record_field, version=version
                    )
                )
            elif kind is RecordKind.COLLECTION_MEMBERSHIP:
                if version != 2:
                    raise ValueError(
                        f"{record_field}.record_kind 'collection_membership' is "
                        f"supported only for schema_version 2"
                    )
                records.append(
                    CollectionMembershipRecord.from_dict(
                        item, field=record_field, version=version
                    )
                )
            elif kind is RecordKind.DOCUMENT:
                records.append(
                    DocumentRecord.from_dict(item, field=record_field, version=version)
                )
            elif kind is RecordKind.TABLE_ROW_OBSERVATION:
                records.append(
                    TableRowObservationRecord.from_dict(
                        item, field=record_field, version=version
                    )
                )
            else:
                raise ValueError(
                    f"{record_field}.record_kind {kind.value!r} is not supported "
                    f"for schema_version {version}"
                )

        evidence_ids = [item.evidence_id for item in evidence]
        record_ids = [item.record_id for item in records]
        for name, ids in (("evidence", evidence_ids), ("records", record_ids)):
            if len(set(ids)) != len(ids):
                raise ValueError(f"{field}.{name} contains duplicate identifiers")

        evidence_by_id = {item.evidence_id: item for item in evidence}
        for record in records:
            missing = [
                item for item in record.evidence_ids if item not in evidence_by_id
            ]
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

        return cls(version, evidence, tuple(records))

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "evidence": [item.to_dict() for item in self.evidence],
            "records": [item.to_dict() for item in self.records],
        }
