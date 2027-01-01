#!/usr/bin/env python3
"""First bench test of one RobStride RS03 knee motor. Version 14.

Find the motor, read its state, check the bus voltage, enable with the CAN
timeout armed, turn slowly +0.3 rad and back, hold 0.5, 1.0 and 2.0 N m
against a lever on a scale, disable. Framing and safety checks are in
robstride_bench.py (version 13 or later) and robstride_steps.py; this file
holds only RS03 numbers.

VERSION 14 (31 Dec): header only. LEVER below is the hip test v15's
section, from the hip v14 review: the lever's own weight, which way +
turns it, where it rests before the first enable, and when the scale goes
under it. The move uses the same kp 5 N m/rad here as on the hip, so the
same sag rule holds. No code, limit, range or index changed. BENCH_MIN
stays 13.
VERSION 13 (30 Dec): BENCH_MIN 12 -> 13, as the hip test v14. Shared code
v13 checks that the move reached the angle it asked (within 0.05 rad) at
the far end and at the end, so a lever held by a stop no longer passes;
the move and torque tests now live in robstride_steps.py v1.
VERSION 12 (30 Dec): BENCH_MIN 11 -> 12: a bad frame met at the clear
before a stop ends the run.
VERSION 11 (30 Dec): BENCH_MIN 10 -> 11 (checks v4, which accepts
can_adapter v3).
VERSION 10 (30 Dec): header only. The RS03 manual (RobStride's GitHub copy,
below) was read for the mode of the two motor limits: run_mode 0 is
operation control mode, driven by type 1 frames; 0x7018 limit_cur is the
current limit of velocity and position modes, 0..43 A; 0x700B
limit_torque is 0..60 N m with no mode named. So in the mode this test
uses, neither is shown acting. Both stay written and read back, and are
called advisory. The fence relied on is the shared code's whole-frame
torque bound (3 N m here).
VERSION 9: brought to the shared code v10 (whole-frame bound, refused
frames unsent). BENCH_MIN checked in this file before anything else.
VERSION 8: Spec names its version and bench_min. VERSION 6: 0x303c, not
0x3047, read from the maker's RS03 manual rows.

TORQUE CONSTANT CHECK (robstride_checks.py v5), while disabled. 0x303c
within 10 % of 2.36 N m/A: the current fence goes 5 A -> 2 A (about 4.7 N m;
3 N m needs 1.27 A, 1.41 A at -10 %). A whole number, 0, no reply or a
refusal: 5 A stays, logged. A float in 0.01..100 that is far off, or nan
or inf: STOPS with the motor disabled. A value near 0.26 would suggest the
constant is before the 9:1 gear. No case loosens a limit. The fence is
advisory in operation mode (VERSION 10); what checks torque scaling here
is the scale reading after each hold (30 % + 20 g).

NOT YET: 0x2008 (I_FW_MAX, field weakening current, R/W 0..33, default 0
in the RS03 manual) is not read by this version. Reading and logging it
needs a change in the shared code, planned for its next version.

NEEDS: Python 3.8+. In one folder: this file, robstride_bench.py v13,
robstride_steps.py v1, robstride_spec.py v1, robstride_bound_test.py v1,
robstride_checks.py v5, robstride_fake.py v5 (dry runs), can_adapter.py v3
(CANable).
Adapter, one of (no default; wrong framing is garbage on the bus):
- CANable, slcan firmware: --adapter slcan --port /dev/ttyACM0 (Linux) or
  /dev/cu.usbmodemXXXX (Mac). python-can and pyserial. Check the port
  name: can_adapter.py v3 asks the port for its version (V) first and
  stops on silence or a binary answer, but what a real CANable answers
  has not been seen yet. Read the logged answer: it should name a CANable.
- CANable, candleLight firmware, Linux: ip link set can0 up type can
  bitrate 1000000, then --adapter socketcan --port can0. python-can. The
  run stops unsent unless ip reports can0 UP at 1000000.
- RobStride's USB adapter: --adapter robstride-at --port /dev/ttyUSB0
  (DIP 1 OFF, DIP 2 ON). pyserial.
WIRES: three, adapter to motor: CAN H, CAN L, and GND to the supply minus.
TERMINATION, everything unpowered, meter across CAN H and CAN L. On the
original CANable and the Pro the terminator is a jumper; on the 2.0 a
switch (canable.io). Whether the RS03 has its own is not known.
  about 60 ohm: both ends fitted. Go on.
  about 120 ohm: one end. Move the CANable's terminator to its other
    position and measure again:
      open circuit: it was on and the motor has none. Put it back on and
        fit 120 ohm across CAN H and L at the motor. Expect 60.
      120 again: the move changed nothing. Check the jumper or switch
        and the wiring before going on.
      60: it was off and is now on. Go on.
  far above 120: neither end. Put the CANable's on, fit 120 ohm at the
    motor. Expect 60.
- Supply: Mean Well LRS-150-48, fixed 48 V, 3.3 A. Fuse in the + lead,
  mains switch within reach, trim at factory. Manual: 48 V rated, 60 V most.
- Clamping: motor bolted to the bench, shaft level, rigid lever of known
  length on the output, free to swing +-0.3 rad (about 17 deg). Hands
  clear when enabled. The lever must swing freely in the move: one held
  short by more than 0.05 rad stops the test.

LEVER (added in v14, the hip test v15's section)
- Direction. + torque and + angle turn the lever END DOWNWARD. The holds
  press the lever end down on the scale, so the scale sits under the end
  and the lever is near level at the holds. The move also goes + first,
  so it swings the same lever downward 0.3 rad and back.
- Its own weight. In the move only kp 5 N m/rad holds the lever. A steady
  load of L N m from the lever's own weight leaves it L / 5 rad low. The
  move check allows 0.05 rad, which is 0.25 N m, and the motor's own
  friction (OPEN in robstride_steps.py) uses part of that too. Past about
  0.05 rad of sag the angle fence (0.3 + 0.05 rad from start) stops the
  run near the far end of the move, with a 'beyond limit' line, before the
  move check can ask about the lever. So:
  RULE: the lever is BALANCED about the motor axis. Before fitting it, lay
  it across a knife edge or a thin rod at the bore with any screws and the
  pressing tip on it, and add a counterweight on the short side until it
  balances. Out of balance at most 10 g at the tip of a 0.20 m lever, which
  is 0.02 N m and 0.004 rad of sag. A balanced lever adds nothing to the
  scale reading, so the scale is tared with nothing on it, as before.
  Counterweight and tail must also be free to swing +-0.35 rad.
- Where it rests before the first enable. Level, by hand, and let go: a
  balanced lever stays where it is put, and the start angle is read from
  that place. Nothing may touch the lever on either side at enable. A
  lever resting on a block or on the scale on the + side (below the end)
  is a held lever: the move is blocked and the test stops at the end of
  the far hold. A lever hanging straight down starts 1.57 rad from the
  scale and the first hold stops it.
- The scale. It is NOT under the lever end during the move: the move goes
  0.3 rad downward and the scale would block it. robstride_steps.py v1
  waits at the keyboard before every hold for "lever end on the scale on
  the + side, scale zeroed, hands clear"; put the scale in place only
  then. Its question before the move says only that the lever must be
  free to swing: take the scale away before answering it. (A clearer
  question there is planned for robstride_steps.py v2.)

RUN
  python3 robstride_bound_test.py                 self test of the torque bound
  python3 knee_rs03_test.py                       dry run (default)
  python3 knee_rs03_test.py --adapter slcan       dry run, CANable code
  python3 knee_rs03_test.py --adapter slcan --fake-can error      must STOP
  python3 knee_rs03_test.py --adapter slcan --fake-can short      must STOP
  python3 knee_rs03_test.py --adapter socketcan --fake-can std    must STOP
  (a real slcan adapter gives no error frames; that line tries the code path)
  python3 knee_rs03_test.py --fake-kt 2.36        agrees: 2 A
  python3 knee_rs03_test.py --fake-kt int:-5      whole number: 5 A stays
  python3 knee_rs03_test.py --fake-kt 2.10        far: stops
  python3 knee_rs03_test.py --fake-kt nan         stops (also inf)
  python3 knee_rs03_test.py --fake-kt none        no reply: 5 A (also refuse)
  python3 knee_rs03_test.py --fake-kt wrong       reply of another type: stops
  python3 knee_rs03_test.py --fake-nokeep         limits not kept: stops
  python3 knee_rs03_test.py --fake-scale 1.6      scale far off: stops
  Real:
  python3 knee_rs03_test.py --real --adapter slcan --port /dev/ttyACM0 --lever 0.20
  python3 knee_rs03_test.py --real --adapter socketcan --port can0 --lever 0.20
  Log: knee_rs03_YYYYmmdd_HHMMSS.log. Send it back whole.

SOURCES: RobStride RS03 user manual, maker's copy,
cdn.shopify.com/s/files/1/0673/6848/5000/files/ROBSTRIDE_03_User_Manual.pdf
Read on 28 Dec: 880 g, 9:1 gear, 48 V rated, 60 V most. 0x700B
limit_torque 0..60 N m, 0x7018 limit_cur 0..43 A. Torque constant
2.36 N m/Arms; back EMF 17 Vrms/krpm gives sqrt(3) x 17 / 104.7 x 9 = 2.53
at the output, 7 % from 2.36, so 2.36 is at the output. Frame ranges:
position +-4 pi rad, speed +-20 rad/s, torque +-60 N m, Kp 0..5000,
Kd 0..100. Feedback temperature is value / 10 = deg C.
RobStride's GitHub copy, read 30 Dec for the modes (VERSION 10):
raw.githubusercontent.com/RobStride/Product_Information/main/
Product%20Literature/CAN2.0/RS03/RS03User%20Manual261013.pdf
OPEN: the manual's type 17 list holds only 0x70xx indexes; 0x303c may not
be answered at all, which is why no reply is soft.
"""
import sys

