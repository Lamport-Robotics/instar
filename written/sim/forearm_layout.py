"""Where the two thumb servos sit in my forearm, and what the sheath costs.

Version 1. Nothing is printed or built. Plain Python 3, no packages.

Sizes from pages:
  STS3215 wrist servo 45.2 x 24.7 x 35 mm (Feetech, feetechrc.com/525603.html).
  SCS0009 thumb servo 23.3 x 12.1 x 25.25 mm with ears cut (my palm file).
  Sheath: Capricorn PTFE tube, 1.9 mm inside, 4.0 mm outside.
  Line-in-conduit friction 0.147 measured, 0.156 fitted (Purdue, TRO 2010).
    That was a steel cable in a conduit, not my 0.45 mm line in PTFE.
    It is a lead for the sum, not my number. The bench measures mine.

OPEN, to be read off the drawing at Lamport: the inside of the drawn
forearm. body_numbers gives a 37.8 x 37.8 mm box, which is too small for
the STS3215 itself (45.2 x 24.7 across the shaft), so it is a simplified
shape, not the drawn one. FOREARM_IN below is my reading of the drawing
(wrist face about 60 mm wide in my notes) and must be confirmed.
"""
import math

WALL = 2.5                    # printed wall, mm
FOREARM_IN = (55.0, 40.0)     # inside width x depth, mm: ASSUMED, see header
FOREARM_LEN = 120.0           # wrist face to elbow motor, mm: ASSUMED
STS = (45.2, 24.7, 35.0)      # across, across, along the arm (shaft on the arm's line)
SCS = (12.1, 23.3, 25.25)     # across, across, along (shaft across the arm)
SPOOL_D = 11.5                # thumb spool flange, same spool as the fingers
SHEATH_OD = 4.0
MU = (0.147, 0.156)           # lead only, see header
LINE_STALL_N = 47.5           # line pull at SCS0009 stall on a 9.5 mm spool (finger_params)


def fits_across(a, b, room):
    return a <= room[0] and b <= room[1]


def main():
    ok = True
    # 1. the wrist servo across the forearm
    s = fits_across(STS[0], STS[1], FOREARM_IN)
    print(f"STS3215 across: {STS[0]} x {STS[1]} in {FOREARM_IN} -> {'fits' if s else 'NO'}")
    ok &= s
    # 2. two thumb servos side by side above it, spools beside them
    pair = (2 * SCS[0] + 1.0, SCS[1] + SPOOL_D / 2)  # 1 mm between, spool sticks out on one face
    s = fits_across(pair[0], pair[1], FOREARM_IN)
    print(f"two SCS0009 side by side: {pair[0]:.1f} x {pair[1]:.1f} -> {'fits' if s else 'NO'}")
    ok &= s
    length = STS[2] + 3.0 + SCS[2] + 3.0
    print(f"length used: {length:.1f} of {FOREARM_LEN} mm, left {FOREARM_LEN - length:.1f}")
    ok &= length <= FOREARM_LEN
    # 3. two sheaths pass the wrist servo in the free depth beside it
    free_depth = FOREARM_IN[1] - STS[1]
    s = free_depth >= SHEATH_OD + 1.0
    print(f"free depth beside STS3215: {free_depth:.1f} mm for a {SHEATH_OD} mm sheath -> {'fits' if s else 'NO'}")
    ok &= s
    # 4. what friction leaves of the pull (capstan: out = in * exp(-mu * total bend))
    for bend_deg in (90, 180, 270):
        th = math.radians(bend_deg)
        left = [math.exp(-m * th) for m in MU]
        print(f"sheath bent {bend_deg} deg in all: {min(left)*100:.0f}-{max(left)*100:.0f}% of pull arrives,"
              f" {LINE_STALL_N*min(left):.1f} N of {LINE_STALL_N} N at stall")
    print("ALL FIT" if ok else "SOMETHING DOES NOT FIT")
    return ok


if __name__ == "__main__":
    import sys
    sys.exit(0 if main() else 1)
