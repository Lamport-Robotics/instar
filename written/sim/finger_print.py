"""Index finger for printing, as OpenSCAD text. Version 7.

Writes finger_index_right.scad and finger_index_left.scad: three segments
(27, 18, 15 mm), 13 mm wide, 11 mm thick. Each segment has a base part
(tongue plus spring boss) that sits in the fork of the segment before it.
Palm side is z=0. Spring: Gutekunst T-16067 (0.4 wire, 4.0 inside,
20 mm legs, 270 deg leg position, 10.75 coils, 8.33 N mm at 305.02 deg).
https://www.federnshop.com/en/products/torsion_springs/t-16067l.html

What changed from v6, and why (review of v6 by Lamport, 24 Dec):
1. Assembly order. A knuckle cannot be pinned first and wound after: the
   far slot lines up with the free spring only with the far part bent back
   by the whole preload, past the 3.4 deg stop. So the spring is wound
   before the pin goes in. The file now prints, for each knuckle, the order
   that met no plastic on Lamport's solid, with the slide length worked out
   here (near leg cut less the slot mouth's distance behind the pin) and
   the force a hand must hold on the near leg's end while it slides.
   The same order goes into the top of each .scad as comments.
2. Far leg corner at the middle and tip knuckles. When the spring opens the
   finger, the far leg leans on the square back corner of the base part,
   which the slot joins to the tongue over 16 mm2 (middle) and 11 mm2 (tip)
   by Lamport's solid. I did not thicken it. The file now works out the
   push on that corner with the finger closed (largest wind) and the mean
   stress over those areas, and checks it stays under CORNER_MAX_MPA, my
   own ceiling set far below any printed nylon. The areas are Lamport's
   measurements, not computed here; if the corner is changed they must be
   measured again. If a printed knuckle shows the corner cracking, it
   thickens first.

Kept from v6: leg cuts, wound-length rule (coils + 1) x wire, preloads
155 / 40 / 10 deg from finger_params v5, bearing only in the 3.4 mm tongue,
either helix in either finger (which letter is which still to be read off
a real spring).

OPEN, not guessed away:
- Hole sizes for the dowel: from the pin test piece, once printed.
- The palm knuckle's near leg is in the palm, which palm_print.py draws;
  its slot there is assumed no shorter than the finger's.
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
BEARING_LEN = TONGUE_W          # the far part bears on the pin only in the tongue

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
COILS = 10.75                           # page: nt
COIL_LEN_FREE = 4.7                     # page: Lk0
LEG_LEN = 20.0                          # page: legs as supplied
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
PRELOAD_DEG = [155.0, 40.0, 10.0]       # finger_params v5, palm / middle / tip
PRELOAD_NMM = [d * RATE for d in PRELOAD_DEG]
LEG_MIN_BEAR = 2.0                      # my floor for leg length held in plastic
LEG_SKIN = 0.5                          # cut a leg this far short of the outside
CUT_STEP = 0.5                          # cut lengths rounded down to this
NEAR_SLOT_LEN = 6.1
NEAR_SLOT_START = R + CLR               # 5.8 behind the next pin
NEAR_SLOT_END = R + CLR + 6.0           # 11.8 behind it, where the slot is closed
RELIEF = 2.6                            # spring plane cleared x<RELIEF, z<RELIEF about the
                                        # pin so the near leg can swing 90 deg either side
# far leg corner at middle and tip: joint area to the tongue, mm2, measured by
# Lamport on the v6 solid (review of 24 Dec). None at the palm knuckle, where
# the leg leans on the main body. Re-measure if the corner changes.
CORNER_AREA = [None, 16.0, 11.0]
CORNER_MAX_MPA = 1.0                    # my ceiling for mean stress there; far under printed nylon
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


def wound_len(deg):
    """Close-wound body length at a wound angle: (coils + 1) x wire. A rule, not a page figure."""
    return (COILS + deg / 360.0 + 1.0) * WIRE_D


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
        o.append(f"  translate([{xb - NEAR_SLOT_END},{Y_TONGUE_END},"
                 f"{R + LEG_SIDE * LEG_OFF - LEG_SLOT / 2}]) "
                 f"cube([{NEAR_SLOT_LEN},{Y1 - Y_TONGUE_END},{LEG_SLOT}]);")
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


def assembly_order():
    """Steps to put each knuckle together, as lines of text. The order is the one
    that met no plastic on Lamport's v6 solid; the numbers are worked out here."""
    cuts = leg_cuts()
    names = ("palm", "middle", "tip")
    lines = ["Assembly, each knuckle, palm knuckle first. Spring legs cut first (lengths below).",
             "The spring is wound BEFORE the pin: pinned first, the far slot only lines up",
             "with the far part bent back past its stop, which it cannot do."]
    for i, n in enumerate(names):
        near, far = cuts[i]
        slide = near - NEAR_SLOT_START
        held = PRELOAD_NMM[i] / near
        where = "the palm's near slot" if i == 0 else f"segment {i - 1}'s near slot"
        lines += [f"{n} knuckle (near leg {near:.1f} mm, far leg {far:.1f} mm, preload {PRELOAD_DEG[i]:.0f} deg):",
                  f"  1. coil into segment {i}'s pocket from cheek B's side; far leg drops into its slot",
                  f"  2. wind the near leg {PRELOAD_DEG[i]:.0f} deg, the way that tightens the coil, and hold it pointing straight",
                  f"     back along the finger, back-of-hand side ({PRELOAD_NMM[i]:.2f} N mm, about {held:.2f} N at its end)",
                  f"  3. slide segment {i} into the fork lengthwise, {slide:.1f} mm, near leg entering {where}",
                  f"     at its mouth; let go of the leg once its end is inside",
                  f"  4. pin holes in line: press the 3 mm pin in from cheek A's side"]
    lines.append("Then check: each knuckle springs back to straight and stops 3 to 4 deg past it.")
    return lines


