"""Load wake_words.yaml and expose typed settings."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

def _detect_project_root() -> Path:
    here = Path(__file__).resolve().parent
    for ancestor in (here, *here.parents):
        if (ancestor / "config" / "wake_words.yaml").is_file():
            return ancestor
    return here.parents[3]


PROJECT_ROOT = _detect_project_root()
CONFIG_PATH = PROJECT_ROOT / "config" / "wake_words.yaml"
DATA_DIR = PROJECT_ROOT / "data"
DB_PATH = DATA_DIR / "app.db"
RECORD_DATA_DIR = DATA_DIR / "record_data"
SAMPLES_DIR = DATA_DIR / "samples"
EXPORTS_DIR = DATA_DIR / "exports"

CSV_HEADERS = [
    "姓名", "性别", "年龄段", "录音环境", "麦克风距离",
    "类别", "唤醒词",
    "是否原始", "增广类型", "增广参数",
    "录音时间", "录音组ID",
    "原始音频路径", "当前音频路径",
    "时长(s)", "峰值dBFS", "RMS_dBFS",
]


@lru_cache
def load_config(path: Path | None = None) -> dict[str, Any]:
    cfg_path = path or CONFIG_PATH
    with open(cfg_path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def get_settings() -> dict[str, Any]:
    cfg = load_config()
    return {
        "project_root": str(PROJECT_ROOT),
        "sample_rate": int(cfg["output"]["sample_rate"]),
        "channels": int(cfg["output"]["channels"]),
        "categories": cfg["categories"],
        "augmentations": cfg["augmentations"],
        "quality_check": cfg["quality_check"],
        "history_limit": int(cfg["ui"]["history_limit"]),
    }
