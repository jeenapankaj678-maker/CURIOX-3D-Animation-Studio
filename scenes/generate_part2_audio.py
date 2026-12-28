#!/usr/bin/env python3
"""Generate Part 2 (180s) Hindi eSpeak-NG narration/dialogue, suspense SFX/BGM, and two-layer ASS subtitles."""

from __future__ import annotations

import json
import math
import random
import struct
import subprocess
import sys
import wave
from pathlib import Path
from PIL import ImageFont

ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT / "build" / "part2"
AUDIO_DIR = WORK / "audio"
SUBS_PATH = WORK / "subtitles_hi_part2.ass"
SUBS_PREVIEW_PATH = WORK / "subtitles_hi_part2_15s.ass"
TIMING_JSON = WORK / "audio_timing.json"

SR = 22050

# (id, start_sec, speaker, text, speed, pitch)
LINES = [
    ("l01", 0.3, "Narrator", "शाम ढलते ही पूरा गाँव एकदम शांत हो गया था।", 142, 46),
    ("l02", 4.6, "Narrator", "हवा थम चुकी थी... फिर भी आँगन की घंटी अपने आप तीन बार बजी!", 142, 46),
    ("l03", 10.2, "Raju", "राजू: तोता भाई, रुको! बिना हवा के वह घंटी कैसे बजी?", 150, 62),
    ("l04", 15.5, "Narrator", "राजू दबे पाँव बरामदे की ओर बढ़ा। दीये की लौ काँपने लगी।", 142, 46),
    ("l05", 21.8, "Raju", "राजू: यहाँ तो कोई नहीं है... लेकिन आवाज़ अभी भी आ रही है!", 148, 62),
    ("l06", 30.6, "Tota", "तोता: राजू भाई, ऊपर से मैंने देखा! घंटी नहीं, यह आवाज़ पुराने कुएँ से है!", 156, 74),
    ("l07", 38.6, "Narrator", "राजू ने मुड़कर देखा। कुएँ के ऊपर अजीब नीली चमक तैर रही थी।", 142, 46),
    ("l08", 46.6, "Raju", "राजू: सुना तुमने? कुएँ के भीतर से जैसे कोई धीरे-धीरे बुला रहा हो।", 146, 62),
    ("l09", 54.6, "Tota", "तोता: संभलकर राजू! वहाँ कुछ तो छिपा हुआ है।", 154, 74),
    ("l10", 62.6, "Narrator", "डर को पीछे छोड़कर राजू कुएँ की ओर दौड़ पड़ा, और तोता उसके साथ उड़ चला।", 146, 46),
    ("l11", 71.0, "Raju", "राजू: आज इस रहस्य का सच जानकर ही रहेंगे!", 152, 62),
    ("l12", 78.6, "Narrator", "जैसे ही राजू कुएँ के पास रुका, रस्सी अपने आप एक बार नीचे खिंच गई!", 142, 46),
    ("l13", 87.2, "Tota", "तोता: पीछे हटो! पानी के नीचे किसी धातु की भारी चीज़ गूँज रही है!", 156, 74),
    ("l14", 96.6, "Narrator", "तोता तेज़ी से नीम के पेड़ों के ऊपर उड़ गया, ताकि अँधेरे में निशान ढूँढ सके।", 144, 46),
    ("l15", 104.8, "Tota", "तोता: राजू भाई, इधर देखो! घर के पीछे चमकते धूल के निशान जा रहे हैं!", 156, 74),
    ("l16", 112.8, "Narrator", "राजू मिट्टी के रास्ते पर दौड़ते हुए उन सुनहरे निशानों का पीछा करने लगा।", 144, 46),
    ("l17", 121.0, "Raju", "राजू: ये निशान तो गाँव के सबसे पुराने मकान के पीछे जाते हैं!", 150, 62),
    ("l18", 128.6, "Narrator", "नीम के तने के पास एक पुराना पीतल का संदूक धीरे-धीरे नीली रोशनी में चमक रहा था।", 142, 46),
    ("l19", 137.8, "Raju", "राजू: अरे! इस संदूक के अंदर तो हवा से बजने वाला अनोखा घंटी-यंत्र है!", 148, 62),
    ("l20", 146.6, "Narrator", "यह कोई भूत नहीं था... बल्कि भूमिगत पानी की लहरों से गूँजने वाला पुराना संकेत-यंत्र था!", 142, 46),
    ("l21", 155.2, "Tota", "तोता: रुको राजू! इस पर वही निशान है जो पुराने कुएँ के पत्थर पर बना है!", 155, 74),
    ("l22", 162.8, "Narrator", "तभी दूर पहाड़ियों के अँधेरे में ठीक वैसी ही एक और सुनहरी रोशनी जल उठी!", 142, 46),
    ("l23", 172.2, "Raju", "राजू: इसका मतलब... हमें कोई और भी देख रहा है!", 146, 60),
]


