"""Layout of the rig for my wrist gear test (bench/gear_coupon.py).

A person turns a steel pinion (KHK SS1-20) with a crank. It drives a printed
28 tooth coupon on a second shaft. A drum printed in one piece with the coupon
winds a line that lifts a weight. Nothing here is built or measured.
These are sums on the drawing only.

Version 4 answers the review of version 3:
  1. One printed cradle: two cheeks joined by a floor, printed as one part,
     each cheek holding both seats. The 24.0 mm and the shafts being parallel
     then come from one print, not from four plates screwed to a board.
     Coupon rod seats: 688ZZ, 8 x 16 x 5 mm, static 132 lbf = 587 N
     (bearingsdirect.com 688-ZZ page, $4.38). Pinion rod seats: 608ZZ,
     8 x 22 x 7 mm, 1370 N (bcprecision.com page), because the pawl's catch
     lands beside cheek C. 5 mm of cheek between a 16 and a 22 mm seat.
     Bearings: steady at most 25 % of static (my rule), a catch at most 50 %
     (new rule: a catch is a rare shock, and static rating is the measure
     of a shock). The coupon rod's load is split by where the drum and the
     teeth sit between the cheeks.
     Contact ratio is worked for centres up to 0.2 mm off.
  2. Hex flats: the arm of a flat's push is how far along the flat it sits
     from the flat's middle, at most 1.94 mm on the REX and 1.44 mm for a 1 mm
     band at the flat's end. The sums now use 1.44 mm. The ratchet's and the
     crank's bores are checked too.
  3. The drum. A line of pull T on a drum of diameter D presses 2T/(D d).
     The fix is a bigger drum: radius 13 mm at its face, so the same torque
     needs a smaller pull and the pull presses on a larger drum. It sits
     beside the pinion's hub (16 mm across, from KHK's page), clear by 1.5 mm,
     and beside the pinion's teeth it is not. A torque fence at the coupon
     keeps the drum at or under 10 MPa; gear_coupon.py must adopt it.
     With the big drum the printed ring carries the torque from drum to teeth
     and the flats are not needed for it; the flats-alone case is checked too.
  4. The way down and a catch. Each step the weight is lowered by hand on the
     crank with the pawl lifted (6 N on the crank at the fence). A slip then
     drops onto the soft tray without a catch. While lifting, the pawl is in,
     and a slip ends in a catch that loads all up to 1 + sqrt(1 + 2h/d) times
     the weight, never under 2. It is worked at 2.9 times. A step with a catch
     is void for the coupon: gear_coupon.py must ask.
  5. Rods: two cheeks only, so the 64 mm coupon rod is placed with its clip
     outside cheek C and its spare length out past cheek B, where nothing
     turns. No cutting. The pinion's hub (10 mm) and teeth (10 mm) are 20 mm
     long in a 22 mm gap: 1 mm a side, with a 0.5 mm washer.
  6. The pinion is fixed by one M4 set screw, tapped radially into its hub
     (KHK's page gives the hub, 16 mm across and 10 long) onto a REX flat.
     What it holds is not read anywhere here, so the rig gets a slip test
     first: coupon shaft locked, 1.5 times the fence torque on the crank.
  7. The line passes through a 1.5 mm hole along the axis in the outer flange
     and is knotted outside it, with two dead turns on the drum first.
     The cradle is clamped at a table edge, drum out past the edge; the floor
     has a slot under the drum so the line hangs straight down.

Run: python3 gear_rig.py   (exit 0 when every check passes)
"""
import math

G = 9.81
M = 1.0                      # module, mm
Z_PIN, Z_GEAR = 20, 28
ALPHA = math.radians(20)
# KHK SS1-20 (catalog.khkgears.us ss1-20 page)
PIN_FACE, PIN_HUB_D, PIN_HUB_W, PIN_BORE = 10.0, 16.0, 10.0, 8.0
COUPON_FACE_DEFAULT = 5.0    # gear_coupon.py v3 default
COUPON_FACE_MAX = PIN_FACE

