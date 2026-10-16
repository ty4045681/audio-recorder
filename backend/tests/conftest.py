"""Shared pytest configuration."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
import yaml
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import CONFIG_PATH
from app.db import repository as repo
from app.db.models import Base
from app.db.session import get_db
from app.main import app
from app.schemas.config import QualityConfig, TaskConfig
from app.services.tasks import yaml_task_config


@pytest.fixture
def db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()


@pytest.fixture
def client(db):
    def _override():
        yield db

    app.dependency_overrides[get_db] = _override
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
def speaker(db):
    sp = repo.create_speaker(
        db,
        name="Alice",
        gender="female",
        age="26~35",
        env="办公室",
        mic_dist="中 (15-25cm)",
    )
    db.commit()
    return sp


@pytest.fixture(scope="session")
def seed_config() -> TaskConfig:
    """The config the seed transcribes from the real YAML."""
    return yaml_task_config(yaml.safe_load(CONFIG_PATH.read_text(encoding="utf-8")))


@pytest.fixture
def make_config(seed_config):
    """The seed's config narrowed to the named categories, thresholds optionally replaced."""

    def _make(*categories: str, quality: QualityConfig | None = None) -> TaskConfig:
        return seed_config.model_copy(
            update={
                "categories": {name: seed_config.categories[name] for name in categories},
                "quality": quality or seed_config.quality,
            }
        )

    return _make
