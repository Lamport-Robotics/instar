#!/usr/bin/env python3
"""First bench test of one RobStride RS06 hip motor. Version 15.

Find the motor, read its state, check the bus voltage, enable with the CAN
timeout armed, turn slowly +0.3 rad and back, hold three small torques
against a lever on a scale, disable. Framing and safety checks are in
robstride_bench.py (version 13 or later); this file holds only RS06 numbers.

VERSION 15 (31 Dec): header only. LEVER below answers the v14 review: the
lever's own weight, which way + turns it, and where it rests before the
first enable. No code, limit, range or index changed. BENCH_MIN stays 13.
VERSION 14 (30 Dec): BENCH_MIN 12 -> 13. Shared code v13 checks that the
move reached the angle it asked (within 0.05 rad) at the far end and at
the end, so a lever held by a stop no longer passes as a move. Limits
unchanged. Header: three --fake-can lines, as the knee and arm files.
VERSION 13 (30 Dec): BENCH_MIN 11 -> 12: a bad frame met at the clear
before a stop ends the run.
VERSION 12 (30 Dec): BENCH_MIN 10 -> 11 (checks v4, can_adapter v3).
VERSION 11 went with shared code 10 and changed only the minimum.
VERSION 10 (30 Dec): needs robstride_bench.py v10, which refuses any frame
whose whole torque, tau + kp x angle error + kd x speed error at the last
reported state, is over the 3 N m limit. The test runs in operation control
mode (run_mode 0). The RS06 manual lists 0x7018 limit_cur as the current
limit of velocity and position modes, so the current fence below is
advisory here: written, read back, not relied on. What checks torque
scaling in this test is the scale reading after each hold (30 % + 20 g).
VERSION 9: the torque constant is read at both indexes the two copies of
the manual give, 0x303d (maker's copy) and 0x3047 (reseller's copy), bytes
logged. RULE: if either reads within 10 % of 1.09 N m/A, the fence goes
5 A -> 4 A and whatever the other holds is logged as another parameter.
The window is 0.981 to 1.199 as written; read as four bytes 1.199 itself
is a hair outside and stops. If neither agrees: a far float in 0.01..100,
nan or inf STOPS with the motor disabled, and so does a whole number below
-32768, which reads as nan; 0, any other whole number, silence or a
refusal keeps 5 A. A reply of another type always STOPS.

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
- RobStride's USB adapter: --adapter robstride-at --port /dev/ttyUSB0.
WIRES: three, adapter to motor: CAN H, CAN L, and GND to the supply minus.
TERMINATION, everything unpowered, meter across CAN H and CAN L. On the
original CANable and the Pro the terminator is a jumper; on the 2.0 a
switch (canable.io). Whether the RS06 has its own is not known.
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

LEVER (added in v15, from the v14 review)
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
- The scale. It is not under the lever end during the move: the move goes
  0.3 rad downward and the scale would block it. It goes under the end,
  touching it with the lever level, before the holds. OPEN: whether the
  program pauses and asks for the scale between the move and the first
  hold has not been checked against robstride_steps.py v1 for this header.
  Read the screen: do not put the scale in place unless asked, and if the
  holds begin with no scale under the lever, press Ctrl-C.

RUN
  python3 robstride_bound_test.py                 self test of the torque bound
  python3 hip_rs06_test.py                        dry run (default)
  python3 hip_rs06_test.py --adapter slcan        dry run, CANable code
  python3 hip_rs06_test.py --adapter slcan --fake-can error   must STOP
  python3 hip_rs06_test.py --adapter slcan --fake-can short   must STOP
  python3 hip_rs06_test.py --adapter socketcan --fake-can std must STOP
  (a real slcan adapter gives no error frames; that line tries the code path)
  python3 hip_rs06_test.py --fake-kt 1.09         agrees at 0x303d: 4 A
  python3 hip_rs06_test.py --fake-kt int:-5 --fake-kt2 1.09   agrees: 4 A
  python3 hip_rs06_test.py --fake-kt 1.09 --fake-kt2 nan      agrees: 4 A
  python3 hip_rs06_test.py --fake-kt 0.98         none agrees, far: stops
  python3 hip_rs06_test.py --fake-kt nan          none agrees: stops (also inf)
  python3 hip_rs06_test.py --fake-kt none         no reply: 5 A (refuse too)
  python3 hip_rs06_test.py --fake-kt wrong        reply of another type: stops
  python3 hip_rs06_test.py --fake-nokeep          limits not kept: stops
  python3 hip_rs06_test.py --fake-scale 1.6       scale far off: stops
  Real:
  python3 hip_rs06_test.py --real --adapter slcan --port /dev/ttyACM0 --lever 0.20
  python3 hip_rs06_test.py --real --adapter socketcan --port can0 --lever 0.20
  Log: hip_rs06_YYYYmmdd_HHMMSS.log. Send it back whole.

SOURCE: RobStride RS06 user manual, maker's copy,
cdn.shopify.com/s/files/1/0673/6848/5000/files/ROBSTRIDE_06_User_Manual.pdf
Read on 28 Dec: 621 g, 9:1 gear, 48 V rated, 60 V most, 57 A peak phase
current, CAN 1 Mbps. Type 1 ranges: speed +-50 rad/s, Kp 0..5000, Kd 0..100,
torque +-36 N m, position +-12.57 rad. 0x700B limit_torque 0..36 N m,
0x7018 limit_cur 0..57 A, 0x701C VBUS. Torque constant 1.09 N m/Arms; back
EMF 7.6 Vrms/krpm gives sqrt(3) x 7.6 / 104.7 x 9 = 1.13 at the output, 4 %
from 1.09, so 1.09 is at the output. 36 / 1.09 = 33 A, inside 57 A.
Read again 30 Dec (RobStride/Product_Information, RS06 manual): 0x7018 is
the current limit of velocity and position modes; 0x700B's modes are not
stated. limit_cur 0..57 A, read as phase current amplitude, the tighter
reading; no page writes "peak" beside 0x7018 itself.
OPEN: the manual's type 17 list holds only 0x70xx indexes; 0x303d or
0x3047 may not be answered at all, which is why no reply is soft.
OPEN: what the reseller's copy has at 0x303d was not read again.
OPEN: feedback temperature scaling taken as the RS03's (value / 10 = C).
"""
import sys

