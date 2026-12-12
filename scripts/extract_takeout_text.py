"""Extract searchable document text from private Takeout captures."""

from __future__ import annotations

import argparse
import io
import logging
import sqlite3
import xml.etree.ElementTree as ET
import zipfile
import zlib
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path

from pypdf import PdfReader


logging.getLogger("pypdf").setLevel(logging.ERROR)
TEXT_TYPES = {".pdf", ".docx", ".html", ".txt", ".md", ".sql", ".ipynb", ".xlsx"}


class VisibleText(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.hidden = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"script", "style"}:
            self.hidden += 1
        if tag in {"p", "div", "br", "li", "h1", "h2", "h3"}:
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style"} and self.hidden:
            self.hidden -= 1

    def handle_data(self, data: str) -> None:
        if not self.hidden:
            self.parts.append(data)


def extract(raw: bytes, suffix: str) -> tuple[str, int]:
    if suffix == ".pdf":
        reader = PdfReader(io.BytesIO(raw), strict=False)
        return "\n".join(page.extract_text() or "" for page in reader.pages), len(reader.pages)
    if suffix == ".docx":
        with zipfile.ZipFile(io.BytesIO(raw)) as doc:
            xml = ET.fromstring(doc.read("word/document.xml"))
        return "\n".join(node.text or "" for node in xml.iter() if node.tag.endswith("}t")), 0
    if suffix == ".html":
        parser = VisibleText()
        parser.feed(raw.decode("utf-8-sig", errors="replace"))
        return "".join(parser.parts), 0
    if suffix == ".xlsx":
        from openpyxl import load_workbook

        workbook = load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
        try:
            lines = [
                "\t".join("" if value is None else str(value) for value in row)
                for sheet in workbook.worksheets
                for row in sheet.iter_rows(values_only=True)
            ]
        finally:
            workbook.close()
        return "\n".join(lines), 0
    return raw.decode("utf-8-sig", errors="replace"), 0


def process(capture: Path) -> Counter[str]:
    stats: Counter[str] = Counter()
    with sqlite3.connect(capture) as db:
        db.execute(
            """CREATE TABLE IF NOT EXISTS extracted_text (
                entry_id INTEGER PRIMARY KEY, parser TEXT NOT NULL,
                characters INTEGER NOT NULL, pages INTEGER NOT NULL,
                compressed_utf8 BLOB, error_type TEXT
            )"""
        )
        try:
            rows = db.execute("SELECT id, selector FROM entry WHERE captured=1").fetchall()
        except sqlite3.OperationalError:
            rows = db.execute("SELECT id, selector FROM entry").fetchall()
        for entry_id, selector in rows:
            suffix = Path(selector).suffix.lower()
            if suffix not in TEXT_TYPES:
                continue
            previous = db.execute(
                "SELECT error_type FROM extracted_text WHERE entry_id=?", (entry_id,)
            ).fetchone()
            if previous and previous[0] != "ModuleNotFoundError":
                continue
            if previous:
                db.execute("DELETE FROM extracted_text WHERE entry_id=?", (entry_id,))
            raw = b"".join(
                zlib.decompress(compressed)
                for (compressed,) in db.execute(
                    "SELECT compressed FROM chunk WHERE entry_id=? ORDER BY seq", (entry_id,)
                )
            )
            try:
                content, pages = extract(raw, suffix)
                db.execute(
                    "INSERT INTO extracted_text VALUES (?, ?, ?, ?, ?, NULL)",
                    (entry_id, suffix, len(content), pages, zlib.compress(content.encode("utf-8"))),
                )
                stats[f"ok:{suffix}"] += 1
                stats["characters"] += len(content)
                stats["pdf_pages"] += pages
            except Exception as exc:
                db.execute(
                    "INSERT INTO extracted_text VALUES (?, ?, 0, 0, NULL, ?)",
                    (entry_id, suffix, type(exc).__name__),
                )
                stats[f"error:{suffix}"] += 1
        db.commit()
    return stats


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture_dir", type=Path)
    args = parser.parse_args()
    total: Counter[str] = Counter()
    for capture_file in sorted(args.capture_dir.glob("*.capture.sqlite")):
        total.update(process(capture_file))
    print(dict(total))
