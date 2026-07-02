"""Convert between float32 mono arrays and Pcm16Wav."""

from __future__ import annotations

import numpy as np

from app.augmentation.audio_aug.pcm import PCM16_MAX, Pcm16Wav, clamp_pcm16


def float_to_pcm(y: np.ndarray, sample_rate: int) -> Pcm16Wav:
    samples = clamp_pcm16(y.astype(np.float64).reshape(-1, 1) * PCM16_MAX)
    return Pcm16Wav(channels=1, sample_rate=sample_rate, samples=samples)


def pcm_to_float(wav: Pcm16Wav) -> np.ndarray:
    if wav.samples.size == 0:
        return np.zeros(0, dtype=np.float32)
    channel = wav.samples[:, 0]
    return np.clip(channel / PCM16_MAX, -1.0, 1.0).astype(np.float32)
