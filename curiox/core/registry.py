"""Production-mode registry loader and validator."""

from __future__ import annotations

import json
from pathlib import Path

from . import MODES_DIR
from .models import ModeSpec

REQUIRED_MODE_KEYS = {
    "id",
    "display_name",
    "description",
    "aspect_ratio",
    "width",
    "height",
    "fps",
    "target_duration_range_sec",
    "renderer_preference",
    "pacing_shot_sec",
    "default_bgm",
    "voice_profile",
    "camera_presets",
    "enabled_modules",
}


def load_mode(path: Path) -> ModeSpec:
    data = json.loads(path.read_text(encoding="utf-8"))
    missing = sorted(REQUIRED_MODE_KEYS - set(data.keys()))
    if missing:
        raise ValueError(f"Mode config {path.name} missing keys: {missing}")
    return ModeSpec(**data)


def list_modes(modes_dir: Path = MODES_DIR) -> dict[str, ModeSpec]:
    modes: dict[str, ModeSpec] = {}
    for p in sorted(modes_dir.glob("*.json")):
        spec = load_mode(p)
        modes[spec.id] = spec
    return modes
