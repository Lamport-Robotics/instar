"""The move test and the torque test of robstride_bench.py. Version 2.
v2: the move's question names the scale taken away and the lever
balanced, resting level and untouched, as the hip, knee and arm headers
ask. v1: moved out of robstride_bench at its version 13; the move checks
the angle reached. Every frame goes through Motor.control() and its
whole-frame bound.
"""
import math
import time

from robstride_bench import (Stop, log, fmt, confirm, check_scale, torque_bound,
                             stop_and_disarm, LOOP_HZ, VBUS_EVERY)

VERSION = 2
# Move: reached within 0.05 rad (2.9 deg), 0.25 N m left at kp 5. A lever
# held by a stop at the start is 0.3 rad off. OPEN: the real friction at
# the output; above 0.25 N m this stops a good motor, on the safe side.
# The lever's own weight sags it the same way, so it must be balanced.
REACH_TOL = 0.05


def check_reached(s, want, where):
    # v13: a lever held by a stop must not pass as a move.
    err = s["angle"] - want
    log("%s: asked %+.4f rad, reported %+.4f rad, off %+.4f (allowed +-%.2f)"
        % (where, want, s["angle"], err, REACH_TOL))
    if abs(err) > REACH_TOL:
        raise Stop("%s: the lever is %+.3f rad from where it was asked to be. "
                   "Is it free to swing, or held by something?" % (where, err))


def move_test(args, sp, m):
    confirm("Motor clamped. Scale taken away. Lever balanced (within 10 g at "
            "a 0.20 m tip), resting level, nothing touching it, free to swing "
            "+-%.0f deg, hands clear?" % math.degrees(sp.angle_limit))
    m.vbus_ok()
    kp, kd, speed = 5.0, 0.5, 0.2
    if not (kp <= sp.kp_limit and kd <= sp.kd_limit and speed <= sp.speed_limit):
        raise Stop("move test gains or speed above this motor's limits")
    origin = m.enable()["angle"]
    log("enabled at %.4f rad. First move is in the + direction." % origin)
    # round, not int: 0.3 / 0.2 x 50 is 74.99999 in floating point.
    steps = int(round(sp.angle_limit / speed * LOOP_HZ))
    far = origin + sp.angle_limit
    path = ([origin] * LOOP_HZ
            + [origin + sp.angle_limit * i / steps for i in range(steps + 1)]
            + [far] * LOOP_HZ
            + [origin + sp.angle_limit * i / steps for i in range(steps, -1, -1)]
            + [origin] * LOOP_HZ)
    far_end = LOOP_HZ + steps + LOOP_HZ   # last step of the far hold
    s = None
    most = 0.0
    for i in range(len(path)):
        asked, motion = torque_bound(sp, m.state, path[i], 0.0, kp, kd, 0.0)
        most = max(most, abs(asked) + motion)
        s = m.control(path[i], 0.0, kp, kd, 0.0, origin)
        if i % VBUS_EVERY == 0:
            v = m.check_vbus_running()
            log("cmd %+.4f rad, frame asks %+.2f N m | %s  vbus %.2f V"
                % (path[i], asked, fmt(s), v))
        if i == far_end:
            check_reached(s, far, "end of far hold")
        time.sleep(1.0 / LOOP_HZ)
    check_reached(s, origin, "end of move")
    log("move done, %d steps each way, largest bound %.2f N m" % (steps, most))
    stop_and_disarm(m)
    return origin


def torque_test(args, sp, m, origin):
    log("TORQUE TEST: the motor pushes the lever the SAME way as the first "
        "move (+). Scale on that side. Each torque is held 6 s: read the "
        "scale then, type it once disabled. A reading far off stops.")
    readings = []
    for tau in sp.hold_torques:
        confirm("Lever end on the scale on the + side, scale zeroed, hands "
                "clear, ready for %.2f N m?" % tau)
        m.vbus_ok()
        here = m.enable()["angle"]
        if abs(here - origin) > sp.angle_limit:
            raise Stop("lever is %.3f rad from start, beyond limit" % (here - origin))
        expected_g = tau / (9.81 * args.lever) * 1000
        log("holding %.2f N m. Expected scale reading %.0f g at %.3f m. "
            "READ THE SCALE NOW." % (tau, expected_g, args.lever))
        ramp, n = LOOP_HZ // 2, 6 * LOOP_HZ
        most = 0.0
        for i in range(n):
            t_i = max(0.0, tau * min(1.0, i / ramp, (n - 1 - i) / ramp))
            asked, motion = torque_bound(sp, m.state, origin, 0.0, 0.0,
                                         sp.hold_kd, t_i)
            most = max(most, abs(asked) + motion)
            s = m.control(origin, 0.0, 0.0, sp.hold_kd, t_i, origin)
            if i % VBUS_EVERY == 0:
                v = m.check_vbus_running()
                if i % 25 == 0:
                    log("cmd torque %+.2f N m, frame asks %+.2f | %s  vbus %.2f V"
                        % (t_i, asked, fmt(s), v))
            time.sleep(1.0 / LOOP_HZ)
        log("hold %.2f N m: largest bound %.2f N m" % (tau, most))
        stop_and_disarm(m)
        if args.real:
            try:
                text = input("Motor is disabled. Scale reading during "
                             "the hold, grams: ").strip()
            except EOFError:
                text = ""
        else:
            # Dry run: pretend reading, off by --fake-scale.
            text = "%.1f" % (expected_g * args.fake_scale)
        log("scale typed %r at %.2f N m commanded" % (text, tau))
        g = check_scale(text, expected_g)
        readings.append((tau, round(g)))
    log("torque test done (N m, g): %s" % readings)
    if not args.real:
        log("dry run check: canTimeout at each enable %s"
            % args.fake_motor.timeout_at_enable)
