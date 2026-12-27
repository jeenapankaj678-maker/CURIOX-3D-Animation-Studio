---
name: curiox-3d-animation
description: >-
  End-to-end free, open-source, CPU-safe workflow for turning Hindi stories into
  3D cartoon animated MP4 videos in CURIOX 3D Animation Studio. Use this skill
  when the user asks to storyboard a Hindi story, build consistent 3D cartoon
  characters, design Indian village/house/forest/outdoor Three.js environments,
  animate walking/running/talking/facial expressions and cinematic cameras,
  synthesize Hindi narration and dialogue with background music and SFX,
  assemble scenes into MP4 with FFmpeg, evaluate Blender rendering, or verify
  rendered video files.
---

# CURIOX 3D Animation Studio

This skill defines the standard, repeatable pipeline for producing Hindi 3D cartoon animated videos using **free and open-source tools only**, **Python automation**, **Three.js** as the primary renderer, and **CPU-safe execution** (no GPU assumed, no paid APIs).

> [!IMPORTANT]
> **Hard Verification Rule**: Never claim a video, audio track, or scene render succeeded until you inspect the actual generated file on disk (for MP4s, run [verify_mp4.py](./scripts/verify_mp4.py) and confirm both `ffprobe` stream checks and a full `ffmpeg` decode pass).

## Preflight Check (Always Run First)

Before generating assets or rendering scenes, probe the active machine:

```bash
python3 .agents/skills/curiox-3d-animation/scripts/check_environment.py
```

See [environment-and-tools.md](./references/environment-and-tools.md) for the verified cloud environment matrix, CPU-only SwiftShader WebGL flags, and the **Three.js vs. Blender 4.x evaluation**.

## 10-Stage Animation Workflow

1. **Convert Hindi Story to Scenes** — Parse Devanagari or Hinglish story text into ordered scene beats, dialogue lines, speaker tags, moods, and timing estimates using [story_to_storyboard.py](./scripts/story_to_storyboard.py) and [story-to-scene-guide.md](./references/story-to-scene-guide.md). Validate with [validate_manifest.py](./scripts/validate_manifest.py).
2. **Design Consistent 3D Cartoon Characters** — Define proportions, color palettes, outfits, hair/accessories, voice IDs, and expression ranges once in a character bible based on [character_bible.template.json](./templates/character_bible.template.json). Follow [character-and-animation-guide.md](./references/character-and-animation-guide.md).
3. **Build Indian Environments** — Assemble modular **village (gaon)**, **house (ghar/aangan)**, **forest (jungle)**, and **outdoor** sets with culturally accurate architecture, flora, warm lighting, and CPU-friendly low-poly geometry. Read [indian-environments-guide.md](./references/indian-environments-guide.md).
4. **Animate Characters (Walk, Run, Talk, Expressions)** — Use procedural joint hierarchies and deterministic time `t` functions for walking, running, arm gestures, head nods, blinking, mouth/jaw lip-sync, and facial emotions (`neutral`, `happy`, `sad`, `surprised`, `angry`, `speaking`). Details in [character-and-animation-guide.md](./references/character-and-animation-guide.md).
5. **Design Cinematic Camera Movements** — Assign each shot an explicit framing preset (wide establishing, medium two-shot, close-up, over-the-shoulder) and eased camera rig move (dolly, pan, orbit, crane, tracking). Read [camera-cinematography.md](./references/camera-cinematography.md).
6. **Generate Scene-by-Scene Animations** — Author scenes from [threejs_scene.template.html](./templates/threejs_scene.template.html) using a deterministic `window.__CURIOX__.setTime(t)` hook so frames can be stepped cleanly on CPU without relying on real-time FPS. Capture frames via [render_threejs_frames.py](./scripts/render_threejs_frames.py) using headless Google Chrome + SwiftShader WebGL. For offline hero shots requiring raytracing or advanced rigging, review the Blender template at [blender_eval_scene.py](./templates/blender_eval_scene.py).
7. **Integrate Hindi Narration & Dialogues** — Generate per-line WAV tracks with [generate_hindi_tts.py](./scripts/generate_hindi_tts.py) (100% offline FOSS `espeak-ng` by default; optional higher-quality FOSS alternatives noted in [audio-and-ffmpeg-pipeline.md](./references/audio-and-ffmpeg-pipeline.md)). Measure exact WAV durations and sync scene lengths and mouth-open windows to the real audio duration.
8. **Add Background Music & Sound Effects** — Synthesize royalty-free procedural ambient BGM beds and SFX cues (footsteps, wind, birds, chime) with [synth_sfx_bgm.py](./scripts/synth_sfx_bgm.py), or mix user-provided CC0/open-licensed WAV files.
9. **Assemble Scenes into MP4 via FFmpeg** — Stitch scene frame sequences or clips, place dialogue/narration lines on the timeline, apply gentle BGM ducking under speech, and encode H.264 (`libx264`, `yuv420p`) + AAC with `+faststart` using [assemble_mp4.py](./scripts/assemble_mp4.py).
10. **Verify the Final Video** — Run [verify_mp4.py](./scripts/verify_mp4.py) to check container integrity, video/audio codecs, pixel format, resolution, frame rate, non-zero duration, file size, audio stream presence, and full decode pass with zero errors.

