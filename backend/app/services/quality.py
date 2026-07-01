"""Audio measurement and quality checks."""

from __future__ import annotations

import numpy as np
import librosa

from app.core.config import get_settings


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


def quality_check(y: np.ndarray, category: str) -> tuple[bool, list[str], dict[str, float]]:
    settings = get_settings()
    categories = settings["categories"]
    qc_cfg = settings["quality_check"]
    stats = measure(y)
    errors: list[str] = []

    cat_cfg = categories[category]
    min_dur, max_dur = cat_cfg.get("duration_range", [0.5, 2.5])

    if stats["duration"] < min_dur:
        errors.append(
            f"⏱ 录音过短：{stats['duration']:.2f}s（要求 {min_dur}–{max_dur}s）。请按提示语完整朗读。"
        )
    elif stats["duration"] > max_dur:
        errors.append(
            f"⏱ 录音过长：{stats['duration']:.2f}s（要求 {min_dur}–{max_dur}s）。请只朗读一遍、不要拖音。"
        )

    if stats["peak_dbfs"] > qc_cfg["max_peak_dbfs"]:
        errors.append(
            f"🔊 存在削波/过载（峰值 {stats['peak_dbfs']:.2f} dBFS > {qc_cfg['max_peak_dbfs']} dBFS）。"
            "请离麦克风远一些或调低输入增益。"
        )

    if stats["peak_dbfs"] < qc_cfg["min_peak_dbfs"]:
        errors.append(
            f"🔉 峰值过低（{stats['peak_dbfs']:.2f} dBFS < {qc_cfg['min_peak_dbfs']} dBFS）。"
            "请离麦克风近一些或调高输入增益。"
        )

    if stats["rms_dbfs"] < qc_cfg["min_rms_dbfs"]:
        errors.append(
            f"🤫 整体音量过低（RMS {stats['rms_dbfs']:.2f} dBFS < {qc_cfg['min_rms_dbfs']} dBFS）。"
            "是不是没说话？请重新录制。"
        )

    if stats["nonsilent_ratio"] < qc_cfg["min_nonsilent_ratio"]:
        errors.append(
            f"🔇 非静音占比仅 {stats['nonsilent_ratio'] * 100:.0f}% "
            f"< {qc_cfg['min_nonsilent_ratio'] * 100:.0f}%。录音里大部分都是静音。"
        )

    return len(errors) == 0, errors, stats
