"""Palm of one hand for printing, as OpenSCAD text. Version 7.

Writes palm_left.scad and palm_right.scad: the palm block (z 0..28) and a
2 mm back lid (z 28..30) with ribs under it. The right palm is the left
one mirrored.
Axes: x across (0 = little-finger edge of the left palm), y from wrist (0)
to knuckle line (65), z from palm skin (0) to back of hand (30).
What is cut into the block:
- four finger servo pockets, open to the back;
- a spool pocket in front of each finger servo;
- a tendon path for each finger: down from the spool, a 90 degree turn of
  radius BEND_R, then 2 mm above the palm skin to the knuckle;
- a fork at the knuckle line for each finger's first tongue;
- lid screw holes, a wire trough, a wire notch at the wrist, and a cable
  relief at the wrist end of each servo pocket;
- four blind M3 tap holes for the STS3215 wrist horn (horn figures are from
  a bracket design page, not from Feetech: CHECK ON THE REAL HORN).

New in version 7 (review of palm v6, 25 Dec):
- Thumb pockets out. The thumb servos move to the forearm
  (thumb_layout.py v1, forearm_layout.py v2). How the two thumb lines
  enter the palm and where their sheaths stop is NOT drawn here: it waits
  for the thumb base, which decides where the lines must arrive. There is
  no room for a 4 mm sheath over the servos (2.9 mm of air) or in a 1.5 mm
  side wall, so the sheaths will most likely stop at the wrist and the
  bare lines run on inside. OPEN.
- Drop hole, bend and channel 1.3 mm (were 1.0). The review packed the
  doubled 0.45 mm line and a 0.3 mm pull wire at 0.9 mm across a 1.0 mm
  hole. 1.3 leaves 0.4 mm packed that way. All four strands in one flat
  row would be 1.5 and would not pass; the fold is expected to pack. The 0.45 is the line's rating figure, not a
  measurement: if the real line is thicker, widen again.
- Spool notch and tie point. Step 3 now says where the anchor notch points
  when the spool is pressed on, and step 8 names the servo step to tie at.
  From the review's sum on the datasheet (300 degrees over steps 0..1023,
  middle 511; 269.6 degrees of take-up spread evenly): the take-up ends are
  steps 51 and 971, 15 degrees inside the servo's own ends.
- Lid screws. Two more on the wrist edge, at x 20 and 40, either side of
  the wire notch, so the longest span between screws along that edge is
  20 mm (was 52). As a simple beam the lift under one rib goes with the
  span cubed, about 1/18 of before.
  This is a sum, not a test. Screws 0 and 1 move to y 2.5 to clear the
  cable relief.
- Cable. The datasheet photograph seems to show the cable leaving at the
  wrist end, at a corner. Where exactly is unknown until a servo is in
  hand. So the rib now presses only on the middle 6 mm of each case's
  width, leaving 3 mm clear at both corners, and a relief 1.3 mm deep
  into the wrist wall over the top 3.8 mm of each pocket gives a cable that
  leaves the end face room to turn up into the trough. Both are room, not
  a guess at the exit; CONFIRM ON A REAL SERVO.
- Comment lines name finger_print.py v7 (its knuckle sizes are v6's).
Kept from version 6: assembly as one piece (servo, spool, line), rib
squeeze 0.1 mm, spool pocket 9.9 mm, fork for finger v7 (cheek A 2.0,
tongue 3.4, spring pocket 5.6..10.8, slot 2.0..11.0, tendon 3.9), shaft
5.7 mm off the middle toward the back, spool centre z = 19.35.
OPEN: thumb line entry and sheath stops; SCS0009 cable exit; friction in
the bend; thread in PAHT-CF; dowel hole fits (pin test piece); real horn
holes; knot size and diameter of the real line.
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
SPOOL_D, SPOOL_CORE = 11.5, 9.5          # spool v3/v4
SPOOL_TOP = 0.3 + 7.6                    # spool stands 0.3 off the case, 7.6 tall
SPOOL_POCKET = 9.9                       # 2.0 over the spool for knot and screw head
DROP = 4.1                               # line leaves the core's middle, from the case
CORE_Y = (0.3 + 1.0, 0.3 + 6.6)          # spool core, from the case
F_WIDTH, F_THICK = 13.0, 11.0            # finger knuckle, finger_print.py v7
R = F_THICK / 2
SLOT_A, SLOT_B = 2.0, 11.0               # slot across the finger, from cheek A
TENDON_A = 3.9                           # middle of the 3.4 tongue
POCKET_A, POCKET_B = 5.6, 10.8           # spring pocket across the finger
CLR = 0.3
PIN_D = 2.95                             # press fit for 3 mm dowel, guess -> test piece
LEG_SLOT, LEG_DEPTH, LEG_OFF = 0.6, 6.0, 2.2   # as finger v7, back-of-hand side
CHANNEL_D, CHANNEL_Z = 1.3, 2.0          # v7: 1.3 (was 1.0) for the doubled line and pull wire
LINE_D, PULL_WIRE = 0.45, 0.3            # rating figure of the line, not measured; pull wire
BEND_R = 3.0                             # radius of the 90 degree tendon turn (my choice)
TAP_D, SCREW_DEPTH = 1.6, 8.0            # M2 tap hole; M2 x 8 through a 2 mm lid
TROUGH_Y = (8.0, 14.0)
NOTCH_W = 8.0
RIB_Y = (WRIST, 7.8)                     # rib over the servo's wrist end, short of the trough
RIB_W = 6.0                              # v7: middle 6 mm of the case only, corners left for the cable
RIB_SQUEEZE = 0.1                        # rib drawn this far into the case top (guess; sand to fit)
RELIEF_Y = 1.3                           # v7: cable relief into the wrist wall
RELIEF_H = 3.8                           # v7: over the top 3.8 mm of the pocket (case top 25.1), 1.1 clear of the horn holes
HORN_X, HORN_Z = 30.0, 14.0
HORN_PCD = 14.0
HORN_D, HORN_T = 19.95, 4.5
HORN_TAP, HORN_DEPTH = 2.5, 5.0
RELIEF_D, RELIEF_T = 7.0, 1.5
F = "$fn=32"
NAMES = ["little", "ring", "middle", "index"]
BODY_TOP = PALM[2] - LID
SERVO_TOP = WALL + SV_L + FIT
CASE_TOP = WALL - FIT + SV_L             # top of a servo resting on its pocket floor
CAB_Z0 = CASE_TOP - RELIEF_H

# Servo steps, from the review's reading of the SCS0009 datasheet: 300 degrees
# over 0..1023, middle 511. Take-up 269.6 degrees (finger_params.py) spread evenly.
STEPS_PER_DEG = 1024 / 300
TAKE_UP_DEG = 269.6
MID_STEP = 511
END_STEPS = (round(MID_STEP - TAKE_UP_DEG / 2 * STEPS_PER_DEG),
             round(MID_STEP + TAKE_UP_DEG / 2 * STEPS_PER_DEG))
SPARE_DEG = 150 - TAKE_UP_DEG / 2

ASSEMBLY = [
    "Servo, spool and line, one finger at a time, lid off:",
    "1. Cut both ears of the SCS0009 flush with the case.",
    "2. Lead the line in from the fork: along the channel, round the bend and up",
    "   the 1.3 mm drop hole into the spool pocket. A 0.3 mm wire folded over the",
    "   line pulls it through. Leave about 100 mm out of the back.",
    f"3. With the servo outside the palm, powered and sent to step {MID_STEP} (its middle;",
    "   it is only there while powered), press the spool on the shaft until the bore's",
    "   floor meets the shaft end. Turn the spool before pressing so that, looking at",
    "   the spool from its screw end, servo held as it sits in the palm, back of the",
    "   hand up, the anchor notch points toward the lid, leaning 45 degrees to the",
    "   index side: 135 degrees round from",
    "   where the line meets the core on the little-finger side. Fit the M2 screw.",
    "4. Pass the line through the anchor hole in the top flange and knot it.",
    "5. Lower servo and spool from the back as one piece, shaft toward the back,",
    "   pulling the slack out at the fork so no loop is caught under the case.",
    "6. Lay the servo cable up through the relief at the wrist end of the pocket,",
    "   along the trough and out through the wrist notch. It must not lie under",
    "   the middle 6 mm of the case top, where the rib presses.",
    "7. Lid on: the rib presses each servo's wrist end down. Five M2 x 8 screws.",
    "8. Fit the fingers (finger_print.py gives the knuckle order). Find which of",
    f"   steps {END_STEPS[0]} and {END_STEPS[1]} pays line out (send each slowly, line slack,",
    "   and watch the spool). Send the servo there: that is the finger fully open.",
    "   Tie the line to the tip with the finger straight and the line just taut.",
    f"   The servo's own ends are {SPARE_DEG:.0f} degrees beyond; never send past these steps.",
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

def rib_spans(i):
    """x spans of the rib over servo i: middle RIB_W only, wire notch left out."""
    x0, x1 = finger_x(i) - RIB_W / 2, finger_x(i) + RIB_W / 2
    n0, n1 = PALM[0] / 2 - NOTCH_W / 2, PALM[0] / 2 + NOTCH_W / 2
    if x1 <= n0 or x0 >= n1:
        return [(x0, x1)]
    return [s for s in ((x0, min(x1, n0)), (max(x0, n1), x1)) if s[1] - s[0] > 0.01]

def relief_box(i):
    """x0, y0, x1, y1 of the cable relief at servo i's wrist end."""
    cx = finger_x(i)
    return (cx - SV_W / 2 - FIT, WRIST - FIT - RELIEF_Y, cx + SV_W / 2 + FIT, WRIST - FIT)

