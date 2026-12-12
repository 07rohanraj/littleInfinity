"""Index text and attachment metadata from a captured Takeout MBOX privately."""

from __future__ import annotations

import argparse
import hashlib
import sqlite3
import zipfile
import zlib
from collections import Counter
from email.parser import BytesParser
from email.policy import default
from pathlib import Path

from extract_takeout_text import VisibleText


def process(archive: Path, capture: Path) -> Counter[str]:
    stats: Counter[str] = Counter()
    with sqlite3.connect(capture) as db, zipfile.ZipFile(archive) as source:
        row = db.execute(
            "SELECT selector, sha256 FROM entry WHERE lower(selector) LIKE '%.mbox'"
        ).fetchone()
        if row is None:
            raise ValueError("No captured MBOX")
        selector, expected_hash = row
        expected_messages = db.execute("SELECT count(*) FROM mail_message").fetchone()[0]
        db.executescript(
            """CREATE TABLE IF NOT EXISTS mail_part (
                message_ordinal INTEGER NOT NULL, part_index INTEGER NOT NULL,
                content_type TEXT NOT NULL, disposition TEXT,
                filename TEXT, decoded_bytes INTEGER NOT NULL,
                text_characters INTEGER NOT NULL, text_zlib BLOB,
                error_type TEXT,
                PRIMARY KEY (message_ordinal, part_index));
            CREATE TABLE IF NOT EXISTS mail_parse_error (
                message_ordinal INTEGER PRIMARY KEY, error_type TEXT NOT NULL);
            """
        )
        digest = hashlib.sha256()
        ordinal = 0
        buffer = bytearray()

        def save_message() -> None:
            nonlocal ordinal
            if not buffer:
                return
            ordinal += 1
            if db.execute(
                "SELECT 1 FROM mail_part WHERE message_ordinal=?", (ordinal,)
            ).fetchone() or db.execute(
                "SELECT 1 FROM mail_parse_error WHERE message_ordinal=?", (ordinal,)
            ).fetchone():
                return
            try:
                raw = bytes(buffer).split(b"\n", 1)[1]
                message = BytesParser(policy=default).parsebytes(raw)
                for part_index, part in enumerate(message.walk()):
                    if part.is_multipart():
                        continue
                    payload = part.get_payload(decode=True) or b""
                    content_type = part.get_content_type()
                    disposition = part.get_content_disposition()
                    extracted = ""
                    if content_type.startswith("text/") and disposition != "attachment":
                        charset = part.get_content_charset() or "utf-8"
                        try:
                            extracted = payload.decode(charset, errors="replace")
                        except LookupError:
                            extracted = payload.decode("utf-8", errors="replace")
                        if content_type == "text/html":
                            html = VisibleText()
                            html.feed(extracted)
                            extracted = "".join(html.parts)
                    db.execute(
                        "INSERT INTO mail_part VALUES (?, ?, ?, ?, ?, ?, ?, ?, NULL)",
                        (
                            ordinal,
                            part_index,
                            content_type,
                            disposition,
                            part.get_filename(),
                            len(payload),
                            len(extracted),
                            zlib.compress(extracted.encode("utf-8")) if extracted else None,
                        ),
                    )
                    stats["parts"] += 1
                    stats["text_characters"] += len(extracted)
                    if disposition == "attachment" or part.get_filename():
                        stats["attachments"] += 1
                stats["messages"] += 1
            except Exception as exc:
                db.execute(
                    "DELETE FROM mail_part WHERE message_ordinal=?", (ordinal,)
                )
                db.execute(
                    "INSERT INTO mail_parse_error VALUES (?, ?)",
                    (ordinal, type(exc).__name__),
                )
                stats["errors"] += 1
            if ordinal % 500 == 0:
                db.commit()

        with source.open(selector) as stream:
            for line in stream:
                digest.update(line)
                if line.startswith(b"From "):
                    save_message()
                    buffer.clear()
                buffer.extend(line)
            save_message()
        if digest.hexdigest() != expected_hash or ordinal != expected_messages:
            raise ValueError("MBOX differs from indexed capture")
        db.commit()
    return stats


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("capture", type=Path)
    args = parser.parse_args()
    print(dict(process(args.archive, args.capture)))
