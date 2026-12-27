"""Forearm layout, version 8.

What sits in my forearm above the hollow wrist (sim/wrist_hollow.py), and
how the two thumb lines get from the thumb servo pair into the bore.

Version 8 answers the review of version 7:
- The guide pin moves down to 35.75 mm and ends at x = +0.75, as in wrist
  v14. Its 0.3 mm chamfer is counted: the pin has its full width only to
  +0.45, which is 0.23 mm past the line's edge. The check is now on that.
- The pin's tab is drawn: a plate 2.0 mm thick from its face at x = -1.0
  to -3.0, a boss round the pin, and an arm to the front cheek whose
  bottom stays at 35.0 or above. Every point of it is checked against the
  turning flange and the turning tube's end, 1.0 mm to each.
- The boss's wall is 1.0 mm on the side the line pushes the pin toward
  (toward the axis, and above) and 0.5 mm on the side toward the tube's
  wall below, which carries no load. 0.5 mm is about one printed line, so
  it is an open item for the pin coupon.
- The pin is a cantilever from the tab's face to the line: its bending
  and the edge pressure in the tab are checked.
- The jog is printed for the shafts' real height as well as for the
  shortest run the zone allows; the check keeps the shortest.

Version 7 fixed a mirror mistake of mine: the S takes the line round the
lower idler on its -x side, so the lower idler's centre is at x = +R_RUN,
the line leaves at x = 0 and the pin comes in from the -x side.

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
# zone: (from, to, behind, ahead, width, cut depth, cut across)
S_ZONE     = (34.0, 59.4, 15.36, 36.59, 44.56, 7.46, 6.49)
SERVO_ZONE = (60.6, 95.6, 15.52, 37.78, 46.43, 7.64, 6.74)
PAIR_ZONE  = (99.6, 122.9, 15.50, 39.05, 48.37, 7.70, 6.86)
# The pair's section at bottom and top of its zone: behind, width, cut depth,
# cut across. Taken as straight between the two ends at the shafts' height.
PAIR_LOW  = (15.59, 48.37, 7.65, 6.77)
PAIR_HIGH = (15.50, 49.00, 7.70, 6.86)
SHAFT_H = 116.9               # spool shafts at the pair's top end, CHOSEN
SECTION_TOP = 123.2

# --- stack from wrist_hollow v14
S = (34.0, 59.4)
SERVO = (60.6, 95.6)
PAIR = (99.6, 122.9)
SERVO_FLANK = 12.4            # STS3215 half width across the arm
CHEEK = 3.5                   # what holds the servo, each flank
C = 24.0                      # servo and pinion shaft ahead of the hand axis
DISC_D, COLLAR_D, SEAT_D = 22.0, 21.0, 19.0 + 3.0   # Oldham disc, collar, 626 seat with 1.5 walls
BORE_D = 13.0
TUBE_OD = 14.8                # turning tube, its wall 6.5 to 7.4 mm out
BORE_TOP = 34.0               # end of the turning tube
EYELET_H = 0.0                # line leaves the bore on the axis: ASSUMED at
                              # the wrist joint; the palm file must hold it

# --- S idlers (wrist v14)
IDLER_OD, IDLER_W, FLANGE_OD, FLANGE_T = 11.0, 4.0, 12.4, 0.8
SIDE_GAP, BOSS_LEN = 0.2, 3.0
LINE_D = 0.45                 # 65 lb Spectra, NOT measured; sellers list 0.41,
                              # 0.45 is the worse case for every check here
LINE_OFF = 18.3
R_RUN = IDLER_OD / 2 + LINE_D / 2
UP_X = LINE_OFF - R_RUN       # upper idler centre: line runs on its +x side
PITCH = IDLER_W + FLANGE_T    # 4.8, lines apart in depth
PAIR_W = 2 * IDLER_W + 3 * FLANGE_T + 2 * SIDE_GAP
CHEEK_OUT = (PAIR_W + BOSS_LEN) / 2 + BOSS_LEN / 2
S_MID = 2.8                   # idler pairs' middle ahead of the axis
LOW_FLANGE_BOTTOM = 35.0
LOW_C_H = LOW_FLANGE_BOTTOM + FLANGE_OD / 2                  # 41.2
UP_C_H = 34.0 + 1.0 + FLANGE_OD / 2 + 2 * R_RUN
LOW_X = +R_RUN                # lower idler centre; the line runs on its -x side
LINE_LEAVE_X = LOW_X - R_RUN
check("S: line on opposite sides of the two idlers",
      UP_X < LINE_OFF and LOW_X > LINE_LEAVE_X and UP_X > LOW_X,
      f"upper centre {UP_X:.2f}, line {LINE_OFF}; lower centre {LOW_X:.2f}, line {LINE_LEAVE_X:.2f}")
check("line leaves the lower idler on the axis", abs(LINE_LEAVE_X) <= 0.01,
      f"x {LINE_LEAVE_X:.2f}")

# --- guide pin under the outer line
PIN_D = 1.5                   # steel dowel, size CHOSEN here, source not yet opened
PIN_H = 35.75                 # v8: down from 36.0, as wrist v14
PIN_FROM = -1                 # side the pin comes in from (sign of x)
PIN_END_X = +0.75             # v8: out from +0.5
PIN_CHAMFER = 0.3             # ISO 2338 sheet, about 0.3 on a 1.5 mm pin (review)
MU = 0.15                     # Spectra on steel or printed part, my working figure
STALL_PULL = 47.6             # N, the line's pull at the thumb servo's stall,
                              # so that 0.143 of it is the review's 6.8 N
# --- the pin's tab (v8)
TAB_FACE = -1.0               # inner face, across
TAB_T = 2.0                   # thickness across, x from -1.0 to -3.0
WALL_LOAD = 1.0               # boss wall on the loaded side and above
WALL_FREE = 0.5               # boss wall toward the tube below, no load: OPEN
TAB_TOP = 37.5                # top edge of boss and arm
TAB_ARM_BOT = 35.0            # arm's bottom where it crosses the tube's end
PRINT_P = 10.0                # MPa, my limit on printed parts
ROD_MAX = 100.0               # MPa, my limit on a steel rod or pin

# --- thumb pair
SCS_T, SCS_L, SCS_SHAFT = 12.1, 23.3, 25.25
GAP = 2.2
SPOOL_PAST_CASE, LINE_PAST_CASE = 7.9, 4.1
SPOOL_FLANGE_R, WIND_R = 11.5 / 2, 9.5 / 2
PAIR_WIDTH = SCS_SHAFT + SPOOL_PAST_CASE
PAIR_SHIFT = 5.5
CLEAR, WALL_CLEAR = 0.5, 1.0  # least air to a still wall; to a turning part
PAIR_MID = 4.0
JOG_MAX = 1.5                 # deg, my line for a line arriving askew on a flanged idler
CABLE_W, CABLE_T, N_CABLES = 3.0, 1.0, 4   # finger servo leads, NOT measured
GROWTH_MAX = 0.05

x_spool_face = PAIR_WIDTH / 2 + PAIR_SHIFT
x_case_end = x_spool_face - SPOOL_PAST_CASE
x_line = x_case_end + LINE_PAST_CASE
sh = SCS_T / 2 + GAP / 2
y_rear, y_front = PAIR_MID - sh, PAIR_MID + sh
check("spool line where wrist v14 put the idlers", abs(x_line - LINE_OFF) <= 0.05,
      f"{x_line:.2f} mm out, wrist v14 has {LINE_OFF}")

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
run_real = SHAFT_H - UP_C_H   # with the shafts where they are chosen
for ys, yi in ((y_l1, yi1), (y_l2, yi2)):
    jog = math.degrees(math.atan(abs(ys - yi) / run))
    jog_r = math.degrees(math.atan(abs(ys - yi) / run_real))
    check(f"line from {ys:.2f} to idler at {yi:.2f}", jog <= JOG_MAX,
          f"{abs(ys - yi):.2f} mm over at least {run:.1f} mm, {jog:.2f} deg "
          f"({jog_r:.2f} over {run_real:.1f} at the shafts); my line {JOG_MAX}")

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
def flange_air(x, z):
    """Air from a point (x across, z height) to the lower idler's flange disc."""
    return math.hypot(x - LOW_X, z - LOW_C_H) - FLANGE_OD / 2
