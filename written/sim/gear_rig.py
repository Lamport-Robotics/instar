"""Layout of the rig for my wrist gear test (bench/gear_coupon.py v2).

A person turns a steel pinion (KHK SS1-20: m1, 20 teeth, 10 mm face, 8 mm bore,
from KHK's catalogue page) with a crank. It drives a printed 28 tooth coupon on
a second shaft. A drum of 5 mm radius, printed in one piece with the coupon,
winds a line that lifts a weight.
Nothing here is built or measured. These are sums on the drawing only.

Version 3: the frame and the keying.
  Four printed plates, not two. The two bearing seats are 24 mm apart and the
  seats 22 mm across, which left 2 mm of plate between them (v2). So each
  plate holds one bearing only:
    outer plates (A, D): one 608ZZ each for the pinion shaft
    inner plates (B, C): one 608ZZ each for the coupon shaft, and a clearance
                         hole for the pinion shaft passing through
  The coupon shaft is short and ends inside B and C, so A and D need no hole
  for it. The plates stand on one base board and are screwed to it.
  Shafts: ServoCity 8 mm REX, stainless, an 8 mm round with 7 mm hex flats.
  Its page says the round runs in 8 mm round bore bearings, so the 608ZZ
  stays, and a printed part with a 7 mm hex bore is driven by the flats.
  No set screw and no filing. 2106-4008-1040 (104 mm, 33 g, $5.59) for the
  pinion shaft, 2106-4008-0640 (64 mm, 19 g, $4.69) for the coupon shaft.
  Bearings: 608ZZ, 8 x 22 x 7 mm, static 1370 N (bcprecision.com page).
  The page gives no yield figure for the rod; my 100 MPa line is my own.
  Shaft stress is taken on a 7 mm round, smaller than the REX section,
  so it is on the safe side.
OPEN: the steel pinion has a plain 8 mm round bore. It will not be driven
  by the hex flats. How it is fixed to its shaft is not settled here.

Run: python3 gear_rig.py   (exit 0 when every check passes)
"""
import math

G = 9.81
M = 1.0                      # module, mm
Z_PIN, Z_GEAR = 20, 28
PIN_FACE = 10.0              # SS1-20 face, mm (catalogue)
PIN_BORE = 8.0               # SS1-20 bore, mm (catalogue)
COUPON_FACE_MAX = PIN_FACE   # gear_coupon.py refuses a wider coupon
DRUM_R = 5.0                 # drum radius, mm, as gear_coupon.py uses
DRUM_W = 8.0                 # drum width between its flanges, mm (my choice)
LINE_D = 0.5                 # line diameter I allow for; Spectra not yet measured
MAX_KG = 25.0                # gear_coupon.py refuses a step over this
TURNS = 5                    # turns up per step in gear_coupon.py
CRANK_R = 100.0              # crank radius, mm (my choice)
HAND_N_MAX = 30.0            # a steady hand push I am willing to ask for, N
STEEL_ALLOW = 100.0          # MPa; my line for steel rod, not a datasheet value
SHAFT_D_CALC = 7.0           # mm; REX flats 7 mm, taken as a 7 mm round (safe side)
REX_ROUND = 8.0              # mm, from the ServoCity page
REX_HEX = 7.0                # mm across flats, from the ServoCity page
TRAY_GAP = 20.0              # weight hangs this far above its soft tray at the bottom

BRG_STATIC_N = 1370.0        # 608ZZ static rating, N (bcprecision.com page)
BRG_BORE, BRG_OD, BRG_W = 8.0, 22.0, 7.0
BRG_SHARE_MAX = 0.25         # my rule: bearings <= 25 % of rating

# Plates, printed, my design
PLATE_T = 8.0                # plate thickness along the shafts; seat 7 mm deep + 1 mm lip
LIP_ID = 18.0                # lip inside the seat so the bearing cannot go through, mm
CLEAR_HOLE = 10.0            # hole in B and C for the pinion shaft to pass, mm
WASHER = 1.0                 # thin washer each side of the coupon, mm
PIN_GAP = 2.0                # gap between pinion and plates B, C each side, mm
SHAFT_SHORT, SHAFT_LONG = 64.0, 104.0   # REX lengths from the ServoCity pages, mm
RATCHET_W, CRANK_W = 10.0, 8.0          # on the pinion shaft beyond plate D, mm
CLIP_ROOM = 3.0              # room for an e-clip or collar at each shaft end, mm
MIN_WEB = 5.0                # printed plate between a seat and a hole, my rule, mm

