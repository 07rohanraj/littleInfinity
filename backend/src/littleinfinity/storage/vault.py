"""Mappings for the existing vault scaffold and retained document evidence."""
from datetime import datetime, timezone

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Integer, LargeBinary, String, Text, UniqueConstraint, Index, text as sql_text
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import Base


def now() -> datetime:
    return datetime.now(timezone.utc)


class VaultConflict(ValueError):
    """Safe conflict code without personal source values."""


def lock_account(session: Session, aid: str) -> "SourceAccount":
    from .database import assert_database_ready
    assert_database_ready(session.connection())
    # A reentrant guard must not overwrite this transaction's earlier effects
    # when populate_existing refreshes an account with autoflush disabled.
    session.flush()
    account = session.scalar(select(SourceAccount).where(SourceAccount.id == aid).with_for_update().execution_options(populate_existing=True))
    if account is None:
        raise VaultConflict("account_missing")
    return account


class SourceAccount(Base):
    __tablename__ = "source_accounts"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    provider: Mapped[str] = mapped_column(String(64))
    external_account_key: Mapped[str] = mapped_column(String(255))
    display_name: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    policy_epoch: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    corpus_epoch: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    __table_args__ = (UniqueConstraint("provider", "external_account_key", name="uq_source_accounts_provider_key"),)


class ImportBatch(Base):
    __tablename__ = "import_batches"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    source_account_id: Mapped[str | None] = mapped_column(ForeignKey("source_accounts.id"))
    parser_version: Mapped[str] = mapped_column(String(128))
    policy_version: Mapped[str | None] = mapped_column(String(128))
    status: Mapped[str] = mapped_column(String(32))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    manifest_digest: Mapped[str | None] = mapped_column(String(64))
    policy_epoch: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    expected_units: Mapped[int] = mapped_column(Integer, default=0, server_default="0")


class DeletionMarker(Base):
    __tablename__ = 'deletion_markers'
    account_id: Mapped[str] = mapped_column(ForeignKey('source_accounts.id'), primary_key=True)
    source_key_digest: Mapped[str] = mapped_column(String(64), primary_key=True)


class SourceFile(Base):
    __tablename__ = "source_files"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    import_batch_id: Mapped[str] = mapped_column(ForeignKey("import_batches.id"))
    relative_path: Mapped[str] = mapped_column(Text)
    sha256: Mapped[str | None] = mapped_column(String(64))
    file_kind: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    disposition: Mapped[str | None] = mapped_column(String(32))
    # Unsupported input is retained here until a canonical mapping exists.
    raw_bytes: Mapped[bytes | None] = mapped_column(LargeBinary)


class SourceRecord(Base):
    __tablename__ = "source_records"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    import_batch_id: Mapped[str] = mapped_column(ForeignKey("import_batches.id"))
    source_account_id: Mapped[str | None] = mapped_column(ForeignKey("source_accounts.id"))
    source_record_key: Mapped[str] = mapped_column(Text)
    source_kind: Mapped[str] = mapped_column(String(64))
    occurred_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    time_precision: Mapped[str | None] = mapped_column(String(32))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    active_revision: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    excluded: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    __table_args__ = (UniqueConstraint("source_account_id", "source_record_key", name="uq_source_records_account_key"),)


class SourceEvidence(Base):
    __tablename__ = "source_evidences"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    source_record_id: Mapped[str] = mapped_column(ForeignKey("source_records.id"))
    selector: Mapped[str] = mapped_column(Text)
    checksum: Mapped[str | None] = mapped_column(String(128))
    transform_version: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    revision: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    raw_bytes: Mapped[bytes | None] = mapped_column(LargeBinary)
    text: Mapped[str | None] = mapped_column(Text)
    title: Mapped[str | None] = mapped_column(Text)
    author_role: Mapped[str] = mapped_column(String(32), default="unknown", server_default="unknown")
    __table_args__ = (Index("uq_document_evidence_revision", "source_record_id", "revision", unique=True,
        postgresql_where=sql_text("revision > 0"),sqlite_where=sql_text("revision > 0")),)


class EvidenceChunk(Base):
    __tablename__ = "evidence_chunks"
    evidence_id: Mapped[str] = mapped_column(ForeignKey("source_evidences.id"), primary_key=True)
    ordinal: Mapped[int] = mapped_column(Integer, primary_key=True)
    start_char: Mapped[int] = mapped_column(Integer)
    end_char: Mapped[int] = mapped_column(Integer)
    text: Mapped[str] = mapped_column(Text)
    __table_args__ = (CheckConstraint("ordinal >= 0 AND start_char >= 0 AND end_char > start_char AND end_char-start_char <= 4000",
                                    name="ck_evidence_chunk_bounds"),)


class VaultChange(Base):
    __tablename__ = "vault_changes"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    account_id: Mapped[str] = mapped_column(ForeignKey("source_accounts.id"), index=True)
    record_id: Mapped[str] = mapped_column(ForeignKey("source_records.id"))
    corpus_epoch: Mapped[int] = mapped_column(Integer)
    kind: Mapped[str] = mapped_column(String(32))
    evidence_id: Mapped[str | None] = mapped_column(ForeignKey("source_evidences.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class DerivedArtifact(Base):
    __tablename__ = "derived_artifacts"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    account_id: Mapped[str] = mapped_column(ForeignKey("source_accounts.id"), index=True)
    kind: Mapped[str] = mapped_column(String(64))
    payload: Mapped[str] = mapped_column(Text)
    recipe: Mapped[str] = mapped_column(String(128))
    work_key: Mapped[str] = mapped_column(String(255),default="primary",server_default="primary")
    policy_epoch: Mapped[int] = mapped_column(Integer)
    corpus_epoch: Mapped[int] = mapped_column(Integer)
    rejected: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    __table_args__=(Index('uq_artifact_id_account','id','account_id',unique=True),)


class ArtifactEvidence(Base):
    __tablename__ = "artifact_evidence"
    artifact_id: Mapped[str] = mapped_column(ForeignKey("derived_artifacts.id"), primary_key=True)
    evidence_id: Mapped[str] = mapped_column(ForeignKey("source_evidences.id"), primary_key=True)


class ArtifactDependency(Base):
    __tablename__ = "artifact_dependencies"
    parent_id: Mapped[str] = mapped_column(ForeignKey("derived_artifacts.id"), primary_key=True)
    child_id: Mapped[str] = mapped_column(ForeignKey("derived_artifacts.id"), primary_key=True, index=True)
