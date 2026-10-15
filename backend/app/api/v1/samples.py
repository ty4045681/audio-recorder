from __future__ import annotations

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from app.core import config as app_config

router = APIRouter(prefix="/samples", tags=["samples"])

_PREFIX = "samples/"


@router.get("/{path:path}")
def get_sample(path: str):
    """Reference clips live only under SAMPLES_DIR; nothing else on disk is served."""
    name = path[len(_PREFIX) :] if path.startswith(_PREFIX) else path
    samples_dir = app_config.SAMPLES_DIR.resolve()
    candidate = (samples_dir / name).resolve()
    try:
        candidate.relative_to(samples_dir)
    except ValueError:
        raise HTTPException(status_code=403, detail="forbidden_path")

    if not candidate.is_file():
        raise HTTPException(status_code=404, detail="sample_not_found")

    return FileResponse(candidate)
