"""Database CRUD and progress queries."""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from sqlalchemy import Select, func, select, update
from sqlalchemy.orm import Session

from app.db.models import (
    SITE_SETTINGS_ID,
    TASK_ARCHIVED,
    TASK_PUBLISHED,
    Recording,
    RecordingTask,
    RecordingTaskItem,
    Session as RecordSession,
    SiteSettings,
    Speaker,
)
from app.schemas.config import (
    CATEGORY_IDS,
    DEFAULT_BIT_DEPTH,
    DEFAULT_CHANNELS,
    DEFAULT_HISTORY_LIMIT,
    DEFAULT_SAMPLE_RATE,
    QualityConfig,
    SiteSettingsPayload,
    TaskConfig,
)


@dataclass
class RecordingFilters:
    category: str | None = None
    speaker_id: int | None = None
    wake_word: str | None = None
    is_original: bool | None = None
    date_from: date | None = None
    date_to: date | None = None
    search: str | None = None
    task_id: int | None = None


@dataclass(frozen=True)
class TaskItemSpec:
    category: str
    text: str
    repeats: int
    sample_audio: str | None = None


def _task_scope(task_id: int):
    """Recordings attributed to a task through their task item.

    A take with a null task_item_id belongs to no task, so it drops out of every
    task's numbers instead of falling into whichever task is queried first.
    """
    return Recording.task_item_id.in_(
        select(RecordingTaskItem.id).where(RecordingTaskItem.task_id == task_id)
    )


def _recording_filters_stmt(filters: RecordingFilters | None):
    stmt = select(Recording, Speaker).join(Speaker, Recording.speaker_id == Speaker.id)
    if filters is None:
        return stmt
    if filters.category:
        stmt = stmt.where(Recording.category == filters.category)
    if filters.speaker_id is not None:
        stmt = stmt.where(Recording.speaker_id == filters.speaker_id)
    if filters.wake_word:
        stmt = stmt.where(Recording.wake_word == filters.wake_word)
    if filters.is_original is not None:
        stmt = stmt.where(Recording.is_original.is_(filters.is_original))
    if filters.date_from is not None:
        start = datetime.combine(filters.date_from, datetime.min.time())
        stmt = stmt.where(Recording.recorded_at >= start)
    if filters.date_to is not None:
        end = datetime.combine(filters.date_to + timedelta(days=1), datetime.min.time())
        stmt = stmt.where(Recording.recorded_at < end)
    if filters.search:
        q = f"%{filters.search.strip()}%"
        stmt = stmt.where(
            Speaker.name.ilike(q)
            | Recording.wake_word.ilike(q)
            | Recording.category.ilike(q)
        )
    if filters.task_id is not None:
        stmt = stmt.where(_task_scope(filters.task_id))
    return stmt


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


def list_tasks(db: Session) -> list[RecordingTask]:
    return list(db.scalars(select(RecordingTask).order_by(RecordingTask.id.desc())).all())


def get_task(db: Session, task_id: int) -> RecordingTask | None:
    return db.get(RecordingTask, task_id)


def get_published_task(db: Session) -> RecordingTask | None:
    return db.scalars(
        select(RecordingTask).where(RecordingTask.status == TASK_PUBLISHED).limit(1)
    ).first()


def task_config(task: RecordingTask) -> TaskConfig:
    """A migrated row holds {} until the seed transcribes the YAML over it."""
    return TaskConfig.model_validate(task.config or {})


def task_item_config(db: Session, task_item_id: int) -> TaskConfig | None:
    task = db.scalars(
        select(RecordingTask)
        .join(RecordingTaskItem, RecordingTaskItem.task_id == RecordingTask.id)
        .where(RecordingTaskItem.id == task_item_id)
    ).first()
    return None if task is None else task_config(task)


def published_task_config(db: Session) -> TaskConfig | None:
    task = get_published_task(db)
    return None if task is None else task_config(task)


def get_site_settings_row(db: Session) -> SiteSettings | None:
    return db.get(SiteSettings, SITE_SETTINGS_ID)


def get_site_settings(db: Session) -> SiteSettings:
    """Defaults when the seed has not run yet, so a read never fails on a missing row."""
    row = get_site_settings_row(db)
    if row is not None:
        return row
    return SiteSettings(
        id=SITE_SETTINGS_ID,
        sample_rate=DEFAULT_SAMPLE_RATE,
        channels=DEFAULT_CHANNELS,
        bit_depth=DEFAULT_BIT_DEPTH,
        history_limit=DEFAULT_HISTORY_LIMIT,
    )


