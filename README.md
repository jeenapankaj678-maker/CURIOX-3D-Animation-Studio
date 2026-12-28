# CURIOX 3D Animation Studio

Custom Antigravity Agent Skill and production studio repository for producing Hindi 3D cartoon animated videos using free, open-source, **local CPU-default** tools (Three.js, headless Chrome SwiftShader WebGL, Blender 4.0.2, Python automation, `espeak-ng`, procedural audio synthesis, and FFmpeg).

Google Colab is **not** required or part of the active workflow (legacy Colab files are archived in [`archive/colab/`](./archive/colab/)). GPU acceleration is optional and auto-detected only when compatible hardware is available in a future environment.

## Custom Skill & Architecture

- **Skill name**: `curiox-3d-animation` ([`.agents/skills/curiox-3d-animation/SKILL.md`](./.agents/skills/curiox-3d-animation/SKILL.md))
- **All-in-One modes**: [`curiox/README.md`](./curiox/README.md) (`anime`, `documentary`, `cinematic`, `explainer`, `news`, `reels`)
- **Active local workflow**: [`docs/LOCAL_WORKFLOW.md`](./docs/LOCAL_WORKFLOW.md)

## Quick Checks

```bash
# Validate skill structure, YAML frontmatter, links, Python syntax, and JSON files
python3 .agents/skills/curiox-3d-animation/scripts/check_skill.py

# Check local environment readiness (CPU, optional GPU detection, FFmpeg, Chrome, Playwright, espeak-ng, Blender)
python3 .agents/skills/curiox-3d-animation/scripts/check_environment.py

# Verify All-in-One modular pipeline
python3 -m curiox.cli check-pipeline
```

## Repository Highlights

- `scenes/` — Production Three.js scenes, Blender asset builders, frame renderers, and FFmpeg assemblers (V1.0 & V1.1).
- `curiox/` — Modular All-in-One core adapters and production-mode presets.
- `docs/LOCAL_WORKFLOW.md` — Active CPU-default Three.js, Blender Cycles (`--cycles-device CPU`), and FFmpeg workflow.
- `archive/colab/` — Archived Google Colab GPU integration files (preserved, inactive).
- `.agents/skills/curiox-3d-animation/` — `references/`, `scripts/`, `templates/`, and `examples/`.