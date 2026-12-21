#!/usr/bin/env python3
"""First bench test of one Feetech STS3215 servo (12 V), for my wrists and neck.

Needs:
  Python 3.8+, pyserial (only for a real run; the dry run needs nothing).
  Adapter: Feetech FE-URT-1 USB to serial bus board. The port name it gets
    (/dev/ttyUSB0, /dev/ttyACM0, COM3) is not on any page I read; pass it
    with --port. Bus speed 1,000,000 baud, the factory default.
  Supply: 12 V bench supply into the adapter's servo input, current limit
    set to 2 A on the supply. The servo is rated for 12 V; do not use more.
  Clamping: servo body screwed to a plate or held in a vice. Horn free, with
    nothing in reach of it. Nothing hangs on the horn in this first test.

What it does, in order:
  1. Pings the servo, reads its id, position, voltage, temperature, current.
     Torque is switched off first (address 40 = 0).
  2. Asks at the keyboard before anything can move.
  3. Sets a low torque limit (RAM address 48), a low speed (46) and
     acceleration (41), switches torque on, turns the horn MOVE_DEG away and
     back, reading the state as it goes.
  4. Switches torque off.
It writes no EEPROM address and never unlocks the EEPROM (address 55).

Register map from Waveshare's ST servo memory table:
  https://docs.waveshare.com/Memory_Map_Explanation/ST_Servo_Memory_Map_Explanation
  Two-byte values are little-endian; bit 15 is the sign of position and
  speed, bit 10 the sign of load. Position 0.087 deg/step. Speed 0.732 rpm
  per unit, and a speed of 0 means MAXIMUM speed, so 0 is never sent.
  Current 6.5 mA per unit. Torque limit 0..1000 in 0.1 %.
Packet: FF FF id len instr params checksum, len = params + 2,
  checksum = ~(id + len + instr + params) & 0xFF. Ping 1, read 2, write 3.

Default is a dry run with a pretend servo. A real run needs --real.
"""
import argparse, sys, time

# ---- Hard limits. Low on purpose for a first test. ----
TORQUE_LIMIT = 200   # 20 % of maximum torque, about 0.6 N m of the 2.94 N m listed. Enough for a free horn.
MAX_TORQUE_LIMIT = 300  # refuse anything above 30 % in this program
SPEED = 10           # 7.3 rpm, about 44 deg/s. Never 0: 0 means full speed.
MAX_SPEED = 20       # refuse above 14.6 rpm
ACC = 10             # 87 deg/s^2; 0 would mean maximum acceleration
MOVE_DEG = 15.0      # the move away and back
MAX_MOVE_DEG = 20.0  # refuse any goal further than this from the start
MAX_CURRENT_A = 1.0  # stop if the servo reports more; a free horn should draw far less
MAX_TEMP_C = 60      # stop above this
VOLT_MIN, VOLT_MAX = 10.0, 13.0  # 12 V servo; refuse to run outside this
REPLY_TIMEOUT_S = 0.05
STEP_DEG = 0.087

ADDR_ID, ADDR_TORQUE_EN, ADDR_ACC, ADDR_GOAL = 5, 40, 41, 42
ADDR_SPEED, ADDR_TQ_LIMIT, ADDR_POS = 46, 48, 56
ADDR_LOAD, ADDR_VOLT, ADDR_TEMP, ADDR_CURRENT = 60, 62, 63, 69


class Stop(Exception):
    pass


LOG = None


def log(msg):
    line = "%s %s" % (time.strftime("%H:%M:%S"), msg)
    print(line)
    LOG.write(line + "\n")
    LOG.flush()


def checksum(body):
    return (~sum(body)) & 0xFF


def packet(sid, instr, params):
    body = [sid, len(params) + 2, instr] + list(params)
    return bytes([0xFF, 0xFF] + body + [checksum(body)])


def signed15(v):
    return -(v & 0x7FFF) if v & 0x8000 else v


def enc15(v):
    return (abs(v) & 0x7FFF) | (0x8000 if v < 0 else 0)