def create_site_settings(db: Session, values: SiteSettingsPayload) -> SiteSettings:
    row = SiteSettings(id=SITE_SETTINGS_ID, **values.model_dump())
    db.add(row)
    db.flush()
    return row


def save_site_settings(db: Session, values: SiteSettingsPayload) -> SiteSettings:
    row = get_site_settings_row(db)
    if row is None:
        return create_site_settings(db, values)
    for field, value in values.model_dump().items():
        setattr(row, field, value)
    db.flush()
    return row


def task_items(db: Session, task_id: int) -> list[RecordingTaskItem]:
    return list(
        db.scalars(
            select(RecordingTaskItem)
            .where(RecordingTaskItem.task_id == task_id)
            .order_by(RecordingTaskItem.position)
        ).all()
    )


def create_task(
    db: Session,
    *,
    title: str,
    items: Sequence[TaskItemSpec],
    config: TaskConfig,
) -> RecordingTask:
    task = RecordingTask(title=title, config=config.model_dump(mode="json"))
    db.add(task)
    db.flush()
    _write_items(db, task.id, items)
    return task


def replace_task(
    db: Session,
    task: RecordingTask,
    *,
    title: str,
    items: Sequence[TaskItemSpec],
    config: TaskConfig,
) -> RecordingTask:
    task.title = title
    task.config = config.model_dump(mode="json")
    db.flush()
    for item in task_items(db, task.id):
        db.delete(item)
    db.flush()
    _write_items(db, task.id, items)
    return task


def _write_items(db: Session, task_id: int, items: Sequence[TaskItemSpec]) -> None:
    for position, spec in enumerate(items):
        db.add(
            RecordingTaskItem(
                task_id=task_id,
                position=position,
                category=spec.category,
                text=spec.text,
                repeats=spec.repeats,
                sample_audio=spec.sample_audio,
            )
        )
    db.flush()


def delete_task(db: Session, task: RecordingTask) -> None:
    for item in task_items(db, task.id):
        db.delete(item)
    db.flush()
    db.delete(task)
    db.flush()


def archive_published_tasks(db: Session, *, except_task_id: int) -> int:
    result = db.execute(
        update(RecordingTask)
        .where(RecordingTask.status == TASK_PUBLISHED, RecordingTask.id != except_task_id)
        .values(status=TASK_ARCHIVED)
    )
    return int(result.rowcount or 0)


def backfill_task_item_id(db: Session, item: RecordingTaskItem) -> int:
    result = db.execute(
        update(Recording)
        .where(
            Recording.task_item_id.is_(None),
            Recording.category == item.category,
            Recording.wake_word == item.text,
        )
        .values(task_item_id=item.id)
    )
    return int(result.rowcount or 0)


def task_item_original_counts(
    db: Session, *, task_id: int | None = None, speaker_id: int | None = None
) -> list[tuple[int, int, int]]:
    """(task_item_id, speaker_id, originals) for every take bound to a task item."""
    stmt = (
        select(Recording.task_item_id, Recording.speaker_id, func.count())
        .where(Recording.is_original.is_(True), Recording.task_item_id.is_not(None))
        .group_by(Recording.task_item_id, Recording.speaker_id)
    )
    if speaker_id is not None:
        stmt = stmt.where(Recording.speaker_id == speaker_id)
    if task_id is not None:
        stmt = stmt.where(_task_scope(task_id))
    rows = db.execute(stmt).all()
    return [(int(item_id), int(sp_id), int(cnt)) for item_id, sp_id, cnt in rows]


