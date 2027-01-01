"""Pin and spring test piece for my finger knuckles, version 11.

Why: a printed PAHT-CF hole's fit on a hardened dowel is on no page, so
pins are tried in printed bars first. Bench steps: sim/pin_coupon_steps.py;
the print file: sim/pin_coupon_scad.py, which runs these checks first.
v11 (v10 review): ring 1.60, eight whole 0.2 mm layers like every other
height, checked at +-0.05 (step 0 measures it); the cap may dent up to 0.10
and the ring is used only where ring + dent stays inside the room; weight by
the table row at or above the measured plate, and a plate outside 2.50..2.70
gets no weight and is not tested; backing block width checked; ring and dent
tolerances must be above 0. Left: the cap is a plain disc with nothing to
centre it (any place on the ring is fine, the neighbour check takes the
whole disc); the ring reaches past the tongue's tip; the next tongue has
nothing behind it while a pin is pressed. The ordered pins' page is unread.
"""

PIN_D = 3.0            # DIN 6325 m6 nominal
PRESS_L = 2.0 + 2.0         # both cheeks of finger v5: pin pressed
RUN_L = 3.4                 # tongue of finger v5: pin turns here
PRESS = [2.85, 2.90, 2.95, 3.00]
RUN = [3.10, 3.15, 3.20]
WIRE = 0.4                  # Gutekunst T-16067: d 0.4, Di 4.0, Lk0 4.7
SPRING_OD = 4.0 + 2 * WIRE
SPRING_LEN = 4.7
STAND_OUT = 1.0             # coil out of the mouth: far leg clear
POCKETS = [5.0, 5.2, 5.4]   # bore round the coil; 5.2 is the finger's
POCKET_DEPTH = SPRING_LEN - STAND_OUT
LEG_SLOT = 0.6              # 0.4 leg; as the finger's slots (unprinted)
LEG_X = SPRING_OD / 2 - WIRE / 2  # a tangential leg's centre off the axis
LEG_SLOT_L = POCKET_DEPTH   # near leg leaves at the floor
BLOCK_W = 13.0              # pocket block height as printed
PITCH = 7.0
P_PITCH = 8.4               # pocket to pocket
MIN_WALL = 1.2              # three 0.4 mm lines
BAR_H = 8.0
NOTCH = 0.8                 # bar notches: cut into an edge, as in v4
MARK = 1.5                  # pocket marks: square, counted by eye
MARK_MIN = 1.5              # smallest mark I accept; 0.8 may not read
MARK_GAP = 1.0              # between marks of one pocket
MARK_DEPTH = 0.8
MARK_Y = 7.0                # top of a pocket's marks
GAP = 5.0                   # between bodies on the bed
LAYER = 0.2                 # print layer every height is counted in

# Tab plate: the guide pin's tab from forearm layout v10, printed flat,
# loaded face (dimples, washer, line) up, as the cradle must be printed.
TAB_PIN = 1.5               # DIN 6325 h6, 1.494..1.500 (as asked)
TAB_PIN_L = 5.0
PIN_L_TOL = 0.15            # js14 at 5 mm, Ganter's DIN 6325 table
PIN_CROWN = 0.23            # crowned end; Aspen's 1.5 x 5 page agrees
PIN_STEP = 0.59             # stepped end, scaled from Ganter; Aspen 0.5
FRONT_MIN = 1.55            # least front for washer and loop (checked)
TAB_T = 2.6                 # forearm tab thickness as drawn
TAB_T_RANGE = (2.5, 2.7)    # as it may print; outside it, not tested
TAB_THIN = 0.8              # wall toward the tube: the tongue's tip
TAB_THICK = 1.0             # loaded wall: each side of the tongue
LEAST_WALL = 0.8            # my rule for any printed wall
TAB_HOLES = [1.45, 1.50, 1.55]  # press, line-on-line, slide
LINE_W = 0.42               # one extruded line of a 0.4 nozzle
TAB_BASE = 8.0              # base, the only part in the vise
JAW_BACK = 1.4              # jaws end this far back from base's edge
JAW_WINDOW = 0.3            # least room each side of JAW_BACK
TAB_TONGUE_GAP = 5.5        # room for a tongue's three dimples
TAB_END = 3.0               # base past the end tongues, for dimples
TAB_MARK = 1.5              # dimples on the base naming the tongue
TAB_MARK_DEPTH = 0.6
TAB_MARK_GAP = 1.0          # between one tongue's dimples
TAB_HANG_G = 710            # bench weight at the drawn 2.6 plate
TEST_OVER = 1.05            # least share of the drawn forearm's edge
SHANKS = (1.30, 1.60)       # drill shanks tried in a hole, 0.05 apart

