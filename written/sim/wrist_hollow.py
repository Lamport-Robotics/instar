"""Hollow wrist layout, version 10.

Why: lines that cross the wrist off its axis grow with the wrist angle and
rub on the wrist servo. The hand sits on a hollow shaft on the forearm's
line, driven from the wrist servo through a gear pair; both thumb lines and
the four finger servo cables pass through the bore.

Version 10 closes the first open point of version 9, one dog pin alone.
In version 9 the stub's upper 686 sat beside the upper 6802, and the dog
stood 2.5 to 27 mm above it, because the S of the thumb lines is between
them. If one pin bears alone its 62 N then hangs far past the bearing.
Two ways were weighed: a third 686 above the dog, or the dog moved down on
a longer horn. A third bearing makes the stub sit in three seats that will
never be in one line, and a horn reaching 20 mm down through the S is a
long printed or steel lever of its own. Chosen instead: keep two bearings,
but move the upper one up, out of the 6802's plate, into a printed bridge
just under the dog, and make it a 626ZZ (6 x 19 x 6, static 201 lbf,
bearingsdirect), because the pin's force goes almost whole to the upper
bearing however close the dog sits: a 686 there was 50 to 60 % at stall.
The dog is four M3 shoulder screws (4 mm shoulders) hanging from the
horn's own holes on its 14 mm circle into slots in a 4 mm steel collar on
the stub. Pins at 8 or 9 mm would break out of a 19.95 mm horn.
One pin alone is 11 % of the 626's rating at need and 30 % at the servo's
stall, inside my 25 % and 50 % rules. The stub spans 3.5 to 46.5 mm with
the pinion between its bearings; it bends 17 um at the pinion at stall.
The bridge has to stand in the S's height without touching the idlers.
Where it stands in plan is OPEN until forearm layout v5 places the idlers.

Still OPEN from version 9: how the elbow plate joins the shell. It stands
6.5 mm proud of the skin and 19 mm past the front skin on the RS00 face.

Figures and where they come from (pages listed in my journal):
- 626ZZ 6 x 19 x 6, static 201 lbf, $3.06 (bearingsdirect).
- 6802-2RS 15 x 24 x 5, static 283 lbf (bearingsdirect). 686ZZ 6 x 13 x 5,
  static 440 N (kugellager-express). 694ZZ 4 x 11 x 4, static 79 lbf
  (bearingsdirect). MISUMI GEFB1.0-20, S45C, face 5-15, bore 6-12.
- STS3215 horn 19.95 mm across, 4.5 mm thick (feetechrc.com 525603).
- Tube 15 x 13 mm 6063 (Uxcell); 6063-T5 yield 145 MPa (Powertec).
- STS3215 round its shaft 10.2 / 35.0 / 12.4 mm, 35.0 along, 2.94 N m.
- Forearm inside to 123.2 mm (Lamport's sections of my drawing).
- RS00: middle 155 mm above the wrist, output face 25.5 mm to one side,
  round side to 126.5 mm, 6 x M3 on 21, 4 x M3 on 38 (RS00 manual p. 7).
- Thumb line 47.5 N at the spool at stall; 38.8 N at need (review figures).
Nothing here is printed, bought or measured.
"""
import math

ok = True
def check(name, good, text):
    global ok
    ok &= good
    print(f"[{'ok ' if good else 'BAD'}] {name}: {text}")

# --- parts
BRG_ID, BRG_OD, BRG_W = 15.0, 24.0, 5.0
BRG_STATIC_N = 283 * 4.448
BRG_RULE = 0.25                 # my rule: a quarter of static rating, steady
SHOCK_RULE = 0.50               # my rule: half of static rating, at the limit
STUB_D, STUB_BRG_OD, STUB_BRG_W, STUB_BRG_STATIC = 6.0, 13.0, 5.0, 440.0  # 686ZZ
UP_BRG_OD, UP_BRG_W, UP_BRG_STATIC = 19.0, 6.0, 201 * 4.448   # 626ZZ, the stub's upper bearing
STEEL_E = 200000.0              # MPa
PRINT_ALLOW = 10.0              # MPa, my line for printed walls
WALL_CLEAR = 1.0                # mm, my line between a turning part and a wall

TUBE_OD, TUBE_ID = 15.0, 13.0
TUBE_T = (TUBE_OD - TUBE_ID) / 2
TUBE_YIELD = 145.0              # 6063-T5; THIS tube's temper not known
TUBE_ALLOW = 40.0
BORE = TUBE_ID

