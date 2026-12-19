#!/usr/bin/env python3
"""First bench test of one RobStride RS03 knee motor. Version 3.

What it does: find the motor, read its state, check the bus voltage, enable
it with the motor's own CAN timeout armed, turn it slowly +0.3 rad and back,
hold three small torques against a lever arm on a scale, disable it.

NEEDS
- Python 3.8 or newer. For the real motor: pyserial (pip install pyserial).
  The dry run needs nothing beyond the standard library.
- Adapter: RobStride USB to CAN module (CH340 serial chip). It shows up as
  /dev/ttyUSB0 on Linux, /dev/cu.wchusbserial* on macOS. DIP 1 OFF
  (DIP 1 selects the bootloader), DIP 2 ON (120 ohm terminator).
- Supply: Mean Well LRS-150-48, fixed 48 V, 3.3 A. It has NO current
  setting, so: put a fuse in the + lead to the motor, use a mains switch you
  can reach from the keyboard, and leave the output trim at its factory
  setting. The RS03 manual gives 24 to 60 V operating. This supply cannot
  absorb current a braking motor pushes back, which is one reason the speed
  limit below is low and the program watches the bus voltage.
- Clamping: motor body bolted to the bench. A rigid lever of known length
  on the output, free to swing +-0.3 rad (about +-17 deg) with nothing in
  the way. Hands clear whenever the motor is enabled.

RUN
  python3 knee_rs03_test.py              dry run, pretend motor (default)
  python3 knee_rs03_test.py --real --port /dev/ttyUSB0 --lever 0.20
  The log is written to knee_rs03_YYYYmmdd_HHMMSS.log. Send it back whole.

SOURCES (protocol)
- RobStride RS03 user manual (github.com/RobStride/Product_Information,
  RS03User Manual261013.pdf). 1 Mbps, 29-bit ID: bits 28-24 type, 15-8 host
  id or data, 7-0 motor id. Parameters: 0x7005 run_mode, 0x700B
  limit_torque, 0x7018 limit_cur, 0x7019 mechPos, 0x701C VBUS, 0x7028
  canTimeout (uint32, 20000 = 1 s, default 0 = off). Type 18 writes are
  lost at power off, so nothing here changes the motor for good.
- AT serial framing of the adapter: reverse engineered by two open projects
  (dawnmainak/Robstride_Control_Gui, Robocopmark/daedalus-hil-emulator),
  NOT from the maker. Every reply is checked; anything unexpected stops.

Version 2 answered the nine points of the first review (see GitHub history).

CHANGES IN VERSION 3 (after Lamport's review of version 2)
- HOLD_KD raised from 0.5 to 2.0 (the cap), so a lever that slips off the
  scale at 2 N m settles near 1 rad/s instead of near 4 rad/s.
- The CAN timeout is written to 0 (off) and read back before every wait at
  the keyboard, and written to 4000 (0.2 s) and read back just before every
  enable. What the motor does if the timeout passes while disabled is
  unknown, so it is never armed while a person is typing.
"""
import argparse
import math
import struct
import sys
import time

# ---- HARD LIMITS. Low on purpose for a first test. ----------------------
TORQUE_LIMIT_NM = 3.0    # 5% of the 60 N m on the page; a lever and a scale
                         # can show it, and it will not hurt a hand badly.
SPEED_LIMIT_RAD_S = 0.5  # slow enough to watch; also keeps braking energy
                         # pushed back into a supply that cannot absorb it small.
ANGLE_LIMIT_RAD = 0.3    # relative to where the motor is at start (~17 deg).
KP_LIMIT = 10.0          # position gain cap (manual allows 0..5000).
KD_LIMIT = 2.0           # damping gain cap (manual allows 0..100).
REPLY_TIMEOUT_S = 0.1    # a missing reply means stop.
LOOP_HZ = 50
HOLD_KD = 2.0            # damping in the torque hold, at the cap. At standstill
                         # it adds nothing; if the lever slips off the scale at
                         # 2 N m it settles near 2/2 = 1 rad/s, and the speed
                         # check (2x 0.5 rad/s) stops it.
