"""Local-only workload estimation over canonical text units.

No model call, provider client, export upload or personal-data read happens here.
Token counts come from an explicit tokenizer adapter; byte length is never used
as a token proxy for Hindi, English, code or mixed text.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Callable, Iterable


OWNER_ROLES = {"user", "self"}
REPRESENTATIONS = {"owner_statement", "assistant_generated", "copied_html", "copied_text"}
ASSUMPTIONS = (
    "rate_card_hypothetical_until_provider_selected",
    "tokenizer_adapter_declared_explicitly",
)


@dataclass(frozen=True)
class TokenizerAdapter:
    revision: str
    count: Callable[[str], int]

    def __post_init__(self) -> None:
        if not isinstance(self.revision, str) or not self.revision or len(self.revision) > 128:
            raise ValueError("capacity_invalid_tokenizer_revision")
        if not callable(self.count):
            raise ValueError("capacity_invalid_tokenizer")


@dataclass(frozen=True)
class WorkloadUnit:
    unit_id: str
    text: str
    source: str
    author_role: str
    representation: str = "owner_statement"
    context_digest: str = ""
    scope: str = "default"

    def __post_init__(self) -> None:
        for value, limit in ((self.unit_id, 512), (self.source, 128), (self.scope, 128)):
            if not isinstance(value, str) or not value or len(value) > limit or "\x00" in value:
                raise ValueError("capacity_invalid_unit")
        if (not isinstance(self.context_digest, str) or len(self.context_digest) > 128
                or "\x00" in self.context_digest or not isinstance(self.text, str)):
            raise ValueError("capacity_invalid_unit")
        if self.representation not in REPRESENTATIONS:
            raise ValueError("capacity_invalid_representation")
        if self.representation == "owner_statement" and self.author_role not in OWNER_ROLES:
            raise ValueError("capacity_owner_representation_requires_owner_role")
        if self.representation == "assistant_generated" and self.author_role != "assistant":
            raise ValueError("capacity_assistant_representation_requires_assistant_role")


@dataclass(frozen=True)
class CapacityLimits:
    output_ratio: float = 0.25
    output_cap_tokens: int = 4096
    retry_reserve_ratio: float = 0.10
    consolidation_ratio: float = 0.05
    histogram_bucket_tokens: int = 100

    def __post_init__(self) -> None:
        if not 0 <= self.output_ratio <= 1 or not 0 <= self.retry_reserve_ratio <= 1:
            raise ValueError("capacity_invalid_ratio")
        if not 0 <= self.consolidation_ratio <= 1:
            raise ValueError("capacity_invalid_ratio")
        if self.output_cap_tokens <= 0 or self.histogram_bucket_tokens <= 0:
            raise ValueError("capacity_invalid_limit")


@dataclass(frozen=True)
class WorkloadEstimate:
    tokenizer_revision: str
    histogram: tuple[tuple[int, int], ...]
    eligible_unit_count: int
    independent_owner_unit_count: int
    duplicate_representation_count: int
    excluded_scope_unit_count: int
    excluded_role_unit_count: int
    representation_counts: tuple[tuple[str, int], ...]
    source_coverage: tuple[tuple[str, int], ...]
    new_unit_count: int
    changed_unit_count: int
    context_invalidated_unit_count: int
    input_tokens: int
    output_tokens: int
    retry_reserve_tokens: int
    consolidation_tokens: int
    budget_tokens: int
    current_generation_bytes: int
    previous_generation_bytes: int
    rebuild_peak_bytes: int
    assumptions: tuple[str, ...] = ASSUMPTIONS


def synthetic_tokenizer() -> TokenizerAdapter:
    """Deterministic CI adapter: one code point per token, never a byte proxy."""
    return TokenizerAdapter("synthetic-codepoint-v1", lambda text: len(text))


def _digest(unit: WorkloadUnit) -> str:
    return hashlib.sha256(unit.text.encode("utf-8")).hexdigest()


def _ceil(value: float) -> int:
    rounded = int(value)
    return rounded if rounded == value else rounded + 1


def estimate_workload(
    units: Iterable[WorkloadUnit],
    *,
    tokenizer: TokenizerAdapter,
    previous: Iterable[WorkloadUnit] = (),
    limits: CapacityLimits | None = None,
    eligible_scopes: set[str] | None = None,
    eligible_roles: set[str] | None = None,
) -> WorkloadEstimate:
    """Estimate a bounded generation budget from already-permitted text units."""
    if not isinstance(tokenizer, TokenizerAdapter):
        raise ValueError("capacity_invalid_tokenizer")
    limits = limits or CapacityLimits()
    current = tuple(units)
    prior = {unit.unit_id: unit for unit in previous}
    counts: dict[str, int] = {}
    for unit in current:
        counts[unit.unit_id] = tokenizer.count(unit.text)
        if counts[unit.unit_id] < 0:
            raise ValueError("capacity_invalid_token_count")

    if eligible_roles is not None and any(not isinstance(role, str) or not role for role in eligible_roles):
        raise ValueError("capacity_invalid_eligible_roles")
    sources: dict[str, int] = {}
    histogram: dict[int, int] = {}
    representations: dict[str, int] = {}
    seen: set[str] = set()
    independent = duplicates = excluded = excluded_roles = 0
    input_tokens = 0
    for unit in current:
        sources[unit.source] = sources.get(unit.source, 0) + 1
        representations[unit.representation] = representations.get(unit.representation, 0) + 1
        bucket = (counts[unit.unit_id] // limits.histogram_bucket_tokens) * limits.histogram_bucket_tokens
        histogram[bucket] = histogram.get(bucket, 0) + 1
        if eligible_scopes is not None and unit.scope not in eligible_scopes:
            excluded += 1
            continue
        if eligible_roles is not None and unit.author_role not in eligible_roles:
            excluded_roles += 1
            continue
        if unit.representation != "owner_statement":
            duplicates += 1
            continue
        fingerprint = _digest(unit)
        if fingerprint in seen:
            duplicates += 1
            continue
        seen.add(fingerprint)
        independent += 1
        input_tokens += counts[unit.unit_id]

    new = changed = invalidated = 0
    for unit in current:
        old = prior.get(unit.unit_id)
        if old is None:
            new += 1
        elif old.text != unit.text:
            changed += 1
        elif old.context_digest != unit.context_digest:
            invalidated += 1

    output_tokens = min(_ceil(input_tokens * limits.output_ratio), limits.output_cap_tokens)
    retry_reserve = _ceil((input_tokens + output_tokens) * limits.retry_reserve_ratio)
    consolidation = _ceil(output_tokens * limits.consolidation_ratio)
    budget = input_tokens + output_tokens + retry_reserve + consolidation
    current_bytes = sum(len(unit.text.encode("utf-8")) for unit in current)
    previous_bytes = sum(len(unit.text.encode("utf-8")) for unit in prior.values())
    return WorkloadEstimate(
        tokenizer_revision=tokenizer.revision,
        histogram=tuple(sorted(histogram.items())),
        eligible_unit_count=len(current) - excluded - excluded_roles,
        independent_owner_unit_count=independent,
        duplicate_representation_count=duplicates,
        excluded_scope_unit_count=excluded,
        excluded_role_unit_count=excluded_roles,
        representation_counts=tuple(sorted(representations.items())),
        source_coverage=tuple(sorted(sources.items())),
        new_unit_count=new,
        changed_unit_count=changed,
        context_invalidated_unit_count=invalidated,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        retry_reserve_tokens=retry_reserve,
        consolidation_tokens=consolidation,
        budget_tokens=budget,
        current_generation_bytes=current_bytes,
        previous_generation_bytes=previous_bytes,
        rebuild_peak_bytes=current_bytes + previous_bytes,
    )
