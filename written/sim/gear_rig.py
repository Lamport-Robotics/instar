"""Layout of the rig for my wrist gear test (bench/gear_coupon.py).

A person turns a steel pinion (KHK SS1-20) with a crank. It drives a printed
28 tooth coupon on a second shaft. A drum printed in one piece with the coupon
winds a line that lifts a weight. Nothing here is built or measured.
These are sums on the drawing only.

Version 6 answers the review of version 5:
  1. Setting the weight down. Blocks alone cannot slacken the line: the
     weight must come up by the line's give, and a bag settles more. Now
     blocks are stacked to just under the weight, then a pair of printed
     wedges (1 in 4) is pushed together under it. Their rise covers the most
     give the bench program accepts (GIVE_MAX, it stops above that) plus
     what a bag settles (SETTLE). The push it needs is checked against a hand.
     Only when the line hangs slack is the pawl lifted.
  2. The give is read at the top of a lift, not low. With less line hanging
     the give is smaller and the catch harder. The bench program reads it
     with the rig coupon and the fence weight raised one full step, pawl
     holding. The file now prints, for each part, the give under which that
     part passes its limit at a catch, and checks GIVE_FENCE against the
     largest of them. The knot test now hangs the catch load, not the fence
     weight: a catch puts that on the same knots.
  3. The coupon rod's ends. Nothing wider than the rod fits outside cheek C
     (the ratchet's teeth pass 0.0 mm from it from 5 mm out). So the rod
     ends inside cheek C, 0.5 mm short of a printed cap screwed over C's
     bearing seat, and a set-screw collar sits outside cheek B against the
     688's inner race. Collar one way, cap the other, 0.5 mm of float.
     The pinion rod gets the same collar outside B; the crank's own screw
     holds the other end. No ring clips, so no grooves are needed.
  4. The line. Three sellers list it at 0.41 mm, so the range is now 0.41 to
     0.50 until it is measured. At 13.5 mm a 0.41 line fences at 0.759 N m,
     short of the 5 mm coupon's last step. The drum face grows to 13.85 mm,
     the flange stays 15.0 (1.0 mm from the pinion hub), so the lip is
     1.15 mm, 2.8 lines of 0.41. The closing print no longer looks up a
     fixed diameter.
  5. The pinion's set screw. An M4 x 4 cup point set screw, tapped radially
     into the middle of the pinion's 10 mm hub over the rod's flat. Hub skin
     at r 8, flat at 3.5: its head sits 0.5 mm under the skin.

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

# Line: PowerPro Spectra 65 lb, ordered; diameter not measured yet.
# Sellers list 0.41 mm; a listing is not a measure, so plan for the range.
LINE_DS = (0.41, 0.45, 0.50)
LINE_RATING_KG = 65 * 0.4536
CORD_STEADY_MAX = 0.50
KNOT_MAX = 0.60              # catch load on a knotted line, share of rating
H110_KG = 50.0               # the big hanging scale, reads the knot test
TQ_CAP = 0.85                # N m at the coupon: the fence never goes higher

DRUM_R = 13.85               # drum face radius, mm (was 13.5)
DRUM_W = 7.0
FLANGE_T, FLANGE_R = 1.5, 15.0
LIP_MIN_LINES = 2.0          # flange must stand 2 lines over the face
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
PBRG_STATIC_N, PBRG_OD = 1370.0, 22.0   # 608ZZ, bcprecision.com, pinion rod
BRG_SHARE_MAX = 0.25
BRG_SHOCK_MAX = 0.50
CHEEK_T = 8.0
INNER_GAP = 25.0
WASHER = 0.5
FLOAT = 0.5                  # how far a part may move along its rod
AX_CLEAR = 1.0               # air I want between parts that overlap across
MIN_WEB = 5.0
DRUM_TO_TEETH = 2.0
SHAFT_SHORT, SHAFT_LONG = 64.0, 104.0
# Ends of the rods (v6): collar outside B, cap over C on the coupon rod
COLLAR_W, COLLAR_D = 8.0, 16.0   # set-screw collar for 8 mm; model not chosen
COLLAR_GAP = 1.0             # collar to cheek B face, a washer
END_IN_C = 0.5               # coupon rod ends this far inside C's outer face
CAP_T, CAP_R = 3.0, 10.0     # printed cap over C's 688 seat
RATCHET_HUB_R = 8.0          # ratchet hub radius outside its teeth band
RATCHET_R, RATCHET_TEETH = 20.0, 36
RATCHET_FACE, RATCHET_ROOT, RATCHET_H = 12.0, 3.4, 2.5
RATCHET_HUB = 22.0
CRANK_HUB = 20.0
# Pinion set screw (v6): M4 x 4 cup point, middle of the hub
SS_LEN, SS_PITCH = 4.0, 0.7
FLAT_FROM_AXIS = REX_HEX / 2
# Catch
GIVE_FENCE = 1.9             # mm the rig must give under the fence weight,
                             # read at the TOP of a lift (v6)
GIVE_MAX = 5.0               # the bench program stops if the give is more
SETTLE = 3.0                 # what a bag may settle when set down
# Wedges for setting down (v6)
WEDGE_SLOPE = 0.25           # rise per mm pushed
WEDGE_TRAVEL = 40.0
WEDGE_MU = 0.3               # printed on printed, two sliding faces
PRINT_ALLOW = 10.0
CENTRE_TOL = 0.2

checks = []
def check(name, ok, text):
    checks.append(ok)
    print(f"[{'ok ' if ok else 'BAD'}] {name}: {text}")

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

# Rod ends (v6)
need_short = COLLAR_W + COLLAR_GAP + CHEEK_T + INNER_GAP + CHEEK_T - END_IN_C
out_B = SHAFT_SHORT - need_short + COLLAR_W + COLLAR_GAP
check("coupon rod: collar outside B, end inside C", need_short <= SHAFT_SHORT,
      f"needs {need_short:.1f} of {SHAFT_SHORT:.0f} mm; {out_B:.1f} mm stand out of B "
      f"(collar on it), may be cut")
rt0 = (RATCHET_HUB - RATCHET_FACE) / 2
check("cap over C clear of the ratchet", CAP_T + AX_CLEAR <= rt0 and
      CAP_R + RATCHET_HUB_R + AX_CLEAR <= a0,
      f"cap {CAP_T:.0f} mm thick, teeth start {rt0:.0f} mm out; cap r {CAP_R:.0f} + hub r "
      f"{RATCHET_HUB_R:.0f} = {CAP_R+RATCHET_HUB_R:.0f} of {a0:.0f} mm")
check("coupon rod float between collar and cap", END_IN_C <= FLOAT + 1e-9,
      f"{END_IN_C} mm to the cap's floor")
check("two collars outside B clear of each other", COLLAR_D + AX_CLEAR <= a0,
      f"{COLLAR_D:.0f} mm across each, rods {a0:.0f} apart")
need_long = COLLAR_W + COLLAR_GAP + 2 * CHEEK_T + INNER_GAP + RATCHET_HUB + 1 + CRANK_HUB
check("pinion rod: collar outside B, crank's screw at the end", need_long <= SHAFT_LONG,
      f"needs {need_long:.0f} of {SHAFT_LONG:.0f} mm")
rt_across = RATCHET_R + REX_ROUND / 2 > a0 - AX_CLEAR
check("ratchet teeth clear of the coupon rod's end",
      (not rt_across) or rt0 + END_IN_C >= AX_CLEAR,
      f"rod ends {END_IN_C} mm inside C, teeth start {rt0:.0f} mm outside")

# Pinion set screw (v6)
wall = PIN_HUB_D / 2 - PIN_BORE / 2
head_under = PIN_HUB_D / 2 - (FLAT_FROM_AXIS + SS_LEN)
check("M4 x 4 set screw in the pinion hub", 0 <= head_under <= 1.0 and wall / SS_PITCH >= 5,
      f"head {head_under:.1f} mm under the skin, {wall/SS_PITCH:.1f} threads in a {wall:.0f} mm wall, "
      f"at x {hub_x0+PIN_HUB_W/2:.1f} (hub's middle)")

# Fence from the line's diameter: 10 MPa on the drum
print("      line d | fence N m | 10 MPa pull N | kg | reaches 5 mm coupon's last step")
fences = {}
for d in LINE_DS:
    rc = DRUM_R + d / 2
    T = PRINT_ALLOW * 2 * DRUM_R * d / 2
    fences[d] = min(TQ_CAP, T * rc / 1000)
    print(f"      {d:.2f}   | {fences[d]:.3f}     | {T:.0f}     | {T/G:.2f}| {fences[d] >= COUPON_LAST_TQ}")
check("fence reaches the last step for every line in range",
      min(fences.values()) >= COUPON_LAST_TQ,
      f"least fence {min(fences.values()):.3f} N m against {COUPON_LAST_TQ}")
# worst for the loads: the largest line pull at its fence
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
pitch = 2 * math.pi * RATCHET_R / RATCHET_TEETH
check("ratchet tooth pitch", pitch >= RATCHET_ROOT, f"{pitch:.2f} mm for a {RATCHET_ROOT} mm root")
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
    Fp = Tc * 1000 / RATCHET_R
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
    lo, hi = 0.01, 50.0          # give at which this part reaches its limit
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
T_catch = CATCH * T_pin
F_pawl = T_catch * 1000 / RATCHET_R
slip_kg = T_catch / (G * CRANK_R / 1000)
print(f"      slip test: {T_catch:.2f} N m, {slip_kg*1000:.0f} g hung {CRANK_R:.0f} mm out on a level "
      f"crank, pawl lifted, coupon out, pinion teeth held")
knot_kg = CATCH * kg_top
check("knot test on the big scale", knot_kg <= H110_KG * 0.8,
      f"hang {knot_kg:.1f} kg on the knotted line from a fixed hook, 1 min, H-110 "
      f"({knot_kg/LINE_RATING_KG*100:.0f} % of the unknotted rating)")
print(f"      pawl pin and seat: {F_pawl:.0f} N at a catch; not drawn yet")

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
check("push on the wedges", push <= 2 * HAND_N_MAX,
      f"{push:.0f} N to raise {W/G:.1f} kg (two hands, or a clamp)")
print(f"      lift {lift:.0f} mm a step; blocks stacked to under {lift+TRAY_GAP:.0f} mm, wedges "
      "pushed together until the line hangs slack, then the pawl is lifted")
print(f"FOR gear_coupon.py v6: drum {DRUM_R} mm; fences "
      + ", ".join(f"{fences[d]:.3f} N m at {d}" for d in LINE_DS)
      + f"; read the give at the top of a lift with the rig coupon, stop under {GIVE_FENCE} "
      f"or over {GIVE_MAX} mm; slip test at {T_catch:.2f} N m; knot test {knot_kg:.1f} kg; "
      "set down on blocks and wedges.")
print("OPEN: collar model and page; the line's measured diameter; pawl pin and seat; "
      "the cradle's outline and clamps; how much of the give is line and how much rig.")
ok = all(checks)
print("gear rig fits:", ok)
raise SystemExit(0 if ok else 1)
