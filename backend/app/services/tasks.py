from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from sqlalchemy import Engine, select, text
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import Session

from app.augmentation.audio_aug import registry as aa_registry
from app.augmentation.recipe import resolve_param_set
from app.core import config as app_config
from app.core.config import load_config
from app.db import repository as repo
from app.db.models import RecordingTask, RecordingTaskItem, TASK_DRAFT, TASK_PUBLISHED
from app.db.session import engine as default_engine
from app.schemas.api import (
    ActiveTaskItem,
    ActiveTaskResponse,
    CategoryProgress,
    ProgressResponse,
    TaskDetail,
    TaskItemIn,
    TaskItemOut,
    TaskSummary,
)
from app.schemas.config import (
    CATEGORY_IDS,
    CategoryConfig,
    QualityConfig,
    SiteSettingsPayload,
    TaskConfig,
)

log = logging.getLogger(__name__)

SEED_TITLE = "Default task"
NO_TASK = "no_task"
TASK_COMPLETE = "task_complete"
LOCK_ATTEMPTS = 3
LOCK_DELAY = 0.2


class TaskError(Exception):

    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


def acquire_write_lock(
    db: Session, *, attempts: int = LOCK_ATTEMPTS, delay: float = LOCK_DELAY
) -> None:
    """Take SQLite's write lock now. The caller must hold no pending changes."""
    for attempt in range(attempts):
        try:
            db.execute(text("BEGIN IMMEDIATE"))
            return
        except OperationalError as exc:
            db.rollback()
            if attempt == attempts - 1 or "database is locked" not in str(exc):
                raise
            time.sleep(delay)


def _specs(items: list[TaskItemIn]) -> list[repo.TaskItemSpec]:
    specs: list[repo.TaskItemSpec] = []
    for item in items:
        if item.category not in CATEGORY_IDS:
            raise TaskError("unknown_category")
        text_value = item.text.strip()
        if not text_value:
            raise TaskError("empty_item_text")
        specs.append(
            repo.TaskItemSpec(
                category=item.category,
                text=text_value,
                repeats=item.repeats,
                sample_audio=item.sample_audio or None,
            )
        )
    return specs


def _check_config(config: TaskConfig, specs: list[repo.TaskItemSpec], sample_rate: int) -> None:
    """Fails a draft that would freeze a config no take can be judged by."""
    if set(config.categories) != {spec.category for spec in specs}:
        raise TaskError("category_config_mismatch")

    for cat in config.categories.values():
        if not 0 < cat.duration_min < cat.duration_max:
            raise TaskError("invalid_duration_range")
        for method, param_sets in cat.audio_aug.items():
            if method not in aa_registry.METHOD_REGISTRY:
                raise TaskError("unknown_aug_method")
            for params in param_sets:
                if "recipe" in params or "overrides" in params:
                    raise TaskError("recipe_not_allowed")
                try:
                    aa_registry.validate_params(method, params, sample_rate)
                except ValueError:
                    raise TaskError("invalid_aug_params") from None

    quality = config.quality
    if not quality.min_rms_dbfs < quality.min_peak_dbfs < quality.max_peak_dbfs:
        raise TaskError("invalid_quality_thresholds")


def _summary(db: Session, task: RecordingTask, items: list[RecordingTaskItem]) -> TaskSummary:
    repeats = {item.id: item.repeats for item in items}
    completed = sum(
        min(count, repeats[item_id])
        for item_id, _speaker_id, count in repo.task_item_original_counts(db, task_id=task.id)
        if item_id in repeats
    )
    return TaskSummary(
        id=task.id,
        title=task.title,
        status=task.status,
        created_at=task.created_at.isoformat() if task.created_at else "",
        published_at=task.published_at.isoformat() if task.published_at else None,
        item_count=len(items),
        total_repeats=sum(repeats.values()),
        completed_repeats=completed,
    )


def _detail(db: Session, task: RecordingTask, items: list[RecordingTaskItem]) -> TaskDetail:
    summary = _summary(db, task, items)
    return TaskDetail(
        **summary.model_dump(),
        config=repo.task_config(task),
        items=[
            TaskItemOut(
                id=item.id,
                position=item.position,
                category=item.category,
                text=item.text,
                repeats=item.repeats,
                sample_audio=item.sample_audio,
            )
            for item in items
        ],
    )


def to_detail(db: Session, task: RecordingTask) -> TaskDetail:
    return _detail(db, task, repo.task_items(db, task.id))


def list_task_summaries(db: Session) -> list[TaskSummary]:
    return [_summary(db, task, repo.task_items(db, task.id)) for task in repo.list_tasks(db)]


def get_task_detail(db: Session, task_id: int) -> TaskDetail:
    task = repo.get_task(db, task_id)
    if task is None:
        raise TaskError("task_not_found")
    return to_detail(db, task)


