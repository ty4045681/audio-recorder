from __future__ import annotations

import io
import sqlite3
import zipfile
from datetime import datetime

import numpy as np
import pytest
import soundfile as sf
import yaml
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import Session

from app.core.config import CONFIG_PATH
from app.core.settings import get_app_settings
from app.db import repository as repo
from app.db.models import (
    Base,
    Recording,
    RecordingTask,
    RecordingTaskItem,
    SiteSettings,
    Speaker,
    TASK_PUBLISHED,
)
from app.db.session import migrate_schema
from app.services import recording as recording_svc
from app.services import tasks as tasks_svc

FREE = "free_speech"
TAKE_SECONDS = 3.5

OLD_SHAPE_DDL = """
CREATE TABLE recordings (
	id INTEGER NOT NULL,
	speaker_id INTEGER NOT NULL,
	group_id VARCHAR(64) NOT NULL,
	category VARCHAR(64) NOT NULL,
	wake_word TEXT NOT NULL,
	is_original BOOLEAN NOT NULL,
	aug_type VARCHAR(128) NOT NULL,
	aug_params VARCHAR(256) NOT NULL,
	orig_path TEXT NOT NULL,
	file_path TEXT NOT NULL,
	duration FLOAT NOT NULL,
	peak_dbfs FLOAT NOT NULL,
	rms_dbfs FLOAT NOT NULL,
	recorded_at DATETIME NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(speaker_id) REFERENCES speakers (id)
);
CREATE TABLE sessions (
	id INTEGER NOT NULL,
	speaker_id INTEGER NOT NULL,
	created_at DATETIME NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(speaker_id) REFERENCES speakers (id)
);
CREATE TABLE speakers (
	id INTEGER NOT NULL,
	name VARCHAR(128) NOT NULL,
	gender VARCHAR(32) NOT NULL,
	age VARCHAR(32) NOT NULL,
	env VARCHAR(64) NOT NULL,
	mic_dist VARCHAR(64) NOT NULL,
	created_at DATETIME NOT NULL,
	PRIMARY KEY (id)
);
"""


def _auth(client: TestClient) -> dict[str, str]:
    res = client.post(
        "/api/v1/admin/login", json={"password": get_app_settings().admin_password}
    )
    assert res.status_code == 200
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def _body(title: str, items: list[dict], config) -> dict:
    return {"title": title, "items": items, "config": config.model_dump(mode="json")}


def _publish(
    client: TestClient, headers: dict[str, str], title: str, items: list[dict], config
) -> dict:
    res = client.post("/api/v1/admin/tasks", headers=headers, json=_body(title, items, config))
    assert res.status_code == 201, res.text
    task = res.json()
    res = client.post(f"/api/v1/admin/tasks/{task['id']}/publish", headers=headers)
    assert res.status_code == 200, res.text
    return res.json()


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
    duration: float = TAKE_SECONDS,
    audio: bytes | None = None,
):
    return client.post(
        f"/api/v1/sessions/{session_id}/recordings",
        data={
            "category": category,
            "wake_word": text,
            "task_item_id": str(task_item_id),
        },
        files={"audio": ("take.wav", audio or _tone_wav(duration), "audio/wav")},
    )


def _next(client: TestClient, session_id: int, after: int | None = None) -> dict:
    url = f"/api/v1/sessions/{session_id}/next"
    if after is not None:
        url += f"?after={after}"
    res = client.get(url)
    assert res.status_code == 200, res.text
    return res.json()


