"""Pin and spring test piece for my finger knuckles, version 6.

Why: the finger and palm are drawn round a 3 mm hardened dowel (DIN 6325 m6),
pressed into one part and running in the other. How big a printed hole must be
for each fit in PAHT-CF is not on any page I have read; it depends on the
printer, the nozzle and the orientation. So small bars are printed first and
a pin is tried in every hole by hand before the fingers are printed.

What changed from version 5: a fourth body, the tab plate. My forearm layout
(version 8) holds the 1.5 mm guide pin under the outer thumb line in a printed
tab 2 mm thick, with 1.0 mm of wall round the pin on the side the line pushes
and only 0.5 mm on the side toward the turning tube, to keep 1.0 mm of air to
the tube. Half a millimetre is about one printed line, so whether that wall
prints closed and survives a pressed pin is not known. The plate has three
tongues, each with one hole at the tab's own walls: 0.5 mm to the tongue's tip,
1.0 mm to each side. The holes bracket a press fit for a 1.5 mm pin. Nothing
else changed: bars, pockets, slots and marks are version 5's.

What changed in version 5, kept: pocket marks 1.5 x 1.5 mm, 0.8 deep, centred
under each pocket's own mouth on the face opposite the slots.

Still open: all three pockets share one slot width, 0.6 mm, which is the
finger's and has not been printed either. If a leg will not drop into a 0.6
slot on the bench, the finger's slots are wrong too. The 1.5 mm dowel itself
has no page opened yet; TAB_PIN is the nominal size from my layout.

What the person at the bench reports back, per hole: does a pin go in by hand,
with a vise, or not at all; does it turn freely, stiffly, or not. For each
pocket: which slot the near leg went into, and whether the far leg, pushed by
hand the way that winds the coil tighter, goes through 90 degrees without
rubbing. "Tighter" is the way in which the turns close up and grip the pin
more. Do not push past 90 degrees: at the palm knuckle the finger asks for 244
of 305 rated. Also: can the 1.5 mm marks be counted by eye.
For each tongue of the tab plate: under a loupe before the pin goes in, is the
0.5 mm wall at the tip closed all the way through its 2 mm, or are there gaps;
does the pin go in by hand, with a vise, or not at all; after it is in, is the
tip cracked or bulged. Then, with the plate held in a vise by its base, hang
700 g (6.9 N, just over the 6.8 N the line puts on the pin at stall) from a
loop of line on the pin's long end, pulling toward the base, for one minute:
does the pin tilt or the hole open. Nothing here is a measured fit.
"""

HAND_NOTE = (
    "Seen from above, looking down into a pocket, with the side carrying its "
    "marks toward you: a right-hand helix (turns clockwise going in, like an "
    "ordinary screw) puts its near leg in the slot on the left; a left-hand "
    "helix puts it in the slot on the right. This is read off the solid at "
    "Lamport, not off a spring. Whether Gutekunst's L is the left-hand helix "
    "is still to be seen.")
# The slots run from the bore toward the face opposite the marks, so with the
# marks toward you the slots point away. Left = -x, right = +x, as in v4.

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

# Tab plate: the guide pin's tab from forearm layout v8, printed flat.
TAB_PIN = 1.5               # guide pin, nominal (page not opened yet)
TAB_T = 2.0                 # tab thickness, the pin's length in the print
TAB_THIN = 0.5              # wall toward the turning tube, at the tongue's tip
TAB_THICK = 1.0             # wall on the loaded side, here each side
TAB_HOLES = [1.40, 1.45, 1.50]  # bracket a press for a 1.5 mm pin
LINE_W = 0.42               # one extruded line of a 0.4 nozzle; the thin
                            # wall must hold at least one, or it is not printed
