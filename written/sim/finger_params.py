"""My first printed finger, written as numbers before it is drawn.

Version 3: the tendon lever is now 3.5 mm, the distance from each pin to
the tendon in the drawing (finger_print.py v2), not 5 mm. With a 10 mm
spool that would cut the tip force by 30% and leave 110 degrees of the
servo unused, so the spool goes down to 7 mm: same 270 degree turn,
same tip force, more pull on the line.
Servo figures are from the Feetech SCS0009 datasheet: stall 2.3 kg cm,
300 degrees of position range over counts 0 to 1024, no mechanical stop.
Everything else is my own choice, to be checked once one finger is
printed and pulled against a scale.
Run it to print the sums: python3 finger_params.py
"""
import math

G = 9.81

# Servo and spool. Stall torque from the SCS0009 datasheet: 2.3 kg cm.
STALL_NM = 2.3 * G / 100          # about 0.226 N m
SPOOL_D_M = 0.007                 # 7 mm spool: closes the finger in ~270 deg
SERVO_RANGE_DEG = 300             # datasheet: 0-1024 counts, 0.293 deg each
USE_DEG = 270                     # what I plan to use; ~15 deg spare each end
DEG_PER_COUNT = 300 / 1024

# Segments, base to tip. The four fingers are 60/56/56/46 mm long in all;
# the thumb is driven by two servos and is not in this file yet.
FINGERS_MM = {"index": 60, "middle": 56, "ring": 56, "little": 46}
SPLIT = (0.45, 0.30, 0.25)        # proximal, middle, distal share of length
WIDTH_MM = 13                     # finger width; the hand is 60 mm across
HINGE_PIN_MM = 2.0                # pin hole for a 1.75 mm filament pin
TENDON_LEVER_M = 0.0035           # tendon 3.5 mm on the palm side of each pin,
                                  # as in finger_print.py v2
CHANNEL_MM = 1.0                  # channel for the 0.45 mm braid
JOINT_RANGE_DEG = 90              # each of the three joints, open to closed
ELASTIC_TARGET_N = 1.0            # return pull at full stretch, to be measured
LINE_RATED_N = 65 * 4.448         # 65 lb braid, about 290 N before the knot
MIN_LINE_FACTOR = 3.0             # my rule: line at least 3x the stall pull,
                                  # since a knot can lose half its strength


def main():
    pull_stall = STALL_NM / (SPOOL_D_M / 2)
    factor = LINE_RATED_N / pull_stall
    print(f"tendon pull at stall: {pull_stall:.0f} N "
          f"(line rated {LINE_RATED_N:.0f} N, x{factor:.1f})")
    assert factor >= MIN_LINE_FACTOR, "line too weak for this spool"
    need = 3 * TENDON_LEVER_M * math.radians(JOINT_RANGE_DEG)
    turn_deg = need / (SPOOL_D_M / 2) * 180 / math.pi
    wraps = need / (math.pi * SPOOL_D_M)
    for name, length in FINGERS_MM.items():
        segs = [round(length * s, 1) for s in SPLIT]
        # Tip force with the finger straight, all pull taken at the base
        # hinge. The elastic's ~1 N of tendon pull is ignored here.
        tip_stall = pull_stall * TENDON_LEVER_M / (length / 1000)
        print(f"{name:6s} segments {segs} mm, tip {tip_stall:.1f} N at stall, "
              f"{tip_stall / 2:.1f} N at half")
    print(f"closing needs {need * 1000:.1f} mm of tendon = {turn_deg:.0f} deg "
          f"of servo = {turn_deg / DEG_PER_COUNT:.0f} counts, "
          f"{wraps:.2f} wraps on the spool")
    if turn_deg > USE_DEG:
        print(f"  over my {USE_DEG} deg plan; servo range is {SERVO_RANGE_DEG}")
    else:
        print(f"  inside my {USE_DEG} deg plan, "
              f"{SERVO_RANGE_DEG - turn_deg:.0f} deg of {SERVO_RANGE_DEG} spare")


if __name__ == "__main__":
    main()
