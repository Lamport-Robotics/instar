#!/usr/bin/env python3
"""First bench test of one RobStride RS00 shoulder or elbow motor. Version 8.

Same steps as the knee and hip tests: find the motor, read its state, check
the bus voltage, enable with the CAN timeout armed, turn slowly +0.3 rad and
back, hold three small torques against a lever on a scale, disable. All the
framing and safety checks are in robstride_bench.py (version 5 or later),
and the pretend motor for dry runs is in robstride_fake.py. Both must sit in
the same folder. This file holds only the RS00 numbers.

TORQUE CONSTANT CHECK: before the limits are written, while the motor is
disabled, it is asked for parameter 0x3047. Within 10 % of the manual's
1.48 N m per A: the current fence drops from 3 A to 1.5 A (about 2.2 N m).
No reply, a refusal, or 0 (the manual's default column says 0): 3 A stays,
logged, the test goes on.
nan or inf (version 8, review of shared code v4): the test STOPS with the
motor disabled, as a reply I do not understand.
A real number outside 10 % (version 7): the test STOPS with the motor
disabled, and the reading is reported before anything else is tried.
Any other reply to that read stops the test as any wrong reply does.

NEEDS: see robstride_bench.py for Python, pyserial and the adapter.
- Supply: Mean Well LRS-150-48, fixed 48 V, the same as the hip and knee.
  The RS00 manual gives 24 to 60 V, rated 48 V. Fuse in the + lead, mains
  switch within reach.
- Clamping: motor body bolted to the bench, rigid lever of known length on
  the output, free to swing +-0.3 rad (about +-17 deg). Hands clear while
  the motor is enabled. The RS00 is small (310 g): clamp it, do not hold it.

RUN
  python3 arm_rs00_test.py              dry run, pretend motor (default)
  python3 arm_rs00_test.py --fake-kt 1.48   dry run, constant agrees
  python3 arm_rs00_test.py --fake-kt 1.33   dry run, far: stops
  python3 arm_rs00_test.py --fake-kt nan    dry run, stops (also inf, =-inf)
  python3 arm_rs00_test.py --fake-kt none   dry run, no reply (also refuse, wrong)
  python3 arm_rs00_test.py --real --port /dev/ttyUSB0 --lever 0.20
  Log: arm_rs00_YYYYmmdd_HHMMSS.log. Send it back whole.

SOURCE: RobStride RS00 user manual, ROBSTRIDE_00_User_Manual.pdf from
RobStride's shop CDN, 74 pages. PAGE NUMBERS BELOW ARE PDF PAGE NUMBERS IN
THAT FILE; the number printed on the page is one lower. The GitHub copy
(RobStride/Product_Information, "RS00User Manual260713.pdf", 79 pages) is
NOT the same file, though both say version 1.0 of 25 Nov 2025: its wording
differs on pages 5-12 and 40-51. Every item cited here is on the same PDF
page in both: 1.48 on p9, 0x2019 p21, 0x302d/0x302e p24, 0x3047 p25,
0x7018 p46. Frame ranges: position +-12.57 rad, speed +-33 rad/s, torque
+-14 N m, Kp 0..500, Kd 0..5. Current command +-16 A.

CURRENT FIGURES IN THE MANUAL. They are four different lines:
- page 21, 0x2019 limit_cur: writable, 0 to 23 A, default 23. The current
  limit in position and speed modes (host computer table, section 3.3).
- page 24, 0x302d rated_i: read only, 8 A, rated current.
- page 24, 0x302e limit_i: read only, 27 A, the motor's own maximum.
- page 46, 0x7018 limit_cur: run parameter, 0 to 16 A.
This test writes only 0x7018, with its own fence (3 A or 1.5 A, below).

OPEN: the manual's limit_torque (0x2007, host computer table) is 0 to
17 N m, above the 14 N m frame scale. Not used: the test never asks for
more than 1.5 N m.
OPEN: the manual does not say whether 1.48 N m/A is at the motor or at the
output shaft. Taken here as at the output, because 14 N m / 1.48 is about
9.5 A, inside the 16 A range. 0x3047 (Kt_Nm/Amp, read only, float). The
manual shows the single parameter read (type 17) only with 0x701E, not
with a 0x30xx index, so the read may not be answered; that is why no reply
is soft. A value near 0.148 would suggest the constant is before the 10:1
gear: the test stops and the reading must be reported.
OPEN: the feedback temperature scaling is taken as the RS03's
(value / 10 = deg C). It moves nothing; a wrong reading would show at once.
"""
from robstride_bench import Spec, main

RS00 = Spec(
    name="RS00",
    # Manual frame ranges. Smaller than the RS06 (speed 50, torque 36).
    a_max=12.57, v_max=33.0, t_max=14.0, kp_max=500.0, kd_max=5.0,
    current_max=16.0,    # current command range, page 46 (0x7018).
    # Test limits, lower than the hip and knee because the motor is smaller.
    torque_limit=1.5,    # 11% of 14 N m; on a 0.20 m lever 1 N m is 510 g.
    speed_limit=0.5,     # slow to watch; little braking energy into a
                         # supply that cannot absorb it.
    angle_limit=0.3,     # from where the motor is at start, about 17 deg.
    kp_limit=10.0,       # 2% of the Kp scale.
    kd_limit=1.0,        # 20% of the Kd scale, which is only 0..5 here.
    hold_kd=1.0,         # slipped lever at 1 N m settles near 1 rad/s.
    # Second fence, behind the 1.5 N m torque limit, which is the first.
    # 3 A allows about 4.4 N m at 1.48 N m/A. Used when the motor's own
    # constant is unknown.
    current_limit=3.0,
    # Torque constant check (page 25). 1.5 A is about 2.2 N m at 1.48: it
    # passes the 1.5 N m limit (about 1.0 A) and sits much closer to it.
    kt_param=0x3047,
    kt_expected=1.48,    # N m per A rms, manual page 9.
    kt_tol=0.10,         # 10 %: a wrong reading or a 10:1 gear is far outside.
    current_limit_kt_ok=1.5,
    hold_torques=(0.25, 0.5, 1.0),
    # Bus voltage. Fixed 48 V supply, so a reading far from 48 is wrong.
    vbus_enable_min=42.0, vbus_enable_max=52.0,
    vbus_stop=54.0,      # rising voltage means energy coming back.
    vbus_rated_max=60.0,
)

if __name__ == "__main__":
    main(RS00, "arm_rs00")
