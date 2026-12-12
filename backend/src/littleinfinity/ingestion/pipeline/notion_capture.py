"""Explicit local preview/import orchestration over the common evidence pipeline."""
from pathlib import Path

from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from littleinfinity.ingestion.adapters.notion import ADAPTER_VERSION, inventory_outcomes
from littleinfinity.ingestion.readers.capture import CaptureLimits, CaptureReader
from .documents import InputUnit, ImportConflict, begin_batch, commit_unit, finish_batch, register_account


def process_capture(path: Path, *, engine: Engine | None = None, account_key: str = "",
                    policy_version: str = "", expected_snapshot: str | None = None) -> dict:
    with CaptureReader(path, CaptureLimits(max_file_bytes=8 * 1024 * 1024)) as reader:
        if reader.metadata.get("source") != "notion":
            raise ImportConflict("source_mismatch")
        counts: dict[str, int] = {}
        # Verify all selected bytes before any durable write, under one read snapshot.
        for outcome in inventory_outcomes(reader):
            counts[outcome.disposition] = counts.get(outcome.disposition, 0) + 1
        if engine is None:
            return {"snapshot": reader.manifest_digest, "units": len(reader.inventory()), "dispositions": counts}
        if expected_snapshot != reader.manifest_digest:
            raise ImportConflict("snapshot_changed")
        with Session(engine) as session, session.begin():
            aid = register_account(session, "notion", account_key)
            bid = begin_batch(session, aid, reader.manifest_digest,
                [InputUnit(e.selector, e.sha256, e.size) for e in reader.inventory()],
                parser_version=ADAPTER_VERSION, policy_version=policy_version)
        for outcome in inventory_outcomes(reader):
            raw = outcome.document.raw_bytes if outcome.document is not None else reader.read(outcome.entry)
            with Session(engine) as session, session.begin():
                commit_unit(session, bid, outcome.entry.selector, raw, outcome.document)
        with Session(engine) as session, session.begin():
            results = finish_batch(session, bid)
        return {"account_id": aid, "batch_id": bid, "dispositions": results}
