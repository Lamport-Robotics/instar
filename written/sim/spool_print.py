"""The spool that winds a finger's tendon, drawn for printing.

Version 4. Writes spool.scad for OpenSCAD. Run: python3 spool_print.py
(Python 3.8+, no packages). It fits on the output shaft of the Feetech
SCS0009. From its datasheet: shaft 20 teeth, 3.95 mm across, horn screw
M2 x 4.
https://pages.switch-science.com/comparison/files/feetech/serial-scs/SCS0009_datasheet.pdf
Shaft 3.2 mm above the case, M2 thread: Feetech outline drawing, section 9,
read at Lamport in the review of palm v4. I have not measured a servo.

What changed from version 3, and why (review of v3, 24 Dec).
- Print it top face down. The stand-off is set by the floor of the blind
  bore: a ring 0.75 mm wide between the 2.3 mm screw hole and the 3.8 mm
  bore, which the screw pulls down onto the end of the shaft. Printed
  bottom face down, as v3 said, that ring is a ledge laid over air and its
  height is whatever the sag makes it. Top face down, it is built up from
  solid layers and is as true as the printer's Z. The ledge over air moves
  to the seat of the screw head (0.85 mm wide round the 2.3 hole, over the
  4.0 recess). That seat only carries the head, and tightening the screw
  takes up its sag; no height in the hand depends on it.
- The flange printed last then overhangs the core by 1.225 mm. v4 gives
  its inside face a 45 degree cone, 1.225 mm tall, so nothing is printed
  flat over air. The cone ends 1.35 mm short of the line's band (checked
  below), so the line still lies on a straight core.
- The stand-off. v3 said to set 0.3 mm with a feeler. The review showed it
  sets itself: the bore is 2.9 deep, the shaft 3.2 tall, so the bore floor
  meets the shaft end with 0.3 left under the spool. No feeler. It holds
  only as far as the drawing's 3.2 and a printed 2.9 are true, so measure
  the bore depth of the print with a depth gauge before fitting.
- Pocket: palm v6 made the spool pocket 9.9 mm, so 2.0 mm stands over the
  top flange for the knot and the screw head. A pan head that stands
  0.4 mm proud of its 1.2 mm recess (ISO 7045 allows 1.6 mm high) is
  checked against that air, with room for a knot of 1.2 mm.
Kept: line centre on 9.5 mm (core 9.05), flange 11.5, one layer of 0.75
turn, anchor hole inside the core, press-fit plain bore that the spline
cuts its own grooves in. Whether the press fit holds at stall is the
first bench test.

Winding sense: the line leaves on the little-finger side and wraps away
from the finger, so the closing servo turns opposite ways on the two
hands. That sign belongs in the hand's code, not in this part.

Open: the depth of the M2 thread in the shaft is on no page I have, so
the screw length below is a count, not a fit. M2 x 6 reaches about 2.5 mm
into the shaft. Check on a real servo before printing. The knot's size is
a guess (1.2 mm); none has been tied. Nothing has been printed.
"""

LINE_MM = 0.45                 # 65 lb braid, from my tendon line page
WIND_D_MM = 9.5                # to the line's centre, finger_params v4
CORE_D_MM = WIND_D_MM - LINE_MM
SHAFT_OD_MM = 3.95             # datasheet
SHAFT_ABOVE_CASE_MM = 3.2      # Feetech outline, section 9 (read at Lamport)
BORE_MM = 3.80                 # press fit: 0.15 under the tooth tips
STANDOFF_MM = 0.3              # air between case and spool, set by the bore floor
BORE_DEPTH_MM = SHAFT_ABOVE_CASE_MM - STANDOFF_MM   # blind, 2.9
FLANGE_D_MM = 11.5             # palm pocket takes this
FLANGE_H_MM = 1.0
LINE_FROM_CASE_MM = 4.1        # palm v5/v6: bend_y - spool_y0
POCKET_L_MM = 9.9              # palm v6 spool pocket
SCREW_HOLE_MM = 2.3            # M2 clearance
SCREW_HEAD_D_MM = 4.0          # M2 pan head, recessed
SCREW_HEAD_H_MM = 1.2          # recess depth
HEAD_MAX_H_MM = 1.6            # ISO 7045 M2 pan head, upper height (from the review)
KNOT_MM = 1.2                  # guess: must not pull through the 0.9 anchor; not tied yet
ANCHOR_MM = 0.9                # hole from the notch up through the top flange, knot on top
ANCHOR_IN_MM = 0.3             # anchor hole sits this far inside the core
NOTCH_H_MM = 1.0               # notch into the anchor hole, centred on the line's height
MIN_WALL_MM = 1.2              # my rule for printed PAHT-CF walls
MIN_LEDGE_CLEAR_MM = 0.5       # my rule: cone ends this far from the line's band
TAKE_UP_MM = 22.35             # line for a closed finger, finger_params v4
SERVO_TRAVEL_DEG = 270.0       # the travel I allow myself on the SCS0009
PRINT_FACE = "top"             # which face lies on the bed; see header
PI = 3.141592653589793

