"""Layout of the rig for my wrist gear test (bench/gear_coupon.py).

A crank turns a steel pinion (KHK SS1-20) that drives a printed 28 tooth
coupon; a drum on the coupon winds a line that lifts a weight; a ratchet and
pawl catch it if the hand lets go. Sums on the drawing only: nothing is built.

Version 9 answers the v8 review. The tooth is checked with its leaning face
pulling it outward (Ft x tan(lean), acting ahead of the root's middle), with
no friction, along the nose's band and on the pawl's width only: at 36 teeth
that reached 104 %, so now 30 teeth (root 4.08 mm), lean 22 deg, nose band
1.0 to 2.0 mm over the root. The nose has a size (the wedge less 0.4 mm of
air) and its stub is checked; it does not bottom: the pawl's tail rests on a
second 4 mm steel pin, which takes the in-draw. The body is bent by the push,
which runs beside its middle; the old cantilever check is gone. Pawl-in is
checked by moments about the pin. A Lee LTR015B05S torsion spring on the
pawl pin holds the nose in either way up. The post stands in line with the
push, held to 5 MPa across the cheek's layers. Set-down turns the crank
forward first.
Run: python3 gear_rig.py   (exit 0 when every check passes)
"""
import math

G = 9.81
M = 1.0                      # module, mm
Z_PIN, Z_GEAR = 20, 28
ALPHA = math.radians(20)
# KHK SS1-20 (catalog.khkgears.us ss1-20 page)
PIN_FACE, PIN_HUB_D, PIN_HUB_W, PIN_BORE = 10.0, 16.0, 10.0, 8.0
COUPON_FACE_DEFAULT = 5.0
COUPON_FACE_MAX = PIN_FACE
COUPON_LAST_TQ = 0.794       # N m, 5 mm coupon's last step (gear_coupon v7,
                             # tooth factor 0.349; both move to 0.352 together)

# Line: PowerPro Spectra 65 lb. Type its width as measured; until then a range.
LINE_MEASURED = None         # mm, from 20 turns on the 8 mm rod / 20
LINE_MIN_OK = 0.39           # first width whose drum keeps 2 lines of lip
LINE_RATING_KG = 65 * 0.4536
CORD_STEADY_MAX = 0.50
KNOT_MAX = 0.60              # catch load on a knotted line, share of rating
H110_KG = 50.0               # the big hanging scale, reads the knot test
TQ_CAP = 0.85                # N m at the coupon: the fence never goes higher
PRINT_ALLOW = 10.0           # MPa, printed part loaded along its layers
PRINT_ALLOW_Z = 5.0          # MPa, my rule for a load pulling layers apart
FLANGE_T, FLANGE_R = 1.5, 15.0
LIP_MIN_LINES = 2.0          # flange must stand 2 lines over the face

def drum_for(d):
    """Smallest drum face radius whose fence at 10 MPa reaches the last step."""
    k = COUPON_LAST_TQ * 1000 / (PRINT_ALLOW * d)
    r = (-d / 2 + math.sqrt(d * d / 4 + 4 * k)) / 2
    return math.ceil(r / 0.05 - 1e-9) * 0.05

if LINE_MEASURED is None:
    LINE_DS = (0.41, 0.45, 0.50)
    DRUM_R = 13.85           # reaches the last step from a 0.41 line
else:
    LINE_DS = (LINE_MEASURED,)
    DRUM_R = drum_for(LINE_MEASURED)

DRUM_W = 7.0
PINION_TURNS = 2
CRANK_R = 100.0
HAND_N_MAX = 30.0
STEEL_ALLOW = 100.0
SHAFT_D_CALC = 7.0
REX_ROUND, REX_HEX = 8.0, 7.0
FLAT_ARM = 1.44
FLAT_BAND = 1.0
TRAY_GAP = 20.0

