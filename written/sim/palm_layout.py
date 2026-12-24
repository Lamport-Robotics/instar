"""Palm layout check, version 3. Not a drawing yet: boxes only.
Places the Feetech SCS0009 servos of one hand and checks that every box
clears the walls and every other box.
Axes: x across the palm (0 = little-finger edge, 60 = thumb edge), y from
wrist (0) to knuckle line, z from palm skin (0) to back of hand.
Sizes: palm 65 x 60 x 30 mm; SCS0009 23.2 x 12.1 x 25.25 mm (datasheet,
shaft taken along the 25.25 side; check on the real servo).

Version 3:
- The spool grows for finger v4. The line mouth moves 4 mm ahead of each
  pin, so a closed finger takes up 22.3 mm of line (sim/finger_path.py).
  On 270 degrees of servo turn that needs a 9.5 mm core. Less than one
  turn of line is wound, so the flange only has to stand 1 mm above the
  core: 11.5 mm. A 13.5 mm flange (core + 4 as in spool v1) would put the
  little finger's spool through the wall and leave 0.1 mm between spools.
- Asks whether an opening spring, Lee Spring EIM025B07S (2.49 mm across,
  24.99 mm free, stretched by 28 mm for a closed finger), can lie straight
  in the palm above the finger servos, one per finger. The only free layer
  is between the servo tops and the back wall. It prints, per finger, how
  long a straight channel fits there.
Thumb as in version 2: swing servo shaft out through the thumb-side wall,
flex servo in the thumb base (that housing still OPEN)."""

PALM = (60.0, 65.0, 30.0)
WALL = 2.0          # printed outer wall, palm and back
WRIST_WALL = 4.0    # palm drawing v2: thicker wall for the wrist servo horn
GAP = 1.5           # web between neighbouring pockets
SV_W, SV_L, SV_H = 12.1, 23.2, 25.25   # width, length, height incl. boss
SPOOL_CORE = 9.5    # finger v4 take-up 22.3 mm over 270 degrees
SPOOL_D = SPOOL_CORE + 2.0   # 1 mm lip: under one turn of line is wound
SPOOL_L = 7.5
TENDON_Z = 5.0      # finger tendons run in z 2..5 above the palm skin

# Opening spring (Lee Spring EIM025B07S page): 2.49 mm OD, 24.99 mm free.
SPRING_OD = 2.49
SPRING_FREE = 24.99
SPRING_STRETCH = 28.0   # finger review, 23 Dec: about 9.2 mm per knuckle x 3
SPRING_CLEAR = 0.3      # air round a moving spring, each side. A choice.
HOOK_ROOM = 4.0         # anchor at the wrist end and turn at the knuckle end. A guess.

boxes = {}  # name: (x0, y0, z0, x1, y1, z1)

for i, name in enumerate(["little", "ring", "middle", "index"]):
    x0 = WALL + i * (SV_W + GAP)
    y0 = WRIST_WALL
    boxes[name] = (x0, y0, WALL, x0 + SV_W, y0 + SV_H, WALL + SV_L)
    sx = x0 + SV_W / 2
    boxes[name + "_spool"] = (sx - SPOOL_D / 2, y0 + SV_H, WALL + SV_L / 2 - SPOOL_D / 2,
                              sx + SPOOL_D / 2, y0 + SV_H + SPOOL_L, WALL + SV_L / 2 + SPOOL_D / 2)

ty0 = boxes["index_spool"][4] + GAP
boxes["thumb_swing"] = (PALM[0] - WALL - SV_H, ty0, PALM[2] - WALL - SV_W,
                        PALM[0] - WALL, ty0 + SV_L, PALM[2] - WALL)

boxes["tendon_lane"] = (WALL, boxes["index_spool"][4], WALL,
                        PALM[0] - WALL, PALM[1] - WALL, TENDON_Z)

def overlap(a, b):
    return all(a[k] < b[k + 3] and b[k] < a[k + 3] for k in range(3))

ok = True
for n, b in boxes.items():
    for k in range(3):
        if b[k] < WALL - 1e-9 or b[k + 3] > PALM[k] - WALL + 1e-9:
            print(f"FAIL {n} outside walls on axis {'xyz'[k]}: {b[k]:.2f}..{b[k+3]:.2f}")
            ok = False
names = list(boxes)
for i in range(len(names)):
    for j in range(i + 1, len(names)):
        if overlap(boxes[names[i]], boxes[names[j]]):
            print(f"FAIL {names[i]} overlaps {names[j]}")
            ok = False

gaps = [boxes[b][0] - boxes[a][3] for a, b in
        [("little_spool", "ring_spool"), ("ring_spool", "middle_spool"), ("middle_spool", "index_spool")]]
print(f"spool flange {SPOOL_D:.1f} mm, smallest gap between spools {min(gaps):.2f} mm")
print(f"little spool to wall {boxes['little_spool'][0] - WALL:.2f} mm")

# Spring layer: above the servo tops, under the back wall.
layer_z0 = max(boxes[n][5] for n in ["little", "ring", "middle", "index"])
layer_z1 = PALM[2] - WALL
need_h = SPRING_OD + 2 * SPRING_CLEAR
need_len = SPRING_FREE + SPRING_STRETCH + HOOK_ROOM
print(f"spring layer z {layer_z0:.2f}..{layer_z1:.2f} = {layer_z1 - layer_z0:.2f} mm, spring needs {need_h:.2f} mm")
print(f"spring channel needs {need_len:.1f} mm straight (free {SPRING_FREE} + stretch {SPRING_STRETCH} + ends {HOOK_ROOM})")
fit = 0
for name in ["little", "ring", "middle", "index"]:
    cx = (boxes[name][0] + boxes[name][3]) / 2
    ch = (cx - need_h / 2, WRIST_WALL, layer_z0, cx + need_h / 2, PALM[1] - WALL, layer_z0 + need_h)
    y_end = PALM[1] - WALL
    for n, b in boxes.items():
        if n in ("tendon_lane",):
            continue
        if b[0] < ch[3] and ch[0] < b[3] and b[2] < ch[5] and ch[2] < b[5] and b[4] > ch[1]:
            y_end = min(y_end, b[1])
    length = y_end - WRIST_WALL
    good = length >= need_len and layer_z1 - layer_z0 >= need_h
    fit += good
    print(f"  {name:7s} channel y {WRIST_WALL:.1f}..{y_end:.1f} = {length:.1f} mm  {'fits' if good else 'DOES NOT FIT'}")
print(f"springs that fit straight in the palm: {fit} of 4")
print("ALL CLEAR" if ok else "LAYOUT FAILS")
