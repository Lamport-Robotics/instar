#!/usr/bin/env python3
"""First bench test of one RobStride RS06 hip motor. Version 6.

Same steps as the knee test: find the motor, read its state, check the bus
voltage, enable with the CAN timeout armed, turn slowly +0.3 rad and back,
hold three small torques against a lever on a scale, disable. All the
framing and safety checks are in robstride_bench.py (version 6 or later),
which must sit in the same folder. The pretend motor is in
robstride_fake.py: a dry run needs that file in the same folder too. A run
on a real motor does not load it. This file holds only the RS06 numbers.

WHAT CHANGED IN VERSION 6: only this header. The shared code now refuses
a real run that does not name its adapter, so the RUN lines below name it.
The Spec is the same as version 5, number for number.

VERSION 5: the torque constant is read at 0x303d, not 0x3047. On 28 Dec
the maker's own RS06 manual opened (the copy on RobStride's shop server,
version 1.0 of 25 Nov 2025). Its parameter table has 0x303c mcOverTemp
(int16), 0x303d Kt_Nm/Amp (float, read only, default 0, "moment
coefficient"), and 0x3047 mech_angle_rotat (int16). The reseller's copy
read on 22 Dec had Kt at 0x3047. The two tables differ; the maker's wins.
The RS00 manual from the same server does have Kt at 0x3047, which is
where the old index came from.
Why it matters: an int16 read as a float comes out as a tiny number near
1e-45. The check would call that a real reading outside 10 % and stop the
test with the motor disabled. Safe, but for nothing.
If the motor's firmware follows the reseller's table instead, a read of
0x303d returns another value; anything not within 10 % of 1.09 still
stops the test, so a wrong index cannot loosen a limit.

TORQUE CONSTANT CHECK: before the limits are written, while the motor is
disabled, it is asked for parameter 0x303d. Within 10 % of the manual's
1.09 N m per A: the current fence drops from 5 A to 4 A (about 4.4 N m).
3 N m needs 2.75 A, so 4 A does not block the torque limit.
No reply, a refusal, or 0 (the manual's default column says 0): 5 A stays,
logged, the test goes on.
nan or inf: the test STOPS with the motor disabled.
A real number outside 10 %: the test STOPS with the motor disabled and the
reading is reported. A value near 0.12 would suggest the constant is given
before the 9:1 gear.

NEEDS: Python 3.8+. robstride_bench.py version 6 or later in the same
folder, and can_adapter.py beside it when the adapter is a CANable. A real
run must name its adapter; there is no default, because the wrong framing
is garbage on the bus:
- CANable with slcan firmware (how canable.io says they ship):
  --adapter slcan --port /dev/ttyACM0. Needs python-can and pyserial.
- CANable with candleLight firmware: Linux only. Bring the bus up first at
  1 Mbps (ip link set can0 up type can bitrate 1000000), then
  --adapter socketcan --port can0. Needs python-can.
- RobStride's own USB adapter: --adapter robstride-at --port /dev/ttyUSB0
  (DIP 1 OFF, DIP 2 ON). Needs pyserial.
OPEN: whether the CANable puts its own 120 ohm across the bus. The bus
needs one at each end. With everything unpowered, a meter across CAN H and
CAN L should read about 60 ohm (both ends); 120 means one end is missing.
- Supply: Mean Well LRS-150-48, fixed 48 V, 3.3 A, no current setting. Fuse
  in the + lead, mains switch within reach, output trim left at factory.
  The RS06 manual gives 48 V rated, 60 V the most allowed.
- Clamping: motor body bolted to the bench, rigid lever of known length on
  the output, free to swing +-0.3 rad (about +-17 deg). Hands clear while
  the motor is enabled.

RUN
  python3 hip_rs06_test.py                  dry run, pretend motor (default)
  python3 hip_rs06_test.py --adapter slcan  dry run through the CANable code
  python3 hip_rs06_test.py --fake-kt 1.09   dry run, constant agrees: 4 A
  python3 hip_rs06_test.py --fake-kt 0.98   dry run, far: stops
  python3 hip_rs06_test.py --fake-kt nan    dry run, stops (also inf)
  python3 hip_rs06_test.py --fake-kt none   dry run, no reply (also refuse, wrong)
  Real, one of (the CANable's firmware decides which):
  python3 hip_rs06_test.py --real --adapter slcan --port /dev/ttyACM0 --lever 0.20
  python3 hip_rs06_test.py --real --adapter socketcan --port can0 --lever 0.20
  Log: hip_rs06_YYYYmmdd_HHMMSS.log. Send it back whole.

SOURCE: RobStride RS06 user manual, maker's copy,
cdn.shopify.com/s/files/1/0673/6848/5000/files/ROBSTRIDE_06_User_Manual.pdf
Read on 28 Dec: weight 621 g, 9:1 gear, 48 V rated, 60 V most, 57 A peak
phase current, CAN 1 Mbps. Frame ranges (type 1): speed +-50 rad/s,
Kp 0..5000, Kd 0..100, torque +-36 N m; position +-12.57 rad.
Single parameters: 0x700B limit_torque 0..36 N m, 0x7018 limit_cur 0..57 A,
0x701C VBUS. Torque constant 1.09 N m/Arms, back EMF 7.6 Vrms/krpm.
At the output, not the rotor: 7.6 Vrms/krpm gives sqrt(3) x 7.6 / 104.7 =
0.126 N m/A at the rotor, x 9 = 1.13 at the output, 4 % from 1.09.
(36 N m / 1.09 = 33 A also sits inside the 57 A range.) Closed.
OPEN: the manual's single parameter list for type 17 holds only 0x70xx
indexes, and its example reads 0x701E. A read of 0x303d may not be
answered at all; that is why no reply is soft.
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
    kt_param=0x303d,     # maker's RS06 table; 0x3047 there is an int16 angle.
    kt_expected=1.09,    # N m per A rms, RS06 manual, at the output.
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
