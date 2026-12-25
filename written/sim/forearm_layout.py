"""Forearm layout, version 2.

Checks whether the two thumb servos (Feetech SCS0009) fit in my forearm,
whether their sheaths pass the wrist servo (STS3215), and what sheath
friction leaves of the pull.

Version 2 uses the section Lamport measured from my drawn body
(drawn/build.py and drawn/shell.py, review of 25 Dec). Version 1 assumed
55 x 40 mm inside and had the servo shaft the wrong way along the arm.

Heights are mm above the wrist joint, arm hanging. "Ahead" is toward the
palm side of the forearm line. The outside is a drawn surface with no wall;
the inside is that surface less a 2.5 mm wall. Nothing here is printed.
"""
import math

WALL = 2.5
# Inside section (front-back, side-side) after the 2.5 mm wall, measured.
SECTION = [(8.2, 50.0, 42.0), (53.0, 53.0, 46.0), (123.2, 55.0, 49.0)]
TUBE_D = 20.0
CLAMPS = [(43.2, 63.2), (107.2, 133.2)]   # printed clamps, 36 mm across
BARE = (63.2, 107.2)                       # tube bare between clamps
AHEAD_OF_TUBE = (27.9, 29.2)               # inside wall, between clamps
FULL_WIDTH = 46.6                          # ahead of tube, first 20 mm
FULL_WIDTH_DEPTH = 20.0
FRONT_FLAT = (33.8, 38.8)                  # outside, wrist end / elbow end

# SCS0009 case (datasheet): 12.1 thick, 23.3 long, 25.25 along the shaft.
SCS_T, SCS_L, SCS_SHAFT = 12.1, 23.3, 25.25
SPOOL_PAST_CASE = 7.9   # spool stands this far past the case along the shaft
PAIR_SIDE = 2 * SCS_T + 1.0                # 25.2 with 1 mm between
PAIR_ALONG_SHAFT = SCS_SHAFT + SPOOL_PAST_CASE   # 33.15

# Wrist servo STS3215 as drawn, and the side room the review measured.
STS_BODY = (5.4, 40.4)
SIDE_ROOM = {"wrist end": 4.75, "servo top": 6.3}   # after the 3.5 mm cheeks
SHEATH_OD = 4.0          # Capricorn XS, ordered
CHEEK_PROUD = 0.3        # cheeks stand outside the drawn cover at 11-16 mm
PLUG_IN_WALL = (1.5, 1.9)

# Sheath friction: lead from papers (arXiv 2604.17245), not measured.
# My sheath rig is meant to replace these with a figure from my own tube.
MU = (0.147, 0.156)
SHARE_RULE = 0.60        # at least 60 % of the pull must reach the finger


def width_ahead(depth):
    """Width free ahead of the tube at a given depth. Full width for the
    first 20 mm, then a straight line down to the front flat at the deepest
    point. The straight line is my simplification of the cut corners."""
    deep = AHEAD_OF_TUBE[0]
    flat = sum(FRONT_FLAT) / 2 - 2 * WALL   # mid-height flat, inside
    if depth <= FULL_WIDTH_DEPTH:
        return FULL_WIDTH
    if depth > deep:
        return 0.0
    f = (depth - FULL_WIDTH_DEPTH) / (deep - FULL_WIDTH_DEPTH)
    return FULL_WIDTH + f * (flat - FULL_WIDTH)


def fits(depth, width, along):
    room_along = BARE[1] - BARE[0]
    ok = (depth <= AHEAD_OF_TUBE[0] and width <= width_ahead(depth)
          and along <= room_along)
    return ok, width_ahead(depth), room_along


def main():
    bad = 0
    print("Thumb servo pair, between the clamps, ahead of the tube")
    options = [
        ("shafts along arm, 25.2 deep", PAIR_SIDE, SCS_L, PAIR_ALONG_SHAFT),
        ("shafts along arm, 23.3 deep", SCS_L, PAIR_SIDE, PAIR_ALONG_SHAFT),
        ("shafts across, 25.2 deep x 33.15 wide", PAIR_SIDE, PAIR_ALONG_SHAFT, SCS_L),
        ("shafts across, 33.15 deep", PAIR_ALONG_SHAFT, PAIR_SIDE, SCS_L),
    ]
    results = {}
    for name, d, w, a in options:
        ok, wfree, afree = fits(d, w, a)
        results[name] = ok
        print(f"  {name}: {d:.2f} deep x {w:.2f} wide x {a:.2f} along; "
              f"free {AHEAD_OF_TUBE[0]:.1f} deep, {wfree:.1f} wide, {afree:.1f} along"
              f" -> {'fits' if ok else 'NO'}")
    # The review found the first three fit and the fourth does not.
    expect = [True, True, True, False]
    for (name, *_), e in zip(options, expect):
        if results[name] != e:
            print(f"  MISMATCH with measured review: {name}")
            bad += 1

    print("Sheath past the wrist servo, one each side")
    for where, room in SIDE_ROOM.items():
        spare = room - SHEATH_OD
        print(f"  {where}: room {room:.2f} mm, sheath {SHEATH_OD:.1f} -> spare {spare:.2f} mm")
        if spare < 0.5:
            print("    TIGHT: under 0.5 mm spare")
            bad += 1

    print("Share of the pull that arrives (capstan, lead mu, not measured)")
    for deg in (90, 180, 270):
        th = math.radians(deg)
        s = [math.exp(-m * th) for m in MU]
        flag = "" if min(s) >= SHARE_RULE else "  under 60 % rule"
        print(f"  {deg:3d} deg: {min(s)*100:.0f} to {max(s)*100:.0f} %{flag}")

    print("Open in the drawn cover, not in this layout")
    print(f"  STS3215 cheeks stand {CHEEK_PROUD} mm outside the cover at 11-16 mm")
    print(f"  STS3215 plug stands {PLUG_IN_WALL[0]}-{PLUG_IN_WALL[1]} mm into a 2.5 mm wall")
    print("  ahead of a clamp nothing fits; the pair must stay between 63.2 and 107.2")
    print("ALL FIT" if bad == 0 else f"{bad} PROBLEM(S)")
    return bad


if __name__ == "__main__":
    raise SystemExit(main())