def write_wav(path: Path, samples: list[float], sr: int = SR) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        frames = bytearray()
        for s in samples:
            v = int(max(-1.0, min(1.0, s)) * 32767.0)
            frames.extend(struct.pack("<h", v))
        wf.writeframes(bytes(frames))


def gen_suspense_bgm(duration: float = 180.0) -> list[float]:
    n = int(duration * SR)
    out = [0.0] * n
    # Minor mystery drone (D2/A2/F3/C4) evolving gently toward reveal chord (D3/F#3/A3) at 146s and cliffhanger swell at 172s.
    for i in range(n):
        t = i / SR
        fade = min(1.0, t / 1.5) * min(1.0, (duration - t) / 1.8)
        tension = 0.65 + 0.35 * math.sin(t * 0.14)
        if t < 146.0:
            s = (
                0.38 * math.sin(2 * math.pi * 73.42 * t)
                + 0.24 * math.sin(2 * math.pi * 110.0 * t + 0.3 * math.sin(t * 0.8))
                + 0.14 * math.sin(2 * math.pi * 174.61 * t) * (0.4 + 0.6 * math.sin(t * 0.35) ** 2)
                + 0.08 * math.sin(2 * math.pi * 261.63 * t) * (0.3 + 0.7 * math.sin(t * 0.22 + 1.0) ** 2)
            )
            # Subtle heartbeat pulse during well/chase (46-140s)
            if 46.0 <= t <= 145.0:
                beat_t = t % 1.15
                pulse = math.exp(-beat_t * 18.0) * 0.28 + math.exp(-max(0.0, beat_t - 0.24) * 22.0) * 0.16
                s += pulse * math.sin(2 * math.pi * 55.0 * t)
        elif t < 162.0:
            # Wonder / revelation chord (D major warm)
            s = (
                0.32 * math.sin(2 * math.pi * 146.83 * t)
                + 0.24 * math.sin(2 * math.pi * 185.0 * t)
                + 0.20 * math.sin(2 * math.pi * 220.0 * t)
                + 0.12 * math.sin(2 * math.pi * 293.66 * t) * (0.5 + 0.5 * math.sin(t * 1.4))
            )
        else:
            # Cliffhanger ominous low swell
            ramp = min(1.0, (t - 162.0) / 14.0)
            s = (
                (0.36 + 0.22 * ramp) * math.sin(2 * math.pi * 55.0 * t)
                + 0.25 * math.sin(2 * math.pi * 82.41 * t)
                + 0.18 * math.sin(2 * math.pi * 116.54 * t) * (0.4 + 0.6 * ramp)
                + 0.10 * math.sin(2 * math.pi * 233.08 * t) * ramp
            )
        out[i] = s * 0.26 * tension * fade
    return out


def gen_bell_chime(duration: float = 3.2, base_freq: float = 528.0) -> list[float]:
    n = int(duration * SR)
    out = [0.0] * n
    partials = [(1.0, 1.0, 1.3), (2.0, 0.45, 2.1), (2.76, 0.30, 2.8), (4.07, 0.18, 3.6)]
    for i in range(n):
        t = i / SR
        v = 0.0
        for mult, amp, dec in partials:
            v += amp * math.exp(-t * dec) * math.sin(2 * math.pi * base_freq * mult * t)
        env = min(1.0, t / 0.008)
        out[i] = v * env * 0.42
    return out


def gen_dusk_wind(duration: float = 180.0) -> list[float]:
    rng = random.Random(77)
    n = int(duration * SR)
    out = [0.0] * n
    lp = 0.0
    for i in range(n):
        t = i / SR
        noise = rng.uniform(-1.0, 1.0)
        lp = lp * 0.96 + noise * 0.04
        # Wind drops eerily quiet at t=4.2..9.5 (hook!), rises softly afterward.
        calm = 0.15 if 4.2 <= t <= 9.6 else 1.0
        mod = 0.55 + 0.45 * math.sin(t * 0.27)
        out[i] = lp * 0.22 * mod * calm
    return out


