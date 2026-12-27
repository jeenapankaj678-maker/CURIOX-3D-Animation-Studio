#!/usr/bin/env python3
"""Assemble the 30s CURIOX production test MP4 with multi-track Hindi audio, SFX, BGM, and ASS subtitles."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT / "build" / "prod_30s"
FRAMES = WORK / "frames"
AUDIO = WORK / "audio"
SUBS = WORK / "subtitles_hi.ass"
OUT_MP4 = WORK / "raju_tota_mysterious_sound_30s.mp4"
CONTACT = WORK / "qa" / "contact_sheet_30s.jpg"


def run(cmd: list[str]) -> None:
    print("RUN:", " ".join(cmd[:12]), "...")
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if res.returncode != 0:
        print(res.stderr, file=sys.stderr)
        raise SystemExit(res.returncode)


def main() -> int:
    frame_files = sorted(FRAMES.glob("frame_*.jpg"))
    even_frames = [FRAMES / f"frame_{i:05d}.jpg" for i in range(0, 720, 2)]
    all_720 = all((FRAMES / f"frame_{i:05d}.jpg").is_file() for i in range(720))
    if not all_720 and all(p.is_file() for p in even_frames):
        # Animate on twos: duplicate each unique 12fps frame cleanly to produce 720 frames @ 24fps.
        import shutil
        for i in range(0, 720, 2):
            dst = FRAMES / f"frame_{i + 1:05d}.jpg"
            if not dst.is_file():
                shutil.copy2(FRAMES / f"frame_{i:05d}.jpg", dst)
        frame_files = sorted(FRAMES.glob("frame_*.jpg"))
        print("Expanded 360 unique frames (animated on twos) -> 720 frames @ 24 fps")

    if len(frame_files) < 720:
        print(f"ERROR: Expected 720 frames, found {len(frame_files)}", file=sys.stderr)
        return 1

    # Escape path for FFmpeg ass= filter.
    ass_path = str(SUBS.resolve()).replace("\\", "/").replace(":", "\\:")

    # Inputs:
    # 0: frames
    # 1..6: dialogue lines
    # 7: bgm_village (30s)
    # 8: sfx_birds (30s)
    # 9: sfx_wind (30s)
    # 10: sfx_walk (10s) -> walk shot (0-10s)
    # 11: sfx_walk (10s) -> delayed to run shot (19.1-23.8s, trimmed & sped up)
    # 12: sfx_chime (3s) -> hit 1 at 10.1s
    # 13: sfx_chime (3s) -> hit 2 at 15.1s
    inputs = [
        "-framerate", "24", "-i", str(FRAMES / "frame_%05d.jpg"),
        "-i", str(AUDIO / "line_01_narr.wav"),
        "-i", str(AUDIO / "line_02_raju.wav"),
        "-i", str(AUDIO / "line_03_narr.wav"),
        "-i", str(AUDIO / "line_04_raju.wav"),
        "-i", str(AUDIO / "line_05_tota.wav"),
        "-i", str(AUDIO / "line_06_narr.wav"),
        "-i", str(AUDIO / "bgm_village.wav"),
        "-i", str(AUDIO / "sfx_birds.wav"),
        "-i", str(AUDIO / "sfx_wind.wav"),
        "-i", str(AUDIO / "sfx_walk.wav"),
        "-i", str(AUDIO / "sfx_walk.wav"),
        "-i", str(AUDIO / "sfx_chime.wav"),
        "-i", str(AUDIO / "sfx_chime.wav"),
    ]

    # Dialogue timestamps (ms) verified against measured WAV lengths:
    # line_01: 200ms  (+5110ms = 5.31s)
    # line_02: 5700ms (+4060ms = 9.76s)
    # line_03: 10300ms (+4430ms = 14.73s)
    # line_04: 15200ms (+3490ms = 18.69s)
    # line_05: 19150ms (+4430ms = 23.58s)
    # line_06: 23850ms (+6010ms = 29.86s)
    filter_complex = ";".join([
        "[1:a]aresample=48000,aformat=channel_layouts=stereo,volume=1.15,adelay=200|200[d1]",
        "[2:a]aresample=48000,aformat=channel_layouts=stereo,volume=1.15,adelay=5700|5700[d2]",
        "[3:a]aresample=48000,aformat=channel_layouts=stereo,volume=1.15,adelay=10300|10300[d3]",
        "[4:a]aresample=48000,aformat=channel_layouts=stereo,volume=1.15,adelay=15200|15200[d4]",
        "[5:a]aresample=48000,aformat=channel_layouts=stereo,volume=1.12,adelay=19150|19150[d5]",
        "[6:a]aresample=48000,aformat=channel_layouts=stereo,volume=1.15,adelay=23850|23850[d6]",
        "[d1][d2][d3][d4][d5][d6]amix=inputs=6:duration=longest:normalize=0[speech]",
        "[speech]asplit=2[speech_main][speech_sc]",
        "[7:a]aresample=48000,aformat=channel_layouts=stereo,volume=0.22,afade=t=in:st=0:d=0.8,afade=t=out:st=28.2:d=1.8[bgm_raw]",
        "[bgm_raw][speech_sc]sidechaincompress=threshold=0.04:ratio=5:attack=40:release=320[bgm_duck]",
        "[8:a]aresample=48000,aformat=channel_layouts=stereo,volume=0.14[birds]",
        "[9:a]aresample=48000,aformat=channel_layouts=stereo,volume=0.18[wind]",
        "[10:a]aresample=48000,aformat=channel_layouts=stereo,volume=0.28[walk]",
        "[11:a]atempo=1.45,atrim=0:4.7,asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo,volume=0.32,adelay=19100|19100[run_steps]",
        "[12:a]aresample=48000,aformat=channel_layouts=stereo,volume=0.45,adelay=10100|10100[chime1]",
        "[13:a]aresample=48000,aformat=channel_layouts=stereo,volume=0.28,adelay=15100|15100[chime2]",
        "[speech_main][bgm_duck][birds][wind][walk][run_steps][chime1][chime2]amix=inputs=8:duration=longest:normalize=0,atrim=0:30.0,asetpts=PTS-STARTPTS,alimiter=limit=0.95[aout]",
        f"[0:v]ass='{ass_path}'[vout]",
    ])

    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "warning",
        *inputs,
        "-filter_complex", filter_complex,
        "-map", "[vout]", "-map", "[aout]",
        "-t", "30.0",
        "-c:v", "libx264", "-preset", "medium", "-crf", "21",
        "-r", "24", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-movflags", "+faststart",
        str(OUT_MP4),
    ]
    run(cmd)
    print(f"OK: Assembled {OUT_MP4} ({OUT_MP4.stat().st_size} bytes)")

    # Extract 12 representative frames directly from the final MP4 and build a 3x4 contact sheet!
    CONTACT.parent.mkdir(parents=True, exist_ok=True)
    timestamps = [0.8, 2.8, 6.2, 8.8, 10.8, 13.5, 16.0, 18.0, 20.2, 22.5, 25.0, 28.5]
    from PIL import Image
    tw, th = 426, 240
    sheet = Image.new("RGB", (tw * 3, th * 4), (16, 18, 22))
    tmp_dir = WORK / "qa" / "_mp4_tiles"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    for i, ts in enumerate(timestamps):
        tp = tmp_dir / f"tile_{i:02d}.jpg"
        run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{ts:.2f}", "-i", str(OUT_MP4), "-frames:v", "1", "-q:v", "2", str(tp)])
        im = Image.open(tp).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        sheet.paste(im, ((i % 3) * tw, (i // 3) * th))
    sheet.save(CONTACT, quality=90)
    print(f"OK: Contact sheet saved to {CONTACT}")

    # Mandatory MP4 verification using skill's verify_mp4.py!
    verify_script = ROOT / ".agents" / "skills" / "curiox-3d-animation" / "scripts" / "verify_mp4.py"
    run([sys.executable, str(verify_script), str(OUT_MP4), "--require-audio", "--min-duration", "29.5"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
