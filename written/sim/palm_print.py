"""Palm of one hand for printing, as OpenSCAD text. Version 6.

Writes palm_left.scad and palm_right.scad: the palm block (z 0..28) and a
2 mm back lid (z 28..30) with ribs under it. The right palm is the left
one mirrored.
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

New in version 6 (review of palm v5, 24 Dec):
- Assembly order. The spool cannot go onto the shaft inside the palm (the
  shaft ends 3.2 mm from the case, the pocket 8.7 mm in v5). So servo,
  spool and line go in as one piece. The order is in ASSEMBLY below and is
  printed when the file runs.
- Lid ribs. The line pulls 47.5 N at stall (finger_params.py) 4.1 mm in
  front of the gear-case face. With 0.2 mm play the case could tip about
  1 degree, its wrist end rising. A rib under the lid now presses on the
  wrist end of each servo's top. It is drawn 0.1 mm into the case
  (RIB_SQUEEZE, a guess) so the lid bows a little and holds it; sand the
  rib if the lid will not seat. The ribs skip the wire notch.
- Knot room. Spool pocket from 8.7 to 9.9 mm long. Spool v3 ends 7.9 mm
  from the case, so 2.0 mm is left over the top flange for the knot and
  for an M2 pan head that may stand 0.4 mm proud of its 1.2 mm recess
  (ISO 7045 head up to 1.6 mm). The line still drops 4.1 mm from the case,
  at the middle of the spool's core; this no longer depends on the pocket.
- Helix. The near leg slot runs the whole width of the spring pocket, so
  a left or a right hand spring lies free in either palm. Which letter,
  T-16067L or R, is which helix has not been read off a real spring.
  Order both and check before fitting; the header no longer pairs them.
- The thumb pockets moved 1.2 mm toward the knuckles with the longer spool
  pocket. They were already wrong (1.9 mm past the knuckle line in v5) and
  are redrawn in the thumb's own version; until then they are placeholders.
Kept from version 5: fork for finger v6 (cheek A 2.0, tongue 3.4, spring
pocket 5.6..10.8, slot 2.0..11.0, tendon 3.9), servo shaft 5.7 mm off the
middle toward the back (Feetech SCS0009 outline), spool centre z = 19.35,
ears cut flush, near leg slot at z 7.7, 6 mm deep.
OPEN: SCS0009 cable exit (a rib must not land on it); friction in the
bend; thread in PAHT-CF; dowel hole fits (pin test piece); real horn
holes; knot size of the real line; thumb base.
All sizes in mm. Nothing has been printed.
Run: python3 palm_print.py   (Python 3.8+, no packages)
"""
import math

PALM = (60.0, 65.0, 30.0)
WALL, GAP, LID = 2.0, 1.5, 2.0
WRIST = 6.0                              # wrist wall: blind M3 holes for the horn
SV_W, SV_L, SV_H = 12.1, 23.3, 25.25     # SCS0009 box, Feetech outline
SHAFT_OFF = 5.7                          # shaft off the middle of the length, toward the back
FIT = 0.2                                # pocket clearance each side (guess)
SPOOL_D, SPOOL_CORE = 11.5, 9.5          # spool v3
SPOOL_TOP = 0.3 + 7.6                    # v6: spool v3 stands 0.3 off the case, 7.6 tall
SPOOL_POCKET = 9.9                       # v6: was 8.7; 2.0 over the spool for knot and screw head
DROP = 4.1                               # line leaves the core's middle, from the case (spool v3)
CORE_Y = (0.3 + 1.0, 0.3 + 6.6)          # spool v3 core, from the case
F_WIDTH, F_THICK = 13.0, 11.0            # finger knuckle, finger_print.py v6
R = F_THICK / 2
SLOT_A, SLOT_B = 2.0, 11.0               # slot across the finger, from cheek A
TENDON_A = 3.9                           # middle of the 3.4 tongue
POCKET_A, POCKET_B = 5.6, 10.8           # spring pocket across the finger
CLR = 0.3
PIN_D = 2.95                             # press fit for 3 mm dowel, guess -> test piece
LEG_SLOT, LEG_DEPTH, LEG_OFF = 0.6, 6.0, 2.2   # as finger v6, back-of-hand side
CHANNEL_D, CHANNEL_Z = 1.0, 2.0
BEND_R = 3.0                             # radius of the 90 degree tendon turn (my choice)
TAP_D, SCREW_DEPTH = 1.6, 8.0            # M2 tap hole; M2 x 8 through a 2 mm lid
TROUGH_Y = (8.0, 14.0)
NOTCH_W = 8.0
RIB_Y = (WRIST, 7.8)                     # v6: rib over the servo's wrist end, short of the trough
RIB_SQUEEZE = 0.1                        # v6: rib drawn this far into the case top (guess; sand to fit)
HORN_X, HORN_Z = 30.0, 14.0
HORN_PCD = 14.0
HORN_D, HORN_T = 19.95, 4.5
HORN_TAP, HORN_DEPTH = 2.5, 5.0
RELIEF_D, RELIEF_T = 7.0, 1.5
F = "$fn=32"
NAMES = ["little", "ring", "middle", "index"]
BODY_TOP = PALM[2] - LID
SERVO_TOP = WALL + SV_L + FIT
CASE_TOP = WALL - FIT + SV_L             # v6: top of a servo resting on its pocket floor

