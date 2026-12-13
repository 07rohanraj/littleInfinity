"""Synthetic round-trip checks for the offline preservation maintenance tools."""
import json
import sqlite3
import zipfile
import zlib

import pytest
from scripts.capture_personal_exports import run as capture
from scripts.index_preserved_conversations import run as index_conversations


def test_original_and_nested_bytes_positional_csv_and_no_overwrite(tmp_path):
    source=tmp_path/'source';source.mkdir();target=tmp_path/'private'
    originals={'page.md':'# रंग\n[Link](elsewhere.md)'.encode(), 'table.csv':b'name,name\nA,B,C\n',
               'attachment.bin':bytes(range(256))}
    for name,raw in originals.items():(source/name).write_bytes(raw)
    with zipfile.ZipFile(source/'archive.zip','w') as archive:
        archive.writestr('nested.txt','Unicode रंग')
    stats=capture(source,target,'notion')
    assert stats['verified_file']==4 and stats['verified_nested_member']==1
    with sqlite3.connect(target/'notion.sqlite') as db:
        assert db.execute("SELECT value FROM metadata WHERE key='verified'").fetchone()[0]=='true'
        for name,raw in originals.items():
            chunks=db.execute('SELECT data FROM chunk JOIN file ON file.id=chunk.file_id WHERE selector=? ORDER BY seq',(name,))
            assert b''.join(zlib.decompress(row[0]) for row in chunks)==raw
        row=db.execute("SELECT payload FROM record WHERE kind='csv_row'").fetchone()
        assert json.loads(zlib.decompress(row[0]))==['A','B','C']
    with pytest.raises(FileExistsError):capture(source,target,'notion')
    with pytest.raises(ValueError,match='Unsupported'):capture(source,target,'../unexpected')


def test_conversation_nodes_keep_roles_and_whatsapp_spans_cover_all_text(tmp_path):
    chat=tmp_path/'chat';chat.mkdir();out=tmp_path/'out'
    mapping={'user':{'message':{'author':{'role':'user'},'content':{'parts':['Hello']}}},
             'assistant':{'message':{'author':{'role':'assistant'},'content':{'parts':['Reply']}}},'null':None}
    (chat/'conversations.json').write_text(json.dumps([{'id':'synthetic','mapping':mapping}]),encoding='utf-8')
    capture(chat,out,'chatgpt')
    assert index_conversations(out/'chatgpt.sqlite')['conversation_units']==3
    with sqlite3.connect(out/'chatgpt.sqlite') as db:
        assert {row[0] for row in db.execute('SELECT role FROM conversation_unit')}=={'user','assistant',None}
    whatsapp=tmp_path/'whatsapp';whatsapp.mkdir()
    text='Header\n12/12/2026, 10:00 - A: Hello\ncontinued\n12/12/2026, 10:01 - B: नमस्ते\n'
    (whatsapp/'chat.txt').write_text(text,encoding='utf-8',newline='')
    capture(whatsapp,out,'whatsapp');index_conversations(out/'whatsapp.sqlite')
    with sqlite3.connect(out/'whatsapp.sqlite') as db:
        spans=db.execute('SELECT start_char,end_char FROM conversation_unit ORDER BY ordinal').fetchall()
        assert spans[0][0]==0 and spans[-1][1]==len(text)
        assert ''.join(text[start:end] for start,end in spans)==text
        assert all(a[1]==b[0] for a,b in zip(spans,spans[1:]))


def test_large_indexing_is_explicitly_deferred_without_losing_bytes(tmp_path,monkeypatch):
    import scripts.capture_personal_exports as utility
    monkeypatch.setattr(utility,'MAX_INDEX_BYTES',16)
    source=tmp_path/'source';source.mkdir();out=tmp_path/'out'
    raw=b'word '*20
    (source/'large.txt').write_bytes(raw)
    with zipfile.ZipFile(source/'archive.zip','w') as archive:archive.writestr('nested.txt',raw)
    stats=capture(source,out,'notion')
    assert stats['deferred_files']==stats['deferred_members']==1
    with sqlite3.connect(out/'notion.sqlite') as db:
        assert {row[0] for row in db.execute('SELECT status FROM outcome')}=={'preserved_index_deferred'}
        assert b''.join(zlib.decompress(r[0]) for r in db.execute('SELECT data FROM nested_chunk ORDER BY seq'))==raw
        assert db.execute('SELECT count(*) FROM record').fetchone()[0]==0