BRG_STATIC_N = 132 * 4.448   # 688ZZ, bearingsdirect.com, coupon rod
BRG_OD, BRG_W = 16.0, 5.0
BRG_INNER_LO, BRG_INNER_HI = 9.6, 10.2   # 688 inner ring shoulder, tables; measure
PBRG_STATIC_N, PBRG_OD = 1370.0, 22.0   # 608ZZ, bcprecision.com, pinion rod
BRG_SHARE_MAX = 0.25
BRG_SHOCK_MAX = 0.50
CHEEK_T = 8.0
SEAT_LIP = CHEEK_T - BRG_W   # 3 mm inner lip; bearing pressed in from outside
INNER_GAP = 25.0
WASHER = 0.5
FLOAT = 0.5                  # how far a part may move along its rod
AX_CLEAR = 1.0               # air I want between parts that overlap across
MIN_WEB = 5.0
DRUM_TO_TEETH = 2.0
SHAFT_SHORT, SHAFT_LONG = 64.0, 104.0
COLLAR_W, COLLAR_D = 9.0, 20.0   # 2920-0001-4008 size not on its page; larger case
SPACER_T, SPACER_D = 1.0, 10.0   # acetal 8 x 10 x 1, listed on the rod's page
SPACER_FILED = 9.4           # filed down so it clears the smallest inner ring
CLIP_T = 0.7                 # rod page: 4.0 to clip's far side, 3.3 beyond it
CLIP_SEAT = 4.0              # rod's end to the clip's bearing side, rod page
END_OUT_C = 4.0              # coupon rod's end outside C's outer face
RATCHET_HUB_R = 8.0
RATCHET_TIP_R, RATCHET_TEETH = 22.0, 30    # 30 teeth (v9), was 36
RATCHET_FACE, RATCHET_H = 12.0, 2.5
RATCHET_HUB = 22.0
CRANK_HUB = 24.0           # longer than v8 (20): the catch is harder at 30 teeth
SS_LEN, SS_PITCH = 4.0, 0.7  # pinion set screw M4 x 4
FLAT_FROM_AXIS = REX_HEX / 2
GIVE_FENCE = 1.9             # mm the rig must give under the fence weight,
                             # read at the TOP of a lift
GIVE_MAX = 5.0               # the bench program stops if the give is more
SETTLE = 3.0                 # what a bag may settle when set down
WEDGE_SLOPE = 0.25           # rise per mm pushed
WEDGE_TRAVEL = 40.0
WEDGE_MU = 0.4               # not measured; taken high
CENTRE_TOL = 0.2

checks = []
def check(name, ok, text):
    checks.append(ok)
    print(f"[{'ok ' if ok else 'BAD'}] {name}: {text}")

check("line wide enough for a drum", min(LINE_DS) >= LINE_MIN_OK,
      f"least line {min(LINE_DS)} mm, refused under {LINE_MIN_OK}")
print(f"      drum {DRUM_R:.2f} mm; drum for a measured line:")
for d in (0.39, 0.40, 0.41, 0.43, 0.45, 0.48, 0.50):
    r = drum_for(d)
    print(f"        {d:.2f} mm -> drum {r:.2f}, lip {FLANGE_R-r:.2f} = {(FLANGE_R-r)/d:.1f} lines")

r_pin, r_gear = M * Z_PIN / 2, M * Z_GEAR / 2
a0 = r_pin + r_gear
ra1, ra2 = r_pin + M, r_gear + M
rb1, rb2 = r_pin * math.cos(ALPHA), r_gear * math.cos(ALPHA)

def contact_ratio(a):
    aw = math.acos((rb1 + rb2) / a)
    return (math.sqrt(ra1**2 - rb1**2) + math.sqrt(ra2**2 - rb2**2)
            - a * math.sin(aw)) / (math.pi * M * math.cos(ALPHA))

check("centre distance", abs(a0 - 24.0) < 1e-9, f"{a0:.1f} mm, both seats in each cheek of one print")
eps0, eps1 = contact_ratio(a0), contact_ratio(a0 + CENTRE_TOL)
check("contact ratio if the print is off", eps1 >= 1.3,
      f"{eps0:.2f} at 24.0 mm, {eps1:.2f} at {a0+CENTRE_TOL:.1f} mm")
web = a0 - BRG_OD / 2 - PBRG_OD / 2
check("cheek between the two seats", web >= MIN_WEB, f"{web:.1f} mm between a 16 and a 22 mm seat")

