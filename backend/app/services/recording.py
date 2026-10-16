"""Submit recording: QC → transaction → WAV + DB."""

from __future__ import annotations

import logging
import os
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.core.config import PROJECT_ROOT, RECORD_DATA_DIR
from app.db import repository as repo
from app.db.models import Speaker
from app.augmentation import adapter as aug_adapter
from app.augmentation import librosa as librosa_aug
from app.augmentation.audio_aug import registry as aa_registry
from app.augmentation.planner import AugTask, plan_all_augmentations
from app.schemas.config import FREE_FORM_CATEGORIES
from app.services import quality as qc
from app.services import tasks as tasks_svc

log = logging.getLogger(__name__)


def sanitize(s: str) -> str:
    return "".join(c if c.isalnum() else "_" for c in (s or "")).strip("_")


def speaker_dir_name(name: str, gender: str, age: str) -> str:
    return f"{sanitize(name)}_{sanitize(gender)}_{sanitize(age)}"


def prompt_dir_name(category: str, wake_word: str) -> str:
    """A free-form category has no phrase to file under, so it files under its own name."""
    return sanitize(category) if category in FREE_FORM_CATEGORIES else sanitize(wake_word)


def prompt_file_stem(category: str, wake_word: str) -> str:
    return "free" if category in FREE_FORM_CATEGORIES else sanitize(wake_word)


def category_dir(category: str, wake_word: str, name: str, gender: str, age: str) -> Path:
    return (
        RECORD_DATA_DIR
        / sanitize(category)
        / prompt_dir_name(category, wake_word)
        / speaker_dir_name(name, gender, age)
    )


def load_audio_bytes(data: bytes, sample_rate: int) -> np.ndarray:
    import io

    y, _ = librosa.load(io.BytesIO(data), sr=sample_rate, mono=True)
    return y.astype(np.float32)


def load_audio_path(path: str | Path, sample_rate: int) -> np.ndarray:
    y, _ = librosa.load(str(path), sr=sample_rate, mono=True)
    return y.astype(np.float32)


def save_wav(y: np.ndarray, path: Path, sample_rate: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(path), y, sample_rate, subtype="PCM_16")


class RecordingResult:
    def __init__(
        self,
        *,
        success: bool,
        code: str,
        params: dict[str, str | float | int] | None = None,
        errors: list[qc.QcIssue] | None = None,
        group_id: str | None = None,
        aug_count: int = 0,
    ):
        self.success = success
        self.code = code
        self.params = params or {}
        self.errors = errors or []
        self.group_id = group_id
        self.aug_count = aug_count


