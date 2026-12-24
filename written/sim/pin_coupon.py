"""Pin and spring test piece for my finger knuckles.

Why: the finger and palm are drawn round a 3 mm hardened dowel (DIN 6325 m6),
pressed into one part and running in the other. How big a printed hole must be
for each fit in PAHT-CF is not on any page I have read; it depends on the
printer, the nozzle and the orientation. So one small bar is printed first and
a pin is tried in every hole by hand before the fingers are printed.

What it draws (writes pin_coupon.scad):
- Bar A, printed flat: holes with their axis horizontal (along Y). A hole
  lying sideways prints smaller and less round, so it needs its own sizes.
- Bar B, stood up on end: the same holes with their axis vertical (along Z),
  as a pin across a finger printed lying on its side would be.
- On each bar: press holes 2.85 2.90 2.95 3.00 and running holes 3.10 3.15 3.20,
  each 13 mm long (the finger is 13 mm across). Press holes carry 1 to 4
  notches on top, smallest first; running holes 1 to 3 underneath.
- A third block of spring pockets, axis horizontal, for the Gutekunst T-16065 torsion spring
  (wire 0.4, inner 4.0, so outer 4.8; body 3.7 long): three pocket sizes,
  each with a 0.8 mm leg hole, to see which holds the coil without binding.

What the person at the bench reports back, per hole: does a pin go in by hand,
with a vise, or not at all; does it turn freely, stiffly, or not; for the
pockets, does the coil sit and turn its 90 degrees without rubbing.
Nothing here is a measured fit. The sizes are a bracket round my guess
(press 2.95, run 3.15), not an answer.
"""

PIN_D = 3.0            # DIN 6325 m6 nominal; McMaster lists it 0.002..0.008 over
FINGER_W = 13.0        # hole length = finger width, so the fit is the real one
PRESS = [2.85, 2.90, 2.95, 3.00]
RUN = [3.10, 3.15, 3.20]
SPRING_OD = 4.0 + 2 * 0.4   # Di + 2 d, from the Gutekunst page
SPRING_LEN = 3.7            # Lk0 from the same page
POCKETS = [5.0, 5.2, 5.4]   # bore round the coil: +0.2, +0.4, +0.6 mm
POCKET_DEPTH = 4.0          # coil body plus 0.3
LEG_HOLE = 0.8              # leg is 0.4 wire; same hole size as palm v4
PITCH = 7.0                 # hole centre to centre
MIN_WALL = 1.2              # three 0.4 mm lines between any two openings
BAR_H = 8.0                 # bar height across the hole axis
NOTCH = 0.8                 # notch width and depth for the step count


def holes():
    return PRESS + RUN


def marks(i):
    """Notch count and z of the notch cube for hole i."""
    if i < len(PRESS):
        return i + 1, BAR_H - NOTCH
    return i - len(PRESS) + 1, -1


def mark_span(cnt):
    return (2 * cnt - 1) * NOTCH


def check():
    """Return a list of failures; empty means the drawing is consistent."""
    bad = []
    ds = holes()
    for a, b in zip(ds, ds[1:]):
        wall = PITCH - (a + b) / 2
        if wall < MIN_WALL:
            bad.append(f"wall {wall:.2f} between {a} and {b}")
    for i in range(len(ds) - 1):
        (c1, z1), (c2, z2) = marks(i), marks(i + 1)
        if z1 == z2 and PITCH - (mark_span(c1) + mark_span(c2)) / 2 < NOTCH:
            bad.append(f"notches of holes {i} and {i+1} run together")
    edge = (BAR_H - max(ds)) / 2 - NOTCH
    if edge < MIN_WALL:
        bad.append(f"edge wall under notch {edge:.2f}")
    for p in POCKETS:
        if p <= SPRING_OD:
            bad.append(f"pocket {p} not over coil {SPRING_OD}")
        if (PITCH * 1.2 - p) < MIN_WALL:
            bad.append(f"pocket {p} wall")
    if POCKET_DEPTH < SPRING_LEN:
        bad.append("pocket shallower than coil")
    if POCKET_DEPTH > FINGER_W - MIN_WALL:
        bad.append("pocket breaks through")
    if not (min(PRESS) < PIN_D <= max(PRESS)) or min(RUN) <= PIN_D:
        bad.append("brackets do not straddle the pin")
    return bad


def scad():
    n = len(holes())
    bar_l = PITCH * (n + 1)
    out = ["// pin_coupon.scad, written by sim/pin_coupon.py", "$fn=96;"]

    def bar(name, rot, y0):
        s = [f"// {name}", f"translate([0,{y0},0]) difference() {{",
             f"  cube([{bar_l},{FINGER_W},{BAR_H}]);"]
        for i, d in enumerate(holes()):
            x = PITCH * (i + 1)
            s.append(f"  translate([{x},-1,{BAR_H/2}]) rotate([-90,0,0]) "
                     f"cylinder(d={d},h={FINGER_W+2});")
            # press holes: 1..4 notches on top; running holes: 1..3 underneath,
            # so no group of notches is wider than the hole pitch
            cnt, z = marks(i)
            for k in range(cnt):
                nx = x - (cnt - 1) * NOTCH + k * 2 * NOTCH - NOTCH / 2
                s.append(f"  translate([{nx:.2f},-1,{z}]) "
                         f"cube([{NOTCH},{NOTCH+1},{NOTCH+1}]);")
        s.append("}")
        if rot:   # bar B stood on end: hole axes (along Y) turn to Z
            s.insert(1, f"rotate([90,0,0])")
        return s

    out += bar("bar A: hole axis horizontal when printed", False, 0)
    out += bar("bar B: hole axis vertical when printed", True, -FINGER_W - 5)
    # spring pockets on a third block
    pl = PITCH * 1.2 * (len(POCKETS) + 1)
    out += [f"translate([0,{FINGER_W+5},0]) difference() {{",
            f"  cube([{pl},{FINGER_W},{BAR_H}]);"]
    for i, p in enumerate(POCKETS):
        x = PITCH * 1.2 * (i + 1)
        out += [f"  translate([{x},-1,{BAR_H/2}]) rotate([-90,0,0]) "
                f"cylinder(d={PIN_D+0.15},h={FINGER_W+2});",   # 3.15 running bore
                f"  translate([{x},-0.01,{BAR_H/2}]) rotate([-90,0,0]) "
                f"cylinder(d={p},h={POCKET_DEPTH});",
                f"  translate([{x+SPRING_OD/2+0.6},-0.01,{BAR_H/2}]) rotate([-90,0,0]) "
                f"cylinder(d={LEG_HOLE},h={POCKET_DEPTH+3});"]
    out.append("}")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    bad = check()
    ds = holes()
    print("holes mm:", " ".join(f"{d:.2f}" for d in ds), "each", FINGER_W, "long")
    print("thinnest wall between holes %.2f mm" %
          min(PITCH - (a + b) / 2 for a, b in zip(ds, ds[1:])))
    print("wall under notches %.2f mm" % ((BAR_H - max(ds)) / 2 - NOTCH))
    print("spring coil od %.1f, pockets %s, depth %.1f over coil %.1f" %
          (SPRING_OD, POCKETS, POCKET_DEPTH, SPRING_LEN))
    with open("pin_coupon.scad", "w") as f:
        f.write(scad())
    print("FAIL: " + "; ".join(bad) if bad else "all checks pass")
    raise SystemExit(1 if bad else 0)