import robstride_bench

BENCH_MIN = 13
if getattr(robstride_bench, "VERSION", 0) < BENCH_MIN:
    # Checked here, not only in robstride_checks.py, which an old folder lacks.
    print("STOPPED: hip_rs06_test.py needs robstride_bench.py version %d or "
          "later, found %s. Nothing was sent."
          % (BENCH_MIN, getattr(robstride_bench, "VERSION", "none")))
    sys.exit(1)

from robstride_bench import Spec, main

RS06 = Spec(
    name="RS06",
    version="15",
    bench_min=BENCH_MIN,
    # Manual frame ranges. Different from the RS03 (speed 20, torque 60).
    a_max=12.57, v_max=50.0, t_max=36.0, kp_max=5000.0, kd_max=100.0,
    current_max=57.0,
    # Test limits: the knee's first-test limits, kept the same on purpose.
    torque_limit=3.0,    # 8% of 36 N m, whole frame (tau + kp, kd terms).
    speed_limit=0.5,     # slow to watch; little braking energy into a
                         # supply that cannot absorb it.
    angle_limit=0.3,     # from where the motor is at start, about 17 deg.
    kp_limit=10.0, kd_limit=2.0,
    hold_kd=2.0,         # slipped lever at 2 N m settles near 1 rad/s.
    # Advisory in operation mode (see VERSION 10). 3 N m / 1.09 = 2.75 A rms.
    current_limit=5.0,
    # 0x303d: maker's copy. 0x3047: reseller's copy (an int16 angle in the
    # maker's). Both read, both logged.
    kt_param=(0x303d, 0x3047),
    kt_expected=1.09,    # N m per A rms, RS06 manual, at the output.
    kt_tol=0.10,         # 10 %: a wrong reading or a gear factor is far outside.
    current_limit_kt_ok=4.0,
    hold_torques=(0.5, 1.0, 2.0),
    # Fixed 48 V supply, so a reading far from 48 is wrong.
    vbus_enable_min=42.0, vbus_enable_max=52.0,
    vbus_stop=54.0,      # rising voltage means energy coming back.
    vbus_rated_max=60.0,
)

if __name__ == "__main__":
    main(RS06, "hip_rs06")
