import pytest
from littleinfinity.evaluation.retrieval import score_ranking


def test_missing_false_positive_and_duplicate_origins_are_visible():
    score=score_ranking(('a','a','x','b'),frozenset({'a','b','c'}),k=4)
    assert score['precision']==pytest.approx(2/3)
    assert score['recall']==pytest.approx(2/3)
    assert score['duplicate_count']==1 and score['reciprocal_rank']==1.0
    truncated=score_ranking(('x','a'),frozenset({'a'}),k=1)
    assert truncated['precision']==truncated['recall']==truncated['reciprocal_rank']==0.0


def test_abstention_is_not_counted_as_success_for_answerable_questions():
    assert score_ranking((),frozenset())['abstention_correct'] is True
    assert score_ranking(('x',),frozenset())['abstention_correct'] is False
    missing=score_ranking((),frozenset({'a'}))
    assert missing['recall']==0.0 and missing['abstention_correct'] is None
