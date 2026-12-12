"""Capture previously skipped extensionless and .bin Takeout entries."""

from __future__ import annotations

import argparse
import hashlib
import sqlite3
import zlib
import zipfile
from pathlib import Path

from capture_takeout_zip import CHUNK_SIZE


def augment(archive: Path, capture: Path) -> int:
    with sqlite3.connect(capture) as db, zipfile.ZipFile(archive) as source:
        if "captured" not in [c[1] for c in db.execute("PRAGMA table_info(entry)")]:
            raise ValueError("Capture does not have a selective manifest")
        with archive.open("rb") as stream:
            archive_hash = hashlib.file_digest(stream, "sha256").hexdigest()
        if db.execute("SELECT name, size, sha256 FROM archive").fetchone() != (
            archive.name,
            archive.stat().st_size,
            archive_hash,
        ):
            raise ValueError("Archive differs from verified capture")
        rows = db.execute(
            "SELECT id, selector, size, crc32 FROM entry WHERE captured=0"
        ).fetchall()
        count = 0
        for entry_id, selector, expected_size, expected_crc in rows:
            if Path(selector).suffix.lower() not in ("", ".bin"):
                continue
            info = source.getinfo(selector)
            if info.file_size != expected_size or info.CRC != expected_crc:
                raise ValueError("ZIP entry metadata changed")
            digest = hashlib.sha256()
            size = 0
            seq = 0
            with source.open(info) as stream:
                while block := stream.read(CHUNK_SIZE):
                    db.execute(
                        "INSERT INTO chunk VALUES (?, ?, ?, ?)",
                        (entry_id, seq, len(block), zlib.compress(block, level=6)),
                    )
                    digest.update(block)
                    size += len(block)
                    seq += 1
            if size != expected_size:
                raise ValueError("ZIP entry size changed")
            db.execute(
                "UPDATE entry SET sha256=?, chunk_count=?, captured=1 WHERE id=?",
                (digest.hexdigest(), seq, entry_id),
            )
            rebuilt = hashlib.sha256()
            for raw_size, compressed in db.execute(
                "SELECT raw_size, compressed FROM chunk WHERE entry_id=? ORDER BY seq",
                (entry_id,),
            ):
                block = zlib.decompress(compressed)
                if len(block) != raw_size:
                    raise ValueError("Captured chunk length changed")
                rebuilt.update(block)
            if rebuilt.hexdigest() != digest.hexdigest():
                raise ValueError("Captured entry differs from ZIP")
            count += 1
        db.commit()
        return count


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("capture", type=Path)
    args = parser.parse_args()
    print(f"Additional ambiguous-type entries captured: {augment(args.archive, args.capture)}")
