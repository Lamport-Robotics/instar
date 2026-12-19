"""First bench test of one ankle motor: Steadywin GIM8108-8 with GDS68 driver.

Needs: Python 3.9+, python-can (pip install python-can) for a live run only.
Adapter: a USB to CAN adapter that python-can can open (planned: MKS CANable 2.0 Pro,
slcan or gs_usb). Bus 500 kbit/s, 120 ohm termination at both ends (driver has a switch).
Supply: 42 to 48 V through the RobStride power board. The GDS68 board is rated 15 to 48 V.
Clamp: motor body bolted to the bench; a 0.10 m lever on the output resting on a kitchen
scale for the hold test. Nobody's hands near the lever while enabled.

Default is a DRY RUN against a pretend motor. Live: python ankle_gim8108_test.py --live
Protocol from the GDS68 manual rev2.2 (CAN Simple, ODrive-like): 11-bit id = node_id << 5 | cmd.
  https://download.s21i.co99.net/14180476/0/0/ABUIABA9GAAgzpi6wQYoh9D9CQ.pdf
The driver has NO CAN watchdog that I could find, so this program never waits at the
keyboard with torque on, sends IDLE on every exit, and the power board cut-off is the last
line of defence.

Version 3 (review of version 2):
 - Each hold now lasts HOLD_S seconds while frames go out every FRAME_DT and every reply is
   checked against the arc and the speed limit. Torque is set to zero BEFORE the person is
   asked for the scale reading. Read the scale during the hold, type it after.
 - The heartbeat error word stops the test if it is not zero after the clear, and the first
   frame with gain is only sent after a heartbeat shows closed loop.
Version 4 (review of version 3):
 - After the move, a frame with Kp 0, damping only and zero torque goes out before the first
   hold question, so the position spring is off while a person sets the lever on the scale.
"""
import argparse, math, struct, sys, time

# ---- hard limits, low on purpose for a first test ----
MAX_TORQUE_NM = 2.0   # ~9% of the 22 N m peak on the page; enough to read on a scale
MAX_SPEED_RADS = 0.5  # slow enough to watch and stop by hand at the power board
MAX_ANGLE_RAD = 0.3   # small arc from where it starts; lever cannot swing far
MAX_KP = 6.0          # soft spring: 6 N m/rad * 0.3 rad = 1.8 N m, under the torque limit
MAX_KD = 2.0
VBUS_MIN, VBUS_MAX = 42.0, 48.0  # enable only in this band; board max is 48 V
VBUS_STOP = 50.0                 # stop at once above this (regen)
REPLY_TIMEOUT_S = 0.5
STATE_TIMEOUT_S = 1.0  # how long to wait for a heartbeat showing the asked-for state
LEVER_M = 0.10
HOLDS_NM = [0.5, 1.0, 2.0]
HOLD_S = 3.0          # long enough to read a scale, short enough that a slip cannot run on
FRAME_DT = 0.02       # 50 Hz during holds and moves: at 1 rad/s a slip moves 0.02 rad a frame
SPEED_STOP = MAX_SPEED_RADS + 0.3  # reported speed above this during a hold means a slip

