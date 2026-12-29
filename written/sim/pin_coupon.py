"""Pin and spring test piece for my finger knuckles, version 9.

Why: the fit of a printed PAHT-CF hole on a hardened dowel depends on the
printer and is on no page, so pins are tried in small printed bars first.

What changed from version 8 (its review, 29 Dec): step 3 left 0.06 mm for
the pin's two ends, less than a pin's length tolerance (js14, +-0.15 at 5 mm,
Ganter) or a plate printed 0.1 thick. Now: a 0.6 mm washer (lever 2.125 mm
against the forearm's 2.05, the test at 105 % of the forearm); the pin, step
and plate measured first and the front worked from them, the step behind the
plate ruling; a stop ring for the jaw and a backing block with a hole, so the
pin's end can come out of the back; checks over pins 4.85 to 5.15 and plates
2.5 to 2.7; jaws 1.4 back, the middle of 0.88..2.0; the loop one strand over
the pin, not a hitch. 'As in the forearm' is only the pin's direction and full
width through the plate; there it stands 1.45 out and 0.95 behind, and this
test's lever is the longer, harder case.

Pin ends: crown 0.23, step 0.59 scaled from Ganter; Aspen's 1.5 x 5 page
has crown 0.23, chamfer 0.5, m6. The ordered pins' page is unread: h6 and
the longer step are taken. Measuring a few pins settles it.

Open: PAHT-CF elongation at break (the press is the test); the 0.6 slot is
unprinted; drill shanks in 0.05 mm steps at the bench unknown.

Bars: does a pin go in by hand, vise, or not; does it turn freely, stiffly,
or not. Pockets: which slot the near leg took; does the far leg, closed onto
the pin by hand, go 90 degrees without rubbing (not past). Marks readable.

For each tongue of the tab plate (tongue 1 has one dimple, 2 two, 3 three):
0. Caliper: three pins' length and stepped end, the plate at the tongue, the
   stop ring. Front = least of 1.60 and (pin - plate - step). Under 1.55:
   stop and report the sizes.
1. Loupe: is the 0.8 mm tip wall closed all through the plate.
2. Largest drill shank (1.30, 1.35 ... 1.60) that goes in by hand, unturned.
3. Tongue's back on the backing block, holes in line. Pin in from the dimpled
   face, stepped end down, stop ring over it. Vise until the jaw meets the
   ring (front under 1.60: press to it by caliper). Report front and back by
   depth rod; by hand, vise, or not at all; any crack or bulge.
4. Washer on the crowned end. Pencil line 1.4 mm in from the base's edge;
   clamp the base only, long edge upright, jaws ending on the line. One
   strand of 0.45 line over the pin against the washer, ends tied below, not
   a hitch; 700 g straight down for a minute. Does the pin tilt, the hole
   open, the lower side crack.
Order: press pin 2, tongue 1 at the bottom, test 2. Press pin 1, test 1.
Press pin 3, turn tongue 3 to the bottom, test 3. No pin stands below the
loaded one.
Nothing here is measured.
"""

HAND_NOTE = (
    "Looking into a pocket, marks toward you: a right-hand helix puts its "
    "near leg in the left slot, a left-hand helix in the right. Read off the "
    "solid, not a spring; whether Gutekunst's L is left-hand is open.")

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
LEG_SLOT = 0.6              # 0.4 leg; as the finger's slots (unprinted)
LEG_X = SPRING_OD / 2 - WIRE / 2   # a tangential leg's centre off the axis
LEG_SLOT_L = POCKET_DEPTH   # near leg leaves at the floor
BLOCK_W = 13.0              # pocket block height as printed
PITCH = 7.0
P_PITCH = 8.4               # pocket to pocket
MIN_WALL = 1.2              # three 0.4 mm lines
BAR_H = 8.0
NOTCH = 0.8                 # bar notches: cut into an edge, kept as in v4
MARK = 1.5                  # pocket marks: square face, to be counted by eye
MARK_MIN = 1.5              # smallest mark I accept; 0.8 may not read
MARK_GAP = 1.0              # between marks of one pocket
MARK_DEPTH = 0.8
MARK_Y = 7.0                # top of a pocket's marks
GAP = 5.0                   # between bodies on the bed