def create_task(
    db: Session, *, title: str, items: list[TaskItemIn], config: TaskConfig
) -> TaskDetail:
    specs = _specs(items)
    _check_config(config, specs, repo.get_site_settings(db).sample_rate)
    task = repo.create_task(db, title=title.strip(), items=specs, config=config)
    db.commit()
    return to_detail(db, task)


def update_task(
    db: Session, task_id: int, *, title: str, items: list[TaskItemIn], config: TaskConfig
) -> TaskDetail:
    task = repo.get_task(db, task_id)
    if task is None:
        raise TaskError("task_not_found")
    if task.status != TASK_DRAFT:
        raise TaskError("task_not_draft")
    specs = _specs(items)
    _check_config(config, specs, repo.get_site_settings(db).sample_rate)
    repo.replace_task(db, task, title=title.strip(), items=specs, config=config)
    db.commit()
    return to_detail(db, task)


def delete_task(db: Session, task_id: int) -> None:
    task = repo.get_task(db, task_id)
    if task is None:
        raise TaskError("task_not_found")
    if task.status != TASK_DRAFT:
        raise TaskError("task_not_draft")
    repo.delete_task(db, task)
    db.commit()


def publish_task(db: Session, task_id: int) -> TaskDetail:
    for attempt in range(LOCK_ATTEMPTS):
        try:
            acquire_write_lock(db, attempts=1)
        except OperationalError:
            if attempt == LOCK_ATTEMPTS - 1:
                raise TaskError("publish_busy")
            time.sleep(LOCK_DELAY)
            continue
        try:
            task = repo.get_task(db, task_id)
            if task is None:
                raise TaskError("task_not_found")
            if task.status != TASK_DRAFT:
                raise TaskError("task_not_draft")
            items = repo.task_items(db, task.id)
            if not items:
                raise TaskError("task_requires_items")
            repo.archive_published_tasks(db, except_task_id=task.id)
            task.status = TASK_PUBLISHED
            task.published_at = datetime.utcnow()
            db.flush()
            detail = _detail(db, task, items)
            db.commit()
            return detail
        except IntegrityError:
            db.rollback()
            raise TaskError("task_not_draft")
        except Exception:
            db.rollback()
            raise
    raise TaskError("publish_busy")


def get_active_task(db: Session) -> ActiveTaskResponse | None:
    task = repo.get_published_task(db)
    if task is None:
        return None
    return ActiveTaskResponse(
        id=task.id,
        title=task.title,
        items=[
            ActiveTaskItem(
                id=item.id,
                position=item.position,
                category=item.category,
                text=item.text,
                repeats=item.repeats,
            )
            for item in repo.task_items(db, task.id)
        ],
    )


def task_item_is_recordable(db: Session, task_item_id: int) -> bool:
    return (
        db.scalar(
            select(RecordingTaskItem.id)
            .join(RecordingTask, RecordingTask.id == RecordingTaskItem.task_id)
            .where(
                RecordingTaskItem.id == task_item_id,
                RecordingTask.status != TASK_DRAFT,
            )
        )
        is not None
    )


@dataclass(frozen=True)
class NextItem:
    task_item_id: int | None
    task_title: str
    category: str | None
    text: str
    repeats: int
    done: int
    sample_audio_url: str | None
    complete_reason: str | None

    @property
    def completed(self) -> bool:
        return self.complete_reason is not None


def item_done_map(
    db: Session,
    speaker_id: int,
    items: list[RecordingTaskItem],
    *,
    task_id: int | None = None,
) -> dict[int, int]:
    counts = {
        item_id: count
        for item_id, _speaker_id, count in repo.task_item_original_counts(
            db, speaker_id=speaker_id, task_id=task_id
        )
    }
    return {item.id: min(counts.get(item.id, 0), item.repeats) for item in items}


def _skip_order(items: list[RecordingTaskItem], after: int | None) -> list[RecordingTaskItem]:
    if after is None:
        return items
    index = next((i for i, item in enumerate(items) if item.id == after), None)
    if index is None:
        return items
    return items[index + 1 :] + items[: index + 1]


def _sample_audio_url(sample_audio: str | None) -> str | None:
    name = Path(sample_audio).name if sample_audio else ""
    if name and (app_config.SAMPLES_DIR / name).is_file():
        return f"/api/v1/samples/{name}"
    return None


def select_next_item(db: Session, speaker_id: int, *, after: int | None = None) -> NextItem:
    task = repo.get_published_task(db)
    if task is None:
        return NextItem(None, "", None, "", 0, 0, None, NO_TASK)
    items = repo.task_items(db, task.id)
    done = item_done_map(db, speaker_id, items)
    for item in _skip_order(items, after):
        if done[item.id] < item.repeats:
            return NextItem(
                task_item_id=item.id,
                task_title=task.title,
                category=item.category,
                text=item.text,
                repeats=item.repeats,
                done=done[item.id],
                sample_audio_url=_sample_audio_url(item.sample_audio),
                complete_reason=None,
            )
    return NextItem(None, task.title, None, "", 0, 0, None, TASK_COMPLETE)


