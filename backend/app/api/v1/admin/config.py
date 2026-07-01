"""Admin config read/write."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Annotated

import yaml
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ValidationError

from app.core.config import CONFIG_PATH, load_config
from app.core.security import get_current_admin
from app.schemas.api import ConfigRawResponse, ConfigRawUpdate

router = APIRouter(prefix="/config", tags=["admin-config"])

BACKUP_DIR = CONFIG_PATH.parent / "backups"


class _CategoryItem(BaseModel):
    text: str


class _Category(BaseModel):
    items: list[_CategoryItem]
    repeats_per_speaker: int
    duration_range: list[float] | None = None


class _WakeWordsConfig(BaseModel):
    categories: dict[str, _Category]
    augmentations: dict
    quality_check: dict
    output: dict
    ui: dict


def _validate_yaml(content: str) -> dict:
    try:
        data = yaml.safe_load(content)
    except yaml.YAMLError as exc:
        raise HTTPException(status_code=400, detail=f"Invalid YAML: {exc}") from exc
    if not isinstance(data, dict):
        raise HTTPException(status_code=400, detail="Config root must be a mapping")
    try:
        _WakeWordsConfig.model_validate(data)
    except ValidationError as exc:
        raise HTTPException(status_code=400, detail=exc.errors()) from exc
    return data


@router.get("/raw", response_model=ConfigRawResponse)
def get_config_raw(_admin: Annotated[str, Depends(get_current_admin)]):
    content = CONFIG_PATH.read_text(encoding="utf-8")
    return ConfigRawResponse(content=content, path=str(CONFIG_PATH))


@router.put("/raw", response_model=ConfigRawResponse)
def put_config_raw(
    body: ConfigRawUpdate,
    _admin: Annotated[str, Depends(get_current_admin)],
):
    _validate_yaml(body.content)

    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = BACKUP_DIR / f"wake_words_{ts}.yaml"
    if CONFIG_PATH.exists():
        backup_path.write_text(CONFIG_PATH.read_text(encoding="utf-8"), encoding="utf-8")

    CONFIG_PATH.write_text(body.content, encoding="utf-8")
    load_config.cache_clear()

    return ConfigRawResponse(content=body.content, path=str(CONFIG_PATH))
