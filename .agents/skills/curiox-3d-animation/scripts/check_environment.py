#!/usr/bin/env python3
"""Inspect cloud/local environment readiness for CURIOX 3D Animation Studio."""

from __future__ import annotations

import importlib.util
import json
import os
import platform
import shutil
import subprocess
import sys
from typing import Any


def run_cmd(cmd: list[str]) -> str | None:
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=10, check=False)
        if res.returncode == 0:
            line = (res.stdout or res.stderr).strip().splitlines()
            return line[0] if line else "ok"
    except (OSError, subprocess.SubprocessError):
        return None
    return None


def check_binary(name: str, version_args: list[str] | None = None) -> dict[str, Any]:
    path = shutil.which(name)
    if not path:
        return {"found": False, "path": None, "version": None}
    ver = run_cmd([path, *(version_args or ["--version"])])
    return {"found": True, "path": path, "version": ver}


def check_gpu() -> dict[str, Any]:
    nvidia = shutil.which("nvidia-smi")
    has_dri = os.path.isdir("/dev/dri") and bool(os.listdir("/dev/dri"))
    return {
        "nvidia_smi": bool(nvidia),
        "dri_devices": has_dri,
        "cpu_only": not nvidia and not has_dri,
    }


def check_espeak_hindi() -> bool:
    if not shutil.which("espeak-ng"):
        return False
    res = subprocess.run(
        ["espeak-ng", "--voices=hi"], capture_output=True, text=True, timeout=10, check=False
    )
    return res.returncode == 0 and ("hi" in res.stdout)


def check_hindi_fonts() -> list[str]:
    if not shutil.which("fc-list"):
        return []
    res = subprocess.run(
        ["fc-list", ":lang=hi", "family"], capture_output=True, text=True, timeout=10, check=False
    )
    if res.returncode != 0:
        return []
    families = sorted({line.strip().split(",")[0] for line in res.stdout.splitlines() if line.strip()})
    return families


def check_threejs_local() -> dict[str, Any]:
    node = shutil.which("node")
    if not node:
        return {"local_npm": False, "path": None}
    res = subprocess.run(
        [node, "-e", "console.log(require.resolve('three'))"],
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
    )
    if res.returncode == 0 and res.stdout.strip():
        return {"local_npm": True, "path": res.stdout.strip()}
    return {"local_npm": False, "path": None}


def inspect_environment() -> dict[str, Any]:
    python_pkgs = ["PIL", "playwright", "yaml", "numpy", "scipy", "av", "edge_tts"]
    pkg_status = {p: importlib.util.find_spec(p) is not None for p in python_pkgs}

    binaries = {
        "python3": check_binary("python3", ["--version"]),
        "node": check_binary("node", ["--version"]),
        "npm": check_binary("npm", ["--version"]),
        "ffmpeg": check_binary("ffmpeg", ["-version"]),
        "ffprobe": check_binary("ffprobe", ["-version"]),
        "google-chrome": check_binary("google-chrome", ["--version"]),
        "chromium": check_binary("chromium", ["--version"]),
        "espeak-ng": check_binary("espeak-ng", ["--version"]),
        "blender": check_binary("blender", ["--version"]),
    }

    gpu = check_gpu()
    hindi_fonts = check_hindi_fonts()
    espeak_hi = check_espeak_hindi()
    threejs = check_threejs_local()

    ready_for_core = (
        binaries["ffmpeg"]["found"]
        and binaries["ffprobe"]["found"]
        and binaries["espeak-ng"]["found"]
        and espeak_hi
        and (binaries["google-chrome"]["found"] or binaries["chromium"]["found"])
        and pkg_status["playwright"]
    )

    return {
        "platform": platform.platform(),
        "cpu_count": os.cpu_count(),
        "python_version": sys.version.split()[0],
        "gpu": gpu,
        "binaries": binaries,
        "threejs": threejs,
        "python_packages": pkg_status,
        "espeak_hindi_voice": espeak_hi,
        "hindi_fonts": hindi_fonts,
        "ready_for_core_pipeline": ready_for_core,
        "recommended_renderer": "threejs_swiftshader" if gpu["cpu_only"] else "threejs_or_blender",
    }


def main() -> int:
    as_json = "--json" in sys.argv[1:]
    report = inspect_environment()
    if as_json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0 if report["ready_for_core_pipeline"] else 1

    print("CURIOX 3D Animation Studio — Environment Check")
    print("=" * 50)
    print(f"Platform : {report['platform']}")
    print(f"CPUs     : {report['cpu_count']} (CPU-only: {report['gpu']['cpu_only']})")
    print(f"Python   : {report['python_version']}")
    print(f"Renderer : {report['recommended_renderer']}")
    print("\nBinaries:")
    for name, info in report["binaries"].items():
        mark = "OK  " if info["found"] else "MISS"
        detail = info["version"] or ""
        print(f"  [{mark}] {name:<14} {detail}")
    print("\nPython Packages:")
    for pkg, found in report["python_packages"].items():
        print(f"  [{'OK  ' if found else 'MISS'}] {pkg}")
    three_note = report["threejs"]["path"] if report["threejs"]["local_npm"] else "not installed locally (uses unpkg.com CDN import map)"
    print(f"\nThree.js (local npm)  : {'OK' if report['threejs']['local_npm'] else 'MISS'} — {three_note}")
    print(f"eSpeak-NG Hindi voice : {'OK' if report['espeak_hindi_voice'] else 'MISSING'}")
    print(f"Hindi/Devanagari fonts: {', '.join(report['hindi_fonts']) or 'None detected'}")
    print(f"\nCore Pipeline Ready   : {'YES' if report['ready_for_core_pipeline'] else 'NO'}")
    return 0 if report["ready_for_core_pipeline"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