# Pressing pieces, printed with the rest.
RING_H = 1.60               # stop ring: eight whole layers, inside 1.55..1.81
RING_TOL = 0.05             # what step 0 accepts; outside it, ring off
RING_ID = 1.9               # clears the pin
RING_OD = 3.4               # inside the narrowest tongue's 3.45
CAP_D = 6.0                 # press cap: jaw meets it, not a neighbour
CAP_T = 3.0
CAP_DENT = 0.10             # most the pin's end may sink into the cap
BACK_T = 4.0                # backing block: deeper than any back end
BACK_HOLE = 2.2             # takes the pin's end; tip wall rests on half
BACK_W = 10.0

# The load, from forearm layout v10 and wrist v16.
T_STALL = 47.5              # outer thumb line at stall, N
PIN_SHARE = 0.1424          # share of the pull on the guide pin
LINE_OFF = 0.75             # forearm's line from the tab's face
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


def hole_cx():
    return [x + tongue_w(d) / 2 for x, d in zip(tab_xs(), TAB_HOLES)]


def tab_len():
    return tab_xs()[-1] + tongue_w(TAB_HOLES[-1]) + TAB_END


def tab_y0():
    return block_y0() + BAR_H + GAP


def washer_c():
    return (tab_len() + GAP + WASHER_OD / 2, tab_y0() + WASHER_OD / 2)


def ring_c():
    cx, cy = washer_c()
    return (cx + WASHER_OD / 2 + GAP + RING_OD / 2, cy)


def cap_c():
    cx, cy = ring_c()
    return (cx + RING_OD / 2 + GAP + CAP_D / 2, cy + CAP_D / 2 - RING_OD / 2)


def back_x0():
    cx, _ = cap_c()
    return cx + CAP_D / 2 + GAP


def edge_pressure(force, lever, d=TAB_PIN, t=TAB_T):
    """(front face, back face) MPa; lever to the plate's middle."""
    p = force / (d * t)
    return p * (1 + 6 * lever / t), p * (6 * lever / t - 1)


def need_n():
    return PIN_SHARE * T_STALL


def hang_n(g=TAB_HANG_G):
    return g * 9.81 / 1000


def forearm_lever(t=TAB_T):
    return LINE_OFF + t / 2


def test_lever(t=TAB_T):
    return WASHER_T + LINE_D / 2 + t / 2


def forearm_edge(t=TAB_T):
    return edge_pressure(need_n(), forearm_lever(t), t=t)[0]


def test_edge(t=TAB_T, g=TAB_HANG_G):
    return edge_pressure(hang_n(g), test_lever(t), t=t)[0]


