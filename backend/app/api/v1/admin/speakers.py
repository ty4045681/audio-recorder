"""Admin speakers list."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.security import get_current_admin
from app.db import repository as repo
from app.db.session import get_db
from app.schemas.api import AdminSpeakerItem, AdminSpeakersResponse, SpeakerProgressItem
from app.services import tasks as tasks_svc

router = APIRouter()


@router.get("/speakers", response_model=AdminSpeakersResponse)
def list_speakers(
    _admin: Annotated[str, Depends(get_current_admin)],
    db: Session = Depends(get_db),
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    search: str | None = None,
    task_id: int | None = None,
):
    speakers, total = repo.list_speakers(
        db, offset=offset, limit=limit, search=search, task_id=task_id
    )
    items: list[AdminSpeakerItem] = []
    for sp in speakers:
        prog = tasks_svc.get_speaker_progress(db, sp.id, task_id=task_id)
        progress = {
            cat: SpeakerProgressItem(done=done, total=total)
            for cat, (done, total) in prog.items()
        }
        last = repo.get_speaker_last_recorded(db, sp.id, task_id=task_id)
        items.append(
            AdminSpeakerItem(
                id=sp.id,
                name=sp.name,
                gender=sp.gender,
                age=sp.age,
                env=sp.env,
                mic_dist=sp.mic_dist,
                created_at=sp.created_at.isoformat(),
                last_recorded_at=last.isoformat() if last else None,
                progress=progress,
            )
        )
    return AdminSpeakersResponse(items=items, total=total, offset=offset, limit=limit)
