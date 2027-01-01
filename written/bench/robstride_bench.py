#!/usr/bin/env python3
"""Shared bench code for RobStride motors (RS03 knee, RS06 hip, RS00 arm).
Version 14. Each motor's file holds its numbers in a Spec and calls main().
Same folder: robstride_spec v1, robstride_steps v2 (the move and
torque tests), robstride_checks v5, robstride_fake v5
(dry runs), can_adapter v3 (CANable). A mismatch stops the run unsent.
v14 answers the v13 review: (1) the final stop has FINAL_STOP_S in all;
a send or read that hangs is cut there and the log ends with the switch
off line. Our Ctrl-C handler stays until exit. A Ctrl-C that cuts off the
reason still logs it, from the exception it interrupted. (2) After each
reply the frame now in force is bounded at the reported state; past the
limit the stop goes out at once, not a step later. (3) Before a stop, and
before canTimeout is read back after it, the queue is cleared until a
clear comes back clean (up to CLEAR_TRIES), so a burst of error frames
cannot stand in front of the replies. (4) robstride_steps is imported
with the other files, before any port is opened.
v10: THE FENCE IS THIS CODE: control() refuses unsent any frame whose
tau + kp*(angle error) + kd*(speed error) at the last reported state, plus
kp over one step at twice the speed limit, is above the torque limit.
Self test: robstride_bound_test.py
ADAPTER (--adapter): robstride-at (RobStride USB to CAN, /dev/ttyUSB0,
pyserial), slcan or socketcan (CANable, python-can). Wires: CAN H, CAN L,
GND to the supply minus. Termination: see the motor file.
The stop's time limit needs signal.setitimer (Linux, macOS).
SOURCES: RobStride RS03, RS06, RS00 user manuals: 29-bit frames, 1 Mbps,
bits 28-24 type, 15-8 host id or data, 7-0 motor id. AT framing is from
open projects, NOT the maker.
"""
import math
import os
import signal
import struct
import sys
import time
import traceback

VERSION = 14
CHECKS_NEEDED = 5
SPEC_NEEDED = 1
STEPS_NEEDED = 2


try:
    from robstride_spec import Spec, SpecError, VERSION as SPEC_VERSION
except ImportError:
    SPEC_VERSION = None
if SPEC_VERSION != SPEC_NEEDED:
    print("STOPPED: robstride_spec.py version %d is needed beside "
          "robstride_bench.py, found %s. Nothing was sent." % (SPEC_NEEDED, SPEC_VERSION))
    sys.exit(1)


# ---- Shared ----
REPLY_TIMEOUT_S = 0.1    # a missing reply means stop
LOOP_HZ = 50
VBUS_EVERY = 10          # read VBUS every 10 control steps (5 per second)
# CAN timeout 4000 = 0.2 s, armed at enable, 0 before a keyboard wait.
# OPEN: what the motor does when it trips.
CAN_TIMEOUT_COUNTS = 4000
CAN_TIMEOUT_OFF = 0
HOST_ID = 0xFD  # my choice; the manuals require no value.
BITRATE = 1000000        # all three manuals
# Two stop tries with their reads take well under 1 s; 3 s leaves room
# and is still short enough that nobody waits on a hung adapter.
FINAL_STOP_S = 3.0
# A clear ends at its first bad frame; 20 drain a burst.
CLEAR_TRIES = 20
# Wrong torque range: off by 1.67; 30 % + 20 g stops it.
SCALE_TOL = 0.30
SCALE_SLACK_G = 20.0
T_GET_ID, T_CONTROL, T_FEEDBACK, T_ENABLE, T_STOP = 0, 1, 2, 3, 4
T_READ, T_WRITE = 17, 18
P_RUN_MODE, P_LIMIT_TORQUE, P_LIMIT_CUR, P_VBUS = 0x7005, 0x700B, 0x7018, 0x701C
P_MECH_POS, P_CAN_TIMEOUT = 0x7019, 0x7028
MODE_RESET, MODE_RUN = 0, 2
FAULT_NAMES = {16: "undervoltage", 17: "overcurrent", 18: "overtemperature",
               19: "magnetic encoder", 20: "stall/overload", 21: "uncalibrated"}
ADAPTERS = ("robstride-at", "slcan", "socketcan")
FAKE_CAN = ("none", "error", "std", "short")
SWITCH_OFF = "SWITCH OFF THE SUPPLY."