# Along the shafts. x from the inner face of cheek B.
pin_len = PIN_HUB_W + PIN_FACE
side = (INNER_GAP - pin_len) / 2
check("pinion between the cheeks", side >= WASHER + FLOAT,
      f"{pin_len:.0f} mm in {INNER_GAP:.0f}: {side:.1f} mm a side")
hub_x0, teeth_x0 = side, side + PIN_HUB_W
flange_x1 = teeth_x0 - DRUM_TO_TEETH
drum_len = 2 * FLANGE_T + DRUM_W
drum_x0 = flange_x1 - drum_len
check("drum inside cheek B", drum_x0 >= WASHER, f"drum and flanges x {drum_x0:.1f} to {flange_x1:.1f}")
tip_reach = a0 - ra1
across = FLANGE_R > tip_reach - AX_CLEAR
along = teeth_x0 - flange_x1 - 2 * FLOAT
check("drum flange clear of the pinion's teeth", (not across) or along >= AX_CLEAR,
      f"they overlap across, so along the rods {along:.1f} mm with both parts at their worst")
clear_hub = a0 - FLANGE_R - PIN_HUB_D / 2
check("flange clear of the pinion hub", clear_hub >= 1.0 - 1e-9, f"{clear_hub:.2f} mm")
lip = FLANGE_R - DRUM_R
check("flange lip over the line", lip >= LIP_MIN_LINES * max(LINE_DS),
      f"{lip:.2f} mm = {lip/min(LINE_DS):.1f} lines of {min(LINE_DS)}, "
      f"{lip/max(LINE_DS):.1f} of {max(LINE_DS)}")
coupon_x1 = teeth_x0 + COUPON_FACE_MAX
check("widest coupon inside the pinion face", coupon_x1 <= teeth_x0 + PIN_FACE + 1e-9,
      f"coupon x {teeth_x0:.1f} to {coupon_x1:.1f}")

# Rod ends
need_short = COLLAR_W + SPACER_T + 2 * CHEEK_T + INNER_GAP + END_OUT_C
check("coupon rod: clip on C, spacer and collar on B", need_short <= SHAFT_SHORT,
      f"needs {need_short:.1f} of {SHAFT_SHORT:.0f} mm, cut at the plain end only")
check("E-clip seats on C's 688", abs(END_OUT_C - CLIP_SEAT) <= 0.3,
      f"rod {END_OUT_C} mm out of C, clip's bearing side {CLIP_SEAT} mm from the end; "
      "688 flush with C; collar on B set by hand against the spacer")
check("spacer on the inner ring only", SPACER_FILED <= BRG_INNER_LO - 0.1 and SPACER_T >= 0.5,
      f"{SPACER_D:.1f} mm spacer filed to {SPACER_FILED} against a ring of {BRG_INNER_LO} to "
      f"{BRG_INNER_HI} mm")
check("seat lip behind each 688", SEAT_LIP >= 2.0, f"{SEAT_LIP:.0f} mm lip, bearing flush outside")
rt0 = (RATCHET_HUB - RATCHET_FACE) / 2
check("two collars outside B clear of each other", COLLAR_D + AX_CLEAR <= a0,
      f"{COLLAR_D:.0f} mm across each, rods {a0:.0f} apart")
need_long = COLLAR_W + SPACER_T + 2 * CHEEK_T + INNER_GAP + RATCHET_HUB + 1 + CRANK_HUB
check("pinion rod: collar outside B, crank's screw at the end", need_long <= SHAFT_LONG,
      f"needs {need_long:.0f} of {SHAFT_LONG:.0f} mm")
rt_across = RATCHET_TIP_R + REX_ROUND / 2 > a0 - AX_CLEAR
check("ratchet teeth clear of the coupon rod's end and clip",
      (not rt_across) or rt0 - END_OUT_C >= AX_CLEAR - 1e-9,
      f"rod ends {END_OUT_C} mm outside C, teeth start {rt0:.0f} mm out")

head_under = PIN_HUB_D / 2 - (FLAT_FROM_AXIS + SS_LEN)
engaged = FLAT_FROM_AXIS + SS_LEN - PIN_BORE / 2   # thread runs from the bore out
check("M4 x 4 set screw in the pinion hub", 0 <= head_under <= 1.0 and engaged / SS_PITCH >= 5 - 1e-9,
      f"head {head_under:.1f} mm under the skin, {engaged/SS_PITCH:.1f} threads in {engaged:.1f} mm")

