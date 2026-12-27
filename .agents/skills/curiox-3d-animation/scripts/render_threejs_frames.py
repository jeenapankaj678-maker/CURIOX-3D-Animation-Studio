#!/usr/bin/env python3
"""Render deterministic PNG frames from a Three.js HTML scene using headless Chrome + SwiftShader."""

from __future__ import annotations

import argparse
import functools
import http.server
import shutil
import socketserver
import sys
import threading
from pathlib import Path


def start_static_server(directory: Path) -> tuple[socketserver.TCPServer, int]:
    served_dir = str(directory)

    class QuietHandler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args: object, **kwargs: object) -> None:
            super().__init__(*args, directory=served_dir, **kwargs)  # type: ignore[misc]

        def log_message(self, format: str, *args: object) -> None:
            return

    httpd = socketserver.TCPServer(("127.0.0.1", 0), QuietHandler)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd, port


def find_browser_executable() -> str | None:
    for candidate in ("/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser"):
        if Path(candidate).is_file():
            return candidate
    for name in ("google-chrome", "chromium", "chromium-browser"):
        found = shutil.which(name)
        if found:
            return found
    return None


def find_local_three_build(start_dir: Path) -> Path | None:
    for parent in [start_dir, *start_dir.parents, Path.cwd()]:
        candidate = parent / "node_modules" / "three" / "build"
        if (candidate / "three.module.js").is_file():
            return candidate
    return None


def capture_frames(
    html_path: Path,
    out_dir: Path,
    width: int,
    height: int,
    fps: int,
    duration: float,
    max_frames: int | None = None,
) -> int:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise RuntimeError("Playwright is required for frame capture.") from exc

    exe = find_browser_executable()
    if not exe:
        raise RuntimeError("No Chromium/Google Chrome binary found.")

    out_dir.mkdir(parents=True, exist_ok=True)
    html_resolved = html_path.resolve()
    local_three = find_local_three_build(html_resolved.parent)
    httpd, port = start_static_server(html_resolved.parent)
    url = f"http://127.0.0.1:{port}/{html_resolved.name}"

    total_frames = max(1, int(round(duration * fps)))
    if max_frames is not None:
        total_frames = min(total_frames, max(1, max_frames))

    console_errors: list[str] = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                executable_path=exe,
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
            if local_three:
                def fulfill_three(route: object) -> None:
                    req_url = route.request.url  # type: ignore[attr-defined]
                    marker = "/build/"
                    if marker in req_url:
                        fname = req_url.split(marker, 1)[1].split("?", 1)[0]
                        target = (local_three / fname).resolve()
                        if target.is_file() and local_three.resolve() in target.parents:
                            route.fulfill(  # type: ignore[attr-defined]
                                status=200,
                                content_type="text/javascript; charset=utf-8",
                                headers={"Access-Control-Allow-Origin": "*"},
                                path=str(target),
                            )
                            return
                    route.continue_()  # type: ignore[attr-defined]

                page.route("**/three*/build/*", fulfill_three)

            page.on("pageerror", lambda err: console_errors.append(str(err)))
            page.on(
                "console",
                lambda msg: console_errors.append(f"console.{msg.type}: {msg.text}")
                if msg.type == "error"
                else None,
            )
            page.goto(url, wait_until="networkidle", timeout=30000)

            has_hook = page.evaluate("() => Boolean(window.__CURIOX__ && typeof window.__CURIOX__.setTime === 'function')")
            if not has_hook:
                detail = f" Console errors: {console_errors}" if console_errors else ""
                raise RuntimeError(
                    "Scene page must expose window.__CURIOX__.setTime(seconds) for deterministic capture." + detail
                )

            for idx in range(total_frames):
                t = idx / float(fps)
                page.evaluate("(sec) => window.__CURIOX__.setTime(sec)", t)
                frame_path = out_dir / f"frame_{idx:05d}.png"
                page.screenshot(path=str(frame_path), type="png")

            browser.close()
    finally:
        httpd.shutdown()
        httpd.server_close()

    if console_errors:
        print(f"WARN: {len(console_errors)} page error(s): {console_errors[0]}", file=sys.stderr)
    return total_frames


def main() -> int:
    parser = argparse.ArgumentParser(description="Capture deterministic PNG frames from a Three.js scene.")
    parser.add_argument("--html", required=True, help="Path to scene HTML file")
    parser.add_argument("--out-dir", required=True, help="Directory for frame_00000.png sequence")
    parser.add_argument("--width", type=int, default=640)
    parser.add_argument("--height", type=int, default=360)
    parser.add_argument("--fps", type=int, default=24)
    parser.add_argument("--duration", type=float, default=1.0)
    parser.add_argument("--max-frames", type=int, default=None, help="Cap rendered frames (useful for smoke tests)")
    args = parser.parse_args()

    html_path = Path(args.html)
    if not html_path.is_file():
        parser.error(f"HTML file not found: {html_path}")

    try:
        count = capture_frames(
            html_path=html_path,
            out_dir=Path(args.out_dir),
            width=args.width,
            height=args.height,
            fps=args.fps,
            duration=args.duration,
            max_frames=args.max_frames,
        )
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    print(f"OK: Captured {count} frame(s) to {args.out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
