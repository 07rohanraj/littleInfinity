"""Committed effects cannot be reused for a different canonical request."""
from dataclasses import replace

import pytest
from sqlalchemy.orm import Session

from tests.integration.test_durable_documents import candidate, setup_batch, vault_engine
from littleinfinity.ingestion.pipeline.documents import InputUnit, begin_batch, commit_unit, finish_batch, ImportConflict
from littleinfinity.storage.vault import DeletionMarker, SourceAccount, SourceFile, SourceRecord
from littleinfinity.storage.processing import BatchObservation
from littleinfinity.privacy.erasure import source_key_digest
from sqlalchemy import delete, select


@pytest.mark.parametrize("change", [{"title": "Changed title"}, {"source_key": "another-record"},
    {"source_family": "different-provider"}, {"adapter_version": "different-version"}])
def test_terminal_unit_refuses_different_canonical_request(vault_engine, change):
    doc = candidate()
    _, bid = setup_batch(vault_engine, [doc])
    with Session(vault_engine) as session, session.begin():
        commit_unit(session, bid, doc.selector, doc.raw_bytes, doc)
        finish_batch(session, bid)
    with Session(vault_engine) as session, session.begin():
        with pytest.raises(ImportConflict):
            commit_unit(session, bid, doc.selector, doc.raw_bytes, replace(doc, **change))


def test_retry_cannot_change_between_preservation_and_document_mapping(vault_engine):
    doc = candidate()
    _, bid = setup_batch(vault_engine, [doc])
    with Session(vault_engine) as session, session.begin():
        commit_unit(session, bid, doc.selector, doc.raw_bytes, doc)
        finish_batch(session, bid)
    with Session(vault_engine) as session, session.begin():
        with pytest.raises(ImportConflict):
            commit_unit(session, bid, doc.selector, doc.raw_bytes, None)
    _, unsupported = setup_batch(vault_engine, [doc])
    with Session(vault_engine) as session, session.begin():
        assert commit_unit(session, unsupported, doc.selector, doc.raw_bytes, None) == "unsupported_preserved"
        finish_batch(session, unsupported)
    with Session(vault_engine) as session, session.begin():
        with pytest.raises(ImportConflict):
            commit_unit(session, unsupported, doc.selector, doc.raw_bytes, doc)
        assert commit_unit(session, unsupported, doc.selector, doc.raw_bytes, None) == "unsupported_preserved"


def test_old_effect_replay_compares_observed_revision_not_later_active_revision(vault_engine):
    doc = candidate()
    aid, bid = setup_batch(vault_engine, [doc])
    with Session(vault_engine) as session, session.begin():
        commit_unit(session, bid, doc.selector, doc.raw_bytes, doc)
        finish_batch(session, bid)
        observed = begin_batch(session, aid, "b" * 64, [InputUnit(doc.selector, doc.sha256, len(doc.raw_bytes))],
            parser_version=doc.adapter_version, policy_version="local-test-v1")
        assert commit_unit(session, observed, doc.selector, doc.raw_bytes, doc) == "observed_unchanged"
        finish_batch(session, observed)
        newer = replace(doc, title="A later imported title")
        new_batch = begin_batch(session, aid, "c" * 64, [InputUnit(doc.selector, doc.sha256, len(doc.raw_bytes))],
            parser_version=doc.adapter_version, policy_version="local-test-v1")
        commit_unit(session, new_batch, newer.selector, newer.raw_bytes, newer)
        finish_batch(session, new_batch)
    with Session(vault_engine) as session, session.begin():
        assert commit_unit(session, bid, doc.selector, doc.raw_bytes, doc) == "imported_new"
        assert commit_unit(session, observed, doc.selector, doc.raw_bytes, doc) == "observed_unchanged"
        with pytest.raises(ImportConflict):
            commit_unit(session, observed, newer.selector, newer.raw_bytes, newer)