# Fence from the line's width: 10 MPa on the drum
print("      line d | fence N m | 10 MPa pull N | kg | reaches 5 mm coupon's last step")
fences = {}
for d in LINE_DS:
    rc = DRUM_R + d / 2
    T = PRINT_ALLOW * 2 * DRUM_R * d / 2
    fences[d] = min(TQ_CAP, T * rc / 1000)
    print(f"      {d:.3f} | {fences[d]:.3f} | {T:.0f} | {T/G:.2f} | {fences[d] >= COUPON_LAST_TQ}")
check("fence reaches the last step for every line in range", min(fences.values()) >= COUPON_LAST_TQ,
      f"least fence {min(fences.values()):.3f} N m against {COUPON_LAST_TQ}")
D_W = max(LINE_DS, key=lambda d: fences[d] / (DRUM_R + d / 2))
TQ = fences[D_W]
r_cord = DRUM_R + D_W / 2
T_line = TQ * 1000 / r_cord
kg_top = T_line / G
check("line at the fence, steady", kg_top <= CORD_STEADY_MAX * LINE_RATING_KG,
      f"{kg_top:.2f} kg = {kg_top/LINE_RATING_KG*100:.0f} % of {LINE_RATING_KG:.1f} kg")
Ft = TQ * 1000 / r_gear
Fn = Ft / math.cos(ALPHA)
T_pin = TQ * Z_PIN / Z_GEAR
hand = T_pin * 1000 / CRANK_R
check("hand on the crank at the fence", hand <= HAND_N_MAX, f"pinion {T_pin:.3f} N m, {hand:.1f} N")

ri = REX_ROUND / 2 + 0.2
J = math.pi / 2 * (DRUM_R**4 - ri**4)
tau = TQ * 1000 * DRUM_R / J
check("printed ring, drum to teeth", tau <= PRINT_ALLOW, f"{tau:.2f} MPa of shear")
F_flat = TQ * 1000 / (6 * FLAT_ARM)
s_all = F_flat / (FLAT_BAND * (drum_len + COUPON_FACE_DEFAULT + DRUM_TO_TEETH))
s_drum = F_flat / (FLAT_BAND * drum_len)
check("hex flats, coupon and drum", s_all <= PRINT_ALLOW, f"{F_flat:.0f} N, {s_all:.1f} MPa")
check("hex flats under the drum alone", s_drum <= PRINT_ALLOW, f"{s_drum:.1f} MPa")
p_drum = max(2 * (fences[d] * 1000 / (DRUM_R + d / 2)) / (2 * DRUM_R * d) for d in LINE_DS)
check("line on the drum at the fence", p_drum <= PRINT_ALLOW + 1e-9, f"{p_drum:.1f} MPa")

# Ratchet: root = whole pitch on the root circle, back straight from tip to
# the next face's foot, so the space is a wedge p*y/H wide at height y.
root_r = RATCHET_TIP_R - RATCHET_H
ROOT = 2 * math.pi * root_r / RATCHET_TEETH
drop = (1 / RATCHET_TEETH) * (Z_PIN / Z_GEAR) * 2 * math.pi * r_cord
check("ratchet tooth root on its root circle", ROOT >= 3.4,
      f"{ROOT:.2f} mm a tooth at r {root_r}; run-back {drop:.2f} mm of line a tooth")
PAWL_L = 20.0                # contact to pivot along the tangent
PAWL_T = 11.0                # pawl thickness; only this much of the 12 mm face is counted
PAWL_W = 8.0                 # body section across
PAWL_BOSS_R = 6.0            # pawl's eye round the pin
PIN4_D = 4.0                 # steel dowel 4 mm, maker not chosen
LEAN = math.radians(22)      # tooth face leans back under the nose
MU_PAWL = 0.4                # printed on printed, not measured; taken high
NOSE_LO, NOSE_HI = 1.0, 2.0  # nose bears on the face this far over the root
NOSE_TOL = 0.2               # where the stop pin may really put the nose
NOSE_AIR = 0.4               # air between nose and the next tooth's back
CHEEK_BOSS = 5.5             # printed on C, the pawl sits on it
PLATE_T, POST_W, POST_D = 4.0, 16.0, 12.0
STOP_ARM = 9.0               # stop pin from the pawl pin, on the tail
PAWL_G = 0.003 * G           # pawl about 3 g (review's estimate, not weighed)
# Spring: Lee Spring LTR015B05S, leespring.com: 0.0389 N mm per degree,
# 10.51 N mm at its 270 degree maximum, 4.32 mm inside, 5.75 coils.
SPR_RATE, SPR_MAX_NMM, SPR_ID, SPR_COILS = 0.0389, 10.51, 4.32, 5.75
SPR_WIND = 100.0             # degrees wound in at rest
SPRING_SHARE_MAX = 0.85

