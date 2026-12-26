"""Layout of the rig for my wrist gear test (bench/gear_coupon.py).

A person turns a steel pinion (KHK SS1-20) with a crank. It drives a printed
28 tooth coupon on a second shaft. A drum printed in one piece with the coupon
winds a line that lifts a weight. Nothing here is built or measured.
These are sums on the drawing only.

Version 5 answers the review of version 4:
  1. Drum flange against the pinion's teeth. The pinion's tips reach 13 mm
     from the coupon's axis beside its teeth, so nothing on the coupon rod
     wider than that may stand beside them. The gap between the cheeks grows
     from 22 to 25 mm and the drum stands 2 mm short of the teeth: with each
     part free 0.5 mm along its rod (shims fill the rest) 1.0 mm is left.
     The check is now worked from the places, not written True.
  2. The ratchet's teeth are placed: a 12 mm toothed band in the middle of
     its 22 mm hub, 5 to 17 mm outside cheek C. The coupon rod ends at its
     clip 3 mm outside C. Checked from the places.
  3. The line's end: no knot beside the outer flange any more. The line goes
     through a 1.5 mm radial hole in the drum's barrel into a 4 mm pocket in
     the drum's core and is knotted there, under two dead turns. The knot at
     the hanger carries the whole pull, so before any coupon run the knotted
     line alone hangs the fence weight for a minute (bench program v5).
  4. The catch is worked from the rig, not a fixed 2.9. Ratchet now 36 teeth
     (was 24), run-back 1.7 mm of line. Factor 1 + sqrt(1 + 2 h / d), with d
     the give under the weight. Since d grows with the weight, factor times
     weight is largest at the fence, so the sums use the fence weight and the
     give the rig must show under it, GIVE_FENCE. The bench program reads the
     give (weight's height before and after it is hung, pawl holding) and
     stops if it is under GIVE_FENCE.
  5. Slip test as in the bench program: coupon out, pinion's teeth held, pawl
     lifted, weight hung on the crank level, the way the pawl would not
     block. It now tries the catch torque, the most the set screw will meet,
     and the crank's hub is 20 mm long so its printed hex holds that.
  6. The fence follows the line as measured: 10 MPa on the drum is the limit
     and the torque is worked from the line's diameter. The drum is 13.5 mm
     (flange 15, 1.0 mm from the pinion's hub) so that a 0.45 mm line still
     reaches the 5 mm coupon's last step, 0.794 N m. The fence never goes
     over 0.85 N m whatever the line, so the rig's loads stay as worked.
  7. Lowering: the crank never carries the weight with the pawl lifted.
     A stack of blocks is raised under the weight until it sits on them,
     the line goes slack, and only then is the pawl lifted to unwind.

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
COUPON_LAST_TQ = 0.794       # N m, 5 mm coupon's last step (gear_coupon v4)

# Line: PowerPro Spectra 65 lb, ordered; diameter not measured yet
LINE_DS = (0.45, 0.50)       # the range I plan for until it is measured
LINE_RATING_KG = 65 * 0.4536
CORD_STEADY_MAX = 0.50
TQ_CAP = 0.85                # N m at the coupon: the fence never goes higher

DRUM_R = 13.5                # drum face radius, mm
DRUM_W = 7.0
FLANGE_T, FLANGE_R = 1.5, 15.0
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
INNER_GAP = 25.0             # was 22
WASHER = 0.5
FLOAT = 0.5                  # how far a part may move along its rod
AX_CLEAR = 1.0               # air I want between parts that overlap across
MIN_WEB = 5.0
DRUM_TO_TEETH = 2.0          # drum's inner flange to the pinion's teeth
SHAFT_SHORT, SHAFT_LONG = 64.0, 104.0
CLIP_ROOM = 3.0
RATCHET_R, RATCHET_TEETH = 20.0, 36
RATCHET_FACE, RATCHET_ROOT, RATCHET_H = 12.0, 3.4, 2.5
RATCHET_HUB = 22.0
CRANK_HUB = 20.0             # was 8
GIVE_FENCE = 1.9             # mm the rig must give under the fence weight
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
tip_reach = a0 - ra1        # pinion tips reach this close to the coupon axis
across = FLANGE_R > tip_reach - AX_CLEAR
along = teeth_x0 - flange_x1 - 2 * FLOAT
check("drum flange clear of the pinion's teeth",
      (not across) or along >= AX_CLEAR,
      f"flange r {FLANGE_R} vs tips at {tip_reach:.0f} mm: they overlap across, "
      f"so along the rods {along:.1f} mm with both parts at their worst")
clear_hub = a0 - FLANGE_R - PIN_HUB_D / 2
check("flange clear of the pinion hub", clear_hub >= 1.0, f"{clear_hub:.1f} mm")
coupon_x1 = teeth_x0 + COUPON_FACE_MAX
check("widest coupon inside the pinion face", coupon_x1 <= teeth_x0 + PIN_FACE + 1e-9,
      f"coupon x {teeth_x0:.1f} to {coupon_x1:.1f}; beside the teeth any collar stays under "
      f"r {tip_reach - AX_CLEAR:.0f} mm")
need_short = INNER_GAP + 2 * CHEEK_T + 2 * CLIP_ROOM
check("coupon rod", need_short <= SHAFT_SHORT, f"needs {need_short:.0f} of {SHAFT_SHORT:.0f} mm")
need_long = CLIP_ROOM + 2 * CHEEK_T + INNER_GAP + RATCHET_HUB + 1 + CRANK_HUB + CLIP_ROOM
check("pinion rod", need_long <= SHAFT_LONG, f"needs {need_long:.0f} of {SHAFT_LONG:.0f} mm")
# ratchet teeth band in the middle of its hub, x outside cheek C
rt0 = (RATCHET_HUB - RATCHET_FACE) / 2
rod_end = CLIP_ROOM
rt_across = RATCHET_R + REX_ROUND / 2 > a0 - AX_CLEAR
check("ratchet teeth clear of the coupon rod's end",
      (not rt_across) or rt0 - rod_end >= AX_CLEAR,
      f"teeth {rt0:.0f} to {rt0+RATCHET_FACE:.0f} mm outside C, rod ends at {rod_end:.0f}: "
      f"{rt0-rod_end:.0f} mm along")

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
D_W = max(LINE_DS)           # worst for the loads: largest pull at its fence
TQ = fences[D_W]
r_cord = DRUM_R + D_W / 2
T_line = TQ * 1000 / r_cord
kg_top = T_line / G
check("line at the fence, steady", kg_top <= CORD_STEADY_MAX * LINE_RATING_KG,
      f"{kg_top:.2f} kg = {kg_top/LINE_RATING_KG*100:.0f} % of {LINE_RATING_KG:.1f} kg, before knots")
Ft = TQ * 1000 / r_gear
Fn = Ft / math.cos(ALPHA)
T_pin = TQ * Z_PIN / Z_GEAR
hand = T_pin * 1000 / CRANK_R
check("hand on the crank at the fence", hand <= HAND_N_MAX,
      f"pinion {T_pin:.3f} N m, {hand:.1f} N on {CRANK_R:.0f} mm")

# Catch, from the rig
drop = (1 / RATCHET_TEETH) * (Z_PIN / Z_GEAR) * 2 * math.pi * r_cord
CATCH = 1 + math.sqrt(1 + 2 * drop / GIVE_FENCE)
pitch = 2 * math.pi * RATCHET_R / RATCHET_TEETH
check("ratchet tooth pitch", pitch >= RATCHET_ROOT, f"{pitch:.2f} mm for a {RATCHET_ROOT} mm root")
print(f"      run-back {drop:.2f} mm; catch factor {CATCH:.2f} at the fence if the rig gives "
      f">= {GIVE_FENCE} mm under it; line then {CATCH*kg_top:.1f} kg, "
      f"{CATCH*kg_top/LINE_RATING_KG*100:.0f} % of rating")

# Printed parts
ri = REX_ROUND / 2 + 0.2
J = math.pi / 2 * (DRUM_R**4 - ri**4)
tau = TQ * 1000 * DRUM_R / J
check("printed ring, drum to teeth", tau <= PRINT_ALLOW, f"{tau:.2f} MPa of shear")
F_flat = TQ * 1000 / (6 * FLAT_ARM)
s_all = F_flat / (FLAT_BAND * (drum_len + COUPON_FACE_DEFAULT + DRUM_TO_TEETH))
s_drum = F_flat / (FLAT_BAND * drum_len)
check("hex flats, coupon and drum", s_all <= PRINT_ALLOW, f"{F_flat:.0f} N a flat, {s_all:.1f} MPa")
check("hex flats under the drum alone", s_drum <= PRINT_ALLOW, f"{s_drum:.1f} MPa over {drum_len:.0f} mm")
T_catch = CATCH * T_pin
s_r = T_catch * 1000 / (6 * FLAT_ARM) / (FLAT_BAND * RATCHET_HUB)
check("ratchet hex bore at a catch", s_r <= PRINT_ALLOW, f"{s_r:.1f} MPa over {RATCHET_HUB:.0f} mm")
s_c = T_catch * 1000 / (6 * FLAT_ARM) / (FLAT_BAND * CRANK_HUB)
check("crank hex bore in the slip test", s_c <= PRINT_ALLOW,
      f"{T_catch:.2f} N m, {s_c:.1f} MPa over {CRANK_HUB:.0f} mm")
slip_kg = T_catch / (G * CRANK_R / 1000)
print(f"      slip test: {slip_kg*1000:.0f} g hung {CRANK_R:.0f} mm out on a level crank "
      f"(big scale), pawl lifted, coupon out, pinion teeth held")
p_drum = max(2 * (fences[d] * 1000 / (DRUM_R + d / 2)) / (2 * DRUM_R * d) for d in LINE_DS)
check("line on the drum at the fence", p_drum <= PRINT_ALLOW + 1e-9, f"{p_drum:.1f} MPa")

# Shafts and bearings, steady and at a catch
span = INNER_GAP + CHEEK_T
def bend(F, L):
    return 32 * (F * L / 4) / (math.pi * SHAFT_D_CALC**3)
F_c = T_line + Fn
check("coupon rod bending at a catch", bend(CATCH * F_c, span) <= STEEL_ALLOW,
      f"{bend(CATCH*F_c, span):.0f} MPa, {CATCH*F_c:.0f} N mid span of {span:.0f}")
xB, xC = -CHEEK_T / 2, INNER_GAP + CHEEK_T / 2
x_drum = drum_x0 + drum_len / 2
x_teeth = teeth_x0 + COUPON_FACE_DEFAULT / 2
FB = T_line * (xC - x_drum) / span + Fn * (xC - x_teeth) / span
FC = T_line * (x_drum - xB) / span + Fn * (x_teeth - xB) / span
Fw = max(FB, FC)
check("688ZZ, coupon rod, steady", Fw / BRG_STATIC_N <= BRG_SHARE_MAX,
      f"{FB:.0f} N at B, {FC:.0f} N at C; worst {Fw/BRG_STATIC_N*100:.1f} %")
check("688ZZ, coupon rod, at a catch", CATCH * Fw / BRG_STATIC_N <= BRG_SHOCK_MAX,
      f"{CATCH*Fw:.0f} N = {CATCH*Fw/BRG_STATIC_N*100:.1f} %")
F_pawl = T_catch * 1000 / RATCHET_R
over = CHEEK_T / 2 + RATCHET_HUB / 2
F_pb = CATCH * Fn + F_pawl * (1 + over / span)
check("608ZZ, pinion rod, all on C, at a catch", F_pb / PBRG_STATIC_N <= BRG_SHOCK_MAX,
      f"{F_pb:.0f} N = {F_pb/PBRG_STATIC_N*100:.1f} %")
s_o = 32 * F_pawl * over / (math.pi * SHAFT_D_CALC**3)
check("pinion rod at the ratchet, catch", s_o <= STEEL_ALLOW, f"{s_o:.0f} MPa")
seat = CATCH * Fw / (BRG_OD * BRG_W)
check("printed seat at a catch", seat <= PRINT_ALLOW, f"{seat:.1f} MPa on 16 x 5 mm")
Z = RATCHET_FACE * RATCHET_ROOT**2 / 6
s_t = F_pawl * RATCHET_H / Z
check("ratchet tooth at a catch", s_t <= PRINT_ALLOW, f"{F_pawl:.0f} N, {s_t:.1f} MPa")
print(f"      pawl pin and seat: {F_pawl:.0f} N at a catch; not drawn yet")

# Step travel
coupon_turns = PINION_TURNS * Z_PIN / Z_GEAR
lift = coupon_turns * 2 * math.pi * r_cord
check("every coupon tooth meshes in a step", coupon_turns >= 1.0, f"{coupon_turns:.2f} coupon turns")
check("line lies in one layer", DRUM_W / D_W >= coupon_turns + 2 + 1,
      f"{DRUM_W:.0f} mm takes {DRUM_W/D_W:.0f} turns")
print(f"      lift {lift:.0f} mm a step; blocks stacked to {lift+TRAY_GAP:.0f} mm take the weight "
      "before the pawl is lifted")
print(f"FOR gear_coupon.py v5: drum {DRUM_R} mm; fence from the measured line "
      f"(10 MPa: {fences[0.45]:.3f} N m at 0.45, {fences[0.5]:.3f} at 0.50); 36 tooth ratchet; "
      f"read the give, stop under {GIVE_FENCE} mm; slip test at {T_catch:.2f} N m on a level crank, "
      "pawl lifted, before any load; knot test; lower onto blocks.")
print("OPEN: what the M4 set screw holds (slip test); pawl pin and seat; the cradle's outline and clamps.")
ok = all(checks)
print("gear rig fits:", ok)
raise SystemExit(0 if ok else 1)
