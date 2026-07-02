"""spectral_mask — SpecAugment-style time/frequency masking in the STFT domain."""

from __future__ import annotations

from typing import Any

import numpy as np

from app.augmentation.audio_aug.dsp import apply_channelwise, istft, stft
from app.augmentation.audio_aug.params import param_float, require_range, rng_from_params
from app.augmentation.audio_aug.pcm import Pcm16Wav


def transform(wav: Pcm16Wav, params: dict[str, Any]) -> Pcm16Wav:
    rng = rng_from_params(params)
    frequency_masks = int(require_range("frequency_masks", param_float(params, "frequency_masks", 2), 1, 8))
    time_masks = int(require_range("time_masks", param_float(params, "time_masks", 1), 0, 8))
    min_gain = require_range("min_gain", param_float(params, "min_gain", 0.05), 0.0, 1.0)
    max_gain = require_range("max_gain", param_float(params, "max_gain", 0.6), min_gain, 1.0)

    def channel_transform(channel: np.ndarray) -> np.ndarray:
        freqs, times, spectrum, stft_p = stft(channel, wav.sample_rate)
        mask = np.ones(spectrum.shape, dtype=np.float64)
        for _ in range(frequency_masks):
            width = int(rng.integers(max(1, len(freqs) // 24), max(2, len(freqs) // 5)))
            start = int(rng.integers(0, max(1, len(freqs) - width + 1)))
            mask[start : start + width, :] *= float(rng.uniform(min_gain, max_gain))
        for _ in range(time_masks):
            width = int(rng.integers(1, max(2, len(times) // 4 + 1)))
            start = int(rng.integers(0, max(1, len(times) - width + 1)))
            mask[:, start : start + width] *= float(rng.uniform(min_gain, max_gain))
        return istft(spectrum * mask, wav.sample_rate, stft_p, channel.shape[0])

    return apply_channelwise(wav, channel_transform)