# ---- protocol, checked against the GDS68 manual rev2.2 ----
CMD_HEARTBEAT, CMD_ESTOP, CMD_SET_STATE, CMD_MIT = 0x001, 0x002, 0x007, 0x008
CMD_BUS_VI, CMD_CLEAR_ERR = 0x017, 0x018
STATE_IDLE, STATE_CLOSED_LOOP = 1, 8
# MIT ranges and conversions as the manual gives them (p. 47):
#   pos_int = (pos + 12.5) * 65535 / 25, vel_int = (vel + 65) * 4095 / 130,
#   kp_int = kp * 4095 / 500, kd_int = kd * 4095 / 5, t_int = (t + 50) * 4095 / 100.
P_MAX, V_MAX, KP_MAX, KD_MAX, T_MAX = 12.5, 65.0, 500.0, 5.0, 50.0
# Checked (manual p. 47): the MIT command is pos 16 bit (BYTE0 high, BYTE1 low), vel 12
# (BYTE2, BYTE3 high nibble), kp 12 (BYTE3 low nibble, BYTE4), kd 12 (BYTE5, BYTE6 high
# nibble), torque 12 (BYTE6 low nibble, BYTE7). Over CAN, position, speed and torque are at
# the OUTPUT shaft, not the rotor, so no 8:1 factor is applied here.
# Checked (p. 41): all other payloads are little-endian, floats IEEE 754. Set_Axis_State is
# u32 at byte 0 (p. 46/47). 0x017 is Bus_Voltage float32 at byte 0, Bus_Current float32 at 4.
# MIT reply (p. 47/48): BYTE0 node id, BYTE1-2 pos 16 bit, BYTE3 + BYTE4 high nibble vel 12,
# BYTE4 low nibble + BYTE5 torque 12, same ranges.
# Heartbeat: axis_error u32 at bytes 0-3, axis_state at byte 4 (ODrive layout; bytes 5-7
# differ by firmware and are not decoded).
# OPEN: the manual does not say how 0x017 is requested, nor which CAN id the MIT reply uses.
# I send 0x017 as a remote frame (the ODrive convention) and accept the MIT reply on the
# MIT id only. Neither can move the motor: if they are wrong, the wait times out and the
# program stops and sets the motor idle. A live run then tells me which it is.
# Note: to_uint cuts rather than rounds, so 0.5 N m goes out as about 0.48 N m. The review
# found this well inside the scale margin; left as is.
LAYOUT_CHECKED = True


class LimitError(Exception):
    pass


def check(name, value, lo, hi):
    if math.isnan(value) or not (lo <= value <= hi):
        raise LimitError(f"{name}={value} outside [{lo}, {hi}]")


def to_uint(x, lo, hi, bits):
    x = min(max(x, lo), hi)
    return int((x - lo) * ((1 << bits) - 1) / (hi - lo))


def from_uint(u, lo, hi, bits):
    return u * (hi - lo) / ((1 << bits) - 1) + lo


def pack_mit(p, v, kp, kd, t):
    # p here is absolute; the arc limit is checked on the offset in Ankle.mit
    check("p", p, -P_MAX, P_MAX); check("v", v, -MAX_SPEED_RADS, MAX_SPEED_RADS)
    check("kp", kp, 0, MAX_KP); check("kd", kd, 0, MAX_KD); check("t", t, -MAX_TORQUE_NM, MAX_TORQUE_NM)
    pi, vi = to_uint(p, -P_MAX, P_MAX, 16), to_uint(v, -V_MAX, V_MAX, 12)
    kpi, kdi = to_uint(kp, 0, KP_MAX, 12), to_uint(kd, 0, KD_MAX, 12)
    ti = to_uint(t, -T_MAX, T_MAX, 12)
    return bytes([pi >> 8, pi & 0xFF, vi >> 4, ((vi & 0xF) << 4) | (kpi >> 8), kpi & 0xFF,
                  kdi >> 4, ((kdi & 0xF) << 4) | (ti >> 8), ti & 0xFF])


def unpack_mit_reply(d):
    """Manual p. 47/48: node id, pos 16, vel 12, torque 12, all at the output shaft."""
    pi = (d[1] << 8) | d[2]
    vi = (d[3] << 4) | (d[4] >> 4)
    ti = ((d[4] & 0xF) << 8) | d[5]
    return d[0], from_uint(pi, -P_MAX, P_MAX, 16), from_uint(vi, -V_MAX, V_MAX, 12), \
        from_uint(ti, -T_MAX, T_MAX, 12)


class Msg:
    def __init__(self, arbitration_id, data, is_remote_frame=False):
        self.arbitration_id, self.data, self.is_remote_frame = arbitration_id, bytes(data), is_remote_frame


