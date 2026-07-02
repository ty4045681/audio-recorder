"""Load augmentation recipe YAML files from config/aug_recipes/."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from app.core.config import PROJECT_ROOT

RECIPES_DIR = PROJECT_ROOT / "config" / "aug_recipes"


def load_recipe_params(recipe_name: str) -> dict[str, Any]:
    path = RECIPES_DIR / recipe_name
    if not path.exists():
        raise FileNotFoundError(f"recipe not found: {recipe_name}")
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if "params" in data and isinstance(data["params"], dict):
        return dict(data["params"])
    pipeline = data.get("pipeline")
    if isinstance(pipeline, list) and pipeline:
        stage = pipeline[0] or {}
        return dict(stage.get("params") or {})
    return {}


def resolve_param_set(raw: dict[str, Any]) -> dict[str, Any]:
    """Expand recipe references and merge overrides."""
    params: dict[str, Any] = {}
    if "recipe" in raw:
        params.update(load_recipe_params(str(raw["recipe"])))
    for key, value in raw.items():
        if key in {"recipe", "overrides"}:
            continue
        params[key] = value
    overrides = raw.get("overrides")
    if isinstance(overrides, dict):
        params.update(overrides)
    return params
