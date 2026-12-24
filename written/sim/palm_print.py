"""Palm of one hand for printing, as OpenSCAD text. Version 5.

Writes palm_left.scad and palm_right.scad: the palm block (z 0..28) and a
2 mm back lid (z 28..30). The right palm is the left one mirrored.
Axes: x across (0 = little-finger edge of the left palm), y from wrist (0)
to knuckle line (65), z from palm skin (0) to back of hand (30).
What is cut into the block:
- four finger servo pockets and two thumb servo pockets, open to the back;
- a spool pocket in front of each finger servo;
- a tendon path for each finger: down from the spool, a 90 degree turn of
  radius BEND_R, then 2 mm above the palm skin to the knuckle;
- a fork at the knuckle line for each finger's first tongue;
- lid screw holes, a wire trough and a wire notch at the wrist;
- four blind M3 tap holes for the STS3215 wrist horn (horn figures are from
  a bracket design page, not from Feetech: CHECK ON THE REAL HORN).

New in version 5 (finger_print.py v5 and the review of palm v4, 24 Dec):
- Fork follows finger v5: cheek A 2.0, gap 0.2, tongue 3.4, spring pocket
  5.2, gap 0.2, cheek B 2.0. Slot 2.0..11.0 across the finger, tendon 3.9
  from cheek A, spring pocket 5.6..10.8.
- Hand. This palm as drawn is a left hand (thumb at +x seen from the
  palm). It pairs with finger_index_left.scad, which has cheek A and the
  tendon on the little-finger side, and springs T-16067R. The right palm
  is this one mirrored and pairs with finger_index_right.scad, T-16067L.
- Spool on the servo's real shaft. Feetech's SCS0009 outline (section 9 of
  its specification, read at Lamport): body 23.3 long, shaft 5.7 mm off the
  middle of the length, standing 3.2 mm above the case. I lay the servo
  with the shaft toward the back of the hand: spool centre z = 2 + 11.65 +
  5.7 = 19.35. The spool pocket is open to the back above that, so the
  11.5 mm spool drops in. The line now drops about 14 mm to the bend.
- Spool length 8.2: the spool sits on the 3.2 mm shaft (spool v3 to come,
  same 9.5 mm winding core). Pocket 8.7 long. The line drops from the
  middle of the spool's length.
- Ears cut off. The SCS0009 mounting ears are 32.5 mm tip to tip along the
  servo's length, which lies across a palm 30 mm thick, so they cannot fit.
  They take no load here: the box pocket takes the twist, the wrist wall
  and the wall under the spool pocket stop it along y, and the line pulls
  the servo onto its pocket floor (toward the skin). Both ears are cut
  flush with the case before fitting. Nothing yet holds it against the
  lid side: there is 2.5 mm of air between the case and the lid (OPEN).
- Near leg slot, not two holes. A leg leaves the coil at its end, not its
  centre, so the palm now cuts what the finger cuts: a 0.6 mm slot the
  whole width of the spring pocket, on the back-of-hand side only
  (z = R + 2.2 = 7.7), 6 mm back into the fork wall. Only that side has
  curling wind the coil. Near leg cut to at most 11.8 mm (5.8 + 6.0).
- SV_L from 23.2 to 23.3, the outline's figure.
NOT YET DRAWN: the thumb base. Its pockets are still those of layout v1;
they stand 1.8 mm into the lid and do not fit with a 6 mm wrist wall
(review of v4). The thumb gets its own version.
OPEN: SCS0009 cable exit; something to keep the servo down under the lid;
friction in the bend; thread in PAHT-CF; dowel hole fits (pin test piece);
real horn holes.
All sizes in mm. Nothing has been printed.
Run: python3 palm_print.py   (Python 3.8+, no packages)
"""
import math

