"""Layout of the rig for my wrist gear test (bench/gear_coupon.py).

A person turns a steel pinion (KHK SS1-20) with a crank. It drives a printed
28 tooth coupon on a second shaft. A drum printed in one piece with the coupon
winds a line that lifts a weight. Nothing here is built or measured.
These are sums on the drawing only.

Version 7 (review of v6): coupon rod held both ways, by the REX rod's own
E-clip on C's 688 and a 20 x 9 collar over an 8 x 10 x 1 acetal spacer on
B's; both 688s pressed flush from outside onto a 3 mm lip; ratchet tips at
22 mm so a 3.40 mm root fits 36 teeth; the line measured as it lies (20 turns
on the 8 mm rod under 2 kg, divided by 20) sets the drum, and a line under
0.387 mm is refused; set screw threads counted on the 3.5 mm it sits in; the
3.3 mm hole drilled on a drill press, hub in a V-block, file test first;
wedges pushed by a bar clamp.

Version 8 draws the pawl, which v7 left open. It hangs on a 4 mm steel pin
held at both ends: pressed into cheek C through a 5.5 mm boss printed on the
cheek, and through a printed plate on a post outside the pawl. The pivot is on
the tangent to the tip circle, 20 mm from the tooth it holds, on the side away
from the coupon rod, so the tooth's push runs along the pawl. The tooth face
leans back 25 degrees under the nose so the push draws the pawl in even at a
friction of 0.4, which is not measured. The nose bears on the face from 0.5 mm
over the root to 0.5 mm under the tip; the pin, eye and plate are sized for
the push at the lowest of that, 82 N. The tooth's own check still puts the
whole push at the tip. The pin's maker and the spring are not chosen.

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
COUPON_LAST_TQ = 0.794       # N m, 5 mm coupon's last step (gear_coupon v5)

# Line: PowerPro Spectra 65 lb, ordered. Measure it as it lies and type the
# width here; until then plan for the sellers' range.
LINE_MEASURED = None         # mm, from 20 turns on the 8 mm rod / 20
LINE_MIN_OK = 0.387          # below this no drum fits under the flange
LINE_RATING_KG = 65 * 0.4536
CORD_STEADY_MAX = 0.50
KNOT_MAX = 0.60              # catch load on a knotted line, share of rating
H110_KG = 50.0               # the big hanging scale, reads the knot test
TQ_CAP = 0.85                # N m at the coupon: the fence never goes higher
PRINT_ALLOW = 10.0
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
# Ends of the rods (v7)
COLLAR_W, COLLAR_D = 9.0, 20.0   # 2920-0001-4008 size not on its page; larger case
SPACER_T, SPACER_D = 1.0, 10.0   # acetal 8 x 10 x 1, listed on the rod's page
CLIP_T = 0.7                 # rod page: 4.0 to clip's far side, 3.3 beyond it
END_OUT_C = 4.0              # coupon rod's end outside C's outer face
RATCHET_HUB_R = 8.0
RATCHET_TIP_R, RATCHET_TEETH = 22.0, 36    # tips out from 20 (v7)
RATCHET_FACE, RATCHET_ROOT, RATCHET_H = 12.0, 3.4, 2.5
RATCHET_HUB = 22.0
CRANK_HUB = 20.0
# Pinion set screw: M4 x 4 cup point, middle of the hub
SS_LEN, SS_PITCH = 4.0, 0.7
FLAT_FROM_AXIS = REX_HEX / 2
# Catch
GIVE_FENCE = 1.9             # mm the rig must give under the fence weight,
                             # read at the TOP of a lift
GIVE_MAX = 5.0               # the bench program stops if the give is more
SETTLE = 3.0                 # what a bag may settle when set down
# Wedges for setting down, pushed by a bar clamp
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
for d in (0.38, 0.39, 0.40, 0.41, 0.43, 0.45, 0.48, 0.50):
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
      f"{pin_len:.0f} mm in {INNER_GAP:.0f}: {side:.1f} mm a side, washer and shims leave {FLOAT} mm free")
hub_x0, teeth_x0 = side, side + PIN_HUB_W
flange_x1 = teeth_x0 - DRUM_TO_TEETH
drum_len = 2 * FLANGE_T + DRUM_W
drum_x0 = flange_x1 - drum_len
check("drum inside cheek B", drum_x0 >= WASHER,
      f"drum and flanges x {drum_x0:.1f} to {flange_x1:.1f}")
tip_reach = a0 - ra1
across = FLANGE_R > tip_reach - AX_CLEAR
along = teeth_x0 - flange_x1 - 2 * FLOAT
check("drum flange clear of the pinion's teeth",
      (not across) or along >= AX_CLEAR,
      f"flange r {FLANGE_R} vs tips at {tip_reach:.0f} mm: they overlap across, "
      f"so along the rods {along:.1f} mm with both parts at their worst")
clear_hub = a0 - FLANGE_R - PIN_HUB_D / 2
check("flange clear of the pinion hub", clear_hub >= 1.0 - 1e-9, f"{clear_hub:.2f} mm")
lip = FLANGE_R - DRUM_R
check("flange lip over the line", lip >= LIP_MIN_LINES * max(LINE_DS),
      f"{lip:.2f} mm = {lip/min(LINE_DS):.1f} lines of {min(LINE_DS)}, "
      f"{lip/max(LINE_DS):.1f} of {max(LINE_DS)}")
line_to_hub = a0 - (DRUM_R + max(LINE_DS)) - PIN_HUB_D / 2
print(f"      line's skin to the turning pinion hub: {line_to_hub:.2f} mm")
coupon_x1 = teeth_x0 + COUPON_FACE_MAX
check("widest coupon inside the pinion face", coupon_x1 <= teeth_x0 + PIN_FACE + 1e-9,
      f"coupon x {teeth_x0:.1f} to {coupon_x1:.1f}; beside the teeth any collar stays under "
      f"r {tip_reach - AX_CLEAR:.0f} mm")

# Rod ends (v7): bearings flush outside, clip on C's inner ring, collar on B's
need_short = COLLAR_W + SPACER_T + 2 * CHEEK_T + INNER_GAP + END_OUT_C
out_B = SHAFT_SHORT - need_short + COLLAR_W + SPACER_T
check("coupon rod: clip on C, spacer and collar on B", need_short <= SHAFT_SHORT,
      f"needs {need_short:.1f} of {SHAFT_SHORT:.0f} mm; {out_B:.1f} mm stand out of B "
      f"(spacer and collar on it), may be cut at the plain end only")
check("coupon rod held both ways", CLIP_T > 0 and COLLAR_W > 0,
      "clip stops it toward B, collar toward C; each pushes its 688 onto the seat's inner lip")
check("spacer on the inner ring only", SPACER_D <= BRG_INNER_HI and SPACER_T >= 0.5,
      f"{SPACER_D:.1f} mm against {BRG_INNER_LO} to {BRG_INNER_HI} mm in the tables: measure "
      f"the ring; file the spacer under it if wider")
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
      f"rod ends {END_OUT_C} mm outside C, clip to {CLIP_T}, teeth start {rt0:.0f} mm out")

# Pinion set screw
head_under = PIN_HUB_D / 2 - (FLAT_FROM_AXIS + SS_LEN)
engaged = FLAT_FROM_AXIS + SS_LEN - PIN_BORE / 2   # thread runs from the bore out
check("M4 x 4 set screw in the pinion hub", 0 <= head_under <= 1.0 and engaged / SS_PITCH >= 5 - 1e-9,
      f"head {head_under:.1f} mm under the skin, {engaged/SS_PITCH:.1f} threads in the "
      f"{engaged:.1f} mm it sits in, at x {hub_x0+PIN_HUB_W/2:.1f} (hub's middle)")

# Fence from the line's width: 10 MPa on the drum
print("      line d | fence N m | 10 MPa pull N | kg | reaches 5 mm coupon's last step")
fences = {}
for d in LINE_DS:
    rc = DRUM_R + d / 2
    T = PRINT_ALLOW * 2 * DRUM_R * d / 2
    fences[d] = min(TQ_CAP, T * rc / 1000)
    print(f"      {d:.3f}  | {fences[d]:.3f}     | {T:.0f}     | {T/G:.2f}| {fences[d] >= COUPON_LAST_TQ}")
check("fence reaches the last step for every line in range",
      min(fences.values()) >= COUPON_LAST_TQ,
      f"least fence {min(fences.values()):.3f} N m against {COUPON_LAST_TQ}")
D_W = max(LINE_DS, key=lambda d: fences[d] / (DRUM_R + d / 2))
TQ = fences[D_W]
r_cord = DRUM_R + D_W / 2
T_line = TQ * 1000 / r_cord
kg_top = T_line / G
check("line at the fence, steady", kg_top <= CORD_STEADY_MAX * LINE_RATING_KG,
      f"{kg_top:.2f} kg = {kg_top/LINE_RATING_KG*100:.0f} % of {LINE_RATING_KG:.1f} kg, "
      f"worst line {D_W}")
Ft = TQ * 1000 / r_gear
Fn = Ft / math.cos(ALPHA)
T_pin = TQ * Z_PIN / Z_GEAR
hand = T_pin * 1000 / CRANK_R
check("hand on the crank at the fence", hand <= HAND_N_MAX,
      f"pinion {T_pin:.3f} N m, {hand:.1f} N on {CRANK_R:.0f} mm")

# Printed parts, steady
ri = REX_ROUND / 2 + 0.2
J = math.pi / 2 * (DRUM_R**4 - ri**4)
tau = TQ * 1000 * DRUM_R / J
check("printed ring, drum to teeth", tau <= PRINT_ALLOW, f"{tau:.2f} MPa of shear")
F_flat = TQ * 1000 / (6 * FLAT_ARM)
s_all = F_flat / (FLAT_BAND * (drum_len + COUPON_FACE_DEFAULT + DRUM_TO_TEETH))
s_drum = F_flat / (FLAT_BAND * drum_len)
check("hex flats, coupon and drum", s_all <= PRINT_ALLOW, f"{F_flat:.0f} N a flat, {s_all:.1f} MPa")
check("hex flats under the drum alone", s_drum <= PRINT_ALLOW, f"{s_drum:.1f} MPa over {drum_len:.0f} mm")
p_drum = max(2 * (fences[d] * 1000 / (DRUM_R + d / 2)) / (2 * DRUM_R * d) for d in LINE_DS)
check("line on the drum at the fence", p_drum <= PRINT_ALLOW + 1e-9, f"{p_drum:.1f} MPa")

# Catch, from the rig. Every catch load as a function of the factor.
drop = (1 / RATCHET_TEETH) * (Z_PIN / Z_GEAR) * 2 * math.pi * r_cord
root_r = RATCHET_TIP_R - RATCHET_H
pitch_root = 2 * math.pi * root_r / RATCHET_TEETH
check("ratchet tooth root fits its root circle", pitch_root >= RATCHET_ROOT - 1e-9,
      f"{pitch_root:.2f} mm a tooth at r {root_r} for a {RATCHET_ROOT} mm root")
span = INNER_GAP + CHEEK_T
xB, xC = -CHEEK_T / 2, INNER_GAP + CHEEK_T / 2
x_drum = drum_x0 + drum_len / 2
x_teeth = teeth_x0 + COUPON_FACE_DEFAULT / 2
FB = T_line * (xC - x_drum) / span + Fn * (xC - x_teeth) / span
FC = T_line * (x_drum - xB) / span + Fn * (x_teeth - xB) / span
Fw = max(FB, FC)
over = CHEEK_T / 2 + RATCHET_HUB / 2
Zt = RATCHET_FACE * RATCHET_ROOT**2 / 6
hexf = 6 * FLAT_ARM * FLAT_BAND

def catch_loads(k):
    """Share of its limit for each part at a catch of factor k (1.0 = at limit)."""
    Tc = k * T_pin
    Fp = Tc * 1000 / RATCHET_TIP_R      # whole force at the tooth's tip
    Fc = k * (T_line + Fn)
    return {
        "ratchet hex bore": Tc * 1000 / (hexf * RATCHET_HUB) / PRINT_ALLOW,
        "crank hex bore (slip test)": Tc * 1000 / (hexf * CRANK_HUB) / PRINT_ALLOW,
        "ratchet tooth": Fp * RATCHET_H / Zt / PRINT_ALLOW,
        "coupon rod bending": 32 * (Fc * span / 4) / (math.pi * SHAFT_D_CALC**3) / STEEL_ALLOW,
        "pinion rod at the ratchet": 32 * Fp * over / (math.pi * SHAFT_D_CALC**3) / STEEL_ALLOW,
        "688ZZ coupon rod": k * Fw / BRG_STATIC_N / BRG_SHOCK_MAX,
        "608ZZ pinion rod": (k * Fn + Fp * (1 + over / span)) / PBRG_STATIC_N / BRG_SHOCK_MAX,
        "printed 688 seat": k * Fw / (BRG_OD * BRG_W) / PRINT_ALLOW,
        "knotted line": k * kg_top / LINE_RATING_KG / KNOT_MAX,
    }

def factor(give):
    return 1 + math.sqrt(1 + 2 * drop / give)

CATCH = factor(GIVE_FENCE)
print(f"      run-back {drop:.2f} mm; catch factor {CATCH:.2f} if the rig gives {GIVE_FENCE} mm "
      f"at the top of a lift")
print("      part | share of limit at that catch | least give at the top it needs, mm")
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
print(f"      line on the drum in that catch: {CATCH*p_drum:.0f} MPa; the drum is spent with its "
      "coupon after a catch, so not held to 10")
T_catch = CATCH * T_pin
slip_kg = T_catch / (G * CRANK_R / 1000)
print(f"      slip test: {T_catch:.2f} N m, {slip_kg*1000:.0f} g hung {CRANK_R:.0f} mm out on a level "
      f"crank, pawl lifted, coupon out, pinion teeth held")
knot_kg = CATCH * kg_top
check("knot test on the big scale", knot_kg <= H110_KG * 0.8,
      f"hang {knot_kg:.1f} kg on the knotted line from a fixed hook, 1 min, H-110 "
      f"({knot_kg/LINE_RATING_KG*100:.0f} % of the unknotted rating)")
# Pawl (v8). The pawl hangs on a steel pin between a boss on cheek C and a
# printed plate outside it, so the pin is held at both ends. The pivot lies on
# the tangent to the tip circle, PAWL_L from the tooth it holds: the tooth's
# push then runs along the pawl and the pivot stays clear of every tip.
PAWL_L = 20.0                # mm, contact to pivot along the tangent
PAWL_T = 10.0                # pawl thickness, in the 12 mm tooth band
PAWL_W = 8.0                 # pawl section across, at the nose
PAWL_BOSS_R = 6.0            # pawl's eye round the pin
PIN4_D = 4.0                 # steel dowel, not chosen yet: no page opened
PLATE_T, POST_W, POST_D = 5.0, 12.0, 8.0
CHEEK_BOSS = 5.5             # printed on cheek C, sets the pawl 6 mm out
TIP_FILLET = 0.5             # lost at the nose's tip and the tooth's root
UNDERCUT = math.radians(25)  # tooth face leans back under the pawl
MU_PAWL = 0.4                # printed on printed, not measured; taken high
ENGAGE_MIN = 1.5             # mm of tooth face the nose must cover
r_lo = root_r + TIP_FILLET
r_mid = root_r + RATCHET_H / 2
F_lo = T_catch * 1000 / r_lo            # nose bearing lowest: most force
pivot_r = math.hypot(RATCHET_TIP_R, PAWL_L)
engage = RATCHET_H - 2 * TIP_FILLET
check("pawl falls in, does not ride out", math.tan(UNDERCUT) > MU_PAWL,
      f"face leans {math.degrees(UNDERCUT):.0f} deg, friction angle "
      f"{math.degrees(math.atan(MU_PAWL)):.1f} at mu {MU_PAWL}; a light spring as well")
check("nose covers enough of the face", engage >= ENGAGE_MIN,
      f"{engage:.1f} mm of {RATCHET_H} mm, contact from r {r_lo:.2f} to {RATCHET_TIP_R-TIP_FILLET:.2f}")
p_nose = F_lo / (PAWL_T * engage)
check("nose on the tooth face", p_nose <= PRINT_ALLOW,
      f"{F_lo:.0f} N over {PAWL_T:.0f} x {engage:.1f} mm: {p_nose:.1f} MPa")
Fm = T_catch * 1000 / r_mid
Zt_mid = Fm * (RATCHET_H / 2) / Zt / PRINT_ALLOW
print(f"      tooth with the push at mid face (r {r_mid}): {Zt_mid*100:.0f} %; "
      "the check above keeps it at the tip")
side_f = F_lo * math.sin(UNDERCUT)
s_pawl = side_f * PAWL_L / (PAWL_T * PAWL_W**2 / 6) + F_lo / (PAWL_T * PAWL_W)
check("pawl body, push and side push", s_pawl <= PRINT_ALLOW,
      f"{side_f:.0f} N across over {PAWL_L:.0f} mm as a cantilever: {s_pawl:.1f} MPa")
eye = PAWL_BOSS_R - PIN4_D / 2
check("pawl eye round the pin", F_lo / (2 * eye * PAWL_T) <= PRINT_ALLOW
      and F_lo / (PIN4_D * PAWL_T) <= PRINT_ALLOW,
      f"wall {eye:.0f} mm: {F_lo/(2*eye*PAWL_T):.1f} MPa tearing, "
      f"{F_lo/(PIN4_D*PAWL_T):.1f} MPa on the pin")
span4 = FLOAT + PAWL_T + WASHER + PLATE_T / 2 + CHEEK_T / 2
s_pin4 = 32 * (F_lo * span4 / 4) / (math.pi * PIN4_D**3)
check("pawl pin, held both ends", s_pin4 <= STEEL_ALLOW,
      f"{F_lo:.0f} N mid span {span4:.1f} mm: {s_pin4:.0f} MPa")
p_plate = F_lo / 2 / (PIN4_D * PLATE_T)
check("pin in the outer plate", p_plate <= PRINT_ALLOW, f"{p_plate:.1f} MPa over {PLATE_T:.0f} mm")
post_arm = CHEEK_BOSS + FLOAT + PAWL_T + WASHER + PLATE_T / 2
s_post = F_lo / 2 * post_arm / (POST_W * POST_D**2 / 6)
check("plate's post from cheek C", s_post <= PRINT_ALLOW,
      f"{F_lo/2:.0f} N at {post_arm:.1f} mm on {POST_W:.0f} x {POST_D:.0f}: {s_post:.1f} MPa")
plate_out = CHEEK_BOSS + FLOAT + PAWL_T + WASHER + PLATE_T
check("plate clear of the crank", RATCHET_HUB + 1 - plate_out >= AX_CLEAR,
      f"plate to {plate_out:.1f} mm out of C, crank from {RATCHET_HUB+1:.0f}")
boss_in = pivot_r - PAWL_BOSS_R
check("pawl eye and cheek boss clear of the tips", boss_in - RATCHET_TIP_R >= AX_CLEAR,
      f"pivot {pivot_r:.1f} mm from the pinion axis, eye's inner edge {boss_in:.1f}")
d_rod = math.hypot(a0 + PAWL_L, RATCHET_TIP_R)
check("pawl clear of the coupon rod's end", d_rod - PAWL_BOSS_R - COLLAR_D / 2 >= AX_CLEAR,
      f"pivot on the side away from the rod, {d_rod:.0f} mm from it; cheek C must reach "
      f"{pivot_r + PAWL_BOSS_R + 3:.0f} mm from the pinion axis on that side")
pin4_len = CHEEK_T - 1.5 + plate_out
print(f"      pawl pin: 4 x {pin4_len:.0f} mm dowel, 6.5 mm into C, flush with the plate")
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
print(f"      push on the wedges: {push:.0f} N to raise {W/G:.1f} kg at mu {WEDGE_MU}; "
      f"over one hand's {HAND_N_MAX:.0f} N, so a bar clamp pushes them")
print(f"      lift {lift:.0f} mm a step; blocks stacked to under {lift+TRAY_GAP:.0f} mm, wedges "
      "clamped together until the line hangs slack, then the pawl is lifted")
print(f"FOR gear_coupon.py v6: drum {DRUM_R:.2f} mm; fences "
      + ", ".join(f"{fences[d]:.3f} N m at {d}" for d in LINE_DS)
      + f"; read the give at the top of a lift with the rig coupon, stop under {GIVE_FENCE} "
      f"or over {GIVE_MAX} mm; slip test at {T_catch:.2f} N m; knot test {knot_kg:.1f} kg; "
      "set down on blocks and clamped wedges; line measured before the first coupon.")
print("OPEN: collar's real size; 688 inner ring measured; the line's width as it lies; "
      "the 4 mm pawl pin's maker and the pawl's spring; friction of printed on printed; "
      "the cradle's outline and clamps; how much of the give is line and how much rig.")
ok = all(checks)
print("gear rig fits:", ok)
raise SystemExit(0 if ok else 1)