class Stop(Exception):
    pass


class NoReply(Stop):
    pass


class Refused(Stop):
    pass


class StopTimedOut(BaseException):
    # Not an Exception: nothing but final_stop may catch it.
    pass


LOG = None
T0 = time.monotonic()

# Ctrl-C while the final stop is under way is noted, not raised (v13).
STOPPING = [False]
CTRL_C_LATE = [False]
CAUSE_LOGGED = [False]


def on_sigint(signum, frame):
    if STOPPING[0]:
        CTRL_C_LATE[0] = True   # no I/O here: the stop is mid-frame
        return
    STOPPING[0] = True          # a second Ctrl-C cannot cut the stop short
    raise KeyboardInterrupt


def on_alarm(signum, frame):
    raise StopTimedOut()


def log(msg):
    line = "%8.3f  %s" % (time.monotonic() - T0, msg)
    print(line)
    if LOG:
        LOG.write(line + "\n")
        LOG.flush()


def f2u(x, lo, hi):
    x = min(max(x, lo), hi)
    return int(round((x - lo) * 65535.0 / (hi - lo)))


def u2f(u, lo, hi):
    return lo + u * (hi - lo) / 65535.0


def at_encode(can_id, data):
    data = bytes(data).ljust(8, b"\x00")
    return (b"AT" + struct.pack(">I", (can_id << 3) | 0x04) + bytes([8])
            + data + b"\r\n")


def at_decode(frame):
    if len(frame) != 17 or frame[:2] != b"AT" or frame[15:] != b"\r\n":
        raise Stop("bad frame from adapter: %s" % frame.hex())
    raw = struct.unpack(">I", frame[2:6])[0]
    if raw & 0x07 != 0x04:
        raise Stop("frame without extended-id flag: %s" % frame.hex())
    if frame[6] != 8:
        raise Stop("unexpected length byte %d" % frame[6])
    return raw >> 3, frame[7:15]


class Bus:
    def __init__(self, port):
        self.port = port

    def clear(self):
        self.port.reset_input_buffer()

    def send(self, can_id, data=b""):
        self.port.write(at_encode(can_id, data))

    def recv(self):
        buf = b""
        end = time.monotonic() + REPLY_TIMEOUT_S
        while time.monotonic() < end:
            buf += self.port.read(17 - len(buf)) if len(buf) < 17 else b""
            i = buf.find(b"AT")
            if i > 0:
                buf = buf[i:]
            elif i < 0:
                buf = buf[-1:] if buf.endswith(b"A") else b""
            if len(buf) >= 17:
                return at_decode(buf[:17])
        return None


def torque_bound(sp, state, angle, vel, kp, kd, tau):
    # (asked, motion), N m: the mode law at the last state, and kp over one
    # loop step at twice the speed limit. The 1.5 x reply check is behind.
    asked = tau + kp * (angle - state["angle"]) + kd * (vel - state["vel"])
    motion = kp * 2.0 * sp.speed_limit / LOOP_HZ
    return asked, motion


