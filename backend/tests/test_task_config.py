"""The configuration a task carries: round trip, rejection, judgement, seed."""

from __future__ import annotations

import io
import os
import re
import sqlite3
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from app.core import config as app_config
from app.core.settings import get_app_settings
from app.db import repository as repo
from app.db.models import Base, RecordingTask, SiteSettings
from app.db.session import migrate_schema
from app.schemas.config import CATEGORY_IDS, QualityConfig, TaskConfig
from app.services import recording as recording_svc
from app.services import tasks as tasks_svc

FREE = "free_speech"
TAKE_SECONDS = 3.5

DEPLOYED_TASK_DDL = """
CREATE TABLE recording_tasks (
	id INTEGER NOT NULL,
	title VARCHAR(256) NOT NULL,
	status VARCHAR(16) NOT NULL,
	created_at DATETIME NOT NULL,
	published_at DATETIME,
	PRIMARY KEY (id)
);
CREATE TABLE recording_task_items (
	id INTEGER NOT NULL,
	task_id INTEGER NOT NULL,
	position INTEGER NOT NULL,
	category VARCHAR(64) NOT NULL,
	text TEXT NOT NULL,
	repeats INTEGER NOT NULL,
	sample_audio VARCHAR(512),
	PRIMARY KEY (id),
	UNIQUE (task_id, position),
	FOREIGN KEY(task_id) REFERENCES recording_tasks (id) ON DELETE CASCADE
);
"""


def _auth(client: TestClient) -> dict[str, str]:
    res = client.post(
        "/api/v1/admin/login", json={"password": get_app_settings().admin_password}
    )
    assert res.status_code == 200
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def _body(title: str, items: list[dict], config: TaskConfig) -> dict:
    return {"title": title, "items": items, "config": config.model_dump(mode="json")}


def _publish(
    client: TestClient, headers: dict[str, str], title: str, items: list[dict], config: TaskConfig
) -> dict:
    res = client.post("/api/v1/admin/tasks", headers=headers, json=_body(title, items, config))
    assert res.status_code == 201, res.text
    task = res.json()
    res = client.post(f"/api/v1/admin/tasks/{task['id']}/publish", headers=headers)
    assert res.status_code == 200, res.text
    return res.json()


def _with_category(config: TaskConfig, category: str, **updates) -> TaskConfig:
    edited = config.categories[category].model_copy(update=updates)
    return config.model_copy(update={"categories": {**config.categories, category: edited}})


def _tone_wav(duration: float = TAKE_SECONDS, amp: float = 0.3) -> bytes:
    sr = 16000
    t = np.linspace(0, duration, int(sr * duration), endpoint=False)
    y = (amp * np.sin(2 * np.pi * 220.0 * t)).astype(np.float32)
    buf = io.BytesIO()
    sf.write(buf, y, sr, format="WAV", subtype="PCM_16")
    return buf.getvalue()


def _session(client: TestClient) -> dict:
    res = client.post(
        "/api/v1/sessions",
        json={
            "name": "Alice",
            "gender": "female",
            "age": "26~35",
            "env": "办公室",
            "mic_dist": "中 (15-25cm)",
        },
    )
    assert res.status_code == 200, res.text
    return res.json()


def _submit(
    client: TestClient,
    session_id: int,
    *,
    task_item_id: int,
    text: str,
    category: str = FREE,
    audio: bytes | None = None,
):
    return client.post(
        f"/api/v1/sessions/{session_id}/recordings",
        data={"category": category, "wake_word": text, "task_item_id": str(task_item_id)},
        files={"audio": ("take.wav", audio or _tone_wav(), "audio/wav")},
    )


