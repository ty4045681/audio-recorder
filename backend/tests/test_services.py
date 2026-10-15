import csv
import io
from datetime import datetime

import numpy as np
import pytest

from app.core.config import CSV_HEADERS
from app.core import export as export_svc
from app.db.models import TASK_PUBLISHED
from app.db import repository as repo
from app.augmentation import librosa as librosa_aug
from app.augmentation import planner as aug_planner
from app.services import augmentation as aug
from app.services import quality as qc
from app.services import recording as recording_svc
from app.services import tasks as tasks_svc


def _tone(duration: float = 1.0, freq: float = 440.0, amp: float = 0.5) -> np.ndarray:
    sr = 16000
    t = np.linspace(0, duration, int(sr * duration), endpoint=False)
    return (amp * np.sin(2 * np.pi * freq * t)).astype(np.float32)


def test_quality_check_rejects_silence(seed_config):
    y = np.zeros(16000, dtype=np.float32)
    ok, errors, _ = qc.quality_check(y, seed_config, "positive")
    assert not ok
    assert [issue.model_dump() for issue in errors] == [
        {"code": "qc.peak_too_low", "params": {"peak": pytest.approx(-240.0), "min": -20.0}},
        {"code": "qc.rms_too_low", "params": {"rms": pytest.approx(-240.0), "min": -45.0}},
        {"code": "qc.too_much_silence", "params": {"ratio": 0.0, "min": 0.2}},
    ]


def test_quality_check_accepts_tone(seed_config):
    y = _tone(duration=1.2, amp=0.3)
    ok, errors, stats = qc.quality_check(y, seed_config, "positive")
    assert ok, errors
    assert stats["duration"] > 0.5


def test_plan_augmentations_positive(seed_config):
    tasks = aug.plan_augmentations(seed_config, "positive")
    assert len(tasks) == 48
    assert all(len(t) == 4 for t in tasks)


def test_plan_augmentations_free_speech_empty(seed_config):
    assert aug.plan_augmentations(seed_config, "free_speech") == []


def _publish_task(db, items: list[repo.TaskItemSpec], config):
    task = repo.create_task(db, title="Seeded", items=items, config=config)
    task.status = TASK_PUBLISHED
    task.published_at = datetime.utcnow()
    db.commit()
    return task


def test_progress_without_a_published_task(db, speaker):
    assert tasks_svc.get_speaker_progress(db, speaker.id) == {}
    item = tasks_svc.select_next_item(db, speaker.id)
    assert (item.task_item_id, item.task_title, item.complete_reason) == (None, "", "no_task")


def test_progress_and_next_follow_the_published_task(db, speaker, make_config):
    task = _publish_task(
        db,
        [
            repo.TaskItemSpec(category="positive", text="Hey Eva", repeats=2),
            repo.TaskItemSpec(category="free_speech", text="Talk", repeats=1),
        ],
        make_config("positive", "free_speech"),
    )
    items = repo.task_items(db, task.id)

    assert tasks_svc.get_speaker_progress(db, speaker.id) == {
        "positive": (0, 2),
        "free_speech": (0, 1),
    }
    chosen = tasks_svc.select_next_item(db, speaker.id)
    assert (
        chosen.task_item_id,
        chosen.task_title,
        chosen.category,
        chosen.text,
        chosen.repeats,
        chosen.done,
        chosen.complete_reason,
    ) == (items[0].id, "Seeded", "positive", "Hey Eva", 2, 0, None)


def _wav_bytes(y: np.ndarray) -> bytes:
    import io
    import soundfile as sf

    buf = io.BytesIO()
    sf.write(buf, y, 16000, format="WAV", subtype="PCM_16")
    return buf.getvalue()


def test_submit_record_qc_fail(db, speaker, make_config):
    task = _publish_task(
        db, [repo.TaskItemSpec(category="positive", text="Hey Eva", repeats=1)], make_config("positive")
    )
    item_id = repo.task_items(db, task.id)[0].id
    y = np.zeros(8000, dtype=np.float32)
    result = recording_svc.submit_record(
        db,
        speaker,
        audio_data=_wav_bytes(y),
        category="positive",
        wake_word="Hey Eva",
        task_item_id=item_id,
    )
    assert not result.success
    assert result.code == "record.error.qc_failed"
    assert result.errors


