from __future__ import annotations

import hashlib
import sqlite3
import zlib
from pathlib import Path

import pytest

from littleinfinity.domain.documents import DocumentCandidate
from littleinfinity.ingestion.adapters.notion import inventory_outcomes
from littleinfinity.ingestion.readers.capture import CaptureError, CaptureLimits, CaptureReader


PAGE = "Notes/Private title 0123456789abcdef0123456789abcdef.md"


def make_capture(path: Path, files: list[tuple[str, bytes]]) -> None:
    db = sqlite3.connect(path)
    try:
        db.executescript('''
            CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT);
            CREATE TABLE file(id INTEGER PRIMARY KEY,selector TEXT,size INTEGER,sha256 TEXT);
            CREATE TABLE chunk(file_id INTEGER,seq INTEGER,raw_size INTEGER,data BLOB,PRIMARY KEY(file_id,seq));
        ''')
        db.executemany("INSERT INTO metadata VALUES (?,?)", [
            ("parser_version", "personal-export-capture-v1"), ("verified", "true"), ("source", "notion")])
        for fid, (selector, raw) in enumerate(files, 1):
            db.execute("INSERT INTO file VALUES (?,?,?,?)", (fid, selector, len(raw), hashlib.sha256(raw).hexdigest()))
            if raw:
                db.execute("INSERT INTO chunk VALUES (?,0,?,?)", (fid, len(raw), zlib.compress(raw)))
        db.commit()
    finally:
        db.close()


def mutate(path: Path, sql: str, values: tuple = ()) -> None:
    db = sqlite3.connect(path)
    try:
        db.execute(sql, values)
        db.commit()
    finally:
        db.close()


def test_unicode_empty_and_csv_preserved_without_owner_inference(tmp_path):
    path = tmp_path / "capture.sqlite"
    raw = "# नमस्ते 👋\nLink [x](other.md)\n".encode("utf-8")
    make_capture(path, [(PAGE, raw), ("Empty fedcba9876543210fedcba9876543210.md", b""), ("rows.csv", b"Name,Name\na,b\n")])
    with CaptureReader(path) as reader:
        outcomes = list(inventory_outcomes(reader))
        digest = reader.manifest_digest
        assert [o.disposition for o in outcomes] == ["document", "empty_preserved", "unsupported_preserved"]
        doc = outcomes[0].document
        assert doc and doc.raw_bytes == raw and doc.text == raw.decode("utf-8")
        assert doc.author_role == doc.time_precision == "unknown"
        assert doc.source_key == "0123456789abcdef0123456789abcdef"
    with CaptureReader(path) as reader:
        assert reader.manifest_digest == digest


@pytest.mark.parametrize("selector", ["../secret.md", "C:/secret.md", "/secret.md", "a\\secret.md", "a//secret.md"])
def test_unsafe_paths_refused_with_safe_error(tmp_path, selector):
    path = tmp_path / "capture.sqlite"
    make_capture(path, [(selector, b"secret")])
    with pytest.raises(CaptureError, match="^capture_unsafe_selector$"):
        with CaptureReader(path):
            pass


@pytest.mark.parametrize("sql,values,error", [
    ("UPDATE chunk SET seq=1", (), "capture_invalid_chunks"),
    ("UPDATE chunk SET data=?", (zlib.compress(b"WRONG"),), "capture_invalid_compression"),
    ("UPDATE file SET sha256=?", ("0" * 64,), "capture_digest_mismatch"),
    ("DELETE FROM chunk", (), "capture_length_mismatch"),
])
def test_corrupt_chunks_refused(tmp_path, sql, values, error):
    path = tmp_path / "capture.sqlite"
    make_capture(path, [(PAGE, b"four")])
    mutate(path, sql, values)
    with CaptureReader(path) as reader:
        with pytest.raises(CaptureError, match=f"^{error}$"):
            reader.read(reader.inventory()[0])


def test_bomb_and_trailing_zlib_data_bounded(tmp_path):
    path = tmp_path / "capture.sqlite"
    make_capture(path, [(PAGE, b"four")])
    mutate(path, "UPDATE chunk SET data=?", (zlib.compress(b"x" * 10_000_000),))
    with CaptureReader(path) as reader:
        with pytest.raises(CaptureError, match="capture_invalid_compression"):
            reader.read(reader.inventory()[0])
    mutate(path, "UPDATE chunk SET data=?", (zlib.compress(b"four") + b"hidden",))
    with CaptureReader(path) as reader:
        with pytest.raises(CaptureError, match="capture_invalid_compression"):
            reader.read(reader.inventory()[0])


def test_unfinished_schema_and_limits_refused(tmp_path):
    path = tmp_path / "capture.sqlite"
    make_capture(path, [(PAGE, b"four")])
    with pytest.raises(CaptureError, match="capture_size_limit"):
        with CaptureReader(path, CaptureLimits(max_file_bytes=3)):
            pass
    mutate(path, "UPDATE metadata SET value='false' WHERE key='verified'")
    with pytest.raises(CaptureError, match="capture_unfinished"):
        with CaptureReader(path):
            pass
    mutate(path, "UPDATE metadata SET value='true' WHERE key='verified'")
    mutate(path, "DROP TABLE chunk")
    with pytest.raises(CaptureError, match="capture_unsupported_schema"):
        with CaptureReader(path):
            pass


def test_duplicate_page_ids_and_plain_markdown_do_not_merge(tmp_path):
    path = tmp_path / "capture.sqlite"
    make_capture(path, [(PAGE, b"a"), ("Other 0123456789abcdef0123456789abcdef.md", b"b")])
    with CaptureReader(path) as reader:
        with pytest.raises(ValueError, match="^notion_duplicate_page_id$"):
            list(inventory_outcomes(reader))
    mutate(path, "UPDATE file SET selector='plain.md' WHERE id=2")
    with CaptureReader(path) as reader:
        with pytest.raises(ValueError, match="^notion_invalid_page_id$"):
            list(inventory_outcomes(reader))


def test_snapshot_is_stable_and_input_connection_cannot_write(tmp_path):
    path = tmp_path / "capture.sqlite"
    make_capture(path, [(PAGE, b"four")])
    db = sqlite3.connect(path)
    db.execute("PRAGMA journal_mode=WAL")
    db.close()
    with CaptureReader(path) as reader:
        entry = reader.inventory()[0]
        with pytest.raises(sqlite3.OperationalError):
            reader._db.execute("DELETE FROM file")
        mutate(path, "UPDATE chunk SET data=?", (zlib.compress(b"evil"),))
        assert reader.read(entry) == b"four"
    with CaptureReader(path) as reader:
        with pytest.raises(CaptureError, match="capture_digest_mismatch"):
            reader.read(reader.inventory()[0])


def test_document_contract_rejects_changed_text_and_digest():
    fields = dict(source_family="notes", source_key="doc-1", selector="a.txt", raw_bytes=b"hello",
                  text="hello", title="", sha256=hashlib.sha256(b"hello").hexdigest(), media_type="text/plain")
    assert DocumentCandidate(**fields).schema_version == 3
    with pytest.raises(ValueError, match="document_text_mismatch"):
        DocumentCandidate(**(fields | {"text": "rewritten"}))
    with pytest.raises(ValueError, match="document_digest_mismatch"):
        DocumentCandidate(**(fields | {"sha256": "0" * 64}))