class PretendBus:
    """A pretend driver: answers heartbeats, bus voltage and MIT frames, scaled by the same
    tables as above. It cannot catch a wrong table; only the scale check on the bench can.
    error: axis_error it reports. slip: in a pure-torque hold the output turns at t/kd.
    stuck: it never reaches closed loop. It also records the last MIT kp it was sent."""
    def __init__(self, node, vbus=46.0, late=False, error=0, slip=False, stuck=False):
        self.node, self.vbus, self.late, self.state, self.pos, self.out = node, vbus, late, STATE_IDLE, 1.7, []
        self.error, self.slip, self.stuck = error, slip, stuck
        self.last_kp = None

    def send(self, m):
        cmd = m.arbitration_id & 0x1F
        if cmd == CMD_SET_STATE:
            s = struct.unpack("<I", m.data[:4])[0]
            if not (self.stuck and s == STATE_CLOSED_LOOP):
                self.state = s
        elif cmd == CMD_ESTOP:
            self.state = STATE_IDLE
        elif cmd == CMD_BUS_VI and m.is_remote_frame:
            self.out.append(Msg(m.arbitration_id, struct.pack("<ff", self.vbus, 0.3)))
        elif cmd == CMD_MIT and self.state == STATE_CLOSED_LOOP:
            d = m.data
            kpi = ((d[3] & 0xF) << 8) | d[4]
            kdi = (d[5] << 4) | (d[6] >> 4)
            ti = ((d[6] & 0xF) << 8) | d[7]
            self.last_kp = from_uint(kpi, 0, KP_MAX, 12)
            vel = 0.0
            if kpi:  # with zero gain the pretend output stays where it is
                self.pos = from_uint((d[0] << 8) | d[1], -P_MAX, P_MAX, 16)
            elif self.slip and kdi:
                t, kd = from_uint(ti, -T_MAX, T_MAX, 12), from_uint(kdi, 0, KD_MAX, 12)
                vel = t / kd
                self.pos += vel * FRAME_DT
            vi = to_uint(vel, -V_MAX, V_MAX, 12)
            pi = to_uint(self.pos, -P_MAX, P_MAX, 16)
            self.out.append(Msg(m.arbitration_id, bytes([self.node, pi >> 8, pi & 0xFF, vi >> 4,
                                                          ((vi & 0xF) << 4) | (ti >> 8), ti & 0xFF])))
        self.out.append(Msg((self.node << 5) | CMD_HEARTBEAT,
                            struct.pack("<IBBBB", self.error, self.state, 0, 0, 0)))

    def recv(self, timeout=None):
        if self.late:
            self.late = False
            return None
        return self.out.pop(0) if self.out else None

    def shutdown(self):
        pass


