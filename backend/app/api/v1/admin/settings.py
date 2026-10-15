"""Admin site settings: one row the recorder and the public config read."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.security import get_current_admin
from app.db import repository as repo
from app.db.session import get_db
from app.schemas.config import SiteSettingsPayload

router = APIRouter(prefix="/settings", tags=["admin-settings"])


@router.get("", response_model=SiteSettingsPayload)
def read_settings(
    _admin: Annotated[str, Depends(get_current_admin)],
    db: Session = Depends(get_db),
):
    return repo.get_site_settings(db)


@router.put("", response_model=SiteSettingsPayload)
def write_settings(
    body: SiteSettingsPayload,
    _admin: Annotated[str, Depends(get_current_admin)],
    db: Session = Depends(get_db),
):
    row = repo.save_site_settings(db, body)
    db.commit()
    return row
