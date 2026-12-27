#!/usr/bin/env python3
"""Strictly verify an MP4 video using ffprobe metadata checks and a full ffmpeg decode pass."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any


def verify_mp4(path: Path, require_audio: bool = False, min_duration: float = 0.1) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []

    if not shutil.which("ffprobe") or not shutil.which("ffmpeg"):
        return {
            "ok": False,
            "path": str(path),
            "errors": ["ffprobe and ffmpeg are required for MP4 verification."],
            "warnings": [],
        }

    if not path.is_file():
        return {"ok": False, "path": str(path), "errors": [f"File does not exist: {path}"], "warnings": []}

    size_bytes = path.stat().st_size
    if size_bytes < 1024:
        errors.append(f"File too small to be a valid MP4 ({size_bytes} bytes)")

    probe_cmd = [
        "ffprobe",
        "-v",
        "error",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        str(path),
    ]
    probe = subprocess.run(probe_cmd, capture_output=True, text=True, check=False)
    if probe.returncode != 0:
        errors.append(f"ffprobe failed: {probe.stderr.strip()}")
        return {"ok": False, "path": str(path), "size_bytes": size_bytes, "errors": errors, "warnings": warnings}

    meta = json.loads(probe.stdout)
    streams = meta.get("streams", [])
    fmt = meta.get("format", {})
    duration = float(fmt.get("duration") or 0.0)
    if duration < min_duration:
        errors.append(f"Duration {duration:.3f}s is below minimum {min_duration:.3f}s")

    v_streams = [s for s in streams if s.get("codec_type") == "video"]
    a_streams = [s for s in streams if s.get("codec_type") == "audio"]

    video_info = None
    if not v_streams:
        errors.append("No video stream found")
    else:
        vs = v_streams[0]
        video_info = {
            "codec": vs.get("codec_name"),
            "width": vs.get("width"),
            "height": vs.get("height"),
            "pix_fmt": vs.get("pix_fmt"),
            "r_frame_rate": vs.get("r_frame_rate"),
        }
        if not video_info["width"] or not video_info["height"]:
            errors.append("Video stream has invalid dimensions")
        if video_info["codec"] != "h264":
            warnings.append(f"Video codec is '{video_info['codec']}' (h264 recommended for max compatibility)")
        if video_info["pix_fmt"] != "yuv420p":
            warnings.append(f"Pixel format is '{video_info['pix_fmt']}' (yuv420p recommended for players)")

    audio_info = None
    if not a_streams:
        if require_audio:
            errors.append("No audio stream found (--require-audio enabled)")
        else:
            warnings.append("No audio stream present")
    else:
        aus = a_streams[0]
        audio_info = {
            "codec": aus.get("codec_name"),
            "sample_rate": aus.get("sample_rate"),
            "channels": aus.get("channels"),
        }
        if not audio_info["channels"]:
            errors.append("Audio stream reports zero channels")

    decode_cmd = ["ffmpeg", "-v", "error", "-i", str(path), "-f", "null", "-"]
    dec = subprocess.run(decode_cmd, capture_output=True, text=True, check=False)
    if dec.returncode != 0 or dec.stderr.strip():
        errors.append(f"Full decode check failed: {dec.stderr.strip() or f'exit {dec.returncode}'}")

    return {
        "ok": len(errors) == 0,
        "path": str(path),
        "size_bytes": size_bytes,
        "format": fmt.get("format_name"),
        "duration_sec": round(duration, 3),
        "video": video_info,
        "audio": audio_info,
        "decode_pass": len(errors) == 0 and dec.returncode == 0,
        "errors": errors,
        "warnings": warnings,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify an MP4 video file with ffprobe + ffmpeg decode.")
    parser.add_argument("video", help="Path to MP4 file")
    parser.add_argument("--require-audio", action="store_true", help="Fail if audio stream is missing")
    parser.add_argument("--min-duration", type=float, default=0.1, help="Minimum duration in seconds")
    parser.add_argument("--json", action="store_true", help="Print JSON report")
    args = parser.parse_args()

    report = verify_mp4(Path(args.video), require_audio=args.require_audio, min_duration=args.min_duration)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        status = "VERIFIED OK" if report["ok"] else "VERIFICATION FAILED"
        print(f"{status}: {report['path']}")
        if "size_bytes" in report:
            print(f"  Size     : {report['size_bytes']} bytes")
        if "duration_sec" in report:
            print(f"  Duration : {report['duration_sec']}s")
        if report.get("video"):
            v = report["video"]
            print(f"  Video    : {v['codec']} {v['width']}x{v['height']} ({v['pix_fmt']}) @ {v['r_frame_rate']}")
        if report.get("audio"):
            a = report["audio"]
            print(f"  Audio    : {a['codec']} {a['sample_rate']} Hz, {a['channels']} ch")
        for w in report.get("warnings", []):
            print(f"  WARN     : {w}")
        for e in report.get("errors", []):
            print(f"  ERROR    : {e}")

    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
