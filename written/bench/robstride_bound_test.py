#!/usr/bin/env python3
"""Self test of the whole-frame torque bound in robstride_bench.py v10.
Version 1. No motor and no adapter: a bus that keeps what it is given and
sends nothing anywhere. Each case says whether control() must refuse, and
a refused frame must not have been sent. Exit 0 only if every case holds.
Shows that the arithmetic and the order (check, then send) are right; it
shows nothing about a real motor.
"""
import sys

from robstride_bench import Spec, Motor, Stop, NoReply, MODE_RUN, MODE_RESET

VERSION = 1

def self_test():
    """The whole-frame bound, with a bus that keeps what it is given and
    sends nothing anywhere. Limits as the hip file: 3 N m, 0.5 rad/s."""
    class KeepBus:
        def __init__(self):
            self.sent = []

        def send(self, cid, d=b""):
            self.sent.append(cid)

        def recv(self):
            return None

        def clear(self):
            pass

    sp = Spec(name="T", a_max=12.57, v_max=50.0, t_max=36.0, kp_max=5000.0,
              kd_max=100.0, current_max=57.0, torque_limit=3.0, speed_limit=0.5,
              angle_limit=0.3, kp_limit=10.0, kd_limit=2.0, hold_kd=2.0,
              current_limit=5.0, hold_torques=(0.5, 1.0, 2.0),
              vbus_enable_min=42.0, vbus_enable_max=52.0, vbus_stop=54.0,
              vbus_rated_max=60.0)
    run = dict(angle=0.0, vel=0.0, tau=0.0, temp=30.0, mode=MODE_RUN)
    # (name, state, angle, vel, kp, kd, tau, refused?)
    cases = [
        ("no state yet", None, 0.0, 0.0, 0.0, 0.0, 0.5, True),
        ("state from a stop (mode 0)", dict(run, mode=MODE_RESET), 0.0, 0.0, 0, 0, 0.5, True),
        ("move, small error", run, 0.05, 0.0, 5.0, 0.5, 0.0, False),
        ("torque 2.9 + kp 10 x 0.05", run, 0.05, 0.0, 10.0, 0.0, 2.9, True),
        ("kp 10 x 0.29 alone", run, 0.29, 0.0, 10.0, 0.0, 0.0, True),
        ("kp 10 x 0.27, 0.2 of motion", run, 0.27, 0.0, 10.0, 0.0, 0.0, False),
        ("hold 2, lever slipping with it at 0.8", dict(run, vel=0.8), 0.0, 0.0, 0, 2.0, 2.0, False),
        ("hold 2, lever pushed back at 0.8", dict(run, vel=-0.8), 0.0, 0.0, 0, 2.0, 2.0, True),
        ("hold -2, pushed back at 0.8", dict(run, vel=0.8), 0.0, 0.0, 0, 2.0, -2.0, True),
        ("hold 3.0 exactly", run, 0.0, 0.0, 0, 2.0, 3.0, False),
        ("nan angle in state", dict(run, angle=float("nan")), 0.0, 0.0, 5.0, 0.0, 0.0, True),
    ]
    bad = 0
    for name, st, a, v, kp, kd, tau, want in cases:
        bus = KeepBus()
        m = Motor(bus, 1, sp)
        m.state = st
        try:
            m.control(a, v, kp, kd, tau, 0.0)
            refused, why = False, ""
        except NoReply:
            refused, why = False, "(sent, then no reply, as this bus gives none)"
        except Stop as e:
            refused, why = True, str(e)
        ok = refused == want and (len(bus.sent) == 0) == refused
        bad += not ok
        print("%s  %-40s refused %-5s sent %d  %s"
              % ("ok  " if ok else "FAIL", name, refused, len(bus.sent), why[:70]))
    print("all checks pass" if not bad else "%d checks FAIL" % bad)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(self_test())
