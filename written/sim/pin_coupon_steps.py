"""Bench steps for the pin test piece, sim/pin_coupon.py version 11 or later.

Version 2 answers the v10 review: every figure in the steps is read from
pin_coupon.py beside this file, so the steps cannot say one jaw line or one
least front while the checks say another. Run it to print the steps.
Pin ends: crown and step as in pin_coupon.py (step scaled from Ganter;
Aspen's 1.5 x 5 page: crown 0.23, chamfer 0.5). The ordered pins' page is
unread; measuring settles it. Open: PAHT-CF elongation; the 0.6 slot.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pin_coupon as pc  # noqa: E402  the one source of the figures

HAND_NOTE = (
    "Looking into a pocket, marks toward you: a right-hand helix puts its "
    "near leg in the left slot, a left-hand helix in the right. Read off the "
    "solid, not a spring; whether Gutekunst's L is left-hand is open.")


def steps():
    lo, hi = pc.TAB_T_RANGE
    r_lo, r_hi = pc.RING_H - pc.RING_TOL, pc.RING_H + pc.RING_TOL
    table = ", ".join(f"{t:.2f}: {pc.grams_for(t)} g" for t in pc.plates())
    return f"""
Bars: pin in by hand, vise, or not; turns freely, stiffly, or not. Pockets:
which slot the near leg took; far leg to 90 deg without rubbing. Marks read.

Each tongue of the tab plate (1, 2 or 3 dimples):
0. Caliper: three pins' length; the stepped end as pin length less the jaws'
   reading over its full diameter only (in doubt, the longer step); the
   plate at the tongue; the ring. Plate under {lo:.2f} or over {hi:.2f}: that
   tongue is not tested, report it. Room = pin - plate - step; under
   {pc.FRONT_MIN:.2f} stop and report. Ring outside {r_lo:.2f}..{r_hi:.2f}, or
   ring + {pc.CAP_DENT:.2f} over the room: ring off, press by caliper to
   between {pc.FRONT_MIN:.2f} and the room, aiming 0.05 under the room.
   Weight: the row at or above the measured plate: {table}.
1. Loupe: is the {pc.TAB_THIN} mm tip wall closed all through the plate.
2. Largest drill shank ({pc.SHANKS[0]:.2f}, {pc.SHANKS[0] + 0.05:.2f} ...
   {pc.SHANKS[1]:.2f}) that goes in by hand, unturned.
3. Tongue's back on the backing block, holes in line. Pin in from the dimpled
   face, stepped end down, ring over it, cap on the pin. Vise until the cap
   meets the ring. The pin's end may dent the printed cap (up to
   {pc.CAP_DENT:.2f} allowed), so the depth rod, not the ring, gives the
   front. Report front, back and the dent; hand, vise or not; crack, bulge.
4. Washer on the crowned end. Clamp the base only, jaws on a pencil line
   {pc.JAW_BACK} mm in. One strand of {pc.LINE_D} line over the pin against
   the washer, ends tied below; the weight from step 0 down for a minute.
   Pin tilt, hole opening, lower side cracking.
Order: press pin 2, tongue 1 at the bottom, test 2. Press pin 1, test 1.
Press pin 3, tongue 3 to the bottom, test 3. Nothing here is measured.
"""


if __name__ == "__main__":
    print(__doc__)
    print(steps())
    print(HAND_NOTE)
