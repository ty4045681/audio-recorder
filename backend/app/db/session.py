"""SQLite engine and session factory (WAL mode)."""

from __future__ import annotations

from collections.abc import Generator

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import DATA_DIR, DB_PATH
from app.db.models import Base

DATA_DIR.mkdir(parents=True, exist_ok=True)

engine = create_engine(
    f"sqlite:///{DB_PATH}",
    connect_args={"check_same_thread": False},
)


@event.listens_for(engine, "connect")
def _set_sqlite_pragma(dbapi_conn, _connection_record):
    cursor = dbapi_conn.cursor()
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.execute("PRAGMA busy_timeout=5000")
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)

_RECORDINGS_TASK_ITEM_INDEX = "ix_recordings_task_item_id"

_ADDED_COLUMNS = (
    ("recordings", "task_item_id", "INTEGER REFERENCES recording_task_items(id)"),
    ("recording_tasks", "config", "JSON NOT NULL DEFAULT '{}'"),
    ("recording_tasks", "config_version", "INTEGER NOT NULL DEFAULT 1"),
)


def _add_column(conn, table: str, column: str, ddl: str) -> None:
    columns = {row[1] for row in conn.exec_driver_sql(f"PRAGMA table_info({table})")}
    if not columns or column in columns:
        return
    conn.exec_driver_sql(f"ALTER TABLE {table} ADD COLUMN {column} {ddl}")


def migrate_schema(bind: Engine | None = None) -> None:
    """Add columns and indexes create_all cannot, so an existing database keeps working."""
    target = bind if bind is not None else engine
    with target.begin() as conn:
        for table, column, ddl in _ADDED_COLUMNS:
            _add_column(conn, table, column, ddl)
        conn.exec_driver_sql(
            f"CREATE INDEX IF NOT EXISTS {_RECORDINGS_TASK_ITEM_INDEX}"
            " ON recordings (task_item_id)"
        )


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
    migrate_schema()


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
