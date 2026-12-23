#!/usr/bin/env python3
"""First bench test of one Feetech SCS0009 servo, the servo for my fingers.
Version 2. Adds a torque cap: address 16 (maximum torque) written to 50 %
while the lock flag (48) stays at 1, so the cap is not saved and is gone
at the next power-on. Why 50 %: in my body six of these share one 6 V
regulator (Pololu D36V50F6, 5.5 A) and I hold each hand to 3 A, 0.5 A a
servo, half the 1.0 A stall current. That current scales with this cap is
my assumption, not on any page; the bench supply's ammeter checks it.

Needs:
  Python 3.8+, pyserial (only for a real run; the dry run needs nothing).
  Adapter: Feetech FE-URT-1 USB to serial bus board. Its port name
    (/dev/ttyUSB0, /dev/ttyACM0, COM3) is not on any page I read; pass it
    with --port. Whether it echoes what is sent is not on any page I read;
    an echo would show up as "no or bad reply" and stop the run.
    Bus speed 1,000,000 baud (SCS0009 datasheet).
  Supply: 6 V bench supply into the adapter's servo input, current limit
    set to 1.5 A. (In the body the 6 V comes from the Pololu regulator fed
    from the 12 V rail; on the bench a bench supply is simpler and has a
    current limit and an ammeter.) The datasheet gives a stall current of
    1.0 A and over-voltage protection above 9 V. This program refuses to
    run outside 4.5 to 8.4 V.
  Clamping: servo body screwed or glued to a plate, or held in a vice
    with soft jaws (the case is small plastic). Horn free, no finger or
    tendon attached in this first test.

What it does, in order:
  1. Pings the servo and switches torque off (address 40 = 0).
  2. Reads address 2 (byte order) and stops unless it is 1, big-endian.
  3. Reads and logs id, angle limits (9, 11), max torque (16), and the
     overload settings: holding torque (37), protection time (38),
     threshold (39). Stops if 39 is above 80 %, the table's default.
  4. Reads the lock flag (48) and stops unless it is 1. With 1, values
     written to EEPROM addresses are not saved after power-off (SC table).
  5. Reads position, load, voltage, temperature.
  6. First question at the keyboard.
  7. Writes max torque (16) = TORQUE_CAP, reads it back.
     Writes time (44) and speed (46) in RAM, reads both back.
  8. Second question, BEFORE the goal is written, because a goal write may
     switch torque on by itself (suspected for the STS family, not shown).
  9. Goal = present position, reads 40 back and logs it, torque on.
 10. Turns MOVE_STEPS toward the middle (511) and back, reading state.
 11. Switches torque off.
It writes only addresses 16, 40, 42, 44 and 46. It never writes 48, so
the write to 16 is never saved. The SC table says 16 is "assigned to
address 48 torque limit at power-on", and 48 is also the lock flag; that
line is unclear to me. Whether a write to 16 with the lock on takes effect
at once is not stated; the read-back shows it is held, and the ammeter on
a stalled horn in a later test will show whether it bites.

Register map: Waveshare's SC servo memory table
  https://docs.waveshare.com/Memory_Map_Explanation/SC_Servo_Memory_Map_Explanation
  Two-byte values are big-endian (high byte first), address 2 = 1 says so.
  Position 0..1023, 300 deg, 0.293 deg/step, middle 511 (SCS0009
  datasheet, Switch Science copy). Speed (46) in steps/s, 0..1000. Time
  (44) in ms, used when speed is 0. Load (60) 0.1 %, bit 10 = direction.
  Max torque (16) 0.1 %, 0..1000, default 1000. Lock (48) default 1.
  Voltage (62) 0.1 V. Temperature (63) C. There is no current register.
Datasheet:
  https://pages.switch-science.com/comparison/files/feetech/serial-scs/SCS0009_datasheet.pdf
Packet: FF FF id len instr params checksum, len = params + 2,
  checksum = ~(id + len + instr + params) & 0xFF. Ping 1, read 2, write 3.
  The SC table gives the same packet as the ST family.
Status byte: the bit names below are from section 2.1 of the ST table. I
  have not seen them confirmed for the SC family, so the log also prints
  the raw byte. The program stops on any bit.

Since there is no current reading, load (60) is the guard: a free horn
should show little load, so above MAX_LOAD_PCT the program stops.

Default is a dry run with a pretend servo. A real run needs --real.
"""
import argparse, sys, time

