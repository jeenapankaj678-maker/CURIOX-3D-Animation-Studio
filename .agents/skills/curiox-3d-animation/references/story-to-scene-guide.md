# Converting Hindi Stories into Animated Scenes

## Input Formats Supported

- **Devanagari prose** (`एक समय की बात है...`)
- **Dialogue lines** using Hindi quotes (`"..."`, `“...”`) or speaker prefixes (`राजू: नमस्ते तोता भाई!`)
- **Hinglish scripts** (Romanized Hindi) — note: `espeak-ng -v hi` pronounces Devanagari far more accurately than Romanized Hinglish, so convert spoken lines to Devanagari before TTS synthesis.

## Story Breakdown Rules

1. **Preserve narrative beats**: Split the story into scenes whenever **location**, **time of day**, **active characters**, or **emotional turn** changes.
2. **Keep shots digestible (3–8 seconds per beat)**: Younger and family cartoon audiences stay engaged with rhythmic cuts every 4–6 seconds during narration and shorter reaction cuts (2–4 seconds) during dialogue.
3. **Estimate duration before TTS, then lock to real audio**:
   - Rough Hindi speaking pace: **~2.2 words/sec** (slow storytelling) to **~2.8 words/sec** (lively dialogue).
   - Add **0.4–0.8 s** breathing pad after narration and **0.25–0.5 s** between alternating speakers.
   - Once WAV files are generated, replace estimated durations with exact WAV durations measured via Python `wave` or `ffprobe`.
4. **Extract visual cues explicitly**:
   - `environment`: choose from `village`, `house_interior`, `courtyard`, `forest`, `riverbank`, `farm_field`.
   - `time_of_day`: `dawn`, `morning`, `afternoon`, `sunset`, `night`.
   - `characters`: list IDs matching `character_bible.json`.
   - `actions`: `idle`, `walk`, `run`, `wave`, `talk`, `point`, `sit`, `fly`, `hop`, `look_around`.
   - `expressions`: `neutral`, `happy`, `sad`, `surprised`, `angry`, `speaking`, `thinking`.
   - `sfx` & `bgm`: map keywords (`जंगल` -> `birds`, `नदी` -> `river`, `बारिश` -> `rain`, `दौड़ा` -> `footsteps`).

## Scene Manifest Structure

Every scene in `storyboard.json` follows [project_manifest.template.json](../templates/project_manifest.template.json):

```json
{
  "id": "scene_01",
  "title": "सुबह का गाँव",
  "environment": "village",
  "time_of_day": "morning",
  "duration_sec": 5.5,
  "camera": {
    "preset": "establishing_wide",
    "movement": "dolly_in",
    "target": "raju",
    "transition_out": "crossfade"
  },
  "characters": [
    {
      "id": "raju",
      "action": "walk",
      "expression": "happy",
      "start_pos": [-2.5, 0, 1.5],
      "end_pos": [0.0, 0, 0.2]
    }
  ],
  "dialogue": [
    {
      "speaker": "narrator",
      "text": "एक सुंदर गाँव में राजू नाम का एक खुशमिजाज लड़का रहता था।",
      "start_sec": 0.4,
      "duration_sec": 4.4,
      "emotion": "warm"
    }
  ],
  "bgm": "village_morning",
  "sfx": ["birds_chirp", "footsteps_soft"]
}
```

## Automation Command

```bash
python3 .agents/skills/curiox-3d-animation/scripts/story_to_storyboard.py \
  --input path/to/hindi_story.txt \
  --output path/to/storyboard.json
python3 .agents/skills/curiox-3d-animation/scripts/validate_manifest.py path/to/storyboard.json
```

Always review the auto-generated storyboard to refine camera framing, character `start_pos`/`end_pos`, environment transitions, and Hindi pronunciation tweaks (e.g., expanding abbreviations or adding commas for pauses).
