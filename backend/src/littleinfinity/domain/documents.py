"""Source-neutral document candidates, independent of persistence and providers.

This is the document extension proposed for canonical v3. Existing v1/v2 bundle
dispatch stays unchanged; a candidate is validated before a pipeline persists it.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass


@dataclass(frozen=True)
class DocumentCandidate:
    source_family: str
    source_key: str
    selector: str
    sha256: str
    raw_bytes: bytes
    text: str
    title: str
    media_type: str = "text/markdown"
    schema_version: int = 3
    author_role: str = "unknown"
    time_precision: str = "unknown"
    adapter_version: str = "notion-markdown-v1"

    def __post_init__(self) -> None:
        for value, limit in ((self.source_family, 64), (self.source_key, 512),
                             (self.selector, 4096), (self.adapter_version, 128)):
            if not isinstance(value, str) or not value or len(value) > limit or "\x00" in value:
                raise ValueError("document_invalid_identity")
        if self.schema_version != 3 or self.author_role != "unknown" or self.time_precision != "unknown":
            raise ValueError("document_unsupported_contract")
        if self.media_type not in {"text/markdown", "text/plain"}:
            raise ValueError("document_unsupported_media_type")
        if not isinstance(self.raw_bytes, bytes) or not isinstance(self.text, str) or not isinstance(self.title, str):
            raise ValueError("document_invalid_content")
        if hashlib.sha256(self.raw_bytes).hexdigest() != self.sha256:
            raise ValueError("document_digest_mismatch")
        try:
            decoded = self.raw_bytes.decode("utf-8-sig")
        except UnicodeDecodeError:
            raise ValueError("document_invalid_encoding") from None
        if decoded != self.text:
            raise ValueError("document_text_mismatch")
