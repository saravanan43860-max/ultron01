from __future__ import annotations

import hashlib
import hmac
import secrets
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import Depends, Header, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.errors import UltronError
from app.db.session import get_session
from app.models import Project
from app.repositories.chat_repo import ConversationRepository
from app.repositories.project_repo import ProjectRepository
from app.repositories.project_session_repo import ProjectSessionRepository

PROJECT_SESSION_COOKIE = "ultron_project_session"
PROJECT_SESSION_TTL = timedelta(hours=8)


class AuthenticationRequiredError(UltronError):
    status_code = 401
    error_code = "AUTHENTICATION_REQUIRED"


class AuthenticationConfigurationError(UltronError):
    status_code = 503
    error_code = "AUTHENTICATION_NOT_CONFIGURED"


class SessionExpiredError(UltronError):
    status_code = 401
    error_code = "SESSION_EXPIRED"


def _bearer_token(authorization: str | None) -> str | None:
    if not authorization:
        return None
    scheme, separator, token = authorization.partition(" ")
    if not separator or scheme.lower() != "bearer" or not token.strip():
        return None
    return token.strip()


def generate_project_access_key() -> str:
    return secrets.token_urlsafe(32)


def hash_access_key(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _session_origin_allowed(origin: str | None) -> bool:
    if not origin:
        return False
    return any(hmac.compare_digest(origin, allowed) for allowed in get_settings().cors_origins)


def require_session_origin(origin: str | None) -> None:
    if get_settings().production_auth_enabled and not _session_origin_allowed(origin):
        raise AuthenticationRequiredError("The request origin is not authorized.")


async def get_active_project_session(
    session_cookie: str | None,
    session: AsyncSession,
) -> tuple[Project, datetime] | None:
    if not session_cookie:
        return None
    session_row = await ProjectSessionRepository(session).get_active(
        hash_access_key(session_cookie), datetime.now(timezone.utc)
    )
    if session_row is None:
        return None
    project = await ProjectRepository(session).get(session_row.project_id)
    if (
        project is None
        or project.access_key_hash is None
        or not hmac.compare_digest(project.access_key_hash, session_row.project_access_key_hash)
    ):
        return None
    expires_at = session_row.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    return project, expires_at


async def authorize_project_request(
    project_id: uuid.UUID,
    authorization: str | None,
    session_cookie: str | None,
    origin: str | None,
    method: str,
    session: AsyncSession,
) -> Project | None:
    if not get_settings().production_auth_enabled:
        return await ProjectRepository(session).get(project_id)
    project = await authorize_project(project_id, authorization, session)
    if project is not None:
        return project
    active_session = await get_active_project_session(session_cookie, session)
    if active_session is None or active_session[0].id != project_id:
        return None
    if method.upper() not in {"GET", "HEAD", "OPTIONS"}:
        require_session_origin(origin)
    return active_session[0]


def _is_admin(token: str | None) -> bool:
    settings = get_settings()
    if not settings.api_admin_key:
        return False
    return token is not None and hmac.compare_digest(token, settings.api_admin_key)


def _require_auth_configuration() -> None:
    if get_settings().production_auth_enabled and not get_settings().api_admin_key:
        raise AuthenticationConfigurationError(
            "API_ADMIN_KEY must be configured when APP_ENV=production."
        )


async def authorize_project(
    project_id: uuid.UUID,
    authorization: str | None,
    session: AsyncSession,
) -> Project | None:
    settings = get_settings()
    if not settings.production_auth_enabled:
        return await ProjectRepository(session).get(project_id)
    _require_auth_configuration()
    project = await ProjectRepository(session).get(project_id)
    token = _bearer_token(authorization)
    if project is None:
        return None
    if _is_admin(token):
        return project
    if token is None or project.access_key_hash is None:
        return None
    if not hmac.compare_digest(hash_access_key(token), project.access_key_hash):
        return None
    return project


async def require_project_access(
    request: Request,
    authorization: str | None = Header(default=None),
    session: AsyncSession = Depends(get_session),
) -> None:
    raw_project_id = request.path_params.get("project_id")
    if raw_project_id is None or not get_settings().production_auth_enabled:
        return
    try:
        project_id = uuid.UUID(str(raw_project_id))
    except ValueError:
        raise AuthenticationRequiredError("A valid project bearer token is required.") from None
    project = await authorize_project_request(
        project_id,
        authorization,
        request.cookies.get(PROJECT_SESSION_COOKIE),
        request.headers.get("origin"),
        request.method,
        session,
    )
    if project is None:
        raise AuthenticationRequiredError("A valid project bearer token is required.")


async def require_admin_access(authorization: str | None = Header(default=None)) -> None:
    if not get_settings().production_auth_enabled:
        return
    _require_auth_configuration()
    if not _is_admin(_bearer_token(authorization)):
        raise AuthenticationRequiredError("A valid administrator bearer token is required.")


async def authorize_conversation(
    conversation_id: uuid.UUID,
    authorization: str | None,
    session: AsyncSession,
    session_cookie: str | None = None,
    origin: str | None = None,
    method: str = "GET",
) -> Project | None:
    conversation = await ConversationRepository(session).get(conversation_id)
    if conversation is None:
        return None
    return await authorize_project_request(
        conversation.project_id,
        authorization,
        session_cookie,
        origin,
        method,
        session,
    )
