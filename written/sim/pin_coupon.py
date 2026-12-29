"""Pin and spring test piece for my finger knuckles, version 8.

Why: how big a printed PAHT-CF hole must be for a press or a running fit on
a hardened dowel is on no page I have read; it depends on the printer. So
small bars are printed and a pin tried in every hole before the fingers.

What changed from version 7 (its review, 29 Dec):
- The pin goes in as in the forearm: from the loaded face (the dimpled one,
  where washer and line go), stepped end leading, until 1.75 mm stands out of
  that face and 0.65 out of the back, so the 0.59 step is behind the plate
  and full width runs through all 2.6 mm, as in the forearm. Version 7 left
  the step inside the hole.
- The vise jaws end 1.0 mm back from the base's edge, on the base, so the
  washer's rim (0.33 to 0.38 mm over the base) is in air, not on a jaw.
- The order of the pins is set, so no pin stands below the one being loaded
  and in the way of the line: see the steps.
- The load share is 0.1424, the pin at 36.25 as forearm v10 and wrist v16
  have it, of the 47.5 N stall pull all three files now use.
- The plate stands for the forearm only if the cradle is printed with the
  tab's line face up, as this plate's loaded face is: a rule for forearm v11.

Crown 0.23 and step 0.59 are the lengths the v7 review used; I have not read
them on a maker's page, so they are open until the pins are measured.

Still open: PAHT-CF's elongation at break (the press is the test); the one
slot width, 0.6 mm, is the finger's and unprinted. Whether drill shanks
in 0.05 mm steps are at the bench is not known.

What the person at the bench reports back, per hole of the bars: does a pin go
in by hand, with a vise, or not at all; does it turn freely, stiffly, or not.
For each pocket: which slot the near leg went into, and whether the far leg,
pushed by hand the way that closes the turns onto the pin, goes through 90
degrees without rubbing. Not past 90. Can the 1.5 mm marks be counted by eye.

For each tongue of the tab plate (tongue 1 has one dimple, 2 two, 3 three):
1. Under a loupe, is the 0.8 mm tip wall closed all through its 2.6 mm.
2. The largest drill shank (1.30, 1.35 ... 1.60 mm) that goes into the hole by
   hand, without turning. That is the hole as printed.
3. Press a 1.5 x 5 mm DIN 6325 pin in from the dimpled face, stepped end
   first, until 1.75 mm stands out of the dimpled face (crowned end) and 0.65
   out of the back (caliper depth rod). By hand, with a vise, or not at
   all. After: is the tip or a side cracked or bulged.
4. Slide the washer onto the crowned end, against the dimpled face. Stand the
   plate in the vise by its base only, long edge upright, with the end of the
   jaws 1.0 mm back from the base's edge, so the tongues and the washer stand
   in air. Tie a loop of the 0.45 mm line round the pin against the washer
   and hang 700 g from it, straight down, for one minute. Does the pin tilt,
   the hole open, or the lower side crack.
Order, so that no pin stands below the loaded one: press pin 2 only, clamp
with tongue 1 at the bottom, test tongue 2. Press pin 1, same way up, test
tongue 1. Press pin 3, turn the plate so tongue 3 is at the bottom, test it.
Nothing here is a measured fit.
"""

HAND_NOTE = (
    "Seen from above, looking down into a pocket, with the side carrying its "
    "marks toward you: a right-hand helix (turns clockwise going in, like an "
    "ordinary screw) puts its near leg in the slot on the left; a left-hand "
    "helix puts it in the slot on the right. This is read off the solid at "
    "Lamport, not off a spring. Whether Gutekunst's L is the left-hand helix "
    "is still to be seen.")
# Slots point away from the marks. Left = -x, right = +x, as in v4.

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
LEG_SLOT_L = POCKET_DEPTH          # near leg leaves at the inner end, on the floor
BLOCK_W = 13.0              # pocket block, along the coil axis (its height as printed)
PITCH = 7.0
P_PITCH = 8.4               # pocket to pocket
MIN_WALL = 1.2              # three 0.4 mm lines
BAR_H = 8.0
NOTCH = 0.8                 # bar notches: cut into an edge, kept as in v4
MARK = 1.5                  # pocket marks: square face, to be counted by eye
MARK_MIN = 1.5              # smallest mark I accept; 0.8 may not read
MARK_GAP = 1.0              # between marks of one pocket
MARK_DEPTH = 0.8            # into the side face; wall to the pin bore stays
MARK_Y = 7.0                # top edge of a pocket's marks, below the mouths
GAP = 5.0                   # between bodies on the bed

