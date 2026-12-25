from __future__ import annotations

import os
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy import and_, inspect, or_, select

from littleinfinity.storage.database import db_session, get_engine
from .security import (
    AuthStore,
    AuthThrottled,
    CSRF_HEADER_NAME,
    SESSION_COOKIE_NAME,
    verify_passphrase,
)
from littleinfinity.jobs import registry
from littleinfinity.jobs.service import IdempotencyConflict, create_job, get_job, mark_cancel_requested
from littleinfinity.jobs.worker import register_configured_handlers
from littleinfinity.storage.models import Job

APP_TITLE = "littleInfinity API (local dev scaffold)"


class LoginRequest(BaseModel):
    passphrase: str = Field(..., min_length=1, max_length=256)


class CreateJobRequest(BaseModel):
    job_type: str = Field(..., min_length=1, max_length=128)
    idempotency_key: str = Field(..., min_length=1, max_length=255)
    scope_type: Optional[str] = Field(default=None, max_length=64)
    scope_id: Optional[str] = Field(default=None, max_length=64)
    policy_version: Optional[str] = Field(default=None, max_length=128)


def _no_store_headers(resp: Response) -> None:
    resp.headers["Cache-Control"] = "no-store"


def create_app(auth_store: AuthStore | None = None) -> FastAPI:
    from .logging import protect_access_logs
    protect_access_logs()
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        # Validate configuration and reachability; migrations are run separately.
        engine = get_engine()
        with engine.connect() as connection:
            from littleinfinity.storage.database import assert_database_ready
            assert_database_ready(connection)
            tables = inspect(connection)
            if not tables.has_table("jobs"):
                raise RuntimeError("Database schema is missing; run Alembic migrations")
            if engine.dialect.name == "postgresql" and not tables.has_table("alembic_version"):
                raise RuntimeError("Database migration version is missing")
        yield

    app = FastAPI(title=APP_TITLE, version="0.1.0", docs_url="/docs", redoc_url=None, lifespan=lifespan)
    auth = auth_store or AuthStore()
    app.state.auth = auth
    from .local_boundary import LocalBoundary
    from .request_limits import RequestSizeLimit, configured_max_request_bytes
    from .security_headers import SecurityHeaders
    app.add_middleware(LocalBoundary)
    app.add_middleware(RequestSizeLimit, max_bytes=configured_max_request_bytes())
    app.add_middleware(SecurityHeaders)
    from .documents import router as documents_router
    app.include_router(documents_router)
    from .knowledge import router as knowledge_router
    app.include_router(knowledge_router)

    @app.middleware("http")
    async def document_cache_policy(request: Request, call_next):
        response = await call_next(request)
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.exception_handler(RequestValidationError)
    async def safe_validation_error(request: Request, exc: RequestValidationError):
        return JSONResponse(status_code=422, content={"detail": "invalid_request"},
                            headers={"Cache-Control": "no-store"})

    @app.get("/api/v1/health", tags=["health"])
    def health(resp: Response) -> dict[str, str]:
        # Minimal loopback-safe health; no private details.
        _no_store_headers(resp)
        return {"status": "ok"}

    @app.post("/api/v1/session", tags=["session"])
    def login(body: LoginRequest, resp: Response) -> dict[str, str]:
        _no_store_headers(resp)
        owner_hash = os.environ.get("LI_OWNER_PASSPHRASE_HASH")
        if not owner_hash:
            # No owner credential configured in this scaffold.
            raise HTTPException(status_code=503, detail="Owner session not configured")
        try:
            with auth.login_gate():
                valid = verify_passphrase(body.passphrase, owner_hash)
        except AuthThrottled as error:
            raise HTTPException(
                status_code=429,
                detail="Too many authentication attempts",
                headers={"Retry-After": str(error.retry_after), "Cache-Control": "no-store"},
            ) from None
        if not valid:
            raise HTTPException(status_code=401, detail="Invalid credentials")
        issued = auth.issue_session()
        resp.set_cookie(
            key=SESSION_COOKIE_NAME,
            value=issued.session_id,
            httponly=True,
            samesite="lax",
            secure=os.environ.get("LI_SESSION_COOKIE_SECURE") == "1",
            path="/",
        )
        return {"csrf_token": issued.csrf_token}

    @app.get("/api/v1/session", tags=["session"])
    def session_me(req: Request, resp: Response) -> dict[str, str]:
        _no_store_headers(resp)
        sid = req.cookies.get(SESSION_COOKIE_NAME)
        csrf = auth.validate_session(sid)
        if csrf is None:
            raise HTTPException(status_code=401, detail="Not authenticated")
        return {"status": "authenticated", "csrf_token": csrf}

    @app.delete("/api/v1/session", tags=["session"])
    def logout(req: Request, resp: Response) -> dict[str, str]:
        _no_store_headers(resp)
        sid = req.cookies.get(SESSION_COOKIE_NAME)
        # CSRF required for state-changing request.
        if not auth.validate_csrf(sid, req.headers.get(CSRF_HEADER_NAME)):
            raise HTTPException(status_code=403, detail="CSRF validation failed")
        auth.destroy_session(sid)
        resp.delete_cookie(key=SESSION_COOKIE_NAME, path="/")
        return {"status": "logged_out"}

    @app.post("/api/v1/jobs", tags=["jobs"])
    def create_job_endpoint(body: CreateJobRequest, req: Request, resp: Response) -> dict[str, object]:
        _no_store_headers(resp)
        sid = req.cookies.get(SESSION_COOKIE_NAME)
        if auth.validate_session(sid) is None:
            raise HTTPException(status_code=401, detail="Not authenticated")
        if not auth.validate_csrf(sid, req.headers.get(CSRF_HEADER_NAME)):
            raise HTTPException(status_code=403, detail="CSRF validation failed")
        if os.environ.get("LI_ENABLE_JOB_CREATION") != "1":
            raise HTTPException(status_code=503, detail="Job processing is not available")
        register_configured_handlers()
        if body.job_type not in registry.registered_job_types():
            raise HTTPException(status_code=400, detail="Unsupported job type")
        with db_session() as session:
            try:
                job = create_job(
                    session,
                    job_type=body.job_type,
                    idempotency_key=body.idempotency_key,
                    scope_type=body.scope_type,
                    scope_id=body.scope_id,
                    policy_version=body.policy_version,
                )
            except IdempotencyConflict:
                raise HTTPException(status_code=409, detail="Idempotency key conflict")
            return {
                "job_id": job.id,
                "job_type": job.job_type,
                "status": job.status,
                "idempotency_key": job.idempotency_key,
            }

    @app.get("/api/v1/jobs", tags=["jobs"])
    def list_jobs_endpoint(
        req: Request,
        resp: Response,
        limit: int = Query(default=20, ge=1, le=100),
        status: Optional[str] = Query(default=None, max_length=32),
        before_created_at: Optional[str] = Query(default=None),
        before_id: Optional[str] = Query(default=None),
    ) -> dict[str, object]:
        _no_store_headers(resp)
        sid = req.cookies.get(SESSION_COOKIE_NAME)
        if auth.validate_session(sid) is None:
            raise HTTPException(status_code=401, detail="Not authenticated")
        if (before_created_at is None) != (before_id is None):
            raise HTTPException(status_code=400, detail="before_created_at and before_id must be provided together")
        with db_session() as session:
            stmt = select(Job)
            if status is not None:
                stmt = stmt.where(Job.status == status)
            if before_created_at is not None and before_id is not None:
                try:
                    cursor_dt = datetime.fromisoformat(before_created_at)
                except ValueError:
                    raise HTTPException(status_code=400, detail="before_created_at must be ISO 8601")
                stmt = stmt.where(
                    or_(
                        Job.created_at < cursor_dt,
                        and_(Job.created_at == cursor_dt, Job.id < before_id),
                    )
                )
            stmt = stmt.order_by(Job.created_at.desc(), Job.id.desc()).limit(limit)
            rows = session.execute(stmt).scalars().all()
            items = [
                {
                    "job_id": j.id,
                    "job_type": j.job_type,
                    "status": j.status,
                    "idempotency_key": j.idempotency_key,
                    "cancel_requested_at": j.cancel_requested_at.isoformat() if j.cancel_requested_at else None,
                    "created_at": j.created_at.isoformat() if j.created_at else None,
                }
                for j in rows
            ]
            next_cursor = None
            if len(rows) == limit and rows:
                last = rows[-1]
                next_cursor = {"before_created_at": last.created_at.isoformat(), "before_id": last.id} if last.created_at else None
            return {"items": items, "limit": limit, "next_cursor": next_cursor}

    @app.get("/api/v1/jobs/{job_id}", tags=["jobs"])
    def get_job_endpoint(job_id: str, req: Request, resp: Response) -> dict[str, object]:
        _no_store_headers(resp)
        sid = req.cookies.get(SESSION_COOKIE_NAME)
        if auth.validate_session(sid) is None:
            raise HTTPException(status_code=401, detail="Not authenticated")
        with db_session() as session:
            job = get_job(session, job_id)
            if job is None:
                raise HTTPException(status_code=404, detail="Job not found")
            return {
                "job_id": job.id,
                "job_type": job.job_type,
                "status": job.status,
                "idempotency_key": job.idempotency_key,
                "scope_type": job.scope_type,
                "scope_id": job.scope_id,
                "policy_version": job.policy_version,
                "attempts": job.attempts,
                "max_attempts": job.max_attempts,
                "cancel_requested_at": job.cancel_requested_at.isoformat() if job.cancel_requested_at else None,
                "last_error_code": job.last_error_code,
                "created_at": job.created_at.isoformat() if job.created_at else None,
                "updated_at": job.updated_at.isoformat() if job.updated_at else None,
            }

    @app.post("/api/v1/jobs/{job_id}/cancel", tags=["jobs"])
    def cancel_job_endpoint(job_id: str, req: Request, resp: Response) -> dict[str, object]:
        _no_store_headers(resp)
        sid = req.cookies.get(SESSION_COOKIE_NAME)
        if auth.validate_session(sid) is None:
            raise HTTPException(status_code=401, detail="Not authenticated")
        if not auth.validate_csrf(sid, req.headers.get(CSRF_HEADER_NAME)):
            raise HTTPException(status_code=403, detail="CSRF validation failed")
        with db_session() as session:
            job = get_job(session, job_id)
            if job is None:
                raise HTTPException(status_code=404, detail="Job not found")
            job = mark_cancel_requested(session, job)
            return {
                "job_id": job.id,
                "status": job.status,
                "cancel_requested_at": job.cancel_requested_at.isoformat() if job.cancel_requested_at else None,
            }

    @app.post("/api/v1/imports/upload", tags=["imports"])
    def imports_upload_stub(req: Request, resp: Response) -> dict[str, str]:
        _no_store_headers(resp)
        sid = req.cookies.get(SESSION_COOKIE_NAME)
        if auth.validate_session(sid) is None:
            raise HTTPException(status_code=401, detail="Not authenticated")
        if not auth.validate_csrf(sid, req.headers.get(CSRF_HEADER_NAME)):
            raise HTTPException(status_code=403, detail="CSRF validation failed")
        raise HTTPException(status_code=501, detail="Import upload not implemented")

    @app.get("/api/v1/imports/status", tags=["imports"])
    def imports_status_stub(req: Request, resp: Response) -> dict[str, str]:
        _no_store_headers(resp)
        sid = req.cookies.get(SESSION_COOKIE_NAME)
        if auth.validate_session(sid) is None:
            raise HTTPException(status_code=401, detail="Not authenticated")
        raise HTTPException(status_code=501, detail="Import status not implemented")

    web_dist = os.environ.get("LI_WEB_DIST")
    if web_dist:
        root = Path(web_dist).expanduser().resolve()
        index = root / "index.html"
        if not root.is_dir() or not index.is_file():
            raise RuntimeError("invalid_web_dist")

        @app.get("/{full_path:path}", include_in_schema=False)
        def serve_web(full_path: str):
            if full_path.startswith(("api/", "docs", "redoc", "openapi.json")):
                raise HTTPException(status_code=404, detail="Not found")
            target = (root / full_path).resolve()
            if not target.is_relative_to(root):
                raise HTTPException(status_code=404, detail="Not found")
            return FileResponse(target if target.is_file() else index)

    return app


app = create_app()