LINE_D, N_LINES = 0.45, 2       # 65 lb Spectra, NOT measured
CABLE_W, CABLE_T, N_CABLES = 3.0, 1.0, 4   # NOT measured

MOD, Z_HAND, Z_SERVO, FACE = 1.0, 28, 20, 15.0
FACE_MAX = 15.0
PRESSURE = math.radians(20)
SIGMA_ALLOW = 25.0              # MPa printed teeth; the gear coupon decides
LEWIS_Y = {20: 0.320, 28: 0.352}

PIN_D = 3.0
HUB_OD, HUB_LEN = 27.0, 6.0     # printed collar on the hand gear

SERVO_PEAK = 2.94
SERVO_BACK, SERVO_FRONT, SERVO_FLANK = 10.2, 35.0, 12.4
SERVO_ALONG, BOSS = 35.0, 1.2
# inside at the servo's heights, the smallest of Lamport's measures there
INNER_W_AT_SERVO = 45.9
COVER_BEHIND, COVER_AHEAD = 15.5, 37.4
CUT_DEPTH, CUT_ACROSS = 7.6, 6.7                # the largest cut, at 86-90 mm
CHEEK = 3.5
GEAR_BEHIND = (15.1, 15.3)                      # inside, at the gears' heights
GEAR_AHEAD = (35.3, 36.2)
DOG_AHEAD = (36.6, 37.4)                        # front wall at the dog's heights
COVER_T = 2.5
POCKET = 1.0                    # pocket in each cover over its gear
WRIST_NEED = 0.7
HAND_KG, PAYLOAD_KG, HAND_ARM = 0.5, 1.0, 90.0

# --- idlers for the S of the thumb lines: 694ZZ, line on the bare race
IDLER_OD, IDLER_ID, IDLER_W = 11.0, 4.0, 4.0
IDLER_STATIC = 79 * 4.448
FLANGE_OD, FLANGE_T = 14.0, 0.8 # printed washers each side keep the line on
T_STALL, T_NEED = 47.5, 38.8    # N in the thumb line
AXLE_D = 4.0                    # steel pin, held at both ends
BOSS_LEN = 3.0                  # printed boss each side
AXLE_SPAN = IDLER_W + 2 * FLANGE_T + 2 * 0.2 + BOSS_LEN   # boss middle to boss middle

# --- dog under the servo horn (v10: stated along the shaft)
HORN_T = 4.5                    # STS3215 horn thickness
DOG_R, DOG_PLAY, DOG_PIN = 7.0, 0.05, 4.0   # r7: the horn's own 4 x M3 on 14 mm; M3 shoulder screws, 4 mm shoulder
PIN_GAP = 0.3                   # horn face to collar
DOG_COLLAR = 4.0                # steel collar on the stub, 4 slots the pins sit in
BRIDGE_GAP = 0.3                # bearing top to collar: one shim washer

# --- stack, mm above the wrist joint
LIP, GAP = 1.0, 1.0
S_HIGH = 2 * IDLER_OD + 2 * LINE_D    # two 90 deg turns, line counted on both
TURN_GAP = S_HIGH + 0.5
PLUG_END, PAIR_ALONG, PAIR_GAP = 3.0, 23.3, 1.0
SECTION_TOP = 123.2
ELBOW_JOINT = 155.0

z = LIP
brg1 = (z, z + BRG_W); z = brg1[1] + GAP
hub = (z, z + HUB_LEN); z = hub[1]
gear = (z, z + FACE); z = gear[1] + GAP
brg2 = (z, z + BRG_W); z = brg2[1]
turn = (z, z + TURN_GAP); z = turn[1]
servo = (z + BOSS, z + BOSS + SERVO_ALONG); z = servo[1] + PLUG_END
pair = (z + PAIR_GAP, z + PAIR_GAP + PAIR_ALONG); top = pair[1]
# v10: the stub's upper bearing leaves the 6802's plate for a bridge under the dog
horn = (servo[0] - HORN_T, servo[0])
collar = (horn[0] - PIN_GAP - DOG_COLLAR, horn[0] - PIN_GAP)
pins = collar                                 # shoulder screws hang from the horn into the slots
stub2 = (collar[0] - BRIDGE_GAP - UP_BRG_W, collar[0] - BRIDGE_GAP)
for n, (a, b) in (("6802 + 686", brg1), ("pin hub", hub), ("gears", gear),
                  ("6802", brg2), ("S", turn), ("  626 bridge", stub2),
                  ("  dog collar", collar), ("  pins in slots", pins), ("  horn", horn),
                  ("wrist servo", servo), ("thumb pair", pair)):
    print(f"      {n:12s} {a:6.1f} to {b:6.1f} mm")
