"""Audio measurement and quality checks."""

from __future__ import annotations

import numpy as np
import librosa

from app.core.config import get_settings
from app.schemas.api import QcIssue


def get_sample_rate() -> int:
    return get_settings()["sample_rate"]


def measure(y: np.ndarray) -> dict[str, float]:
    sr = get_sample_rate()
    if len(y) == 0:
        return {"duration": 0.0, "peak_dbfs": -120.0, "rms_dbfs": -120.0, "nonsilent_ratio": 0.0}
    duration = len(y) / sr
    peak = float(np.max(np.abs(y)))
    rms = float(np.sqrt(np.mean(y ** 2)))
    peak_dbfs = 20 * np.log10(peak + 1e-12)
    rms_dbfs = 20 * np.log10(rms + 1e-12)

    frame_len = int(0.025 * sr)
    hop_len = int(0.010 * sr)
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


def quality_check(y: np.ndarray, category: str) -> tuple[bool, list[QcIssue], dict[str, float]]:
    settings = get_settings()
    categories = settings["categories"]
    qc_cfg = settings["quality_check"]
    stats = measure(y)
    errors: list[QcIssue] = []

    cat_cfg = categories.get(category, {})
    min_dur, max_dur = cat_cfg.get("duration_range", [0.5, 2.5])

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

    if stats["peak_dbfs"] > qc_cfg["max_peak_dbfs"]:
        errors.append(
            QcIssue(
                code="qc.clipping",
                params={"peak": stats["peak_dbfs"], "max": qc_cfg["max_peak_dbfs"]},
            )
        )

    if stats["peak_dbfs"] < qc_cfg["min_peak_dbfs"]:
        errors.append(
            QcIssue(
                code="qc.peak_too_low",
                params={"peak": stats["peak_dbfs"], "min": qc_cfg["min_peak_dbfs"]},
            )
        )

    if stats["rms_dbfs"] < qc_cfg["min_rms_dbfs"]:
        errors.append(
            QcIssue(
                code="qc.rms_too_low",
                params={"rms": stats["rms_dbfs"], "min": qc_cfg["min_rms_dbfs"]},
            )
        )

    if stats["nonsilent_ratio"] < qc_cfg["min_nonsilent_ratio"]:
        errors.append(
            QcIssue(
                code="qc.too_much_silence",
                params={
                    "ratio": stats["nonsilent_ratio"],
                    "min": qc_cfg["min_nonsilent_ratio"],
                },
            )
        )

    return len(errors) == 0, errors, stats
