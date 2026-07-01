"""Environment-backed application settings."""

from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class AppSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    jwt_secret: str = "dev-change-me-in-production"
    jwt_expire_hours: int = 24
    admin_password: str = "admin"
    admin_origin: str | None = None


@lru_cache
def get_app_settings() -> AppSettings:
    return AppSettings()
