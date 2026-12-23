#!/usr/bin/env python3
"""First bench test of one RobStride RS03 knee motor. Version 5.

Steps: find the motor, read its state, check the bus voltage, enable with
the CAN timeout armed, turn slowly +0.3 rad and back, hold 0.5, 1.0 and
2.0 N m against a lever on a scale, disable. All the framing and safety
checks, and the CAN timeout pattern (0 before every keyboard wait, 4000 =
0.2 s just before every enable, each read back), are in robstride_bench.py
(version 5 or later), which must sit in the same folder. The pretend motor
is in robstride_fake.py: a dry run needs that file too. A run on a real
motor does not load it. This file holds only the RS03 numbers.

TORQUE CONSTANT CHECK (new in version 5, as in hip_rs06_test.py v4 and
arm_rs00_test.py v8): before the limits are written, while the motor is
disabled, it is asked for parameter 0x3047.
Within 10 % of the manual's 2.36 N m per A: the current fence drops from
5 A to 2 A (about 4.7 N m). 3 N m needs 1.27 A, and 1.41 A even if the
constant is 10 % low, so 2 A does not block the torque limit.
No reply, a refusal, or 0 (the manual's default column says 0): 5 A stays,
logged, the test goes on.
nan or inf: the test STOPS with the motor disabled.
A real number outside 10 %: the test STOPS with the motor disabled and the
reading is reported. A value near 0.26 would suggest the constant is given
before the gear (RS03 gear ratio 9:1 is not on the page I read; this is
only a hint for whoever reads the log).

NEEDS: see robstride_bench.py for Python, pyserial and the adapter.
- Supply: Mean Well LRS-150-48, fixed 48 V, 3.3 A, no current setting. Fuse
  in the + lead, mains switch within reach, output trim left at factory.
  The RS03 manual gives 24 to 60 V operating, 48 V rated.
- Clamping: motor body bolted to the bench, rigid lever of known length on
  the output, free to swing +-0.3 rad (about +-17 deg). Hands clear while
  the motor is enabled.

RUN
  python3 knee_rs03_test.py                  dry run, pretend motor (default)
  python3 knee_rs03_test.py --fake-kt 2.36   dry run, constant agrees: 2 A
  python3 knee_rs03_test.py --fake-kt 2.10   dry run, far: stops
  python3 knee_rs03_test.py --fake-kt nan    dry run, stops (also inf)
  python3 knee_rs03_test.py --fake-kt none   dry run, no reply (also refuse, wrong)
  python3 knee_rs03_test.py --real --port /dev/ttyUSB0 --lever 0.20
  Log: knee_rs03_YYYYmmdd_HHMMSS.log. Send it back whole.

SOURCE: RobStride RS03 user manual (github.com/RobStride/Product_Information,
RS03User Manual261013.pdf). Frame ranges: position +-4 pi rad, speed
+-20 rad/s, torque +-60 N m, Kp 0..5000, Kd 0..100. limit_cur 0x7018
0..43 A, torque constant 2.36 N m/Arms, peak phase current 43 Apk.
Feedback temperature is value / 10 = deg C.
The 0x3047 entry (Kt_Nm/Amp, float, read only, default 0, "moment
coefficient") and the 2.36 were read on 22 Dec in a reseller's copy of the
manual, wiki.aifitlab.com/robstride-docs/robstride-03-instruction-manual.
A text extract of the PDF on a shop's server put the label Kt_Nm/Amp next
to 0x303c instead; in the reseller's table 0x303c is mech_angle_rotat. I
take the table, where 0x3047 is the same index as on the RS00 and RS06,
and read the extract as columns run together. If the motor answers 0x3047
with something that is not near 2.36, the check stops it, so a wrong index
cannot loosen a limit, only stop the test.
OPEN: whether 2.36 is at the motor or at the output. Taken as at the
output, because 60 N m / 2.36 is about 25 A rms, inside the 43 A range.
OPEN: the manual shows the single parameter read only with 0x701E, so a
read of 0x3047 may not be answered; that is why no reply is soft.
"""
from robstride_bench import Spec, main

RS03 = Spec(
    name="RS03",
    # Manual frame ranges, the same numbers as version 3 of this file.
    a_max=12.57, v_max=20.0, t_max=60.0, kp_max=5000.0, kd_max=100.0,
    current_max=43.0,
    # Test limits, unchanged from version 3.
    torque_limit=3.0,    # 5% of 60 N m; a lever and scale can show it.
    speed_limit=0.5,     # slow to watch; little braking energy into a
                         # supply that cannot absorb it.
    angle_limit=0.3,     # from where the motor is at start, about 17 deg.
    kp_limit=10.0, kd_limit=2.0,
    hold_kd=2.0,         # slipped lever at 2 N m settles near 1 rad/s,
                         # and the speed check (2x 0.5 rad/s) stops it.
    # Second fence, behind the 3 N m torque limit. Used when the motor's
    # own constant is unknown. 3 N m / 2.36 = 1.27 A rms.
    current_limit=5.0,
    # Torque constant check. 2 A is about 4.7 N m at 2.36: it passes the
    # 3 N m limit (1.27 A, 1.41 A at -10 %) and sits closer to it than 5 A.
    kt_param=0x3047,
    kt_expected=2.36,    # N m per A rms, RS03 manual.
    kt_tol=0.10,         # 10 %: a wrong reading or a gear factor is far outside.
    current_limit_kt_ok=2.0,
    hold_torques=(0.5, 1.0, 2.0),
    # Bus voltage. Fixed 48 V supply, so a reading far from 48 is wrong.
    vbus_enable_min=42.0, vbus_enable_max=52.0,
    vbus_stop=54.0,      # rising voltage means energy coming back.
    vbus_rated_max=60.0,
)

if __name__ == "__main__":
    main(RS03, "knee_rs03")
