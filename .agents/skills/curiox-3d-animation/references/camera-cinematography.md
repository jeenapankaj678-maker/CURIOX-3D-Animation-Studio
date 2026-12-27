# Cinematic Camera Movements & Shot Design

Good camera direction turns simple low-poly cartoon scenes into engaging animated stories.

## Shot Presets

| Preset | Purpose | Typical Distance & Height | FOV |
| :--- | :--- | :--- | :--- |
| `establishing_wide` | Introduce village, house, or forest geography | `10–14 m`, height `4.0–5.5 m`, angled slightly downward | `45°` |
| `medium_full` | Show full body walking/running across set | `5.0–7.0 m`, height `1.6–2.2 m` | `42°` |
| `medium_two_shot` | Frame two characters conversing (e.g., Raju & Tota) | `3.5–4.5 m`, height `1.4–1.7 m` | `40°` |
| `over_the_shoulder` | Dialogue immersion; foreground shoulder blurred/edge-framed | `2.2–2.8 m` behind speaker A, looking at speaker B | `38°` |
| `close_up` | Facial expressions, emotion beat, key dialogue punchline | `1.5–2.2 m`, eye-level with speaker | `34°` |
| `low_angle_hero` | Brave moment, tall tree reveal, dramatic entrance | `3.5–5.0 m`, height `0.6–0.9 m`, looking up | `46°` |

## Movement Types (Deterministic Over Normalized Progress `u` in `[0, 1]`)

Always apply smooth easing (`easeInOutCubic` for cinematic moves, `linear` only for constant-speed side-tracking walks):

```js
function easeInOutCubic(u) {
  return u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2;
}
```

- **`static_subtle`**: Almost locked with tiny breathing drift (`±0.05 m` X/Y) so cartoon dialogue feels alive without nausea.
- **`dolly_in`**: Moves straight closer to target (`startDist` -> `endDist`) to build curiosity or emotional warmth.
- **`dolly_out`**: Pulls back from character to reveal surroundings (great scene endings).
- **`pan_lr` / `pan_rl`**: Rotates look-at target horizontally to reveal another character or landmark.
- **`orbit_gentle`**: Sweeps `18°–35°` arc around the subject at constant radius — never spin a full 360° quickly.
- **`crane_down` / `crane_up`**: Drops from treetops/rooftops to eye level on opening shots (or lifts off for endings).
- **`tracking_side`**: Follows a walking/running character smoothly along the X/Z path with a slight lead offset so the character has "look room" in the direction of travel.

## Framing & Continuity Checklist

1. **Rule of thirds**: Place speaking characters slightly off-center horizontally, facing toward the open side of the frame.
2. **180-degree rule**: During back-and-forth conversations, keep the camera on one side of the imaginary line joining Speaker A and Speaker B so screen direction never flips confusingly.
3. **Hold on cut**: Keep the first and last `0.25 s` of a camera move nearly settled so cuts/crossfades feel clean.
4. **Match transitions to story mood**:
   - Hard `cut`: fast dialogue reactions, energetic beats.
   - `crossfade` (`0.4–0.6 s`): time jump or gentle scene shift.
   - `fade_black` (`0.6–1.0 s`): chapter break, nightfall, ending moral.