PALM = (60.0, 65.0, 30.0)
WALL, GAP, LID = 2.0, 1.5, 2.0
WRIST = 6.0                              # wrist wall: blind M3 holes for the horn
SV_W, SV_L, SV_H = 12.1, 23.3, 25.25     # SCS0009 box, Feetech outline
SHAFT_OFF = 5.7                          # v5: shaft off the middle of the length, toward the back
FIT = 0.2                                # pocket clearance each side (guess)
SPOOL_D, SPOOL_L, SPOOL_CORE = 11.5, 8.2, 9.5   # v5: 8.2 long on a 3.2 mm shaft (spool v3)
F_WIDTH, F_THICK = 13.0, 11.0            # finger knuckle, finger_print.py v5
R = F_THICK / 2
SLOT_A, SLOT_B = 2.0, 11.0               # v5: slot across the finger, from cheek A
TENDON_A = 3.9                           # v5: middle of the 3.4 tongue
POCKET_A, POCKET_B = 5.6, 10.8           # v5: spring pocket across the finger
CLR = 0.3
PIN_D = 2.95                             # press fit for 3 mm dowel, guess -> test piece
LEG_SLOT, LEG_DEPTH, LEG_OFF = 0.6, 6.0, 2.2   # v5: as finger v5, back-of-hand side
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
    """v5: on the real shaft, 5.7 mm toward the back from the servo's middle."""
    return WALL + SV_L / 2 + SHAFT_OFF

def drop_x(i):
    """The line leaves the spool on the little-finger side of the core."""
    return finger_x(i) - SPOOL_CORE / 2

def spool_y0():
    return WRIST + SV_H

def bend_y():
    return spool_y0() + SPOOL_L / 2

def thumb_y0():
    return spool_y0() + SPOOL_L + 0.5 + GAP

def thumb_x1(j):
    return PALM[0] - WALL - j * (SV_L + GAP)

SLOT_Y0 = PALM[1] - R - CLR              # back wall of the slot, 5.8 behind the pin
LEG_Z = R + LEG_OFF                      # 7.7, back-of-hand side
LID_SCREWS = [(4.0, WRIST / 2), (PALM[0] - 4.0, WRIST / 2), (5.0, 48.0)]
H = HORN_PCD / 2 / math.sqrt(2)
HORN_HOLES = [(HORN_X + sx * H, HORN_Z + sz * H) for sx in (-1, 1) for sz in (-1, 1)]

def cube(p0, p1):
    s = [p1[k] - p0[k] for k in range(3)]
    return f"translate([{p0[0]:.3f},{p0[1]:.3f},{p0[2]:.3f}]) cube([{s[0]:.3f},{s[1]:.3f},{s[2]:.3f}]);"

def cuts():
    out = []
    top = BODY_TOP + 1
    sp = spool_z()
    for i, n in enumerate(NAMES):
        cx = finger_x(i)
        x0 = cx - SV_W / 2
        out.append(f"  // {n} finger")
        out.append("  " + cube((x0 - FIT, WRIST - FIT, WALL - FIT), (x0 + SV_W + FIT, spool_y0(), top)))
        sy0 = spool_y0()
        out.append(f"  translate([{cx:.3f},{sy0:.3f},{sp:.3f}]) rotate([-90,0,0]) "
                   f"cylinder(d={SPOOL_D + 1.0},h={SPOOL_L + 0.5},{F});")
        out.append("  " + cube((cx - (SPOOL_D + 1) / 2, sy0, sp), (cx + (SPOOL_D + 1) / 2, sy0 + SPOOL_L + 0.5, top)))
        by, bz = bend_y() + BEND_R, CHANNEL_Z + BEND_R
        out.append(f"  translate([{drop_x(i):.3f},{by:.3f},{bz:.3f}]) rotate([0,-90,0]) rotate([0,0,180]) "
                   f"rotate_extrude(angle=90,{F}) translate([{BEND_R},0]) circle(d={CHANNEL_D},{F});")
        out.append(f"  hull() {{ translate([{drop_x(i):.3f},{by:.3f},{CHANNEL_Z}]) sphere(d={CHANNEL_D},{F}); "
                   f"translate([{tendon_x(i):.3f},{SLOT_Y0 + 0.5:.3f},{CHANNEL_Z}]) sphere(d={CHANNEL_D},{F}); }}")
        out.append(f"  translate([{drop_x(i):.3f},{bend_y():.3f},{bz - 0.01:.3f}]) "
                   f"cylinder(d={CHANNEL_D},h={sp - bz},{F});")
        sz = R + R * math.sqrt(2) + CLR
        out.append("  " + cube((across(i, SLOT_A), SLOT_Y0, -1), (across(i, SLOT_B), PALM[1] + R + 1, sz)))
        out.append(f"  translate([{cx - F_WIDTH / 2 - 1:.3f},{PALM[1]:.3f},{R}]) rotate([0,90,0]) "
                   f"cylinder(d={PIN_D},h={F_WIDTH + 2},{F});")
        # v5: near leg slot, whole pocket width, back-of-hand side, as in finger v5
        out.append("  " + cube((across(i, POCKET_A), SLOT_Y0 - LEG_DEPTH, LEG_Z - LEG_SLOT / 2),
                               (across(i, POCKET_B), SLOT_Y0 + 0.1, LEG_Z + LEG_SLOT / 2)))
    for j, n in enumerate(["thumb_flex", "thumb_swing"]):
        x1 = thumb_x1(j)
        out.append(f"  // {n} servo, layout v1 placement, NOT YET REDRAWN")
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