def flange_bottom(x):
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
check("pin clear of the turning flange at its end", fb_end - pin_top >= WALL_CLEAR - 1e-6,
      f"{fb_end - pin_top:.2f} mm")
check("pin clear of the turning tube's end", pin_bot - BORE_TOP >= WALL_CLEAR - 1e-6,
      f"{pin_bot - BORE_TOP:.2f} mm")
past = abs(PIN_END_X - LINE_LEAVE_X) - PIN_CHAMFER - LINE_D / 2
check("pin's full width reaches past the line", past >= 0.2,
      f"{past:.2f} mm past the line's edge, its {PIN_CHAMFER} chamfer taken off")
pin_face = yi2 - LINE_D / 2
pin_c = pin_face - PIN_D / 2
check("pin clear of the inner line", (pin_c - PIN_D / 2) - (yi1 + LINE_D / 2) >= CLEAR,
      f"{(pin_c - PIN_D / 2) - (yi1 + LINE_D / 2):.2f} mm in depth")
check("pin's tab on the front cheek reaches it", front_cheek > yi2 + LINE_D / 2,
      f"cheek face at {front_cheek:.1f}, line's outside at {yi2 + LINE_D / 2:.2f}")
check("tab clear of the line across", abs(TAB_FACE - LINE_LEAVE_X) - LINE_D / 2 >= CLEAR,
      f"{abs(TAB_FACE - LINE_LEAVE_X) - LINE_D / 2:.2f} mm")
