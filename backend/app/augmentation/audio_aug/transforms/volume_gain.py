"""volume_gain — scale amplitude by a fixed dB gain."""

from __future__ import annotations

from typing import Any

from app.augmentation.audio_aug.dsp import db2amp
from app.augmentation.audio_aug.params import param_float, require_range
from app.augmentation.audio_aug.pcm import Pcm16Wav


def transform(wav: Pcm16Wav, params: dict[str, Any]) -> Pcm16Wav:
    gain_db = require_range("gain_db", param_float(params, "gain_db", 0.0), -30.0, 30.0)
    if gain_db == 0.0:
        raise ValueError("gain_db must not be 0 for a generated variant")
    factor = db2amp(gain_db)
    return Pcm16Wav(channels=wav.channels, sample_rate=wav.sample_rate, samples=wav.samples * factor)
