"""The spool that winds a finger's tendon, drawn for printing.

Version 1. Writes spool.scad for OpenSCAD. Run: python3 spool_print.py
It fits on the output shaft of the Feetech SCS0009. From its datasheet:
shaft 20 teeth, 3.95 mm across, horn screw M2 x 4.
https://pages.switch-science.com/comparison/files/feetech/serial-scs/SCS0009_datasheet.pdf

The line must wind on 7 mm measured to its centre (finger_params.py v3),
so the core is 7 - 0.45 = 6.55 mm. Over a 3.95 mm shaft that leaves only
1.3 mm of wall, too thin to carry the torque. So the spool is in two
storeys: a wider hub that grips the shaft, and above the end of the
shaft a solid core that the line winds on, with only the screw through.
A 20 tooth spline 3.95 mm across cannot be printed true on my printer.
The hub bore is a plain hole a little under the shaft, so the teeth cut
their own grooves when it is pressed on, and the screw holds it down.
Whether that grip slips at stall is the first thing to test.
Open: how far the shaft stands above the case; the datasheet does not
say. SHAFT_ENGAGE_MM is my guess at a safe depth and must be measured
on the real servo before printing. The M2 x 4 screw from the box is
too short for this stack; it needs an M2 x 8 (length not checked).
"""

LINE_MM = 0.45                 # 65 lb braid, from my tendon line page
WIND_D_MM = 7.0                # to the line's centre, finger_params v3
CORE_D_MM = WIND_D_MM - LINE_MM
SHAFT_OD_MM = 3.95             # datasheet
BORE_MM = 3.80                 # press fit: 0.15 under the tooth tips
SHAFT_ENGAGE_MM = 2.5          # UNKNOWN, measure on the servo first
HUB_D_MM = 10.0                # 3 mm of wall round the bore
CORE_H_MM = 3.0                # 0.75 wraps of 0.45 line needs ~1 mm
FLANGE_D_MM = 11.0             # keeps the line from riding off
FLANGE_H_MM = 1.0
SCREW_HOLE_MM = 2.3            # M2 clearance
SCREW_HEAD_D_MM = 4.0          # M2 pan head, recessed
SCREW_HEAD_H_MM = 1.2
ANCHOR_MM = 0.9                # hole up through the top flange, knot on top
MIN_WALL_MM = 1.2              # my rule for printed PAHT-CF walls


def checks():
    hub_wall = (HUB_D_MM - BORE_MM) / 2
    lip = (FLANGE_D_MM - CORE_D_MM) / 2
    # The anchor hole stands just outside the core, so the line leaves
    # the winding straight up into it and the core is not cut at all.
    anchor_r = CORE_D_MM / 2 + ANCHOR_MM / 2
    outer_wall = FLANGE_D_MM / 2 - anchor_r - ANCHOR_MM / 2
    core_wall = (CORE_D_MM - SCREW_HOLE_MM) / 2
    # plastic between the screw head and the end of the shaft
    head_floor = 2 * FLANGE_H_MM + CORE_H_MM - SCREW_HEAD_H_MM
    screw_len = head_floor + 3.0   # 3 mm into the shaft
    print(f"core {CORE_D_MM:.2f} mm, line centre on {WIND_D_MM} mm")
    print(f"hub wall round bore {hub_wall:.2f} mm")
    print(f"flange lip above core {lip:.2f} mm ({lip / LINE_MM:.0f} line widths)")
    print(f"core wall round the screw {core_wall:.2f} mm")
    print(f"flange wall outside the anchor hole {outer_wall:.2f} mm")
    print(f"screw needs about {screw_len:.1f} mm under the head")
    assert hub_wall >= MIN_WALL_MM
    assert core_wall >= MIN_WALL_MM
    assert outer_wall >= 1.0, "anchor hole too near the flange edge"
    assert lip >= 4 * LINE_MM
    assert BORE_MM < SHAFT_OD_MM


def scad():
    z1 = SHAFT_ENGAGE_MM
    z2 = z1 + FLANGE_H_MM
    z3 = z2 + CORE_H_MM
    top = z3 + FLANGE_H_MM
    return f"""$fn=72;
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
 // anchor: up through the top flange, touching the core
 translate([{CORE_D_MM / 2 + ANCHOR_MM / 2},0,{z3 - 0.01}])
  cylinder(d={ANCHOR_MM},h={FLANGE_H_MM}+0.02);
}}
"""


if __name__ == "__main__":
    checks()
    with open("spool.scad", "w") as f:
        f.write(scad())
    print("wrote spool.scad")
