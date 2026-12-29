"""First bench test of one ankle motor: Steadywin GIM8108-8 with GDS68 driver.

NEEDS: Python 3.9+. python-can (pip install python-can) for --listen and --live only.
Adapter: the CANable on my order list, through python-can:
  slcan firmware (as it ships):  --interface slcan --channel /dev/ttyACM0 --bitrate N
  candleLight firmware:          sudo ip link set can0 up type can bitrate N
                                 then --interface socketcan --channel can0 --bitrate N
  (with socketcan the bitrate is set by ip link; --bitrate must match it and is logged)
Bitrate: NO DEFAULT. Run --listen first at 1000000, then at 500000 if nothing is heard.
Bus ends: with power off, a meter across CAN H and CAN L should read about 60 ohm (both
ends terminated). 120 ohm means one end is missing. The GDS68 has a switch for its end.
Supply: 42 to 48 V, current limited, through the power board's cut-off.
Clamp: motor body bolted to the bench; a 0.10 m lever on the output resting on a kitchen
scale for the hold test. Nobody's hands near the lever while enabled.

RUN ORDER:
  1. python3 ankle_gim8108_test.py                 dry run against a pretend driver
  2. ... --listen --interface slcan --channel /dev/ttyACM0 --bitrate 1000000
     Sends NOTHING. Prints every frame heard for 3 s, and the node id of any heartbeat.
  3. ... --live  --interface ... --channel ... --bitrate <the one that heard heartbeats>
     --node <the node id the listen step printed>

Protocol from the GDS68 manual rev2.2 (CAN Simple, ODrive-like): 11-bit id = node_id << 5 | cmd.
  https://download.s21i.co99.net/14180476/0/0/ABUIABA9GAAgzpi6wQYoh9D9CQ.pdf
The maker's download page says the GIM6010-8 manual in its GDS68 zip holds for any motor
on a GDS68: https://steadywin-motor.com/products/document-download
The driver has NO CAN watchdog that I could find, so this program never waits at the
keyboard with torque on, sends IDLE on every exit, and the power board cut-off is the last
line of defence.

v3, v4: timed holds, torque zero before each question, spring off before the lever.
Version 5 (not from a review; the adapter and the bitrate):
 - Version 4 opened the bus at 500 kbit/s with no way to change it. A copy of the GIM6010-8
   manual found today gives the GDS68's CAN bus as 1 Mbps; I could not reopen rev2.2 to see
   what it says. So the bitrate is now a required argument, and a --listen mode that sends
   nothing finds it, and the node id, from the driver's own heartbeats.
 - If the driver sends no heartbeat by itself, --listen hears nothing at either rate. That
   is OPEN: the manual's heartbeat period is not something I have read. Then the live run's
   first frame (clear errors, moves nothing) is the test, with the person watching.
 - Interface limited to slcan or socketcan, the two ways my CANable can show up.
 - The log opens with the program version, Python version, OS name, UTC time and a run id.
 - Size and mass with the driver, from the shop page of the GIM8108-8: 92 mm across, 55 mm
   long, 396 g (378 g without). Model: 375 g, to change.
 - On the robot the ankles may share a bus with the RobStride motors, which use 29-bit ids
   at 1 Mbps. 11-bit and 29-bit frames can share a bus; the bitrate must be the same. On the
   bench this motor is alone on the bus.
"""
import argparse, math, platform, struct, sys, time, uuid

VERSION = 5

# ---- hard limits, low on purpose for a first test ----
MAX_TORQUE_NM = 2.0   # ~9% of the 22 N m peak on the page; enough to read on a scale
MAX_SPEED_RADS = 0.5  # slow enough to watch and stop by hand at the power board
MAX_ANGLE_RAD = 0.3   # small arc from where it starts; lever cannot swing far
MAX_KP = 6.0          # soft spring: 6 N m/rad * 0.3 rad = 1.8 N m, under the torque limit
MAX_KD = 2.0
VBUS_MIN, VBUS_MAX = 42.0, 48.0  # enable only in this band; the manual gave 48 V as the
                                 # board's top (the shop page says 56 V; I keep the lower)
