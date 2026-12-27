#!/usr/bin/env python3
"""Capture the 4 Quality Control preview sheets for CURIOX V2 (does NOT render a full MP4)."""

from __future__ import annotations

import http.server
import socketserver
import threading
import time
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "build" / "v2_previews"
TMP = OUT / "_tiles"


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args: object, **kwargs: object) -> None:
        super().__init__(*args, directory=str(ROOT), **kwargs)  # type: ignore[misc]

    def log_message(self, format: str, *args: object) -> None:
        return


def make_grid(tile_paths: list[Path], out_path: Path, size: tuple[int, int] = (1280, 720)) -> None:
    tw, th = size[0] // 2, size[1] // 2
    canvas = Image.new("RGB", size, (18, 22, 28))
    positions = [(0, 0), (tw, 0), (0, th), (tw, th)]
    for path, (x, y) in zip(tile_paths, positions):
        tile = Image.open(path).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        canvas.paste(tile, (x, y))
    canvas.save(out_path)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    TMP.mkdir(parents=True, exist_ok=True)

    httpd = socketserver.TCPServer(("127.0.0.1", 0), QuietHandler)
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

    url = f"http://127.0.0.1:{port}/scenes/v2_raju_village_preview.html"
    errors: list[str] = []
    timings: list[float] = []

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                executable_path="/usr/bin/google-chrome",
                headless=True,
                args=[
                    "--no-sandbox",
                    "--disable-dev-shm-usage",
                    "--use-gl=angle",
                    "--use-angle=swiftshader",
                    "--enable-webgl",
                    "--enable-unsafe-swiftshader",
                    "--ignore-gpu-blocklist",
                ],
            )
            page = browser.new_page(viewport={"width": 1280, "height": 720})
            page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
            page.on("console", lambda m: errors.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)

            page.goto(url, wait_until="domcontentloaded", timeout=60000)
            page.wait_for_function("() => Boolean(window.__CURIOX_V2__ && window.__CURIOX_V2__.ready)", timeout=60000)
            stats = page.evaluate("() => window.__CURIOX_V2__.stats")
            print("V2 SCENE STATS:", stats)

            def snap(state: dict, dest: Path) -> None:
                t0 = time.perf_counter()
                page.evaluate("(s) => window.__CURIOX_V2__.setState(s)", state)
                page.screenshot(path=str(dest), type="png")
                dt = time.perf_counter() - t0
                timings.append(dt)
                print(f"Captured {dest.name} in {dt:.2f}s")

            # 1. Character model preview.
            snap(
                {"t": 1.2, "mode": "character_closeup", "label": "01 CHARACTER PREVIEW — Rigged Child GLB + Animated Parrot GLB"},
                OUT / "01_character_preview.png",
            )
            # 2. Environment preview.
            snap(
                {"t": 1.8, "mode": "environment_wide", "label": "02 ENVIRONMENT PREVIEW — Poly Haven CC0 PBR Indian Village"},
                OUT / "02_environment_preview.png",
            )
            # 3. Animation preview (2x2 contact sheet).
            anim_tiles = []
            for idx, st in enumerate([
                {"t": 0.6, "mode": "tracking_low", "label": "Walk Frame A (t=0.6s)"},
                {"t": 1.15, "mode": "tracking_low", "label": "Walk Frame B (t=1.15s)"},
                {"t": 7.6, "mode": "two_shot", "poseOverride": "stop_look", "label": "Stop & Look at Parrot (t=7.6s)"},
                {"t": 8.0, "mode": "parrot_closeup", "poseOverride": "stop_look", "label": "Parrot Wing-Flap Close-Up"},
            ]):
                tp = TMP / f"anim_{idx}.png"
                snap(st, tp)
                anim_tiles.append(tp)
            make_grid(anim_tiles, OUT / "03_animation_preview.png")

            # 4. Camera preview (2x2 contact sheet).
            cam_tiles = []
            for idx, st in enumerate([
                {"t": 0.4, "mode": "environment_wide", "label": "Cam 1: Establishing Wide"},
                {"t": 2.8, "mode": "tracking_low", "label": "Cam 2: Low Tracking Follow"},
                {"t": 6.9, "mode": "two_shot", "poseOverride": "stop_look", "label": "Cam 3: Medium Two-Shot"},
                {"t": 7.8, "mode": "reaction_closeup", "poseOverride": "stop_look", "label": "Cam 4: Close-Up Reaction"},
            ]):
                tp = TMP / f"cam_{idx}.png"
                snap(st, tp)
                cam_tiles.append(tp)
            make_grid(cam_tiles, OUT / "04_camera_preview.png")

            browser.close()
    finally:
        httpd.shutdown()
        httpd.server_close()

    if timings:
        avg = sum(timings) / len(timings)
        print(f"BENCHMARK (1280x720 CPU SwiftShader): avg={avg:.2f}s/frame (10s@24fps≈{avg*240/60:.1f} min, 5min@24fps≈{avg*7200/3600:.1f} hr)")
    if errors:
        print("ERRORS:", errors)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