ASSEMBLY = [
    "Servo, spool and line, one finger at a time, lid off:",
    "1. Cut both ears of the SCS0009 flush with the case.",
    "2. Lead the line in from the fork: along the channel, round the bend and up",
    "   the 1 mm drop hole into the spool pocket. A 0.3 mm wire folded over the",
    "   line pulls it through. Leave about 100 mm out of the back.",
    "3. With the servo outside the palm, at its middle position, press the spool",
    "   on the shaft until the bore's floor meets the shaft end. Fit the M2 screw.",
    "4. Pass the line through the anchor hole in the top flange and knot it.",
    "5. Lower servo and spool from the back as one piece, shaft toward the back,",
    "   pulling the slack out at the fork so no loop is caught under the case.",
    "6. Lay the servo cable in the trough and out through the wrist notch,",
    "   clear of the lid rib.",
    "7. Lid on: the rib presses each servo's wrist end down. Three M2 x 8 screws.",
    "8. Fit the fingers (finger_print.py gives the knuckle order), then tie the",
    "   line to the tip with the servo at its open end.",
]

def finger_x(i):
    """Finger and servo share a centre line, 13.6 mm apart."""
    return WALL + i * (SV_W + GAP) + SV_W / 2

def across(i, a):
    """x of a point a mm across finger i from its cheek A edge."""
    return finger_x(i) - F_WIDTH / 2 + a

def tendon_x(i):
    return across(i, TENDON_A)

def spool_z():
    """On the real shaft, 5.7 mm toward the back from the servo's middle."""
    return WALL + SV_L / 2 + SHAFT_OFF

def drop_x(i):
    """The line leaves the spool on the little-finger side of the core."""
    return finger_x(i) - SPOOL_CORE / 2

def spool_y0():
    return WRIST + SV_H

def bend_y():
    return spool_y0() + DROP

def thumb_y0():
    return spool_y0() + SPOOL_POCKET + GAP

def thumb_x1(j):
    return PALM[0] - WALL - j * (SV_L + GAP)

def rib_spans(i):
    """x spans of the rib over servo i, with the wire notch left out."""
    x0, x1 = finger_x(i) - SV_W / 2 + 0.5, finger_x(i) + SV_W / 2 - 0.5
    n0, n1 = PALM[0] / 2 - NOTCH_W / 2, PALM[0] / 2 + NOTCH_W / 2
    if x1 <= n0 or x0 >= n1:
        return [(x0, x1)]
    return [s for s in ((x0, min(x1, n0)), (max(x0, n1), x1)) if s[1] - s[0] > 0.01]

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
                   f"cylinder(d={SPOOL_D + 1.0},h={SPOOL_POCKET},{F});")
        out.append("  " + cube((cx - (SPOOL_D + 1) / 2, sy0, sp), (cx + (SPOOL_D + 1) / 2, sy0 + SPOOL_POCKET, top)))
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
        # near leg slot, whole pocket width, back-of-hand side, as in finger v6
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

def lid():
    s = ["// back lid, printed flat (ribs up), M2 clearance holes, ribs press the servos down",
         "difference() {", "  union() {",
         "    " + cube((0, 0, BODY_TOP), (PALM[0], PALM[1], BODY_TOP + LID))]
    for i in range(4):
        for (x0, x1) in rib_spans(i):
            s.append("    " + cube((x0, RIB_Y[0], CASE_TOP - RIB_SQUEEZE), (x1, RIB_Y[1], BODY_TOP + 0.01)))
    s.append("  }")
    for (x, y) in LID_SCREWS:
        s.append(f"  translate([{x},{y},{BODY_TOP - 1}]) cylinder(d=2.4,h={LID + 2},{F});")
    s.append("}")
    return s

def palm_body():
    s = ["difference() {", "  union() {",
         "    " + cube((0, 0, 0), (PALM[0], PALM[1], BODY_TOP))]
    for i in range(4):
        s.append(f"    translate([{finger_x(i) - F_WIDTH / 2:.3f},{PALM[1]:.3f},{R}]) rotate([0,90,0]) "
                 f"cylinder(r={R},h={F_WIDTH},{F});")
    s += ["  }"] + cuts() + ["}"] + lid()
    return "\n".join(s)