# Tab plate: the guide pin's tab from forearm layout v10, printed flat,
# loaded face (dimples, washer, line) up, as the cradle must be printed.
TAB_PIN = 1.5               # DIN 6325 h6, 1.494..1.500 (as asked, 1.5 x 5)
TAB_PIN_L = 5.0
PIN_CROWN = 0.23            # crowned end, as the v7 review took it; open
PIN_STEP = 0.59             # stepped end, as the v7 review took it; open
PIN_FRONT = 1.75            # out of the loaded face; the rest out the back
TAB_T = 2.6                 # forearm tab thickness
TAB_THIN = 0.8              # wall toward the tube: the tongue's tip
TAB_THICK = 1.0             # loaded wall: each side of the tongue
LEAST_WALL = 0.8            # my rule for any printed wall
TAB_HOLES = [1.45, 1.50, 1.55]  # one press, one line-on-line, one slide
LINE_W = 0.42               # one extruded line of a 0.4 nozzle
TAB_BASE = 8.0              # base, the only part in the vise
JAW_BACK = 1.0              # jaws end this far back from the base's edge
TAB_TONGUE_GAP = 5.5        # room for each tongue's three 1.5 mm dimples
TAB_END = 3.0               # base past the end tongues, for their dimples
TAB_MARK = 1.5              # dimples on the base naming the tongue, 1..3
TAB_MARK_DEPTH = 0.6        # leaves 2.0 of 2.6 under each
TAB_MARK_GAP = 1.0          # between one tongue's dimples
TAB_HANG_G = 700            # bench weight

# The load, from forearm layout v10 and wrist v16.
T_STALL = 47.5              # outer thumb line at stall, N (all three files)
PIN_SHARE = 0.1424          # share of the pull on the guide pin at 36.25
FOREARM_LEVER = 0.75 + TAB_T / 2   # line 0.75 from the tab's face, to the middle
LINE_D = 0.45               # the thicker of the two lines I may use
WASHER_T = 0.8              # printed washer: sets the loop off the plate
WASHER_ID = 1.7             # slides over the 1.5 pin
WASHER_OD = 4.2
EDGE_LIMIT = 10.0           # my printed limit, MPa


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


def pocket_x(i):
    return P_PITCH * (i + 1)


def rot_x90(p):
    # OpenSCAD rotate([90,0,0]): y' = -z, z' = y
    x, y, z = p
    return (x, -z, y)


def stand_block(p):
    # OpenSCAD rotate([-90,0,0]) then up by BLOCK_W: y' = z, z' = BLOCK_W - y.
    # The back face (y = BLOCK_W) goes to the bed, the mouths (y = 0) to the top.
    x, y, z = p
    return (x, z, BLOCK_W - y)


def box_corners(x0, y0, z0, dx, dy, dz):
    return [(x0 + a * dx, y0 + b * dy, z0 + c * dz)
            for a in (0, 1) for b in (0, 1) for c in (0, 1)]


def tongue_w(d):
    # across the tongue: the two loaded-side walls, one each side
    return d + 2 * TAB_THICK


def tongue_len(d):
    # from the base's edge to the tip: 1.0 behind, hole, 0.8 at the tip
    return TAB_THICK + d + TAB_THIN


def hole_from_base(d):
    """Hole centre's distance out from the base's edge."""
    return TAB_THICK + d / 2


def tab_xs():
    """Left edge of each tongue."""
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
    """Washer centre on the bed, beyond the tab plate."""
    return (tab_len() + GAP + WASHER_OD / 2, tab_y0() + WASHER_OD / 2)


def edge_pressure(force, lever, d=TAB_PIN, t=TAB_T):
    """Pin in a plate, loaded off the plate's middle (lever to the middle).
    Returns (pressure at the face toward the load, at the back face), MPa."""
    p = force / (d * t)
    return p * (1 + 6 * lever / t), p * (6 * lever / t - 1)


def need_n():
    return PIN_SHARE * T_STALL


def hang_n():
    return TAB_HANG_G * 9.81 / 1000


def test_lever():
    return WASHER_T + LINE_D / 2 + TAB_T / 2


def pin_back():
    return TAB_PIN_L - PIN_FRONT - TAB_T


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
    pts = []
    for p in box_corners(0, 0, 0, pocket_len(), BLOCK_W, BAR_H):
        q = stand_block(p)
        pts.append((q[0], q[1] + block_y0(), q[2]))
    out.append(("pocket block", bbox(pts)))
    pts = box_corners(0, tab_y0(), 0, tab_len(),
                      TAB_BASE + max(tongue_len(d) for d in TAB_HOLES), TAB_T)
    out.append(("tab plate", bbox(pts)))
    cx, cy = washer_c()
    r = WASHER_OD / 2
    out.append(("washer", bbox(box_corners(cx - r, cy - r, 0,
                                           WASHER_OD, WASHER_OD, WASHER_T))))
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


def mark_xs(i):
    """Left edges of pocket i's i+1 marks, the group centred on its mouth."""
    n = i + 1
    span = n * MARK + (n - 1) * MARK_GAP
    x0 = pocket_x(i) - span / 2
    return [x0 + k * (MARK + MARK_GAP) for k in range(n)]