def test_draft_then_publish_shows_up_as_the_active_task(client, make_config):
    headers = _auth(client)
    assert client.get("/api/v1/task/active").status_code == 204
    config = make_config("positive")

    res = client.post(
        "/api/v1/admin/tasks",
        headers=headers,
        json=_body(
            "Arabic set A",
            [
                {
                    "category": "positive",
                    "text": "مرحبا بالعالم",
                    "repeats": 3,
                    "sample_audio": "samples/eva.wav",
                }
            ],
            config,
        ),
    )
    assert res.status_code == 201
    draft = res.json()
    item_id = draft["items"][0]["id"]
    assert draft == {
        "id": draft["id"],
        "title": "Arabic set A",
        "status": "draft",
        "created_at": draft["created_at"],
        "published_at": None,
        "item_count": 1,
        "total_repeats": 3,
        "completed_repeats": 0,
        "config": config.model_dump(mode="json"),
        "items": [
            {
                "id": item_id,
                "position": 0,
                "category": "positive",
                "text": "مرحبا بالعالم",
                "repeats": 3,
                "sample_audio": "samples/eva.wav",
            }
        ],
    }
    assert client.get("/api/v1/task/active").status_code == 204

    res = client.post(f"/api/v1/admin/tasks/{draft['id']}/publish", headers=headers)
    assert res.status_code == 200
    published = res.json()
    assert published["status"] == "published"
    assert published["published_at"] is not None

    active = client.get("/api/v1/task/active")
    assert active.status_code == 200
    assert active.json() == {
        "id": draft["id"],
        "title": "Arabic set A",
        "items": [
            {
                "id": item_id,
                "position": 0,
                "category": "positive",
                "text": "مرحبا بالعالم",
                "repeats": 3,
            }
        ],
    }


def test_second_publish_archives_the_first_and_leaves_one_published(client, db, make_config):
    headers = _auth(client)
    first = _publish(
        client,
        headers,
        "First",
        [{"category": "positive", "text": "Hey Eva", "repeats": 1}],
        make_config("positive"),
    )
    second = _publish(
        client,
        headers,
        "Second",
        [{"category": "incomplete", "text": "Hey", "repeats": 2}],
        make_config("incomplete"),
    )

    archived = client.get(f"/api/v1/admin/tasks/{first['id']}", headers=headers).json()
    assert archived["status"] == "archived"
    assert archived["published_at"] is not None

    listed = client.get("/api/v1/admin/tasks", headers=headers).json()["items"]
    assert [(t["id"], t["status"]) for t in listed] == [
        (second["id"], "published"),
        (first["id"], "archived"),
    ]

    published_rows = db.scalar(
        select(func.count()).select_from(RecordingTask).where(RecordingTask.status == "published")
    )
    assert published_rows == 1
    assert client.get("/api/v1/task/active").json()["id"] == second["id"]

    db.add(
        RecordingTask(
            title="Sneak", status=TASK_PUBLISHED, published_at=datetime.utcnow()
        )
    )
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()


def test_republish_and_mutation_of_a_published_task_are_rejected(client, make_config):
    headers = _auth(client)
    task = _publish(
        client,
        headers,
        "Frozen",
        [{"category": "positive", "text": "Hey Eva", "repeats": 1}],
        make_config("positive"),
    )

    assert client.post(f"/api/v1/admin/tasks/{task['id']}/publish", headers=headers).json() == {
        "detail": "task_not_draft"
    }
    assert (
        client.post(f"/api/v1/admin/tasks/{task['id']}/publish", headers=headers).status_code == 409
    )
    put = client.put(
        f"/api/v1/admin/tasks/{task['id']}",
        headers=headers,
        json=_body(
            "Edited", [{"category": "positive", "text": "x", "repeats": 1}], make_config("positive")
        ),
    )
    assert put.status_code == 409
    assert put.json() == {"detail": "task_not_draft"}
    delete = client.delete(f"/api/v1/admin/tasks/{task['id']}", headers=headers)
    assert delete.status_code == 409
    assert delete.json() == {"detail": "task_not_draft"}

    assert client.get("/api/v1/admin/tasks/999", headers=headers).json() == {
        "detail": "task_not_found"
    }
    assert client.get("/api/v1/admin/tasks").status_code == 401

    draft = client.post(
        "/api/v1/admin/tasks",
        headers=headers,
        json=_body(
            "D", [{"category": "positive", "text": "a", "repeats": 1}], make_config("positive")
        ),
    ).json()
    edited = client.put(
        f"/api/v1/admin/tasks/{draft['id']}",
        headers=headers,
        json=_body(
            "D2",
            [
                {"category": "incomplete", "text": "Hey", "repeats": 4},
                {"category": "incomplete", "text": "Eva", "repeats": 2},
            ],
            make_config("incomplete"),
        ),
    )
    assert edited.status_code == 200
    assert edited.json()["title"] == "D2"
    assert [i["position"] for i in edited.json()["items"]] == [0, 1]
    assert [i["text"] for i in edited.json()["items"]] == ["Hey", "Eva"]
    assert edited.json()["total_repeats"] == 6
    assert client.delete(f"/api/v1/admin/tasks/{draft['id']}", headers=headers).status_code == 204

    unknown = client.post(
        "/api/v1/admin/tasks",
        headers=headers,
        json=_body(
            "X", [{"category": "brand_new", "text": "a", "repeats": 1}], make_config("positive")
        ),
    )
    assert unknown.status_code == 422
    assert unknown.json() == {"detail": "unknown_category"}


