#!/usr/bin/env python3
"""First bench test of one RobStride RS03 knee motor.

What it does: find the motor, read its state, enable it, turn it slowly
+0.3 rad and back, hold a small torque against a lever arm on a scale,
then disable it.

NEEDS
- Python 3.8 or newer. For the real motor: pyserial (pip install pyserial).
  The dry run needs nothing beyond the standard library.
- Adapter: RobStride USB to CAN module (CH340 serial chip). It shows up as
  /dev/ttyUSB0 on Linux, /dev/cu.wchusbserial* on macOS. DIP 1 OFF
  (DIP 1 selects the bootloader), DIP 2 ON (120 ohm terminator).
- Supply: 48 V nominal. The motor's page gives 15 to 60 V. Do not use a
  source that can rise near 60 V, including from braking. Current limited
  supply set to 2 A is enough for this test.
- Clamping: motor body bolted to the bench. A rigid lever of known length
  on the output, free to swing +-0.3 rad (about +-17 deg) with nothing in
  the way, for the move test. For the torque test, the lever end rests on
  a kitchen scale. Keep hands clear whenever the motor is enabled.

RUN
  python3 knee_rs03_test.py              dry run, pretend motor (default)
  python3 knee_rs03_test.py --real --port /dev/ttyUSB0 --lever 0.20

SOURCES (protocol)
- RobStride RS03 user manual, CAN 2.0 chapter (github.com/RobStride/
  Product_Information). 1 Mbps, 29-bit ID: bits 28-24 type, 15-8 host id or
  data, 7-0 motor id.
- AT serial framing of the adapter: reverse engineered by two open projects
  (dawnmainak/Robstride_Control_Gui, Robocopmark/daedalus-hil-emulator),
  NOT from the maker. Every reply is checked; anything unexpected stops.
"""
import argparse
import math
import struct
import sys
import time

# ---- HARD LIMITS. Low on purpose for a first test. ----------------------
TORQUE_LIMIT_NM = 3.0    # 5% of the 60 N m on the page; a lever and a scale
                         # can show it, and it will not hurt a hand badly.
SPEED_LIMIT_RAD_S = 0.5  # slow enough to watch and to stop by hand.
ANGLE_LIMIT_RAD = 0.3    # relative to where the motor is at start (~17 deg).
KP_LIMIT = 10.0          # position gain cap (page allows 0..5000).
KD_LIMIT = 2.0           # damping gain cap (page allows 0..100).
REPLY_TIMEOUT_S = 0.1    # a missing reply means stop.
LOOP_HZ = 50

# ---- Protocol constants from the RS03 manual ----------------------------
HOST_ID = 0xFD  # our id on the bus. Chosen by me; the manual's examples use
                # a host id byte but I have not confirmed a required value.
T_GET_ID, T_CONTROL, T_FEEDBACK, T_ENABLE, T_STOP = 0, 1, 2, 3, 4
T_READ, T_WRITE, T_FAULT = 17, 18, 21
P_RUN_MODE, P_LIMIT_TORQUE, P_LIMIT_CUR, P_VBUS = 0x7005, 0x700B, 0x7018, 0x701C
P_MECH_POS = 0x7019
A_MIN, A_MAX = -4 * math.pi, 4 * math.pi
V_MIN, V_MAX = -20.0, 20.0
T_MIN, T_MAX = -60.0, 60.0
KP_MAX, KD_MAX = 5000.0, 100.0
CURRENT_LIMIT_A = 5.0   # page allows 0..43 A; 5 A is plenty for 3 N m here.
                        # The torque-per-amp of the RS03 is not on the pages
                        # I read, so this is a second fence, not the first.

FAULT_NAMES = {16: "undervoltage", 17: "overcurrent", 18: "overtemperature",
               19: "magnetic encoder", 20: "stall/overload", 21: "uncalibrated"}
# The manual lists bit 20 twice; any fault bit at all is treated as stop.


class Stop(Exception):
    pass


LOG = None


def log(msg):
    line = "%8.3f  %s" % (time.monotonic() - T0, msg)
    print(line)
    if LOG:
        LOG.write(line + "\n")
        LOG.flush()


T0 = time.monotonic()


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
    """Speaks the same AT frames. Simple dynamics, a lever on a scale."""

    def __init__(self, motor_id=0x7F):
        self.id = motor_id
        self.angle, self.vel, self.tau = 0.123, 0.0, 0.0
        self.enabled, self.mode = False, 0
        self.out = b""
        self.cmd = (0.123, 0.0, 0.0, 0.0, 0.0)
        self.t = time.monotonic()

    def write(self, b):
        can_id, d = at_decode(b)
        typ, mid = (can_id >> 24) & 0x1F, can_id & 0xFF
        if mid != self.id:
            return  # nobody answers
        self._step()
        if typ == T_GET_ID:
            self._reply((0 << 24) | (self.id << 8) | 0xFE, b"\x11" * 8)
        elif typ == T_ENABLE:
            self.enabled = True
            self._fb()
        elif typ == T_STOP:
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
            val = {P_VBUS: 48.1, P_MECH_POS: self.angle}.get(idx, 0.0)
            self._reply((T_READ << 24) | (self.id << 8) | HOST_ID,
                        d[0:4] + struct.pack("<f", val))
        elif typ == T_WRITE:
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
        mode = 2 if self.enabled else 0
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
        self.out = b""

    def close(self):
        pass


