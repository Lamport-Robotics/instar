#!/usr/bin/env python3
"""First bench test of one RobStride RS06 hip motor. Version 7.

Find the motor, read its state, check the bus voltage, enable with the CAN
timeout armed, turn slowly +0.3 rad and back, hold three small torques
against a lever on a scale, disable. Framing and safety checks are in
robstride_bench.py (version 7 or later); this file holds only RS06 numbers.

VERSION 7 (review of v6, 29 Dec): the torque constant is read at BOTH
indexes the two copies of the manual give: 0x303d (maker's copy, read
28 Dec) and 0x3047 (reseller's copy, read 22 Dec). Each reply's four bytes
are logged. Which one the firmware follows is known only when it answers.
Within 10 % of 1.09 N m/A at either: fence 5 A -> 4 A. A whole number at
the other index (it reads as a float near 1e-45) is logged as something
else and no longer stops the test. A plausible float (0.01..100) outside
10 %, or nan or inf, still STOPS with the motor disabled. 0, no reply or a
refusal at both: 5 A stays. 3 N m needs 2.75 A, under either fence.
Header: wiring with GND, the three meter readings, the Mac port name.

NEEDS: Python 3.8+. In one folder: this file, robstride_bench.py v7,
robstride_checks.py v1, robstride_fake.py v2 (dry runs), can_adapter.py
(CANable). Adapter, one of (no default; wrong framing is garbage on the bus):
- CANable, slcan firmware: --adapter slcan --port /dev/ttyACM0 (Linux) or
  /dev/cu.usbmodemXXXX (Mac). python-can and pyserial.
- CANable, candleLight firmware, Linux: ip link set can0 up type can
  bitrate 1000000, then --adapter socketcan --port can0. python-can. The
  run reads the bit rate and stops if it is not 1 Mbps.
- RobStride's USB adapter: --adapter robstride-at --port /dev/ttyUSB0.
WIRES: three, adapter to motor: CAN H, CAN L, and GND to the supply minus.
TERMINATION, everything unpowered, meter across CAN H and CAN L:
  about 60 ohm: both ends fitted, go on.
  about 120 ohm: one end missing. Switch the CANable's terminator off and
    measure again: open circuit means the motor has none; fit 120 ohm there.
  far above 120: no end fitted; switch the CANable's on, fit one at the motor.
- Supply: Mean Well LRS-150-48, fixed 48 V, 3.3 A. Fuse in the + lead,
  mains switch within reach, trim at factory. Manual: 48 V rated, 60 V most.
- Clamping: motor bolted to the bench, rigid lever of known length on the
  output, free to swing +-0.3 rad (about 17 deg). Hands clear when enabled.

RUN
  python3 hip_rs06_test.py                        dry run (default)
  python3 hip_rs06_test.py --adapter slcan        dry run, CANable code
  python3 hip_rs06_test.py --fake-kt 1.09         agrees at 0x303d: 4 A
  python3 hip_rs06_test.py --fake-kt int:5 --fake-kt2 1.09   agrees at 0x3047
  python3 hip_rs06_test.py --fake-kt 0.98         far: stops
  python3 hip_rs06_test.py --fake-kt nan          stops (also inf)
  python3 hip_rs06_test.py --fake-kt none         no reply (also refuse, wrong)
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
OPEN: the manual's type 17 list holds only 0x70xx indexes; 0x303d or
0x3047 may not be answered at all, which is why no reply is soft.
OPEN: feedback temperature scaling taken as the RS03's (value / 10 = C).
"""
from robstride_bench import Spec, main

RS06 = Spec(
    name="RS06",
    version="7",
    # Manual frame ranges. Different from the RS03 (speed 20, torque 60).
    a_max=12.57, v_max=50.0, t_max=36.0, kp_max=5000.0, kd_max=100.0,
    current_max=57.0,
    # Test limits: the knee's first-test limits, kept the same on purpose.
    torque_limit=3.0,    # 8% of 36 N m; a lever and scale can show it.
    speed_limit=0.5,     # slow to watch; little braking energy into a
                         # supply that cannot absorb it.
    angle_limit=0.3,     # from where the motor is at start, about 17 deg.
    kp_limit=10.0, kd_limit=2.0,
    hold_kd=2.0,         # slipped lever at 2 N m settles near 1 rad/s.
    # Second fence, behind the 3 N m torque limit, when the constant is
    # unknown. 3 N m / 1.09 = 2.75 A.
    current_limit=5.0,
    # 0x303d: maker's copy. 0x3047: reseller's copy (an int16 angle in the
    # maker's). Both read, both logged.
    kt_param=(0x303d, 0x3047),
    kt_expected=1.09,    # N m per A rms, RS06 manual, at the output.
    kt_tol=0.10,         # 10 %: a wrong reading or a gear factor is far outside.
    current_limit_kt_ok=4.0,   # about 4.4 N m at 1.09; passes 3 N m (2.75 A).
    hold_torques=(0.5, 1.0, 2.0),
    # Fixed 48 V supply, so a reading far from 48 is wrong.
    vbus_enable_min=42.0, vbus_enable_max=52.0,
    vbus_stop=54.0,      # rising voltage means energy coming back.
    vbus_rated_max=60.0,
)

if __name__ == "__main__":
    main(RS06, "hip_rs06")
