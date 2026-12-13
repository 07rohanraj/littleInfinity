"""Immutable identities and validated outputs for replaceable embedding providers."""
from dataclasses import asdict, dataclass
from hashlib import sha256
import json
import math
import re


@dataclass(frozen=True)
class EmbeddingRecipe:
    model_id: str
    revision: str
    weights_sha256: str
    tokenizer_sha256: str
    runtime: str
    dimensions: int
    max_tokens: int
    query_prefix: str
    passage_prefix: str
    pooling: str = "masked_mean"
    normalization: str = "l2"

    def __post_init__(self) -> None:
        for value in (self.model_id, self.revision, self.runtime):
            if not isinstance(value, str) or not value.strip() or len(value) > 255 or "\x00" in value:
                raise ValueError("invalid_embedding_recipe")
        for digest in (self.weights_sha256, self.tokenizer_sha256):
            if not isinstance(digest, str) or re.fullmatch(r"[0-9a-f]{64}", digest) is None:
                raise ValueError("invalid_embedding_digest")
        if (type(self.dimensions) is not int or not 1 <= self.dimensions <= 4096
                or type(self.max_tokens) is not int or not 1 <= self.max_tokens <= 32768):
            raise ValueError("invalid_embedding_shape")
        if self.pooling != "masked_mean" or self.normalization != "l2":
            raise ValueError("unsupported_embedding_transform")
        for prefix in (self.query_prefix, self.passage_prefix):
            if not isinstance(prefix, str) or len(prefix) > 100 or "\x00" in prefix:
                raise ValueError("invalid_embedding_prefix")

    @property
    def id(self) -> str:
        encoded = json.dumps(asdict(self), sort_keys=True, separators=(",", ":")).encode()
        return sha256(encoded).hexdigest()


@dataclass(frozen=True)
class EmbeddingBatch:
    recipe: EmbeddingRecipe
    vectors: tuple[tuple[float, ...], ...]
    token_counts: tuple[int, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.recipe, EmbeddingRecipe):
            raise ValueError("invalid_embedding_recipe")
        if (not isinstance(self.vectors, (tuple, list)) or not isinstance(self.token_counts, (tuple, list))
                or not 1 <= len(self.vectors) <= 8 or len(self.vectors) != len(self.token_counts)):
            raise ValueError("invalid_embedding_batch")
        if any(not isinstance(vector, (tuple, list)) or len(vector) != self.recipe.dimensions
               for vector in self.vectors):
            raise ValueError("invalid_embedding_shape")
        vectors = tuple(tuple(vector) for vector in self.vectors)
        counts = tuple(self.token_counts)
        for vector, count in zip(vectors, counts):
            if (type(count) is not int or not 1 <= count <= self.recipe.max_tokens
                    or len(vector) != self.recipe.dimensions):
                raise ValueError("invalid_embedding_shape")
            if any(type(value) not in (int, float) or not -1.0001 <= value <= 1.0001
                    or not math.isfinite(value) for value in vector):
                raise ValueError("invalid_embedding_values")
            if not math.isclose(math.hypot(*vector), 1.0, rel_tol=1e-4, abs_tol=1e-4):
                raise ValueError("embedding_not_normalized")
        object.__setattr__(self, "vectors", vectors)
        object.__setattr__(self, "token_counts", counts)