# ---- Bus -----------------------------------------------------------------
class Bus:
    def __init__(self, port):
        self.port = port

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

    def read_param(self, idx):
        self.bus.send(self._cid(T_READ), struct.pack("<HH", idx, 0))
        cid, d = self._expect(T_READ)
        if (cid >> 16) & 0xFF != 0:
            raise Stop("read of 0x%04X refused" % idx)
        if struct.unpack("<H", d[0:2])[0] != idx:
            raise Stop("read reply for wrong index")
        return struct.unpack("<f", d[4:8])[0]

    def write_param(self, idx, value, fmt="<f"):
        payload = struct.pack(fmt, value).ljust(4, b"\x00")
        self.bus.send(self._cid(T_WRITE), struct.pack("<HH", idx, 0) + payload)
        return self.feedback()

    def enable(self):
        self.bus.send(self._cid(T_ENABLE))
        return self.feedback()

    def stop(self):
        self.bus.send(self._cid(T_STOP), b"\x00" * 8)
        return self.feedback()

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
    """Type 0 to every id; the motor id must not be assumed."""
    found = []
    for mid in range(1, 128):
        bus.send((T_GET_ID << 24) | (HOST_ID << 8) | mid)
        r = bus.recv()
        if r is not None:
            cid, d = r
            log("id %d answered: can id 0x%08X data %s" % (mid, cid, d.hex()))
            found.append(mid)
    return found


def run(args):
    if args.real:
        import serial  # pyserial
        port = serial.Serial(args.port, 921600, timeout=0.01)
        # 921600 baud is from open projects, not from the maker.
    else:
        port = FakeMotor()
    bus = Bus(port)
    log("mode: %s" % ("REAL motor on " + args.port if args.real else "DRY RUN, pretend motor"))
    log("limits: torque %.1f N m, speed %.2f rad/s, angle +-%.2f rad, current %.1f A"
        % (TORQUE_LIMIT_NM, SPEED_LIMIT_RAD_S, ANGLE_LIMIT_RAD, CURRENT_LIMIT_A))
    port.reset_input_buffer()
    ids = scan(bus)
    if len(ids) != 1:
        raise Stop("expected exactly one motor, found %s" % ids)
    m = Motor(bus, ids[0])
    try:
        log("bus voltage %.2f V" % m.read_param(P_VBUS))
        log("mechanical position %.4f rad" % m.read_param(P_MECH_POS))
        log("stop (disabled): " + fmt(m.stop()))
        # Set MIT mode and the motor's own limits while disabled. Whether
        # run_mode must be written before control frames is open in the
        # pages I read; writing it costs nothing.
        m.write_param(P_RUN_MODE, 0, "<b")
        m.write_param(P_LIMIT_TORQUE, TORQUE_LIMIT_NM)
        m.write_param(P_LIMIT_CUR, CURRENT_LIMIT_A)
        log("wrote run_mode 0, limit_torque %.1f, limit_cur %.1f" % (TORQUE_LIMIT_NM, CURRENT_LIMIT_A))

        confirm("Motor clamped, lever free to swing +-17 deg, hands clear?")
        origin = m.enable()["angle"]
        log("enabled at %.4f rad" % origin)
        dt = 1.0 / LOOP_HZ
        kp, kd, speed = 5.0, 0.5, 0.2
        steps = int(ANGLE_LIMIT_RAD / speed * LOOP_HZ)
        path = ([origin] * LOOP_HZ
                + [origin + ANGLE_LIMIT_RAD * i / steps for i in range(steps + 1)]
                + [origin + ANGLE_LIMIT_RAD] * LOOP_HZ
                + [origin + ANGLE_LIMIT_RAD * i / steps for i in range(steps, -1, -1)]
                + [origin] * LOOP_HZ)
        for i, target in enumerate(path):
            s = m.control(target, 0.0, kp, kd, 0.0, origin)
            if i % 10 == 0:
                log("cmd %+.4f rad  | " % target + fmt(s))
            time.sleep(dt)
        log("move done, error at end %.4f rad" % (s["angle"] - origin))
        m.stop()
        log("disabled")

        confirm("Lever end now resting on the scale, scale zeroed, hands clear?")
        m.enable()
        for tau in (0.5, 1.0, 2.0):
            log("holding %.1f N m for 3 s. Expected scale reading %.0f g at %.3f m"
                % (tau, tau / (9.81 * args.lever) * 1000, args.lever))
            for i in range(3 * LOOP_HZ):
                s = m.control(origin, 0.0, 0.0, 0.0, tau, origin)
                if i % 25 == 0:
                    log("cmd torque %+.2f N m | " % tau + fmt(s))
                time.sleep(dt)
            if args.real:
                g = input("Scale reading in grams: ").strip()
                log("scale read %s g at %.1f N m commanded" % (g, tau))
        log("torque test done")
    finally:
        try:
            m.stop()
            log("motor stopped and disabled")
        except Exception as e:
            log("could not confirm stop: %s. CUT THE SUPPLY." % e)
        port.close()


def main():
    global LOG
    p = argparse.ArgumentParser()
    p.add_argument("--real", action="store_true", help="talk to the adapter")
    p.add_argument("--port", default="/dev/ttyUSB0")
    p.add_argument("--lever", type=float, default=0.20, help="lever arm, m")
    p.add_argument("--log", default="knee_rs03_test.log")
    args = p.parse_args()
    LOG = open(args.log, "w")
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
