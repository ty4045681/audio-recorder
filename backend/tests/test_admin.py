"""Admin API tests."""

from __future__ import annotations

import io
import zipfile
from datetime import datetime

from fastapi.testclient import TestClient

from app.core.settings import get_app_settings
from app.db import repository as repo
from app.db.models import SiteSettings


def _auth_header(client: TestClient) -> dict[str, str]:
    settings = get_app_settings()
    res = client.post("/api/v1/admin/login", json={"password": settings.admin_password})
    assert res.status_code == 200
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_admin_login_wrong_password(client):
    res = client.post("/api/v1/admin/login", json={"password": "wrong"})
    assert res.status_code == 401


def test_admin_login_success(client):
    settings = get_app_settings()
    res = client.post("/api/v1/admin/login", json={"password": settings.admin_password})
    assert res.status_code == 200
    data = res.json()
    assert data["token_type"] == "bearer"
    assert data["access_token"]


def test_admin_stats_requires_auth(client):
    res = client.get("/api/v1/admin/stats")
    assert res.status_code == 401


def test_admin_stats_with_data(client, speaker):
    headers = _auth_header(client)
    res = client.get("/api/v1/admin/stats", headers=headers)
    assert res.status_code == 200
    data = res.json()
    assert data["speaker_count"] == 1
    assert "category_counts" in data
    assert "qc" in data


def test_public_csv_deprecated(client):
    res = client.get("/api/v1/export/recording-info.csv")
    assert res.status_code == 410


def test_admin_csv_export(client, speaker):
    headers = _auth_header(client)
    res = client.get("/api/v1/admin/export/recording-info.csv", headers=headers)
    assert res.status_code == 200
    assert "text/csv" in res.headers["content-type"]
    assert res.content.startswith(b"\xef\xbb\xbf")


def test_admin_export_count(client, speaker):
    headers = _auth_header(client)
    res = client.get("/api/v1/admin/export/count", headers=headers)
    assert res.status_code == 200
    data = res.json()
    assert data["total"] >= 0
    assert data["csv_limit"] == 100_000
    assert "csv_truncated" in data


def test_recording_audio_no_token(client, db, speaker, tmp_path, monkeypatch):
    record_dir = tmp_path / "record_data" / "positive" / "Hey_Eva" / "grp1"
    record_dir.mkdir(parents=True)
    wav_path = record_dir / "test.wav"
    wav_path.write_bytes(b"RIFF")

    rec = repo.insert_recording(
        db,
        speaker_id=speaker.id,
        group_id="grp1",
        category="positive",
        wake_word="Hey Eva",
        is_original=True,
        aug_type="orig",
        aug_params="",
        orig_path=str(wav_path.relative_to(tmp_path)),
        file_path=str(wav_path.relative_to(tmp_path)),
        duration=1.0,
        peak_dbfs=-6.0,
        rms_dbfs=-20.0,
        recorded_at=datetime.utcnow(),
    )
    db.commit()

    monkeypatch.setattr("app.core.config.PROJECT_ROOT", tmp_path)
    monkeypatch.setattr("app.core.config.RECORD_DATA_DIR", tmp_path / "record_data")

    res = client.get(f"/api/v1/admin/recordings/{rec.id}/audio")
    assert res.status_code == 401


def test_recording_audio_with_token(client, db, speaker, tmp_path, monkeypatch):
    record_dir = tmp_path / "record_data" / "positive" / "Hey_Eva" / "grp1"
    record_dir.mkdir(parents=True)
    wav_path = record_dir / "test.wav"
    wav_path.write_bytes(b"RIFFxxxx")

    rec = repo.insert_recording(
        db,
        speaker_id=speaker.id,
        group_id="grp1",
        category="positive",
        wake_word="Hey Eva",
        is_original=True,
        aug_type="orig",
        aug_params="",
        orig_path=str(wav_path.relative_to(tmp_path)),
        file_path=str(wav_path.relative_to(tmp_path)),
        duration=1.0,
        peak_dbfs=-6.0,
        rms_dbfs=-20.0,
        recorded_at=datetime.utcnow(),
    )
    db.commit()

    monkeypatch.setattr("app.core.config.PROJECT_ROOT", tmp_path)
    monkeypatch.setattr("app.core.config.RECORD_DATA_DIR", tmp_path / "record_data")

    headers = _auth_header(client)
    res = client.get(f"/api/v1/admin/recordings/{rec.id}/audio", headers=headers)
    assert res.status_code == 200
    assert res.content == b"RIFFxxxx"


