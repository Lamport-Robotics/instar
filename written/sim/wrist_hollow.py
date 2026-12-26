"""Hollow wrist layout, version 8.

Why: lines that cross the wrist off its axis grow with the wrist angle and
rub on the wrist servo. The hand sits on a hollow shaft on the forearm's
line, driven from the wrist servo through a gear pair; both thumb lines and
the four finger servo cables pass through the bore.

Version 8 answers the review of version 7:
1. The gears fill the forearm's depth (hand gear tips 15.0 of 15.1 mm
   behind, pinion tips 35.0 of 35.3 ahead). I first planned to swing the
   line between the gear centres 15 deg across the arm. Checked here against
   the corner cuts of my drawing (7.6 mm in depth, 6.7 across, as measured
   at the pair's heights), the servo's far front corner then stands in the
   cut (1.15 on a scale where over 1 is inside the cut). So the line stays
   in depth and each cover gets a 1 mm pocket over the gear it faces, at
   the gears' heights only. ASSUMED: the cuts are the same at the servo's
   heights; the review measured them higher up.
2. The S of the finger lines now counts its idlers: two 90 deg turns on
   7.6 mm idlers that run on bearings, the line straight across between
   them. 15.2 mm with the line taken on the sleeve's own radius, plus 0.5
   of air: the turn room grows from 14.5 to 15.7 mm.
3. The dog is two opposite pins, both bearing, so the servo passes a pure
   couple and puts no side load on the stub or its own output. They sit
   8 mm out, not 10: at 10 the turning pins reach the front cover.
   Play 0.05 mm each side; both sides and the teeth's backlash are counted.
4. The elbow plate stands along the RS00's output face, 25.5 mm to one side
   of the arm's line, not across the arm's end. It leaves the stack. Both
   load cases are checked, and the washer check counts the screw's clamp.
5. Small: the 1 mm lip under the lower 6802 is checked in bending; the
   pinion's hub is not in the stack, so its room is printed and left OPEN.

Figures and where they come from (pages listed in my journal):
- 6802-2RS 15 x 24 x 5, static 283 lbf (bearingsdirect). 686ZZ 6 x 13 x 5,
  static 440 N (kugellager-express). MISUMI GEFB1.0-20, S45C, face 5-15,
  bore 6-12; hub and price not read: OPEN.
- Tube 15 x 13 mm 6063 (Uxcell); 6063-T5 yield 145 MPa (Powertec).
- STS3215 round its shaft 10.2 / 35.0 / 12.4 mm, 35.0 along, 2.94 N m.
- Forearm inside to 123.2 mm, 45.7 to 47.4 wide at the servo; depth inside
  15.1 behind and 35.0 ahead at the servo, 15.1-15.3 and 35.3-36.2 at the
  gears (Lamport's sections of my drawing).
- RS00: middle 155 mm above the wrist, output face 25.5 mm to one side,
  round side to 126.5 mm, M3 holes 5 mm deep, 6 x M3 on 21, 4 x M3 on 38
  (RS00 manual page 7; drawing).
- Printed modulus 3.0 GPa; Poisson 0.35 usual for nylon, not measured.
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
BRG_RULE = 0.25                 # my rule: a quarter of static rating, at need
STUB_D, STUB_BRG_OD, STUB_BRG_W, STUB_BRG_STATIC = 6.0, 13.0, 5.0, 440.0  # 686ZZ
PRINT_ALLOW = 10.0              # MPa, my line for printed walls
WALL_CLEAR = 1.0                # mm, my line between a turning gear and a wall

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
INNER_W_AT_SERVO = 45.7
CHEEK = 3.5
COVER_BEHIND, COVER_AHEAD = 15.1, 35.0          # inside, at the servo
GEAR_BEHIND = (15.1, 15.3)                      # inside, at the gears' heights
GEAR_AHEAD = (35.3, 36.2)
COVER_T = 2.5
POCKET = 1.0                    # v8: pocket in each cover over its gear
CUT_DEPTH, CUT_ACROSS = 7.6, 6.7                # corner cuts, measured at the pair
WRIST_NEED = 0.7
HAND_KG, PAYLOAD_KG, HAND_ARM = 0.5, 1.0, 90.0

# --- stack, mm above the wrist joint
LIP, GAP = 1.0, 1.0
SLEEVE_OD = 7.6                 # idler: printed sleeve on a small bearing
LINE_ON_R = SLEEVE_OD / 2       # line taken on the sleeve's own radius (the larger sum)
S_HIGH = 2 * LINE_ON_R + SLEEVE_OD   # two 90 deg turns, straight across between
TURN_GAP = S_HIGH + 0.5         # v8: 15.7, was 14.5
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
for n, (a, b) in (("6802 + 686", brg1), ("pin hub", hub), ("gears", gear),
                  ("6802 + 686", brg2), ("S + dog", turn),
                  ("wrist servo", servo), ("thumb pair", pair)):
    print(f"      {n:12s} {a:6.1f} to {b:6.1f} mm")
check("stack under measured section", top <= SECTION_TOP,
      f"top {top:.1f}, section to {SECTION_TOP} ({SECTION_TOP-top:.1f} spare)")
print(f"[next] forearm layout v4 takes servo {servo[0]:.1f}-{servo[1]:.1f}, "
      f"pair {pair[0]:.1f}-{pair[1]:.1f} (v3 had 49.7-84.7 and 88.7-112.0)")

# --- bore
a_bore = math.pi * BORE**2 / 4
a_in = N_LINES * math.pi * LINE_D**2 / 4 + N_CABLES * CABLE_W * CABLE_T
check("bore fill", a_in / a_bore < 0.35, f"{BORE} mm bore, {a_in/a_bore:.1%} full")

# --- gears and servo in the section
d_h, d_s = MOD * Z_HAND, MOD * Z_SERVO
C = (d_h + d_s) / 2
ratio = Z_HAND / Z_SERVO
check("servo behind", SERVO_FRONT - C <= COVER_BEHIND, f"{SERVO_FRONT-C:.1f} of {COVER_BEHIND} mm")
check("servo ahead", C + SERVO_BACK <= COVER_AHEAD, f"{C+SERVO_BACK:.1f} of {COVER_AHEAD} mm")
half = INNER_W_AT_SERVO / 2
def in_cut(across, depth_out, inside):
    # over 1 means the point stands in the corner cut
    return (across - (half - CUT_ACROSS)) / CUT_ACROSS + (depth_out - (inside - CUT_DEPTH)) / CUT_DEPTH
fc = in_cut(SERVO_FLANK, C + SERVO_BACK, COVER_AHEAD)
bc = in_cut(SERVO_FLANK, SERVO_FRONT - C, COVER_BEHIND)
check("servo corners clear the corner cuts", max(fc, bc) < 1.0,
      f"front {fc:.2f}, back {bc:.2f} (1 = on the cut)")
sw = math.radians(15)           # the plan I dropped, kept as a printed reason
fc15 = in_cut(C*math.sin(sw) + SERVO_FLANK, C*math.cos(sw) + SERVO_BACK, COVER_AHEAD)
print(f"[note] gears swung 15 deg across: servo's far front corner at {fc15:.2f}, in the cut; dropped")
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
check("wall between 6802 and 686 seats", web >= 3.0, f"{web:.1f} mm")
check("pin hub clear of servo stub", C - HUB_OD/2 - STUB_D/2 >= 2.0, f"{C - HUB_OD/2 - STUB_D/2:.1f} mm")
check("face within maker's range", FACE <= FACE_MAX, f"{FACE} mm")
below = gear[0] - brg1[1] - GAP
above = brg2[0] - gear[1]
print(f"[open] pinion hub: room {below:.1f} mm below its teeth and {above:.1f} above. "
      "Read whether the MISUMI GEFB has a hub and how long; a hub over "
      f"{below:.1f} mm does not fit, and the KHK KSG's 10 mm would not.")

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
LIP_ARM = 0.75                  # mm, root of the lip to the middle of the race's face
AXIAL_N = 50.0                  # N, a sharp pull on the hand; my figure
lip_len = math.pi * (BRG_OD - 1.5)
s_lip = 6 * (AXIAL_N / lip_len) * LIP_ARM / LIP**2
check("lip under lower 6802 in bending", s_lip <= PRINT_ALLOW, f"{s_lip:.1f} MPa at {AXIAL_N:.0f} N")

# --- servo stub: teeth only, since the dog passes a couple
s1 = F_need * (m2 - mg) / span; s2 = F_need * (mg - m1) / span
l1 = F_lim * (m2 - mg) / span; l2 = F_lim * (mg - m1) / span
check("686s on the servo stub", max(s1, s2) <= STUB_BRG_STATIC * BRG_RULE,
      f"{max(s1,s2):.0f} N at need ({max(s1,s2)/STUB_BRG_STATIC:.1%}), {max(l1,l2):.0f} at limit")
M_stub = F_lim * (mg - m1) * (m2 - mg) / span
s_stub = M_stub * 32 / (math.pi * STUB_D**3)
check("6 mm steel stub bending at limit", s_stub <= 100, f"{s_stub:.0f} MPa")

# --- dog: two opposite pins, both bearing
DOG_R, DOG_PLAY, DOG_PIN = 8.0, 0.05, 3.0
reach = C + DOG_R + DOG_PIN/2
check("dog pins turn clear of front cover", COVER_AHEAD - reach >= WALL_CLEAR,
      f"reach {reach:.1f} of {COVER_AHEAD} mm")
LINE_DEPTH_MAX = 4.6            # forearm v3 review: lines 1.0 and 4.6 ahead
lines_near = LINE_DEPTH_MAX + SLEEVE_OD/2
check("dog clear of lines and idlers", C - DOG_R - DOG_PIN/2 - lines_near >= 2.0,
      f"{C - DOG_R - DOG_PIN/2 - lines_near:.1f} mm")
F_dog = WRIST_NEED / ratio * 1000 / (2 * DOG_R)
print(f"      dog: {F_dog:.0f} N on each pin at need, as a couple")
backlash = 2 * 0.1 * math.tan(PRESSURE)          # centres 0.1 mm wide
play = math.degrees(2 * DOG_PLAY / DOG_R) / ratio + math.degrees(backlash / (d_h/2))
check("play at the hand, both ways", play <= 1.0,
      f"dog {math.degrees(2*DOG_PLAY/DOG_R)/ratio:.2f} + teeth {math.degrees(backlash/(d_h/2)):.2f} = {play:.2f} deg")
print("[open] STS3215 horn size not read: the dog is a disc on the horn, "
      f"{2*(DOG_R+DOG_PIN):.0f} mm across. Both pins bear only if made within 0.05 mm.")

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
PITCH = 20.0
check("cover screws carry the split's shear", q * PITCH <= 50, f"{q*PITCH:.0f} N per M2 screw")
G_PRINT = 3000.0 / (2 * (1 + 0.35))
L_TWIST = ELBOW_JOINT - sum(servo) / 2
perim = 2 * ((bo - t) + (ho - t))
J_closed = 4 * A**2 * t / perim
th_closed = math.degrees(WRIST_NEED * 1000 * L_TWIST / (G_PRINT * J_closed))
check("closed shell twist", th_closed <= 0.5, f"{th_closed:.3f} deg at need")

# --- S-turn of the finger lines: two 90 deg turns on idlers
LINE_OFF = 18.3                 # spool line out from the axis (spool v4)
run = LINE_OFF - 2 * LINE_ON_R
check("S fits the turn room", S_HIGH + 0.5 <= TURN_GAP + 1e-9,
      f"{S_HIGH:.1f} mm high with idlers, room {TURN_GAP:.1f}; straight run across {run:.1f} mm")
T1_AT_DRUM, T1_NEED = 0.180, 0.147
print(f"[next] each idler on its bearing must pass {math.sqrt(T1_NEED/T1_AT_DRUM):.1%}; "
      "the pulley row of my friction rig measures it.")
print("[note] with the servo where it is, the upper idler stands 11.3-18.9 mm out, "
      "beside the servo's flank and cheek, so it stays below the servo.")

# --- elbow plate, standing on the RS00 output face
PLATE_T, PLATE_W = 8.0, 47.0
PLATE_FROM = top + 1.0
check("plate starts above the thumb pair", PLATE_FROM < 126.5,
      f"from {PLATE_FROM:.1f} mm; motor's round side from 126.5")
s_out = 6 * M_e / (PLATE_W * PLATE_T**2)        # load along the elbow axis
s_in = 6 * M_e / (PLATE_T * PLATE_W**2)         # forearm level, load in the plate's plane
check("standing plate, load along elbow axis", s_out <= PRINT_ALLOW,
      f"{s_out:.1f} MPa ({PLATE_T:.0f} mm; 5 mm would give {6*M_e/(PLATE_W*25):.1f})")
check("standing plate, load in its plane", s_in <= PRINT_ALLOW, f"{s_in:.1f} MPa")
print(f"[open] {PLATE_T:.0f} mm of plate inside the face at 25.5 mm out: "
      "section at 114-180 mm not measured.")
M3_PROOF = 0.6 * 600 * 5.03
WASHER_OD, HOLE = 9.0, 3.4      # DIN 9021 large M3 washer
w_area = math.pi / 4 * (WASHER_OD**2 - HOLE**2)
CLAMP_N = 300.0                 # tighten to this, not to the 453 N the screw allows
K = 0.2                         # usual nut factor, not measured
for n, dia in ((6, 21.0), (4, 38.0)):
    r_s = dia / 2
    Ft = M_e * r_s / (n * r_s**2 / 2)
    Fs = M_e / (n * r_s) + W / n
    check(f"{n} x M3 on {dia:.0f} mm", Ft + CLAMP_N <= M3_PROOF and Fs <= 0.2 * CLAMP_N + 50,
          f"tension {Ft:.0f} N + clamp {CLAMP_N:.0f}; shear {Fs:.0f} N (friction holds {0.2*CLAMP_N:.0f})")
    p_w = (CLAMP_N + Ft) / w_area
    check(f"washer, {n} screws", p_w <= PRINT_ALLOW, f"{p_w:.1f} MPa under {WASHER_OD:.0f} mm")
print(f"      tighten M3 to {K*CLAMP_N*3/1000:.2f} N m for {CLAMP_N:.0f} N (K {K}, not measured); "
      "M3 x 13 through 8 + 0.8 washer leaves 4.2 mm of thread in 5 mm holes")

print(f"\nhollow wrist fits: {ok}")