class Motor:
    def __init__(self, bus, mid, sp):
        self.bus, self.id, self.sp = bus, mid, sp
        self.state = None

    def _cid(self, typ):
        return (typ << 24) | (HOST_ID << 8) | self.id

    def _expect(self, typ):
        r = self.bus.recv()
        if r is None:
            raise NoReply("no reply from motor %d (wanted type %d)" % (self.id, typ))
        cid, d = r
        rt = (cid >> 24) & 0x1F
        if rt != typ:
            raise Stop("reply type %d, expected %d" % (rt, typ))
        return cid, d

    def feedback(self):
        sp = self.sp
        cid, d = self._expect(T_FEEDBACK)
        if (cid >> 8) & 0xFF != self.id:
            raise Stop("feedback from id %d, expected %d" % ((cid >> 8) & 0xFF, self.id))
        faults, mode = (cid >> 16) & 0x3F, (cid >> 22) & 0x3
        a, v, t, temp = struct.unpack(">HHHH", d)
        s = dict(angle=u2f(a, -sp.a_max, sp.a_max), vel=u2f(v, -sp.v_max, sp.v_max),
                 tau=u2f(t, -sp.t_max, sp.t_max), temp=temp / 10.0, mode=mode)
        self.state = s
        if faults:
            names = [FAULT_NAMES.get(16 + b, "bit%d" % (16 + b))
                     for b in range(6) if faults >> b & 1]
            raise Stop("motor reports fault: %s" % ", ".join(names))
        return s

    def read_raw(self, idx):
        self.bus.send(self._cid(T_READ), struct.pack("<HH", idx, 0))
        cid, d = self._expect(T_READ)
        if (cid >> 16) & 0xFF != 0:
            raise Refused("read of 0x%04X refused" % idx)
        if struct.unpack("<H", d[0:2])[0] != idx:
            raise Stop("read reply for wrong index")
        return bytes(d[4:8])

    def read_param(self, idx, fmt="<f"):
        raw = self.read_raw(idx)
        return struct.unpack(fmt, raw[:struct.calcsize(fmt)])[0]

    def try_read_raw(self, idx):
        # None only for no reply or a refusal.
        self.bus.clear()
        try:
            raw = self.read_raw(idx)
        except (NoReply, Refused) as e:
            log("read of 0x%04X not answered (%s): unknown" % (idx, e))
            raw = None
        time.sleep(REPLY_TIMEOUT_S)
        self.bus.clear()
        return raw

    def write_param(self, idx, value, fmt="<f"):
        payload = struct.pack(fmt, value).ljust(4, b"\x00")
        self.bus.send(self._cid(T_WRITE), struct.pack("<HH", idx, 0) + payload)
        return self.feedback()

    def set_timeout(self, counts):
        self.write_param(P_CAN_TIMEOUT, counts, "<I")
        got = self.read_param(P_CAN_TIMEOUT, "<I")
        if got != counts:
            raise Stop("CAN timeout reads back %d, wrote %d" % (got, counts))
        log("canTimeout set to %d (%.2f s%s)"
            % (got, got / 20000.0, ", off" if got == 0 else ""))

    def vbus_ok(self):
        v = self.read_param(P_VBUS)
        if not (self.sp.vbus_enable_min <= v <= self.sp.vbus_enable_max):
            raise Stop("bus voltage %.2f V outside %.0f..%.0f V"
                       % (v, self.sp.vbus_enable_min, self.sp.vbus_enable_max))
        return v

    def enable(self):
        # Arm the CAN timeout, then enable at once.
        self.set_timeout(CAN_TIMEOUT_COUNTS)
        self.bus.clear()
        self.bus.send(self._cid(T_ENABLE))
        s = self.feedback()
        if s["mode"] != MODE_RUN:
            raise Stop("after enable the motor reports mode %d, not run (2)" % s["mode"])
        return s

    def clear_all(self):
        # v14: clear until a clear comes back clean. Returns the last bad
        # frame met, or None; raises if the queue never empties.
        met = None
        for _ in range(CLEAR_TRIES):
            try:
                self.bus.clear()
                return met
            except Stop as e:
                met = e
        raise Stop("queue not clear after %d clears, last: %s" % (CLEAR_TRIES, met))

    def stop(self, strict=True):
        # Returns only on mode 0. A bad frame at the clear cannot keep the
        # stop from going out; strict (v12) then ends the run. final_stop
        # is not strict: it is already ending the run.
        try:
            met = self.clear_all()
        except Stop as e:
            met = e
        if met is not None:
            log("clear before stop met: %s. Sending the stop anyway." % met)
        self.bus.send(self._cid(T_STOP), b"\x00" * 8)
        for _ in range(5):   # skip late frames
            s = self.feedback()
            if s["mode"] == MODE_RESET:
                if met is not None and strict:
                    raise Stop("motor reports mode 0, but the clear before the "
                               "stop met: %s. The run ends here." % met)
                return s
        raise Stop("stop sent, motor never reported mode 0")

    def control(self, angle, vel, kp, kd, tau, origin):
        sp = self.sp
        # Refuse, never clip; all checks before sending.
        if abs(angle - origin) > sp.angle_limit + 1e-9:
            raise Stop("refused angle %.3f rad (limit +-%.2f from start)"
                       % (angle - origin, sp.angle_limit))
        if abs(vel) > sp.speed_limit or abs(tau) > sp.torque_limit:
            raise Stop("refused vel %.2f / torque %.2f" % (vel, tau))
        if not (0 <= kp <= sp.kp_limit and 0 <= kd <= sp.kd_limit):
            raise Stop("refused gains kp %.1f kd %.1f" % (kp, kd))
        if self.state is None or self.state["mode"] != MODE_RUN:
            raise Stop("refused frame: no state read since enable")
        asked, motion = torque_bound(sp, self.state, angle, vel, kp, kd, tau)
        if not abs(asked) + motion <= sp.torque_limit:
            raise Stop("refused frame: asks %+.2f N m at the last state (+%.2f "
                       "for motion), limit %.1f N m. Nothing sent."
                       % (asked, motion, sp.torque_limit))
        cid = (T_CONTROL << 24) | (f2u(tau, -sp.t_max, sp.t_max) << 8) | self.id
        d = struct.pack(">HHHH", f2u(angle, -sp.a_max, sp.a_max),
                        f2u(vel, -sp.v_max, sp.v_max),
                        f2u(kp, 0, sp.kp_max), f2u(kd, 0, sp.kd_max))
        self.bus.send(cid, d)
        s = self.feedback()
        if s["mode"] != MODE_RUN:
            raise Stop("motor left run mode (mode %d)" % s["mode"])
        if abs(s["angle"] - origin) > sp.angle_limit + 0.05:
            raise Stop("motor at %.3f rad from start, beyond limit" % (s["angle"] - origin))
        if abs(s["vel"]) > sp.speed_limit * 2:
            raise Stop("motor speed %.2f rad/s, beyond limit" % s["vel"])
        if abs(s["tau"]) > sp.torque_limit * 1.5:
            raise Stop("motor torque %.2f N m, beyond limit" % s["tau"])
        # v14: the frame sent stays in force; bound it at the state now.
        now, _ = torque_bound(sp, s, angle, vel, kp, kd, tau)
        if abs(now) > sp.torque_limit:
            raise Stop("frame in force asks %+.2f N m at the reported state "
                       "(%s), limit %.1f N m. Stopping now." % (now, fmt(s), sp.torque_limit))
        return s

    def check_vbus_running(self):
        v = self.read_param(P_VBUS)
        if v > self.sp.vbus_stop:
            raise Stop("bus voltage %.2f V above %.0f V" % (v, self.sp.vbus_stop))
        return v


