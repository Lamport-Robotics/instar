"""The spool that winds a finger's tendon, drawn for printing.

Version 2. Writes spool.scad for OpenSCAD. Run: python3 spool_print.py
It fits on the output shaft of the Feetech SCS0009. From its datasheet:
shaft 20 teeth, 3.95 mm across, horn screw M2 x 4.
https://pages.switch-science.com/comparison/files/feetech/serial-scs/SCS0009_datasheet.pdf

What changed from version 1, and why. The review of finger v3 showed my
line path was wrong: a closed finger takes 22.35 mm of line (7.45 mm per
knuckle, finger_path.py and finger_params.py v4), not 16.5 mm. For that
to fit in 270 degrees of servo travel the line must wind on 9.5 mm,
measured to its centre. So the core is 9.5 - 0.45 = 9.05 mm, and the
flange is 11.5 mm, the size palm_print.py v4 leaves room for.
The overall height stays 7.5 mm, as the palm pocket expects.

The line takes 0.75 of a turn, one layer, so the flange only has to
stand clear of one line, not of a stack. My rule is now two line widths
of lip above the core, not four.

Which way it winds. In the palm the tendon runs 2.05 mm off the finger's
centre toward the little finger, so the line must leave the spool on the
little-finger side (palm_print.py v4). The spool itself is round and the
anchor is a hole with a notch on one side only for the line, which
can be tied on either way round, so the same part serves both hands. The winding
sense is set when the line is tied on: seen from the top of the spool,
the line leaves on the little-finger side and wraps away from the finger.
On the left hand that is the mirror of the right, so the servo that
closes a finger turns the opposite way on each hand. That sign belongs
in the hand's code, not in this part.

Two storeys as before: a hub that grips the shaft, and above the end of
the shaft a solid core the line winds on, with only the screw through.
A 20 tooth spline 3.95 mm across cannot be printed true on my printer, so
the hub bore is a plain hole a little under the shaft; the teeth cut their
own grooves when it is pressed on, and the screw holds it down. Whether
that grip slips at stall is the first thing to test. The larger core
lowers the line pull for the same servo torque; the torque the grip
must carry is the servo's stall torque, the same as in version 1.

Open: how far the shaft stands above the case; the datasheet does not
say. SHAFT_ENGAGE_MM is my guess and must be measured on a real servo
before printing. The M2 x 4 screw from the box is too short for this
stack; it needs about M2 x 8 (length not checked against a real servo).
"""

LINE_MM = 0.45                 # 65 lb braid, from my tendon line page
WIND_D_MM = 9.5                # to the line's centre, finger_params v4
CORE_D_MM = WIND_D_MM - LINE_MM
SHAFT_OD_MM = 3.95             # datasheet
BORE_MM = 3.80                 # press fit: 0.15 under the tooth tips
SHAFT_ENGAGE_MM = 2.5          # UNKNOWN, measure on the servo first
HUB_D_MM = 10.0                # 3 mm of wall round the bore
CORE_H_MM = 3.0                # one layer, 0.75 turn, needs ~1 mm axially
FLANGE_D_MM = 11.5             # palm_print v4 pocket takes this
FLANGE_H_MM = 1.0
SCREW_HOLE_MM = 2.3            # M2 clearance
SCREW_HEAD_D_MM = 4.0          # M2 pan head, recessed
SCREW_HEAD_H_MM = 1.2
ANCHOR_MM = 0.9                # hole up through the top flange, knot on top
ANCHOR_IN_MM = 0.3             # anchor hole sits this far inside the core
NOTCH_H_MM = 1.0               # notch at the top of the core into the hole
MIN_WALL_MM = 1.2              # my rule for printed PAHT-CF walls
SPOOL_L_MM = 7.5               # height the palm pocket allows (palm v4)
TAKE_UP_MM = 22.35             # line for a closed finger, finger_params v4
SERVO_TRAVEL_DEG = 270.0       # the travel I allow myself on the SCS0009
PI = 3.141592653589793


