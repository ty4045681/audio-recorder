from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.config import CATEGORY_LABELS
from app.db import repository as repo
from app.db.session import get_db
from app.schemas.api import CategoryProgress, HistoryItem, HistoryResponse, ProgressResponse, TaskResponse
from app.services import progress as progress_svc

router = APIRouter(prefix="/sessions", tags=["tasks"])


def _require_session(db: Session, session_id: int):
    pair = repo.get_session_with_speaker(db, session_id)
    if pair is None:
        raise HTTPException(status_code=404, detail="会话不存在")
    return pair


@router.get("/{session_id}/progress", response_model=ProgressResponse)
def get_progress(session_id: int, db: Session = Depends(get_db)):
    _, speaker = _require_session(db, session_id)
    raw = progress_svc.get_speaker_progress(db, speaker.id)
    return ProgressResponse(
        categories={
            cat: CategoryProgress(done=d, total=t, label=CATEGORY_LABELS.get(cat, cat))
            for cat, (d, t) in raw.items()
        },
        progress_text=progress_svc.progress_text(db, speaker.id),
    )


@router.get("/{session_id}/next", response_model=TaskResponse)
def get_next_task(session_id: int, db: Session = Depends(get_db)):
    _, speaker = _require_session(db, session_id)
    cat, text, sample = progress_svc.select_next_item(db, speaker.id)
    return TaskResponse(
        category=cat,
        category_label=CATEGORY_LABELS.get(cat, cat or ""),
        wake_word=text,
        sample_audio_url=sample,
        completed=cat is None and "完成" in text,
    )


@router.get("/{session_id}/history", response_model=HistoryResponse)
def get_history(session_id: int, db: Session = Depends(get_db)):
    _, speaker = _require_session(db, session_id)
    rows = progress_svc.get_history_rows(db, speaker.id)
    return HistoryResponse(
        items=[
            HistoryItem(time=r[0], category=r[1], wake_word=r[2], audio_path=r[3])
            for r in rows
        ]
    )
