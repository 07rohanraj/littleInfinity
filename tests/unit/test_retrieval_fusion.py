from __future__ import annotations

import pytest

from littleinfinity.retrieval.fusion import Candidate, Ranking, fuse_rankings


def evidence(identifier: str, origin: str) -> Candidate:
    return Candidate(identifier, "evidence", (origin,))


def test_hybrid_match_beats_one_lane_and_results_are_lane_order_independent():
    a = evidence("a", "origin-a")
    b = evidence("b", "origin-b")
    c = evidence("c", "origin-c")
    lexical = Ranking("lexical", (a, b))
    semantic = Ranking("semantic", (c, b), "model-v1-generation-2", channel="semantic")
    kwargs = {"query_embedding_set_id": "model-v1-generation-2"}
    result = fuse_rankings((lexical, semantic), **kwargs)
    assert result[0].representative == b
    assert result[0].ranking_names == ("lexical", "semantic")
    assert result == fuse_rankings((semantic, lexical), **kwargs)


def test_generated_paraphrases_and_overlapping_chunks_cannot_amplify_an_origin():
    raw = evidence("raw", "origin-a")
    generated = tuple(Candidate(f"derived-{i}", "knowledge", ("origin-a",)) for i in range(20))
    other = evidence("other", "origin-b")
    result = fuse_rankings((Ranking("lexical", (*generated, raw, other)),))
    baseline = fuse_rankings((Ranking("lexical", (raw, other)),))
    assert result[0].representative == raw
    assert len(result[0].matched_artifact_ids) == 21
    assert [hit.score for hit in result] == [hit.score for hit in baseline]


def test_distinct_repeated_events_and_multi_origin_dossier_are_not_merged():
    first = evidence("first-occurrence", "event-one")
    repeated = evidence("second-occurrence", "event-two")
    dossier = Candidate("dossier", "knowledge", ("event-two", "event-one", "event-one"))
    result = fuse_rankings((Ranking("lexical", (first, repeated, dossier)),))
    assert len(result) == 3
    assert dossier.origin_ids == ("event-one", "event-two")


@pytest.mark.parametrize("expected", [None, "same-dimension-other-model", "old-generation"])
def test_generation_mismatch_is_rejected_even_for_empty_rankings(expected):
    with pytest.raises(ValueError, match="^embedding_generation_mismatch$"):
        fuse_rankings((Ranking("semantic", (), "active-generation", channel="semantic"),), query_embedding_set_id=expected)


def test_semantic_lane_cannot_omit_its_embedding_generation():
    with pytest.raises(ValueError, match="^missing_embedding_set_id$"):
        Ranking("semantic", (), channel="semantic")
    with pytest.raises(ValueError, match="^unexpected_embedding_set_id$"):
        Ranking("lexical", (), "generation")


def test_bad_provenance_cannot_silently_change_identity_across_lanes():
    with pytest.raises(ValueError, match="^conflicting_artifact_provenance$"):
        fuse_rankings((Ranking("one", (evidence("same", "x"),)), Ranking("two", (evidence("same", "y"),))))
    with pytest.raises(ValueError, match="^missing_provenance_origins$"):
        Candidate("generated", "knowledge", ())
    with pytest.raises(ValueError, match="^missing_provenance_origins$"):
        Candidate("generated", "knowledge", "not-a-list")  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="^duplicate_ranking_name$"):
        fuse_rankings((Ranking("one", ()), Ranking("one", ())))


def test_lexical_fallback_and_bounded_deterministic_ties():
    assert fuse_rankings(()) == ()
    a = Ranking("one", (evidence("a", "oa"),))
    b = Ranking("two", (evidence("b", "ob"),))
    assert [hit.representative.artifact_id for hit in fuse_rankings((b, a), limit=1)] == ["a"]
    assert fuse_rankings((a,), limit=0) == ()
    with pytest.raises(ValueError, match="^invalid_fusion_limit$"):
        fuse_rankings((a,), limit=1001)
