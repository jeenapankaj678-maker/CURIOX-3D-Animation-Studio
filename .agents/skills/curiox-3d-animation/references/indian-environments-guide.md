# Indian Environments & Lighting Guide (CPU-Friendly Three.js)

Design recognizable, warm, culturally grounded Indian settings using clean stylized low-poly geometry so scenes render reliably on CPU SwiftShader WebGL.

## Environment Presets

### 1. Indian Village (`village` / गाँव)
- **Ground**: Packed dusty earth path (`#c99c6d`) winding between lush green verges (`#6b9e4b`).
- **Architecture**: Terracotta/mud cottages (`#d9a574`, `#e6c79c`) with sloping tiled (`khaprail`, `#a84a2a`) or thatched (`#c8a951`) roofs, small blue/green painted wooden doors (`#2d6d8c`), and front verandas (`chabutra` / `otla`).
- **Signature Props**: Central stone well (`kuan`) with rope pulley, neem/banyan tree (`peepal`/`neem`) with layered canopy spheres & hanging prop roots, clay water pots (`matka`), wooden charpai (cot), handpump, earthen lamps (`diya`) for dusk/night.
- **Background**: Layered rolling green hills and distant silhouettes for depth fog (`THREE.FogExp2`).

### 2. Indian House & Courtyard (`house_interior` / `courtyard` / घर और आँगन)
- **Courtyard (`aangan`)**: Brick-paved or swept mud floor (`#b9805a`), low parapet wall, tulsi plant pedestal (`tulsi chaura`) in the center, brass bell/lantern, clothesline or colorful fabric drape (`dupatta`).
- **Interior (`ghar`)**: Warm lime-washed walls (`#f2e5cc`) with earthy border band (`#a44b2c`), wooden ceiling beams, window shutter letting in a warm directional sunbeam, woven floor mat (`chatai`), steel/clay utensils on a shelf, brass diya or hanging bulb.
- **Lighting tip**: Use a soft `HemisphereLight` plus one warm `DirectionalLight` through the open side/window to avoid heavy dark CPU ambient occlusion.

### 3. Indian Forest (`forest` / जंगल)
- **Ground**: Deep mossy soil (`#4e6d36`) with dirt footpath, scattered smooth stones, fallen leaves, and small wildflower dots.
- **Flora**: Multi-trunk banyan/sal/mango trees (varied heights, slight random tilt, layered icosahedron/dodecahedron foliage clusters in 3–4 greens: `#2e6e31`, `#3e853c`, `#5ca342`), bamboo clusters, low shrubs, flowering marigold/hibiscus bushes.
- **Atmosphere**: Morning mist via light teal/gold exponential fog, subtle floating dust motes / fireflies (low count: 40–80 points for CPU speed).
- **Optional Water**: Simple flat stylized pond or stream plane with gentle UV/color shimmer (`#3b8ea5`).

### 4. Outdoor Farmland / Riverbank (`farm_field` / `riverbank`)
- **Fields**: Striped green/golden crop rows (`#78a832`, `#d4b644`), low mud bunds (`medh`), wooden fence posts, distant mango grove, haystack (`puaal`).
- **Riverbank**: Curved sand/mud bank, flat river strip, stepping stones, moored wooden boat (`naav`), reeds.

## Time-of-Day Lighting Palettes

| `time_of_day` | Sky Background | Fog Color & Density | Hemisphere (Sky / Ground) | Key Sun/Moon Color & Intensity |
| :--- | :--- | :--- | :--- | :--- |
| `dawn` | `#f6b78d` | `#f2c4a2`, `0.018` | `#ffd6b8 / #6b5b4e` (0.8) | `#ffae66`, `1.2` (low angle) |
| `morning` | `#87c7f0` | `#cde8f7`, `0.012` | `#b8e3ff / #7f6b4e` (0.9) | `#fff3d1`, `1.6` |
| `afternoon` | `#6db8f2` | `#cfe7fb`, `0.010` | `#d8efff / #8f7b58` (1.0) | `#ffffff`, `1.75` (high angle) |
| `sunset` | `#ee7f57` | `#e08d6c`, `0.018` | `#ffb38a / #5a423a` (0.75) | `#ff8e42`, `1.35` (low warm) |
| `night` | `#162238` | `#1c2b45`, `0.024` | `#3d5a8c / #20232b` (0.55) | `#b8ccff`, `0.6` + warm `#ffaa44` point lights near diyas/windows |

## CPU Performance Budget (SwiftShader Safe)

- Keep total triangle count under **~40,000 tris per scene** (stylized cartoon primitives look charming and render fast).
- Prefer `THREE.MeshLambertMaterial` or low-cost `THREE.MeshStandardMaterial` (avoid physical transmission, screen-space reflections, or heavy post-processing passes).
- Shadow map: either disable on low-spec draft previews or use `PCFShadowMap` at `512x512` / `1024x1024` max.
- Resolution guidance on 4-core CPU:
  - Draft verification: `640x360` at `12 fps`
  - Standard final: `960x540` or `1280x720` at `24 fps`
