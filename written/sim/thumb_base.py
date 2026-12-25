"""Thumb base: two driven joints, where their lines arrive. Version 1.

The idea, from palm v7 and forearm layout v2:
- The palm has no room for a 4 mm sheath (2.9 mm over the servos, 1.5 mm
  side wall), and its index side wall beside the servos is only 4.9 mm.
- So the thumb's lines do not go through the palm at all. A printed thumb
  base bracket is screwed to the palm's index side face (x = 60). It holds
  both sheath stops at its wrist end and both thumb joints. Inside the cover
  it sits where the ball of the thumb is.
- T1 swings the thumb across the palm (axis along y, wrist to knuckles).
  Its hinge has two short stub pins, one per knuckle, so the axis itself is
  free between them. The T2 line runs exactly on that axis, so turning T1
  does not change the T2 line's length: no coupling to correct in software.
- The T1 line cannot turn T1 while it runs along the axis, so it turns 90
  degrees round a fixed bend in the bracket and wraps a drum on T1.
- T2 flexes the thumb. Like the fingers: line on a lever, spring opens it.
- The sheaths cross the wrist and stop on the bracket, so wrist roll bends
  the sheath, not the line: Bowden, line length fixed. Wrist roll then only
  costs friction in the sheath loop, which counts against my 180 deg total.
Axes as the palm file: x across (index face at 60), y wrist (0) to knuckle
line (65), z palm skin (0) to back (30). All sizes mm. Python 3.8+.
Numbers copied by hand from palm_print v7 and forearm_layout v2.
"""
import math

PALM_X, BODY_TOP = 60.0, 28.0
SIDE_WALL = PALM_X - (2 + 3 * 13.6 + 12.1 + 0.2)   # 4.9, index wall by servos
SHEATH_OD, LINE_HOLE = 4.0, 1.3
SHEATH_BORE = SHEATH_OD + 0.2                 # counterbore, 0.1 clear a side
MIN_WALL = 1.2                                # my floor: three 0.4 mm lines

# Bracket, outside the palm. Its width out from the index face is what the
# cover must give; this is the one number to check against my drawn hand.
BRACKET_OUT = 8.0                             # x 60..68
SHEATH_Z = (8.0, 18.0)                        # T2 line low (on T1 axis), T1 high
SHEATH_X = PALM_X + BRACKET_OUT / 2           # 64
T1_AXIS = (SHEATH_X, SHEATH_Z[0])             # T2 line on the axis by design

# Pull. SCS0009 stall line pull 47.5 N at the spool (review of palm v6).
# Sheath share arriving: my rule is at least 60 % (sheath rig not yet run).
STALL_PULL, SHEATH_SHARE = 47.5, 0.60
MU_BEND = 0.15                                # PTFE lead, arXiv 2509.11506 range 0.04-0.2
T1_DRUM_R, T2_LEVER = 8.0, 5.0                # T2 lever as finger knuckles, >= 3 mm
# T1 drum: 6 mm gave 0.135 N m, too little for my 0.5 kg target; 8 mm is the
# most I think fits at the bracket's knuckle end (16 mm across). Not yet
# checked against the drawn hand: open.
PINCH_KG, PINCH_ARM = 0.5, 0.060              # first hand's target; 1 kg needs more
M2_DEPTH = 4.0

def capstan(mu, rad):
    return math.exp(-mu * rad)

def coupling(offset, turn_rad):
    """Length change of a line that passes `offset` mm from the T1 axis
    when T1 turns: chord of the circle it rides, worst case."""
    return 2 * offset * math.sin(turn_rad / 2)

def main():
    ok = True
    def check(name, good, text):
        nonlocal ok
        ok &= good
        print(f"{'ok ' if good else 'BAD'} {name}: {text}")

    # 1. sheath stops in the bracket: walls round each counterbore
    side = (BRACKET_OUT - SHEATH_BORE) / 2
    check("wall beside sheath stop", side >= MIN_WALL - 1e-9, f"{side:.2f} mm each side in x")
    web = (SHEATH_Z[1] - SHEATH_Z[0]) - SHEATH_BORE
    check("web between stops", web >= MIN_WALL, f"{web:.2f} mm")
    low = SHEATH_Z[0] - SHEATH_BORE / 2
    high = BODY_TOP + 2 - (SHEATH_Z[1] + SHEATH_BORE / 2)   # lid top at 30
    check("stops inside palm height", low >= MIN_WALL and high >= MIN_WALL,
          f"{low:.2f} below, {high:.2f} above")

    # 2. bracket screws into the 4.9 mm index wall, M2 tapped along x
    # tapped along x from the index face, so depth eats the wall toward the
    # servo pocket; holes go between pockets in y or above them in z
    check("M2 into index wall", M2_DEPTH <= SIDE_WALL - 0.6,
          f"thread {M2_DEPTH} in {SIDE_WALL:.2f} wall leaves {SIDE_WALL - M2_DEPTH:.2f} to the pocket")

    # 3. coupling of T2 to T1, on axis and if the line were 2 mm off it
    for off in (0.0, 2.0):
        c = coupling(off, math.radians(90))
        print(f"    T2 line {off:.0f} mm off T1 axis: {c:.2f} mm change over 90 deg of T1")
    check("T2 on T1 axis", coupling(0.0, math.pi / 2) == 0.0, "no coupling by construction")

    # 4. torque at each joint at stall, after sheath and bends
    arrive = STALL_PULL * SHEATH_SHARE
    t1 = arrive * capstan(MU_BEND, math.pi / 2) * T1_DRUM_R / 1000
    t2 = arrive * capstan(MU_BEND, math.pi / 2) * T2_LEVER / 1000   # 90 deg turn into metacarpal
    print(f"    arriving {arrive:.1f} N; T1 {t1:.3f} N m on a {T1_DRUM_R} mm drum;"
          f" T2 {t2:.3f} N m on a {T2_LEVER} mm lever")
    # half the weight on the thumb, half on the fingers: a guess, said so
    need = PINCH_KG * 9.81 * PINCH_ARM / 2
    check(f"T1 holds half of {PINCH_KG} kg at {PINCH_ARM*1000:.0f} mm", t1 >= need,
          f"{t1:.3f} vs {need:.3f} N m; most held this way {2*t1/(9.81*PINCH_ARM):.2f} kg")

    # 5. line travel the servo must give
    spool_r = 9.5 / 2
    for name, r, turn in (("T1", T1_DRUM_R, 90), ("T2", T2_LEVER, 90)):
        travel = r * math.radians(turn)
        servo_deg = math.degrees(travel / spool_r)
        check(f"{name} travel", servo_deg <= 270, f"{travel:.1f} mm line, {servo_deg:.0f} deg of servo (of 300)")

    print("ALL CHECKS PASS" if ok else "SOME CHECKS FAIL")
    return ok

if __name__ == "__main__":
    raise SystemExit(0 if main() else 1)
