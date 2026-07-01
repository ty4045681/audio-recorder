"""Export recordings to CSV (UTF-8 BOM, compatible with legacy format)."""

from __future__ import annotations

import csv
import io
from datetime import datetime

from sqlalchemy.orm import Session

from app.core.config import CSV_HEADERS, EXPORTS_DIR
from app.db import repository as repo


def recordings_to_csv(db: Session) -> str:
    rows = repo.get_all_recordings_for_export(db)
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(CSV_HEADERS)
    for rec, speaker in rows:
        writer.writerow([
            speaker.name,
            speaker.gender,
            speaker.age,
            speaker.env,
            speaker.mic_dist,
            rec.category,
            rec.wake_word,
            "True" if rec.is_original else "False",
            rec.aug_type,
            rec.aug_params,
            rec.recorded_at.strftime("%Y-%m-%d %H:%M:%S"),
            rec.group_id,
            rec.orig_path,
            rec.file_path,
            f"{rec.duration:.3f}",
            f"{rec.peak_dbfs:.2f}",
            f"{rec.rms_dbfs:.2f}",
        ])
    return buf.getvalue()


def export_csv_file(db: Session) -> str:
    """Write CSV to data/exports/ and return path."""
    EXPORTS_DIR.mkdir(parents=True, exist_ok=True)
    content = recordings_to_csv(db)
    ts = datetime.now().strftime("%Y%m%d-%H%M%S")
    path = EXPORTS_DIR / f"recording_info_{ts}.csv"
    path.write_text("\ufeff" + content, encoding="utf-8")
    return str(path)