# Tab plate: the guide pin's tab from forearm layout v10, printed flat,
# loaded face (dimples, washer, line) up, as the cradle must be printed.
TAB_PIN = 1.5               # DIN 6325 h6, 1.494..1.500 (as asked, 1.5 x 5)
TAB_PIN_L = 5.0
PIN_L_TOL = 0.15            # js14 at 5 mm, Ganter's DIN 6325 table
PIN_CROWN = 0.23            # crowned end; Aspen's 1.5 x 5 page agrees
PIN_STEP = 0.59             # stepped end, scaled from Ganter; Aspen 0.5
PIN_FRONT = 1.60            # target out of the loaded face: the stop ring
FRONT_MIN = 1.55            # least front the washer and loop allow (checked)
TAB_T = 2.6                 # forearm tab thickness
TAB_T_RANGE = (2.5, 2.7)    # as it may print
TAB_THIN = 0.8              # wall toward the tube: the tongue's tip
TAB_THICK = 1.0             # loaded wall: each side of the tongue
LEAST_WALL = 0.8            # my rule for any printed wall
TAB_HOLES = [1.45, 1.50, 1.55]  # one press, one line-on-line, one slide
LINE_W = 0.42               # one extruded line of a 0.4 nozzle
TAB_BASE = 8.0              # base, the only part in the vise
JAW_BACK = 1.4              # jaws end this far back from the base's edge
JAW_WINDOW = 0.3            # least room each side of JAW_BACK, for the eye
TAB_TONGUE_GAP = 5.5        # room for each tongue's three 1.5 mm dimples
TAB_END = 3.0               # base past the end tongues, for their dimples
TAB_MARK = 1.5              # dimples on the base naming the tongue, 1..3
TAB_MARK_DEPTH = 0.6
TAB_MARK_GAP = 1.0          # between one tongue's dimples
TAB_HANG_G = 700            # bench weight

# Pressing pieces, printed with the rest.
RING_H = PIN_FRONT          # stop ring: the jaw stops on it
RING_ID = 1.9               # clears the pin
RING_OD = 3.4               # inside the narrowest tongue's 3.45 width
BACK_T = 4.0                # backing block: deeper than any back length
BACK_HOLE = 2.5             # takes the pin's end, not the tongue round it
BACK_W = 10.0

# The load, from forearm layout v10 and wrist v16.
T_STALL = 47.5              # outer thumb line at stall, N (all three files)
PIN_SHARE = 0.1424          # share of the pull on the guide pin at 36.25
FOREARM_LEVER = 0.75 + TAB_T / 2   # line 0.75 from the tab's face, to the middle
LINE_D = 0.45               # the thicker of the two lines; one strand
WASHER_T = 0.6              # printed washer: sets the loop off the plate
WASHER_ID = 1.7             # slides over the 1.5 pin
WASHER_OD = 4.2
EDGE_LIMIT = 10.0           # my printed limit, MPa


def holes():
    return PRESS + RUN


def hole_x(i):
    return PITCH * (i + 1) + (PITCH if i >= len(PRESS) else 0)


def sections():
    np_ = len(PRESS)
    xp1 = hole_x(np_ - 1) + PITCH
    return [(0.0, xp1, PRESS_L), (xp1, hole_x(len(holes()) - 1) + PITCH, RUN_L)]


def marks(i):
    return i + 1 if i < len(PRESS) else i - len(PRESS) + 1


def pocket_len():
    return P_PITCH * (len(POCKETS) + 1)


def pocket_x(i):
    return P_PITCH * (i + 1)


def rot_x90(p):
    x, y, z = p
    return (x, -z, y)


def stand_block(p):
    # rotate([-90,0,0]) then up by BLOCK_W
    x, y, z = p
    return (x, z, BLOCK_W - y)


def box_corners(x0, y0, z0, dx, dy, dz):
    return [(x0 + a * dx, y0 + b * dy, z0 + c * dz)
            for a in (0, 1) for b in (0, 1) for c in (0, 1)]


def tongue_w(d):
    return d + 2 * TAB_THICK


def tongue_len(d):
    return TAB_THICK + d + TAB_THIN


def hole_from_base(d):
    return TAB_THICK + d / 2


def tab_xs():
    xs, x = [], TAB_END
    for d in TAB_HOLES:
        xs.append(x)
        x += tongue_w(d) + TAB_TONGUE_GAP
    return xs


def tab_len():
    return tab_xs()[-1] + tongue_w(TAB_HOLES[-1]) + TAB_END


def tab_y0():
    return block_y0() + BAR_H + GAP


