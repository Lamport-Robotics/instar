"""Index finger for printing, as OpenSCAD text. Version 4.

Writes finger_index.scad: three segments (27, 18, 15 mm), 13 mm wide,
11 mm thick. Each segment has a base part (tongue plus spring boss) that
sits in the fork of the segment before it. Palm side is z=0.

What changed from v3, and why (review of v3 by Lamport, 23 Dec):
1. Tendon. In v3 both line mouths sat behind the pin, so the path shrank
   only for the first ~8 degrees and a pulled line could not close the
   finger. Now the line runs in a groove OPEN TO THE PALM FACE from the rear
   of each base part to FAR_MOUTH_X = 4.0 mm ahead of the pin, then in a
   closed bore. The near mouth stays where the bore opens into the fork
   slot, 5.8 mm behind the next pin. path_check() follows the line from 0
   to 90 degrees, as finger_path.py v1 does: 7.45 mm per knuckle, lever
   3.5 / 5.0 / 4.65 mm at 0 / 45 / 90 degrees.
2. The thin plastic under the bore at the tongue round (down to 0 mm) is
   gone, because that stretch is now the open groove.
3. The elastic channel on the back is gone. Each knuckle gets a torsion
   spring (Gutekunst T-16065L, or T-16065R on the other hand) on the pin,
   in a pocket beside the tongue. One leg sits in a slot in the fork wall of
   the near segment, the other in a slot in the base of the far segment set
   at the angle that gives the preload from finger_params.py v4.
4. Pin: 3 mm steel dowel, not 1.75 mm filament.

Across the knuckle (13 mm): cheek A 2.5, gap 0.2, tongue 3.5 (tendon in
its middle), spring boss 4.2 with the coil counterbore, gap 0.2, cheek B
2.4. Cheeks drop from 4.0 to 2.4-2.5 mm; the steel pin carries the load.

OPEN, not guessed away:
- LEG_SIDE: which side of the pin each straight leg leaves the coil, seen
  along the pin. The spring page gives the leg length and free angle but I
  have no drawing that settles it for the slots. Check against a real
  spring and flip LEG_SIDE before printing.
- Which way the free 90 degrees opens. I take the far leg at 90 degrees
  (pointing up the back) when free, the near leg pointing back along the
  finger; curling must wind the spring. Confirm with the real spring.
- Hole sizes for the dowel (press in cheeks, running in the base part) are
  guesses for PAHT-CF; print a test coupon first.
- The palm knuckle (preload 118 deg) gets its far-leg slot in the proximal
  segment here; its near leg is in the palm, which palm_print.py draws.
All sizes in mm. Nothing has been printed.
Run: python3 finger_print.py   (Python 3.8+, no packages)
"""
import math

SEGMENTS = [27.0, 18.0, 15.0]   # proximal, middle, distal (index finger)
WIDTH = 13.0
THICK = 11.0                    # my choice, not measured
R = THICK / 2                   # pin at mid-thickness
CLR = 0.3                       # sliding clearance at the stop face (guess)

# across the knuckle, y from 0 (cheek A side)
CHEEK_A = 2.5
GAP = 0.2
TONGUE_W = 3.5
POCKET_W = 4.2
CHEEK_B = WIDTH - CHEEK_A - 2 * GAP - TONGUE_W - POCKET_W   # 2.4
Y0 = CHEEK_A + GAP                    # base part starts
Y_TONGUE_END = Y0 + TONGUE_W          # tendon plane ends, spring plane starts
Y1 = WIDTH - CHEEK_B - GAP            # base part ends
TENDON_Y = Y0 + TONGUE_W / 2          # tendon runs in the middle of the tongue

PIN_D = 3.0                     # steel dowel
PIN_HOLE_PRESS = 2.95           # in the cheeks (guess, test coupon first)
PIN_HOLE_RUN = 3.15             # in the base part, turns on the pin (guess)

CHANNEL_D = 1.0                 # tendon bore/groove; line is 0.45 mm
CHANNEL_Z = 2.0                 # line 3.5 mm palm-side of the pin
FAR_MOUTH_X = 4.0               # groove open to the palm face up to here
NEAR_MOUTH = (-(R + CLR), CHANNEL_Z - R)   # (-5.8, -3.5) about the next pin
KNOT_D = 2.5
KNOT_FROM_TIP = 6.5

