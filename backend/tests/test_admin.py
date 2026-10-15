"""Admin API tests."""

from __future__ import annotations

import io
import zipfile
from datetime import datetime

from fastapi.testclient import TestClient

from app.core.settings import get_app_settings
from app.db import repository as repo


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


def test_admin_settings_round_trip(client):
    assert client.get("/api/v1/admin/settings").status_code == 401
    headers = _auth_header(client)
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
    public = client.get("/api/v1/config").json()
    assert (public["sample_rate"], public["history_limit"]) == (8000, 20)