def submit_record(
    db: Session,
    speaker: Speaker,
    *,
    audio_data: bytes | None = None,
    audio_path: str | Path | None = None,
    category: str,
    wake_word: str,
    task_item_id: int,
) -> RecordingResult:
    name = (speaker.name or "").strip()
    wake_word = (wake_word or "").strip()

    if not audio_data and not audio_path:
        return RecordingResult(success=False, code="record.error.no_audio")

    if not name or not category or not wake_word:
        return RecordingResult(success=False, code="record.error.missing_info")

    config = repo.task_item_config(db, task_item_id)
    if config is None:
        return RecordingResult(success=False, code="record.error.task_item_not_found")

    sample_rate = repo.get_site_settings(db).sample_rate

    # A publish that commits while this take holds only a read snapshot kills the insert below.
    try:
        tasks_svc.acquire_write_lock(db)
    except OperationalError as exc:
        log.warning("[SUBMIT BUSY] %s", exc)
        return RecordingResult(success=False, code="record.error.busy")

    try:
        if audio_data:
            y = load_audio_bytes(audio_data, sample_rate)
        else:
            y = load_audio_path(audio_path, sample_rate)  # type: ignore[arg-type]
    except Exception as e:
        db.rollback()
        log.warning("[SUBMIT READ FAIL] %s", e)
        return RecordingResult(success=False, code="record.error.read_failed")

    ok, errors, stats = qc.quality_check(y, config, category, sample_rate)
    if not ok:
        db.rollback()
        log.info("[QC FAIL] name=%s cat=%s text=%s stats=%s", name, category, wake_word, stats)
        return RecordingResult(
            success=False,
            code="record.error.qc_failed",
            errors=errors,
        )

    now = datetime.now()
    timestamp = now.strftime("%y%m%d%H%M%S")
    group_id = f"{timestamp}_{uuid.uuid4().hex[:8]}"
    out_dir = category_dir(category, wake_word, name, speaker.gender, speaker.age)

    speaker_tag = speaker_dir_name(name, speaker.gender, speaker.age)
    base_name = f"{prompt_file_stem(category, wake_word)}__{speaker_tag}__{group_id}"
    orig_filename = f"orig__{base_name}.wav"
    orig_path_abs = out_dir / orig_filename

    written_paths: list[Path] = []
    aug_tasks = plan_all_augmentations(config, category)
    librosa_n = sum(1 for t in aug_tasks if t.engine == "librosa")
    audio_aug_n = sum(1 for t in aug_tasks if t.engine == "audio_aug")
    sr = sample_rate

    try:
        save_wav(y, orig_path_abs, sr)
        written_paths.append(orig_path_abs)
        orig_path_rel = orig_path_abs.relative_to(PROJECT_ROOT).as_posix()

        aug_results: list[tuple[str, str, Path, dict, str | None]] = []

        def _run_one(task: AugTask):
            try:
                if task.engine == "librosa":
                    y_aug = librosa_aug.apply_transforms(
                        y,
                        task.transforms or [],
                        clip_after_volume=config.clip_after_volume,
                        sample_rate=sr,
                    )
                    out_name = f"aug__{task.tag}__{base_name}.wav"
                else:
                    pcm = aug_adapter.float_to_pcm(y, sr)
                    result = aa_registry.apply(task.method or "", pcm, dict(task.params or {}))
                    y_aug = aug_adapter.pcm_to_float(result)
                    out_name = f"aug__{task.tag}__{base_name}.wav"
                s = qc.measure(y_aug, sr)
                out_path = out_dir / out_name
                save_wav(y_aug, out_path, sr)
                return (task.aug_type, task.aug_params, out_path, s, None)
            except Exception as e:
                return (task.aug_type, task.aug_params, None, None, str(e))  # type: ignore[return-value]

        if aug_tasks:
            with ThreadPoolExecutor(max_workers=4) as ex:
                raw = list(ex.map(_run_one, aug_tasks))
        else:
            raw = []

        for aug_type, aug_value, out_path, s, err in raw:
            if err:
                log.warning("[AUG FAIL] %s %s: %s", aug_type, aug_value, err)
                continue
            if out_path is None:
                continue
            written_paths.append(out_path)
            aug_results.append((aug_type, aug_value, out_path, s, None))

        # DB transaction
        repo.insert_recording(
            db,
            speaker_id=speaker.id,
            task_item_id=task_item_id,
            group_id=group_id,
            category=category,
            wake_word=wake_word,
            is_original=True,
            aug_type="orig",
            aug_params="",
            orig_path=orig_path_rel,
            file_path=orig_path_rel,
            duration=stats["duration"],
            peak_dbfs=stats["peak_dbfs"],
            rms_dbfs=stats["rms_dbfs"],
            recorded_at=now,
        )

        for aug_type, aug_value, out_path, s, _ in aug_results:
            rel = out_path.relative_to(PROJECT_ROOT).as_posix()
            repo.insert_recording(
                db,
                speaker_id=speaker.id,
                task_item_id=task_item_id,
                group_id=group_id,
                category=category,
                wake_word=wake_word,
                is_original=False,
                aug_type=aug_type,
                aug_params=aug_value,
                orig_path=orig_path_rel,
                file_path=rel,
                duration=s["duration"],
                peak_dbfs=s["peak_dbfs"],
                rms_dbfs=s["rms_dbfs"],
                recorded_at=now,
            )

        db.commit()
    except Exception as e:
        db.rollback()
        for p in written_paths:
            try:
                if p.exists():
                    os.remove(p)
            except OSError:
                pass
        log.exception("[SUBMIT FAIL] %s", e)
        return RecordingResult(success=False, code="record.error.save_failed")

    log.info(
        "[OK] name=%s cat=%s text=%s group=%s +%d aug (librosa=%d audio_aug=%d)",
        name,
        category,
        wake_word,
        group_id,
        len(aug_results),
        librosa_n,
        audio_aug_n,
    )

    return RecordingResult(
        success=True,
        code="record.success.saved",
        params={
            "group_id": group_id,
            "duration": stats["duration"],
            "aug_count": len(aug_results),
        },
        group_id=group_id,
        aug_count=len(aug_results),
    )