def test_an_over_loud_take_returns_qc_clipping_with_the_measured_level(db, speaker, make_config):
    task = _publish_task(
        db, [repo.TaskItemSpec(category="positive", text="Hey Eva", repeats=1)], make_config("positive")
    )
    item_id = repo.task_items(db, task.id)[0].id
    y = _tone(duration=1.2, amp=1.0)
    result = recording_svc.submit_record(
        db,
        speaker,
        audio_data=_wav_bytes(y),
        category="positive",
        wake_word="Hey Eva",
        task_item_id=item_id,
    )
    assert not result.success
    assert result.code == "record.error.qc_failed"
    assert [issue.model_dump() for issue in result.errors] == [
        {"code": "qc.clipping", "params": {"peak": pytest.approx(0.0, abs=0.05), "max": -0.1}}
    ]



def test_find_or_create_speaker_dedup(db):
    sp1 = repo.create_speaker(
        db,
        name="Alice",
        gender="female",
        age="26~35",
        env="办公室",
        mic_dist="中 (15-25cm)",
    )
    db.commit()

    found = repo.find_speaker_by_identity(
        db, name="Alice", gender="female", age="26~35"
    )
    assert found is not None
    assert found.id == sp1.id

    not_found = repo.find_speaker_by_identity(
        db, name="Alice", gender="female", age="18~25"
    )
    assert not_found is None

    sp2 = repo.create_speaker(
        db,
        name="Alice",
        gender="female",
        age="18~25",
        env="家中",
        mic_dist="近 (<10cm)",
    )
    db.commit()
    assert sp2.id != sp1.id


def test_export_csv_headers_and_bom(db, speaker, tmp_path, monkeypatch):
    monkeypatch.setattr(export_svc, "EXPORTS_DIR", tmp_path / "exports")

    csv_content = export_svc.recordings_to_csv(db)
    reader = csv.reader(io.StringIO(csv_content))
    headers = next(reader)
    assert headers == CSV_HEADERS
    assert len(headers) == 17

    path = export_svc.export_csv_file(db)
    raw = open(path, encoding="utf-8").read()
    assert raw.startswith("\ufeff")
    bom_stripped = raw.lstrip("\ufeff")
    reader2 = csv.reader(io.StringIO(bom_stripped))
    assert next(reader2) == CSV_HEADERS


def test_export_roundtrip_after_submit(db, speaker, tmp_path, monkeypatch, make_config):
    record_dir = tmp_path / "record_data"
    monkeypatch.setattr(recording_svc, "RECORD_DATA_DIR", record_dir)
    monkeypatch.setattr(recording_svc, "PROJECT_ROOT", tmp_path)

    task = _publish_task(
        db, [repo.TaskItemSpec(category="positive", text="Hey Eva", repeats=1)], make_config("positive")
    )
    item_id = repo.task_items(db, task.id)[0].id
    y = _tone(duration=1.2, amp=0.3)
    result = recording_svc.submit_record(
        db,
        speaker,
        audio_data=_wav_bytes(y),
        category="positive",
        wake_word="Hey Eva",
        task_item_id=item_id,
    )
    assert result.success

    csv_content = export_svc.recordings_to_csv(db)
    rows = list(csv.reader(io.StringIO(csv_content)))
    assert rows[0] == CSV_HEADERS
    data_rows = rows[1:]
    expected_rows = 1 + result.aug_count
    assert len(data_rows) == expected_rows
    assert sum(1 for r in data_rows if r[7] == "True") == 1
    assert sum(1 for r in data_rows if r[7] == "False") == result.aug_count


