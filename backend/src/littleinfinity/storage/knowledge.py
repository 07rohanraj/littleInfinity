"""Rebuildable typed query projection of validated knowledge statements.

The immutable artifact envelope remains the portable interchange representation.
Composite references prevent a projection from linking another account's entity
or artifact, even if a writer bypasses the normal statement repository.
"""
from datetime import datetime
from sqlalchemy import CheckConstraint, DateTime, ForeignKeyConstraint, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from .models import Base
from .vault import now


class StatementIndex(Base):
    __tablename__='knowledge_statement_index'
    artifact_id: Mapped[str]=mapped_column(String(36),primary_key=True)
    account_id: Mapped[str]=mapped_column(String(36))
    kind: Mapped[str]=mapped_column(String(32))
    subject_id: Mapped[str]=mapped_column(String(36))
    predicate: Mapped[str]=mapped_column(String(128))
    value: Mapped[str]=mapped_column(Text)
    object_entity_id: Mapped[str | None]=mapped_column(String(36))
    certainty: Mapped[str]=mapped_column(String(32))
    valid_from: Mapped[datetime | None]=mapped_column(DateTime(timezone=True))
    valid_until: Mapped[datetime | None]=mapped_column(DateTime(timezone=True))
    payload_sha256: Mapped[str]=mapped_column(String(64))
    indexed_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)
    __table_args__=(
        ForeignKeyConstraint(['artifact_id','account_id'],['derived_artifacts.id','derived_artifacts.account_id']),
        ForeignKeyConstraint(['subject_id','account_id'],['entities.id','entities.account_id']),
        ForeignKeyConstraint(['object_entity_id','account_id'],['entities.id','entities.account_id']),
        CheckConstraint("kind IN ('preference','belief','goal','interest','decision','event','relationship')",name='ck_statement_index_kind'),
        CheckConstraint("certainty IN ('tentative','explicit','owner_confirmed')",name='ck_statement_index_certainty'),
        CheckConstraint('valid_from IS NULL OR valid_until IS NULL OR valid_until >= valid_from',name='ck_statement_index_time'),
        Index('ix_statement_account_kind_subject','account_id','kind','subject_id'),
        Index('ix_statement_account_object','account_id','object_entity_id'),
        Index('ix_statement_account_predicate_time','account_id','predicate','valid_from'),
    )
