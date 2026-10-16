"""Admin recordings list and audio streaming."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core import config as app_config
from app.core.security import get_current_admin
from app.db import repository as repo
from app.db.session import get_db
from app.schemas.api import AdminRecordingItem, AdminRecordingsResponse

router = APIRouter()


def _parse_filters(
    category: str | None = None,
    speaker_id: int | None = None,
    wake_word: str | None = None,
    is_original: bool | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    search: str | None = None,
    task_id: int | None = None,
) -> repo.RecordingFilters:
    return repo.RecordingFilters(
        category=category,
        speaker_id=speaker_id,
        wake_word=wake_word,
        is_original=is_original,
        date_from=date_from,
        date_to=date_to,
        search=search,
        task_id=task_id,
    )


@router.get("/recordings", response_model=AdminRecordingsResponse)
def list_recordings(
    _admin: Annotated[str, Depends(get_current_admin)],
    db: Session = Depends(get_db),
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    category: str | None = None,
    speaker_id: int | None = None,
    wake_word: str | None = None,
    is_original: bool | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    search: str | None = None,
    task_id: int | None = None,
):
    filters = _parse_filters(
        category=category,
        speaker_id=speaker_id,
        wake_word=wake_word,
        is_original=is_original,
        date_from=date_from,
        date_to=date_to,
        search=search,
        task_id=task_id,
    )
    rows = repo.query_recordings(db, filters, offset=offset, limit=limit)
    total = repo.count_recordings(db, filters)
    items = [
        AdminRecordingItem(
            id=rec.id,
            speaker_id=rec.speaker_id,
            speaker_name=sp.name,
            category=rec.category,
            wake_word=rec.wake_word,
            is_original=rec.is_original,
            aug_type=rec.aug_type,
            duration=rec.duration,
            peak_dbfs=rec.peak_dbfs,
            rms_dbfs=rec.rms_dbfs,
            recorded_at=rec.recorded_at.isoformat(),
            group_id=rec.group_id,
            file_path=rec.file_path,
        )
        for rec, sp in rows
    ]
    return AdminRecordingsResponse(items=items, total=total, offset=offset, limit=limit)


@router.get("/recordings/{recording_id}")
def get_recording(
    recording_id: int,
    _admin: Annotated[str, Depends(get_current_admin)],
    db: Session = Depends(get_db),
):
    row = repo.get_recording_with_speaker(db, recording_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Recording not found")
    rec, sp = row
    return AdminRecordingItem(
        id=rec.id,
        speaker_id=rec.speaker_id,
        speaker_name=sp.name,
        category=rec.category,
        wake_word=rec.wake_word,
        is_original=rec.is_original,
        aug_type=rec.aug_type,
        duration=rec.duration,
        peak_dbfs=rec.peak_dbfs,
        rms_dbfs=rec.rms_dbfs,
        recorded_at=rec.recorded_at.isoformat(),
        group_id=rec.group_id,
        file_path=rec.file_path,
    )


def _resolve_recording_path(file_path: str) -> Path:
    candidate = (app_config.PROJECT_ROOT / file_path).resolve()
    try:
        candidate.relative_to(app_config.RECORD_DATA_DIR.resolve())
    except ValueError:
        raise HTTPException(status_code=403, detail="Forbidden path")
    if not candidate.is_file():
        raise HTTPException(status_code=404, detail="Audio file not found")
    return candidate


@router.get("/recordings/{recording_id}/audio")
def get_recording_audio(
    recording_id: int,
    _admin: Annotated[str, Depends(get_current_admin)],
    db: Session = Depends(get_db),
):
    row = repo.get_recording_with_speaker(db, recording_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Recording not found")
    rec, _ = row
    path = _resolve_recording_path(rec.file_path)
    return FileResponse(path, media_type="audio/wav")
