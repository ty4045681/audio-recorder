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

CATEGORY_LABELS = {
    "positive": "正样本（完整唤醒词）",
    "near_negative": "近音负样本   ",
    "incomplete": "不完整唤醒   ",
    "free_speech": "自由说话     ",
}

CATEGORY_LEGEND = """
**四个类别说明：**
- **正样本（完整唤醒词）**：完整、标准地说出唤醒词 "Hey Eva"，是模型要识别的目标。
- **近音负样本**：与唤醒词发音接近但**不应该**触发的短语（如 "Hey Ava" / "Hey Eve"），用来测模型抗误唤醒能力。
- **不完整唤醒**：唤醒词的一部分（如只说 "Hey" 或只说 "Eva"），不应该触发唤醒。
- **自由说话**：连续说约 5 秒、内容中**不包含**唤醒词，模拟日常对话场景，评估误唤醒率。
"""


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
        "category_labels": CATEGORY_LABELS,
        "category_legend": CATEGORY_LEGEND.strip(),
    }