# ---- Hard limits. Low on purpose for a first test. ----
SPEED = 100             # steps/s, about 29 deg/s. Never 0: 0 hands control to the time at 44.
MAX_SPEED = 200         # refuse anything faster in this program
TIME_MS = 500           # written to 44 as well. If the servo used time instead of speed,
                        # 30 steps in 0.5 s is still only about 18 deg/s.
MOVE_STEPS = 30         # about 9 deg away and back
MAX_MOVE_STEPS = 40     # refuse any goal further than this from the start
SOFT_MIN, SOFT_MAX = 20, 1003  # factory angle limits (9, 11); also clipped to what the servo reports
TORQUE_CAP = 500        # 0.1 % units: 50 %. 3 A a hand / 6 servos = 0.5 A of 1.0 A stall.
MAX_TORQUE_CAP = 500    # refuse a higher cap in this program
MAX_LOAD_PCT = 50.0     # stop above this; a free horn should need far less
MAX_TEMP_C = 60         # stop above this; datasheet protection trips at 70 C
VOLT_MIN, VOLT_MAX = 4.5, 8.4  # 6 V rail; datasheet protects under 4 V and over 9 V
MAX_OVERLOAD_PCT = 80   # address 39 above this means someone changed it; stop
REPLY_TIMEOUT_S = 0.05
STEP_DEG = 300.0 / 1024

ADDR_END, ADDR_ID, ADDR_MINANG, ADDR_MAXANG, ADDR_MAXTQ = 2, 5, 9, 11, 16
ADDR_HOLD, ADDR_PROT_T, ADDR_OVERLOAD = 37, 38, 39
ADDR_TORQUE_EN, ADDR_GOAL, ADDR_TIME, ADDR_SPEED, ADDR_LOCK = 40, 42, 44, 46, 48
ADDR_POS, ADDR_LOAD, ADDR_VOLT, ADDR_TEMP = 56, 60, 62, 63
WRITABLE = {ADDR_MAXTQ, ADDR_TORQUE_EN, ADDR_GOAL, ADDR_TIME, ADDR_SPEED}  # never 48
STATUS_BITS = {1: "voltage", 2: "angle sensor", 4: "temperature", 8: "current", 32: "overload"}


class Stop(Exception):
    pass


LOG = None


def log(msg):
    line = "%s %s" % (time.strftime("%H:%M:%S"), msg)
    print(line)
    if LOG:
        LOG.write(line + "\n"); LOG.flush()


def checksum(body):
    return (~sum(body)) & 0xFF


def packet(sid, instr, params):
    body = [sid, len(params) + 2, instr] + list(params)
    return bytes([0xFF, 0xFF] + body + [checksum(body)])


def status_names(b):
    names = [n for bit, n in STATUS_BITS.items() if b & bit]
    other = b & ~sum(STATUS_BITS)
    if other:
        names.append("other bits 0x%02X" % other)
    return ", ".join(names)