def tooth_share(k, y, mu=0.0, w=PAWL_T):
    """Tooth root, push at height y, share of 10 MPa. The outward pull
    Ft*tan(lean) acts ROOT/2 + y*tan ahead of the root's middle."""
    Ftt = k * T_pin * 1000 / (root_r + y)
    t = math.tan(LEAN)
    Fr = Ftt * max(0.0, t - mu) / (1 + mu * t)
    Mb = Ftt * y + Fr * (ROOT / 2 + y * t)
    return (Mb / (w * ROOT**2 / 6) + Fr / (w * ROOT)) / PRINT_ALLOW

def nose_share(k, y):
    """Nose stub: push at height y, every section above it to the tip circle."""
    F = k * T_pin * 1000 / (root_r + y) / math.cos(LEAN)
    worst = 0.0
    for i in range(1, 201):
        yy = y + (RATCHET_H - y) * i / 200
        wy = ROOT * yy / RATCHET_H - NOSE_AIR
        worst = max(worst, 6 * F * (yy - y) / (PAWL_T * wy**2))
    return worst / PRINT_ALLOW

BAND = (NOSE_LO - NOSE_TOL, NOSE_LO, (NOSE_LO + NOSE_HI) / 2, NOSE_HI)

def catch_loads(k):
    """Share of its limit for each part at a catch of factor k (1.0 = at limit)."""
    Tc = k * T_pin
    Fp = Tc * 1000 / (root_r + NOSE_LO - NOSE_TOL)   # most force: lowest contact
    Fc = k * (T_line + Fn)
    return {
        "ratchet hex bore": Tc * 1000 / (hexf * RATCHET_HUB) / PRINT_ALLOW,
        "crank hex bore (slip test)": Tc * 1000 / (hexf * CRANK_HUB) / PRINT_ALLOW,
        "ratchet tooth, leaning face, no friction": max(tooth_share(k, y) for y in BAND),
        "pawl nose stub": max(nose_share(k, y) for y in BAND),
        "coupon rod bending": 32 * (Fc * span / 4) / (math.pi * SHAFT_D_CALC**3) / STEEL_ALLOW,
        "pinion rod at the ratchet": 32 * Fp * over / (math.pi * SHAFT_D_CALC**3) / STEEL_ALLOW,
        "688ZZ coupon rod": k * Fw / BRG_STATIC_N / BRG_SHOCK_MAX,
        "608ZZ pinion rod": (k * Fn + Fp * (1 + over / span)) / PBRG_STATIC_N / BRG_SHOCK_MAX,
        "printed 688 seat": k * Fw / (BRG_OD * BRG_W) / PRINT_ALLOW,
        "knotted line": k * kg_top / LINE_RATING_KG / KNOT_MAX,
    }

span = INNER_GAP + CHEEK_T
xB, xC = -CHEEK_T / 2, INNER_GAP + CHEEK_T / 2
x_drum = drum_x0 + drum_len / 2
x_teeth = teeth_x0 + COUPON_FACE_DEFAULT / 2
FB = T_line * (xC - x_drum) / span + Fn * (xC - x_teeth) / span
FC = T_line * (x_drum - xB) / span + Fn * (x_teeth - xB) / span
Fw = max(FB, FC)
over = CHEEK_T / 2 + RATCHET_HUB / 2
hexf = 6 * FLAT_ARM * FLAT_BAND

def factor(give):
    return 1 + math.sqrt(1 + 2 * drop / give)

