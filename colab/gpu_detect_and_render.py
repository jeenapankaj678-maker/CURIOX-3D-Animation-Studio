#!/usr/bin/env python3
"""GPU detection and Blender Cycles OPTIX -> CUDA -> CPU fallback renderer with checkpoint/resume."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

FALLBACK_ORDER = ("OPTIX", "CUDA", "CPU")


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def detect_gpu() -> dict[str, Any]:
    """Detect NVIDIA GPU via nvidia-smi without assuming GPU access."""
    smi = shutil.which("nvidia-smi")
    if not smi:
        return {
            "available": False,
            "reason": "nvidia-smi not found (CPU-only environment)",
            "devices": [],
            "recommended_chain": ["CPU"],
        }

    cmd = [
        smi,
        "--query-gpu=name,driver_version,memory.total,compute_cap",
        "--format=csv,noheader,nounits",
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=15, check=False)
    if res.returncode != 0 or not res.stdout.strip():
        return {
            "available": False,
            "reason": (res.stderr.strip() or "nvidia-smi returned no devices"),
            "devices": [],
            "recommended_chain": ["CPU"],
        }

    devices = []
    has_rtx_optix = False
    for line in res.stdout.strip().splitlines():
        parts = [p.strip() for p in line.split(",")]
        if len(parts) < 3:
            continue
        name = parts[0]
        driver = parts[1]
        try:
            vram_mib = int(float(parts[2]))
        except ValueError:
            vram_mib = 0
        cc = parts[3] if len(parts) >= 4 else ""
        try:
            cc_val = float(cc) if cc else 0.0
        except ValueError:
            cc_val = 0.0
        # NVIDIA Turing+ (compute cap >= 7.5, e.g. T4) supports OptiX in Blender Cycles.
        if cc_val >= 7.5 or "RTX" in name.upper() or "T4" in name.upper() or "L4" in name.upper() or "A100" in name.upper():
            has_rtx_optix = True
        devices.append(
            {
                "name": name,
                "driver_version": driver,
                "vram_mib": vram_mib,
                "compute_cap": cc,
            }
        )

    if not devices:
        return {
            "available": False,
            "reason": "no parseable GPU rows from nvidia-smi",
            "devices": [],
            "recommended_chain": ["CPU"],
        }

    chain = ["OPTIX", "CUDA", "CPU"] if has_rtx_optix else ["CUDA", "CPU"]
    return {
        "available": True,
        "reason": "NVIDIA GPU detected",
        "devices": devices,
        "recommended_chain": chain,
    }


def build_device_chain(gpu_info: dict[str, Any], prefer_device: str | None = None, cpu_only: bool = False) -> list[str]:
    if cpu_only or not gpu_info.get("available"):
        return ["CPU"]
    base = list(gpu_info.get("recommended_chain") or FALLBACK_ORDER)
    if prefer_device:
        pref = prefer_device.upper()
        if pref not in FALLBACK_ORDER:
            raise ValueError(f"Unsupported device '{prefer_device}'. Choose from {FALLBACK_ORDER}.")
        start = FALLBACK_ORDER.index(pref)
        return [d for d in FALLBACK_ORDER[start:] if d in base or d == "CPU"]
    return base


def load_checkpoint(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {
            "version": 1,
            "created_at": utc_now(),
            "updated_at": utc_now(),
            "completed_frames": [],
            "failed_devices": [],
            "device_used": None,
            "runs": [],
        }
    return json.loads(path.read_text(encoding="utf-8"))


def save_checkpoint_atomic(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    data["updated_at"] = utc_now()
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def find_existing_frame(output_dir: Path, prefix: str, frame: int) -> Path | None:
    """Detect already-rendered non-empty frame file without overwriting it."""
    for ext in ("png", "jpg", "jpeg", "exr"):
        for candidate in (
            output_dir / f"{prefix}{frame:04d}.{ext}",
            output_dir / f"{prefix}{frame:05d}.{ext}",
        ):
            if candidate.is_file() and candidate.stat().st_size > 0:
                return candidate
    return None


def build_blender_cmd(
    blender_bin: str,
    blend_file: Path,
    output_dir: Path,
    prefix: str,
    frame: int,
    device: str,
    file_format: str = "PNG",
    samples: int | None = None,
) -> list[str]:
    """Construct headless Blender CLI args with --cycles-device strictly after '--' and -f last."""
    output_pattern = str(output_dir / f"{prefix}####")
    cmd = [
        blender_bin,
        "-b",
        str(blend_file),
        "-o",
        output_pattern,
        "-F",
        file_format.upper(),
    ]
    if samples is not None:
        cmd.extend(["--python-expr", f"import bpy; bpy.context.scene.cycles.samples = {int(samples)}"])
    # Per Blender manual: place -f <frame> before '--', and Cycles options strictly after '--'.
    cmd.extend(["-f", str(frame), "--", "--cycles-device", device])
    return cmd


def main() -> int:
    parser = argparse.ArgumentParser(description="Detect GPU and render Blender frames with OPTIX->CUDA->CPU fallback and resume.")
    parser.add_argument("--blend", type=Path, help="Path to packed .blend file.")
    parser.add_argument("--output-dir", type=Path, default=Path("build/colab_renders"), help="Directory for output frames.")
    parser.add_argument("--prefix", default="frame_", help="Output frame filename prefix.")
    parser.add_argument("--start", type=int, default=1, help="Start frame (inclusive).")
    parser.add_argument("--end", type=int, default=1, help="End frame (inclusive).")
    parser.add_argument("--format", default="PNG", choices=("PNG", "JPEG", "OPEN_EXR"), help="Blender output format.")
    parser.add_argument("--samples", type=int, default=None, help="Optional Cycles sample override.")
    parser.add_argument("--prefer-device", choices=FALLBACK_ORDER, default=None, help="Start fallback chain at this device.")
    parser.add_argument("--cpu-only", action="store_true", help="Force CPU-only Cycles rendering.")
    parser.add_argument("--checkpoint", type=Path, default=None, help="Checkpoint JSON path (default: <output-dir>/checkpoint.json).")
    parser.add_argument("--blender-bin", default=None, help="Path to blender executable (auto-detected if omitted).")
    parser.add_argument("--detect-only", action="store_true", help="Print GPU detection JSON and exit.")
    parser.add_argument("--dry-run", action="store_true", help="Validate plan, fallback chain, and resume logic without rendering.")
    parser.add_argument("--timeout", type=int, default=900, help="Per-frame timeout in seconds.")
    args = parser.parse_args()

    gpu_info = detect_gpu()
    chain = build_device_chain(gpu_info, prefer_device=args.prefer_device, cpu_only=args.cpu_only)
    blender_bin = args.blender_bin or shutil.which("blender")

    if args.detect_only:
        print(
            json.dumps(
                {
                    "gpu": gpu_info,
                    "fallback_chain": chain,
                    "blender_bin": blender_bin,
                },
                indent=2,
            )
        )
        return 0

    if not args.blend:
        print("ERROR: --blend is required unless --detect-only is specified.", file=sys.stderr)
        return 2
    if args.end < args.start:
        print("ERROR: --end must be >= --start.", file=sys.stderr)
        return 2
    if not args.dry_run and not args.blend.is_file():
        print(f"ERROR: Blend file not found: {args.blend}", file=sys.stderr)
        return 2
    if not args.dry_run and not blender_bin:
        print("ERROR: blender binary not found on PATH.", file=sys.stderr)
        return 2

    output_dir = args.output_dir
    ckpt_path = args.checkpoint or (output_dir / "checkpoint.json")
    ckpt = load_checkpoint(ckpt_path)
    completed = set(int(f) for f in ckpt.get("completed_frames", []))

    frames_requested = list(range(args.start, args.end + 1))
    pending: list[int] = []
    skipped_existing: list[int] = []
    for f in frames_requested:
        existing = find_existing_frame(output_dir, args.prefix, f) if output_dir.exists() else None
        if f in completed or existing is not None:
            skipped_existing.append(f)
            completed.add(f)
        else:
            pending.append(f)

    plan = {
        "timestamp": utc_now(),
        "gpu": gpu_info,
        "fallback_chain": chain,
        "blender_bin": blender_bin or "blender",
        "blend": str(args.blend),
        "output_dir": str(output_dir),
        "checkpoint": str(ckpt_path),
        "frames_total": len(frames_requested),
        "frames_skipped_resume": skipped_existing,
        "frames_pending": pending,
        "sample_cmd": (
            build_blender_cmd(
                blender_bin or "blender",
                args.blend,
                output_dir,
                args.prefix,
                pending[0],
                chain[0],
                args.format,
                args.samples,
            )
            if pending
            else None
        ),
    }

    if args.dry_run:
        print(json.dumps(plan, indent=2))
        return 0

    output_dir.mkdir(parents=True, exist_ok=True)
    # Persist skipped already-existing frames into checkpoint cleanly.
    ckpt["completed_frames"] = sorted(completed)
    save_checkpoint_atomic(ckpt_path, ckpt)

    if not pending:
        print(f"DONE: All {len(frames_requested)} frame(s) already rendered; nothing to do.")
        return 0

    # Pick the first working device in the OPTIX -> CUDA -> CPU chain on the first pending frame.
    active_device: str | None = None
    failed_devices: list[dict[str, str]] = list(ckpt.get("failed_devices", []))

    for idx, frame in enumerate(pending):
        devices_to_try = [active_device] if active_device else chain
        rendered_ok = False
        for dev in devices_to_try:
            assert dev is not None
            t0 = time.perf_counter()
            cmd = build_blender_cmd(blender_bin, args.blend, output_dir, args.prefix, frame, dev, args.format, args.samples)
            print(f"[frame {frame}] trying --cycles-device {dev} ...", flush=True)
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=args.timeout, check=False)
            elapsed = time.perf_counter() - t0
            out_file = find_existing_frame(output_dir, args.prefix, frame)
            if res.returncode == 0 and out_file is not None:
                active_device = dev
                completed.add(frame)
                ckpt["device_used"] = dev
                ckpt["completed_frames"] = sorted(completed)
                ckpt["runs"].append(
                    {
                        "frame": frame,
                        "device": dev,
                        "elapsed_sec": round(elapsed, 2),
                        "output": str(out_file),
                        "at": utc_now(),
                    }
                )
                save_checkpoint_atomic(ckpt_path, ckpt)
                print(f"[frame {frame}] OK via {dev} in {elapsed:.2f}s -> {out_file}", flush=True)
                rendered_ok = True
                break

            err_tail = (res.stderr or res.stdout or "").strip().splitlines()[-3:]
            msg = " | ".join(err_tail)[:240]
            print(f"[frame {frame}] FAILED via {dev} (rc={res.returncode}): {msg}", file=sys.stderr, flush=True)
            failed_devices.append({"frame": str(frame), "device": dev, "error": msg})
            ckpt["failed_devices"] = failed_devices
            save_checkpoint_atomic(ckpt_path, ckpt)
            if active_device == dev:
                # Reset so subsequent frames can fall back further down the chain.
                active_device = None

        if not rendered_ok:
            print(f"ERROR: Frame {frame} failed on all devices {devices_to_try}.", file=sys.stderr)
            return 1

    print(f"DONE: Rendered {len(pending)} frame(s) (skipped {len(skipped_existing)}), device_used={active_device}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