def confirm(question):
    try:
        ans = input(question + " Type yes to go on: ").strip().lower()
    except EOFError:   # no keyboard, or input ran out: never go on
        ans = ""
    log("asked: %s -> %r" % (question, ans))
    if ans != "yes":
        raise Stop("not confirmed")


def check_scale(text, expected_g):
    try:
        g = float(text)
    except ValueError:
        raise Stop("scale reading %r is not a number" % text)
    if not math.isfinite(g):
        raise Stop("scale reading %r is not a number" % text)
    allowed = SCALE_TOL * expected_g + SCALE_SLACK_G
    ratio = g / expected_g
    log("scale %.0f g, expected %.0f g, ratio %.2f, allowed +-%.0f g"
        % (g, expected_g, ratio, allowed))
    if abs(g - expected_g) > allowed:
        raise Stop("scale %.0f g is %.2f times the expected %.0f g. Torque "
                   "scaling may be wrong; no higher torque is tried."
                   % (g, ratio, expected_g))
    return g


def fmt(s):
    return ("angle %+.4f rad  vel %+.3f rad/s  torque %+.2f N m  temp %.1f C  mode %d"
            % (s["angle"], s["vel"], s["tau"], s["temp"], s["mode"]))


def scan(bus):
    found = []
    for mid in range(1, 128):
        bus.clear()
        bus.send((T_GET_ID << 24) | (HOST_ID << 8) | mid)
        r = bus.recv()
        if r is None:
            continue
        cid, d = r
        if (cid >> 24) & 0x1F == T_GET_ID and (cid >> 8) & 0xFF == mid:
            log("id %d answered: can id 0x%08X data %s" % (mid, cid, d.hex()))
            found.append(mid)
        else:
            log("ignored stray frame while asking id %d: can id 0x%08X" % (mid, cid))
    return found


def stop_and_disarm(m):
    s = m.stop()
    log("stopped: " + fmt(s))
    time.sleep(REPLY_TIMEOUT_S)   # v14: late replies to the stop, then clear
    m.clear_all()
    m.set_timeout(CAN_TIMEOUT_OFF)
    return s


