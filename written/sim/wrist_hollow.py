"""Hollow wrist layout, version 14.

The hand turns on a hollow shaft on the forearm's line, driven by the wrist
servo through a gear pair; thumb lines and finger cables pass the bore.

v14 answers the v13 review: guide pin at 35.75 ending +0.75, its 0.3 mm
chamfer counted; two short 4 x 6 mm hub dowels pressed into the tube wall,
0.5 mm into the bore, bore's middle free; dowel chamfers counted at the
Oldham disc, horn dowel sunk 0.5 mm; outer line idlers 92.3 % each; the
mirror checked here too (lower idler +x, pin from -x).

OPEN: horn holes tapped or plain; horn dowels held lengthwise by press fit
(not tried); 4 mm dowel press fit in 1 mm aluminium (coupon); collar
turned; stub 303; elbow plate join.
Nothing is printed, bought or measured.
"""
import math

ok = True
def check(name, good, text):
    global ok
    ok &= good
    print(f"[{'ok ' if good else 'BAD'}] {name}: {text}")

EPS = 1e-9
# --- parts
BRG_ID, BRG_OD, BRG_W = 15.0, 24.0, 5.0
BRG_STATIC_N = 283 * 4.448
BRG_RULE = 0.25
SHOCK_RULE = 0.50
STUB_D, STUB_BRG_OD, STUB_BRG_W, STUB_BRG_STATIC = 6.0, 13.0, 5.0, 440.0
UP_BRG_OD, UP_BRG_W, UP_BRG_STATIC = 19.0, 6.0, 201 * 4.448
STEEL_E = 200000.0
PRINT_ALLOW = 10.0
WALL_CLEAR = 1.0
CLEAR = 0.5

TUBE_OD, TUBE_ID = 15.0, 13.0
TUBE_T = (TUBE_OD - TUBE_ID) / 2
TUBE_YIELD = 145.0  # 6063-T5; THIS tube's temper not known
TUBE_ALLOW = 40.0
BORE = TUBE_ID

LINE_D, N_LINES = 0.45, 2  # NOT measured; sellers list 0.41, 0.45 is the worse case
CABLE_W, CABLE_T, N_CABLES = 3.0, 1.0, 4  # NOT measured

MOD, Z_HAND, Z_SERVO, FACE = 1.0, 28, 20, 15.0
FACE_MAX = 15.0
PRESSURE = math.radians(20)
SIGMA_ALLOW = 25.0  # MPa printed teeth; the gear coupon decides
LEWIS_Y = {20: 0.320, 28: 0.352}

# v14: two short hub dowels, one each side, not one pin through the bore
PIN_D, PIN_L = 4.0, 6.0
PIN_INTO_BORE = 0.5
CH_3 = 0.5  # ISO 2338 end chamfer, 3 mm dowel (maker's sheet, via review)
CH_4 = 0.63
HUB_OD, HUB_LEN = 27.0, 6.0

SERVO_PEAK = 2.94  # listed stall; this servo's own is NOT measured
TORQUE_REG = 440
TORQUE_LIMIT = TORQUE_REG / 1000
SERVO_LIM = SERVO_PEAK * TORQUE_LIMIT
SERVO_BACK, SERVO_FRONT, SERVO_FLANK = 10.2, 35.0, 12.4
SERVO_ALONG, BOSS = 35.0, 1.2  # BOSS: under the case, horn below it; NOT measured
INNER_W_AT_SERVO = 46.43
COVER_BEHIND, COVER_AHEAD = 15.5, 37.7
CUT_DEPTH, CUT_ACROSS = 7.6, 6.7
CHEEK = 3.5
GEAR_BEHIND = (15.1, 15.3)
GEAR_AHEAD = (35.3, 36.2)
DOG_AHEAD = (36.80, 37.10)  # front wall at the 626 seat (review v12)
INNER_W_AT_S = 44.6
COVER_T = 2.5
POCKET = 1.0
WRIST_NEED = 0.7
HAND_KG, PAYLOAD_KG, HAND_ARM = 0.5, 1.0, 90.0

