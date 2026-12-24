"""Palm of one hand for printing, as OpenSCAD text. Version 4.

Writes palm.scad: the palm block (z 0..28) and a 2 mm back lid (z 28..30).
Axes as in palm_layout.py: x across (0 = little-finger edge), y from
wrist (0) to knuckle line (65), z from palm skin (0) to back of hand (30).
What is cut into the block:
- four finger servo pockets and two thumb servo pockets, open to the back;
- a spool pocket in front of each finger servo;
- a tendon path for each finger: down from the spool, a 90 degree turn of
  radius BEND_R, then 2 mm above the palm skin to the knuckle;
- a fork at the knuckle line for each finger's first tongue;
- lid screw holes, a wire trough and a wire notch at the wrist (v2);
- four blind M3 tap holes for the STS3215 wrist horn on a 14 mm circle,
  centred on the forearm line x = 30, z = 14 (v3). Horn figures are from a
  bracket design page, not from Feetech: CHECK ON THE REAL HORN.
New in version 4, to match finger_print.py v4 (review of finger v3):
- The palm is the near side of the first knuckle. Its mouth stays where
  the slot starts, 5.8 mm behind the pin. The review found the path fault
  was the far mouth behind the pin; finger v4 moves that mouth into a
  groove open 4 mm ahead of the pin, so this mouth need not move.
  finger_path.py v1 checks that pair.
- The fork matches the finger v4 cross-section, 13 mm across, cheek A
  2.5, gap 0.2, tongue 3.5, spring boss 4.2, gap 0.2, cheek B 2.4. So the
  slot runs from 2.5 to 10.6 mm across the finger, not centred. I print
  every finger with cheek A toward the little-finger edge (x = 0); the
  other hand is the mirror. The tendon is at 4.45 mm across, so the palm
  channel now ends 2.05 mm toward the little finger from the finger's
  centre line, not on it.
- The line leaves the spool on the little-finger side of the 9.5 mm core
  (spool_print v2, not yet written), so it runs 2.7 mm sideways over
  about 21 mm, 7 degrees, not 6.8 mm. That sets which way the spool winds.
- The pin is a 3 mm steel dowel pressed into the palm cheeks: hole 2.95,
  the same guess as in finger v4, to be settled by a printed test piece.
- Holes for the spring's near leg: 0.8 mm, 6 mm deep into the slot's back
  wall along -y, 2.2 mm above and below the pin, at the coil's centre
  across. Which side the leg leaves the coil is not known until a spring
  is in hand, so both are cut; the unused one is a blind hole and costs
  nothing. The 20 mm leg is trimmed to about 11.5 mm (5.8 + 6 - 0.3).
  Leg hole size is my guess for 0.4 mm wire.
- The spool pocket takes the 11.5 mm flange: 12.5 mm round.
NOT YET DRAWN: the thumb base (pockets still those of layout v1).
OPEN: SCS0009 cable exit; mounting ears; friction in the 90 degree bend;
whether 3.5 mm of thread in PAHT-CF holds the hand; dowel hole fits;
spool length (7.5 kept until spool v2 is written).
All sizes in mm. Nothing has been printed.
Run: python3 palm_print.py   (Python 3.8+, no packages)
"""
import math