def test_next_walks_items_in_position_order_for_exactly_their_repeats(client, make_config):
    headers = _auth(client)
    task = _publish(
        client,
        headers,
        "Order",
        [
            {"category": FREE, "text": "Line one", "repeats": 2},
            {"category": FREE, "text": "Line two", "repeats": 1},
        ],
        make_config(FREE),
    )
    first_id, second_id = (item["id"] for item in task["items"])
    session = _session(client)
    session_id = session["session_id"]

    assert _next(client, session_id) == {
        "task_item_id": first_id,
        "task_title": "Order",
        "category": FREE,
        "text": "Line one",
        "repeats": 2,
        "done": 0,
        "sample_audio_url": None,
        "completed": False,
        "complete_reason": None,
    }
    assert client.get(f"/api/v1/sessions/{session_id}/progress").json() == {
        "categories": {FREE: {"done": 0, "total": 3}}
    }

    first_take = _submit(client, session_id, task_item_id=first_id, text="Line one")
    assert first_take.status_code == 200
    assert first_take.json()["success"] is True
    assert _next(client, session_id)["done"] == 1
    assert _next(client, session_id)["task_item_id"] == first_id

    _submit(client, session_id, task_item_id=first_id, text="Line one")
    third = _next(client, session_id)
    assert third["task_item_id"] == second_id
    assert third["text"] == "Line two"
    assert third["done"] == 0
    assert third["repeats"] == 1

    _submit(client, session_id, task_item_id=second_id, text="Line two")
    assert _next(client, session_id) == {
        "task_item_id": None,
        "task_title": "Order",
        "category": None,
        "text": "",
        "repeats": 0,
        "done": 0,
        "sample_audio_url": None,
        "completed": True,
        "complete_reason": "task_complete",
    }
    assert client.get(f"/api/v1/sessions/{session_id}/progress").json() == {
        "categories": {FREE: {"done": 3, "total": 3}}
    }
    detail = client.get(f"/api/v1/admin/tasks/{task['id']}", headers=headers).json()
    assert (detail["item_count"], detail["total_repeats"], detail["completed_repeats"]) == (2, 3, 3)

    _submit(client, session_id, task_item_id=first_id, text="Line one")
    clamped = client.get(f"/api/v1/admin/tasks/{task['id']}", headers=headers).json()
    assert clamped["completed_repeats"] == 3


def test_next_after_skips_forward_and_wraps(client, make_config):
    headers = _auth(client)
    task = _publish(
        client,
        headers,
        "Skip",
        [
            {"category": FREE, "text": "One", "repeats": 1},
            {"category": FREE, "text": "Two", "repeats": 1},
            {"category": FREE, "text": "Three", "repeats": 1},
        ],
        make_config(FREE),
    )
    one, two, three = (item["id"] for item in task["items"])
    session_id = _session(client)["session_id"]

    assert _next(client, session_id)["task_item_id"] == one
    assert _next(client, session_id, after=one)["task_item_id"] == two
    assert _next(client, session_id, after=two)["task_item_id"] == three
    assert _next(client, session_id, after=three)["task_item_id"] == one
    assert _next(client, session_id, after=999999)["task_item_id"] == one


