"""Index finger for printing, as OpenSCAD text. Version 5.

Writes finger_index_right.scad and finger_index_left.scad: three segments
(27, 18, 15 mm), 13 mm wide, 11 mm thick. Each segment has a base part
(tongue plus spring boss) that sits in the fork of the segment before it.
Palm side is z=0.

What changed from v4, and why (review of v4 by Lamport, 24 Dec):
1. Spring. T-16065 (90 deg leg position, 8.25 coils) cannot sit in the v4
   slots: its legs leave the coil tangentially, so with the near leg on the
   back-of-hand side the free far leg points to the palm, and the far slots
   held 0 mm of leg. Now Gutekunst T-16067: same 0.4 mm wire, 4 mm inside
   diameter, 20 mm legs, 8.33 N mm at 305 deg, but 270 deg leg position,
   10.75 coils, body 4.7 mm free (about 5.0 wound). With the near leg on the
   back-of-hand side pointing to the wrist, its free far leg stands at +90,
   on the +LEG_SIDE side of the pin. Page:
   https://www.federnshop.com/en/products/torsion_springs/t-16067l.html
2. LEG_SIDE is settled at +1: only with the near leg on the back-of-hand
   side does curling add turns to the coil, the way the spring is rated.
   The far leg slot moves to +LEG_SIDE.
3. A 5 mm coil does not fit a 4.2 mm pocket. Across the knuckle now:
   cheek A 2.0, gap 0.2, tongue 3.4, spring pocket 5.2, gap 0.2, cheek B 2.0.
   The cheeks go from 2.5/2.4 to 2.0: the steel pin carries the load and
   the cheeks only hold it. The palm fork has to follow (slot 2.0..11.0,
   tendon 3.9 from cheek A); that is the palm's next version.
4. Preload is kept as torque, not angle. The softer spring (0.0273 against
   0.0356 N mm per deg) needs 154 / 38 / 7 deg of preload for the same
   4.2 / 1.0 / 0.18 N mm as finger_params v4. Closed it is wound 244 deg at
   the palm knuckle, 80 % of its 305.
5. Hand. As written the finger is a right-hand finger (cheek A to the thumb
   when set palm down). palm_print v4 draws a left hand. So this file writes
   both: the right finger as before and the left one mirrored, which puts
   cheek A and the tendon on the little-finger side as the left palm wants.
   Mirroring reverses the coil: the right finger takes T-16067L, the left
   T-16067R. Confirm on one real spring before printing a pair.

OPEN, not guessed away:
- Wound body length (5.0 mm is the reviewer's estimate, not a page figure).
- Hole sizes for the dowel: from the pin test piece, once printed.
- The palm knuckle's near leg is in the palm, which palm_print.py draws.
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
CHEEK_A = 2.0
GAP = 0.2
TONGUE_W = 3.4
POCKET_W = 5.2
CHEEK_B = WIDTH - CHEEK_A - 2 * GAP - TONGUE_W - POCKET_W   # 2.0
CHEEK_MIN = 2.0                 # steel pin carries load; cheeks only hold it
Y0 = CHEEK_A + GAP                    # base part starts
Y_TONGUE_END = Y0 + TONGUE_W          # tendon plane ends, spring plane starts
Y1 = WIDTH - CHEEK_B - GAP            # base part ends
TENDON_Y = Y0 + TONGUE_W / 2          # tendon runs in the middle of the tongue

PIN_D = 3.0                     # steel dowel
PIN_HOLE_PRESS = 2.95           # in the cheeks (guess, test piece first)
PIN_HOLE_RUN = 3.15             # in the base part, turns on the pin (guess)

CHANNEL_D = 1.0                 # tendon bore/groove; line is 0.45 mm
CHANNEL_Z = 2.0                 # line 3.5 mm palm-side of the pin
FAR_MOUTH_X = 4.0               # groove open to the palm face up to here
NEAR_MOUTH = (-(R + CLR), CHANNEL_Z - R)   # (-5.8, -3.5) about the next pin
KNOT_D = 2.5
KNOT_FROM_TIP = 6.5

# spring, Gutekunst T-16067L/R (page in the header)
WIRE_D = 0.4
COIL_DI = 4.0
COIL_OD = COIL_DI + 2 * WIRE_D          # 4.8
COIL_LEN_FREE = 4.7                     # page: Lk0
COIL_LEN_WOUND = 5.0                    # reviewer's estimate at 244 deg; OPEN
SPRING_MN = 8.33                        # N mm, page
SPRING_ALPHA = 305.02                   # deg at Mn, page
RATE = SPRING_MN / SPRING_ALPHA         # 0.0273 N mm per deg
WIND_MAX = 0.85                         # my rule: never past 85 % of alpha_n
COUNTERBORE_D = COIL_OD + 0.6           # 5.4, air round the coil (guess)
LEG_OFF = COIL_DI / 2 + WIRE_D / 2      # 2.2, leg line offset from the pin
LEG_SLOT = 0.6                          # 0.4 wire in a 0.6 slot
LEG_SIDE = +1                           # settled: near leg on the back-of-hand side
FREE_DEG = 90.0                         # far leg at +90 free, near leg at 180
NEAR_LEG_DEG = 180.0                    # near leg points back along the finger
# preload torque from finger_params v4 (its angles were on the 8.33/234 spring)
PRELOAD_NMM = [d * 8.33 / 234.0 for d in (118.0, 29.0, 5.0)]   # 4.20, 1.03, 0.18
PRELOAD_DEG = [t / RATE for t in PRELOAD_NMM]                  # 154, 38, 6.5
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
    toward the back. Free it would be at +90; preload turns it the way curling does."""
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
    # spring plane relief and coil counterbore: the whole pocket, open to cheek B's side
    o.append(f"  translate([{xa - R - 1},{Y_TONGUE_END},-1]) "
             f"cube([{R + 1 + RELIEF},{Y1 - Y_TONGUE_END + 1},{R + 1 + RELIEF}]);")
    o.append(f"  translate([{xa},{Y_TONGUE_END},{R}]) rotate([-90,0,0]) "
             f"cylinder(d={COUNTERBORE_D},h={Y1 - Y_TONGUE_END + 1},{F});")
    # far leg slot, on the +LEG_SIDE side of the pin, open to the side so the leg drops in
    o.append(leg_slot_scad(xa, far_leg_deg(i), LEG_SIDE, R + 8, Y_TONGUE_END, WIDTH + 1))
    if not last:
        # fork slot for the next base part; its bottom wall is the stop face
        o.append(f"  translate([{xb - R - CLR},{CHEEK_A},-1]) "
                 f"cube([{2 * R + CLR + 1},{WIDTH - CHEEK_A - CHEEK_B},{THICK + 2}]);")
        # near leg slot for the next knuckle's spring, back into the fork wall,
        # back-of-hand side (z = R + LEG_OFF), the whole pocket width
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


