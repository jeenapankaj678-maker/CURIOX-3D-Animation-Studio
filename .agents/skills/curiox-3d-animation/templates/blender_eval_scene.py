"""Blender 4.x headless evaluation template for CURIOX 3D Animation Studio.

NOTE: Blender is NOT installed by default in the cloud VM (evaluated as optional
escalation for hero shots / offline raytracing). Run only on a machine with
Blender 4.0+ installed:

    blender --background --python blender_eval_scene.py -- --out /tmp/hero_frame.png --samples 16
"""

from __future__ import annotations

import argparse
import sys


def parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="CPU-safe Blender 4.x hero frame evaluation template.")
    parser.add_argument("--out", default="/tmp/curiox_blender_test.png", help="Output PNG path")
    parser.add_argument("--width", type=int, default=640)
    parser.add_argument("--height", type=int, default=360)
    parser.add_argument("--samples", type=int, default=16, help="Cycles CPU samples (keep low for previews)")
    return parser.parse_args(argv)


def main() -> int:
    try:
        import bpy  # type: ignore[import-not-found]
    except ImportError:
        print(
            "Blender Python API ('bpy') is unavailable outside Blender. "
            "Install Blender 4.x and run: blender --background --python blender_eval_scene.py -- --out frame.png",
            file=sys.stderr,
        )
        return 1

    args = parse_args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = args.samples
    scene.render.resolution_x = args.width
    scene.render.resolution_y = args.height
    scene.render.filepath = args.out

    # Simple stylized Indian village hut + warm sun evaluation shot.
    bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 0, 0))
    bpy.ops.mesh.primitive_cube_add(size=2, location=(0, 0, 1))
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=1.9, depth=1.2, location=(0, 0, 2.6))
    bpy.ops.object.light_add(type="SUN", location=(5, -5, 8))
    bpy.ops.object.camera_add(location=(6, -6, 3.2), rotation=(1.22, 0.0, 0.78))
    scene.camera = bpy.context.active_object

    bpy.ops.render.render(write_still=True)
    print(f"Rendered Blender evaluation frame to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