def test_an_unknown_authored_category_does_not_break_the_submit(client, db, make_config):
    task = repo.create_task(
        db,
        title="Authored elsewhere",
        items=[repo.TaskItemSpec(category="brand_new", text="Say something", repeats=1)],
        config=make_config("positive"),
    )
    task.status = TASK_PUBLISHED
    task.published_at = datetime.utcnow()
    db.commit()
    item_id = repo.task_items(db, task.id)[0].id
    session = _session(client)
    session_id = session["session_id"]

    assert _next(client, session_id)["category"] == "brand_new"

    res = _submit(
        client,
        session_id,
        task_item_id=item_id,
        text="Say something",
        category="brand_new",
        duration=1.2,
    )
    assert res.status_code == 200
    assert res.json()["success"] is True
    assert repo.task_item_original_counts(db, task_id=task.id) == [
        (item_id, session["speaker_id"], 1)
    ]

    finished = _next(client, session_id)
    assert finished["task_item_id"] is None
    assert finished["complete_reason"] == "task_complete"


def test_a_draft_item_cannot_receive_a_take(client, db, make_config):
    headers = _auth(client)
    draft = client.post(
        "/api/v1/admin/tasks",
        headers=headers,
        json=_body("Scratch", [{"category": FREE, "text": "Line", "repeats": 1}], make_config(FREE)),
    ).json()
    item_id = draft["items"][0]["id"]
    session_id = _session(client)["session_id"]

    res = _submit(client, session_id, task_item_id=item_id, text="Line")
    assert res.status_code == 422
    assert res.json() == {"detail": "task_item_not_found"}
    assert repo.task_item_original_counts(db) == []


def test_augmented_rows_inherit_the_task_item_id(client, db, make_config):
    headers = _auth(client)
    task = _publish(
        client,
        headers,
        "Augmented",
        [{"category": "near_negative", "text": "Hey Ava", "repeats": 1}],
        make_config("near_negative"),
    )
    item_id = task["items"][0]["id"]
    session_id = _session(client)["session_id"]

    res = _submit(
        client, session_id, task_item_id=item_id, text="Hey Ava", category="near_negative", duration=1.2
    )
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True
    assert body["aug_count"] == 5

    rows = db.scalars(select(Recording).where(Recording.group_id == body["group_id"])).all()
    assert len(rows) == 6
    assert {row.task_item_id for row in rows} == {item_id}
    assert sum(1 for row in rows if row.is_original) == 1


def test_the_pronunciation_categories_record_under_their_own_prompt(
    client, db, tmp_path, monkeypatch, make_config
):
    """Explicit / vague / dialect are ordinary categories: publish, hand out, file under the prompt."""
    record_dir = tmp_path / "record_data"
    monkeypatch.setattr(recording_svc, "RECORD_DATA_DIR", record_dir)
    monkeypatch.setattr(recording_svc, "PROJECT_ROOT", tmp_path)
    headers = _auth(client)
    task = _publish(
        client,
        headers,
        "Accents",
        [
            {"category": "explicit", "text": "Hey Eva", "repeats": 1},
            {"category": "vague", "text": "Hey Eva", "repeats": 1},
            {"category": "dialect", "text": "Hey Eva", "repeats": 1},
        ],
        make_config("explicit", "vague", "dialect"),
    )
    session_id = _session(client)["session_id"]

    assert _next(client, session_id)["category"] == "explicit"

    for item in task["items"]:
        res = _submit(
            client,
            session_id,
            task_item_id=item["id"],
            text="Hey Eva",
            category=item["category"],
            duration=1.2,
        )
        assert res.status_code == 200, res.text
        assert res.json()["success"] is True
        assert res.json()["aug_count"] == 4  # volume only: the four volume_db values

    assert sorted(
        {path.relative_to(record_dir).parts[:2] for path in record_dir.rglob("orig__*.wav")}
    ) == [("dialect", "Hey_Eva"), ("explicit", "Hey_Eva"), ("vague", "Hey_Eva")]


