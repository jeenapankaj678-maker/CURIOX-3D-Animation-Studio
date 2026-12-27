"""Shared editing & audio synthesis adapter reusing existing synth_sfx_bgm.py and assemble_mp4.py."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from . import SKILL_SCRIPTS_DIR

SYNTH_SCRIPT = SKILL_SCRIPTS_DIR / "synth_sfx_bgm.py"
ASSEMBLE_SCRIPT = SKILL_SCRIPTS_DIR / "assemble_mp4.py"


def synthesize_audio_bed(preset: str, duration: float, output_wav: Path) -> int:
    """Invoke existing procedural BGM/SFX generator."""
    return subprocess.run(
        [sys.executable, str(SYNTH_SCRIPT), "--preset", preset, "--duration", str(duration), "--output", str(output_wav)],
        check=False,
    ).returncode


def assemble_video(frames_dir: Path, fps: int, output_mp4: Path, dialogue: Path | None = None, bgm: Path | None = None, sfx: list[Path] | None = None, preset: str = "medium") -> int:
    """Invoke existing FFmpeg MP4 assembly script."""
    cmd = [
        sys.executable,
        str(ASSEMBLE_SCRIPT),
        "--frames-dir",
        str(frames_dir),
        "--fps",
        str(fps),
        "--preset",
        preset,
        "--output",
        str(output_mp4),
    ]
    if dialogue:
        cmd.extend(["--dialogue", str(dialogue)])
    if bgm:
        cmd.extend(["--bgm", str(bgm)])
    for s in sfx or []:
        cmd.extend(["--sfx", str(s)])
    return subprocess.run(cmd, check=False).returncode