# spring, from the Gutekunst T-16065L page (journal 23 Dec 07:38)
WIRE_D = 0.4
COIL_DI = 4.0
COIL_OD = COIL_DI + 2 * WIRE_D          # 4.8
COIL_LEN = 3.7
COUNTERBORE_D = COIL_OD + 0.6           # 5.4, air round the coil (guess)
LEG_OFF = COIL_DI / 2 + WIRE_D / 2      # 2.2, leg line offset from the pin
LEG_SLOT = 0.6                          # 0.4 wire in a 0.6 slot
LEG_SIDE = +1                           # OPEN: see header
FREE_DEG = 90.0                         # angle between legs, free
NEAR_LEG_DEG = 180.0                    # near leg points back along the finger
PRELOAD_DEG = [118.0, 29.0, 5.0]        # palm, middle, tip knuckle: finger_params v4
LEG_MIN_BEAR = 2.0                      # my floor for leg length held in plastic
RELIEF = 2.6                            # spring plane cleared x<RELIEF, z<RELIEF about the
                                        # pin so the near leg can swing 90 deg either side
F = "$fn=40"


def joints():
    xs = [0.0]
    for L in SEGMENTS:
        xs.append(xs[-1] + L)
    return xs


def far_leg_deg(i):
    """Far leg direction in the far segment, straight finger, deg from +x, CCW
    toward the back. Free it would be at 90; preload turns it the way curling does."""
    return NEAR_LEG_DEG - FREE_DEG - PRELOAD_DEG[i]


def leg_slot_scad(xp, deg, side, length, y0, y1):
    """A thin slot for a straight leg leaving the coil tangentially."""
    return (f"  translate([{xp},0,{R}]) rotate([0,{-deg},0]) "
            f"translate([0,{y0},{side * LEG_OFF - LEG_SLOT / 2}]) "
            f"cube([{length},{y1 - y0},{LEG_SLOT}]);")


def segment(i):
    xs = joints()
    xa, xb = xs[i], xs[i + 1]
    last = i == len(SEGMENTS) - 1
    body_end = xb - R if last else xb
    o = [f"// segment {i}: {SEGMENTS[i]} mm, pins at x={xa}" + ("" if last else f" and x={xb}"),
         "difference() {", "  union() {",
         f"    translate([{xa},0,0]) cube([{body_end - xa},{WIDTH},{THICK}]);",
         # base part, palm half rounded so it can curl, back half square (stop)
         f"    translate([{xa},{Y0},{R}]) rotate([-90,0,0]) cylinder(r={R},h={Y1 - Y0},{F});",
         f"    translate([{xa - R},{Y0},{R}]) cube([{R},{Y1 - Y0},{R}]);"]
    if last:
        o.append(f"    translate([{body_end},0,{R}]) rotate([-90,0,0]) cylinder(r={R},h={WIDTH},{F});")
    else:
        for y, w in ((0.0, CHEEK_A), (WIDTH - CHEEK_B, CHEEK_B)):
            o.append(f"    translate([{xb},{y},{R}]) rotate([-90,0,0]) cylinder(r={R},h={w},{F});")
    o.append("  }")
    # clear beside the base part so the cheeks of the segment before can swing
    for y0, y1 in ((-1, Y0), (Y1, WIDTH + 1)):
        o.append(f"  translate([{xa - R - 1},{y0},-1]) cube([{2 * R + 1 + CLR},{y1 - y0},{THICK + 2}]);")
    # spring plane relief and coil counterbore
    o.append(f"  translate([{xa - R - 1},{Y_TONGUE_END},-1]) "
             f"cube([{R + 1 + RELIEF},{Y1 - Y_TONGUE_END + 1},{R + 1 + RELIEF}]);")
    o.append(f"  translate([{xa},{Y1 - COIL_LEN - 0.3},{R}]) rotate([-90,0,0]) "
             f"cylinder(d={COUNTERBORE_D},h={COIL_LEN + 1.3},{F});")
    # far leg slot, open to the side so the leg drops in
    o.append(leg_slot_scad(xa, far_leg_deg(i), -LEG_SIDE, R + 8, Y_TONGUE_END, WIDTH + 1))
    if not last:
        # fork slot for the next base part; its bottom wall is the stop face
        o.append(f"  translate([{xb - R - CLR},{CHEEK_A},-1]) "
                 f"cube([{2 * R + CLR + 1},{WIDTH - CHEEK_A - CHEEK_B},{THICK + 2}]);")
        # near leg hole for the next knuckle's spring, back into the fork wall
        o.append(f"  translate([{xb - R - CLR - 6},{Y_TONGUE_END},"
                 f"{R + LEG_SIDE * LEG_OFF - LEG_SLOT / 2}]) "
                 f"cube([{6.1},{Y1 - Y_TONGUE_END},{LEG_SLOT}]);")
    # pins: running fit in the base part, press fit in the cheeks
    o.append(f"  translate([{xa},-1,{R}]) rotate([-90,0,0]) cylinder(d={PIN_HOLE_RUN},h={WIDTH + 2},{F});")
    if not last:
        o.append(f"  translate([{xb},-1,{R}]) rotate([-90,0,0]) cylinder(d={PIN_HOLE_PRESS},h={WIDTH + 2},{F});")
    # tendon: open groove to the palm face from the rear to FAR_MOUTH_X ...
    o.append(f"  translate([{xa - R - 1},{TENDON_Y - CHANNEL_D / 2},-1]) "
             f"cube([{R + 1 + FAR_MOUTH_X},{CHANNEL_D},{CHANNEL_Z + 1}]);")
    o.append(f"  translate([{xa - R - 1},{TENDON_Y},{CHANNEL_Z}]) rotate([0,90,0]) "
             f"cylinder(d={CHANNEL_D},h={R + 1 + FAR_MOUTH_X},{F});")
    # ... then a closed bore to the fork slot or the knot pocket
    t_end = (xb - KNOT_FROM_TIP) if last else (xb - R + 1)
    o.append(f"  translate([{xa + FAR_MOUTH_X - 0.1},{TENDON_Y},{CHANNEL_Z}]) rotate([0,90,0]) "
             f"cylinder(d={CHANNEL_D},h={t_end - xa - FAR_MOUTH_X + 0.1},{F});")
    if last:
        o.append(f"  translate([{xb - KNOT_FROM_TIP},{TENDON_Y},{CHANNEL_Z - CHANNEL_D / 2}]) "
                 f"cylinder(d={KNOT_D},h={THICK},{F});")
    o.append("}")
    return "\n".join(o)


