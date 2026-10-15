"""Repository paths, and the one reader for the seed YAML."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml

ENV_ROOT = "AUDIO_RECORDER_ROOT"


def project_root(module_dir: Path, env_root: str | None = None) -> Path:
    """The directory that holds config/ and data/.

    A source checkout keeps the package at <root>/backend/app, while the image copies it to
    <root>/app, so the package sits one level shallower there. Counting from the package rather
    than from the module covers both, and AUDIO_RECORDER_ROOT covers anything else.
    """
    if env_root:
        return Path(env_root).expanduser().resolve()
    package = Path(module_dir).resolve().parent
    above = package.parent
    return above.parent if above.name == "backend" else above


PROJECT_ROOT = project_root(Path(__file__).parent, os.environ.get(ENV_ROOT))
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


def load_config(path: Path | None = None) -> dict[str, Any]:
    """The seed reads the YAML once, here; nothing else opens it."""
    with open(path or CONFIG_PATH, encoding="utf-8") as f:
        return yaml.safe_load(f)