SLOT_Y0 = PALM[1] - R - CLR              # back wall of the slot, 5.8 behind the pin
LEG_Z = R + LEG_OFF                      # 7.7, back-of-hand side
LID_SCREWS = [(4.0, 2.5), (PALM[0] - 4.0, 2.5), (5.0, 48.0), (20.0, 2.5), (40.0, 2.5)]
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
        rb = relief_box(i)
        out.append("  " + cube((rb[0], rb[1], CAB_Z0), (rb[2], rb[3] + 0.01, top)))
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
        out.append("  " + cube((across(i, POCKET_A), SLOT_Y0 - LEG_DEPTH, LEG_Z - LEG_SLOT / 2),
                               (across(i, POCKET_B), SLOT_Y0 + 0.1, LEG_Z + LEG_SLOT / 2)))
    out.append("  // thumb: servos are in the forearm; line entry waits for the thumb base")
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
    head = [f"// Instar palm v7, {hand} hand, printed PAHT-CF. Palm skin is z=0, knuckle line y=65.",
            f"// Pairs with finger_index_{hand}.scad (finger_print.py v7). Spring helix: check on the spring.",
            "// No thumb pockets: thumb servos are in the forearm. Thumb line entry not drawn yet."]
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
        b.append(relief_box(i))
        b.append((cx - (SPOOL_D + 1) / 2, spool_y0(), cx + (SPOOL_D + 1) / 2, spool_y0() + SPOOL_POCKET))
        b.append((across(i, SLOT_A), SLOT_Y0 - LEG_DEPTH, across(i, SLOT_B), PALM[1] + 1))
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
    r["wrist wall at relief"] = WRIST - FIT - RELIEF_Y                    # v7
    r["skin"] = CHANNEL_Z - CHANNEL_D / 2
    r["spool pocket web"] = (finger_x(1) - finger_x(0)) - (SPOOL_D + 1)
    r["spool under lid"] = BODY_TOP - (sp + SPOOL_D / 2)
    r["spool stop under servo"] = (sp - (SPOOL_D + 1) / 2) - (WALL + FIT)
    r["bend under spool"] = (sp - (SPOOL_D + 1) / 2) - (CHANNEL_Z + BEND_R)
    r["drop inside pocket"] = (SPOOL_D + 1) / 2 - SPOOL_CORE / 2
    r["drop length"] = sp - (CHANNEL_Z + BEND_R)
    r["knot room over spool"] = SPOOL_POCKET - SPOOL_TOP
    r["drop off core middle"] = abs(DROP - sum(CORE_Y) / 2)
    r["drop inside core"] = min(DROP - CORE_Y[0], CORE_Y[1] - DROP) - CHANNEL_D / 2
    r["pull-through room"] = CHANNEL_D - 2 * LINE_D                     # v7: doubled line, wire strands in its grooves (review's packing)
    r["rib to trough"] = TROUGH_Y[0] - RIB_Y[1]
    r["rib height"] = BODY_TOP - (CASE_TOP - RIB_SQUEEZE)
    r["rib squeeze"] = RIB_SQUEEZE
    r["rib min width"] = min(x1 - x0 for i in range(4) for (x0, x1) in rib_spans(i))
    r["rib clear of case corner"] = min(min(x0 - (finger_x(i) - SV_W / 2), (finger_x(i) + SV_W / 2) - x1)
                                        for i in range(4) for (x0, x1) in rib_spans(i))   # v7
    r["rib to lid screw"] = min(clear_to_box(x, y, 1.2, (x0, RIB_Y[0], x1, RIB_Y[1]))
                                for (x, y) in LID_SCREWS for i in range(4) for (x0, x1) in rib_spans(i))
    r["wrist edge screw span"] = max(b - a for a, b in zip(*[sorted(x for x, y in LID_SCREWS if y < WRIST)[k:]
                                                               for k in (0, 1)]))   # v7
    r["relief to horn hole"] = CAB_Z0 - (max(z for _, z in HORN_HOLES) + HORN_TAP / 2)   # v7
    r["relief to horn relief"] = CAB_Z0 - (HORN_Z + RELIEF_D / 2)
    r["run to slot"] = SLOT_Y0 - (bend_y() + BEND_R)
    r["between slots"] = across(1, SLOT_A) - across(0, SLOT_B)
    r["finger gap"] = (finger_x(1) - finger_x(0)) - F_WIDTH
    r["tendon inside slot"] = min(TENDON_A - SLOT_A, SLOT_B - TENDON_A) - CHANNEL_D / 2
    r["tendon to spring pocket"] = (POCKET_A - TENDON_A) - CHANNEL_D / 2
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
    r["screw to horn hole"] = min(math.hypot(x - hx, max(0.0, (BODY_TOP - SCREW_DEPTH) - hz))
                                  - TAP_D / 2 - HORN_TAP / 2
                                  for (x, y) in LID_SCREWS if y < WRIST for (hx, hz) in HORN_HOLES)   # v7
    r["screw 2 over tendon"] = (BODY_TOP - SCREW_DEPTH) - (CHANNEL_Z + CHANNEL_D / 2)
    r["horn hole floor"] = (WRIST - FIT) - HORN_DEPTH
    r["horn thread"] = 8.0 - HORN_T
    r["horn screw short of floor"] = HORN_DEPTH - r["horn thread"]
    r["horn disc to skin/back"] = min(HORN_Z - HORN_D / 2, BODY_TOP - (HORN_Z + HORN_D / 2))
    r["horn hole to notch"] = SERVO_TOP - max(z for _, z in HORN_HOLES) - HORN_TAP / 2
    r["relief floor"] = (WRIST - FIT) - RELIEF_T
    r["take-up end steps lo"] = END_STEPS[0]
    r["take-up end steps hi"] = END_STEPS[1]
    r["spare deg each end"] = SPARE_DEG
    need = {"web": 1.0, "side wall": 1.5, "far wall": 1.5, "wrist wall": 5.5,
            "wrist wall at relief": 4.0, "skin": 1.2,
            "spool pocket web": 0.8, "spool under lid": 0.5, "spool stop under servo": 5.0,
            "bend under spool": 0.3, "drop inside pocket": 0.5,
            "knot room over spool": 1.6, "drop inside core": 1.0, "pull-through room": 0.3,
            "rib to trough": 0.2, "rib min width": 4.0, "rib clear of case corner": 2.5,
            "rib to lid screw": 0.5, "relief to horn hole": 1.0, "relief to horn relief": 1.0,
            "run to slot": 5.0, "between slots": 2.0, "finger gap": 0.3,
            "tendon inside slot": 0.8, "tendon to spring pocket": 1.0,
            "trough depth": 2.0, "pin wall under": 3.0,
            "leg slot to pin": 0.3, "leg slot to tendon": 3.0,
            "leg slot to spool pocket": 3.0, "leg slot inside fork": 0.2,
            "screw 0 stock": 0.8, "screw 1 stock": 0.8, "screw 2 stock": 0.8,
            "screw 3 stock": 0.8, "screw 4 stock": 0.8, "screw to horn hole": 1.0,
            "screw 2 over tendon": 3.0, "horn hole floor": 0.6, "horn thread": 3.0,
            "horn screw short of floor": 0.5, "horn disc to skin/back": 1.0,
            "horn hole to notch": 1.0, "relief floor": 3.0, "run angle deg": 0.0,
            "spare deg each end": 10.0, "take-up end steps lo": 0}
    bad = [k for k, v in need.items() if r[k] < v - 1e-9]   # float floor
    if r["run angle deg"] > 10.0:
        bad.append("run angle deg > 10")
    if r["near leg max"] > 11.8 + 1e-9:
        bad.append("near leg longer than finger v7's 11.8")
    if r["drop off core middle"] > 0.05:
        bad.append("line does not leave the middle of the core")
    if not (0.0 < RIB_SQUEEZE <= 0.3):
        bad.append("rib squeeze outside 0..0.3")
    if r["wrist edge screw span"] > 20.0:
        bad.append("wrist edge screw span > 20")
    if END_STEPS[1] > 1023:
        bad.append("take-up end past step 1023")
    return r, bad

if __name__ == "__main__":
    r, bad = checks()
    for k, v in r.items():
        print(f"{k:26s} {v:7.2f}")
    for hand in ("left", "right"):
        with open(f"palm_{hand}.scad", "w") as f:
            f.write(scad(hand))
    print("wrote palm_left.scad and palm_right.scad (no thumb pockets; thumb line entry open)")
    print("\n".join(ASSEMBLY))
    print("ALL CHECKS PASS" if not bad else "FAIL: " + ", ".join(bad))
