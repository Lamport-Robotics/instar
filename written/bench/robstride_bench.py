#!/usr/bin/env python3
"""Shared bench code for RobStride motors (RS03 knee, RS06 hip, RS00 arm).
Version 3. Framing, safety checks, pretend motor and log; each motor's own
file holds its scaling and test limits in a Spec and calls main().
v2: scale reading checked; limit checks raise errors, not asserts.
v3: optional soft read of the torque constant (Spec.kt_param). Only a value
within kt_tol of kt_expected lowers the current fence to current_limit_kt_ok.
No reply, refusal, 0, nan or other values keep current_limit, logged.

NEEDS: Python 3.8+; pyserial for a real motor. Adapter: RobStride USB to CAN
(CH340), /dev/ttyUSB0 on Linux. DIP 1 OFF, DIP 2 ON (120 ohm). Supply and
clamping: see the motor's own file.

SOURCES: RobStride RS03, RS06, RS00 user manuals: 29-bit frames, 1 Mbps,
bits 28-24 type, 15-8 host id or data, 7-0 motor id. Type 18 writes are lost
at power off. AT serial framing is from two open projects
(dawnmainak/Robstride_Control_Gui, Robocopmark/daedalus-hil-emulator), NOT
from the maker; every reply is checked and anything unexpected stops.
"""
import math
import struct
import sys
import time


class SpecError(Exception):
    pass


def _need(cond, msg):
    # Not assert: python -O skips asserts.
    if not cond:
        raise SpecError(msg)


class Spec:

    def __init__(self, **kw):
        self.kt_param = None   # no torque constant check unless the Spec asks
        self.__dict__.update(kw)
        _need(0 < self.torque_limit <= self.t_max, "torque limit outside manual range")
        _need(0 < self.speed_limit <= self.v_max, "speed limit outside manual range")
        _need(0 < self.kp_limit <= self.kp_max, "kp limit outside manual range")
        _need(0 < self.kd_limit <= self.kd_max, "kd limit outside manual range")
        _need(0 < self.hold_kd <= self.kd_limit, "hold kd above kd limit")
        _need(0 < self.current_limit <= self.current_max, "current limit outside range")
        _need(self.vbus_enable_max < self.vbus_stop < self.vbus_rated_max,
              "bus voltage limits out of order")
        _need(all(0 < t <= self.torque_limit for t in self.hold_torques),
              "a hold torque is above the torque limit")
        _need(list(self.hold_torques) == sorted(self.hold_torques),
              "hold torques must rise, so a bad scale reading stops before a higher one")
        if self.kt_param:
            _need(self.kt_expected > 0, "kt_expected must be above 0")
            _need(0 < self.kt_tol < 0.5, "kt_tol must be between 0 and 0.5")
            _need(0 < self.current_limit_kt_ok <= self.current_limit,
                  "lowered fence must not be above current_limit")
            _need(self.torque_limit / self.kt_expected < self.current_limit_kt_ok,
                  "lowered fence would block the torque limit")


# ---- Shared, not model-specific -----------------------------------------
REPLY_TIMEOUT_S = 0.1    # a missing reply means stop
LOOP_HZ = 50
VBUS_EVERY = 10          # read VBUS every 10 control steps (5 per second)
# CAN timeout 4000 = 0.2 s, armed just before enable, 0 before any keyboard
# wait. OPEN: what the motor does when it trips; to be seen on the bench.
CAN_TIMEOUT_COUNTS = 4000
CAN_TIMEOUT_OFF = 0
HOST_ID = 0xFD  # chosen by me; no required value found in the manuals.
# A wrong torque range is off by a large factor (60/36 = 1.67); friction and
# a kitchen scale are not. 30 % plus 20 g stops a wrong range.
SCALE_TOL = 0.30
SCALE_SLACK_G = 20.0
T_GET_ID, T_CONTROL, T_FEEDBACK, T_ENABLE, T_STOP = 0, 1, 2, 3, 4
T_READ, T_WRITE = 17, 18
P_RUN_MODE, P_LIMIT_TORQUE, P_LIMIT_CUR, P_VBUS = 0x7005, 0x700B, 0x7018, 0x701C
P_MECH_POS, P_CAN_TIMEOUT = 0x7019, 0x7028
MODE_RESET, MODE_RUN = 0, 2
FAULT_NAMES = {16: "undervoltage", 17: "overcurrent", 18: "overtemperature",
               19: "magnetic encoder", 20: "stall/overload", 21: "uncalibrated"}