## Directory Contents

| Folder | Purpose |
| :--- | :--- |
| `references/` | Detailed guides for environment/Blender eval, storyboarding, characters, Indian sets, camera work, and audio/FFmpeg. |
| `scripts/` | Tested Python CLI automation scripts (`check_environment`, `validate_manifest`, `story_to_storyboard`, `generate_hindi_tts`, `synth_sfx_bgm`, `render_threejs_frames`, `assemble_mp4`, `verify_mp4`, `check_skill`). |
| `templates/` | Reusable JSON schemas (`project_manifest`, `character_bible`), Three.js scene template, and Blender 4.x evaluation script. |
| `examples/` | Sample Hindi village story, curated storyboard JSON, character bible, and self-contained Three.js demo scene. |

## Core Technical Rules

- **Free & open-source only**: No paid APIs, no proprietary SaaS TTS, no API keys required.
- **CPU-first rendering**: Prefer Three.js (`THREE.MeshStandardMaterial` / `MeshLambertMaterial`, modest shadow maps, low-poly stylized geometry) with deterministic frame capture; never assume a CUDA/NVIDIA GPU.
- **Reproducible automation**: Drive manifests, audio generation, frame capture, assembly, and verification through Python scripts with clear exit codes.
- **Verify skill health**: After modifying this skill, run:
  ```bash
  python3 .agents/skills/curiox-3d-animation/scripts/check_skill.py
  ```

## Quick Example Flow (Smoke Test Only — Do Not Skip Checks)

```bash
# 1. Story -> Storyboard JSON
python3 .agents/skills/curiox-3d-animation/scripts/story_to_storyboard.py \
  --input .agents/skills/curiox-3d-animation/examples/sample_hindi_story.txt \
  --output /tmp/curiox_storyboard.json

# 2. Validate storyboard manifest
python3 .agents/skills/curiox-3d-animation/scripts/validate_manifest.py \
  /tmp/curiox_storyboard.json

# 3. Synthesize one Hindi line (offline espeak-ng)
python3 .agents/skills/curiox-3d-animation/scripts/generate_hindi_tts.py \
  --text "नमस्ते! यह एक परीक्षण है।" \
  --output /tmp/curiox_test_hi.wav

# 4. Synthesize procedural ambient BGM & SFX
python3 .agents/skills/curiox-3d-animation/scripts/synth_sfx_bgm.py \
  --preset village_morning --duration 3.0 --output /tmp/curiox_bgm.wav
```

For full end-to-end assembly and verification commands, read [audio-and-ffmpeg-pipeline.md](./references/audio-and-ffmpeg-pipeline.md).