# Bus voltage. Manual: 24 to 60 V operating, 48 V rated. The supply is a
# fixed 48 V unit, so a reading far from 48 V means something is wrong.
VBUS_ENABLE_MIN, VBUS_ENABLE_MAX = 42.0, 52.0  # refuse to enable outside this
VBUS_STOP_V = 54.0       # stop during a run above this: rising bus voltage
                         # means energy coming back; 6 V below the 60 V max.
VBUS_EVERY = 10          # read VBUS every 10 control steps (5 per second)
# Motor's own CAN timeout: if no command arrives for this long the motor is
# meant to act on its own. 20000 counts = 1 s (manual). 0.2 s chosen: ten
# control steps at 50 Hz, enough not to trip on a slow laptop, short enough
# to matter. Armed only just before enable, set to 0 before any keyboard wait.
# OPEN: the manual gives the threshold but does not say what the motor does
# when it trips (stop, or hold the last command). To be checked on the bench
# later, with the lever free, never assumed.
CAN_TIMEOUT_COUNTS = 4000
CAN_TIMEOUT_OFF = 0

# ---- Protocol constants from the RS03 manual ----------------------------
HOST_ID = 0xFD  # our id on the bus. Chosen by me; the manual's examples use
                # a host id byte but I have not confirmed a required value.
T_GET_ID, T_CONTROL, T_FEEDBACK, T_ENABLE, T_STOP = 0, 1, 2, 3, 4
T_READ, T_WRITE, T_FAULT = 17, 18, 21
P_RUN_MODE, P_LIMIT_TORQUE, P_LIMIT_CUR, P_VBUS = 0x7005, 0x700B, 0x7018, 0x701C
P_MECH_POS, P_CAN_TIMEOUT = 0x7019, 0x7028
A_MIN, A_MAX = -4 * math.pi, 4 * math.pi
V_MIN, V_MAX = -20.0, 20.0
T_MIN, T_MAX = -60.0, 60.0
KP_MAX, KD_MAX = 5000.0, 100.0
CURRENT_LIMIT_A = 5.0   # manual allows 0..43 A. Manual torque constant is
                        # 2.36 N m/Arms, so 3 N m is about 1.3 A rms; 5 A is
                        # a second fence above that, not the first.
MODE_RESET, MODE_RUN = 0, 2

FAULT_NAMES = {16: "undervoltage", 17: "overcurrent", 18: "overtemperature",
               19: "magnetic encoder", 20: "stall/overload", 21: "uncalibrated"}
# The manual lists bit 20 twice; any fault bit at all is treated as stop.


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


# ---- Scaling (manual: unsigned 16 bit, high byte first) ------------------
def f2u(x, lo, hi):
    x = min(max(x, lo), hi)
    return int(round((x - lo) * 65535.0 / (hi - lo)))


def u2f(u, lo, hi):
    return lo + u * (hi - lo) / 65535.0


# ---- AT framing (reverse engineered, see top) ----------------------------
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


