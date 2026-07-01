"""
DEPRECATED: This Gradio app is superseded by the SvelteKit + FastAPI stack.
Run `make dev` from the project root. See README.md for setup.

KWS 测试集采集 + 自动数据增广

- 目标：为自定义唤醒词 (默认 "Hey Eva") 收集测试集音频
- 类别：positive / near_negative / incomplete / free_speech
- 后处理：volume / pitch / speed 增广（按配置）
- 输出：
    record_data/<category>/<wake_word>/<speaker_dir>/<filename>.wav
    record_data/recording_info.csv      (每条音频一行；含原始与所有增广)
    record_data/record_log.json         (每个 speaker 已录会话计数)
"""

import os
import sys
import uuid
import json
import logging
import csv
import shutil
import threading
import time
from datetime import datetime
from collections import defaultdict, deque
from contextlib import contextmanager
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import yaml
import librosa
import soundfile as sf
import gradio as gr

# ---------------------------- 平台 ----------------------------
if os.name == "nt":
    import msvcrt
else:
    import fcntl

# ---------------------------- 路径 ----------------------------
try:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
except NameError:
    BASE_DIR = os.getcwd()

CONFIG_PATH = os.path.join(BASE_DIR, "wake_words.yaml")
TIPS_FILE = os.path.join(BASE_DIR, "kws_tips.txt")

# ---------------------------- 日志 ----------------------------
date = datetime.now().strftime('%Y%m%d')
logging.basicConfig(
    filename=os.path.join(BASE_DIR, f'kws_collector_{date}.log'),
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    encoding='utf-8'
)
log = logging.getLogger(__name__)

os.environ["no_proxy"] = "localhost,127.0.0.1,::1"


# ============================================================
# 1. 配置加载
# ============================================================
def load_config(path=CONFIG_PATH):
    with open(path, "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    return cfg


CONFIG = load_config()

SAMPLE_RATE = int(CONFIG["output"]["sample_rate"])
CHANNELS = int(CONFIG["output"]["channels"])
RECORD_DATA_DIR = os.path.join(BASE_DIR, CONFIG["output"]["record_data_dir"])
RECORDING_INFO_CSV = os.path.join(BASE_DIR, CONFIG["output"]["recording_info_csv"])
RECORD_LOG_JSON = os.path.join(BASE_DIR, CONFIG["output"]["record_log_json"])
HISTORY_LIMIT = int(CONFIG["ui"]["history_limit"])

CATEGORIES = CONFIG["categories"]            # dict: name -> {repeats_per_speaker, items, ...}
AUG_CFG = CONFIG["augmentations"]
QC_CFG = CONFIG["quality_check"]

# 类别中文显示名（仅用于 UI 显示；后端逻辑、文件路径、CSV 仍使用英文 key）
CATEGORY_LABELS = {
    "positive":      "正样本（完整唤醒词）",
    "near_negative": "近音负样本   ",
    "incomplete":    "不完整唤醒   ",
    "free_speech":   "自由说话     ",
}

# 进度条上方的类别含义说明
CATEGORY_LEGEND_MD = """
**四个类别说明：**
- **正样本（完整唤醒词）**：完整、标准地说出唤醒词 "Hey Eva"，是模型要识别的目标。
- **近音负样本**：与唤醒词发音接近但**不应该**触发的短语（如 "Hey Ava" / "Hey Eve"），用来测模型抗误唤醒能力。
- **不完整唤醒**：唤醒词的一部分（如只说 "Hey" 或只说 "Eva"），不应该触发唤醒。
- **自由说话**：连续说约 5 秒、内容中**不包含**唤醒词，模拟日常对话场景，评估误唤醒率。
"""


# ============================================================
# 2. 并发安全 (复用原脚本设计)
# ============================================================
STATE_LOCK = threading.RLock()


@contextmanager
def file_lock(lock_path: str):
    os.makedirs(os.path.dirname(lock_path) or ".", exist_ok=True)
    f = open(lock_path, "a+b")
    try:
        if os.name == "nt":
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_LOCK, 1)
        else:
            fcntl.flock(f.fileno(), fcntl.LOCK_EX)
        yield
    finally:
        try:
            if os.name == "nt":
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(f.fileno(), fcntl.LOCK_UN)
        finally:
            f.close()


