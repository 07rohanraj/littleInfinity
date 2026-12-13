"""Index conversation nodes and WhatsApp text spans without inferring identity/time."""
import argparse
import json
import re
import sqlite3
import zlib
from pathlib import Path


def run(path: Path) -> dict:
    db = sqlite3.connect(path)
    try:
        source = db.execute("SELECT value FROM metadata WHERE key='source'").fetchone()[0]
        if db.execute("SELECT 1 FROM sqlite_master WHERE name='conversation_unit'").fetchone():
            raise ValueError('Conversation index already exists')
        db.execute('''CREATE TABLE conversation_unit (
            record_id INTEGER, ordinal INTEGER, source_id TEXT, role TEXT,
            start_char INTEGER, end_char INTEGER, payload BLOB,
            PRIMARY KEY(record_id,ordinal))''')
        count = 0
        boundary = re.compile(r'^\[?\d{1,4}[/.\-]\d{1,2}[/.\-]\d{1,4}.*?\d{1,2}:\d{2}')
        for rid, kind, packed in db.execute('SELECT id,kind,payload FROM record').fetchall():
            if source == 'chatgpt' and kind == 'conversation':
                obj = json.loads(zlib.decompress(packed))
                for ordinal, (node_id, node) in enumerate(obj.get('mapping', {}).items()):
                    message = node.get('message') if isinstance(node, dict) else None
                    author = message.get('author') if isinstance(message, dict) else None
                    role = author.get('role') if isinstance(author, dict) else None
                    db.execute('INSERT INTO conversation_unit VALUES (?,?,?,?,NULL,NULL,?)',
                               (rid, ordinal, node_id, role, zlib.compress(json.dumps(node, ensure_ascii=False).encode('utf-8'))))
                    count += 1
            elif source == 'whatsapp' and kind == 'text':
                text = zlib.decompress(packed).decode('utf-8')
                starts = [0]
                offset = 0
                for line in text.splitlines(keepends=True):
                    if offset and boundary.match(line.lstrip('\u200e\u200f')):
                        starts.append(offset)
                    offset += len(line)
                for ordinal, start in enumerate(starts):
                    end = starts[ordinal+1] if ordinal+1 < len(starts) else len(text)
                    db.execute('INSERT INTO conversation_unit VALUES (?,?,NULL,NULL,?,?,NULL)', (rid, ordinal, start, end))
                    count += 1
        db.execute('INSERT INTO metadata VALUES (?,?)', ('conversation_index_version', 'raw-nodes-and-candidate-spans-v1'))
        db.commit()
        return {'source': source, 'conversation_units': count}
    finally:
        db.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('capture', type=Path)
    print(json.dumps(run(parser.parse_args().capture)))
