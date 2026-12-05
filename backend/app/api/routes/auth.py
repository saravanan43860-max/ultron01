from datetime import datetime, timezone
import hmac

from fastapi import APIRouter, Depends, Header, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.security import (
    PROJECT_SESSION_COOKIE,
    PROJECT_SESSION_TTL,
    AuthenticationRequiredError,
    SessionExpiredError,
    generate_project_access_key,
    get_active_project_session,
    hash_access_key,
    require_session_origin,
)
from app.core.config import get_settings
from app.db.session import get_session
from app.repositories.project_repo import ProjectRepository
from app.repositories.project_session_repo import ProjectSessionRepository
from app.schemas.auth import ProjectSessionCreate, ProjectSessionOut
from app.schemas.project import ProjectOut

router = APIRouter(prefix="/auth", tags=["authentication"])


def _set_session_cookie(response: Response, session_id: str) -> None:
    settings = get_settings()
    response.set_cookie(
        key=PROJECT_SESSION_COOKIE,
        value=session_id,
        max_age=int(PROJECT_SESSION_TTL.total_seconds()),
        httponly=True,
        secure=settings.production_auth_enabled,
        samesite="strict",
        path="/api",
    )


@router.post("/session", response_model=ProjectSessionOut)
async def create_session(
    body: ProjectSessionCreate,
    request: Request,
    response: Response,
    session: AsyncSession = Depends(get_session),
):
    require_session_origin(request.headers.get("origin"))
    project = await ProjectRepository(session).get(body.project_id)
    valid_token = (
        project is not None
        and project.access_key_hash is not None
        and hmac.compare_digest(hash_access_key(body.access_token), project.access_key_hash)
    )
    if not valid_token or project is None:
        raise AuthenticationRequiredError("Invalid project credentials.")

    session_id = generate_project_access_key()
    expires_at = datetime.now(timezone.utc) + PROJECT_SESSION_TTL
    await ProjectSessionRepository(session).create(
        hash_access_key(session_id),
        project.id,
        project.access_key_hash,
        expires_at,
    )
    _set_session_cookie(response, session_id)
    return ProjectSessionOut(project=ProjectOut.model_validate(project), expires_at=expires_at)


@router.get("/session", response_model=ProjectSessionOut)
async def read_session(
    request: Request,
    session: AsyncSession = Depends(get_session),
):
    active = await get_active_project_session(
        request.cookies.get(PROJECT_SESSION_COOKIE), session
    )
    if active is None:
        raise SessionExpiredError("Sign in to continue.")
    project, expires_at = active
    return ProjectSessionOut(project=ProjectOut.model_validate(project), expires_at=expires_at)


@router.delete("/session", status_code=204)
async def delete_session(
    request: Request,
    response: Response,
    session: AsyncSession = Depends(get_session),
    origin: str | None = Header(default=None),
):
    require_session_origin(origin)
    cookie = request.cookies.get(PROJECT_SESSION_COOKIE)
    if cookie:
        project_session = await ProjectSessionRepository(session).get_active(
            hash_access_key(cookie), datetime.now(timezone.utc)
        )
        if project_session is not None:
            await ProjectSessionRepository(session).delete(project_session)
    response.delete_cookie(
        key=PROJECT_SESSION_COOKIE,
        path="/api",
        httponly=True,
        secure=get_settings().production_auth_enabled,
        samesite="strict",
    )