def test_a_config_round_trips_through_create_update_and_publish(client, make_config):
    headers = _auth(client)
    items = [{"category": "positive", "text": "Hey Eva", "repeats": 2}]
    created = make_config("positive")

    res = client.post(
        "/api/v1/admin/tasks", headers=headers, json=_body("Round trip", items, created)
    )
    assert res.status_code == 201, res.text
    task_id = res.json()["id"]
    assert res.json()["config"] == created.model_dump(mode="json")
    assert res.json()["config"]["volume_db"] == [6.0, -6.0, -12.0, 12.0]
    assert res.json()["config"]["categories"]["positive"]["duration_max"] == 3.5

    edited = _with_category(
        created,
        "positive",
        duration_min=0.7,
        duration_max=2.5,
        librosa=["volume"],
        audio_aug={"volume_gain": [{"gain_db": -3.0}]},
    ).model_copy(
        update={
            "quality": QualityConfig(
                min_peak_dbfs=-25.0,
                max_peak_dbfs=-2.0,
                min_rms_dbfs=-50.0,
                min_nonsilent_ratio=0.35,
            )
        }
    )
    res = client.put(
        f"/api/v1/admin/tasks/{task_id}", headers=headers, json=_body("Round trip", items, edited)
    )
    assert res.status_code == 200, res.text
    assert res.json()["config"] == edited.model_dump(mode="json")
    assert res.json()["config"]["categories"]["positive"]["audio_aug"] == {
        "volume_gain": [{"gain_db": -3.0}]
    }

    published = client.post(f"/api/v1/admin/tasks/{task_id}/publish", headers=headers)
    assert published.status_code == 200
    assert published.json()["config"] == edited.model_dump(mode="json")
    stored = client.get(f"/api/v1/admin/tasks/{task_id}", headers=headers).json()["config"]
    assert stored == edited.model_dump(mode="json")
    assert stored["quality"]["min_nonsilent_ratio"] == 0.35
    assert stored["categories"]["positive"]["duration_min"] == 0.7

    assert (
        client.put(
            f"/api/v1/admin/tasks/{task_id}",
            headers=headers,
            json=_body("Round trip", items, created),
        ).status_code
        == 409
    )


def test_a_config_the_registry_cannot_run_is_rejected(client, make_config):
    headers = _auth(client)
    items = [{"category": "positive", "text": "Hey Eva", "repeats": 1}]
    seed = make_config("positive")

    unknown_method = _with_category(seed, "positive", audio_aug={"warp_time": [{"rate": 1.0}]})
    res = client.post(
        "/api/v1/admin/tasks", headers=headers, json=_body("X", items, unknown_method)
    )
    assert res.status_code == 422
    assert res.json() == {"detail": "unknown_aug_method"}

    bad_params = _with_category(seed, "positive", audio_aug={"noise_mix": [{"snr_db": 99.0}]})
    res = client.post("/api/v1/admin/tasks", headers=headers, json=_body("X", items, bad_params))
    assert res.status_code == 422
    assert res.json() == {"detail": "invalid_aug_params"}

    recipe_reference = _with_category(
        seed, "positive", audio_aug={"subband_eq": [{"recipe": "subband_eq_v1.yaml"}]}
    )
    res = client.post(
        "/api/v1/admin/tasks", headers=headers, json=_body("X", items, recipe_reference)
    )
    assert res.status_code == 422
    assert res.json() == {"detail": "recipe_not_allowed"}


def test_a_config_with_an_impossible_range_is_rejected(client, make_config):
    headers = _auth(client)
    items = [{"category": "positive", "text": "Hey Eva", "repeats": 1}]
    seed = make_config("positive")

    bad_duration = _with_category(seed, "positive", duration_min=2.0, duration_max=1.0)
    res = client.post(
        "/api/v1/admin/tasks", headers=headers, json=_body("X", items, bad_duration)
    )
    assert res.status_code == 422
    assert res.json() == {"detail": "invalid_duration_range"}

    bad_quality = seed.model_copy(
        update={
            "quality": QualityConfig(
                min_peak_dbfs=-50.0,
                max_peak_dbfs=-0.1,
                min_rms_dbfs=-45.0,
                min_nonsilent_ratio=0.2,
            )
        }
    )
    res = client.post("/api/v1/admin/tasks", headers=headers, json=_body("X", items, bad_quality))
    assert res.status_code == 422
    assert res.json() == {"detail": "invalid_quality_thresholds"}

    unmapped_category = make_config("positive", "incomplete")
    res = client.post(
        "/api/v1/admin/tasks", headers=headers, json=_body("X", items, unmapped_category)
    )
    assert res.status_code == 422
    assert res.json() == {"detail": "category_config_mismatch"}