# --- idlers for the S: 694ZZ, line on the bare race, one pair for each line
IDLER_OD, IDLER_ID, IDLER_W = 11.0, 4.0, 4.0
IDLER_STATIC = 79 * 4.448
FLANGE_OD, FLANGE_T = 12.4, 0.8
T_STALL, T_NEED = 47.5, 38.8
AXLE_D = 4.0
BOSS_LEN = 3.0
SIDE_GAP = 0.2
PAIR_W = 2 * IDLER_W + 3 * FLANGE_T + 2 * SIDE_GAP
AXLE_SPAN = PAIR_W + BOSS_LEN
LINE_PITCH = IDLER_W + FLANGE_T
IDLER_AHEAD = 2.8
LINE_OFF = 18.3
R_RUN = IDLER_OD / 2 + LINE_D / 2
# Line leaves the lower idler at x = 0, away from its centre: centre at +x.
UP_X, LO_X = LINE_OFF - R_RUN, +R_RUN
DZ = 2 * R_RUN
CENTRES = math.hypot(UP_X - LO_X, DZ)
S_HIGH = DZ + FLANGE_OD

# --- guide pin under the outer line (v14: lower, longer, chamfer counted)
GUIDE_D = 1.5  # steel dowel; page not yet opened
GUIDE_CH = 0.3  # ISO 2338 end chamfer on a 1.5 mm pin (review)
GUIDE_H = 35.75
GUIDE_FROM = -1
GUIDE_END_X = 0.75
EYELET_H = 0.0  # ASSUMED; the palm file must hold it
MU_LINE = 0.15

# --- Oldham disc under the servo horn: dowels, no screw heads
HORN_T = 4.5
DOG_R = 7.0
HORN_PIN_D, HORN_PIN_L = 3.0, 8.0
HORN_PIN_SINK = 0.5  # v14: under the horn's servo-side face
LOW_R = 7.0
COLLAR_PIN_D, COLLAR_PIN_L, COLLAR_PIN_IN = 4.0, 8.0, 4.5
DISC_T, DISC_D, DISC_HOLE = 4.0, 22.0, 6.2
DOG_PLAY = 0.0
FIT_PLAY_MAX = 0.02
MU = 0.3  # pessimistic, acetal on steel
GAP_D = 0.3
COLLAR_T, COLLAR_D = 6.0, 21.0
XPIN_D = 2.0
HORN_D = 19.95

# --- stack, mm above the wrist joint
LIP, GAP = 1.0, 1.0
TURN_GAP = WALL_CLEAR + S_HIGH + 0.5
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
horn = (servo[0] - BOSS - HORN_T, servo[0] - BOSS)
disc = (horn[0] - GAP_D - DISC_T, horn[0] - GAP_D)
collar = (disc[0] - GAP_D - COLLAR_T, disc[0] - GAP_D)
stub2 = (collar[0] - GAP_D - UP_BRG_W, collar[0] - GAP_D)
lo_c = turn[0] + WALL_CLEAR + FLANGE_OD / 2
for n, (a, b) in (("6802 + 686", brg1), ("pin hub", hub), ("gears", gear),
                  ("6802", brg2), ("S", turn), ("  626 bridge", stub2),
                  ("  steel collar", collar), ("  Oldham disc", disc), ("  horn", horn),
                  ("wrist servo", servo), ("thumb pair", pair)):
    print(f"      {n:14s} {a:6.2f} to {b:6.2f} mm")
check("stack under measured section", top <= SECTION_TOP,
      f"top {top:.2f}, section to {SECTION_TOP} ({SECTION_TOP-top:.2f} spare)")
check("626 bridge above the upper 6802", stub2[0] >= brg2[1] + 3.0,
      f"from {stub2[0]:.2f}, 6802 to {brg2[1]:.2f}")

# --- mirror (v14): the side of each part, not only its distance
check("lower idler centre on the spool side", LO_X > 0 and UP_X > LO_X,
      f"lower {LO_X:+.2f}, upper {UP_X:+.2f}, spool line {LINE_OFF:+.1f} mm")
check("guide pin enters from the side away from the lower idler", GUIDE_FROM * LO_X < 0 and GUIDE_END_X > 0,
      f"enters from {'-x' if GUIDE_FROM < 0 else '+x'}, ends at {GUIDE_END_X:+.2f}")

