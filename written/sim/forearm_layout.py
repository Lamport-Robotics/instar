"""Forearm layout, version 5.

What sits in my forearm above the hollow wrist (sim/wrist_hollow.py v11),
and how the two thumb lines get from the thumb servo pair into the bore.

Version 5 follows wrist v11:
- Heights from wrist v11: S 34.0 to 59.4 (two pairs of 694ZZ idlers with
  12.4 mm flanges), wrist servo 60.6 to 95.6, thumb pair 99.6 to 122.9.
- Each line has its own idler pair. The two idlers of a pair share fore-aft
  axles held in two cheeks of the servo's cradle, so the lines run 4.8 mm
  apart in depth (v4 had 3.6). The thumb servos now stand 2.2 mm apart in
  depth, not 1.0, so the lines leave the spools 4.8 mm apart as well, and a
  2.2 mm printed rib sits between the cases.
- The pair cannot stand far enough back for the lines to drop straight into
  the bore: its back spool meets the corner cut. So the idler pairs stand
  2.5 mm ahead of the hand's axis, the lines jog 1.1 mm in depth between
  spool and idler, and the jog is checked as an angle on the idler.
- Inside sections at the new heights from Lamport's measure of my drawing
  (review of wrist v10, point 5): the smallest width and the larger corner
  cut at each zone are used for the whole zone.
- The drive dog of v4 is gone; the Oldham disc, steel collar and 626 seat
  of wrist v11 are checked against the cheeks instead.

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

# --- inside sections after a 2.5 mm wall, Lamport's measure (wrist v10 review)
# zone: (from, to, behind, ahead, width, cut depth, cut across), worst of each.
# Measured at wrist v10 heights, 2 mm lower than v11 puts the servo and pair;
# the section grows upward, so the lower figures are the tighter ones.
S_ZONE     = (34.0, 57.4, 15.4, 36.6, 44.6, 7.6, 6.7)
SERVO_ZONE = (58.6, 93.6, 15.5, 37.7, 46.3, 7.6, 6.7)
PAIR_ZONE  = (97.6, 120.9, 15.5, 39.0, 48.3, 7.7, 6.9)
SECTION_TOP = 123.2

# --- stack from wrist_hollow v11
S = (34.0, 59.4)
SERVO = (60.6, 95.6)
PAIR = (99.6, 122.9)
SERVO_FLANK = 12.4            # STS3215 half width across the arm
CHEEK = 3.5                   # what holds the servo, each flank
C = 24.0                      # servo and pinion shaft ahead of the hand axis
DISC_D, COLLAR_D, SEAT_D = 22.0, 21.0, 19.0 + 3.0   # Oldham disc, collar, 626 seat with 1.5 walls
BORE_D = 13.0
BORE_TOP = 34.0               # line enters the turning tube here
EYELET_H = 0.0                # line leaves the bore on the axis: ASSUMED at
                              # the wrist joint; the palm file must hold it

# --- S idlers (wrist v11)
IDLER_OD, IDLER_W, FLANGE_OD, FLANGE_T = 11.0, 4.0, 12.4, 0.8
SIDE_GAP, BOSS_LEN = 0.2, 3.0
LINE_D = 0.45                 # 65 lb Spectra, NOT measured
LINE_OFF = 18.3               # wrist v11 places the upper idlers from this
R_RUN = IDLER_OD / 2 + LINE_D / 2
UP_X = LINE_OFF - R_RUN
PITCH = IDLER_W + FLANGE_T    # 4.8, lines apart in depth
PAIR_W = 2 * IDLER_W + 3 * FLANGE_T + 2 * SIDE_GAP
CHEEK_OUT = (PAIR_W + BOSS_LEN) / 2 + BOSS_LEN / 2   # outer face of a cheek from the pair's middle
S_MID = 2.5                   # idler pairs' middle, ahead of the axis: CHOSEN here
UP_C_H = 34.0 + 1.0 + FLANGE_OD / 2 + 2 * R_RUN      # upper idlers' centre height (wrist v11)

# --- thumb pair
SCS_T, SCS_L, SCS_SHAFT = 12.1, 23.3, 25.25
GAP = 2.2                     # v5: between the two cases in depth, was 1.0
SPOOL_PAST_CASE, LINE_PAST_CASE = 7.9, 4.1
SPOOL_FLANGE_R, WIND_R = 11.5 / 2, 9.5 / 2
PAIR_WIDTH = SCS_SHAFT + SPOOL_PAST_CASE
PAIR_SHIFT = 5.5
CLEAR, WALL_CLEAR = 0.5, 1.0  # least air to a still wall; to a turning part
PAIR_MID = 3.6                # pair's middle ahead of the axis: CHOSEN here
JOG_MAX = 1.5                 # deg, my own line for a line arriving askew on a flanged idler
CABLE_W, CABLE_T, N_CABLES = 3.0, 1.0, 4   # finger servo leads, NOT measured
GROWTH_MAX = 0.05

x_spool_face = PAIR_WIDTH / 2 + PAIR_SHIFT
x_case_end = x_spool_face - SPOOL_PAST_CASE
x_line = x_case_end + LINE_PAST_CASE
sh = SCS_T / 2 + GAP / 2
y_rear, y_front = PAIR_MID - sh, PAIR_MID + sh
check("spool line where wrist v11 put the idlers", abs(x_line - LINE_OFF) <= 0.05,
      f"{x_line:.2f} mm out, wrist v11 has {LINE_OFF}")

print("Thumb pair in depth, against the corner cuts")
_, _, behind, ahead, width, cut_d, cut_x = PAIR_ZONE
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
check("rear spool clear of the back corner", a >= CLEAR, f"{a:.2f} mm")
a = corner_air(x_spool_face, y_front + SPOOL_FLANGE_R, False)
check("front spool clear of the front corner", a >= CLEAR, f"{a:.2f} mm")
wall_at = y_back + cut_d * (x_spool_face - corner_x0) / cut_x
mid_min = wall_at + CLEAR * norm / cut_x + SPOOL_FLANGE_R + sh
check("pair no further back than the corner allows", PAIR_MID >= mid_min,
      f"least {mid_min:.2f}, chosen {PAIR_MID}")
for cy, back in ((y_rear - SCS_T / 2, True), (y_front + SCS_T / 2, False)):
    a = corner_air(x_case_end, cy, back)
    check(f"{'rear' if back else 'front'} case corner, spool end", a >= CLEAR, f"{a:.2f} mm")
check("spool face to side wall", half_w - x_spool_face >= 1.0, f"{half_w - x_spool_face:.2f} mm")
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
      f"reaches {up_flange:.2f} of {S_ZONE[4] / 2:.1f}")
front_cheek, back_cheek = S_MID + CHEEK_OUT, S_MID - CHEEK_OUT
drive_back = C - max(DISC_D, COLLAR_D, SEAT_D) / 2
check("front cheek clear of disc, collar and 626 seat", drive_back - front_cheek >= WALL_CLEAR,
      f"cheek to {front_cheek:.1f}, drive parts from {drive_back:.1f} ahead")
check("back cheek inside the back wall", -back_cheek <= S_ZONE[2] - CLEAR,
      f"{-back_cheek:.1f} of {S_ZONE[2]} behind")
print(f"      wrist v12 must move its idler pairs {S_MID} mm ahead (v11 had them on the axis)")

print("Into the bore, and what a wrist turn does to the lines")
for y in (yi1, yi2):
    check(f"line at depth {y:.2f} inside the bore", BORE_D / 2 - (abs(y) + LINE_D / 2) >= 1.0,
          f"{BORE_D / 2 - abs(y) - LINE_D / 2:.2f} mm to the tube wall")
L = BORE_TOP - EYELET_H
EYE_R = 0.25
def growth(r1, r2, th):
    return (math.sqrt(L**2 + r1**2 + r2**2 - 2 * r1 * r2 * math.cos(th))
            - math.sqrt(L**2 + (r1 - r2)**2))
for y in (yi1, yi2):
    g_eye = growth(abs(y), EYE_R, math.radians(90))
    g_both = growth(abs(y), abs(y), math.radians(90))
    check(f"line at {y:.2f}: growth at 90 deg", g_eye <= GROWTH_MAX,
          f"{g_eye:.3f} mm with the hand-end eyelet; {g_both:.3f} if off axis at both ends")
bend = math.atan(max(abs(yi1), abs(yi2)) / L)
print(f"      the outer line bends {math.degrees(bend):.1f} deg at the eyelet: "
      f"{math.exp(-0.15 * bend):.1%} passes at mu 0.15")

print("[open] the eyelet: where the palm file puts it, and its bore")
print("[open] the cradle's outline and its screws to the shell")
print("[open] the standing elbow plate: section at 124 to 180 not measured")
print("ALL FIT" if ok else "SOME CHECK FAILED")
raise SystemExit(0 if ok else 1)
