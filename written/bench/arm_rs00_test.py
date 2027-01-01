#!/usr/bin/env python3
"""First bench test of one RobStride RS00 shoulder or elbow motor. Version 16.

Find the motor, read its state, check the bus voltage, enable with the CAN
timeout armed, turn slowly +0.3 rad and back, hold 0.25, 0.5 and 1.0 N m
against a lever on a scale, disable. Framing and safety checks are in
robstride_bench.py (version 13 or later) and robstride_steps.py; this file
holds only RS00 numbers.

VERSION 16 (31 Dec): header only. LEVER below is the hip test v15's and
knee test v14's section, from the hip v14 review: the lever's own weight,
which way + turns it, where it rests before the first enable, and when the
scale goes under it. The move uses kp 5 N m/rad here as on hip and knee,
so the same sag rule holds; one added line says that on this motor the
1.5 N m bound can stop a held lever before the move check does. No code,
limit, range or index changed. BENCH_MIN stays 13.
VERSION 15 (30 Dec): BENCH_MIN 12 -> 13, as the hip test v14. Shared code
v13 checks that the move reached the angle it asked (within 0.05 rad) at
the far end and at the end, so a lever held by a stop no longer passes;
the move and torque tests now live in robstride_steps.py v1. NEEDS names
bench v13, steps v1, checks v5, fake v5. RUN adds --fake-scale. Limits and
every other code path unchanged. The v12 review found that on this motor
a lever against a stop is already refused by the 1.5 N m bound (1.42 +
0.10 for motion); the reach check now stops it on the other motors too.
VERSION 14 (30 Dec): BENCH_MIN 11 -> 12: a bad frame met at the clear
before a stop ends the run.
VERSION 13 (30 Dec): BENCH_MIN 10 -> 11: shared code v11 asks for
robstride_checks.py v4, which accepts can_adapter.py v3, and logs holds to
0.01 N m, so this test's 0.25 N m hold prints as 0.25.
VERSION 12 (30 Dec): header only, no limit or code path changed, as the
knee test v10. The RS00 manual was read for the mode of the two motor
limits: 0x7005 run_mode 0 is operation mode, the mode this test uses,
driven by type 1 frames; 0x7018 limit_cur is the current limit of
velocity and position modes, 0..16 A; 0x700B limit_torque is 0..14 N m
with no mode named. So in operation mode neither is shown acting. Both
stay written and read back, and are called advisory. The fence relied on
is the shared code's whole-frame torque bound (1.5 N m here).
VERSION 11: brought to the shared code v10. The shared code refuses,
unsent, any frame whose whole torque (tau + kp x angle error + kd x speed
error at the last reported state, plus what kp gives over one loop step at
twice the speed limit) is over the 1.5 N m limit. With the move test's kp
of 5 the motion term is 0.1 N m. BENCH_MIN checked in this file before
anything else.

TORQUE CONSTANT CHECK (robstride_checks.py v5), while disabled. 0x3047
(Kt_Nm/Amp, read only, float, manual page 25) within 10 % of 1.48 N m/A:
the current fence goes 3 A -> 1.5 A (about 2.2 N m; 1.5 N m needs about
1.0 A). A whole number, 0, no reply or a refusal: 3 A stays, logged. A
float in 0.01..100 that is far off, or nan or inf: STOPS with the motor
disabled. A value near 0.148 would suggest the constant is before the 10:1
gear. No case loosens a limit. The fence is advisory in operation mode
(VERSION 12); what checks torque scaling here is the scale reading after
each hold (30 % + 20 g).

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
switch (canable.io). Whether the RS00 has its own is not known.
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
- Supply: Mean Well LRS-150-48, fixed 48 V, the same as hip and knee. The
  RS00 manual gives 24 to 60 V, rated 48 V. Fuse in the + lead, mains
  switch within reach, trim at factory.
- Clamping: motor bolted to the bench, shaft level, rigid lever of known
  length on the output, free to swing +-0.3 rad (about 17 deg). Hands
  clear when enabled. The RS00 is small (310 g): clamp it, do not hold it.
  The lever must swing freely in the move: one held short by more than
  0.05 rad stops the test.

LEVER (added in v16, the hip test v15's and knee test v14's section)
- Direction. + torque and + angle turn the lever END DOWNWARD. The holds
  press the lever end down on the scale, so the scale sits under the end
  and the lever is near level at the holds. The move also goes + first,
  so it swings the same lever downward 0.3 rad and back.
- Its own weight. In the move only kp 5 N m/rad holds the lever, the same
  kp as on hip and knee (VERSION 11). A steady load of L N m from the
  lever's own weight leaves it L / 5 rad low. The move check allows
  0.05 rad, which is 0.25 N m, and the motor's own friction (OPEN in
  robstride_steps.py) uses part of that too. Past about 0.05 rad of sag
  the angle fence (0.3 + 0.05 rad from start) stops the run near the far
  end of the move, with a 'beyond limit' line, before the move check can
  ask about the lever. On this motor the whole-frame bound of 1.5 N m may
  speak first: a lever held at the start, or held at the far end, is
  refused there ('refused frame: asks +1.42 N m ...'), as the v12 and v13
  reviews found, without the question about the lever. Either way: STOP,
  and look at the lever. So:
  RULE: the lever is BALANCED about the motor axis. Before fitting it, lay
  it across a knife edge or a thin rod at the bore with any screws and the
  pressing tip on it, and add a counterweight on the short side until it
  balances. Out of balance at most 10 g at the tip of a 0.20 m lever, which
  is 0.02 N m and 0.004 rad of sag. A balanced lever adds nothing to the
  scale reading, so the scale is tared with nothing on it, as before.
  Counterweight and tail must also be free to swing +-0.35 rad. Keep the
  lever and counterweight light: the RS00 is the smallest motor here.
- Where it rests before the first enable. Level, by hand, and let go: a
  balanced lever stays where it is put, and the start angle is read from
  that place. Nothing may touch the lever on either side at enable. A
  lever resting on a block or on the scale on the + side (below the end)
  is a held lever and the test stops in the move. A lever hanging
  straight down starts 1.57 rad from the scale and the first hold stops it.
- The scale. It is NOT under the lever end during the move: the move goes
  0.3 rad downward and the scale would block it. robstride_steps.py v1
  waits at the keyboard before every hold for "lever end on the scale on
  the + side, scale zeroed, hands clear"; put the scale in place only
  then. Its question before the move says only that the lever must be
  free to swing: take the scale away before answering it. (A clearer
  question there is planned for robstride_steps.py v2.)

RUN
  python3 robstride_bound_test.py                 self test of the torque bound
  python3 arm_rs00_test.py                        dry run (default)
  python3 arm_rs00_test.py --adapter slcan        dry run, CANable code
  python3 arm_rs00_test.py --adapter slcan --fake-can error       must STOP
  python3 arm_rs00_test.py --adapter slcan --fake-can short       must STOP
  python3 arm_rs00_test.py --adapter socketcan --fake-can std     must STOP
  (a real slcan adapter gives no error frames; that line tries the code path)
  python3 arm_rs00_test.py --fake-kt 1.48         agrees: 1.5 A
  python3 arm_rs00_test.py --fake-kt int:-5       whole number: 3 A stays
  python3 arm_rs00_test.py --fake-kt 1.33         far: stops
  python3 arm_rs00_test.py --fake-kt nan          stops (also inf)
  python3 arm_rs00_test.py --fake-kt none         no reply: 3 A (also refuse)
  python3 arm_rs00_test.py --fake-kt wrong        reply of another type: stops
  python3 arm_rs00_test.py --fake-nokeep          limits not kept: stops
  python3 arm_rs00_test.py --fake-scale 1.6       scale far off: stops
  Real:
  python3 arm_rs00_test.py --real --adapter slcan --port /dev/ttyACM0 --lever 0.20
  python3 arm_rs00_test.py --real --adapter socketcan --port can0 --lever 0.20
  Log: arm_rs00_YYYYmmdd_HHMMSS.log. Send it back whole.

SOURCES: RobStride RS00 user manual, ROBSTRIDE_00_User_Manual.pdf from
RobStride's shop CDN, 74 pages. PAGE NUMBERS ARE PDF PAGES IN THAT FILE.
The GitHub copy (RobStride/Product_Information, 79 pages) is not the same
file, but every item cited is on the same PDF page in both: 1.48 on p9,
0x2019 p21, 0x302d/0x302e p24, 0x3047 p25, 0x7018 p46. Frame ranges:
position +-12.57 rad, speed +-33 rad/s, torque +-14 N m, Kp 0..500,
Kd 0..5. Current command +-16 A.
For the modes (VERSION 12): the GitHub copy, read 30 Dec,
raw.githubusercontent.com/RobStride/Product_Information/main/
Product%20Literature/CAN2.0/RS00/RS00User%20Manual260713.pdf
and the same table in a reseller's copy of the manual, read 30 Dec,
wiki.aifitlab.com/robstride-docs/robstride-00-instruction-manual
(0x7005 run_mode, 0x700B 0..14 N m, 0x7018 0..16 A).
CURRENT FIGURES IN THE MANUAL, four different lines: p21 0x2019 limit_cur
0..23 A (position and speed modes); p24 0x302d rated_i 8 A; p24 0x302e
limit_i 27 A; p46 0x7018 limit_cur 0..16 A. This test writes only 0x7018.
OPEN: limit_torque 0x2007 is 0..17 N m, above the 14 N m frame scale. Not
used: the test never asks for more than 1.5 N m.
OPEN: whether 1.48 N m/A is at the motor or the output. Taken at the output,
because 14 / 1.48 is about 9.5 A, inside the 16 A range.
OPEN: the manual shows type 17 reads only with 0x701E; 0x3047 may not be
answered, which is why no reply is soft.
OPEN: feedback temperature scaling taken as the RS03's (value / 10 = C).
"""
import sys

