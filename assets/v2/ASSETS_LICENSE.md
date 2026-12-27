# CURIOX V2 — Asset License & Source Registry (Verified)

> [!CAUTION]
> **`parrot_animated.glb` (`ro.me`) is licensed under CC BY-NC-SA 3.0 (NON-COMMERCIAL + SHARE-ALIKE).**
> It is preserved on disk only for reference and **must NOT be used for monetized/commercial YouTube videos.**
> Use **`cute_parrot_static.glb` / `cute_parrot_static_1ktex.glb` (CC0 1.0)** instead until a CC0 animated/rigged parrot is prepared.

## 1. Local Original Assets (Preserved Untouched — Gitignored)

| Asset | File | Source URL | Author | Verified License | Commercial YouTube? | Specs |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Stylized Child (`raju_child_rigged.glb`)** | `assets/v2/models/raju_child_rigged.glb` | https://grab3d.com/models/characters/child/ | Grab3D | **CC0 1.0 (Public Domain)** | **YES** (no attribution) | `3.27 MB`, Draco, `246,162` tris, `3× 2048px` JPG, 24 bones, `walk` (`1.0s`), `run` (`0.625s`), `0` morphs |
| **Cute Parrot (`cute_parrot_static.glb`)** | `assets/v2/models/cute_parrot_static.glb` | https://grab3d.com/models/animals/cute-parrot/ | Grab3D | **CC0 1.0 (Public Domain)** | **YES** (no attribution) | `921 KB`, `10,388` tris (incl. eyes + glints), `3× 2048px` JPG, static (no rig) |
| **Animated Parrot (`parrot_animated.glb`)** | `assets/v2/models/parrot_animated.glb` | https://github.com/dataarts/3-dreams-of-black/blob/master/deploy/files/models/LICENSE.txt (via Three.js `Parrot.glb`) | Google Creative Lab / Mirada (`ro.me`) | **CC BY-NC-SA 3.0** | **NO — Non-Commercial only** | `95 KB`, `626` tris, 12 morphs, `parrot_A_` (`1.2s`) |
| **Poly Haven Textures (8× 1K sets)** | `assets/v2/textures/*_1k.jpg` | https://polyhaven.com/textures | Amal Kumar, Rob Tuytel, Charlotte Baglioni | **CC0 1.0** | **YES** | `clay_roof_tiles_02`, `clay_plaster`, `brown_mud_02`, `red_dirt_mud_01`, `old_stone_wall_02`, `grass_ground`, `dark_wooden_planks`, `bark_brown_01` |
| **Poly Haven Props (5× 1K glTF)** | `assets/v2/props/*/` | https://polyhaven.com/models | Amal Kumar, Bhargav Kubal, Rico Cilliers, Rob Tuytel, Kirill Sannikov | **CC0 1.0** | **YES** | `planter_pot_clay`, `brass_diya_lantern`, `shrub_01`, `grass_medium_01`, `painted_wooden_bench` |

## 2. Safe Optimized Copies (Originals Preserved Untouched)

Created by downscaling embedded JPEG textures `2048×2048 → 1024×1024` (**zero decimation**, **100% original vertex/normal/UV/bone/animation data intact**, **75% less decoded RGBA texture memory**):

| Optimized File | Source | Size Change | Notes |
| :--- | :--- | :--- | :--- |
| `assets/v2/optimized/raju_child_rigged_1ktex.glb` | `raju_child_rigged.glb` | `3266 KB → 2464 KB` | Identical 246,162 tris, face, 24 bones, `walk`/`run` clips |
| `assets/v2/optimized/cute_parrot_static_1ktex.glb` | `cute_parrot_static.glb` | `921 KB → 689 KB` | Identical 10,388 tris, body + eyes + glints (CC0 1.0) |

## 3. External Animation Library Audited (Not Downloaded Yet)

- **Vinish.Dev Animation Library** (`https://vinish.dev/free-3d-models/animation-library`): **CC BY 4.0** (attribution required: `"Animation Library" by vinish.dev (https://vinish.dev/free-3d-models/), CC BY 4.0`), 143 clips on a **65-bone T-pose skeleton**:
  - `A1 Locomotion` (`2.2 MB`): `Walk` (1.1s), `Run` (0.7s), `Slow Walk` (1.4s), `Walk Start`/`Stop` (2.1s)
  - `A2 Idles` (`2.2 MB`): `Idle` (3.2s), `Breathing Idle` (4.4s), `Look Around` (6.0s)
  - `A3 Gestures` (`2.4 MB`): `Wave` (2.6s), `Point` (2.6s), `Nod` (2.2s), `Talking 1/2/3`
  - **Compatibility with `raju_child_rigged.glb`**: **NOT drop-in compatible** — spine numbering is reversed (`Spine→Spine1→Spine2` vs `Spine02→Spine01→Spine`), `Neck` vs `neck` case mismatch, 20 finger bones per hand absent on Raju, and T-pose vs A-pose rest rotation mismatch. Requires explicit bone remapping + rest-pose retargeting.