# ---- Pretend motor for the dry run ---------------------------------------
class FakeMotor:
    """Speaks the same AT frames. Simple dynamics, a lever on a scale.
    stale=True leaves an old 'enabled' feedback frame in the input, to test
    that the stop check is not fooled by it. It also records the CAN timeout
    at every enable, so the dry run can check it was armed."""

    def __init__(self, motor_id=0x7F, vbus=48.1, stale=False):
        self.id, self.vbus, self.stale = motor_id, vbus, stale
        self.angle, self.vel, self.tau = 0.123, 0.0, 0.0
        self.enabled = False
        self.out = b""
        self.cmd = (0.123, 0.0, 0.0, 0.0, 0.0)
        self.t = time.monotonic()
        self.timeout = 0
        self.timeout_at_enable = []

    def write(self, b):
        can_id, d = at_decode(b)
        typ, mid = (can_id >> 24) & 0x1F, can_id & 0xFF
        if mid != self.id:
            if typ == T_GET_ID and mid == 5:
                # a stray frame from someone else, to test the scan filter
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
                self._fb()          # late frame from before the stop
            self.enabled = False
            self.cmd = (self.angle, 0, 0, 0, 0)
            self._fb()
        elif typ == T_CONTROL:
            t_ff = u2f((can_id >> 8) & 0xFFFF, T_MIN, T_MAX)
            a, v, kp, kd = struct.unpack(">HHHH", d)
            self.cmd = (u2f(a, A_MIN, A_MAX), u2f(v, V_MIN, V_MAX),
                        u2f(kp, 0, KP_MAX), u2f(kd, 0, KD_MAX), t_ff)
            self._fb()
        elif typ == T_READ:
            idx = struct.unpack("<H", d[0:2])[0]
            if idx == P_CAN_TIMEOUT:
                val = struct.pack("<I", self.timeout)
            else:
                val = struct.pack("<f", {P_VBUS: self.vbus,
                                         P_MECH_POS: self.angle}.get(idx, 0.0))
            self._reply((T_READ << 24) | (self.id << 8) | HOST_ID, d[0:4] + val)
        elif typ == T_WRITE:
            idx = struct.unpack("<H", d[0:2])[0]
            if idx == P_CAN_TIMEOUT:
                self.timeout = struct.unpack("<I", d[4:8])[0]
            self._fb()

    def _step(self):
        now = time.monotonic()
        dt, self.t = min(now - self.t, 0.05), now
        if self.enabled:
            a, v, kp, kd, tff = self.cmd
            self.tau = kp * (a - self.angle) + kd * (v - self.vel) + tff
            if self.angle > 0.35 and self.tau > 0:   # lever resting on scale
                self.vel = 0.0
            else:
                self.vel += (self.tau - 0.5 * self.vel) / 0.05 * dt
                self.vel = max(min(self.vel, 3), -3)
                self.angle += self.vel * dt
        else:
            self.tau, self.vel = 0.0, 0.0

    def _fb(self):
        mode = MODE_RUN if self.enabled else MODE_RESET
        cid = ((T_FEEDBACK << 24) | (mode << 22) | (self.id << 8) | HOST_ID)
        d = struct.pack(">HHHH", f2u(self.angle, A_MIN, A_MAX),
                        f2u(self.vel, V_MIN, V_MAX), f2u(self.tau, T_MIN, T_MAX),
                        305)
        self._reply(cid, d)

    def _reply(self, cid, d):
        self.out += at_encode(cid, d)

    def read(self, n):
        b, self.out = self.out[:n], self.out[n:]
        return b

    def reset_input_buffer(self):
        if self.stale:
            return   # pretend the late frame arrives after the clear
        self.out = b""

    def close(self):
        pass