def insert_recording(
    db: Session,
    *,
    speaker_id: int,
    task_item_id: int | None = None,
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
        task_item_id=task_item_id,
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
    lim = limit if limit is not None else get_site_settings(db).history_limit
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


def list_speakers(
    db: Session,
    *,
    offset: int = 0,
    limit: int = 50,
    search: str | None = None,
    task_id: int | None = None,
) -> tuple[list[Speaker], int]:
    base = select(Speaker)
    if search:
        q = f"%{search.strip()}%"
        base = base.where(Speaker.name.ilike(q))
    if task_id is not None:
        base = base.where(
            Speaker.id.in_(select(Recording.speaker_id).where(_task_scope(task_id)))
        )
    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
    rows = db.scalars(
        base.order_by(Speaker.created_at.desc()).offset(offset).limit(limit)
    ).all()
    return list(rows), int(total)


def get_speaker_last_recorded(
    db: Session, speaker_id: int, *, task_id: int | None = None
) -> datetime | None:
    stmt = select(func.max(Recording.recorded_at)).where(
        Recording.speaker_id == speaker_id
    )
    if task_id is not None:
        stmt = stmt.where(_task_scope(task_id))
    return db.scalar(stmt)


def query_recordings(
    db: Session,
    filters: RecordingFilters | None = None,
    *,
    offset: int = 0,
    limit: int = 50,
) -> list[tuple[Recording, Speaker]]:
    stmt = _recording_filters_stmt(filters)
    stmt = stmt.order_by(Recording.recorded_at.desc(), Recording.id.desc())
    stmt = stmt.offset(offset).limit(limit)
    rows = db.execute(stmt).all()
    return [(r, s) for r, s in rows]


def iter_recordings(
    db: Session,
    filters: RecordingFilters | None = None,
    *,
    batch_size: int = 200,
) -> Iterator[tuple[Recording, Speaker]]:
    offset = 0
    while True:
        rows = query_recordings(db, filters, offset=offset, limit=batch_size)
        if not rows:
            return
        yield from rows
        offset += batch_size
        if len(rows) < batch_size:
            return


def count_recordings(db: Session, filters: RecordingFilters | None = None) -> int:
    stmt = _recording_filters_stmt(filters)
    sub = stmt.with_only_columns(Recording.id).subquery()
    return int(db.scalar(select(func.count()).select_from(sub)) or 0)


def get_recording_with_speaker(
    db: Session, recording_id: int
) -> tuple[Recording, Speaker] | None:
    row = db.execute(
        select(Recording, Speaker)
        .join(Speaker, Recording.speaker_id == Speaker.id)
        .where(Recording.id == recording_id)
    ).first()
    if row is None:
        return None
    return row[0], row[1]


def _histogram(values: list[float], edges: list[float]) -> list[dict[str, float | int]]:
    buckets = [0] * (len(edges) - 1)
    for v in values:
        for i in range(len(edges) - 1):
            if edges[i] <= v < edges[i + 1] or (i == len(edges) - 2 and v == edges[i + 1]):
                buckets[i] += 1
                break
    return [
        {"bin_start": edges[i], "bin_end": edges[i + 1], "count": buckets[i]}
        for i in range(len(buckets))
    ]


def _category_targets(db: Session, task_id: int | None = None) -> dict[str, int]:
    """Repeats the selected task asks per category; the published task by default."""
    task = get_task(db, task_id) if task_id is not None else get_published_task(db)
    if task is None:
        return {}
    targets: dict[str, int] = {}
    for item in task_items(db, task.id):
        targets[item.category] = targets.get(item.category, 0) + item.repeats
    return targets


def get_stats_overview(db: Session, *, task_id: int | None = None) -> dict:
    scope = _task_scope(task_id) if task_id is not None else None

    def scoped(stmt: Select) -> Select:
        return stmt if scope is None else stmt.where(scope)

    category_counts: dict[str, int] = {}
    for cat in CATEGORY_IDS:
        cnt = db.scalar(
            scoped(
                select(func.count())
                .select_from(Recording)
                .where(Recording.category == cat, Recording.is_original.is_(True))
            )
        ) or 0
        category_counts[cat] = int(cnt)

    if scope is None:
        speaker_count = int(db.scalar(select(func.count()).select_from(Speaker)) or 0)
    else:
        speaker_count = int(
            db.scalar(
                select(func.count(func.distinct(Recording.speaker_id))).where(scope)
            )
            or 0
        )
    original_count = int(
        db.scalar(
            scoped(
                select(func.count())
                .select_from(Recording)
                .where(Recording.is_original.is_(True))
            )
        )
        or 0
    )
    augmented_count = int(
        db.scalar(
            scoped(
                select(func.count())
                .select_from(Recording)
                .where(Recording.is_original.is_(False))
            )
        )
        or 0
    )

    today_start = datetime.combine(date.today(), datetime.min.time())
    today_count = int(
        db.scalar(
            scoped(
                select(func.count())
                .select_from(Recording)
                .where(Recording.is_original.is_(True), Recording.recorded_at >= today_start)
            )
        )
        or 0
    )

    completion: dict[str, dict[str, int | float]] = {}
    targets = _category_targets(db, task_id)
    for cat_name in CATEGORY_IDS:
        target_per_speaker = targets.get(cat_name, 0)
        target = target_per_speaker * speaker_count if speaker_count else target_per_speaker
        done = category_counts.get(cat_name, 0)
        completion[cat_name] = {
            "done": done,
            "target": target,
            "rate": round(done / target, 4) if target else 0.0,
        }

    daily_rows = db.execute(
        scoped(select(func.date(Recording.recorded_at), func.count()).where(
            Recording.is_original.is_(True)
        ))
        .group_by(func.date(Recording.recorded_at))
        .order_by(func.date(Recording.recorded_at))
    ).all()
    daily_submissions = [
        {"date": str(d), "count": int(c)} for d, c in daily_rows if d is not None
    ]

    top_speakers_rows = db.execute(
        scoped(
            select(Speaker.name, func.count())
            .join(Recording, Recording.speaker_id == Speaker.id)
            .where(Recording.is_original.is_(True))
        )
        .group_by(Speaker.id, Speaker.name)
        .order_by(func.count().desc())
        .limit(10)
    ).all()
    top_speakers = [{"name": name, "count": int(cnt)} for name, cnt in top_speakers_rows]

    durations = [
        float(r)
        for r in db.scalars(
            scoped(select(Recording.duration).where(Recording.is_original.is_(True)))
        ).all()
    ]
    duration_hist = _histogram(durations, [0, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0, 10.0])

    return {
        "speaker_count": speaker_count,
        "original_count": original_count,
        "augmented_count": augmented_count,
        "today_count": today_count,
        "category_counts": category_counts,
        "completion": completion,
        "original_vs_augmented": {
            "original": original_count,
            "augmented": augmented_count,
        },
        "daily_submissions": daily_submissions,
        "top_speakers": top_speakers,
        "duration_histogram": duration_hist,
    }


def get_qc_summary(db: Session, *, task_id: int | None = None) -> dict:
    stmt = select(Recording).where(Recording.is_original.is_(True))
    if task_id is not None:
        stmt = stmt.where(_task_scope(task_id))
    originals = db.scalars(stmt).all()

    durations = [r.duration for r in originals]
    peaks = [r.peak_dbfs for r in originals]
    rms_values = [r.rms_dbfs for r in originals]

    duration_hist = _histogram(durations, [0, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0, 10.0])
    peak_hist = _histogram(peaks, [-60, -40, -30, -20, -15, -10, -6, -3, 0])
    rms_hist = _histogram(rms_values, [-60, -45, -35, -30, -25, -20, -15, -10, -6])

    task = get_task(db, task_id) if task_id is not None else get_published_task(db)
    config = task_config(task) if task is not None else None
    quality = config.quality if config is not None else QualityConfig()
    categories_cfg = config.categories if config is not None else {}

    boundary: list[dict] = []
    for rec in originals:
        cat_cfg = categories_cfg.get(rec.category)
        margin = 0.15
        near_duration = cat_cfg is not None and (
            rec.duration < cat_cfg.duration_min + margin
            or rec.duration > cat_cfg.duration_max - margin
        )
        near_peak = abs(rec.peak_dbfs - quality.max_peak_dbfs) < 3
        near_rms = abs(rec.rms_dbfs - quality.min_rms_dbfs) < 5
        if near_duration or near_peak or near_rms:
            boundary.append(
                {
                    "id": rec.id,
                    "category": rec.category,
                    "wake_word": rec.wake_word,
                    "duration": rec.duration,
                    "peak_dbfs": rec.peak_dbfs,
                    "rms_dbfs": rec.rms_dbfs,
                    "recorded_at": rec.recorded_at.isoformat(),
                    "speaker_id": rec.speaker_id,
                }
            )
    boundary.sort(key=lambda x: x["recorded_at"], reverse=True)

    return {
        "duration_histogram": duration_hist,
        "peak_histogram": peak_hist,
        "rms_histogram": rms_hist,
        "quality_check": quality.model_dump(),
        "category_duration_ranges": {
            cat: [cfg.duration_min, cfg.duration_max] for cat, cfg in categories_cfg.items()
        },
        "boundary_samples": boundary[:100],
        "total_originals": len(originals),
    }