def checks():
    hub_wall = (HUB_D_MM - BORE_MM) / 2
    lip = (FLANGE_D_MM - CORE_D_MM) / 2
    # Version 1 stood the anchor hole just outside the core. With an
    # 11.5 mm flange on a 9.05 mm core that leaves 0.32 mm of flange
    # outside the hole, less than one printed line, so my check failed.
    # Now the hole sits inside the core, and a notch at the top of the
    # core leads the line from the winding into it.
    anchor_r = CORE_D_MM / 2 - ANCHOR_MM / 2 - ANCHOR_IN_MM
    outer_wall = FLANGE_D_MM / 2 - anchor_r - ANCHOR_MM / 2
    screw_gap = anchor_r - ANCHOR_MM / 2 - SCREW_HOLE_MM / 2
    head_gap = anchor_r - ANCHOR_MM / 2 - SCREW_HEAD_D_MM / 2
    core_wall = (CORE_D_MM - SCREW_HOLE_MM) / 2
    head_floor = 2 * FLANGE_H_MM + CORE_H_MM - SCREW_HEAD_H_MM
    screw_len = head_floor + 3.0   # 3 mm into the shaft
    height = SHAFT_ENGAGE_MM + 2 * FLANGE_H_MM + CORE_H_MM
    deg = TAKE_UP_MM / (PI * WIND_D_MM) * 360
    print(f"core {CORE_D_MM:.2f} mm, line centre on {WIND_D_MM} mm")
    print(f"closing a finger turns the spool {deg:.0f} deg")
    print(f"hub wall round bore {hub_wall:.2f} mm")
    print(f"flange lip above core {lip:.2f} mm ({lip / LINE_MM:.1f} line widths)")
    print(f"core wall round the screw {core_wall:.2f} mm")
    print(f"flange wall outside the anchor hole {outer_wall:.2f} mm")
    print(f"anchor hole to screw hole {screw_gap:.2f} mm, to screw head {head_gap:.2f} mm")
    print(f"height {height:.2f} mm (palm allows {SPOOL_L_MM})")
    print(f"screw needs about {screw_len:.1f} mm under the head")
    assert deg <= SERVO_TRAVEL_DEG + 0.5, "spool too small for the travel"
    assert hub_wall >= MIN_WALL_MM
    assert core_wall >= MIN_WALL_MM
    assert outer_wall >= 1.0, "anchor hole too near the flange edge"
    assert screw_gap >= MIN_WALL_MM, "anchor hole too near the screw"
    assert head_gap >= 1.0, "anchor hole too near the screw head"
    assert lip >= 2 * LINE_MM, "flange too low for one layer of line"
    assert height <= SPOOL_L_MM + 1e-9, "spool taller than its pocket"
    assert BORE_MM < SHAFT_OD_MM


def scad():
    z1 = SHAFT_ENGAGE_MM
    z2 = z1 + FLANGE_H_MM
    z3 = z2 + CORE_H_MM
    top = z3 + FLANGE_H_MM
    ar = CORE_D_MM / 2 - ANCHOR_MM / 2 - ANCHOR_IN_MM
    return f"""$fn=96;
difference(){{
 union(){{
  cylinder(d={HUB_D_MM},h={z1});
  translate([0,0,{z1}]) cylinder(d={FLANGE_D_MM},h={FLANGE_H_MM});
  translate([0,0,{z2}]) cylinder(d={CORE_D_MM},h={CORE_H_MM});
  translate([0,0,{z3}]) cylinder(d={FLANGE_D_MM},h={FLANGE_H_MM});
 }}
 translate([0,0,-0.01]) cylinder(d={BORE_MM},h={z1}+0.01);
 cylinder(d={SCREW_HOLE_MM},h={top}+1);
 translate([0,0,{top - SCREW_HEAD_H_MM}]) cylinder(d={SCREW_HEAD_D_MM},h=2);
 // anchor: inside the core, from the notch up through the top flange
 translate([{ar},0,{z3 - NOTCH_H_MM}])
  cylinder(d={ANCHOR_MM},h={NOTCH_H_MM + FLANGE_H_MM}+0.02);
 // notch: leads the line from the core surface into the anchor hole
 translate([{ar},{-ANCHOR_MM / 2},{z3 - NOTCH_H_MM}])
  cube([{CORE_D_MM / 2 - ar}+0.5,{ANCHOR_MM},{NOTCH_H_MM}+0.01]);
}}
"""


if __name__ == "__main__":
    checks()
    with open("spool.scad", "w") as f:
        f.write(scad())
    print("wrote spool.scad")
