#!/usr/bin/env python3
"""First bench test of one RobStride RS00 shoulder or elbow motor. Version 4.

Same steps as the knee and hip tests: find the motor, read its state, check
the bus voltage, enable with the CAN timeout armed, turn slowly +0.3 rad and
back, hold three small torques against a lever on a scale, disable. All the
framing, safety checks and the pretend motor are in robstride_bench.py,
which must sit in the same folder. This file holds only the RS00 numbers.

NEEDS: see robstride_bench.py for Python, pyserial and the adapter.
- Supply: Mean Well LRS-150-48, fixed 48 V, the same as the hip and knee.
  The RS00 manual gives 24 to 60 V, rated 48 V. Fuse in the + lead, mains
  switch within reach.
- Clamping: motor body bolted to the bench, rigid lever of known length on
  the output, free to swing +-0.3 rad (about +-17 deg). Hands clear while
  the motor is enabled. The RS00 is small (310 g): clamp it, do not hold it.

RUN
  python3 arm_rs00_test.py              dry run, pretend motor (default)
  python3 arm_rs00_test.py --real --port /dev/ttyUSB0 --lever 0.20
  Log: arm_rs00_YYYYmmdd_HHMMSS.log. Send it back whole.

SOURCE: RobStride RS00 user manual (github.com/RobStride/Product_Information,
CAN2.0/RS00/RS00User Manual260713.pdf). Frame ranges: position +-12.57 rad,
speed +-33 rad/s, torque +-14 N m, Kp 0..500, Kd 0..5. Current command
+-16 A. Torque constant 1.48 N m per A rms. Its parameter table also lists
rated current 8 A and a current limit of 27 A.
OPEN: the manual's limit_torque parameter reads 17 N m, above the 14 N m
frame scale. Not used here: the test never asks for more than 1.5 N m.
OPEN: the manual does not say whether 1.48 N m/A is at the motor or at the
output shaft. It is taken here as at the output, because 14 N m / 1.48 is
about 9.5 A, inside the 16 A range. The motor also lists the constant as a
readable parameter, 0x3047. This version does not read it: the shared
program has no read for that parameter range yet, and I have not checked
how the manual asks for it. Adding that read is the next change.
OPEN: the feedback temperature scaling is taken as the RS03's
(value / 10 = deg C). It moves nothing; a wrong reading would show at once.
"""
from robstride_bench import Spec, main

RS00 = Spec(
    name="RS00",
    # Manual frame ranges. Smaller than the RS06 (speed 50, torque 36).
    a_max=12.57, v_max=33.0, t_max=14.0, kp_max=500.0, kd_max=5.0,
    current_max=16.0,    # current command range in the manual.
    # Test limits, lower than the hip and knee because the motor is smaller.
    torque_limit=1.5,    # 11% of 14 N m; on a 0.20 m lever 1 N m is 510 g.
    speed_limit=0.5,     # slow to watch; little braking energy into a
                         # supply that cannot absorb it.
    angle_limit=0.3,     # from where the motor is at start, about 17 deg.
    kp_limit=10.0,       # 2% of the Kp scale.
    kd_limit=1.0,        # 20% of the Kd scale, which is only 0..5 here.
    hold_kd=1.0,         # slipped lever at 1 N m settles near 1 rad/s.
    # Second fence, behind the 1.5 N m torque limit, which is the first.
    # With the manual's 1.48 N m per A rms taken at the output, 1.5 N m
    # needs about 1.0 A and 3 A allows about 4.4 N m. If the constant were
    # at the motor side, before the 10:1 gear, 3 A could allow far more
    # torque at the output, and this fence would protect almost nothing.
    # Then only the torque limit holds. Reading 0x3047 will settle it.
    current_limit=3.0,
    hold_torques=(0.25, 0.5, 1.0),
    # Bus voltage. Fixed 48 V supply, so a reading far from 48 is wrong.
    vbus_enable_min=42.0, vbus_enable_max=52.0,
    vbus_stop=54.0,      # rising voltage means energy coming back.
    vbus_rated_max=60.0,
)

if __name__ == "__main__":
    main(RS00, "arm_rs00")
