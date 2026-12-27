"""Shared script adapter reusing existing story_to_storyboard.py."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from . import SKILL_SCRIPTS_DIR

STORY_SCRIPT = SKILL_SCRIPTS_DIR / "story_to_storyboard.py"


def script_to_storyboard(input_txt: Path, output_json: Path, project_name: str, width: int = 1280, height: int = 720, fps: int = 24) -> int:
    """Invoke the existing skill story_to_storyboard.py script."""
    cmd = [
        sys.executable,
        str(STORY_SCRIPT),
        "--input",
        str(input_txt),
        "--output",
        str(output_json),
        "--project-name",
        project_name,
        "--width",
        str(width),
        "--height",
        str(height),
        "--fps",
        str(fps),
    ]
    return subprocess.run(cmd, check=False).returncode