def scad(hand):
    cuts = leg_cuts()
    parts = [f"// Instar index finger v7, {hand} hand, printed PAHT-CF. Palm side is z=0.",
             f"// {sum(SEGMENTS)} mm, width {WIDTH}, thick {THICK}. 3 mm steel pins, springs T-16067.",
             "// Leg cuts from the coil, near / far: " +
             "; ".join(f"{n} {c[0]} / {c[1]} mm" for n, c in zip(("palm", "middle", "tip"), cuts))]
    parts += ["// " + s for s in assembly_order()]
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


def far_leg_ray(i):
    a = math.radians(far_leg_deg(i))
    ux, uz = math.cos(a), math.sin(a)
    return (-uz * LEG_SIDE * LEG_OFF, ux * LEG_SIDE * LEG_OFF), (ux, uz)


def far_leg_span(i, upto=LEG_LEN, step=0.01):
    """Along the far leg from the coil: (mm in plastic up to `upto`, where it leaves
    the outside of the segment). The exit is the first point past the plastic."""
    (px, pz), (ux, uz) = far_leg_ray(i)
    inside, seen, exit_t = 0, False, None
    for k in range(int(LEG_LEN / step) + 1):
        t = k * step
        s = in_far_solid(px + ux * t, pz + uz * t)
        if s:
            seen = True
            if t <= upto:
                inside += 1
        elif seen and exit_t is None:
            exit_t = t
    return inside * step, exit_t


def round_down(v):
    return math.floor(v / CUT_STEP + 1e-9) * CUT_STEP


def leg_cuts():
    """Cut lengths from the coil, (near, far), per knuckle. The palm knuckle's near
    leg is in the palm; its slot there is assumed no shorter than the finger's."""
    out = []
    for i in range(3):
        near = round_down(NEAR_SLOT_END - LEG_SKIN)
        _, exit_t = far_leg_span(i)
        far = round_down(exit_t - LEG_SKIN)
        out.append((near, far))
    return out


