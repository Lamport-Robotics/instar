"""Blender: pose, materials, light and cameras for the drawing of Instar's body.

    blender -b -P render.py -- out/instar_body.glb out/meta.json out/instar_shell.obj out/render [--final] [--views hero,front] [--pose stand|stride] [--armor bone]
    blender -b -P render.py -- out/instar_body.glb out/meta.json out/instar_shell.obj out/render --armor bone --alive out/alive

Materials go by the first field of each part name (material__link__name), the pose by the second.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SRC, META, SHELL, OUT = Path(argv[0]).resolve(), Path(argv[1]).resolve(), Path(argv[2]).resolve(), Path(argv[3]).resolve()
FINAL = "--final" in argv


def opt(flag, default):
    return argv[argv.index(flag) + 1] if flag in argv else default


VIEWS = opt("--views", "hero").split(",")
POSE = opt("--pose", "stand")
ARMOR = opt("--armor", "black")
BG = opt("--bg", "dark")
BARE = "--bare" in argv          # the parts with no shells, as build.py draws them
OUT.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------- scene
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
try:
    prefs.compute_device_type = "METAL"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = True
    scene.cycles.device = "GPU"
except Exception:
    scene.cycles.device = "CPU"
scene.cycles.samples = 320 if FINAL else 110
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 8
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_depth = "16"

# ---------------------------------------------------------------- import
bpy.ops.import_scene.gltf(filepath=str(SRC))
cad = [o for o in scene.objects if o.type == "MESH"]


def tag(o):
    p = o
    while p is not None:
        if "__" in p.name:
            return p.name.split(".")[0].split("__")
        p = p.parent
    return None


TAGS = {o: tag(o) for o in cad}


def shown(t):
    """With the shells on, only what stays in sight is kept from the parts model."""
    if BARE:
        return True
    if t is None:
        return False
    mat, link, name = t
    if name.endswith(("_plug", "_sock1", "_sock-1")) or "_sock" in name:
        return False
    if mat in ("motor", "cap", "steel"):
        return any(k in name for k in ("ankle_pitch", "waist", "sho_", "elbow"))
    return False


drop = [o for o in cad if not shown(TAGS[o])]
cad = [o for o in cad if shown(TAGS[o])]
TAGS = {o: TAGS[o] for o in cad}
for o in drop:
    bpy.data.objects.remove(o, do_unlink=True)
for o in cad:
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
if hasattr(bpy.ops.object, "shade_smooth_by_angle"):
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(32))
for o in cad:
    o.select_set(False)
shell = []
if not BARE:
    before = set(scene.objects)
    bpy.ops.wm.obj_import(filepath=str(SHELL), forward_axis="Y", up_axis="Z")
    shell = [o for o in scene.objects if o not in before and o.type == "MESH"]
    for o in shell:
        o.select_set(False)
        TAGS[o] = o.name.split(".")[0].split("__")
RAISE = 0.0 if BARE else 0.010
for o in cad:
    if not TAGS[o][1].startswith("foot"):
        o.matrix_world = Matrix.Translation((0, 0, RAISE)) @ o.matrix_world
meshes = cad + shell
print(f"{len(cad)} parts kept, {len(shell)} shell parts")

# ---------------------------------------------------------------- pose
meta = json.loads(META.read_text())
a, k = math.radians(6.0), math.radians(12.5)
L1, L2 = 0.2080, 0.1921


def knee_for(hip_deg, height):
    """Knee angle that puts the ankle `height` below the hip with the thigh at hip_deg."""
    c = (height - L1 * math.cos(math.radians(hip_deg))) / L2
    return math.degrees(math.acos(max(-1.0, min(1.0, c)))) - hip_deg


LH, LK = -21.0, 23.0                                   # leading leg: thigh forward
HT = L1 * math.cos(math.radians(LH)) + L2 * math.cos(math.radians(LH + LK))
TH_ = 5.0                                              # trailing leg: thigh a little back
TK = knee_for(TH_, HT)
D = math.radians
POSES = {
    "rest": {},
    "stand": {
        "hip_pitch_l": -a, "knee_l": k, "ankle_pitch_l": a - k,
        "hip_pitch_r": -a, "knee_r": k, "ankle_pitch_r": a - k,
        "hip_roll_l": D(4.0), "ankle_roll_l": D(-4.0), "hip_roll_r": D(-4.0), "ankle_roll_r": D(4.0),
        "hip_yaw_l": D(6), "hip_yaw_r": D(-6),
        "shoulder_roll_l": D(5), "shoulder_roll_r": D(-5),
        "shoulder_pitch_l": D(-4), "shoulder_pitch_r": D(2),
        "elbow_l": D(-22), "elbow_r": D(-14), "wrist_l": D(-10), "wrist_r": D(8),
        "neck": D(-12), "waist": D(-3),
    },
    "stride": {
        "hip_pitch_l": D(LH), "knee_l": D(LK), "ankle_pitch_l": D(-(LH + LK)),
        "hip_pitch_r": D(TH_), "knee_r": D(TK), "ankle_pitch_r": D(-(TH_ + TK)),
        "hip_roll_l": D(3.0), "ankle_roll_l": D(-3.0), "hip_roll_r": D(-3.0), "ankle_roll_r": D(3.0),
        "hip_yaw_l": D(3), "hip_yaw_r": D(-5),
        "shoulder_roll_l": D(7), "shoulder_roll_r": D(-7),
        "shoulder_pitch_l": D(12), "shoulder_pitch_r": D(-16),
        "elbow_l": D(-24), "elbow_r": D(-38), "wrist_l": D(-8), "wrist_r": D(6),
        "neck": D(-10), "waist": D(-7),
    },
}
ang = POSES[POSE]
M = {"pelvis": Matrix.Identity(4)}
todo = list(meta["joints"])
while todo:
    for j in list(todo):
        if j["parent"] in M:
            p = Vector(j["pos"]) + Vector((0, 0, RAISE))
            R = Matrix.Rotation(ang.get(j["name"], 0.0), 4, Vector(j["axis"]))
            M[j["child"]] = M[j["parent"]] @ Matrix.Translation(p) @ R @ Matrix.Translation(-p)
            todo.remove(j)
for o in meshes:
    t = TAGS[o]
    if t and t[1] in M:
        o.matrix_world = M[t[1]] @ o.matrix_world
bpy.context.view_layer.update()
zmin = min((o.matrix_world @ Vector(c)).z for o in meshes if TAGS[o] and TAGS[o][0] == "sole" for c in o.bound_box)
LIFT = Matrix.Translation((0, 0, -zmin))
for o in meshes:
    o.matrix_world = LIFT @ o.matrix_world
bpy.context.view_layer.update()
top = max((o.matrix_world @ Vector(c)).z for o in meshes for c in o.bound_box)
ROD_OBJS = []
rods_file = SHELL.parent / "rods.json"
if not BARE and rods_file.exists():
    for i, rd in enumerate(json.loads(rods_file.read_text())):
        pa = LIFT @ (M[rd["a_link"]] @ Vector(rd["a"]))
        pb = LIFT @ (M[rd["b_link"]] @ Vector(rd["b"]))
        mid, d = (pa + pb) / 2, pb - pa
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=rd["r"], depth=d.length, location=mid)
        rod = bpy.context.active_object
        rod.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
        rod.name = f"steel__rod__{i}"
        bpy.ops.object.shade_smooth()
        ROD_OBJS.append((rod, "screw"))
        for p in (pa, pb):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=10, radius=rd["r"] * 1.9, location=p)
            ball = bpy.context.active_object
            bpy.ops.object.shade_smooth()
            ROD_OBJS.append((ball, "screw"))
print(f"pose {POSE}: stands {top * 1000:.0f} mm")


# ---------------------------------------------------------------- materials
def principled(name, base, rough, metal=0.0, spec=0.5, coat=0.0, coat_rough=0.12):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*base, 1.0)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Specular IOR Level"].default_value = spec
    if coat:
        b.inputs["Coat Weight"].default_value = coat
        b.inputs["Coat Roughness"].default_value = coat_rough
    return m, b


def grain(m, b, scale, rough_lo, rough_hi, bump=0.0, detail=6.0):
    """Break the roughness up a little, and optionally the surface, so nothing reads as a perfect CG plane."""
    nt = m.node_tree
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale
    nz.inputs["Detail"].default_value = detail
    nz.inputs["Roughness"].default_value = 0.62
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.3
    mr.inputs["From Max"].default_value = 0.7
    mr.inputs["To Min"].default_value = rough_lo
    mr.inputs["To Max"].default_value = rough_hi
    nt.links.new(nz.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], b.inputs["Roughness"])
    if bump:
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = bump
        bp.inputs["Distance"].default_value = 0.0002
        nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def brushed(m, b, rough_lo, rough_hi):
    """Turned metal: fine rings of roughness, stretched along z of the part."""
    nt = m.node_tree
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (40.0, 40.0, 2600.0)
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 1.0
    nz.inputs["Detail"].default_value = 3.0
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.3
    mr.inputs["From Max"].default_value = 0.7
    mr.inputs["To Min"].default_value = rough_lo
    mr.inputs["To Max"].default_value = rough_hi
    nt.links.new(nz.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], b.inputs["Roughness"])
    return m


def carbon():
    """Roll-wrapped tube: a 2x2 twill read from the surface normal and the height."""
    m, b = principled("carbon tube", (0.012, 0.012, 0.013), 0.3, 0.0, 0.6, coat=1.0, coat_rough=0.06)
    nt = m.node_tree
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sx = nt.nodes.new("ShaderNodeSeparateXYZ")
    sp = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Normal"], sx.inputs[0])
    nt.links.new(tc.outputs["Object"], sp.inputs[0])

    def math_(op, x, y=None, v=None):
        n = nt.nodes.new("ShaderNodeMath")
        n.operation = op
        for i, s in enumerate((x, y)):
            if s is None:
                continue
            if isinstance(s, (int, float)):
                n.inputs[i].default_value = s
            else:
                nt.links.new(s, n.inputs[i])
        return n.outputs[0]

    th = math_("ARCTAN2", sx.outputs["Y"], sx.outputs["X"])
    u = math_("MULTIPLY", th, 0.010 / 0.0021)          # arc length over tow width
    v = math_("MULTIPLY", sp.outputs["Z"], 1.0 / 0.0021)
    d1 = math_("FLOOR", math_("ADD", u, v))
    d2 = math_("FLOOR", math_("SUBTRACT", u, v))
    chk = math_("MODULO", math_("ABSOLUTE", math_("ADD", d1, math_("FLOOR", math_("MULTIPLY", d2, 0.5)))), 2.0)
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = 0.22
    mr.inputs["To Max"].default_value = 0.48
    nt.links.new(chk, mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], b.inputs["Roughness"])
    mc = nt.nodes.new("ShaderNodeMapRange")
    mc.inputs["To Min"].default_value = 0.010
    mc.inputs["To Max"].default_value = 0.030
    nt.links.new(chk, mc.inputs["Value"])
    cmb = nt.nodes.new("ShaderNodeCombineColor")
    for i in range(3):
        nt.links.new(mc.outputs["Result"], cmb.inputs[i])
    nt.links.new(cmb.outputs[0], b.inputs["Base Color"])
    return m


ORANGE = (1.0, 0.105, 0.012)   # #ff5a1f in linear light

m_motor, b_ = principled("motor anodised", (0.016, 0.016, 0.018), 0.34, 1.0, 0.5)
brushed(m_motor, b_, 0.26, 0.44)
m_cap, b_ = principled("cap polymer", (0.020, 0.020, 0.022), 0.5, 0.0, 0.4)
grain(m_cap, b_, 900, 0.42, 0.58)
m_steel, b_ = principled("steel machined", (0.56, 0.57, 0.59), 0.24, 1.0, 0.6)
brushed(m_steel, b_, 0.16, 0.34)
m_print, b_ = principled("print paht-cf", (0.024, 0.024, 0.026), 0.6, 0.0, 0.32)
grain(m_print, b_, 2600, 0.50, 0.72, bump=0.35, detail=4.0)
m_sole, b_ = principled("sole rubber", (0.030, 0.030, 0.030), 0.86, 0.0, 0.22)
grain(m_sole, b_, 1500, 0.78, 0.94, bump=0.5)
m_batt, b_ = principled("battery wrap", (0.035, 0.037, 0.042), 0.32, 0.0, 0.5)
grain(m_batt, b_, 60, 0.24, 0.42, bump=0.6, detail=2.0)
m_label, b_ = principled("label", (0.72, 0.71, 0.68), 0.5)
m_strap, b_ = principled("strap", ORANGE, 0.78, 0.0, 0.25)
grain(m_strap, b_, 3000, 0.7, 0.9, bump=0.6)
m_psu, b_ = principled("converter case", (0.05, 0.052, 0.056), 0.42, 1.0, 0.5)
grain(m_psu, b_, 300, 0.34, 0.5)
m_term, b_ = principled("terminal block", (0.018, 0.026, 0.020), 0.45, 0.0, 0.45)
m_pcb, b_ = principled("pcb", (0.006, 0.020, 0.012), 0.35, 0.0, 0.6, coat=0.6)
m_sink, b_ = principled("heatsink", (0.02, 0.02, 0.022), 0.4, 1.0, 0.5)
m_port, b_ = principled("port shell", (0.50, 0.50, 0.50), 0.3, 1.0, 0.5)
m_cam, b_ = principled("camera body", (0.62, 0.63, 0.65), 0.33, 1.0, 0.5)
brushed(m_cam, b_, 0.26, 0.42)
m_glass, b_ = principled("camera glass", (0.004, 0.004, 0.005), 0.04, 0.0, 0.9, coat=1.0, coat_rough=0.02)
m_lens, b_ = principled("lens", (0.012, 0.010, 0.022), 0.02, 0.6, 1.0, coat=1.0, coat_rough=0.02)
m_servo, b_ = principled("servo case", (0.018, 0.018, 0.020), 0.38, 0.0, 0.45)
grain(m_servo, b_, 700, 0.32, 0.46)
m_conn, b_ = principled("plug yellow", (0.78, 0.42, 0.02), 0.42, 0.0, 0.45)
m_ant, b_ = principled("aerial", (0.016, 0.016, 0.017), 0.55, 0.0, 0.35)
m_bolt, b_ = principled("bolt", (0.42, 0.43, 0.45), 0.3, 1.0, 0.6)
m_pad, b_ = principled("grip pad", (0.045, 0.045, 0.045), 0.9, 0.0, 0.2)
m_wire, b_ = principled("cable sleeve", (0.014, 0.014, 0.015), 0.62, 0.0, 0.3)
grain(m_wire, b_, 5000, 0.5, 0.74, bump=0.8)
m_wire_o, b_ = principled("cable silicone", ORANGE, 0.5, 0.0, 0.4)
m_graphite, b_ = principled("graphite body", (0.021, 0.0215, 0.023), 0.54, 0.0, 0.34)
grain(m_graphite, b_, 2400, 0.48, 0.66, bump=0.25, detail=4.0)
ARMORS = {
    "black": ((0.0125, 0.0125, 0.0135), 0.30, (0.050, 0.052, 0.057), 0.44),
    "orange": (ORANGE, 0.40, (0.0125, 0.0125, 0.0135), 0.32),
    "bone": ((0.78, 0.765, 0.715), 0.46, (0.040, 0.041, 0.045), 0.40),
}
c1, r1, c2, r2 = ARMORS[ARMOR]
m_armor, b_ = principled("armour", c1, r1, 0.0, 0.5, coat=0.35, coat_rough=0.18)
grain(m_armor, b_, 420, r1 - 0.05, r1 + 0.07)
m_armor2, b_ = principled("armour second", c2, r2, 0.0, 0.45, coat=0.2, coat_rough=0.25)
grain(m_armor2, b_, 420, r2 - 0.05, r2 + 0.07)
m_alu, b_ = principled("cap blasted", (0.60, 0.61, 0.63), 0.40, 1.0, 0.5)
grain(m_alu, b_, 2600, 0.34, 0.47)
m_accent, b_ = principled("accent paint", ORANGE, 0.42, 0.0, 0.45)
m_screw, b_ = principled("screw black", (0.020, 0.020, 0.022), 0.36, 1.0, 0.5)
m_visor, b_ = principled("visor", (0.004, 0.004, 0.005), 0.07, 0.0, 0.8, coat=1.0, coat_rough=0.03)
MATS = dict(visor=m_visor, graphite=m_graphite, armor=m_armor, armor2=m_armor2, alu=m_alu, accent=m_accent, screw=m_screw, motor=m_motor, cap=m_cap, steel=m_steel, print=m_print, tube=carbon(), sole=m_sole, batt=m_batt, label=m_label,
            strap=m_strap, psu=m_psu, term=m_term, pcb=m_pcb, sink=m_sink, port=m_port, cam=m_cam, glass=m_glass, lens=m_lens,
            servo=m_servo, conn=m_conn, ant=m_ant, bolt=m_bolt, pad=m_pad)
for o in meshes:
    t = TAGS[o]
    o.data.materials.clear()
    o.data.materials.append(MATS.get(t[0] if t else "print", m_print))
for o, mk in ROD_OBJS:
    o.data.materials.append(MATS[mk])
    meshes.append(o)


# ---------------------------------------------------------------- studio: a round cove, key, rims
import bmesh  # noqa: E402

bm = bmesh.new()
FLAT, R0 = 4.2, 1.6
prof = [(0.0, 0.0), (FLAT, 0.0)]
for i in range(1, 13):
    t = math.radians(90 * i / 12)
    prof.append((FLAT + R0 * math.sin(t), R0 - R0 * math.cos(t)))
prof.append((FLAT + R0, 6.0))
SEG = 96
rings = []
for r_, z_ in prof:
    if r_ == 0.0:
        rings.append([bm.verts.new((0, 0, z_))])
    else:
        rings.append([bm.verts.new((r_ * math.cos(2 * math.pi * i / SEG), r_ * math.sin(2 * math.pi * i / SEG), z_)) for i in range(SEG)])
for ra, rb in zip(rings, rings[1:]):
    for i in range(SEG):
        j = (i + 1) % SEG
        if len(ra) == 1:
            bm.faces.new((ra[0], rb[i], rb[j]))
        else:
            bm.faces.new((ra[i], rb[i], rb[j], ra[j]))
me = bpy.data.meshes.new("cove")
bm.to_mesh(me)
bm.free()
for p in me.polygons:
    p.use_smooth = True
cove = bpy.data.objects.new("cove", me)
scene.collection.objects.link(cove)
COVES = {"dark": ((0.020, 0.020, 0.022), 0.6), "grey": ((0.105, 0.108, 0.115), 0.62), "orange": ((0.90, 0.115, 0.016), 0.7)}
m_cove, b_ = principled("cove", COVES[BG][0], COVES[BG][1], 0.0, 0.25)
cove.data.materials.append(m_cove)

world = bpy.data.worlds.new("world")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.002, 0.002, 0.0025, 1.0)


def area(name, loc, target, energy, size, size_y=None, color=(1, 1, 1), spread=None):
    d = bpy.data.lights.new(name, "AREA")
    d.energy, d.shape, d.size = energy, "RECTANGLE", size
    d.size_y = size_y or size
    d.color = color
    if spread is not None:
        d.spread = spread
    o = bpy.data.objects.new(name, d)
    scene.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


subject = bpy.data.collections.new("subject")
scene.collection.children.link(subject)
for o in meshes:
    subject.objects.link(o)


def only_body(light):
    try:
        light.light_linking.receiver_collection = subject
    except Exception as exc:
        print("no light linking:", exc)
    return light


C0 = (0.0, 0.0, 0.50)
WARM, COOL = (1.0, 0.96, 0.91), (0.90, 0.95, 1.0)
E = float(opt("--light", "1.0"))
area("key", (1.55, -2.05, 1.95), C0, 95 * E, 1.3, 1.9, WARM)
only_body(area("fill", (2.3, 1.5, 1.45), C0, 9 * E, 1.3, 1.3, COOL))
only_body(area("rim_l", (-1.55, 1.75, 1.35), (0, 0, 0.55), 130 * E, 0.30, 1.8, (1.0, 0.98, 0.96), spread=math.radians(100)))
only_body(area("rim_r", (-1.75, -1.25, 1.45), (0, 0, 0.55), 100 * E, 0.30, 1.8, COOL, spread=math.radians(100)))
only_body(area("top", (-0.2, 0.0, 2.5), (0, 0, 0.6), 34 * E, 1.0, 1.0))
if BG == "dark":
    area("wash", (-2.2, 0.9, 0.4), (-5.6, 2.6, 1.6), 30 * E, 2.4, 0.8, (1.0, 0.36, 0.12))
elif BG == "grey":
    area("wash", (-2.2, 0.9, 0.4), (-5.6, 2.6, 1.6), 70 * E, 2.6, 0.9)
else:
    area("wash", (-0.2, 0.0, 2.9), (-2.6, 0.0, 0.6), 420 * E, 3.0, 2.0)
    area("wash2", (1.2, 0.0, 3.0), (0.6, 0.0, 0.0), 120 * E, 3.0, 3.0)
scene.view_settings.exposure = float(opt("--exposure", "0.0"))

# ---------------------------------------------------------------- cameras
SHOTS = {
    #        location               target              lens  fstop  portrait  ortho
    "hero": ((3.0, -1.75, 0.66), (0.0, 0.0, 0.475), 100, 8.0, True, None),
    "hero2": ((2.6, 2.3, 0.62), (0.0, 0.0, 0.455), 100, 8.0, True, None),
    "back": ((-2.7, -2.0, 0.85), (0.0, 0.0, 0.455), 100, 8.0, True, None),
    "front": ((3.0, 0.0, 0.47), (0.0, 0.0, 0.47), 50, None, True, 1.08),
    "side": ((0.0, -3.0, 0.47), (0.0, 0.0, 0.47), 50, None, True, 1.08),
    "rear": ((-3.0, 0.0, 0.47), (0.0, 0.0, 0.47), 50, None, True, 1.08),
    "hips": ((1.00, -0.66, 0.60), (0.02, -0.02, 0.44), 85, 5.6, False, None),
    "chest": ((1.00, -0.58, 0.95), (0.0, 0.0, 0.79), 85, 5.6, False, None),
    "foot": ((0.86, -0.66, 0.22), (0.04, -0.03, 0.09), 85, 5.6, False, None),
    "hand": ((0.72, -0.98, 0.43), (0.05, -0.215, 0.345), 85, 5.6, False, None),
    "legs": ((1.9, -1.25, 0.40), (0.02, 0.0, 0.27), 100, 8.0, True, None),
    # tall frames for a phone screen, with room under the feet
    "v_hero": ((3.0, -1.75, 0.66), (0.0, 0.0, 0.39), 92, 8.0, True, None),
    "v_head": ((2.6, 0.0, 0.84), (0.0, 0.0, 0.775), 180, 5.6, True, None),
    "v_legs": ((1.9, -1.25, 0.16), (0.02, 0.0, 0.25), 90, 8.0, True, None),
}


def shoot(name, suffix=""):
    loc, tgt, lens, fstop, portrait, ortho = SHOTS[name]
    cd = bpy.data.cameras.new(name)
    cam = bpy.data.objects.new(name, cd)
    scene.collection.objects.link(cam)
    cam.location = loc
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    if ortho:
        cd.type = "ORTHO"
        cd.ortho_scale = ortho
    else:
        cd.lens = lens
        cd.sensor_width = 36
        if fstop:
            cd.dof.use_dof = True
            cd.dof.focus_distance = (Vector(tgt) - Vector(loc)).length
            cd.dof.aperture_fstop = fstop
    cd.clip_start, cd.clip_end = 0.05, 60
    if portrait:
        scene.render.resolution_x, scene.render.resolution_y = (2000, 2500) if FINAL else (1120, 1400)
    else:
        scene.render.resolution_x, scene.render.resolution_y = (2400, 1600) if FINAL else (1500, 1000)
    if "--size" in argv:
        scene.render.resolution_x, scene.render.resolution_y = [int(v) for v in opt("--size", "").split("x")]
    scene.camera = cam
    if "--alpha" in argv:      # the body alone, with nothing behind it
        scene.render.film_transparent = True
        scene.render.image_settings.color_mode = "RGBA"
        cove.visible_camera = False
    scene.render.filepath = str(OUT / f"{name}{suffix}{'' if FINAL else '_p'}.png")
    bpy.ops.render.render(write_still=True)
    print("wrote", scene.render.filepath)


def lights_out():
    """Nothing lit but what the body lights itself: its lenses and its orange marks."""
    for o in scene.objects:
        if o.type == "LIGHT":
            o.hide_render = True
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.0
    scene.view_settings.view_transform, scene.view_settings.look = "Standard", "None"
    glow = float(opt("--glow", "1.25"))
    lit, b_lit = principled("lens lit", (0.02, 0.004, 0.001), 0.3)
    b_lit.inputs["Emission Color"].default_value = (*ORANGE, 1.0)
    b_lit.inputs["Emission Strength"].default_value = glow
    tip, b_tip = principled("tip lit", ORANGE, 0.42)
    b_tip.inputs["Emission Color"].default_value = (*ORANGE, 1.0)
    b_tip.inputs["Emission Strength"].default_value = glow * 0.8
    b_visor = m_visor.node_tree.nodes["Principled BSDF"]
    b_visor.inputs["Emission Color"].default_value = (*ORANGE, 1.0)
    b_visor.inputs["Emission Strength"].default_value = glow * 0.006
    for o in list(TAGS):
        if o.type != "MESH":
            continue
        if TAGS[o][0] == "lens":
            o.data.materials.clear()
            o.data.materials.append(lit)
        elif TAGS[o][0] == "accent":
            o.data.materials.clear()
            o.data.materials.append(tip)
    scene.cycles.samples = 260


# ---------------------------------------------------------------- alive: the head turning, for the home page
ALIVE = opt("--alive", None)


def alive(out):
    """The body from the front with its head at every angle of a sweep, cut to the part of the picture that changes,
    and the same sweep again with nothing lit but its own lenses. The page puts them together."""
    from bpy_extras.object_utils import world_to_camera_view

    out.mkdir(parents=True, exist_ok=True)
    W, H = [int(v) for v in opt("--size", "1440x1800").split("x")]
    STEP, HALF = float(opt("--step", "2.5")), int(opt("--half", "21"))
    only = [int(v) for v in opt("--only", "").split(",") if v]
    loc, tgt = Vector((2.467, -1.098, 0.80)), Vector((0.0, -0.005, 0.665))
    cd = bpy.data.cameras.new("home")
    cam = bpy.data.objects.new("home", cd)
    scene.collection.objects.link(cam)
    cam.location = loc
    cam.rotation_euler = (tgt - loc).to_track_quat("-Z", "Y").to_euler()
    cd.lens, cd.sensor_width = 135, 36
    cd.clip_start, cd.clip_end = 0.05, 60
    scene.camera = cam
    scene.render.resolution_x, scene.render.resolution_y = W, H
    scene.render.image_settings.color_mode = "RGBA"
    cove.visible_camera = False
    head = [o for o in meshes if TAGS.get(o) and TAGS[o][1] == "head"]
    rest = {o: o.matrix_world.copy() for o in head}
    pivot = LIFT @ M["torso"] @ Matrix.Translation(Vector(next(j for j in meta["joints"] if j["name"] == "neck")["pos"]))
    a0 = ang.get("neck", 0.0)
    look = math.degrees(math.atan2(loc.y, loc.x) - ang.get("waist", 0.0))   # the neck angle that faces the camera
    yaws = [look + STEP * i for i in range(-HALF, HALF + 1)]

    def turn(deg):
        d = pivot @ Matrix.Rotation(math.radians(deg) - a0, 4, "Z") @ pivot.inverted()
        for o in head:
            o.matrix_world = d @ rest[o]
        bpy.context.view_layer.update()

    xs, ys = [], []
    for y in yaws:
        turn(y)
        for o in head:
            for c in o.bound_box:
                v = world_to_camera_view(scene, cam, o.matrix_world @ Vector(c))
                xs.append(v.x)
                ys.append(v.y)
    w_, h_ = max(xs) - min(xs), max(ys) - min(ys)
    x0 = max(0, int((min(xs) - 0.16 * w_) * W) // 2 * 2)
    x1 = min(W, -(-int((max(xs) + 0.16 * w_) * W) // 2) * 2)
    y1 = min(H, -(-int((max(ys) + 0.04 * h_) * H) // 2) * 2)      # counted from the bottom, as Blender does
    y0 = max(0, int((min(ys) - 0.62 * h_) * H) // 2 * 2)
    mid = world_to_camera_view(scene, cam, pivot @ Vector((0, 0, 0.068)))
    info = {"w": W, "h": H, "cut": {"x": x0, "y": H - y1, "w": x1 - x0, "h": y1 - y0}, "step": STEP, "frames": len(yaws),
            "front": HALF, "head": {"x": round(mid.x * W, 1), "y": round((1 - mid.y) * H, 1)}}
    (out / "alive.json").write_text(json.dumps(info))
    print("alive:", info)

    def cut(on):
        scene.render.use_border = scene.render.use_crop_to_border = on
        scene.render.border_min_x, scene.render.border_max_x = x0 / W, x1 / W
        scene.render.border_min_y, scene.render.border_max_y = y0 / H, y1 / H

    def render(name):
        scene.render.filepath = str(out / name)
        bpy.ops.render.render(write_still=True)

    # 1. the body with the head out of sight, still casting its shadow
    scene.render.film_transparent = True
    if not only:
        turn(look)
        for o in head:
            o.visible_camera = False
        cut(False)
        scene.cycles.samples = 220
        render("base.png")
        for o in head:
            o.visible_camera = True
    # 2. the head at each angle
    cut(True)
    scene.cycles.samples = 130
    for i, y in enumerate(yaws):
        if only and i not in only:
            continue
        turn(y)
        render(f"h{i:02d}.png")
    # 3. the same with the studio dark and the lenses lit
    for o in scene.objects:
        if o.type == "LIGHT":
            o.hide_render = True
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.0
    scene.render.film_transparent = False
    scene.render.image_settings.color_mode = "RGB"
    scene.view_settings.view_transform, scene.view_settings.look = "Standard", "None"   # the orange stays orange
    glow = float(opt("--glow", "1.25"))
    lit, b_lit = principled("lens lit", (0.02, 0.004, 0.001), 0.3)
    b_lit.inputs["Emission Color"].default_value = (*ORANGE, 1.0)
    b_lit.inputs["Emission Strength"].default_value = glow
    tip, b_tip = principled("tip lit", ORANGE, 0.42)
    b_tip.inputs["Emission Color"].default_value = (*ORANGE, 1.0)
    b_tip.inputs["Emission Strength"].default_value = glow * 0.8
    b_visor = m_visor.node_tree.nodes["Principled BSDF"]          # the band itself glows a little from behind
    b_visor.inputs["Emission Color"].default_value = (*ORANGE, 1.0)
    b_visor.inputs["Emission Strength"].default_value = glow * 0.006
    for o in head:
        if TAGS[o][0] == "lens":
            o.data.materials.clear()
            o.data.materials.append(lit)
        elif TAGS[o][0] == "accent":
            o.data.materials.clear()
            o.data.materials.append(tip)
    scene.cycles.samples = 260
    for i, y in enumerate(yaws):
        if only and i not in only:
            continue
        turn(y)
        render(f"g{i:02d}.png")


# ---------------------------------------------------------------- moves: the camera travelling, one picture per frame
MOVES = {
    #          seconds  from and to: (degrees round from the front, distance, height, height looked at, lens)
    "m_hero": (4.75, (36.0, 3.88, 0.68, 0.39, 92), (26.0, 3.18, 0.63, 0.42, 92)),
    "m_legs": (3.25, (41.0, 2.35, 0.15, 0.25, 90), (27.0, 2.15, 0.20, 0.26, 90)),
    "m_wake": (6.25, (33.0, 3.62, 0.67, 0.39, 92), (15.0, 3.05, 0.60, 0.42, 92)),
    "m_feet": (2.00, (38.0, 2.30, 0.16, 0.25, 90), (30.0, 2.20, 0.19, 0.26, 90)),
}


def move(name, first=None, tail=""):
    seconds, a, b = MOVES[name]
    n = int(round(seconds * 24))
    cd = bpy.data.cameras.new(name + tail)
    cam = bpy.data.objects.new(name + tail, cd)
    scene.collection.objects.link(cam)
    cd.sensor_width = 36
    cd.clip_start, cd.clip_end = 0.05, 60
    cd.dof.use_dof = True
    cd.dof.aperture_fstop = 8.0
    scene.camera = cam
    scene.render.resolution_x, scene.render.resolution_y = 1080, 1920
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 96
    scene.render.use_persistent_data = True
    scene.cycles.samples = int(opt("--samples", "64"))
    frames = range(n if first is None else first)
    if "--ends" in argv:
        frames = (0, n - 1)
    for i in frames:
        u = i / (n - 1)
        az, dist, h, tz, lens = (a[k] + (b[k] - a[k]) * u for k in range(5))
        loc = Vector((dist * math.cos(math.radians(az)), -dist * math.sin(math.radians(az)), h))
        tgt = Vector((0.0, 0.0, tz))
        cam.location = loc
        cam.rotation_euler = (tgt - loc).to_track_quat("-Z", "Y").to_euler()
        cd.lens = lens
        cd.dof.focus_distance = (tgt - loc).length
        scene.render.filepath = str(OUT / (name + tail) / f"{i + 1:04d}.jpg")
        bpy.ops.render.render(write_still=True)
    print("moved", name + tail, len(frames))


if ALIVE:
    alive(Path(ALIVE).resolve())
elif "--move" in argv:
    for m in opt("--move", "").split(","):
        move(m)
    if "--lit-move" in argv:      # the opening frames of a move again in the dark
        lights_out()
        for spec in opt("--lit-move", "").split(","):
            m, k = spec.split(":")
            move(m, int(k), "_lit")
else:
    for v in VIEWS:
        shoot(v)
    if "--lit" in argv:        # the same frames again in the dark
        lights_out()
        for v in opt("--lit", "").split(","):
            shoot(v, "_lit")
