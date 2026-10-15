"""Admin API routes (JWT protected except login)."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.v1.admin import auth, config, export, recordings, speakers, stats, tasks

router = APIRouter(prefix="/admin", tags=["admin"])
router.include_router(auth.router)
router.include_router(stats.router)
router.include_router(speakers.router)
router.include_router(recordings.router)
router.include_router(tasks.router)
router.include_router(export.router)
router.include_router(config.router)