def scad():
    parts = ["// Instar index finger v4, printed PAHT-CF. Palm side is z=0.",
             f"// {sum(SEGMENTS)} mm, width {WIDTH}, thick {THICK}. 3 mm steel pins, torsion springs."]
    parts += [segment(i) for i in range(len(SEGMENTS))]
    return "\n".join(parts) + "\n"


# ---------- checks, pin at the origin, z up the back ----------

def rot(x, z, th):
    """Turn a point about the pin. Positive th curls toward the palm."""
    return x * math.cos(th) + z * math.sin(th), -x * math.sin(th) + z * math.cos(th)


def outline(n=40):
    pts = []
    for k in range(n + 1):
        a = math.pi + (math.pi / 2) * k / n
        pts.append((R * math.cos(a), R * math.sin(a)))
    for k in range(n + 1):
        pts.append((-R, R * k / n))
        pts.append((-R + R * k / n, R))
    for k in range(n + 1):
        d = 20.0 * k / n
        pts.append((d, -R))
        pts.append((d, R))
    return pts


def margin_at(th):
    worst = 1e9
    for x, z in outline():
        xr, zr = rot(x, z, th)
        if abs(zr) <= R:
            worst = min(worst, xr - (-R - CLR))
    return worst


def flex_clear(steps=91):
    return min(margin_at(math.radians(90 * k / (steps - 1))) for k in range(steps))


def stop_angle():
    for k in range(1, 901):
        if margin_at(-math.radians(k / 10)) <= 0:
            return k / 10
    return None


def path_check(step=0.5):
    """Follow the line from the near mouth to the far mouth (FAR_MOUTH_X, -3.5),
    straight between them because the far groove is open to the palm face.
    Returns (shrinks every step, take-up mm, min lever mm, levers at 0/45/90)."""
    nx, nz = NEAR_MOUTH

    def pl(deg):
        fx, fz = rot(FAR_MOUTH_X, CHANNEL_Z - R, math.radians(deg))
        L = math.hypot(fx - nx, fz - nz)
        return L, abs(nx * fz - nz * fx) / L
    prev, _ = pl(0)
    shrinks, minlev = True, 1e9
    for k in range(1, int(90 / step) + 1):
        L, lev = pl(k * step)
        shrinks &= L < prev
        minlev = min(minlev, lev)
        prev = L
    return shrinks, pl(0)[0] - pl(90)[0], minlev, [pl(d)[1] for d in (0, 45, 90)]


def in_far_solid(x, z):
    """Is (x, z) in the far segment's spring plane, pin at origin, straight?"""
    if abs(z) > R:
        return False
    if math.hypot(x, z) < COUNTERBORE_D / 2:
        return False
    if x < RELIEF and z < RELIEF:
        return False
    if x < 0:
        return z >= 0 and x >= -R            # square back half
    return True


def leg_bearing(i, step=0.05):
    """Length of the far leg that lies in plastic, along its slot."""
    a = math.radians(far_leg_deg(i))
    ux, uz = math.cos(a), math.sin(a)
    px, pz = -uz * (-LEG_SIDE) * LEG_OFF, ux * (-LEG_SIDE) * LEG_OFF   # offset point
    n = 0
    for k in range(int(12 / step)):
        t = k * step
        if in_far_solid(px + ux * t, pz + uz * t):
            n += 1
    return n * step


