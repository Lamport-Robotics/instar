"""Wrist parts that do not set the stack, version 3.

Moved out of sim/wrist_hollow.py at its version 15 so that file fits on one
page: the Oldham disc's walls and cross pin, the forearm shell, and the
elbow plate on the RS00. Every figure comes from wrist_hollow.py itself,
run here quietly, so the two cannot disagree. Plain python3. Exit 1 if any
check is BAD. Nothing is printed, bought or measured.

Version 3 follows wrist_hollow v17: stub 8 mm, cross pin 2.5 mm, collar
dowels 3 mm. The collar's steel walls and its dowels' bearing and shear at
limit and stall moved here from wrist_hollow, with the Oldham dowels'
bending at full stall as an open line. Labels read the sizes from the
file. The stall lines that were BAD in version 2 for a 2 mm pin in a 6 mm
stub now pass: 75, 110 and 40 MPa.

From version 2:
- Each side of the stub is one shear plane carrying the force at the stub's
  skin, so the cross pin's shear is F / one area.
- The collar, cross pin and stub are in the same line as the hub dowels, and
  nothing else stops the servo, so they are checked at full stall too (my
  rule: metal at most half its yield, also at stall), with the pin's
  pressure on the stub hole's edge and the twist of a holed stub.
- The steel of the stub and the cross pin is not chosen. STUB_ALLOW and
  PIN_ALLOW are my working floor, not figures from a page.
- Still open, not checked here: the elbow plate's screws under the elbow
  motor's own torque in the plate's plane (the review's 225 N at 14 N m).
"""
import contextlib, io, math, os, runpy

_buf = io.StringIO()
with contextlib.redirect_stdout(_buf):
    G = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "wrist_hollow.py"),
                       run_name="wrist_hollow")
if not G["ok"]:
    print("wrist_hollow.py itself has a BAD check; run it first")
    raise SystemExit(1)
globals().update({k: v for k, v in G.items() if k.isupper() or k in
                  ("W", "hand_cap", "servo", "top", "t_lim", "oldham_cap")})

ok = True
def check(name, good, text):
    global ok
    ok &= good
    print(f"[{'ok ' if good else 'BAD'}] {name}: {text}")

# STS3215 stall torque, N m, as listed for my wrist servo (robotshop page, 2.94).
# The stub turns with the servo, one to one, so this is the stub's torque at stall.
SERVO_STALL = 2.94
PIN_ALLOW = 100.0   # MPa, shear in the cross pin; steel not chosen, working floor only
STUB_ALLOW = 100.0  # MPa, stub twist and hole edge; steel not chosen, working floor only

# --- Oldham disc: walls round the dowels, and the collar's cross pin
check("horn wall outside a 3 mm dowel", HORN_D / 2 - DOG_R - HORN_PIN_D / 2 >= 1.2,
      f"{HORN_D/2 - DOG_R - HORN_PIN_D/2:.2f} mm to the horn's rim")
