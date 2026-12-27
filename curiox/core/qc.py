"""Shared quality-control adapter reusing verify_mp4.py, check_environment.py, and check_skill.py."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from . import SKILL_SCRIPTS_DIR

VERIFY_MP4_SCRIPT = SKILL_SCRIPTS_DIR / "verify_mp4.py"
CHECK_ENV_SCRIPT = SKILL_SCRIPTS_DIR / "check_environment.py"
CHECK_SKILL_SCRIPT = SKILL_SCRIPTS_DIR / "check_skill.py"


def verify_mp4(video_path: Path, require_audio: bool = True) -> int:
    cmd = [sys.executable, str(VERIFY_MP4_SCRIPT), str(video_path)]
    if require_audio:
        cmd.append("--require-audio")
    return subprocess.run(cmd, check=False).returncode


def check_environment() -> int:
    return subprocess.run([sys.executable, str(CHECK_ENV_SCRIPT)], check=False).returncode


def check_skill() -> int:
    return subprocess.run([sys.executable, str(CHECK_SKILL_SCRIPT)], check=False).returncode