VBUS_STOP = 50.0                 # stop at once above this (regen)
REPLY_TIMEOUT_S = 0.5
STATE_TIMEOUT_S = 1.0  # how long to wait for a heartbeat showing the asked-for state
LISTEN_S = 3.0         # listen step: long enough for many heartbeats if any are sent
BITRATES = (500000, 1000000)  # the two rates named on pages I read; no default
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
# OPEN: how 0x017 is requested and which id the MIT reply uses are not in the manual. I send
# 0x017 as a remote frame (ODrive convention), take the MIT reply on the MIT id only. Neither
# moves the motor: if wrong, the wait times out and the motor is set idle.
# to_uint cuts, so 0.5 N m goes out as about 0.48 N m: inside the scale margin (review).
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
    def __init__(self, arbitration_id, data, is_remote_frame=False, is_extended_id=False,
                 is_error_frame=False):
        self.arbitration_id, self.data, self.is_remote_frame = arbitration_id, bytes(data), is_remote_frame
        self.is_extended_id, self.is_error_frame = is_extended_id, is_error_frame


class PretendBus:
    """Pretend driver on the same tables; it cannot catch a wrong table, only the scale can.
    Faults: error word, slip (turns at t/kd), stuck (no closed loop), silent (no heartbeat
    unless spoken to), noise (an error frame and a 29-bit frame). Counts frames sent to it."""
    def __init__(self, node, vbus=46.0, late=False, error=0, slip=False, stuck=False,
                 silent=False, noise=False):
        self.node, self.vbus, self.late, self.state, self.pos, self.out = node, vbus, late, STATE_IDLE, 1.7, []
        self.error, self.slip, self.stuck, self.silent, self.noise = error, slip, stuck, silent, noise
        self.last_kp, self.sent = None, 0

    def heartbeat(self):
        return Msg((self.node << 5) | CMD_HEARTBEAT, struct.pack("<IBBBB", self.error, self.state, 0, 0, 0))

    def send(self, m):
        self.sent += 1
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
        self.out.append(self.heartbeat())

    def recv(self, timeout=None):
        if self.late:
            self.late = False
            return None
        if self.out:
            return self.out.pop(0)
        if self.noise:
            self.noise = False
            self.out.append(Msg(0x0C00FD01, b"\x00" * 8, is_extended_id=True))
            return Msg(0, b"", is_error_frame=True)
        if not self.silent:  # unprompted heartbeat, as an ODrive-like driver sends by default
            time.sleep(min(timeout or 0.0, 0.01))
            return self.heartbeat()
        time.sleep(min(timeout or 0.0, 0.05))
        return None

    def shutdown(self):
        pass


def listen(bus, log, seconds=LISTEN_S):
    """Sends nothing. Logs every frame heard and returns the set of node ids that sent a
    heartbeat. Heard nothing: wrong bitrate, wiring, termination, or no heartbeat sent."""
    end = time.time() + seconds
    frames, errors, nodes, shown = 0, 0, {}, 0
    while time.time() < end:
        m = bus.recv(timeout=0.1)
        if m is None:
            continue
        if getattr(m, "is_error_frame", False):
            errors += 1
            log("heard: error frame (often a wrong bitrate or a missing bus end)")
            continue
        frames += 1
        ext = getattr(m, "is_extended_id", False)
        if shown < 20:
            log(f"heard: id 0x{m.arbitration_id:0{8 if ext else 3}X} {'29-bit' if ext else '11-bit'} "
                f"data {bytes(m.data).hex(' ')}")
            shown += 1
        if not ext and (m.arbitration_id & 0x1F) == CMD_HEARTBEAT and len(m.data) >= 5:
            node = m.arbitration_id >> 5
            err, state = struct.unpack("<I", bytes(m.data[:4]))[0], m.data[4]
            if node not in nodes:
                log(f"heartbeat from node {node}: axis_error=0x{err:08X} state={state}")
            nodes[node] = nodes.get(node, 0) + 1
    log(f"listen done: {frames} frames, {errors} error frames in {seconds} s; "
        f"heartbeat nodes {sorted(nodes) or 'none'}")
    if not frames:
        log("nothing heard: try the other bitrate, check H/L wiring and the 60 ohm across them. "
            "If the driver sends no heartbeat by itself this stays silent at both rates (OPEN).")
    return set(nodes)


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
        # one late frame is tolerated, two are not. 29-bit frames (RobStride) are ignored.
        end = time.time() + REPLY_TIMEOUT_S * tries
        while time.time() < end:
            m = self.bus.recv(timeout=REPLY_TIMEOUT_S)
            if m is not None and not getattr(m, "is_extended_id", False) \
                    and not getattr(m, "is_error_frame", False) \
                    and m.arbitration_id == (self.node << 5) | cmd \
                    and not getattr(m, "is_remote_frame", False):
                return bytes(m.data)
        raise TimeoutError(f"no reply to cmd 0x{cmd:03X}")

    def wait_state(self, want):
        """Wait for a heartbeat in state `want`; a wrong state fails only when time is up
        (old ones may be queued); any error word stops at once."""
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
        """Spring off, damping only, zero torque: before every keyboard wait while enabled."""
        return self.mit(0.0, 0.0, 0.0, MAX_KD, 0.0)

    def hold(self, t, live):
        """Pure torque with damping for HOLD_S, every reply checked; ends at zero torque."""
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


