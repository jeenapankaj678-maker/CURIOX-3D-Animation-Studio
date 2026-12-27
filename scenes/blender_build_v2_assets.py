"""Blender 4.0.2 headless asset customizer & rigger for CURIOX V2 (CC0 safe).

Preserves all original assets under assets/v2/models/ untouched.
Outputs:
  - assets/v2/optimized/raju_indian_opt.glb
  - assets/v2/optimized/parrot_tota_rigged.glb

Run:
    blender --background --python scenes/blender_build_v2_assets.py
"""

from __future__ import annotations

import math
from pathlib import Path

import bmesh
import bpy

ROOT = Path(__file__).resolve().parent.parent
TEX_DIR = Path("/tmp/curiox_v2_tex")
OUT_DIR = ROOT / "assets" / "v2" / "optimized"


def reset_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def replace_basecolor(obj_list: list[bpy.types.Object], img_path: Path, mat_substr: str = "") -> None:
    new_img = bpy.data.images.load(str(img_path), check_existing=True)
    new_img.colorspace_settings.name = "sRGB"
    replaced = 0
    for obj in obj_list:
        if obj.type != "MESH" or not obj.data.materials:
            continue
        for mat in obj.data.materials:
            if not mat or not mat.use_nodes:
                continue
            if mat_substr and mat_substr not in mat.name.lower():
                continue
            for node in mat.node_tree.nodes:
                if node.type == "TEX_IMAGE":
                    # Follow link to Principled BSDF Base Color socket.
                    for out in node.outputs:
                        for lnk in out.links:
                            if lnk.to_socket.name == "Base Color":
                                node.image = new_img
                                replaced += 1
    print(f"Replaced {replaced} Base Color image node(s) with {img_path.name}")


def downscale_non_basecolor_images(max_dim: int = 1024) -> None:
    for img in bpy.data.images:
        if img.size[0] > max_dim or img.size[1] > max_dim:
            img.scale(min(img.size[0], max_dim), min(img.size[1], max_dim))
            img.pack()


def build_raju() -> None:
    print("\n=== BUILDING raju_indian_opt.glb ===")
    reset_scene()
    src = ROOT / "assets" / "v2" / "models" / "raju_child_rigged_raw.glb"
    bpy.ops.import_scene.gltf(filepath=str(src))

    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    armatures = [o for o in bpy.context.scene.objects if o.type == "ARMATURE"]
    mesh = meshes[0]
    orig_tris = sum(len(p.vertices) - 2 for p in mesh.data.polygons)
    print(f"Imported Raju: verts={len(mesh.data.vertices)}, tris={orig_tris}, armatures={len(armatures)}")

    # Swap basecolor to warm Indian village boy palette (1K).
    replace_basecolor(meshes, TEX_DIR / "raju_indian_basecolor_1k.jpg")
    downscale_non_basecolor_images(1024)

    # NOTE: Source mesh contains disconnected seam islands; COLLAPSE decimation tears holes.
    # Preserve full watertight geometry + 24-bone skin weights + walk/run clips with 1K textures.
    print(f"Raju geometry preserved watertight (no decimate): {orig_tris} tris")

    # Verify animations & export GLB (preserve walk & run clips, apply no destructive transforms).
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out = OUT_DIR / "raju_indian_opt.glb"
    bpy.ops.export_scene.gltf(
        filepath=str(out),
        export_format="GLB",
        export_apply=False,
        export_skins=True,
        export_animations=True,
        export_texcoords=True,
        export_normals=True,
        export_image_format="JPEG",
        export_jpeg_quality=86,
        export_draco_mesh_compression_enable=False,
    )
    print(f"Exported {out} ({out.stat().st_size / 1024:.0f} KB)")


