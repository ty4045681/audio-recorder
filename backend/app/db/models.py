"""SQLAlchemy ORM models."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from app.schemas.config import (
    DEFAULT_BIT_DEPTH,
    DEFAULT_CHANNELS,
    DEFAULT_HISTORY_LIMIT,
    DEFAULT_SAMPLE_RATE,
)

TaskStatus = Literal["draft", "published", "archived"]
TASK_DRAFT: TaskStatus = "draft"
TASK_PUBLISHED: TaskStatus = "published"
TASK_ARCHIVED: TaskStatus = "archived"


class Base(DeclarativeBase):
    pass


class Speaker(Base):
    __tablename__ = "speakers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    gender: Mapped[str] = mapped_column(String(32), nullable=False)
    age: Mapped[str] = mapped_column(String(32), nullable=False)
    env: Mapped[str] = mapped_column(String(64), nullable=False)
    mic_dist: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    sessions: Mapped[list[Session]] = relationship(back_populates="speaker")
    recordings: Mapped[list[Recording]] = relationship(back_populates="speaker")


class Session(Base):
    __tablename__ = "sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    speaker_id: Mapped[int] = mapped_column(ForeignKey("speakers.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    speaker: Mapped[Speaker] = relationship(back_populates="sessions")


class RecordingTask(Base):
    __tablename__ = "recording_tasks"
    __table_args__ = (
        Index(
            "uq_one_published_task",
            "status",
            unique=True,
            sqlite_where=text("status = 'published'"),
        ),
        CheckConstraint(
            "(status = 'draft' AND published_at IS NULL)"
            " OR (status IN ('published', 'archived') AND published_at IS NOT NULL)",
            name="ck_recording_tasks_status_published_at",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(256), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default=TASK_DRAFT)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    published_at: Mapped[datetime | None] = mapped_column(DateTime)
    config: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    config_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    items: Mapped[list[RecordingTaskItem]] = relationship(
        back_populates="task",
        order_by="RecordingTaskItem.position",
        cascade="all, delete-orphan",
    )


class RecordingTaskItem(Base):
    __tablename__ = "recording_task_items"
    __table_args__ = (
        UniqueConstraint("task_id", "position", name="uq_recording_task_items_position"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    task_id: Mapped[int] = mapped_column(ForeignKey("recording_tasks.id", ondelete="CASCADE"))
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    repeats: Mapped[int] = mapped_column(Integer, nullable=False)
    sample_audio: Mapped[str | None] = mapped_column(String(512))

    task: Mapped[RecordingTask] = relationship(back_populates="items")


SITE_SETTINGS_ID = 1


class SiteSettings(Base):
    """One row, id 1. The values the recorder and the public config read."""

    __tablename__ = "site_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    sample_rate: Mapped[int] = mapped_column(Integer, nullable=False, default=DEFAULT_SAMPLE_RATE)
    channels: Mapped[int] = mapped_column(Integer, nullable=False, default=DEFAULT_CHANNELS)
    bit_depth: Mapped[int] = mapped_column(Integer, nullable=False, default=DEFAULT_BIT_DEPTH)
    history_limit: Mapped[int] = mapped_column(Integer, nullable=False, default=DEFAULT_HISTORY_LIMIT)


class Recording(Base):
    __tablename__ = "recordings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    speaker_id: Mapped[int] = mapped_column(ForeignKey("speakers.id"), nullable=False)
    task_item_id: Mapped[int | None] = mapped_column(
        ForeignKey("recording_task_items.id"), index=True
    )
    group_id: Mapped[str] = mapped_column(String(64), nullable=False)
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    wake_word: Mapped[str] = mapped_column(Text, nullable=False)
    is_original: Mapped[bool] = mapped_column(Boolean, nullable=False)
    aug_type: Mapped[str] = mapped_column(String(128), nullable=False, default="orig")
    aug_params: Mapped[str] = mapped_column(String(256), nullable=False, default="")
    orig_path: Mapped[str] = mapped_column(Text, nullable=False)
    file_path: Mapped[str] = mapped_column(Text, nullable=False)
    duration: Mapped[float] = mapped_column(Float, nullable=False)
    peak_dbfs: Mapped[float] = mapped_column(Float, nullable=False)
    rms_dbfs: Mapped[float] = mapped_column(Float, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)

    speaker: Mapped[Speaker] = relationship(back_populates="recordings")