def test_zip_and_count_honour_the_task_id_filter(
    client, db, speaker, tmp_path, monkeypatch, make_config
):
    monkeypatch.setattr("app.core.config.PROJECT_ROOT", tmp_path)
    headers = _auth(client)

    first = _publish(
        client,
        headers,
        "Zip A",
        [{"category": FREE, "text": "Line A", "repeats": 1}],
        make_config(FREE),
    )
    second = _publish(
        client,
        headers,
        "Zip B",
        [{"category": FREE, "text": "Line B", "repeats": 1}],
        make_config(FREE),
    )

    for slug, item_id in (("a", first["items"][0]["id"]), ("b", second["items"][0]["id"])):
        path = tmp_path / "data" / "record_data" / f"{slug}.wav"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"RIFF" + slug.encode())
        repo.insert_recording(
            db,
            speaker_id=speaker.id,
            task_item_id=item_id,
            group_id=f"grp-{slug}",
            category=FREE,
            wake_word=f"Line {slug.upper()}",
            is_original=True,
            aug_type="orig",
            aug_params="",
            orig_path=f"data/record_data/{slug}.wav",
            file_path=f"data/record_data/{slug}.wav",
            duration=1.0,
            peak_dbfs=-6.0,
            rms_dbfs=-20.0,
            recorded_at=datetime(2026, 1, 1, 0, 10, 0),
        )
    db.commit()

    count = client.get(f"/api/v1/admin/export/count?task_id={second['id']}", headers=headers)
    assert count.json()["total"] == 1

    res = client.get(f"/api/v1/admin/export/recordings.zip?task_id={second['id']}", headers=headers)
    assert res.status_code == 200
    assert res.headers["x-file-count"] == "1"
    assert zipfile.ZipFile(io.BytesIO(res.content)).namelist() == [
        "free_speech/Line B/grp-b/b.wav"
    ]

    both = client.get("/api/v1/admin/export/recordings.zip", headers=headers)
    assert sorted(zipfile.ZipFile(io.BytesIO(both.content)).namelist()) == [
        "free_speech/Line A/grp-a/a.wav",
        "free_speech/Line B/grp-b/b.wav",
    ]


def test_zip_arcname_cannot_nest_an_authored_slash(
    client, db, speaker, tmp_path, monkeypatch, make_config
):
    monkeypatch.setattr("app.core.config.PROJECT_ROOT", tmp_path)
    headers = _auth(client)
    task = _publish(
        client,
        headers,
        "Slashes",
        [{"category": FREE, "text": "and/or maybe", "repeats": 1}],
        make_config(FREE),
    )

    path = tmp_path / "data" / "record_data" / "c.wav"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"RIFFc")
    repo.insert_recording(
        db,
        speaker_id=speaker.id,
        task_item_id=task["items"][0]["id"],
        group_id="grp-c",
        category=FREE,
        wake_word="and/or maybe",
        is_original=True,
        aug_type="orig",
        aug_params="",
        orig_path="data/record_data/c.wav",
        file_path="data/record_data/c.wav",
        duration=1.0,
        peak_dbfs=-6.0,
        rms_dbfs=-20.0,
        recorded_at=datetime(2026, 1, 1, 0, 10, 0),
    )
    db.commit()

    res = client.get(
        f"/api/v1/admin/export/recordings.zip?task_id={task['id']}", headers=headers
    )
    assert res.status_code == 200
    names = zipfile.ZipFile(io.BytesIO(res.content)).namelist()
    assert names == ["free_speech/and_or maybe/grp-c/c.wav"]
    assert all(name.count("/") == 3 for name in names)


def test_export_ticket_downloads_the_zip_without_a_header(client, db, speaker):
    headers = _auth(client)
    assert client.get("/api/v1/admin/export/recordings.zip").status_code == 401
    assert client.post("/api/v1/admin/export/ticket").status_code == 401

    res = client.post("/api/v1/admin/export/ticket", headers=headers)
    assert res.status_code == 200
    ticket = res.json()
    assert ticket["expires_in"] == 300

    assert (
        client.get(f"/api/v1/admin/export/recordings.zip?ticket={ticket['ticket']}").status_code
        == 200
    )
    assert client.get("/api/v1/admin/export/recordings.zip?ticket=not-a-token").status_code == 401
    assert (
        client.get(
            "/api/v1/admin/stats", headers={"Authorization": f"Bearer {ticket['ticket']}"}
        ).status_code
        == 403
    )
    assert client.get("/api/v1/admin/export/recordings.zip", headers=headers).status_code == 200


