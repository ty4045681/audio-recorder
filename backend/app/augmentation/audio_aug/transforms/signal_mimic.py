"""signal_mimic — probabilistic chain of degradations."""

from __future__ import annotations

from typing import Any

from app.augmentation.audio_aug.params import param_float, rng_from_params
from app.augmentation.audio_aug.pcm import Pcm16Wav
from app.augmentation.audio_aug.transforms import band_limit, narrowband, spectral_mask, subband_eq


def transform(wav: Pcm16Wav, params: dict[str, Any]) -> Pcm16Wav:
    rng = rng_from_params(params)
    output = wav
    applied = False

    def child_seed() -> int:
        return int(rng.integers(0, 2**31 - 1))

    if rng.random() < param_float(params, "subband_probability", 0.4):
        output = subband_eq.transform(output, {"seed": child_seed()})
        applied = True

    if output.samples.size and rng.random() < param_float(params, "mute_probability", 0.1):
        samples = output.samples.copy()
        frame_count = samples.shape[0]
        start = int(rng.integers(0, max(1, frame_count // 2)))
        length = int(rng.integers(max(1, frame_count // 20), max(2, frame_count // 4)))
        samples[start : min(frame_count, start + length), :] = 0
        output = Pcm16Wav(channels=output.channels, sample_rate=output.sample_rate, samples=samples)
        applied = True

    if rng.random() < param_float(params, "band_limit_probability", 0.5):
        cutoff_upper = int(min((output.sample_rate / 2) - 1, 4500))
        if cutoff_upper >= 20:
            cutoff_lower = min(3000, max(20, int(cutoff_upper * 0.5)))
            cutoff_hz = int(rng.integers(cutoff_lower, cutoff_upper + 1))
            output = band_limit.transform(output, {"mode": "freq", "cutoff_hz": cutoff_hz})
            applied = True

    if rng.random() < param_float(params, "spectral_mask_probability", 0.1):
        output = spectral_mask.transform(output, {"seed": child_seed()})
        applied = True

    if rng.random() < param_float(params, "narrowband_probability", 0.2) and output.sample_rate > 8000:
        output = narrowband.transform(output, {"target_sample_rate": 8000})
        applied = True

    if not applied:
        output = subband_eq.transform(output, {"seed": child_seed()})

    return output
