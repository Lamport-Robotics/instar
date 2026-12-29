"""Forearm layout, version 10.

What sits in my forearm above the hollow wrist (sim/wrist_hollow.py), and
how the two thumb lines get from the thumb servo pair into the bore.

Version 10 settles two loose ends left by version 9:
- The tab's edge pressure: this file printed 9.9 MPa and my journal said
  10.1 by the pin coupon's rule. The rule is the same in both. The force
  was not: the coupon took 0.1443 of the pull, the bend for the pin at
  35.75 mm. Version 9 raised the pin to 36.25, the bend falls to 8.16 deg
  and the share to 0.1424, 6.76 N at 47.5 N: 9.9 MPa. This file is right
  for the pin where it now is. The coupon's force is now printed here and
  checked against: it loads the plate at least as hard as the forearm
  does, so a pass on the bench still stands for this tab.
- How the cradle lies on the bed. The coupon's plate is printed flat, so
  its holes stand upright and its walls are laid round them in each layer.
  For the coupon to stand for the tab, the tab's hole must stand upright
  too. The hole runs across the arm (x), so the cradle is printed with
  x upright, the tab's face toward the line on the bed side or away from
  it. The file states that and checks nothing more about it; the cradle's
  own print file must keep it.
- No figure that places or sizes a part changed. Every check is as in
  version 9.

Version 9 answered the review of version 8:
- Edge pressure of the pin in its tab takes the lever to the middle of
  the plate, not to its face (the plate gives back force and moment about
  its own middle). With the old tab that is 16.0 MPa against my 10.
- A fork, the pin held on both sides of the line, does not fit: the lower
  idler's flange reaches to x = -0.47, and any cheek on the +x side of the
  line would be within 1.0 mm of that turning flange. The check below
  prints it, so the question stays answered.
- So the pin stays a cantilever with a thicker plate. The S stack rose
  0.5 mm: lower flange bottom 35.5, pin at 36.25, upper flange top 59.35,
  which leaves room over the tube's end for a plate 2.6 mm thick with its
  face at -0.75. wrist_hollow must follow.
- The arm that carries the tab is checked: pull, its offset from the arm's
  middle, and the small upward part of the push.
- The boss's wall toward the tube is 0.8 mm, at least two printed lines,
  and a least-wall check is added. Bridges round the pin are checked.
- The pin is a hardened DIN 6325, 1.5 x 5 mm. Its crowned end (about 0.23
  mm) is at the line, so it is pressed in from the line's side, +x, with
  its stepped end leading, before the idlers are fitted. The step (about
  0.59) ends up behind the plate, outside the bearing length.
- The pin's end is at +0.70 so that it keeps 1.0 mm to the flange with
  either line size, 0.41 or 0.45; the flange check runs for both. Neither
  size is the worse one for every check, so each check that depends on
  the line runs for both.
- TUBE_OD is 15.0 and the stall pull 47.5 N, as in wrist v14.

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
DISC_D, COLLAR_D, SEAT_D = 22.0, 21.0, 19.0 + 3.0
BORE_D = 13.0
TUBE_OD = 15.0                # as wrist v14, wall 6.5 to 7.5 mm out
BORE_TOP = 34.0               # end of the turning tube
EYELET_H = 0.0                # line leaves the bore on the axis: ASSUMED at
                              # the wrist joint; the palm file must hold it

# --- S idlers (wrist v14)
IDLER_OD, IDLER_W, FLANGE_OD, FLANGE_T = 11.0, 4.0, 12.4, 0.8
SIDE_GAP, BOSS_LEN = 0.2, 3.0
LINE_D = 0.45                 # 65 lb Spectra, NOT measured; sellers list 0.41.
LINE_DS = (0.41, 0.45)        # neither is worse for every check: run both
LINE_OFF = 18.3
R_RUN = IDLER_OD / 2 + LINE_D / 2
UP_X = LINE_OFF - R_RUN
PITCH = IDLER_W + FLANGE_T    # 4.8, lines apart in depth
PAIR_W = 2 * IDLER_W + 3 * FLANGE_T + 2 * SIDE_GAP
CHEEK_OUT = (PAIR_W + BOSS_LEN) / 2 + BOSS_LEN / 2
S_MID = 2.8                   # idler pairs' middle ahead of the axis
LOW_FLANGE_BOTTOM = 35.5      # v9: up 0.5 for the tab's room over the tube
LOW_C_H = LOW_FLANGE_BOTTOM + FLANGE_OD / 2
UP_C_H = LOW_FLANGE_BOTTOM + FLANGE_OD / 2 + 2 * R_RUN   # v9: rises with it
LOW_X = +R_RUN
LINE_LEAVE_X = LOW_X - R_RUN
check("S: line on opposite sides of the two idlers",
      UP_X < LINE_OFF and LOW_X > LINE_LEAVE_X and UP_X > LOW_X,
      f"upper centre {UP_X:.2f}, line {LINE_OFF}; lower centre {LOW_X:.2f}, line {LINE_LEAVE_X:.2f}")
check("line leaves the lower idler on the axis", abs(LINE_LEAVE_X) <= 0.01,
      f"x {LINE_LEAVE_X:.2f}")

# --- guide pin under the outer line
PIN_D = 1.5                   # hardened DIN 6325 h6, 1.5 x 5 (asked for, not in hand)
PIN_L = 5.0
PIN_H = 36.25                 # v9: up 0.5 with the lower idler
PIN_FROM = -1                 # side the pin stands out to (sign of x)
PIN_END_X = +0.70             # v9: in from 0.75, flange room with a 0.41 line
PIN_CROWN = 0.23              # crowned end, at the line: 0.30 on a 2 mm pin in
                              # one maker's DIN 6325 table, scaled to 1.5 (review)
PIN_STEP = 0.59               # stepped end, behind the plate: 0.78 on 2 mm, scaled
MU = 0.15                     # Spectra on steel, my working figure
STALL_PULL = 47.5             # N, as T_STALL in wrist v14
# --- the pin's tab
TAB_FACE = -0.75              # v9: face toward the line, across
TAB_T = 2.6                   # v9: plate thickness across, x -0.75 to -3.35
WALL_LOAD = 1.0               # boss wall toward the axis, and above
WALL_FREE = 0.8               # v9: boss wall away from the axis and below
MIN_WALL = 0.8                # least printed wall: two 0.4 mm lines
TAB_TOP = 38.0                # v9: up 0.5
TAB_ARM_BOT = 35.0
PRINT_P = 10.0                # MPa, my limit on printed parts
ROD_MAX = 100.0               # MPa, my limit on a steel rod or pin
# v10: the cradle is printed with x upright, so the tab's hole stands upright
# as the coupon plate's holes do. Its own print file must keep this.
CRADLE_PRINT_UP = "x"
# v10: the force pin_coupon v7 loads its tongue with: 700 g hung, which that
# file takes as 0.1443 of 47.6 N, the share for the pin at 35.75. COPIED from
# that file; if it changes, change this.
COUPON_F = 6.855

# --- thumb pair
SCS_T, SCS_L, SCS_SHAFT = 12.1, 23.3, 25.25
GAP = 2.2
SPOOL_PAST_CASE, LINE_PAST_CASE = 7.9, 4.1
SPOOL_FLANGE_R, WIND_R = 11.5 / 2, 9.5 / 2
PAIR_WIDTH = SCS_SHAFT + SPOOL_PAST_CASE
PAIR_SHIFT = 5.5
CLEAR, WALL_CLEAR = 0.5, 1.0  # least air to a still wall; to a turning part
PAIR_MID = 4.0
JOG_MAX = 1.5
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
print(f"      shafts at depth {y_rear:.2f} and {y_front:.2f}, spool face {x_spool_face:.2f} out, side wall {half_w:.2f}")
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
run = PAIR[0] - UP_C_H
run_real = SHAFT_H - UP_C_H
for ys, yi in ((y_l1, yi1), (y_l2, yi2)):
    jog = math.degrees(math.atan(abs(ys - yi) / run))
    jog_r = math.degrees(math.atan(abs(ys - yi) / run_real))
    check(f"line from {ys:.2f} to idler at {yi:.2f}", jog <= JOG_MAX,
          f"{abs(ys - yi):.2f} mm over at least {run:.1f} mm, {jog:.2f} deg "
          f"({jog_r:.2f} over {run_real:.1f} at the shafts); my line {JOG_MAX}")

print("S idler pairs and their cheeks, with the drive parts beside them")
up_top = UP_C_H + FLANGE_OD / 2
check("upper flange inside the S zone and clear of the servo",
      up_top <= S_ZONE[1] and SERVO[0] - up_top >= WALL_CLEAR,
      f"top {up_top:.2f}, zone to {S_ZONE[1]}, servo from {SERVO[0]}")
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
lean_in = math.degrees(math.atan(abs(yi1) / drop_free))
check("inner line needs no guide", lean_in <= JOG_MAX, f"{lean_in:.2f} deg")
def low_x(d):
    return IDLER_OD / 2 + d / 2
def flange_air(x, z, d=LINE_D):
    return math.hypot(x - low_x(d), z - LOW_C_H) - FLANGE_OD / 2
def flange_bottom(x, d=LINE_D):
    dx = abs(x - low_x(d))
    r = FLANGE_OD / 2
    return LOW_C_H - math.sqrt(r * r - dx * dx) if dx < r else float("inf")
pin_top, pin_bot = PIN_H + PIN_D / 2, PIN_H - PIN_D / 2
check("pin's end on the idler side of the line, pin standing out the other side",
      PIN_FROM * (PIN_END_X - LINE_LEAVE_X) < 0 and (PIN_END_X - LINE_LEAVE_X) * (LOW_X - LINE_LEAVE_X) > 0,
      f"pin out to x {'-' if PIN_FROM < 0 else '+'}, ends at {PIN_END_X:+.2f}, idler centre {LOW_X:+.2f}")
for d in LINE_DS:
    check(f"pin clear of the turning flange at its end, line {d}",
          flange_bottom(PIN_END_X, d) - pin_top >= WALL_CLEAR - 1e-6,
          f"{flange_bottom(PIN_END_X, d) - pin_top:.2f} mm")
check("pin clear of the turning tube's end", pin_bot - BORE_TOP >= WALL_CLEAR - 1e-6,
      f"{pin_bot - BORE_TOP:.2f} mm")
for d in LINE_DS:
    past = abs(PIN_END_X - LINE_LEAVE_X) - PIN_CROWN - d / 2
    check(f"crowned end's full width past the line, line {d}", past >= 0.2,
          f"{past:.2f} mm past the line's edge")
# Why no fork: a cheek on the far side of the line needs the pin and a wall
# above it at x >= line + CLEAR; the flange is there.
fork_x = LINE_LEAVE_X + LINE_D / 2 + CLEAR
fork_room = flange_bottom(fork_x) - WALL_CLEAR - (pin_top + MIN_WALL)
print(f"[info] fork: a cheek from x {fork_x:+.2f} would need {-fork_room:.2f} mm more under the "
      f"turning flange; not used")
pin_face = yi2 - LINE_D / 2
pin_c = pin_face - PIN_D / 2
check("pin clear of the inner line", (pin_c - PIN_D / 2) - (yi1 + LINE_D / 2) >= CLEAR,
      f"{(pin_c - PIN_D / 2) - (yi1 + LINE_D / 2):.2f} mm in depth")
check("tab clear of the line across", abs(TAB_FACE - LINE_LEAVE_X) - LINE_D / 2 >= CLEAR,
      f"{abs(TAB_FACE - LINE_LEAVE_X) - LINE_D / 2:.2f} mm")
back_face = TAB_FACE + PIN_FROM * TAB_T
pin_back = PIN_END_X + PIN_FROM * PIN_L
check("pin's step lies behind the plate, full width through it",
      PIN_FROM * (pin_back + (-PIN_FROM) * PIN_STEP - back_face) >= 0,
      f"step from {pin_back + (-PIN_FROM) * PIN_STEP:+.2f} to {pin_back:+.2f}, plate back at {back_face:+.2f}")
drop_pin = PIN_H - EYELET_H
bend = math.atan(abs(yi2) / drop_pin)
y_at_top = abs(yi2) * (BORE_TOP - EYELET_H) / drop_pin
check("outer line inside the bore at the tube's end", BORE_D / 2 - y_at_top - LINE_D / 2 >= 1.0,
      f"{BORE_D / 2 - y_at_top - LINE_D / 2:.2f} mm to the tube wall")
passing = math.exp(-MU * 2 * bend)
print(f"      two bends of {math.degrees(bend):.2f} deg (pin, eyelet): {passing:.1%} passes at mu {MU}")
side = 2 * math.sin(bend / 2)
F_pin = side * STALL_PULL
print(f"      force on the pin: {side:.4f} of the line's pull, {F_pin:.2f} N at stall")

print("The pin's tab")
def tube_air(x, y, z):
    r = math.hypot(x, y)
    dz = max(z - BORE_TOP, 0.0)
    ri, ro = BORE_D / 2, TUBE_OD / 2
    if ri <= r <= ro:
        return dz
    return math.hypot(ri - r if r < ri else r - ro, dz)
def tab_points():
    xs = [TAB_FACE + PIN_FROM * TAB_T * j / 20 for j in range(21)]
    for i in range(360):
        a = math.radians(i)
        loaded = math.cos(a) <= 0 or math.sin(a) >= 0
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
# the pin's part behind the plate, as well
pts += [(pin_back + (-PIN_FROM) * k * 0.1, pin_c + PIN_D / 2 * math.cos(math.radians(i)),
         PIN_H + PIN_D / 2 * math.sin(math.radians(i))) for k in range(11) for i in range(0, 360, 10)]
t_air = min(tube_air(*p) for p in pts)
f_air = min(flange_air(x, z, d) for x, _, z in pts for d in LINE_DS)
check("tab and pin clear of the turning tube", t_air >= WALL_CLEAR - 1e-6,
      f"{t_air:.2f} mm, boss walls {WALL_LOAD} / {WALL_FREE}")
check("tab clear of the turning flange", f_air >= WALL_CLEAR, f"{f_air:.2f} mm, top at {TAB_TOP}")
check("boss top under the tab's top", PIN_H + PIN_D / 2 + WALL_LOAD <= TAB_TOP + 1e-6,
      f"{PIN_H + PIN_D / 2 + WALL_LOAD:.2f} of {TAB_TOP}")
check("least wall", min(WALL_LOAD, WALL_FREE) >= MIN_WALL,
      f"{min(WALL_LOAD, WALL_FREE)} mm, mine {MIN_WALL}")
a_face = abs(TAB_FACE - LINE_LEAVE_X)          # line to the plate's face
lever = a_face + TAB_T / 2                     # line to the plate's middle
bend_s = F_pin * lever / (math.pi * PIN_D ** 3 / 32)
check("pin bending, taken at the plate's middle", bend_s <= ROD_MAX, f"{bend_s:.1f} MPa (mine {ROD_MAX})")
def edge(F):
    """Pressures at the two faces of the plate, lever to its middle."""
    base = F / (PIN_D * TAB_T)
    return base * (1 + 6 * lever / TAB_T), base * (6 * lever / TAB_T - 1)
p_front, p_back = edge(F_pin)
check("edge pressure at the face toward the line", p_front <= PRINT_P,
      f"{p_front:.2f} MPa (mine {PRINT_P}); lever {lever:.2f} to the plate's middle")
check("edge pressure at the back face, on the free wall", p_back <= PRINT_P,
      f"{p_back:.2f} MPa")
# v10: the coupon's force, by the same rule, so the two files can be read
# side by side. The coupon must load at least as hard as the forearm.
c_front, _ = edge(COUPON_F)
check("pin coupon's force loads the tab at least as hard as the forearm",
      COUPON_F >= F_pin,
      f"coupon {COUPON_F:.3f} N gives {c_front:.2f} MPa by this rule, forearm {F_pin:.3f} N "
      f"gives {p_front:.2f}; {COUPON_F / F_pin:.1%}")
bridges = (WALL_LOAD + WALL_FREE) * TAB_T
check("bridges above and below the pin", F_pin / bridges <= PRINT_P / 2,
      f"{F_pin / bridges:.1f} MPa over {bridges:.1f} mm2 (half my limit: across layers)")
arm_h = TAB_TOP - TAB_ARM_BOT
arm_len = front_cheek - pin_c
up = F_pin * math.sin(bend / 2)
s_arm = (F_pin / (TAB_T * arm_h) + 6 * F_pin * lever / (arm_h * TAB_T ** 2)
         + 6 * up * arm_len / (TAB_T * arm_h ** 2))
check("arm to the cheek: pull, its offset, and the upward part", s_arm <= PRINT_P,
      f"{s_arm:.1f} MPa in {TAB_T} x {arm_h} over {arm_len:.1f} mm")
print(f"[info] cradle printed with {CRADLE_PRINT_UP} upright: the tab's hole stands upright "
      f"on the bed, as in the coupon plate")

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

print("[open] wrist_hollow must raise its S 0.5 mm and put its pin at 36.25, ending +0.70")
print("[open] the 0.8 mm wall and the 2.6 mm tab: try them on the pin coupon")
print("[open] the cradle's print file must lay it with x upright; the hole's real size")
print("[open] the eyelet: where the palm file puts it, and its bore")
print("[open] the cradle's outline and its screws to the shell")
print("ALL FIT" if ok else "SOME CHECK FAILED")
raise SystemExit(0 if ok else 1)
