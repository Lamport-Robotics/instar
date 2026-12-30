"""Bench steps for the pin test piece, sim/pin_coupon.py version 10.

Pin ends: crown 0.23, step 0.59 scaled from Ganter; Aspen's 1.5 x 5 page:
crown 0.23, chamfer 0.5. The ordered pins' page is unread; measuring settles
it. Open: PAHT-CF elongation; the 0.6 slot; drill shanks at the bench.

Bars: pin in by hand, vise, or not; turns freely, stiffly, or not. Pockets:
which slot the near leg took; far leg to 90 deg without rubbing. Marks read.

Each tongue of the tab plate (1, 2 or 3 dimples):
0. Caliper: three pins' length; the stepped end as pin length less the jaws'
   reading over its full diameter only (in doubt, the longer step); the
   plate at the tongue; the ring. Room = pin - plate - step; under 1.55 stop
   and report. Ring under 1.55 or over the room: ring off, press by caliper
   to the room. Weight: from the printed table for the plate.
1. Loupe: is the 0.8 mm tip wall closed all through the plate.
2. Largest drill shank (1.30, 1.35 ... 1.60) that goes in by hand, unturned.
3. Tongue's back on the backing block, holes in line. Pin in from the dimpled
   face, stepped end down, ring over it, cap on the pin. Vise until the cap
   meets the ring. The pin's end may dent the printed cap, so the depth
   rod, not the ring, gives the front. Report front and back; hand, vise
   or not; any crack or bulge.
4. Washer on the crowned end. Clamp the base only, jaws on a pencil line
   1.4 mm in. One strand of 0.45 line over the pin against the washer, ends
   tied below; the table's weight down for a minute. Pin tilt, hole opening,
   lower side cracking.
Order: press pin 2, tongue 1 at the bottom, test 2. Press pin 1, test 1.
Press pin 3, tongue 3 to the bottom, test 3. Nothing here is measured.
"""

HAND_NOTE = (
    "Looking into a pocket, marks toward you: a right-hand helix puts its "
    "near leg in the left slot, a left-hand helix in the right. Read off the "
    "solid, not a spring; whether Gutekunst's L is left-hand is open.")

if __name__ == "__main__":
    print(__doc__)
    print(HAND_NOTE)
