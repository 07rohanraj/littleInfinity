"""Optional CPU embedding provider: pinned files, local reads, no downloader.

Not wired to imports or search. Caller must authorize/filter evidence before
encoding. Oversized passages fail rather than silently losing their ending.
"""
from hashlib import sha256
from pathlib import Path
from typing import Literal, Sequence

from .embedding_contract import EmbeddingBatch, EmbeddingRecipe


MODEL_ID = "Xenova/multilingual-e5-small"
REVISION = "761b726dd34fb83930e26aab4e9ac3899aa1fa78"
FILES = {
    "model_quantized.onnx": (118308185, "f80102d3f2a1229f387d3c81909990d8945513e347b0eab049f7de3c6f98c193"),
    "tokenizer.json": (17082730, "0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39"),
}


class EmbeddingUnavailable(ValueError):
    """Redacted failure code; never interpolate input text or local paths."""


def verify_model_files(directory: Path) -> None:
    try:
        for name, (size, digest) in FILES.items():
            path = directory / name
            if path.stat().st_size != size:
                raise EmbeddingUnavailable("embedding_file_integrity_failed")
            with path.open("rb") as stream:
                actual = sha256()
                for block in iter(lambda: stream.read(1024 * 1024), b""):
                    actual.update(block)
            if actual.hexdigest() != digest:
                raise EmbeddingUnavailable("embedding_file_integrity_failed")
    except OSError:
        raise EmbeddingUnavailable("embedding_files_unavailable") from None


class LocalE5:
    def __init__(self, directory: Path):
        verify_model_files(directory)
        try:
            import numpy as np
            import onnxruntime as ort
            import tokenizers
        except ImportError:
            raise EmbeddingUnavailable("embedding_dependencies_unavailable") from None
        self._np = np
        ort.disable_telemetry_events()
        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        options.inter_op_num_threads = 1
        options.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
        options.log_severity_level = 4
        try:
            self._session = ort.InferenceSession(str(directory / "model_quantized.onnx"),
                sess_options=options, providers=["CPUExecutionProvider"])
            self._tokenizer = tokenizers.Tokenizer.from_file(str(directory / "tokenizer.json"))
            self._tokenizer.no_truncation()
            self._tokenizer.no_padding()
        except Exception:
            raise EmbeddingUnavailable("embedding_load_failed") from None
        self.recipe = EmbeddingRecipe(MODEL_ID, REVISION, FILES["model_quantized.onnx"][1],
            FILES["tokenizer.json"][1], f"onnxruntime:{ort.__version__};tokenizers:{tokenizers.__version__};numpy:{np.__version__};single-item-no-pad-cpu2-v1",
            384, 512, "query: ", "passage: ")

    def passage_token_count(self, text: str) -> int:
        """Count prefix and special tokens without truncation or inference."""
        if not isinstance(text, str) or len(text) > 16384:
            raise EmbeddingUnavailable("invalid_embedding_inputs")
        return len(self._tokenizer.encode(self.recipe.passage_prefix + text).ids)

    def encode(self, texts: Sequence[str], *, kind: Literal["query", "passage"]) -> EmbeddingBatch:
        if (isinstance(texts, (str, bytes)) or not 1 <= len(texts) <= 8
                or kind not in {"query", "passage"}
                or any(not isinstance(text, str) or not text.strip() or len(text) > 16384 for text in texts)):
            raise EmbeddingUnavailable("invalid_embedding_inputs")
        prefix = self.recipe.query_prefix if kind == "query" else self.recipe.passage_prefix
        try:
            encoded = self._tokenizer.encode_batch([prefix + text for text in texts])
            counts = tuple(sum(item.attention_mask) for item in encoded)
            if any(count > self.recipe.max_tokens for count in counts):
                raise EmbeddingUnavailable("embedding_input_exceeds_token_budget")
            np = self._np
            vectors = []
            # Dynamic int8 quantization changes with other items in a batch.
            # Single-item execution makes each retained vector independent of
            # import batching/padding, at a measured throughput trade-off.
            for item in encoded:
                arrays = {
                    "input_ids": np.asarray([item.ids], dtype=np.int64),
                    "attention_mask": np.asarray([item.attention_mask], dtype=np.int64),
                    "token_type_ids": np.asarray([item.type_ids], dtype=np.int64),
                }
                names = {entry.name for entry in self._session.get_inputs()}
                if not names <= arrays.keys():
                    raise EmbeddingUnavailable("embedding_model_signature_mismatch")
                hidden = self._session.run(None, {name: arrays[name] for name in names})[0]
                if hidden.shape != (1, len(item.ids), self.recipe.dimensions):
                    raise EmbeddingUnavailable("embedding_model_shape_mismatch")
                mask = arrays["attention_mask"][..., None]
                pooled = (hidden * mask).sum(axis=1) / mask.sum(axis=1)
                normalized = pooled / np.linalg.norm(pooled, axis=1, keepdims=True)
                vectors.append(tuple(float(value) for value in normalized[0]))
            return EmbeddingBatch(self.recipe, tuple(vectors), counts)
        except EmbeddingUnavailable:
            raise
        except Exception:
            raise EmbeddingUnavailable("embedding_inference_failed") from None