def safe_write_json(path: str, data):
    lock_path = path + ".lock"
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with STATE_LOCK, file_lock(lock_path):
        tmp_path = path + ".tmp"
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp_path, path)


def safe_read_json(path: str):
    if not os.path.exists(path):
        return {}
    lock_path = path + ".lock"
    with STATE_LOCK, file_lock(lock_path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f) or {}
        except Exception as e:
            log.warning(f"读取 json 失败 {path}: {e}")
            return {}


CSV_HEADERS = [
    "姓名", "性别", "年龄段", "录音环境", "麦克风距离",
    "类别", "唤醒词",
    "是否原始", "增广类型", "增广参数",
    "录音时间", "录音组ID",
    "原始音频路径", "当前音频路径",
    "时长(s)", "峰值dBFS", "RMS_dBFS",
]


def ensure_recording_info_csv():
    os.makedirs(os.path.dirname(RECORDING_INFO_CSV), exist_ok=True)
    if not os.path.exists(RECORDING_INFO_CSV):
        lock_path = RECORDING_INFO_CSV + ".lock"
        with STATE_LOCK, file_lock(lock_path):
            with open(RECORDING_INFO_CSV, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f)
                writer.writerow(CSV_HEADERS)


def safe_append_csv_rows(rows):
    ensure_recording_info_csv()
    lock_path = RECORDING_INFO_CSV + ".lock"
    with STATE_LOCK, file_lock(lock_path):
        with open(RECORDING_INFO_CSV, "a", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            for row in rows:
                writer.writerow(row)


def safe_read_csv_rows():
    ensure_recording_info_csv()
    lock_path = RECORDING_INFO_CSV + ".lock"
    with STATE_LOCK, file_lock(lock_path):
        with open(RECORDING_INFO_CSV, "r", newline="", encoding="utf-8-sig") as f:
            return list(csv.DictReader(f))


# ============================================================
# 3. 启动备份
# ============================================================
def backup_old_records():
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")

    if os.path.exists(RECORDING_INFO_CSV):
        backup_dir = os.path.join(RECORD_DATA_DIR, "backup")
        os.makedirs(backup_dir, exist_ok=True)
        dst = os.path.join(backup_dir, f"recording_info_{timestamp}.csv")
        try:
            shutil.move(RECORDING_INFO_CSV, dst)
            log.info(f"[BACKUP] CSV -> {dst}")
        except Exception as e:
            log.warning(f"备份 CSV 失败: {e}")

    if os.path.exists(RECORD_LOG_JSON):
        backup_dir = os.path.join(RECORD_DATA_DIR, "backup")
        os.makedirs(backup_dir, exist_ok=True)
        dst = os.path.join(backup_dir, f"record_log_{timestamp}.json")
        try:
            shutil.move(RECORD_LOG_JSON, dst)
            log.info(f"[BACKUP] JSON -> {dst}")
        except Exception as e:
            log.warning(f"备份 JSON 失败: {e}")


# 启动时是否重置历史（默认 True；保留旧数据请改为 False）
RESET_HISTORY = True
if RESET_HISTORY:
    backup_old_records()
ensure_recording_info_csv()


# ============================================================
# 4. 配额追踪
#    counts[(name, gender, age)][category][wake_word] -> int (该 speaker 已录原始数)
# ============================================================
def make_speaker_key(name, gender, age):
    return f"{(name or '').strip()}__{gender}__{age}"


def load_speaker_counts_from_csv():
    """从 CSV (is_original=='True') 恢复每个 speaker 的进度"""
    counts = defaultdict(lambda: defaultdict(lambda: defaultdict(int)))
    history = defaultdict(lambda: deque(maxlen=HISTORY_LIMIT))

    rows = safe_read_csv_rows()
    for row in rows:
        if row.get("是否原始") != "True":
            continue
        name = (row.get("姓名") or "").strip()
        gender = (row.get("性别") or "").strip()
        age = (row.get("年龄段") or "").strip()
        category = (row.get("类别") or "").strip()
        wake_word = (row.get("唤醒词") or "").strip()

        if not name or not category or not wake_word:
            continue

        key = make_speaker_key(name, gender, age)
        counts[key][category][wake_word] += 1

        history[name].append({
            "time": row.get("录音时间", ""),
            "category": category,
            "wake_word": wake_word,
            "audio": row.get("当前音频路径", ""),
        })
    return counts, history


SPEAKER_COUNTS, SPEAKER_HISTORY = load_speaker_counts_from_csv()


def get_speaker_progress(name, gender, age):
    """返回每个类别 (done, total) 的字典"""
    key = make_speaker_key(name, gender, age)
    progress = {}
    for cat_name, cat in CATEGORIES.items():
        n_items = len(cat["items"])
        repeats = int(cat["repeats_per_speaker"])
        total = n_items * repeats
        done = sum(SPEAKER_COUNTS[key][cat_name].get(it["text"], 0) for it in cat["items"])
        progress[cat_name] = (done, total)
    return progress


def progress_text(name, gender, age):
    p = get_speaker_progress(name, gender, age)
    lines = []
    # 用中文显示名最大宽度对齐
    label_width = max(len(CATEGORY_LABELS.get(c, c)) for c in p.keys())
    for cat, (done, total) in p.items():
        bar_filled = int(20 * done / total) if total else 0
        bar = "█" * bar_filled + "·" * (20 - bar_filled)
        label = CATEGORY_LABELS.get(cat, cat)
        # 中文字符宽度按 2 估算，再加适量空格对齐
        pad = " " * (label_width - len(label))
        lines.append(f"{pad}{label}  [{bar}]  {done} / {total}")
    return "\n".join(lines)


def get_history_table(name):
    name = (name or "").strip()
    if not name:
        return []
    hist = list(SPEAKER_HISTORY.get(name, []))
    hist.reverse()
    return [[h["time"], h["category"], h["wake_word"], h["audio"]] for h in hist]


# ============================================================
# 5. 选词
# ============================================================
def select_next_item(name, gender, age):
    """
    返回 (category, wake_word_text, sample_audio_abs_or_None) 或 (None, "全部完成", None)

    策略：找到 done < total 的类别，按 "未完成度" 优先；同类内挑最少录的词条。
    """
    key = make_speaker_key(name, gender, age)
    progress = get_speaker_progress(name, gender, age)

    # 类别优先级（重要 → 次要）：positive 必须先录够，再录负样本，最后自由说话
    CAT_PRIORITY = ["positive", "near_negative", "incomplete", "free_speech"]

    pending_cats = [c for c in CAT_PRIORITY
                    if c in progress and progress[c][0] < progress[c][1]]
    if not pending_cats:
        return None, "🎉 您已完成全部录制任务，感谢参与！", None

    cat = pending_cats[0]
    items = CATEGORIES[cat]["items"]
    repeats = int(CATEGORIES[cat]["repeats_per_speaker"])

    # 找最少录的词条
    item_counts = [(it, SPEAKER_COUNTS[key][cat].get(it["text"], 0)) for it in items]
    item_counts = [(it, c) for it, c in item_counts if c < repeats]
    if not item_counts:
        # 不应到这（progress 已包含），但兜底
        return None, "本类别已完成，请刷新", None

    item_counts.sort(key=lambda x: x[1])
    chosen = item_counts[0][0]

    sample_rel = chosen.get("sample_audio") or ""
    sample_abs = None
    if sample_rel:
        sample_abs = os.path.normpath(os.path.join(BASE_DIR, sample_rel))
        if not os.path.exists(sample_abs):
            sample_abs = None

    return cat, chosen["text"], sample_abs


# ============================================================
# 6. 文件命名 / 路径
# ============================================================
def sanitize(s):
    return "".join(c if c.isalnum() else "_" for c in (s or "")).strip("_")


def speaker_dir_name(name, gender, age):
    return f"{sanitize(name)}_{sanitize(gender)}_{sanitize(age)}"


def category_dir(category, wake_word, name, gender, age):
    return os.path.join(
        RECORD_DATA_DIR,
        sanitize(category),
        sanitize(wake_word) if category != "free_speech" else "free_speech",
        speaker_dir_name(name, gender, age),
    )


def fmt_vol(v):  return f"vol{'+' if v > 0 else ''}{v}dB"
def fmt_pitch(s): return f"pitch{'+' if s > 0 else ''}{s}st"
def fmt_speed(r): return f"speed{r}x"


# ============================================================
# 7. 音频读写 / 校验 / 增广
# ============================================================
def load_audio(path):
    """统一加载为 16 kHz mono float32"""
    y, sr = librosa.load(path, sr=SAMPLE_RATE, mono=True)
    return y.astype(np.float32), sr


def save_wav(y, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    sf.write(path, y, SAMPLE_RATE, subtype="PCM_16")


def measure(y):
    if len(y) == 0:
        return {"duration": 0.0, "peak_dbfs": -120.0, "rms_dbfs": -120.0, "nonsilent_ratio": 0.0}
    duration = len(y) / SAMPLE_RATE
    peak = float(np.max(np.abs(y)))
    rms = float(np.sqrt(np.mean(y ** 2)))
    peak_dbfs = 20 * np.log10(peak + 1e-12)
    rms_dbfs = 20 * np.log10(rms + 1e-12)

    # 非静音帧占比：基于 frame-level RMS > -50 dBFS
    frame_len = int(0.025 * SAMPLE_RATE)
    hop_len = int(0.010 * SAMPLE_RATE)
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


def quality_check(y, category):
    """返回 (ok: bool, errors: list[str], stats: dict)"""
    stats = measure(y)
    errors = []

    cat_cfg = CATEGORIES[category]
    min_dur, max_dur = cat_cfg.get("duration_range", [0.5, 2.5])

    if stats["duration"] < min_dur:
        errors.append(f"⏱ 录音过短：{stats['duration']:.2f}s（要求 {min_dur}–{max_dur}s）。请按提示语完整朗读。")
    elif stats["duration"] > max_dur:
        errors.append(f"⏱ 录音过长：{stats['duration']:.2f}s（要求 {min_dur}–{max_dur}s）。请只朗读一遍、不要拖音。")

    if stats["peak_dbfs"] > QC_CFG["max_peak_dbfs"]:
        errors.append(f"🔊 存在削波/过载（峰值 {stats['peak_dbfs']:.2f} dBFS > {QC_CFG['max_peak_dbfs']} dBFS）。请离麦克风远一些或调低输入增益。")

    if stats["peak_dbfs"] < QC_CFG["min_peak_dbfs"]:
        errors.append(f"🔉 峰值过低（{stats['peak_dbfs']:.2f} dBFS < {QC_CFG['min_peak_dbfs']} dBFS）。请离麦克风近一些或调高输入增益。")

    if stats["rms_dbfs"] < QC_CFG["min_rms_dbfs"]:
        errors.append(f"🤫 整体音量过低（RMS {stats['rms_dbfs']:.2f} dBFS < {QC_CFG['min_rms_dbfs']} dBFS）。是不是没说话？请重新录制。")

    if stats["nonsilent_ratio"] < QC_CFG["min_nonsilent_ratio"]:
        errors.append(f"🔇 非静音占比仅 {stats['nonsilent_ratio']*100:.0f}% < {QC_CFG['min_nonsilent_ratio']*100:.0f}%。录音里大部分都是静音。")

    return len(errors) == 0, errors, stats


# ---------- 增广算子 ----------
def aug_volume(y, db, clip=True):
    factor = 10 ** (db / 20.0)
    y2 = y * factor
    if clip:
        y2 = np.clip(y2, -1.0, 1.0)
    return y2.astype(np.float32)


def aug_pitch(y, semitones):
    return librosa.effects.pitch_shift(y, sr=SAMPLE_RATE, n_steps=semitones).astype(np.float32)


def aug_speed(y, rate):
    # time_stretch 保持音调
    return librosa.effects.time_stretch(y, rate=rate).astype(np.float32)


def plan_augmentations(category):
    """
    返回该类别需要生成的增广任务列表：
      [ (aug_type_str, aug_value_str, transforms: list[(name, value)]) , ...]
    transforms 顺序：speed -> pitch -> volume
    """
    if category not in AUG_CFG["enabled_categories"]:
        return []

    dims = AUG_CFG["per_category"].get(category, [])
    if not dims:
        return []

    # 对每个维度准备值列表（不参与的维度不出现在文件名中）
    vol_list = AUG_CFG["volume_db"] if "volume" in dims else [None]
    pitch_list = AUG_CFG["pitch_semitones"] if "pitch" in dims else [None]
    speed_list = AUG_CFG["speed"] if "speed" in dims else [None]

    tasks = []
    for v in vol_list:
        for p in pitch_list:
            for s in speed_list:
                # 至少一个维度生效
                if v is None and p is None and s is None:
                    continue
                parts = []
                tag_parts = []
                if s is not None:
                    parts.append(("speed", s))
                    tag_parts.append(fmt_speed(s))
                if p is not None:
                    parts.append(("pitch", p))
                    tag_parts.append(fmt_pitch(p))
                if v is not None:
                    parts.append(("volume", v))
                    tag_parts.append(fmt_vol(v))

                aug_type = "_".join([t[0] for t in parts])
                aug_value = "_".join([f"{t[0]}={t[1]}" for t in parts])
                tag = "_".join(tag_parts)
                tasks.append((aug_type, aug_value, parts, tag))
    return tasks


def apply_transforms(y, transforms):
    out = y
    for name, value in transforms:
        if name == "speed":
            out = aug_speed(out, value)
        elif name == "pitch":
            out = aug_pitch(out, value)
        elif name == "volume":
            out = aug_volume(out, value, clip=AUG_CFG.get("clip_after_volume", True))
    return out


# ============================================================
# 8. 提交录音（含质量校验 + 增广 + 写盘 + CSV）
# ============================================================
def submit_record(audio_path, name, gender, age, env, mic_dist,
                  category, wake_word):
    """返回 (status_message_md, errors_md_or_empty)"""
    name = (name or "").strip()
    wake_word = (wake_word or "").strip()
    if not audio_path:
        return "❌ 未检测到录音文件，请先点击录音按钮录制。", ""

    if not name or not category or not wake_word:
        return "❌ 关键信息缺失（姓名 / 类别 / 词条），请回到第一步重新填写。", ""

    # 1) 读音频 + 质量校验
    try:
        y, _ = load_audio(audio_path)
    except Exception as e:
        return f"❌ 读取录音失败：{e}", ""

    ok, errors, stats = quality_check(y, category)
    if not ok:
        msg = "⚠️ **录音不合格，请重新录制：**\n\n" + "\n".join([f"- {e}" for e in errors])
        log.info(f"[QC FAIL] name={name} cat={category} text={wake_word} stats={stats}")
        return msg, ""

    # 2) 保存原始
    now = datetime.now()
    timestamp = now.strftime("%y%m%d%H%M%S")
    group_id = f"{timestamp}_{uuid.uuid4().hex[:8]}"
    out_dir = category_dir(category, wake_word, name, gender, age)

    speaker_tag = speaker_dir_name(name, gender, age)
    base_name = f"{sanitize(wake_word) if category != 'free_speech' else 'free'}__{speaker_tag}__{group_id}"

    orig_filename = f"orig__{base_name}.wav"
    orig_path_abs = os.path.join(out_dir, orig_filename)
    save_wav(y, orig_path_abs)
    orig_path_rel = os.path.relpath(orig_path_abs, BASE_DIR)

    csv_rows = []
    csv_rows.append([
        name, gender, age, env, mic_dist,
        category, wake_word,
        "True", "orig", "",
        now.strftime("%Y-%m-%d %H:%M:%S"), group_id,
        orig_path_rel, orig_path_rel,
        f"{stats['duration']:.3f}", f"{stats['peak_dbfs']:.2f}", f"{stats['rms_dbfs']:.2f}",
    ])

    # 3) 增广
    aug_tasks = plan_augmentations(category)
    generated = []

    def _run_one(task):
        aug_type, aug_value, transforms, tag = task
        try:
            y_aug = apply_transforms(y, transforms)
            s = measure(y_aug)
            out_name = f"aug__{tag}__{base_name}.wav"
            out_path = os.path.join(out_dir, out_name)
            save_wav(y_aug, out_path)
            return (aug_type, aug_value, out_path, s, None)
        except Exception as e:
            return (aug_type, aug_value, None, None, str(e))

    if aug_tasks:
        # librosa 内部基于 numpy，能释放 GIL，使用线程池加速
        with ThreadPoolExecutor(max_workers=4) as ex:
            results = list(ex.map(_run_one, aug_tasks))
    else:
        results = []

    for aug_type, aug_value, out_path, s, err in results:
        if err:
            log.warning(f"[AUG FAIL] {aug_type} {aug_value}: {err}")
            continue
        rel = os.path.relpath(out_path, BASE_DIR)
        generated.append(rel)
        csv_rows.append([
            name, gender, age, env, mic_dist,
            category, wake_word,
            "False", aug_type, aug_value,
            now.strftime("%Y-%m-%d %H:%M:%S"), group_id,
            orig_path_rel, rel,
            f"{s['duration']:.3f}", f"{s['peak_dbfs']:.2f}", f"{s['rms_dbfs']:.2f}",
        ])

    # 4) 写 CSV + 更新内存状态
    with STATE_LOCK:
        safe_append_csv_rows(csv_rows)

        key = make_speaker_key(name, gender, age)
        SPEAKER_COUNTS[key][category][wake_word] += 1
        SPEAKER_HISTORY[name].append({
            "time": now.strftime("%Y-%m-%d %H:%M:%S"),
            "category": category,
            "wake_word": wake_word,
            "audio": orig_path_rel,
        })

        # 持久化进度快照
        snapshot = {}
        for k, cat_map in SPEAKER_COUNTS.items():
            snapshot[k] = {c: dict(w) for c, w in cat_map.items()}
        safe_write_json(RECORD_LOG_JSON, snapshot)

    log.info(f"[OK] name={name} cat={category} text={wake_word} group={group_id} +{len(generated)} aug")

    summary = (
        f"✅ **保存成功** — 类别 `{category}` / 词条 `{wake_word}` / 组 `{group_id}`\n\n"
        f"- 原始：`{orig_path_rel}`  \n"
        f"  时长 {stats['duration']:.2f}s，峰值 {stats['peak_dbfs']:.1f} dBFS，RMS {stats['rms_dbfs']:.1f} dBFS\n"
        f"- 增广生成：**{len(generated)}** 个文件\n"
    )
    if generated:
        preview = "\n".join([f"  - `{p}`" for p in generated[:6]])
        if len(generated) > 6:
            preview += f"\n  - ... 另外 {len(generated) - 6} 个"
        summary += preview
    return summary, ""


# ============================================================
# 9. UI
# ============================================================
def load_tips():
    if not os.path.exists(TIPS_FILE):
        return "（未找到 tips-kws.txt）"
    with open(TIPS_FILE, "r", encoding="utf-8") as f:
        return f.read()


CUSTOM_CSS = """
/* 朗读内容文本框：英文字符使用 Courier New 等宽字体 */
.mono-text textarea {
    font-family: 'Courier New', Courier, ui-monospace, monospace !important;
    font-size: 22px !important;
    line-height: 1.6 !important;
    letter-spacing: 0.5px;
}
/* 进度条文本保持等宽 */
.progress-mono code, .progress-mono pre {
    font-family: 'Courier New', Courier, ui-monospace, monospace !important;
    font-size: 14px !important;
}
"""

with gr.Blocks(title="KWS 测试集采集系统", theme="soft", css=CUSTOM_CSS) as demo:
    gr.Markdown("# 🎙 KWS 测试集采集系统（自定义唤醒词）")

    # ---------- 第一步：个人信息 ----------
    with gr.Column(visible=True) as info_col:
        gr.Markdown("## 第一步：填写个人信息")
        name = gr.Textbox(label="姓名", placeholder="姓名")
        with gr.Row():
            gender = gr.Radio(label="性别", choices=["male", "female"], value="male")
            age = gr.Dropdown(label="年龄段",
                              choices=["<18", "18~25", "26~35", "36~45", "46~60", ">60"],
                              value="26~35")
        with gr.Row():
            env = gr.Dropdown(label="录音环境",
                              choices=["办公室", "家中", "户外", "嘈杂环境"],
                              value="办公室")
            mic_dist = gr.Dropdown(label="麦克风距离",
                                   choices=["近 (<10cm)", "中 (15-25cm)", "远 (>30cm)"],
                                   value="中 (15-25cm)")
        submit_info_btn = gr.Button("进入录制", variant="primary")
        info_check = gr.Markdown(visible=False)

    # ---------- 第二步：录制 ----------
    with gr.Column(visible=False) as rec_col:
        with gr.Row():
            with gr.Column(scale=1):
                gr.Markdown("### 个人信息")
                info_display = gr.Markdown("")
                modify_btn = gr.Button("修改信息", variant="secondary", size="sm")
                gr.Markdown("### 进度")
                gr.Markdown(CATEGORY_LEGEND_MD)
                progress_display = gr.Markdown(
                    "```\n（待生成）\n```",
                    elem_classes=["progress-mono"],
                )

            with gr.Column(scale=2):
                gr.Markdown("### 录音注意事项")
                gr.Markdown(load_tips())

        gr.Markdown("---")

        # 用 State 保存类别的英文 key，供后端逻辑使用；Textbox 只用于显示中文标签
        cur_category_key = gr.State("")

        with gr.Row():
            with gr.Column(scale=2):
                cur_category = gr.Textbox(label="当前类别", interactive=False)
                cur_wake_word = gr.Textbox(
                    label="请朗读的内容",
                    interactive=False,
                    lines=3,
                    elem_classes=["mono-text"],
                )
            with gr.Column(scale=1):
                sample_audio = gr.Audio(label="参考示例（如有）", type="filepath", interactive=False)

        audio_input = gr.Audio(
            label="点击录音 → 朗读 → 停止 → 点击下方提交",
            sources=["microphone"],
            format="wav",
            type="filepath",
        )

        with gr.Row():
            skip_btn = gr.Button("跳过此条（不保存）", variant="secondary")
            submit_btn = gr.Button("✅ 提交本条录音", variant="primary")

        result_display = gr.Markdown("")

        gr.Markdown("### 最近录音历史")
        history_df = gr.Dataframe(
            headers=["时间", "类别", "词条", "原始音频路径"],
            value=[],
            interactive=False,
            wrap=True,
        )

    # ============================================================
    # 回调
    # ============================================================
    def on_submit_info(name, gender, age, env, mic_dist):
        if not (name or "").strip():
            return (
                gr.update(visible=True),
                gr.update(visible=False),
                gr.update(value="⚠️ 姓名不能为空", visible=True),
                "", "", "", "", None, [], "```\n（待生成）\n```",
            )
        info_md = (
            f"- 姓名：**{name}**\n"
            f"- 性别：{gender}\n"
            f"- 年龄段：{age}\n"
            f"- 录音环境：{env}\n"
            f"- 麦克风距离：{mic_dist}\n"
        )
        cat, text, sample = select_next_item(name, gender, age)
        prog_md = "```\n" + progress_text(name, gender, age) + "\n```"
        hist = get_history_table(name)
        cat_label = CATEGORY_LABELS.get(cat, cat or "")

        return (
            gr.update(visible=False),
            gr.update(visible=True),
            gr.update(visible=False),
            info_md,
            (cat or ""),       # cur_category_key (State)
            cat_label,         # cur_category (Textbox 显示中文)
            text,
            sample,
            hist,
            prog_md,
        )

    submit_info_btn.click(
        fn=on_submit_info,
        inputs=[name, gender, age, env, mic_dist],
        outputs=[info_col, rec_col, info_check,
                 info_display,
                 cur_category_key, cur_category, cur_wake_word, sample_audio,
                 history_df, progress_display],
    )

    def on_modify():
        return gr.update(visible=True), gr.update(visible=False)

    modify_btn.click(on_modify, outputs=[info_col, rec_col])

    def on_submit_record(audio_path, name, gender, age, env, mic_dist,
                         category_key, wake_word):
        status, _ = submit_record(audio_path, name, gender, age, env, mic_dist,
                                  category_key, wake_word)

        ok = status.startswith("✅")
        if ok:
            # 成功：跳到下一条
            cat, text, sample_path = select_next_item(name, gender, age)
            sample_update = sample_path
        else:
            # 校验失败 / 错误：保持当前词条、保持示例音频、清空录音
            cat, text = category_key, wake_word
            sample_update = gr.update()

        prog_md = "```\n" + progress_text(name, gender, age) + "\n```"
        hist = get_history_table(name)
        audio_clear = gr.update(value=None)
        cat_label = CATEGORY_LABELS.get(cat, cat or "")

        return (
            status,
            (cat or ""),                                # cur_category_key (State)
            cat_label,                                  # cur_category (中文显示)
            (text or "🎉 全部完成！"),
            sample_update,
            prog_md,
            hist,
            audio_clear,
        )

    submit_btn.click(
        fn=on_submit_record,
        inputs=[audio_input, name, gender, age, env, mic_dist,
                cur_category_key, cur_wake_word],
        outputs=[result_display,
                 cur_category_key, cur_category, cur_wake_word, sample_audio,
                 progress_display, history_df, audio_input],
    )

    def on_skip(name, gender, age):
        cat, text, sample = select_next_item(name, gender, age)
        prog_md = "```\n" + progress_text(name, gender, age) + "\n```"
        cat_label = CATEGORY_LABELS.get(cat, cat or "")
        return (
            cat or "",                       # cur_category_key
            cat_label,                       # cur_category
            text or "🎉 全部完成！",
            sample,
            prog_md,
            gr.update(value=None),
            "",
        )

    skip_btn.click(
        fn=on_skip,
        inputs=[name, gender, age],
        outputs=[cur_category_key, cur_category, cur_wake_word, sample_audio,
                 progress_display, audio_input, result_display],
    )


# ============================================================
# 启动
# ============================================================
if __name__ == "__main__":
    # 启动时打印简要信息
    print(f"[INFO] BASE_DIR = {BASE_DIR}")
    print(f"[INFO] 配置文件 = {CONFIG_PATH}")
    print(f"[INFO] CSV = {RECORDING_INFO_CSV}")
    print(f"[INFO] 类别 = {list(CATEGORIES.keys())}")

    ssl_cert = os.path.join(BASE_DIR, "ssl", "cert.pem")
    ssl_key = os.path.join(BASE_DIR, "ssl", "key.pem")
    use_ssl = True

    launch_kwargs = dict(
        share=False,
        server_name="0.0.0.0",
        server_port=7788,
    )
    if use_ssl:
        launch_kwargs.update(dict(
            ssl_certfile=ssl_cert,
            ssl_keyfile=ssl_key,
            ssl_verify=False,
        ))
        print("[INFO] 启用 HTTPS")
    else:
        print("[INFO] 未找到 ssl/cert.pem & ssl/key.pem，使用 HTTP 模式")

    demo.launch(**launch_kwargs)