class Stop(Exception):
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


class FakeMotor:
    """Pretend motor. stale: late frame after stop. kt None: no reply."""

    def __init__(self, sp, motor_id=0x7F, vbus=48.1, stale=False, kt=0.0):
        self.sp, self.id, self.vbus, self.stale = sp, motor_id, vbus, stale
        self.kt = kt
        self.angle, self.vel, self.tau = 0.123, 0.0, 0.0
        self.enabled = False
        self.out = b""
        self.cmd = (0.123, 0.0, 0.0, 0.0, 0.0)
        self.t = time.monotonic()
        self.timeout = 0
        self.timeout_at_enable = []
        self.limit_cur = None

    def write(self, b):
        sp = self.sp
        can_id, d = at_decode(b)
        typ, mid = (can_id >> 24) & 0x1F, can_id & 0xFF
        if mid != self.id:
            if typ == T_GET_ID and mid == 5:   # stray frame for the scan filter
                self._reply((T_FEEDBACK << 24) | (0x33 << 8) | HOST_ID, b"\0" * 8)
            return
        self._step()
        if typ == T_GET_ID:
            self._reply((T_GET_ID << 24) | (self.id << 8) | 0xFE, b"\x11" * 8)
        elif typ == T_ENABLE:
            self.enabled = True
            self.timeout_at_enable.append(self.timeout)
            self._fb()
        elif typ == T_STOP:
            if self.stale and self.enabled:
                self._fb()
            self.enabled = False
            self.cmd = (self.angle, 0, 0, 0, 0)
            self._fb()
        elif typ == T_CONTROL:
            t_ff = u2f((can_id >> 8) & 0xFFFF, -sp.t_max, sp.t_max)
            a, v, kp, kd = struct.unpack(">HHHH", d)
            self.cmd = (u2f(a, -sp.a_max, sp.a_max), u2f(v, -sp.v_max, sp.v_max),
                        u2f(kp, 0, sp.kp_max), u2f(kd, 0, sp.kd_max), t_ff)
            self._fb()
        elif typ == T_READ:
            idx = struct.unpack("<H", d[0:2])[0]
            if idx == sp.kt_param and self.kt is None:
                return   # a motor that does not answer this read
            if idx == P_CAN_TIMEOUT:
                val = struct.pack("<I", self.timeout)
            else:
                val = struct.pack("<f", {P_VBUS: self.vbus, P_MECH_POS: self.angle,
                                         sp.kt_param: self.kt}.get(idx, 0.0))
            self._reply((T_READ << 24) | (self.id << 8) | HOST_ID, d[0:4] + val)
        elif typ == T_WRITE:
            idx = struct.unpack("<H", d[0:2])[0]
            if idx == P_CAN_TIMEOUT:
                self.timeout = struct.unpack("<I", d[4:8])[0]
            elif idx == P_LIMIT_CUR:
                self.limit_cur = struct.unpack("<f", d[4:8])[0]
            self._fb()

    def _step(self):
        now = time.monotonic()
        dt, self.t = min(now - self.t, 0.05), now
        if self.enabled:
            a, v, kp, kd, tff = self.cmd
            self.tau = kp * (a - self.angle) + kd * (v - self.vel) + tff
            if self.angle > 0.35 and self.tau > 0:   # lever on scale
                self.vel = 0.0
            else:
                self.vel += (self.tau - 0.5 * self.vel) / 0.05 * dt
                self.vel = max(min(self.vel, 3), -3)
                self.angle += self.vel * dt
        else:
            self.tau, self.vel = 0.0, 0.0

    def _fb(self):
        sp = self.sp
        mode = MODE_RUN if self.enabled else MODE_RESET
        cid = (T_FEEDBACK << 24) | (mode << 22) | (self.id << 8) | HOST_ID
        d = struct.pack(">HHHH", f2u(self.angle, -sp.a_max, sp.a_max),
                        f2u(self.vel, -sp.v_max, sp.v_max),
                        f2u(self.tau, -sp.t_max, sp.t_max), 305)
        self._reply(cid, d)

    def _reply(self, cid, d):
        self.out += at_encode(cid, d)

    def read(self, n):
        b, self.out = self.out[:n], self.out[n:]
        return b

    def reset_input_buffer(self):
        if not self.stale:   # stale: the late frame arrives after the clear
            self.out = b""

    def close(self):
        pass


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


