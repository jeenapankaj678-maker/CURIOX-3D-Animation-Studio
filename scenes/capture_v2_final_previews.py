#!/usr/bin/env python3
"""Capture Blender-upgraded character, parrot wing-flap, and fixed village environment previews."""

from __future__ import annotations

import http.server
import socketserver
import threading
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "build" / "v2_blender_previews"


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
    url = f"http://127.0.0.1:{port}/scenes/v2_final_assets_preview.html"
    errors: list[str] = []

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
            page.wait_for_function("() => Boolean(window.__CURIOX_FINAL__ && window.__CURIOX_FINAL__.ready)", timeout=60000)
            print("SCENE INFO:", page.evaluate("() => window.__CURIOX_FINAL__.info"))

            shots = [
                ("01_raju_indian_character.png", {"t": 1.6, "animTime": 0.35, "lookAtParrot": 0.75, "flapTime": 0.25, "mode": "raju_and_tota", "label": "Raju Indian (CC0) + Rigged Green Tota (CC0) — Upbeat"}),
                ("02_tota_wing_flap_closeup.png", {"t": 1.6, "flapTime": 0.28, "mode": "parrot_closeup", "label": "Tota Rigged (CC0) — Stand Removed + Wing Flap Pose"}),
                ("03_village_fixed_environment.png", {"t": 1.4, "animTime": 0.5, "lookAtParrot": 0.0, "flapTime": 0.5, "mode": "env", "label": "Fixed Indian Village — Sealed Roofs, Verge Grass, Grounded Bench"}),
            ]
            for name, state in shots:
                t0 = time.perf_counter()
                page.evaluate("(s) => window.__CURIOX_FINAL__.setState(s)", state)
                page.screenshot(path=str(OUT / name), type="png")
                print(f"Captured {name} in {time.perf_counter() - t0:.2f}s")
            browser.close()
    finally:
        httpd.shutdown()
        httpd.server_close()

    if errors:
        print("ERRORS:", errors)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
