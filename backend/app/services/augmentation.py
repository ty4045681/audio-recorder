"""Backward-compatible re-exports; see app.augmentation."""

from app.augmentation.librosa import (
    apply_transforms,
    aug_pitch,
    aug_speed,
    aug_volume,
    fmt_pitch,
    fmt_speed,
    fmt_vol,
)
from app.augmentation.planner import (
    AugTask,
    plan_all_augmentations,
    plan_audio_aug_tasks,
    plan_augmentations,
    plan_librosa_tasks,
)

__all__ = [
    "AugTask",
    "apply_transforms",
    "aug_pitch",
    "aug_speed",
    "aug_volume",
    "fmt_pitch",
    "fmt_speed",
    "fmt_vol",
    "plan_all_augmentations",
    "plan_augmentations",
    "plan_audio_aug_tasks",
    "plan_librosa_tasks",
]
