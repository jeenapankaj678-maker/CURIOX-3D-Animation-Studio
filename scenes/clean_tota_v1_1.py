#!/usr/bin/env python3
"""Remove remaining dark/olive perch-bar crumbs below Tota claws, preserving rig and original GLB."""
import bpy, bmesh, numpy as np
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "assets/v2/optimized/parrot_tota_rigged.glb"
DST = ROOT / "assets/v2/optimized/parrot_tota_rigged_v1_1.glb"

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(SRC))

# Check if any stray green/dark/brown perch crumbs live below z=0.05 (y in [0, 0.048])
obj = bpy.data.objects["cute-parrot_body"]
me = obj.data
img = [n.image for n in me.materials[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image and "basecolor" in n.image.name.lower()][0]
w, h = img.size
px = np.array(img.pixels[:], dtype=np.float32).reshape((h, w, 4))
uv_layer = me.uv_layers.active.data

to_delete = []
kept_claws = 0
kept_tail = 0
for p in me.polygons:
    cs = [obj.matrix_world @ me.vertices[vi].co for vi in p.vertices]
    zavg = sum(c.z for c in cs) / len(cs)
    yavg = sum(c.y for c in cs) / len(cs)
    if zavg < 0.052:
        us = [uv_layer[li].uv[0] for li in p.loop_indices]
        vs = [uv_layer[li].uv[1] for li in p.loop_indices]
        u = int(np.clip(sum(us)/len(us), 0, 1) * (w - 1))
        v = int(np.clip(sum(vs)/len(vs), 0, 1) * (h - 1))
        r, g, b = px[v, u, :3]
        # Bright parrot green tail (yavg > 0.045 or very vivid green)
        is_bright_green = (g > r + 0.25 and g > b + 0.25 and g > 0.62)
        # Light grey/white claws
        is_claw = (r > 0.55 and g > 0.52 and b > 0.48 and abs(r - g) < 0.14)
        # Check for perch remnants: olive/brown/dark faces right under claws (y < 0.048)
        if not is_bright_green and not is_claw:
            to_delete.append(p.index)
            print(f"  DEL face #{p.index}: z={zavg:.4f} y={yavg:.4f} rgb=({r:.2f},{g:.2f},{b:.2f})")
        elif is_claw:
            kept_claws += 1
        elif is_bright_green:
            kept_tail += 1

print(f"Deleting {len(to_delete)} perch-crumb faces (kept {kept_claws} claw faces, {kept_tail} tail faces in z<0.052)")
if to_delete:
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    del_faces = [bm.faces[i] for i in to_delete]
    bmesh.ops.delete(bm, geom=del_faces, context="FACES")
    # Remove orphaned verts
    orphan = [v for v in bm.verts if not v.link_faces]
    if orphan:
        bmesh.ops.delete(bm, geom=orphan, context="VERTS")
    bm.to_mesh(me)
    bm.free()
    me.update()

bpy.ops.export_scene.gltf(
    filepath=str(DST),
    export_format="GLB",
    export_animations=True,
    export_skins=True,
    export_yup=True,
)
print(f"EXPORTED {DST} ({DST.stat().st_size} bytes)")
