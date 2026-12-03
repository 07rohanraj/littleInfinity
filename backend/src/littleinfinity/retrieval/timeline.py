"""Declared-date timeline projection for validated bundles."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date as date_type
from typing import Any

from ..domain.records import AuthorRole, Bundle
from ..domain.time import TimePrecision, TemporalValue

UNKNOWN_DATE_KEY = "unknown"


@dataclass(frozen=True)
class TimelineEntry:
    record_id: str
    source_id: str
    source_record_id: str
    author_role: str
    actor_id: str
    occurred_on: str | None
    time_precision: str
    timezone_status: str
    evidence_ids: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "record_id": self.record_id,
            "source_id": self.source_id,
            "source_record_id": self.source_record_id,
            "author_role": self.author_role,
            "actor_id": self.actor_id,
            "occurred_on": self.occurred_on,
            "time_precision": self.time_precision,
            "timezone_status": self.timezone_status,
            "evidence_ids": list(self.evidence_ids),
        }


@dataclass(frozen=True)
class TimelineGroup:
    key: str
    date: str | None
    entries: tuple[TimelineEntry, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "key": self.key,
            "date": self.date,
            "entries": [entry.to_dict() for entry in self.entries],
        }


def declared_local_date(value: TemporalValue) -> str | None:
    if value.value is None:
        return None
    source_text = value.original or value.value
    if value.precision is TimePrecision.DAY:
        return date_type.fromisoformat(source_text).isoformat()
    if value.precision in (TimePrecision.SECOND, TimePrecision.MILLISECOND):
        return date_type.fromisoformat(source_text.split("T", 1)[0]).isoformat()
    return None


def _normalize_author(author_role: AuthorRole | str | None) -> str | None:
    if author_role is None:
        return None
    if isinstance(author_role, AuthorRole):
        return author_role.value
    try:
        return AuthorRole(author_role).value
    except ValueError as exc:
        allowed = [item.value for item in AuthorRole]
        raise ValueError(f"author_role must be one of {allowed}; got {author_role!r}") from exc


def project_timeline(
    bundle: Bundle,
    *,
    source_id: str | None = None,
    author_role: AuthorRole | str | None = None,
) -> tuple[TimelineGroup, ...]:
    role = _normalize_author(author_role)
    grouped: dict[str | None, list[TimelineEntry]] = {}
    for record in bundle.events:
        if not record.privacy.local_search:
            continue
        if source_id is not None and record.source_id != source_id:
            continue
        if role is not None and record.author_role.value != role:
            continue
        entry = TimelineEntry(
            record_id=record.record_id,
            source_id=record.source_id,
            source_record_id=record.source_record_id,
            author_role=record.author_role.value,
            actor_id=record.actor_id,
            occurred_on=declared_local_date(record.occurred_at),
            time_precision=record.occurred_at.precision.value,
            timezone_status=record.occurred_at.timezone_status.value,
            evidence_ids=tuple(sorted(record.evidence_ids)),
        )
        grouped.setdefault(entry.occurred_on, []).append(entry)

    groups = [
        TimelineGroup(
            key=key or UNKNOWN_DATE_KEY,
            date=key,
            entries=tuple(sorted(items, key=lambda item: item.record_id)),
        )
        for key, items in grouped.items()
    ]
    return tuple(sorted(groups, key=lambda group: (group.date is None, group.key)))
