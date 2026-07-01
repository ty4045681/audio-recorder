from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.db import repository as repo
from app.db.session import get_db
from app.schemas.api import RecordingSubmitResponse
from app.services import recording as recording_svc

router = APIRouter(prefix="/sessions", tags=["recordings"])


@router.post("/{session_id}/recordings", response_model=RecordingSubmitResponse)
async def submit_recording(
    session_id: int,
    category: str = Form(...),
    wake_word: str = Form(...),
    audio: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    pair = repo.get_session_with_speaker(db, session_id)
    if pair is None:
        raise HTTPException(status_code=404, detail="会话不存在")
    _, speaker = pair

    data = await audio.read()
    result = recording_svc.submit_record(
        db,
        speaker,
        audio_data=data,
        category=category,
        wake_word=wake_word,
    )

    return RecordingSubmitResponse(
        success=result.success,
        message=result.message,
        errors=result.errors,
        group_id=result.group_id,
        aug_count=result.aug_count,
    )