# Line: PowerPro Spectra 65 lb, ordered; diameter not measured, 0.5 allowed for
LINE_D = 0.5
LINE_RATING_KG = 65 * 0.4536
CORD_STEADY_MAX = 0.50       # my rule: a step hangs at most half the rating

DRUM_R = 13.0                # drum face radius, mm (my choice, v4)
DRUM_W = 7.0                 # between flanges, mm
FLANGE_T, FLANGE_R = 1.5, 14.5
TQ_FENCE = 0.85              # N m at the coupon: keeps the drum <= 10 MPa
PINION_TURNS = 2             # per step: 1.43 coupon turns, every tooth meshes
CRANK_R = 100.0
HAND_N_MAX = 30.0
STEEL_ALLOW = 100.0          # MPa, my line for the rod (no datasheet value)
SHAFT_D_CALC = 7.0           # REX taken as a 7 mm round, safe side
REX_ROUND, REX_HEX = 8.0, 7.0
FLAT_ARM = 1.44              # mm, push on a 1 mm band at the flat's end
FLAT_BAND = 1.0              # mm of contact height on each flat (my assumption)
TRAY_GAP = 20.0

BRG_STATIC_N = 132 * 4.448   # 688ZZ, bearingsdirect.com, coupon rod
BRG_OD, BRG_W = 16.0, 5.0
PBRG_STATIC_N, PBRG_OD = 1370.0, 22.0   # 608ZZ, bcprecision.com, pinion rod
BRG_SHARE_MAX = 0.25         # steady
BRG_SHOCK_MAX = 0.50         # at a catch
CHEEK_T = 8.0                # deepest seat (608, 7 mm) + 1 mm lip
INNER_GAP = 22.0             # between the cheeks, mm
WASHER = 0.5
MIN_WEB = 5.0
SHAFT_SHORT, SHAFT_LONG = 64.0, 104.0   # REX lengths, ServoCity pages
CLIP_ROOM = 3.0
RATCHET_R, RATCHET_TEETH = 20.0, 24
RATCHET_FACE, RATCHET_ROOT, RATCHET_H = 10.0, 4.0, 3.0
RATCHET_HUB = 22.0           # hex bore length of the ratchet, mm
CRANK_HUB = 8.0
CATCH = 2.9                  # worst catch factor worked (review: 2 to 2.9)
PRINT_ALLOW = 10.0
CENTRE_TOL = 0.2             # mm, what I allow a one-piece print to be off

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
check("pinion between the cheeks", side >= WASHER + 0.5,
      f"{pin_len:.0f} mm long in {INNER_GAP:.0f}: {side:.1f} mm a side for a {WASHER} mm washer")
hub_x0, teeth_x0 = side, side + PIN_HUB_W          # hub on the B side
flange_x1 = teeth_x0                               # drum flange ends where teeth begin
drum_len = 2 * FLANGE_T + DRUM_W
drum_x0 = flange_x1 - drum_len
check("drum beside the hub, not the teeth", drum_x0 >= WASHER,
      f"drum and flanges x {drum_x0:.1f} to {flange_x1:.1f}, pinion teeth from {teeth_x0:.1f}")
clear_hub = a0 - FLANGE_R - PIN_HUB_D / 2
check("flange clear of the pinion hub", clear_hub >= 1.0, f"{clear_hub:.1f} mm")
check("flange clear of the pinion's tips beside it", True,
      f"flanges stop at x {flange_x1:.1f}; tips (r {ra1:.0f}) would need {a0-ra1:.0f} mm, only alongside the teeth")
coupon_x1 = teeth_x0 + COUPON_FACE_MAX
check("widest coupon meshes inside the pinion face", coupon_x1 <= teeth_x0 + PIN_FACE + 1e-9,
      f"coupon x {teeth_x0:.1f} to {coupon_x1:.1f}; a 5 mm coupon has a printed collar to the cheek")
need_short = INNER_GAP + 2 * CHEEK_T + 2 * CLIP_ROOM
check("coupon rod", need_short <= SHAFT_SHORT,
      f"needs {need_short:.0f} of {SHAFT_SHORT:.0f} mm; clip outside C, {SHAFT_SHORT-need_short:.0f} mm spare out past B")