PALM = (60.0, 65.0, 30.0)
WALL, GAP, LID = 2.0, 1.5, 2.0
WRIST = 6.0                              # wrist wall: blind M3 holes for the horn (v3)
SV_W, SV_L, SV_H = 12.1, 23.2, 25.25     # SCS0009 box, datasheet
FIT = 0.2                                # pocket clearance each side (guess)
SPOOL_D, SPOOL_L, SPOOL_CORE = 11.5, 7.5, 9.5   # v4: 9.5 core, 11.5 flange (palm_layout v3); length kept
F_WIDTH, F_THICK = 13.0, 11.0            # finger knuckle, finger_print.py v4
R = F_THICK / 2
SLOT_A, SLOT_B = 2.5, 10.6               # v4: slot across the finger, from cheek A (finger v4)
TENDON_A = 4.45                          # v4: tendon across the finger, from cheek A (finger v4)
COIL_A = 2.7 + 3.5 + 4.2 / 2             # v4: spring coil centre across, middle of the boss = 8.3
CLR = 0.3
PIN_D = 2.95                             # v4: press fit for 3 mm dowel, guess -> test piece
LEG_D, LEG_DEPTH, LEG_Z = 0.8, 6.0, 2.2  # v4: near leg holes, 0.4 wire; 2.2 = coil mean radius
CHANNEL_D, CHANNEL_Z = 1.0, 2.0
BEND_R = 3.0                             # radius of the 90 degree tendon turn (my choice)
TAP_D, SCREW_DEPTH = 1.6, 8.0            # M2 tap hole; M2 x 8 through a 2 mm lid
TROUGH_Y = (8.0, 14.0)
NOTCH_W = 8.0
HORN_X, HORN_Z = 30.0, 14.0
HORN_PCD = 14.0
HORN_D, HORN_T = 19.95, 4.5
HORN_TAP, HORN_DEPTH = 2.5, 5.0
RELIEF_D, RELIEF_T = 7.0, 1.5
F = "$fn=32"
NAMES = ["little", "ring", "middle", "index"]
BODY_TOP = PALM[2] - LID
SERVO_TOP = WALL + SV_L + FIT

def finger_x(i):
    """Finger and servo share a centre line, 13.6 mm apart."""
    return WALL + i * (SV_W + GAP) + SV_W / 2

def across(i, a):
    """x of a point a mm across finger i from its cheek A edge."""
    return finger_x(i) - F_WIDTH / 2 + a

def tendon_x(i):
    return across(i, TENDON_A)

def spool_z():
    return WALL + SV_L / 2

def drop_x(i):
    """v4: the line leaves the spool on the little-finger side of the core."""
    return finger_x(i) - SPOOL_CORE / 2

def spool_y0():
    return WRIST + SV_H

def bend_y():
    return spool_y0() + SPOOL_L / 2

def thumb_y0():
    return spool_y0() + SPOOL_L + GAP

def thumb_x1(j):
    return PALM[0] - WALL - j * (SV_L + GAP)

SLOT_Y0 = PALM[1] - R - CLR              # back wall of the slot, 5.8 behind the pin
LID_SCREWS = [(4.0, WRIST / 2), (PALM[0] - 4.0, WRIST / 2), (5.0, 48.0)]
H = HORN_PCD / 2 / math.sqrt(2)
HORN_HOLES = [(HORN_X + sx * H, HORN_Z + sz * H) for sx in (-1, 1) for sz in (-1, 1)]

def cube(p0, p1):
    s = [p1[k] - p0[k] for k in range(3)]
    return f"translate([{p0[0]:.3f},{p0[1]:.3f},{p0[2]:.3f}]) cube([{s[0]:.3f},{s[1]:.3f},{s[2]:.3f}]);"