# --- bore
a_bore = math.pi * BORE**2 / 4
a_in = N_LINES * math.pi * LINE_D**2 / 4 + N_CABLES * CABLE_W * CABLE_T
check("bore fill", a_in / a_bore < 0.35, f"{BORE} mm bore, {a_in/a_bore:.1%} full")
y_in, y_out = IDLER_AHEAD - LINE_PITCH / 2, IDLER_AHEAD + LINE_PITCH / 2
far_line = y_out + LINE_D / 2
check("both lines inside the bore at the idlers, 1 mm to its wall", far_line <= BORE / 2 - 1.0,
      f"lines at {y_in:.1f} and {y_out:.1f} mm ahead, far edge {far_line:.2f} of {BORE/2 - 1.0:.2f}")

# --- gears and servo in the section
d_h, d_s = MOD * Z_HAND, MOD * Z_SERVO
C = (d_h + d_s) / 2
ratio = Z_HAND / Z_SERVO
check("servo behind", SERVO_FRONT - C <= COVER_BEHIND, f"{SERVO_FRONT-C:.1f} of {COVER_BEHIND} mm")
check("servo ahead", C + SERVO_BACK <= COVER_AHEAD,
      f"{C+SERVO_BACK:.1f} of {COVER_AHEAD} mm ({COVER_AHEAD-C-SERVO_BACK:.1f} spare)")
half = INNER_W_AT_SERVO / 2
def in_cut(across, depth_out, inside):
    return (across - (half - CUT_ACROSS)) / CUT_ACROSS + (depth_out - (inside - CUT_DEPTH)) / CUT_DEPTH
fc = in_cut(SERVO_FLANK, C + SERVO_BACK, COVER_AHEAD)
bc = in_cut(SERVO_FLANK, SERVO_FRONT - C, COVER_BEHIND)
check("servo corners clear the corner cuts", max(fc, bc) < 1.0,
      f"front {fc:.2f}, back {bc:.2f} (1 = on the cut)")
hand_tip, pin_tip = d_h/2 + MOD, C + d_s/2 + MOD
clr_back = min(GEAR_BEHIND) + POCKET - hand_tip
clr_front = min(GEAR_AHEAD) + POCKET - pin_tip
check("hand gear to back cover, with pocket", clr_back >= WALL_CLEAR, f"{clr_back:.2f} mm")
check("pinion to front cover, with pocket", clr_front >= WALL_CLEAR, f"{clr_front:.2f} mm")
check("cover left under a pocket", COVER_T - POCKET >= 1.2, f"{COVER_T-POCKET:.1f} mm")
check("collar to back cover", min(GEAR_BEHIND) - HUB_OD/2 >= WALL_CLEAR,
      f"{min(GEAR_BEHIND)-HUB_OD/2:.1f} mm")
flank = half - SERVO_FLANK - CHEEK
check("channel beside servo", flank >= 5.0, f"{flank:.2f} mm after a {CHEEK} mm cheek")
web = C - BRG_OD / 2 - STUB_BRG_OD / 2
check("wall between 6802 and 686 seats, lower plate", web >= 3.0, f"{web:.1f} mm")
check("pin hub clear of servo stub", C - HUB_OD/2 - STUB_D/2 >= 2.0, f"{C - HUB_OD/2 - STUB_D/2:.1f} mm")
check("face within maker's range", FACE <= FACE_MAX, f"{FACE} mm")

# --- teeth, and what the servo may give
hand_teeth = SIGMA_ALLOW * FACE * MOD * LEWIS_Y[Z_HAND] * d_h / 2000
hand_cap = min(hand_teeth, SERVO_LIM * ratio)
check("servo torque limit under the teeth's limit", SERVO_LIM * ratio <= hand_teeth,
      f"limit {TORQUE_LIMIT:.0%} = {SERVO_LIM:.3f} N m at the servo, {SERVO_LIM*ratio:.3f} at the hand; "
      f"teeth {hand_teeth:.3f} ({hand_teeth/ratio:.3f} at the servo, {hand_teeth/ratio/SERVO_PEAK:.1%})")