def washer_c():
    return (tab_len() + GAP + WASHER_OD / 2, tab_y0() + WASHER_OD / 2)


def ring_c():
    cx, cy = washer_c()
    return (cx + WASHER_OD / 2 + GAP + RING_OD / 2, cy)


def back_x0():
    cx, _ = ring_c()
    return cx + RING_OD / 2 + GAP


def edge_pressure(force, lever, d=TAB_PIN, t=TAB_T):
    """(front face, back face) MPa; lever to the plate's middle."""
    p = force / (d * t)
    return p * (1 + 6 * lever / t), p * (6 * lever / t - 1)


def need_n():
    return PIN_SHARE * T_STALL


def hang_n():
    return TAB_HANG_G * 9.81 / 1000


def test_lever(t=TAB_T):
    return WASHER_T + LINE_D / 2 + t / 2


def front_for(pin_l, t, step=PIN_STEP):
    return min(PIN_FRONT, pin_l - t - step)


def front_need():
    """Washer, one strand and 0.5 over; full width 0.2 past the loop."""
    return max(WASHER_T + LINE_D + 0.5, WASHER_T + LINE_D + 0.2 + PIN_CROWN)


def bodies():
    out = []
    for name, upright, y0 in bar_places():
        pts = []
        for x0, x1, L in sections():
            for p in box_corners(x0, 0, 0, x1 - x0, L, BAR_H):
                if upright:
                    p = rot_x90(p)
                pts.append((p[0], p[1] + y0, p[2]))
        out.append((name, bbox(pts)))
    pts = []
    for p in box_corners(0, 0, 0, pocket_len(), BLOCK_W, BAR_H):
        q = stand_block(p)
        pts.append((q[0], q[1] + block_y0(), q[2]))
    out.append(("pocket block", bbox(pts)))
    pts = box_corners(0, tab_y0(), 0, tab_len(),
                      TAB_BASE + max(tongue_len(d) for d in TAB_HOLES), TAB_T)
    out.append(("tab plate", bbox(pts)))
    for name, (cx, cy), od, h in (("washer", washer_c(), WASHER_OD, WASHER_T),
                                  ("stop ring", ring_c(), RING_OD, RING_H)):
        r = od / 2
        out.append((name, bbox(box_corners(cx - r, cy - r, 0, od, od, h))))
    out.append(("backing", bbox(box_corners(back_x0(), tab_y0(), 0,
                                            BACK_W, BACK_W, BACK_T))))
    return out


def bbox(pts):
    return tuple(f(p[i] for p in pts) for i in range(3) for f in (min, max))


def bar_places():
    return [("bar A", False, 0.0), ("bar B", True, -GAP)]


def block_y0():
    return max(L for _, _, L in sections()) + GAP


def slot_xs():
    return (-LEG_X, LEG_X)


def mark_xs(i):
    n = i + 1
    span = n * MARK + (n - 1) * MARK_GAP
    x0 = pocket_x(i) - span / 2
    return [x0 + k * (MARK + MARK_GAP) for k in range(n)]


def jaw_window():
    """(least, most) jaw distance back from the base's edge."""
    rim = max(WASHER_OD / 2 - hole_from_base(d) for d in TAB_HOLES)
    return rim + 0.5, TAB_BASE - 6.0


def check_pin():
    """Over the pins and plates the bench may have."""
    bad = []
    if front_need() > FRONT_MIN + 1e-9:
        bad.append(f"washer and loop need {front_need():.2f} in front, "
                   f"step 0 allows {FRONT_MIN}")
    for pin_l in (TAB_PIN_L - PIN_L_TOL, TAB_PIN_L, TAB_PIN_L + PIN_L_TOL):
        for t in TAB_T_RANGE + (TAB_T,):
            f = front_for(pin_l, t)
            if f < FRONT_MIN - 1e-9:
                bad.append(f"pin {pin_l:.2f} in plate {t}: front {f:.2f} "
                           f"under {FRONT_MIN}")
            if pin_l - t - f < PIN_STEP - 1e-9:
                bad.append(f"pin {pin_l:.2f} in plate {t}: step in the plate")
            if pin_l - t - f > BACK_T - 0.5:
                bad.append(f"pin {pin_l:.2f}: back end reaches the bench")
    lo, hi = jaw_window()
    if JAW_BACK < lo + JAW_WINDOW - 1e-9 or JAW_BACK > hi - JAW_WINDOW + 1e-9:
        bad.append(f"jaws {JAW_BACK} back, window {lo:.2f}..{hi:.2f}")
    if RING_OD > tongue_w(min(TAB_HOLES)) - 0.05:
        bad.append("stop ring wider than the narrowest tongue")
    if RING_ID <= TAB_PIN + 0.2 or (RING_OD - RING_ID) / 2 < 2 * LINE_W - 0.1:
        bad.append("stop ring hole or wall wrong")
    if BACK_HOLE <= TAB_PIN + 0.5 or BACK_HOLE >= tongue_w(min(TAB_HOLES)):
        bad.append("backing hole either grips the pin or misses the tongue")
    if abs(RING_H - PIN_FRONT) > 1e-9:
        bad.append("stop ring is not the front target")
    return bad


