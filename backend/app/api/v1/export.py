from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import JSONResponse

router = APIRouter(prefix="/export", tags=["export"])


@router.get("/recording-info.csv", deprecated=True)
def export_recording_info_csv():
    """Deprecated: use GET /api/v1/admin/export/recording-info.csv with JWT."""
    return JSONResponse(
        status_code=410,
        content={
            "detail": "This endpoint is deprecated. Use /api/v1/admin/export/recording-info.csv with admin JWT.",
        },
    )
