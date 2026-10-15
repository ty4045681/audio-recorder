"""JWT authentication for admin routes."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import Depends, HTTPException, Query, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt

from app.core.settings import get_app_settings

ALGORITHM = "HS256"
EXPORT_SCOPE = "export"
EXPORT_TICKET_TTL = 300
_UNAUTHORIZED_HEADERS = {"WWW-Authenticate": "Bearer"}
_bearer = HTTPBearer(auto_error=False)


def create_access_token(
    *,
    subject: str = "admin",
    expires_in: timedelta | None = None,
    scope: str | None = None,
) -> str:
    settings = get_app_settings()
    lifetime = (
        expires_in if expires_in is not None else timedelta(hours=settings.jwt_expire_hours)
    )
    payload: dict[str, object] = {"sub": subject, "exp": datetime.now(UTC) + lifetime}
    if scope is not None:
        payload["scope"] = scope
    return jwt.encode(payload, settings.jwt_secret, algorithm=ALGORITHM)


def verify_password(plain: str) -> bool:
    settings = get_app_settings()
    return plain == settings.admin_password


def decode_token(token: str) -> dict:
    settings = get_app_settings()
    return jwt.decode(token, settings.jwt_secret, algorithms=[ALGORITHM])


def _authenticate(token: str, *, ticket: bool) -> str:
    try:
        payload = decode_token(token)
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="invalid_ticket" if ticket else "invalid_token",
            headers=_UNAUTHORIZED_HEADERS,
        )
    if payload.get("sub") != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="forbidden")
    scope = payload.get("scope")
    if ticket and scope != EXPORT_SCOPE:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="invalid_ticket",
            headers=_UNAUTHORIZED_HEADERS,
        )
    if not ticket and scope == EXPORT_SCOPE:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="forbidden")
    return "admin"


def get_current_admin(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> str:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="not_authenticated",
            headers=_UNAUTHORIZED_HEADERS,
        )
    return _authenticate(credentials.credentials, ticket=False)


def get_current_admin_or_ticket(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    ticket: Annotated[str | None, Query()] = None,
) -> str:
    """Accept the bearer header, or the ticket a plain browser navigation can carry."""
    if credentials is not None and credentials.scheme.lower() == "bearer":
        return _authenticate(credentials.credentials, ticket=False)
    if ticket:
        return _authenticate(ticket, ticket=True)
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="not_authenticated",
        headers=_UNAUTHORIZED_HEADERS,
    )
