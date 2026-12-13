import base64
from hashlib import sha256
from io import StringIO
import json
from contextlib import contextmanager

from sqlalchemy.orm import Session
from tests.integration.test_durable_documents import vault_engine, candidate, setup_batch
from littleinfinity.ingestion.pipeline.documents import commit_unit, finish_batch, exclude_record
from littleinfinity.recovery.portable import export_account
from littleinfinity.retrieval.documents import search_documents
from littleinfinity.recovery import maintenance
from littleinfinity.storage.vault import EvidenceChunk
from sqlalchemy import delete, func, select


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


def test_maintenance_commits_rebuild_and_publishes_only_a_complete_export(vault_engine,tmp_path,monkeypatch,capsys):
    doc=candidate();aid,bid=setup_batch(vault_engine,[doc])
    with Session(vault_engine) as s,s.begin():
        commit_unit(s,bid,doc.selector,doc.raw_bytes,doc);finish_batch(s,bid)
        eid=search_documents(s,aid,'watercolor')[0]['evidence_id']
        s.execute(delete(EvidenceChunk).where(EvidenceChunk.evidence_id==eid))
    @contextmanager
    def sessions():
        with Session(vault_engine) as session:yield session
    monkeypatch.setattr(maintenance,'db_session',sessions)
    assert maintenance.main(['rebuild-chunks','--account-id',aid])==0
    with Session(vault_engine) as s:
        assert s.scalar(select(func.count()).select_from(EvidenceChunk).where(EvidenceChunk.evidence_id==eid))==1
    output=tmp_path/'portable'
    assert maintenance.main(['export','--account-id',aid,'--output-directory',str(output)])==0
    assert (output/'evidence.jsonl').exists() and not (output/'evidence.jsonl.partial').exists()
    assert maintenance.main(['export','--account-id',aid,'--output-directory',str(output)])==1
    assert 'watercolor' not in capsys.readouterr().out
