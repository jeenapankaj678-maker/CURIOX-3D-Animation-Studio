"""Shared data models for CURIOX All-in-One production modes."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class ModeSpec:
    id: str
    display_name: str
    description: str
    aspect_ratio: str
    width: int
    height: int
    fps: int
    target_duration_range_sec: list[int]
    renderer_preference: list[str]
    pacing_shot_sec: list[float]
    default_bgm: str
    voice_profile: dict[str, Any] = field(default_factory=dict)
    camera_presets: list[str] = field(default_factory=list)
    enabled_modules: list[str] = field(default_factory=list)
    requires_commercial_safe_assets: bool = True


@dataclass
class ResearchBrief:
    topic: str
    language: str
    key_points: list[str] = field(default_factory=list)
    sources: list[str] = field(default_factory=list)


@dataclass
class AssetCheckResult:
    asset_id: str
    path: str
    exists: bool
    size_bytes: int
    license: str
    commercial_use: bool
    issues: list[str] = field(default_factory=list)
