"""Preserve complete local exports and derive private text/record indexes.

No deletion, network access, external link fetching, or identity inference.
Outputs contain personal data and must stay in a Git-ignored private directory.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import os
import re
import sqlite3
import zipfile
import zlib
from collections import Counter
from pathlib import Path

VERSION = 'personal-export-capture-v1'
CHUNK = 1024 * 1024
MAX_INDEX_BYTES = 16 * 1024 * 1024


def inventory(root: Path) -> list[Path]:
    result = []
    for base, dirs, files in os.walk(root, followlinks=False):
        for name in dirs + files:
            if (Path(base) / name).is_symlink():
                raise ValueError('Symlink in source tree')
        result.extend(Path(base) / name for name in files)
    return sorted(result)


def run(root: Path, output: Path, source: str) -> dict:
    if source not in {'notion','chatgpt','instagram','whatsapp','phone'}:
        raise ValueError('Unsupported capture source')
    root = root.resolve(strict=True)
    output = output.resolve()
    if output.is_relative_to(root):
        raise ValueError('Output must be outside source tree')
    output.mkdir(parents=True, exist_ok=True)
    target = output / f'{source}.sqlite'
    partial = output / f'{source}.partial.sqlite'
    if target.exists() or partial.exists():
        raise FileExistsError('Existing capture requires inspection before retry')
    files = inventory(root)
    before = {p.relative_to(root).as_posix(): (p.stat().st_size, p.stat().st_mtime_ns) for p in files}
    stats = Counter()
    db = sqlite3.connect(partial)
    db.executescript('''
        PRAGMA synchronous=FULL;
        CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT);
        CREATE TABLE file(id INTEGER PRIMARY KEY,selector TEXT,size INTEGER,sha256 TEXT);
        CREATE TABLE chunk(file_id INTEGER,seq INTEGER,raw_size INTEGER,data BLOB,PRIMARY KEY(file_id,seq));
        CREATE TABLE record(id INTEGER PRIMARY KEY,file_id INTEGER,selector TEXT,kind TEXT,source_id TEXT,payload BLOB);
        CREATE TABLE link(record_id INTEGER,target TEXT);
        CREATE TABLE outcome(file_id INTEGER PRIMARY KEY,status TEXT,error_type TEXT);
        CREATE TABLE nested_member(id INTEGER PRIMARY KEY,file_id INTEGER,ordinal INTEGER,selector TEXT,size INTEGER,sha256 TEXT);
        CREATE TABLE nested_chunk(member_id INTEGER,seq INTEGER,raw_size INTEGER,data BLOB,PRIMARY KEY(member_id,seq));
    ''')
    db.execute('INSERT INTO metadata VALUES (?,?)', ('parser_version', VERSION))
    db.execute('INSERT INTO metadata VALUES (?,?)', ('source', source))

    def record(fid: int, selector: str, kind: str, payload: str, source_id: str | None = None) -> int:
        cur = db.execute('INSERT INTO record(file_id,selector,kind,source_id,payload) VALUES (?,?,?,?,?)',
                         (fid, selector, kind, source_id, zlib.compress(payload.encode('utf-8'))))
        stats[kind] += 1
        return cur.lastrowid

    def derive(fid: int, selector: str, raw: bytes) -> None:
        suffix = Path(selector).suffix.lower()
        if suffix not in {'.json', '.md', '.csv', '.txt', '.html'}:
            return
        text = raw.decode('utf-8-sig')
        if suffix == '.json':
            obj = json.loads(text)
            if isinstance(obj, list):
                items = [(f'$/{i}', value) for i, value in enumerate(obj)]
            else:
                items = [('$', obj)]
            for pointer, value in items:
                sid = str(value.get('id')) if isinstance(value, dict) and value.get('id') is not None else None
                # Preserve whole conversation mappings, all branches, role labels,
                # source timestamps and unknown source extensions without flattening.
                kind = 'conversation' if source == 'chatgpt' and isinstance(value, dict) and 'mapping' in value else 'json_record'
                record(fid, selector + '#' + pointer, kind, json.dumps(value, ensure_ascii=False), sid)
        elif suffix == '.csv':
            rows = csv.reader(io.StringIO(text, newline=''))
            header = next(rows, [])
            record(fid, selector + '#header', 'csv_header', json.dumps(header, ensure_ascii=False))
            for index, row in enumerate(rows, 1):
                # Positional columns preserve duplicate headers, blank and extra cells.
                record(fid, selector + f'#row/{index}', 'csv_row', json.dumps(row, ensure_ascii=False))
        else:
            match = re.search(r'([0-9a-fA-F]{32})\.md$', selector)
            rid = record(fid, selector, 'markdown' if suffix == '.md' else 'text', text,
                         match.group(1).lower() if match else None)
            if suffix == '.md':
                for link in re.findall(r'!?\[[^\]]*\]\(([^\n]+?)\)', text):
                    db.execute('INSERT INTO link VALUES (?,?)', (rid, link))
                    stats['markdown_links'] += 1

    try:
        for fid, path in enumerate(files, 1):
            selector = path.relative_to(root).as_posix()
            digest = hashlib.sha256()
            size = 0
            with path.open('rb') as stream:
                seq = 0
                while block := stream.read(CHUNK):
                    digest.update(block)
                    size += len(block)
                    db.execute('INSERT INTO chunk VALUES (?,?,?,?)', (fid, seq, len(block), zlib.compress(block)))
                    seq += 1
            db.execute('INSERT INTO file VALUES (?,?,?,?)', (fid, selector, size, digest.hexdigest()))
            stats['files'] += 1
            stats['source_bytes'] += size
            try:
                suffix = path.suffix.lower()
                deferred = False
                if suffix == '.zip':
                    with zipfile.ZipFile(path) as archive:
                        for ordinal, info in enumerate(archive.infolist()):
                            if info.is_dir():
                                continue
                            cur = db.execute('INSERT INTO nested_member(file_id,ordinal,selector,size) VALUES (?,?,?,?)',
                                             (fid, ordinal, info.filename, info.file_size))
                            mid = cur.lastrowid
                            h = hashlib.sha256()
                            blocks = []
                            with archive.open(info) as stream:
                                seq = 0
                                while block := stream.read(CHUNK):
                                    h.update(block)
                                    db.execute('INSERT INTO nested_chunk VALUES (?,?,?,?)', (mid, seq, len(block), zlib.compress(block)))
                                    if (Path(info.filename).suffix.lower() in {'.txt','.json','.csv','.md','.html'}
                                            and info.file_size <= MAX_INDEX_BYTES):
                                        blocks.append(block)
                                    seq += 1
                            db.execute('UPDATE nested_member SET sha256=? WHERE id=?', (h.hexdigest(), mid))
                            stats['zip_members'] += 1
                            if (Path(info.filename).suffix.lower() in {'.txt','.json','.csv','.md','.html'}
                                    and info.file_size > MAX_INDEX_BYTES):
                                deferred = True
                                stats['deferred_members'] += 1
                            if blocks:
                                derive(fid, selector + '!/' + info.filename, b''.join(blocks))
                elif suffix in {'.txt','.json','.csv','.md','.html'}:
                    if size <= MAX_INDEX_BYTES:
                        derive(fid, selector, path.read_bytes())
                    else:
                        deferred = True
                        stats['deferred_files'] += 1
                status = ('preserved_index_deferred' if deferred else 'preserved_and_indexed'
                          if suffix in {'.zip','.txt','.json','.csv','.md','.html'} else 'preserved_binary')
                db.execute('INSERT INTO outcome VALUES (?,?,NULL)', (fid, status))
            except Exception as exc:
                db.execute('INSERT INTO outcome VALUES (?,?,?)', (fid, 'preserved_index_error', type(exc).__name__))
                stats['index_errors'] += 1
            if fid % 100 == 0:
                db.commit()

        # Independently reconstruct every file and nested member from stored chunks.
        for table, key, chunks, chunk_key in [('file','id','chunk','file_id'), ('nested_member','id','nested_chunk','member_id')]:
            for item_id, size, expected in db.execute(f'SELECT {key},size,sha256 FROM {table}'):
                h = hashlib.sha256()
                actual = 0
                for raw_size, packed in db.execute(f'SELECT raw_size,data FROM {chunks} WHERE {chunk_key}=? ORDER BY seq', (item_id,)):
                    block = zlib.decompress(packed)
                    if len(block) != raw_size:
                        raise ValueError('Chunk size mismatch')
                    h.update(block)
                    actual += len(block)
                if actual != size or h.hexdigest() != expected:
                    raise ValueError('Stored file verification failed')
                stats['verified_' + table] += 1
        after_files = inventory(root)
        after = {p.relative_to(root).as_posix(): (p.stat().st_size,p.stat().st_mtime_ns) for p in after_files}
        if before != after:
            raise ValueError('Source tree changed during capture')
        # Hash the original files again to detect edits even with unchanged length.
        for fid, path in enumerate(files, 1):
            with path.open('rb') as stream:
                digest = hashlib.file_digest(stream, 'sha256').hexdigest()
            if digest != db.execute('SELECT sha256 FROM file WHERE id=?', (fid,)).fetchone()[0]:
                raise ValueError('Source file changed during capture')
        if db.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
            raise ValueError('Database integrity check failed')
        db.execute('INSERT INTO metadata VALUES (?,?)', ('verified', 'true'))
        db.execute('INSERT INTO metadata VALUES (?,?)', ('summary', json.dumps(dict(stats))))
        db.commit()
    finally:
        db.close()
    os.replace(partial, target)
    return dict(stats, capture_bytes=target.stat().st_size)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('source', choices=['notion','chatgpt','instagram','whatsapp','phone'])
    args = parser.parse_args()
    print(json.dumps({'source': args.source, **run(args.root, args.output, args.source)}))