def scad(hand):
    head = [f"// Instar palm v6, {hand} hand, printed PAHT-CF. Palm skin is z=0, knuckle line y=65.",
            f"// Pairs with finger_index_{hand}.scad (finger_print.py v6). Spring helix: check on the spring."]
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
        b.append((cx - (SPOOL_D + 1) / 2, spool_y0(), cx + (SPOOL_D + 1) / 2, spool_y0() + SPOOL_POCKET))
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
    r["spool under lid"] = BODY_TOP - (sp + SPOOL_D / 2)
    r["spool stop under servo"] = (sp - (SPOOL_D + 1) / 2) - (WALL + FIT)
    r["bend under spool"] = (sp - (SPOOL_D + 1) / 2) - (CHANNEL_Z + BEND_R)
    r["drop inside pocket"] = (SPOOL_D + 1) / 2 - SPOOL_CORE / 2
    r["drop length"] = sp - (CHANNEL_Z + BEND_R)
    r["knot room over spool"] = SPOOL_POCKET - SPOOL_TOP                 # v6
    r["drop off core middle"] = abs(DROP - sum(CORE_Y) / 2)              # v6: info, must be ~0
    r["drop inside core"] = min(DROP - CORE_Y[0], CORE_Y[1] - DROP) - CHANNEL_D / 2
    r["rib to trough"] = TROUGH_Y[0] - RIB_Y[1]                          # v6
    r["rib height"] = BODY_TOP - (CASE_TOP - RIB_SQUEEZE)
    r["rib squeeze"] = RIB_SQUEEZE
    r["rib min width"] = min(x1 - x0 for i in range(4) for (x0, x1) in rib_spans(i))
    r["rib to lid screw"] = min(clear_to_box(x, y, 1.2, (x0, RIB_Y[0], x1, RIB_Y[1]))
                                for (x, y) in LID_SCREWS for i in range(4) for (x0, x1) in rib_spans(i))
    r["run to slot"] = SLOT_Y0 - (bend_y() + BEND_R)
    r["between slots"] = across(1, SLOT_A) - across(0, SLOT_B)
    r["finger gap"] = (finger_x(1) - finger_x(0)) - F_WIDTH
    r["tendon inside slot"] = min(TENDON_A - SLOT_A, SLOT_B - TENDON_A) - CHANNEL_D / 2
    r["tendon to spring pocket"] = (POCKET_A - TENDON_A) - CHANNEL_D / 2
    r["thumb over tendons"] = (BODY_TOP - SV_W - FIT + LID) - (CHANNEL_Z + CHANNEL_D / 2)
    r["slot roof under thumb"] = (BODY_TOP - SV_W - FIT + LID) - (R + R * math.sqrt(2) + CLR)
    r["thumb to front (redraw)"] = PALM[1] - (thumb_y0() + SV_H + FIT)
    run = SLOT_Y0 - (bend_y() + BEND_R)
    r["run angle deg"] = math.degrees(math.atan2(abs(tendon_x(0) - drop_x(0)), run))
    r["trough depth"] = BODY_TOP - SERVO_TOP
    r["air over servo"] = BODY_TOP - CASE_TOP
    r["pin wall under"] = R - PIN_D / 2
    r["leg slot to pin"] = (LEG_Z - LEG_SLOT / 2) - (R + PIN_D / 2)
    r["leg slot to tendon"] = (LEG_Z - LEG_SLOT / 2) - (CHANNEL_Z + CHANNEL_D / 2)
    r["leg slot to slot roof"] = (R + R * math.sqrt(2) + CLR) - (LEG_Z + LEG_SLOT / 2)
    r["leg slot to spool pocket"] = (SLOT_Y0 - LEG_DEPTH) - (spool_y0() + SPOOL_POCKET)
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
            "knot room over spool": 1.6, "drop inside core": 1.0,
            "rib to trough": 0.2, "rib min width": 4.0, "rib to lid screw": 0.5,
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
        bad.append("near leg longer than finger v6's 11.8")
    if r["drop off core middle"] > 0.05:
        bad.append("line does not leave the middle of the core")
    if not (0.0 < RIB_SQUEEZE <= 0.3):
        bad.append("rib squeeze outside 0..0.3")
    return r, bad

if __name__ == "__main__":
    r, bad = checks()
    for k, v in r.items():
        print(f"{k:26s} {v:7.2f}")
    for hand in ("left", "right"):
        with open(f"palm_{hand}.scad", "w") as f:
            f.write(scad(hand))
    print("wrote palm_left.scad and palm_right.scad (thumb base not redrawn)")
    print("\n".join(ASSEMBLY))
    print("ALL CHECKS PASS" if not bad else "FAIL: " + ", ".join(bad))