class Ankle:
    def __init__(self, bus, node, log):
        self.bus, self.node, self.log = bus, node, log
        self.origin = None  # output position at start; targets are offsets from it
        self.closed_loop_seen = False  # set only by a heartbeat that shows closed loop

    def send(self, cmd, data=b"", remote=False):
        aid = (self.node << 5) | cmd
        if isinstance(self.bus, PretendBus):
            self.bus.send(Msg(aid, data, remote))
        else:
            import can
            self.bus.send(can.Message(arbitration_id=aid, data=data, is_extended_id=False,
                                      is_remote_frame=remote, dlc=8 if remote else len(data)))

    def wait(self, cmd, tries=2):
        # one late frame is tolerated, two are not
        end = time.time() + REPLY_TIMEOUT_S * tries
        while time.time() < end:
            m = self.bus.recv(timeout=REPLY_TIMEOUT_S)
            if m is not None and m.arbitration_id == (self.node << 5) | cmd \
                    and not getattr(m, "is_remote_frame", False):
                return bytes(m.data)
        raise TimeoutError(f"no reply to cmd 0x{cmd:03X}")

    def wait_state(self, want):
        """Read heartbeats until one shows state `want` with no error. Older heartbeats may
        still be queued, so a wrong state is only a failure once the time is up. Any error
        word that is not zero stops the test at once."""
        end = time.time() + STATE_TIMEOUT_S
        while time.time() < end:
            try:
                d = self.wait(CMD_HEARTBEAT, tries=1)
            except TimeoutError:
                continue
            err, state = struct.unpack("<I", d[:4])[0], d[4]
            self.log(f"heartbeat: axis_error=0x{err:08X} state={state}")
            if err != 0:
                raise LimitError(f"driver reports axis_error 0x{err:08X}")
            if state == want:
                return
        raise LimitError(f"no heartbeat showing state {want} within {STATE_TIMEOUT_S} s")

    def vbus(self):
        self.send(CMD_BUS_VI, remote=True)  # request method not in the manual; see OPEN above
        v, i = struct.unpack("<ff", self.wait(CMD_BUS_VI)[:8])
        self.log(f"bus: {v:.2f} V, {i:.2f} A")
        if v > VBUS_STOP:
            raise LimitError(f"bus {v:.1f} V above {VBUS_STOP} V")
        return v

    def set_state(self, s):
        self.log(f"command: set axis state {s}")
        self.send(CMD_SET_STATE, struct.pack("<I", s))

    def mit(self, p, v, kp, kd, t, quiet=False):
        # p is an offset from the origin; with no origin yet only a zero-gain frame is allowed
        if (kp != 0 or kd != 0 or t != 0) and (self.origin is None or not self.closed_loop_seen):
            raise LimitError("no origin or no closed loop seen yet; refusing a frame with gain or torque")
        check("p", p, -MAX_ANGLE_RAD, MAX_ANGLE_RAD)
        base = self.origin if self.origin is not None else 0.0
        if not quiet:
            self.log(f"command: MIT offset={p:+.3f} rad (abs {base + p:+.3f}) v={v:+.2f} rad/s "
                     f"kp={kp} kd={kd} t={t:+.2f} N m")
        self.send(CMD_MIT, pack_mit(base + p, v, kp, kd, t))
        d = self.wait(CMD_MIT)
        node, rp, rv, rt = unpack_mit_reply(d)
        if node != self.node:
            raise LimitError(f"MIT reply from node {node}, expected {self.node}")
        if not quiet:
            self.log(f"report: pos={rp:+.3f} rad vel={rv:+.2f} rad/s torque={rt:+.2f} N m (output side)")
        if self.origin is not None and abs(rp - self.origin) > MAX_ANGLE_RAD:
            raise LimitError(f"reported position {rp - self.origin:+.3f} rad from origin, beyond the arc")
        return rp, rv, rt

    def soft(self):
        """Position spring off, damping only, zero torque. Sent before every keyboard wait
        while enabled, so nothing pushes while a person handles the lever."""
        return self.mit(0.0, 0.0, 0.0, MAX_KD, 0.0)

    def hold(self, t, live):
        """Pure torque with damping for HOLD_S, a frame every FRAME_DT, each reply checked
        against the arc and the speed limit. Ends by commanding zero torque."""
        self.log(f"hold {t} N m for {HOLD_S} s: read the scale now")
        n = int(HOLD_S / FRAME_DT)
        peak = 0.0
        try:
            for k in range(n):
                rp, rv, rt = self.mit(0.0, 0.0, 0.0, MAX_KD, t, quiet=k not in (0, n - 1))
                peak = max(peak, abs(rv))
                if abs(rv) > SPEED_STOP:
                    raise LimitError(f"speed {rv:+.2f} rad/s during hold: lever slipped?")
                if live:
                    time.sleep(FRAME_DT)
        finally:
            try:
                self.soft()
            except Exception as e:
                self.log(f"zero-torque frame failed: {e}")
        self.log(f"hold {t} N m done, {n} frames, peak reported speed {peak:.2f} rad/s; torque now 0")

    def idle(self):
        for _ in range(3):  # no watchdog, so say it more than once
            try:
                self.set_state(STATE_IDLE)
                self.send(CMD_ESTOP)
            except Exception as e:
                self.log(f"idle send failed: {e}")


def ask(prompt, inp):
    try:
        return inp(prompt).strip()
    except EOFError:
        return ""


