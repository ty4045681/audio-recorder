from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db import repository as repo
from app.db.session import get_db
from app.schemas.api import SessionCreate, SessionResponse
from app.services import tasks as tasks_svc

router = APIRouter(prefix="/sessions", tags=["sessions"])


@router.post("", response_model=SessionResponse)
def create_session(body: SessionCreate, db: Session = Depends(get_db)):
    name = body.name.strip()
    if not name:
        raise HTTPException(status_code=400, detail="name_required")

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
        progress=tasks_svc.progress_response(db, speaker.id),
    )
