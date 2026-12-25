"""Hollow wrist layout, version 2.

Why: lines that cross the wrist off its axis grow with the wrist angle and
rub on the wrist servo's case (review of sim/wrist_crossing.py v1). Put the
hand on a hollow shaft that turns on the forearm's line, drive it from the
wrist servo through a gear pair, and pass both thumb lines and the four
finger servo cables through the bore. On the axis a line does not grow.

Version 2 changes:
- Gear face 10 -> 19 mm. At the guessed 25 MPa a 10 mm face held the servo
  to 0.59 N m and my 0.7 N m need was 73 % of the hand torque; 19 mm makes
  it 38 %, inside my 40 % rule. Printed nylon carbon yields near 40 MPa
  (Onyx sheet quoted in scholar.utc.edu thesis 2145), so a higher allowable
  is not on the table; 25 MPa stays a guess until the gear coupon is loaded.
- Stack along the forearm, from the wrist joint up, checked against the
  drawn forearm: inside section measured to 123.2 mm above the wrist joint
  (sim/forearm_layout.py v2), elbow joint 155 mm above the wrist joint
  and its motor 25 mm in radius (body_numbers, 25 Dec).
- Room above the shaft's top end for the lines and cables to turn 90 deg
  into the channel beside the servo, which v1 named and did not give.
- The S of two fixed turns above the shaft is counted in the thumb pull
  (capstan, 0.15). It fails with eyelets; idler pulleys are next.
- The forearm's carbon tube: the wrist servo now spans the arm's line, so
  the tube cannot reach the wrist. Checked whether the printed shell alone
  carries the hand.

Figures and where they come from:
- 6802-2RS bearing, 15 x 24 x 5 mm, static load 283 lbf, $11.99:
  bearingsdirect.com 6802-2RS page (opened 25 Dec).
- STS3215 body round its shaft: 10.2 mm to one end, 35.0 to the other,
  12.4 to each flank; 35.0 mm along the shaft (drawn 5.4 to 40.4 mm,
  forearm_layout v2); boss 1.2 mm high between horn and body (Lamport's
  reading of my drawn body). 2.94 N m peak (RobotShop page in my body list).
- SCS0009 thumb pair, shafts across the arm: 23.3 mm along it (datasheet
  figure in forearm_layout v2, where that option fits).
Open, not counted here: the Molex 5264 plug's size against the bore; the
bend radius of the flat servo cable; the friction of a bare line over a
fixed turn. Nothing here is printed or measured.
"""
import math

# bearing (page)
BRG_ID, BRG_OD, BRG_W = 15.0, 24.0, 5.0
BRG_STATIC_N = 283 * 4.448
BRG_SPAN = 14.0                # mm between bearing middles, my choice

SHAFT_WALL = 1.5
BORE = BRG_ID - 2 * SHAFT_WALL

LINE_D = 0.45                  # 65 lb Spectra, NOT measured
N_LINES = 2
CABLE_W, CABLE_T = 3.0, 1.0    # SCS0009 cable, NOT measured
N_CABLES = 4

MOD = 1.0
Z_HAND, Z_SERVO = 26, 16
FACE = 19.0                    # v2: was 10
SIGMA_ALLOW = 25.0             # MPa, GUESS; the gear coupon decides
LEWIS_Y = {16: 0.296, 26: 0.346}

SERVO_PEAK = 2.94
SERVO_BACK, SERVO_FRONT, SERVO_FLANK = 10.2, 35.0, 12.4
SERVO_ALONG = 35.0             # body length along its shaft, as drawn
BOSS = 1.2                     # horn face to body face, as drawn
FOREARM_HALF_W = 21.0
COVER_BEHIND = 15.1
COVER_AHEAD = 35.0
WRIST_NEED = 0.7
HAND_KG, PAYLOAD_KG, HAND_ARM = 0.5, 1.0, 0.09

# stack along the arm, mm above the wrist joint (mine unless marked)
LIP = 1.0          # cover lip below the first bearing
GAP_BRG_GEAR = 1.5
TURN_GAP = 8.0     # room above the shaft's end for the 90 deg turn; the flat
                   # cable's bend radius is NOT known, 8 mm is my guess.
                   # The servo gear sits on a printed hub this much proud of
                   # the servo, so the body clears the turn.
