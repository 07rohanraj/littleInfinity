"""Build a private message-level index for an already verified Takeout capture.

This reads the MBOX directly from the ZIP and keeps message headers and byte spans
in the private capture database. Full message bytes remain in the capture chunks.
"""

from __future__ import annotations

import argparse
import hashlib
import sqlite3
import zipfile
from email.parser import BytesHeaderParser
from email.policy import default
from pathlib import Path


HEADER_LIMIT = 1024 * 1024


def index_mail(archive: Path, capture: Path) -> int:
    with sqlite3.connect(capture) as db, zipfile.ZipFile(archive) as source:
        rows = db.execute(
            "SELECT id, selector, size, sha256 FROM entry WHERE lower(selector) LIKE '%.mbox'"
        ).fetchall()
        if len(rows) != 1:
            raise ValueError("Expected exactly one captured MBOX entry")
        entry_id, selector, expected_size, expected_hash = rows[0]
        with archive.open("rb") as archive_stream:
            archive_hash = hashlib.file_digest(archive_stream, "sha256").hexdigest()
        if db.execute("SELECT name, size, sha256 FROM archive").fetchone() != (
            archive.name,
            archive.stat().st_size,
            archive_hash,
        ):
            raise ValueError("Archive differs from verified capture")
        if db.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='mail_message'"
        ).fetchone():
            raise FileExistsError("Mail index already exists")
        db.execute(
            """CREATE TABLE mail_message (
                ordinal INTEGER PRIMARY KEY, entry_id INTEGER NOT NULL,
                byte_start INTEGER NOT NULL, byte_length INTEGER NOT NULL,
                subject TEXT, sender TEXT, recipients TEXT, sent_date TEXT,
                message_id TEXT, header_truncated INTEGER NOT NULL
            )"""
        )
        digest = hashlib.sha256()
        offset = 0
        start = None
        headers = bytearray()
        in_headers = False
        truncated = False
        count = 0

        def save(end: int) -> None:
            nonlocal count
            if start is None:
                return
            parsed = BytesHeaderParser(policy=default).parsebytes(bytes(headers))
            count += 1
            db.execute(
                "INSERT INTO mail_message VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    count,
                    entry_id,
                    start,
                    end - start,
                    str(parsed.get("Subject", "")),
                    str(parsed.get("From", "")),
                    str(parsed.get("To", "")),
                    str(parsed.get("Date", "")),
                    str(parsed.get("Message-ID", "")),
                    int(truncated),
                ),
            )

        with source.open(selector) as stream:
            for line in stream:
                digest.update(line)
                if line.startswith(b"From "):
                    save(offset)
                    start = offset
                    headers = bytearray()
                    in_headers = True
                    truncated = False
                elif in_headers:
                    if line in (b"\n", b"\r\n"):
                        in_headers = False
                    elif len(headers) + len(line) <= HEADER_LIMIT:
                        headers.extend(line)
                    else:
                        in_headers = False
                        truncated = True
                offset += len(line)
            save(offset)
        if offset != expected_size or digest.hexdigest() != expected_hash:
            raise ValueError("MBOX differs from verified capture")
        if start is None:
            raise ValueError("No MBOX message boundaries found")
        db.commit()
        return count


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("capture", type=Path)
    args = parser.parse_args()
    print(f"Indexed {index_mail(args.archive, args.capture)} private mail messages")
