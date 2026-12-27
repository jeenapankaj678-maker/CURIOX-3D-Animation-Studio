# CURIOX 3D Animation Studio

Custom Antigravity Agent Skill repository for producing Hindi 3D cartoon animated videos using free, open-source, CPU-safe tools (Three.js, headless Chrome SwiftShader WebGL, Python automation, `espeak-ng`, procedural audio synthesis, and FFmpeg).

## Custom Skill

- **Skill name**: `curiox-3d-animation`
- **Location**: [`.agents/skills/curiox-3d-animation/SKILL.md`](./.agents/skills/curiox-3d-animation/SKILL.md)

## Quick Checks

```bash
# Validate skill structure, YAML frontmatter, links, Python syntax, and JSON files
python3 .agents/skills/curiox-3d-animation/scripts/check_skill.py

# Check local/cloud environment readiness (CPU/GPU, FFmpeg, Chrome, Playwright, espeak-ng, Blender)
python3 .agents/skills/curiox-3d-animation/scripts/check_environment.py
```

## Skill Contents

- `references/` — Environment & Blender vs. Three.js evaluation, Hindi storyboarding, characters & expressions, Indian environments, cinematography, and audio/FFmpeg pipeline guides.
- `scripts/` — Reusable Python automation CLIs (`check_environment.py`, `validate_manifest.py`, `story_to_storyboard.py`, `generate_hindi_tts.py`, `synth_sfx_bgm.py`, `render_threejs_frames.py`, `assemble_mp4.py`, `verify_mp4.py`, `check_skill.py`).
- `templates/` — Manifest schema, character bible schema, modular Three.js scene template, and Blender 4.x CPU evaluation template.
- `examples/` — Sample Hindi story, character bible, curated storyboard JSON, and Three.js Indian village demo scene.