PLUG_END = 3.0     # servo's cable end above its body, guess
PAIR_ALONG = 23.3  # thumb pair, shafts across (forearm_layout v2)
PAIR_GAP = 1.0
SECTION_TOP = 123.2            # last measured inside section
ELBOW_Y, ELBOW_R = 155.0, 25.0 # body_numbers: 0.5218 - 0.3668 m; sphere r

# printed shell as the forearm's structure (inside 50 x 42 at the wrist end)
SHELL_OUT = (55.0, 47.0)       # inside 50 x 42 plus a 2.5 mm wall
SHELL_WALL = 2.5
SHELL_ALLOW = 10.0             # MPa, my limit for a printed wall in bending
FOREARM_LEN = 0.155            # m, wrist joint to elbow joint

MU = 0.15                      # PTFE sheath figure; bare line NOT measured
T1_AT_DRUM, T1_NEED = 0.180, 0.147   # N m, sim/thumb_base.py v1

ok = True
def check(name, good, text):
    global ok
    ok &= good
    print(f"[{'ok ' if good else 'BAD'}] {name}: {text}")

# 1. bore
area_bore = math.pi * BORE**2 / 4
area_in = N_LINES * math.pi * LINE_D**2 / 4 + N_CABLES * CABLE_W * CABLE_T
check("bore fill", area_in / area_bore < 0.35,
      f"bore {BORE:.1f} mm, {area_in:.1f} of {area_bore:.1f} mm2 = {area_in/area_bore:.0%}")
print("[open] Molex 5264 plug against the 12 mm bore: size not looked up; "
      "fit plugs after threading if it does not pass")

# 2. gears and room across the arm
d_hand, d_servo = MOD * Z_HAND, MOD * Z_SERVO
C = (d_hand + d_servo) / 2
ratio = Z_HAND / Z_SERVO
root_hand = d_hand - 2.5 * MOD
check("hand gear on shaft", root_hand - BRG_ID >= 6.0,
      f"{(root_hand-BRG_ID)/2:.2f} mm wall under the teeth")
check("servo behind", SERVO_FRONT - C <= COVER_BEHIND,
      f"body {SERVO_FRONT - C:.1f} mm behind the axis, cover at {COVER_BEHIND}")
check("servo ahead", C + SERVO_BACK <= COVER_AHEAD,
      f"body {C + SERVO_BACK:.1f} mm ahead, room {COVER_AHEAD}")
check("channel beside servo", FOREARM_HALF_W - SERVO_FLANK >= 5.0,
      f"{FOREARM_HALF_W - SERVO_FLANK:.1f} mm each flank")
check("servo gear clear of shaft", C - d_servo/2 - MOD >= BRG_ID/2 + 1.0,
      f"tip {C - d_servo/2 - MOD:.1f} mm from axis")
check("hand gear inside cover", d_hand/2 + MOD <= COVER_BEHIND - 0.8,
      f"tip {d_hand/2 + MOD:.1f} mm from axis")

# 3. torque, travel, teeth
peak_out = SERVO_PEAK * ratio
cap = SIGMA_ALLOW * FACE * MOD * LEWIS_Y[Z_SERVO] * d_hand / 2000 / ratio
cap = min(cap, SERVO_PEAK)
hand_cap = cap * ratio
check("servo travel", 2 * 90 * ratio <= 360, f"+-{90*ratio:.0f} deg of servo")
check("margin under tooth limit", WRIST_NEED / hand_cap <= 0.4,
      f"servo held to {cap:.2f} N m ({cap/SERVO_PEAK:.0%} of peak), hand gets "
      f"{hand_cap:.2f}; need {WRIST_NEED} = {WRIST_NEED/hand_cap:.0%} (rule 40%)")
for f in (16, 17, 18, 19, 20):
    hc = min(SIGMA_ALLOW * f * MOD * LEWIS_Y[Z_SERVO] * d_hand / 2000 / ratio, SERVO_PEAK) * ratio
    print(f"      face {f} mm: need is {WRIST_NEED/hc:.0%} of {hc:.2f} N m")