def run(bus, node, log, inp=input):
    live = not isinstance(bus, PretendBus)
    m = Ankle(bus, node, log)
    try:
        m.send(CMD_CLEAR_ERR)
        m.wait_state(STATE_IDLE)  # stops if the error word is not zero after the clear
        v = m.vbus()
        if not (VBUS_MIN <= v <= VBUS_MAX):
            raise LimitError(f"bus {v:.1f} V outside enable band {VBUS_MIN}-{VBUS_MAX} V")
        if ask("Enable motor (closed loop)? type yes: ", inp) != "yes":
            log("not enabled; stopping"); return False
        m.set_state(STATE_CLOSED_LOOP)
        m.wait_state(STATE_CLOSED_LOOP)
        m.closed_loop_seen = True
        # First command: zero gains, zero torque. It moves nothing and reads where the output
        # is. Position is multi-turn at the output and need not be 0 at power-up; a spring
        # towards 0 from 2 rad would push 6 x 2 = 12 N m. So every target is p0 + offset.
        m.origin = None
        p0, _, _ = m.mit(0.0, 0.0, 0.0, 0.0, 0.0)
        if abs(p0) > P_MAX - 1.0:
            raise LimitError(f"start position {p0:+.2f} rad too near the encoding range")
        m.origin = p0
        log(f"origin set at {p0:+.3f} rad")
        m.mit(0.0, 0.0, MAX_KP, MAX_KD, 0.0)
        # slow move out to +0.2 rad and back, steps at MAX_SPEED
        step = MAX_SPEED_RADS * FRAME_DT
        target = 0.2
        for sgn in (1, -1):
            n = int(target / step)
            for k in range(1, n + 1):
                p = step * k if sgn > 0 else target - step * k
                m.mit(round(p, 4), 0.0, MAX_KP, MAX_KD, 0.0)
                if live:
                    time.sleep(FRAME_DT)
            m.vbus()
        # Review of version 3: the spring must be off before a person sets the lever down.
        m.soft()
        log("position spring off (Kp 0, damping only, 0 N m) before the first hold question")
        # holds against the lever on the scale; position gain off, pure torque, timed
        for t in HOLDS_NM:
            if ask(f"Lever on scale. Hold {t} N m for {HOLD_S} s and read the scale? type yes: ", inp) != "yes":
                log("hold refused; stopping"); return False
            m.hold(t, live)
            expect_g = t / LEVER_M / 9.81 * 1000
            s = ask(f"Torque is off. Scale reading during the hold, grams (expected about {expect_g:.0f} g): ", inp)
            try:
                g = float(s)
            except ValueError:
                raise LimitError(f"scale reading {s!r} is not a number")
            if math.isnan(g):
                raise LimitError("scale reading is not a number")
            log(f"hold {t} N m: scale {g:.0f} g, expected {expect_g:.0f} g")
            if abs(g - expect_g) > 0.3 * expect_g + 20:
                raise LimitError("scale off by more than 30% + 20 g; torque scaling suspect")
            m.vbus()
        log("test complete")
        return True
    finally:
        m.idle()
        log("motor set idle")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--node", type=int, default=1)
    ap.add_argument("--channel", default="/dev/ttyACM0")
    ap.add_argument("--interface", default="slcan")
    ap.add_argument("--log", default="ankle_test_log.txt")
    a = ap.parse_args()
    f = open(a.log, "a")

    def log(s):
        line = f"{time.strftime('%H:%M:%S')} {s}"
        print(line); f.write(line + "\n"); f.flush()

    if a.live:
        if not LAYOUT_CHECKED:
            log("refusing live run: frame layouts not yet checked against the GDS68 manual"); sys.exit(2)
        import can
        bus = can.Bus(interface=a.interface, channel=a.channel, bitrate=500000)
    else:
        log("DRY RUN against a pretend motor")
        bus = PretendBus(a.node)
    try:
        ok = run(bus, a.node, log)
    except KeyboardInterrupt:
        log("Ctrl-C: stopped"); ok = False
    except Exception as e:
        log(f"stopped on error: {e}"); ok = False
    finally:
        bus.shutdown(); f.close()
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