def test_samples_route_refuses_files_outside_the_samples_directory(client, tmp_path, monkeypatch):
    samples = tmp_path / "samples"
    samples.mkdir()
    (samples / "clip.wav").write_bytes(b"RIFFCLIP")
    (tmp_path / "app.db").write_bytes(b"SQLITE-SECRET")
    monkeypatch.setattr("app.core.config.SAMPLES_DIR", samples)

    assert client.get("/api/v1/samples/samples/clip.wav").content == b"RIFFCLIP"
    assert client.get("/api/v1/samples/clip.wav").content == b"RIFFCLIP"
    assert client.get("/api/v1/samples/%2e%2e/app.db").status_code == 403
    assert client.get("/api/v1/samples/data/app.db").status_code == 404
    assert client.get("/api/v1/samples/data/app.db").status_code != 200


def test_config_and_session_carry_no_translated_prose(client):
    body = client.get("/api/v1/config").json()
    assert "categories" not in body
    assert "category_labels" not in body
    assert "category_legend" not in body
    assert "quality_check" not in body
    assert body["category_ids"] == [
        "positive",
        "near_negative",
        "incomplete",
        "free_speech",
        "explicit",
        "vague",
        "dialect",
    ]
    assert body["sample_rate"] == 16000
    assert body["history_limit"] == 8
    assert body["gender_choices"] == [
        {"value": "male", "key": "gender.male"},
        {"value": "female", "key": "gender.female"},
    ]
    assert [c["key"] for c in body["age_choices"]] == [
        "age.lt18",
        "age.18_25",
        "age.26_35",
        "age.36_45",
        "age.46_60",
        "age.gt60",
    ]
    assert body["env_choices"] == [
        {"value": "办公室", "key": "env.office"},
        {"value": "家中", "key": "env.home"},
        {"value": "户外", "key": "env.outdoor"},
        {"value": "嘈杂环境", "key": "env.noisy"},
    ]
    assert body["mic_dist_choices"] == [
        {"value": "近 (<10cm)", "key": "mic.near"},
        {"value": "中 (15-25cm)", "key": "mic.mid"},
        {"value": "远 (>30cm)", "key": "mic.far"},
    ]

    session = _session(client)
    assert set(session) == {
        "session_id",
        "speaker_id",
        "name",
        "gender",
        "age",
        "env",
        "mic_dist",
        "progress",
    }
    assert session["progress"] == {"categories": {}}
    assert client.get(f"/api/v1/sessions/{session['session_id']}/progress").json() == {
        "categories": {}
    }
    assert _next(client, session["session_id"]) == {
        "task_item_id": None,
        "task_title": "",
        "category": None,
        "text": "",
        "repeats": 0,
        "done": 0,
        "sample_audio_url": None,
        "completed": True,
        "complete_reason": "no_task",
    }
    assert client.get("/api/v1/sessions/9999/next").json() == {"detail": "session_not_found"}
    assert client.get("/api/v1/sessions/9999/progress").json() == {"detail": "session_not_found"}
    assert client.get("/api/v1/sessions/9999/history").json() == {"detail": "session_not_found"}
    assert (
        client.post(
            "/api/v1/sessions/9999/recordings",
            data={"category": FREE, "wake_word": "Line"},
            files={"audio": ("take.wav", _tone_wav(), "audio/wav")},
        ).json()
        == {"detail": "session_not_found"}
    )