check("stack under measured section", top <= SECTION_TOP,
      f"top {top:.1f}, section to {SECTION_TOP} ({SECTION_TOP-top:.1f} spare)")
check("626 bridge above the upper 6802", stub2[0] >= brg2[1] + 3.0,
      f"from {stub2[0]:.1f}, 6802 to {brg2[1]:.1f}")
print(f"[next] forearm layout v5 takes servo {servo[0]:.1f}-{servo[1]:.1f}, "
      f"pair {pair[0]:.1f}-{pair[1]:.1f}, 626 bridge {stub2[0]:.1f}-{stub2[1]:.1f}")

# --- bore
a_bore = math.pi * BORE**2 / 4
a_in = N_LINES * math.pi * LINE_D**2 / 4 + N_CABLES * CABLE_W * CABLE_T
check("bore fill", a_in / a_bore < 0.35, f"{BORE} mm bore, {a_in/a_bore:.1%} full")

# --- gears and servo in the section
d_h, d_s = MOD * Z_HAND, MOD * Z_SERVO
C = (d_h + d_s) / 2
ratio = Z_HAND / Z_SERVO
check("servo behind", SERVO_FRONT - C <= COVER_BEHIND, f"{SERVO_FRONT-C:.1f} of {COVER_BEHIND} mm")
check("servo ahead", C + SERVO_BACK <= COVER_AHEAD,
      f"{C+SERVO_BACK:.1f} of {COVER_AHEAD} mm ({COVER_AHEAD-C-SERVO_BACK:.1f} spare)")
half = INNER_W_AT_SERVO / 2
def in_cut(across, depth_out, inside):
    # over 1 means the point stands in the corner cut
    return (across - (half - CUT_ACROSS)) / CUT_ACROSS + (depth_out - (inside - CUT_DEPTH)) / CUT_DEPTH
fc = in_cut(SERVO_FLANK, C + SERVO_BACK, COVER_AHEAD)
bc = in_cut(SERVO_FLANK, SERVO_FRONT - C, COVER_BEHIND)
check("servo corners clear the corner cuts", max(fc, bc) < 1.0,
      f"front {fc:.2f}, back {bc:.2f} (1 = on the cut)")
hand_tip, pin_tip = d_h/2 + MOD, C + d_s/2 + MOD
clr_back = min(GEAR_BEHIND) + POCKET - hand_tip
clr_front = min(GEAR_AHEAD) + POCKET - pin_tip
check("hand gear to back cover, with pocket", clr_back >= WALL_CLEAR,
      f"tips {hand_tip:.1f} mm behind; {clr_back:.2f} to {max(GEAR_BEHIND)+POCKET-hand_tip:.2f} mm")
check("pinion to front cover, with pocket", clr_front >= WALL_CLEAR,
      f"tips {pin_tip:.1f} mm ahead; {clr_front:.2f} to {max(GEAR_AHEAD)+POCKET-pin_tip:.2f} mm")
check("cover left under a pocket", COVER_T - POCKET >= 1.2,
      f"{COVER_T-POCKET:.1f} mm, over {FACE+2:.0f} mm of height only")
check("collar to back cover", min(GEAR_BEHIND) - HUB_OD/2 >= WALL_CLEAR,
      f"{min(GEAR_BEHIND)-HUB_OD/2:.1f} mm")
flank = half - SERVO_FLANK - CHEEK
check("channel beside servo", flank >= 5.0, f"{flank:.1f} mm after a {CHEEK} mm cheek")
web = C - BRG_OD / 2 - STUB_BRG_OD / 2
check("wall between 6802 and 686 seats, lower plate", web >= 3.0, f"{web:.1f} mm")
check("pin hub clear of servo stub", C - HUB_OD/2 - STUB_D/2 >= 2.0, f"{C - HUB_OD/2 - STUB_D/2:.1f} mm")
check("face within maker's range", FACE <= FACE_MAX, f"{FACE} mm")
below = gear[0] - brg1[1] - GAP
above = brg2[0] - gear[1]
print(f"[open] pinion hub: room {below:.1f} mm below its teeth and {above:.1f} above.")

