"""Blender: the drawn body packed for the simulation page, light enough for a phone.

    blender -b -P sim_pack.py -- out/instar_body.glb out/meta.json out/instar_shell.obj ../web/src/sim

Writes body.glb and body.json. The glb holds one mesh for every link and kind of surface, named
link__surface, in the pose the body is drawn in: metres, z up, soles on the floor. body.json holds the
joints the page turns them about. Only what shows under the shells is kept, as in render.py.
"""

from __future__ import annotations

import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import bpy
from mathutils import Matrix

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SRC, META, SHELL, OUT = (Path(a).resolve() for a in argv[:4])
RAISE = 0.010          # the shelled body stands this much taller than the parts model, as in render.py
PELVIS_Z = 0.4840      # where the model's pelvis sits over the floor on straight legs

# what each drawn material becomes on the page
SURFACE = {
    "armor": "armor", "armor2": "armor2",
    "graphite": "graphite", "cap": "graphite", "print": "graphite",
    "motor": "blackmetal", "screw": "blackmetal",
    "alu": "metal", "steel": "metal", "bolt": "metal",
    "sole": "rubber", "pad": "rubber",
    "visor": "visor", "lens": "lens", "accent": "accent",
}

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def tag(o):
    p = o
    while p is not None:
        if "__" in p.name:
            return p.name.split(".")[0].split("__")
        p = p.parent
    return None


def shown(t):
    """With the shells on, only what stays in sight is kept from the parts model."""
    if t is None:
        return False
    mat, link, name = t
    if name.endswith(("_plug", "_sock1", "_sock-1")) or "_sock" in name:
        return False
    if mat in ("motor", "cap", "steel"):
        return any(k in name for k in ("ankle_pitch", "waist", "sho_", "elbow"))
    return False


def tris(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


def only(o):
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o


def thin(o, ratio):
    """Flat faces first, which costs a hard-surface part nothing; then a collapse where asked."""
    only(o)
    m = o.modifiers.new("flat", "DECIMATE")
    m.decimate_type, m.angle_limit = "DISSOLVE", math.radians(0.6)
    bpy.ops.object.modifier_apply(modifier=m.name)
    if ratio < 1.0 and tris(o) > 60:
        m = o.modifiers.new("less", "DECIMATE")
        m.decimate_type, m.ratio = "COLLAPSE", ratio
        bpy.ops.object.modifier_apply(modifier=m.name)


def keep(t, n):
    """How much of a part's mesh stays: screws are a few pixels wide, a motor can is a plain cylinder."""
    mat, link, name = t
    if name.endswith("_screws"):
        return 0.14
    if mat in ("motor", "steel"):
        return 0.12
    if mat == "cap" and n > 1500:
        return 0.3
    if mat in ("alu", "bolt"):
        return 0.4
    if mat in ("lens", "pad") or (mat == "graphite" and link.startswith("hand")):
        return 0.5
    return 1.0


bpy.ops.import_scene.gltf(filepath=str(SRC))
cad = [o for o in scene.objects if o.type == "MESH"]
tags = {o: tag(o) for o in cad}
for o in [o for o in cad if not shown(tags[o])]:
    del tags[o]
    bpy.data.objects.remove(o, do_unlink=True)
cad = list(tags)
before = set(scene.objects)
bpy.ops.wm.obj_import(filepath=str(SHELL), forward_axis="Y", up_axis="Z")
shell = [o for o in scene.objects if o not in before and o.type == "MESH"]
for o in shell:
    tags[o] = o.name.split(".")[0].split("__")

# every mesh into the frame the body is drawn in, with nothing above it in the tree
bpy.context.view_layer.update()
for o in cad + shell:
    world = o.matrix_world.copy()
    if o in cad and not tags[o][1].startswith("foot"):
        world = Matrix.Translation((0, 0, RAISE)) @ world
    o.data = o.data.copy()
    o.parent = None
    o.data.transform(world)
    o.matrix_world = Matrix.Identity(4)
bpy.context.view_layer.update()

was = sum(tris(o) for o in tags)
groups = defaultdict(list)
for o, t in tags.items():
    if t[0] not in SURFACE:
        print("no surface for", "__".join(t))
        continue
    thin(o, keep(t, tris(o)))
    groups[(t[1], SURFACE[t[0]])].append(o)

made = []
for (link, surface), objs in sorted(groups.items()):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    o.name = o.data.name = f"{link}__{surface}"
    only(o)
    try:
        bpy.ops.mesh.customdata_custom_splitnormals_clear()
    except Exception:
        pass
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(38))
    o.data.materials.clear()
    made.append(o)

now = sum(tris(o) for o in made)
print(f"packed {len(made)} meshes, {was} triangles down to {now}")
OUT.mkdir(parents=True, exist_ok=True)
bpy.ops.object.select_all(action="DESELECT")
for o in made:
    o.select_set(True)
bpy.ops.export_scene.gltf(
    filepath=str(OUT / "body.glb"), export_format="GLB", use_selection=True, export_yup=False, export_apply=True,
    export_texcoords=False, export_normals=True, export_materials="NONE", export_cameras=False, export_lights=False,
    export_animations=False, export_skins=False, export_morph=False,
    export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=7,
    export_draco_position_quantization=14, export_draco_normal_quantization=10,
)

meta = json.loads(META.read_text())
rods = json.loads((SHELL.parent / "rods.json").read_text()) if (SHELL.parent / "rods.json").exists() else []
doc = {
    "note": "the drawn body for the simulation page: metres, z up, soles on the floor",
    "pelvis": [0.0, 0.0, round(PELVIS_Z + RAISE, 4)],
    "lift": RAISE,
    "joints": [{"name": j["name"], "parent": j["parent"], "child": j["child"], "axis": j["axis"],
                "pos": [round(j["pos"][0], 5), round(j["pos"][1], 5), round(j["pos"][2] + RAISE, 5)]} for j in meta["joints"]],
    "rods": [{"a_link": r["a_link"], "a": [round(v, 5) for v in r["a"]], "b_link": r["b_link"], "b": [round(v, 5) for v in r["b"]], "r": r["r"]} for r in rods],
    "meshes": sorted(o.name for o in made),
    "triangles": now,
}
(OUT / "body.json").write_text(json.dumps(doc, indent=1))
print("wrote", OUT / "body.glb", (OUT / "body.glb").stat().st_size, "bytes")
