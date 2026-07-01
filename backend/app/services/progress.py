"""Task selection and progress from DB."""

from __future__ import annotations

from pathlib import Path

from sqlalchemy.orm import Session

from app.core.config import CATEGORY_LABELS, PROJECT_ROOT, SAMPLES_DIR, get_settings
from app.db import repository as repo

CAT_PRIORITY = ["positive", "near_negative", "incomplete", "free_speech"]


def get_speaker_progress(db: Session, speaker_id: int) -> dict[str, tuple[int, int]]:
    settings = get_settings()
    categories = settings["categories"]
    counts = repo.get_original_counts(db, speaker_id)
    progress: dict[str, tuple[int, int]] = {}
    for cat_name, cat in categories.items():
        n_items = len(cat["items"])
        repeats = int(cat["repeats_per_speaker"])
        total = n_items * repeats
        done = sum(counts[cat_name].get(it["text"], 0) for it in cat["items"])
        progress[cat_name] = (done, total)
    return progress


def progress_text(db: Session, speaker_id: int) -> str:
    p = get_speaker_progress(db, speaker_id)
    label_width = max(len(CATEGORY_LABELS.get(c, c)) for c in p.keys())
    lines: list[str] = []
    for cat, (done, total) in p.items():
        bar_filled = int(20 * done / total) if total else 0
        bar = "█" * bar_filled + "·" * (20 - bar_filled)
        label = CATEGORY_LABELS.get(cat, cat)
        pad = " " * (label_width - len(label))
        lines.append(f"{pad}{label}  [{bar}]  {done} / {total}")
    return "\n".join(lines)


def select_next_item(
    db: Session, speaker_id: int
) -> tuple[str | None, str, str | None]:
    """Returns (category, wake_word_text, sample_audio_url_or_None)."""
    settings = get_settings()
    categories = settings["categories"]
    counts = repo.get_original_counts(db, speaker_id)
    progress = get_speaker_progress(db, speaker_id)

    pending_cats = [c for c in CAT_PRIORITY if c in progress and progress[c][0] < progress[c][1]]
    if not pending_cats:
        return None, "🎉 您已完成全部录制任务，感谢参与！", None

    cat = pending_cats[0]
    items = categories[cat]["items"]
    repeats = int(categories[cat]["repeats_per_speaker"])

    item_counts = [(it, counts[cat].get(it["text"], 0)) for it in items]
    item_counts = [(it, c) for it, c in item_counts if c < repeats]
    if not item_counts:
        return None, "本类别已完成，请刷新", None

    item_counts.sort(key=lambda x: x[1])
    chosen = item_counts[0][0]

    sample_rel = chosen.get("sample_audio") or ""
    sample_url = None
    if sample_rel:
        candidates = [
            PROJECT_ROOT / sample_rel,
            SAMPLES_DIR / Path(sample_rel).name,
            SAMPLES_DIR / sample_rel.replace("samples/", ""),
        ]
        for p in candidates:
            if p.exists():
                rel = p.relative_to(PROJECT_ROOT)
                sample_url = f"/api/v1/samples/{rel.as_posix()}"
                break

    return cat, chosen["text"], sample_url


def get_history_rows(db: Session, speaker_id: int) -> list[list[str]]:
    recs = repo.get_history(db, speaker_id)
    return [
        [
            r.recorded_at.strftime("%Y-%m-%d %H:%M:%S"),
            r.category,
            r.wake_word,
            r.file_path,
        ]
        for r in recs
    ]
