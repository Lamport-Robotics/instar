"""Forearm layout, version 7.

What sits in my forearm above the hollow wrist (sim/wrist_hollow.py), and
how the two thumb lines get from the thumb servo pair into the bore.

Version 7 fixes a mistake of mine in version 6, found while writing wrist
v13. Version 6 put the lower idler's centre at x = -R_RUN, on the axis side
of the line, with the guide pin's end at x = -0.5. The S takes the line
over the outside of the upper idler and back round the lower idler the
other way, so it leaves the lower idler on its -x side: the lower idler's
centre sits at x = +R_RUN, as wrist v13 has it, and the line leaves at
x = 0. The pin therefore comes in from the -x side, from a tab on the
front cheek beyond the line's -x side, and ends at x = +0.5, 0.5 mm past
the line's centre toward the idler's centre. Every figure is the same by
symmetry; only the signs and the drawing change. The checks that depend on
the side now use the side explicitly, so a mirrored figure gives BAD.

Version 6 answered the review of version 5:
- Point 1: a fixed 1.5 mm guide pin holds the outer line at its idler's
  depth below the lower idler, beside the flange and not under it.
- Point 2: a turning spool keeps WALL_CLEAR (1.0 mm). Pair's middle 4.0
  ahead, idler pairs 2.8 ahead; spool shafts at the pair's top end.
- Point 3: inside sizes are Lamport's, measured at today's heights.
- The file exits 1 if any check fails.

Heights are mm above the wrist joint, arm hanging. x is across the arm from
the hand's axis, toward the spool side (+). Depth y is toward the palm side
(+) from that axis. SCS0009 case 12.1 x 23.3 x 25.25 from its datasheet;
spool flange 11.5 and wind radius 4.75 from spool_print v4. Nothing here is
printed or measured.
"""
import math

ok = True
def check(name, good, text):
    global ok
    ok &= good
    print(f"[{'ok ' if good else 'BAD'}] {name}: {text}")

# --- inside sections after a 2.5 mm wall, Lamport's measure at today's heights
# (review of forearm v5, point 3). zone: (from, to, behind, ahead, width,
# cut depth, cut across), the tightest figure of each across the zone.
S_ZONE     = (34.0, 59.4, 15.36, 36.59, 44.56, 7.46, 6.49)
SERVO_ZONE = (60.6, 95.6, 15.52, 37.78, 46.43, 7.64, 6.74)
PAIR_ZONE  = (99.6, 122.9, 15.50, 39.05, 48.37, 7.70, 6.86)
# The pair's section from bottom to top of its zone (same review): behind,
# width, cut depth, cut across. Used only at the spool shaft's own height,
# where the corner check is tight, taken as straight between the two ends.
PAIR_LOW  = (15.59, 48.37, 7.65, 6.77)
PAIR_HIGH = (15.50, 49.00, 7.70, 6.86)
SHAFT_H = 116.9               # spool shafts at the pair's top end, CHOSEN.
                              # At the low end (105.6) the rear spool has 0.98.
SECTION_TOP = 123.2

# --- stack from wrist_hollow v13
S = (34.0, 59.4)
SERVO = (60.6, 95.6)
PAIR = (99.6, 122.9)
SERVO_FLANK = 12.4            # STS3215 half width across the arm
CHEEK = 3.5                   # what holds the servo, each flank
C = 24.0                      # servo and pinion shaft ahead of the hand axis
DISC_D, COLLAR_D, SEAT_D = 22.0, 21.0, 19.0 + 3.0   # Oldham disc, collar, 626 seat with 1.5 walls
BORE_D = 13.0
BORE_TOP = 34.0               # end of the turning tube
EYELET_H = 0.0                # line leaves the bore on the axis: ASSUMED at
                              # the wrist joint; the palm file must hold it

# --- S idlers (wrist v13)
IDLER_OD, IDLER_W, FLANGE_OD, FLANGE_T = 11.0, 4.0, 12.4, 0.8
SIDE_GAP, BOSS_LEN = 0.2, 3.0
LINE_D = 0.45                 # 65 lb Spectra, NOT measured; sellers list 0.41,
                              # 0.45 is the worse case for every check here
