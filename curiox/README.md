# CURIOX All-in-One Modular Architecture (Phase 1)

Extends **CURIOX 3D Animation Studio** inside this same repository without replacing or deleting `.agents/skills/curiox-3d-animation/` or existing `scenes/`.

## Shared Core Modules (`curiox/core/`)

| Module | Responsibility | Existing Script Reused |
| :--- | :--- | :--- |
| `models.py` | Shared dataclasses (`ModeSpec`, `ResearchBrief`, `AssetCheckResult`) | — |
| `registry.py` | Loads & validates mode presets from `curiox/modes/*.json` | — |
| `research.py` | Topic brief scaffold (facts, sources, language) | — |
| `script.py` | Story/script → scene beats JSON | `story_to_storyboard.py` |
| `storyboard.py` | Schema & timing validation | `validate_manifest.py` |
| `visual.py` | Registered GLB checks + deterministic Three.js frame capture | `render_threejs_frames.py` |
| `voice.py` | Offline Hindi TTS + lip-sync envelope extraction | `generate_hindi_tts.py` |
| `editing.py` | Procedural BGM/SFX + FFmpeg MP4 assembly | `synth_sfx_bgm.py`, `assemble_mp4.py` |
| `qc.py` | Mandatory MP4 decode verification, env check, skill check | `verify_mp4.py`, `check_environment.py`, `check_skill.py` |

## Production Modes (`curiox/modes/`)

`anime`, `documentary`, `cinematic`, `explainer`, `news`, `reels`

## Safe Phase 1 CLI Checks

```bash
python -m curiox.cli list-modes
python -m curiox.cli inspect-assets
python -m curiox.cli check-pipeline
python -m curiox.cli validate-mode cinematic
```