def find_stand_islands_and_remove(body_obj: bpy.types.Object) -> int:
    """Remove wooden perch stand vertices cleanly using connected-component inspection."""
    bm = bmesh.new()
    bm.from_mesh(body_obj.data)
    bm.verts.ensure_lookup_table()
    visited = set()
    islands = []
    for v in bm.verts:
        if v.index in visited:
            continue
        stack = [v]
        comp = []
        visited.add(v.index)
        while stack:
            cur = stack.pop()
            comp.append(cur)
            for e in cur.link_edges:
                nb = e.other_vert(cur)
                if nb.index not in visited:
                    visited.add(nb.index)
                    stack.append(nb)
        zs = [(body_obj.matrix_world @ u.co).z for u in comp]
        xs = [(body_obj.matrix_world @ u.co).x for u in comp]
        islands.append((comp, min(zs), max(zs), min(xs), max(xs)))

    print(f"Parrot body connected islands: {len(islands)}")
    for idx, (comp, z0, z1, x0, x1) in enumerate(sorted(islands, key=lambda it: it[1])[:8]):
        print(f"  island[{idx}]: verts={len(comp)}, z=[{z0:.3f},{z1:.3f}], x=[{x0:.3f},{x1:.3f}]")

    to_delete = []
    if len(islands) > 1:
        # Remove low pedestal/perch islands (any island whose top is below 0.275 m).
        for comp, z0, z1, x0, x1 in islands:
            if z1 < 0.275 and z0 < 0.25:
                to_delete.extend(comp)
    if not to_delete:
        # Fallback: remove only the bottom pedestal disk/pole (keep tail at y > 0.035).
        for v in bm.verts:
            wv = body_obj.matrix_world @ v.co
            if wv.z < 0.245 and abs(wv.y) < 0.06 and abs(wv.x) < 0.13:
                to_delete.append(v)

    bmesh.ops.delete(bm, geom=list(set(to_delete)), context="VERTS")

    # Second pass: remove remaining horizontal wooden perch bar using exact tan wood UV color + low-Z bound.
    bm.faces.ensure_lookup_table()
    bm.verts.ensure_lookup_table()
    uv_layer = bm.loops.layers.uv.active
    base_img = None
    for mat in body_obj.data.materials:
        if mat and mat.use_nodes:
            for nd in mat.node_tree.nodes:
                if nd.type == "TEX_IMAGE" and any(lk.to_socket.name == "Base Color" for lk in nd.outputs[0].links):
                    base_img = nd.image
                    break
    bar_faces = []
    if uv_layer and base_img:
        px = list(base_img.pixels)
        iw, ih = base_img.size
        min_z_now = min((body_obj.matrix_world @ v.co).z for v in bm.verts)
        for f in bm.faces:
            cs = [body_obj.matrix_world @ v.co for v in f.verts]
            cz = sum(p.z for p in cs) / len(cs) - min_z_now
            cy = sum(p.y for p in cs) / len(cs)
            if cz < 0.085 and cy < 0.055:
                uvs = [l[uv_layer].uv for l in f.loops]
                u = (sum(q.x for q in uvs) / len(uvs)) % 1.0
                v = (sum(q.y for q in uvs) / len(uvs)) % 1.0
                idx = (int(v * (ih - 1)) * iw + int(u * (iw - 1))) * 4
                r = px[idx] ** (1.0 / 2.2) if px[idx] > 0 else 0.0
                g = px[idx + 1] ** (1.0 / 2.2) if px[idx + 1] > 0 else 0.0
                b = px[idx + 2] ** (1.0 / 2.2) if px[idx + 2] > 0 else 0.0
                # Warm tan perch wood (excludes green tail & white feet).
                if r > 0.72 and g > 0.60 and r > b + 0.12 and (r - g) > 0.04:
                    bar_faces.append(f)
        if bar_faces:
            bmesh.ops.delete(bm, geom=bar_faces, context="FACES")
            loose = [v for v in bm.verts if not v.link_faces]
            if loose:
                bmesh.ops.delete(bm, geom=loose, context="VERTS")

    bm.to_mesh(body_obj.data)
    bm.free()
    body_obj.data.update()
    removed_total = len(set(to_delete)) + len(bar_faces)
    print(f"Removed {len(set(to_delete))} pedestal verts + {len(bar_faces)} horizontal perch bar faces from parrot.")
    return removed_total


