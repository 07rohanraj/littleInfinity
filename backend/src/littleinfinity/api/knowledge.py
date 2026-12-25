"""Owner-only interpretation inspection and correction, without AI extraction."""
from typing import Literal

from fastapi import APIRouter, HTTPException, Query, Request, Response
from pydantic import BaseModel
from sqlalchemy import select

from littleinfinity.api.security import CSRF_HEADER_NAME, SESSION_COOKIE_NAME
from littleinfinity.intelligence.statements import read_statement
from littleinfinity.privacy.derivatives import reject_artifact
from littleinfinity.retrieval.knowledge import find_statements
from littleinfinity.storage.database import db_session
from littleinfinity.storage.vault import DerivedArtifact, VaultConflict

KnowledgeKind = Literal['preference','belief','goal','interest','decision','event','relationship']


class StatementData(BaseModel):
    kind: KnowledgeKind
    subject_id: str
    predicate: str
    value: str
    object_entity_id: str | None
    certainty: Literal['tentative','explicit','owner_confirmed']
    valid_from: str | None
    valid_until: str | None


class SpanData(BaseModel):
    evidence_id: str
    start: int
    end: int
    quote: str


class KnowledgeItem(BaseModel):
    id: str
    format: Literal['knowledge-statement-v1']
    interpretation: Literal[True]
    statement: StatementData
    spans: list[SpanData]
    predecessor_id: str | None
    analysis_state: Literal['current','historical'] = 'current'


class KnowledgeList(BaseModel):
    items: list[KnowledgeItem]


class RejectedKnowledge(BaseModel):
    status: Literal['rejected']


router = APIRouter(prefix='/api/v1/knowledge', tags=['knowledge'])


def _owner(request: Request, response: Response, *, write: bool = False):
    response.headers['Cache-Control'] = 'no-store'
    sid = request.cookies.get(SESSION_COOKIE_NAME)
    auth = request.app.state.auth
    if auth.validate_session(sid) is None:
        raise HTTPException(401, detail='Not authenticated')
    if write and not auth.validate_csrf(sid, request.headers.get(CSRF_HEADER_NAME)):
        raise HTTPException(403, detail='CSRF validation failed')


@router.get('', response_model=KnowledgeList)
def browse(request: Request, response: Response, account_id: str = Query(max_length=36),
           kind: KnowledgeKind | None = None, entity_id: str | None = Query(default=None, min_length=1,max_length=36),
           limit: int = Query(default=20,ge=1,le=50), history: bool=False):
    _owner(request,response)
    with db_session() as session:
        try:return {'items': find_statements(session,account_id,kind=kind,entity_id=entity_id,limit=limit,include_history=history)}
        except VaultConflict as error:
            if str(error) in {'knowledge_index_backfill_required','history_lineage_limit_exceeded'}:
                raise HTTPException(503,detail=str(error)) from None
            raise


@router.get('/{artifact_id}', response_model=KnowledgeItem)
def inspect(artifact_id: str,request: Request,response: Response,account_id: str = Query(max_length=36),history: bool=False):
    _owner(request,response)
    with db_session() as session:
        try:found=read_statement(session,account_id,artifact_id,include_history=history)
        except VaultConflict as error:
            if str(error)=='history_lineage_limit_exceeded':raise HTTPException(503,detail=str(error)) from None
            raise
        if found is None:raise HTTPException(404,detail='Knowledge unavailable')
        return found


@router.post('/{artifact_id}/reject', response_model=RejectedKnowledge)
def reject(artifact_id: str,request: Request,response: Response,account_id: str = Query(max_length=36)):
    _owner(request,response,write=True)
    with db_session() as session:
        found=session.scalar(select(DerivedArtifact.id).where(DerivedArtifact.id==artifact_id,
            DerivedArtifact.account_id==account_id,DerivedArtifact.kind=='knowledge_statement'))
        if found is None:raise HTTPException(404,detail='Knowledge unavailable')
        reject_artifact(session,account_id,artifact_id)
        session.commit()
        return {'status':'rejected'}