check("need under the limit", WRIST_NEED / hand_cap <= 0.40,
      f"need {WRIST_NEED} N m is {WRIST_NEED/hand_cap:.1%} of {hand_cap:.3f}")
t_low = WRIST_NEED / 0.40 / ratio
t_high = hand_teeth / ratio
reg_lo, reg_hi = 1000 * t_low / SERVO_PEAK, 1000 * t_high / SERVO_PEAK
st_lo, st_hi = t_low / TORQUE_LIMIT, t_high / TORQUE_LIMIT
ARM_MM = 150.0
g_lo, g_hi = (t_low * 1000 / ARM_MM / 9.81 * 1000, t_high * 1000 / ARM_MM / 9.81 * 1000)
check("register inside its window at the listed stall", reg_lo <= TORQUE_REG <= reg_hi,
      f"{TORQUE_REG} in {reg_lo:.0f} to {reg_hi:.0f}; holds only if the real stall is "
      f"{st_lo:.2f} to {st_hi:.2f} N m ({st_lo/SERVO_PEAK-1:+.1%} to {st_hi/SERVO_PEAK-1:+.1%})")
print(f"[open] bench: at {TORQUE_REG}, the torque on a {ARM_MM:.0f} mm lever must read {g_lo:.0f} to {g_hi:.0f} g "
      f"({SERVO_LIM*1000/ARM_MM/9.81*1000:.0f} g expected), at the arm's supply; if outside, reset the register.")

def tooth_force(t_hand):
    return t_hand * 1000 / (d_h / 2) / math.cos(PRESSURE)
F_need, F_lim, F_stall = tooth_force(WRIST_NEED), tooth_force(hand_cap), tooth_force(SERVO_PEAK * ratio)
print(f"      tooth force {F_need:.0f} N at need, {F_lim:.0f} N at the limit, {F_stall:.0f} N at full stall")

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
check("6802s, hand and teeth the same way", w_need <= BRG_STATIC_N * BRG_RULE and w_lim <= BRG_STATIC_N * SHOCK_RULE,
      f"{w_need:.0f} N at need ({w_need/BRG_STATIC_N:.1%}), {w_lim:.0f} N at limit ({w_lim/BRG_STATIC_N:.1%})")
LIP_ARM, AXIAL_N = 0.75, 50.0
lip_len = math.pi * (BRG_OD - 1.5)
s_lip = 6 * (AXIAL_N / lip_len) * LIP_ARM / LIP**2
check("lip under lower 6802 in bending", s_lip <= PRINT_ALLOW, f"{s_lip:.1f} MPa at {AXIAL_N:.0f} N")

# --- servo stub: lower 686 in the 6802's plate, upper 626 in the bridge
s_m1, s_m2 = sum(brg1)/2, sum(stub2)/2
s_span = s_m2 - s_m1
check("pinion between the stub's bearings", s_m1 < mg < s_m2,
      f"{s_m1:.1f} < {mg:.1f} < {s_m2:.1f} mm, span {s_span:.1f}")
z_disc = sum(collar) / 2 + COLLAR_T / 2
h = z_disc - s_m2
def pin_force(t_servo, r):
    return t_servo * 1000 / (2 * r)
def stub_loads(Ft, Fd):
    lo = Ft * (s_m2 - mg) / s_span + Fd * h / s_span
    hi = Ft * (mg - s_m1) / s_span + Fd * (s_span + h) / s_span
    return lo, hi
cases = (("need", WRIST_NEED / ratio, F_need, BRG_RULE),
         ("limit", hand_cap / ratio, F_lim, SHOCK_RULE))
for name, t_s, Ft, rule in cases:
    Fd = 2 * MU * pin_force(t_s, LOW_R)
    lo, hi = stub_loads(Ft, Fd)
    n = max(lo / STUB_BRG_STATIC, hi / UP_BRG_STATIC)
    check(f"stub bearings at {name}", n <= rule,
          f"lower 686 {lo:.0f} N, upper 626 {hi:.0f} N, {n:.1%} (rule {rule:.0%}); slot friction {Fd:.0f} N")
