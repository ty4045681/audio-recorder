from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.config import CATEGORY_LABELS
from app.db import repository as repo
from app.db.session import get_db
from app.schemas.api import (
    CategoryProgress,
    ProgressResponse,
    SessionCreate,
    SessionResponse,
    TaskResponse,
)
from app.services import progress as progress_svc

router = APIRouter(prefix="/sessions", tags=["sessions"])


def _progress_response(db: Session, speaker_id: int) -> ProgressResponse:
    raw = progress_svc.get_speaker_progress(db, speaker_id)
    categories = {
        cat: CategoryProgress(done=d, total=t, label=CATEGORY_LABELS.get(cat, cat))
        for cat, (d, t) in raw.items()
    }
    return ProgressResponse(
        categories=categories,
        progress_text=progress_svc.progress_text(db, speaker_id),
    )


def _task_response(db: Session, speaker_id: int) -> TaskResponse:
    cat, text, sample = progress_svc.select_next_item(db, speaker_id)
    completed = cat is None and "完成" in text
    return TaskResponse(
        category=cat,
        category_label=CATEGORY_LABELS.get(cat, cat or ""),
        wake_word=text,
        sample_audio_url=sample,
        completed=completed,
    )


@router.post("", response_model=SessionResponse)
def create_session(body: SessionCreate, db: Session = Depends(get_db)):
    name = body.name.strip()
    if not name:
        raise HTTPException(status_code=400, detail="姓名不能为空")

    speaker = repo.find_speaker_by_identity(
        db, name=name, gender=body.gender, age=body.age
    )
    if speaker is None:
        speaker = repo.create_speaker(
            db,
            name=name,
            gender=body.gender,
            age=body.age,
            env=body.env,
            mic_dist=body.mic_dist,
        )
    else:
        speaker.env = body.env
        speaker.mic_dist = body.mic_dist
        db.flush()
    sess = repo.create_session(db, speaker.id)
    db.commit()

    return SessionResponse(
        session_id=sess.id,
        speaker_id=speaker.id,
        name=speaker.name,
        gender=speaker.gender,
        age=speaker.age,
        env=speaker.env,
        mic_dist=speaker.mic_dist,
        progress=_progress_response(db, speaker.id),
        first_task=_task_response(db, speaker.id),
    )
