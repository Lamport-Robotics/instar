"""Where can the two thumb servos go? Version 1.

Takes the palm as it stands in palm_print.py version 6 and asks, for each
place I could put a thumb servo, whether its box fits with walls kept.
Axes as the palm file: x across, y wrist (0) to knuckle line (65), z palm
skin (0) to back (30, lid 2 mm). All sizes mm. No packages, Python 3.8+.
Numbers copied from palm v6 (keep in step by hand):
"""
PALM_X, PALM_Y, BODY_TOP = 60.0, 65.0, 28.0
WRIST, FIT, WEB, FRONT = 6.0, 0.2, 1.0, 1.5   # web and front wall: my floors
SPOOL_END = WRIST + 25.25 + 9.9               # end of the spool pockets, 41.15
LEG_SLOT_Y = 65 - 5.5 - 0.3 - 6.0             # near leg slots start, 53.2
LEG_SLOT_TOP = 7.7 + 0.3                      # top of those slots
SLOT_ROOF = 5.5 + 5.5 * 2 ** 0.5 + 0.3        # fork slot roof, 13.58, from y 59.2
TENDON_TOP = 2.5                              # top of the tendon channels
SIDE_WALL = PALM_X - (2 + 3 * 13.6 + 12.1 + FIT)   # index side, beside the servos

# Servo boxes (three sides, any order). SCS0009 from the Feetech outline,
# FS0403-FB from the Feetech page on made-in-china (20 x 8.3 x 19.3, 4.3 g,
# 0.7 kg cm at 6 V, analogue feedback, not a bus servo).
SERVOS = {"SCS0009": (12.1, 23.3, 25.25), "FS0403-FB": (8.3, 19.3, 20.0)}

def fits(box, room):
    """True if the box turned some way fits in room (x, y, z), FIT each side."""
    from itertools import permutations
    return any(all(b + 2 * FIT <= r + 1e-9 for b, r in zip(p, room)) for p in permutations(box))

def rooms():
    r = {}
    # back of the palm, over the tendons, from the spool pockets to the front wall
    y = PALM_Y - FRONT - (SPOOL_END + WEB)
    r["back, behind spools"] = (PALM_X - 4.0, y, BODY_TOP - (SLOT_ROOF + 1.0))
    # full depth between the spool pockets and the near leg slots
    r["between spools and leg slots"] = (PALM_X - 4.0, (LEG_SLOT_Y - WEB) - (SPOOL_END + WEB),
                                         BODY_TOP - (TENDON_TOP + 2.0))
    # index side wall beside the finger servos
    r["index side wall"] = (SIDE_WALL - 1.0, 25.25, BODY_TOP - 2.0)
    return r

if __name__ == "__main__":
    out = {}
    for rn, room in rooms().items():
        print(f"{rn:30s} room {room[0]:5.2f} x {room[1]:5.2f} x {room[2]:5.2f}")
        for sn, box in SERVOS.items():
            ok = fits(box, room)
            out[(rn, sn)] = ok
            short = min(max(b + 2 * FIT - r for b, r in zip(p, room))
                        for p in __import__("itertools").permutations(box))
            print(f"   {sn:10s} {'fits' if ok else 'no'}  (short by {max(short, 0):.2f})")
    # the palm v6 placeholder must come out as not fitting, as the review found
    assert not out[("back, behind spools", "SCS0009")]
    print("SCS0009 fits nowhere in the palm:", not any(v for (r, s), v in out.items() if s == "SCS0009"))
