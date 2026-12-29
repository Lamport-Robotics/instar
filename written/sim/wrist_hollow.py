"""Hollow wrist layout, version 16.

The hand turns on a hollow tube on the forearm's line, driven by the wrist
servo through a gear pair; thumb lines and finger cables pass the bore.

v16: hub dowels checked at full stall too; four 4 x 6 DIN 6325 at 90 deg
(Aspen ME397-4X6), crown in, flush outside. Pinion surface line. One pull,
47.5 N. Gears: MISUMI GEFHB1.0-28-10-15-W8-H22, KHK SS1-20.
Oldham, shell and elbow plate: sim/wrist_parts.py.

OPEN: KHK backlash 0.08-0.18 mm not in the play check; pinion bore 8 and
hub 16 x 10 vs 6 mm stub; dowel press and push-out; tube OD vs 15 H7.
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
BRG_OD, BRG_W = 24.0, 5.0
BRG_STATIC_N = 283 * 4.448
BRG_RULE = 0.25
SHOCK_RULE = 0.50
STUB_D, STUB_BRG_OD, STUB_BRG_STATIC = 6.0, 13.0, 440.0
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

LINE_SIZES = (0.41, 0.45)  # NOT measured; the two sizes sellers list
LINE_D, N_LINES = max(LINE_SIZES), 2
CABLE_W, CABLE_T, N_CABLES = 3.0, 1.0, 4  # NOT measured

# --- gears, steel, untreated limit. MISUMI: face 5..15, bore 6..18, hub 0..15
MOD, Z_HAND, Z_SERVO, FACE = 1.0, 28, 20, 10.0
FACE_MAX = 15.0
PRESSURE = math.radians(20)
S45C_YIELD = 345.0  # JIS minimum, normalised; the gears' real state unknown
SIGMA_ALLOW = S45C_YIELD / 2  # my rule: metal <= yield / 2
LEWIS_Y = {20: 0.320, 28: 0.352}
GEAR_BORE, GEAR_HUB_D, GEAR_HUB_L = 15.0, 22.0, 8.0  # code ...-15-W8-H22
LOW_SPACER, UP_SPACER, SPACER_OD = 1.0, 4.0, 18.0  # steel rings; page not opened
TUBE_END_FOREARM = 34.00  # forearm_layout v10 places the pin from this
# KHK SS1-20: surface 0.33 N m (JGMA 402, 600 rpm, 1e7). Need <= 2 x; stall: bending.
SURF_PINION = 0.33
SURF_RULE = 2.0
# KHK page: backlash 0.08 to 0.18 mm for the SS1-20 (definition not read)
CAT_BACKLASH = (0.08, 0.18)

# --- hub dowels (v16): four, through the gear's hub into round tube holes
N_HUB_PINS = 4           # at 90 deg in one plane, the hub's middle
PIN_D, PIN_L = 4.0, 6.0  # DIN 6325 4 x 6, a listed size (Aspen ME397-4X6)
PIN_TIP_R = 5.0          # inner tip, 1.5 into the 13 mm bore; outer end flush
TUBE_HOLE_CLEAR = 0.02   # tube hole 4.02: a slide, so the tube takes no press
LEAST_STEEL = 1.5
# DIN 6325 ends (crown, step); 4 mm step 1.4 from a maker table, Aspen says 1.0
CH_3 = (0.45, 1.1)
CH_4 = (0.6, 1.4)

SERVO_PEAK = 2.94  # listed stall; this servo's own is NOT measured
TORQUE_REG = 440
TORQUE_LIMIT = TORQUE_REG / 1000
SERVO_LIM = SERVO_PEAK * TORQUE_LIMIT
SERVO_BACK, SERVO_FRONT, SERVO_FLANK = 10.2, 35.0, 12.4
SERVO_ALONG, BOSS = 35.0, 1.2  # BOSS: under the case round the output; NOT measured
INNER_W_AT_SERVO = 46.43
COVER_BEHIND, COVER_AHEAD = 15.5, 37.7
CUT_DEPTH, CUT_ACROSS = 7.6, 6.7
CHEEK = 3.5
GEAR_BEHIND = (15.1, 15.3)
GEAR_AHEAD = (35.3, 36.2)
DOG_AHEAD = (36.80, 37.10)
INNER_W_AT_S = 44.6
COVER_T = 2.5
POCKET = 1.0
WRIST_NEED = 0.7
HAND_KG, PAYLOAD_KG, HAND_ARM = 0.5, 1.0, 90.0

# --- idlers for the S: 694ZZ, line on the bare race, one pair for each line
IDLER_OD, IDLER_W = 11.0, 4.0
IDLER_STATIC = 79 * 4.448
FLANGE_OD, FLANGE_T = 12.4, 0.8
T_STALL = 47.5  # the forearm's STALL_PULL (forearm v10), one figure for all
AXLE_D = 4.0
BOSS_LEN = 3.0
SIDE_GAP = 0.2
PAIR_W = 2 * IDLER_W + 3 * FLANGE_T + 2 * SIDE_GAP
AXLE_SPAN = PAIR_W + BOSS_LEN
LINE_PITCH = IDLER_W + FLANGE_T
IDLER_AHEAD = 2.8
LINE_OFF = 18.3
S_UP = 0.5  # the S stands 0.5 higher above the tube's end
def s_geom(line_d):
    r_run = IDLER_OD / 2 + line_d / 2
    # line leaves the lower idler at x = 0, away from its centre: centre at +x
    return LINE_OFF - r_run, +r_run, 2 * r_run
UP_X, LO_X, DZ = s_geom(LINE_D)
CENTRES = math.hypot(UP_X - LO_X, DZ)
S_HIGH = 2 * (IDLER_OD / 2 + LINE_D / 2) + FLANGE_OD

# --- guide pin under the outer line: 1.5 x 5 DIN 6325
GUIDE_D, GUIDE_L = 1.5, 5.0
GUIDE_CROWN, GUIDE_STEP = 0.23, 0.59  # scaled from the 2 mm row (forearm review)
GUIDE_H = 36.25
GUIDE_FROM = -1        # held in the tab on the -x side
GUIDE_END_X = 0.70     # the crowned end
EYELET_H = 0.0  # ASSUMED; the palm file must hold it
MU_LINE = 0.15

# --- Oldham disc under the servo horn: dowels, no screw heads
HORN_T = 4.5
DOG_R = 7.0
HORN_PIN_D, HORN_PIN_L = 3.0, 8.0
HORN_PIN_SINK = 0.5
LOW_R = 7.0
COLLAR_PIN_D, COLLAR_PIN_L, COLLAR_PIN_IN = 4.0, 8.0, 4.5
DISC_T, DISC_D, DISC_HOLE = 4.0, 22.0, 6.2
DOG_PLAY = 0.0
FIT_PLAY_MAX = 0.02
MU = 0.3
GAP_D = 0.3
COLLAR_T, COLLAR_D = 6.0, 21.0
XPIN_D = 2.0
HORN_D = 19.95

# --- stack, mm above the wrist joint
LIP = 1.0
TURN_GAP = WALL_CLEAR + S_HIGH + 0.5
PLUG_END, PAIR_ALONG, PAIR_GAP = 3.0, 23.3, 1.0
SECTION_TOP = 123.2
ELBOW_JOINT = 155.0

z = LIP
brg1 = (z, z + BRG_W); z = brg1[1] + LOW_SPACER
hub = (z, z + GEAR_HUB_L); z = hub[1]
gear = (z, z + FACE); z = gear[1] + UP_SPACER
brg2 = (z, z + BRG_W); z = brg2[1]
turn = (z, z + TURN_GAP); z = turn[1]
servo = (z + BOSS, z + BOSS + SERVO_ALONG); z = servo[1] + PLUG_END
pair = (z + PAIR_GAP, z + PAIR_GAP + PAIR_ALONG); top = pair[1]
horn = (servo[0] - BOSS - HORN_T, servo[0] - BOSS)
disc = (horn[0] - GAP_D - DISC_T, horn[0] - GAP_D)
collar = (disc[0] - GAP_D - COLLAR_T, disc[0] - GAP_D)
stub2 = (collar[0] - GAP_D - UP_BRG_W, collar[0] - GAP_D)
lo_c = turn[0] + WALL_CLEAR + S_UP + FLANGE_OD / 2
for n, (a, b) in (("6802 + 686", brg1), ("gear hub", hub), ("gear teeth", gear),
                  ("6802", brg2), ("S", turn), ("  626 bridge", stub2),
                  ("  steel collar", collar), ("  Oldham disc", disc), ("  horn", horn),
                  ("wrist servo", servo), ("thumb pair", pair)):
    print(f"  {n:14s} {a:6.2f}-{b:6.2f}")
check("stack under measured section", top <= SECTION_TOP,
      f"top {top:.2f} of {SECTION_TOP}")
check("tube's end where the forearm file has it", abs(brg2[1] - TUBE_END_FOREARM) < EPS,
      f"{brg2[1]:.2f}, forearm {TUBE_END_FOREARM:.2f}")
check("626 bridge above the upper 6802", stub2[0] >= brg2[1] + 3.0,
      f"from {stub2[0]:.2f}, 6802 to {brg2[1]:.2f}")
check("spacers on inner ring only",
      SPACER_OD <= GEAR_HUB_D and SPACER_OD < BRG_OD - 3.0,
      f"{SPACER_OD} mm; does NOT test the inner ring")

check("lower idler centre on the spool side", LO_X > 0 and UP_X > LO_X,
      f"lower {LO_X:+.2f}, upper {UP_X:+.2f}, spool line {LINE_OFF:+.1f} mm")
check("guide pin held on the side away from the lower idler", GUIDE_FROM * LO_X < 0 and GUIDE_END_X > 0,
      f"held from {'-x' if GUIDE_FROM < 0 else '+x'}, ends at {GUIDE_END_X:+.2f}")

# --- bore
a_bore = math.pi * BORE**2 / 4
a_in = N_LINES * math.pi * LINE_D**2 / 4 + N_CABLES * CABLE_W * CABLE_T
check("bore fill", a_in / a_bore < 0.35, f"{BORE} mm bore, {a_in/a_bore:.1%} full")
y_in, y_out = IDLER_AHEAD - LINE_PITCH / 2, IDLER_AHEAD + LINE_PITCH / 2
far_line = y_out + LINE_D / 2
check("both lines inside the bore at the idlers, 1 mm to its wall", far_line <= BORE / 2 - 1.0,
      f"far edge {far_line:.2f} of {BORE/2 - 1.0:.2f}")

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
check("gear hub to back cover", min(GEAR_BEHIND) - GEAR_HUB_D/2 >= WALL_CLEAR,
      f"{min(GEAR_BEHIND)-GEAR_HUB_D/2:.1f} mm")
flank = half - SERVO_FLANK - CHEEK
check("channel beside servo", flank >= 5.0, f"{flank:.2f} mm after a {CHEEK} mm cheek")
web = C - BRG_OD / 2 - STUB_BRG_OD / 2
check("wall between 6802 and 686 seats, lower plate", web >= 3.0, f"{web:.1f} mm")
check("gear hub clear of servo stub", C - GEAR_HUB_D/2 - STUB_D/2 >= 2.0, f"{C - GEAR_HUB_D/2 - STUB_D/2:.1f} mm")
check("face and hub within the maker's range", FACE <= FACE_MAX and GEAR_HUB_L <= 15 and 6 <= GEAR_BORE <= 18,
      f"face {FACE}, hub {GEAR_HUB_L} long, bore {GEAR_BORE}")
check("steel round the tube in the gear's hub", (GEAR_HUB_D - GEAR_BORE) / 2 >= LEAST_STEEL,
      f"{(GEAR_HUB_D - GEAR_BORE)/2:.2f} mm")

# --- Oldham dowels, DIN 6325, crown in the disc. Collar: blind holes, step in
# first. Horn: pressed from the disc side, step first, to 0.5 under its face.
horn_in_disc = HORN_PIN_L - HORN_T - GAP_D + HORN_PIN_SINK
coll_in_disc = COLLAR_PIN_L - COLLAR_PIN_IN - GAP_D
OLDHAM = (("horn dowel 3 mm", HORN_PIN_D, horn_in_disc, CH_3[0]),
          ("collar dowel 4 mm", COLLAR_PIN_D, coll_in_disc, CH_4[0]))
# servo torque at which the disc's slot reaches PRINT_ALLOW
oldham_cap = min(PRINT_ALLOW * d * (e - ch) * 2 * DOG_R / 1000 for _, d, e, ch in OLDHAM)

# --- teeth, and what the servo may give
hand_teeth = SIGMA_ALLOW * FACE * MOD * LEWIS_Y[Z_HAND] * d_h / 2000
pin_teeth = SIGMA_ALLOW * FACE * MOD * LEWIS_Y[Z_SERVO] * d_s / 2000
check("steel teeth survive full stall", SERVO_PEAK <= pin_teeth and SERVO_PEAK * ratio <= hand_teeth,
      f"pinion {pin_teeth:.2f}, hand {hand_teeth:.2f} N m")
hand_cap = SERVO_LIM * ratio
check("need under the limit", WRIST_NEED / hand_cap <= 0.40,
      f"need {WRIST_NEED} N m is {WRIST_NEED/hand_cap:.1%} of {hand_cap:.3f}")
need_pin = WRIST_NEED / ratio
check("pinion surface at need, my 2 x catalogue line", need_pin <= SURF_RULE * SURF_PINION,
      f"{need_pin:.2f} N m, {need_pin/SURF_PINION:.2f} x {SURF_PINION}; limit {SERVO_LIM/SURF_PINION:.1f} x")
t_low = WRIST_NEED / 0.40 / ratio
t_high = min(pin_teeth, hand_teeth / ratio, oldham_cap)
reg_lo, reg_hi = 1000 * t_low / SERVO_PEAK, 1000 * t_high / SERVO_PEAK
st_lo, st_hi = t_low / TORQUE_LIMIT, t_high / TORQUE_LIMIT
ARM_MM = 150.0
g_lo, g_hi = (t_low * 1000 / ARM_MM / 9.81 * 1000, t_high * 1000 / ARM_MM / 9.81 * 1000)
check("register inside its window at the listed stall", reg_lo <= TORQUE_REG <= reg_hi,
      f"{TORQUE_REG} in {reg_lo:.0f} to {reg_hi:.0f}; real stall {st_lo:.2f} to {st_hi:.2f} N m")
print(f"[open] bench: {ARM_MM:.0f} mm lever {g_lo:.0f}-{g_hi:.0f} g "
      f"({SERVO_LIM*1000/ARM_MM/9.81*1000:.0f} expected)")

def tooth_force(t_hand):
    return t_hand * 1000 / (d_h / 2) / math.cos(PRESSURE)
F_need, F_lim, F_stall = tooth_force(WRIST_NEED), tooth_force(hand_cap), tooth_force(SERVO_PEAK * ratio)
print(f"  tooth force {F_need:.0f} N at need, {F_lim:.0f} N at the limit, {F_stall:.0f} N at full stall")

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
      f"{w_need/BRG_STATIC_N:.1%} at need, {w_lim/BRG_STATIC_N:.1%} at limit")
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
          f"686 {lo:.0f} N, 626 {hi:.0f} N, {n:.1%} (rule {rule:.0%})")
lo_s, hi_s = stub_loads(F_stall, 2 * MU * pin_force(SERVO_PEAK, LOW_R))
print(f"[info] full stall: 686 {lo_s/STUB_BRG_STATIC:.0%}, 626 {hi_s/UP_BRG_STATIC:.0%}")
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

# --- Oldham disc and its dowels (DIN 6325, crown in the disc)
t_lim = hand_cap / ratio
Fp = pin_force(t_lim, DOG_R)
for name, d, engage, ch in OLDHAM:
    full = engage - ch
    arm = GAP_D + engage / 2
    s_b = Fp * arm * 32 / (math.pi * d**3)
    check(f"{name} bending at limit", s_b <= 100, f"{s_b:.0f} MPa, {Fp:.0f} N at {arm:.2f} mm")
    p = Fp / (d * full)
    check(f"{name} on acetal slot at limit, crown off", p <= PRINT_ALLOW,
          f"{p:.1f} MPa over {full:.2f} mm")
    check(f"{name} inside the disc", engage <= DISC_T, f"{engage:.2f} of {DISC_T} mm")
check("horn dowel tip clear of the collar", disc[1] - horn_in_disc - collar[1] >= CLEAR - EPS,
      f"{disc[1] - horn_in_disc - collar[1]:.2f} mm")
check("collar dowel tip clear of the horn", horn[0] - (collar[1] + COLLAR_PIN_L - COLLAR_PIN_IN) >= CLEAR,
      f"{horn[0] - (collar[1] + COLLAR_PIN_L - COLLAR_PIN_IN):.2f} mm")
rise = BOSS + HORN_PIN_SINK
left = horn_in_disc - rise - CH_3[0]
print(f"[open] horn dowels pressed; free, one rises {rise:.1f} mm, {left:.2f} mm full width left")
reach = max(C + DISC_D / 2, C + COLLAR_D / 2, C + UP_BRG_OD / 2 + 1.5)
check("disc, collar and 626 seat clear of front wall", min(DOG_AHEAD) - reach >= WALL_CLEAR,
      f"{min(DOG_AHEAD) - reach:.2f} mm air")

# --- hub dowels, four, at limit AND stall (nothing else stops a stall)
r_wall = (BORE / 2 + TUBE_OD / 2) / 2           # load in the tube wall's middle
def hub_pin_force(t_hand):
    return t_hand * 1000 / (N_HUB_PINS * r_wall)
outer = PIN_TIP_R + PIN_L
check("dowel's outer end flush with the hub", abs(outer - GEAR_HUB_D / 2) < EPS,
      f"{outer:.2f}, hub {GEAR_HUB_D/2:.2f}")
side = PIN_D / 2
wall_in = math.sqrt((BORE / 2)**2 - side**2)
wall_out = math.sqrt((TUBE_OD / 2)**2 - side**2)
bear_c = max(0.0, wall_out - max(PIN_TIP_R + CH_4[0], wall_in))
bear_s = max(0.0, wall_out - max(PIN_TIP_R + CH_4[1], wall_in))
print(f"  (step inward would leave {bear_s:.2f} mm on the tube wall, crown {bear_c:.2f}: crown inward)")
hold = GEAR_HUB_D / 2 - TUBE_OD / 2
for case, t_hand in (("limit", hand_cap), ("stall", SERVO_PEAK * ratio)):
    F_pin = hub_pin_force(t_hand)
    p = F_pin / (PIN_D * bear_c) if bear_c > 0 else float("inf")
    check(f"hub dowel on tube wall at {case}, full width at its sides", p <= TUBE_YIELD / 2,
          f"{F_pin:.0f} N on {bear_c:.2f} mm: {p:.1f} <= {TUBE_YIELD/2}")
    for name, hl in (("whole hold", hold), ("step not counted", hold - CH_4[1])):
        lever = (TUBE_OD / 2 - r_wall) + hl / 2      # lever to the MIDDLE of the hold
        p = F_pin / (PIN_D * hl) * (1 + 6 * lever / hl)
        check(f"hub hole edge at {case}, {name}", p <= SIGMA_ALLOW,
              f"hold {hl:.2f}, lever {lever:.2f}: {p:.1f} <= {SIGMA_ALLOW:.0f}")
    s_pb = 32 * F_pin * (TUBE_OD / 2 - r_wall) / (math.pi * PIN_D**3)
    check(f"hub dowel bending and shear at {case}", max(s_pb, F_pin / (math.pi * PIN_D**2 / 4)) <= 100,
          f"bending {s_pb:.1f}, shear {F_pin/(math.pi*PIN_D**2/4):.1f} MPa")
check("steel beside the hub hole, along the tube", (GEAR_HUB_L - PIN_D) / 2 >= LEAST_STEEL,
      f"{(GEAR_HUB_L - PIN_D)/2:.2f} each side")
# neighbours at 90 deg: inner corners at (tip, D/2) and (D/2, tip)
corner_gap = math.sqrt(2) * (PIN_TIP_R - PIN_D / 2)
check("neighbouring dowel tips apart in the bore", corner_gap >= 1.0, f"{corner_gap:.2f} mm corner to corner")
web_hub = GEAR_HUB_D / 2 * math.pi / 2 - PIN_D
web_tube = TUBE_OD / 2 * math.pi / 2 - PIN_D
check("steel and tube between neighbouring holes", min(web_hub, web_tube) >= 2 * LEAST_STEEL,
      f"hub {web_hub:.1f}, tube {web_tube:.1f} mm round the outside")
check("hand's weight along the tube on the dowels", W / (N_HUB_PINS * math.pi * PIN_D**2 / 4) <= 10,
      f"{W:.0f} N, {W/(N_HUB_PINS*math.pi*PIN_D**2/4):.1f} MPa")
free_r = PIN_TIP_R
far_lines = y_out * (sum(hub) / 2 - EYELET_H) / (GUIDE_H - EYELET_H) + LINE_D / 2
check("bore's middle free at the hub dowels", free_r - far_lines >= 1.0,
      f"tips {free_r:.1f} from the axis, lines to {far_lines:.2f}")
# Assembly: drill hub and tube together 3.9; then tube to 4.02 alone, hub
# reamed for a press. Dowel pressed from outside, crown first, flush. Held
# along its length by the press only: push-out force OPEN.

backlash = 2 * 0.1 * math.tan(PRESSURE)
def play_deg(p, extra=0.0):
    return (math.degrees(2 * p / DOG_R + 2 * p / LOW_R) / ratio + math.degrees(backlash / (d_h/2))
            + math.degrees(TUBE_HOLE_CLEAR / r_wall) + math.degrees(extra / (d_h / 2)))
check("play at the hand, both ways (centre distance only)", play_deg(FIT_PLAY_MAX) <= 1.0,
      f"{play_deg(DOG_PLAY):.2f} fitted, {play_deg(FIT_PLAY_MAX):.2f} deg worn")
print(f"[open] + KHK backlash: {play_deg(DOG_PLAY, CAT_BACKLASH[0]):.2f}-"
      f"{play_deg(DOG_PLAY, CAT_BACKLASH[1]):.2f} fitted, {play_deg(FIT_PLAY_MAX, CAT_BACKLASH[0]):.2f}-"
      f"{play_deg(FIT_PLAY_MAX, CAT_BACKLASH[1]):.2f} deg worn")

# --- tube: four holes; the two in the bending plane counted
I = math.pi * (TUBE_OD**4 - TUBE_ID**4) / 64
r_m = (TUBE_OD + TUBE_ID) / 4
I_net = I - 2 * PIN_D * TUBE_T * r_m**2
M_b = W * (HAND_ARM + m1)
s_b = M_b * (TUBE_OD/2) / I_net
# twist raised by the share of the rim the four holes take (rough)
holed = math.pi * TUBE_OD / (math.pi * TUBE_OD - N_HUB_PINS * PIN_D)
for case, t_hand, allow in (("limit", hand_cap, TUBE_ALLOW), ("stall", SERVO_PEAK * ratio, TUBE_YIELD / 2)):
    t_s = t_hand * 1000 * (TUBE_OD/2) / (2 * I) * holed
    vm = math.hypot(s_b, math.sqrt(3)*t_s)
    check(f"tube bending + twist at {case}, holed", vm <= allow, f"von Mises {vm:.1f} <= {allow} MPa")

# --- S of the thumb lines: two pairs of 694ZZ idlers on two shared axles
check("flanges of upper and lower idler clear", CENTRES - FLANGE_OD >= 0.5,
      f"{CENTRES - FLANGE_OD:.2f} mm between flanges")
lip = (FLANGE_OD - IDLER_OD) / 2
check("flange lip keeps the line, line square on the idler (guide pin)", lip >= 1.5 * LINE_D,
      f"{lip:.2f} mm over the race, {lip/LINE_D:.1f} lines, at 0 deg lean")
check("lower flange clear of the turning tube's end", lo_c - FLANGE_OD / 2 - brg2[1] >= WALL_CLEAR - EPS,
      f"{lo_c - FLANGE_OD/2 - brg2[1]:.2f} mm")
s_top = lo_c + DZ + FLANGE_OD / 2
check("upper flange under the servo's case", s_top <= servo[0] - CLEAR + EPS,
      f"top {s_top:.2f}, case from {servo[0]:.2f} ({servo[0]-s_top:.2f} air)")
f_stall = math.sqrt(2) * T_STALL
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
      f"{up_flange:.1f} of {INNER_W_AT_S/2:.1f} mm")
couple = N_LINES * T_STALL * LINE_OFF / 1000
CHEEK_T, CHEEK_H = BOSS_LEN, 20.0
s_cheek = 6 * (couple / 2 * 1000) / (CHEEK_T * CHEEK_H**2)
check("cradle cheeks carry the lines' couple", s_cheek <= PRINT_ALLOW,
      f"{couple:.2f} N m, {s_cheek:.1f} MPa")
cheek_front = IDLER_AHEAD + AXLE_SPAN / 2 + BOSS_LEN / 2
cheek_back = AXLE_SPAN / 2 + BOSS_LEN / 2 - IDLER_AHEAD
seat_in = C - UP_BRG_OD / 2 - 1.5
check("front cheek clear of the 626 seat", seat_in - cheek_front >= WALL_CLEAR,
      f"{seat_in - cheek_front:.1f} mm")
check("front cheek clear of the horn under the boss", C - HORN_D / 2 - cheek_front >= WALL_CLEAR,
      f"horn from {C - HORN_D/2:.1f} mm ahead, cheek to {cheek_front:.1f}")
check("back cheek inside the back wall", cheek_back <= COVER_BEHIND - WALL_CLEAR,
      f"{cheek_back:.1f} mm behind, wall at {COVER_BEHIND}")

# --- below the lower idlers: the outer line and its guide pin, both line sizes
g_top, g_bot = GUIDE_H + GUIDE_D / 2, GUIDE_H - GUIDE_D / 2
check("guide pin clear of the turning tube's end", g_bot - brg2[1] >= WALL_CLEAR - EPS, f"{g_bot - brg2[1]:.2f} mm")
for ld in LINE_SIZES:
    _, lo_x, _ = s_geom(ld)
    dx = abs(GUIDE_END_X - lo_x)
    r = FLANGE_OD / 2
    fb_end = lo_c - math.sqrt(r * r - dx * dx) if dx < r else float("inf")
    # straight up; square with depth is 1.10/1.11 (forearm v10 review)
    check(f"guide pin clear of the turning flange, line {ld}", fb_end - g_top >= WALL_CLEAR - EPS,
          f"flange down to {fb_end:.2f} at the pin's end, pin top {g_top:.2f}: {fb_end - g_top:.2f} mm")
    full_end = GUIDE_END_X - GUIDE_CROWN
    check(f"guide pin's full width past the line, line {ld}", full_end - ld / 2 >= 0.2 - EPS,
          f"crown at the line: full width to {full_end:+.2f}, {full_end - ld/2:.2f} mm past its edge")
print(f"  guide pin {GUIDE_D} x {GUIDE_L:.0f}: back end at {GUIDE_END_X - GUIDE_L:+.2f}")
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
print(f"  outer line {math.degrees(bend):.2f} deg on the pin, {pass_pe:.1%} passes; pin takes {2*math.sin(bend/2):.4f}")
TARGET = 0.147 / 0.180
print(f"[next] idlers pass {math.sqrt(TARGET):.1%} each inner, {math.sqrt(TARGET / pass_pe):.1%} outer")

print(f"\nhollow wrist fits: {ok}")
if __name__ == "__main__":  # sim/wrist_parts.py reads these figures
    raise SystemExit(0 if ok else 1)