def near_leg_bearing():
    return 6.0   # straight hole 6 mm deep into the fork wall, by construction


def tip_wall():
    xc = SEGMENTS[-1] - R
    xp = SEGMENTS[-1] - KNOT_FROM_TIP + KNOT_D / 2
    floor = 0.0 if xp <= xc else R - math.sqrt(R * R - (xp - xc) ** 2)
    return (CHANNEL_Z - CHANNEL_D / 2) - floor


def checks():
    out = {}
    assert abs(sum(SEGMENTS) - 60.0) < 0.01
    assert abs(CHEEK_B - 2.4) < 1e-9, CHEEK_B
    assert min(CHEEK_A, CHEEK_B) >= 2.4 - 1e-9, "cheek under 2.4 mm"
    assert CHANNEL_Z - CHANNEL_D / 2 >= 1.2, "palm wall under closed bore too thin"
    gap = R - PIN_HOLE_RUN / 2 - (CHANNEL_Z + CHANNEL_D / 2)
    assert gap >= 1.0, f"pin hole meets tendon: {gap}"
    out["pin_tendon_wall"] = gap
    web = (Y1 - COIL_LEN - 0.3) - (TENDON_Y + CHANNEL_D / 2)
    assert web >= 1.2, f"wall between groove and coil counterbore: {web}"
    out["groove_coil_web"] = web
    assert POCKET_W - 0.2 >= COIL_LEN + 0.3, "coil does not fit its pocket"
    ring = R - COUNTERBORE_D / 2
    assert ring >= 2.0, f"ring round the counterbore: {ring}"
    out["counterbore_ring"] = ring
    for i, L in enumerate(SEGMENTS):
        tip = R if i == len(SEGMENTS) - 1 else R + CLR
        assert L - (R + CLR) - tip >= 3.5, f"segment {i} under 3.5 mm full section"
        # the bore must reach past the groove before the fork slot or knot
        end = L - KNOT_FROM_TIP - KNOT_D / 2 if i == len(SEGMENTS) - 1 else L - R - CLR
        assert end - FAR_MOUTH_X >= 3.0, f"segment {i}: closed bore only {end - FAR_MOUTH_X} mm"
    knot = SEGMENTS[-1] - KNOT_FROM_TIP - KNOT_D / 2 - (R + CLR)
    assert knot >= 0.5
    wall = tip_wall()
    assert wall >= 1.2
    out["tip_wall"] = wall
    m = flex_clear()
    assert m >= 0, f"segments meet when curling: {m}"
    out["flex_clear"] = m
    s = stop_angle()
    assert s is not None and s <= 6.0
    out["stop"] = s
    ok, take, minlev, levs = path_check()
    assert ok, "line path grows somewhere between 0 and 90 deg"
    assert minlev >= 3.0, f"lever under 3 mm: {minlev}"
    assert abs(take - 7.45) < 0.05, f"take-up {take} differs from finger_params v4"
    out["take"], out["minlev"], out["levs"] = take, minlev, levs
    out["legs"] = []
    for i in range(3):
        b = leg_bearing(i)
        assert b >= LEG_MIN_BEAR, f"knuckle {i}: far leg held in only {b:.2f} mm"
        out["legs"].append((far_leg_deg(i), b))
    return out


if __name__ == "__main__":
    c = checks()
    with open("finger_index.scad", "w") as f:
        f.write(scad())
    print(f"finger {sum(SEGMENTS)} mm, width {WIDTH}, thick {THICK}, 3 mm steel pins")
    print(f"across a knuckle: cheek {CHEEK_A}, tongue {TONGUE_W}, spring pocket {POCKET_W}, cheek {CHEEK_B:.1f}")
    print(f"line: far mouth {FAR_MOUTH_X} mm ahead of pin, shrinks 0..90 deg, "
          f"take-up {c['take']:.2f} mm per knuckle, {3 * c['take']:.2f} mm closed")
    print("lever at 0/45/90 deg: " + " / ".join(f"{v:.2f}" for v in c["levs"])
          + f" mm, least {c['minlev']:.2f}")
    print(f"curl 0..90 deg smallest clearance {c['flex_clear']:.2f} mm, backward stop {c['stop']:.1f} deg")
    print(f"walls: pin to tendon {c['pin_tendon_wall']:.2f}, groove to coil {c['groove_coil_web']:.2f}, "
          f"ring round coil {c['counterbore_ring']:.2f}, under knot {c['tip_wall']:.2f} mm")
    for name, (deg, b) in zip(("palm", "middle", "tip"), c["legs"]):
        print(f"{name} knuckle: far leg at {deg:+.0f} deg, {b:.2f} mm of it in plastic")
    print(f"LEG_SIDE = {LEG_SIDE}: OPEN, check against a real spring before printing")
    print("wrote finger_index.scad")
