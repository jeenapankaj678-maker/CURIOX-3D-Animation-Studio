#!/usr/bin/env python3
"""CURIOX All-in-One CLI (Phase 1 — safe inspection, validation, and asset checks)."""

from __future__ import annotations

import argparse
import importlib
import json
import sys

from .core import SKILL_SCRIPTS_DIR
from .core.registry import list_modes
from .core.visual import inspect_registered_assets

REQUIRED_CORE_MODULES = [
    "curiox.core.models",
    "curiox.core.registry",
    "curiox.core.research",
    "curiox.core.script",
    "curiox.core.storyboard",
    "curiox.core.visual",
    "curiox.core.voice",
    "curiox.core.editing",
    "curiox.core.qc",
]

REQUIRED_REUSED_SCRIPTS = [
    "check_environment.py",
    "check_skill.py",
    "story_to_storyboard.py",
    "validate_manifest.py",
    "generate_hindi_tts.py",
    "synth_sfx_bgm.py",
    "render_threejs_frames.py",
    "assemble_mp4.py",
    "verify_mp4.py",
]


def cmd_list_modes() -> int:
    modes = list_modes()
    for mid, spec in modes.items():
        print(f"{mid:<12} {spec.aspect_ratio:<5} {spec.width}x{spec.height}@{spec.fps}fps  {spec.display_name}")
    print(f"\nTotal modes: {len(modes)}")
    return 0


def cmd_inspect_assets() -> int:
    results = inspect_registered_assets()
    ok = True
    for r in results:
        status = "OK" if (r.exists and r.commercial_use and not r.issues) else "FAIL"
        if status != "OK":
            ok = False
        print(f"[{status}] {r.asset_id:<20} {r.size_bytes/1024:8.1f} KB  {r.license:<10}  {r.path}")
        for issue in r.issues:
            print(f"       ISSUE: {issue}")
    return 0 if ok else 1


def cmd_validate_mode(mode_id: str, as_json: bool) -> int:
    modes = list_modes()
    if mode_id not in modes:
        print(f"ERROR: Unknown mode '{mode_id}'. Available: {sorted(modes.keys())}", file=sys.stderr)
        return 1
    spec = modes[mode_id]
    if as_json:
        print(json.dumps(spec.__dict__, indent=2, ensure_ascii=False))
    else:
        print(f"OK: mode '{spec.id}' ({spec.display_name}) — {spec.width}x{spec.height} ({spec.aspect_ratio}) @ {spec.fps}fps")
        print(f"  Modules: {', '.join(spec.enabled_modules)}")
    return 0


def cmd_check_pipeline() -> int:
    errors: list[str] = []
    for mod in REQUIRED_CORE_MODULES:
        try:
            importlib.import_module(mod)
            print(f"[OK  ] import {mod}")
        except Exception as exc:
            errors.append(f"import {mod}: {exc}")
            print(f"[FAIL] import {mod}: {exc}")

    for sname in REQUIRED_REUSED_SCRIPTS:
        sp = SKILL_SCRIPTS_DIR / sname
        if sp.is_file():
            print(f"[OK  ] reuse  {sp.relative_to(SKILL_SCRIPTS_DIR.parent.parent.parent.parent)}")
        else:
            errors.append(f"missing reused script: {sname}")
            print(f"[FAIL] missing {sname}")

    modes = list_modes()
    print(f"[OK  ] modes  {len(modes)} validated ({', '.join(sorted(modes.keys()))})")

    assets = inspect_registered_assets()
    for a in assets:
        if a.exists and a.commercial_use and not a.issues:
            print(f"[OK  ] asset  {a.asset_id} ({a.license}, {a.size_bytes//1024} KB)")
        else:
            errors.append(f"asset {a.asset_id}: {a.issues}")
            print(f"[FAIL] asset  {a.asset_id}: {a.issues}")

    if errors:
        print(f"\nPIPELINE CHECK FAILED: {len(errors)} error(s)")
        return 1
    print("\nPIPELINE CHECK PASSED")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="CURIOX All-in-One Phase 1 CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list-modes")
    sub.add_parser("inspect-assets")
    vm = sub.add_parser("validate-mode")
    vm.add_argument("mode_id")
    vm.add_argument("--json", action="store_true")
    sub.add_parser("check-pipeline")

    args = parser.parse_args()
    if args.cmd == "list-modes":
        return cmd_list_modes()
    if args.cmd == "inspect-assets":
        return cmd_inspect_assets()
    if args.cmd == "validate-mode":
        return cmd_validate_mode(args.mode_id, args.json)
    if args.cmd == "check-pipeline":
        return cmd_check_pipeline()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