def gen_rope_creak(duration: float = 1.6) -> list[float]:
    rng = random.Random(99)
    n = int(duration * SR)
    out = [0.0] * n
    for i in range(n):
        t = i / SR
        env = math.sin(math.pi * t / duration) ** 1.4
        f = 180.0 + 45.0 * math.sin(t * 14.0)
        out[i] = env * (0.35 * math.sin(2 * math.pi * f * t) + 0.12 * rng.uniform(-1, 1)) * 0.35
    return out


def synth_line(line_id: str, text: str, speed: int, pitch: int) -> tuple[Path, float]:
    out = AUDIO_DIR / f"{line_id}.wav"
    clean_text = text.split(": ", 1)[-1]
    cmd = ["espeak-ng", "-v", "hi", "-s", str(speed), "-p", str(pitch), "-a", "175", "-w", str(out), clean_text]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if res.returncode != 0:
        raise RuntimeError(f"espeak-ng failed for {line_id}: {res.stderr}")
    with wave.open(str(out), "rb") as wf:
        dur = wf.getnframes() / float(wf.getframerate())
    return out, dur


def fmt_ass_time(sec: float) -> str:
    sec = max(0.0, sec)
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = sec % 60.0
    return f"{h}:{m:02d}:{s:05.2f}"


def measure_text_width(text: str, font_size: int = 32) -> int:
    for p in ("/usr/share/fonts/truetype/freefont/FreeSansBold.ttf", "/usr/share/fonts/truetype/freefont/FreeSans.ttf"):
        if Path(p).is_file():
            bbox = ImageFont.truetype(p, font_size).getbbox(text)
            return max(260, bbox[2] - bbox[0])
    return int(len(text) * font_size * 0.52)


def rounded_rect_ass(w: int, h: int, r: int = 10) -> str:
    k = int(round(r * 0.55228))
    x0, x1, y0, y1, ri = 0, int(w), 0, int(h), int(r)
    return (
        f"m {x0 + ri} {y0} l {x1 - ri} {y0} "
        f"b {x1 - ri + k} {y0} {x1} {y0 + ri - k} {x1} {y0 + ri} "
        f"l {x1} {y1 - ri} "
        f"b {x1} {y1 - ri + k} {x1 - ri + k} {y1} {x1 - ri} {y1} "
        f"l {x0 + ri} {y1} "
        f"b {x0 + ri - k} {y1} {x0} {y1 - ri + k} {x0} {y1 - ri} "
        f"l {x0} {y0 + ri} "
        f"b {x0} {y0 + ri - k} {x0 + ri - k} {y0} {x0 + ri} {y0}"
    )


