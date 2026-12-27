"""Shared voice adapter reusing existing generate_hindi_tts.py."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from . import SKILL_SCRIPTS_DIR

TTS_SCRIPT = SKILL_SCRIPTS_DIR / "generate_hindi_tts.py"


def synthesize_voice(text: str, output_wav: Path, voice: str = "hi", speed: int = 145, pitch: int = 50, envelope_json: Path | None = None) -> int:
    """Invoke existing offline FOSS espeak-ng TTS script."""
    cmd = [
        sys.executable,
        str(TTS_SCRIPT),
        "--text",
        text,
        "--voice",
        voice,
        "--speed",
        str(speed),
        "--pitch",
        str(pitch),
        "--output",
        str(output_wav),
    ]
    if envelope_json is not None:
        cmd.extend(["--envelope-json", str(envelope_json)])
    return subprocess.run(cmd, check=False).returncode
