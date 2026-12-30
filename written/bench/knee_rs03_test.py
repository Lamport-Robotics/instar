#!/usr/bin/env python3
"""First bench test of one RobStride RS03 knee motor. Version 9.

Find the motor, read its state, check the bus voltage, enable with the CAN
timeout armed, turn slowly +0.3 rad and back, hold 0.5, 1.0 and 2.0 N m
against a lever on a scale, disable. Framing and safety checks are in
robstride_bench.py (version 10 or later); this file holds only RS03 numbers.

VERSION 9 (30 Dec): brought to the shared code v10, as the hip test v11 is.
The shared code now refuses, unsent, any frame whose whole torque (tau +
kp x angle error + kd x speed error at the last reported state, plus what
kp gives over one loop step at twice the speed limit) is over the 3 N m
limit. The test runs in operation control mode (run_mode 0). The RS06
manual lists 0x7018 limit_cur as the current limit of velocity and position
modes; I have not read the same line in the RS03 manual separately, so the
current fence here is called advisory, as on the hip: written, read back,
not relied on. BENCH_MIN 10, checked in this file before anything else.
Every limit in the Spec is as in version 8.
VERSION 8: Spec names its version and bench_min. VERSION 6: 0x303c, not
0x3047, read from the maker's RS03 manual rows.

TORQUE CONSTANT CHECK (robstride_checks.py v3), while disabled. 0x303c
within 10 % of 2.36 N m/A: the current fence goes 5 A -> 2 A (about 4.7 N m;
3 N m needs 1.27 A, 1.41 A at -10 %). A whole number, 0, no reply or a
refusal: 5 A stays, logged. A float in 0.01..100 that is far off, or nan
or inf: STOPS with the motor disabled. A value near 0.26 would suggest the
constant is before the 9:1 gear. No case loosens a limit.

NEEDS: Python 3.8+. In one folder: this file, robstride_bench.py v10,
robstride_spec.py v1, robstride_bound_test.py v1, robstride_checks.py v3,
robstride_fake.py v4 (dry runs), can_adapter.py v2 (CANable).
Adapter, one of (no default; wrong framing is garbage on the bus):
- CANable, slcan firmware: --adapter slcan --port /dev/ttyACM0 (Linux) or
  /dev/cu.usbmodemXXXX (Mac). python-can and pyserial.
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
- Clamping: motor bolted to the bench, rigid lever of known length on the
  output, free to swing +-0.3 rad (about 17 deg). Hands clear when enabled.

RUN
  python3 robstride_bound_test.py                 self test of the torque bound
  python3 knee_rs03_test.py                       dry run (default)
  python3 knee_rs03_test.py --adapter slcan       dry run, CANable code
  python3 knee_rs03_test.py --fake-kt 2.36        agrees: 2 A
  python3 knee_rs03_test.py --fake-kt int:-5      whole number: 5 A stays
  python3 knee_rs03_test.py --fake-kt 2.10        far: stops
  python3 knee_rs03_test.py --fake-kt nan         stops (also inf)
  python3 knee_rs03_test.py --fake-kt none        no reply: 5 A (also refuse)
  python3 knee_rs03_test.py --fake-kt wrong       reply of another type: stops
  python3 knee_rs03_test.py --fake-nokeep         limits not kept: stops
  Real:
  python3 knee_rs03_test.py --real --adapter slcan --port /dev/ttyACM0 --lever 0.20
  python3 knee_rs03_test.py --real --adapter socketcan --port can0 --lever 0.20
  Log: knee_rs03_YYYYmmdd_HHMMSS.log. Send it back whole.

SOURCE: RobStride RS03 user manual, maker's copy,
cdn.shopify.com/s/files/1/0673/6848/5000/files/ROBSTRIDE_03_User_Manual.pdf
Read on 28 Dec: 880 g, 9:1 gear, 48 V rated, 60 V most. 0x700B
limit_torque 0..60 N m, 0x7018 limit_cur 0..43 A. Torque constant
2.36 N m/Arms; back EMF 17 Vrms/krpm gives sqrt(3) x 17 / 104.7 x 9 = 2.53
at the output, 7 % from 2.36, so 2.36 is at the output. Frame ranges:
position +-4 pi rad, speed +-20 rad/s, torque +-60 N m, Kp 0..5000,
Kd 0..100. Feedback temperature is value / 10 = deg C.
OPEN: the manual's type 17 list holds only 0x70xx indexes; 0x303c may not
be answered at all, which is why no reply is soft.
OPEN: which modes obey 0x7018 and 0x700B on the RS03, not read on its page.
"""
import sys

import robstride_bench

BENCH_MIN = 10
if getattr(robstride_bench, "VERSION", 0) < BENCH_MIN:
    # Checked here, not only in robstride_checks.py, which an old folder lacks.
    print("STOPPED: knee_rs03_test.py needs robstride_bench.py version %d or "
          "later, found %s. Nothing was sent."
          % (BENCH_MIN, getattr(robstride_bench, "VERSION", "none")))
    sys.exit(1)

from robstride_bench import Spec, main

RS03 = Spec(
    name="RS03",
    version="9",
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
    # Advisory in operation mode (see VERSION 9). 3 N m / 2.36 = 1.27 A.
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