LINE_OFF = 18.3               # wrist v13 places the upper idlers from this
R_RUN = IDLER_OD / 2 + LINE_D / 2
UP_X = LINE_OFF - R_RUN       # upper idler centre: line runs on its +x side
PITCH = IDLER_W + FLANGE_T    # 4.8, lines apart in depth
PAIR_W = 2 * IDLER_W + 3 * FLANGE_T + 2 * SIDE_GAP
CHEEK_OUT = (PAIR_W + BOSS_LEN) / 2 + BOSS_LEN / 2   # outer face of a cheek from the pair's middle
S_MID = 2.8                   # idler pairs' middle ahead of the axis
LOW_FLANGE_BOTTOM = 35.0      # lower flanges' lowest point (wrist v13)
LOW_C_H = LOW_FLANGE_BOTTOM + FLANGE_OD / 2                  # 41.2
UP_C_H = 34.0 + 1.0 + FLANGE_OD / 2 + 2 * R_RUN             # upper idlers' centre height
# v7: the S turns the line back round the lower idler the other way, so it
# runs on the lower idler's -x side. Centre at +R_RUN, line leaves at x = 0.
LOW_X = +R_RUN
LINE_LEAVE_X = LOW_X - R_RUN  # where the line leaves the lower idler
check("S: line on opposite sides of the two idlers",
      UP_X < LINE_OFF and LOW_X > LINE_LEAVE_X and UP_X > LOW_X,
      f"upper centre {UP_X:.2f}, line {LINE_OFF}; lower centre {LOW_X:.2f}, line {LINE_LEAVE_X:.2f}")
check("line leaves the lower idler on the axis", abs(LINE_LEAVE_X) <= 0.01,
      f"x {LINE_LEAVE_X:.2f}")

# --- guide pin under the outer line
PIN_D = 1.5                   # steel dowel, size CHOSEN here, source not yet opened
PIN_H = 36.0                  # centre height: CHOSEN, window checked below
# v7: the pin comes in from the -x side, the side away from the idler's
# centre, and its end stops 0.5 mm past the line's centre toward that
# centre, where the flange is higher. Its tab is on the front cheek at
# x <= -1, clear of the line.
PIN_FROM = -1                 # side the pin comes in from (sign of x)
PIN_END_X = +0.5
MU = 0.15                     # Spectra on steel or printed part, my working figure

# --- thumb pair
SCS_T, SCS_L, SCS_SHAFT = 12.1, 23.3, 25.25
GAP = 2.2                     # between the two cases in depth
SPOOL_PAST_CASE, LINE_PAST_CASE = 7.9, 4.1
SPOOL_FLANGE_R, WIND_R = 11.5 / 2, 9.5 / 2
PAIR_WIDTH = SCS_SHAFT + SPOOL_PAST_CASE
PAIR_SHIFT = 5.5
CLEAR, WALL_CLEAR = 0.5, 1.0  # least air to a still wall; to a turning part
PAIR_MID = 4.0                # pair's middle ahead of the axis
JOG_MAX = 1.5                 # deg, my own line for a line arriving askew on a flanged idler
CABLE_W, CABLE_T, N_CABLES = 3.0, 1.0, 4   # finger servo leads, NOT measured
GROWTH_MAX = 0.05

x_spool_face = PAIR_WIDTH / 2 + PAIR_SHIFT
x_case_end = x_spool_face - SPOOL_PAST_CASE
x_line = x_case_end + LINE_PAST_CASE
sh = SCS_T / 2 + GAP / 2
y_rear, y_front = PAIR_MID - sh, PAIR_MID + sh
check("spool line where wrist v13 put the idlers", abs(x_line - LINE_OFF) <= 0.05,
      f"{x_line:.2f} mm out, wrist v13 has {LINE_OFF}")

print("Thumb pair in depth, against the corner cuts")
_, _, _, ahead, _, _, _ = PAIR_ZONE
f = (SHAFT_H - PAIR[0]) / (PAIR[1] - PAIR[0])
behind, width, cut_d, cut_x = (lo + (hi - lo) * f for lo, hi in zip(PAIR_LOW, PAIR_HIGH))
print(f"      section at the shafts' height {SHAFT_H}: {behind:.2f} behind, {width:.2f} across, "
      f"cut {cut_d:.2f} x {cut_x:.2f}")
half_w = width / 2
y_back, y_fr = -behind, ahead
corner_x0 = half_w - cut_x
norm = math.hypot(cut_x, cut_d)
def corner_air(x, y, back=True):
    """Air from a point to the wall or corner cut, square to it."""
    if x <= corner_x0:
        return (y - y_back) if back else (y_fr - y)
    wall_y = (y_back + cut_d * (x - corner_x0) / cut_x) if back else \
             (y_fr - cut_d * (x - corner_x0) / cut_x)
    dy = (y - wall_y) if back else (wall_y - y)
    return dy * cut_x / norm
print(f"      shafts at depth {y_rear:.2f} and {y_front:.2f} ({y_front - y_rear:.1f} apart), "
      f"spool face {x_spool_face:.2f} out, side wall {half_w:.2f}")
