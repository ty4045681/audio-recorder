"""Admin API tests."""

from __future__ import annotations

import io
import zipfile
from datetime import datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import CONFIG_PATH
from app.core.settings import get_app_settings
from app.db.models import Base
from app.db import repository as repo
from app.db.session import get_db
from app.main import app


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
def client(db):
    def _override():
        yield db

    app.dependency_overrides[get_db] = _override
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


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


def test_config_put_invalid(client):
    headers = _auth_header(client)
    res = client.put(
        "/api/v1/admin/config/raw",
        headers=headers,
        json={"content": "not: valid: yaml: ["},
    )
    assert res.status_code == 400


def test_config_get_put(client, tmp_path, monkeypatch):
    cfg = tmp_path / "wake_words.yaml"
    original = CONFIG_PATH.read_text(encoding="utf-8")
    cfg.write_text(original, encoding="utf-8")
    backup_dir = tmp_path / "backups"
    monkeypatch.setattr("app.api.v1.admin.config.CONFIG_PATH", cfg)
    monkeypatch.setattr("app.api.v1.admin.config.BACKUP_DIR", backup_dir)

    headers = _auth_header(client)
    res = client.get("/api/v1/admin/config/raw", headers=headers)
    assert res.status_code == 200
    assert "categories" in res.json()["content"]

    res2 = client.put(
        "/api/v1/admin/config/raw",
        headers=headers,
        json={"content": original},
    )
    assert res2.status_code == 200
    assert backup_dir.exists()
