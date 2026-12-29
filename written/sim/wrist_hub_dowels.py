"""Wrist hub dowels: the check behind wrist_hollow.py version 15.

The v14 review showed a short dowel standing in the 1 mm tube wall carries a
couple the wall cannot hold. Here the dowels are turned round: each 4 mm
DIN 6325 dowel is pressed through a side hole in the steel hub of the hand
gear (MISUMI GEFHB1.0-28-10-15-W8-H22, S45C), and its inner end rides in a
slot cut in the tube wall, open at one end so the gear slides on.

All sizes in mm, forces in N, stresses in MPa. Plain python3, no packages.
Nothing here is measured. Exit 1 if any check is BAD.
"""
import math, sys

# --- figures carried from wrist_hollow.py v14 and my journal ---
T_HAND = 1.811e3      # N mm, the wrist limit at the hand (44 % rule), v14
N_DOWEL = 2           # two dowels, 180 deg apart
D = 4.0               # dowel diameter
L_DOWEL = 5.0         # 4 x 5 mm, a listed length
BORE_R = 6.5          # tube bore 13 mm: cables and the thumb lines pass here
TUBE_R = 7.5          # tube outside 15 mm
HUB_R = 11.0          # hub diameter 22
HUB_W = 8.0           # hub length 8 (W8): 2 mm of steel each side of the hole
# DIN 6325 ends, one maker's table on 4 mm (via the v14 review):
CROWN = 0.6           # crowned end
STEP = 1.4            # centering step end
# --- my limits ---
S45C_YIELD = 345.0    # normalised, JIS G4051 minimum; state of MISUMI's gear unknown
LIM_STEEL = S45C_YIELD / 2      # metal <= yield/2
LIM_TUBE = 72.5                  # tube metal, yield 145 / 2, as in v14
LIM_DOWEL = 100.0                # far under a hardened pin; I keep it low
LEAST_STEEL = 1.5                # my own floor for steel left beside a hole
SLOT_CLEAR = 0.02                # slot width over the dowel, each side total

bad = []
def check(name, ok, text):
    print(f"{'ok ' if ok else 'BAD'} {name}: {text}")
    if not ok:
        bad.append(name)

# Where the dowel sits: outer end flush with the hub, inner end into the bore.
outer = HUB_R
inner = outer - L_DOWEL
check("tip in bore", BORE_R - 1.0 <= inner < BORE_R,
      f"inner tip {inner:.2f} from axis, {BORE_R-inner:.2f} into the bore "
      "(v14 accepted 6.0 with the outer line at 2.12)")

# The force at the tube: the load lies in the wall, middle of 6.5..7.5.
r_tube = (BORE_R + TUBE_R) / 2
F = T_HAND / (N_DOWEL * r_tube)
print(f"    force per dowel at r = {r_tube:.2f}: {F:.1f} N")

# Which end is inward. Full width must reach into the wall at the dowel's
# loaded sides, 2 mm off its middle, where the curved wall lies between:
side = D / 2
wall_in = math.sqrt(BORE_R**2 - side**2)
wall_out = math.sqrt(TUBE_R**2 - side**2)
for end, ch in (("crown inward", CROWN), ("step inward", STEP)):
    full_from = inner + ch
    bear = max(0.0, wall_out - max(full_from, wall_in))
    p = F / (D * bear) if bear > 0 else float("inf")
    ok = p <= LIM_TUBE
    if end == "crown inward":
        check("tube wall, crown inward", ok,
              f"full width {bear:.2f} mm of wall at the sides, {p:.1f} <= {LIM_TUBE}")
    else:
        print(f"    (step inward: {bear:.2f} mm, {p:.1f} MPa: not allowed, "
              "so the step must end at the hub's outside)")
# So the dowel goes in step first from the bore outward: a punch under 4 mm
# through the opposite hole pushes it, with the hub off the tube.

# The steel hub carries the couple. Plate-edge rule with the lever to the
# MIDDLE of the hold (my rule since the forearm v8 review).
hold = HUB_R - TUBE_R                      # 3.5 mm of hub along the dowel
a = (TUBE_R - r_tube) + hold / 2           # load middle to hold middle
p_hub = F / (D * hold) * (1 + 6 * a / hold)
check("hub hole edge", p_hub <= LIM_STEEL,
      f"hold {hold:.2f}, lever {a:.2f}: {p_hub:.1f} <= {LIM_STEEL:.0f}")
# The outer 1.4 mm of hold is the step, not full width. Worst case: hold
# counted only on full width.
hold_f = hold - STEP
a_f = (TUBE_R - r_tube) + hold_f / 2
p_hub_f = F / (D * hold_f) * (1 + 6 * a_f / hold_f)
check("hub hole edge, step not counted", p_hub_f <= LIM_STEEL,
      f"hold {hold_f:.2f}, lever {a_f:.2f}: {p_hub_f:.1f} <= {LIM_STEEL:.0f}")

# Steel beside the hole, along the tube.
beside = (HUB_W - D) / 2
check("steel beside hole", beside >= LEAST_STEEL,
      f"{beside:.2f} each side >= {LEAST_STEEL}")

# The dowel itself: bending at the hub's bore face, and shear.
arm = TUBE_R - r_tube
M = F * arm
s_b = 32 * M / (math.pi * D**3)
tau = F / (math.pi * D**2 / 4)
check("dowel bending", s_b <= LIM_DOWEL, f"{s_b:.1f} <= {LIM_DOWEL:.0f}")
check("dowel shear", tau <= LIM_DOWEL, f"{tau:.1f} <= {LIM_DOWEL:.0f}")

# Play at the hand from slot clearance.
play_deg = math.degrees(SLOT_CLEAR / r_tube)
check("slot play", play_deg <= 0.25,
      f"{play_deg:.2f} deg at the hand for {SLOT_CLEAR} mm clearance")

# Along the tube: the slot's closed end stops the dowels one way; the inner
# ring of the 6802 bearing stops the hub face the other way. Slot length is
# hub-face-to-dowel-middle plus the dowel's half width plus a margin.
slot_len = HUB_W / 2 + D / 2 + 0.2
print(f"    slot open at the bearing end, {slot_len:.1f} mm long, "
      f"{D + SLOT_CLEAR:.2f} mm wide")

print("OPEN: hole size MISUMI drills for a 'side through hole' and whether it")
print("grips an h6/m6 dowel; S45C state; push-out force for the press.")
print("hub dowels fit:", not bad)
sys.exit(1 if bad else 0)