def test_export_zip(client, db, speaker, tmp_path, monkeypatch):
    record_dir = tmp_path / "record_data" / "positive" / "Hey_Eva" / "grp1"
    record_dir.mkdir(parents=True)
    wav_path = record_dir / "orig.wav"
    wav_path.write_bytes(b"RIFFWAV")

    repo.insert_recording(
        db,
        speaker_id=speaker.id,
        group_id="grp1",
        category="positive",
        wake_word="Hey Eva",
        is_original=True,
        aug_type="orig",
        aug_params="",
        orig_path=str(wav_path.relative_to(tmp_path)),
        file_path=str(wav_path.relative_to(tmp_path)),
        duration=1.0,
        peak_dbfs=-6.0,
        rms_dbfs=-20.0,
        recorded_at=datetime.utcnow(),
    )
    db.commit()

    monkeypatch.setattr("app.core.config.PROJECT_ROOT", tmp_path)

    headers = _auth_header(client)
    res = client.get(
        "/api/v1/admin/export/recordings.zip?originals_only=true&include_csv=true",
        headers=headers,
    )
    assert res.status_code == 200
    assert res.headers["content-type"] == "application/zip"

    zf = zipfile.ZipFile(io.BytesIO(res.content))
    names = zf.namelist()
    assert any(n.endswith("orig.wav") for n in names)
    assert "recording_info.csv" in names


def test_admin_settings_round_trip(client, db):
    assert client.get("/api/v1/admin/settings").status_code == 401
    headers = _auth_header(client)
    assert db.get(SiteSettings, 1) is None
    assert client.get("/api/v1/admin/settings", headers=headers).json() == {
        "sample_rate": 16000,
        "channels": 1,
        "bit_depth": 16,
        "history_limit": 8,
    }

    saved = client.put(
        "/api/v1/admin/settings",
        headers=headers,
        json={"sample_rate": 8000, "channels": 2, "bit_depth": 24, "history_limit": 20},
    )
    assert saved.status_code == 200
    assert saved.json() == {
        "sample_rate": 8000,
        "channels": 2,
        "bit_depth": 24,
        "history_limit": 20,
    }
    assert client.get("/api/v1/admin/settings", headers=headers).json() == saved.json()
    row = db.get(SiteSettings, 1)
    assert (row.sample_rate, row.channels, row.bit_depth, row.history_limit) == (8000, 2, 24, 20)
    public = client.get("/api/v1/config").json()
    assert (public["sample_rate"], public["history_limit"]) == (8000, 20)


# --- task filter: a take is attributed through task_item_id, and a null one is in no task ---


def _task_with_item(db, make_config, title: str, *, repeats: int = 1, category: str = "positive"):
    task = repo.create_task(
        db,
        title=title,
        items=[repo.TaskItemSpec(category=category, text="Hello world", repeats=repeats)],
        config=make_config(category),
    )
    return task, repo.task_items(db, task.id)[0]


def _original(
    db,
    speaker_id: int,
    *,
    task_item_id: int | None,
    recorded_at: datetime,
):
    return repo.insert_recording(
        db,
        speaker_id=speaker_id,
        task_item_id=task_item_id,
        group_id=f"grp-{speaker_id}-{recorded_at.timestamp()}",
        category="positive",
        wake_word="Hello world",
        is_original=True,
        aug_type="orig",
        aug_params="",
        orig_path="record_data/probe.wav",
        file_path="record_data/probe.wav",
        duration=1.0,
        peak_dbfs=-6.0,
        rms_dbfs=-20.0,
        recorded_at=recorded_at,
    )