def test_migration_and_seed_converge_on_the_old_three_table_shape(tmp_path):
    db_path = tmp_path / "app.db"
    raw = sqlite3.connect(db_path)
    raw.executescript(OLD_SHAPE_DDL)
    raw.execute(
        "INSERT INTO speakers (id,name,gender,age,env,mic_dist,created_at)"
        " VALUES (1,'Alice','female','26~35','办公室','中 (15-25cm)','2026-01-01 00:00:00')"
    )
    for wake_word, is_original in (("Hey Eva", 1), ("Hey Eva", 0), ("Hey Other", 1)):
        raw.execute(
            "INSERT INTO recordings (speaker_id,group_id,category,wake_word,is_original,aug_type,"
            "aug_params,orig_path,file_path,duration,peak_dbfs,rms_dbfs,recorded_at)"
            " VALUES (1,'g1','positive',?,?,'orig','','data/a.wav','data/a.wav',1.0,-6.0,-20.0,"
            "'2026-01-01 00:10:00')",
            (wake_word, is_original),
        )
    raw.commit()
    raw.close()

    engine = create_engine(f"sqlite:///{db_path}")

    def columns() -> list[str]:
        with engine.connect() as conn:
            return [row[1] for row in conn.exec_driver_sql("PRAGMA table_info(recordings)")]

    Base.metadata.create_all(bind=engine)
    assert "task_item_id" not in columns()

    migrate_schema(engine)
    assert columns()[-1] == "task_item_id"
    migrate_schema(engine)
    assert columns()[-1] == "task_item_id"
    assert len(columns()) == 15

    def task_columns() -> list[str]:
        with engine.connect() as conn:
            return [row[1] for row in conn.exec_driver_sql("PRAGMA table_info(recording_tasks)")]

    assert task_columns()[-2:] == ["config", "config_version"]
    migrate_schema(engine)
    assert task_columns()[-2:] == ["config", "config_version"]

    with engine.connect() as conn:
        indexes = sorted(
            row[0]
            for row in conn.exec_driver_sql(
                "SELECT name FROM sqlite_master WHERE type='index' AND tbl_name='recordings'"
            )
        )
    assert indexes == ["ix_recordings_task_item_id"]

    assert tasks_svc.seed_published_task(engine) == 2
    with Session(engine) as db:
        tasks = list(db.scalars(select(RecordingTask)).all())
        assert len(tasks) == 1
        task = tasks[0]
        assert (task.title, task.status) == ("Default task", "published")
        assert task.published_at is not None
        assert task.config_version == 1
        assert task.config["volume_db"] == [6.0, -6.0, -12.0, 12.0]

        items = repo.task_items(db, task.id)
        cfg = yaml.safe_load(CONFIG_PATH.read_text(encoding="utf-8"))["categories"]
        assert [(i.category, i.text, i.repeats) for i in items] == [
            (category, raw_item["text"], cfg[category]["repeats_per_speaker"])
            for category, block in cfg.items()
            for raw_item in block["items"]
        ]
        assert len(items) == 10
        assert [i.repeats for i in items] == [5, 1, 1, 1, 1, 1, 1, 1, 1, 2]
        assert [i.position for i in items] == list(range(10))

        rows = db.execute(
            select(Recording.wake_word, Recording.task_item_id, Recording.is_original).order_by(
                Recording.id
            )
        ).all()
        assert rows == [
            ("Hey Eva", items[0].id, True),
            ("Hey Eva", items[0].id, False),
            ("Hey Other", None, True),
        ]

    assert tasks_svc.seed_published_task(engine) == 0
    with Session(engine) as db:
        assert db.scalar(select(func.count()).select_from(RecordingTask)) == 1
        assert db.scalar(select(func.count()).select_from(RecordingTaskItem)) == 10
        assert db.scalar(select(func.count()).select_from(SiteSettings)) == 1
        assert (
            db.scalar(
                select(func.count())
                .select_from(Recording)
                .where(Recording.task_item_id.is_not(None))
            )
            == 2
        )


def test_seed_stands_down_when_another_starter_holds_the_write_lock(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'app.db'}")
    Base.metadata.create_all(bind=engine)

    holder = engine.connect()
    holder.exec_driver_sql("BEGIN IMMEDIATE")
    try:
        assert tasks_svc.seed_published_task(engine) == 0
        with Session(engine) as db:
            assert db.scalar(select(func.count()).select_from(RecordingTask)) == 0
    finally:
        holder.exec_driver_sql("COMMIT")
        holder.close()

    assert tasks_svc.seed_published_task(engine) == 0
    with Session(engine) as db:
        tasks = list(db.scalars(select(RecordingTask)).all())
        assert [(t.title, t.status) for t in tasks] == [("Default task", "published")]
        assert len(repo.task_items(db, tasks[0].id)) == 10


def test_publish_reports_busy_when_a_writer_holds_the_lock(tmp_path, make_config):
    engine = create_engine(f"sqlite:///{tmp_path / 'app.db'}")
    Base.metadata.create_all(bind=engine)
    with Session(engine) as db:
        task = repo.create_task(
            db,
            title="Contended",
            items=[repo.TaskItemSpec(category=FREE, text="Line", repeats=1)],
            config=make_config(FREE),
        )
        db.commit()
        task_id = task.id

    holder = engine.connect()
    holder.exec_driver_sql("BEGIN IMMEDIATE")
    try:
        with Session(engine) as db:
            with pytest.raises(tasks_svc.TaskError) as raised:
                tasks_svc.publish_task(db, task_id)
        assert raised.value.code == "publish_busy"
    finally:
        holder.exec_driver_sql("COMMIT")
        holder.close()

    with Session(engine) as db:
        assert db.get(RecordingTask, task_id).status == "draft"
        detail = tasks_svc.publish_task(db, task_id)
    assert (detail.status, detail.item_count) == ("published", 1)