# Ratchet on the pinion shaft, printed, with a printed pawl. My design.
RATCHET_R = 20.0
RATCHET_TEETH = 12
RATCHET_FACE = 10.0
RATCHET_ROOT = 4.0
RATCHET_H = 3.0
PRINT_ALLOW = 10.0           # MPa, my rule for printed walls

checks = []
def check(name, ok, text):
    checks.append(ok)
    print(f"[{'ok ' if ok else 'BAD'}] {name}: {text}")

# Centres and tips
r_pin, r_gear = M * Z_PIN / 2, M * Z_GEAR / 2
centres = r_pin + r_gear
tip_pin, tip_gear = r_pin + M, r_gear + M
check("centre distance", abs(centres - 24.0) < 1e-9, f"{centres:.1f} mm between the seat in A/D and the seat in B/C")
check("pinion tip clear of coupon shaft", centres - tip_pin > REX_ROUND / 2 + 2,
      f"{centres - tip_pin - REX_ROUND/2:.1f} mm clear")
check("coupon tip clear of pinion shaft", centres - tip_gear > PIN_BORE / 2 + 2,
      f"{centres - tip_gear - PIN_BORE/2:.1f} mm clear")
check("drum inside coupon root", DRUM_R < r_gear - 1.25 * M - 3,
      f"drum r {DRUM_R} vs root r {r_gear - 1.25*M:.2f} mm")
hex_wall = DRUM_R - (REX_ROUND / 2 + 0.2)
check("drum wall round the hex bore", hex_wall >= 0.7,
      f"{hex_wall:.1f} mm from the bore's 8.4 mm corners to the drum face; thin, so the drum core is solid infill")

# Plates: one seat each, so the web is between a seat and the clearance hole
web = centres - BRG_OD / 2 - CLEAR_HOLE / 2
check("web in plates B and C", web >= MIN_WEB,
      f"{web:.1f} mm between the coupon seat and the pinion shaft hole")
check("lip stops the bearing", LIP_ID < BRG_OD and LIP_ID > BRG_BORE + 4,
      f"lip {LIP_ID:.0f} mm inside a {BRG_OD:.0f} mm seat; clears the inner race and shaft")

# Along the shafts, from the inside out (mm)
coupon_part = COUPON_FACE_MAX + DRUM_W + 2 * 1.5     # coupon, drum, two 1.5 mm drum flanges
inner_gap = coupon_part + 2 * WASHER                 # between plate B and plate C
check("pinion fits between B and C", PIN_FACE + 2 * PIN_GAP <= inner_gap + 1e-9,
      f"pinion {PIN_FACE:.0f} mm in a {inner_gap:.0f} mm gap; it lines up with the coupon's face")
span_coupon = inner_gap + PLATE_T                    # bearing middle to bearing middle
need_short = inner_gap + 2 * PLATE_T + 2 * CLIP_ROOM
check("coupon shaft length", need_short <= SHAFT_SHORT,
      f"needs {need_short:.0f} mm of the {SHAFT_SHORT:.0f} mm rod; span {span_coupon:.0f} mm")
outer_gap = 2.0                                      # between B and A, and C and D
span_pin = inner_gap + 2 * PLATE_T + 2 * outer_gap + PLATE_T
need_long = span_pin + PLATE_T + RATCHET_W + CRANK_W + 2 * CLIP_ROOM + 2
check("pinion shaft length", need_long <= SHAFT_LONG,
      f"needs {need_long:.0f} mm of the {SHAFT_LONG:.0f} mm rod; span {span_pin:.0f} mm; ratchet and crank outside D")
print("      the coupon shaft ends inside B and C, so A and D carry only the pinion bearings")

# Torque, tooth force, hand force at the top load
W = MAX_KG * G
T_gear = W * DRUM_R / 1000
Ft = T_gear / (r_gear / 1000)
Fn = Ft / math.cos(math.radians(20))
T_pin = T_gear * Z_PIN / Z_GEAR
hand = T_pin / (CRANK_R / 1000)
check("hand force at 25 kg", hand <= HAND_N_MAX,
      f"coupon {T_gear:.2f} N m, pinion {T_pin:.2f} N m, {hand:.1f} N on a {CRANK_R:.0f} mm crank")
print(f"      tooth force {Ft:.0f} N tangential, {Fn:.0f} N along the line of action")

# Hex drive of the printed coupon: bearing stress on the flats.
# Torque taken by the six flats, each 1 mm high of contact (my assumption) over the part's length
flat_contact_h = 1.0
lever = REX_HEX / 2
F_flat = T_gear * 1000 / (6 * lever)
s_flat = F_flat / (flat_contact_h * coupon_part)
check("hex bore, printed, at 25 kg", s_flat <= PRINT_ALLOW,
      f"{s_flat:.1f} MPa on the flats over {coupon_part:.0f} mm")