def palm_body():
    s = ["difference() {", "  union() {",
         "    " + cube((0, 0, 0), (PALM[0], PALM[1], BODY_TOP))]
    for i in range(4):
        s.append(f"    translate([{finger_x(i) - F_WIDTH / 2:.3f},{PALM[1]:.3f},{R}]) rotate([0,90,0]) "
                 f"cylinder(r={R},h={F_WIDTH},{F});")
    s += ["  }"] + cuts() + ["}", "// back lid, printed flat, with clearance holes for M2",
          f"difference() {{ translate([0,0,{BODY_TOP}]) cube([{PALM[0]},{PALM[1]},{LID}]);"]
    for (x, y) in LID_SCREWS:
        s.append(f"  translate([{x},{y},{BODY_TOP - 1}]) cylinder(d=2.4,h={LID + 2},{F});")
    s += ["}"]
    return "\n".join(s)

def scad(hand):
    head = [f"// Instar palm v5, {hand} hand, printed PAHT-CF. Palm skin is z=0, knuckle line y=65.",
            f"// Pairs with finger_index_{hand}.scad (finger_print.py v5)."]
    body = palm_body()
    if hand == "right":
        body = f"translate([{PALM[0]},0,0]) mirror([1,0,0]) {{\n{body}\n}}"
    return "\n".join(head) + "\n" + body + "\n"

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
        b.append((across(i, SLOT_A), SLOT_Y0 - LEG_DEPTH, across(i, SLOT_B), PALM[1] + 1))
    for j in range(2):
        x1 = thumb_x1(j)
        b.append((x1 - SV_L - FIT, thumb_y0() - FIT, x1 + FIT, thumb_y0() + SV_H + FIT))
    b.append((WALL, TROUGH_Y[0], PALM[0] - WALL, TROUGH_Y[1]))
    b.append((PALM[0] / 2 - NOTCH_W / 2, -1, PALM[0] / 2 + NOTCH_W / 2, TROUGH_Y[1]))
    return b

