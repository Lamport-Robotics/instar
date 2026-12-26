"""Forearm layout, version 3.

What sits in my forearm above the hollow wrist (sim/wrist_hollow.py v5),
and how the two thumb lines and the four finger servo cables get from the
thumb servo pair down into the hand's bore.

Version 3 answers the review of v2 and follows wrist v5:
- The carbon tube and its two clamps are gone. Both v2 fit checks stood on
  them (27.9 mm ahead of the tube, 44.0 mm between clamps) and are dropped.
- The thumb pair now sits at 84.2 to 107.5 mm with its shafts across the
  arm, above the wrist servo (45.2 to 80.2 mm), and is checked against the
  measured inside section at those heights.
- The old 4 mm sheath past the servo is gone: the lines run bare. New check:
  each line drops from its spool into the channel beside the wrist servo
  with no turn, and the cables fit the other channel.
- A wall set in from a 45 degree corner shortens a flat by 2 t tan 22.5,
  2.07 mm, not 2 t (review of v2, small point).
- The S-turn into the bore is checked for height. It needs about 14.5 mm,
  not the 10 mm of wrist v5, so the servo, the pair and the plate move up
  4.5 mm and the plate leaves 10.0 mm before the elbow motor. Wrist v6
  must carry this.

Heights are mm above the wrist joint, arm hanging. x is across the arm from
the hand's axis, depth y is toward the palm side (+) from that axis.
Figures: inside sections measured by Lamport from my drawn body; stack from
wrist_hollow v5; SCS0009 case from its datasheet (12.1 x 23.3 x 25.25).
Nothing here is printed or measured.
"""
import math

ok = True
def check(name, good, text):
    global ok
    ok &= good
    print(f"[{'ok ' if good else 'BAD'}] {name}: {text}")

WALL = 2.5
# Inside section after the 2.5 mm wall: (height, depth front-back, width).
SECTION = [(8.2, 50.0, 42.0), (53.0, 53.0, 46.0), (123.2, 55.0, 49.0)]
FRONT_FLAT_OUT = [(8.2, 33.8), (123.2, 38.8)]     # outside flat, palm side
CORNER_LOSS = 2 * WALL * math.tan(math.radians(22.5))   # 2.07 mm

def lerp(table, h):
    for (h0, *a), (h1, *b) in zip(table, table[1:]):
        if h0 <= h <= h1:
            f = (h - h0) / (h1 - h0)
            return [x + f * (y - x) for x, y in zip(a, b)]
    raise ValueError(f"height {h} outside measured section")

def corner_leg(h):
    """Leg of the inside 45 degree corner cut, from the measured flat.
    Assumes the back corners are cut like the front: the safe side."""
    depth, width = lerp(SECTION, h)
    flat_in = lerp(FRONT_FLAT_OUT, h)[0] - CORNER_LOSS
    return (width - flat_in) / 2

# --- stack from wrist_hollow v5 (before the turn room grows, below)
SERVO = (45.2, 80.2)
TURN_ROOM = (34.0, 44.0)
PAIR = (84.2, 107.5)
PLATE_TOP, ELBOW_FLOOR = 115.5, 130.0
SERVO_BACK, SERVO_FRONT, SERVO_FLANK = 10.2, 35.0, 12.4   # round its shaft
C = 24.0                      # servo shaft ahead of the hand axis
CHEEK = 3.5                   # what holds the servo, each flank; not drawn yet

# --- thumb pair: two SCS0009 side by side in depth, shafts across the arm
SCS_T, SCS_L, SCS_SHAFT = 12.1, 23.3, 25.25
SPOOL_PAST_CASE = 7.9
LINE_PAST_CASE = SPOOL_PAST_CASE / 2   # line at the spool's mid-width: ASSUMED,
                                       # spool_print v4 holds the true figure
PAIR_DEPTH = 2 * SCS_T + 1.0           # 25.2
PAIR_WIDTH = SCS_SHAFT + SPOOL_PAST_CASE   # 33.15
PAIR_SHIFT = 5.5              # whole pair moved toward the spool side, mm
CLEAR = 0.5                   # least air between a line and a wall

LINE_D = 0.45                 # 65 lb Spectra, NOT measured
CABLE_W, CABLE_T, N_CABLES = 3.0, 1.0, 4   # SCS0009 leads, NOT measured
S_TURN_DEG = 64.0             # each turn of the S, as in the wrist file
IDLER_R = 3.0                 # pin or pulley radius in the turn room