def test_apply_transforms_order(monkeypatch):
    from app.augmentation import librosa as librosa_aug

    call_order: list[str] = []
    original_speed = librosa_aug.aug_speed
    original_pitch = librosa_aug.aug_pitch
    original_volume = librosa_aug.aug_volume

    def track_speed(y, rate):
        call_order.append("speed")
        return original_speed(y, rate)

    def track_pitch(y, semitones, sample_rate=None):
        call_order.append("pitch")
        return original_pitch(y, semitones, sample_rate)

    def track_volume(y, db_val, clip=True):
        call_order.append("volume")
        return original_volume(y, db_val, clip=clip)

    monkeypatch.setattr(librosa_aug, "aug_speed", track_speed)
    monkeypatch.setattr(librosa_aug, "aug_pitch", track_pitch)
    monkeypatch.setattr(librosa_aug, "aug_volume", track_volume)

    y = _tone(duration=0.5, amp=0.3)
    transforms = [("speed", 1.15), ("pitch", 2.0), ("volume", 6.0)]
    out = librosa_aug.apply_transforms(y, transforms)
    assert call_order == ["speed", "pitch", "volume"]
    assert out.dtype == np.float32
    assert len(out) > 0


def test_task_item_counts_and_done_clamp(db, speaker, tmp_path, monkeypatch, make_config):
    record_dir = tmp_path / "record_data"
    monkeypatch.setattr(recording_svc, "RECORD_DATA_DIR", record_dir)
    monkeypatch.setattr(recording_svc, "PROJECT_ROOT", tmp_path)
    task = _publish_task(
        db,
        [repo.TaskItemSpec(category="positive", text="Hey Eva", repeats=1)],
        make_config("positive"),
    )
    item_id = repo.task_items(db, task.id)[0].id

    y = _tone(duration=1.2, amp=0.3)
    for _ in range(2):
        result = recording_svc.submit_record(
            db,
            speaker,
            audio_data=_wav_bytes(y),
            category="positive",
            wake_word="Hey Eva",
            task_item_id=item_id,
        )
        assert result.success

    assert repo.task_item_original_counts(db, task_id=task.id) == [(item_id, speaker.id, 2)]
    assert tasks_svc.item_done_map(db, speaker.id, repo.task_items(db, task.id)) == {item_id: 1}


def test_submit_record_success_and_progress(db, speaker, tmp_path, monkeypatch, make_config):
    record_dir = tmp_path / "record_data"
    monkeypatch.setattr(recording_svc, "RECORD_DATA_DIR", record_dir)
    monkeypatch.setattr(recording_svc, "PROJECT_ROOT", tmp_path)

    config = make_config("positive")
    expected_aug = len(aug_planner.plan_all_augmentations(config, "positive"))
    assert expected_aug == 58

    task = _publish_task(
        db,
        [repo.TaskItemSpec(category="positive", text="Hey Eva", repeats=5)],
        config,
    )
    item_id = repo.task_items(db, task.id)[0].id

    y = _tone(duration=1.2, amp=0.3)
    result = recording_svc.submit_record(
        db,
        speaker,
        audio_data=_wav_bytes(y),
        category="positive",
        wake_word="Hey Eva",
        task_item_id=item_id,
    )
    assert result.success, result.code
    assert result.code == "record.success.saved"
    assert result.group_id is not None
    assert result.params == {
        "group_id": result.group_id,
        "duration": pytest.approx(1.2, abs=0.05),
        "aug_count": expected_aug,
    }
    assert result.aug_count == expected_aug

    aug_files = list(record_dir.rglob("aug__*.wav"))
    assert len(aug_files) == expected_aug

    assert tasks_svc.get_speaker_progress(db, speaker.id)["positive"] == (1, 5)

    sp2 = repo.create_speaker(
        db, name="Bob", gender="male", age="18~25", env="家中", mic_dist="近 (<10cm)"
    )
    db.commit()

    original_insert = repo.insert_recording

    def fail_insert(*args, **kwargs):
        raise RuntimeError("simulated db failure")

    monkeypatch.setattr(recording_svc.repo, "insert_recording", fail_insert)
    result2 = recording_svc.submit_record(
        db,
        sp2,
        audio_data=_wav_bytes(y),
        category="positive",
        wake_word="Hey Eva",
        task_item_id=item_id,
    )
    assert not result2.success
    monkeypatch.setattr(recording_svc.repo, "insert_recording", original_insert)