def cuts():
    out = []
    top = BODY_TOP + 1
    for i, n in enumerate(NAMES):
        cx = finger_x(i)
        x0 = cx - SV_W / 2
        out.append(f"  // {n} finger")
        out.append("  " + cube((x0 - FIT, WRIST - FIT, WALL - FIT), (x0 + SV_W + FIT, spool_y0(), top)))
        sy0 = spool_y0()
        out.append(f"  translate([{cx:.3f},{sy0:.3f},{spool_z():.3f}]) rotate([-90,0,0]) "
                   f"cylinder(d={SPOOL_D + 1.0},h={SPOOL_L + 0.5},{F});")
        out.append("  " + cube((cx - (SPOOL_D + 1) / 2, sy0, spool_z()), (cx + (SPOOL_D + 1) / 2, sy0 + SPOOL_L + 0.5, top)))
        by, bz = bend_y() + BEND_R, CHANNEL_Z + BEND_R
        out.append(f"  translate([{drop_x(i):.3f},{by:.3f},{bz:.3f}]) rotate([0,-90,0]) rotate([0,0,180]) "
                   f"rotate_extrude(angle=90,{F}) translate([{BEND_R},0]) circle(d={CHANNEL_D},{F});")
        out.append(f"  hull() {{ translate([{drop_x(i):.3f},{by:.3f},{CHANNEL_Z}]) sphere(d={CHANNEL_D},{F}); "
                   f"translate([{tendon_x(i):.3f},{SLOT_Y0 + 0.5:.3f},{CHANNEL_Z}]) sphere(d={CHANNEL_D},{F}); }}")
        out.append(f"  translate([{drop_x(i):.3f},{bend_y():.3f},{bz - 0.01:.3f}]) "
                   f"cylinder(d={CHANNEL_D},h={spool_z() - bz},{F});")
        sz = R + R * math.sqrt(2) + CLR
        out.append("  " + cube((across(i, SLOT_A), SLOT_Y0, -1), (across(i, SLOT_B), PALM[1] + R + 1, sz)))
        out.append(f"  translate([{cx - F_WIDTH / 2 - 1:.3f},{PALM[1]:.3f},{R}]) rotate([0,90,0]) "
                   f"cylinder(d={PIN_D},h={F_WIDTH + 2},{F});")
        for s in (-1, 1):   # near leg, both sides of the coil, side unknown until a spring is in hand
            out.append(f"  translate([{across(i, COIL_A):.3f},{SLOT_Y0 + 0.5:.3f},{R + s * LEG_Z:.3f}]) "
                       f"rotate([90,0,0]) cylinder(d={LEG_D},h={LEG_DEPTH + 0.5},$fn=16);")
    for j, n in enumerate(["thumb_flex", "thumb_swing"]):
        x1 = thumb_x1(j)
        out.append(f"  // {n} servo, layout v1 placement, to be redrawn to layout v2")
        out.append("  " + cube((x1 - SV_L - FIT, thumb_y0() - FIT, BODY_TOP - SV_W - FIT + LID), (x1 + FIT, thumb_y0() + SV_H + FIT, top)))
    out.append("  // servo bus: trough over the finger servos, notch out at the wrist")
    out.append("  " + cube((WALL, TROUGH_Y[0], SERVO_TOP), (PALM[0] - WALL, TROUGH_Y[1], top)))
    out.append("  " + cube((PALM[0] / 2 - NOTCH_W / 2, -1, SERVO_TOP), (PALM[0] / 2 + NOTCH_W / 2, TROUGH_Y[1], top)))
    for (x, y) in LID_SCREWS:
        out.append(f"  translate([{x},{y},{BODY_TOP - SCREW_DEPTH:.3f}]) cylinder(d={TAP_D},h={SCREW_DEPTH + 1},{F});")
    out.append("  // wrist servo horn: four blind M3 tap holes and a centre relief in the wrist face")
    for (x, z) in HORN_HOLES:
        out.append(f"  translate([{x:.3f},-1,{z:.3f}]) rotate([-90,0,0]) cylinder(d={HORN_TAP},h={HORN_DEPTH + 1},{F});")
    out.append(f"  translate([{HORN_X},-1,{HORN_Z}]) rotate([-90,0,0]) cylinder(d={RELIEF_D},h={RELIEF_T + 1},{F});")
    return out