def test_stale_cached_unit_cannot_reclassify_a_committed_effect(vault_engine):
    doc = candidate()
    _, bid = setup_batch(vault_engine, [doc])
    with Session(vault_engine) as stale_session:
        cached = stale_session.scalar(select(SourceFile).where(SourceFile.import_batch_id == bid))
        assert cached.disposition == "pending"
        with Session(vault_engine) as writer, writer.begin():
            commit_unit(writer, bid, doc.selector, doc.raw_bytes, doc)
            finish_batch(writer, bid)
        assert commit_unit(stale_session, bid, doc.selector, doc.raw_bytes, doc) == "imported_new"
        assert cached.disposition == "imported_new"


def test_stale_cached_record_does_not_create_a_duplicate_latest_revision(vault_engine):
    doc = candidate()
    aid, bid = setup_batch(vault_engine, [doc])
    with Session(vault_engine) as session, session.begin():
        commit_unit(session, bid, doc.selector, doc.raw_bytes, doc)
        finish_batch(session, bid)
    changed = replace(doc, title="Updated title")
    with Session(vault_engine) as stale_session:
        cached = stale_session.scalar(select(SourceRecord).where(SourceRecord.source_account_id == aid))
        assert cached.active_revision == 1
        with Session(vault_engine) as writer, writer.begin():
            second = begin_batch(writer, aid, "b" * 64, [InputUnit(doc.selector, doc.sha256, len(doc.raw_bytes))],
                parser_version=doc.adapter_version, policy_version="local-test-v1")
            commit_unit(writer, second, changed.selector, changed.raw_bytes, changed)
            finish_batch(writer, second)
        third = begin_batch(stale_session, aid, "c" * 64, [InputUnit(doc.selector, doc.sha256, len(doc.raw_bytes))],
            parser_version=doc.adapter_version, policy_version="local-test-v1")
        assert commit_unit(stale_session, third, changed.selector, changed.raw_bytes, changed) == "observed_unchanged"
        assert cached.active_revision == 2


def test_multiple_units_preserve_corpus_epochs_with_application_autoflush_disabled(vault_engine):
    first = candidate()
    second = candidate(b"A second retained note", selector="second.md", key="second")
    aid, bid = setup_batch(vault_engine, [first, second])
    with Session(vault_engine, autoflush=False) as session, session.begin():
        assert commit_unit(session, bid, first.selector, first.raw_bytes, first) == "imported_new"
        assert commit_unit(session, bid, second.selector, second.raw_bytes, second) == "imported_new"
        assert finish_batch(session, bid) == {"imported_new": 2}
    with Session(vault_engine) as session:
        assert session.get(SourceAccount, aid).corpus_epoch == 2


def test_suppressed_retry_cannot_change_to_an_unrelated_source_key(vault_engine):
    doc = candidate()
    aid, bid = setup_batch(vault_engine, [doc])
    with Session(vault_engine) as session, session.begin():
        session.add(DeletionMarker(account_id=aid,
            source_key_digest=source_key_digest(aid, doc.source_family, doc.source_key)))
        assert commit_unit(session, bid, doc.selector, doc.raw_bytes, doc) == "excluded_by_policy"
        finish_batch(session, bid)
    with Session(vault_engine) as session, session.begin():
        assert commit_unit(session, bid, doc.selector, doc.raw_bytes, doc) == "excluded_by_policy"
        with pytest.raises(ImportConflict, match="unit_outcome_conflict"):
            commit_unit(session, bid, doc.selector, doc.raw_bytes, replace(doc, source_key="different"))
        unit = session.scalar(select(SourceFile).where(SourceFile.import_batch_id == bid))
        assert unit.raw_bytes is None and unit.relative_path.startswith("suppressed:")


def test_missing_historical_observation_is_explicitly_unverifiable(vault_engine):
    doc = candidate()
    _, bid = setup_batch(vault_engine, [doc])
    with Session(vault_engine) as session, session.begin():
        commit_unit(session, bid, doc.selector, doc.raw_bytes, doc)
        finish_batch(session, bid)
        unit = session.scalar(select(SourceFile).where(SourceFile.import_batch_id == bid))
        session.execute(delete(BatchObservation).where(BatchObservation.source_file_id == unit.id))
    with Session(vault_engine) as session, session.begin():
        with pytest.raises(ImportConflict, match="unit_outcome_unverifiable"):
            commit_unit(session, bid, doc.selector, doc.raw_bytes, doc)