CATCH = factor(GIVE_FENCE)
print(f"      catch factor {CATCH:.2f} if the rig gives {GIVE_FENCE} mm at the top of a lift")
worst_give = 0.0
for name, share in catch_loads(CATCH).items():
    lo, hi = 0.01, 50.0
    if catch_loads(factor(hi))[name] > 1:
        g = float("inf")
    elif catch_loads(factor(lo))[name] <= 1:
        g = 0.0
    else:
        for _ in range(60):
            mid = (lo + hi) / 2
            if catch_loads(factor(mid))[name] > 1:
                lo = mid
            else:
                hi = mid
        g = hi
    worst_give = max(worst_give, g)
    check(f"{name} at a catch", share <= 1.0, f"{share*100:.0f} %, needs give >= {g:.2f}")
check("give rule covers every part", GIVE_FENCE >= worst_give,
      f"{GIVE_FENCE} mm read at the top against {worst_give:.2f} mm, the tightest part")
print("      tooth along the band (no friction / mu 0.4), %: "
      + ", ".join(f"{y:.1f} mm {tooth_share(CATCH, y)*100:.0f}/{tooth_share(CATCH, y, MU_PAWL)*100:.0f}"
                  for y in BAND))
print(f"      the whole 12 mm face would give {max(tooth_share(CATCH, y, 0, RATCHET_FACE) for y in BAND)*100:.0f} %; "
      f"tooth {ROOT*(1-NOSE_HI/RATCHET_H):.2f} mm thick at the top of the band")
T_catch = CATCH * T_pin
slip_kg = T_catch / (G * CRANK_R / 1000)
print(f"      line on the drum in a catch: {CATCH*p_drum:.0f} MPa (drum spent with its coupon)")
print(f"      slip test: {T_catch:.2f} N m, {slip_kg*1000:.0f} g hung {CRANK_R:.0f} mm out on a level "
      "crank, pawl lifted, coupon out, pinion teeth held")
knot_kg = CATCH * kg_top
check("knot test on the big scale", knot_kg <= H110_KG * 0.8,
      f"hang {knot_kg:.1f} kg on the knotted line from a fixed hook, 1 min, H-110")

# Pawl at the catch
F_lo = T_catch * 1000 / (root_r + NOSE_LO - NOSE_TOL)
F_n = F_lo / math.cos(LEAN)                    # square to the face
s_nose_p = F_n / (PAWL_T * (NOSE_HI - NOSE_LO))
check("nose on the tooth face", s_nose_p <= PRINT_ALLOW,
      f"{F_n:.0f} N over {PAWL_T:.0f} x {NOSE_HI-NOSE_LO:.1f} mm: {s_nose_p:.1f} MPa")
w_tip = ROOT - NOSE_AIR
print(f"      nose: {w_tip:.2f} mm wide at the tip circle, {ROOT*NOSE_LO/RATCHET_H-NOSE_AIR:.2f} mm "
      f"at its end {NOSE_LO} mm over the root")
# Pawl-in, moments about the pin. a = how far the pin stands outside the push.
mu_in = []
for y in (NOSE_LO, NOSE_HI):
    a = RATCHET_TIP_R - (root_r + y)
    t = math.tan(LEAN)
    mu_in.append((PAWL_L * t + a) / (PAWL_L - a * t))
check("face draws the pawl in, by moments about the pin", min(mu_in) > MU_PAWL,
      f"in up to mu {min(mu_in):.2f} (top of band) to {max(mu_in):.2f} (bottom), against {MU_PAWL}")
# The in-draw is taken by the tail on the stop pin.
a_lo = RATCHET_TIP_R - (root_r + NOSE_LO - NOSE_TOL)
m_in = F_n * (PAWL_L * math.sin(LEAN) + a_lo * math.cos(LEAN))
F_stop = m_in / STOP_ARM
check("tail on the stop pin", F_stop / (PIN4_D * PAWL_T) <= PRINT_ALLOW,
      f"{m_in:.0f} N mm of in-draw at mu 0, {F_stop:.0f} N on the pin, "
      f"{F_stop/(PIN4_D*PAWL_T):.1f} MPa on the tail")
