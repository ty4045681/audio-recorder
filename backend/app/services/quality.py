"""Audio measurement and quality checks."""

from __future__ import annotations

import librosa
import numpy as np

from app.schemas.api import QcIssue
from app.schemas.config import DEFAULT_SAMPLE_RATE, TaskConfig

DEFAULT_DURATION_RANGE = (0.5, 2.5)


def measure(y: np.ndarray, sample_rate: int = DEFAULT_SAMPLE_RATE) -> dict[str, float]:
    if len(y) == 0:
        return {"duration": 0.0, "peak_dbfs": -120.0, "rms_dbfs": -120.0, "nonsilent_ratio": 0.0}
    duration = len(y) / sample_rate
    peak = float(np.max(np.abs(y)))
    rms = float(np.sqrt(np.mean(y ** 2)))
    peak_dbfs = 20 * np.log10(peak + 1e-12)
    rms_dbfs = 20 * np.log10(rms + 1e-12)

    frame_len = int(0.025 * sample_rate)
    hop_len = int(0.010 * sample_rate)
    if len(y) < frame_len:
        nonsilent_ratio = 0.0
    else:
        frames = librosa.util.frame(y, frame_length=frame_len, hop_length=hop_len)
        frame_rms = np.sqrt(np.mean(frames ** 2, axis=0))
        frame_dbfs = 20 * np.log10(frame_rms + 1e-12)
        nonsilent_ratio = float(np.mean(frame_dbfs > -50.0))

    return {
        "duration": duration,
        "peak_dbfs": peak_dbfs,
        "rms_dbfs": rms_dbfs,
        "nonsilent_ratio": nonsilent_ratio,
    }


def quality_check(
    y: np.ndarray,
    config: TaskConfig,
    category: str,
    sample_rate: int = DEFAULT_SAMPLE_RATE,
) -> tuple[bool, list[QcIssue], dict[str, float]]:
    """Judges one take against one task's frozen thresholds."""
    settings = config.quality
    stats = measure(y, sample_rate)
    errors: list[QcIssue] = []

    cat_cfg = config.categories.get(category)
    if cat_cfg is None:
        min_dur, max_dur = DEFAULT_DURATION_RANGE
    else:
        min_dur, max_dur = cat_cfg.duration_min, cat_cfg.duration_max

    if stats["duration"] < min_dur:
        errors.append(
            QcIssue(
                code="qc.too_short",
                params={"duration": stats["duration"], "min": min_dur, "max": max_dur},
            )
        )
    elif stats["duration"] > max_dur:
        errors.append(
            QcIssue(
                code="qc.too_long",
                params={"duration": stats["duration"], "min": min_dur, "max": max_dur},
            )
        )

    if stats["peak_dbfs"] > settings.max_peak_dbfs:
        errors.append(
            QcIssue(
                code="qc.clipping",
                params={"peak": stats["peak_dbfs"], "max": settings.max_peak_dbfs},
            )
        )

    if stats["peak_dbfs"] < settings.min_peak_dbfs:
        errors.append(
            QcIssue(
                code="qc.peak_too_low",
                params={"peak": stats["peak_dbfs"], "min": settings.min_peak_dbfs},
            )
        )

    if stats["rms_dbfs"] < settings.min_rms_dbfs:
        errors.append(
            QcIssue(
                code="qc.rms_too_low",
                params={"rms": stats["rms_dbfs"], "min": settings.min_rms_dbfs},
            )
        )

    if stats["nonsilent_ratio"] < settings.min_nonsilent_ratio:
        errors.append(
            QcIssue(
                code="qc.too_much_silence",
                params={
                    "ratio": stats["nonsilent_ratio"],
                    "min": settings.min_nonsilent_ratio,
                },
            )
        )

    return len(errors) == 0, errors, stats