# 4. bearings
W = (HAND_KG + PAYLOAD_KG) * 9.81
Fmax = W * HAND_ARM / (BRG_SPAN / 1000) + W / 2
check("bearing load", Fmax <= BRG_STATIC_N / 4,
      f"{Fmax:.0f} N on the worse bearing, rating {BRG_STATIC_N:.0f} N")

# 5. stack along the forearm
z = LIP
brg1 = (z, z + BRG_W); z = brg1[1] + BRG_SPAN - BRG_W
brg2 = (z, z + BRG_W); z = brg2[1] + GAP_BRG_GEAR
gear = (z, z + FACE); z = gear[1]
shaft_top = z
turn = (z, z + TURN_GAP); z = turn[1]
servo = (z + BOSS, z + BOSS + SERVO_ALONG); z = servo[1] + PLUG_END
pair = (z + PAIR_GAP, z + PAIR_GAP + PAIR_ALONG); z = pair[1]
elbow_floor = ELBOW_Y - ELBOW_R
for name, (a, b) in (("bearing 1", brg1), ("bearing 2", brg2), ("gears", gear),
                     ("turn room", turn), ("wrist servo", servo), ("thumb pair", pair)):
    print(f"      {name:12s} {a:6.1f} to {b:6.1f} mm above the wrist joint")
check("stack under measured section", z <= SECTION_TOP,
      f"top {z:.1f} mm, section measured to {SECTION_TOP} ({SECTION_TOP - z:.1f} spare)")
check("stack under elbow motor", z <= elbow_floor,
      f"top {z:.1f} mm, elbow motor from {elbow_floor:.0f} ({elbow_floor - z:.1f} spare)")
print(f"[note] v1 had the servo body at 5.4 to 40.4 as drawn; it moves up "
      f"{servo[0]-5.4:.1f} mm, onto the place of the tube's lower clamp (43.2 to 63.2)")
print("[note] the servo spans the arm's line, so the 20 mm tube cannot reach the wrist; "
      "the tube and both clamps leave the forearm")

# 6. printed shell carrying the hand instead of the tube
bo, ho = SHELL_OUT
bi, hi = bo - 2 * SHELL_WALL, ho - 2 * SHELL_WALL
I = (bo * ho**3 - bi * hi**3) / 12          # mm4, bending across the thin side
M = W * (FOREARM_LEN + HAND_ARM) * 1000     # N mm at the elbow, arm level
s = M * (ho / 2) / I
check("shell in bending", s <= SHELL_ALLOW,
      f"{M/1000:.2f} N m at the elbow, arm level, {s:.1f} MPa in a "
      f"{bo:.0f} x {ho:.0f} x {SHELL_WALL} mm shell (my limit {SHELL_ALLOW})")
print("[open] the cover's own section is cut by the servo and pair openings; "
      "a full box is the upper figure")

# 7. thumb pull. The servo spans the axis, so a line comes down the channel
# beside it (about 17 mm off the axis) and must reach the bore inside the
# turn room: an S of two turns. With a TURN_GAP of 8 mm each turn is
# atan(17/8) = 65 deg; I count them as 90 to be safe.
OFFSET = FOREARM_HALF_W - (FOREARM_HALF_W - SERVO_FLANK) / 2
each = math.degrees(math.atan2(OFFSET, TURN_GAP))
share1 = math.exp(-MU * math.pi / 2)
share2 = share1 ** 2
check("T1 after the S at the shaft's top, fixed eyelets", T1_AT_DRUM * share2 >= T1_NEED,
      f"two turns of {each:.0f} deg (counted 90) pass {share2:.0%}: "
      f"{T1_AT_DRUM} -> {T1_AT_DRUM*share2:.3f} N m, shelf need {T1_NEED}; "
      f"even one 90 deg turn leaves {T1_AT_DRUM*share1:.3f}")
print("[next] both turns on small idler pulleys, so the loss is a bearing's, not "
      "a line's on plastic; pulley loss NOT known, the sheath rig needs a row for it")
print(f"[note] mu {MU} is a PTFE sheath figure; a bare line on a fixed eyelet is not measured. "
      "A pinch held by friction at mu 0.5 needs 0.29 N m (thumb_base review)")
print(f"\nhollow wrist fits: {ok}")