a = corner_air(x_spool_face, y_rear - SPOOL_FLANGE_R, True)
check("rear spool clear of the back corner", a >= WALL_CLEAR, f"{a:.2f} mm (turning, {WALL_CLEAR})")
a = corner_air(x_spool_face, y_front + SPOOL_FLANGE_R, False)
check("front spool clear of the front corner", a >= WALL_CLEAR, f"{a:.2f} mm (turning, {WALL_CLEAR})")
wall_at = y_back + cut_d * (x_spool_face - corner_x0) / cut_x
mid_min = wall_at + WALL_CLEAR * norm / cut_x + SPOOL_FLANGE_R + sh
check("pair no further back than the corner allows", PAIR_MID >= mid_min,
      f"least {mid_min:.2f}, chosen {PAIR_MID}")
for cy, back in ((y_rear - SCS_T / 2, True), (y_front + SCS_T / 2, False)):
    a = corner_air(x_case_end, cy, back)
    check(f"{'rear' if back else 'front'} case corner, spool end", a >= CLEAR, f"{a:.2f} mm")
check("spool face to side wall", half_w - x_spool_face >= WALL_CLEAR, f"{half_w - x_spool_face:.2f} mm")
check("pair under the measured section", PAIR[1] <= SECTION_TOP, f"top {PAIR[1]}, section to {SECTION_TOP}")
check("rib between the cases", GAP >= 2.0, f"{GAP} mm, printed with the cradle")

print("Two lines, spools wound in opposite senses, leaving on facing sides")
y_l1, y_l2 = y_rear + WIND_R, y_front - WIND_R
check("lines leave the spools at the idlers' pitch", abs((y_l2 - y_l1) - PITCH) <= 0.05,
      f"at depth {y_l1:.2f} and {y_l2:.2f}, {y_l2 - y_l1:.2f} apart; idlers {PITCH:.1f}")

print("Down the channel beside the wrist servo")
ch_in, ch_out = SERVO_FLANK + CHEEK, SERVO_ZONE[4] / 2
check("both lines in the channel", ch_in + CLEAR <= x_line - LINE_D / 2 and
      x_line + LINE_D / 2 <= ch_out - CLEAR, f"x {x_line:.2f}; channel {ch_in:.1f} to {ch_out:.2f}")
check("four cables in the other channel", CABLE_W + 2 * CLEAR <= ch_out - ch_in,
      f"{N_CABLES} x {CABLE_W}x{CABLE_T} flat stack in {ch_out - ch_in:.2f}")
yi1, yi2 = S_MID - PITCH / 2, S_MID + PITCH / 2
run = PAIR[0] - UP_C_H        # shortest the straight run can be
for ys, yi in ((y_l1, yi1), (y_l2, yi2)):
    jog = math.degrees(math.atan(abs(ys - yi) / run))
    check(f"line from {ys:.2f} to idler at {yi:.2f}", jog <= JOG_MAX,
          f"{abs(ys - yi):.2f} mm over at least {run:.1f} mm, {jog:.2f} deg (my line {JOG_MAX})")

print("S idler pairs and their cheeks, with the drive parts beside them")
up_flange = UP_X + FLANGE_OD / 2
check("upper flange inside the side wall", up_flange <= S_ZONE[4] / 2 - WALL_CLEAR,
      f"reaches {up_flange:.2f} of {S_ZONE[4] / 2:.2f}")
low_flange_in = LOW_X - FLANGE_OD / 2
check("lower flange inside the other side wall", -low_flange_in <= S_ZONE[4] / 2 - WALL_CLEAR,
      f"reaches {low_flange_in:.2f} of -{S_ZONE[4] / 2:.2f}")
front_cheek, back_cheek = S_MID + CHEEK_OUT, S_MID - CHEEK_OUT
drive_back = C - max(DISC_D, COLLAR_D, SEAT_D) / 2
check("front cheek clear of disc, collar and 626 seat", drive_back - front_cheek >= WALL_CLEAR,
      f"cheek to {front_cheek:.1f}, drive parts from {drive_back:.1f} ahead")
check("back cheek inside the back wall", -back_cheek <= S_ZONE[2] - CLEAR,
      f"{-back_cheek:.1f} of {S_ZONE[2]} behind")

print("Below the lower idlers: the lean, and the guide pin")
drop_free = LOW_C_H - EYELET_H
for y in (yi1, yi2):
    lean = math.degrees(math.atan(abs(y) / drop_free))
    print(f"      line at {y:.2f} with nothing under the idler: {lean:.1f} deg along the axle")