def test_stats_task_filter_excludes_unattributed_recordings(client, db, speaker, make_config):
    headers = _auth_header(client)
    task_a, item_a = _task_with_item(db, make_config, "Task A", repeats=2)
    task_b, item_b = _task_with_item(db, make_config, "Task B", repeats=5)
    _original(db, speaker.id, task_item_id=item_a.id, recorded_at=datetime(2026, 1, 1, 12, 0, 0))
    _original(db, speaker.id, task_item_id=item_b.id, recorded_at=datetime(2026, 1, 2, 12, 0, 0))
    _original(db, speaker.id, task_item_id=None, recorded_at=datetime(2026, 1, 3, 12, 0, 0))
    db.commit()

    every = client.get("/api/v1/admin/stats", headers=headers).json()
    a = client.get(f"/api/v1/admin/stats?task_id={task_a.id}", headers=headers).json()
    b = client.get(f"/api/v1/admin/stats?task_id={task_b.id}", headers=headers).json()

    assert every["original_count"] == 3
    assert every["category_counts"]["positive"] == 3
    assert every["qc"]["total_originals"] == 3

    assert a["original_count"] == 1
    assert b["original_count"] == 1
    assert a["category_counts"]["positive"] == 1
    assert b["category_counts"]["positive"] == 1
    assert a["qc"]["total_originals"] == 1
    assert b["qc"]["total_originals"] == 1
    assert every["original_count"] - a["original_count"] - b["original_count"] == 1

    assert a["completion"]["positive"]["target"] == 2
    assert b["completion"]["positive"]["target"] == 5
    assert a["top_speakers"] == [{"name": "Alice", "count": 1}]
    assert b["top_speakers"] == [{"name": "Alice", "count": 1}]
    assert every["top_speakers"] == [{"name": "Alice", "count": 3}]


def test_speakers_task_filter_excludes_unattributed_recordings(client, db, speaker, make_config):
    headers = _auth_header(client)
    task, item = _task_with_item(db, make_config, "Task A")
    _original(db, speaker.id, task_item_id=item.id, recorded_at=datetime(2026, 1, 1, 12, 0, 0))
    _original(db, speaker.id, task_item_id=None, recorded_at=datetime(2026, 2, 2, 12, 0, 0))
    legacy = repo.create_speaker(
        db, name="Legacy Speaker", gender="male", age="26~35", env="office", mic_dist="near"
    )
    _original(db, legacy.id, task_item_id=None, recorded_at=datetime(2026, 3, 3, 12, 0, 0))
    db.commit()

    every = client.get("/api/v1/admin/speakers?limit=100", headers=headers).json()
    scoped = client.get(f"/api/v1/admin/speakers?task_id={task.id}&limit=100", headers=headers).json()

    assert every["total"] == 2
    assert {s["name"] for s in every["items"]} == {"Alice", "Legacy Speaker"}

    assert scoped["total"] == 1
    assert [s["name"] for s in scoped["items"]] == ["Alice"]
    assert scoped["items"][0]["last_recorded_at"] == "2026-01-01T12:00:00"
    assert scoped["items"][0]["progress"] == {"positive": {"done": 1, "total": 1}}


def test_speaker_progress_is_scoped_to_the_named_task(client, db, speaker, make_config):
    headers = _auth_header(client)
    task_a, item_a = _task_with_item(db, make_config, "Task A", repeats=4)
    task_b, item_b = _task_with_item(db, make_config, "Task B", repeats=2)
    _original(db, speaker.id, task_item_id=item_a.id, recorded_at=datetime(2026, 1, 1, 12, 0, 0))
    _original(db, speaker.id, task_item_id=item_b.id, recorded_at=datetime(2026, 1, 2, 12, 0, 0))
    _original(db, speaker.id, task_item_id=item_b.id, recorded_at=datetime(2026, 1, 3, 12, 0, 0))
    db.commit()

    a = client.get(f"/api/v1/admin/speakers?task_id={task_a.id}", headers=headers).json()
    b = client.get(f"/api/v1/admin/speakers?task_id={task_b.id}", headers=headers).json()

    assert a["items"][0]["progress"] == {"positive": {"done": 1, "total": 4}}
    assert b["items"][0]["progress"] == {"positive": {"done": 2, "total": 2}}

