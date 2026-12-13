"""Evidence-scoped identity matching; acceptance changes views, not source rows.

Caller owns transactions and owner authentication. All mutations serialize on
affected account guards in sorted order. Read callers supply permitted accounts.
"""
from __future__ import annotations

from hashlib import sha256
from uuid import NAMESPACE_URL, uuid5

from sqlalchemy import select
from sqlalchemy.orm import Session

from littleinfinity.domain.identity import normalize_alias, resolution_id, source_entity_id
from littleinfinity.storage.database import assert_database_ready
from littleinfinity.storage.identity import (
    Entity, EntityAlias, IdentityResolution, ResolutionEvidence, ResolutionRevision, SourceIdentity,
)
from littleinfinity.storage.vault import SourceAccount, SourceEvidence, SourceRecord, VaultConflict, lock_account


def _evidence(session: Session, eid: str, account_ids: set[str]) -> SourceEvidence:
    row = session.scalar(select(SourceEvidence).join(SourceRecord, SourceRecord.id == SourceEvidence.source_record_id)
        .where(SourceEvidence.id == eid, SourceRecord.source_account_id.in_(account_ids), SourceRecord.excluded.is_(False),
               SourceEvidence.revision > 0, SourceEvidence.revision == SourceRecord.active_revision))
    if row is None:
        raise VaultConflict("identity_evidence_not_eligible")
    return row


def _scope(values: tuple[str, ...]) -> set[str]:
    if not values or len(values) > 100 or any(not isinstance(v, str) or not v or len(v)>36 for v in values):
        raise VaultConflict("identity_invalid_scope")
    return set(values)


def register_source_identity(session: Session, account_id: str, *, kind: str, key_scheme: str, source_key: str) -> str:
    entity_id = source_entity_id(account_id, kind, key_scheme, source_key)
    lock_account(session, account_id)
    existing = session.get(SourceIdentity, entity_id)
    if existing:
        if (existing.account_id, existing.kind, existing.key_scheme, existing.source_key) != (account_id,kind,key_scheme,source_key):
            raise VaultConflict("identity_source_key_conflict")
        return existing.entity_id
    session.add(Entity(id=entity_id, account_id=account_id, kind=kind))
    session.flush()
    session.add(SourceIdentity(id=entity_id, account_id=account_id, entity_id=entity_id, kind=kind,
        key_scheme=key_scheme, source_key=source_key, source_key_digest=sha256(source_key.encode()).hexdigest()))
    session.flush()
    return entity_id


def add_alias(session: Session, entity_id: str, *, evidence_id: str, value: str) -> str:
    normalized = normalize_alias(value)
    entity = session.get(Entity, entity_id)
    if entity is None:
        raise VaultConflict("identity_entity_missing")
    lock_account(session, entity.account_id)
    evidence = _evidence(session, evidence_id, {entity.account_id})
    if not evidence.text or value not in evidence.text:
        raise VaultConflict("identity_alias_not_in_evidence")
    aid = str(uuid5(NAMESPACE_URL, "littleinfinity-alias:" + entity_id + evidence_id + normalized))
    if session.get(EntityAlias, aid) is None:
        session.add(EntityAlias(id=aid, entity_id=entity_id, evidence_id=evidence_id, alias_value=value, normalized_value=normalized))
        session.flush()
    return aid


def find_alias_candidates(session: Session, value: str, *, kind: str, allowed_account_ids: tuple[str, ...], limit: int = 20) -> tuple[str, ...]:
    assert_database_ready(session.connection())
    scopes = _scope(allowed_account_ids)
    normalized = normalize_alias(value)
    if type(limit) is not int or not 1 <= limit <= 100:
        raise VaultConflict("identity_invalid_limit")
    session.flush()
    rows = session.scalars(select(Entity.id).join(EntityAlias, EntityAlias.entity_id == Entity.id)
        .join(SourceEvidence, SourceEvidence.id == EntityAlias.evidence_id)
        .join(SourceRecord, SourceRecord.id == SourceEvidence.source_record_id)
        .where(Entity.account_id.in_(scopes), Entity.kind == kind,
            SourceRecord.source_account_id == Entity.account_id, SourceRecord.excluded.is_(False),
            SourceRecord.active_revision == SourceEvidence.revision, SourceEvidence.revision > 0,
            EntityAlias.normalized_value == normalized).distinct().order_by(Entity.id).limit(limit)).all()
    return tuple(rows)