print("Inside section at the thumb pair")
for h in PAIR:
    depth, width = lerp(SECTION, h)
    leg = corner_leg(h)
    free_w = width
    free_d = depth - 2 * leg   # full width only between the corner cuts
    check(f"pair at {h:.1f} mm", PAIR_DEPTH <= free_d and
          PAIR_WIDTH + 2 * PAIR_SHIFT <= free_w,
          f"inside {depth:.1f} deep x {width:.1f} wide, corner leg {leg:.1f}; "
          f"pair {PAIR_DEPTH:.1f} deep in {free_d:.1f}, "
          f"{PAIR_WIDTH:.2f} wide + 2x{PAIR_SHIFT} shift in {free_w:.1f}")

print("Thumb lines: spool straight down into the channel beside the wrist servo")
inner_w_servo = min(lerp(SECTION, h)[1] for h in SERVO)
ch_in = SERVO_FLANK + CHEEK               # channel starts here, from the axis
ch_out = inner_w_servo / 2                # and ends at the inside wall
line_x = (SCS_SHAFT - PAIR_WIDTH / 2) + LINE_PAST_CASE + PAIR_SHIFT
check("line drops into the channel", ch_in + CLEAR <= line_x - LINE_D / 2
      and line_x + LINE_D / 2 <= ch_out - CLEAR,
      f"line at x {line_x:.1f} mm; channel {ch_in:.1f} to {ch_out:.1f} "
      f"({ch_out - ch_in:.1f} wide, narrowest inside {inner_w_servo:.1f})")
print("      both spools on one side, so both lines share this channel; "
      "the line leaves the spool in a plane along the arm, no turn there")

print("Finger servo cables up the other channel")
stack_w = CABLE_W                 # laid flat, stacked on their thickness
stack_d = N_CABLES * CABLE_T
check("four cables in the far channel", stack_w + 2 * CLEAR <= ch_out - ch_in,
      f"{N_CABLES} x {CABLE_W}x{CABLE_T} mm flat stack {stack_w} wide, "
      f"{stack_d} deep, in {ch_out - ch_in:.1f}")

print("S-turn from the channel into the bore, in the turn room")
run = line_x / math.sin(math.radians(S_TURN_DEG))
rise = run * math.cos(math.radians(S_TURN_DEG))
wrap = 2 * IDLER_R * math.sin(math.radians(S_TURN_DEG))   # height the two wraps add
need = rise + wrap
room = TURN_ROOM[1] - TURN_ROOM[0]
grow = max(0.0, math.ceil(need * 2) / 2 - room)   # to the next 0.5 mm
print(f"      {line_x:.1f} mm across at {S_TURN_DEG:.0f} deg needs {rise:.1f} + "
      f"{wrap:.1f} wrap (an upper estimate) = {need:.1f} mm; wrist v5 gives {room:.0f}")
print(f"      the line cannot start its run beside the servo: the servo spans "
      f"depth {-(SERVO_FRONT-C):.0f} to {C+SERVO_BACK:.1f} at the line's depth 0, "
      f"and behind it are only {15.1-WALL-(SERVO_FRONT-C):.1f} mm")
print(f"      so the turn room grows by {grow:.1f} mm and everything above it moves up")
PAIR = (PAIR[0] + grow, PAIR[1] + grow)
PLATE_TOP += grow
check("pair still under the measured section", PAIR[1] <= SECTION[-1][0],
      f"pair top now {PAIR[1]:.1f}, section to {SECTION[-1][0]}")
check("plate to elbow motor after the move", ELBOW_FLOOR - PLATE_TOP >= 10.0,
      f"{ELBOW_FLOOR - PLATE_TOP:.1f} mm from plate top to the motor (my line 10)")
dog_clear = C - 5.0 - 3.0          # dog pin 5 mm out, 3 mm pin, line at y 0
check("S-turn clear of the dog", dog_clear >= 3.0,
      f"line at depth 0, dog reaches {5.0+3.0:.0f} mm from the servo axis "
      f"at {C:.0f}: {dog_clear:.0f} mm clear")
print("Elbow end")
print("[open] what fastens the plate to the RS00 and carries 3.6 N m of "
      "twist: waits on the 6-hole circle, Lamport to measure")
print("[open] the cover's split: closed box twists 0.01 deg, open 3 deg at "
      "0.7 N m; screws every 20 mm along the split (wrist v5 check)")

print("Share of the pull through the two 64 deg turns, lead mu only")
for mu in (0.10, 0.15, 0.20):
    s = math.exp(-mu * math.radians(2 * S_TURN_DEG))
    print(f"      mu {mu:.2f}: {s:.0%} arrives; the rig's pin and pulley rows decide")

print("ALL FIT" if ok else "SOME CHECK FAILED")
raise SystemExit(0 if ok else 1)
