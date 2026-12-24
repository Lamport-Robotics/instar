"""Follow the tendon across one finger knuckle, from straight to 90 degrees.

Why: my finger v3 checks covered the plastic and never followed the line.
The review of v3 showed both line mouths sat behind the pin, so the path
shrank only for the first ~8 degrees and then grew; a pulled line cannot
close such a knuckle. This check must pass before any finger is printed.

Frame: pin at the origin, x along the finger toward the tip, y up the back,
so the palm side is negative y. Flexion turns the far segment toward the
palm. The near mouth is fixed in the near segment; the far mouth turns with
the far segment. The line is taken as straight between the two mouths, so
this is valid only while nothing lies between them (the far bore must be an
open groove to the palm face, which is the v4 plan).

Pass rule: path length strictly shrinks at every step from 0 to 90 degrees,
and the lever (distance from pin to the line) stays at least LEVER_MIN_MM.
Run: python3 finger_path.py   (no packages beyond the standard library)
"""
import math
import sys

NEAR_MOUTH = (-5.8, -3.5)   # mm, from finger v3 / palm v3: fork slot mouth
PALM_OFFSET = -3.5          # mm, line height on the palm side, both segments
LEVER_MIN_MM = 3.0          # my floor: below this the tip force falls too far
STEP_DEG = 0.5
SPOOL_TURN_DEG = 270        # how far I allow the spool to turn for a full close
KNUCKLES = 3


def far_mouth(a_mm, theta_deg):
    """Far mouth at a_mm along the far segment, turned by flexion theta."""
    t = math.radians(theta_deg)
    x, y = a_mm, PALM_OFFSET
    return (x * math.cos(t) + y * math.sin(t), -x * math.sin(t) + y * math.cos(t))


def path_and_lever(a_mm, theta_deg):
    nx, ny = NEAR_MOUTH
    fx, fy = far_mouth(a_mm, theta_deg)
    length = math.hypot(fx - nx, fy - ny)
    # distance from pin (origin) to the line through the two mouths
    lever = abs(nx * fy - ny * fx) / length
    return length, lever


def check(a_mm):
    steps = int(90 / STEP_DEG)
    l0, _ = path_and_lever(a_mm, 0)
    prev = l0
    stall = None
    min_lever = 1e9
    for i in range(1, steps + 1):
        th = i * STEP_DEG
        length, lever = path_and_lever(a_mm, th)
        min_lever = min(min_lever, lever)
        if length >= prev and stall is None:
            stall = th - STEP_DEG
        prev = length
    l90, _ = path_and_lever(a_mm, 90)
    take = l0 - l90
    ok = stall is None and min_lever >= LEVER_MIN_MM
    return ok, stall, take, min_lever


def main():
    print("far mouth  closes   take-up/knuckle  min lever  spool dia for %d deg" % SPOOL_TURN_DEG)
    all_ok = {}
    for a in (-4.24, -3.77, 0.0, 2.1, 4.0, 5.8):
        ok, stall, take, lev = check(a)
        total = take * KNUCKLES
        dia = total / (math.pi * SPOOL_TURN_DEG / 360.0)
        closes = "to 90" if stall is None else "stops %.1f" % stall
        print("%+6.2f mm  %-9s %6.2f mm        %5.2f mm   %5.1f mm  %s"
              % (a, closes, take, lev, dia, "PASS" if ok else "fail"))
        all_ok[a] = ok
    for th in (0, 45, 90):
        print("4.0 mm ahead, %2d deg: path %.2f mm, lever %.2f mm"
              % ((th,) + path_and_lever(4.0, th)))
    # The v4 choice is 4.0 mm ahead; it must pass.
    sys.exit(0 if all_ok[4.0] else 1)


if __name__ == "__main__":
    main()
