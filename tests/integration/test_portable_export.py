import base64
from hashlib import sha256
from io import StringIO
import json

from sqlalchemy.orm import Session
from tests.integration.test_durable_documents import vault_engine, candidate, setup_batch
from littleinfinity.ingestion.pipeline.documents import commit_unit, finish_batch, exclude_record
from littleinfinity.recovery.portable import export_account
from littleinfinity.retrieval.documents import search_documents


def test_portable_projection_retains_exact_bytes_and_excludes_removed_records(vault_engine):
    doc = candidate('# रंग\nWatercolor'.encode())
    aid,bid=setup_batch(vault_engine,[doc])
    with Session(vault_engine) as s,s.begin():
        commit_unit(s,bid,doc.selector,doc.raw_bytes,doc);finish_batch(s,bid)
    output=StringIO()
    with Session(vault_engine) as s,s.begin():
        manifest=export_account(s,aid,output)
        hit=search_documents(s,aid,'Watercolor')[0]
    lines=output.getvalue().splitlines(keepends=True)
    rows=[json.loads(line) for line in lines]
    assert manifest['content_sha256']==sha256(''.join(lines[:-1]).encode()).hexdigest()
    assert rows[0]['full_database_backup'] is False
    evidence=next(row for row in rows if row['type']=='evidence')
    assert base64.b64decode(evidence['raw_base64'])==doc.raw_bytes
    assert evidence['text']==doc.text and rows[-1]['type']=='complete'
    with Session(vault_engine) as s,s.begin():
        exclude_record(s,hit['id'])
        filtered=StringIO(); result=export_account(s,aid,filtered)
        assert result['counts']['records']==result['counts']['evidence']==0
        assert 'Watercolor' not in filtered.getvalue()
