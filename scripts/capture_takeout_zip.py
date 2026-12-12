"""Capture selected Takeout ZIP entries in private SQLite without unpacking.

The output is an interim, source-preserving store. It is not the application vault,
an import, a backup, or permission to delete the original archive.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import sqlite3
import zlib
import zipfile
from pathlib import Path


CHUNK_SIZE = 1024 * 1024
STRUCTURED_EXTENSIONS = {
    ".csv", ".docx", ".html", ".ics", ".ipynb", ".json", ".md",
    ".pdf", ".sql", ".tcx", ".txt", ".vcf", ".xlsx", ".zip",
}


def capture(archive: Path, output_dir: Path, structured_only: bool = False) -> Path:
    archive = archive.resolve(strict=True)
    output_dir.mkdir(parents=True, exist_ok=True)
    target = output_dir / f"{archive.name}.capture.sqlite"
    partial = output_dir / f"{archive.name}.capture.partial.sqlite"
    if target.exists() or partial.exists():
        raise FileExistsError("Capture already exists; inspect it before retrying")

    db = sqlite3.connect(partial)
    try:
        db.execute("PRAGMA synchronous=FULL")
        db.executescript(
            """
            CREATE TABLE archive (name TEXT NOT NULL, size INTEGER NOT NULL,
                sha256 TEXT NOT NULL, entry_count INTEGER NOT NULL);
            CREATE TABLE entry (id INTEGER PRIMARY KEY, selector TEXT NOT NULL,
                size INTEGER NOT NULL, crc32 INTEGER NOT NULL,
                sha256 TEXT, chunk_count INTEGER NOT NULL,
                captured INTEGER NOT NULL);
            CREATE TABLE chunk (entry_id INTEGER NOT NULL, seq INTEGER NOT NULL,
                raw_size INTEGER NOT NULL, compressed BLOB NOT NULL,
                PRIMARY KEY (entry_id, seq));
            """
        )
        count = 0
        with zipfile.ZipFile(archive) as source:
            for info in source.infolist():
                if info.is_dir():
                    continue
                if info.flag_bits & 0x1:
                    raise ValueError("Encrypted ZIP entry is unsupported")
                count += 1
                if structured_only and Path(info.filename).suffix.lower() not in STRUCTURED_EXTENSIONS:
                    db.execute(
                        "INSERT INTO entry VALUES (?, ?, ?, ?, NULL, 0, 0)",
                        (count, info.filename, info.file_size, info.CRC),
                    )
                    continue
                digest = hashlib.sha256()
                size = 0
                seq = 0
                with source.open(info) as stream:
                    while block := stream.read(CHUNK_SIZE):
                        digest.update(block)
                        size += len(block)
                        db.execute(
                            "INSERT INTO chunk VALUES (?, ?, ?, ?)",
                            (count, seq, len(block), zlib.compress(block, level=6)),
                        )
                        seq += 1
                if size != info.file_size:
                    raise ValueError("ZIP entry size mismatch")
                db.execute(
                    "INSERT INTO entry VALUES (?, ?, ?, ?, ?, ?, 1)",
                    (count, info.filename, size, info.CRC, digest.hexdigest(), seq),
                )

        archive_digest = hashlib.sha256()
        with archive.open("rb") as stream:
            while block := stream.read(CHUNK_SIZE):
                archive_digest.update(block)
        db.execute(
            "INSERT INTO archive VALUES (?, ?, ?, ?)",
            (archive.name, archive.stat().st_size, archive_digest.hexdigest(), count),
        )
        db.commit()

        for entry_id, expected_size, expected_hash, expected_chunks in db.execute(
            "SELECT id, size, sha256, chunk_count FROM entry WHERE captured=1 ORDER BY id"
        ):
            digest = hashlib.sha256()
            size = 0
            chunks = 0
            for raw_size, compressed in db.execute(
                "SELECT raw_size, compressed FROM chunk WHERE entry_id=? ORDER BY seq",
                (entry_id,),
            ):
                block = zlib.decompress(compressed)
                if len(block) != raw_size:
                    raise ValueError("Captured chunk size mismatch")
                digest.update(block)
                size += len(block)
                chunks += 1
            if size != expected_size or digest.hexdigest() != expected_hash or chunks != expected_chunks:
                raise ValueError("Captured entry verification failed")
        if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise ValueError("Capture database integrity check failed")
    except BaseException:
        db.close()
        raise
    db.close()
    os.replace(partial, target)
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output_dir", type=Path)
    parser.add_argument("--structured-only", action="store_true")
    args = parser.parse_args()
    result = capture(args.archive, args.output_dir, args.structured_only)
    print(f"Verified private capture: {result.name} (structured-only={args.structured_only})")