import robstride_bench

BENCH_MIN = 13
if getattr(robstride_bench, "VERSION", 0) < BENCH_MIN:
    # Checked here, not only in robstride_checks.py, which an old folder lacks.
    print("STOPPED: arm_rs00_test.py needs robstride_bench.py version %d or "
          "later, found %s. Nothing was sent."
          % (BENCH_MIN, getattr(robstride_bench, "VERSION", "none")))
    sys.exit(1)

from robstride_bench import Spec, main

RS00 = Spec(
    name="RS00",
    version="16",
    bench_min=BENCH_MIN,
    # Manual frame ranges. Smaller than the RS06 (speed 50, torque 36).
    a_max=12.57, v_max=33.0, t_max=14.0, kp_max=500.0, kd_max=5.0,
    current_max=16.0,    # current command range, page 46 (0x7018).
    # Test limits, lower than the hip and knee because the motor is smaller.
    torque_limit=1.5,    # 11% of 14 N m, whole frame; on a 0.20 m lever 1 N m is 510 g.
    speed_limit=0.5,     # slow to watch; little braking energy into a
                         # supply that cannot absorb it.
    angle_limit=0.3,     # from where the motor is at start, about 17 deg.
    kp_limit=10.0,       # 2% of the Kp scale.
    kd_limit=1.0,        # 20% of the Kd scale, which is only 0..5 here.
    hold_kd=1.0,         # slipped lever at 1 N m settles near 1 rad/s.
    # Advisory in operation mode (see VERSION 12). 3 A is about 4.4 N m at 1.48.
    current_limit=3.0,
    kt_param=0x3047,     # page 25.
    kt_expected=1.48,    # N m per A rms, manual page 9.
    kt_tol=0.10,         # 10 %: a wrong reading or a 10:1 gear is far outside.
    current_limit_kt_ok=1.5,   # about 2.2 N m; passes 1.5 N m (about 1.0 A).
    hold_torques=(0.25, 0.5, 1.0),
    # Fixed 48 V supply, so a reading far from 48 is wrong.
    vbus_enable_min=42.0, vbus_enable_max=52.0,
    vbus_stop=54.0,      # rising voltage means energy coming back.
    vbus_rated_max=60.0,
)

if __name__ == "__main__":
    main(RS00, "arm_rs00")