# --- teeth
hand_teeth = SIGMA_ALLOW * FACE * MOD * LEWIS_Y[Z_HAND] * d_h / 2000
hand_cap = min(hand_teeth, SERVO_PEAK * ratio)
check("margin under tooth limit", WRIST_NEED / hand_cap <= 0.40,
      f"hand gear {hand_cap:.2f} N m; need {WRIST_NEED/hand_cap:.1%}")
check("face against 3 to 5 circular pitches", FACE / (math.pi*MOD) <= 5.0,
      f"{FACE/(math.pi*MOD):.1f} pitches")
def tooth_force(t_hand):
    return t_hand * 1000 / (d_h / 2) / math.cos(PRESSURE)
F_need, F_lim = tooth_force(WRIST_NEED), tooth_force(hand_cap)
print(f"      tooth force {F_need:.0f} N at need, {F_lim:.0f} N at the limit")

# --- hand shaft bearings
W = (HAND_KG + PAYLOAD_KG) * 9.81
m1, m2, mg = sum(brg1)/2, sum(brg2)/2, sum(gear)/2
check("gear between its bearings", m1 < mg < m2, f"{m1:.1f} < {mg:.1f} < {m2:.1f} mm")
span = m2 - m1
hand1 = W * (HAND_ARM + m2) / span
hand2 = W * (HAND_ARM + m1) / span
def worst(F):
    return max(hand1 + F * (m2 - mg) / span, hand2 + F * (mg - m1) / span)
w_need, w_lim = worst(F_need), worst(F_lim)
check("6802s, hand and teeth the same way", w_need <= BRG_STATIC_N * BRG_RULE,
      f"{w_need:.0f} N at need ({w_need/BRG_STATIC_N:.1%}), {w_lim:.0f} N at limit")
LIP_ARM, AXIAL_N = 0.75, 50.0   # mm root to race middle; N, a sharp pull on the hand (my figure)
lip_len = math.pi * (BRG_OD - 1.5)
s_lip = 6 * (AXIAL_N / lip_len) * LIP_ARM / LIP**2
check("lip under lower 6802 in bending", s_lip <= PRINT_ALLOW, f"{s_lip:.1f} MPa at {AXIAL_N:.0f} N")

# --- servo stub: lower 686 in the 6802's plate, upper 626 in the bridge
s_m1, s_m2 = sum(brg1)/2, sum(stub2)/2
s_span = s_m2 - s_m1
check("pinion between the stub's bearings", s_m1 < mg < s_m2,
      f"{s_m1:.1f} < {mg:.1f} < {s_m2:.1f} mm, span {s_span:.1f}")
z_pin = sum(pins) / 2
h = z_pin - s_m2                       # pins' load stands this far past the upper bearing
F_dog = WRIST_NEED / ratio * 1000 / (2 * DOG_R)
def stub_loads(Ft, Fd):
    # teeth between the bearings; Fd = net side force of the pins, overhung by h.
    # both taken the same way, the worse case.
    lo = Ft * (s_m2 - mg) / s_span + Fd * h / s_span
    hi = Ft * (mg - s_m1) / s_span + Fd * (s_span + h) / s_span
    return lo, hi
lim_dog = hand_cap / ratio * 1000 / (2 * DOG_R)
for name, Fd_need, Fd_lim in (("both pins bear (a couple)", 0.0, 0.0),
                              ("one pin bears alone", 2 * F_dog, 2 * lim_dog)):
    lo, hi = stub_loads(F_need, Fd_need)
    llo, lhi = stub_loads(F_lim, Fd_lim)
    n = max(lo / STUB_BRG_STATIC, hi / UP_BRG_STATIC)
    l = max(llo / STUB_BRG_STATIC, lhi / UP_BRG_STATIC)
    check(f"stub bearings, {name}", n <= BRG_RULE and l <= SHOCK_RULE,
          f"lower 686 {lo:.0f} N, upper 626 {hi:.0f} N at need ({n:.1%} worst); "
          f"{llo:.0f} / {lhi:.0f} N at limit ({l:.1%})")
print(f"      dog pins {h:.1f} mm above the upper bearing's middle (v9: 2.5 to 27); "
      f"{F_dog:.0f} N a pin at need as a couple, {2*F_dog:.0f} N if one bears alone")
a, b = mg - s_m1, s_m2 - mg
M_stub = F_lim * a * b / s_span
M_over = 2 * lim_dog * h
s_stub = max(M_stub, M_over) * 32 / (math.pi * STUB_D**3)
check("6 mm steel stub bending at limit", s_stub <= 100, f"{s_stub:.0f} MPa")
I_stub = math.pi * STUB_D**4 / 64
defl = F_lim * a**2 * b**2 / (3 * STEEL_E * I_stub * s_span)
check("stub bends at the pinion, at limit", defl <= 0.02,
      f"{defl*1000:.1f} um (0.1 mm of centre change adds 0.073 mm backlash)")
