# Consistent 3D Cartoon Characters & Procedural Animation

## Consistency Rules (Character Bible First)

Never hard-code random colors or sizes per scene. Define every character once in a **character bible JSON** (see [character_bible.template.json](../templates/character_bible.template.json)):

- **Proportions** (`head_scale`, `body_height`, `limb_length`): Cartoon appeal typically uses a **2.8 to 3.5 head-to-body ratio** (larger head for readable facial expressions even in wide shots).
- **Fixed palette (hex)**: Skin tone, kurta/shirt, dhoti/shorts/saree, hair, shoes, accent accessories (e.g., gamcha, bindi, cap, spectacles, feathers).
- **Silhouette markers**: Make characters recognizable as solid dark silhouettes (e.g., Raju's red cap & kurta, Dadi's bun & spectacles, Tota's bright green body, red beak, long tail).
- **Voice assignment**: Fixed `tts_voice`, `pitch`, and `speed` per character so voices stay consistent across scenes and episodes.

## Recommended Procedural Rig Hierarchy (Three.js)

```text
root (Group)                 # world position & Y rotation (heading)
├── hip (Group)              # vertical bob during walk/run/hop
│   ├── torso (Mesh/Group)   # breathing scale/tilt, lean forward when running
│   │   ├── neck -> head (Group)
│   │   │   ├── hair / cap / beak
│   │   │   ├── eyeL, eyeR (Group with sclera, pupil, eyelid)
│   │   │   ├── browL, browR (tilted/raised for emotion)
│   │   │   └── mouth (scaled/swapped shape for talk & emotion)
│   │   ├── shoulderL -> armL -> forearmL -> handL
│   │   └── shoulderR -> armR -> forearmR -> handR
│   ├── hipL -> legL -> shinL -> footL
│   └── hipR -> legR -> shinR -> footR
```

## Procedural Motion Recipes (Deterministic Function of `t`)

Always drive motion from **absolute scene time `t` in seconds**, never frame-delta accumulation (`dt`), so headless rendering can jump to any frame deterministically.

| Action | Frequency / Speed | Key Joint Formulas (`omega = 2*pi*freq`) |
| :--- | :--- | :--- |
| `idle` | `0.35 Hz` | Subtle torso Y breathe (`+0.015 * sin`), slight arm sway (`0.04 rad`), periodic blink every `3.2–4.5 s` (`0.14 s` duration). |
| `walk` | `1.8 Hz` | Leg swing `±0.52 rad`, opposite arm swing `∓0.45 rad`, knee bend `max(0, -sin(phase)) * 0.45`, hip bob `abs(sin(phase)) * 0.06`, slight torso twist `±0.08 rad`. |
| `run` | `3.1 Hz` | Leg swing `±0.95 rad`, arm swing `∓0.85 rad`, torso forward lean `0.22 rad`, hip bob `abs(sin(phase)) * 0.14`, faster knee flexion `0.95 rad`. |
| `wave` | `2.4 Hz` | Right shoulder raised (`-2.5 rad`), forearm waves `±0.35 rad`, slight head tilt `0.1 rad`, happy expression. |
| `talk` | Audio-driven | Subtle hand gesture pulse (`0.22 rad`), slight head nod (`0.07 rad`), mouth `scale.y` driven by speech envelope (`0.2` closed to `1.45` open). |
| `sit` | Static + idle | Hip lowered by `0.35 * body_height`, legs forward `-1.5 rad`, knees `+1.5 rad`. |
| `fly` (bird) | `4.5 Hz` | Wing rotation `±0.75 rad`, gentle vertical hover `0.15 * sin(t * 2.5)`. |

## Facial Expression Matrix

| Expression | Eyebrow Angle (L / R) | Eyebrow Y Offset | Eye Scale Y | Mouth Shape (`scaleX`, `scaleY`, `rotZ` / arc) |
| :--- | :--- | :--- | :--- | :--- |
| `neutral` | `0.0 / 0.0` | `0.0` | `1.0` | `1.0, 0.25` flat pill |
| `happy` | `-0.12 / +0.12` | `+0.03` | `0.9` (smile squint) | `1.25, 0.7` upward curve / wide smile |
| `sad` | `+0.28 / -0.28` | `-0.02` | `0.78` | `0.85, 0.35` downward droop |
| `surprised` | `-0.22 / +0.22` | `+0.07` | `1.25` | `0.65, 1.15` round O-shape |
| `angry` | `-0.35 / +0.35` | `-0.03` | `0.72` | `0.95, 0.38` tight frown |
| `speaking` | follow base mood | `+0.02 * env` | `1.0` (with blinks) | `0.85 + 0.25*env, 0.2 + 1.15*env` |

## Audio-Driven Lip-Sync on CPU

Instead of heavy ML lip-sync models:
1. Read the dialogue WAV PCM samples in Python (`wave` + `struct`/`array`, stdlib only).
2. Compute short-window RMS amplitude at the target frame rate (`24` or `12 fps`).
3. Normalize to `[0.0, 1.0]` and pass the envelope array (or simple start/end speaking windows + sinusoidal syllable cadence `~6.5 Hz`) to `window.__CURIOX__.setTime(t)`.
4. Clamp mouth closure during pauses (`rms < 0.08`) so characters stop flapping mouths during silence.
