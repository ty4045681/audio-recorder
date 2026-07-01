"""Volume / pitch / speed augmentation."""

from __future__ import annotations

import numpy as np
import librosa

from app.core.config import get_settings
from app.services.quality import get_sample_rate


def fmt_vol(v: float) -> str:
    return f"vol{'+' if v > 0 else ''}{v}dB"


def fmt_pitch(s: float) -> str:
    return f"pitch{'+' if s > 0 else ''}{s}st"


def fmt_speed(r: float) -> str:
    return f"speed{r}x"


def aug_volume(y: np.ndarray, db: float, clip: bool = True) -> np.ndarray:
    factor = 10 ** (db / 20.0)
    y2 = y * factor
    if clip:
        y2 = np.clip(y2, -1.0, 1.0)
    return y2.astype(np.float32)


def aug_pitch(y: np.ndarray, semitones: float) -> np.ndarray:
    sr = get_sample_rate()
    return librosa.effects.pitch_shift(y, sr=sr, n_steps=semitones).astype(np.float32)


def aug_speed(y: np.ndarray, rate: float) -> np.ndarray:
    return librosa.effects.time_stretch(y, rate=rate).astype(np.float32)


def plan_augmentations(category: str) -> list[tuple[str, str, list[tuple[str, float]], str]]:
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

    tasks: list[tuple[str, str, list[tuple[str, float]], str]] = []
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
                tasks.append((aug_type, aug_value, parts, tag))
    return tasks


def apply_transforms(y: np.ndarray, transforms: list[tuple[str, float]]) -> np.ndarray:
    settings = get_settings()
    aug_cfg = settings["augmentations"]
    out = y
    for name, value in transforms:
        if name == "speed":
            out = aug_speed(out, value)
        elif name == "pitch":
            out = aug_pitch(out, value)
        elif name == "volume":
            out = aug_volume(out, value, clip=aug_cfg.get("clip_after_volume", True))
    return out