class Motor:
    def __init__(self, bus, mid, sp):
        self.bus, self.id, self.sp = bus, mid, sp
        self.state = None

    def _cid(self, typ):
        return (typ << 24) | (HOST_ID << 8) | self.id

    def _expect(self, typ):
        r = self.bus.recv()
        if r is None:
            raise Stop("no reply from motor %d (wanted type %d)" % (self.id, typ))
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

    def read_param(self, idx, fmt="<f"):
        self.bus.send(self._cid(T_READ), struct.pack("<HH", idx, 0))
        cid, d = self._expect(T_READ)
        if (cid >> 16) & 0xFF != 0:
            raise Stop("read of 0x%04X refused" % idx)
        if struct.unpack("<H", d[0:2])[0] != idx:
            raise Stop("read reply for wrong index")
        return struct.unpack(fmt, d[4:4 + struct.calcsize(fmt)])[0]

    def try_read_param(self, idx):
        """Soft read: no reply or refusal gives None. Waits and clears so a
        late answer is not taken for the next reply."""
        self.bus.clear()
        try:
            v = self.read_param(idx)
        except Stop as e:
            log("read of 0x%04X not answered (%s): unknown" % (idx, e))
            v = None
        time.sleep(REPLY_TIMEOUT_S)
        self.bus.clear()
        return v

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

    def stop(self):
        # Returns only if a reply reports mode 0 (reset).
        self.bus.clear()
        self.bus.send(self._cid(T_STOP), b"\x00" * 8)
        for _ in range(5):   # skip late frames
            s = self.feedback()
            if s["mode"] == MODE_RESET:
                return s
        raise Stop("stop sent, but the motor never reported mode 0")

    def control(self, angle, vel, kp, kd, tau, origin):
        sp = self.sp
        # Refuse anything outside the hard limits; never clip.
        if abs(angle - origin) > sp.angle_limit + 1e-9:
            raise Stop("refused angle %.3f rad (limit +-%.2f from start)"
                       % (angle - origin, sp.angle_limit))
        if abs(vel) > sp.speed_limit or abs(tau) > sp.torque_limit:
            raise Stop("refused vel %.2f / torque %.2f" % (vel, tau))
        if not (0 <= kp <= sp.kp_limit and 0 <= kd <= sp.kd_limit):
            raise Stop("refused gains kp %.1f kd %.1f" % (kp, kd))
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


def current_fence(m, sp):
    """Lowered only if the motor's torque constant agrees with the manual."""
    if not sp.kt_param:
        return sp.current_limit
    kt = m.try_read_param(sp.kt_param)
    if kt is None or not math.isfinite(kt) or kt <= 0:
        log("torque constant 0x%04X unknown (%r): current fence stays %.1f A"
            % (sp.kt_param, kt, sp.current_limit))
        return sp.current_limit
    off = kt / sp.kt_expected - 1.0
    if abs(off) <= sp.kt_tol:
        log("torque constant %.4f N m/A agrees with %.2f (%+.0f%%): fence %.1f A"
            % (kt, sp.kt_expected, off * 100, sp.current_limit_kt_ok))
        return sp.current_limit_kt_ok
    log("torque constant %.4f N m/A is %+.0f%% from the manual's %.2f: fence "
        "stays %.1f A. Report this reading before any further test."
        % (kt, off * 100, sp.kt_expected, sp.current_limit))
    return sp.current_limit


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


