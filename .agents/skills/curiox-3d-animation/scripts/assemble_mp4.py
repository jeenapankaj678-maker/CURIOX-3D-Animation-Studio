#!/usr/bin/env python3
"""Assemble PNG frame sequences (or concat MP4 clips) with dialogue, BGM & SFX using FFmpeg."""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def require_ffmpeg() -> None:
    if not shutil.which("ffmpeg"):
        raise RuntimeError("ffmpeg is not installed. Install with: sudo apt-get install -y ffmpeg")


def run_ffmpeg(cmd: list[str]) -> None:
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg failed ({res.returncode}):\n{res.stderr.strip()}")


def assemble_scene(
    frames_dir: Path,
    frame_pattern: str,
    fps: int,
    output: Path,
    dialogue: Path | None = None,
    bgm: Path | None = None,
    sfx: list[Path] | None = None,
    bgm_volume: float = 0.22,
    sfx_volume: float = 0.45,
    crf: int = 23,
    preset: str = "medium",
) -> None:
    require_ffmpeg()
    if not frames_dir.is_dir():
        raise FileNotFoundError(f"Frames directory not found: {frames_dir}")
    output.parent.mkdir(parents=True, exist_ok=True)

    cmd = [
        "ffmpeg",
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-framerate",
        str(fps),
        "-i",
        str(frames_dir / frame_pattern),
    ]

    audio_inputs: list[tuple[str, Path, float]] = []
    if dialogue:
        audio_inputs.append(("dialogue", dialogue, 1.0))
    if bgm:
        audio_inputs.append(("bgm", bgm, bgm_volume))
    for item in sfx or []:
        audio_inputs.append(("sfx", item, sfx_volume))

    for _, apath, _ in audio_inputs:
        if not apath.is_file():
            raise FileNotFoundError(f"Audio file not found: {apath}")
        cmd.extend(["-i", str(apath)])

    if audio_inputs:
        filters: list[str] = []
        mix_labels: list[str] = []
        for idx, (kind, _, vol) in enumerate(audio_inputs, start=1):
            label = f"a{idx}"
            if kind == "bgm":
                # Keep BGM subtle so Hindi narration stays intelligible.
                filters.append(
                    f"[{idx}:a]aresample=48000,aformat=channel_layouts=stereo,volume={vol:.3f}[{label}]"
                )
            else:
                filters.append(
                    f"[{idx}:a]aresample=48000,aformat=channel_layouts=stereo,volume={vol:.3f}[{label}]"
                )
            mix_labels.append(f"[{label}]")

        if len(mix_labels) == 1:
            filters.append(f"{mix_labels[0]}anull[aout]")
        else:
            filters.append(
                f"{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=longest:dropout_transition=2:normalize=0[aout]"
            )
        cmd.extend(["-filter_complex", ";".join(filters), "-map", "0:v:0", "-map", "[aout]"])
        cmd.extend(["-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-shortest"])
    else:
        cmd.extend(["-map", "0:v:0"])

    cmd.extend(
        [
            "-c:v",
            "libx264",
            "-preset",
            preset,
            "-crf",
            str(crf),
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(output),
        ]
    )
    run_ffmpeg(cmd)


def concat_clips(clips: list[Path], output: Path) -> None:
    require_ffmpeg()
    for clip in clips:
        if not clip.is_file():
            raise FileNotFoundError(f"Clip not found: {clip}")
    output.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as tf:
        for clip in clips:
            escaped = str(clip.resolve()).replace("'", "'\\''")
            tf.write(f"file '{escaped}'\n")
        list_path = Path(tf.name)

    try:
        cmd = [
            "ffmpeg",
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(list_path),
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "160k",
            "-movflags",
            "+faststart",
            str(output),
        ]
        run_ffmpeg(cmd)
    finally:
        list_path.unlink(missing_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Assemble CURIOX frames & audio into MP4 with FFmpeg.")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--frames-dir", help="Directory containing PNG frame sequence")
    mode.add_argument("--concat", nargs="+", help="List of scene MP4 clips to concatenate")
    parser.add_argument("--frame-pattern", default="frame_%05d.png")
    parser.add_argument("--fps", type=int, default=24)
    parser.add_argument("--dialogue", help="Hindi narration/dialogue WAV")
    parser.add_argument("--bgm", help="Background music WAV")
    parser.add_argument("--sfx", action="append", default=[], help="SFX WAV (repeatable)")
    parser.add_argument("--bgm-volume", type=float, default=0.22)
    parser.add_argument("--sfx-volume", type=float, default=0.45)
    parser.add_argument("--crf", type=int, default=23)
    parser.add_argument("--preset", default="medium")
    parser.add_argument("--output", required=True, help="Output MP4 path")
    args = parser.parse_args()

    try:
        out = Path(args.output)
        if args.concat:
            concat_clips([Path(c) for c in args.concat], out)
        else:
            assemble_scene(
                frames_dir=Path(args.frames_dir),
                frame_pattern=args.frame_pattern,
                fps=args.fps,
                output=out,
                dialogue=Path(args.dialogue) if args.dialogue else None,
                bgm=Path(args.bgm) if args.bgm else None,
                sfx=[Path(s) for s in args.sfx],
                bgm_volume=args.bgm_volume,
                sfx_volume=args.sfx_volume,
                crf=args.crf,
                preset=args.preset,
            )
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    print(f"OK: Assembled {args.output} (run verify_mp4.py before reporting success)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
