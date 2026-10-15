from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import admin, config, export, recordings, samples, sessions, tasks
from app.core.settings import get_app_settings
from app.db.session import init_db
from app.services import tasks as tasks_svc

app = FastAPI(title="KWS Audio Recorder API", version="0.1.0")

_settings = get_app_settings()
_origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:4173",
]
if _settings.admin_origin:
    _origins.append(_settings.admin_origin)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

API_PREFIX = "/api/v1"
app.include_router(config.router, prefix=API_PREFIX)
app.include_router(sessions.router, prefix=API_PREFIX)
app.include_router(tasks.router, prefix=API_PREFIX)
app.include_router(tasks.active_router, prefix=API_PREFIX)
app.include_router(recordings.router, prefix=API_PREFIX)
app.include_router(export.router, prefix=API_PREFIX)
app.include_router(samples.router, prefix=API_PREFIX)
app.include_router(admin.router, prefix=API_PREFIX)


@app.on_event("startup")
def on_startup():
    init_db()
    tasks_svc.seed_published_task()


@app.get("/health")
def health():
    return {"status": "ok"}
