from __future__ import annotations

import pytest

from littleinfinity.capacity.estimator import (
    CapacityLimits,
    TokenizerAdapter,
    WorkloadUnit,
    estimate_workload,
    synthetic_tokenizer,
)


def unit(uid: str, text: str, source: str = "notes", role: str = "user", **kwargs) -> WorkloadUnit:
    return WorkloadUnit(uid, text, source, role, **kwargs)


def test_token_counts_use_adapter_not_bytes() -> None:
    units = [
        unit("hi", "नमस्ते दुनिया"),
        unit("en", "hello world"),
        unit("code", "def f(x):\n    return x + 1", "repo"),
    ]
    estimate = estimate_workload(units, tokenizer=synthetic_tokenizer())
    assert estimate.tokenizer_revision == "synthetic-codepoint-v1"
    assert estimate.input_tokens == sum(len(item.text) for item in units)
    assert estimate.input_tokens != sum(len(item.text.encode("utf-8")) for item in units)


def test_assistant_html_and_copies_are_not_independent_owner_facts() -> None:
    units = [
        unit("a", "shared owner text"),
        unit("b", "shared owner text"),
        unit("assistant", "assistant answer", role="assistant", representation="assistant_generated"),
        unit("html", "<p>same owner text</p>", representation="copied_html"),
        unit("copy", "shared owner text", representation="copied_text"),
        unit("unique", "another owner fact"),
    ]
    estimate = estimate_workload(units, tokenizer=synthetic_tokenizer())
    assert estimate.independent_owner_unit_count == 2
    assert estimate.duplicate_representation_count == 4
    assert estimate.input_tokens == len("shared owner text") + len("another owner fact")


def test_new_changed_and_context_invalidated_are_reported_separately() -> None:
    previous = [
        unit("changed", "old text"),
        unit("context", "stable text", context_digest="v1"),
        unit("removed", "gone"),
    ]
    current = [
        unit("changed", "new text"),
        unit("context", "stable text", context_digest="v2"),
        unit("added", "brand new"),
    ]
    estimate = estimate_workload(current, tokenizer=synthetic_tokenizer(), previous=previous)
    assert (estimate.new_unit_count, estimate.changed_unit_count, estimate.context_invalidated_unit_count) == (1, 1, 1)


def test_output_cap_and_retry_reserve_are_in_budget() -> None:
    limits = CapacityLimits(
        output_ratio=0.5,
        output_cap_tokens=100,
        retry_reserve_ratio=0.1,
        consolidation_ratio=0.1,
        histogram_bucket_tokens=100,
    )
    estimate = estimate_workload([unit("big", "x" * 1000)], tokenizer=synthetic_tokenizer(), limits=limits)
    assert estimate.input_tokens == 1000
    assert estimate.output_tokens == 100
    assert estimate.retry_reserve_tokens == 110
    assert estimate.consolidation_tokens == 10
    assert estimate.budget_tokens == 1220


def test_rebuild_peak_includes_old_and_new_generations() -> None:
    estimate = estimate_workload(
        [unit("a", "abcde")],
        tokenizer=synthetic_tokenizer(),
        previous=[unit("old", "abcd")],
    )
    assert estimate.current_generation_bytes == 5
    assert estimate.previous_generation_bytes == 4
    assert estimate.rebuild_peak_bytes == 9


def test_source_coverage_histogram_and_scopes_are_separate() -> None:
    units = [
        unit("a", "x" * 5, "notes"),
        unit("b", "y" * 15, "repo"),
        unit("c", "z" * 5, "notes", scope="private"),
    ]
    estimate = estimate_workload(
        units,
        tokenizer=synthetic_tokenizer(),
        eligible_scopes={"default"},
        limits=CapacityLimits(histogram_bucket_tokens=10),
    )
    assert estimate.source_coverage == (("notes", 2), ("repo", 1))
    assert estimate.histogram == ((0, 2), (10, 1))
    assert estimate.eligible_unit_count == 2
    assert estimate.excluded_scope_unit_count == 1
    assert estimate.independent_owner_unit_count == 2


def test_invalid_units_fail_closed_and_adapter_revision_is_reported() -> None:
    with pytest.raises(ValueError, match="^capacity_owner_representation_requires_owner_role$"):
        WorkloadUnit("x", "text", "notes", "assistant")
    with pytest.raises(ValueError, match="^capacity_invalid_representation$"):
        WorkloadUnit("x", "text", "notes", "user", representation="invented")
    with pytest.raises(ValueError, match="^capacity_invalid_unit$"):
        WorkloadUnit("", "text", "notes", "user")
    adapter = TokenizerAdapter("custom-v9", lambda text: len(text.split()))
    estimate = estimate_workload([unit("a", "one two three")], tokenizer=adapter)
    assert estimate.tokenizer_revision == "custom-v9"
    assert "rate_card_hypothetical_until_provider_selected" in estimate.assumptions

def test_eligible_roles_and_representation_counts_are_separate() -> None:
    units = [
        unit("owner", "owner fact"),
        unit("assistant", "answer", role="assistant", representation="assistant_generated"),
        unit("other", "someone else", role="other", representation="copied_text"),
    ]
    estimate = estimate_workload(units, tokenizer=synthetic_tokenizer(), eligible_roles={"user"})
    assert estimate.excluded_role_unit_count == 2
    assert estimate.eligible_unit_count == 1
    assert estimate.independent_owner_unit_count == 1
    assert estimate.input_tokens == len("owner fact")
    assert dict(estimate.representation_counts) == {
        "assistant_generated": 1,
        "copied_text": 1,
        "owner_statement": 1,
    }
