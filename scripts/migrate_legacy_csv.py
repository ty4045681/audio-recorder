"""One-time import of legacy recording_info.csv into SQLite."""

from __future__ import annotations

import argparse
import csv
from datetime import datetime
from pathlib import Path

from app.core.config import CSV_HEADERS, PROJECT_ROOT
from app.db import repository as repo
from app.db.models import Speaker
from app.db.session import SessionLocal, init_db


def migrate(csv_path: Path) -> int:
    init_db()
    db = SessionLocal()
    count = 0
    speaker_cache: dict[tuple, int] = {}

    try:
        with open(csv_path, encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                key = (
                    (row.get("姓名") or "").strip(),
                    (row.get("性别") or "").strip(),
                    (row.get("年龄段") or "").strip(),
                    (row.get("录音环境") or "").strip(),
                    (row.get("麦克风距离") or "").strip(),
                )
                if key not in speaker_cache:
                    sp = repo.create_speaker(
                        db,
                        name=key[0],
                        gender=key[1],
                        age=key[2],
                        env=key[3],
                        mic_dist=key[4],
                    )
                    speaker_cache[key] = sp.id

                recorded_at = datetime.strptime(row["录音时间"], "%Y-%m-%d %H:%M:%S")
                repo.insert_recording(
                    db,
                    speaker_id=speaker_cache[key],
                    group_id=row["录音组ID"],
                    category=row["类别"],
                    wake_word=row["唤醒词"],
                    is_original=row["是否原始"] == "True",
                    aug_type=row.get("增广类型") or "orig",
                    aug_params=row.get("增广参数") or "",
                    orig_path=row["原始音频路径"],
                    file_path=row["当前音频路径"],
                    duration=float(row["时长(s)"]),
                    peak_dbfs=float(row["峰值dBFS"]),
                    rms_dbfs=float(row["RMS_dBFS"]),
                    recorded_at=recorded_at,
                )
                count += 1
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
    return count


def main():
    parser = argparse.ArgumentParser(description="Import legacy recording_info.csv")
    parser.add_argument(
        "csv_path",
        nargs="?",
        default=str(PROJECT_ROOT / "data" / "record_data" / "recording_info.csv"),
    )
    args = parser.parse_args()
    n = migrate(Path(args.csv_path))
    print(f"Imported {n} rows from {args.csv_path}")


if __name__ == "__main__":
    main()