def scad(hand):
    spring = "T-16067L" if hand == "right" else "T-16067R"
    parts = [f"// Instar index finger v5, {hand} hand, printed PAHT-CF. Palm side is z=0.",
             f"// {sum(SEGMENTS)} mm, width {WIDTH}, thick {THICK}. 3 mm steel pins, springs {spring}."]
    body = "\n".join(segment(i) for i in range(len(SEGMENTS)))
    if hand == "left":
        # mirror across the finger's mid-plane: cheek A goes to y = WIDTH side
        body = f"translate([0,{WIDTH},0]) mirror([0,1,0]) {{\n{body}\n}}"
    return "\n".join(parts) + "\n" + body + "\n"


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
    """Length of the far leg that lies in plastic, along its slot (+LEG_SIDE)."""
    a = math.radians(far_leg_deg(i))
    ux, uz = math.cos(a), math.sin(a)
    px, pz = -uz * LEG_SIDE * LEG_OFF, ux * LEG_SIDE * LEG_OFF   # offset point
    n = 0
    for k in range(int(12 / step)):
        t = k * step
        if in_far_solid(px + ux * t, pz + uz * t):
            n += 1
    return n * step


def tip_wall():
    xc = SEGMENTS[-1] - R
    xp = SEGMENTS[-1] - KNOT_FROM_TIP + KNOT_D / 2
    floor = 0.0 if xp <= xc else R - math.sqrt(R * R - (xp - xc) ** 2)
    return (CHANNEL_Z - CHANNEL_D / 2) - floor