def _stop_tries(m):
    interrupted = False
    for attempt in (1, 2):
        try:
            m.stop(strict=False)
            log("motor stopped and disabled (reported mode 0)")
            time.sleep(REPLY_TIMEOUT_S)
            m.clear_all()
            m.set_timeout(CAN_TIMEOUT_OFF)
            return interrupted
        except StopTimedOut:
            raise
        except BaseException as e:
            interrupted |= isinstance(e, KeyboardInterrupt)
            log("stop try %d not confirmed: %s %s" % (attempt, type(e).__name__, e))
    log("could not confirm stop. " + SWITCH_OFF)
    return interrupted


def final_stop(m):
    # Two tries inside FINAL_STOP_S. True if a Ctrl-C was caught.
    timer = hasattr(signal, "setitimer")
    if timer:
        old = signal.signal(signal.SIGALRM, on_alarm)
        signal.setitimer(signal.ITIMER_REAL, FINAL_STOP_S)
    else:
        log("no interval timer here: a hung send cannot be cut short")
    try:
        return _stop_tries(m)
    except StopTimedOut:
        log("the final stop did not end within %.0f s: a send or read hung. "
            "Stop not confirmed. %s" % (FINAL_STOP_S, SWITCH_OFF))
        return False
    finally:
        if timer:
            signal.setitimer(signal.ITIMER_REAL, 0)
            signal.signal(signal.SIGALRM, old)


def test(args, sp, port, rc):
    st = args.steps
    bus = Bus(port)
    m = None
    cause = None
    STOPPING[0] = CTRL_C_LATE[0] = CAUSE_LOGGED[0] = False
    # Kept until the program ends (v14), so a late Ctrl-C is only noted.
    signal.signal(signal.SIGINT, on_sigint)
    log("motor model %s. mode: %s. adapter: %s"
        % (sp.name, "REAL motor on " + args.port if args.real else "DRY RUN, pretend motor",
           args.adapter or "pretend, AT frames"))
    log("limits: torque %.1f N m (whole frame), speed %.2f rad/s, "
        "angle +-%.2f rad, current %.1f A (advisory), "
        "enable at %.0f..%.0f V, stop above %.0f V"
        % (sp.torque_limit, sp.speed_limit, sp.angle_limit, sp.current_limit,
           sp.vbus_enable_min, sp.vbus_enable_max, sp.vbus_stop))
    try:
        if not args.lever > 0:
            raise Stop("lever length must be above 0 m")
        ids = scan(bus)
        if len(ids) != 1:
            hint = (" On slcan, wiring, termination, bit rate and no power all "
                    "look like silence. Check them in that order."
                    if not ids and args.adapter == "slcan" else "")
            raise Stop("expected exactly one motor, found %s.%s" % (ids, hint))
        m = Motor(bus, ids[0], sp)
        log("stop (disabled): " + fmt(m.stop()))
        log("bus voltage %.2f V" % m.read_param(P_VBUS))
        log("mechanical position %.4f rad" % m.read_param(P_MECH_POS))
        fence = rc.current_fence(m, sp)
        rc.write_limits(m, sp, fence)
        m.set_timeout(CAN_TIMEOUT_OFF)

        origin = st.move_test(args, sp, m)

        st.torque_test(args, sp, m, origin)
    except BaseException as e:
        cause = e
        STOPPING[0] = True
        raise
    finally:
        STOPPING[0] = True   # from here a Ctrl-C is noted, not raised
        interrupted = False
        try:
            if m is not None:
                interrupted = final_stop(m)
        finally:
            port.close()
        if CTRL_C_LATE[0]:
            log("Ctrl-C came during the final stop; the stop was let finish.")
            interrupted = True
        if interrupted and not isinstance(cause, KeyboardInterrupt):
            if cause is not None:
                log("the test was stopping for: %s %s" % (type(cause).__name__, cause))
                CAUSE_LOGGED[0] = True
            raise KeyboardInterrupt


def log_traceback():
    # File names only: a path can hold the person's account name.
    for fs in traceback.extract_tb(sys.exc_info()[2]):
        log("  File %s, line %d, in %s" % (os.path.basename(fs.filename), fs.lineno, fs.name))


