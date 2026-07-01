import numpy as np
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.models import Base
from app.db import repository as repo
from app.services import augmentation as aug
from app.services import progress as progress_svc
from app.services import quality as qc
from app.services import recording as recording_svc


@pytest.fixture
def db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()


@pytest.fixture
def speaker(db):
    sp = repo.create_speaker(
        db,
        name="Alice",
        gender="female",
        age="26~35",
        env="办公室",
        mic_dist="中 (15-25cm)",
    )
    db.commit()
    return sp


def _tone(duration: float = 1.0, freq: float = 440.0, amp: float = 0.5) -> np.ndarray:
    sr = 16000
    t = np.linspace(0, duration, int(sr * duration), endpoint=False)
    return (amp * np.sin(2 * np.pi * freq * t)).astype(np.float32)


def test_quality_check_rejects_silence():
    y = np.zeros(16000, dtype=np.float32)
    ok, errors, _ = qc.quality_check(y, "positive")
    assert not ok
    assert len(errors) >= 1


def test_quality_check_accepts_tone():
    y = _tone(duration=1.2, amp=0.3)
    ok, errors, stats = qc.quality_check(y, "positive")
    assert ok, errors
    assert stats["duration"] > 0.5


def test_plan_augmentations_positive():
    tasks = aug.plan_augmentations("positive")
    assert len(tasks) > 0
    assert all(len(t) == 4 for t in tasks)


def test_plan_augmentations_free_speech_empty():
    assert aug.plan_augmentations("free_speech") == []


def test_progress_empty_speaker(db, speaker):
    p = progress_svc.get_speaker_progress(db, speaker.id)
    assert p["positive"][0] == 0
    assert p["positive"][1] > 0


def test_select_next_item(db, speaker):
    cat, text, sample = progress_svc.select_next_item(db, speaker.id)
    assert cat == "positive"
    assert text == "Hey Eva"


def _wav_bytes(y: np.ndarray) -> bytes:
    import io
    import soundfile as sf

    buf = io.BytesIO()
    sf.write(buf, y, 16000, format="WAV", subtype="PCM_16")
    return buf.getvalue()


def test_submit_record_qc_fail(db, speaker):
    y = np.zeros(8000, dtype=np.float32)
    result = recording_svc.submit_record(
        db, speaker, audio_data=_wav_bytes(y), category="positive", wake_word="Hey Eva"
    )
    assert not result.success
    assert result.errors


def test_submit_record_success_and_progress(db, speaker, tmp_path, monkeypatch):
    record_dir = tmp_path / "record_data"
    monkeypatch.setattr(recording_svc, "RECORD_DATA_DIR", record_dir)
    monkeypatch.setattr(recording_svc, "PROJECT_ROOT", tmp_path)

    y = _tone(duration=1.2, amp=0.3)
    result = recording_svc.submit_record(
        db, speaker, audio_data=_wav_bytes(y), category="positive", wake_word="Hey Eva"
    )
    assert result.success, result.message

    p = progress_svc.get_speaker_progress(db, speaker.id)
    assert p["positive"][0] == 1

    sp2 = repo.create_speaker(
        db, name="Bob", gender="male", age="18~25", env="家中", mic_dist="近 (<10cm)"
    )
    db.commit()

    original_insert = repo.insert_recording

    def fail_insert(*args, **kwargs):
        raise RuntimeError("simulated db failure")

    monkeypatch.setattr(recording_svc.repo, "insert_recording", fail_insert)
    result2 = recording_svc.submit_record(
        db, sp2, audio_data=_wav_bytes(y), category="positive", wake_word="Hey Eva"
    )
    assert not result2.success
    monkeypatch.setattr(recording_svc.repo, "insert_recording", original_insert)
