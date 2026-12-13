"""Canonical entities are distinct from source actor/participant scaffolds.

Accepted same-entity links are reversible views. Source bindings and evidence
never move between entity IDs when a match is accepted or withdrawn.
"""
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from .models import Base
from .vault import now


class Entity(Base):
    __tablename__ = "entities"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    account_id: Mapped[str] = mapped_column(ForeignKey("source_accounts.id"), index=True)
    kind: Mapped[str] = mapped_column(String(32))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    __table_args__ = (CheckConstraint("kind IN ('person','organization','project','document','topic')", name="ck_entities_kind"),
                      Index('uq_entity_id_account','id','account_id',unique=True))


class SourceIdentity(Base):
    __tablename__ = "entity_source_identities"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    account_id: Mapped[str] = mapped_column(ForeignKey("source_accounts.id"))
    entity_id: Mapped[str] = mapped_column(ForeignKey("entities.id"))
    kind: Mapped[str] = mapped_column(String(32))
    key_scheme: Mapped[str] = mapped_column(String(64))
    source_key: Mapped[str] = mapped_column(Text)
    source_key_digest: Mapped[str] = mapped_column(String(64))
    __table_args__ = (UniqueConstraint("account_id", "kind", "key_scheme", "source_key_digest", name="uq_entity_source_identity"),)


class EntityAlias(Base):
    __tablename__ = "entity_aliases"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    entity_id: Mapped[str] = mapped_column(ForeignKey("entities.id"), index=True)
    evidence_id: Mapped[str] = mapped_column(ForeignKey("source_evidences.id"))
    alias_value: Mapped[str] = mapped_column(Text)
    normalized_value: Mapped[str] = mapped_column(String(512), index=True)
    __table_args__ = (UniqueConstraint("entity_id", "evidence_id", "normalized_value", name="uq_entity_alias_evidence"),)


class IdentityResolution(Base):
    __tablename__ = "identity_resolutions"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    left_id: Mapped[str] = mapped_column(ForeignKey("entities.id"))
    right_id: Mapped[str] = mapped_column(ForeignKey("entities.id"))
    state: Mapped[str] = mapped_column(String(32))
    revision: Mapped[int] = mapped_column(Integer)
    left_policy_epoch: Mapped[int] = mapped_column(Integer)
    right_policy_epoch: Mapped[int] = mapped_column(Integer)
    basis: Mapped[str] = mapped_column(String(32))
    __table_args__ = (
        UniqueConstraint("left_id", "right_id", name="uq_identity_resolution_pair"),
        CheckConstraint("left_id < right_id", name="ck_identity_resolution_order"),
        CheckConstraint("state IN ('proposed','accepted','rejected','retracted')", name="ck_identity_resolution_state"),
    )


class ResolutionEvidence(Base):
    __tablename__ = "identity_resolution_evidence"
    resolution_id: Mapped[str] = mapped_column(ForeignKey("identity_resolutions.id"), primary_key=True)
    evidence_id: Mapped[str] = mapped_column(ForeignKey("source_evidences.id"), primary_key=True)


class ResolutionRevision(Base):
    __tablename__ = "identity_resolution_revisions"
    resolution_id: Mapped[str] = mapped_column(ForeignKey("identity_resolutions.id"), primary_key=True)
    revision: Mapped[int] = mapped_column(Integer, primary_key=True)
    state: Mapped[str] = mapped_column(String(32))
    basis: Mapped[str] = mapped_column(String(32))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