def test_next_returns_a_playable_sample_audio_url(client, tmp_path, monkeypatch, make_config):
    samples = tmp_path / "samples"
    samples.mkdir()
    (samples / "clip.wav").write_bytes(b"RIFFCLIP")
    monkeypatch.setattr("app.core.config.SAMPLES_DIR", samples)
    headers = _auth(client)

    _publish(
        client,
        headers,
        "Sampled",
        [{"category": FREE, "text": "Line", "repeats": 1, "sample_audio": "samples/clip.wav"}],
        make_config(FREE),
    )
    session_id = _session(client)["session_id"]
    chosen = _next(client, session_id)
    assert chosen["sample_audio_url"] == "/api/v1/samples/clip.wav"
    assert client.get(chosen["sample_audio_url"]).content == b"RIFFCLIP"

    _publish(
        client,
        headers,
        "Sampled again",
        [{"category": FREE, "text": "Other", "repeats": 1, "sample_audio": "samples/gone.wav"}],
        make_config(FREE),
    )
    assert _next(client, session_id)["sample_audio_url"] is None


def test_seed_rolls_back_a_crash_and_converges_on_the_next_run(tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{tmp_path / 'app.db'}")
    Base.metadata.create_all(bind=engine)

    def crash(_db, _item):
        raise RuntimeError("crash between the task insert and the commit")

    with monkeypatch.context() as patch:
        patch.setattr(repo, "backfill_task_item_id", crash)
        assert tasks_svc.seed_published_task(engine) == 0

    with Session(engine) as db:
        assert db.scalar(select(func.count()).select_from(RecordingTask)) == 0
        assert db.scalar(select(func.count()).select_from(RecordingTaskItem)) == 0

    assert tasks_svc.seed_published_task(engine) == 0
    with Session(engine) as db:
        assert db.scalar(select(func.count()).select_from(RecordingTask)) == 1
        assert db.scalar(select(func.count()).select_from(RecordingTaskItem)) == 10


def test_submit_takes_the_write_lock_before_it_augments(tmp_path, monkeypatch, make_config):
    engine = create_engine(f"sqlite:///{tmp_path / 'app.db'}")
    Base.metadata.create_all(bind=engine)
    with Session(engine) as db:
        speaker_id = repo.create_speaker(
            db,
            name="Alice",
            gender="female",
            age="26~35",
            env="办公室",
            mic_dist="中 (15-25cm)",
        ).id
        task = repo.create_task(
            db,
            title="Locked",
            items=[repo.TaskItemSpec(category=FREE, text="Line one", repeats=1)],
            config=make_config(FREE),
        )
        item_id = repo.task_items(db, task.id)[0].id
        db.commit()

    monkeypatch.setattr(recording_svc, "RECORD_DATA_DIR", tmp_path / "record_data")
    monkeypatch.setattr(recording_svc, "PROJECT_ROOT", tmp_path)

    blocked: list[bool] = []
    measure = recording_svc.qc.quality_check

    def observing_quality_check(y, config, category, sample_rate=None):
        rival = engine.connect()
        try:
            rival.exec_driver_sql("BEGIN IMMEDIATE")
            blocked.append(False)
            rival.exec_driver_sql("ROLLBACK")
        except OperationalError:
            blocked.append(True)
        finally:
            rival.close()
        return measure(y, config, category, sample_rate)

    monkeypatch.setattr(recording_svc.qc, "quality_check", observing_quality_check)
    with Session(engine) as db:
        result = recording_svc.submit_record(
            db,
            db.get(Speaker, speaker_id),
            audio_data=_tone_wav(),
            category=FREE,
            wake_word="Line one",
            task_item_id=item_id,
        )
    assert result.success, result.code
    assert blocked == [True]