# Heights measured from the spool's own bottom face (z = 0, the case side).
Z_CORE0 = FLANGE_H_MM
Z_LINE = LINE_FROM_CASE_MM - STANDOFF_MM            # 3.8 from spool bottom
CORE_H_MM = 2 * (Z_LINE - Z_CORE0)                  # core centred on the line
Z_CORE1 = Z_CORE0 + CORE_H_MM
Z_TOP = Z_CORE1 + FLANGE_H_MM
ANCHOR_R = CORE_D_MM / 2 - ANCHOR_MM / 2 - ANCHOR_IN_MM
OVERHANG_MM = (FLANGE_D_MM - CORE_D_MM) / 2
CONE_H_MM = OVERHANG_MM                             # 45 degrees: rise equals reach


def checks():
    r, bad = {}, []
    deg = TAKE_UP_MM / (PI * WIND_D_MM) * 360
    r["turn to close (deg)"] = deg
    r["core height"] = CORE_H_MM
    r["line from case"] = STANDOFF_MM + Z_CORE0 + CORE_H_MM / 2
    r["spool height"] = Z_TOP
    r["top from case"] = STANDOFF_MM + Z_TOP
    r["air to pocket end"] = POCKET_L_MM - (STANDOFF_MM + Z_TOP)
    r["wall round bore"] = (CORE_D_MM - BORE_MM) / 2
    r["bore floor ring"] = (BORE_MM - SCREW_HOLE_MM) / 2
    r["head seat ring"] = (SCREW_HEAD_D_MM - SCREW_HOLE_MM) / 2
    r["lip above core"] = OVERHANG_MM
    r["cone top (z)"] = Z_CORE0 + CONE_H_MM
    r["cone to line band"] = (Z_LINE - LINE_MM / 2) - (Z_CORE0 + CONE_H_MM)
    r["cone to notch"] = (Z_LINE - NOTCH_H_MM / 2) - (Z_CORE0 + CONE_H_MM)
    r["solid over bore"] = Z_TOP - BORE_DEPTH_MM - SCREW_HEAD_H_MM
    r["head proud of top"] = HEAD_MAX_H_MM - SCREW_HEAD_H_MM
    r["air over head"] = r["air to pocket end"] - r["head proud of top"]
    r["air over knot"] = r["air to pocket end"] - KNOT_MM
    r["anchor to flange edge"] = FLANGE_D_MM / 2 - ANCHOR_R - ANCHOR_MM / 2
    r["anchor to bore"] = ANCHOR_R - ANCHOR_MM / 2 - BORE_MM / 2
    r["anchor to screw head"] = ANCHOR_R - ANCHOR_MM / 2 - SCREW_HEAD_D_MM / 2
    r["M2x6 into shaft"] = 6.0 - r["solid over bore"]
    for k, v in r.items():
        print(f"{k:24s} {v:7.2f}")
    if deg > SERVO_TRAVEL_DEG + 0.5:
        bad.append("spool too small for the travel")
    if abs(r["line from case"] - LINE_FROM_CASE_MM) > 0.01:
        bad.append("line not where palm drops it")
    if r["air to pocket end"] < 0.3:
        bad.append("spool too tall for its pocket")
    if r["air over head"] < 0.3:
        bad.append("screw head may touch pocket end")
    if r["air over knot"] < 0.3:
        bad.append("no room for the knot")
    if BORE_DEPTH_MM < 2.5:
        bad.append("too little of the shaft in the bore")   # my rule: at least 2.5 of 3.2 mm gripped
    if PRINT_FACE != "top":
        bad.append("bore floor would print over air")       # the stand-off depends on it
    if r["bore floor ring"] < 0.5:
        bad.append("bore floor ring too narrow to stop the shaft")
    if r["wall round bore"] < MIN_WALL_MM:
        bad.append("wall round bore")
    if r["lip above core"] < 2 * LINE_MM:
        bad.append("flange too low for one layer")
    if r["cone to line band"] < MIN_LEDGE_CLEAR_MM or r["cone to notch"] < 0.2:
        bad.append("flange cone reaches the line")
    if r["anchor to flange edge"] < 1.0:
        bad.append("anchor too near flange edge")
    if r["anchor to bore"] < 0.8:
        bad.append("anchor too near the bore")
    if r["anchor to screw head"] < 1.0:
        bad.append("anchor too near screw head")
    if r["solid over bore"] < 2.0:
        bad.append("too little plastic between bore and screw head")
    if r["M2x6 into shaft"] < 2.0:
        bad.append("M2x6 too short")
    if CORE_H_MM < 2.0:
        bad.append("core too short for 0.75 turn")
    if BORE_MM >= SHAFT_OD_MM:
        bad.append("bore not a press fit")
    return r, bad


