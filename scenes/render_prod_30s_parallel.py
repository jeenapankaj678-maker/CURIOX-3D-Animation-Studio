#!/usr/bin/env python3
"""Parallel CPU SwiftShader frame renderer for the 30s CURIOX production test (720 frames @ 1280x720 24fps)."""

from __future__ import annotations

import argparse
import concurrent.futures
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


def render_chunk(port: int, html_rel: str, out_dir: Path, indices: list[int], fps: int, width: int, height: int, worker_id: int) -> tuple[int, float, list[str]]:
    t_start = time.perf_counter()
    errors: list[str] = []
    url = f"http://127.0.0.1:{port}/{html_rel}"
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
        page = browser.new_page(viewport={"width": width, "height": height})
        page.on("pageerror", lambda e: errors.append(f"w{worker_id} pageerror: {e}"))
        page.on("console", lambda m: errors.append(f"w{worker_id} console.{m.type}: {m.text}") if m.type == "error" else None)
        page.goto(url, wait_until="domcontentloaded", timeout=90000)
        page.wait_for_function("() => Boolean(window.__CURIOX_PROD__ && window.__CURIOX_PROD__.ready)", timeout=90000)

        for count, idx in enumerate(indices, start=1):
            t = idx / float(fps)
            page.evaluate("(sec) => window.__CURIOX_PROD__.setTime(sec)", t)
            dest = out_dir / f"frame_{idx:05d}.jpg"
            page.screenshot(path=str(dest), type="jpeg", quality=92)
            if count % 30 == 0 or count == len(indices):
                elapsed = time.perf_counter() - t_start
                print(f"[worker {worker_id}] {count}/{len(indices)} frames ({elapsed:.1f}s, {elapsed/count:.2f}s/f)", flush=True)
        browser.close()
    return len(indices), time.perf_counter() - t_start, errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Parallel Three.js SwiftShader renderer.")
    parser.add_argument("--html", default="scenes/prod_30s_raju_tota.html")
    parser.add_argument("--out-dir", default="build/prod_30s/frames")
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--height", type=int, default=720)
    parser.add_argument("--fps", type=int, default=24)
    parser.add_argument("--duration", type=float, default=30.0)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--step", type=int, default=1, help="Render every Nth frame (1 = full 24fps, 2 = animate on twos)")
    parser.add_argument("--max-frames", type=int, default=None)
    parser.add_argument("--skip-existing", action="store_true", help="Skip frames already written to out-dir")
    args = parser.parse_args()

    out_dir = ROOT / args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    total = int(round(args.duration * args.fps))
    indices = list(range(0, total, args.step))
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

    chunks: list[list[int]] = [indices[i :: args.workers] for i in range(args.workers)]
    chunks = [c for c in chunks if c]
    t0 = time.perf_counter()
    all_errors: list[str] = []
    rendered = 0
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=len(chunks)) as ex:
            futs = [
                ex.submit(render_chunk, port, args.html, out_dir, ch, args.fps, args.width, args.height, wi)
                for wi, ch in enumerate(chunks)
            ]
            for fut in concurrent.futures.as_completed(futs):
                n, _, errs = fut.result()
                rendered += n
                all_errors.extend(errs)
    finally:
        httpd.shutdown()
        httpd.server_close()

    wall = time.perf_counter() - t0
    print(f"DONE: rendered {rendered} frames across {len(chunks)} worker(s) in {wall:.1f}s ({wall/max(rendered,1):.2f}s/f effective)")
    if all_errors:
        print("ERRORS:", all_errors[:5])
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
