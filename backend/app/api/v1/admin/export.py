"""Admin export endpoints (CSV + ZIP)."""

from __future__ import annotations

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response, StreamingResponse
from sqlalchemy.orm import Session

from app.core.export import CSV_EXPORT_LIMIT, recordings_to_csv
from app.core.security import get_current_admin
from app.db import repository as repo
from app.db.session import get_db
from app.services import archive as archive_svc

router = APIRouter(prefix="/export", tags=["admin-export"])


def _build_filters(
    *,
    category: str | None = None,
    speaker_id: int | None = None,
    is_original: bool | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
) -> repo.RecordingFilters:
    return repo.RecordingFilters(
        category=category,
        speaker_id=speaker_id,
        is_original=is_original,
        date_from=date_from,
        date_to=date_to,
    )


@router.get("/count")
def export_count(
    _admin: Annotated[str, Depends(get_current_admin)],
    db: Session = Depends(get_db),
    category: str | None = None,
    speaker_id: int | None = None,
    originals_only: bool = False,
    date_from: date | None = None,
    date_to: date | None = None,
):
    filters = _build_filters(
        category=category,
        speaker_id=speaker_id,
        is_original=True if originals_only else None,
        date_from=date_from,
        date_to=date_to,
    )
    total = repo.count_recordings(db, filters)
    return {
        "total": total,
        "csv_limit": CSV_EXPORT_LIMIT,
        "csv_export_rows": min(total, CSV_EXPORT_LIMIT),
        "csv_truncated": total > CSV_EXPORT_LIMIT,
    }


@router.get("/recording-info.csv")
def export_recording_info_csv(
    _admin: Annotated[str, Depends(get_current_admin)],
    db: Session = Depends(get_db),
    category: str | None = None,
    speaker_id: int | None = None,
    is_original: bool | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
):
    filters = _build_filters(
        category=category,
        speaker_id=speaker_id,
        is_original=is_original,
        date_from=date_from,
        date_to=date_to,
    )
    content = recordings_to_csv(db, filters)
    return Response(
        content="\ufeff" + content,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="recording-info.csv"'},
    )


@router.get("/recordings.zip")
def export_recordings_zip(
    _admin: Annotated[str, Depends(get_current_admin)],
    db: Session = Depends(get_db),
    category: str | None = None,
    speaker_id: int | None = None,
    originals_only: bool = False,
    date_from: date | None = None,
    date_to: date | None = None,
    include_csv: bool = False,
):
    stream, count = archive_svc.build_recordings_zip(
        db,
        category=category,
        speaker_id=speaker_id,
        originals_only=originals_only,
        date_from=date_from,
        date_to=date_to,
        include_csv=include_csv,
    )

    return StreamingResponse(
        stream,
        media_type="application/zip",
        headers={
            "Content-Disposition": 'attachment; filename="recordings.zip"',
            "X-File-Count": str(count),
        },
    )