def scad():
    s = ["// Instar palm v4, printed PAHT-CF. Palm skin is z=0, knuckle line y=65.",
         "difference() {", "  union() {",
         "    " + cube((0, 0, 0), (PALM[0], PALM[1], BODY_TOP))]
    for i in range(4):
        s.append(f"    translate([{finger_x(i) - F_WIDTH / 2:.3f},{PALM[1]:.3f},{R}]) rotate([0,90,0]) "
                 f"cylinder(r={R},h={F_WIDTH},{F});")
    s += ["  }"] + cuts() + ["}", "// back lid, printed flat, with clearance holes for M2",
          f"difference() {{ translate([0,0,{BODY_TOP}]) cube([{PALM[0]},{PALM[1]},{LID}]);"]
    for (x, y) in LID_SCREWS:
        s.append(f"  translate([{x},{y},{BODY_TOP - 1}]) cylinder(d=2.4,h={LID + 2},{F});")
    s += ["}", ""]
    return "\n".join(s)

def clear_to_box(x, y, r, box):
    (x0, y0, x1, y1) = box
    dx = max(x0 - x, 0, x - x1)
    dy = max(y0 - y, 0, y - y1)
    return math.hypot(dx, dy) - r if (dx or dy) else -r

def solid_boxes():
    b = []
    for i in range(4):
        cx = finger_x(i)
        b.append((cx - SV_W / 2 - FIT, WRIST - FIT, cx + SV_W / 2 + FIT, spool_y0()))
        b.append((cx - (SPOOL_D + 1) / 2, spool_y0(), cx + (SPOOL_D + 1) / 2, spool_y0() + SPOOL_L + 0.5))
        b.append((across(i, SLOT_A), SLOT_Y0, across(i, SLOT_B), PALM[1] + 1))
    for j in range(2):
        x1 = thumb_x1(j)
        b.append((x1 - SV_L - FIT, thumb_y0() - FIT, x1 + FIT, thumb_y0() + SV_H + FIT))
    b.append((WALL, TROUGH_Y[0], PALM[0] - WALL, TROUGH_Y[1]))
    b.append((PALM[0] / 2 - NOTCH_W / 2, -1, PALM[0] / 2 + NOTCH_W / 2, TROUGH_Y[1]))
    return b

def seg_point_dist(p, a, b):
    ab = [b[k] - a[k] for k in range(3)]
    ap = [p[k] - a[k] for k in range(3)]
    t = max(0.0, min(1.0, sum(ab[k] * ap[k] for k in range(3)) / sum(v * v for v in ab)))
    return math.dist(p, [a[k] + t * ab[k] for k in range(3)])

def leg_to_tendon(i):
    """Smallest wall between the lower near-leg hole and the tendon run (sampled)."""
    a = (drop_x(i), bend_y() + BEND_R, CHANNEL_Z)
    b = (tendon_x(i), SLOT_Y0 + 0.5, CHANNEL_Z)
    best = 1e9
    for k in range(61):
        y = SLOT_Y0 - LEG_DEPTH * k / 60
        best = min(best, seg_point_dist((across(i, COIL_A), y, R - LEG_Z), a, b))
    return best - LEG_D / 2 - CHANNEL_D / 2

