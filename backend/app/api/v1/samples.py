from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from app.core.config import PROJECT_ROOT

router = APIRouter(prefix="/samples", tags=["samples"])


@router.get("/{path:path}")
def get_sample(path: str):
    # Only serve files under project root (config references samples/...)
    candidate = (PROJECT_ROOT / path).resolve()
    try:
        candidate.relative_to(PROJECT_ROOT.resolve())
    except ValueError:
        raise HTTPException(status_code=403, detail="Forbidden")

    if not candidate.is_file():
        raise HTTPException(status_code=404, detail="Sample not found")

    return FileResponse(candidate)
