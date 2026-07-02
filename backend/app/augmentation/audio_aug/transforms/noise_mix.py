"""noise_mix — add Gaussian noise at a target SNR."""

from __future__ import annotations

from typing import Any

import numpy as np

from app.augmentation.audio_aug.dsp import db2amp
from app.augmentation.audio_aug.params import param_float, require_range, rng_from_params
from app.augmentation.audio_aug.pcm import Pcm16Wav


def transform(wav: Pcm16Wav, params: dict[str, Any]) -> Pcm16Wav:
    snr_db = require_range("snr_db", param_float(params, "snr_db", 20.0), -5.0, 40.0)
    if wav.samples.size == 0:
        return wav
    rng = rng_from_params(params)
    signal_rms = float(np.sqrt(np.mean(np.square(wav.samples))))
    noise_rms = signal_rms / db2amp(snr_db) if signal_rms > 0 else 100.0
    noise = rng.normal(0.0, noise_rms, size=wav.samples.shape)
    return Pcm16Wav(
        channels=wav.channels,
        sample_rate=wav.sample_rate,
        samples=wav.samples + noise,
    )