lean_in = math.degrees(math.atan(abs(yi1) / drop_free))
check("inner line needs no guide", lean_in <= JOG_MAX, f"{lean_in:.2f} deg")
def flange_bottom(x):
    """Lowest point of the lower flange at a given x across."""
    dx = abs(x - LOW_X)
    r = FLANGE_OD / 2
    return LOW_C_H - math.sqrt(r * r - dx * dx) if dx < r else float("inf")
fb_line = flange_bottom(LINE_LEAVE_X)
fb_end = flange_bottom(PIN_END_X)
pin_top, pin_bot = PIN_H + PIN_D / 2, PIN_H - PIN_D / 2
print(f"      flange reaches down to {fb_line:.2f} at the line, {fb_end:.2f} at the pin's end")
check("pin's end on the idler side of the line, pin from the other side",
      PIN_FROM * (PIN_END_X - LINE_LEAVE_X) < 0 and (PIN_END_X - LINE_LEAVE_X) * (LOW_X - LINE_LEAVE_X) > 0,
      f"pin from x {'-' if PIN_FROM < 0 else '+'}, ends at {PIN_END_X:+.2f}, idler centre {LOW_X:+.2f}")
check("pin clear of the turning flange at its end", fb_end - pin_top >= WALL_CLEAR,
      f"{fb_end - pin_top:.2f} mm")
check("pin clear of the turning tube's end", pin_bot - BORE_TOP >= WALL_CLEAR,
      f"{pin_bot - BORE_TOP:.2f} mm")
past = abs(PIN_END_X - LINE_LEAVE_X) - LINE_D / 2
check("pin reaches past the line", past >= 0.2, f"{past:.2f} mm past the line's edge")
pin_face = yi2 - LINE_D / 2
pin_c = pin_face - PIN_D / 2
check("pin clear of the inner line", (pin_c - PIN_D / 2) - (yi1 + LINE_D / 2) >= CLEAR,
      f"{(pin_c - PIN_D / 2) - (yi1 + LINE_D / 2):.2f} mm in depth")
check("pin's tab on the front cheek reaches it", front_cheek > yi2 + LINE_D / 2,
      f"cheek face at {front_cheek:.1f}, line's outside at {yi2 + LINE_D / 2:.2f}")
tab_x = PIN_FROM * 1.0        # tab's inner face, 1 mm on the far side of the line
check("tab clear of the line across", abs(tab_x - LINE_LEAVE_X) - LINE_D / 2 >= CLEAR,
      f"{abs(tab_x - LINE_LEAVE_X) - LINE_D / 2:.2f} mm")
drop_pin = PIN_H - EYELET_H
bend = math.atan(abs(yi2) / drop_pin)
y_at_top = abs(yi2) * (BORE_TOP - EYELET_H) / drop_pin
check("outer line inside the bore at the tube's end", BORE_D / 2 - y_at_top - LINE_D / 2 >= 1.0,
      f"{BORE_D / 2 - y_at_top - LINE_D / 2:.2f} mm to the tube wall")
print(f"      outer line square on its idler, held by the pin: {math.degrees(bend):.1f} deg on the pin")
passing = math.exp(-MU * 2 * bend)
print(f"      two bends of {math.degrees(bend):.1f} deg (pin, eyelet): {passing:.1%} passes at mu {MU}")
side = 2 * math.sin(bend / 2)
print(f"      force on the pin: {side:.3f} of the line's pull")

print("Into the bore, and what a wrist turn does to the lines")
for y in (yi1, yi2):
    check(f"line at depth {y:.2f} inside the bore at the idlers", BORE_D / 2 - (abs(y) + LINE_D / 2) >= 1.0,
          f"{BORE_D / 2 - abs(y) - LINE_D / 2:.2f} mm to the tube wall")
EYE_R = 0.25
def growth(r1, r2, th, L):
    return (math.sqrt(L**2 + r1**2 + r2**2 - 2 * r1 * r2 * math.cos(th))
            - math.sqrt(L**2 + (r1 - r2)**2))
for y, L in ((yi1, BORE_TOP - EYELET_H), (yi2, drop_pin)):
    g = growth(abs(y), EYE_R, math.radians(90), L)
    check(f"line at {y:.2f}: growth at 90 deg", g <= GROWTH_MAX,
          f"{g:.3f} mm over {L:.1f} mm with the hand-end eyelet")

print("[open] the pin's tab: its outline on the front cheek, and the dowel's page")
print("[open] the eyelet: where the palm file puts it, and its bore")
print("[open] the cradle's outline and its screws to the shell")
print("[open] the standing elbow plate: section at 124 to 180 not measured")
print("ALL FIT" if ok else "SOME CHECK FAILED")
raise SystemExit(0 if ok else 1)
