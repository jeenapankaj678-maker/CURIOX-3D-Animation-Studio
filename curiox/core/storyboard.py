"""Shared storyboard validation adapter reusing existing validate_manifest.py."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from . import SKILL_SCRIPTS_DIR

VALIDATE_SCRIPT = SKILL_SCRIPTS_DIR / "validate_manifest.py"


def validate_storyboard(manifest_json: Path) -> int:
    """Invoke the existing skill validate_manifest.py script."""
    return subprocess.run([sys.executable, str(VALIDATE_SCRIPT), str(manifest_json)], check=False).returncode
