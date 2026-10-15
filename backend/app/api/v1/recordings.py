from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.db import repository as repo
from app.db.session import get_db
from app.schemas.api import RecordingSubmitResponse
from app.services import recording as recording_svc
from app.services import tasks as tasks_svc

router = APIRouter(prefix="/sessions", tags=["recordings"])


@router.post("/{session_id}/recordings", response_model=RecordingSubmitResponse)
async def submit_recording(
    session_id: int,
    category: str = Form(...),
    wake_word: str = Form(...),
    audio: UploadFile = File(...),
    task_item_id: int | None = Form(None),
    db: Session = Depends(get_db),
):
    pair = repo.get_session_with_speaker(db, session_id)
    if pair is None:
        raise HTTPException(status_code=404, detail="session_not_found")
    _, speaker = pair
    if task_item_id is None:
        raise HTTPException(status_code=422, detail="task_item_required")
    if not tasks_svc.task_item_is_recordable(db, task_item_id):
        raise HTTPException(status_code=422, detail="task_item_not_found")

    db.rollback()
    data = await audio.read()
    result = recording_svc.submit_record(
        db,
        speaker,
        audio_data=data,
        category=category,
        wake_word=wake_word,
        task_item_id=task_item_id,
    )

    return RecordingSubmitResponse(
        success=result.success,
        code=result.code,
        params=result.params,
        errors=result.errors,
        group_id=result.group_id,
        aug_count=result.aug_count,
    )
