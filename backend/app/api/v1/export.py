from __future__ import annotations

from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.core.export import recordings_to_csv
from app.db.session import get_db

router = APIRouter(prefix="/export", tags=["export"])


@router.get("/recording-info.csv")
def export_recording_info_csv(db: Session = Depends(get_db)):
    content = recordings_to_csv(db)
    return Response(
        content="\ufeff" + content,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="recording-info.csv"'},
    )
