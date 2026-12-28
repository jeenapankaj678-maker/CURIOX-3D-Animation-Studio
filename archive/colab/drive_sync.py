#!/usr/bin/env python3
"""Non-destructive asset and render sync between Google Drive and the CURIOX workspace."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DEFAULT_DRIVE_ROOT = Path("/content/drive/MyDrive/CURIOX_Studio")
DEFAULT_SYNC_SUBPATHS = (
    "assets/v2/optimized",
    "assets/v2/textures",
    "assets/v2/props",
    "build/colab_renders",
)
SKIP_NAMES = {"__pycache__", ".DS_Store", ".git"}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def iter_files(root: Path, subpaths: list[str]) -> list[tuple[str, Path]]:
    items: list[tuple[str, Path]] = []
    for sub in subpaths:
        base = root / sub
        if not base.exists():
            continue
        if base.is_file():
            items.append((sub, base))
            continue
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames[:] = sorted(d for d in dirnames if d not in SKIP_NAMES)
            for fname in sorted(filenames):
                if fname in SKIP_NAMES or fname.endswith(".tmp"):
                    continue
                full = Path(dirpath) / fname
                rel = full.relative_to(root).as_posix()
                items.append((rel, full))
    return items


def sync_copy_missing(
    src_root: Path,
    dst_root: Path,
    subpaths: list[str],
    dry_run: bool = False,
    verify_hash: bool = False,
) -> dict[str, Any]:
    """Copy files only when missing at destination (never overwrites or deletes existing files)."""
    entries = iter_files(src_root, subpaths)
    copied: list[dict[str, Any]] = []
    skipped_existing: list[str] = []
    conflicts: list[dict[str, Any]] = []

    for rel, src_path in entries:
        dst_path = dst_root / rel
        src_size = src_path.stat().st_size
        if dst_path.exists():
            dst_size = dst_path.stat().st_size
            if dst_size != src_size:
                conflicts.append({"rel": rel, "src_size": src_size, "dst_size": dst_size, "action": "kept_existing"})
            elif verify_hash and sha256_file(src_path) != sha256_file(dst_path):
                conflicts.append({"rel": rel, "src_size": src_size, "dst_size": dst_size, "action": "hash_mismatch_kept_existing"})
            else:
                skipped_existing.append(rel)
            continue

        item: dict[str, Any] = {"rel": rel, "size_bytes": src_size}
        if verify_hash:
            item["sha256"] = sha256_file(src_path)
        if not dry_run:
            dst_path.parent.mkdir(parents=True, exist_ok=True)
            tmp = dst_path.with_name(dst_path.name + ".tmp")
            shutil.copy2(src_path, tmp)
            os.replace(tmp, dst_path)
        copied.append(item)

    return {
        "timestamp": utc_now(),
        "dry_run": dry_run,
        "src_root": str(src_root),
        "dst_root": str(dst_root),
        "subpaths": subpaths,
        "copied_count": len(copied),
        "skipped_existing_count": len(skipped_existing),
        "conflict_count": len(conflicts),
        "copied": copied,
        "conflicts": conflicts,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Non-destructive CURIOX sync between Google Drive and workspace.")
    parser.add_argument("action", choices=("status", "pull", "push"), help="status | pull (Drive->local) | push (local->Drive)")
    parser.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parent.parent, help="Local CURIOX repository root.")
    parser.add_argument("--drive-root", type=Path, default=DEFAULT_DRIVE_ROOT, help="Google Drive folder path.")
    parser.add_argument("--subpaths", nargs="+", default=list(DEFAULT_SYNC_SUBPATHS), help="Relative paths to sync.")
    parser.add_argument("--verify-hash", action="store_true", help="Compute SHA-256 checksums for comparison/manifest.")
    parser.add_argument("--dry-run", action="store_true", help="Plan transfers without copying files.")
    parser.add_argument("--manifest", type=Path, default=None, help="Optional path to save JSON transfer manifest.")
    args = parser.parse_args()

    repo_root = args.repo_root.resolve()
    drive_root = args.drive_root.resolve()

    if args.action == "status":
        local_files = iter_files(repo_root, args.subpaths)
        drive_exists = drive_root.exists()
        drive_files = iter_files(drive_root, args.subpaths) if drive_exists else []
        local_set = {rel for rel, _ in local_files}
        drive_set = {rel for rel, _ in drive_files}
        report = {
            "timestamp": utc_now(),
            "repo_root": str(repo_root),
            "drive_root": str(drive_root),
            "drive_mounted": drive_exists,
            "local_file_count": len(local_files),
            "drive_file_count": len(drive_files),
            "only_local_count": len(local_set - drive_set),
            "only_drive_count": len(drive_set - local_set),
            "in_both_count": len(local_set & drive_set),
        }
        print(json.dumps(report, indent=2))
        return 0

    if not drive_root.exists():
        if args.action == "pull":
            print(f"ERROR: Drive root not found: {drive_root}. Mount Google Drive first or pass --drive-root.", file=sys.stderr)
            return 2
        if not args.dry_run:
            drive_root.mkdir(parents=True, exist_ok=True)

    src_root, dst_root = (drive_root, repo_root) if args.action == "pull" else (repo_root, drive_root)
    report = sync_copy_missing(src_root, dst_root, args.subpaths, dry_run=args.dry_run, verify_hash=args.verify_hash)

    if args.manifest is not None:
        args.manifest.parent.mkdir(parents=True, exist_ok=True)
        args.manifest.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
