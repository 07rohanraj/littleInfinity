"""Retrieval metrics over canonical provenance IDs, never source text.

Repeated chunks of the same evidence origin cannot count as extra recall.
Expected labels come from a reviewed dataset, not from the retriever itself.
"""
def score_ranking(actual: tuple[str, ...], relevant: frozenset[str], *, k: int = 10) -> dict:
    if type(k) is not int or not 1 <= k <= 1000:
        raise ValueError('invalid_evaluation_cutoff')
    if any(not isinstance(value,str) or not value for value in (*actual,*relevant)):
        raise ValueError('invalid_evaluation_identity')
    top = actual[:k]
    retrieved = set(top)
    correct = retrieved & relevant
    return {
        'precision': len(correct)/len(retrieved) if retrieved else (1.0 if not relevant else 0.0),
        'recall': len(correct)/len(relevant) if relevant else (1.0 if not retrieved else 0.0),
        'reciprocal_rank': next((1.0/(index+1) for index,value in enumerate(top) if value in relevant),0.0),
        'duplicate_count': len(top)-len(retrieved),
        'abstention_correct': not retrieved if not relevant else None,
    }
