"""Deterministic fusion of already eligible evidence and knowledge rankings.

Repositories must apply permissions, freshness, source and date filters first.
This module handles identifiers only. It cannot establish independence of sources,
infer identity from text similarity, validate support, or authorize a result.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class Candidate:
    artifact_id: str
    kind: Literal["evidence", "knowledge"]
    # Canonical provenance-origin IDs, not chunk IDs or model-run IDs. A summary
    # must carry its original support origins rather than claiming a new origin.
    origin_ids: tuple[str, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.artifact_id, str) or not self.artifact_id.strip():
            raise ValueError("invalid_artifact_id")
        if self.kind not in ("evidence", "knowledge"):
            raise ValueError("invalid_candidate_kind")
        if not isinstance(self.origin_ids, (tuple, list)) or not self.origin_ids or any(
            not isinstance(value, str) or not value.strip() for value in self.origin_ids
        ):
            raise ValueError("missing_provenance_origins")
        object.__setattr__(self, "origin_ids", tuple(sorted(set(self.origin_ids))))


@dataclass(frozen=True)
class Ranking:
    name: str
    candidates: tuple[Candidate, ...]
    # Required for semantic rankings. This identifies model, tokenizer, chunking
    # and generation together; vector dimension alone is not an identity.
    embedding_set_id: str | None = None
    channel: Literal["lexical", "semantic"] = "lexical"

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("invalid_ranking_name")
        if self.embedding_set_id is not None and (
            not isinstance(self.embedding_set_id, str) or not self.embedding_set_id.strip()
        ):
            raise ValueError("invalid_embedding_set_id")
        if self.channel not in ("lexical", "semantic"):
            raise ValueError("invalid_ranking_channel")
        if self.channel == "semantic" and self.embedding_set_id is None:
            raise ValueError("missing_embedding_set_id")
        if self.channel == "lexical" and self.embedding_set_id is not None:
            raise ValueError("unexpected_embedding_set_id")
        object.__setattr__(self, "candidates", tuple(self.candidates))
        if any(not isinstance(candidate, Candidate) for candidate in self.candidates):
            raise ValueError("invalid_ranking_candidate")


@dataclass(frozen=True)
class FusedHit:
    representative: Candidate
    score: float
    matched_artifact_ids: tuple[str, ...]
    ranking_names: tuple[str, ...]


def fuse_rankings(
    rankings: tuple[Ranking, ...],
    *,
    query_embedding_set_id: str | None = None,
    limit: int = 20,
    rank_constant: int = 60,
) -> tuple[FusedHit, ...]:
    """Reciprocal-rank fusion with one contribution per provenance set per lane.

    Exact matching origin sets are collapsed. Overlapping but different origin
    sets stay separate because a multi-source dossier is not equivalent to any
    one of its sources. The caller must compute origin IDs from known lineage;
    identical text alone must not collapse distinct repeated activity events.

    Repeated chunks or interpretations cannot inflate a lane's score or push
    later groups down: positions are counted after provenance-set deduplication.
    An original evidence candidate is the representative whenever available.
    """
    if type(limit) is not int or limit < 0 or limit > 1000:
        raise ValueError("invalid_fusion_limit")
    if type(rank_constant) is not int or rank_constant < 1:
        raise ValueError("invalid_rank_constant")
    names: set[str] = set()
    identities: dict[str, tuple[str, tuple[str, ...]]] = {}
    contributions: dict[tuple[str, ...], list[tuple[str, float]]] = {}
    artifacts: dict[tuple[str, ...], dict[str, Candidate]] = {}
    for ranking in rankings:
        if ranking.name in names:
            raise ValueError("duplicate_ranking_name")
        names.add(ranking.name)
        if ranking.embedding_set_id is not None and (
            query_embedding_set_id is None
            or ranking.embedding_set_id != query_embedding_set_id
        ):
            raise ValueError("embedding_generation_mismatch")
        seen: set[tuple[str, ...]] = set()
        for candidate in ranking.candidates:
            identity = (candidate.kind, candidate.origin_ids)
            previous = identities.setdefault(candidate.artifact_id, identity)
            if previous != identity:
                raise ValueError("conflicting_artifact_provenance")
            group = candidate.origin_ids
            artifacts.setdefault(group, {})[candidate.artifact_id] = candidate
            if group in seen:
                continue
            seen.add(group)
            contributions.setdefault(group, []).append(
                (ranking.name, 1.0 / (rank_constant + len(seen)))
            )
    hits = []
    for group, candidates in artifacts.items():
        representative = min(
            candidates.values(),
            key=lambda item: (item.kind != "evidence", item.artifact_id),
        )
        # Sorting contributions makes floating-point summation independent of
        # caller lane order; representative and final ties are deterministic.
        lanes = sorted(contributions[group])
        hits.append(
            FusedHit(
                representative=representative,
                score=sum(value for _, value in lanes),
                matched_artifact_ids=tuple(sorted(candidates)),
                ranking_names=tuple(name for name, _ in lanes),
            )
        )
    return tuple(
        sorted(hits, key=lambda hit: (-hit.score, hit.representative.artifact_id))[:limit]
    )