def test_a_category_with_augment_false_writes_no_augmented_files(
    client, make_config, tmp_path, monkeypatch
):
    record_dir = tmp_path / "record_data"
    monkeypatch.setattr(recording_svc, "RECORD_DATA_DIR", record_dir)
    monkeypatch.setattr(recording_svc, "PROJECT_ROOT", tmp_path)

    config = make_config(FREE)
    assert config.categories[FREE].augment is False
    assert config.categories[FREE].librosa == []
    assert config.categories[FREE].audio_aug == {}

    headers = _auth(client)
    task = _publish(
        client,
        headers,
        "No augmentation",
        [{"category": FREE, "text": "Line", "repeats": 1}],
        config,
    )
    session_id = _session(client)["session_id"]
    res = _submit(client, session_id, task_item_id=task["items"][0]["id"], text="Line")
    assert res.status_code == 200, res.text
    assert res.json()["success"] is True
    assert res.json()["aug_count"] == 0
    assert sorted(p.name for p in record_dir.rglob("*.wav")) == [
        f"orig__free__Alice_female_26_35__{res.json()['group_id']}.wav"
    ]


def test_two_tasks_judge_the_same_audio_by_their_own_thresholds(client, make_config):
    headers = _auth(client)
    take = _tone_wav()
    lenient = make_config(
        FREE,
        quality=QualityConfig(
            min_peak_dbfs=-30.0,
            max_peak_dbfs=-0.1,
            min_rms_dbfs=-45.0,
            min_nonsilent_ratio=0.2,
        ),
    )
    strict = make_config(
        FREE,
        quality=QualityConfig(
            min_peak_dbfs=-30.0,
            max_peak_dbfs=-20.0,
            min_rms_dbfs=-45.0,
            min_nonsilent_ratio=0.2,
        ),
    )
    session_id = _session(client)["session_id"]

    first = _publish(
        client, headers, "Lenient", [{"category": FREE, "text": "Line", "repeats": 1}], lenient
    )
    accepted = _submit(
        client, session_id, task_item_id=first["items"][0]["id"], text="Line", audio=take
    )
    assert accepted.json()["success"] is True
    assert accepted.json()["aug_count"] == 0

    second = _publish(
        client, headers, "Strict", [{"category": FREE, "text": "Line", "repeats": 1}], strict
    )
    rejected = _submit(
        client, session_id, task_item_id=second["items"][0]["id"], text="Line", audio=take
    )
    assert rejected.json()["success"] is False
    assert rejected.json()["code"] == "record.error.qc_failed"
    assert [issue["code"] for issue in rejected.json()["errors"]] == ["qc.clipping"]
    assert rejected.json()["errors"][0]["params"] == {
        "peak": pytest.approx(-10.46, abs=0.05),
        "max": -20.0,
    }
    assert client.get(f"/api/v1/sessions/{session_id}/progress").json() == {
        "categories": {FREE: {"done": 0, "total": 1}}
    }