def check_tab():
    bad = []
    if TAB_THIN < LEAST_WALL or TAB_THIN < 2 * LINE_W - 0.05:
        bad.append(f"tab tip wall {TAB_THIN} under {LEAST_WALL} or two lines")
    if abs(TAB_THIN - 0.8) > 1e-9 or abs(TAB_THICK - 1.0) > 1e-9:
        bad.append("tab walls are not the forearm's 0.8 / 1.0")
    if abs(TAB_T - 2.6) > 1e-9:
        bad.append("tab thickness is not the forearm's 2.6")
    if not (min(TAB_HOLES) < TAB_PIN < max(TAB_HOLES)):
        bad.append("tab holes do not bracket the pin both ways")
    if TAB_TONGUE_GAP < MIN_WALL:
        bad.append("tongues too close to see each tip")
    if TAB_T - TAB_MARK_DEPTH < MIN_WALL:
        bad.append("tab marks leave too thin a floor")
    if TAB_MARK < MARK_MIN:
        bad.append(f"tab marks {TAB_MARK} mm, smaller than {MARK_MIN}")
    n = len(TAB_HOLES)
    span = n * TAB_MARK + (n - 1) * TAB_MARK_GAP
    if span > tongue_w(min(TAB_HOLES)) + TAB_TONGUE_GAP - 2 * MARK_GAP:
        bad.append("tab marks of neighbouring tongues run together")
    if tab_xs()[-1] + tongue_w(TAB_HOLES[-1]) / 2 + span / 2 > \
            tab_len() - MIN_WALL:
        bad.append("tab marks run off the base")
    if tab_xs()[0] + tongue_w(TAB_HOLES[0]) / 2 - span / 2 < MIN_WALL:
        bad.append("tab marks run off the base's start")
    if TAB_BASE < TAB_MARK + 2 * MIN_WALL or TAB_BASE < 6.0:
        bad.append("tab base too narrow for marks and a vise")
    if hang_n() < need_n():
        bad.append(f"weight {hang_n():.3f} N under the pin's {need_n():.3f} N")
    # the test must not be easier than the forearm
    if test_lever() < FOREARM_LEVER:
        bad.append("loop nearer the plate than the forearm's line")
    if edge_pressure(hang_n(), test_lever())[0] < \
            edge_pressure(need_n(), FOREARM_LEVER)[0]:
        bad.append("test edge pressure under the forearm's")
    if WASHER_ID <= TAB_PIN or (WASHER_OD - WASHER_ID) / 2 < MIN_WALL:
        bad.append("washer hole or wall wrong")
    if WASHER_T < 3 * 0.2 - 1e-9:
        bad.append("washer under three 0.2 mm layers")
    return bad + check_pin()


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
    w = P_PITCH - (LEG_X + LEG_SLOT / 2) - max(max(POCKETS) / 2,
                                                LEG_X + LEG_SLOT / 2)
    if w < MIN_WALL:
        bad.append(f"wall between pockets {w:.2f}")
    if P_PITCH - (LEG_X + LEG_SLOT / 2) < MIN_WALL:
        bad.append("first slot breaks the block's end")
    if LEG_SLOT_L > POCKET_DEPTH + 1e-9:
        bad.append("leg slot runs behind the pocket floor")
    if POCKET_DEPTH + WIRE / 2 > SPRING_LEN - WIRE / 2:
        bad.append("far leg not outside the mouth")
    if SPRING_LEN - WIRE - POCKET_DEPTH < 0.5:
        bad.append("far leg too near the block face")
    if not (min(PRESS) < PIN_D <= max(PRESS)) or min(RUN) <= PIN_D:
        bad.append("brackets do not straddle the pin")
    if MARK < MARK_MIN:
        bad.append(f"pocket marks {MARK} mm, smaller than {MARK_MIN}")
    if MARK_Y < POCKET_DEPTH + MIN_WALL:
        bad.append("pocket marks reach the pocket")
    if MARK_Y + MARK > BLOCK_W - MIN_WALL:
        bad.append("pocket marks too near the bed")
    if BAR_H / 2 - (PIN_D + 0.15) / 2 - MARK_DEPTH < MIN_WALL:
        bad.append("wall from pocket mark to pin bore")
    groups = [(mark_xs(i)[0], mark_xs(i)[-1] + MARK)
              for i in range(len(POCKETS))]
    for i, (a, b) in enumerate(groups):
        if a < pocket_x(i) - P_PITCH / 2 or b > pocket_x(i) + P_PITCH / 2:
            bad.append(f"marks of pocket {i} reach past half a pitch")
        if a < MIN_WALL or b > pocket_len() - MIN_WALL:
            bad.append(f"marks of pocket {i} near the block's end")
    for i in range(len(groups) - 1):
        if groups[i + 1][0] - groups[i][1] < 2 * MARK_GAP:
            bad.append(f"marks of pockets {i} and {i+1} run together")
    bad += check_tab()
    bs = bodies()
    for name, b in bs:
        if abs(b[4]) > 1e-9:
            bad.append(f"{name} starts at z={b[4]:.2f}, not on the bed")
    for i in range(len(bs)):
        for j in range(i + 1, len(bs)):
            a, b = bs[i][1], bs[j][1]
            if (a[2] < b[3] + 1 and b[2] < a[3] + 1 and
                    a[0] < b[1] + 1 and b[0] < a[1] + 1):
                bad.append(f"{bs[i][0]} and {bs[j][0]} closer than 1 mm")
    return bad


