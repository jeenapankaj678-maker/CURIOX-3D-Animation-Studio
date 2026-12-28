#!/usr/bin/env python3
"""Assemble Part 2 (15s preview or full 180s) MP4 with multi-track Hindi audio, SFX, BGM, ASS subtitles, contact sheet & QA."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT / "build" / "part2"
AUDIO = WORK / "audio"
TIMING_JSON = WORK / "audio_timing.json"


def run(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    print("RUN:", " ".join(cmd[:12]), "...")
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if res.returncode != 0:
        print(res.stderr[-2500:], file=sys.stderr)
        raise SystemExit(res.returncode)
    return res


def expand_frames(frames_dir: Path, total_frames: int, step: int) -> None:
    """Fill intermediate frames cleanly from rendered stride frames (e.g. step=2 twos, step=4 fours) without overwriting existing."""
    if step <= 1:
        return
    base_indices = list(range(0, total_frames, step))
    missing = [i for i in base_indices if not (frames_dir / f"frame_{i:05d}.jpg").is_file()]
    if missing:
        print(f"ERROR: Missing {len(missing)} rendered keyframe(s), e.g. {missing[:5]}", file=sys.stderr)
        raise SystemExit(1)
    filled = 0
    for b in base_indices:
        src = frames_dir / f"frame_{b:05d}.jpg"
        for k in range(1, step):
            ni = b + k
            if ni >= total_frames:
                break
            dst = frames_dir / f"frame_{ni:05d}.jpg"
            if not dst.is_file():
                shutil.copy2(src, dst)
                filled += 1
    print(f"Expanded {len(base_indices)} unique frames (step={step}) -> {total_frames} frames @ 24 fps (+{filled} copies)")


def main() -> int:
    parser = argparse.ArgumentParser(description="Assemble Part 2 MP4 (15s preview or full 180s).")
    parser.add_argument("--duration", type=float, default=180.0)
    parser.add_argument("--fps", type=int, default=24)
    parser.add_argument("--step", type=int, default=4)
    parser.add_argument("--frames-dir", default="build/part2/frames")
    parser.add_argument("--subs", default="build/part2/subtitles_hi_part2.ass")
    parser.add_argument("--output", default="build/part2/raju_tota_part2_180s.mp4")
    parser.add_argument("--contact", default="build/part2/qa/contact_sheet_part2.jpg")
    parser.add_argument("--qa-json", default="build/part2/qa/qa_report_part2.json")
    args = parser.parse_args()

    frames_dir = ROOT / args.frames_dir
    subs_path = ROOT / args.subs
    out_mp4 = ROOT / args.output
    contact_path = ROOT / args.contact
    qa_json = ROOT / args.qa_json
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    contact_path.parent.mkdir(parents=True, exist_ok=True)

    total_frames = int(round(args.duration * args.fps))
    expand_frames(frames_dir, total_frames, args.step)

    timing = json.loads(TIMING_JSON.read_text(encoding="utf-8"))
    cues = [c for c in timing["cues"] if c["start"] < args.duration - 0.1]

    # Build FFmpeg inputs & filter_complex cleanly.
    inputs: list[str] = ["-framerate", str(args.fps), "-i", str(frames_dir / "frame_%05d.jpg")]
    filters: list[str] = []
    speech_labels: list[str] = []
    idx = 1

    for i, c in enumerate(cues):
        inputs.extend(["-i", c["wav"]])
        delay_ms = int(round(c["start"] * 1000))
        vol = "1.15" if c["speaker"] != "Tota" else "1.10"
        lbl = f"d{i}"
        filters.append(f"[{idx}:a]aresample=48000,aformat=channel_layouts=stereo,volume={vol},adelay={delay_ms}|{delay_ms}[{lbl}]")
        speech_labels.append(f"[{lbl}]")
        idx += 1

    mix_terms: list[str] = []
    if speech_labels:
        filters.append(f"{''.join(speech_labels)}amix=inputs={len(speech_labels)}:duration=longest:normalize=0[speech]")
        filters.append("[speech]asplit=2[speech_main][speech_sc]")
        mix_terms.append("[speech_main]")

    # BGM (ducked under speech!)
    bgm_idx = idx
    inputs.extend(["-i", str(AUDIO / "bgm_suspense_180s.wav")])
    idx += 1
    fade_out_st = max(0.5, args.duration - 2.0)
    filters.append(
        f"[{bgm_idx}:a]atrim=0:{args.duration:.2f},asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo,"
        f"volume=0.34,afade=t=in:st=0:d=0.9,afade=t=out:st={fade_out_st:.2f}:d=2.0[bgm_raw]"
    )
    if speech_labels:
        filters.append("[bgm_raw][speech_sc]sidechaincompress=threshold=0.035:ratio=4.5:attack=40:release=340[bgm_duck]")
        mix_terms.append("[bgm_duck]")
    else:
        mix_terms.append("[bgm_raw]")

    # Wind bed
    wind_idx = idx
    inputs.extend(["-i", str(AUDIO / "sfx_wind_180s.wav")])
    idx += 1
    filters.append(f"[{wind_idx}:a]atrim=0:{args.duration:.2f},asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo,volume=0.22[wind]")
    mix_terms.append("[wind]")

    # Birds fading out early dusk (0..45s)
    birds_idx = idx
    inputs.extend(["-i", str(AUDIO / "sfx_birds_dusk.wav")])
    idx += 1
    filters.append(f"[{birds_idx}:a]aresample=48000,aformat=channel_layouts=stereo,volume=0.12,afade=t=out:st=30:d=15[birds]")
    mix_terms.append("[birds]")

    # Timed SFX hits: (file, start_sec, vol, atempo_opt)
    sfx_events = [
        ("sfx_bell_high.wav", 4.1, 0.48, None),
        ("sfx_bell_high.wav", 5.2, 0.40, None),
        ("sfx_bell_high.wav", 6.3, 0.36, None),
        ("sfx_footsteps.wav", 1.0, 0.22, None),
        ("sfx_footsteps.wav", 15.6, 0.26, None),
        ("sfx_chime_deep.wav", 24.0, 0.28, None),
        ("sfx_chime_deep.wav", 46.8, 0.38, None),
        ("sfx_footsteps.wav", 62.6, 0.30, 1.45),
        ("sfx_rope_creak.wav", 81.5, 0.55, None),
        ("sfx_chime_deep.wav", 83.0, 0.42, None),
        ("sfx_footsteps.wav", 112.8, 0.30, 1.45),
        ("sfx_bell_high.wav", 131.5, 0.32, None),
        ("sfx_bell_high.wav", 147.0, 0.30, None),
        ("sfx_chime_deep.wav", 163.2, 0.50, None),
        ("sfx_chime_deep.wav", 174.5, 0.52, None),
    ]
    for s_i, (fname, st_sec, vol, tempo) in enumerate(sfx_events):
        if st_sec >= args.duration - 0.15:
            continue
        p = AUDIO / fname
        if not p.is_file():
            continue
        inputs.extend(["-i", str(p)])
        d_ms = int(round(st_sec * 1000))
        t_filt = f"atempo={tempo}," if tempo else ""
        lbl = f"sfx{s_i}"
        filters.append(f"[{idx}:a]{t_filt}aresample=48000,aformat=channel_layouts=stereo,volume={vol},adelay={d_ms}|{d_ms}[{lbl}]")
        mix_terms.append(f"[{lbl}]")
        idx += 1

    filters.append(
        f"{''.join(mix_terms)}amix=inputs={len(mix_terms)}:duration=longest:normalize=0,"
        f"atrim=0:{args.duration:.2f},asetpts=PTS-STARTPTS,alimiter=limit=0.95[aout]"
    )
    ass_esc = str(subs_path.resolve()).replace("\\", "/").replace(":", "\\:")
    filters.append(f"[0:v]ass='{ass_esc}'[vout]")

    run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "warning",
        *inputs,
        "-filter_complex", ";".join(filters),
        "-map", "[vout]", "-map", "[aout]",
        "-t", f"{args.duration:.2f}",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
        "-r", str(args.fps), "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-movflags", "+faststart",
        str(out_mp4),
    ])
    print(f"OK: Assembled {out_mp4} ({out_mp4.stat().st_size} bytes)")

    # Contact sheet: 4x3 = 12 representative frames spanning the entire video!
    n_tiles = 12
    cols, rows = 4, 3
    tw, th = 384, 216
    sheet = Image.new("RGB", (tw * cols, th * rows), (12, 14, 18))
    tmp_dir = contact_path.parent / "_tiles"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    for ti in range(n_tiles):
        ts = min(args.duration - 0.25, (ti + 0.5) * (args.duration / n_tiles))
        tp = tmp_dir / f"tile_{ti:02d}.jpg"
        run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{ts:.2f}", "-i", str(out_mp4), "-frames:v", "1", "-q:v", "2", str(tp)])
        im = Image.open(tp).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        sheet.paste(im, ((ti % cols) * tw, (ti // cols) * th))
    sheet.save(contact_path, quality=90)
    print(f"OK: Contact sheet saved -> {contact_path}")

    # Mandatory verification using skill verify_mp4.py
    verify_script = ROOT / ".agents/skills/curiox-3d-animation/scripts/verify_mp4.py"
    vres = run([sys.executable, str(verify_script), str(out_mp4), "--require-audio", "--min-duration", f"{args.duration - 0.5:.2f}", "--json"])
    vdata = json.loads(vres.stdout)
    qa_json.write_text(json.dumps({
        "mp4": vdata,
        "duration_target": args.duration,
        "stride_step": args.step,
        "dialogue_cues": len(cues),
        "contact_sheet": str(contact_path),
    }, indent=2) + "\n", encoding="utf-8")
    print("VERIFY:", json.dumps(vdata, indent=2))
    return 0 if vdata.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
