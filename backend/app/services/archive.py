"""Streaming ZIP archive builder for admin export."""

from __future__ import annotations

import csv
import io
from collections.abc import Iterator
from datetime import date

from sqlalchemy.orm import Session
from zipstream import ZIP_DEFLATED, ZipStream

from app.core import config as app_config
from app.core.config import CSV_HEADERS
from app.core.export import _row_to_csv
from app.db import repository as repo

_BATCH_SIZE = 200
_SEGMENT_LIMIT = 100


def _filters(
    *,
    category: str | None = None,
    speaker_id: int | None = None,
    originals_only: bool = False,
    date_from: date | None = None,
    date_to: date | None = None,
    task_id: int | None = None,
) -> repo.RecordingFilters:
    return repo.RecordingFilters(
        category=category,
        speaker_id=speaker_id,
        is_original=True if originals_only else None,
        date_from=date_from,
        date_to=date_to,
        task_id=task_id,
    )


def _arc_segment(value: str) -> str:
    """An authored line can contain '/', which would nest itself inside the archive."""
    cleaned = "".join(c if c.isalnum() or c in "-_. " else "_" for c in (value or ""))
    return cleaned.strip(". ")[:_SEGMENT_LIMIT] or "_"


def _csv_byte_chunks(db: Session, filters: repo.RecordingFilters) -> Iterator[bytes]:
    yield "\ufeff".encode()
    header_buf = io.StringIO()
    writer = csv.writer(header_buf)
    writer.writerow(CSV_HEADERS)
    yield header_buf.getvalue().encode()

    for rec, speaker in repo.iter_recordings(db, filters, batch_size=_BATCH_SIZE):
        row_buf = io.StringIO()
        writer = csv.writer(row_buf)
        writer.writerow(_row_to_csv(rec, speaker))
        yield row_buf.getvalue().encode()


def build_recordings_zip(
    db: Session,
    *,
    category: str | None = None,
    speaker_id: int | None = None,
    originals_only: bool = False,
    date_from: date | None = None,
    date_to: date | None = None,
    task_id: int | None = None,
    include_csv: bool = False,
) -> tuple[Iterator[bytes], int]:
    """Return (streaming byte iterator, matching file count)."""
    filters = _filters(
        category=category,
        speaker_id=speaker_id,
        originals_only=originals_only,
        date_from=date_from,
        date_to=date_to,
        task_id=task_id,
    )
    total = repo.count_recordings(db, filters)
    missing: list[str] = []

    def _stream() -> Iterator[bytes]:
        zs = ZipStream(compress_type=ZIP_DEFLATED)

        for rec, _speaker in repo.iter_recordings(db, filters, batch_size=_BATCH_SIZE):
            path = (app_config.PROJECT_ROOT / rec.file_path).resolve()
            arcname = (
                f"{_arc_segment(rec.category)}/{_arc_segment(rec.wake_word)}"
                f"/{_arc_segment(rec.group_id)}/{path.name}"
            )
            if path.is_file():
                zs.add_path(path, arcname)
            else:
                missing.append(rec.file_path)

        if missing:
            zs.add("\n".join(missing), "_missing_files.txt")

        if include_csv:
            zs.add(_csv_byte_chunks(db, filters), "recording_info.csv")

        yield from zs

    return _stream(), total
