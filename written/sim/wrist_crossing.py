#!/usr/bin/env python3
"""How my two thumb lines cross the wrist, which turns -90 to +90 degrees.

Why: the thumb servos sit in the forearm (forearm_layout v2) and their lines
must reach the thumb base on the palm's index face (thumb_base v1). The wrist
turns on the forearm's line (instar.xml v13, wrist range -90 to 90).

Two ways are checked:
 A. Sheaths run on across the wrist to the bracket. A sheath passes no pull
    change when bent, but its far end swings with the hand. How far, how much
    slack it needs, and how much it then bows.
 B. Sheaths end on the forearm. The bare line crosses the gap near the axis,
    through one eyelet on the forearm side and one on the hand side, at the
    same radius r and the same angle at wrist 0. Its length then grows with
    the wrist angle, and the thumb servo must pay that out in software.
    Not counted here: at each eyelet the line also turns by atan(chord/gap),
    about 49 deg at r 12, gap 15 and 90 deg of wrist, and that costs pull.

All positions are my own estimates in mm, wrist joint at the origin, x
forward, y to the index side, along the arm the gap. They are not measured.
"""
import math

WRIST_RANGE_DEG = 90          # instar.xml v13
SHEATH_FOREARM = (20.0, 18.3) # beside the wrist servo cheek, forearm_layout v2
SHEATH_HAND = (34.0, 5.0)     # thumb bracket stop, thumb_base v1, palm centre 0
FOREARM_IN_W = 42.0           # narrowest inside size at the wrist end (review)
FREE_GAP = (20, 40, 60)       # free sheath length along the arm I could give it
T1_DRUM_R = 8.0               # thumb_base v1
T1_USED_DEG = 152             # thumb_base v1
SERVO_TRAVEL_DEG = 300        # SCS0009 datasheet, 0..1023

def rot(p, a):
    c, s = math.cos(a), math.sin(a)
    return (c * p[0] - s * p[1], s * p[0] + c * p[1])

def way_a():
    print("A. sheath across the wrist")
    angs = [math.radians(d) for d in range(-WRIST_RANGE_DEG, WRIST_RANGE_DEG + 1, 3)]
    lat = [math.dist(rot(SHEATH_HAND, a), SHEATH_FOREARM) for a in angs]
    print(f"  far end moves {max(lat):.0f} mm sideways from the near end at "
          f"worst; the forearm is {FOREARM_IN_W:.0f} mm inside")
    out = []
    for g in FREE_GAP:
        d = [math.hypot(l, g) for l in lat]
        slack = max(d) - min(d)
        r = max(d) / min(d)
        lo, hi = 1e-6, 2 * math.pi - 1e-6   # arc of length S on chord Dmin
        for _ in range(100):
            m = (lo + hi) / 2
            if (m / 2) / math.sin(m / 2) < r: lo = m
            else: hi = m
        out.append((g, slack, math.degrees(lo)))
        print(f"  free length {g} mm: slack {slack:.1f} mm, bows {math.degrees(lo):.0f}"
              f" deg at its shortest, before any fixed bend")
    return max(lat), out

def coupling(r, g, deg):
    chord = 2 * r * math.sin(math.radians(deg) / 2)
    return math.hypot(g, chord) - g

def way_b():
    print("B. sheath ends on the forearm, bare line crosses near the axis")
    spare = (SERVO_TRAVEL_DEG - T1_USED_DEG) * math.pi / 180 * T1_DRUM_R
    print(f"  T1 servo travel left over: {SERVO_TRAVEL_DEG - T1_USED_DEG} deg"
          f" = {spare:.1f} mm of line on the {T1_DRUM_R:.0f} mm drum")
    rows = {}
    for r in (4, 8, 12):
        for g in (10, 15, 20):
            c = coupling(r, g, WRIST_RANGE_DEG)
            rows[(r, g)] = c
            print(f"  r {r:2d} mm, gap {g} mm: line grows {c:4.1f} mm at"
                  f" +-{WRIST_RANGE_DEG} deg = {math.degrees(c / T1_DRUM_R):3.0f}"
                  f" deg of T1 drum")
    return spare, rows

def checks():
    lat, a = way_a()
    spare, b = way_b()
    assert abs(coupling(10, 15, 90) - (math.sqrt(425) - 15)) < 1e-9
    assert coupling(8, 15, 0) == 0
    ok_a = lat < FOREARM_IN_W and all(bow < 90 for g, s, bow in a)
    ok_b = b[(12, 15)] < spare
    print("A fits:", ok_a, "| B fits at r 12, gap 15:", ok_b)
    return ok_a, ok_b

if __name__ == "__main__":
    checks()