def test_the_seed_transcribes_every_yaml_key_into_the_task_config(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'app.db'}")
    Base.metadata.create_all(bind=engine)

    assert tasks_svc.seed_published_task(engine) == 0
    with Session(engine) as db:
        task = db.scalars(select(RecordingTask)).one()
        assert (task.status, task.config_version) == ("published", 1)
        assert task.config == {
            "volume_db": [6.0, -6.0, -12.0, 12.0],
            "pitch_semitones": [-2, 0, 2],
            "speed": [0.85, 1.0, 1.15, 1.25],
            "clip_after_volume": True,
            "quality": {
                "min_peak_dbfs": -20.0,
                "max_peak_dbfs": -0.1,
                "min_rms_dbfs": -45.0,
                "min_nonsilent_ratio": 0.2,
            },
            "categories": {
                "positive": {
                    "duration_min": 0.5,
                    "duration_max": 3.5,
                    "augment": True,
                    "librosa": ["volume", "pitch", "speed"],
                    "audio_aug": {
                        "volume_gain": [{"gain_db": 6}],
                        "speed_change": [{"speed_factor": 1.1}],
                        "noise_mix": [{"snr_db": 15, "seed": 0}, {"snr_db": 10, "seed": 1}],
                        "subband_eq": [{"low_min_gain_db": -3.0, "high_min_gain_db": -5.0, "seed": 0}],
                        "band_limit": [{"mode": "freq", "cutoff_hz": 4000, "filter_order": 6}],
                        "narrowband": [{"target_sample_rate": 8000}],
                        "spectral_mask": [{"seed": 0}],
                        "amp_distortion": [
                            {"distortion_type": "gain_db", "gain_db": 3.0, "rate": 0.25, "seed": 0}
                        ],
                        "signal_mimic": [
                            {
                                "subband_probability": 0.6,
                                "mute_probability": 0.0,
                                "band_limit_probability": 0.0,
                                "spectral_mask_probability": 0.0,
                                "narrowband_probability": 0.0,
                                "seed": 1,
                            }
                        ],
                    },
                },
                "near_negative": {
                    "duration_min": 0.5,
                    "duration_max": 3.5,
                    "augment": True,
                    "librosa": ["volume"],
                    "audio_aug": {"noise_mix": [{"snr_db": 20, "seed": 0}]},
                },
                "incomplete": {
                    "duration_min": 0.3,
                    "duration_max": 1.8,
                    "augment": True,
                    "librosa": ["volume"],
                    "audio_aug": {"narrowband": [{"target_sample_rate": 8000}]},
                },
                "free_speech": {
                    "duration_min": 3.0,
                    "duration_max": 8.0,
                    "augment": False,
                    "librosa": [],
                    "audio_aug": {},
                },
                # The three skeletons the admin fills in later: seeded with a duration range and
                # volume-only augmentation, and no items until a task names them.
                "explicit": {
                    "duration_min": 0.5,
                    "duration_max": 3.5,
                    "augment": True,
                    "librosa": ["volume"],
                    "audio_aug": {},
                },
                "vague": {
                    "duration_min": 0.5,
                    "duration_max": 3.5,
                    "augment": True,
                    "librosa": ["volume"],
                    "audio_aug": {},
                },
                "dialect": {
                    "duration_min": 0.5,
                    "duration_max": 3.5,
                    "augment": True,
                    "librosa": ["volume"],
                    "audio_aug": {},
                },
            },
        }
        assert sorted(task.config["categories"]["positive"]) == [
            "audio_aug",
            "augment",
            "duration_max",
            "duration_min",
            "librosa",
        ]

        settings = db.get(SiteSettings, 1)
        assert (
            settings.sample_rate,
            settings.channels,
            settings.bit_depth,
            settings.history_limit,
        ) == (16000, 1, 16, 8)

        assert [(i.category, i.repeats) for i in repo.task_items(db, task.id)] == [
            ("positive", 5),
            ("near_negative", 1),
            ("near_negative", 1),
            ("near_negative", 1),
            ("near_negative", 1),
            ("near_negative", 1),
            ("incomplete", 1),
            ("incomplete", 1),
            ("incomplete", 1),
            ("free_speech", 2),
        ]

    assert tasks_svc.seed_published_task(engine) == 0
    with Session(engine) as db:
        assert db.scalar(select(RecordingTask)).config == task.config
        assert db.scalar(select(SiteSettings)).history_limit == 8


def test_the_migration_and_seed_config_a_task_that_predates_the_column(tmp_path):
    db_path = tmp_path / "app.db"
    raw = sqlite3.connect(db_path)
    raw.executescript(DEPLOYED_TASK_DDL)
    raw.execute(
        "INSERT INTO recording_tasks (id,title,status,created_at,published_at)"
        " VALUES (1,'Default task','published','2026-01-01 00:00:00','2026-01-01 00:00:00')"
    )
    raw.execute(
        "INSERT INTO recording_task_items (id,task_id,position,category,text,repeats,sample_audio)"
        " VALUES (7,1,0,'positive','Hey Eva',3,NULL)"
    )
    raw.commit()
    raw.close()

    engine = create_engine(f"sqlite:///{db_path}")
    Base.metadata.create_all(bind=engine)
    with engine.connect() as conn:
        columns = [row[1] for row in conn.exec_driver_sql("PRAGMA table_info(recording_tasks)")]
    assert "config" not in columns

    migrate_schema(engine)
    migrate_schema(engine)
    with Session(engine) as db:
        task = db.get(RecordingTask, 1)
        assert task.config == {}
        assert task.config_version == 1

    assert tasks_svc.seed_published_task(engine) == 0
    with Session(engine) as db:
        task = db.get(RecordingTask, 1)
        assert (task.title, task.status) == ("Default task", "published")
        assert task.config["volume_db"] == [6.0, -6.0, -12.0, 12.0]
        assert task.config["categories"]["positive"]["audio_aug"]["volume_gain"] == [{"gain_db": 6}]
        assert [(i.id, i.text, i.repeats) for i in repo.task_items(db, task.id)] == [
            (7, "Hey Eva", 3)
        ]
        assert db.get(SiteSettings, 1).history_limit == 8
        seeded = task.config

    assert tasks_svc.seed_published_task(engine) == 0
    with Session(engine) as db:
        assert db.get(RecordingTask, 1).config == seeded
        assert db.scalar(select(func.count()).select_from(SiteSettings)) == 1