# ---- Bus -----------------------------------------------------------------
class Bus:
    def __init__(self, port):
        self.port = port

    def clear(self):
        self.port.reset_input_buffer()

    def send(self, can_id, data=b""):
        self.port.write(at_encode(can_id, data))

    def recv(self):
        """One whole frame, resyncing on 'AT'. None on timeout."""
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
    def __init__(self, bus, mid):
        self.bus, self.id = bus, mid
        self.state = None

    def _cid(self, typ, mid_field=HOST_ID):
        return (typ << 24) | (mid_field << 8) | self.id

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
        cid, d = self._expect(T_FEEDBACK)
        if (cid >> 8) & 0xFF != self.id:
            raise Stop("feedback from id %d, expected %d" % ((cid >> 8) & 0xFF, self.id))
        faults = (cid >> 16) & 0x3F
        mode = (cid >> 22) & 0x3
        a, v, t, temp = struct.unpack(">HHHH", d)
        s = dict(angle=u2f(a, A_MIN, A_MAX), vel=u2f(v, V_MIN, V_MAX),
                 tau=u2f(t, T_MIN, T_MAX), temp=temp / 10.0, mode=mode)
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

    def write_param(self, idx, value, fmt="<f"):
        payload = struct.pack(fmt, value).ljust(4, b"\x00")
        self.bus.send(self._cid(T_WRITE), struct.pack("<HH", idx, 0) + payload)
        return self.feedback()

    def set_timeout(self, counts):
        """Write the CAN timeout and read it back; stop if it did not take."""
        self.write_param(P_CAN_TIMEOUT, counts, "<I")
        got = self.read_param(P_CAN_TIMEOUT, "<I")
        if got != counts:
            raise Stop("CAN timeout reads back %d, wrote %d" % (got, counts))
        log("canTimeout set to %d (%.2f s%s)"
            % (got, got / 20000.0, ", off" if got == 0 else ""))

    def vbus_ok(self, lo, hi):
        v = self.read_param(P_VBUS)
        if not (lo <= v <= hi):
            raise Stop("bus voltage %.2f V outside %.0f..%.0f V" % (v, lo, hi))
        return v

    def enable(self):
        """Arm the CAN timeout, then enable at once. Nothing waits between."""
        self.set_timeout(CAN_TIMEOUT_COUNTS)
        self.bus.clear()
        self.bus.send(self._cid(T_ENABLE))
        s = self.feedback()
        if s["mode"] != MODE_RUN:
            raise Stop("after enable the motor reports mode %d, not run (2)" % s["mode"])
        return s

    def stop(self):
        """Disable. True only if a reply reports mode 0 (reset)."""
        self.bus.clear()
        self.bus.send(self._cid(T_STOP), b"\x00" * 8)
        for _ in range(5):   # skip late frames from before the stop
            s = self.feedback()
            if s["mode"] == MODE_RESET:
                return s
        raise Stop("stop sent, but the motor never reported mode 0")

    def control(self, angle, vel, kp, kd, tau, origin):
        # Refuse anything outside the hard limits; never clip silently.
        if abs(angle - origin) > ANGLE_LIMIT_RAD + 1e-9:
            raise Stop("refused angle %.3f rad (limit +-%.2f from start)" % (angle - origin, ANGLE_LIMIT_RAD))
        if abs(vel) > SPEED_LIMIT_RAD_S or abs(tau) > TORQUE_LIMIT_NM:
            raise Stop("refused vel %.2f / torque %.2f" % (vel, tau))
        if not (0 <= kp <= KP_LIMIT and 0 <= kd <= KD_LIMIT):
            raise Stop("refused gains kp %.1f kd %.1f" % (kp, kd))
        cid = (T_CONTROL << 24) | (f2u(tau, T_MIN, T_MAX) << 8) | self.id
        d = struct.pack(">HHHH", f2u(angle, A_MIN, A_MAX), f2u(vel, V_MIN, V_MAX),
                        f2u(kp, 0, KP_MAX), f2u(kd, 0, KD_MAX))
        self.bus.send(cid, d)
        s = self.feedback()
        if s["mode"] != MODE_RUN:
            raise Stop("motor left run mode (mode %d)" % s["mode"])
        # Reported state must stay inside the limits too.
        if abs(s["angle"] - origin) > ANGLE_LIMIT_RAD + 0.05:
            raise Stop("motor at %.3f rad from start, beyond limit" % (s["angle"] - origin))
        if abs(s["vel"]) > SPEED_LIMIT_RAD_S * 2:
            raise Stop("motor speed %.2f rad/s, beyond limit" % s["vel"])
        if abs(s["tau"]) > TORQUE_LIMIT_NM * 1.5:
            raise Stop("motor torque %.2f N m, beyond limit" % s["tau"])
        return s


def confirm(question):
    ans = input(question + " Type yes to go on: ").strip().lower()
    log("asked: %s -> %r" % (question, ans))
    if ans != "yes":
        raise Stop("not confirmed")