class FakeServo:
    """Pretend SCS servo, big-endian, for dry runs.
    goal_enables: a goal write switches torque on by itself."""
    def __init__(self, sid, start=511, goal_enables=True, end=1, overload=80, lock=1):
        self.sid, self.mem, self.out = sid, bytearray(70), b""
        self.goal_enables = goal_enables
        self.mem[ADDR_END], self.mem[ADDR_ID] = end, sid
        self._w2(ADDR_MINANG, 20); self._w2(ADDR_MAXANG, 1003); self._w2(ADDR_MAXTQ, 1000)
        self.mem[ADDR_HOLD], self.mem[ADDR_PROT_T], self.mem[ADDR_OVERLOAD] = 20, 200, overload
        self.mem[ADDR_LOCK] = lock
        self._w2(ADDR_POS, start); self._w2(ADDR_GOAL, start)
        self.mem[ADDR_VOLT], self.mem[ADDR_TEMP] = 60, 27
        self.t = time.time()

    def _w2(self, a, v):
        self.mem[a], self.mem[a + 1] = (v >> 8) & 0xFF, v & 0xFF

    def _r2(self, a):
        return (self.mem[a] << 8) | self.mem[a + 1]

    def write(self, data):
        sid, n, instr = data[2], data[3], data[4]
        params = data[5:5 + n - 2]
        assert data[-1] == checksum(list(data[2:-1])), "bad checksum"
        if sid != self.sid:
            return
        dt, self.t = time.time() - self.t, time.time()
        if instr == 3:
            a = params[0]
            assert a in WRITABLE, "pretend servo: write to %d" % a
            self.mem[a:a + len(params) - 1] = bytes(params[1:])
            if a == ADDR_GOAL and self.goal_enables:
                self.mem[ADDR_TORQUE_EN] = 1
        if self.mem[ADDR_TORQUE_EN] == 1:
            sps = self._r2(ADDR_SPEED)
            pos, goal = self._r2(ADDR_POS), self._r2(ADDR_GOAL)
            goal = max(self._r2(ADDR_MINANG), min(self._r2(ADDR_MAXANG), goal))
            lim = max(1, int(sps * max(dt, 0.02)))
            step = max(-lim, min(lim, goal - pos))
            self._w2(ADDR_POS, pos + step)
            ld = 80 if step else 20
            self._w2(ADDR_LOAD, (ld | 0x400) if step < 0 else ld)
        else:
            self._w2(ADDR_LOAD, 0)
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
            raise Stop("servo status 0x%02X (ST table names: %s)" % (rest[0], status_names(rest[0])))
        return rest[1:-1]

    def ping(self):
        self.txrx(1, [])

    def read(self, addr, n):
        d = self.txrx(2, [addr, n])
        if len(d) != n:
            raise Stop("read %d returned %d bytes" % (addr, len(d)))
        return d

    def read1(self, addr):
        return self.read(addr, 1)[0]

    def read2(self, addr):
        d = self.read(addr, 2)
        return (d[0] << 8) | d[1]          # big-endian, checked at address 2 first

    def write1(self, addr, v):
        if addr not in WRITABLE:
            raise Stop("refusing to write address %d" % addr)
        self.txrx(3, [addr, v & 0xFF])

    def write2(self, addr, v):
        if addr not in WRITABLE:
            raise Stop("refusing to write address %d" % addr)
        self.txrx(3, [addr, (v >> 8) & 0xFF, v & 0xFF])


def state(bus):
    pos = bus.read2(ADDR_POS)
    raw = bus.read2(ADDR_LOAD)
    load = (-(raw & 0x3FF) if raw & 0x400 else raw & 0x3FF) / 10.0
    volt = bus.read1(ADDR_VOLT) / 10.0
    temp = bus.read1(ADDR_TEMP)
    log("  state: pos %d steps (%.1f deg), load %.1f %%, %.1f V, %d C"
        % (pos, pos * STEP_DEG, load, volt, temp))
    if abs(load) > MAX_LOAD_PCT:
        raise Stop("load %.1f %% beyond %.0f %%" % (load, MAX_LOAD_PCT))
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


def goto(bus, start, goal, lo, hi, limit_s, dry):
    if abs(goal - start) > MAX_MOVE_STEPS:
        raise Stop("goal %d is more than %d steps from start" % (goal, MAX_MOVE_STEPS))
    if not lo <= goal <= hi:
        raise Stop("goal %d outside soft limits %d..%d" % (goal, lo, hi))
    log("COMMAND goal %d steps (%.1f deg)" % (goal, goal * STEP_DEG))
    bus.write2(ADDR_GOAL, goal)
    t0 = time.time()
    while True:
        pos = state(bus)
        if abs(pos - goal) <= 2:
            log("  reached in %.2f s" % (time.time() - t0))
            return
        if time.time() - t0 > limit_s:
            raise Stop("did not reach goal within %.1f s" % limit_s)
        time.sleep(0.02 if dry else 0.1)


