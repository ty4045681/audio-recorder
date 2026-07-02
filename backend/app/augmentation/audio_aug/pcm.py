"""16-bit PCM WAV data container."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

PCM16_MIN = -32768
PCM16_MAX = 32767


@dataclass(frozen=True)
class Pcm16Wav:
    channels: int
    sample_rate: int
    samples: np.ndarray  # shape (frames, channels), float64


def clamp_pcm16(samples: np.ndarray) -> np.ndarray:
    return np.clip(np.rint(samples), PCM16_MIN, PCM16_MAX)
