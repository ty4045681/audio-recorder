"""Parameter parsing helpers for audio_aug transforms."""

from __future__ import annotations

import hashlib
import json
import math
from typing import Any

import numpy as np


def require_range(name: str, value: float, minimum: float, maximum: float) -> float:
    if not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number")
    if not minimum <= value <= maximum:
        raise ValueError(f"{name} must be between {minimum:g} and {maximum:g}")
    return value


def param_float(params: dict[str, Any], name: str, default: float) -> float:
    raw_value = params.get(name, default)
    try:
        value = float(raw_value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be a finite number") from exc
    if not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number")
    return value


def param_int(params: dict[str, Any], name: str, default: int) -> int:
    raw_value = params.get(name, default)
    try:
        return int(raw_value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be an integer") from exc


def rng_from_params(params: dict[str, Any]) -> np.random.Generator:
    return np.random.default_rng(param_int(params, "seed", 0))


def params_id(params: dict[str, Any]) -> str:
    blob = json.dumps(params, sort_keys=True, default=str).encode("utf-8")
    return "p" + hashlib.sha1(blob).hexdigest()[:7]


def serialize_params(params: dict[str, Any]) -> str:
    return ",".join(f"{k}={params[k]}" for k in sorted(params))
