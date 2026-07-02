"""band_limit — restrict signal bandwidth via low-pass band limiting."""

from __future__ import annotations

from typing import Any

from scipy import signal

from app.augmentation.audio_aug.dsp import apply_channelwise, lowpass_fft, resample_to_rate
from app.augmentation.audio_aug.params import param_float, param_int, require_range
from app.augmentation.audio_aug.pcm import Pcm16Wav


def transform(wav: Pcm16Wav, params: dict[str, Any]) -> Pcm16Wav:
    mode = str(params.get("mode", params.get("limit", "freq")))
    nyquist = wav.sample_rate / 2
    cutoff_hz = require_range(
        "cutoff_hz",
        param_float(params, "cutoff_hz", min(4000.0, nyquist - 1)),
        20.0,
        nyquist - 1,
    )

    if mode == "freq":
        return apply_channelwise(wav, lambda channel: lowpass_fft(channel, wav.sample_rate, cutoff_hz))

    if mode == "iir":
        order = int(require_range("filter_order", param_float(params, "filter_order", 6), 1, 12))
        sos = signal.butter(order, cutoff_hz / nyquist, btype="lowpass", output="sos")

        def ch(channel):
            if channel.shape[0] > order * 6:
                return signal.sosfiltfilt(sos, channel)
            return signal.sosfilt(sos, channel)

        return apply_channelwise(wav, ch)

    if mode == "resample":
        target_rate = param_int(
            params,
            "target_sample_rate",
            max(1000, min(wav.sample_rate - 1, int(cutoff_hz * 2))),
        )
        if not 1000 <= target_rate < wav.sample_rate:
            raise ValueError("target_sample_rate must be lower than the source sample rate")
        return apply_channelwise(wav, lambda channel: resample_to_rate(channel, wav.sample_rate, target_rate))

    raise ValueError("mode must be one of: freq, iir, resample")