def bar(name, upright, y0):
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
        ny = -1 if not upright else L - NOTCH
        for k in range(cnt):
            nx = x - (cnt - 1) * NOTCH + k * 2 * NOTCH - NOTCH / 2
            s.append(f"  translate([{nx:.2f},{ny},{BAR_H-NOTCH}]) "
                     f"cube([{NOTCH},{NOTCH+1},{NOTCH+1}]);")
    s.append("}")
    return s


def ring_scad(c, od, idia, h, label):
    return [f"// {label}",
            f"translate([{c[0]:.2f},{c[1]:.2f},0]) difference() {{",
            f"  cylinder(d={od},h={h});",
            f"  translate([0,0,-1]) cylinder(d={idia},h={h + 2});", "}"]


def tab_scad():
    y0 = tab_y0()
    s = ["// tab plate: guide pin tab of forearm v10, printed flat, 2.6 mm,",
         "// loaded (dimpled) face up",
         f"translate([0,{y0},0]) difference() {{", "  union() {",
         f"    cube([{tab_len():.2f},{TAB_BASE},{TAB_T}]);"]
    for x, d in zip(tab_xs(), TAB_HOLES):
        s.append(f"    translate([{x:.2f},{TAB_BASE - 0.01},0]) "
                 f"cube([{tongue_w(d):.2f},{tongue_len(d) + 0.01:.2f},{TAB_T}]);")
    s.append("  }")
    for i, (x, d) in enumerate(zip(tab_xs(), TAB_HOLES)):
        cx = x + tongue_w(d) / 2
        cy = TAB_BASE + hole_from_base(d)
        s.append(f"  translate([{cx:.3f},{cy:.3f},-1]) "
                 f"cylinder(d={d},h={TAB_T + 2});")
        n = i + 1
        span = n * TAB_MARK + (n - 1) * TAB_MARK_GAP
        for k in range(n):
            mx = cx - span / 2 + k * (TAB_MARK + TAB_MARK_GAP)
            s.append(f"  translate([{mx:.2f},{TAB_BASE / 2 - TAB_MARK / 2},"
                     f"{TAB_T - TAB_MARK_DEPTH}]) "
                     f"cube([{TAB_MARK},{TAB_MARK},{TAB_MARK_DEPTH + 1}]);")
    s.append("}")
    s += ring_scad(washer_c(), WASHER_OD, WASHER_ID, WASHER_T,
                   "washer: sets the loop 0.6 mm off the plate")
    s += ring_scad(ring_c(), RING_OD, RING_ID, RING_H,
                   "stop ring: the vise jaw stops on it, pin 1.60 out")
    bx, h = back_x0(), BACK_W / 2
    s += ["// backing block: under the tongue while pressing, pin end in hole",
          f"translate([{bx:.2f},{y0},0]) difference() {{",
          f"  cube([{BACK_W},{BACK_W},{BACK_T}]);",
          f"  translate([{h},{h},-1]) cylinder(d={BACK_HOLE},h={BACK_T + 2});",
          "}"]
    return s