lo_s, hi_s = stub_loads(F_stall, 2 * MU * pin_force(SERVO_PEAK, LOW_R))
print(f"[info] if the torque limit failed, full stall: 686 {lo_s/STUB_BRG_STATIC:.0%}, "
      f"626 {hi_s/UP_BRG_STATIC:.0%} of static rating")
a, b = mg - s_m1, s_m2 - mg
M_stub = F_lim * a * b / s_span
s_stub = M_stub * 32 / (math.pi * STUB_D**3)
check("6 mm steel stub bending at limit", s_stub <= 100, f"{s_stub:.0f} MPa")
I_stub = math.pi * STUB_D**4 / 64
defl = F_lim * a**2 * b**2 / (3 * STEEL_E * I_stub * s_span)
check("stub bends at the pinion, at limit", defl <= 0.02, f"{defl*1000:.1f} um")
_, hi_lim = stub_loads(F_lim, 2 * MU * pin_force(hand_cap / ratio, LOW_R))
check("626 on the printed bridge, at limit", hi_lim / (UP_BRG_OD * UP_BRG_W) <= PRINT_ALLOW,
      f"{hi_lim / (UP_BRG_OD * UP_BRG_W):.1f} MPa")

# --- Oldham disc and its dowels (v14: end chamfers counted)
t_lim = hand_cap / ratio
Fp = pin_force(t_lim, DOG_R)
horn_in_disc = HORN_PIN_L - HORN_T - GAP_D + HORN_PIN_SINK
coll_in_disc = COLLAR_PIN_L - COLLAR_PIN_IN - GAP_D
for name, d, engage, ch in (("horn dowel 3 mm", HORN_PIN_D, horn_in_disc, CH_3),
                            ("collar dowel 4 mm", COLLAR_PIN_D, coll_in_disc, CH_4)):
    full = engage - ch  # full width in the slot; the chamfered tip carries nothing
    arm = GAP_D + engage / 2
    s_b = Fp * arm * 32 / (math.pi * d**3)
    check(f"{name} bending at limit", s_b <= 100, f"{s_b:.0f} MPa, {Fp:.0f} N at {arm:.2f} mm")
    p = Fp / (d * full)
    check(f"{name} on acetal slot at limit, chamfer off", p <= PRINT_ALLOW,
          f"{p:.1f} MPa over {full:.2f} mm of full width; at need {pin_force(WRIST_NEED/ratio, DOG_R)/(d*full):.1f}")
    check(f"{name} inside the disc", engage <= DISC_T, f"{engage:.2f} of {DISC_T} mm")
check("horn dowel tip clear of the collar", disc[1] - horn_in_disc - collar[1] >= CLEAR - EPS,
      f"{disc[1] - horn_in_disc - collar[1]:.2f} mm")
check("collar dowel tip clear of the horn", horn[0] - (collar[1] + COLLAR_PIN_L - COLLAR_PIN_IN) >= CLEAR,
      f"{horn[0] - (collar[1] + COLLAR_PIN_L - COLLAR_PIN_IN):.2f} mm")
# Free in a plain hole, a horn dowel could rise to the servo's case.
rise = BOSS + HORN_PIN_SINK
left = horn_in_disc - rise - CH_3
print(f"[open] horn dowels must be a press fit: free, one could rise {rise:.1f} mm to the case and keep "
      f"{left:.2f} mm of full width in the disc. If the horn's holes are tapped M3, a 3 mm dowel does not enter.")
check("horn wall outside a 3 mm dowel", HORN_D / 2 - DOG_R - HORN_PIN_D / 2 >= 1.2,
      f"{HORN_D/2 - DOG_R - HORN_PIN_D/2:.2f} mm to the horn's rim")
check("collar wall outside a 4 mm dowel", COLLAR_D / 2 - LOW_R - COLLAR_PIN_D / 2 >= 1.2,
      f"{COLLAR_D/2 - LOW_R - COLLAR_PIN_D/2:.2f} mm to the collar's rim")
check("floor under the collar's blind holes", COLLAR_T - COLLAR_PIN_IN >= 1.0,
      f"{COLLAR_T - COLLAR_PIN_IN:.1f} mm")
