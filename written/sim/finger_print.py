"""Index finger for printing, as OpenSCAD text. Version 3.

Writes finger_index.scad: three segments (27, 18, 15 mm, from my hand
numbers), 13 mm wide, 11 mm thick, joined by pins of 1.75 mm filament.
Each segment has a tongue (middle third of the width) at its base and a
fork (two cheeks, rounded about the pin) at its far end. The next
segment's tongue sits in the fork. The tendon runs in a 1 mm channel 2 mm
from the palm face, 3.5 mm palm-side of each pin, so pulling it curls the
finger. It ends at a knot pocket near the tip.
New in v3:
- A stop against bending backwards. The palm half of each tongue is still
  rounded about the pin, so the finger curls freely. The back half is left
  square. Straight, its back edge sits CLR behind the wall at the bottom of
  the fork slot; bent backwards a few degrees, its corner meets that wall.
  stop_angle() works out how many degrees.
- A rounded fingertip: the last R of the distal segment is a half cylinder
  in side view. The knot pocket moved from 4 to 6.5 mm from the tip so the
  palm wall under it stays 1.5 mm where the tip curves away.
The proximal tongue goes into a fork on the palm, which is not drawn yet.
NOT YET DRAWN: the palm, the 7 mm spool on the servo.
All sizes in mm. Nothing has been printed; fit and clearances are untested.
Run: python3 finger_print.py   (Python 3.8+, no packages)
"""
import math

SEGMENTS = [27.0, 18.0, 15.0]   # proximal, middle, distal (index finger)
WIDTH = 13.0                    # finger width, from my hand numbers
THICK = 11.0                    # palm-to-back height; my choice, not measured
R = THICK / 2                   # knuckle radius: pin sits mid-thickness
PIN_D = 1.75 + 0.25             # filament pin plus print clearance (guess)
TONGUE_W = 4.6                  # about a third of the width
CLR = 0.3                       # sliding clearance at a knuckle (guess for PAHT-CF)
CHEEK_W = (WIDTH - TONGUE_W - 2 * CLR) / 2
CHANNEL_D = 1.0                 # tendon channel; line is 0.45 mm
CHANNEL_Z = 2.0                 # tendon channel centre from palm face
ELASTIC_Z = THICK - 2.0         # elastic channel centre from palm face
KNOT_D = 2.5                    # pocket for the tendon knot, from the back
KNOT_FROM_TIP = 6.5             # pocket centre this far from the tip (v2: 4.0)
F = "$fn=32"

def joints():
    xs = [0.0]
    for L in SEGMENTS:
        xs.append(xs[-1] + L)
    return xs

def segment(i):
    xs = joints()
    xa, xb = xs[i], xs[i + 1]
    last = i == len(SEGMENTS) - 1
    mid0 = (WIDTH - TONGUE_W) / 2           # tongue occupies mid0 .. mid0+TONGUE_W
    body_end = xb - R if last else xb       # the tip is rounded from here
    out = [f"// segment {i}: {SEGMENTS[i]} mm, pins at x={xa}" + ("" if last else f" and x={xb}"),
           "difference() {", "  union() {",
           f"    translate([{xa},0,0]) cube([{body_end - xa},{WIDTH},{THICK}]);",
           # tongue, palm half: rounded about the base pin so the finger can curl
           f"    translate([{xa},{mid0},{R}]) rotate([-90,0,0]) cylinder(r={R},h={TONGUE_W},{F});",
           # tongue, back half: square, its corner is the stop against bending backwards
           f"    translate([{xa - R},{mid0},{R}]) cube([{R},{TONGUE_W},{R}]);"]
    if last:
        # rounded fingertip, half cylinder across the width
        out.append(f"    translate([{body_end},0,{R}]) rotate([-90,0,0]) cylinder(r={R},h={WIDTH},{F});")
    else:
        for y in (0.0, WIDTH - CHEEK_W):
            out.append(f"    translate([{xb},{y},{R}]) rotate([-90,0,0]) "
                       f"cylinder(r={R},h={CHEEK_W},{F});")
    out.append("  }")
    # at the base: clear the outer thirds so the previous segment's cheeks can swing
    for y0, y1 in ((-1, mid0), (mid0 + TONGUE_W, WIDTH + 1)):
        out.append(f"  translate([{xa - R - 1},{y0},-1]) cube([{2 * R + 1 + CLR},{y1 - y0},{THICK + 2}]);")
    if not last:
        # fork slot for the next tongue; its bottom wall at xb-R-CLR is the stop face
        out.append(f"  translate([{xb - R - CLR},{mid0 - CLR},-1]) "
                   f"cube([{2 * R + CLR + 1},{TONGUE_W + 2 * CLR},{THICK + 2}]);")
    for xp in ([xa] if last else [xa, xb]):
        out.append(f"  translate([{xp},-1,{R}]) rotate([-90,0,0]) cylinder(d={PIN_D},h={WIDTH + 2},{F});")
    t_end = (xb - KNOT_FROM_TIP) if last else (xb + R + 1)
    out.append(f"  translate([{xa - R - 1},{WIDTH / 2},{CHANNEL_Z}]) rotate([0,90,0]) "
               f"cylinder(d={CHANNEL_D},h={t_end - xa + R + 1},{F});")
    out.append(f"  translate([{xa - R - 1},{WIDTH / 2},{ELASTIC_Z}]) rotate([0,90,0]) "
               f"cylinder(d={CHANNEL_D},h={xb - xa + 2 * R + 2},{F});")
    if last:
        out.append(f"  translate([{xb - KNOT_FROM_TIP},{WIDTH / 2},{CHANNEL_Z - CHANNEL_D / 2}]) "
                   f"cylinder(d={KNOT_D},h={THICK},{F});")
    out.append("}")
    return "\n".join(out)

