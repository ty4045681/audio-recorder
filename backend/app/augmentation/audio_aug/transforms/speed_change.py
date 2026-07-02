"""speed_change — resample in time to play faster/slower (pitch shifts too)."""

from __future__ import annotations

from typing import Any

import numpy as np

from app.augmentation.audio_aug.params import param_float, require_range
from app.augmentation.audio_aug.pcm import Pcm16Wav


def transform(wav: Pcm16Wav, params: dict[str, Any]) -> Pcm16Wav:
    speed_factor = require_range("speed_factor", param_float(params, "speed_factor", 1.0), 0.5, 2.0)
    if speed_factor == 1.0:
        raise ValueError("speed_factor must not be 1 for a generated variant")
    if wav.samples.size == 0:
        return wav
    frame_count = wav.samples.shape[0]
    output_frame_count = max(1, int(round(frame_count / speed_factor)))
    source_positions = np.arange(frame_count, dtype=np.float64)
    output_positions = np.clip(
        np.arange(output_frame_count, dtype=np.float64) * speed_factor, 0, frame_count - 1
    )
    output = [
        np.interp(output_positions, source_positions, wav.samples[:, channel])
        for channel in range(wav.channels)
    ]
    return Pcm16Wav(
        channels=wav.channels,
        sample_rate=wav.sample_rate,
        samples=np.column_stack(output),
    )
