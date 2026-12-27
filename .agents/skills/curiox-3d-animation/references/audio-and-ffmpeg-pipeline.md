# Audio Pipeline (Hindi TTS, BGM, SFX), FFmpeg Assembly & Verification

## 1. Hindi Narration & Character Dialogues

### Default (100% Offline, Free & Open-Source): `espeak-ng`
Verified installed (`espeak-ng 1.51`, voice `hi` -> `inc/hi`).

```bash
python3 .agents/skills/curiox-3d-animation/scripts/generate_hindi_tts.py \
  --text "एक समय की बात है, एक छोटे से गाँव में राजू रहता था।" \
  --voice hi --speed 145 --pitch 50 \
  --output build/audio/scene_01_line_01.wav
```

Differentiate characters consistently via pitch & rate:
- **Narrator**: `--voice hi --speed 140 --pitch 45`
- **Child / Boy (Raju)**: `--voice hi --speed 155 --pitch 68`
- **Bird / Parrot (Tota)**: `--voice hi --speed 168 --pitch 86`
- **Elder / Grandmother**: `--voice hi --speed 132 --pitch 60`

### Optional Higher-Naturalness FOSS Alternatives (Not Preinstalled)
- **Piper TTS** (MIT license): Fast CPU-only neural ONNX TTS if Hindi model files are downloaded locally.
- **Indic Parler-TTS / MMS-TTS** (PyTorch CPU): Much heavier RAM/CPU time; only consider for offline batch renders on stronger machines (verify model license before commercial use).
- **`edge-tts`** (PyPI, unofficial online endpoint using `hi-IN-MadhurNeural` / `hi-IN-SwaraNeural`): Natural Hindi voices without an API key, but requires internet and is **not** an offline FOSS engine — disclose this clearly if a user asks for it.

## 2. Background Music (BGM) & Sound Effects (SFX)

Synthesize clean, royalty-free procedural WAV files with zero external downloads via [synth_sfx_bgm.py](../scripts/synth_sfx_bgm.py):

- **BGM presets**:
  - `village_morning`: warm pentatonic tanpura/flute-like drone in C major (`Sa-Pa-Ga`).
  - `forest_mystery`: airy low pad + gentle harmonic shimmer.
  - `happy_ending`: brighter ascending major chord bed.
  - `calm_night`: soft nocturnal drone.
- **SFX presets**:
  - `birds_chirp`: cheerful stylized morning bird chirps.
  - `footsteps_soft`: rhythmic dirt-path footsteps.
  - `wind_gentle`: soft filtered breeze noise.
  - `chime_magic`: sparkling story-beat bell chime.

## 3. Mixing & FFmpeg Assembly

Use [assemble_mp4.py](../scripts/assemble_mp4.py) to stitch frame sequences or video clips with audio:

- Normalizes sample rate to `48000 Hz`, stereo AAC (`128k`–`192k`).
- Places speech tracks at exact timeline offsets (`adelay`).
- Applies gentle background music volume reduction / ducking (`sidechaincompress` or volume gain `0.18`–`0.28`) so Hindi speech stays crisp and intelligible.
- Encodes video with maximum player compatibility:
  - Codec: `libx264`
  - Preset: `medium` (or `veryfast` for CPU drafts)
  - CRF: `23` (good quality/size balance)
  - Pixel format: `yuv420p` (required for QuickTime, mobile, browsers, WhatsApp)
  - Flags: `-movflags +faststart` (progressive playback)

Example command:

```bash
python3 .agents/skills/curiox-3d-animation/scripts/assemble_mp4.py \
  --frames-dir build/frames/scene_01 \
  --fps 24 \
  --dialogue build/audio/scene_01_line_01.wav \
  --bgm build/audio/village_morning.wav \
  --sfx build/audio/birds_chirp.wav \
  --output build/out/scene_01.mp4
```

To concatenate multiple verified scene MP4s into a final movie:

```bash
python3 .agents/skills/curiox-3d-animation/scripts/assemble_mp4.py \
  --concat build/out/scene_01.mp4 build/out/scene_02.mp4 build/out/scene_03.mp4 \
  --output build/out/final_story.mp4
```

## 4. Mandatory MP4 Verification

**Never report a video complete without running [verify_mp4.py](../scripts/verify_mp4.py):**

```bash
python3 .agents/skills/curiox-3d-animation/scripts/verify_mp4.py build/out/final_story.mp4 --require-audio
```

What `verify_mp4.py` checks:
1. File exists and size > `1024` bytes.
2. `ffprobe` parses container format and reports duration > `0.1 s`.
3. Video stream present with valid codec (warns if not `h264`), valid width/height, FPS, and `yuv420p` pixel format.
4. Audio stream present when `--require-audio` is set (valid codec, sample rate, non-zero channels).
5. Full `ffmpeg -v error -i <file> -f null -` decode completes with exit code `0` and zero decode errors.
6. Optionally prints exact JSON metadata report (`--json`) for automated QA logs.