def write_ass(path: Path, cues: list[dict], max_dur: float | None = None) -> None:
    lines = [
        "[Script Info]",
        "Title: Raju and Tota - The Mysterious Sound (Part 2 Hindi)",
        "ScriptType: v4.00+",
        "PlayResX: 1280",
        "PlayResY: 720",
        "ScaledBorderAndShadow: yes",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        "Style: BoxBG,FreeSans,20,&H300E0C0A,&H000000FF,&H000E0C0A,&H00000000,0,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1",
        "Style: Narrator,FreeSans,32,&H00FFFFFF,&H000000FF,&H00120E0B,&H00000000,1,0,0,0,100,100,0,0,1,1.6,1.0,5,40,40,0,1",
        "Style: Raju,FreeSans,32,&H009BE8FF,&H000000FF,&H00120E0B,&H00000000,1,0,0,0,100,100,0,0,1,1.6,1.0,5,40,40,0,1",
        "Style: Tota,FreeSans,32,&H008CFF9E,&H000000FF,&H00120E0B,&H00000000,1,0,0,0,100,100,0,0,1,1.6,1.0,5,40,40,0,1",
        "Style: Title,FreeSans,44,&H00D4F0FF,&H000000FF,&H00100C08,&H88000000,1,0,0,0,100,100,0,0,1,3.0,2.0,5,40,40,0,1",
        "Style: SubTitle,FreeSans,26,&H00E8DCC8,&H000000FF,&H00100C08,&H88000000,1,0,0,0,100,100,0,0,1,2.2,1.5,5,40,40,0,1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    # Opening title fade (0.2..3.6s)
    lines.append("Dialogue: 2,0:00:00.20,0:00:03.60,Title,Title,0,0,0,,{\\an5\\pos(640,120)\\fad(400,600)}राजू और तोता — रहस्यमयी आवाज़")
    lines.append("Dialogue: 2,0:00:00.50,0:00:03.60,SubTitle,Title,0,0,0,,{\\an5\\pos(640,168)\\fad(400,600)}भाग 2")
    # Closing cliffhanger card (175.8..179.9s) if full video
    if max_dur is None or max_dur >= 176.0:
        lines.append("Dialogue: 2,0:02:55.80,0:02:59.90,Title,Title,0,0,0,,{\\an5\\pos(640,320)\\fad(500,300)}जारी रहेगा...")
        lines.append("Dialogue: 2,0:02:56.20,0:02:59.90,SubTitle,Title,0,0,0,,{\\an5\\pos(640,378)\\fad(500,300)}भाग 3 — पहाड़ी का रहस्य")

    box_center_y = 664
    box_h = 66
    text_center_y = 659
    for c in cues:
        if max_dur is not None and c["start"] >= max_dur:
            continue
        end = min(c["end"], max_dur - 0.05) if max_dur is not None else c["end"]
        if end <= c["start"] + 0.1:
            continue
        tw = measure_text_width(c["text"], 32)
        bw = min(1196, tw + 74)
        left = 640 - bw // 2
        top = box_center_y - box_h // 2
        shape = rounded_rect_ass(bw, box_h, r=10)
        st, en = fmt_ass_time(c["start"]), fmt_ass_time(end)
        lines.append(f"Dialogue: 0,{st},{en},BoxBG,BG,0,0,0,,{{\\an7\\pos({left},{top})\\p1}}{shape}{{\\p0}}")
        lines.append(f"Dialogue: 1,{st},{en},{c['speaker']},{c['speaker']},0,0,0,,{{\\an5\\pos(640,{text_center_y})}}{c['text']}")

    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    cues: list[dict] = []
    prev_end = 0.0
    for lid, start, speaker, text, speed, pitch in LINES:
        wav_path, dur = synth_line(lid, text, speed, pitch)
        actual_start = max(start, prev_end + 0.25)
        actual_end = actual_start + dur
        cues.append({
            "id": lid,
            "speaker": speaker,
            "text": text,
            "wav": str(wav_path),
            "start": round(actual_start, 3),
            "end": round(actual_end, 3),
            "duration": round(dur, 3),
        })
        prev_end = actual_end
        status = "OVERLAP_SHIFTED" if actual_start > start + 0.01 else "OK"
        print(f"  {lid} [{speaker:8s}] {actual_start:6.2f}s -> {actual_end:6.2f}s (dur={dur:.2f}s) {status}")

    # Generate reusable procedural audio beds & SFX.
    write_wav(AUDIO_DIR / "bgm_suspense_180s.wav", gen_suspense_bgm(180.0))
    write_wav(AUDIO_DIR / "sfx_wind_180s.wav", gen_dusk_wind(180.0))
    write_wav(AUDIO_DIR / "sfx_bell_high.wav", gen_bell_chime(3.0, 659.25))
    write_wav(AUDIO_DIR / "sfx_chime_deep.wav", gen_bell_chime(3.6, 293.66))
    write_wav(AUDIO_DIR / "sfx_rope_creak.wav", gen_rope_creak(1.6))

    # Reuse existing skill synth_sfx_bgm.py for footsteps & fading dusk birds!
    synth_script = ROOT / ".agents/skills/curiox-3d-animation/scripts/synth_sfx_bgm.py"
    subprocess.run([sys.executable, str(synth_script), "--preset", "footsteps_soft", "--duration", "16.0", "--output", str(AUDIO_DIR / "sfx_footsteps.wav")], check=True)
    subprocess.run([sys.executable, str(synth_script), "--preset", "birds_chirp", "--duration", "45.0", "--output", str(AUDIO_DIR / "sfx_birds_dusk.wav")], check=True)

    TIMING_JSON.write_text(json.dumps({"duration_sec": 180.0, "cues": cues}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    write_ass(SUBS_PATH, cues, max_dur=None)
    write_ass(SUBS_PREVIEW_PATH, cues, max_dur=15.0)
    print(f"DONE: {len(cues)} cues, last cue ends at {prev_end:.2f}s -> {SUBS_PATH}")
    if prev_end > 179.8:
        print(f"WARNING: Last cue ends past 180s ({prev_end:.2f}s)!", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
