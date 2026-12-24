"""Pin and spring test piece for my finger knuckles, version 3.

Why: the finger and palm are drawn round a 3 mm hardened dowel (DIN 6325 m6),
pressed into one part and running in the other. How big a printed hole must be
for each fit in PAHT-CF is not on any page I have read; it depends on the
printer, the nozzle and the orientation. So small bars are printed first and
a pin is tried in every hole by hand before the fingers are printed.

What changed from version 2, after its review:
- Hole lengths follow finger version 5, not version 4. The cheeks are now
  2.0 + 2.0 mm, so press holes go through 4.0 mm. The far part turns on the
  pin only in its tongue, 3.4 mm, because the rest of the 5.2 mm pocket is
  counterbore round the coil, so running holes go through 3.4 mm.
- Each pocket has a leg slot on both sides. Seen from the mouth, a left-hand
  and a right-hand helix put their upward near leg on opposite sides, so a
  slot on one side took one hand only. Which slot the leg drops into tells
  the bench which hand the spring in hand is, L or R as Gutekunst sells it.
  Slots are 0.6 mm wide, as in the finger.
- The coil stands 1.0 mm out of the mouth, not one wire, so the far leg is
  0.6 mm clear of the block's face. Rubbing felt while it turns is then the
  bore, not the face.
- The bodies' lowest points and their footprints are now worked from their
  corners after each turn, not written down, so the bed check can fail.

What the person at the bench reports back, per hole: does a pin go in by hand,
with a vise, or not at all; does it turn freely, stiffly, or not. For each
pocket: which slot the near leg went into (the one at the notched end of the
block's top edge, or the other), and whether the far leg, pushed by hand the
way that winds the coil tighter, goes through 90 degrees without rubbing.
"Tighter" is the way in which the turns close up and grip the pin more; the
other way opens the coil and is not the way a finger loads it. Do not push
past 90 degrees: at the palm knuckle the finger asks for 244 of 305 rated.
Nothing here is a measured fit. The sizes bracket my guess (press 2.95,
run 3.15). It is still not the finger: a pin in one block is easier to line
up than in two cheeks with a tongue between them.
"""

import math

PIN_D = 3.0            # DIN 6325 m6 nominal
PRESS_L = 2.0 + 2.0    # both cheeks of finger v5, where the pin is pressed
RUN_L = 3.4            # the tongue of finger v5, the only place it turns
PRESS = [2.85, 2.90, 2.95, 3.00]
RUN = [3.10, 3.15, 3.20]
WIRE = 0.4                  # Gutekunst T-16067: d 0.4, Di 4.0, Lk0 4.7
SPRING_OD = 4.0 + 2 * WIRE
SPRING_LEN = 4.7
STAND_OUT = 1.0             # coil out of the mouth: far leg 0.6 clear of face
POCKETS = [5.0, 5.2, 5.4]   # bore round the coil; 5.2 is the finger's
POCKET_DEPTH = SPRING_LEN - STAND_OUT
LEG_SLOT = 0.6              # 0.4 leg; as the finger's slots
LEG_X = SPRING_OD / 2 - WIRE / 2   # a tangential leg's centre off the axis
LEG_SLOT_L = SPRING_LEN + 0.3      # near leg leaves at the inner end
BLOCK_W = 13.0              # pocket block, along the coil axis
PITCH = 7.0
P_PITCH = 8.4               # pocket to pocket
MIN_WALL = 1.2              # three 0.4 mm lines
BAR_H = 8.0
NOTCH = 0.8
GAP = 5.0                   # between bodies on the bed


def holes():
    return PRESS + RUN


def hole_x(i):
    # a 7 mm step between press and running sections keeps their faces apart
    return PITCH * (i + 1) + (PITCH if i >= len(PRESS) else 0)


def sections():
    """(x0, x1, length along the hole) for the press and running parts."""
    np_ = len(PRESS)
    xp1 = hole_x(np_ - 1) + PITCH
    return [(0.0, xp1, PRESS_L), (xp1, hole_x(len(holes()) - 1) + PITCH, RUN_L)]


def marks(i):
    """Notch count: press holes 1..4, running holes 1..3."""
    return i + 1 if i < len(PRESS) else i - len(PRESS) + 1


