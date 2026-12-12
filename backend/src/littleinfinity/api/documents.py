"""Owner-authenticated retained document browsing."""
from fastapi import APIRouter, HTTPException, Query, Request, Response

from littleinfinity.api.security import SESSION_COOKIE_NAME, validate_session
from littleinfinity.retrieval.documents import open_document, search_documents
from littleinfinity.storage.database import db_session

router = APIRouter(prefix="/api/v1", tags=["documents"])


def _owner(req: Request, resp: Response) -> None:
    resp.headers["Cache-Control"] = "no-store"
    if validate_session(req.cookies.get(SESSION_COOKIE_NAME)) is None:
        raise HTTPException(401, detail="Not authenticated", headers={"Cache-Control": "no-store"})


@router.get("/documents/search")
def search(req: Request, resp: Response, account_id: str = Query(max_length=36),
           q: str = Query(min_length=1, max_length=200), limit: int = Query(default=20, ge=1, le=50)):
    _owner(req, resp)
    if not q.strip():
        raise HTTPException(422, detail="invalid_search_bounds", headers={"Cache-Control": "no-store"})
    with db_session() as session:
        return {"items": search_documents(session, account_id, q, limit), "mode": "literal"}


@router.get("/documents/{evidence_id}")
def document(evidence_id: str, req: Request, resp: Response, account_id: str = Query(max_length=36)):
    _owner(req, resp)
    with db_session() as session:
        found = open_document(session, account_id, evidence_id)
    if found is None:
        raise HTTPException(404, detail="Document unavailable", headers={"Cache-Control": "no-store"})
    return found