check(f"collar wall outside a {COLLAR_PIN_D:.0f} mm dowel", COLLAR_D / 2 - LOW_R - COLLAR_PIN_D / 2 >= 1.2,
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

a_pin = math.pi * XPIN_D**2 / 4
# stub with a hole across it: nominal section modulus pi D^3/16 - d D^2/6 (no factor for the hole's edge)
Z_stub = math.pi * STUB_D**3 / 16 - XPIN_D * STUB_D**2 / 6
for label, T in (("limit", t_lim), ("stall", SERVO_STALL)):
    F_x = T * 1000 / STUB_D          # N at the stub's skin, each side; one shear plane per side
    tau_x = F_x / a_pin
    check(f"{XPIN_D:.1f} mm cross pin shear, at {label}", tau_x <= PIN_ALLOW,
          f"{F_x:.0f} N on one plane each side, {tau_x:.1f} MPa (allow {PIN_ALLOW:.0f})")
    p_e = 6 * T * 1000 / (XPIN_D * STUB_D**2)
    check(f"pin on the stub hole's edge, at {label}", p_e <= 2 * STUB_ALLOW,
          f"{p_e:.0f} MPa (allow {2*STUB_ALLOW:.0f}, bearing at twice shear floor)")
    tau_s = T * 1000 / Z_stub
    check(f"{STUB_D:.0f} mm stub twist with the hole, at {label}", tau_s <= STUB_ALLOW,
          f"{tau_s:.0f} MPa on what is left (allow {STUB_ALLOW:.0f})")
check("collar hub around the cross pin", (COLLAR_T - XPIN_D) / 2 >= 1.5, f"{(COLLAR_T-XPIN_D)/2:.2f} mm each side")
xp_air = LOW_R - COLLAR_PIN_D / 2 - XPIN_D / 2
check("cross pin clear of the collar's dowels (square to them)", xp_air >= 1.0,
      f"{xp_air:.2f} mm from the cross pin's skin to a dowel hole")

# --- collar (v3, moved from wrist_hollow v17): steel round its dowel holes and the stub
check("collar steel from dowel hole to the stub's bore", LOW_R - COLLAR_PIN_D / 2 - STUB_D / 2 >= LEAST_STEEL - EPS,
      f"{LOW_R - COLLAR_PIN_D/2 - STUB_D/2:.2f} mm")
check("collar steel from dowel hole to its rim", COLLAR_D / 2 - LOW_R - COLLAR_PIN_D / 2 >= LEAST_STEEL,
      f"{COLLAR_D/2 - LOW_R - COLLAR_PIN_D/2:.2f} mm")
for case, t_s in (("limit", SERVO_LIM), ("stall", SERVO_PEAK)):
    Fc = t_s * 1000 / (N_COLLAR_PINS * LOW_R)
    p_c = Fc / (COLLAR_PIN_D * COLLAR_PIN_IN)
    tau_c = Fc / (math.pi * COLLAR_PIN_D**2 / 4)
    check(f"collar dowels at {case}: bearing in the collar, shear",
          p_c <= SIGMA_ALLOW and tau_c <= 100,
          f"{Fc:.0f} N each on {N_COLLAR_PINS}, bearing {p_c:.1f}, shear {tau_c:.1f} MPa")

# Oldham dowels at full stall. DIN 6325 is hardened; its yield is not read, so
# these are printed and not judged. The acetal disc reaches 10 MPa first.
Fp_st = SERVO_STALL * 1000 / (2 * DOG_R)
for name, d, engage, ch in OLDHAM:
    arm = GAP_D + engage / 2
    print(f"[open] {name} bending at full stall: {Fp_st * arm * 32 / (math.pi * d**3):.0f} MPa; "
          f"the disc reaches 10 MPa at {oldham_cap:.2f} N m")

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

# --- elbow plate, standing on the RS00 output face
# M_e is the hand and 1 kg held still. A bump or the forearm's own weight is not in it,
# and neither is the elbow motor's torque in the plate's plane: open, see header.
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
print(f"  tighten each M3 to about {K*CLAMP_N*3.0/1000:.2f} N m for {CLAMP_N:.0f} N (K {K}, not measured)")
for n, dia in ((6, 21.0), (4, 38.0)):
    r_s = dia / 2
    Ft = M_e * r_s / (n * r_s**2 / 2)
    Fs = M_e / (n * r_s) + W / n
    check(f"{n} x M3 on {dia:.0f} mm", Ft + CLAMP_N <= M3_PROOF and Fs <= 0.2 * CLAMP_N + 50,
          f"tension {Ft:.0f} N + clamp {CLAMP_N:.0f}; shear {Fs:.0f} N")
    p_w = (CLAMP_N + Ft) / w_area
    check(f"washer, {n} screws", p_w <= PRINT_ALLOW, f"{p_w:.1f} MPa under {WASHER_OD:.0f} mm")

print(f"\nwrist parts fit: {ok}")
raise SystemExit(0 if ok else 1)