def pocket_len():
    return P_PITCH * (len(POCKETS) + 1)


def rot_x90(p):
    # OpenSCAD rotate([90,0,0]): y' = -z, z' = y
    x, y, z = p
    return (x, -z, y)


def box_corners(x0, y0, z0, dx, dy, dz):
    return [(x0 + a * dx, y0 + b * dy, z0 + c * dz)
            for a in (0, 1) for b in (0, 1) for c in (0, 1)]


def bodies():
    """Bounding box (xmin,xmax,ymin,ymax,zmin,zmax) of each body as placed by
    scad(), worked from the corners of its parts after the same moves."""
    out = []
    for name, upright, y0 in bar_places():
        pts = []
        for x0, x1, L in sections():
            for p in box_corners(x0, 0, 0, x1 - x0, L, BAR_H):
                if upright:
                    p = rot_x90(p)
                pts.append((p[0], p[1] + y0, p[2]))
        out.append((name, bbox(pts)))
    pts = box_corners(0, block_y0(), 0, pocket_len(), BLOCK_W, BAR_H)
    out.append(("pocket block", bbox(pts)))
    return out


def bbox(pts):
    return tuple(f(p[i] for p in pts) for i in range(3) for f in (min, max))


def bar_places():
    # bar B after the turn spans y from -BAR_H to 0; shift it clear of bar A
    return [("bar A", False, 0.0), ("bar B", True, -GAP)]


def block_y0():
    return max(L for _, _, L in sections()) + GAP


def slot_xs():
    """Slot centres, both sides of the axis: one for each helix hand."""
    return (-LEG_X, LEG_X)


def check():
    bad = []
    ds = holes()
    for i in range(len(ds) - 1):
        wall = hole_x(i + 1) - hole_x(i) - (ds[i] + ds[i + 1]) / 2
        if wall < MIN_WALL:
            bad.append(f"wall {wall:.2f} between {ds[i]} and {ds[i+1]}")
        span = (2 * marks(i) - 1 + 2 * marks(i + 1) - 1) * NOTCH / 2
        if hole_x(i + 1) - hole_x(i) - span < NOTCH:
            bad.append(f"notches of holes {i} and {i+1} run together")
    edge = (BAR_H - max(ds)) / 2 - NOTCH
    if edge < MIN_WALL:
        bad.append(f"wall under notch {edge:.2f}")
    for p in POCKETS:
        if p <= SPRING_OD:
            bad.append(f"pocket {p} not over coil {SPRING_OD}")
        if BAR_H / 2 - p / 2 < MIN_WALL:
            bad.append(f"floor under pocket {p}")
        for sx in slot_xs():
            if abs(sx) - LEG_SLOT / 2 >= p / 2:
                bad.append(f"slot misses pocket {p}")
    # wall from one pocket's outer slot to the next pocket's bore and slot
    w = P_PITCH - (LEG_X + LEG_SLOT / 2) - max(max(POCKETS) / 2,
                                                LEG_X + LEG_SLOT / 2)
    if w < MIN_WALL:
        bad.append(f"wall between pockets {w:.2f}")
    if P_PITCH - (LEG_X + LEG_SLOT / 2) < MIN_WALL:
        bad.append("first slot breaks the block's end")
    if LEG_SLOT_L > BLOCK_W - MIN_WALL:
        bad.append("leg slot breaks through")
    if POCKET_DEPTH + WIRE / 2 > SPRING_LEN - WIRE / 2:
        bad.append("far leg not outside the mouth")
    if SPRING_LEN - WIRE - POCKET_DEPTH < 0.5:
        bad.append("far leg too near the block face")
    if not (min(PRESS) < PIN_D <= max(PRESS)) or min(RUN) <= PIN_D:
        bad.append("brackets do not straddle the pin")
    bs = bodies()
    for name, b in bs:
        if abs(b[4]) > 1e-9:
            bad.append(f"{name} starts at z={b[4]:.2f}, not on the bed")
    for i in range(len(bs)):
        for j in range(i + 1, len(bs)):
            a, b = bs[i][1], bs[j][1]
            if a[2] < b[3] and b[2] < a[3] and a[0] < b[1] and b[0] < a[1]:
                bad.append(f"{bs[i][0]} and {bs[j][0]} overlap on the bed")
    return bad


