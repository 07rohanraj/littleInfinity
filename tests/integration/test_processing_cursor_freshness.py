from sqlalchemy.orm import Session

from tests.integration.test_durable_documents import candidate, setup_batch, vault_engine
from littleinfinity.ingestion.pipeline.documents import commit_unit, finish_batch
from littleinfinity.intelligence.classification import process_changes
from littleinfinity.storage.processing import ProcessingCursor


def test_cached_consumer_cannot_rewind_another_committed_consumer(vault_engine):
    first = candidate()
    second = candidate(b"A second source", selector="second.md", key="second")
    aid, bid = setup_batch(vault_engine, [first, second])
    recipe = "document-classification-v1"
    with Session(vault_engine) as session, session.begin():
        commit_unit(session, bid, first.selector, first.raw_bytes, first)
        commit_unit(session, bid, second.selector, second.raw_bytes, second)
        finish_batch(session, bid)
        session.add(ProcessingCursor(account_id=aid, consumer=recipe, last_epoch=0))
    with Session(vault_engine) as stale_session:
        cached = stale_session.get(ProcessingCursor, (aid, recipe))
        assert cached.last_epoch == 0
        with Session(vault_engine) as other, other.begin():
            assert process_changes(other, aid)["last_epoch"] == 2
        result = process_changes(stale_session, aid, limit=1)
        stale_session.commit()
        assert result == {"events": 0, "new_units": 0, "last_epoch": 2}
        assert cached.last_epoch == 2