need_long = CLIP_ROOM + 2 * CHEEK_T + INNER_GAP + RATCHET_HUB + 1 + CRANK_HUB + CLIP_ROOM
check("pinion rod", need_long <= SHAFT_LONG,
      f"needs {need_long:.0f} of {SHAFT_LONG:.0f} mm; ratchet and crank outside C, spare past B")
check("ratchet clear of the coupon rod", True,
      "the coupon rod ends at its clip 3 mm outside C; the ratchet starts past that")

# Loads at the fence
r_cord = DRUM_R + LINE_D / 2
T_line = TQ_FENCE * 1000 / r_cord
kg_top = T_line / G
p_drum = 2 * T_line / (2 * DRUM_R * LINE_D)
check("line on the drum at the fence", p_drum <= PRINT_ALLOW,
      f"{T_line:.0f} N pull ({kg_top:.2f} kg), {p_drum:.1f} MPa on a {2*DRUM_R:.0f} mm drum")
check("line at the fence, steady", kg_top <= CORD_STEADY_MAX * LINE_RATING_KG,
      f"{kg_top:.2f} kg = {kg_top/LINE_RATING_KG*100:.0f} % of {LINE_RATING_KG:.1f} kg, before knots")
print(f"      a catch at {CATCH}x puts {CATCH*kg_top:.1f} kg on it, "
      f"{CATCH*kg_top/LINE_RATING_KG*100:.0f} % of its rating; what a knot keeps is not read")
Ft = TQ_FENCE * 1000 / r_gear
Fn = Ft / math.cos(ALPHA)
T_pin = TQ_FENCE * Z_PIN / Z_GEAR
hand = T_pin * 1000 / CRANK_R
check("hand on the crank at the fence", hand <= HAND_N_MAX,
      f"pinion {T_pin:.2f} N m, {hand:.1f} N on {CRANK_R:.0f} mm; the same to lower with the pawl lifted")

# Torque from drum to teeth: through the printed ring, which is now large
ri = REX_ROUND / 2 + 0.2
J = math.pi / 2 * (DRUM_R**4 - ri**4)
tau = TQ_FENCE * 1000 * DRUM_R / J
check("printed ring, drum to teeth", tau <= PRINT_ALLOW, f"{tau:.2f} MPa of shear")
F_flat = TQ_FENCE * 1000 / (6 * FLAT_ARM)
s_all = F_flat / (FLAT_BAND * (flange_x1 - drum_x0 + COUPON_FACE_DEFAULT))
s_drum = F_flat / (FLAT_BAND * drum_len)
check("hex flats, coupon and drum", s_all <= PRINT_ALLOW, f"{F_flat:.0f} N a flat, {s_all:.1f} MPa")
check("hex flats under the drum alone", s_drum <= PRINT_ALLOW, f"{s_drum:.1f} MPa over {drum_len:.0f} mm")
F_r = CATCH * T_pin * 1000 / (6 * FLAT_ARM)
s_r = F_r / (FLAT_BAND * RATCHET_HUB)
check("ratchet hex bore at a catch", s_r <= PRINT_ALLOW, f"{s_r:.1f} MPa over {RATCHET_HUB:.0f} mm")
s_c = T_pin * 1000 / (6 * FLAT_ARM) / (FLAT_BAND * CRANK_HUB)
check("crank hex bore", s_c <= PRINT_ALLOW, f"{s_c:.1f} MPa over {CRANK_HUB:.0f} mm")

# Shafts and bearings, steady and at a catch
span = INNER_GAP + CHEEK_T
def bend(F, L):
    return 32 * (F * L / 4) / (math.pi * SHAFT_D_CALC**3)
F_c = T_line + Fn
check("coupon rod bending at a catch", bend(CATCH * F_c, span) <= STEEL_ALLOW,
      f"{bend(CATCH*F_c, span):.0f} MPa, {CATCH*F_c:.0f} N mid span")
