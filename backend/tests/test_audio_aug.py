"""Tests for audio_aug transforms and planner."""

from __future__ import annotations

import numpy as np
import pytest

from app.augmentation import adapter, planner
from app.augmentation.audio_aug import registry as aa_registry
from app.augmentation.audio_aug.pcm import Pcm16Wav
from app.services import augmentation as aug


def _tone(duration: float = 1.0, freq: float = 440.0, amp: float = 0.5) -> np.ndarray:
    sr = 16000
    t = np.linspace(0, duration, int(sr * duration), endpoint=False)
    return (amp * np.sin(2 * np.pi * freq * t)).astype(np.float32)


def _pcm_from_float(y: np.ndarray, sample_rate: int = 16000) -> Pcm16Wav:
    return adapter.float_to_pcm(y, sample_rate)


@pytest.mark.parametrize(
    "method,params",
    [
        ("volume_gain", {"gain_db": 6}),
        ("speed_change", {"speed_factor": 1.1}),
        ("noise_mix", {"snr_db": 15, "seed": 0}),
        ("subband_eq", {"seed": 0}),
        ("band_limit", {"mode": "freq", "cutoff_hz": 4000}),
        ("narrowband", {"target_sample_rate": 8000}),
        ("spectral_mask", {"seed": 0}),
        ("amp_distortion", {"distortion_type": "max_distortion", "seed": 0}),
        ("signal_mimic", {"seed": 0}),
    ],
)
def test_audio_aug_transforms_smoke(method, params):
    y = _tone(duration=0.5, amp=0.3)
    pcm = _pcm_from_float(y)
    result = aa_registry.apply(method, pcm, params)
    out = adapter.pcm_to_float(result)
    assert out.dtype == np.float32
    assert len(out) > 0


def test_plan_librosa_positive(seed_config):
    tasks = planner.plan_librosa_tasks(seed_config, "positive")
    assert len(tasks) == 48
    assert all(t.engine == "librosa" for t in tasks)


def test_plan_audio_aug_positive(seed_config):
    tasks = planner.plan_audio_aug_tasks(seed_config, "positive")
    assert len(tasks) == 10
    assert all(t.engine == "audio_aug" for t in tasks)
    methods = {t.method for t in tasks}
    assert methods == set(aa_registry.METHOD_REGISTRY.keys())


def test_plan_audio_aug_near_negative(seed_config):
    tasks = planner.plan_audio_aug_tasks(seed_config, "near_negative")
    assert len(tasks) == 1
    assert tasks[0].method == "noise_mix"


def test_plan_all_augmentations_positive(seed_config):
    tasks = planner.plan_all_augmentations(seed_config, "positive")
    assert len(tasks) == 58


def test_plan_augmentations_backward_compat(seed_config):
    legacy = aug.plan_augmentations(seed_config, "positive")
    assert len(legacy) == 48
    assert all(len(t) == 4 for t in legacy)


def test_plan_augmentations_free_speech_empty(seed_config):
    assert planner.plan_all_augmentations(seed_config, "free_speech") == []
    assert aug.plan_augmentations(seed_config, "free_speech") == []