def checks():
    r = {}
    r["web"] = GAP - 2 * FIT
    r["side wall"] = finger_x(0) - SV_W / 2 - FIT
    r["far wall"] = PALM[0] - (finger_x(3) + SV_W / 2 + FIT)
    r["wrist wall"] = WRIST - FIT
    r["skin"] = CHANNEL_Z - CHANNEL_D / 2
    r["spool pocket web"] = (finger_x(1) - finger_x(0)) - (SPOOL_D + 1)
    r["bend under spool"] = (spool_z() - (SPOOL_D + 1) / 2) - (CHANNEL_Z + BEND_R)
    r["drop inside pocket"] = (SPOOL_D + 1) / 2 - SPOOL_CORE / 2
    r["run to slot"] = SLOT_Y0 - (bend_y() + BEND_R)
    r["between slots"] = across(1, SLOT_A) - across(0, SLOT_B)
    r["finger gap"] = (finger_x(1) - finger_x(0)) - F_WIDTH
    r["tendon inside slot"] = min(TENDON_A - SLOT_A, SLOT_B - TENDON_A) - CHANNEL_D / 2
    r["thumb over tendons"] = (BODY_TOP - SV_W - FIT + LID) - (CHANNEL_Z + CHANNEL_D / 2)
    r["slot roof under thumb"] = (BODY_TOP - SV_W - FIT + LID) - (R + R * math.sqrt(2) + CLR)
    r["thumb to front"] = PALM[1] - (thumb_y0() + SV_H + FIT)
    run = SLOT_Y0 - (bend_y() + BEND_R)
    r["run angle deg"] = math.degrees(math.atan2(abs(tendon_x(0) - drop_x(0)), run))
    r["trough depth"] = BODY_TOP - SERVO_TOP
    r["pin wall under"] = R - PIN_D / 2                   # pin to palm skin
    r["leg hole to pin"] = LEG_Z - PIN_D / 2 - LEG_D / 2   # only if the hole ran to the pin; it stops at the slot
    r["leg hole to skin"] = (R - LEG_Z) - LEG_D / 2
    r["leg hole to tendon"] = min(leg_to_tendon(i) for i in range(4))
    r["leg hole to spool pocket"] = (SLOT_Y0 - LEG_DEPTH) - (spool_y0() + SPOOL_L + 0.5)
    r["leg hole to slot side"] = min(COIL_A - SLOT_A, SLOT_B - COIL_A) - LEG_D / 2
    for k, (x, y) in enumerate(LID_SCREWS):
        near = min(clear_to_box(x, y, TAP_D / 2, bx) for bx in solid_boxes())
        out = min(x, y, PALM[0] - x, PALM[1] - y) - TAP_D / 2
        r[f"screw {k} stock"] = min(near, out)
    r["screw 2 over tendon"] = (BODY_TOP - SCREW_DEPTH) - (CHANNEL_Z + CHANNEL_D / 2)
    r["horn hole floor"] = (WRIST - FIT) - HORN_DEPTH
    r["horn thread"] = 8.0 - HORN_T
    r["horn screw short of floor"] = HORN_DEPTH - r["horn thread"]
    r["horn disc to skin/back"] = min(HORN_Z - HORN_D / 2, BODY_TOP - (HORN_Z + HORN_D / 2))
    r["horn hole to notch"] = SERVO_TOP - max(z for _, z in HORN_HOLES) - HORN_TAP / 2
    r["relief floor"] = (WRIST - FIT) - RELIEF_T
    need = {"web": 1.0, "side wall": 1.5, "far wall": 1.5, "wrist wall": 5.5, "skin": 1.2,
            "spool pocket web": 0.8, "bend under spool": 0.3, "drop inside pocket": 0.5,
            "run to slot": 5.0, "between slots": 3.0, "finger gap": 0.3,
            "tendon inside slot": 0.8, "thumb over tendons": 3.0,
            "slot roof under thumb": 0.0, "trough depth": 2.0, "pin wall under": 3.0,
            "leg hole to skin": 2.0, "leg hole to tendon": 0.8,
            "leg hole to spool pocket": 3.0, "leg hole to slot side": 1.0,
            "screw 0 stock": 0.8, "screw 1 stock": 0.8, "screw 2 stock": 0.8,
            "screw 2 over tendon": 3.0, "horn hole floor": 0.6, "horn thread": 3.0,
            "horn screw short of floor": 0.5, "horn disc to skin/back": 1.0,
            "horn hole to notch": 1.0, "relief floor": 3.0, "run angle deg": 0.0}
    bad = [k for k, v in need.items() if r[k] < v]
    if r["run angle deg"] > 10.0:
        bad.append("run angle deg > 10")
    return r, bad

if __name__ == "__main__":
    r, bad = checks()
    for k, v in r.items():
        print(f"{k:26s} {v:7.2f}")
    with open("palm.scad", "w") as f:
        f.write(scad())
    print("wrote palm.scad")
    print("ALL CHECKS PASS" if not bad else "FAIL: " + ", ".join(bad))