def get_speaker_progress(
    db: Session, speaker_id: int, *, task_id: int | None = None
) -> dict[str, tuple[int, int]]:
    task = repo.get_task(db, task_id) if task_id is not None else repo.get_published_task(db)
    if task is None:
        return {}
    items = repo.task_items(db, task.id)
    done = item_done_map(db, speaker_id, items, task_id=task_id)
    progress: dict[str, list[int]] = {}
    for item in items:
        slot = progress.setdefault(item.category, [0, 0])
        slot[0] += done[item.id]
        slot[1] += item.repeats
    return {category: (slot[0], slot[1]) for category, slot in progress.items()}


def progress_response(db: Session, speaker_id: int) -> ProgressResponse:
    return ProgressResponse(
        categories={
            category: CategoryProgress(done=done, total=total)
            for category, (done, total) in get_speaker_progress(db, speaker_id).items()
        }
    )


def _yaml_specs(raw: dict[str, Any]) -> list[repo.TaskItemSpec]:
    specs: list[repo.TaskItemSpec] = []
    for category, cfg in raw["categories"].items():
        repeats = int(cfg["repeats_per_speaker"])
        for raw_item in cfg["items"]:
            specs.append(
                repo.TaskItemSpec(
                    category=category,
                    text=str(raw_item["text"]),
                    repeats=repeats,
                    sample_audio=raw_item.get("sample_audio") or None,
                )
            )
    return specs


def yaml_task_config(raw: dict[str, Any]) -> TaskConfig:
    """Transcribes the seed YAML; recipe files are inlined so the stored config stands alone."""
    aug = raw["augmentations"]
    audio_aug = aug.get("audio_aug") or {}
    per_category = aug.get("per_category") or {}
    audio_aug_per_category = audio_aug.get("per_category") or {}
    enabled = set(aug["enabled_categories"])
    return TaskConfig(
        volume_db=[float(v) for v in aug["volume_db"]],
        pitch_semitones=[int(p) for p in aug["pitch_semitones"]],
        speed=[float(s) for s in aug["speed"]],
        clip_after_volume=bool(aug["clip_after_volume"]),
        quality=QualityConfig.model_validate(raw["quality_check"]),
        categories={
            name: CategoryConfig(
                duration_min=float(block["duration_range"][0]),
                duration_max=float(block["duration_range"][1]),
                augment=name in enabled,
                librosa=list(per_category.get(name, [])),
                audio_aug={
                    method: [resolve_param_set(params) for params in param_sets]
                    for method, param_sets in (audio_aug_per_category.get(name) or {}).items()
                },
            )
            for name, block in raw["categories"].items()
        },
    )


def yaml_site_settings(raw: dict[str, Any]) -> SiteSettingsPayload:
    output = raw["output"]
    return SiteSettingsPayload(
        sample_rate=int(output["sample_rate"]),
        channels=int(output["channels"]),
        bit_depth=int(output["bit_depth"]),
        history_limit=int(raw["ui"]["history_limit"]),
    )


def seed_published_task(bind: Engine | None = None) -> int:
    """Fills the first task and the settings row from the YAML once; a second run is inert."""
    db = Session(bind=bind if bind is not None else default_engine)
    try:
        try:
            acquire_write_lock(db, attempts=1)
        except OperationalError:
            log.warning("[SEED] database is locked; another starter owns the seed")
            return 0
        task = repo.get_published_task(db)
        need_task = task is None
        need_settings = repo.get_site_settings_row(db) is None
        need_config = not need_task and not task.config
        if need_task or need_settings or need_config:
            raw = load_config()
            if need_settings:
                repo.create_site_settings(db, yaml_site_settings(raw))
            if need_task:
                specs = _yaml_specs(raw)
                if not specs:
                    log.warning("[SEED] no categories configured; nothing published")
                    db.rollback()
                    return 0
                task = repo.create_task(
                    db, title=SEED_TITLE, items=specs, config=yaml_task_config(raw)
                )
                task.status = TASK_PUBLISHED
                task.published_at = datetime.utcnow()
                db.flush()
            elif need_config:
                task.config = yaml_task_config(raw).model_dump(mode="json")
                db.flush()
        items = repo.task_items(db, task.id)
        backfilled = sum(repo.backfill_task_item_id(db, item) for item in items)
        db.commit()
        log.info(
            "[SEED] task %s holds %d items, backfilled %d recordings",
            task.id,
            len(items),
            backfilled,
        )
        return backfilled
    except Exception:
        db.rollback()
        log.exception("[SEED] failed; startup continues without a seeded task")
        return 0
    finally:
        db.close()
