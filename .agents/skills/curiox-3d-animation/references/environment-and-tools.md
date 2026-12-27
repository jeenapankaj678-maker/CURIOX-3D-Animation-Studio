# Environment & Open-Source Tool Evaluation

## Verified Cloud Environment Baseline

Inspected on Ubuntu 24.04 (`x86_64`), **CPU-only** (no NVIDIA GPU, no `/dev/dri`):

| Component | Status | Notes |
| :--- | :--- | :--- |
| CPU / RAM / Disk | 4 vCPU, 15 GiB RAM, ~85 GiB free | Enough for stylized Three.js SwiftShader frames & FFmpeg H.264 encode. |
| GPU / Hardware GL | None | Always assume CPU-only software rendering (`SwiftShader`). |
| `python3` / `pip3` | `3.12.16` (installed) | Primary automation language. |
| `node` / `npm` | `v22.23.5` (installed) | Useful if installing local `three` package (`npm install three`). |
| `google-chrome` | `158.0.8127.36` (installed) | Headless WebGL 2.0 verified with ANGLE/SwiftShader flags. |
| `playwright` | `1.65.2` (installed) | Drives `/usr/bin/google-chrome` directly (no Chromium download needed). |
| `Pillow` (`PIL`) | `13.0.0` (installed) | Image inspection, contact sheets, overlay/subtitle compositing fallback. |
| `PyYAML` | `6.0.5` (installed) | Installed for robust `SKILL.md` YAML frontmatter validation. |
| `ffmpeg` / `ffprobe` | `6.1.1-3ubuntu5` (installed) | Video/audio assembly, mixing, ducking, and MP4 verification. |
| `espeak-ng` | `1.51` (installed) | Offline FOSS Hindi TTS (`-v hi` / `inc/hi`). Robotic, ideal for deterministic testing/timing. |
| Devanagari fonts | `FreeSans`, `FreeSerif`, `FreeMono`, `Unifont` | Installed for Hindi text rendering; optional `fonts-noto-core` improves glyph shaping. |
| `blender` | Not installed (apt candidate `4.0.2+dfsg-1ubuntu8`) | Evaluated below; install only when offline hero shots require Cycles/armature physics. |

## Verified Headless Chrome WebGL 2.0 Flags (CPU-Only)

Tested with Playwright launching `/usr/bin/google-chrome`:

```python
args = [
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--use-gl=angle",
    "--use-angle=swiftshader",
    "--enable-webgl",
    "--enable-unsafe-swiftshader",
    "--ignore-gpu-blocklist",
]
```

Verified result: `WebGL 2.0 (OpenGL ES 3.0 Chromium)` on `ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device (Subzero) (0x0000C0DE)), SwiftShader driver)`.

## Three.js vs. Blender 4.x Evaluation (CPU-Only)

| Criterion | Three.js (MIT) + Headless Chrome | Blender 4.x (GPL) via `blender --background` |
| :--- | :--- | :--- |
| **Primary strength** | Fast iteration, browser previewable, clean JS/JSON scene templates, deterministic `setTime(t)` capture. | Film-grade lighting (Cycles), complex FK/IK rigging, shape keys, cloth/fluid sims, Grease Pencil. |
| **CPU-only speed** | **Good** for stylized low-poly cartoon scenes (e.g., 640x360 to 1280x720, `24fps` or `12fps` stepped animation). | **Slow** in Cycles CPU; EEVEE requires OpenGL/EGL headless setup (`xvfb` or EGL) which is fragile without GPU. |
| **Disk / install footprint** | Tiny (~1.5 MB for `three`, Chrome + Playwright already installed). | Large (~500 MB–1.2 GB installed with libs). |
| **Automation friendliness** | High — HTML template + JSON manifest + Playwright screenshot loop. | High — Python (`bpy`) API is powerful, but API changes between major versions (3.x vs 4.x). |
| **When to choose** | **Default for CURIOX** (daily episodes, previews, village/forest cartoons, rapid scene edits). | **Optional escalation** for hero intros, thumbnails, complex character rigs, or when running on a local GPU workstation. |

## Recommended FOSS Stack (Zero Paid APIs)

1. **Primary 3D Engine**: Three.js (MIT) — either local `three` bundle via npm or pinned ESM import map when online.
2. **Optional Advanced 3D Engine**: Blender 4.0+ (GPL) — see [blender_eval_scene.py](../templates/blender_eval_scene.py).
3. **Frame Capture**: Python + Playwright + installed Google Chrome (SwiftShader WebGL 2.0).
4. **Offline Hindi TTS**: `espeak-ng` (`-v hi`, GPL) — guaranteed offline, deterministic timing. For higher-naturalness FOSS voices on machines with extra disk/bandwidth, consider **Piper TTS** (MIT, open Hindi ONNX voices) or **MMS-TTS Hindi** (`facebook/mms-tts-hin`, CC-BY-NC — verify license for commercial use). Note: `edge-tts` (free online Microsoft Edge voices like `hi-IN-MadhurNeural` / `hi-IN-SwaraNeural`) is available on PyPI but requires internet and is an unofficial online endpoint, not an offline open-source synthesizer.
5. **BGM & SFX**: Pure-Python procedural synthesis ([synth_sfx_bgm.py](../scripts/synth_sfx_bgm.py)) or CC0 audio files from OpenGameArt/Freesound.
6. **Assembly & Verification**: FFmpeg 6.x + FFprobe (LGPL/GPL).
7. **Devanagari Subtitles**: `FreeSans` / `Noto Sans Devanagari` via `drawtext` or SRT/ASS burn-in (verify complex conjunct shaping with `libharfbuzz`/`libass` before relying on burned-in Hindi captions).
