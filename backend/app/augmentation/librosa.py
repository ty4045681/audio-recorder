"""Librosa volume / pitch / speed augmentation."""

from __future__ import annotations

import librosa
import numpy as np

from app.schemas.config import DEFAULT_SAMPLE_RATE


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


def aug_pitch(y: np.ndarray, semitones: float, sample_rate: int = DEFAULT_SAMPLE_RATE) -> np.ndarray:
    return librosa.effects.pitch_shift(y, sr=sample_rate, n_steps=semitones).astype(np.float32)


def aug_speed(y: np.ndarray, rate: float) -> np.ndarray:
    return librosa.effects.time_stretch(y, rate=rate).astype(np.float32)


def apply_transforms(
    y: np.ndarray,
    transforms: list[tuple[str, float]],
    *,
    clip_after_volume: bool = True,
    sample_rate: int = DEFAULT_SAMPLE_RATE,
) -> np.ndarray:
    out = y
    for name, value in transforms:
        if name == "speed":
            out = aug_speed(out, value)
        elif name == "pitch":
            out = aug_pitch(out, value, sample_rate)
        elif name == "volume":
            out = aug_volume(out, value, clip=clip_after_volume)
    return out