def scad():
    nz = Z_LINE - NOTCH_H_MM / 2
    return f"""// Instar finger spool v4, printed PAHT-CF.
// PRINT TOP FACE DOWN (the face with the screw head recess on the bed), so the
// bore floor that sets the {STANDOFF_MM} mm stand-off is built on solid layers.
// Drawn here in fitting position, case side at z = 0: flip it in the slicer.
$fn=96;
difference(){{
 union(){{
  cylinder(d={FLANGE_D_MM},h={Z_CORE0});
  // 45 degree cone under the case-side flange, so it never prints over air
  translate([0,0,{Z_CORE0}]) cylinder(d1={FLANGE_D_MM},d2={CORE_D_MM:.3f},h={CONE_H_MM:.3f});
  translate([0,0,{Z_CORE0}]) cylinder(d={CORE_D_MM:.3f},h={CORE_H_MM:.3f});
  translate([0,0,{Z_CORE1:.3f}]) cylinder(d={FLANGE_D_MM},h={FLANGE_H_MM});
 }}
 // blind press-fit bore for the splined shaft; its floor stops the shaft
 translate([0,0,-0.01]) cylinder(d={BORE_MM},h={BORE_DEPTH_MM}+0.01);
 cylinder(d={SCREW_HOLE_MM},h={Z_TOP:.3f}+1);
 translate([0,0,{Z_TOP - SCREW_HEAD_H_MM:.3f}]) cylinder(d={SCREW_HEAD_D_MM},h=2);
 // anchor: inside the core, from the notch up through the top flange
 translate([{ANCHOR_R:.3f},0,{nz:.3f}]) cylinder(d={ANCHOR_MM},h={Z_TOP - nz:.3f}+0.02,$fn=24);
 // notch at the line's height: leads the line from the core surface into the anchor hole
 translate([{ANCHOR_R:.3f},{-ANCHOR_MM / 2},{nz:.3f}]) cube([{CORE_D_MM / 2 - ANCHOR_R:.3f}+0.5,{ANCHOR_MM},{NOTCH_H_MM}]);
}}
"""


if __name__ == "__main__":
    import sys
    r, bad = checks()
    with open("spool.scad", "w") as f:
        f.write(scad())
    print("wrote spool.scad")
    print("print: top face down" if PRINT_FACE == "top" else "print: bottom face down")
    print("ALL CHECKS PASS" if not bad else "FAIL: " + ", ".join(bad))
    sys.exit(1 if bad else 0)