# Body lies outside the tips; the push runs beside its middle.
body_mid = RATCHET_TIP_R + AX_CLEAR + PAWL_W / 2
off = body_mid - (root_r + NOSE_LO - NOSE_TOL)
s_body = F_n * off / (PAWL_T * PAWL_W**2 / 6) + F_n / (PAWL_T * PAWL_W)
check("pawl body bent by the push", s_body <= PRINT_ALLOW,
      f"body middle {body_mid:.0f} mm out, push {off:.1f} mm beside it: {s_body:.1f} MPa")
eye = PAWL_BOSS_R - PIN4_D / 2
check("pawl eye round the pin", F_n / (2 * eye * PAWL_T) <= PRINT_ALLOW
      and F_n / (PIN4_D * PAWL_T) <= PRINT_ALLOW,
      f"wall {eye:.0f} mm: {F_n/(2*eye*PAWL_T):.1f} MPa tearing, {F_n/(PIN4_D*PAWL_T):.1f} on the pin")
span4 = FLOAT + PAWL_T + WASHER + PLATE_T / 2 + CHEEK_T / 2
s_pin4 = 32 * (max(F_n, F_stop) * span4 / 4) / (math.pi * PIN4_D**3)
check("pawl pin and stop pin, held both ends", s_pin4 <= STEEL_ALLOW,
      f"{max(F_n, F_stop):.0f} N mid span {span4:.1f} mm: {s_pin4:.0f} MPa")
p_plate = max(F_n, F_stop) / 2 / (PIN4_D * PLATE_T)
check("pins in the outer plate", p_plate <= PRINT_ALLOW, f"{p_plate:.1f} MPa over {PLATE_T:.0f} mm")
# Post in line with the push beyond the stop pin, so the plate is in
# compression; layers of a flat-printed cheek lie across it.
post_arm = CHEEK_BOSS + FLOAT + PAWL_T + WASHER + PLATE_T / 2
s_post = (F_n + F_stop) / 2 * post_arm / (POST_W * POST_D**2 / 6)
check("plate's post from cheek C, across its layers", s_post <= PRINT_ALLOW_Z,
      f"{(F_n+F_stop)/2:.0f} N at {post_arm:.1f} mm on {POST_W:.0f} x {POST_D:.0f}: {s_post:.1f} MPa "
      f"against {PRINT_ALLOW_Z}")
plate_out = CHEEK_BOSS + FLOAT + PAWL_T + WASHER + PLATE_T
check("plate clear of the crank", RATCHET_HUB + 1 - plate_out >= AX_CLEAR,
      f"plate to {plate_out:.1f} mm out of C, crank from {RATCHET_HUB+1:.0f}")
pawl_x = (CHEEK_BOSS, CHEEK_BOSS + FLOAT + PAWL_T)
check("pawl inside the tooth band along the rod", pawl_x[0] >= rt0 and pawl_x[1] <= rt0 + RATCHET_FACE,
      f"pawl {pawl_x[0]} to {pawl_x[1]} mm out of C with its float, teeth {rt0:.0f} to "
      f"{rt0+RATCHET_FACE:.0f}")
pivot_r = math.hypot(RATCHET_TIP_R, PAWL_L)
boss_in = pivot_r - PAWL_BOSS_R
check("pawl eye clear of the tips", boss_in - RATCHET_TIP_R >= AX_CLEAR,
      f"pivot {pivot_r:.1f} mm from the pinion axis, eye's inner edge {boss_in:.1f}")
post_far = PAWL_L + STOP_ARM + PIN4_D / 2 + 1 + POST_D
reach = math.hypot(RATCHET_TIP_R, post_far) + 3
d_rod = math.hypot(a0 + PAWL_L, RATCHET_TIP_R)
check("pawl clear of the coupon rod's end", d_rod - PAWL_BOSS_R - COLLAR_D / 2 >= AX_CLEAR,
      f"pivot on the side away from the rod, {d_rod:.0f} mm from it")
print(f"      cheek C reaches {reach:.0f} mm from the pinion axis on the pawl's side: stop pin "
      f"{STOP_ARM:.0f} mm past the pawl pin, post beyond it to {post_far:.0f} mm along the tangent")