# The drum: line torque enters 0 to 8 mm from the gear. Two paths carry it to the
# teeth: the printed ring round the hex bore, and the steel shaft through the flats.
# Steel is about 30 times stiffer in twist here, so once the flats seat the shaft
# takes most of it. Both are worked out; only the flats-only case must pass.
ring_ro, ring_ri = DRUM_R, REX_ROUND / 2 + 0.2
J_ring = math.pi / 2 * (ring_ro ** 4 - ring_ri ** 4)
tau_ring = T_gear * 1000 * ring_ro / J_ring
s_flat_drum = T_gear * 1000 / (6 * lever) / (flat_contact_h * DRUM_W)
check("drum on the flats alone", s_flat_drum <= PRINT_ALLOW,
      f"{s_flat_drum:.1f} MPa on the flats under the drum")
print(f"      the printed ring alone would see {tau_ring:.1f} MPa of shear, over my {PRINT_ALLOW:.0f}: "
      "the drum leans on a snug hex; print it solid and try the fit on the rod first")

def bend_mpa(F, span, d):
    Mb = F * span / 4                      # worst case: all load at mid span
    return 32 * Mb / (math.pi * d ** 3)
F_gear_shaft = W + Fn
s_g = bend_mpa(F_gear_shaft, span_coupon, SHAFT_D_CALC)
s_p = bend_mpa(Fn, span_pin, SHAFT_D_CALC)
check("coupon shaft bending", s_g <= STEEL_ALLOW, f"{s_g:.0f} MPa, {F_gear_shaft:.0f} N mid span over {span_coupon:.0f} mm")
check("pinion shaft bending", s_p <= STEEL_ALLOW, f"{s_p:.0f} MPa over {span_pin:.0f} mm")
# Crank overhang beyond plate D
overhang = PLATE_T / 2 + RATCHET_W + CRANK_W / 2 + 1
s_c = 32 * hand * overhang / (math.pi * SHAFT_D_CALC ** 3)
check("pinion shaft at the crank", s_c <= STEEL_ALLOW, f"{s_c:.1f} MPa, {hand:.0f} N at {overhang:.0f} mm past bearing D")

share = F_gear_shaft / BRG_STATIC_N
check("608ZZ load, coupon shaft", share <= BRG_SHARE_MAX,
      f"{F_gear_shaft:.0f} N on one bearing = {share*100:.1f} % of {BRG_STATIC_N:.0f} N static")
F_pin_brg = Fn + hand * (1 + overhang / span_pin)
share_p = F_pin_brg / BRG_STATIC_N
check("608ZZ load, pinion shaft", share_p <= BRG_SHARE_MAX, f"{F_pin_brg:.0f} N = {share_p*100:.1f} %")
seat_p = F_gear_shaft / (BRG_OD * BRG_W)
check("printed seat pressure", seat_p <= PRINT_ALLOW, f"{seat_p:.1f} MPa on a 22 x 7 mm seat")

# Ratchet
F_pawl = T_pin / (RATCHET_R / 1000)
Z = RATCHET_FACE * RATCHET_ROOT ** 2 / 6
s_r = F_pawl * RATCHET_H / Z
check("ratchet tooth, printed", s_r <= PRINT_ALLOW, f"{F_pawl:.0f} N on one tooth, {s_r:.1f} MPa at its root")
runback = 360 / RATCHET_TEETH
drop = runback / 360 * (Z_PIN / Z_GEAR) * 2 * math.pi * DRUM_R
check("run-back before the pawl catches", drop < 10, f"at most {runback:.0f} degrees of crank, {drop:.1f} mm drop")

lift = TURNS * 2 * math.pi * DRUM_R
check("lift per step", lift < 300, f"{lift:.0f} mm in {TURNS} turns")
wraps_side = DRUM_W / LINE_D
check("line lies in one layer", wraps_side >= TURNS + 3,
      f"{DRUM_W:.0f} mm drum holds {wraps_side:.0f} turns of {LINE_D} mm line side by side; {TURNS} + 3 needed")
fall = lift + TRAY_GAP
print(f"      worst fall {fall:.0f} mm, {W*fall/1000:.0f} J at 25 kg: soft tray, feet out of it")
check("coupon width rule", COUPON_FACE_MAX <= PIN_FACE, f"coupon no wider than {PIN_FACE:.0f} mm")

print("OPEN: how the steel pinion (plain 8 mm bore) is fixed to the REX shaft; plate outline and base screws.")
ok = all(checks)
print("gear rig fits:", ok)
raise SystemExit(0 if ok else 1)
