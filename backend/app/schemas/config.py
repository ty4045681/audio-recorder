"""The configuration a task carries, and the site-wide settings shape."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

LibrosaDimension = Literal["volume", "pitch", "speed"]

CATEGORY_IDS: tuple[str, ...] = (
    "positive",
    "near_negative",
    "incomplete",
    "free_speech",
    "explicit",
    "vague",
    "dialect",
)

# Categories whose item text is a free-form instruction rather than a phrase to read aloud: their
# takes are stored under the category name instead of under a sanitized prompt.
FREE_FORM_CATEGORIES: frozenset[str] = frozenset({"free_speech"})

DEFAULT_SAMPLE_RATE = 16000
DEFAULT_CHANNELS = 1
DEFAULT_BIT_DEPTH = 16
DEFAULT_HISTORY_LIMIT = 8


class CategoryConfig(BaseModel):
    duration_min: float
    duration_max: float
    augment: bool
    librosa: list[LibrosaDimension]
    audio_aug: dict[str, list[dict]]


class QualityConfig(BaseModel):
    """Defaults for a task row migrated before the config column existed."""

    min_peak_dbfs: float = -20.0
    max_peak_dbfs: float = -0.1
    min_rms_dbfs: float = -45.0
    min_nonsilent_ratio: float = 0.2


class TaskConfig(BaseModel):
    """The empty config a row migrated before the column existed holds until the admin saves one."""

    volume_db: list[float] = []
    pitch_semitones: list[int] = []
    speed: list[float] = []
    clip_after_volume: bool = True
    quality: QualityConfig = QualityConfig()
    categories: dict[str, CategoryConfig] = {}


class SiteSettingsPayload(BaseModel):
    """The single settings row, as the admin page and the recorder see it."""

    model_config = ConfigDict(from_attributes=True)

    sample_rate: int = Field(gt=0)
    channels: int = Field(gt=0)
    bit_depth: int = Field(gt=0)
    history_limit: int = Field(gt=0)
