"""Local preview/import orchestration using shared document-adapter dispatch."""
from pathlib import Path

from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from littleinfinity.ingestion.intake.document_adapters import select_document_adapter, verified_document_units
from littleinfinity.ingestion.readers.capture import CaptureLimits, CaptureReader
from .documents import InputUnit, ImportConflict, begin_batch, commit_unit, finish_batch, register_account


def process_capture(path: Path, *, engine: Engine | None = None, account_key: str = '',
                    policy_version: str = '', expected_snapshot: str | None = None) -> dict:
    with CaptureReader(path,CaptureLimits(max_file_bytes=8*1024*1024)) as reader:
        adapter=select_document_adapter(reader)
        counts={}
        for unit in verified_document_units(reader,adapter):
            counts[unit.disposition]=counts.get(unit.disposition,0)+1
        if engine is None:
            return {'snapshot':reader.manifest_digest,'source':adapter.family,'adapter_version':adapter.version,
                    'units':len(reader.inventory()),'dispositions':counts}
        if expected_snapshot!=reader.manifest_digest:raise ImportConflict('snapshot_changed')
        with Session(engine) as session,session.begin():
            aid=register_account(session,adapter.family,account_key)
            bid=begin_batch(session,aid,reader.manifest_digest,
                [InputUnit(e.selector,e.sha256,e.size) for e in reader.inventory()],
                parser_version=adapter.version,policy_version=policy_version)
        for unit in verified_document_units(reader,adapter):
            with Session(engine) as session,session.begin():
                commit_unit(session,bid,unit.entry.selector,unit.raw_bytes,unit.document)
        with Session(engine) as session,session.begin():results=finish_batch(session,bid)
        return {'account_id':aid,'batch_id':bid,'dispositions':results}
