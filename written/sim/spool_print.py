"""The spool that winds a finger's tendon, drawn for printing.

Version 3. Writes spool.scad for OpenSCAD. Run: python3 spool_print.py
(Python 3.8+, no packages). It fits on the output shaft of the Feetech
SCS0009. From its datasheet: shaft 20 teeth, 3.95 mm across, horn screw
M2 x 4.
https://pages.switch-science.com/comparison/files/feetech/serial-scs/SCS0009_datasheet.pdf

What changed from version 2, and why.
- The shaft. Version 2 guessed it stands 2.5 mm above the case. The outline
  drawing in section 9 of Feetech's specification, read at Lamport in the
  review of palm v4, gives 3.2 mm above a gear case 25.25 mm high, 28.45
  overall, thread M2. I have not measured a servo; the drawing is the source.
- Where the line leaves. Palm v5 drops the line 4.1 mm from the case top
  (bend_y = spool_y0 + SPOOL_L / 2, spool_y0 = top of the gear case) and
  gives the spool a pocket 8.7 mm long. Version 2 put the core 4.2 to 7.2
  mm from the case if pressed fully home, so the line would have left
  about 1.6 mm above the palm's drop hole.
- So the hub storey is gone. The bore is blind, 2.9 mm deep, and runs up
  through the bottom flange into the core, which is solid enough round it
  (2.6 mm wall). The spool stands 0.3 mm off the case so it does not rub
  it, the core runs 1.3 to 6.9 mm from the case with its middle at 4.1, and
  the notch that leads the line into the anchor hole is at 4.1 too.
  The spool is 7.6 mm tall and its top is 7.9 mm from the case, inside the
  8.7 mm pocket. Palm v5 calls the spool 8.2 long; only its middle (4.1)
  and pocket (8.7) are used there, and both still hold.
Kept from version 2: line centre on 9.5 mm (core 9.05), flange 11.5, one
layer of 0.75 turn, the anchor hole inside the core, press-fit plain bore
that the spline cuts its own grooves in.

How the 0.3 mm stand-off is set: press the spool on until it touches the
case, then back it off by the thickness of a 0.3 mm feeler or a sheet of
card before the screw is tightened. The screw pulls it down; nothing else
stops it. Whether the press fit holds at stall is the first bench test.

Winding sense: the line leaves on the little-finger side and wraps away
from the finger, so the closing servo turns opposite ways on the two
hands. That sign belongs in the hand's code, not in this part.

Open: the depth of the M2 thread in the shaft is not on any page I have,
so the screw length below is a count, not a fit. The box screw M2 x 4 is
too short; M2 x 6 reaches about 2.5 mm into the shaft. Check on a real
servo before printing. Nothing has been printed.
"""

LINE_MM = 0.45                 # 65 lb braid, from my tendon line page
WIND_D_MM = 9.5                # to the line's centre, finger_params v4
CORE_D_MM = WIND_D_MM - LINE_MM
SHAFT_OD_MM = 3.95             # datasheet
SHAFT_ABOVE_CASE_MM = 3.2      # Feetech outline, section 9 (read at Lamport)
BORE_MM = 3.80                 # press fit: 0.15 under the tooth tips
STANDOFF_MM = 0.3              # air between case and spool, set with a feeler
BORE_DEPTH_MM = SHAFT_ABOVE_CASE_MM - STANDOFF_MM   # blind, 2.9
FLANGE_D_MM = 11.5             # palm_print v4/v5 pocket takes this
FLANGE_H_MM = 1.0
LINE_FROM_CASE_MM = 4.1        # palm v5: bend_y - spool_y0
POCKET_L_MM = 8.7              # palm v5: SPOOL_L + 0.5
SCREW_HOLE_MM = 2.3            # M2 clearance
SCREW_HEAD_D_MM = 4.0          # M2 pan head, recessed
SCREW_HEAD_H_MM = 1.2
ANCHOR_MM = 0.9                # hole from the notch up through the top flange, knot on top
ANCHOR_IN_MM = 0.3             # anchor hole sits this far inside the core
NOTCH_H_MM = 1.0               # notch into the anchor hole, centred on the line's height
MIN_WALL_MM = 1.2              # my rule for printed PAHT-CF walls
TAKE_UP_MM = 22.35             # line for a closed finger, finger_params v4
SERVO_TRAVEL_DEG = 270.0       # the travel I allow myself on the SCS0009
PI = 3.141592653589793

# Heights measured from the spool's own bottom face (z = 0).
Z_CORE0 = FLANGE_H_MM
Z_LINE = LINE_FROM_CASE_MM - STANDOFF_MM            # 3.8 from spool bottom
CORE_H_MM = 2 * (Z_LINE - Z_CORE0)                  # core centred on the line
Z_CORE1 = Z_CORE0 + CORE_H_MM
Z_TOP = Z_CORE1 + FLANGE_H_MM
ANCHOR_R = CORE_D_MM / 2 - ANCHOR_MM / 2 - ANCHOR_IN_MM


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
    r["bore into core"] = BORE_DEPTH_MM - Z_CORE0
    r["lip above core"] = (FLANGE_D_MM - CORE_D_MM) / 2
    r["solid over bore"] = Z_TOP - BORE_DEPTH_MM - SCREW_HEAD_H_MM
    r["anchor to flange edge"] = FLANGE_D_MM / 2 - ANCHOR_R - ANCHOR_MM / 2
    r["anchor to bore"] = ANCHOR_R - ANCHOR_MM / 2 - BORE_MM / 2
    r["anchor to screw head"] = ANCHOR_R - ANCHOR_MM / 2 - SCREW_HEAD_D_MM / 2
    r["screw under head"] = r["solid over bore"]
    r["M2x6 into shaft"] = 6.0 - r["screw under head"]
    for k, v in r.items():
        print(f"{k:24s} {v:7.2f}")
    if deg > SERVO_TRAVEL_DEG + 0.5:
        bad.append("spool too small for the travel")
    if abs(r["line from case"] - LINE_FROM_CASE_MM) > 0.01:
        bad.append("line not where palm drops it")
    if r["air to pocket end"] < 0.3:
        bad.append("spool too tall for its pocket")
    if BORE_DEPTH_MM < 2.5:
        bad.append("too little of the shaft in the bore")   # my rule: at least 2.5 of 3.2 mm gripped
    if r["wall round bore"] < MIN_WALL_MM:
        bad.append("wall round bore")
    if r["lip above core"] < 2 * LINE_MM:
        bad.append("flange too low for one layer")
    if r["anchor to flange edge"] < 1.0:
        bad.append("anchor too near flange edge")
    if r["anchor to bore"] < 0.8:
        bad.append("anchor too near the bore")   # anchor and notch sit beside the bore, not over it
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
    return f"""// Instar finger spool v3, printed PAHT-CF, bottom face down. Bottom stands {STANDOFF_MM} mm off the servo case.
$fn=96;
difference(){{
 union(){{
  cylinder(d={FLANGE_D_MM},h={Z_CORE0});
  translate([0,0,{Z_CORE0}]) cylinder(d={CORE_D_MM},h={CORE_H_MM:.3f});
  translate([0,0,{Z_CORE1:.3f}]) cylinder(d={FLANGE_D_MM},h={FLANGE_H_MM});
 }}
 // blind press-fit bore for the splined shaft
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
    print("ALL CHECKS PASS" if not bad else "FAIL: " + ", ".join(bad))
    sys.exit(1 if bad else 0)
