from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.config import CATEGORY_LABELS, get_settings
from app.db.session import get_db
from app.schemas.api import ConfigResponse

router = APIRouter(prefix="/config", tags=["config"])


@router.get("", response_model=ConfigResponse)
def get_config():
    settings = get_settings()
    return ConfigResponse(
        categories=settings["categories"],
        category_labels=CATEGORY_LABELS,
        category_legend=settings["category_legend"],
        quality_check=settings["quality_check"],
        sample_rate=settings["sample_rate"],
        history_limit=settings["history_limit"],
        gender_choices=["male", "female"],
        age_choices=["<18", "18~25", "26~35", "36~45", "46~60", ">60"],
        env_choices=["办公室", "家中", "户外", "嘈杂环境"],
        mic_dist_choices=["近 (<10cm)", "中 (15-25cm)", "远 (>30cm)"],
    )