def corner_push(i, far, far_bear):
    """Push of the far leg on its wall with the finger closed, N. Lever taken as the
    middle of the length held in plastic, measured from the coil: a short lever gives
    a big push, so this leans to the high side."""
    torque = (PRELOAD_DEG[i] + 90.0) * RATE
    lever = max(far - far_bear / 2, LEG_OFF)
    return torque / lever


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
    assert abs(wound_len(0) - COIL_LEN_FREE) < 0.01, "wound-length rule misses the page's free length"
    assert BEARING_LEN >= PIN_D - eps, f"far part bears on the pin over only {BEARING_LEN} mm"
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
    assert abs(take - 7.45) < 0.05, f"take-up {take} differs from finger_params"
    out["take"], out["minlev"], out["levs"] = take, minlev, levs
    out["legs"] = []
    cuts = leg_cuts()
    for i in range(3):
        closed = PRELOAD_DEG[i] + 90.0
        assert closed <= WIND_MAX * SPRING_ALPHA, f"knuckle {i}: wound {closed:.0f} deg closed"
        body = wound_len(closed)
        play = POCKET_W - body
        assert play >= 0.2 - eps, f"knuckle {i}: wound coil {body:.2f} leaves {play:.2f} mm in pocket"
        near, far = cuts[i]
        assert 0 < far <= LEG_LEN and near <= LEG_LEN
        assert near <= NEAR_SLOT_END - LEG_SKIN + eps, f"knuckle {i}: near leg {near} meets slot end"
        near_bear = near - NEAR_SLOT_START
        assert near_bear >= LEG_MIN_BEAR, f"knuckle {i}: near leg in its slot only {near_bear:.2f} mm"
        far_bear, exit_t = far_leg_span(i, upto=far)
        assert far <= exit_t - LEG_SKIN + eps, f"knuckle {i}: far leg {far} stands out (exit {exit_t:.2f})"
        assert far_bear >= LEG_MIN_BEAR, f"knuckle {i}: cut far leg held in only {far_bear:.2f} mm"
        # assembly: the slide must bring the near leg's end in through the slot mouth
        slide = near - NEAR_SLOT_START
        assert slide > 0, f"knuckle {i}: near leg too short to reach its slot ({slide:.2f})"
        assert slide <= NEAR_SLOT_LEN, f"knuckle {i}: slide {slide:.2f} longer than the slot"
        held = PRELOAD_NMM[i] / near
        assert held <= 1.0, f"knuckle {i}: {held:.2f} N to hold the near leg by hand"
        push = corner_push(i, far, far_bear)
        stress = None
        if CORNER_AREA[i] is not None:
            stress = push / CORNER_AREA[i]
            assert stress <= CORNER_MAX_MPA, f"knuckle {i}: corner at {stress:.2f} MPa"
        out["legs"].append(dict(deg=far_leg_deg(i), t=PRELOAD_NMM[i], p=PRELOAD_DEG[i], closed=closed,
                                body=body, play=play, near=near, near_bear=near_bear,
                                far=far, far_bear=far_bear, exit=exit_t, slide=slide, held=held,
                                push=push, stress=stress))
    return out


if __name__ == "__main__":
    c = checks()
    for hand in ("right", "left"):
        with open(f"finger_index_{hand}.scad", "w") as f:
            f.write(scad(hand))
    print(f"finger {sum(SEGMENTS)} mm, width {WIDTH}, thick {THICK}, 3 mm steel pins")
    print(f"across a knuckle: cheek {CHEEK_A}, tongue {TONGUE_W} (= bearing on the pin), "
          f"spring pocket {POCKET_W}, cheek {CHEEK_B:.1f}")
    print(f"line: far mouth {FAR_MOUTH_X} mm ahead of pin, shrinks 0..90 deg, "
          f"take-up {c['take']:.2f} mm per knuckle, {3 * c['take']:.2f} mm closed")
    print("lever at 0/45/90 deg: " + " / ".join(f"{v:.2f}" for v in c["levs"])
          + f" mm, least {c['minlev']:.2f}")
    print(f"curl 0..90 deg smallest clearance {c['flex_clear']:.2f} mm, backward stop {c['stop']:.1f} deg")
    print(f"walls: pin to tendon {c['pin_tendon_wall']:.2f}, groove to pocket {c['groove_coil_web']:.2f}, "
          f"ring round coil {c['counterbore_ring']:.2f}, under knot {c['tip_wall']:.2f} mm")
    for name, L in zip(("palm", "middle", "tip"), c["legs"]):
        print(f"{name} knuckle: {L['p']:.0f} deg preload = {L['t']:.2f} N mm, {L['closed']:.0f} deg closed "
              f"({100 * L['closed'] / SPRING_ALPHA:.0f} %), body {L['body']:.2f} mm, play {L['play']:.2f}")
        print(f"   far leg at {L['deg']:+.0f} deg leaves plastic {L['exit']:.2f} mm from coil -> cut {L['far']:.1f} mm, "
              f"{L['far_bear']:.2f} in plastic; near leg cut {L['near']:.1f} mm, {L['near_bear']:.2f} in slot")
        corner = (f", {L['stress']:.3f} MPa on the corner" if L["stress"] is not None
                  else " (leans on the main body)")
        print(f"   slide {L['slide']:.1f} mm, hold {L['held']:.2f} N on the near leg; "
              f"far leg push closed {L['push']:.2f} N{corner}")
    print()
    for s in assembly_order():
        print(s)
    print()
    print("either helix fits either finger; which Gutekunst letter is which helix: read off a real spring")
    print("wrote finger_index_right.scad and finger_index_left.scad")