pin4_len = CHEEK_T - 1.5 + plate_out
print(f"      two 4 x {pin4_len:.0f} mm dowels (pawl and stop), 6.5 mm into C, flush with the plate")
# Spring on the pawl pin, far leg on the stop pin
lift_deg = math.degrees(RATCHET_H / PAWL_L)
wind_max = SPR_WIND + lift_deg
id_wound = SPR_ID * SPR_COILS / (SPR_COILS + wind_max / 360)
spr_nmm = SPR_RATE * wind_max
F_spr = SPR_RATE * SPR_WIND / PAWL_L
check("spring bore over the 4 mm pin when wound most", id_wound >= PIN4_D + 0.1,
      f"{wind_max:.0f} deg wound, bore {id_wound:.2f} mm")
check("spring under its share", spr_nmm <= SPRING_SHARE_MAX * SPR_MAX_NMM,
      f"{spr_nmm:.1f} N mm = {spr_nmm/SPR_MAX_NMM*100:.0f} % of {SPR_MAX_NMM}")
check("spring beats the pawl's weight either way up", F_spr >= 3 * PAWL_G,
      f"{F_spr:.2f} N at the nose against {PAWL_G:.2f} N of weight")
t_run = math.sqrt(2 * drop / 1000 / G) * 1000
t_fall = 3.0 * math.sqrt((RATCHET_H - NOSE_LO) / 2.5 * 0.5 / max(F_spr - PAWL_G, 1e-6))
check("nose down before the next face arrives", t_fall <= 0.5 * t_run,
      f"about {t_fall:.0f} ms to drop {RATCHET_H-NOSE_LO} mm (scaled from 3 ms at 0.5 N for 2.5 mm) "
      f"against {t_run:.0f} ms for the line to run back a tooth in free fall")
# Step travel and setting down
coupon_turns = PINION_TURNS * Z_PIN / Z_GEAR
lift = coupon_turns * 2 * math.pi * r_cord
check("every coupon tooth meshes in a step", coupon_turns >= 1.0, f"{coupon_turns:.2f} coupon turns")
check("line lies in one layer", DRUM_W / max(LINE_DS) >= coupon_turns + 2 + 1,
      f"{DRUM_W:.0f} mm takes {DRUM_W/max(LINE_DS):.0f} turns")
rise = WEDGE_SLOPE * WEDGE_TRAVEL
check("wedges lift the weight off the line", rise >= GIVE_MAX + SETTLE,
      f"{rise:.0f} mm rise for a give up to {GIVE_MAX} mm and {SETTLE} mm of settling")
W = max(kg_top, TQ_CAP * 1000 / (DRUM_R + min(LINE_DS) / 2) / G) * G
push = W * (WEDGE_SLOPE + 2 * WEDGE_MU) / (1 - WEDGE_SLOPE * WEDGE_MU)
print(f"      push on the wedges: {push:.0f} N to raise {W/G:.1f} kg at mu {WEDGE_MU}: a bar clamp")
fwd_teeth = (RATCHET_H - NOSE_LO + NOSE_TOL) * math.tan(LEAN) + 0.3
fwd_line = fwd_teeth / RATCHET_TIP_R * (Z_PIN / Z_GEAR) * r_cord
print(f"      set-down: wedges clamped until the line hangs slack, crank turned forward "
      f"{math.degrees(fwd_teeth/RATCHET_TIP_R):.1f} deg ({fwd_teeth:.2f} mm at the teeth, "
      f"{fwd_line:.2f} mm of line) so the face clears the nose, then the pawl is lifted")
print(f"      lift {lift:.0f} mm a step; blocks stacked to under {lift+TRAY_GAP:.0f} mm")
print(f"FOR gear_coupon.py v8: drum {DRUM_R:.2f} mm; fences "
      + ", ".join(f"{fences[d]:.3f} N m at {d}" for d in LINE_DS)
      + f"; give {GIVE_FENCE} to {GIVE_MAX} mm at the top; slip test at {T_catch:.2f} N m; knot "
      f"test {knot_kg:.1f} kg; line floor {LINE_MIN_OK}; turn forward before lifting the pawl.")
print("OPEN: collar size; E-clip width; 688 ring; line width; pins' maker; printed "
      "friction; pawl mass; cradle; line's share of give.")
ok = all(checks)
print("gear rig fits:", ok)
raise SystemExit(0 if ok else 1)
