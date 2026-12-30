#!/usr/bin/env python3
"""First bench test of one RobStride RS06 hip motor. Version 13.

Find the motor, read its state, check the bus voltage, enable with the CAN
timeout armed, turn slowly +0.3 rad and back, hold three small torques
against a lever on a scale, disable. Framing and safety checks are in
robstride_bench.py (version 12 or later); this file holds only RS06 numbers.

VERSION 13 (30 Dec): BENCH_MIN 11 -> 12. Shared code v11 logged a bad
frame (error, 11-bit, short) met at the clear before a stop and then went
on to enable; the full dry run with --fake-can error, std and short
finished. v12 ends the run there once the motor reports mode 0. Limits
and every other code path unchanged.
VERSION 12 (30 Dec): BENCH_MIN 10 -> 11 (checks v4, which accepts
can_adapter v3). Port-name caution for slcan added.
VERSION 10 (30 Dec): needs robstride_bench.py v10, which refuses any frame
whose whole torque, tau + kp x angle error + kd x speed error at the last
reported state, is over the 3 N m limit. The test runs in operation control
mode (run_mode 0). The RS06 manual lists 0x7018 limit_cur as the current
limit of velocity and position modes, so the current fence below is
advisory here: written, read back, not relied on. Limits unchanged.
VERSION 9: reads robstride_bench.py's VERSION itself and stops unsent
below the minimum. The motor's own limits are read back after writing. The
torque constant is read at both indexes the two copies of the manual give,
0x303d (maker's copy) and 0x3047 (reseller's copy), bytes logged. RULE: if
either reads within 10 % of 1.09 N m/A (0.981 to 1.199), the fence goes
5 A -> 4 A and whatever the other holds is logged as another parameter
(far float, nan, inf, any whole number). If neither agrees: a far float
in 0.01..100, nan or inf STOPS with the motor disabled; 0, a whole number,
silence or a refusal keeps 5 A. A reply of another type always STOPS.
A parameter that happens to hold 1.0 passes for the constant; the cost is
the lower fence, not a looser one.

NEEDS: Python 3.8+. In one folder: this file, robstride_bench.py v12,
robstride_spec.py v1, robstride_bound_test.py v1, robstride_checks.py v4,
robstride_fake.py v4 (dry runs), can_adapter.py v3 (CANable).
Adapter, one of (no default; wrong framing is garbage on the bus):
- CANable, slcan firmware: --adapter slcan --port /dev/ttyACM0 (Linux) or
  /dev/cu.usbmodemXXXX (Mac). python-can and pyserial. Check the port
  name: can_adapter.py v3 asks the port for its version (V) first and
  stops on silence or a binary answer, but what a real CANable answers
  has not been seen yet.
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
- Clamping: motor bolted to the bench, rigid lever of known length on the
  output, free to swing +-0.3 rad (about 17 deg). Hands clear when enabled.

RUN
  python3 robstride_bound_test.py                 self test of the torque bound
  python3 hip_rs06_test.py                        dry run (default)
  python3 hip_rs06_test.py --adapter slcan        dry run, CANable code
  python3 hip_rs06_test.py --adapter slcan --fake-can error   must STOP
  python3 hip_rs06_test.py --fake-kt 1.09         agrees at 0x303d: 4 A
  python3 hip_rs06_test.py --fake-kt int:-5 --fake-kt2 1.09   agrees: 4 A
  python3 hip_rs06_test.py --fake-kt 1.09 --fake-kt2 nan      agrees: 4 A
  python3 hip_rs06_test.py --fake-kt 0.98         none agrees, far: stops
  python3 hip_rs06_test.py --fake-kt nan          none agrees: stops (also inf)
  python3 hip_rs06_test.py --fake-kt none         no reply: 5 A (refuse too)
  python3 hip_rs06_test.py --fake-kt wrong        reply of another type: stops
  python3 hip_rs06_test.py --fake-nokeep          limits not kept: stops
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

BENCH_MIN = 12
if getattr(robstride_bench, "VERSION", 0) < BENCH_MIN:
    # Checked here, not only in robstride_checks.py, which an old folder lacks.
    print("STOPPED: hip_rs06_test.py needs robstride_bench.py version %d or "
          "later, found %s. Nothing was sent."
          % (BENCH_MIN, getattr(robstride_bench, "VERSION", "none")))
    sys.exit(1)

from robstride_bench import Spec, main

RS06 = Spec(
    name="RS06",
    version="13",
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