def main(argv=None, fake=None):
    global LOG
    ap = argparse.ArgumentParser()
    ap.add_argument("--real", action="store_true", help="use the adapter, not the pretend servo")
    ap.add_argument("--port", default=None)
    ap.add_argument("--id", type=int, default=1)
    a = ap.parse_args(argv)
    dry = not a.real
    assert 0 < SPEED <= MAX_SPEED and 0 < MOVE_STEPS <= MAX_MOVE_STEPS
    assert 0 < TORQUE_CAP <= MAX_TORQUE_CAP
    LOG = open("scs0009_test_%s.log" % time.strftime("%Y%m%d_%H%M%S"), "a")
    log("SCS0009 bench test v2, %s, servo id %d" % ("DRY RUN" if dry else "REAL", a.id))
    if dry:
        port = fake or FakeServo(a.id)
    else:
        if not a.port:
            log("STOPPED: a real run needs --port"); LOG.close(); return 1
        import serial
        port = serial.Serial(a.port, 1000000, timeout=REPLY_TIMEOUT_S)
    bus = Bus(port, a.id)
    code = 0
    try:
        bus.ping()
        bus.write1(ADDR_TORQUE_EN, 0)   # torque off before anything else
        end = bus.read1(ADDR_END)
        log("ping ok; torque off; byte order (2) = %d" % end)
        if end != 1:
            raise Stop("address 2 is %d, not 1 (big-endian); two-byte reads would be wrong" % end)
        lo, hi = bus.read2(ADDR_MINANG), bus.read2(ADDR_MAXANG)
        log("id %d; angle limits %d..%d; max torque (16) %.1f %%"
            % (bus.read1(ADDR_ID), lo, hi, bus.read2(ADDR_MAXTQ) / 10.0))
        hold, pt, ov = bus.read1(ADDR_HOLD), bus.read1(ADDR_PROT_T), bus.read1(ADDR_OVERLOAD)
        log("overload: holding torque %d %%, protection time %d ms, threshold %d %%"
            % (hold, pt * 10, ov))
        if ov > MAX_OVERLOAD_PCT:
            raise Stop("overload threshold %d %% above %d %%" % (ov, MAX_OVERLOAD_PCT))
        lock = bus.read1(ADDR_LOCK)
        log("lock flag (48) = %d" % lock)
        if lock != 1:
            # With 0, the write to 16 below would be saved in the servo for good.
            raise Stop("lock flag is %d, not 1; a torque cap would be saved" % lock)
        lo, hi = max(lo, SOFT_MIN), min(hi, SOFT_MAX)
        if lo >= hi:
            raise Stop("no room between angle limits")
        limit_s = 3.0 * MOVE_STEPS / SPEED + 2.0 + TIME_MS / 1000.0
        start = state(bus)
        if not lo <= start <= hi:
            raise Stop("horn at %d, outside %d..%d" % (start, lo, hi))
        confirm("Servo clamped, horn free, supply 6 V limited to 1.5 A?", dry)
        log("SET max torque (16) %.1f %% (not saved, lock on)" % (TORQUE_CAP / 10.0))
        bus.write2(ADDR_MAXTQ, TORQUE_CAP)
        tq = bus.read2(ADDR_MAXTQ)
        log("read back: max torque %d" % tq)
        if tq != TORQUE_CAP:
            raise Stop("max torque did not read back")
        log("SET time %d ms, speed %d steps/s (%.0f deg/s)" % (TIME_MS, SPEED, SPEED * STEP_DEG))
        bus.write2(ADDR_TIME, TIME_MS)
        bus.write2(ADDR_SPEED, SPEED)
        rb = (bus.read2(ADDR_TIME), bus.read2(ADDR_SPEED))
        log("read back: time %d, speed %d" % rb)
        if rb != (TIME_MS, SPEED):
            raise Stop("time or speed did not read back")
        confirm("Switch torque on and turn %.0f deg and back? Note: no page lists a "
                "communication timeout for this servo. If this program is killed or the "
                "adapter is unplugged while torque is on, the servo keeps holding until "
                "the 6 V supply is cut." % (MOVE_STEPS * STEP_DEG), dry)
        bus.write2(ADDR_GOAL, start)    # goal = where it is, so torque on does not jump
        log("goal = start written; torque enable (40) now reads %d" % bus.read1(ADDR_TORQUE_EN))
        bus.write1(ADDR_TORQUE_EN, 1)
        log("torque ON")
        step = -MOVE_STEPS if start > 511 else MOVE_STEPS   # toward the middle
        goto(bus, start, start + step, lo, hi, limit_s, dry)
        goto(bus, start, start, lo, hi, limit_s, dry)
        log("DONE: moved %.1f deg and back; max torque now %d" % (MOVE_STEPS * STEP_DEG,
                                                                   bus.read2(ADDR_MAXTQ)))
    except (Stop, KeyboardInterrupt, Exception) as e:
        log("STOPPED: %s" % (e.__class__.__name__ if isinstance(e, KeyboardInterrupt) else e))
        code = 1
    finally:
        try:
            bus.write1(ADDR_TORQUE_EN, 0)
            log("torque OFF")
        except Exception as e:
            log("could not switch torque off (%s): CUT THE 6 V SUPPLY" % e)
        port.close()
        LOG.close()
    return code


if __name__ == "__main__":
    sys.exit(main())
