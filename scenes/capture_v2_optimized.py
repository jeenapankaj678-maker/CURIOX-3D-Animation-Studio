#!/usr/bin/env python3
"""Capture Phase 6 optimization previews & benchmark 640x360 @ 12 fps (5s) without rendering final MP4."""

from __future__ import annotations

import http.server
import socketserver
import threading
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "build" / "v2_opt_previews"


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args: object, **kwargs: object) -> None:
        super().__init__(*args, directory=str(ROOT), **kwargs)  # type: ignore[misc]

    def log_message(self, format: str, *args: object) -> None:
        return


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    httpd = socketserver.TCPServer(("127.0.0.1", 0), QuietHandler)
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

    url = f"http://127.0.0.1:{port}/scenes/v2_optimized_preview.html"
    errors: list[str] = []
    bench_times: list[float] = []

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
            page = browser.new_page(viewport={"width": 640, "height": 360})
            page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
            page.on("console", lambda m: errors.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)

            page.goto(url, wait_until="domcontentloaded", timeout=60000)
            page.wait_for_function("() => Boolean(window.__CURIOX_OPT__ && window.__CURIOX_OPT__.ready)", timeout=60000)

            shots = [
                ("01_raju_optimized_preview.png", {"t": 1.6, "animTime": 0.35, "lookAtParrot": 0.85, "mode": "raju", "label": "Raju (CC0 1.0, 1K tex copy, original 246k face intact)"}),
                ("02_parrot_cc0_preview.png", {"t": 1.6, "mode": "parrot", "label": "Cute Parrot (CC0 1.0, 1K tex copy, static — needs Blender wing rig)"}),
                ("03_village_optimized_preview.png", {"t": 1.8, "animTime": 0.5, "lookAtParrot": 0.0, "mode": "env", "label": "Optimized Indian Village (CC0 PBR road, stone well, bench, leaf cards)"}),
            ]
            for name, state in shots:
                t0 = time.perf_counter()
                page.evaluate("(s) => window.__CURIOX_OPT__.setState(s)", state)
                page.screenshot(path=str(OUT / name), type="png")
                dt = time.perf_counter() - t0
                print(f"Captured {name} (640x360) in {dt:.2f}s")

            # Short 5-frame steady-state benchmark @ 640x360 (does NOT write an MP4).
            for k in range(5):
                t0 = time.perf_counter()
                page.evaluate("(s) => window.__CURIOX_OPT__.setState(s)", {"t": 2.0 + k * 0.083, "mode": "env"})
                page.screenshot(path=str(OUT / "_bench.png"), type="png")
                bench_times.append(time.perf_counter() - t0)
            (OUT / "_bench.png").unlink(missing_ok=True)
            browser.close()
    finally:
        httpd.shutdown()
        httpd.server_close()

    avg = sum(bench_times) / len(bench_times)
    print(f"BENCHMARK 640x360 (steady-state avg over 5 frames): {avg:.2f}s/frame")
    print(f"  5s @ 12 fps (60 frames)  ≈ {avg * 60:.0f}s ({avg * 60 / 60:.1f} min)")
    print(f"  10s @ 12 fps (120 frames) ≈ {avg * 120 / 60:.1f} min")
    print(f"  5m @ 24 fps (7200 frames) ≈ {avg * 7200 / 3600:.1f} hr (single-thread 640x360)")
    if errors:
        print("ERRORS:", errors)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