_, hi_lim = stub_loads(F_lim, 2 * lim_dog)
p_bridge = hi_lim / (UP_BRG_OD * UP_BRG_W)
check("626 on the printed bridge, at limit", p_bridge <= PRINT_ALLOW, f"{p_bridge:.1f} MPa")
arm = PIN_GAP + DOG_COLLAR / 2
s_pin = 2 * lim_dog * arm * 32 / (math.pi * DOG_PIN**3)
check("one shoulder screw alone, bending at limit", s_pin <= 100, f"{s_pin:.0f} MPa at {arm:.1f} mm")
p_slot = 2 * F_dog / (DOG_PIN * DOG_COLLAR)
check("shoulder on steel collar slot, at need", p_slot <= 50, f"{p_slot:.1f} MPa")
print("[open] whether the STS3215 horn's 4 holes are tapped M3 or plain: to read or measure.")
print("[open] the bridge's place in plan: it stands at the S's height, 24 mm ahead of the hand's "
      "axis, and must clear both idlers and their bosses. Forearm layout v5 places them.")
print("[open] the bridge and the lower plate must hold the stub's two seats in one line: "
      "both are printed in one part with the servo cradle, or doweled to it.")

# --- dog: shoulder screws in slots
reach = max(C + DOG_R + DOG_PIN/2, C + UP_BRG_OD/2 + 1.5)   # pins, or the 626 seat's wall
check("dog pins and 626 seat clear of front cover", min(DOG_AHEAD) - reach >= WALL_CLEAR,
      f"reach {reach:.1f}, wall {min(DOG_AHEAD)}-{max(DOG_AHEAD)} mm")
backlash = 2 * 0.1 * math.tan(PRESSURE)          # centres 0.1 mm wide
play_max = (1.0 - math.degrees(backlash / (d_h/2))) * ratio * math.radians(1) * DOG_R / 2
play = math.degrees(2 * DOG_PLAY / DOG_R) / ratio + math.degrees(backlash / (d_h/2))
check("play at the hand, both ways", play <= 1.0,
      f"{play:.2f} deg; most play each side for 1.0 deg {play_max:.3f} mm, planned {DOG_PLAY}")

# --- cross pin, hand gear to tube
r_pin = TUBE_OD / 2
F_pin = hand_cap * 1000 / (2 * r_pin)
check("pin shear at limit", F_pin / (math.pi*PIN_D**2/4) <= 100, f"{F_pin/(math.pi*PIN_D**2/4):.0f} MPa")
check("pin on tube wall", F_pin/(PIN_D*TUBE_T) <= TUBE_YIELD/2, f"{F_pin/(PIN_D*TUBE_T):.0f} MPa")
check("pin on printed hub", F_pin/(PIN_D*(HUB_OD-TUBE_OD)/2) <= PRINT_ALLOW,
      f"{F_pin/(PIN_D*(HUB_OD-TUBE_OD)/2):.1f} MPa")

# --- tube
I = math.pi * (TUBE_OD**4 - TUBE_ID**4) / 64
r_m = (TUBE_OD + TUBE_ID) / 4
I_net = I - 2 * PIN_D * TUBE_T * r_m**2
M_b = W * (HAND_ARM + m1)
s_b = M_b * (TUBE_OD/2) / I_net
t_s = hand_cap * 1000 * (TUBE_OD/2) / (2 * I)
vm = math.hypot(s_b, math.sqrt(3)*t_s)
check("tube bending + twist, holed", vm <= TUBE_ALLOW, f"von Mises {vm:.1f} MPa")

# --- shell, closed box
bo, ho, t = 55.0, 47.0, 2.5
bi, hi = bo - 2*t, ho - 2*t
Ib = (bo*ho**3 - bi*hi**3) / 12
M_e = W * (ELBOW_JOINT + HAND_ARM)
check("shell bending at elbow", M_e*(ho/2)/Ib <= PRINT_ALLOW, f"{M_e*(ho/2)/Ib:.1f} MPa")
A = (bo - t) * (ho - t)
q = hand_cap * 1000 / (2 * A)
check("cover screws carry the split's shear", q * 20.0 <= 50, f"{q*20.0:.0f} N per M2 screw")
G_PRINT = 3000.0 / (2 * (1 + 0.35))
L_TWIST = ELBOW_JOINT - sum(servo) / 2
perim = 2 * ((bo - t) + (ho - t))
J_closed = 4 * A**2 * t / perim
th_closed = math.degrees(WRIST_NEED * 1000 * L_TWIST / (G_PRINT * J_closed))
check("closed shell twist", th_closed <= 0.5, f"{th_closed:.3f} deg at need")

