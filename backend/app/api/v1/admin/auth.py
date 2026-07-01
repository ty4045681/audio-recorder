"""Admin login endpoint."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, status

from app.core.security import create_access_token, verify_password
from app.schemas.api import AdminLoginRequest, AdminTokenResponse

router = APIRouter()


@router.post("/login", response_model=AdminTokenResponse)
def admin_login(body: AdminLoginRequest):
    if not verify_password(body.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect password",
        )
    token = create_access_token()
    return AdminTokenResponse(access_token=token)