FRONTEND_CATEGORIES = (
    Path(__file__).resolve().parents[2] / "frontend" / "src" / "lib" / "categories.ts"
)


@pytest.mark.skipif(
    not FRONTEND_CATEGORIES.is_file(), reason="the frontend sources are not part of an image build"
)
def test_the_frontend_category_list_matches_the_backend():
    """Each side keeps the list; a category added to one alone would go missing in the other."""
    source = FRONTEND_CATEGORIES.read_text(encoding="utf-8")
    listed = re.findall(r"'([a-z_]+)'", source.split("] as const", 1)[0])
    assert listed == list(CATEGORY_IDS)


def test_a_module_import_in_a_yaml_free_tree_finds_the_root(tmp_path):
    core = tmp_path / "backend" / "app" / "core"
    core.mkdir(parents=True)
    assert list(tmp_path.rglob("wake_words.yaml")) == []
    (core / "config.py").write_text(
        Path(app_config.__file__).read_text(encoding="utf-8"), encoding="utf-8"
    )

    env = {key: value for key, value in os.environ.items() if key != app_config.ENV_ROOT}
    out = subprocess.run(
        [sys.executable, "-c", "import config; print(config.PROJECT_ROOT)"],
        cwd=core,
        capture_output=True,
        text=True,
        env=env,
        check=True,
    )
    assert out.stdout.strip() == str(tmp_path.resolve())


def test_the_project_root_covers_the_container_layout(tmp_path):
    """The image copies the package to /app/app, one level shallower than a source checkout."""
    core = tmp_path / "app" / "core"
    core.mkdir(parents=True)
    target = core / "config.py"
    target.write_text(Path(app_config.__file__).read_text(encoding="utf-8"), encoding="utf-8")
    script = (
        "import importlib.util, sys;"
        f"spec = importlib.util.spec_from_file_location('probe', r'{target}');"
        "module = importlib.util.module_from_spec(spec);"
        "sys.modules['probe'] = module;"
        "spec.loader.exec_module(module);"
        "print(module.PROJECT_ROOT)"
    )
    out = subprocess.run(
        [sys.executable, "-c", script],
        capture_output=True,
        text=True,
        env={**os.environ, "AUDIO_RECORDER_ROOT": ""},
        check=True,
    )
    assert out.stdout.strip() == str(tmp_path.resolve())


def test_the_project_root_honours_the_environment_override(tmp_path):
    assert (
        app_config.project_root(Path("/nonexistent/backend/app/core"), str(tmp_path))
        == tmp_path.resolve()
    )


def test_the_real_paths_are_anchored_to_the_module_path():
    root = Path(__file__).resolve().parents[2]
    assert app_config.PROJECT_ROOT == root
    assert app_config.DATA_DIR == root / "data"
    assert app_config.DB_PATH == root / "data" / "app.db"
    assert app_config.CONFIG_PATH == root / "config" / "wake_words.yaml"


def test_a_submit_without_a_task_item_answers_422(client):
    session_id = _session(client)["session_id"]
    res = client.post(
        f"/api/v1/sessions/{session_id}/recordings",
        data={"category": FREE, "wake_word": "Line"},
        files={"audio": ("take.wav", _tone_wav(), "audio/wav")},
    )
    assert res.status_code == 422
    assert res.json() == {"detail": "task_item_required"}
