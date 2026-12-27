#!/usr/bin/env python3
"""Generate offline Hindi narration/dialogue WAV using free open-source espeak-ng."""

from __future__ import annotations

import argparse
import array
import json
import math
import shutil
import subprocess
import sys
import wave
from pathlib import Path


def measure_wav_and_envelope(wav_path: Path, fps: int = 24) -> dict:
    with wave.open(str(wav_path), "rb") as wf:
        frames = wf.getnframes()
        rate = wf.getframerate()
        channels = wf.getnchannels()
        sampwidth = wf.getsampwidth()
        raw = wf.readframes(frames)

    duration = frames / float(rate) if rate else 0.0
    envelope: list[float] = []
    if sampwidth == 2 and frames > 0:
        samples = array.array("h")
        samples.frombytes(raw)
        if channels > 1:
            samples = array.array("h", samples[::channels])
        step = max(1, int(rate / fps))
        rms_vals = []
        for i in range(0, len(samples), step):
            chunk = samples[i : i + step]
            if not chunk:
                continue
            mean_sq = sum(float(s) * float(s) for s in chunk) / len(chunk)
            rms_vals.append(math.sqrt(mean_sq))
        peak = max(rms_vals) if rms_vals else 1.0
        peak = peak if peak > 1e-6 else 1.0
        envelope = [round(min(1.0, v / peak), 3) for v in rms_vals]

    return {
        "path": str(wav_path),
        "sample_rate": rate,
        "channels": channels,
        "duration_sec": round(duration, 3),
        "lip_sync_fps": fps,
        "lip_sync_envelope": envelope,
    }


def synthesize_hindi_espeak(
    text: str,
    output: Path,
    voice: str = "hi",
    speed: int = 145,
    pitch: int = 50,
    amp: int = 170,
    fps: int = 24,
) -> dict:
    if not shutil.which("espeak-ng"):
        raise RuntimeError("espeak-ng is not installed. Install with: sudo apt-get install -y espeak-ng")

    output.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "espeak-ng",
        "-v",
        voice,
        "-s",
        str(speed),
        "-p",
        str(pitch),
        "-a",
        str(amp),
        "-w",
        str(output),
        text,
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=60, check=False)
    if res.returncode != 0:
        raise RuntimeError(f"espeak-ng failed ({res.returncode}): {res.stderr.strip()}")
    if not output.is_file() or output.stat().st_size <= 44:
        raise RuntimeError(f"Generated WAV is missing or empty: {output}")

    return measure_wav_and_envelope(output, fps=fps)


def main() -> int:
    parser = argparse.ArgumentParser(description="Synthesize offline Hindi WAV via espeak-ng.")
    parser.add_argument("--text", required=True, help="Hindi (Devanagari recommended) text")
    parser.add_argument("--output", required=True, help="Output WAV file path")
    parser.add_argument("--voice", default="hi", help="espeak-ng voice name (default: hi)")
    parser.add_argument("--speed", type=int, default=145, help="Words per minute (default: 145)")
    parser.add_argument("--pitch", type=int, default=50, help="Pitch 0-99 (default: 50)")
    parser.add_argument("--amp", type=int, default=170, help="Amplitude 0-200 (default: 170)")
    parser.add_argument("--fps", type=int, default=24, help="Lip-sync envelope sample rate")
    parser.add_argument("--envelope-json", help="Optional path to save duration & lip-sync envelope JSON")
    args = parser.parse_args()

    try:
        meta = synthesize_hindi_espeak(
            text=args.text,
            output=Path(args.output),
            voice=args.voice,
            speed=args.speed,
            pitch=args.pitch,
            amp=args.amp,
            fps=args.fps,
        )
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    if args.envelope_json:
        ep = Path(args.envelope_json)
        ep.parent.mkdir(parents=True, exist_ok=True)
        ep.write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(f"OK: {meta['path']} ({meta['duration_sec']:.2f}s, {meta['sample_rate']} Hz, {len(meta['lip_sync_envelope'])} envelope frames)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