TAB_BASE = 6.0              # base the tongues stand out of, held in a vise
TAB_TONGUE_GAP = 3.0        # between tongues, room to see each tip
TAB_MARK = 1.0              # dimples on the base naming the tongue, 1..3
TAB_MARK_DEPTH = 0.6        # leaves 1.4 of 2.0 under each
TAB_MARK_GAP = 0.6          # between one tongue's dimples
TAB_HANG_G = 700            # bench pull, over the 6.8 N at stall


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
    return d + 2 * TAB_THICK


def tongue_len(d):
    # from the base's edge to the tip: thick wall behind, hole, thin wall
    return TAB_THICK + d + TAB_THIN


def tab_xs():
    """Left edge of each tongue."""
    xs, x = [], TAB_THICK
    for d in TAB_HOLES:
        xs.append(x)
        x += tongue_w(d) + TAB_TONGUE_GAP
    return xs


def tab_len():
    return tab_xs()[-1] + tongue_w(TAB_HOLES[-1]) + TAB_THICK


def tab_y0():
    return block_y0() + BAR_H + GAP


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


def check_tab():
    bad = []
    if TAB_THIN < LINE_W:
        bad.append(f"tab thin wall {TAB_THIN} under one line {LINE_W}")
    if abs(TAB_THIN - 0.5) > 1e-9 or abs(TAB_THICK - 1.0) > 1e-9:
        bad.append("tab walls are not forearm v8's 0.5 / 1.0")
    if abs(TAB_T - 2.0) > 1e-9:
        bad.append("tab thickness is not forearm v8's 2.0")
    if not (min(TAB_HOLES) < TAB_PIN <= max(TAB_HOLES)):
        bad.append("tab holes do not bracket the pin for a press")
    if TAB_TONGUE_GAP < MIN_WALL:
        bad.append("tongues too close to see each tip")
    if TAB_T - TAB_MARK_DEPTH < MIN_WALL:
        bad.append("tab marks leave too thin a floor")
    n = len(TAB_HOLES)
    # marks sit on the base, so a group may spill past its tongue, but two
    # neighbouring groups must stay 1 mm apart to be told apart
    span = n * TAB_MARK + (n - 1) * TAB_MARK_GAP
    if span > tongue_w(min(TAB_HOLES)) + TAB_TONGUE_GAP - 2 * MARK_GAP:
        bad.append("tab marks of neighbouring tongues run together")
    if tab_xs()[-1] + tongue_w(TAB_HOLES[-1]) / 2 + span / 2 > tab_len():
        bad.append("tab marks run off the base")
    if TAB_BASE < 2 * TAB_MARK + MIN_WALL:
        bad.append("tab base too narrow for marks and a vise")
    if TAB_HANG_G * 9.81 / 1000 < 6.8:
        bad.append("bench pull under the 6.8 N at stall")
    return bad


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
    if LEG_SLOT_L > POCKET_DEPTH + 1e-9:
        bad.append("leg slot runs behind the pocket floor")
    if POCKET_DEPTH + WIRE / 2 > SPRING_LEN - WIRE / 2:
        bad.append("far leg not outside the mouth")
    if SPRING_LEN - WIRE - POCKET_DEPTH < 0.5:
        bad.append("far leg too near the block face")
    if not (min(PRESS) < PIN_D <= max(PRESS)) or min(RUN) <= PIN_D:
        bad.append("brackets do not straddle the pin")
    # pocket marks: on the face without slots (z = 0 before standing), below
    # the pocket floor so only the pin bore is behind them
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
        # each group must sit nearer its own mouth than any other: it must lie
        # inside half a pitch either side of it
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


