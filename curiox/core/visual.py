"""Shared visual asset registry and Three.js render adapter."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from . import ASSETS_REGISTRY_PATH, REPO_ROOT, SKILL_SCRIPTS_DIR
from .models import AssetCheckResult

RENDER_SCRIPT = SKILL_SCRIPTS_DIR / "render_threejs_frames.py"


def inspect_registered_assets(registry_path: Path = ASSETS_REGISTRY_PATH) -> list[AssetCheckResult]:
    """Verify every registered production asset exists and is commercially safe."""
    data = json.loads(registry_path.read_text(encoding="utf-8"))
    results: list[AssetCheckResult] = []
    for entry in data.get("assets", []):
        full_path = REPO_ROOT / entry["path"]
        exists = full_path.is_file()
        size_bytes = full_path.stat().st_size if exists else 0
        issues: list[str] = []
        if not exists:
            issues.append("file_missing")
        if not entry.get("commercial_use", False):
            issues.append("non_commercial_license")
        results.append(
            AssetCheckResult(
                asset_id=entry["id"],
                path=entry["path"],
                exists=exists,
                size_bytes=size_bytes,
                license=entry.get("license", "UNKNOWN"),
                commercial_use=bool(entry.get("commercial_use", False)),
                issues=issues,
            )
        )
    return results


def render_threejs_scene(html_path: Path, out_dir: Path, width: int, height: int, fps: int, duration: float, max_frames: int | None = None) -> int:
    """Invoke existing render_threejs_frames.py script."""
    cmd = [
        sys.executable,
        str(RENDER_SCRIPT),
        "--html",
        str(html_path),
        "--out-dir",
        str(out_dir),
        "--width",
        str(width),
        "--height",
        str(height),
        "--fps",
        str(fps),
        "--duration",
        str(duration),
    ]
    if max_frames is not None:
        cmd.extend(["--max-frames", str(max_frames)])
    return subprocess.run(cmd, check=False).returncode
