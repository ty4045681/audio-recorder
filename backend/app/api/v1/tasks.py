from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from app.db import repository as repo
from app.db.session import get_db
from app.schemas.api import (
    ActiveTaskResponse,
    HistoryItem,
    HistoryResponse,
    ProgressResponse,
    TaskResponse,
)
from app.services import tasks as tasks_svc

router = APIRouter(prefix="/sessions", tags=["tasks"])
active_router = APIRouter(prefix="/task", tags=["task"])


def _require_speaker(db: Session, session_id: int) -> int:
    pair = repo.get_session_with_speaker(db, session_id)
    if pair is None:
        raise HTTPException(status_code=404, detail="session_not_found")
    return pair[1].id


@router.get("/{session_id}/progress", response_model=ProgressResponse)
def get_progress(session_id: int, db: Session = Depends(get_db)):
    return tasks_svc.progress_response(db, _require_speaker(db, session_id))


@router.get("/{session_id}/next", response_model=TaskResponse)
def get_next_task(
    session_id: int,
    after: int | None = None,
    db: Session = Depends(get_db),
):
    speaker_id = _require_speaker(db, session_id)
    item = tasks_svc.select_next_item(db, speaker_id, after=after)
    return TaskResponse(
        task_item_id=item.task_item_id,
        task_title=item.task_title,
        category=item.category,
        text=item.text,
        repeats=item.repeats,
        done=item.done,
        sample_audio_url=item.sample_audio_url,
        completed=item.completed,
        complete_reason=item.complete_reason,
    )


@router.get("/{session_id}/history", response_model=HistoryResponse)
def get_history(session_id: int, db: Session = Depends(get_db)):
    speaker_id = _require_speaker(db, session_id)
    return HistoryResponse(
        items=[
            HistoryItem(
                time=rec.recorded_at.strftime("%Y-%m-%d %H:%M:%S"),
                category=rec.category,
                wake_word=rec.wake_word,
                audio_path=rec.file_path,
            )
            for rec in repo.get_history(db, speaker_id)
        ]
    )


@active_router.get("/active", response_model=ActiveTaskResponse)
def get_active_task(db: Session = Depends(get_db)):
    task = tasks_svc.get_active_task(db)
    if task is None:
        return Response(status_code=204)
    return task