def main(sp, log_prefix):
    import argparse
    global LOG
    p = argparse.ArgumentParser()
    p.add_argument("--real", action="store_true")
    # No default: the wrong framing is garbage on the bus.
    p.add_argument("--adapter", choices=ADAPTERS, default=None)
    p.add_argument("--port", default=None, help="/dev/ttyUSB0, /dev/ttyACM0, can0")
    p.add_argument("--lever", type=float, default=0.20, help="lever arm, m")
    p.add_argument("--log", default=None)
    p.add_argument("--fake-vbus", type=float, default=48.1)
    p.add_argument("--fake-stale", action="store_true")
    p.add_argument("--fake-scale", type=float, default=1.0)
    # Replies at the Spec's two torque constant indexes.
    p.add_argument("--fake-kt", default="0")
    p.add_argument("--fake-kt2", default="none")
    p.add_argument("--fake-can", choices=FAKE_CAN, default="none")
    p.add_argument("--fake-nokeep", action="store_true")
    args = p.parse_args()
    name = args.log or time.strftime(log_prefix + "_%Y%m%d_%H%M%S.log")
    LOG = open(name, "a")
    log("log file %s" % os.path.basename(name))
    started = False
    try:
        # Inside the try: a missing file ends with a STOPPED line.
        import robstride_checks as rc
        if getattr(rc, "VERSION", None) != CHECKS_NEEDED:
            raise Stop("robstride_checks.py is version %s, this code needs %d. "
                       "Nothing was sent." % (getattr(rc, "VERSION", "?"), CHECKS_NEEDED))
        import robstride_steps as st   # v14: before any port is opened
        if getattr(st, "VERSION", None) != STEPS_NEEDED:
            raise Stop("robstride_steps.py is version %s, this code needs %d. "
                       "Nothing was sent." % (getattr(st, "VERSION", "?"), STEPS_NEEDED))
        args.steps = st
        log(rc.check_versions(args, sp, VERSION) + ", steps v%d" % st.VERSION)
        if args.fake_can != "none" and args.adapter not in ("slcan", "socketcan"):
            raise Stop("--fake-can needs --adapter slcan or socketcan; without it "
                       "the fault would never be placed")
        if args.real:
            if args.adapter is None or not args.port:
                raise Stop("--real needs --adapter (%s) and --port. See the header "
                           "of robstride_bench.py." % ", ".join(ADAPTERS))
            rc.adapter_checks(args, BITRATE)
            if args.adapter == "robstride-at":
                import serial  # pyserial
                # 921600 baud is from open projects, not from the maker.
                port = serial.Serial(args.port, 921600, timeout=0.01)
            else:
                from can_adapter import open_port
                port = open_port(args.adapter, args.port)
        else:
            from robstride_fake import FakeMotor   # dry runs only
            kts = [rc.fake_kt(args.fake_kt), rc.fake_kt(args.fake_kt2)]
            args.fake_motor = FakeMotor(sp, vbus=args.fake_vbus, stale=args.fake_stale,
                                        kt=dict(zip(sp.kt_params, kts)),
                                        keep=not args.fake_nokeep)
            port = args.fake_motor
            if args.adapter in ("slcan", "socketcan"):
                from can_adapter import stub_port
                f = None if args.fake_can == "none" else args.fake_can
                port = stub_port(args.fake_motor, f)
        started = True
        test(args, sp, port, rc)
        log("RESULT: finished")
    except Stop as e:
        log("STOPPED: %s" % e)
        sys.exit(1)
    except KeyboardInterrupt as e:
        # v14: a Ctrl-C that cut off a Stop still names it.
        why = e.__context__
        while why is not None and not isinstance(why, Stop):
            why = why.__context__
        if why is not None and not CAUSE_LOGGED[0]:
            log("the test was stopping for: %s %s" % (type(why).__name__, why))
        log("STOPPED: Ctrl-C. If a motor was enabled and no 'motor stopped' "
            "line is above, " + SWITCH_OFF)
        sys.exit(1)
    except ImportError as e:
        # Python's own text here can hold a whole folder path.
        text, path = str(e), getattr(e, "path", None)
        if path:
            text = text.replace(path, os.path.basename(path))
        log("STOPPED: a file or package is missing or too old: %s.%s"
            % (text, "" if started else " Nothing was sent."))
        if started:
            log("If a motor was enabled and no 'motor stopped' line is above, " + SWITCH_OFF)
        sys.exit(1)
    except Exception as e:
        # test()'s finally has already tried to stop a found motor.
        log("STOPPED: unexpected %s: %s" % (type(e).__name__, e))
        log_traceback()
        log("If a motor was enabled and no 'motor stopped' line is above, " + SWITCH_OFF)
        sys.exit(1)
