# CURIOX 3D Animation Studio — Local CPU-Default Workflow

CURIOX runs fully locally with **zero Google Colab dependency**. All active pipelines default to **CPU rendering**, with optional GPU detection reserved for future compatible environments.

## Active Rendering Backends

1. **Three.js + Headless Chrome SwiftShader (Primary, CPU-safe)**
   - Script: `.agents/skills/curiox-3d-animation/scripts/render_threejs_frames.py` (or `scenes/render_prod_30s_parallel.py`)
   - Production scenes: `scenes/prod_30s_raju_tota.html` (V1.0), `scenes/prod_30s_v1_1.html` (V1.1)
   - Tip: On 4-vCPU machines, use `--workers 1 --step 2` (animated on twos → 24 fps) to avoid SwiftShader CPU thrashing.

2. **Blender 4.0.2 Headless Cycles (Local CPU Default)**
   - Default CPU render command:
     ```bash
     blender -b scenes_blend/test_scene.blend -o build/blender_local/frame_#### -F PNG -f 12 -- --cycles-device CPU
     ```
   - Optional future GPU check: inspect hardware with `python3 .agents/skills/curiox-3d-animation/scripts/check_environment.py` (or `nvidia-smi`). When an NVIDIA GPU is present in a future environment, replace `CPU` with `CUDA` or `OPTIX` after `-- --cycles-device`.

3. **Audio, Subtitles & FFmpeg Assembly**
   - TTS: `espeak-ng` via `.agents/skills/curiox-3d-animation/scripts/generate_hindi_tts.py` (local offline; `piper-tts` evaluated separately)
   - SFX/BGM: `.agents/skills/curiox-3d-animation/scripts/synth_sfx_bgm.py`
   - Final assembly & verification: `scenes/assemble_prod_30s_v1_1.py` (or `assemble_mp4.py`) and `verify_mp4.py`

## Quick Verification Commands

```bash
python3 .agents/skills/curiox-3d-animation/scripts/check_skill.py
python3 .agents/skills/curiox-3d-animation/scripts/check_environment.py
python3 -m curiox.cli check-pipeline
```

## Archived Integrations

Google Colab scripts and docs are preserved under [`archive/colab/`](../archive/colab/) and are no longer required or referenced by active production scripts.