def build_parrot() -> None:
    print("\n=== BUILDING parrot_tota_rigged.glb (CC0 1.0) ===")
    reset_scene()
    src = ROOT / "assets" / "v2" / "models" / "cute_parrot_static.glb"
    bpy.ops.import_scene.gltf(filepath=str(src))

    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    body_obj = next(o for o in meshes if "body" in o.name.lower())
    eye_objs = [o for o in meshes if o != body_obj]

    replace_basecolor([body_obj], TEX_DIR / "parrot_tota_basecolor_1k.jpg", mat_substr="body")
    downscale_non_basecolor_images(1024)
    find_stand_islands_and_remove(body_obj)

    # Re-center bird vertically so feet sit near z = 0 after removing stand.
    all_zs = [(m.matrix_world @ v.co).z for m in meshes for v in m.data.vertices]
    min_z = min(all_zs)
    for m in meshes:
        m.location.z -= min_z
    bpy.context.view_layer.update()

    # Compute final bounds.
    zs = [(m.matrix_world @ v.co).z for m in meshes for v in m.data.vertices]
    z_min, z_max = min(zs), max(zs)
    h = z_max - z_min
    print(f"Cleaned Tota bounds z=[{z_min:.3f}, {z_max:.3f}] (height={h:.3f}m)")

    # Build clean 5-bone Armature (Root, Body, Wing_L, Wing_R, Tail).
    arm_data = bpy.data.armatures.new("TotaArmature")
    arm_obj = bpy.data.objects.new("TotaRig", arm_data)
    bpy.context.scene.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")

    eb = arm_data.edit_bones
    b_root = eb.new("Root")
    b_root.head = (0.0, 0.0, 0.0)
    b_root.tail = (0.0, 0.0, 0.08)

    b_body = eb.new("Body")
    b_body.head = (0.0, 0.0, h * 0.42)
    b_body.tail = (0.0, 0.0, h * 0.78)
    b_body.parent = b_root

    b_wl = eb.new("Wing_L")
    b_wl.head = (-0.055, 0.0, h * 0.62)
    b_wl.tail = (-0.175, 0.02, h * 0.42)
    b_wl.parent = b_body

    b_wr = eb.new("Wing_R")
    b_wr.head = (0.055, 0.0, h * 0.62)
    b_wr.tail = (0.175, 0.02, h * 0.42)
    b_wr.parent = b_body

    b_tail = eb.new("Tail")
    b_tail.head = (0.0, 0.04, h * 0.34)
    b_tail.tail = (0.0, 0.11, h * 0.06)
    b_tail.parent = b_body

    bpy.ops.object.mode_set(mode="OBJECT")

    # Assign spatial vertex weights cleanly to body + eyes.
    for m in meshes:
        m.parent = arm_obj
        mod = m.modifiers.new(name="Armature", type="ARMATURE")
        mod.object = arm_obj
        vg_body = m.vertex_groups.new(name="Body")
        vg_wl = m.vertex_groups.new(name="Wing_L")
        vg_wr = m.vertex_groups.new(name="Wing_R")
        vg_tail = m.vertex_groups.new(name="Tail")

        if m in eye_objs:
            vg_body.add([v.index for v in m.data.vertices], 1.0, "REPLACE")
            continue

        for v in m.data.vertices:
            wv = m.matrix_world @ v.co
            ax = abs(wv.x)
            # Wing region: lateral flanks in mid-upper torso.
            if h * 0.36 <= wv.z <= h * 0.76 and ax > 0.055:
                w = min(1.0, (ax - 0.055) / 0.045)
                if wv.x < 0:
                    vg_wl.add([v.index], w, "REPLACE")
                else:
                    vg_wr.add([v.index], w, "REPLACE")
                if w < 1.0:
                    vg_body.add([v.index], 1.0 - w, "REPLACE")
            elif wv.z < h * 0.32 and wv.y > 0.03:
                wt = min(1.0, (h * 0.32 - wv.z) / 0.10)
                vg_tail.add([v.index], wt, "REPLACE")
                if wt < 1.0:
                    vg_body.add([v.index], 1.0 - wt, "REPLACE")
            else:
                vg_body.add([v.index], 1.0, "REPLACE")

    # Create smooth looping 'flap' animation (frames 1–24 @ 24 fps).
    scene = bpy.context.scene
    scene.render.fps = 24
    scene.frame_start = 1
    scene.frame_end = 24
    arm_obj.animation_data_create()
    action = bpy.data.actions.new(name="flap")
    arm_obj.animation_data.action = action

    pb = arm_obj.pose.bones
    for name in ("Body", "Wing_L", "Wing_R", "Tail"):
        pb[name].rotation_mode = "XYZ"

    # Keyframes: neutral -> wing up -> downbeat -> wing up -> neutral loop.
    keys = [
        (1,  0.0,  0.0, 0.0),
        (7,  0.62, 0.025, 0.14),
        (13, -0.52, -0.02, -0.10),
        (19, 0.58, 0.022, 0.12),
        (24, 0.0,  0.0, 0.0),
    ]
    for frame, wing_ang, bob_z, tail_ang in keys:
        pb["Wing_L"].rotation_euler = (0.0, -wing_ang, 0.12 * wing_ang)
        pb["Wing_R"].rotation_euler = (0.0, wing_ang, -0.12 * wing_ang)
        pb["Body"].location = (0.0, 0.0, bob_z)
        pb["Tail"].rotation_euler = (tail_ang, 0.0, 0.0)
        for name in ("Wing_L", "Wing_R", "Tail"):
            pb[name].keyframe_insert(data_path="rotation_euler", frame=frame)
        pb["Body"].keyframe_insert(data_path="location", frame=frame)

    # Set linear/bezier smooth looping via NLA track for glTF export.
    track = arm_obj.animation_data.nla_tracks.new()
    track.name = "flap"
    strip = track.strips.new("flap", 1, action)
    strip.name = "flap"

    out = OUT_DIR / "parrot_tota_rigged.glb"
    bpy.ops.export_scene.gltf(
        filepath=str(out),
        export_format="GLB",
        export_skins=True,
        export_animations=True,
        export_nla_strips=True,
        export_texcoords=True,
        export_normals=True,
        export_image_format="JPEG",
        export_jpeg_quality=88,
    )
    print(f"Exported {out} ({out.stat().st_size / 1024:.0f} KB)")


def main() -> None:
    build_raju()
    build_parrot()
    print("\nALL BLENDER V2 ASSETS BUILT SUCCESSFULLY")


if __name__ == "__main__":
    main()