drop_pin = PIN_H - EYELET_H
bend = math.atan(abs(yi2) / drop_pin)
y_at_top = abs(yi2) * (BORE_TOP - EYELET_H) / drop_pin
check("outer line inside the bore at the tube's end", BORE_D / 2 - y_at_top - LINE_D / 2 >= 1.0,
      f"{BORE_D / 2 - y_at_top - LINE_D / 2:.2f} mm to the tube wall")
print(f"      outer line square on its idler, held by the pin: {math.degrees(bend):.1f} deg on the pin")
passing = math.exp(-MU * 2 * bend)
print(f"      two bends of {math.degrees(bend):.1f} deg (pin, eyelet): {passing:.1%} passes at mu {MU}")
side = 2 * math.sin(bend / 2)
F_pin = side * STALL_PULL
print(f"      force on the pin: {side:.3f} of the line's pull, {F_pin:.1f} N at stall")

print("The pin's tab (v8)")
def tube_air(x, y, z):
    """Air from a point to the turning tube, whose wall ends at BORE_TOP."""
    r = math.hypot(x, y)
    dz = max(z - BORE_TOP, 0.0)
    ri, ro = BORE_D / 2, TUBE_OD / 2
    if ri <= r <= ro:
        return dz
    return math.hypot(ri - r if r < ri else r - ro, dz)
def tab_points():
    """Boss outline round the pin and the arm to the cheek, across its thickness."""
    xs = [TAB_FACE + PIN_FROM * TAB_T * j / 20 for j in range(21)]
    for i in range(360):
        a = math.radians(i)
        loaded = math.cos(a) <= 0 or math.sin(a) >= 0   # toward the axis, or above
        r = PIN_D / 2 + (WALL_LOAD if loaded else WALL_FREE)
        y, z = pin_c + r * math.cos(a), PIN_H + r * math.sin(a)
        if z <= TAB_TOP:
            for x in xs:
                yield x, y, z
    y = pin_c
    while y <= front_cheek:
        for x in xs:
            yield x, y, TAB_ARM_BOT
            yield x, y, TAB_TOP
        y += 0.05
pts = list(tab_points())
t_air = min(tube_air(*p) for p in pts)
f_air = min(flange_air(x, z) for x, _, z in pts)
check("tab clear of the turning tube", t_air >= WALL_CLEAR - 1e-6,
      f"{t_air:.2f} mm, boss walls {WALL_LOAD} loaded / {WALL_FREE} toward the tube")
check("tab clear of the turning flange", f_air >= WALL_CLEAR,
      f"{f_air:.2f} mm, top at {TAB_TOP}")
check("boss top under the tab's top", PIN_H + PIN_D / 2 + WALL_LOAD <= TAB_TOP + 1e-6,
      f"{PIN_H + PIN_D / 2 + WALL_LOAD:.2f} of {TAB_TOP}")
arm = abs(TAB_FACE - LINE_LEAVE_X)             # lever from tab face to the line
bend_s = F_pin * arm / (math.pi * PIN_D ** 3 / 32)
check("pin bending at the tab's face", bend_s <= ROD_MAX, f"{bend_s:.1f} MPa (mine {ROD_MAX})")
p_edge = F_pin / (PIN_D * TAB_T) * (1 + 6 * arm / TAB_T)
check("edge pressure of the pin in the tab", p_edge <= PRINT_P,
      f"{p_edge:.1f} MPa over {TAB_T} mm (mine {PRINT_P})")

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

print("[open] the boss's 0.5 mm wall toward the tube: try it on the pin coupon")
print("[open] the 1.5 mm dowel's page, and how it is held in the tab")
print("[open] the eyelet: where the palm file puts it, and its bore")
print("[open] the cradle's outline and its screws to the shell")
print("[open] the standing elbow plate: section at 124 to 180 not measured")
print("ALL FIT" if ok else "SOME CHECK FAILED")
raise SystemExit(0 if ok else 1)
