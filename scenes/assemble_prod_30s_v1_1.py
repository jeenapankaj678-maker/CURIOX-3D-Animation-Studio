#!/usr/bin/env python3
"""Assemble the V1.1 30s CURIOX production MP4 with clean padded ASS subtitle boxes and side-by-side QA."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OLD_WORK = ROOT / "build" / "prod_30s"
WORK = ROOT / "build" / "prod_30s_v1_1"
FRAMES = WORK / "frames"
AUDIO = OLD_WORK / "audio"  # Reuse verified V1.0 audio tracks (eSpeak untouched until TTS switch approved).
SUBS = WORK / "subtitles_hi_v1_1.ass"
OUT_MP4 = WORK / "raju_tota_mysterious_sound_30s_v1_1.mp4"
CONTACT = WORK / "qa" / "contact_sheet_30s_v1_1.jpg"
COMPARE = WORK / "qa" / "compare_v1_vs_v1_1.jpg"

DIALOGUE_CUES = [
    ("0:00:00.20", "0:00:05.35", "Narrator", "सुबह का समय था। राजू अपने गाँव के रास्ते से जा रहा था।"),
    ("0:00:05.70", "0:00:09.80", "Raju", "राजू: अरे तोता भाई! सुबह कितनी शांत और सुहावनी है।"),
    ("0:00:10.30", "0:00:14.75", "Narrator", "तभी पुराने कुएँ के पास से एक रहस्यमयी आवाज़ आई!"),
    ("0:00:15.20", "0:00:18.75", "Raju", "राजू: सुना तुमने? यह आवाज़ कहाँ से आ रही है?"),
    ("0:00:19.15", "0:00:23.60", "Tota", "तोता: राजू भाई, चलो देखते हैं! वह आवाज़ शायद आँगन से है!"),
    ("0:00:23.85", "0:00:29.90", "Narrator", "तो वह बस हवा और घंटी की मीठी धुन थी। दोनों हँसते हुए चल पड़े।"),
]


def measure_text_width(text: str, font_size: int = 34) -> int:
    for candidate in ("/usr/share/fonts/truetype/freefont/FreeSansBold.ttf", "/usr/share/fonts/truetype/freefont/FreeSans.ttf"):
        p = Path(candidate)
        if p.is_file():
            font = ImageFont.truetype(str(p), font_size)
            bbox = font.getbbox(text)
            return max(260, bbox[2] - bbox[0])
    return int(len(text) * font_size * 0.52)


def rounded_rect_ass(w: int, h: int, r: int = 10) -> str:
    """ASS vector drawing in [0..w, 0..h] so \\an5\\pos(640,y) centers cleanly in libass."""
    k = int(round(r * 0.55228))
    x0, x1 = 0, int(w)
    y0, y1 = 0, int(h)
    ri = int(r)
    return (
        f"m {x0 + ri} {y0} "
        f"l {x1 - ri} {y0} "
        f"b {x1 - ri + k} {y0} {x1} {y0 + ri - k} {x1} {y0 + ri} "
        f"l {x1} {y1 - ri} "
        f"b {x1} {y1 - ri + k} {x1 - ri + k} {y1} {x1 - ri} {y1} "
        f"l {x0 + ri} {y1} "
        f"b {x0 + ri - k} {y1} {x0} {y1 - ri + k} {x0} {y1 - ri} "
        f"l {x0} {y0 + ri} "
        f"b {x0} {y0 + ri - k} {x0 + ri - k} {y0} {x0 + ri} {y0}"
    )


def build_clean_ass() -> None:
    """Two-layer ASS subtitle file: uniform padded flat-bottom pill (Layer 0) + crisp text (Layer 1)."""
    lines = [
        "[Script Info]",
        "Title: Raju and Tota - The Mysterious Sound (Hindi V1.1)",
        "ScriptType: v4.00+",
        "PlayResX: 1280",
        "PlayResY: 720",
        "ScaledBorderAndShadow: yes",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        # Layer 0 solid translucent dark backdrop pill (no jagged glyph bounding boxes!)
        "Style: BoxBG,FreeSans,20,&H32100E0C,&H000000FF,&H00100E0C,&H00000000,0,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1",
        # Layer 1 crisp Devanagari text with generous bottom clearance inside pill
        "Style: Narrator,FreeSans,33,&H00FFFFFF,&H000000FF,&H00120E0B,&H00000000,1,0,0,0,100,100,0,0,1,1.6,1.0,5,40,40,0,1",
        "Style: Raju,FreeSans,33,&H009BE8FF,&H000000FF,&H00120E0B,&H00000000,1,0,0,0,100,100,0,0,1,1.6,1.0,5,40,40,0,1",
        "Style: Tota,FreeSans,33,&H008CFF9E,&H000000FF,&H00120E0B,&H00000000,1,0,0,0,100,100,0,0,1,1.6,1.0,5,40,40,0,1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    # Center text slightly above pill center so bottom padding below Devanagari matras/nuqta is visibly generous (~18px).
    box_center_y = 666
    box_h = 66
    text_center_y = 661
    for start, end, style, text in DIALOGUE_CUES:
        tw = measure_text_width(text, 33)
        bw = min(1180, tw + 72)
        left = 640 - bw // 2
        top = box_center_y - box_h // 2
        shape = rounded_rect_ass(bw, box_h, r=10)
        lines.append(f"Dialogue: 0,{start},{end},BoxBG,BG,0,0,0,,{{\\an7\\pos({left},{top})\\p1}}{shape}{{\\p0}}")
        lines.append(f"Dialogue: 1,{start},{end},{style},{style},0,0,0,,{{\\an5\\pos(640,{text_center_y})}}{text}")

    SUBS.parent.mkdir(parents=True, exist_ok=True)
    SUBS.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"OK: Wrote clean two-layer ASS subtitles -> {SUBS}")


def run(cmd: list[str]) -> None:
    print("RUN:", " ".join(cmd[:12]), "...")
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if res.returncode != 0:
        print(res.stderr, file=sys.stderr)
        raise SystemExit(res.returncode)


def main() -> int:
    build_clean_ass()
    frame_files = sorted(FRAMES.glob("frame_*.jpg"))
    even_frames = [FRAMES / f"frame_{i:05d}.jpg" for i in range(0, 720, 2)]
    all_720 = all((FRAMES / f"frame_{i:05d}.jpg").is_file() for i in range(720))
    if not all_720 and all(p.is_file() for p in even_frames):
        for i in range(0, 720, 2):
            dst = FRAMES / f"frame_{i + 1:05d}.jpg"
            if not dst.is_file():
                shutil.copy2(FRAMES / f"frame_{i:05d}.jpg", dst)
        frame_files = sorted(FRAMES.glob("frame_*.jpg"))
        print("Expanded 360 unique frames (animated on twos) -> 720 frames @ 24 fps")

    if len(frame_files) < 720:
        print(f"ERROR: Expected 720 frames, found {len(frame_files)}", file=sys.stderr)
        return 1

    ass_path = str(SUBS.resolve()).replace("\\", "/").replace(":", "\\:")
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

    run([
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
    ])
    print(f"OK: Assembled {OUT_MP4} ({OUT_MP4.stat().st_size} bytes)")

    # 3x4 contact sheet from final V1.1 MP4.
    CONTACT.parent.mkdir(parents=True, exist_ok=True)
    timestamps = [0.8, 2.8, 6.2, 8.8, 10.8, 13.5, 16.0, 18.0, 20.2, 22.5, 25.0, 28.5]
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

    # Side-by-side Old (V1.0) vs New (V1.1) visual comparison sheet for the 5 key improved shots!
    old_mp4 = OLD_WORK / "raju_tota_mysterious_sound_30s.mp4"
    if old_mp4.is_file():
        cmp_ts = [
            ("Shot 1 (t=1.2s) — Establishing", 1.2),
            ("Shot 4 (t=16.5s) — Well Post & Framing", 16.5),
            ("Shot 4 (t=18.2s) — No Hair Crop", 18.2),
            ("Shot 5 (t=20.2s) — Tota Feet & Road", 20.2),
            ("Shot 6 (t=24.8s) — Opening Both Visible", 24.8),
        ]
        cw, ch = 560, 315
        pad_top = 34
        cmp_img = Image.new("RGB", (cw * 2 + 12, (ch + pad_top) * len(cmp_ts) + 8), (20, 22, 26))
        draw = ImageDraw.Draw(cmp_img)
        font = ImageFont.truetype("/usr/share/fonts/truetype/freefont/FreeSansBold.ttf", 18) if Path("/usr/share/fonts/truetype/freefont/FreeSansBold.ttf").is_file() else ImageFont.load_default()
        for r_idx, (label, ts) in enumerate(cmp_ts):
            y_off = r_idx * (ch + pad_top) + 6
            draw.text((10, y_off + 6), f"OLD (V1.0)  —  {label}", fill=(255, 190, 140), font=font)
            draw.text((cw + 18, y_off + 6), f"NEW (V1.1)  —  {label}", fill=(150, 240, 175), font=font)
            for c_idx, src in enumerate((old_mp4, OUT_MP4)):
                tp = tmp_dir / f"cmp_{r_idx}_{c_idx}.jpg"
                run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{ts:.2f}", "-i", str(src), "-frames:v", "1", "-q:v", "2", str(tp)])
                im = Image.open(tp).convert("RGB").resize((cw, ch), Image.Resampling.LANCZOS)
                cmp_img.paste(im, (4 + c_idx * (cw + 4), y_off + pad_top))
        cmp_img.save(COMPARE, quality=90)
        print(f"OK: Side-by-side comparison saved to {COMPARE}")

    verify_script = ROOT / ".agents" / "skills" / "curiox-3d-animation" / "scripts" / "verify_mp4.py"
    run([sys.executable, str(verify_script), str(OUT_MP4), "--require-audio", "--min-duration", "29.5"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