def bar(name, upright, y0):
    """A stepped bar. Holes run along y. upright: stood on its y=0 face."""
    s = [f"// {name}"]
    if upright:
        s.append(f"translate([0,{y0},0]) rotate([90,0,0]) difference() {{")
    else:
        s.append(f"translate([0,{y0},0]) difference() {{")
    s.append("  union() {")
    for x0, x1, L in sections():
        s.append(f"    translate([{x0},0,0]) cube([{x1 - x0},{L},{BAR_H}]);")
    s.append("  }")
    for i, d in enumerate(holes()):
        x = hole_x(i)
        L = PRESS_L if i < len(PRESS) else RUN_L
        s.append(f"  translate([{x},-1,{BAR_H/2}]) rotate([-90,0,0]) "
                 f"cylinder(d={d},h={L+2});")
        cnt = marks(i)
        # flat bar: notches on the top front edge. upright bar: on the edge of
        # the face that is up (y = L), so none is against the bed
        ny = -1 if not upright else L - NOTCH
        for k in range(cnt):
            nx = x - (cnt - 1) * NOTCH + k * 2 * NOTCH - NOTCH / 2
            s.append(f"  translate([{nx:.2f},{ny},{BAR_H-NOTCH}]) "
                     f"cube([{NOTCH},{NOTCH+1},{NOTCH+1}]);")
    s.append("}")
    return s


def scad():
    out = ["// pin_coupon.scad, written by sim/pin_coupon.py v3", "$fn=96;"]
    labels = {"bar A": "bar A: hole axis horizontal, printed flat",
              "bar B": "bar B: hole axis vertical, stands on a mouth face"}
    for name, upright, y0 in bar_places():
        out += bar(labels[name], upright, y0)
    y0 = block_y0()
    out += [f"// pocket block for T-16067, mouths at y={y0}",
            f"translate([0,{y0},0]) difference() {{",
            f"  cube([{pocket_len()},{BLOCK_W},{BAR_H}]);"]
    for i, p in enumerate(POCKETS):
        x = P_PITCH * (i + 1)
        zc = BAR_H / 2
        out += [
            f"  translate([{x},-1,{zc}]) rotate([-90,0,0]) "
            f"cylinder(d={PIN_D+0.15},h={BLOCK_W+2});",     # 3.15 running bore
            f"  translate([{x},-0.01,{zc}]) rotate([-90,0,0]) "
            f"cylinder(d={p},h={POCKET_DEPTH});"]
        # near leg slots: tangent to the coil on each side, straight up to
        # the top face, open at the mouth and as long as the coil
        for sx in slot_xs():
            out.append(f"  translate([{x+sx-LEG_SLOT/2:.2f},-0.01,{zc}]) "
                       f"cube([{LEG_SLOT},{LEG_SLOT_L},{BAR_H}]);")
        for k in range(i + 1):       # 1..3 notches name the pocket, +x end
            out.append(f"  translate([{x+3.0+k*1.6:.2f},{BLOCK_W-NOTCH},"
                       f"{BAR_H-NOTCH}]) cube([{NOTCH},{NOTCH+1},{NOTCH+1}]);")
    out.append("}")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    bad = check()
    ds = holes()
    print("press holes", PRESS, "through", PRESS_L, "mm; running", RUN,
          "through", RUN_L, "mm")
    print("thinnest wall between holes %.2f mm" % min(
        hole_x(i + 1) - hole_x(i) - (ds[i] + ds[i + 1]) / 2
        for i in range(len(ds) - 1)))
    print("pockets %s deep %.1f for coil %.1f (%.1f out); slots %.1f wide at "
          "+-%.1f, %.1f long" % (POCKETS, POCKET_DEPTH, SPRING_LEN, STAND_OUT,
                                 LEG_SLOT, LEG_X, LEG_SLOT_L))
    print("far leg clear of face %.2f mm" % (SPRING_LEN - WIRE - POCKET_DEPTH))
    for name, b in bodies():
        print("%-12s x %.1f..%.1f  y %.1f..%.1f  z %.1f..%.1f" % ((name,) + b))
    with open("pin_coupon.scad", "w") as f:
        f.write(scad())
    print("FAIL: " + "; ".join(bad) if bad else "all checks pass")
    raise SystemExit(1 if bad else 0)
