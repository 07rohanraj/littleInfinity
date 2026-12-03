"""Deterministic exact-phrase lexical search; this is not semantic retrieval."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date as date_type
from typing import Any

from ..domain.records import AuthorRole, Bundle
from .timeline import _normalize_author, declared_local_date


@dataclass(frozen=True)
class SearchExcerpt:
    evidence_id: str
    source_id: str
    source_record_id: str
    text: str
    source_selector: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "evidence_id": self.evidence_id,
            "source_id": self.source_id,
            "source_record_id": self.source_record_id,
            "text": self.text,
            "source_selector": self.source_selector,
        }


@dataclass(frozen=True)
class SearchHit:
    record_id: str
    source_id: str
    source_record_id: str
    author_role: str
    actor_id: str
    occurred_on: str | None
    time_precision: str
    timezone_status: str
    evidence_ids: tuple[str, ...]
    excerpts: tuple[SearchExcerpt, ...]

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
            "excerpts": [excerpt.to_dict() for excerpt in self.excerpts],
        }


def _normalize_date(value: str | None) -> str | None:
    if value is None:
        return None
    return date_type.fromisoformat(value).isoformat()


def search_exact(
    bundle: Bundle,
    query: str,
    *,
    source_id: str | None = None,
    author_role: AuthorRole | str | None = None,
    date: str | None = None,
) -> tuple[SearchHit, ...]:
    if not isinstance(query, str):
        raise ValueError("query must be a string")
    phrase = query.casefold()
    if not phrase.strip():
        return ()
    role = _normalize_author(author_role)
    declared_date = _normalize_date(date)
    evidence_by_id = {item.evidence_id: item for item in bundle.evidence}
    hits: list[SearchHit] = []
    for record in bundle.records:
        if not record.privacy.local_search:
            continue
        if source_id is not None and record.source_id != source_id:
            continue
        if role is not None and record.author_role.value != role:
            continue
        occurred_on = declared_local_date(record.occurred_at)
        if declared_date is not None and occurred_on != declared_date:
            continue
        excerpts: list[SearchExcerpt] = []
        for evidence_id in sorted(record.evidence_ids):
            evidence = evidence_by_id[evidence_id]
            if phrase not in evidence.retained_text.casefold():
                continue
            excerpts.append(
                SearchExcerpt(
                    evidence_id=evidence.evidence_id,
                    source_id=evidence.source_id,
                    source_record_id=evidence.source_record_id,
                    text=evidence.retained_text,
                    source_selector=evidence.source_selector,
                )
            )
        if not excerpts:
            continue
        hits.append(
            SearchHit(
                record_id=record.record_id,
                source_id=record.source_id,
                source_record_id=record.source_record_id,
                author_role=record.author_role.value,
                actor_id=record.actor_id,
                occurred_on=occurred_on,
                time_precision=record.occurred_at.precision.value,
                timezone_status=record.occurred_at.timezone_status.value,
                evidence_ids=tuple(item.evidence_id for item in excerpts),
                excerpts=tuple(excerpts),
            )
        )
    return tuple(sorted(hits, key=lambda hit: (hit.record_id, hit.occurred_on or "")))
