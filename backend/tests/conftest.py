"""Shared pytest configuration."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import repository as repo
from app.db.models import Base
from app.db.session import get_db
from app.main import app
from app.schemas.config import CategoryConfig, QualityConfig, TaskConfig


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
def base_config() -> TaskConfig:
    """A config with every augmentation method in play, as the console posts one."""
    return TaskConfig(
        volume_db=[6.0, -6.0, -12.0, 12.0],
        pitch_semitones=[-2, 0, 2],
        speed=[0.85, 1.0, 1.15, 1.25],
        clip_after_volume=True,
        quality=QualityConfig(),
        categories={
            "positive": CategoryConfig(
                duration_min=0.5,
                duration_max=3.5,
                augment=True,
                librosa=["volume", "pitch", "speed"],
                audio_aug={
                    "volume_gain": [{"gain_db": 6}],
                    "speed_change": [{"speed_factor": 1.1}],
                    "noise_mix": [{"snr_db": 15, "seed": 0}, {"snr_db": 10, "seed": 1}],
                    "subband_eq": [
                        {"low_min_gain_db": -3.0, "high_min_gain_db": -5.0, "seed": 0}
                    ],
                    "band_limit": [{"mode": "freq", "cutoff_hz": 4000, "filter_order": 6}],
                    "narrowband": [{"target_sample_rate": 8000}],
                    "spectral_mask": [{"seed": 0}],
                    "amp_distortion": [
                        {"distortion_type": "gain_db", "gain_db": 3.0, "rate": 0.25, "seed": 0}
                    ],
                    "signal_mimic": [
                        {
                            "subband_probability": 0.6,
                            "mute_probability": 0.0,
                            "band_limit_probability": 0.0,
                            "spectral_mask_probability": 0.0,
                            "narrowband_probability": 0.0,
                            "seed": 1,
                        }
                    ],
                },
            ),
            "near_negative": CategoryConfig(
                duration_min=0.5,
                duration_max=3.5,
                augment=True,
                librosa=["volume"],
                audio_aug={"noise_mix": [{"snr_db": 20, "seed": 0}]},
            ),
            "incomplete": CategoryConfig(
                duration_min=0.3,
                duration_max=1.8,
                augment=True,
                librosa=["volume"],
                audio_aug={"narrowband": [{"target_sample_rate": 8000}]},
            ),
            "free_speech": CategoryConfig(
                duration_min=3.0,
                duration_max=8.0,
                augment=False,
                librosa=[],
                audio_aug={},
            ),
            # The three skeletons an admin fills in from the console: a range and volume-only
            # augmentation, and no items until a task names them.
            "explicit": CategoryConfig(
                duration_min=0.5,
                duration_max=3.5,
                augment=True,
                librosa=["volume"],
                audio_aug={},
            ),
            "vague": CategoryConfig(
                duration_min=0.5,
                duration_max=3.5,
                augment=True,
                librosa=["volume"],
                audio_aug={},
            ),
            "dialect": CategoryConfig(
                duration_min=0.5,
                duration_max=3.5,
                augment=True,
                librosa=["volume"],
                audio_aug={},
            ),
        },
    )


@pytest.fixture
def make_config(base_config):
    """The base config narrowed to the named categories, thresholds optionally replaced."""

    def _make(*categories: str, quality: QualityConfig | None = None) -> TaskConfig:
        return base_config.model_copy(
            update={
                "categories": {name: base_config.categories[name] for name in categories},
                "quality": quality or base_config.quality,
            }
        )

    return _make