def ask(prompt, inp, log):
    try:
        a = inp(prompt).strip()
    except EOFError:
        a = ""
    log(f"asked: {prompt.strip()} | answered: {a!r}")  # every answer in the log, real or dry
    return a


def run(bus, node, log, inp=input):
    live = not isinstance(bus, PretendBus)
    m = Ankle(bus, node, log)
    try:
        m.send(CMD_CLEAR_ERR)
        m.wait_state(STATE_IDLE)  # stops if the error word is not zero after the clear
        v = m.vbus()
        if not (VBUS_MIN <= v <= VBUS_MAX):
            raise LimitError(f"bus {v:.1f} V outside enable band {VBUS_MIN}-{VBUS_MAX} V")
        if ask("Enable motor (closed loop)? type yes: ", inp, log) != "yes":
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
            if ask(f"Lever on scale. Hold {t} N m for {HOLD_S} s and read the scale? type yes: ", inp, log) != "yes":
                log("hold refused; stopping"); return False
            m.hold(t, live)
            expect_g = t / LEVER_M / 9.81 * 1000
            s = ask(f"Torque is off. Scale reading during the hold, grams (expected about {expect_g:.0f} g): ", inp, log)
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


def open_bus(a):
    import can  # only for --listen and --live
    if a.interface == "slcan":
        return can.Bus(interface="slcan", channel=a.channel, bitrate=a.bitrate)
    # socketcan: the rate was set by 'ip link'; python-can does not set it here
    return can.Bus(interface="socketcan", channel=a.channel)


def main(argv=None):
    ap = argparse.ArgumentParser()
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--live", action="store_true", help="enable and move the real motor")
    mode.add_argument("--listen", action="store_true", help="real bus, send nothing, print what is heard")
    ap.add_argument("--node", type=int, default=1)
    ap.add_argument("--interface", choices=("slcan", "socketcan"))
    ap.add_argument("--channel", help="/dev/ttyACM0 for slcan, can0 for socketcan")
    ap.add_argument("--bitrate", type=int, choices=BITRATES, help="no default; find it with --listen")
    ap.add_argument("--log", default="ankle_test_log.txt")
    ap.add_argument("--fake", default="", help="dry run: listen (try the listen step), silent, noise, slip, stuck, late, error")
    a = ap.parse_args(argv)
    real = a.live or a.listen
    if real and not (a.interface and a.channel and a.bitrate):
        ap.error("--live and --listen need --interface, --channel and --bitrate")
    if not 0 <= a.node <= 63:
        ap.error("node id must be 0..63 (6 bits of the 11-bit id)")
    f = open(a.log, "a")

    def log(s):
        line = f"{time.strftime('%H:%M:%S')} {s}"
        print(line); f.write(line + "\n"); f.flush()

    log(f"ankle_gim8108_test v{VERSION}, Python {platform.python_version()}, {platform.system()}, "
        f"UTC {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}, run {uuid.uuid4().hex[:8]}")
    mode_name = "LIVE" if a.live else "LISTEN (sends nothing)" if a.listen else "DRY RUN"
    log(f"mode {mode_name}; node {a.node}; interface {a.interface}; channel {a.channel}; bitrate {a.bitrate}")
    if a.live and not LAYOUT_CHECKED:
        log("refusing live run: frame layouts not yet checked against the GDS68 manual"); sys.exit(2)
    if real:
        try:
            bus = open_bus(a)
        except Exception as e:
            log(f"could not open the bus, nothing sent: {e}"); f.close(); sys.exit(1)
    else:
        fk = set(x for x in a.fake.split(",") if x)
        bus = PretendBus(a.node, silent="silent" in fk, noise="noise" in fk, slip="slip" in fk,
                         stuck="stuck" in fk, late="late" in fk, error=0x40 if "error" in fk else 0)
    try:
        if a.listen or (not real and "listen" in a.fake.split(",")):
            nodes = listen(bus, log)
            ok = a.node in nodes
            log(f"node {a.node} {'heard' if ok else 'NOT heard'}")
            if not real:
                log(f"frames sent by this program while listening: {bus.sent}")
        else:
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
