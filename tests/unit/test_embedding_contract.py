from dataclasses import replace
from pathlib import Path

import pytest

from littleinfinity.intelligence.embedding_contract import EmbeddingBatch, EmbeddingRecipe
from littleinfinity.intelligence.local_e5 import EmbeddingUnavailable, verify_model_files


def recipe():
    return EmbeddingRecipe("synthetic", "v1", "a" * 64, "b" * 64, "cpu-v1", 2, 512, "query: ", "passage: ")


def test_same_dimension_does_not_mean_same_embedding_generation():
    initial = recipe()
    for changes in ({"revision": "v2"}, {"weights_sha256": "c" * 64},
                    {"tokenizer_sha256": "d" * 64}, {"query_prefix": ""},
                    {"max_tokens": 256}, {"runtime": "cpu-v2"}):
        assert replace(initial, **changes).id != initial.id
    assert replace(initial).id == initial.id


@pytest.mark.parametrize("vector,count", [([float("nan"), 0], 4), ([float("inf"), 0], 4),
    ([0, 0], 4), ([1, 1], 4), ([1], 4), ([True, 0], 4), ([1, 0], 513), ([1, 0], True),
    ([10**500, 0], 4)])
def test_unusable_vectors_and_silent_truncation_cannot_enter_batch(vector, count):
    with pytest.raises(ValueError):
        EmbeddingBatch(recipe(), [vector], [count])


def test_batch_detaches_caller_owned_mutable_vectors():
    source = [[0.6, 0.8]]
    result = EmbeddingBatch(recipe(), source, [5])
    source[0][0] = 10
    assert result.vectors == ((0.6, 0.8),)


def test_unbounded_provider_iterables_are_rejected_without_consumption():
    def never_consume():
        raise AssertionError("unbounded iterable consumed")
        yield [1, 0]
    with pytest.raises(ValueError, match="invalid_embedding_batch"):
        EmbeddingBatch(recipe(), never_consume(), [5])


def test_model_integrity_failure_precedes_optional_runtime_loading(tmp_path: Path):
    with pytest.raises(EmbeddingUnavailable, match="embedding_files_unavailable"):
        verify_model_files(tmp_path)
    (tmp_path / "model_quantized.onnx").write_bytes(b"untrusted model")
    with pytest.raises(EmbeddingUnavailable, match="embedding_file_integrity_failed"):
        verify_model_files(tmp_path)
