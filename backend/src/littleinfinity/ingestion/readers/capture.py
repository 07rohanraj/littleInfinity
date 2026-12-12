"""Read verified personal-export captures without trusting their stored labels.

The connection holds one SQLite read snapshot. Integrity is checked for each unit
when consumed; the manifest digest alone is not evidence-content verification.
"""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import zlib
from dataclasses import dataclass
from pathlib import Path, PurePosixPath


class CaptureError(ValueError):
    """A safe diagnostic code; never includes private selectors or source text."""


@dataclass(frozen=True)
class CaptureLimits:
    max_files: int = 100_000
    max_file_bytes: int = 16 * 1024 * 1024
    max_total_bytes: int = 2 * 1024 * 1024 * 1024
    max_chunk_bytes: int = 1024 * 1024
    max_compressed_chunk_bytes: int = 2 * 1024 * 1024
    max_chunks_per_file: int = 4096

    def __post_init__(self) -> None:
        if any(type(x) is not int or x <= 0 for x in vars(self).values()):
            raise CaptureError("capture_invalid_limits")


@dataclass(frozen=True)
class CaptureEntry:
    id: int
    selector: str
    size: int
    sha256: str


class CaptureReader:
    def __init__(self, path: Path | str, limits: CaptureLimits | None = None) -> None:
        self.path = Path(path)
        self.limits = limits or CaptureLimits()
        self._db: sqlite3.Connection | None = None
        self._entries: tuple[CaptureEntry, ...] = ()
        self._by_id: dict[int, CaptureEntry] = {}
        self.metadata: dict[str, str] = {}
        self.manifest_digest = ""

    def __enter__(self) -> CaptureReader:
        if self.path.name.endswith(".partial.sqlite"):
            raise CaptureError("capture_unfinished")
        try:
            path = self.path.resolve(strict=True)
            self._db = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)
            self._db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, self.limits.max_compressed_chunk_bytes + 8192)
            self._db.execute("PRAGMA query_only=ON")
            self._db.execute("PRAGMA trusted_schema=OFF")
            self._db.execute("BEGIN")
            self._load_manifest()
        except CaptureError:
            self.close()
            raise
        except (OSError, sqlite3.Error, TypeError, ValueError):
            self.close()
            raise CaptureError("capture_invalid_store") from None
        return self

    def _load_manifest(self) -> None:
        assert self._db is not None
        required = {
            "metadata": {"key", "value"},
            "file": {"id", "selector", "size", "sha256"},
            "chunk": {"file_id", "seq", "raw_size", "data"},
        }
        for table, columns in required.items():
            row = self._db.execute("SELECT type FROM sqlite_master WHERE name=?", (table,)).fetchone()
            if row != ("table",):
                raise CaptureError("capture_unsupported_schema")
            actual = {row[1] for row in self._db.execute(f'PRAGMA table_info("{table}")')}
            if actual != columns:
                raise CaptureError("capture_unsupported_schema")
        metadata_rows = self._db.execute("SELECT key,value FROM metadata LIMIT 101").fetchall()
        if len(metadata_rows) > 100 or any(not isinstance(k, str) or not isinstance(v, str) for k, v in metadata_rows):
            raise CaptureError("capture_invalid_metadata")
        self.metadata = dict(metadata_rows)
        if len(self.metadata) != len(metadata_rows):
            raise CaptureError("capture_invalid_metadata")
        if self.metadata.get("parser_version") != "personal-export-capture-v1":
            raise CaptureError("capture_unsupported_version")
        if self.metadata.get("verified") != "true":
            raise CaptureError("capture_unfinished")
        entries = []
        selectors: set[str] = set()
        total = 0
        for fid, selector, size, digest in self._db.execute(
            "SELECT id,selector,size,sha256 FROM file ORDER BY id LIMIT ?", (self.limits.max_files + 1,)
        ):
            if type(fid) is not int or fid <= 0 or type(size) is not int or size < 0:
                raise CaptureError("capture_invalid_manifest")
            if not isinstance(selector, str) or not selector or len(selector) > 4096 or "\x00" in selector:
                raise CaptureError("capture_unsafe_selector")
            parts = selector.split("/")
            if PurePosixPath(selector).is_absolute() or any(p in {"", ".", ".."} for p in parts) or "\\" in selector or ":" in selector:
                raise CaptureError("capture_unsafe_selector")
            if selector in selectors:
                raise CaptureError("capture_duplicate_selector")
            selectors.add(selector)
            if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
                raise CaptureError("capture_invalid_digest")
            total += size
            if size > self.limits.max_file_bytes or total > self.limits.max_total_bytes:
                raise CaptureError("capture_size_limit")
            entries.append(CaptureEntry(fid, selector, size, digest))
        if len(entries) > self.limits.max_files or len({e.id for e in entries}) != len(entries):
            raise CaptureError("capture_file_limit")
        self._entries = tuple(entries)
        self._by_id = {e.id: e for e in entries}
        # Includes known and unknown metadata plus every ordered manifest field.
        manifest = {"reader": "capture-reader-v1", "metadata": self.metadata,
                    "entries": [vars(entry) for entry in entries]}
        self.manifest_digest = hashlib.sha256(json.dumps(manifest, sort_keys=True, ensure_ascii=False,
                                                        separators=(",", ":")).encode("utf-8")).hexdigest()

    def inventory(self) -> tuple[CaptureEntry, ...]:
        if self._db is None:
            raise CaptureError("capture_reader_closed")
        return self._entries

    def read(self, entry: CaptureEntry) -> bytes:
        if self._db is None:
            raise CaptureError("capture_reader_closed")
        if self._by_id.get(entry.id) != entry:
            raise CaptureError("capture_unknown_entry")
        try:
            # Check compressed lengths before loading any blobs into Python memory.
            rows = self._db.execute(
                "SELECT seq,raw_size,length(data) FROM chunk WHERE file_id=? ORDER BY seq LIMIT ?",
                (entry.id, self.limits.max_chunks_per_file + 1),
            ).fetchall()
            if len(rows) > self.limits.max_chunks_per_file:
                raise CaptureError("capture_chunk_limit")
            total = 0
            for expected_seq, (seq, raw_size, packed_size) in enumerate(rows):
                if type(seq) is not int or seq != expected_seq or type(raw_size) is not int or not 0 < raw_size <= self.limits.max_chunk_bytes:
                    raise CaptureError("capture_invalid_chunks")
                if type(packed_size) is not int or not 0 < packed_size <= self.limits.max_compressed_chunk_bytes:
                    raise CaptureError("capture_chunk_limit")
                total += raw_size
                if total > entry.size:
                    raise CaptureError("capture_length_mismatch")
            if total != entry.size:
                raise CaptureError("capture_length_mismatch")
            blocks = []
            for seq, raw_size, _ in rows:
                (packed,) = self._db.execute("SELECT data FROM chunk WHERE file_id=? AND seq=?", (entry.id, seq)).fetchone()
                if not isinstance(packed, bytes):
                    raise CaptureError("capture_invalid_chunks")
                dec = zlib.decompressobj()
                block = dec.decompress(packed, raw_size + 1)
                if len(block) != raw_size or not dec.eof or dec.unconsumed_tail or dec.unused_data:
                    raise CaptureError("capture_invalid_compression")
                blocks.append(block)
            raw = b"".join(blocks)
            if hashlib.sha256(raw).hexdigest() != entry.sha256:
                raise CaptureError("capture_digest_mismatch")
            return raw
        except (sqlite3.Error, zlib.error, TypeError):
            raise CaptureError("capture_invalid_chunks") from None

    def close(self) -> None:
        if self._db is not None:
            self._db.close()
            self._db = None

    def __exit__(self, *_: object) -> None:
        self.close()
