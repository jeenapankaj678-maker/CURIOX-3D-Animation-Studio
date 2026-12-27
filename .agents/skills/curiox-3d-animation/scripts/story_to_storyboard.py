#!/usr/bin/env python3
"""Convert a Hindi story text file into a scene-by-scene storyboard JSON scaffold."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ENV_KEYWORDS = [
    ("house_interior", ["कमरे", "कमरा", "रसोई", "अंदर", "घर के अंदर"]),
    ("courtyard", ["आँगन", "आंगन", "बरामदा", "चबूतरा"]),
    ("forest", ["जंगल", "पेड़ों", "पेड़", "वन", "झाड़ी"]),
    ("riverbank", ["नदी", "तालाब", "किनारे", "पानी", "घाट"]),
    ("farm_field", ["खेत", "फसल", "धान", "गेहूँ"]),
    ("village", ["गाँव", "गांव", "गलियां", "गली", "कुआँ", "कुआं", "घर"]),
]

TIME_KEYWORDS = [
    ("dawn", ["भोर", "तड़के", "पौ फटते"]),
    ("night", ["रात", "चाँद", "चांद", "अंधेरा", "तारे"]),
    ("sunset", ["शाम", "सूरज डूब", "संध्या"]),
    ("afternoon", ["दोपहर", "धूप"]),
    ("morning", ["सुबह", "सवेरे", "धूप निकली"]),
]

SFX_KEYWORDS = {
    "birds_chirp": ["पक्षी", "तोता", "चिड़िया", "जंगल", "सुबह"],
    "footsteps_soft": ["चला", "चलकर", "दौड़ा", "भागा", "रास्ते"],
    "wind_gentle": ["हवा", "पेड़", "शाम", "रात"],
    "chime_magic": ["जादू", "चमक", "खुशी", "सीख", "मुस्कराया"],
}

BGM_BY_ENV = {
    "village": "village_morning",
    "house_interior": "village_morning",
    "courtyard": "village_morning",
    "forest": "forest_mystery",
    "riverbank": "village_morning",
    "farm_field": "happy_ending",
}

CAM_CYCLE = [
    ("establishing_wide", "crane_down"),
    ("medium_full", "tracking_side"),
    ("medium_two_shot", "dolly_in"),
    ("close_up", "static_subtle"),
    ("establishing_wide", "dolly_out"),
]

SPEAKER_RE = re.compile(r"^([^\s:：]{1,24})\s*[:：]\s*(.+)$")


def detect_env(text: str, default: str = "village") -> str:
    for env, words in ENV_KEYWORDS:
        if any(w in text for w in words):
            return env
    return default


def detect_time(text: str, default: str = "morning") -> str:
    for tod, words in TIME_KEYWORDS:
        if any(w in text for w in words):
            return tod
    return default


def detect_sfx(text: str) -> list[str]:
    hits = [name for name, words in SFX_KEYWORDS.items() if any(w in text for w in words)]
    return hits or ["wind_gentle"]


def detect_action(text: str) -> str:
    if any(w in text for w in ["दौड़ा", "भागा", "तेज़ी से"]):
        return "run"
    if any(w in text for w in ["उड़", "पंख"]):
        return "fly"
    if any(w in text for w in ["चला", "गया", "निकला", "पहुँचा"]):
        return "walk"
    if any(w in text for w in ["हाथ हिला", "नमस्ते"]):
        return "wave"
    if any(w in text for w in ["बैठा", "बैठी"]):
        return "sit"
    return "talk" if ("\"" in text or "“" in text or ":" in text) else "idle"


def detect_expression(text: str) -> str:
    if any(w in text for w in ["खुश", "हँस", "मुस्करा", "अच्छा", "शाबाश", "मित्र"]):
        return "happy"
    if any(w in text for w in ["दुख", "उदास", "रो"]):
        return "sad"
    if any(w in text for w in ["हैरान", "चौंक", "अरे", "!"]):
        return "surprised"
    if any(w in text for w in ["गुस्सा", "क्रोध"]):
        return "angry"
    return "speaking" if ("\"" in text or "“" in text or ":" in text) else "neutral"


def estimate_duration(text: str, words_per_sec: float = 2.3) -> float:
    words = [w for w in re.split(r"\s+", text.strip()) if w]
    return round(max(2.5, len(words) / words_per_sec + 0.6), 2)


def slugify_speaker(raw: str) -> str:
    clean = raw.strip().lower()
    mapping = {
        "राजू": "raju",
        "तोता": "tota",
        "दादी": "dadi",
        "माँ": "maa",
        "मां": "maa",
        "किसान": "kisan",
        "narrator": "narrator",
        "कथावाचक": "narrator",
    }
    return mapping.get(clean, clean)


def build_storyboard(story_text: str, project_name: str, width: int, height: int, fps: int) -> dict:
    # Blank lines split scenes; otherwise each paragraph/non-empty line group becomes a scene.
    blocks = [b.strip() for b in re.split(r"\n\s*\n", story_text.strip()) if b.strip()]
    if len(blocks) == 1:
        # Split single block on Hindi danda / sentence markers in groups of up to 2 sentences.
        sentences = [s.strip() for s in re.split(r"(?<=[।!?])\s+", blocks[0]) if s.strip()]
        blocks = [" ".join(sentences[i : i + 2]) for i in range(0, len(sentences), 2)]

    scenes = []
    current_env = "village"
    current_time = "morning"

    for idx, block in enumerate(blocks, start=1):
        lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
        current_env = detect_env(block, default=current_env)
        current_time = detect_time(block, default=current_time)
        action = detect_action(block)
        expression = detect_expression(block)

        dialogue = []
        cursor = 0.35
        speakers_seen: list[str] = []
        for ln in lines:
            match = SPEAKER_RE.match(ln)
            if match:
                speaker = slugify_speaker(match.group(1))
                spoken = match.group(2).strip().strip('"“”')
            else:
                speaker = "narrator"
                spoken = ln.strip().strip('"“”')
            ldur = estimate_duration(spoken, words_per_sec=2.6 if speaker != "narrator" else 2.2)
            dialogue.append(
                {
                    "speaker": speaker,
                    "text": spoken,
                    "start_sec": round(cursor, 2),
                    "duration_sec": ldur,
                    "emotion": expression,
                }
            )
            cursor += ldur + 0.35
            if speaker != "narrator" and speaker not in speakers_seen:
                speakers_seen.append(speaker)

        if not speakers_seen:
            speakers_seen = ["raju"]

        preset, movement = CAM_CYCLE[(idx - 1) % len(CAM_CYCLE)]
        if idx == len(blocks):
            preset, movement = "establishing_wide", "dolly_out"

        characters = []
        for cidx, cid in enumerate(speakers_seen):
            x_offset = -1.2 + cidx * 2.2 if len(speakers_seen) > 1 else -1.5
            end_x = x_offset + (1.6 if action in {"walk", "run"} else 0.0)
            characters.append(
                {
                    "id": cid,
                    "action": action,
                    "expression": expression,
                    "start_pos": [round(x_offset, 2), 0.0, 0.4],
                    "end_pos": [round(end_x, 2), 0.0, 0.2],
                }
            )

        bgm = "calm_night" if current_time == "night" else BGM_BY_ENV.get(current_env, "village_morning")
        scenes.append(
            {
                "id": f"scene_{idx:02d}",
                "title": f"दृश्य {idx}",
                "environment": current_env,
                "time_of_day": current_time,
                "duration_sec": round(max(3.5, cursor + 0.25), 2),
                "camera": {
                    "preset": preset,
                    "movement": movement,
                    "target": speakers_seen[0],
                    "transition_out": "fade_black" if idx == len(blocks) else "crossfade",
                },
                "characters": characters,
                "dialogue": dialogue,
                "bgm": bgm,
                "sfx": detect_sfx(block),
            }
        )

    return {
        "project_name": project_name,
        "language": "hi",
        "renderer": "threejs_swiftshader",
        "resolution": {"width": width, "height": height},
        "fps": fps,
        "scenes": scenes,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Convert a Hindi story into a CURIOX storyboard JSON.")
    parser.add_argument("--input", required=True, help="Path to UTF-8 Hindi story text file")
    parser.add_argument("--output", required=True, help="Output storyboard JSON path")
    parser.add_argument("--project-name", default="CURIOX Hindi Story", help="Project title")
    parser.add_argument("--width", type=int, default=960)
    parser.add_argument("--height", type=int, default=540)
    parser.add_argument("--fps", type=int, default=24)
    args = parser.parse_args()

    in_path = Path(args.input)
    if not in_path.is_file():
        parser.error(f"Input file not found: {in_path}")

    story_text = in_path.read_text(encoding="utf-8")
    storyboard = build_storyboard(story_text, args.project_name, args.width, args.height, args.fps)

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(storyboard, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {len(storyboard['scenes'])} scene(s) to {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
