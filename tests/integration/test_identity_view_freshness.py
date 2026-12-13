from sqlalchemy.orm import Session

from tests.integration.test_durable_documents import candidate, setup_batch, vault_engine
from littleinfinity.ingestion.pipeline.documents import commit_unit, exclude_record, finish_batch
from littleinfinity.privacy.identity import propose_match, register_source_identity, resolved_component, review_match
from littleinfinity.retrieval.documents import search_documents
from littleinfinity.storage.identity import IdentityResolution
from littleinfinity.storage.vault import SourceAccount


def accepted(engine):
    doc = candidate()
    aid, bid = setup_batch(engine, [doc])
    with Session(engine) as session, session.begin():
        commit_unit(session, bid, doc.selector, doc.raw_bytes, doc)
        finish_batch(session, bid)
        record_id = search_documents(session, aid, "watercolor")[0]["id"]
        left = register_source_identity(session, aid, kind="person", key_scheme="fixture", source_key="a")
        right = register_source_identity(session, aid, kind="person", key_scheme="fixture", source_key="b")
        match = propose_match(session, left, right, allowed_account_ids=(aid,))
        review_match(session, match, expected_revision=1, state="accepted", allowed_account_ids=(aid,))
    return aid, left, right, match, record_id


def test_cached_account_cannot_keep_alias_only_link_eligible_after_policy_change(vault_engine):
    aid, left, right, match, record_id = accepted(vault_engine)
    with Session(vault_engine) as reader:
        cached_account = reader.get(SourceAccount, aid)
        assert cached_account.policy_epoch == 0
        with Session(vault_engine) as writer, writer.begin():
            exclude_record(writer, record_id)
        assert resolved_component(reader, left, allowed_account_ids=(aid,)) == (left,)


def test_cached_link_cannot_hide_a_fresh_owner_reacceptance(vault_engine):
    aid, left, right, match, record_id = accepted(vault_engine)
    with Session(vault_engine) as reader:
        cached_link = reader.get(IdentityResolution, match)
        assert cached_link.revision == 2 and cached_link.left_policy_epoch == 0
        with Session(vault_engine) as writer, writer.begin():
            exclude_record(writer, record_id)
            review_match(writer, match, expected_revision=2, state="accepted", allowed_account_ids=(aid,))
        assert set(resolved_component(reader, left, allowed_account_ids=(aid,))) == {left, right}
