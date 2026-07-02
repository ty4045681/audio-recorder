"""DSP primitives shared across audio_aug transforms."""

from __future__ import annotations

import math
from typing import Callable

import numpy as np
from scipy import signal

from app.augmentation.audio_aug.pcm import Pcm16Wav


def match_length(samples: np.ndarray, frame_count: int) -> np.ndarray:
    if samples.shape[0] == frame_count:
        return samples
    if samples.shape[0] > frame_count:
        return samples[:frame_count]
    if samples.shape[0] == 0:
        return np.zeros(frame_count, dtype=np.float64)
    return np.pad(samples, (0, frame_count - samples.shape[0]), mode="edge")


def apply_channelwise(wav_data: Pcm16Wav, transform: Callable[[np.ndarray], np.ndarray]) -> Pcm16Wav:
    if wav_data.samples.size == 0:
        return wav_data
    output = [
        match_length(
            np.asarray(transform(wav_data.samples[:, channel]), dtype=np.float64),
            wav_data.samples.shape[0],
        )
        for channel in range(wav_data.channels)
    ]
    return Pcm16Wav(channels=wav_data.channels, sample_rate=wav_data.sample_rate, samples=np.column_stack(output))


def stft_params(samples: np.ndarray) -> tuple[int, int, int]:
    nfft = 512
    nperseg = min(480, max(16, samples.shape[0]))
    hop = min(160, max(1, nperseg // 2))
    noverlap = nperseg - hop
    return nfft, nperseg, noverlap


def stft(samples: np.ndarray, sample_rate: int) -> tuple[np.ndarray, np.ndarray, np.ndarray, tuple[int, int, int]]:
    nfft, nperseg, noverlap = stft_params(samples)
    freqs, times, spectrum = signal.stft(
        samples,
        fs=sample_rate,
        window="hann",
        nperseg=nperseg,
        noverlap=noverlap,
        nfft=nfft,
        boundary="zeros",
        padded=True,
    )
    return freqs, times, spectrum, (nfft, nperseg, noverlap)


def istft(spectrum: np.ndarray, sample_rate: int, params: tuple[int, int, int], frame_count: int) -> np.ndarray:
    nfft, nperseg, noverlap = params
    _, output = signal.istft(
        spectrum,
        fs=sample_rate,
        window="hann",
        nperseg=nperseg,
        noverlap=noverlap,
        nfft=nfft,
        input_onesided=True,
        boundary=True,
    )
    return match_length(np.asarray(output, dtype=np.float64), frame_count)


def lowpass_fft(channel: np.ndarray, sample_rate: int, cutoff_hz: float) -> np.ndarray:
    spectrum = np.fft.rfft(channel)
    freqs = np.fft.rfftfreq(channel.shape[0], d=1.0 / sample_rate)
    spectrum[freqs > cutoff_hz] = 0
    return np.fft.irfft(spectrum, n=channel.shape[0])


def resample_to_rate(channel: np.ndarray, source_rate: int, target_rate: int) -> np.ndarray:
    down_gcd = math.gcd(source_rate, target_rate)
    downsampled = signal.resample_poly(channel, target_rate // down_gcd, source_rate // down_gcd)
    up_gcd = math.gcd(target_rate, source_rate)
    restored = signal.resample_poly(downsampled, source_rate // up_gcd, target_rate // up_gcd)
    return match_length(np.asarray(restored, dtype=np.float64), channel.shape[0])


def db2amp(db: float) -> float:
    return math.pow(10.0, db / 20.0)


def amp2db(amp: np.ndarray) -> np.ndarray:
    return 20.0 * np.log10(np.maximum(amp, 1e-12))
