"""subband_eq — random per-subband attenuation in the STFT domain."""

from __future__ import annotations

from typing import Any

import numpy as np

from app.augmentation.audio_aug.dsp import apply_channelwise, db2amp, istft, stft
from app.augmentation.audio_aug.params import param_float, rng_from_params
from app.augmentation.audio_aug.pcm import Pcm16Wav


def _generate_subband_bins(rng: np.random.Generator, bin_count: int) -> list[int]:
    boundaries = [0, 1]
    for index in range(2, 11):
        if index < 4:
            step = int(rng.integers(1, 3))
        elif index < 7:
            step = int(rng.integers(8, 10))
        elif index < 10:
            step = int(rng.integers(32, 64))
        else:
            step = bin_count
        boundaries.append(min(bin_count, boundaries[-1] + step))
    boundaries[-1] = bin_count
    deduped: list[int] = []
    for boundary in boundaries:
        if not deduped or boundary > deduped[-1]:
            deduped.append(boundary)
    if deduped[-1] != bin_count:
        deduped.append(bin_count)
    return deduped


def transform(wav: Pcm16Wav, params: dict[str, Any]) -> Pcm16Wav:
    rng = rng_from_params(params)
    low_min_db = param_float(params, "low_min_gain_db", -10.0)
    high_min_db = param_float(params, "high_min_gain_db", -20.0)

    def channel_transform(channel: np.ndarray) -> np.ndarray:
        freqs, _, spectrum, stft_p = stft(channel, wav.sample_rate)
        boundaries = _generate_subband_bins(rng, len(freqs))
        gains = np.ones(len(freqs), dtype=np.float64)
        for band_index, (start, end) in enumerate(zip(boundaries, boundaries[1:])):
            min_db = high_min_db if band_index >= len(boundaries) - 4 else low_min_db
            gain_db = float(rng.uniform(min_db, 0.0))
            gains[start:end] = db2amp(gain_db)
        return istft(spectrum * gains[:, None], wav.sample_rate, stft_p, channel.shape[0])

    return apply_channelwise(wav, channel_transform)