def test(args, sp, port):
    bus = Bus(port)
    m = None
    log("motor model %s. mode: %s" % (sp.name, "REAL motor on " + args.port
                                     if args.real else "DRY RUN, pretend motor"))
    log("limits: torque %.1f N m, speed %.2f rad/s, angle +-%.2f rad, current %.1f A, "
        "enable only at %.0f..%.0f V, stop above %.0f V"
        % (sp.torque_limit, sp.speed_limit, sp.angle_limit, sp.current_limit,
           sp.vbus_enable_min, sp.vbus_enable_max, sp.vbus_stop))
    if not args.lever > 0:
        raise Stop("lever length must be above 0 m")
    try:
        ids = scan(bus)
        if len(ids) != 1:
            raise Stop("expected exactly one motor, found %s" % ids)
        m = Motor(bus, ids[0], sp)
        log("stop (disabled): " + fmt(m.stop()))
        log("bus voltage %.2f V" % m.read_param(P_VBUS))
        log("mechanical position %.4f rad" % m.read_param(P_MECH_POS))
        fence = current_fence(m, sp)
        # MIT mode and the motor's own limits, while disabled.
        m.write_param(P_RUN_MODE, 0, "<b")
        m.write_param(P_LIMIT_TORQUE, sp.torque_limit)
        m.write_param(P_LIMIT_CUR, fence)
        log("wrote run_mode 0, limit_torque %.1f N m, limit_cur %.1f A"
            % (sp.torque_limit, fence))
        if not args.real:
            log("dry run check: limit_cur the pretend motor holds %r A" % port.limit_cur)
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
        for i in range(len(path)):
            s = m.control(path[i], 0.0, kp, kd, 0.0, origin)
            if i % VBUS_EVERY == 0:
                v = m.check_vbus_running()
                log("cmd %+.4f rad | %s  vbus %.2f V" % (path[i], fmt(s), v))
            time.sleep(1.0 / LOOP_HZ)
        log("move done, error at end %.4f rad" % (s["angle"] - origin))
        stop_and_disarm(m)

        # ---- Torque test ----
        log("TORQUE TEST: the motor pushes the lever the SAME way as the "
            "first move (+). Put the scale on that side.")
        log("Each torque is held 6 s. Read the scale during the hold; type it "
            "after the motor is disabled. A reading far off stops the test.")
        readings = []
        for tau in sp.hold_torques:
            confirm("Lever end on the scale on the + side, scale zeroed, hands "
                    "clear, ready for %.1f N m?" % tau)
            m.vbus_ok()
            here = m.enable()["angle"]
            if abs(here - origin) > sp.angle_limit:
                raise Stop("lever is %.3f rad from start, beyond limit" % (here - origin))
            expected_g = tau / (9.81 * args.lever) * 1000
            log("holding %.1f N m. Expected scale reading %.0f g at %.3f m. "
                "READ THE SCALE NOW." % (tau, expected_g, args.lever))
            ramp, n = LOOP_HZ // 2, 6 * LOOP_HZ
            for i in range(n):
                t_i = max(0.0, tau * min(1.0, i / ramp, (n - 1 - i) / ramp))
                s = m.control(origin, 0.0, 0.0, sp.hold_kd, t_i, origin)
                if i % VBUS_EVERY == 0:
                    v = m.check_vbus_running()
                    if i % 25 == 0:
                        log("cmd torque %+.2f N m | %s  vbus %.2f V" % (t_i, fmt(s), v))
                time.sleep(1.0 / LOOP_HZ)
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
            log("scale typed %r at %.1f N m commanded" % (text, tau))
            g = check_scale(text, expected_g)
            readings.append((tau, round(g)))
        log("torque test done (N m, g): %s" % readings)
        if not args.real:
            log("dry run check: canTimeout at each enable %s" % port.timeout_at_enable)
    finally:
        if m is not None:
            try:
                m.stop()
                log("motor stopped and disabled (reported mode 0)")
                m.set_timeout(CAN_TIMEOUT_OFF)
            except Exception as e:
                log("could not confirm stop: %s. SWITCH OFF THE SUPPLY." % e)
        port.close()


def main(sp, log_prefix):
    import argparse
    global LOG
    p = argparse.ArgumentParser()
    p.add_argument("--real", action="store_true")
    p.add_argument("--port", default="/dev/ttyUSB0")
    p.add_argument("--lever", type=float, default=0.20, help="lever arm, m")
    p.add_argument("--log", default=None)
    p.add_argument("--fake-vbus", type=float, default=48.1)
    p.add_argument("--fake-stale", action="store_true")
    p.add_argument("--fake-scale", type=float, default=1.0)  # dry run
    p.add_argument("--fake-kt", default="0")  # dry run; none = no reply
    args = p.parse_args()
    name = args.log or time.strftime(log_prefix + "_%Y%m%d_%H%M%S.log")
    LOG = open(name, "a")
    log("log file %s" % name)
    try:
        if args.real:
            import serial  # pyserial
            # 921600 baud is from open projects, not from the maker.
            port = serial.Serial(args.port, 921600, timeout=0.01)
        else:
            kt = None if args.fake_kt.lower() == "none" else float(args.fake_kt)
            port = FakeMotor(sp, vbus=args.fake_vbus, stale=args.fake_stale, kt=kt)
        test(args, sp, port)
        log("RESULT: finished")
    except Stop as e:
        log("STOPPED: %s" % e)
        sys.exit(1)
    except KeyboardInterrupt:
        log("STOPPED: Ctrl-C")
        sys.exit(1)
