"""Owner-authenticated retained document browsing."""
from fastapi import APIRouter, HTTPException, Query, Request, Response
from pydantic import BaseModel
from typing import Literal
from sqlalchemy import select

from littleinfinity.api.security import SESSION_COOKIE_NAME
from littleinfinity.retrieval.documents import open_document, search_documents
from littleinfinity.retrieval.document_lexical import search_lexical
from littleinfinity.storage.database import db_session
from littleinfinity.storage.vault import SourceAccount


class DocumentHit(BaseModel):
    id: str
    evidence_id: str
    title: str | None
    excerpt: str | None
    corpus_epoch: int


class DocumentSearchResponse(BaseModel):
    items: list[DocumentHit]
    mode: str


class DocumentEvidence(BaseModel):
    id: str
    evidence_id: str
    title: str | None
    text: str | None
    selector: str
    checksum: str | None
    revision: int
    author_role: str
    historical: bool = False


class AccountSummary(BaseModel):
    id: str
    provider: str
    display_name: str | None


class AccountListResponse(BaseModel):
    items: list[AccountSummary]

router = APIRouter(prefix="/api/v1", tags=["documents"])


def _owner(req: Request, resp: Response) -> None:
    resp.headers["Cache-Control"] = "no-store"
    auth = req.app.state.auth
    if auth.validate_session(req.cookies.get(SESSION_COOKIE_NAME)) is None:
        raise HTTPException(401, detail="Not authenticated", headers={"Cache-Control": "no-store"})


@router.get("/accounts", response_model=AccountListResponse)
def accounts(req: Request, resp: Response, limit: int = Query(default=50, ge=1, le=100)):
    _owner(req, resp)
    with db_session() as session:
        rows = session.execute(select(SourceAccount.id, SourceAccount.provider, SourceAccount.display_name)
            .order_by(SourceAccount.id).limit(limit))
        return {"items": [dict(row._mapping) for row in rows]}


@router.get("/documents/search", response_model=DocumentSearchResponse)
def search(req: Request, resp: Response, account_id: str = Query(max_length=36),
           q: str = Query(min_length=1, max_length=200), limit: int = Query(default=20, ge=1, le=50),
           mode: Literal["literal", "lexical"] = "literal"):
    _owner(req, resp)
    if not q.strip():
        raise HTTPException(422, detail="invalid_search_bounds", headers={"Cache-Control": "no-store"})
    with db_session() as session:
        if mode == "lexical" and session.get_bind().dialect.name != "postgresql":
            raise HTTPException(503, detail="lexical_requires_postgresql")
        retrieve = search_lexical if mode == "lexical" else search_documents
        return {"items": retrieve(session, account_id, q, limit), "mode": mode}


@router.get("/documents/{evidence_id}", response_model=DocumentEvidence)
def document(evidence_id: str, req: Request, resp: Response, account_id: str = Query(max_length=36),history: bool=False):
    _owner(req, resp)
    with db_session() as session:
        found = open_document(session, account_id, evidence_id,include_history=history)
    if found is None:
        raise HTTPException(404, detail="Document unavailable", headers={"Cache-Control": "no-store"})
    return found
