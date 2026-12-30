#!/usr/bin/env python3
"""Shared bench code for RobStride motors (RS03 knee, RS06 hip, RS00 arm).
Version 12. Each motor's file holds its numbers in a Spec and calls main().
Same folder: robstride_spec v1, robstride_checks v4, robstride_fake v4
(dry runs), can_adapter v3 (CANable). A mismatch stops the run unsent.
v12: a bad frame met at the clear before a stop (error frame, 11-bit,
short) ends the run once the motor reports mode 0. In v11 it was logged
and the test went on: dry runs with --fake-can error, std and short all
finished. Found in the sandbox.
v11: needs checks v4; holds logged to 0.01 N m.
v10: THE FENCE IS THIS CODE. control() works out the whole operation
mode sum, tau + kp*(angle error) + kd*(speed error), at the last reported
state, adds kp over one loop step at twice the speed limit, and refuses
the frame unsent above the torque limit. 0x7018 and 0x700B are written
and read back, not relied on. Self test: robstride_bound_test.py

ADAPTER, named with --adapter: robstride-at (RobStride USB to CAN, CH340,
/dev/ttyUSB0, DIP 1 OFF, DIP 2 ON, pyserial), slcan or socketcan (CANable,
python-can). WIRING (canable.io): CAN H, CAN L and GND; adapter GND to the
motor supply's minus. TERMINATION: see the motor file's header.

SOURCES: RobStride RS03, RS06, RS00 user manuals: 29-bit frames, 1 Mbps,
bits 28-24 type, 15-8 host id or data, 7-0 motor id. Type 18 writes are
lost at power off. AT framing is from open projects, NOT the maker.
"""
import math
import os
import struct
import sys
import time
import traceback

VERSION = 12
CHECKS_NEEDED = 4
SPEC_NEEDED = 1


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


LOG = None
T0 = time.monotonic()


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

    def stop(self, strict=True):
        # Returns only on mode 0. A bad frame at the clear cannot keep the
        # stop from going out; strict (v12) then ends the run. final_stop
        # is not strict: it is already ending the run.
        met = None
        try:
            self.bus.clear()
        except Stop as e:
            met = e
            log("clear before stop met: %s. Sending the stop anyway." % e)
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
    m.set_timeout(CAN_TIMEOUT_OFF)
    return s


def final_stop(m):
    # Two tries, a Ctrl-C caught too. True if one was.
    interrupted = False
    for attempt in (1, 2):
        try:
            m.stop(strict=False)
            log("motor stopped and disabled (reported mode 0)")
            m.set_timeout(CAN_TIMEOUT_OFF)
            return interrupted
        except BaseException as e:
            interrupted |= isinstance(e, KeyboardInterrupt)
            log("stop try %d not confirmed: %s %s" % (attempt, type(e).__name__, e))
    log("could not confirm stop. " + SWITCH_OFF)
    return interrupted


def test(args, sp, port, rc):
    bus = Bus(port)
    m = None
    cause = None
    log("motor model %s. mode: %s. adapter: %s"
        % (sp.name, "REAL motor on " + args.port if args.real else "DRY RUN, pretend motor",
           args.adapter or "pretend, AT frames"))
    log("limits: torque %.1f N m (whole frame), speed %.2f rad/s, "
        "angle +-%.2f rad, current %.1f A (advisory), "
        "enable at %.0f..%.0f V, stop above %.0f V"
        % (sp.torque_limit, sp.speed_limit, sp.angle_limit, sp.current_limit,
           sp.vbus_enable_min, sp.vbus_enable_max, sp.vbus_stop))
    if not args.lever > 0:
        raise Stop("lever length must be above 0 m")
    try:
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

        # ---- Move test ----
        confirm("Motor clamped, lever free to swing +-%.0f deg, hands clear?"
                % math.degrees(sp.angle_limit))
        m.vbus_ok()
        kp, kd, speed = 5.0, 0.5, 0.2
        if not (kp <= sp.kp_limit and kd <= sp.kd_limit and speed <= sp.speed_limit):
            raise Stop("move test gains or speed above this motor's limits")
        origin = m.enable()["angle"]
        log("enabled at %.4f rad. First move is in the + direction." % origin)
        steps = int(sp.angle_limit / speed * LOOP_HZ)
        path = ([origin] * LOOP_HZ
                + [origin + sp.angle_limit * i / steps for i in range(steps + 1)]
                + [origin + sp.angle_limit] * LOOP_HZ
                + [origin + sp.angle_limit * i / steps for i in range(steps, -1, -1)]
                + [origin] * LOOP_HZ)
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
            time.sleep(1.0 / LOOP_HZ)
        log("move done, error at end %.4f rad, largest bound %.2f N m"
            % (s["angle"] - origin, most))
        stop_and_disarm(m)

        # ---- Torque test ----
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
    except BaseException as e:
        cause = e
        raise
    finally:
        interrupted = False
        try:
            if m is not None:
                interrupted = final_stop(m)
        finally:
            port.close()
        if interrupted:
            if cause is not None and not isinstance(cause, KeyboardInterrupt):
                log("the test was stopping for: %s %s" % (type(cause).__name__, cause))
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
        log(rc.check_versions(args, sp, VERSION))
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
    except KeyboardInterrupt:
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
