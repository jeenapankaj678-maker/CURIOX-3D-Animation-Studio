#!/usr/bin/env python3
"""Fast single-worker SwiftShader renderer using direct canvas.toDataURL (with resume & time-range support)."""

from __future__ import annotations

import argparse
import base64
import http.server
import socketserver
import threading
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args: object, **kwargs: object) -> None:
        super().__init__(*args, directory=str(ROOT), **kwargs)  # type: ignore[misc]

    def log_message(self, format: str, *args: object) -> None:
        return


def main() -> int:
    parser = argparse.ArgumentParser(description="Fast WebGL canvas-toDataURL SwiftShader frame renderer.")
    parser.add_argument("--html", default="scenes/prod_part2_180s.html")
    parser.add_argument("--out-dir", default="build/part2/frames")
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--height", type=int, default=720)
    parser.add_argument("--fps", type=int, default=24)
    parser.add_argument("--start-sec", type=float, default=0.0)
    parser.add_argument("--end-sec", type=float, default=180.0)
    parser.add_argument("--step", type=int, default=4, help="Frame stride (1=24fps, 2=12fps twos, 4=6fps fours)")
    parser.add_argument("--quality", type=float, default=0.90, help="JPEG quality 0..1")
    parser.add_argument("--skip-existing", action="store_true")
    parser.add_argument("--max-frames", type=int, default=None)
    args = parser.parse_args()

    out_dir = ROOT / args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    start_f = int(round(args.start_sec * args.fps))
    end_f = int(round(args.end_sec * args.fps))
    indices = list(range(start_f, end_f, args.step))
    if args.skip_existing:
        indices = [i for i in indices if not (out_dir / f"frame_{i:05d}.jpg").is_file()]
    if args.max_frames is not None:
        indices = indices[: args.max_frames]
    if not indices:
        print("DONE: all requested frames already exist.")
        return 0

    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", 0), QuietHandler)
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{port}/{args.html}"
    errors: list[str] = []
    t0 = time.perf_counter()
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
            page = browser.new_page(viewport={"width": args.width, "height": args.height})
            page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
            page.on("console", lambda m: errors.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)
            page.goto(url, wait_until="domcontentloaded", timeout=90000)
            page.wait_for_function("() => Boolean(window.__CURIOX_PART2__ && window.__CURIOX_PART2__.ready)", timeout=120000)
            t_ready = time.perf_counter() - t0
            print(f"Scene ready in {t_ready:.1f}s — rendering {len(indices)} frame(s) (step={args.step})", flush=True)

            t_ren = time.perf_counter()
            for count, idx in enumerate(indices, start=1):
                t = idx / float(args.fps)
                data_url: str = page.evaluate(
                    """([sec, q]) => {
                        window.__CURIOX_PART2__.setTime(sec);
                        const c = document.querySelector('canvas');
                        return c.toDataURL('image/jpeg', q);
                    }""",
                    [t, args.quality],
                )
                b64 = data_url.split(",", 1)[1]
                (out_dir / f"frame_{idx:05d}.jpg").write_bytes(base64.b64decode(b64))
                if count % 25 == 0 or count == len(indices):
                    el = time.perf_counter() - t_ren
                    print(f"[render] {count}/{len(indices)} frames ({el:.1f}s, {el/count:.2f}s/f)", flush=True)
            browser.close()
    finally:
        httpd.shutdown()
        httpd.server_close()

    wall = time.perf_counter() - t0
    print(f"DONE: {len(indices)} frames in {wall:.1f}s ({wall/max(len(indices),1):.2f}s/f total)")
    if errors:
        print("ERRORS:", errors[:5])
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