def fmt(s):
    return ("angle %+.4f rad  vel %+.3f rad/s  torque %+.2f N m  temp %.1f C  mode %d"
            % (s["angle"], s["vel"], s["tau"], s["temp"], s["mode"]))


def scan(bus):
    """Type 0 to every id; count only a type 0 reply naming that id."""
    found = []
    for mid in range(1, 128):
        bus.clear()
        bus.send((T_GET_ID << 24) | (HOST_ID << 8) | mid)
        r = bus.recv()
        if r is None:
            continue
        cid, d = r
        typ, rid = (cid >> 24) & 0x1F, (cid >> 8) & 0xFF
        if typ == T_GET_ID and rid == mid:
            log("id %d answered: can id 0x%08X data %s" % (mid, cid, d.hex()))
            found.append(mid)
        else:
            log("ignored stray frame while asking id %d: can id 0x%08X" % (mid, cid))
    return found


def loop(m, n, target, kp, kd, tau, origin, label, every=10):
    """Run n control steps at LOOP_HZ, watching bus voltage."""
    s = None
    for i in range(n):
        s = m.control(target(i) if callable(target) else target, 0.0, kp, kd,
                      tau, origin)
        if i % VBUS_EVERY == 0:
            v = m.read_param(P_VBUS)
            if v > VBUS_STOP_V:
                raise Stop("bus voltage %.2f V above %.0f V" % (v, VBUS_STOP_V))
            if i % every == 0:
                log("%s | %s  vbus %.2f V" % (label(i), fmt(s), v))
        time.sleep(1.0 / LOOP_HZ)
    return s


def stop_and_disarm(m):
    """Disable, then switch the CAN timeout off before anyone is asked anything."""
    s = m.stop()
    log("stopped: " + fmt(s))
    m.set_timeout(CAN_TIMEOUT_OFF)
    return s