def propose_match(session: Session, left_id: str, right_id: str, *, allowed_account_ids: tuple[str, ...],
                  evidence_ids: tuple[str, ...] = ()) -> str:
    scopes = _scope(allowed_account_ids)
    pair = sorted([left_id,right_id])
    rid = resolution_id(*pair)
    entities = [session.get(Entity,eid) for eid in pair]
    if any(e is None or e.account_id not in scopes for e in entities):
        raise VaultConflict("identity_entity_not_eligible")
    left,right = entities
    if left.kind != right.kind:
        raise VaultConflict("identity_kind_conflict")
    accounts = {aid:lock_account(session,aid) for aid in sorted({left.account_id,right.account_id})}
    existing = session.get(IdentityResolution,rid)
    if existing is not None:
        # Repeated matching must never reopen a rejected/accepted owner decision.
        return rid
    if len(evidence_ids)>100:
        raise VaultConflict("identity_evidence_limit")
    for eid in set(evidence_ids):
        _evidence(session,eid,set(accounts))
    session.add(IdentityResolution(id=rid,left_id=left.id,right_id=right.id,state="proposed",revision=1,
        left_policy_epoch=accounts[left.account_id].policy_epoch,right_policy_epoch=accounts[right.account_id].policy_epoch,
        basis="evidence_candidate" if evidence_ids else "alias_candidate"))
    session.flush()
    session.add_all(ResolutionEvidence(resolution_id=rid,evidence_id=eid) for eid in set(evidence_ids))
    session.add(ResolutionRevision(resolution_id=rid,revision=1,state="proposed",basis="candidate"))
    session.flush()
    return rid


def review_match(session: Session, match_id: str, *, expected_revision: int, state: str,
                 allowed_account_ids: tuple[str, ...]) -> int:
    """Owner-authorized acceptance/rejection/retraction, with optimistic revision."""
    scopes = _scope(allowed_account_ids)
    if state not in {"accepted","rejected","retracted"}:
        raise VaultConflict("identity_invalid_review")
    initial = session.get(IdentityResolution,match_id)
    if initial is None:
        raise VaultConflict("identity_resolution_missing")
    left,right = [session.get(Entity,eid) for eid in (initial.left_id,initial.right_id)]
    if any(e is None or e.account_id not in scopes for e in (left,right)):
        raise VaultConflict("identity_entity_not_eligible")
    accounts = {aid:lock_account(session,aid) for aid in sorted({left.account_id,right.account_id})}
    match = session.scalar(select(IdentityResolution).where(IdentityResolution.id==match_id)
        .with_for_update().execution_options(populate_existing=True))
    if match.revision != expected_revision:
        raise VaultConflict("identity_review_changed")
    if state == "accepted":
        for eid in session.scalars(select(ResolutionEvidence.evidence_id).where(ResolutionEvidence.resolution_id==match_id)):
            _evidence(session,eid,set(accounts))
    same_epochs = (match.left_policy_epoch,match.right_policy_epoch)==(
        accounts[left.account_id].policy_epoch,accounts[right.account_id].policy_epoch)
    if match.state == state and same_epochs:
        return match.revision
    match.state = state
    match.revision += 1
    match.basis = "owner_review"
    match.left_policy_epoch = accounts[left.account_id].policy_epoch
    match.right_policy_epoch = accounts[right.account_id].policy_epoch
    for account in accounts.values():
        account.corpus_epoch += 1
    session.add(ResolutionRevision(resolution_id=match_id,revision=match.revision,state=state,basis="owner_review"))
    session.flush()
    return match.revision


def resolved_component(session: Session, entity_id: str, *, allowed_account_ids: tuple[str, ...], limit: int = 100) -> tuple[str, ...]:
    """Bounded read view over currently permitted, owner-accepted links."""
    assert_database_ready(session.connection())
    scopes = _scope(allowed_account_ids)
    if type(limit) is not int or not 1 <= limit <= 1000:
        raise VaultConflict("identity_invalid_limit")
    session.flush()
    start = session.scalar(select(Entity).where(Entity.id==entity_id,Entity.account_id.in_(scopes)))
    if start is None:
        return ()
    entities = {start.id:start}
    epochs = {a.id:a.policy_epoch for a in session.scalars(select(SourceAccount).where(SourceAccount.id.in_(scopes))
        .order_by(SourceAccount.id).with_for_update(read=True).execution_options(populate_existing=True))}
    visited={entity_id};frontier={entity_id}
    while frontier:
        edges = session.scalars(select(IdentityResolution).where(IdentityResolution.state=="accepted",
            (IdentityResolution.left_id.in_(frontier)) | (IdentityResolution.right_id.in_(frontier)))
            .limit(limit*2+1).execution_options(populate_existing=True)).all()
        if len(edges)>limit*2:
            raise VaultConflict("identity_component_limit")
        next_frontier=set()
        for edge in edges:
            for eid in (edge.left_id,edge.right_id):
                if eid not in entities:
                    entity=session.scalar(select(Entity).where(Entity.id==eid,Entity.account_id.in_(scopes)))
                    if entity is not None:
                        entities[eid]=entity
            left,right=entities.get(edge.left_id),entities.get(edge.right_id)
            if left is None or right is None:
                continue
            if (edge.left_policy_epoch,edge.right_policy_epoch)!=(epochs[left.account_id],epochs[right.account_id]):
                continue
            try:
                for eid in session.scalars(select(ResolutionEvidence.evidence_id).where(ResolutionEvidence.resolution_id==edge.id)):
                    _evidence(session,eid,scopes)
            except VaultConflict:
                continue
            next_frontier.update({left.id,right.id}-visited)
        if len(visited|next_frontier)>limit:
            raise VaultConflict("identity_component_limit")
        visited.update(next_frontier);frontier=next_frontier
    return tuple(sorted(visited))
