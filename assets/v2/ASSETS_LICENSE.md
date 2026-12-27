# CURIOX V2 — Asset License & Source Registry

> [!IMPORTANT]
> Only legally usable free/open-source assets are listed below. **Paid assets and login-gated raw dumps are excluded.**
> Binary files under `assets/v2/{models,textures,props}/` are kept locally (gitignored) so the repository stays lightweight.

## 1. Local Verified Assets (Downloaded for Technical Proof — ~32 MB total)

| Asset | File | Source URL | Author | License | Commercial Use | Format / Size | Rig / Animations |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Stylized Child (`raju_child_rigged.glb`)** | `assets/v2/models/raju_child_rigged.glb` | https://grab3d.com/models/characters/child/ | Grab3D | CC0 1.0 (Public Domain) | Yes (no attribution required) | GLB (Draco), `3.2 MB`, `246,162` tris | 24-bone rig; `walk`, `run` |
| **Animated Parrot (`parrot_animated.glb`)** | `assets/v2/models/parrot_animated.glb` | https://github.com/mrdoob/three.js/blob/dev/examples/models/gltf/Parrot.glb | Mirada / Google Creative Lab (`ro.me`) via Three.js examples | Verify upstream `ro.me` / Three.js MIT example terms before commercial release | Check upstream attribution | GLB, `95 KB`, `626` tris | 12 morph targets; `parrot_A_` (wing flap) |
| **Cute Parrot Static (`cute_parrot_static.glb`)** | `assets/v2/models/cute_parrot_static.glb` | https://grab3d.com/free-3d-models/bird/ | Grab3D | CC0 1.0 (Public Domain) | Yes | GLB, `922 KB`, `10,388` tris | Static (no rig/anim) |
| **Clay Roof Tiles 02** | `assets/v2/textures/clay_roof_tiles_02_*_1k.jpg` | https://polyhaven.com/a/clay_roof_tiles_02 | Amal Kumar | CC0 1.0 | Yes | 1K JPG (Diff/Nor/Rough), `~2.1 MB` | PBR Texture Set |
| **Clay Plaster** | `assets/v2/textures/clay_plaster_*_1k.jpg` | https://polyhaven.com/a/clay_plaster | Amal Kumar | CC0 1.0 | Yes | 1K JPG (Diff/Nor/Rough), `~1.4 MB` | PBR Texture Set |
| **Brown Mud 02** | `assets/v2/textures/brown_mud_02_*_1k.jpg` | https://polyhaven.com/a/brown_mud_02 | Rob Tuytel | CC0 1.0 | Yes | 1K JPG (Diff/Nor/Rough), `~2.2 MB` | PBR Texture Set |
| **Grass Ground** | `assets/v2/textures/grass_ground_*_1k.jpg` | https://polyhaven.com/a/grass_ground | Charlotte Baglioni | CC0 1.0 | Yes | 1K JPG (Diff/Nor/Rough), `~2.4 MB` | PBR Texture Set |
| **Dark Wooden Planks** | `assets/v2/textures/dark_wooden_planks_*_1k.jpg` | https://polyhaven.com/a/dark_wooden_planks | Amal Kumar | CC0 1.0 | Yes | 1K JPG (Diff/Nor/Rough), `~1.9 MB` | PBR Texture Set |
| **Bark Brown 01** | `assets/v2/textures/bark_brown_01_*_1k.jpg` | https://polyhaven.com/a/bark_brown_01 | Rob Tuytel | CC0 1.0 | Yes | 1K JPG (Diff/Nor/Rough), `~2.1 MB` | PBR Texture Set |
| **Planter Pot Clay** | `assets/v2/props/planter_pot_clay/` | https://polyhaven.com/a/planter_pot_clay | Amal Kumar | CC0 1.0 | Yes | 1K glTF, `1.7 MB` | Static prop |
| **Brass Diya Lantern** | `assets/v2/props/brass_diya_lantern/` | https://polyhaven.com/a/brass_diya_lantern | Bhargav Kubal | CC0 1.0 | Yes | 1K glTF, `1.9 MB` | Static prop |
| **Shrub 01** | `assets/v2/props/shrub_01/` | https://polyhaven.com/a/shrub_01 | Rico Cilliers | CC0 1.0 | Yes | 1K glTF, `6.6 MB` | Static prop |
| **Grass Medium 01** | `assets/v2/props/grass_medium_01/` | https://polyhaven.com/a/grass_medium_01 | Rob Tuytel, Rico Cilliers | CC0 1.0 | Yes | 1K glTF, `2.9 MB` | Static prop |
| **Painted Wooden Bench** | `assets/v2/props/painted_wooden_bench/` | https://polyhaven.com/a/painted_wooden_bench | Kirill Sannikov | CC0 1.0 | Yes | 1K glTF, `1.9 MB` | Static prop |

## 2. Official Sources Evaluated (Not Downloaded — Approval / Account Required)

- **Mixamo** (`https://www.mixamo.com/`): Requires Adobe ID login (no bypass). Commercial use in rendered YouTube videos permitted under Adobe terms; raw asset redistribution prohibited; exports FBX only (needs conversion to GLB or Blender import). Note: No true child-specific character library; mostly stylized/realistic adults.
- **Vinish.Dev Base Bodies** (`https://vinish.dev/free-3d-models/base-bodies`): **CC BY 4.0** (attribution required: `"Base Bodies" by vinish.dev (https://vinish.dev/free-3d-models/), CC BY 4.0`), no login, 12 adult base bodies (6 men, 6 women, `1.54–1.93 m`), 65-bone skeleton with fingers, 143 animations (`Idle`, `Walk`, `Run`, `Wave`, `Talking 1/2/3`, `Angry/Sad/Scared/Laugh`), `3.0–3.4 MB` GLB each. **Limitation**: adult bodies only (no child base body).
- **Blender Studio Characters** (`https://studio.blender.org/characters/`): Public page returned empty response (`HTTP bytes: 0`) to automated `curl` and was blocked to the browser tool — requires manual browser check. Historically published under CC BY licenses with high-end film rigs (heavy for CPU-only rendering).
- **Sketchfab Free 3D Models** (`https://sketchfab.com/features/free-3d-models`): Requires free account login for downloads and license varies per upload (CC0, CC BY, CC BY-NC, Standard — must verify each model individually before commercial YouTube use).
