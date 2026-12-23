#!/usr/bin/env python3
"""First bench test of one RobStride RS06 hip motor. Version 4.

Same steps as the knee test: find the motor, read its state, check the bus
voltage, enable with the CAN timeout armed, turn slowly +0.3 rad and back,
hold three small torques against a lever on a scale, disable. All the
framing and safety checks are in robstride_bench.py (version 5 or later),
which must sit in the same folder. The pretend motor is in
robstride_fake.py: a dry run needs that file in the same folder too. A run
on a real motor does not load it. This file holds only the RS06 numbers.

TORQUE CONSTANT CHECK (new in version 4, as in arm_rs00_test.py v8):
before the limits are written, while the motor is disabled, it is asked for
parameter 0x3047. Within 10 % of the manual's 1.09 N m per A: the current
fence drops from 5 A to 4 A (about 4.4 N m). 3 N m needs 2.75 A, so 4 A
does not block the torque limit.
No reply, a refusal, or 0 (the manual's default column says 0): 5 A stays,
logged, the test goes on.
nan or inf: the test STOPS with the motor disabled.
A real number outside 10 %: the test STOPS with the motor disabled and the
reading is reported. A value near 0.11 would suggest the constant is given
before the gear.

NEEDS: see robstride_bench.py for Python, pyserial and the adapter.
- Supply: Mean Well LRS-150-48, fixed 48 V, 3.3 A, no current setting. Fuse
  in the + lead, mains switch within reach, output trim left at factory.
  The RS06 manual gives 15 to 60 V, rated 48 V.
- Clamping: motor body bolted to the bench, rigid lever of known length on
  the output, free to swing +-0.3 rad (about +-17 deg). Hands clear while
  the motor is enabled.

RUN
  python3 hip_rs06_test.py                  dry run, pretend motor (default)
  python3 hip_rs06_test.py --fake-kt 1.09   dry run, constant agrees: 4 A
  python3 hip_rs06_test.py --fake-kt 0.98   dry run, far: stops
  python3 hip_rs06_test.py --fake-kt nan    dry run, stops (also inf)
  python3 hip_rs06_test.py --fake-kt none   dry run, no reply (also refuse, wrong)
  python3 hip_rs06_test.py --real --port /dev/ttyUSB0 --lever 0.20
  Log: hip_rs06_YYYYmmdd_HHMMSS.log. Send it back whole.

SOURCE: RobStride RS06 user manual (github.com/RobStride/Product_Information,
CAN2.0/RS06/RS06User Manual260713.pdf). Frame ranges: position +-12.57 rad,
speed +-50 rad/s, torque +-36 N m, Kp 0..5000, Kd 0..100. limit_torque
0..36 N m, limit_cur 0..57 A, torque constant 1.09 N m/Arms.
The 0x3047 entry (Kt_Nm/Amp, float, read only, default 0), the 1.09 and
0x7018 (0 to 57 A) were read on 22 Dec in a reseller's copy of the manual,
wiki.aifitlab.com/robstride-docs/robstride-06-instruction-manual. The
maker's PDF would not open that day.
OPEN: whether 1.09 is at the motor or at the output. Taken here as at the
output, because 36 N m / 1.09 is about 33 A, inside the 57 A range.
OPEN: the manual shows the single parameter read only with 0x701E, so a
read of 0x3047 may not be answered; that is why no reply is soft.
OPEN: the manual's feedback temperature scaling is taken as the RS03's
(value / 10 = deg C). It moves nothing; a wrong reading would show at once.
"""
from robstride_bench import Spec, main

RS06 = Spec(
    name="RS06",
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
    # Second fence, behind the 3 N m torque limit. Used when the motor's
    # own constant is unknown. 3 N m / 1.09 = 2.75 A.
    current_limit=5.0,
    # Torque constant check. 4 A is about 4.4 N m at 1.09: it passes the
    # 3 N m limit (2.75 A) and sits closer to it than 5 A.
    kt_param=0x3047,
    kt_expected=1.09,    # N m per A rms, RS06 manual.
    kt_tol=0.10,         # 10 %: a wrong reading or a gear factor is far outside.
    current_limit_kt_ok=4.0,
    hold_torques=(0.5, 1.0, 2.0),
    # Bus voltage. Fixed 48 V supply, so a reading far from 48 is wrong.
    vbus_enable_min=42.0, vbus_enable_max=52.0,
    vbus_stop=54.0,      # rising voltage means energy coming back.
    vbus_rated_max=60.0,
)

if __name__ == "__main__":
    main(RS06, "hip_rs06")