def run(args):
    if args.real:
        import serial  # pyserial
        port = serial.Serial(args.port, 921600, timeout=0.01)
        # 921600 baud is from open projects, not from the maker.
    else:
        port = FakeMotor(vbus=args.fake_vbus, stale=args.fake_stale)
    bus = Bus(port)
    m = None
    log("mode: %s" % ("REAL motor on " + args.port if args.real else "DRY RUN, pretend motor"))
    log("limits: torque %.1f N m, speed %.2f rad/s, angle +-%.2f rad, current %.1f A, "
        "enable only at %.0f..%.0f V, stop above %.0f V"
        % (TORQUE_LIMIT_NM, SPEED_LIMIT_RAD_S, ANGLE_LIMIT_RAD, CURRENT_LIMIT_A,
           VBUS_ENABLE_MIN, VBUS_ENABLE_MAX, VBUS_STOP_V))
    try:
        ids = scan(bus)
        if len(ids) != 1:
            raise Stop("expected exactly one motor, found %s" % ids)
        m = Motor(bus, ids[0])
        log("stop (disabled): " + fmt(m.stop()))
        log("bus voltage %.2f V" % m.read_param(P_VBUS))
        log("mechanical position %.4f rad" % m.read_param(P_MECH_POS))
        # Set MIT mode and the motor's own limits while disabled. Whether
        # run_mode must be written before control frames is open in the
        # pages I read; writing it costs nothing. CAN timeout off for now.
        m.write_param(P_RUN_MODE, 0, "<b")
        m.write_param(P_LIMIT_TORQUE, TORQUE_LIMIT_NM)
        m.write_param(P_LIMIT_CUR, CURRENT_LIMIT_A)
        log("wrote run_mode 0, limit_torque %.1f N m, limit_cur %.1f A"
            % (TORQUE_LIMIT_NM, CURRENT_LIMIT_A))
        m.set_timeout(CAN_TIMEOUT_OFF)

        # ---- Move test ----
        confirm("Motor clamped, lever free to swing +-17 deg, hands clear?")
        m.vbus_ok(VBUS_ENABLE_MIN, VBUS_ENABLE_MAX)
        origin = m.enable()["angle"]
        log("enabled at %.4f rad. First move is in the + direction." % origin)
        kp, kd, speed = 5.0, 0.5, 0.2
        steps = int(ANGLE_LIMIT_RAD / speed * LOOP_HZ)
        path = ([origin] * LOOP_HZ
                + [origin + ANGLE_LIMIT_RAD * i / steps for i in range(steps + 1)]
                + [origin + ANGLE_LIMIT_RAD] * LOOP_HZ
                + [origin + ANGLE_LIMIT_RAD * i / steps for i in range(steps, -1, -1)]
                + [origin] * LOOP_HZ)
        s = loop(m, len(path), lambda i: path[i], kp, kd, 0.0, origin,
                 lambda i: "cmd %+.4f rad" % path[i])
        log("move done, error at end %.4f rad" % (s["angle"] - origin))
        stop_and_disarm(m)

        # ---- Torque test ----
        log("TORQUE TEST: the motor will push the lever in the SAME direction "
            "as the first move (+). Put the scale on that side of the lever.")
        log("Each torque is held 6 s. Read the scale during the hold and "
            "remember it; you type it after the motor is disabled.")
        readings = []
        for tau in (0.5, 1.0, 2.0):
            confirm("Lever end on the scale on the + side, scale zeroed, hands "
                    "clear, ready for %.1f N m?" % tau)
            m.vbus_ok(VBUS_ENABLE_MIN, VBUS_ENABLE_MAX)
            here = m.enable()["angle"]
            if abs(here - origin) > ANGLE_LIMIT_RAD:
                raise Stop("lever is %.3f rad from start, beyond limit" % (here - origin))
            log("holding %.1f N m. Expected scale reading %.0f g at %.3f m. READ THE SCALE NOW."
                % (tau, tau / (9.81 * args.lever) * 1000, args.lever))
            ramp = LOOP_HZ // 2
            n = 6 * LOOP_HZ
            # Ramp up, hold, ramp down to zero, all with the loop running.
            prof = lambda i: tau * min(1.0, i / ramp, (n - 1 - i) / ramp)
            for i in range(n):
                t_i = max(0.0, prof(i))
                s = m.control(origin, 0.0, 0.0, HOLD_KD, t_i, origin)
                if i % VBUS_EVERY == 0:
                    v = m.read_param(P_VBUS)
                    if v > VBUS_STOP_V:
                        raise Stop("bus voltage %.2f V above %.0f V" % (v, VBUS_STOP_V))
                    if i % 25 == 0:
                        log("cmd torque %+.2f N m | %s  vbus %.2f V" % (t_i, fmt(s), v))
                time.sleep(1.0 / LOOP_HZ)
            stop_and_disarm(m)
            if args.real:
                g = input("Motor is disabled. Scale reading during the hold, grams: ").strip()
            else:
                g = "dry"
            log("scale read %s g at %.1f N m commanded" % (g, tau))
            readings.append((tau, g))
        log("torque test done: %s" % readings)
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


def main():
    global LOG
    p = argparse.ArgumentParser()
    p.add_argument("--real", action="store_true", help="talk to the adapter")
    p.add_argument("--port", default="/dev/ttyUSB0")
    p.add_argument("--lever", type=float, default=0.20, help="lever arm, m")
    p.add_argument("--log", default=None, help="default: by date and time")
    p.add_argument("--fake-vbus", type=float, default=48.1, help="dry run only")
    p.add_argument("--fake-stale", action="store_true", help="dry run only")
    args = p.parse_args()
    name = args.log or time.strftime("knee_rs03_%Y%m%d_%H%M%S.log")
    LOG = open(name, "a")
    log("log file %s" % name)
    try:
        run(args)
        log("RESULT: finished")
    except Stop as e:
        log("STOPPED: %s" % e)
        sys.exit(1)
    except KeyboardInterrupt:
        log("STOPPED: Ctrl-C")
        sys.exit(1)


if __name__ == "__main__":
    main()