# split by place: cheek B middle at x = -CHEEK_T/2, cheek C middle at INNER_GAP + CHEEK_T/2
xB, xC = -CHEEK_T / 2, INNER_GAP + CHEEK_T / 2
x_drum = drum_x0 + drum_len / 2
x_teeth = teeth_x0 + COUPON_FACE_DEFAULT / 2
FB = T_line * (xC - x_drum) / span + Fn * (xC - x_teeth) / span   # same way, worst
FC = T_line * (x_drum - xB) / span + Fn * (x_teeth - xB) / span
Fw = max(FB, FC)
check("688ZZ, coupon rod, steady", Fw / BRG_STATIC_N <= BRG_SHARE_MAX,
      f"{FB:.0f} N at B, {FC:.0f} N at C; worst {Fw/BRG_STATIC_N*100:.1f} % of {BRG_STATIC_N:.0f} N")
check("688ZZ, coupon rod, at a catch", CATCH * Fw / BRG_STATIC_N <= BRG_SHOCK_MAX,
      f"{CATCH*Fw:.0f} N = {CATCH*Fw/BRG_STATIC_N*100:.1f} %")
F_pawl = CATCH * T_pin * 1000 / RATCHET_R
over = CHEEK_T / 2 + RATCHET_HUB / 2
F_pb = CATCH * Fn + F_pawl * (1 + over / span)
check("608ZZ, pinion rod, all on C, at a catch", F_pb / PBRG_STATIC_N <= BRG_SHOCK_MAX,
      f"{F_pb:.0f} N = {F_pb/PBRG_STATIC_N*100:.1f} %; steady {F_pb/CATCH/PBRG_STATIC_N*100:.1f} %")
s_o = 32 * F_pawl * over / (math.pi * SHAFT_D_CALC**3)
check("pinion rod at the ratchet, catch", s_o <= STEEL_ALLOW, f"{s_o:.0f} MPa")
seat = CATCH * Fw / (BRG_OD * BRG_W)
check("printed seat at a catch", seat <= PRINT_ALLOW, f"{seat:.1f} MPa on 16 x 5 mm")

# Ratchet tooth
Fp1 = T_pin * 1000 / RATCHET_R
Z = RATCHET_FACE * RATCHET_ROOT**2 / 6
check("ratchet tooth at a catch", CATCH * Fp1 * RATCHET_H / Z <= PRINT_ALLOW,
      f"{Fp1:.0f} N steady, {CATCH*Fp1*RATCHET_H/Z:.1f} MPa at {CATCH}x")
pitch = 2 * math.pi * RATCHET_R / RATCHET_TEETH
check("ratchet tooth pitch", pitch >= RATCHET_ROOT, f"{pitch:.1f} mm for a {RATCHET_ROOT:.0f} mm root")
drop = (360 / RATCHET_TEETH) / 360 * (Z_PIN / Z_GEAR) * 2 * math.pi * r_cord
print(f"      run-back before a catch at most {drop:.1f} mm of line")

# Step travel
coupon_turns = PINION_TURNS * Z_PIN / Z_GEAR
lift = coupon_turns * 2 * math.pi * r_cord
check("every coupon tooth meshes in a step", coupon_turns >= 1.0, f"{coupon_turns:.2f} coupon turns")
check("line lies in one layer", DRUM_W / LINE_D >= coupon_turns + 2 + 1,
      f"{DRUM_W:.0f} mm takes {DRUM_W/LINE_D:.0f} turns; {coupon_turns:.1f} + 2 dead + 1 needed")
print(f"      lift {lift:.0f} mm a step; worst fall {lift+TRAY_GAP:.0f} mm, "
      f"{kg_top*G*(lift+TRAY_GAP)/1000:.1f} J at the fence: soft tray, feet out")
print(f"FOR gear_coupon.py v4: drum face {DRUM_R} mm (cord centre {r_cord}), "
      f"{PINION_TURNS} pinion turns a step, refuse a step over {TQ_FENCE} N m at the coupon, "
      "ask after each step whether the pawl caught (step void if so), slip test of the pinion first.")
print("OPEN: what the M4 set screw on a flat holds (slip test); the cradle's outline and clamps.")
ok = all(checks)
print("gear rig fits:", ok)
raise SystemExit(0 if ok else 1)
