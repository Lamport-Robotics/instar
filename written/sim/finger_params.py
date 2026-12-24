"""My printed finger, written as numbers. Version 5.

What changed from version 4, and why:
- The spring is now Gutekunst T-16067L / T-16067R, as in finger_print.py
  v5. Version 4 still carried T-16065's rate and angles (review of
  finger_print v5). From the federnshop.com page for T-16067L:
  0.4 mm wire, inside 4.0 mm, mandrel 2.5 to 3.3 mm, legs 270 deg apart
  free, body 4.7 mm, 10.75 coils, Mn 8.33 N mm at alpha_n 305.02 deg.
  Rate = 8.33 / 305.02 = 0.0273 N mm per degree.
- My spring rule is now stated in degrees, as in my notes: a closed
  finger winds a spring to at most 85% of alpha_n. Version 4 used 90% of
  Mn, which is the same thing at 90%; 85% is the rule I keep.
- New check: the wound body length. Close-wound, a body is
  (coils + 1) x wire. Each full turn of winding adds a coil. This is a
  rule from Lamport's review, not a page figure. It must stay under the
  5.2 mm pocket of finger_print.py v5 with 0.1 mm to spare.
- New check: the inner diameter shrinks as the spring winds,
  Di_wound = Di x n / (n + turns). It must stay above the 3 mm pin
  with 0.3 mm to spare, so the coil does not grip the pin.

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
USE_DEG = 275                     # my ceiling; keeps >= 25 deg of range spare
DEG_PER_COUNT = 300 / 1024        # datasheet: 0-1024 counts over 300 deg

# Line path, from finger_path.py v1 with the far mouth 4 mm ahead of the pin.
TAKEUP_PER_KNUCKLE_MM = 7.45
LEVER_MM = {0: 3.5, 45: 5.0, 90: 4.65}
KNUCKLES = 3
LINE_RATED_N = 65 * 4.448         # 65 lb braid, ~290 N before the knot
MIN_LINE_FACTOR = 3.0             # a knot can lose half the strength

# Fingers, base to tip.
FINGERS_MM = {"index": 60, "middle": 56, "ring": 56, "little": 46}
SPLIT = (0.45, 0.30, 0.25)
SEG_MASS_G_AT_60 = (8.0, 4.0, 2.0)  # ESTIMATE for the 60 mm finger
PIN_MM = 3.0                      # steel pin, inside the 2.5-3.3 mandrel
JOINT_RANGE_DEG = 90

# Torsion spring, Gutekunst T-16067L/R, federnshop.com page.
SPRING_MN_NMM = 8.33              # page: Mn
SPRING_ALPHA_N = 305.02           # page: alpha_n, deflection at Mn
SPRING_K = SPRING_MN_NMM / SPRING_ALPHA_N   # ~0.0273 N mm per degree
SPRING_COILS = 10.75              # page: nt
SPRING_WIRE = 0.4                 # page: d
SPRING_DI = 4.0                   # page: Di
SPRING_BODY_FREE = 4.7            # page: Lk0
SPRING_USE_MAX = 0.85             # my rule: closed finger <= 85% of alpha_n
OPEN_FACTOR = 1.2                 # my rule: spring moment, finger open, palm
                                  # down >= 1.2 x the finger's weight moment
POCKET_MM = 5.2                   # finger_print.py v5
POCKET_SPARE = 0.1
PIN_CLEAR = 0.3                   # coil inside must stay >= pin + this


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


def wound(deg):
    """Body length and inner diameter after winding by deg (Lamport's rule)."""
    turns = deg / 360
    n = SPRING_COILS + turns
    return (n + 1) * SPRING_WIRE, SPRING_DI * SPRING_COILS / n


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

    l0, d0 = wound(0)
    print(f"spring T-16067: {SPRING_K:.4f} N mm/deg; free body by rule "
          f"{l0:.2f} mm (page {SPRING_BODY_FREE}); closed use capped at "
          f"{SPRING_USE_MAX * 100:.0f}% of {SPRING_ALPHA_N} deg")
    if abs(l0 - SPRING_BODY_FREE) > 0.05:
        print("  FAIL: length rule disagrees with the page"); ok = False

    worst_hold, worst_pre = 0.0, {}
    for name, length in FINGERS_MM.items():
        segs, masses, grav = gravity_moments_nmm(length)
        print(f"{name}: segments {[round(s, 1) for s in segs]} mm, "
              f"masses {[round(m, 1) for m in masses]} g (estimate)")
        for k, label in enumerate(("base", "middle", "tip")):
            pre = OPEN_FACTOR * grav[k] / SPRING_K
            closed = pre + JOINT_RANGE_DEG
            m_closed = SPRING_K * closed
            use = closed / SPRING_ALPHA_N
            body, di = wound(closed)
            hold_n = m_closed / LEVER_MM[90]
            worst_hold = max(worst_hold, hold_n)
            worst_pre[label] = max(worst_pre.get(label, 0), pre)
            bad = []
            if use > SPRING_USE_MAX:
                bad.append(f"over {SPRING_USE_MAX * 100:.0f}%")
            if body > POCKET_MM - POCKET_SPARE:
                bad.append("body too long")
            if di < PIN_MM + PIN_CLEAR:
                bad.append("grips pin")
            if bad:
                ok = False
            print(f"  {label:6s} weight {grav[k]:.2f} N mm -> preload "
                  f"{pre:4.0f} deg, closed {closed:4.0f} deg "
                  f"({use * 100:.0f}%), {m_closed:.2f} N mm, body "
                  f"{body:.2f} mm, inside {di:.2f} mm, line "
                  f"{hold_n:.2f} N {'FAIL ' + ', '.join(bad) if bad else 'ok'}")
        tip = pull_stall * LEVER_MM[0] / length
        print(f"  tip force straight, at stall: {tip:.1f} N "
              f"(spring not subtracted)")
    print("preload to wind in, rounded up to 5 deg, same for every finger: "
          + ", ".join(f"{k} {5 * math.ceil(v / 5)}" for k, v in
                      worst_pre.items()))
    print(f"line needed to hold the worst knuckle closed: {worst_hold:.2f} N "
          f"= {worst_hold / pull_stall * 100:.1f}% of stall pull")
    print("RESULT:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