import robstride_bench

BENCH_MIN = 13
if getattr(robstride_bench, "VERSION", 0) < BENCH_MIN:
    # Checked here, not only in robstride_checks.py, which an old folder lacks.
    print("STOPPED: knee_rs03_test.py needs robstride_bench.py version %d or "
          "later, found %s. Nothing was sent."
          % (BENCH_MIN, getattr(robstride_bench, "VERSION", "none")))
    sys.exit(1)

from robstride_bench import Spec, main

RS03 = Spec(
    name="RS03",
    version="14",
    bench_min=BENCH_MIN,
    # Manual frame ranges.
    a_max=12.57, v_max=20.0, t_max=60.0, kp_max=5000.0, kd_max=100.0,
    current_max=43.0,
    # Test limits, unchanged since version 3.
    torque_limit=3.0,    # 5% of 60 N m, whole frame (tau + kp, kd terms).
    speed_limit=0.5,     # slow to watch; little braking energy into a
                         # supply that cannot absorb it.
    angle_limit=0.3,     # from where the motor is at start, about 17 deg.
    kp_limit=10.0, kd_limit=2.0,
    hold_kd=2.0,         # slipped lever at 2 N m settles near 1 rad/s.
    # Advisory in operation mode (see VERSION 10). 3 N m / 2.36 = 1.27 A.
    current_limit=5.0,
    kt_param=0x303c,     # maker's RS03 table; 0x3047 there is an int16 angle.
    kt_expected=2.36,    # N m per A rms, RS03 manual, at the output.
    kt_tol=0.10,         # 10 %: a wrong reading or a gear factor is far outside.
    current_limit_kt_ok=2.0,   # about 4.7 N m; passes 3 N m (1.27 A).
    hold_torques=(0.5, 1.0, 2.0),
    # Fixed 48 V supply, so a reading far from 48 is wrong.
    vbus_enable_min=42.0, vbus_enable_max=52.0,
    vbus_stop=54.0,      # rising voltage means energy coming back.
    vbus_rated_max=60.0,
)

if __name__ == "__main__":
    main(RS03, "knee_rs03")
