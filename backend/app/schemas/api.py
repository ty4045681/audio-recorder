from __future__ import annotations

from pydantic import BaseModel, Field

from app.schemas.config import TaskConfig


class CategoryProgress(BaseModel):
    done: int
    total: int


class ProgressResponse(BaseModel):
    categories: dict[str, CategoryProgress]


class TaskResponse(BaseModel):
    task_item_id: int | None = None
    task_title: str = ""
    category: str | None = None
    text: str = ""
    repeats: int = 0
    done: int = 0
    sample_audio_url: str | None = None
    completed: bool = False
    complete_reason: str | None = None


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


class QcIssue(BaseModel):
    code: str
    params: dict[str, float] = {}


class RecordingSubmitResponse(BaseModel):
    success: bool
    code: str
    params: dict[str, str | float | int] = {}
    errors: list[QcIssue] = []
    group_id: str | None = None
    aug_count: int = 0


class ChoiceOption(BaseModel):
    value: str
    key: str


class ConfigResponse(BaseModel):
    sample_rate: int
    history_limit: int
    category_ids: list[str]
    gender_choices: list[ChoiceOption]
    age_choices: list[ChoiceOption]
    env_choices: list[ChoiceOption]
    mic_dist_choices: list[ChoiceOption]


class TaskItemIn(BaseModel):
    category: str = Field(min_length=1)
    text: str = Field(min_length=1)
    repeats: int = Field(ge=1)
    sample_audio: str | None = None


class TaskItemOut(BaseModel):
    id: int
    position: int
    category: str
    text: str
    repeats: int
    sample_audio: str | None = None


class TaskImportRow(BaseModel):
    row: int
    category: str
    text: str
    repeats: int | None
    problems: list[str]


class TaskImportResponse(BaseModel):
    sheet: str
    header_skipped: bool
    total: int
    rows: list[TaskImportRow]


class TaskTemplateRequest(BaseModel):
    headers: list[str] = Field(min_length=3, max_length=3)
    categories: list[str] = Field(min_length=1)


class TaskWrite(BaseModel):
    title: str = Field(min_length=1)
    items: list[TaskItemIn] = Field(min_length=1)
    config: TaskConfig


class TaskSummary(BaseModel):
    id: int
    title: str
    status: str
    created_at: str
    published_at: str | None
    item_count: int
    total_repeats: int
    completed_repeats: int


class TaskDetail(TaskSummary):
    config: TaskConfig
    items: list[TaskItemOut]


class TaskListResponse(BaseModel):
    items: list[TaskSummary]


class ActiveTaskItem(BaseModel):
    id: int
    position: int
    category: str
    text: str
    repeats: int


class ActiveTaskResponse(BaseModel):
    id: int
    title: str
    items: list[ActiveTaskItem]


class AdminLoginRequest(BaseModel):
    password: str


class AdminTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class AdminTicketResponse(BaseModel):
    ticket: str
    expires_in: int


class SpeakerProgressItem(BaseModel):
    done: int
    total: int


class AdminSpeakerItem(BaseModel):
    id: int
    name: str
    gender: str
    age: str
    env: str
    mic_dist: str
    created_at: str
    last_recorded_at: str | None
    progress: dict[str, SpeakerProgressItem]


class AdminSpeakersResponse(BaseModel):
    items: list[AdminSpeakerItem]
    total: int
    offset: int
    limit: int


class AdminRecordingItem(BaseModel):
    id: int
    speaker_id: int
    speaker_name: str
    category: str
    wake_word: str
    is_original: bool
    aug_type: str
    duration: float
    peak_dbfs: float
    rms_dbfs: float
    recorded_at: str
    group_id: str
    file_path: str


class AdminRecordingsResponse(BaseModel):
    items: list[AdminRecordingItem]
    total: int
    offset: int
    limit: int