def checks():
    out = {}
    eps = 1e-9
    assert abs(sum(SEGMENTS) - 60.0) < 0.01
    assert min(CHEEK_A, CHEEK_B) >= CHEEK_MIN - eps, f"cheek under {CHEEK_MIN} mm"
    assert CHANNEL_Z - CHANNEL_D / 2 >= 1.2, "palm wall under closed bore too thin"
    gap = R - PIN_HOLE_RUN / 2 - (CHANNEL_Z + CHANNEL_D / 2)
    assert gap >= 1.0, f"pin hole meets tendon: {gap}"
    out["pin_tendon_wall"] = gap
    web = Y_TONGUE_END - (TENDON_Y + CHANNEL_D / 2)
    assert web >= 1.2 - eps, f"wall between groove and spring pocket: {web}"
    out["groove_coil_web"] = web
    play = POCKET_W - COIL_LEN_WOUND
    assert play >= 0.2 - eps, f"wound coil has {play} mm in its pocket"
    out["coil_play"] = play
    ring = R - COUNTERBORE_D / 2
    assert ring >= 2.0, f"ring round the counterbore: {ring}"
    out["counterbore_ring"] = ring
    for i, L in enumerate(SEGMENTS):
        tip = R if i == len(SEGMENTS) - 1 else R + CLR
        assert L - (R + CLR) - tip >= 3.5, f"segment {i} under 3.5 mm full section"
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
        closed = PRELOAD_DEG[i] + 90.0
        assert closed <= WIND_MAX * SPRING_ALPHA, f"knuckle {i}: wound {closed:.0f} deg closed"
        b = leg_bearing(i)
        assert b >= LEG_MIN_BEAR, f"knuckle {i}: far leg held in only {b:.2f} mm"
        out["legs"].append((far_leg_deg(i), b, PRELOAD_NMM[i], PRELOAD_DEG[i], closed))
    return out


if __name__ == "__main__":
    c = checks()
    for hand in ("right", "left"):
        with open(f"finger_index_{hand}.scad", "w") as f:
            f.write(scad(hand))
    print(f"finger {sum(SEGMENTS)} mm, width {WIDTH}, thick {THICK}, 3 mm steel pins")
    print(f"across a knuckle: cheek {CHEEK_A}, tongue {TONGUE_W}, spring pocket {POCKET_W}, "
          f"cheek {CHEEK_B:.1f}; wound coil play {c['coil_play']:.2f} mm")
    print(f"line: far mouth {FAR_MOUTH_X} mm ahead of pin, shrinks 0..90 deg, "
          f"take-up {c['take']:.2f} mm per knuckle, {3 * c['take']:.2f} mm closed")
    print("lever at 0/45/90 deg: " + " / ".join(f"{v:.2f}" for v in c["levs"])
          + f" mm, least {c['minlev']:.2f}")
    print(f"curl 0..90 deg smallest clearance {c['flex_clear']:.2f} mm, backward stop {c['stop']:.1f} deg")
    print(f"walls: pin to tendon {c['pin_tendon_wall']:.2f}, groove to pocket {c['groove_coil_web']:.2f}, "
          f"ring round coil {c['counterbore_ring']:.2f}, under knot {c['tip_wall']:.2f} mm")
    for name, (deg, b, t, p, cl) in zip(("palm", "middle", "tip"), c["legs"]):
        print(f"{name} knuckle: {t:.2f} N mm preload = {p:.0f} deg, {cl:.0f} deg closed "
              f"({100 * cl / SPRING_ALPHA:.0f} %), far leg at {deg:+.0f} deg, {b:.2f} mm in plastic")
    print("spring T-16067L in the right finger, T-16067R in the left (mirrored); confirm on one spring")
    print("wrote finger_index_right.scad and finger_index_left.scad")
