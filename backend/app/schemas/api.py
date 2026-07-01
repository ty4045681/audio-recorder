from __future__ import annotations

from pydantic import BaseModel, Field


class CategoryProgress(BaseModel):
    done: int
    total: int
    label: str


class ProgressResponse(BaseModel):
    categories: dict[str, CategoryProgress]
    progress_text: str


class TaskResponse(BaseModel):
    category: str | None
    category_label: str
    wake_word: str
    sample_audio_url: str | None = None
    completed: bool = False


class HistoryItem(BaseModel):
    time: str
    category: str
    wake_word: str
    audio_path: str


class HistoryResponse(BaseModel):
    items: list[HistoryItem]


class SessionCreate(BaseModel):
    name: str = Field(min_length=1)
    gender: str
    age: str
    env: str
    mic_dist: str


class SessionResponse(BaseModel):
    session_id: int
    speaker_id: int
    name: str
    gender: str
    age: str
    env: str
    mic_dist: str
    progress: ProgressResponse
    first_task: TaskResponse


class RecordingSubmitResponse(BaseModel):
    success: bool
    message: str
    errors: list[str] = []
    group_id: str | None = None
    aug_count: int = 0


class ConfigResponse(BaseModel):
    categories: dict
    category_labels: dict[str, str]
    category_legend: str
    quality_check: dict
    sample_rate: int
    history_limit: int
    gender_choices: list[str]
    age_choices: list[str]
    env_choices: list[str]
    mic_dist_choices: list[str]