w_slot = max(HORN_PIN_D, COLLAR_PIN_D)
lig = (DISC_D / 2 - (DOG_R + w_slot / 2 + 0.3))
check("disc wall beyond a slot's end, 0.3 mm float", lig >= 1.5, f"{lig:.1f} mm")
r_in = DOG_R - w_slot / 2 - 0.3
check("disc centre hole clear of the slots", DISC_HOLE / 2 <= r_in - 1.5,
      f"hole {DISC_HOLE} mm, slots start {r_in:.1f} mm out")
web_d = r_in * math.sqrt(2) - (HORN_PIN_D / 2 + COLLAR_PIN_D / 2 + 0.6)
check("disc web between neighbouring slots", web_d >= 2.0, f"{web_d:.1f} mm at {r_in:.1f} mm out")
F_x = t_lim * 1000 / STUB_D
tau_x = F_x / (2 * math.pi * XPIN_D**2 / 4)
check("2 mm cross pin, collar to stub, at limit", tau_x <= 100, f"{F_x:.0f} N at the skin, {tau_x:.0f} MPa")
check("collar hub around the cross pin", (COLLAR_T - XPIN_D) / 2 >= 1.5, f"{(COLLAR_T-XPIN_D)/2:.1f} mm each side")
xp_air = LOW_R - COLLAR_PIN_D / 2 - XPIN_D / 2
check("cross pin clear of the collar's dowels (square to them)", xp_air >= 1.0,
      f"{xp_air:.1f} mm from the cross pin's skin to a dowel hole")
reach = max(C + DISC_D / 2, C + COLLAR_D / 2, C + UP_BRG_OD / 2 + 1.5)
check("disc, collar and 626 seat clear of front wall", min(DOG_AHEAD) - reach >= WALL_CLEAR,
      f"reach {reach:.1f}, wall {min(DOG_AHEAD)}-{max(DOG_AHEAD)} mm ({min(DOG_AHEAD) - reach:.2f} air)")
backlash = 2 * 0.1 * math.tan(PRESSURE)
def play_deg(p):
    return math.degrees(2 * p / DOG_R + 2 * p / LOW_R) / ratio + math.degrees(backlash / (d_h/2))
check("play at the hand, both ways", play_deg(FIT_PLAY_MAX) <= 1.0,
      f"{play_deg(DOG_PLAY):.2f} deg as fitted, {play_deg(FIT_PLAY_MAX):.2f} if the slots keep "
      f"{FIT_PLAY_MAX} mm a side")
print("[open] bench: addresses 16 and 48 both 440 after a power cut (servo test program, --check-only).")

# --- hub dowels, hand gear to tube (v14: two short ones, bore left free)
r_pin = TUBE_OD / 2
F_pin = hand_cap * 1000 / (2 * r_pin)
in_hub = PIN_L - PIN_INTO_BORE - TUBE_T
hub_full = in_hub - CH_4
hub_wall = (HUB_OD - TUBE_OD) / 2
check("hub dowel shear at limit", F_pin / (math.pi*PIN_D**2/4) <= 100, f"{F_pin/(math.pi*PIN_D**2/4):.0f} MPa, {F_pin:.0f} N each")
check("hub dowel on tube wall, full width there", F_pin/(PIN_D*TUBE_T) <= TUBE_YIELD/2, f"{F_pin/(PIN_D*TUBE_T):.0f} MPa")
check("hub dowel on printed slot, chamfer off", F_pin/(PIN_D*hub_full) <= PRINT_ALLOW,
      f"{F_pin/(PIN_D*hub_full):.1f} MPa over {hub_full:.1f} mm")
check("hub wall outside the dowel's slot", hub_wall - in_hub >= 1.2, f"{hub_wall - in_hub:.1f} mm")
free_r = BORE / 2 - PIN_INTO_BORE
far_lines = y_out * (hub[1] - EYELET_H) / (GUIDE_H - EYELET_H) + LINE_D / 2
check("bore's middle free at the hub dowels", free_r - far_lines >= 1.0,
      f"dowel tips {free_r:.1f} mm from the axis, lines to {far_lines:.2f}; cables have "
      f"{2*free_r:.1f} mm across between the tips")
print("[open] 4 mm dowel pressed in a 1 mm aluminium wall: try on a tube coupon first.")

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

