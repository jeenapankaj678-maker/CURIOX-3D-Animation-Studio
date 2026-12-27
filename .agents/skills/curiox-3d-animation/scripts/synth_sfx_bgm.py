#!/usr/bin/env python3
"""Generate lightweight royalty-free procedural BGM & SFX WAV files using Python stdlib only."""

from __future__ import annotations

import argparse
import array
import math
import random
import wave
from pathlib import Path

SAMPLE_RATE = 44100


def write_wav(path: Path, samples: list[float], sample_rate: int = SAMPLE_RATE) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pcm = array.array("h")
    for s in samples:
        clamped = max(-1.0, min(1.0, s))
        pcm.append(int(clamped * 32767.0))
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm.tobytes())


def fade_envelope(t: float, duration: float, attack: float = 0.25, release: float = 0.4) -> float:
    if t < attack:
        return t / max(attack, 1e-4)
    if t > duration - release:
        return max(0.0, (duration - t) / max(release, 1e-4))
    return 1.0


def gen_pad(duration: float, freqs: list[float], lfo_hz: float, gain: float) -> list[float]:
    n = int(duration * SAMPLE_RATE)
    out = [0.0] * n
    for i in range(n):
        t = i / SAMPLE_RATE
        env = fade_envelope(t, duration)
        sway = 0.85 + 0.15 * math.sin(2.0 * math.pi * lfo_hz * t)
        val = 0.0
        for idx, f in enumerate(freqs):
            detune = 1.0 + 0.002 * math.sin(2.0 * math.pi * (0.17 + idx * 0.05) * t)
            val += math.sin(2.0 * math.pi * f * detune * t) / len(freqs)
        out[i] = val * env * sway * gain
    return out


def gen_birds_chirp(duration: float) -> list[float]:
    rng = random.Random(42)
    n = int(duration * SAMPLE_RATE)
    out = [0.0] * n
    t_pos = 0.18
    while t_pos < duration - 0.35:
        chirp_len = rng.uniform(0.08, 0.14)
        base_f = rng.uniform(2200.0, 3400.0)
        end_f = base_f + rng.uniform(500.0, 1100.0)
        start_i = int(t_pos * SAMPLE_RATE)
        count = int(chirp_len * SAMPLE_RATE)
        phase = 0.0
        for j in range(count):
            idx = start_i + j
            if idx >= n:
                break
            u = j / max(count - 1, 1)
            freq = base_f + (end_f - base_f) * math.sin(math.pi * u)
            phase += 2.0 * math.pi * freq / SAMPLE_RATE
            env = math.sin(math.pi * u) ** 1.6
            out[idx] += math.sin(phase) * env * 0.25
        t_pos += rng.uniform(0.45, 1.15)
    return out


def gen_footsteps_soft(duration: float) -> list[float]:
    rng = random.Random(7)
    n = int(duration * SAMPLE_RATE)
    out = [0.0] * n
    step_interval = 0.52
    t_pos = 0.15
    while t_pos < duration - 0.15:
        start_i = int(t_pos * SAMPLE_RATE)
        count = int(0.11 * SAMPLE_RATE)
        lp = 0.0
        for j in range(count):
            idx = start_i + j
            if idx >= n:
                break
            u = j / max(count - 1, 1)
            noise = rng.uniform(-1.0, 1.0)
            lp = lp * 0.88 + noise * 0.12
            env = (1.0 - u) ** 2.4
            thud = math.sin(2.0 * math.pi * (110.0 - 45.0 * u) * (j / SAMPLE_RATE))
            out[idx] += (lp * 0.55 + thud * 0.28) * env * 0.55
        t_pos += step_interval
    return out


def gen_wind_gentle(duration: float) -> list[float]:
    rng = random.Random(99)
    n = int(duration * SAMPLE_RATE)
    out = [0.0] * n
    lp = 0.0
    for i in range(n):
        t = i / SAMPLE_RATE
        noise = rng.uniform(-1.0, 1.0)
        lp = lp * 0.992 + noise * 0.008
        swell = 0.55 + 0.45 * math.sin(2.0 * math.pi * 0.18 * t)
        out[i] = lp * swell * fade_envelope(t, duration) * 2.2
    return out


def gen_chime_magic(duration: float) -> list[float]:
    notes = [523.25, 659.25, 783.99, 1046.50]
    n = int(duration * SAMPLE_RATE)
    out = [0.0] * n
    for k, freq in enumerate(notes):
        start_i = int((k * 0.18) * SAMPLE_RATE)
        for j in range(n - start_i):
            t = j / SAMPLE_RATE
            env = math.exp(-t * 2.8)
            val = (math.sin(2.0 * math.pi * freq * t) + 0.3 * math.sin(2.0 * math.pi * freq * 2.0 * t))
            out[start_i + j] += val * env * 0.22
    return out


PRESETS = {
    # BGM beds
    "village_morning": lambda d: gen_pad(d, [130.81, 196.00, 261.63, 329.63], 0.22, 0.32),
    "forest_mystery": lambda d: gen_pad(d, [110.00, 164.81, 220.00, 261.63], 0.16, 0.28),
    "happy_ending": lambda d: gen_pad(d, [174.61, 220.00, 261.63, 349.23], 0.30, 0.34),
    "calm_night": lambda d: gen_pad(d, [98.00, 146.83, 196.00], 0.12, 0.25),
    # SFX
    "birds_chirp": gen_birds_chirp,
    "footsteps_soft": gen_footsteps_soft,
    "wind_gentle": gen_wind_gentle,
    "chime_magic": gen_chime_magic,
}


def main() -> int:
    parser = argparse.ArgumentParser(description="Synthesize procedural BGM/SFX WAV (Python stdlib).")
    parser.add_argument("--preset", required=True, choices=sorted(PRESETS.keys()))
    parser.add_argument("--duration", type=float, default=3.0, help="Length in seconds")
    parser.add_argument("--output", required=True, help="Output WAV path")
    args = parser.parse_args()

    if args.duration <= 0.1:
        parser.error("--duration must be > 0.1")

    samples = PRESETS[args.preset](args.duration)
    out = Path(args.output)
    write_wav(out, samples)
    print(f"OK: {out} ({args.preset}, {args.duration:.2f}s, {SAMPLE_RATE} Hz)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