def scad():
    out = ["// pin_coupon.scad, written by sim/pin_coupon.py v9", "$fn=96;"]
    labels = {"bar A": "bar A: hole axis horizontal, printed flat",
              "bar B": "bar B: hole axis vertical, stands on a mouth face"}
    for name, upright, y0 in bar_places():
        out += bar(labels[name], upright, y0)
    y0 = block_y0()
    out += ["// pocket block for T-16067, stands on its back face, mouths up",
            f"translate([0,{y0},{BLOCK_W}]) rotate([-90,0,0]) difference() {{",
            f"  cube([{pocket_len()},{BLOCK_W},{BAR_H}]);"]
    for i, p in enumerate(POCKETS):
        x = pocket_x(i)
        zc = BAR_H / 2
        out += [
            f"  translate([{x},-1,{zc}]) rotate([-90,0,0]) "
            f"cylinder(d={PIN_D+0.15},h={BLOCK_W+2});",
            f"  translate([{x},-0.01,{zc}]) rotate([-90,0,0]) "
            f"cylinder(d={p},h={POCKET_DEPTH});"]
        for sx in slot_xs():
            out.append(f"  translate([{x+sx-LEG_SLOT/2:.2f},-0.01,{zc}]) "
                       f"cube([{LEG_SLOT},{LEG_SLOT_L+0.01},{BAR_H}]);")
        for mx in mark_xs(i):
            out.append(f"  translate([{mx:.2f},{MARK_Y},-1]) "
                       f"cube([{MARK},{MARK},{MARK_DEPTH+1}]);")
    out.append("}")
    out += tab_scad()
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
    lo, hi = jaw_window()
    for i, d in enumerate(TAB_HOLES):
        print("tab tongue %d: hole %.2f, width %.2f, %d marks; washer rim %.2f "
              "over base; stretch at edge if true %.1f %%" % (
                  i + 1, d, tongue_w(d), i + 1,
                  WASHER_OD / 2 - hole_from_base(d),
                  max(0.0, (TAB_PIN - d) / d * 100)))
    print("jaws %.1f back from the base's edge, window %.2f..%.2f" % (
        JAW_BACK, lo, hi))
    print("front needed %.2f (rule %.2f), target %.2f by stop ring" % (
        front_need(), FRONT_MIN, PIN_FRONT))
    for pin_l in (TAB_PIN_L - PIN_L_TOL, TAB_PIN_L, TAB_PIN_L + PIN_L_TOL):
        print("  pin %.2f: " % pin_l + ", ".join(
            "plate %.1f front %.2f back %.2f" % (
                t, front_for(pin_l, t), pin_l - t - front_for(pin_l, t))
            for t in TAB_T_RANGE + (TAB_T,)))
    fn, fb = edge_pressure(need_n(), FOREARM_LEVER)
    tn, tb = edge_pressure(hang_n(), test_lever())
    print("forearm: %.3f N on the pin, lever %.3f mm: %.1f / %.1f MPa "
          "(front / back face)" % (need_n(), FOREARM_LEVER, fn, fb))
    print("test: %d g = %.3f N, lever %.3f mm: %.1f / %.1f MPa, %.0f %% of "
          "the forearm" % (TAB_HANG_G, hang_n(), test_lever(), tn, tb,
                           100 * tn / fn))
    if fn > EDGE_LIMIT:
        print("NOTE: forearm edge %.1f MPa is over my %.0f; the test will "
              "show what that wall does at it" % (fn, EDGE_LIMIT))
    for name, b in bodies():
        print("%-12s x %.1f..%.1f  y %.1f..%.1f  z %.1f..%.1f" % ((name,) + b))
    print(HAND_NOTE)
    with open("pin_coupon.scad", "w") as f:
        f.write(scad())
    print("FAIL: " + "; ".join(bad) if bad else "all checks pass")
    raise SystemExit(1 if bad else 0)
