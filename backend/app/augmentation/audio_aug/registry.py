"""Registry of all audio_aug transform methods."""

from __future__ import annotations

from typing import Any, Callable

import numpy as np

from app.augmentation.audio_aug.pcm import Pcm16Wav
from app.augmentation.audio_aug.transforms import (
    amp_distortion,
    band_limit,
    narrowband,
    noise_mix,
    signal_mimic,
    spectral_mask,
    speed_change,
    subband_eq,
    volume_gain,
)

TransformFn = Callable[[Pcm16Wav, dict[str, Any]], Pcm16Wav]

METHOD_REGISTRY: dict[str, TransformFn] = {
    "volume_gain": volume_gain.transform,
    "speed_change": speed_change.transform,
    "noise_mix": noise_mix.transform,
    "subband_eq": subband_eq.transform,
    "band_limit": band_limit.transform,
    "narrowband": narrowband.transform,
    "spectral_mask": spectral_mask.transform,
    "amp_distortion": amp_distortion.transform,
    "signal_mimic": signal_mimic.transform,
}


def apply(method: str, wav: Pcm16Wav, params: dict[str, Any]) -> Pcm16Wav:
    fn = METHOD_REGISTRY.get(method)
    if fn is None:
        raise ValueError(f"unknown audio_aug method: {method}")
    return fn(wav, params)


def validate_params(method: str, params: dict[str, Any], sample_rate: int) -> None:
    """The transform is the schema; run its own parsing rules against a probe buffer."""
    fn = METHOD_REGISTRY.get(method)
    if fn is None:
        raise ValueError(f"unknown audio_aug method: {method}")
    frames = max(1, int(sample_rate * 0.25))
    probe = Pcm16Wav(channels=1, sample_rate=sample_rate, samples=np.zeros((frames, 1)))
    fn(probe, params)