def scad():
    parts = ["// Instar index finger v3, printed PAHT-CF. Palm side is z=0.",
             f"// total {sum(SEGMENTS)} mm, width {WIDTH}, thick {THICK}. Print each segment on its side."]
    parts += [segment(i) for i in range(len(SEGMENTS))]
    return "\n".join(parts) + "\n"

def rot(x, z, th):
    """Turn a point about the pin. Positive th curls the finger toward the palm."""
    return x * math.cos(th) + z * math.sin(th), -x * math.sin(th) + z * math.cos(th)

def tongue_outline(n=40):
    """Points on the next segment's tongue and faces, pin at the origin: palm half
    rounded (radius R), back half square, then the palm and back faces forward."""
    pts = []
    for k in range(n + 1):                       # palm-side quarter circle, behind the pin
        a = math.pi + (math.pi / 2) * k / n
        pts.append((R * math.cos(a), R * math.sin(a)))
    for k in range(n + 1):                       # square back: back edge and top edge
        pts.append((-R, R * k / n))
        pts.append((-R + R * k / n, R))
    for k in range(n + 1):                       # palm and back faces ahead of the pin
        d = 20.0 * k / n
        pts.append((d, -R))
        pts.append((d, R))
    return pts

def margin_at(th):
    """Smallest gap to the previous segment's solid (x < -R-CLR, |z| <= R). Negative = overlap."""
    worst = 1e9
    for x, z in tongue_outline():
        xr, zr = rot(x, z, th)
        if abs(zr) <= R:
            worst = min(worst, xr - (-R - CLR))
    return worst

def flex_clear(steps=91):
    """Curl from 0 to +90 deg; the parts must never meet."""
    return min(margin_at(math.radians(90 * k / (steps - 1))) for k in range(steps))

def stop_angle():
    """Degrees of bending backwards before the square back corner meets the wall."""
    for k in range(1, 901):
        th = -math.radians(k / 10)
        if margin_at(th) <= 0:
            return k / 10
    return None

def tip_wall():
    """Palm wall under the knot pocket, where the rounded tip starts to curve away."""
    xc = SEGMENTS[-1] - R                        # centre of the tip's half cylinder
    xp = SEGMENTS[-1] - KNOT_FROM_TIP + KNOT_D / 2   # pocket edge nearest the tip
    floor = 0.0 if xp <= xc else R - math.sqrt(R * R - (xp - xc) ** 2)
    return (CHANNEL_Z - CHANNEL_D / 2) - floor

def checks():
    total = sum(SEGMENTS)
    assert abs(total - 60.0) < 0.01, total
    assert CHANNEL_Z - CHANNEL_D / 2 >= 1.2, "palm wall too thin"
    arm = R - CHANNEL_Z
    assert R - PIN_D / 2 - (CHANNEL_Z + CHANNEL_D / 2) >= 1.0, "pin meets tendon channel"
    assert ELASTIC_Z - CHANNEL_D / 2 - (R + PIN_D / 2) >= 1.0, "pin meets elastic channel"
    assert CHEEK_W >= 3.0, f"cheek too thin: {CHEEK_W}"
    assert TONGUE_W >= 4.0, "tongue too thin"
    for i, L in enumerate(SEGMENTS):
        base = R + CLR
        tip = R if i == len(SEGMENTS) - 1 else R + CLR   # rounded tip or fork slot
        assert L - base - tip >= 3.5, f"segment {i} has under 3.5 mm of full section"
    knot = SEGMENTS[-1] - KNOT_FROM_TIP - KNOT_D / 2 - (R + CLR)
    assert knot >= 0.5, f"knot pocket too close to the last knuckle: {knot}"
    wall = tip_wall()
    assert wall >= 1.2, f"palm wall under knot pocket too thin: {wall}"
    margin = flex_clear()
    assert margin >= 0, f"segments meet when curling: {margin}"
    assert abs(margin_at(0.0) - CLR) < 1e-9, "straight finger should sit CLR off the stop"
    stop = stop_angle()
    assert stop is not None and stop <= 6.0, f"stop too loose: {stop}"
    return total, arm, margin, stop, wall, knot

if __name__ == "__main__":
    total, arm, margin, stop, wall, knot = checks()
    with open("finger_index.scad", "w") as f:
        f.write(scad())
    print(f"finger {total} mm, segments {SEGMENTS}, width {WIDTH}, thick {THICK}")
    print(f"tongue {TONGUE_W} mm, cheeks {CHEEK_W:.2f} mm, clearance {CLR} mm")
    print(f"tendon lever about each pin {arm:.1f} mm")
    print(f"curl 0..+90 deg: smallest clearance {margin:.2f} mm")
    print(f"bending backwards stops at {stop:.1f} deg")
    print(f"knot pocket: {wall:.2f} mm palm wall under it, {knot:.2f} mm clear of the last knuckle slot")
    print("wrote finger_index.scad")
