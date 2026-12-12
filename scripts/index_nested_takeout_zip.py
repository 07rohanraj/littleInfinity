"""Inventory nested ZIPs and capture their structured files in a private store."""

from __future__ import annotations

import argparse
import hashlib
import io
import sqlite3
import zlib
import zipfile
from pathlib import Path

from capture_takeout_zip import STRUCTURED_EXTENSIONS


NESTED_STRUCTURED_EXTENSIONS = STRUCTURED_EXTENSIONS | {".py", ".xsd", ".svg", ".css"}


def index_nested(archive: Path, capture: Path) -> tuple[int, int]:
    with sqlite3.connect(capture) as db, zipfile.ZipFile(archive) as outer:
        if db.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='nested_entry'"
        ).fetchone():
            raise FileExistsError("Nested ZIP inventory already exists")
        db.executescript(
            """CREATE TABLE nested_entry (
                id INTEGER PRIMARY KEY, outer_entry_id INTEGER NOT NULL,
                selector TEXT NOT NULL, size INTEGER NOT NULL, crc32 INTEGER NOT NULL,
                sha256 TEXT, captured INTEGER NOT NULL);
            CREATE TABLE nested_chunk (
                nested_entry_id INTEGER PRIMARY KEY, raw_size INTEGER NOT NULL,
                compressed BLOB NOT NULL);
            """
        )
        total = 0
        kept = 0
        for outer_id, selector, outer_hash in db.execute(
            "SELECT id, selector, sha256 FROM entry WHERE lower(selector) LIKE '%.zip' AND captured=1"
        ):
            raw_zip = outer.read(selector)
            if hashlib.sha256(raw_zip).hexdigest() != outer_hash:
                raise ValueError("Nested ZIP differs from captured source")
            with zipfile.ZipFile(io.BytesIO(raw_zip)) as inner:
                for info in inner.infolist():
                    if info.is_dir():
                        continue
                    total += 1
                    selected = Path(info.filename).suffix.lower() in NESTED_STRUCTURED_EXTENSIONS
                    if selected:
                        raw = inner.read(info)
                        digest = hashlib.sha256(raw).hexdigest()
                        kept += 1
                    else:
                        raw = None
                        digest = None
                    db.execute(
                        "INSERT INTO nested_entry VALUES (?, ?, ?, ?, ?, ?, ?)",
                        (total, outer_id, info.filename, info.file_size, info.CRC, digest, int(selected)),
                    )
                    if raw is not None:
                        db.execute(
                            "INSERT INTO nested_chunk VALUES (?, ?, ?)",
                            (total, len(raw), zlib.compress(raw, level=6)),
                        )
        for raw_size, compressed, digest in db.execute(
            "SELECT c.raw_size, c.compressed, e.sha256 FROM nested_chunk c "
            "JOIN nested_entry e ON e.id=c.nested_entry_id"
        ):
            raw = zlib.decompress(compressed)
            if len(raw) != raw_size or hashlib.sha256(raw).hexdigest() != digest:
                raise ValueError("Nested structured capture verification failed")
        db.commit()
        return total, kept


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("capture", type=Path)
    args = parser.parse_args()
    total, kept = index_nested(args.archive, args.capture)
    print(f"Nested entries inventoried: {total}; structured entries captured: {kept}")
