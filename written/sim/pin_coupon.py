"""Pin and spring test piece for my finger knuckles, version 2.

Why: the finger and palm are drawn round a 3 mm hardened dowel (DIN 6325 m6),
pressed into one part and running in the other. How big a printed hole must be
for each fit in PAHT-CF is not on any page I have read; it depends on the
printer, the nozzle and the orientation. So small bars are printed first and
a pin is tried in every hole by hand before the fingers are printed.

What changed from version 1, after its review:
- Hole lengths follow the finger. The pin is pressed only in the two cheeks,
  2.5 + 2.4 = 4.9 mm, and runs in the 7.7 mm between them. So press holes go
  through 4.9 mm of plastic and running holes through 7.7 mm, not 13.
- Every body is written standing on z = 0, so none has to be laid down by hand.
  Bar B is turned so it stands on a hole-mouth face and its notches are on the
  top edge, not against the bed.
- The spring pocket is for T-16067 (body 4.7 free, legs at 270 degrees, leaving
  the coil tangentially). The near leg lies in a tangential slot, 0.8 wide,
  running the whole pocket length and open at the mouth, so the coil slides in
  with its leg on. The pocket is shallower than the coil, so the last turn and
  the far leg stand outside, free to be turned 90 degrees by hand.

What the person at the bench reports back, per hole: does a pin go in by hand,
with a vise, or not at all; does it turn freely, stiffly, or not. For each
pocket: does the coil slide in with its near leg in the slot, and does it turn
through 90 degrees, far leg pushed by hand, without rubbing.
Nothing here is a measured fit. The sizes bracket my guess (press 2.95,
run 3.15). It is still not the finger: a pin in one 4.9 mm block is easier
to line up than in two cheeks 7.7 mm apart.
"""

PIN_D = 3.0            # DIN 6325 m6 nominal
PRESS_L = 2.5 + 2.4    # both cheeks of the finger, where the pin is pressed
RUN_L = 7.7            # the tongue between the cheeks, where it turns
PRESS = [2.85, 2.90, 2.95, 3.00]
RUN = [3.10, 3.15, 3.20]
WIRE = 0.4                  # Gutekunst T-16067: d 0.4, Di 4.0, Lk0 4.7
SPRING_OD = 4.0 + 2 * WIRE
SPRING_LEN = 4.7
POCKETS = [5.0, 5.2, 5.4]   # bore round the coil; 5.2 is the finger's
POCKET_DEPTH = SPRING_LEN - WIRE   # last turn and far leg stand outside
LEG_SLOT = 0.8              # 0.4 leg; slot width
LEG_X = SPRING_OD / 2 - WIRE / 2   # a tangential leg's centre off the axis
LEG_SLOT_L = SPRING_LEN + 0.3      # near leg leaves at the far end of the coil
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
        # the slot must open into the pocket, and stay clear of the next pocket
        if LEG_X - LEG_SLOT / 2 >= p / 2:
            bad.append(f"slot misses pocket {p}")
        if P_PITCH - max(POCKETS) / 2 - (LEG_X + LEG_SLOT / 2) < MIN_WALL:
            bad.append("slot too near the next pocket")
    if LEG_SLOT_L > BLOCK_W - MIN_WALL:
        bad.append("leg slot breaks through")
    if not (min(PRESS) < PIN_D <= max(PRESS)) or min(RUN) <= PIN_D:
        bad.append("brackets do not straddle the pin")
    for name, z0 in bodies_z0():
        if abs(z0) > 1e-9:
            bad.append(f"{name} starts at z={z0}, not on the bed")
    return bad


def bodies_z0():
    # Lowest z of each body, worked from how scad() places it. Bar A and the
    # pocket block are cubes from z=0. Bar B is turned by rotate([90,0,0]),
    # which sends y to z, so its lowest z is the lowest y of its sections (0).
    bar_b = min(0.0 for _ in sections())
    return [("bar A", 0.0), ("bar B", bar_b), ("pocket block", 0.0)]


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
    out = ["// pin_coupon.scad, written by sim/pin_coupon.py v2", "$fn=96;"]
    out += bar("bar A: hole axis horizontal, printed flat", False, 0)
    # bar B after the turn spans y from -BAR_H to 0; shift it clear of bar A
    out += bar("bar B: hole axis vertical, stands on a mouth face", True,
               -GAP)
    pl = P_PITCH * (len(POCKETS) + 1)
    y0 = RUN_L + GAP
    out += [f"// pocket block for T-16067, mouths at y={y0}",
            f"translate([0,{y0},0]) difference() {{",
            f"  cube([{pl},{BLOCK_W},{BAR_H}]);"]
    for i, p in enumerate(POCKETS):
        x = P_PITCH * (i + 1)
        zc = BAR_H / 2
        out += [
            f"  translate([{x},-1,{zc}]) rotate([-90,0,0]) "
            f"cylinder(d={PIN_D+0.15},h={BLOCK_W+2});",     # 3.15 running bore
            f"  translate([{x},-0.01,{zc}]) rotate([-90,0,0]) "
            f"cylinder(d={p},h={POCKET_DEPTH});",
            # near leg: tangent to the coil at +x, straight up to the top face,
            # open at the mouth and as long as the coil, so it slides in
            f"  translate([{x+LEG_X-LEG_SLOT/2:.2f},-0.01,{zc}]) "
            f"cube([{LEG_SLOT},{LEG_SLOT_L},{BAR_H}]);"]
        for k in range(i + 1):       # 1..3 notches name the pocket
            out.append(f"  translate([{x-3.2+k*1.6:.2f},{BLOCK_W-NOTCH},"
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
    print("pockets %s deep %.1f for coil %.1f; leg slot %.1f wide at %.1f "
          "off axis, %.1f long; wall to next pocket %.2f" %
          (POCKETS, POCKET_DEPTH, SPRING_LEN, LEG_SLOT, LEG_X, LEG_SLOT_L,
           P_PITCH - max(POCKETS) / 2 - (LEG_X + LEG_SLOT / 2)))
    with open("pin_coupon.scad", "w") as f:
        f.write(scad())
    print("FAIL: " + "; ".join(bad) if bad else "all checks pass")
    raise SystemExit(1 if bad else 0)