# --- S of the thumb lines: two 90 deg turns on 694ZZ idlers
LINE_OFF = 18.3                 # spool line out from the axis (spool v4)
check("S fits the turn room", S_HIGH + 0.5 <= TURN_GAP + 1e-9,
      f"{S_HIGH:.1f} mm high, room {TURN_GAP:.1f}")
f_stall, f_need = math.sqrt(2) * T_STALL, math.sqrt(2) * T_NEED
check("694ZZ idler at stall", f_stall <= IDLER_STATIC * BRG_RULE,
      f"{f_stall:.0f} N, {f_stall/IDLER_STATIC:.1%} of {IDLER_STATIC:.0f} N")
check("694ZZ idler at need", f_need <= IDLER_STATIC * BRG_RULE,
      f"{f_need:.0f} N, {f_need/IDLER_STATIC:.1%}")
M_ax = f_stall * AXLE_SPAN / 4
s_ax = 32 * M_ax / (math.pi * AXLE_D**3)
check("4 mm steel axle, ends held, at stall", s_ax <= 100, f"{s_ax:.0f} MPa over {AXLE_SPAN:.1f} mm")
p_boss = (f_stall / 2) / (AXLE_D * BOSS_LEN)
check("axle on printed boss at stall", p_boss <= PRINT_ALLOW, f"{p_boss:.1f} MPa each end")
out_hi = LINE_OFF + LINE_D/2 + 0.4
check("upper idler's flange inside the side wall", out_hi + (FLANGE_OD-IDLER_OD)/2 <= half - WALL_CLEAR,
      f"reaches {out_hi + (FLANGE_OD-IDLER_OD)/2:.1f} of {half:.1f} mm")
print(f"      upper idler about {out_hi-IDLER_OD:.1f}-{out_hi:.1f} mm out, below the servo; "
      f"each idler {IDLER_W + 2*FLANGE_T:.1f} mm wide with flanges, {IDLER_W+2*FLANGE_T+2*BOSS_LEN:.1f} with bosses")
print(f"[next] each idler must pass {math.sqrt(0.147/0.180):.1%}; "
      "the pulley row of my friction rig measures it.")

# --- elbow plate, standing on the RS00 output face
PLATE_T, PLATE_W = 8.0, 47.0
PLATE_FROM = top + 1.0
check("plate starts above the thumb pair", PLATE_FROM < 126.5,
      f"from {PLATE_FROM:.1f} mm; motor's round side from 126.5")
s_out = 6 * M_e / (PLATE_W * PLATE_T**2)
s_in = 6 * M_e / (PLATE_T * PLATE_W**2)
check("standing plate, load along elbow axis", s_out <= PRINT_ALLOW, f"{s_out:.1f} MPa")
check("standing plate, load in its plane", s_in <= PRINT_ALLOW, f"{s_in:.1f} MPa")
print("[open] the plate stands 25.5 to 33.5 mm from the arm's line, 6.5 mm proud of the "
      "skin, and runs 19 mm past the front skin. How it joins the shell is still open.")
M3_PROOF = 0.6 * 600 * 5.03
WASHER_OD, HOLE = 9.0, 3.4      # DIN 9021 large M3 washer
w_area = math.pi / 4 * (WASHER_OD**2 - HOLE**2)
CLAMP_N, K = 300.0, 0.2         # tighten to this; usual nut factor, not measured
for n, dia in ((6, 21.0), (4, 38.0)):
    r_s = dia / 2
    Ft = M_e * r_s / (n * r_s**2 / 2)
    Fs = M_e / (n * r_s) + W / n
    check(f"{n} x M3 on {dia:.0f} mm", Ft + CLAMP_N <= M3_PROOF and Fs <= 0.2 * CLAMP_N + 50,
          f"tension {Ft:.0f} N + clamp {CLAMP_N:.0f}; shear {Fs:.0f} N")
    p_w = (CLAMP_N + Ft) / w_area
    check(f"washer, {n} screws", p_w <= PRINT_ALLOW, f"{p_w:.1f} MPa under {WASHER_OD:.0f} mm")

print(f"\nhollow wrist fits: {ok}")