def tab_scad():
    """Base along x, tongues standing out toward +y, holes vertical."""
    y0 = tab_y0()
    s = ["// tab plate: guide pin tab of forearm v8, printed flat, 2 mm",
         f"translate([0,{y0},0]) difference() {{", "  union() {",
         f"    cube([{tab_len():.2f},{TAB_BASE},{TAB_T}]);"]
    for x, d in zip(tab_xs(), TAB_HOLES):
        s.append(f"    translate([{x:.2f},{TAB_BASE - 0.01},0]) "
                 f"cube([{tongue_w(d):.2f},{tongue_len(d) + 0.01:.2f},{TAB_T}]);")
    s.append("  }")
    for i, (x, d) in enumerate(zip(tab_xs(), TAB_HOLES)):
        # hole centre: TAB_THICK + d/2 from the base, TAB_THIN + d/2 from tip
        cx = x + tongue_w(d) / 2
        cy = TAB_BASE + TAB_THICK + d / 2
        s.append(f"  translate([{cx:.3f},{cy:.3f},-1]) "
                 f"cylinder(d={d},h={TAB_T + 2});")
        # i+1 dimples on the base's top face, centred on the tongue
        n = i + 1
        span = n * TAB_MARK + (n - 1) * TAB_MARK_GAP
        for k in range(n):
            mx = cx - span / 2 + k * (TAB_MARK + TAB_MARK_GAP)
            s.append(f"  translate([{mx:.2f},{TAB_BASE / 2 - TAB_MARK / 2},"
                     f"{TAB_T - TAB_MARK_DEPTH}]) "
                     f"cube([{TAB_MARK},{TAB_MARK},{TAB_MARK_DEPTH + 1}]);")
    s.append("}")
    return s


def scad():
    out = ["// pin_coupon.scad, written by sim/pin_coupon.py v6", "$fn=96;"]
    labels = {"bar A": "bar A: hole axis horizontal, printed flat",
              "bar B": "bar B: hole axis vertical, stands on a mouth face"}
    for name, upright, y0 in bar_places():
        out += bar(labels[name], upright, y0)
    y0 = block_y0()
    # drawn lying (mouths at y=0, slots toward +z), then stood on its back face
    out += ["// pocket block for T-16067, stands on its back face, mouths up",
            f"translate([0,{y0},{BLOCK_W}]) rotate([-90,0,0]) difference() {{",
            f"  cube([{pocket_len()},{BLOCK_W},{BAR_H}]);"]
    for i, p in enumerate(POCKETS):
        x = pocket_x(i)
        zc = BAR_H / 2
        out += [
            f"  translate([{x},-1,{zc}]) rotate([-90,0,0]) "
            f"cylinder(d={PIN_D+0.15},h={BLOCK_W+2});",     # 3.15 running bore
            f"  translate([{x},-0.01,{zc}]) rotate([-90,0,0]) "
            f"cylinder(d={p},h={POCKET_DEPTH});"]
        # near leg slots: tangent to the coil on each side, from the axis out
        # through the side face, open at the mouth, ending at the pocket floor
        for sx in slot_xs():
            out.append(f"  translate([{x+sx-LEG_SLOT/2:.2f},-0.01,{zc}]) "
                       f"cube([{LEG_SLOT},{LEG_SLOT_L+0.01},{BAR_H}]);")
        # 1..3 marks name the pocket, centred under its mouth, cut into the
        # face opposite the slots (z = 0), MARK_Y below the mouths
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
    print("wall behind a mark to the pin bore %.2f mm" % (
        BAR_H / 2 - (PIN_D + 0.15) / 2 - MARK_DEPTH))
    for i, d in enumerate(TAB_HOLES):
        print("tab tongue %d: hole %.2f, walls %.1f tip / %.1f sides and base, "
              "%.1f thick, %d marks" % (i + 1, d, TAB_THIN, TAB_THICK, TAB_T,
                                        i + 1))
    print("tab pull %d g = %.2f N" % (TAB_HANG_G, TAB_HANG_G * 9.81 / 1000))
    for name, b in bodies():
        print("%-12s x %.1f..%.1f  y %.1f..%.1f  z %.1f..%.1f" % ((name,) + b))
    print(HAND_NOTE)
    with open("pin_coupon.scad", "w") as f:
        f.write(scad())
    print("FAIL: " + "; ".join(bad) if bad else "all checks pass")
    raise SystemExit(1 if bad else 0)
