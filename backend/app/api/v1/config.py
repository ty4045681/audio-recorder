from __future__ import annotations

from fastapi import APIRouter

from app.core.config import get_settings
from app.schemas.api import ChoiceOption, ConfigResponse

router = APIRouter(prefix="/config", tags=["config"])

CATEGORY_IDS = ["positive", "near_negative", "incomplete", "free_speech"]
GENDER_CHOICES = [("male", "gender.male"), ("female", "gender.female")]
AGE_CHOICES = [
    ("<18", "age.lt18"),
    ("18~25", "age.18_25"),
    ("26~35", "age.26_35"),
    ("36~45", "age.36_45"),
    ("46~60", "age.46_60"),
    (">60", "age.gt60"),
]
ENV_CHOICES = [
    ("办公室", "env.office"),
    ("家中", "env.home"),
    ("户外", "env.outdoor"),
    ("嘈杂环境", "env.noisy"),
]
MIC_DIST_CHOICES = [
    ("近 (<10cm)", "mic.near"),
    ("中 (15-25cm)", "mic.mid"),
    ("远 (>30cm)", "mic.far"),
]


def _options(pairs: list[tuple[str, str]]) -> list[ChoiceOption]:
    return [ChoiceOption(value=value, key=key) for value, key in pairs]


@router.get("", response_model=ConfigResponse)
def get_config():
    settings = get_settings()
    return ConfigResponse(
        quality_check=settings["quality_check"],
        sample_rate=settings["sample_rate"],
        history_limit=settings["history_limit"],
        category_ids=CATEGORY_IDS,
        gender_choices=_options(GENDER_CHOICES),
        age_choices=_options(AGE_CHOICES),
        env_choices=_options(ENV_CHOICES),
        mic_dist_choices=_options(MIC_DIST_CHOICES),
    )
