"""Database CRUD and progress queries."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.models import Recording, Session as RecordSession, Speaker


def find_speaker_by_identity(
    db: Session, *, name: str, gender: str, age: str
) -> Speaker | None:
    return db.scalars(
        select(Speaker).where(
            Speaker.name == name.strip(),
            Speaker.gender == gender,
            Speaker.age == age,
        ).limit(1)
    ).first()


def create_speaker(
    db: Session,
    *,
    name: str,
    gender: str,
    age: str,
    env: str,
    mic_dist: str,
) -> Speaker:
    speaker = Speaker(
        name=name.strip(),
        gender=gender,
        age=age,
        env=env,
        mic_dist=mic_dist,
    )
    db.add(speaker)
    db.flush()
    return speaker


def create_session(db: Session, speaker_id: int) -> RecordSession:
    sess = RecordSession(speaker_id=speaker_id)
    db.add(sess)
    db.flush()
    return sess


def get_session_with_speaker(db: Session, session_id: int) -> tuple[RecordSession, Speaker] | None:
    sess = db.get(RecordSession, session_id)
    if sess is None:
        return None
    speaker = db.get(Speaker, sess.speaker_id)
    if speaker is None:
        return None
    return sess, speaker


def get_original_counts(db: Session, speaker_id: int) -> dict[str, dict[str, int]]:
    """counts[category][wake_word] -> int"""
    rows = db.execute(
        select(Recording.category, Recording.wake_word, func.count())
        .where(Recording.speaker_id == speaker_id, Recording.is_original.is_(True))
        .group_by(Recording.category, Recording.wake_word)
    ).all()
    counts: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for category, wake_word, cnt in rows:
        counts[category][wake_word] = cnt
    return counts


def insert_recording(
    db: Session,
    *,
    speaker_id: int,
    group_id: str,
    category: str,
    wake_word: str,
    is_original: bool,
    aug_type: str,
    aug_params: str,
    orig_path: str,
    file_path: str,
    duration: float,
    peak_dbfs: float,
    rms_dbfs: float,
    recorded_at: datetime,
) -> Recording:
    rec = Recording(
        speaker_id=speaker_id,
        group_id=group_id,
        category=category,
        wake_word=wake_word,
        is_original=is_original,
        aug_type=aug_type,
        aug_params=aug_params,
        orig_path=orig_path,
        file_path=file_path,
        duration=duration,
        peak_dbfs=peak_dbfs,
        rms_dbfs=rms_dbfs,
        recorded_at=recorded_at,
    )
    db.add(rec)
    db.flush()
    return rec


def get_history(db: Session, speaker_id: int, limit: int | None = None) -> list[Recording]:
    settings = get_settings()
    lim = limit if limit is not None else settings["history_limit"]
    return list(
        db.scalars(
            select(Recording)
            .where(Recording.speaker_id == speaker_id, Recording.is_original.is_(True))
            .order_by(Recording.recorded_at.desc())
            .limit(lim)
        ).all()
    )


def get_all_recordings_for_export(db: Session) -> list[tuple[Recording, Speaker]]:
    rows = db.execute(
        select(Recording, Speaker)
        .join(Speaker, Recording.speaker_id == Speaker.id)
        .order_by(Recording.recorded_at, Recording.id)
    ).all()
    return [(r, s) for r, s in rows]
