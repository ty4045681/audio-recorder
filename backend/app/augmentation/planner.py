"""Unified augmentation task planning for librosa + audio_aug."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

from app.augmentation.audio_aug.params import params_id, serialize_params
from app.augmentation.audio_aug.registry import METHOD_REGISTRY
from app.augmentation.librosa import fmt_pitch, fmt_speed, fmt_vol
from app.augmentation.recipe import resolve_param_set
from app.core.config import get_settings


@dataclass(frozen=True)
class AugTask:
    engine: Literal["librosa", "audio_aug"]
    aug_type: str
    aug_params: str
    tag: str
    transforms: list[tuple[str, float]] | None = None
    method: str | None = None
    params: dict[str, Any] | None = None


def plan_librosa_tasks(category: str) -> list[AugTask]:
    settings = get_settings()
    aug_cfg = settings["augmentations"]

    if category not in aug_cfg["enabled_categories"]:
        return []

    dims = aug_cfg["per_category"].get(category, [])
    if not dims:
        return []

    vol_list = aug_cfg["volume_db"] if "volume" in dims else [None]
    pitch_list = aug_cfg["pitch_semitones"] if "pitch" in dims else [None]
    speed_list = aug_cfg["speed"] if "speed" in dims else [None]

    tasks: list[AugTask] = []
    for v in vol_list:
        for p in pitch_list:
            for s in speed_list:
                if v is None and p is None and s is None:
                    continue
                parts: list[tuple[str, float]] = []
                tag_parts: list[str] = []
                if s is not None:
                    parts.append(("speed", s))
                    tag_parts.append(fmt_speed(s))
                if p is not None:
                    parts.append(("pitch", p))
                    tag_parts.append(fmt_pitch(p))
                if v is not None:
                    parts.append(("volume", v))
                    tag_parts.append(fmt_vol(v))

                aug_type = "_".join(t[0] for t in parts)
                aug_value = "_".join(f"{t[0]}={t[1]}" for t in parts)
                tag = "_".join(tag_parts)
                tasks.append(
                    AugTask(
                        engine="librosa",
                        aug_type=aug_type,
                        aug_params=aug_value,
                        tag=tag,
                        transforms=parts,
                    )
                )
    return tasks


def plan_audio_aug_tasks(category: str) -> list[AugTask]:
    settings = get_settings()
    aug_cfg = settings["augmentations"]
    aa_cfg = aug_cfg.get("audio_aug") or {}

    if category not in aa_cfg.get("enabled_categories", []):
        return []

    per_category = aa_cfg.get("per_category") or {}
    category_methods = per_category.get(category) or {}
    if not isinstance(category_methods, dict):
        return []

    tasks: list[AugTask] = []
    for method, param_sets in category_methods.items():
        if method not in METHOD_REGISTRY:
            continue
        if not isinstance(param_sets, list):
            continue
        for raw in param_sets:
            if not isinstance(raw, dict):
                continue
            params = resolve_param_set(raw)
            pid = params_id(params)
            tasks.append(
                AugTask(
                    engine="audio_aug",
                    aug_type=method,
                    aug_params=serialize_params(params),
                    tag=f"aa_{method}__{pid}",
                    method=method,
                    params=params,
                )
            )
    return tasks


def plan_all_augmentations(category: str) -> list[AugTask]:
    return plan_librosa_tasks(category) + plan_audio_aug_tasks(category)


def plan_augmentations(category: str) -> list[tuple[str, str, list[tuple[str, float]], str]]:
    """Backward-compatible librosa-only task tuples."""
    return [
        (t.aug_type, t.aug_params, t.transforms or [], t.tag)
        for t in plan_librosa_tasks(category)
    ]