# --- S of the thumb lines: two pairs of 694ZZ idlers on two shared axles
print(f"      idler centres {UP_X:.2f} and {LO_X:.2f} mm out, {DZ:.2f} apart in height, {CENTRES:.2f} between")
check("flanges of upper and lower idler clear", CENTRES - FLANGE_OD >= 0.5,
      f"{CENTRES - FLANGE_OD:.2f} mm between flanges")
lip = (FLANGE_OD - IDLER_OD) / 2
check("flange lip keeps the line, line square on the idler (guide pin)", lip >= 1.5 * LINE_D,
      f"{lip:.2f} mm over the race, {lip/LINE_D:.1f} lines, at 0 deg lean")
check("lower flange clear of the turning tube's end", lo_c - FLANGE_OD / 2 - brg2[1] >= WALL_CLEAR - EPS,
      f"{lo_c - FLANGE_OD/2 - brg2[1]:.2f} mm")
check("upper flange under the servo's boss", lo_c + DZ + FLANGE_OD / 2 <= turn[1] - 0.5 + EPS,
      f"top {lo_c + DZ + FLANGE_OD/2:.2f}, servo boss from {turn[1]:.2f}")
f_stall, f_need = math.sqrt(2) * T_STALL, math.sqrt(2) * T_NEED
check("each 694ZZ at stall (own line)", f_stall <= IDLER_STATIC * BRG_RULE,
      f"{f_stall:.0f} N, {f_stall/IDLER_STATIC:.1%} of {IDLER_STATIC:.0f} N")
a_ax = BOSS_LEN / 2 + SIDE_GAP + FLANGE_T + IDLER_W / 2
M_ax = f_stall * a_ax
s_ax = 32 * M_ax / (math.pi * AXLE_D**3)
check("4 mm steel axle, both lines at stall", s_ax <= 100, f"{s_ax:.0f} MPa over {AXLE_SPAN:.1f} mm")
p_boss = f_stall / (AXLE_D * BOSS_LEN)
check("axle on printed cheek at stall", p_boss <= PRINT_ALLOW, f"{p_boss:.1f} MPa each end")
up_flange = UP_X + FLANGE_OD / 2
check("upper flange inside the side wall", up_flange <= INNER_W_AT_S / 2 - WALL_CLEAR,
      f"reaches {up_flange:.1f} of {INNER_W_AT_S/2:.1f} mm (race to {UP_X + IDLER_OD/2:.1f})")
couple = N_LINES * T_STALL * LINE_OFF / 1000
CHEEK_T, CHEEK_H = BOSS_LEN, 20.0
s_cheek = 6 * (couple / 2 * 1000) / (CHEEK_T * CHEEK_H**2)
check("cradle cheeks carry the lines' couple", s_cheek <= PRINT_ALLOW,
      f"{couple:.2f} N m with both lines at stall, {s_cheek:.1f} MPa in each {CHEEK_T:.0f} x {CHEEK_H:.0f} mm cheek")
cheek_front = IDLER_AHEAD + AXLE_SPAN / 2 + BOSS_LEN / 2
cheek_back = AXLE_SPAN / 2 + BOSS_LEN / 2 - IDLER_AHEAD
seat_in = C - UP_BRG_OD / 2 - 1.5
check("front cheek clear of the 626 seat", seat_in - cheek_front >= WALL_CLEAR,
      f"cheek to {cheek_front:.1f} mm ahead, 626 seat from {seat_in:.1f} ({seat_in - cheek_front:.1f} between)")
check("back cheek inside the back wall", cheek_back <= COVER_BEHIND - WALL_CLEAR,
      f"{cheek_back:.1f} mm behind, wall at {COVER_BEHIND}")

# --- below the lower idlers: the outer line and its guide pin
def flange_bottom(x):
    dx = abs(x - LO_X)
    r = FLANGE_OD / 2
    return lo_c - math.sqrt(r * r - dx * dx) if dx < r else float("inf")
g_top, g_bot = GUIDE_H + GUIDE_D / 2, GUIDE_H - GUIDE_D / 2
fb_line, fb_end = flange_bottom(0.0), flange_bottom(GUIDE_END_X)
print(f"      lower flange reaches down to {fb_line:.2f} at the line, {fb_end:.2f} at the pin's end")
check("guide pin clear of the turning flange", fb_end - g_top >= WALL_CLEAR - 0.005,
      f"{fb_end - g_top:.2f} mm")