def checks():
    r = {}
    sp = spool_z()
    r["web"] = GAP - 2 * FIT
    r["side wall"] = finger_x(0) - SV_W / 2 - FIT
    r["far wall"] = PALM[0] - (finger_x(3) + SV_W / 2 + FIT)
    r["wrist wall"] = WRIST - FIT
    r["skin"] = CHANNEL_Z - CHANNEL_D / 2
    r["spool pocket web"] = (finger_x(1) - finger_x(0)) - (SPOOL_D + 1)
    r["spool under lid"] = BODY_TOP - (sp + SPOOL_D / 2)             # v5: spool must not reach the lid
    r["spool stop under servo"] = (sp - (SPOOL_D + 1) / 2) - (WALL + FIT)   # v5: wall that stops the servo along +y
    r["bend under spool"] = (sp - (SPOOL_D + 1) / 2) - (CHANNEL_Z + BEND_R)
    r["drop inside pocket"] = (SPOOL_D + 1) / 2 - SPOOL_CORE / 2
    r["drop length"] = sp - (CHANNEL_Z + BEND_R)
    r["run to slot"] = SLOT_Y0 - (bend_y() + BEND_R)
    r["between slots"] = across(1, SLOT_A) - across(0, SLOT_B)
    r["finger gap"] = (finger_x(1) - finger_x(0)) - F_WIDTH
    r["tendon inside slot"] = min(TENDON_A - SLOT_A, SLOT_B - TENDON_A) - CHANNEL_D / 2
    r["tendon to spring pocket"] = (POCKET_A - TENDON_A) - CHANNEL_D / 2
    r["thumb over tendons"] = (BODY_TOP - SV_W - FIT + LID) - (CHANNEL_Z + CHANNEL_D / 2)
    r["slot roof under thumb"] = (BODY_TOP - SV_W - FIT + LID) - (R + R * math.sqrt(2) + CLR)
    r["thumb to front"] = PALM[1] - (thumb_y0() + SV_H + FIT)
    run = SLOT_Y0 - (bend_y() + BEND_R)
    r["run angle deg"] = math.degrees(math.atan2(abs(tendon_x(0) - drop_x(0)), run))
    r["trough depth"] = BODY_TOP - SERVO_TOP
    r["air over servo"] = BODY_TOP - (WALL + SV_L)
    r["pin wall under"] = R - PIN_D / 2
    r["leg slot to pin"] = (LEG_Z - LEG_SLOT / 2) - (R + PIN_D / 2)   # only at the slot mouth; slot is behind the pin
    r["leg slot to tendon"] = (LEG_Z - LEG_SLOT / 2) - (CHANNEL_Z + CHANNEL_D / 2)
    r["leg slot to slot roof"] = (R + R * math.sqrt(2) + CLR) - (LEG_Z + LEG_SLOT / 2)  # info: slot sits inside fork height
    r["leg slot to spool pocket"] = (SLOT_Y0 - LEG_DEPTH) - (spool_y0() + SPOOL_L + 0.5)
    r["leg slot inside fork"] = min(POCKET_A - SLOT_A, SLOT_B - POCKET_B)
    r["near leg max"] = R + CLR + LEG_DEPTH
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
            "spool pocket web": 0.8, "spool under lid": 0.5, "spool stop under servo": 5.0,
            "bend under spool": 0.3, "drop inside pocket": 0.5,
            "run to slot": 5.0, "between slots": 2.0, "finger gap": 0.3,
            "tendon inside slot": 0.8, "tendon to spring pocket": 1.0, "thumb over tendons": 3.0,
            "slot roof under thumb": 0.0, "trough depth": 2.0, "pin wall under": 3.0,
            "leg slot to pin": 0.3, "leg slot to tendon": 3.0,
            "leg slot to spool pocket": 3.0, "leg slot inside fork": 0.2,
            "screw 0 stock": 0.8, "screw 1 stock": 0.8, "screw 2 stock": 0.8,
            "screw 2 over tendon": 3.0, "horn hole floor": 0.6, "horn thread": 3.0,
            "horn screw short of floor": 0.5, "horn disc to skin/back": 1.0,
            "horn hole to notch": 1.0, "relief floor": 3.0, "run angle deg": 0.0}
    bad = [k for k, v in need.items() if r[k] < v - 1e-9]   # float floor
    if r["run angle deg"] > 10.0:
        bad.append("run angle deg > 10")
    if r["near leg max"] > 11.8 + 1e-9:
        bad.append("near leg longer than finger v5's 11.8")
    return r, bad

if __name__ == "__main__":
    r, bad = checks()
    for k, v in r.items():
        print(f"{k:26s} {v:7.2f}")
    for hand in ("left", "right"):
        with open(f"palm_{hand}.scad", "w") as f:
            f.write(scad(hand))
    print("wrote palm_left.scad and palm_right.scad (thumb base not redrawn)")
    print("ALL CHECKS PASS" if not bad else "FAIL: " + ", ".join(bad))
