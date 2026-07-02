"""narrowband — simulate telephone/narrowband audio via resample down-and-back."""

from __future__ import annotations

from typing import Any

from app.augmentation.audio_aug.dsp import apply_channelwise, resample_to_rate
from app.augmentation.audio_aug.params import param_int
from app.augmentation.audio_aug.pcm import Pcm16Wav


def transform(wav: Pcm16Wav, params: dict[str, Any]) -> Pcm16Wav:
    target_rate = param_int(params, "target_sample_rate", 8000)
    if not 1000 <= target_rate < wav.sample_rate:
        raise ValueError("target_sample_rate must be lower than the source sample rate")
    return apply_channelwise(wav, lambda channel: resample_to_rate(channel, wav.sample_rate, target_rate))