check("guide pin clear of the turning tube's end", g_bot - brg2[1] >= WALL_CLEAR - EPS, f"{g_bot - brg2[1]:.2f} mm")
full_end = GUIDE_END_X - GUIDE_CH
check("guide pin's full width reaches past the line", full_end - LINE_D / 2 >= 0.2 - EPS,
      f"full width to {full_end:+.2f}, {full_end - LINE_D/2:.2f} mm past the line's edge "
      f"({GUIDE_END_X - LINE_D/2:.2f} to the tip)")
g_face = y_out - LINE_D / 2
g_c = g_face - GUIDE_D / 2
check("guide pin clear of the inner line", (g_c - GUIDE_D / 2) - (y_in + LINE_D / 2) >= CLEAR,
      f"{(g_c - GUIDE_D/2) - (y_in + LINE_D/2):.2f} mm in depth")
bend = math.atan(y_out / (GUIDE_H - EYELET_H))
y_at_tube = y_out * (brg2[1] - EYELET_H) / (GUIDE_H - EYELET_H)
check("outer line inside the bore at the tube's end", BORE / 2 - y_at_tube - LINE_D / 2 >= 1.0,
      f"{BORE/2 - y_at_tube - LINE_D/2:.2f} mm to the tube wall")
lean_in = math.degrees(math.atan(y_in / (lo_c - EYELET_H)))
check("inner line needs no guide", lean_in <= 1.5, f"{lean_in:.2f} deg")
pass_pe = math.exp(-MU_LINE * 2 * bend)
print(f"      outer line: 0 deg on its idler, {math.degrees(bend):.1f} deg on the pin and at the eyelet, "
      f"{pass_pe:.1%} passes at mu {MU_LINE}; pin takes {2*math.sin(bend/2):.3f} of the pull")
TARGET = 0.147 / 0.180
print(f"[next] idlers must pass {math.sqrt(TARGET):.1%} each on the inner line and "
      f"{math.sqrt(TARGET / pass_pe):.1%} each on the outer; the pulley row of my friction rig measures it.")

# --- elbow plate, standing on the RS00 output face
PLATE_T, PLATE_W = 8.0, 47.0
PLATE_FROM = top + 1.0
check("plate starts above the thumb pair", PLATE_FROM < 126.5, f"from {PLATE_FROM:.1f} mm; motor's round side from 126.5")
s_out = 6 * M_e / (PLATE_W * PLATE_T**2)
s_in = 6 * M_e / (PLATE_T * PLATE_W**2)
check("standing plate, load along elbow axis", s_out <= PRINT_ALLOW, f"{s_out:.1f} MPa")
check("standing plate, load in its plane", s_in <= PRINT_ALLOW, f"{s_in:.1f} MPa")
M3_PROOF = 0.6 * 600 * 5.03
WASHER_OD, HOLE = 9.0, 3.4
w_area = math.pi / 4 * (WASHER_OD**2 - HOLE**2)
CLAMP_N, K = 300.0, 0.2  # not measured
print(f"      tighten each M3 to about {K*CLAMP_N*3.0/1000:.2f} N m for {CLAMP_N:.0f} N (K {K}, not measured)")
for n, dia in ((6, 21.0), (4, 38.0)):
    r_s = dia / 2
    Ft = M_e * r_s / (n * r_s**2 / 2)
    Fs = M_e / (n * r_s) + W / n
    check(f"{n} x M3 on {dia:.0f} mm", Ft + CLAMP_N <= M3_PROOF and Fs <= 0.2 * CLAMP_N + 50,
          f"tension {Ft:.0f} N + clamp {CLAMP_N:.0f}; shear {Fs:.0f} N")
    p_w = (CLAMP_N + Ft) / w_area
    check(f"washer, {n} screws", p_w <= PRINT_ALLOW, f"{p_w:.1f} MPa under {WASHER_OD:.0f} mm")

print(f"\nhollow wrist fits: {ok}")
raise SystemExit(0 if ok else 1)
