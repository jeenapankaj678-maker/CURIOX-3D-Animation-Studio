#!/usr/bin/env python3
"""Validate a CURIOX storyboard/project manifest JSON file."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

VALID_ENVS = {"village", "house_interior", "courtyard", "forest", "farm_field", "riverbank"}
VALID_TIMES = {"dawn", "morning", "afternoon", "sunset", "night"}
VALID_ACTIONS = {"idle", "walk", "run", "wave", "talk", "point", "sit", "fly", "hop", "look_around"}
VALID_EXPRESSIONS = {"neutral", "happy", "sad", "surprised", "angry", "speaking", "thinking"}
VALID_CAM_MOVES = {
    "static_subtle",
    "dolly_in",
    "dolly_out",
    "pan_lr",
    "pan_rl",
    "orbit_gentle",
    "crane_down",
    "crane_up",
    "tracking_side",
}


def validate_manifest(data: dict[str, Any]) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    for key in ("project_name", "language", "resolution", "fps", "scenes"):
        if key not in data:
            errors.append(f"Missing top-level field: '{key}'")

    res = data.get("resolution")
    if isinstance(res, dict):
        w, h = res.get("width"), res.get("height")
        if not (isinstance(w, int) and isinstance(h, int) and w > 0 and h > 0):
            errors.append("'resolution' must contain positive integer 'width' and 'height'")
    elif res is not None:
        errors.append("'resolution' must be an object with 'width' and 'height'")

    fps = data.get("fps")
    if fps is not None and not (isinstance(fps, (int, float)) and 1 <= fps <= 60):
        errors.append("'fps' must be a number between 1 and 60")

    scenes = data.get("scenes")
    if not isinstance(scenes, list) or len(scenes) == 0:
        errors.append("'scenes' must be a non-empty list")
        return errors, warnings

    seen_ids: set[str] = set()
    for idx, scene in enumerate(scenes, start=1):
        prefix = f"scene[{idx}]"
        if not isinstance(scene, dict):
            errors.append(f"{prefix}: must be an object")
            continue

        sid = scene.get("id")
        if not isinstance(sid, str) or not sid.strip():
            errors.append(f"{prefix}: missing valid 'id'")
        elif sid in seen_ids:
            errors.append(f"{prefix}: duplicate scene id '{sid}'")
        else:
            seen_ids.add(sid)

        env = scene.get("environment")
        if env not in VALID_ENVS:
            warnings.append(f"{prefix} ({sid}): environment '{env}' not in standard presets {sorted(VALID_ENVS)}")

        tod = scene.get("time_of_day", "morning")
        if tod not in VALID_TIMES:
            errors.append(f"{prefix} ({sid}): invalid time_of_day '{tod}'")

        dur = scene.get("duration_sec")
        if not isinstance(dur, (int, float)) or dur <= 0:
            errors.append(f"{prefix} ({sid}): 'duration_sec' must be > 0")

        cam = scene.get("camera")
        if not isinstance(cam, dict):
            errors.append(f"{prefix} ({sid}): missing 'camera' object")
        else:
            mv = cam.get("movement")
            if mv not in VALID_CAM_MOVES:
                warnings.append(f"{prefix} ({sid}): camera movement '{mv}' not in standard list")

        for cidx, ch in enumerate(scene.get("characters", []), start=1):
            action = ch.get("action", "idle")
            expr = ch.get("expression", "neutral")
            if action not in VALID_ACTIONS:
                warnings.append(f"{prefix} char[{cidx}]: non-standard action '{action}'")
            if expr not in VALID_EXPRESSIONS:
                warnings.append(f"{prefix} char[{cidx}]: non-standard expression '{expr}'")
            if not ch.get("id"):
                errors.append(f"{prefix} char[{cidx}]: missing 'id'")

        for didx, line in enumerate(scene.get("dialogue", []), start=1):
            if not line.get("speaker") or not line.get("text"):
                errors.append(f"{prefix} dialogue[{didx}]: requires 'speaker' and 'text'")
            start = line.get("start_sec", 0)
            ldur = line.get("duration_sec", 0)
            if isinstance(dur, (int, float)) and isinstance(start, (int, float)) and isinstance(ldur, (int, float)):
                if start + ldur > dur + 0.5:
                    warnings.append(
                        f"{prefix} dialogue[{didx}]: ends at {start + ldur:.2f}s past scene duration {dur:.2f}s"
                    )

    return errors, warnings


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: validate_manifest.py <manifest.json>", file=sys.stderr)
        return 2
    path = Path(sys.argv[1])
    if not path.is_file():
        print(f"ERROR: File not found: {path}", file=sys.stderr)
        return 2

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(f"ERROR: Invalid JSON in {path}: {exc}", file=sys.stderr)
        return 1

    errors, warnings = validate_manifest(data)
    for w in warnings:
        print(f"WARN : {w}")
    for e in errors:
        print(f"ERROR: {e}")

    if errors:
        print(f"FAILED: {len(errors)} error(s), {len(warnings)} warning(s)")
        return 1
    total_dur = sum(float(s.get("duration_sec", 0)) for s in data.get("scenes", []))
    print(f"OK: {len(data['scenes'])} scene(s), total duration {total_dur:.2f}s, {len(warnings)} warning(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
