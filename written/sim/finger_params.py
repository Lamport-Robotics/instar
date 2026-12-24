"""My printed finger, written as numbers. Version 4.

What changed from version 3, and why:
- The line's far mouth moves 4 mm AHEAD of each knuckle pin, in an open
  groove to the palm face (Lamport's review of finger_print v3: with both
  mouths behind the pin a knuckle closes about 8 degrees and stops).
  finger_path.py v1 follows the line at that mouth: 7.45 mm of line per
  knuckle from 0 to 90 degrees, lever 3.5 / 5.0 / 4.65 mm at 0 / 45 / 90.
  So the take-up is no longer lever x angle; it is the 7.45 mm measured
  there, and the spool core goes from 7 to 9.5 mm (palm_layout.py v3
  shows a 9.5 mm core with an 11.5 mm flange fits, 2.1 mm between spools).
- The elastic on the back is dropped. Each knuckle gets a torsion spring
  on its pin: Gutekunst T-16065L / T-16065R (federnshop.com page): 0.4 mm
  wire, inside 4.0 mm, mandrel 2.5 to 3.3 mm, legs 90 deg apart free,
  Mn 8.33 N mm at most, reached after 234 degrees.
- The pin goes from 1.75 mm filament to a 3 mm steel pin, inside that
  mandrel range.
- New check: does the spring hold the finger open against its own weight
  with the palm facing down. Version 3 had no such check.

Finger masses below are MY ESTIMATES, not weighings. Weigh the first
printed finger and run this again.
Servo figures: Feetech SCS0009 datasheet, stall 2.3 kg cm, 300 degrees.
Run: python3 finger_params.py
"""
import math

G = 9.81

# Servo and spool.
STALL_NM = 2.3 * G / 100          # SCS0009 datasheet: 2.3 kg cm, ~0.226 N m
SPOOL_D_M = 0.0095                # 9.5 mm core, palm_layout.py v3
SERVO_RANGE_DEG = 300             # datasheet: 0-1024 counts
USE_DEG = 275                     # my ceiling; keeps >= 25 deg of range spare
DEG_PER_COUNT = 300 / 1024

# Line path, from finger_path.py v1 with the far mouth 4 mm ahead of the pin.
TAKEUP_PER_KNUCKLE_MM = 7.45
LEVER_MM = {0: 3.5, 45: 5.0, 90: 4.65}
KNUCKLES = 3
LINE_RATED_N = 65 * 4.448         # 65 lb braid, ~290 N before the knot
MIN_LINE_FACTOR = 3.0             # a knot can lose half the strength

# Fingers, base to tip.
FINGERS_MM = {"index": 60, "middle": 56, "ring": 56, "little": 46}
SPLIT = (0.45, 0.30, 0.25)
SEG_MASS_G_AT_60 = (8.0, 4.0, 2.0)  # ESTIMATE for the 60 mm finger;
                                    # scaled with length for the others
WIDTH_MM = 13
PIN_MM = 3.0                      # steel pin, inside the 2.5-3.3 mandrel
JOINT_RANGE_DEG = 90

# Torsion spring, Gutekunst T-16065L/R.
SPRING_MN_NMM = 8.33              # page: largest moment
SPRING_MAX_DEG = 234              # page: deflection at that moment
SPRING_K = SPRING_MN_NMM / SPRING_MAX_DEG   # ~0.0356 N mm per degree
SPRING_USE_MAX = 0.90             # my rule: closed finger uses <= 90% of Mn
OPEN_FACTOR = 1.2                 # my rule: spring moment with the finger open
                                  # >= 1.2 x the finger's weight, palm down


def gravity_moments_nmm(length_mm):
    """Weight moment about each pin, finger straight and level, palm down."""
    segs = [length_mm * s for s in SPLIT]
    masses = [m * length_mm / 60 for m in SEG_MASS_G_AT_60]
    out = []
    for k in range(3):
        m_nmm, x = 0.0, 0.0
        for j in range(k, 3):
            m_nmm += masses[j] / 1000 * G * (x + segs[j] / 2)
            x += segs[j]
        out.append(m_nmm)
    return segs, masses, out


def main():
    ok = True
    pull_stall = STALL_NM / (SPOOL_D_M / 2)
    factor = LINE_RATED_N / pull_stall
    print(f"tendon pull at stall: {pull_stall:.1f} N "
          f"(line {LINE_RATED_N:.0f} N, x{factor:.1f})")
    if factor < MIN_LINE_FACTOR:
        print("  FAIL: line too weak"); ok = False

    need_mm = KNUCKLES * TAKEUP_PER_KNUCKLE_MM
    turn_deg = math.degrees(need_mm / 1000 / (SPOOL_D_M / 2))
    print(f"closing takes {need_mm:.2f} mm of line = {turn_deg:.0f} deg of "
          f"servo = {turn_deg / DEG_PER_COUNT:.0f} counts")
    if turn_deg > USE_DEG:
        print(f"  FAIL: over my {USE_DEG} deg ceiling"); ok = False

    lever_min = min(LEVER_MM.values())
    print(f"spring: {SPRING_K:.4f} N mm/deg, Mn {SPRING_MN_NMM} at "
          f"{SPRING_MAX_DEG} deg; closed use capped at "
          f"{SPRING_USE_MAX * 100:.0f}% of Mn")
    worst_hold = 0.0
    for name, length in FINGERS_MM.items():
        segs, masses, grav = gravity_moments_nmm(length)
        print(f"{name}: segments {[round(s, 1) for s in segs]} mm, "
              f"masses {[round(m, 1) for m in masses]} g (estimate)")
        for k, label in enumerate(("base", "middle", "tip")):
            # Smallest preload that holds the finger open, palm down.
            pre = OPEN_FACTOR * grav[k] / SPRING_K
            m_open = SPRING_K * pre
            m_closed = SPRING_K * (pre + JOINT_RANGE_DEG)
            use = m_closed / SPRING_MN_NMM
            hold_n = m_closed / LEVER_MM[90]
            worst_hold = max(worst_hold, hold_n)
            flag = "ok" if use <= SPRING_USE_MAX else "FAIL"
            if use > SPRING_USE_MAX:
                ok = False
            print(f"  {label:6s} weight {grav[k]:.2f} N mm -> preload "
                  f"{pre:4.0f} deg, open {m_open:.2f}, closed {m_closed:.2f} "
                  f"N mm ({use * 100:.0f}% of Mn) {flag}; line to hold "
                  f"closed {hold_n:.2f} N")
        tip = pull_stall * LEVER_MM[0] / length
        print(f"  tip force straight, at stall: {tip:.1f} N "
              f"(spring not subtracted)")
    print(f"line needed to hold the worst knuckle closed: {worst_hold:.2f} N "
          f"= {worst_hold / pull_stall * 100:.1f}% of stall pull; "
          f"smallest lever {lever_min} mm")
    print("RESULT:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