def grams_for(t):
    """Least g, to 10 up: TEST_OVER of drawn forearm, and the pin's share."""
    per_g = test_edge(t, 1.0)
    g = max(TEST_OVER * forearm_edge(TAB_T) / per_g, need_n() / 9.81e-3)
    return int(-(-g // 10) * 10)


def plates():
    lo, hi = TAB_T_RANGE
    return [round(lo + 0.05 * k, 2) for k in range(int(round((hi - lo) / 0.05)) + 1)]


def row_for(t):
    """The table row at or above a measured plate; None outside the range."""
    lo, hi = TAB_T_RANGE
    if t < lo - 1e-9 or t > hi + 1e-9:
        return None
    return min(r for r in plates() if r >= t - 1e-9)


def grams_measured(t):
    """Weight for a plate as measured, or None: that plate is not tested."""
    r = row_for(t)
    return None if r is None else grams_for(r)


def room(pin_l, t, step=None):
    return pin_l - t - (PIN_STEP if step is None else step)


def front_for(pin_l, t, step=None, ring=None, dent=None):
    """Ring used only if, with the cap dented, the step stays out."""
    step = PIN_STEP if step is None else step
    ring = RING_H if ring is None else ring
    dent = CAP_DENT if dent is None else dent
    r = room(pin_l, t, step)
    return ring if FRONT_MIN <= ring and ring + dent <= r + 1e-9 else r


def front_need():
    """Washer, one strand and 0.5 over; full width 0.2 past the loop."""
    return max(WASHER_T + LINE_D + 0.5, WASHER_T + LINE_D + 0.2 + PIN_CROWN)


def neighbour_gap():
    """Pressed pin's centre to the nearest edge of a neighbour's pin."""
    cx = hole_cx()
    return min(b - a for a, b in zip(cx, cx[1:])) - TAB_PIN / 2


def tip_rest():
    """Least width of the tip wall resting on the backing block."""
    return min(d / 2 + TAB_THIN for d in TAB_HOLES) - BACK_HOLE / 2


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
                                  ("stop ring", ring_c(), RING_OD, RING_H),
                                  ("press cap", cap_c(), CAP_D, CAP_T)):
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


def whole_layers(h):
    return abs(h / LAYER - round(h / LAYER)) < 1e-6


def check_pin():
    """Over the pins, plates and rings the bench may have."""
    bad = []
    if front_need() > FRONT_MIN + 1e-9:
        bad.append(f"washer and loop need {front_need():.2f} in front, "
                   f"step 0 allows {FRONT_MIN}")
    if RING_TOL <= 0 or CAP_DENT <= 0:
        bad.append("ring tolerance and cap dent must be above 0")
    for pin_l in (TAB_PIN_L - PIN_L_TOL, TAB_PIN_L, TAB_PIN_L + PIN_L_TOL):
        for t in TAB_T_RANGE + (TAB_T,):
            for ring in (RING_H - RING_TOL, RING_H, RING_H + RING_TOL):
                f = front_for(pin_l, t, ring=ring)
                deepest = f + (CAP_DENT if f == ring else 0.0)
                if f < FRONT_MIN - 1e-9:
                    bad.append(f"pin {pin_l:.2f} in plate {t}: front {f:.2f} "
                               f"under {FRONT_MIN}")
                if pin_l - t - deepest < PIN_STEP - 1e-9:
                    bad.append(f"pin {pin_l:.2f} in plate {t}: step in plate")
                if pin_l - t - f > BACK_T - 0.5:
                    bad.append(f"pin {pin_l:.2f}: back end reaches the bench")
    # the ring as step 0 accepts it, dented, must fit the nominal pin and plate
    lo, hi = RING_H - RING_TOL, RING_H + RING_TOL
    if not whole_layers(RING_H):
        bad.append(f"ring {RING_H} is not whole {LAYER} mm layers")
    if lo < FRONT_MIN - 1e-9:
        bad.append(f"ring may be {lo:.2f}, under {FRONT_MIN}")
    if hi + CAP_DENT > room(TAB_PIN_L, TAB_T) + 1e-9:
        bad.append(f"ring {hi:.2f} with a {CAP_DENT} dent is over the room "
                   f"{room(TAB_PIN_L, TAB_T):.2f}")
    lo_j, hi_j = jaw_window()
    if JAW_BACK < lo_j + JAW_WINDOW - 1e-9 or JAW_BACK > hi_j - JAW_WINDOW + 1e-9:
        bad.append(f"jaws {JAW_BACK} back, window {lo_j:.2f}..{hi_j:.2f}")
    if RING_OD > tongue_w(min(TAB_HOLES)) - 0.05 + 1e-9:
        bad.append("stop ring wider than the narrowest tongue")
    if RING_ID <= TAB_PIN + 0.2 or (RING_OD - RING_ID) / 2 < 2 * LINE_W - 0.1:
        bad.append("stop ring hole or wall wrong")
    if CAP_D / 2 + 1.0 > neighbour_gap():
        bad.append(f"press cap reaches within 1 mm of a neighbour's pin "
                   f"({neighbour_gap():.2f} off)")
    if CAP_D < RING_OD + 1.0:
        bad.append("press cap does not cover the ring")
    if CAP_T < 1.5 or CAP_T < 3 * CAP_DENT:
        bad.append("press cap too thin for a neighbour's pin end or a dent")
    if BACK_HOLE < TAB_PIN + 0.5 - 1e-9:
        bad.append("backing hole grips the pin's end")
    if tip_rest() < TAB_THIN / 2 - 1e-9:
        bad.append(f"tip wall rests on {tip_rest():.2f} of {TAB_THIN}")
    if BACK_W < BACK_HOLE + 2 * MIN_WALL or \
            BACK_W < max(tongue_w(d) for d in TAB_HOLES) + 2 * MIN_WALL:
        bad.append(f"backing block {BACK_W} too narrow for its hole or a tongue")
    for h, name in ((WASHER_T, "washer"), (TAB_T, "plate"), (CAP_T, "cap"),
                    (BACK_T, "backing block")):
        if not whole_layers(h):
            bad.append(f"{name} {h} is not whole {LAYER} mm layers")
    return bad


def check_table():
    """Every measured plate gets 105 % from its row; outside gets nothing."""
    bad = []
    lo, hi = TAB_T_RANGE
    goal = TEST_OVER * forearm_edge(TAB_T)
    k = 0
    while lo + 0.01 * k <= hi + 1e-9:
        t = round(lo + 0.01 * k, 2)
        g = grams_measured(t)
        if g is None or test_edge(t, g) < goal - 1e-9 or hang_n(g) < need_n():
            bad.append(f"measured plate {t}: table weight {g} short")
        k += 1
    for t in (round(lo - 0.01, 2), round(hi + 0.01, 2)):
        if grams_measured(t) is not None:
            bad.append(f"plate {t} outside the range still gets a weight")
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
    if not (SHANKS[0] < min(TAB_HOLES) and SHANKS[1] >= max(TAB_HOLES)):
        bad.append("drill shanks do not span the tab holes")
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
    # the test must not be easier than the forearm, at any plate that prints
    for t in plates():
        if test_lever(t) < forearm_lever(t):
            bad.append(f"plate {t}: loop nearer than the forearm's line")
        if test_edge(t) < forearm_edge(t) - 1e-9:
            bad.append(f"plate {t}: {TAB_HANG_G} g under a forearm as thick")
    if grams_for(TAB_T) > TAB_HANG_G:
        bad.append(f"drawn plate needs {grams_for(TAB_T)} g, over {TAB_HANG_G}")
    if WASHER_ID <= TAB_PIN or (WASHER_OD - WASHER_ID) / 2 < MIN_WALL:
        bad.append("washer hole or wall wrong")
    if WASHER_T < 3 * LAYER - 1e-9:
        bad.append("washer under three 0.2 mm layers")
    return bad + check_table() + check_pin()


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
    print("front needed %.2f (rule %.2f); stop ring %.2f +- %.2f, cap dent up "
          "to %.2f; room for pin %.2f in plate %.1f: %.2f" % (
              front_need(), FRONT_MIN, RING_H, RING_TOL, CAP_DENT, TAB_PIN_L,
              TAB_T, room(TAB_PIN_L, TAB_T)))
    for pin_l in (TAB_PIN_L - PIN_L_TOL, TAB_PIN_L, TAB_PIN_L + PIN_L_TOL):
        print("  pin %.2f: " % pin_l + ", ".join(
            "plate %.1f front %.2f%s back %.2f" % (
                t, front_for(pin_l, t),
                "" if front_for(pin_l, t) == RING_H else " (caliper)",
                pin_l - t - front_for(pin_l, t))
            for t in TAB_T_RANGE + (TAB_T,)))
    print("press cap %.1f across, %.1f thick; neighbour's pin edge %.2f off; "
          "backing hole %.1f in a %.0f block, tip wall rests on %.2f of %.1f" % (
              CAP_D, CAP_T, neighbour_gap(), BACK_HOLE, BACK_W, tip_rest(),
              TAB_THIN))
    fn = forearm_edge(TAB_T)
    fb = edge_pressure(need_n(), forearm_lever())[1]
    print("forearm as drawn: %.3f N on the pin, lever %.3f mm: %.2f / %.2f MPa "
          "(front / back face)" % (need_n(), forearm_lever(), fn, fb))
    print("weight table (at least %.0f %% of the drawn forearm, %.2f MPa). "
          "Take the row at or above the measured plate; a plate under %.2f "
          "or over %.2f is not tested:" % (100 * TEST_OVER, TEST_OVER * fn,
                                          TAB_T_RANGE[0], TAB_T_RANGE[1]))
    for t in plates():
        g = grams_for(t)
        print("  plate %.2f: hang %d g -> %.2f MPa; %d g is %.1f %% of the "
              "drawn forearm, %.1f %% of a forearm %.2f thick" % (
                  t, g, test_edge(t, g), TAB_HANG_G,
                  100 * test_edge(t) / fn, 100 * test_edge(t) / forearm_edge(t),
                  t))
    if fn > EDGE_LIMIT:
        print("NOTE: forearm edge %.1f MPa is over my %.0f; the test will "
              "show what that wall does at it" % (fn, EDGE_LIMIT))
    for name, b in bodies():
        print("%-12s x %.1f..%.1f  y %.1f..%.1f  z %.1f..%.1f" % ((name,) + b))
    print("FAIL: " + "; ".join(bad) if bad else "all checks pass")
    raise SystemExit(1 if bad else 0)
