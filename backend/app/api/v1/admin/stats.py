"""Admin statistics endpoint."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.security import get_current_admin
from app.db import repository as repo
from app.db.session import get_db

router = APIRouter()


@router.get("/stats")
def admin_stats(
    _admin: Annotated[str, Depends(get_current_admin)],
    db: Session = Depends(get_db),
    task_id: int | None = None,
):
    overview = repo.get_stats_overview(db, task_id=task_id)
    qc = repo.get_qc_summary(db, task_id=task_id)
    return {**overview, "qc": qc}
