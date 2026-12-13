"""Explicit batch observations and durable incremental processing positions."""
from sqlalchemy import ForeignKey,Integer,String,Text
from sqlalchemy.orm import Mapped,mapped_column
from .models import Base


class BatchObservation(Base):
    __tablename__="batch_evidence_observations"
    source_file_id: Mapped[str]=mapped_column(ForeignKey("source_files.id"),primary_key=True)
    evidence_id: Mapped[str]=mapped_column(ForeignKey("source_evidences.id"),primary_key=True)


class ProcessingCursor(Base):
    __tablename__="processing_cursors"
    account_id: Mapped[str]=mapped_column(ForeignKey("source_accounts.id"),primary_key=True)
    consumer: Mapped[str]=mapped_column(String(128),primary_key=True)
    last_epoch: Mapped[int]=mapped_column(Integer,default=0)


class ProcessingUnit(Base):
    __tablename__="processing_units"
    id: Mapped[str]=mapped_column(String(64),primary_key=True)
    account_id: Mapped[str]=mapped_column(ForeignKey("source_accounts.id"),index=True)
    evidence_id: Mapped[str]=mapped_column(ForeignKey("source_evidences.id"))
    recipe: Mapped[str]=mapped_column(String(128))
    context_digest: Mapped[str]=mapped_column(String(64))
    policy_epoch: Mapped[int]=mapped_column(Integer)
    state: Mapped[str]=mapped_column(String(32))
    result: Mapped[str]=mapped_column(Text)
