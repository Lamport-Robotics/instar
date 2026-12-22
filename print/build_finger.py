"""Instar's finger and spool, from the .scad its own programs wrote, to files a print shop can use.

    python written/sim/finger_print.py && python written/sim/spool_print.py     # they write the two .scad files
    python print/build_finger.py . print/finger-v3                             # needs cadquery

Checks the shapes as solids before writing anything: sizes, that neighbours do not touch when straight
and through the curl, and where the backward stop bites.
"""
import json
import math
import sys
from pathlib import Path

import cadquery as cq

sys.path.insert(0, str(Path(__file__).parent))
from scad2cq import load  # noqa: E402

SRC, OUT = Path(sys.argv[1]), Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)
NAMES = ["proximal", "middle", "distal"]
PINS = [27.0, 45.0]          # x of the two knuckle pins between segments; z = 5.5
Z_PIN = 5.5

seg = load(SRC / "finger_index.scad")
spool = load(SRC / "spool.scad")[0]
assert len(seg) == 3, len(seg)
rep = {"segments": {}, "checks": {}}


def box(s):
    b = s.BoundingBox()
    return [round(b.xlen, 2), round(b.ylen, 2), round(b.zlen, 2)]


for n, s in zip(NAMES, seg):
    assert s.isValid(), n
    rep["segments"][n] = {"size_mm": box(s), "volume_mm3": round(s.Volume(), 1), "solids": len(s.Solids())}
rep["spool"] = {"size_mm": box(spool), "volume_mm3": round(spool.Volume(), 1), "solids": len(spool.Solids())}


def curled(angles):
    """The three segments with each knuckle curled toward the palm by the given degrees."""
    out = [seg[0]]
    s1 = seg[1].rotate(cq.Vector(PINS[0], 0, Z_PIN), cq.Vector(PINS[0], 1, Z_PIN), angles[0])
    s2 = seg[2].rotate(cq.Vector(PINS[1], 0, Z_PIN), cq.Vector(PINS[1], 1, Z_PIN), angles[1])
    s2 = s2.rotate(cq.Vector(PINS[0], 0, Z_PIN), cq.Vector(PINS[0], 1, Z_PIN), angles[0])
    return out + [s1, s2]


def touching(parts):
    worst = 0.0
    for a, b in ((0, 1), (1, 2), (0, 2)):
        v = parts[a].intersect(parts[b]).Volume()
        worst = max(worst, v)
    return worst


# which way is toward the palm: the palm face is z = 0, so a curled tip must drop below the straight one
sign = 1.0
tip0 = curled((0, 0))[2].Center().z
if curled((20, 0))[2].Center().z > tip0:
    sign = -1.0
rep["checks"]["curl_sign"] = sign
rep["checks"]["straight_overlap_mm3"] = round(touching(curled((0, 0))), 4)
worst, at = 0.0, None
for a in range(0, 91, 5):
    for b in (0, 45, 90):
        v = touching(curled((sign * a, sign * b)))
        if v > worst:
            worst, at = v, (a, b)
rep["checks"]["curl_0_90_worst_overlap_mm3"] = round(worst, 4)
rep["checks"]["curl_worst_at_deg"] = at
stop = None
for tenth in range(0, 150):
    if touching(curled((-sign * tenth / 10, 0))) > 0.01:
        stop = tenth / 10
        break
rep["checks"]["backward_stop_deg"] = stop

# ---- files
asm = cq.Assembly()
for n, s in zip(NAMES, seg):
    asm.add(s, name=n)
straight = cq.Compound.makeCompound(seg)
cq.exporters.export(cq.Workplane(obj=straight), str(OUT / "finger_assembled_straight.step"))
fist = cq.Compound.makeCompound(curled((sign * 70, sign * 60)))
cq.exporters.export(cq.Workplane(obj=fist), str(OUT / "finger_assembled_curled.step"))

flat = []
for n, s in zip(NAMES, seg):
    b = s.BoundingBox()
    p = s.moved(cq.Location(cq.Vector(-b.xmin, -b.ymin, -b.zmin)))      # palm face on the bed
    cq.exporters.export(cq.Workplane(obj=p), str(OUT / f"finger_{n}.stl"), tolerance=0.01, angularTolerance=0.1)
    cq.exporters.export(cq.Workplane(obj=p), str(OUT / f"finger_{n}.step"))
    flat.append(p)
b = spool.BoundingBox()
sp = spool.rotate(cq.Vector(0, 0, 0), cq.Vector(1, 0, 0), 180)           # flat top flange on the bed, hub up
b = sp.BoundingBox()
sp = sp.moved(cq.Location(cq.Vector(-b.xmin, -b.ymin, -b.zmin)))
cq.exporters.export(cq.Workplane(obj=sp), str(OUT / "spool.stl"), tolerance=0.005, angularTolerance=0.05)
cq.exporters.export(cq.Workplane(obj=sp), str(OUT / "spool.step"))

# one plate: three fingers and three spools
plate, y = [], 0.0
for k in range(3):
    x = 0.0
    for p in flat:
        plate.append(p.moved(cq.Location(cq.Vector(x, y, 0))))
        x += p.BoundingBox().xlen + 6
    plate.append(sp.moved(cq.Location(cq.Vector(x, y + 1, 0))))
    y += 13 + 7
pl = cq.Compound.makeCompound(plate)
cq.exporters.export(cq.Workplane(obj=pl), str(OUT / "plate_3_fingers_3_spools.stl"), tolerance=0.01, angularTolerance=0.1)
rep["plate_mm"] = box(pl)
vol = sum(s.Volume() for s in seg)
rep["one_finger_cm3"] = round(vol / 1000, 2)
rep["one_finger_g_petg"] = round(vol / 1000 * 1.27, 1)
rep["one_finger_g_pa_cf"] = round(vol / 1000 * 1.2, 1)
(OUT / "check.json").write_text(json.dumps(rep, indent=1))
print(json.dumps(rep, indent=1))
