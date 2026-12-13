"""Exact byte slices within bounded source units, independent of source format.

Digests bind bytes, not people/record identity or authorization. A consumer must
match the unit to its approved manifest before accepting a derived record.
"""
from dataclasses import dataclass, field
from hashlib import sha256
import re


MAX_UNIT_BYTES = 16 * 1024 * 1024


@dataclass(frozen=True)
class SourceSlice:
    unit_selector: str
    unit_sha256: str
    start_byte: int
    end_byte: int
    payload_sha256: str

    def __post_init__(self):
        if (not isinstance(self.unit_selector, str) or not self.unit_selector
                or len(self.unit_selector) > 4096 or "\x00" in self.unit_selector):
            raise ValueError("invalid_source_slice_selector")
        for digest in (self.unit_sha256, self.payload_sha256):
            if not isinstance(digest, str) or re.fullmatch(r"[0-9a-f]{64}", digest) is None:
                raise ValueError("invalid_source_slice_digest")
        if (type(self.start_byte) is not int or type(self.end_byte) is not int
                or not 0 <= self.start_byte < self.end_byte <= MAX_UNIT_BYTES):
            raise ValueError("invalid_source_slice_bounds")


@dataclass(frozen=True)
class HashedInput:
    selector: str
    raw_bytes: bytes = field(repr=False)
    sha256: str = field(init=False)

    def __post_init__(self):
        if (not isinstance(self.selector, str) or not self.selector or len(self.selector) > 4096
                or "\x00" in self.selector or not isinstance(self.raw_bytes, bytes)
                or len(self.raw_bytes) > MAX_UNIT_BYTES):
            raise ValueError("invalid_hashed_input")
        object.__setattr__(self, "sha256", sha256(self.raw_bytes).hexdigest())

    def slice(self, start_byte: int, end_byte: int) -> SourceSlice:
        if (type(start_byte) is not int or type(end_byte) is not int
                or not 0 <= start_byte < end_byte <= len(self.raw_bytes)):
            raise ValueError("invalid_source_slice_bounds")
        return SourceSlice(self.selector, self.sha256, start_byte, end_byte,
            sha256(self.raw_bytes[start_byte:end_byte]).hexdigest())

    def read(self, span: SourceSlice) -> bytes:
        if (not isinstance(span, SourceSlice) or span.unit_selector != self.selector
                or span.unit_sha256 != self.sha256 or span.end_byte > len(self.raw_bytes)):
            raise ValueError("source_slice_input_mismatch")
        raw = self.raw_bytes[span.start_byte:span.end_byte]
        if sha256(raw).hexdigest() != span.payload_sha256:
            raise ValueError("source_slice_payload_mismatch")
        return raw
