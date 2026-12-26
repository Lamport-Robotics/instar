"""Hollow wrist layout, version 7.

Why: lines that cross the wrist off its axis grow with the wrist angle and
rub on the wrist servo. The hand sits on a hollow shaft on the forearm's
line, driven from the wrist servo through a gear pair; both thumb lines and
the four finger servo cables pass through the bore, where a line does not
grow when the wrist turns.

Version 7 answers the review of version 2, point by point:
- Gear outside the bearings, upper bearing 1.96 x tooth force: already
  answered since version 3. The gear sits between the two 6802s and the
  bearing sum is taken from their own middles with hand and teeth pulling
  the same way.
- Servo output overhung: already answered. The pinion rides a 6 mm steel
  stub in two 686ZZ and the servo turns it through a dog, torque only.
- Face 19 mm = 6 pitches, and 18 mm at 40.4 %: already answered. Face is
  15 mm, 4.8 pitches, checked against the 3 to 5 rule.
- Printed shaft tube at 7.0 MPa: already answered. The shaft is a 15 x 13
  aluminium tube, checked holed, bending and twist together.
- Which joint comes apart, and what holds the shaft along its axis: NEW
  checks. The hand's socket on the tube's lower end comes apart; the shaft
  is held both ways by the two bearings.
- Open shell twists 3 deg: NEW check. The forearm must be a closed box;
  the cover is screwed along both edges of its split.
- Elbow end: NEW check of the screws into the RS00 and the washers.
- Flank 10.5 to 11.3 mm: the file takes 45.7 mm, the narrow end, and takes
  a 3.5 mm cheek off it, leaving 7.0 mm. That is the safe side.
Also: KHK KSG1-20 (ground SCM440, 10 mm face, bore 6) was weighed as the
pinion and declined; the printed gear facing it would carry over my 40 %.

Version 6 took the turn room from my forearm layout, version 3: an S of two
64 degree turns on 3 mm idlers, 14.5 mm of room, servo at 49.7 to 84.7 mm,
thumb pair at 88.7 to 112.0 mm, elbow plate leaving my 10.0 mm.
Version 5 settled the pinion: 20 : 28, module 1, 15 mm face, MISUMI GEFB
S45C on a 6 mm stub in two 686ZZ.

Figures and where they come from:
- 6802-2RS, 15 x 24 x 5 mm, static 283 lbf, $11.99: bearingsdirect.com.
- 686ZZ, 6 x 13 x 5 mm, static 440 N, dynamic 1120 N, 3 g:
  kugellager-express.de (miniature-deep-groove-ball-bearing-686-ZZ-6x13x5-mm).
- MISUMI GEFB1.0-20: 20 teeth module 1, face 5-15 mm, bore 6-12 mm, S45C:
  misumi-ec.com/vona2/detail/110300428950. Price not read: OPEN.
- KHK KSG1-20: module 1, 20 T, SCM440, face 10, bore 6, hub 15 x 10,
  bending 10.3 N m, surface 5.48 N m, 34 g; KSG1-20J6 adds an M4 set screw.
  catalog.khkgears.us (ground-spur-gears-ksg). Price shown by a script my
  reader does not run: unknown.
- KHK SS1-16 (S45C, 16 T, face 10): surface durability 0.2 N m, khkgears.us.
- Tube 15 x 13 mm, 6063, $9.99 for 400 mm (Uxcell, walmart.com); temper not
  on the page. 6063-T5 yield 145 MPa (Powertec materials table).
- STS3215 body round its shaft 10.2 / 35.0 / 12.4 mm, 35.0 along, boss
  1.2 mm (my drawn body); 2.94 N m peak (RobotShop page in my body list).
- Forearm inside measured to 123.2 mm, 45.7 to 47.4 mm wide where the servo
  stands (Lamport's sections); elbow motor from 130 mm (body_numbers).
- RS00 output: M3 holes 5 mm deep; 6 x M3 on 21 mm and 4 x M3 on 38 mm
  (RobStride RS00 manual, page 7). Which pattern meets the plate: measure.
- Printed modulus 3.0 GPa (my gear note); Poisson 0.35 is a usual figure
  for nylon, not measured.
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

TUBE_OD, TUBE_ID = 15.0, 13.0
TUBE_T = (TUBE_OD - TUBE_ID) / 2
TUBE_YIELD = 145.0              # 6063-T5; THIS tube's temper not known
TUBE_ALLOW = 40.0               # MPa, my line, under a quarter of that yield
BORE = TUBE_ID

LINE_D, N_LINES = 0.45, 2       # 65 lb Spectra, NOT measured
CABLE_W, CABLE_T, N_CABLES = 3.0, 1.0, 4   # NOT measured

MOD, Z_HAND, Z_SERVO, FACE = 1.0, 28, 20, 15.0
FACE_MAX = 15.0                 # MISUMI GEFB1.0-20 offers 5 to 15 mm
PRESSURE = math.radians(20)
SIGMA_ALLOW = 25.0              # MPa for printed teeth, a choice; coupon decides
LEWIS_Y = {20: 0.320, 28: 0.352}   # textbook Lewis form factors, 20 deg full depth

PIN_D = 3.0                     # steel cross pins
HUB_OD, HUB_LEN = 27.0, 6.0     # printed collar on the hand gear, holds the pin

SERVO_PEAK = 2.94
SERVO_BACK, SERVO_FRONT, SERVO_FLANK = 10.2, 35.0, 12.4
SERVO_ALONG, BOSS = 35.0, 1.2
INNER_W_AT_SERVO = 45.7
CHEEK = 3.5
COVER_BEHIND, COVER_AHEAD = 15.1, 35.0
WRIST_NEED = 0.7
HAND_KG, PAYLOAD_KG, HAND_ARM = 0.5, 1.0, 90.0   # mm below the wrist joint

# --- stack, mm above the wrist joint
LIP, GAP = 1.0, 1.0
TURN_GAP = 14.5                 # v6: S-turn of the thumb lines needs 14.5 (forearm v3)
PLUG_END, PAIR_ALONG, PAIR_GAP = 3.0, 23.3, 1.0
SECTION_TOP, ELBOW_FLOOR = 123.2, 130.0
ELBOW_JOINT = 155.0
PLATE = 8.0                     # printed plate to the elbow motor
PLATE_GAP_MIN = 10.0            # my line: room between plate and elbow motor

z = LIP
brg1 = (z, z + BRG_W); z = brg1[1] + GAP
hub = (z, z + HUB_LEN); z = hub[1]
gear = (z, z + FACE); z = gear[1] + GAP
brg2 = (z, z + BRG_W); z = brg2[1]
turn = (z, z + TURN_GAP); z = turn[1]
servo = (z + BOSS, z + BOSS + SERVO_ALONG); z = servo[1] + PLUG_END
pair = (z + PAIR_GAP, z + PAIR_GAP + PAIR_ALONG); top = pair[1]
for n, (a, b) in (("6802 + 686", brg1), ("pin hub", hub), ("gears", gear),
                  ("6802 + 686", brg2), ("turn + dog", turn),
                  ("wrist servo", servo), ("thumb pair", pair)):
    print(f"      {n:12s} {a:6.1f} to {b:6.1f} mm")
check("stack under measured section", top <= SECTION_TOP,
      f"top {top:.1f}, section to {SECTION_TOP} ({SECTION_TOP-top:.1f} spare)")
plate_gap = ELBOW_FLOOR - top - PLATE
check("elbow plate leaves my 10 mm", plate_gap >= PLATE_GAP_MIN - 1e-9,
      f"{PLATE} mm plate leaves {plate_gap:.1f} mm before the motor")
check("matches forearm layout v3", abs(servo[0]-49.7) < 0.05 and abs(pair[1]-112.0) < 0.05,
      f"servo from {servo[0]:.1f}, pair to {pair[1]:.1f} (v3: 49.7, 112.0)")

# --- bore
a_bore = math.pi * BORE**2 / 4
a_in = N_LINES * math.pi * LINE_D**2 / 4 + N_CABLES * CABLE_W * CABLE_T
check("bore fill", a_in / a_bore < 0.35, f"{BORE} mm bore, {a_in/a_bore:.1%} full")

# --- gears across the arm
d_h, d_s = MOD * Z_HAND, MOD * Z_SERVO
C = (d_h + d_s) / 2
ratio = Z_HAND / Z_SERVO
check("servo behind", SERVO_FRONT - C <= COVER_BEHIND, f"{SERVO_FRONT-C:.1f} mm")
check("servo ahead", C + SERVO_BACK <= COVER_AHEAD,
      f"{C+SERVO_BACK:.1f} mm of {COVER_AHEAD} (30 teeth would be {C+1+SERVO_BACK:.1f})")
flank = INNER_W_AT_SERVO / 2 - SERVO_FLANK - CHEEK
check("channel beside servo", flank >= 5.0,
      f"{flank:.1f} mm each flank after a {CHEEK} mm cheek (narrow end of 45.7-47.4)")
web = C - BRG_OD / 2 - STUB_BRG_OD / 2
check("wall between 6802 and 686 seats", web >= 3.0, f"{web:.1f} mm")
check("pin hub clear of servo stub", C - HUB_OD/2 - STUB_D/2 >= 2.0,
      f"{C - HUB_OD/2 - STUB_D/2:.1f} mm")
check("hand gear inside the forearm", d_h/2 + MOD <= INNER_W_AT_SERVO/2 - 2.5,
      f"tips at {d_h/2+MOD:.1f} mm from the axis")
check("face within maker's range", FACE <= FACE_MAX, f"{FACE} mm")

# --- teeth: the printed 28 tooth hand gear is the weak member
hand_teeth = SIGMA_ALLOW * FACE * MOD * LEWIS_Y[Z_HAND] * d_h / 2000
hand_cap = min(hand_teeth, SERVO_PEAK * ratio)
cap = hand_cap / ratio
check("margin under tooth limit", WRIST_NEED / hand_cap <= 0.40,
      f"hand gear {hand_cap:.2f} N m, servo held to {cap:.2f}; need {WRIST_NEED/hand_cap:.1%}")
for f in (13, 14, 15):
    hc = min(SIGMA_ALLOW*f*MOD*LEWIS_Y[Z_HAND]*d_h/2000, SERVO_PEAK*ratio)
    print(f"      face {f} mm: need {WRIST_NEED/hc:.1%} of {hc:.2f} N m")
print(f"      servo gives {WRIST_NEED/ratio:.2f} N m at need, {WRIST_NEED/ratio/SERVO_PEAK:.0%} of its peak")
check("face against 3 to 5 circular pitches", FACE / (math.pi*MOD) <= 5.0,
      f"{FACE/(math.pi*MOD):.1f} pitches")
print("[open] steel pinion surface: KHK rates an unhardened S45C 16 T, 10 mm face at "
      "0.2 N m surface durability, steel on steel, long running. Mine meets a printed "
      "gear, turns little and holds still most of the time, so that figure is not mine; "
      "the gear coupon must show the pinion's teeth leave no mark.")
def tooth_force(t_hand):
    return t_hand * 1000 / (d_h / 2) / math.cos(PRESSURE)
F_need, F_lim = tooth_force(WRIST_NEED), tooth_force(hand_cap)
print(f"      tooth force {F_need:.0f} N at need, {F_lim:.0f} N at the limit")

# --- hand shaft bearings, from their own middles; gear between them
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
      f"span {span:.1f} mm; worse bearing {w_need:.0f} N at need "
      f"({w_need/BRG_STATIC_N:.1%}), {w_lim:.0f} N at tooth limit ({w_lim/BRG_STATIC_N:.1%})")

# --- servo stub between two 686s; servo takes torque only
s1 = F_need * (m2 - mg) / span; s2 = F_need * (mg - m1) / span
l1 = F_lim * (m2 - mg) / span; l2 = F_lim * (mg - m1) / span
check("686s on the servo stub", max(s1, s2) <= STUB_BRG_STATIC * BRG_RULE,
      f"{max(s1,s2):.0f} N at need ({max(s1,s2)/STUB_BRG_STATIC:.1%}), "
      f"{max(l1,l2):.0f} N at the limit ({max(l1,l2)/STUB_BRG_STATIC:.1%})")
M_stub = F_lim * (mg - m1) * (m2 - mg) / span
s_stub = M_stub * 32 / (math.pi * STUB_D**3)
check("6 mm steel stub bending at limit", s_stub <= 100, f"{s_stub:.0f} MPa")
print("[note] the pinion is held on the stub by its own set screw on a flat, as "
      "MISUMI supplies a tapped bore (GEFB, set screw included).")
stub_reach = servo[0] - BOSS - brg2[1]
print(f"      stub reach from the upper 686 to the servo horn: {stub_reach:.1f} mm")
DOG_R, DOG_PLAY = 5.0, 0.1      # mm; pin 5 mm out from the stub axis, play each side
slack = math.degrees(DOG_PLAY / DOG_R) / ratio
check("dog slack at the hand", slack <= 1.0,
      f"{DOG_PLAY} mm play at {DOG_R} mm -> {slack:.2f} deg at the hand")

# --- cross pin, hand gear to tube
r_pin = TUBE_OD / 2
F_pin = hand_cap * 1000 / (2 * r_pin)
tau_pin = F_pin / (math.pi * PIN_D**2 / 4)
p_al = F_pin / (PIN_D * TUBE_T)
p_hub = F_pin / (PIN_D * (HUB_OD - TUBE_OD) / 2)
check("pin shear at limit", tau_pin <= 100, f"{tau_pin:.0f} MPa in the steel pin")
check("pin on tube wall at limit", p_al <= TUBE_YIELD / 2, f"{p_al:.0f} MPa")
check("pin on printed hub at limit", p_hub <= PRINT_ALLOW, f"{p_hub:.1f} MPa")

# --- tube, worst at the lower bearing, net of a pin hole if one sits there
I = math.pi * (TUBE_OD**4 - TUBE_ID**4) / 64
r_m = (TUBE_OD + TUBE_ID) / 4
I_net = I - 2 * PIN_D * TUBE_T * r_m**2
M_b = W * (HAND_ARM + m1)
s_b = M_b * (TUBE_OD/2) / I_net
t_s = hand_cap * 1000 * (TUBE_OD/2) / (2 * I)
vm = math.hypot(s_b, math.sqrt(3)*t_s)
check("tube bending + twist, holed", vm <= TUBE_ALLOW,
      f"{M_b/1000:.2f} N m -> {s_b:.1f} MPa net, twist {t_s:.1f} MPa at limit; "
      f"von Mises {vm:.1f}, {vm/TUBE_YIELD:.0%} of T5 yield before a notch factor")

# --- shell as the arm, closed
bo, ho, t = 55.0, 47.0, 2.5
bi, hi = bo - 2*t, ho - 2*t
Ib = (bo*ho**3 - bi*hi**3) / 12
M_e = W * (ELBOW_JOINT + HAND_ARM)
check("shell bending at elbow", M_e*(ho/2)/Ib <= PRINT_ALLOW,
      f"{M_e/1000:.2f} N m, {M_e*(ho/2)/Ib:.1f} MPa")
A = (bo - t) * (ho - t)
q = hand_cap * 1000 / (2 * A)
PITCH = 20.0
check("cover screws carry the split's shear", q * PITCH <= 50,
      f"shear flow {q:.2f} N/mm, {q*PITCH:.0f} N per M2 screw at {PITCH:.0f} mm")

# --- elbow plate
s_plate = 6 * M_e / (ho * PLATE**2)
check("elbow plate bending", s_plate <= PRINT_ALLOW,
      f"{PLATE} mm plate {ho} mm wide: {s_plate:.1f} MPa")

# --- thumb S-turn on idlers
T1_AT_DRUM, T1_NEED = 0.180, 0.147
print(f"[next] idlers in the turn room: each must pass "
      f"{math.sqrt(T1_NEED / T1_AT_DRUM):.1%} of the pull.")
SLEEVE_OD = 2 * 0.8 + 6.0
check("idler sleeve in turn room", SLEEVE_OD + 1.0 <= TURN_GAP,
      f"{SLEEVE_OD:.1f} mm sleeve in {TURN_GAP} mm")
LINE_OFF, TURN_DEG, IDLER_R = 18.1, 64.0, 3.0
rise = (LINE_OFF - 2*IDLER_R*(1-math.cos(math.radians(TURN_DEG)))) / math.tan(math.radians(TURN_DEG))
wrap = 2 * IDLER_R * math.sin(math.radians(TURN_DEG))
need = rise + wrap
check("S-turn fits the turn room", need <= TURN_GAP,
      f"rise {rise:.1f} + wrap {wrap:.1f} = {need:.1f} mm in {TURN_GAP} mm")

# --- v7: the shell twists as the arm; closed only if the cover carries shear
G_PRINT = 3000.0 / (2 * (1 + 0.35))      # MPa, from 3.0 GPa and Poisson 0.35
L_TWIST = ELBOW_JOINT - sum(servo) / 2   # servo middle to elbow joint
perim = 2 * ((bo - t) + (ho - t))
J_closed = 4 * A**2 * t / perim
J_open = perim * t**3 / 3
for name, J in (("closed", J_closed), ("open", J_open)):
    th = math.degrees(WRIST_NEED * 1000 * L_TWIST / (G_PRINT * J))
    th_l = math.degrees(hand_cap * 1000 * L_TWIST / (G_PRINT * J))
    print(f"      shell {name}: twist {th:.2f} deg at need, {th_l:.2f} at limit, over {L_TWIST:.0f} mm")
th_open = math.degrees(WRIST_NEED * 1000 * L_TWIST / (G_PRINT * J_open))
check("forearm must be a closed box", th_open > 1.0,
      f"open it twists {th_open:.1f} deg at need, so the cover is screwed along "
      f"both edges of the split at {PITCH:.0f} mm and carries the shear (check above)")
TWIST_MAX = 0.5                          # deg at need, my line for the wrist's own play
th_closed = math.degrees(WRIST_NEED * 1000 * L_TWIST / (G_PRINT * J_closed))
check("closed shell twist", th_closed <= TWIST_MAX, f"{th_closed:.3f} deg at need")

# --- v7: the joint that comes apart, and what holds the shaft along its axis
# The tube goes in from below through 6802, hub, gear, 6802. The hub's cross
# pin fixes it to the gear. The hand goes on the tube's lower end last, in a
# printed socket with its own 3 mm cross pin: that is the joint that comes
# apart. Hub + gear sit between the two inner races on 1 mm shims (the two
# GAPs), and each outer race sits on a shell shoulder on its outer side, so
# the shaft is held both ways along its axis by the bearings.
SOCKET_L, SOCKET_WALL = 16.0, 5.0        # mm, printed socket in the hand
M_hand = W * HAND_ARM                    # bending where the tube leaves the socket
p_sock = 6 * M_hand / (TUBE_OD * SOCKET_L**2)
check("hand socket bearing on tube", p_sock <= PRINT_ALLOW,
      f"{M_hand/1000:.2f} N m over {SOCKET_L} mm: {p_sock:.1f} MPa peak")
p_sock_pin = F_pin / (PIN_D * SOCKET_WALL)
check("hand socket pin on printed wall at limit", p_sock_pin <= PRINT_ALLOW,
      f"{F_pin:.0f} N on {SOCKET_WALL} mm wall: {p_sock_pin:.1f} MPa (4 mm would give "
      f"{F_pin/(PIN_D*4):.1f})")
AXIAL_N = 50.0                           # N, a sharp pull on the hand; my figure
ring = math.pi / 4 * (BRG_OD**2 - (BRG_OD - 3)**2)
check("axial pull on a shell shoulder", AXIAL_N / ring <= PRINT_ALLOW,
      f"{AXIAL_N:.0f} N on {ring:.0f} mm2 of outer race face: {AXIAL_N/ring:.2f} MPa")
check("axial pull on a 6802", AXIAL_N <= BRG_STATIC_N * BRG_RULE,
      f"{AXIAL_N/BRG_STATIC_N:.1%} of static rating")

# --- v7: the elbow plate's screws into the RS00 output. Hole pattern not
# measured: both patterns from the RS00 manual (page 7) are tried, worst kept.
# Bending taken about the centre; a plate that tips on its edge would load
# the far screws harder, so this is a floor and the line is far above it.
M3_PROOF = 0.6 * 600 * 5.03              # N: 8.8 proof ~600 MPa, 5.03 mm2 stress area, 60 %
worst_screw = 0.0
for n, dia in ((6, 21.0), (4, 38.0)):
    r_s = dia / 2
    sum_y2 = n * r_s**2 / 2
    Fs = M_e * r_s / sum_y2
    worst_screw = max(worst_screw, Fs)
    print(f"      {n} x M3 on {dia:.0f} mm: {Fs:.0f} N on the worst screw")
check("elbow plate screws", worst_screw <= M3_PROOF / 4,
      f"{worst_screw:.0f} N against {M3_PROOF/4:.0f} N (a quarter of 60 % of proof)")
WASHER_OD, HOLE = 7.0, 3.4
p_head = worst_screw / (math.pi / 4 * (WASHER_OD**2 - HOLE**2))
check("washer on the printed plate", p_head <= PRINT_ALLOW, f"{p_head:.1f} MPa under an M3 washer")
print("[open] plate 8 mm + washer 0.5: M3 x 13 puts 4.5 mm of thread (1.5 x d) in "
      "holes the manual gives as 5 mm deep; M3 x 14 would bottom. Measure the holes.")
print("[note] KHK KSG1-20 (ground, 10 mm face) declined: with a 10 mm face the "
      f"printed 28 tooth gear would be at "
      f"{WRIST_NEED/min(SIGMA_ALLOW*10*MOD*LEWIS_Y[Z_HAND]*d_h/2000, SERVO_PEAK*ratio):.0%} "
      "of its limit, over my 40 %.")

print(f"\nhollow wrist fits: {ok}")