def check_pin():
    """The pin as pressed: full width through the plate, the loop on full
    width, and the washer's rim clear of the jaws."""
    bad = []
    if pin_back() < PIN_STEP - 1e-9:
        bad.append(f"pin's step {PIN_STEP} reaches into the plate "
                   f"(only {pin_back():.2f} out the back)")
    full_front = PIN_FRONT - PIN_CROWN
    loop_top = WASHER_T + LINE_D
    if full_front < loop_top + 0.2:
        bad.append(f"full width ends {full_front:.2f} out, loop reaches "
                   f"{loop_top:.2f}: under 0.2 past it")
    for d in TAB_HOLES:
        rim = WASHER_OD / 2 - hole_from_base(d)   # over the base, mm
        if rim + 0.5 > JAW_BACK:
            bad.append(f"washer rim {rim:.2f} over the base, jaws only "
                       f"{JAW_BACK} back")
    if TAB_BASE - JAW_BACK < 6.0:
        bad.append("too little base left in the jaws")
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
    # the weight must be at least the forearm's pull on the pin
    if hang_n() < need_n():
        bad.append(f"weight {hang_n():.3f} N under the pin's {need_n():.3f} N")
    # and the moment on the plate at least the forearm's, so the test is
    # not easier than the part it stands for
    if test_lever() < FOREARM_LEVER:
        bad.append("loop nearer the plate than the forearm's line")
    if edge_pressure(hang_n(), test_lever())[0] < \
            edge_pressure(need_n(), FOREARM_LEVER)[0]:
        bad.append("test edge pressure under the forearm's")
    if PIN_FRONT < WASHER_T + LINE_D + 0.5:
        bad.append(f"pin stands out {PIN_FRONT:.2f}, too short for washer "
                   "and loop")
    if WASHER_ID <= TAB_PIN or (WASHER_OD - WASHER_ID) / 2 < MIN_WALL:
        bad.append("washer hole or wall wrong")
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
    # bodies must keep at least 1 mm apart on the bed, not merely not overlap
    for i in range(len(bs)):
        for j in range(i + 1, len(bs)):
            a, b = bs[i][1], bs[j][1]
            if (a[2] < b[3] + 1 and b[2] < a[3] + 1 and
                    a[0] < b[1] + 1 and b[0] < a[1] + 1):
                bad.append(f"{bs[i][0]} and {bs[j][0]} closer than 1 mm")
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
        ny = -1 if not upright else L - NOTCH
        for k in range(cnt):
            nx = x - (cnt - 1) * NOTCH + k * 2 * NOTCH - NOTCH / 2
            s.append(f"  translate([{nx:.2f},{ny},{BAR_H-NOTCH}]) "
                     f"cube([{NOTCH},{NOTCH+1},{NOTCH+1}]);")
    s.append("}")
    return s


def tab_scad():
    """Base along x, tongues standing out toward +y, holes vertical."""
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
    cx, cy = washer_c()
    s += ["// washer: sets the loop 0.8 mm off the plate",
          f"translate([{cx:.2f},{cy:.2f},0]) difference() {{",
          f"  cylinder(d={WASHER_OD},h={WASHER_T});",
          f"  translate([0,0,-1]) cylinder(d={WASHER_ID},h={WASHER_T + 2});",
          "}"]
    return s


def scad():
    out = ["// pin_coupon.scad, written by sim/pin_coupon.py v8", "$fn=96;"]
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
    print("far leg clear of face %.2f mm" % (SPRING_LEN - WIRE - POCKET_DEPTH))
    for i in range(len(POCKETS)):
        xs = mark_xs(i)
        print("pocket %d at x %.1f: %d marks %.1f mm, x %.2f..%.2f" % (
            i + 1, pocket_x(i), len(xs), MARK, xs[0], xs[-1] + MARK))
    for i, d in enumerate(TAB_HOLES):
        print("tab tongue %d: hole %.2f, tip %.1f, sides %.1f, %.1f thick, "
              "%d marks of %.1f; washer rim %.2f over base, jaws %.1f back; "
              "stretch at edge if true %.1f %%" % (
                  i + 1, d, TAB_THIN, TAB_THICK, TAB_T, i + 1, TAB_MARK,
                  WASHER_OD / 2 - hole_from_base(d), JAW_BACK,
                  max(0.0, (TAB_PIN - d) / d * 100)))
    print("pin: %.2f out of the loaded face, %.2f out the back; step %.2f "
          "behind the plate with %.2f to spare; full width to %.2f out, loop "
          "to %.2f" % (PIN_FRONT, pin_back(), PIN_STEP, pin_back() - PIN_STEP,
                       PIN_FRONT - PIN_CROWN, WASHER_T + LINE_D))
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