class FakeServo:
    """Pretend servo on the same packet format, for dry runs."""
    def __init__(self, sid):
        self.sid, self.mem, self.out = sid, bytearray(80), b""
        self.mem[ADDR_ID] = sid
        self._w2(ADDR_POS, 2048); self._w2(ADDR_GOAL, 2048)
        self.mem[ADDR_VOLT], self.mem[ADDR_TEMP] = 121, 28

    def _w2(self, a, v):
        self.mem[a], self.mem[a + 1] = v & 0xFF, (v >> 8) & 0xFF

    def _r2(self, a):
        return self.mem[a] | (self.mem[a + 1] << 8)

    def write(self, data):
        sid, n, instr = data[2], data[3], data[4]
        params = data[5:5 + n - 2]
        assert data[-1] == checksum(list(data[2:-1])), "bad checksum"
        if sid != self.sid:
            return
        if instr == 3:
            a = params[0]
            self.mem[a:a + len(params) - 1] = bytes(params[1:])
        if self.mem[ADDR_TORQUE_EN] == 1:   # move toward goal, limited per call
            pos, goal = signed15(self._r2(ADDR_POS)), signed15(self._r2(ADDR_GOAL))
            step = max(-40, min(40, goal - pos))
            self._w2(ADDR_POS, enc15(pos + step))
            self._w2(ADDR_CURRENT, 60 if step else 15)
            self._w2(ADDR_LOAD, 120 if step else 30)
        else:
            self._w2(ADDR_CURRENT, 0); self._w2(ADDR_LOAD, 0)
        reply = []
        if instr == 2:
            a, ln = params[0], params[1]
            reply = list(self.mem[a:a + ln])
        body = [self.sid, len(reply) + 2, 0] + reply
        self.out = bytes([0xFF, 0xFF] + body + [checksum(body)])

    def read(self, n):
        d, self.out = self.out[:n], self.out[n:]
        return d

    def reset_input_buffer(self):
        self.out = b""

    def close(self):
        pass


class Bus:
    def __init__(self, port, sid):
        self.port, self.sid = port, sid

    def txrx(self, instr, params):
        self.port.reset_input_buffer()
        self.port.write(packet(self.sid, instr, params))
        head = self.port.read(4)
        if len(head) < 4 or head[0] != 0xFF or head[1] != 0xFF or head[2] != self.sid:
            raise Stop("no or bad reply to instruction %d: %r" % (instr, head))
        rest = self.port.read(head[3])
        if len(rest) < head[3]:
            raise Stop("short reply")
        if rest[-1] != checksum(list(head[2:]) + list(rest[:-1])):
            raise Stop("reply checksum wrong")
        if rest[0] != 0:
            # error byte: bits are not documented on the page I read; stop on any.
            raise Stop("servo error byte 0x%02X" % rest[0])
        return rest[1:-1]

    def ping(self):
        self.txrx(1, [])

    def read(self, addr, n):
        d = self.txrx(2, [addr, n])
        if len(d) != n:
            raise Stop("read %d returned %d bytes" % (addr, len(d)))
        return d

    def read2(self, addr):
        d = self.read(addr, 2)
        return d[0] | (d[1] << 8)

    def write1(self, addr, v):
        self.txrx(3, [addr, v & 0xFF])

    def write2(self, addr, v):
        self.txrx(3, [addr, v & 0xFF, (v >> 8) & 0xFF])


def state(bus):
    pos = signed15(bus.read2(ADDR_POS))
    raw = bus.read2(ADDR_LOAD)
    load = -(raw & 0x3FF) if raw & 0x400 else raw
    volt = bus.read(ADDR_VOLT, 1)[0] / 10.0
    temp = bus.read(ADDR_TEMP, 1)[0]
    cur = bus.read2(ADDR_CURRENT) * 0.0065
    log("  state: pos %d steps (%.1f deg), load %.1f %%, %.1f V, %d C, %.3f A"
        % (pos, pos * STEP_DEG, load / 10.0, volt, temp, cur))
    if cur > MAX_CURRENT_A:
        raise Stop("current %.3f A above %.1f A" % (cur, MAX_CURRENT_A))
    if temp > MAX_TEMP_C:
        raise Stop("temperature %d C above %d C" % (temp, MAX_TEMP_C))
    if not VOLT_MIN <= volt <= VOLT_MAX:
        raise Stop("supply %.1f V outside %.1f..%.1f V" % (volt, VOLT_MIN, VOLT_MAX))
    return pos


