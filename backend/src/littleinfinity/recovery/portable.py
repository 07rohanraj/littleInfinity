"""Owner-directed, streaming portable projection, independent of source archives.

Not a complete database backup or a restore format: it exports retained document
history, scoped entity identifiers and currently eligible derived knowledge.
Unmapped files, excluded records, jobs, credentials and stale/rejected knowledge
are deliberately outside this projection. PostgreSQL backup preserves full state.
The caller owns authentication, the output location and transaction rollback.
"""
import base64
from hashlib import sha256
import json
from typing import TextIO

from sqlalchemy import select
from sqlalchemy.orm import Session

from littleinfinity.storage.identity import Entity
from littleinfinity.storage.vault import ArtifactDependency, ArtifactEvidence, DerivedArtifact, SourceEvidence, SourceRecord, lock_account


def export_account(session: Session, account_id: str, output: TextIO) -> dict:
    """Write JSON lines under the common account lock; never writes a repo file.

    Only a final complete record makes a valid export. A failed/partial stream
    must be discarded. Digest covers UTF-8 bytes of all preceding lines, including
    line feeds; callers should use a UTF-8 stream with newline='\n'.
    """
    account = lock_account(session, account_id)
    digest = sha256()
    counts = {"records": 0, "evidence": 0, "entities": 0, "knowledge": 0}

    def write(row):
        line = json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"
        output.write(line)
        digest.update(line.encode("utf-8"))

    write({"type": "header", "format": "li-portable-projection-v1", "account_id": account_id,
           "provider": account.provider, "policy_epoch": account.policy_epoch,
           "corpus_epoch": account.corpus_epoch, "contains_private_content": True,
           "scope": "retained_documents_and_current_knowledge", "full_database_backup": False})
    records = session.scalars(select(SourceRecord).where(SourceRecord.source_account_id == account_id,
        SourceRecord.source_kind == "document", SourceRecord.excluded.is_(False)).order_by(SourceRecord.id)
        .execution_options(yield_per=100))
    for record in records:
        write({"type": "record", "id": record.id, "source_key": record.source_record_key,
               "active_revision": record.active_revision, "source_kind": record.source_kind})
        counts["records"] += 1
        evidence_rows = session.scalars(select(SourceEvidence).where(SourceEvidence.source_record_id == record.id,
            SourceEvidence.revision > 0).order_by(SourceEvidence.revision).execution_options(yield_per=1))
        for evidence in evidence_rows:
            write({"type": "evidence", "id": evidence.id, "record_id": record.id,
                "revision": evidence.revision, "selector": evidence.selector,
                "checksum": evidence.checksum, "transform_version": evidence.transform_version,
                "created_at": evidence.created_at.isoformat(), "text": evidence.text,
                "title": evidence.title, "author_role": evidence.author_role,
                "raw_base64": base64.b64encode(evidence.raw_bytes).decode("ascii")
                    if evidence.raw_bytes is not None else None})
            counts["evidence"] += 1
    for entity in session.scalars(select(Entity).where(Entity.account_id == account_id).order_by(Entity.id)
                                  .execution_options(yield_per=100)):
        write({"type": "entity", "id": entity.id, "kind": entity.kind})
        counts["entities"] += 1
    artifacts = session.scalars(select(DerivedArtifact).where(DerivedArtifact.account_id == account_id,
        DerivedArtifact.policy_epoch == account.policy_epoch, DerivedArtifact.corpus_epoch == account.corpus_epoch,
        DerivedArtifact.rejected.is_(False)).order_by(DerivedArtifact.id).execution_options(yield_per=100))
    for artifact in artifacts:
        evidence_ids = session.scalars(select(ArtifactEvidence.evidence_id).where(
            ArtifactEvidence.artifact_id == artifact.id).order_by(ArtifactEvidence.evidence_id)).all()
        parent_ids = session.scalars(select(ArtifactDependency.parent_id).where(
            ArtifactDependency.child_id == artifact.id).order_by(ArtifactDependency.parent_id)).all()
        write({"type": "knowledge", "id": artifact.id, "kind": artifact.kind,
               "recipe": artifact.recipe, "work_key": artifact.work_key, "payload": artifact.payload,
               "evidence_ids": evidence_ids, "parent_ids": parent_ids,
               "interpretation": True})
        counts["knowledge"] += 1
    manifest = {"type": "complete", "counts": counts, "content_sha256": digest.hexdigest()}
    output.write(json.dumps(manifest, sort_keys=True) + "\n")
    output.flush()
    return manifest