def confirm(q, dry):
    if dry:
        log("DRY RUN, answering yes: " + q)
        return
    if input(q + " Type yes: ").strip().lower() != "yes":
        raise Stop("not confirmed at the keyboard")


def goto(bus, start, goal, dry):
    if abs(goal - start) * STEP_DEG > MAX_MOVE_DEG:
        raise Stop("goal %d is more than %.0f deg from start" % (goal, MAX_MOVE_DEG))
    log("COMMAND goal %d steps (%.1f deg)" % (goal, goal * STEP_DEG))
    bus.write2(ADDR_GOAL, enc15(goal))
    t0 = time.time()
    while True:
        pos = state(bus)
        if abs(pos - goal) <= 3:
            return
        # at 44 deg/s a 20 deg move takes under 1 s; 4 s means it is stuck
        if time.time() - t0 > 4.0:
            raise Stop("did not reach goal within 4 s")
        time.sleep(0 if dry else 0.1)


def main():
    global LOG
    ap = argparse.ArgumentParser()
    ap.add_argument("--real", action="store_true", help="use the adapter, not the pretend servo")
    ap.add_argument("--port", default=None)
    ap.add_argument("--id", type=int, default=1)
    a = ap.parse_args()
    dry = not a.real
    assert 0 < TORQUE_LIMIT <= MAX_TORQUE_LIMIT and 0 < SPEED <= MAX_SPEED and ACC > 0
    assert MOVE_DEG <= MAX_MOVE_DEG
    LOG = open("sts3215_test_%s.log" % time.strftime("%Y%m%d_%H%M%S"), "w")
    log("STS3215 bench test, %s, servo id %d" % ("DRY RUN" if dry else "REAL", a.id))
    if dry:
        port = FakeServo(a.id)
    else:
        if not a.port:
            log("STOPPED: a real run needs --port"); return 1
        import serial
        port = serial.Serial(a.port, 1000000, timeout=REPLY_TIMEOUT_S)
    bus = Bus(port, a.id)
    code = 0
    try:
        bus.ping()
        bus.write1(ADDR_TORQUE_EN, 0)   # torque off before anything else
        log("ping ok; torque off; id reads %d" % bus.read(ADDR_ID, 1)[0])
        start = state(bus)
        confirm("Servo clamped, horn free, supply 12 V limited to 2 A?", dry)
        log("SET torque limit %d (%.0f %%), speed %d (%.1f rpm), acc %d"
            % (TORQUE_LIMIT, TORQUE_LIMIT / 10.0, SPEED, SPEED * 0.732, ACC))
        bus.write2(ADDR_TQ_LIMIT, TORQUE_LIMIT)
        bus.write2(ADDR_SPEED, SPEED)
        bus.write1(ADDR_ACC, ACC)
        if bus.read2(ADDR_TQ_LIMIT) != TORQUE_LIMIT or bus.read2(ADDR_SPEED) != SPEED:
            raise Stop("torque limit or speed did not read back")
        bus.write2(ADDR_GOAL, enc15(start))  # goal = where it is, so torque on does not jump
        confirm("Switch torque on and turn %.0f deg and back?" % MOVE_DEG, dry)
        bus.write1(ADDR_TORQUE_EN, 1)
        log("torque ON")
        step = int(round(MOVE_DEG / STEP_DEG))
        goto(bus, start, start + step, dry)
        goto(bus, start, start, dry)
        log("DONE: moved %.1f deg and back" % MOVE_DEG)
    except (Stop, KeyboardInterrupt, Exception) as e:
        log("STOPPED: %s" % (e.__class__.__name__ if isinstance(e, KeyboardInterrupt) else e))
        code = 1
    finally:
        try:
            bus.write1(ADDR_TORQUE_EN, 0)
            log("torque OFF")
        except Exception as e:
            log("could not switch torque off (%s): CUT THE 12 V SUPPLY" % e)
        port.close()
        LOG.close()
    return code


if __name__ == "__main__":
    sys.exit(main())
