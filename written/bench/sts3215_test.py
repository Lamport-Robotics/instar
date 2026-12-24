#!/usr/bin/env python3
"""First bench test of one Feetech STS3215 servo (12 V), for my wrists and neck.
Version 3: answers the review of version 2 (see the end of this header).

Needs:
  Python 3.8+, pyserial (only for a real run; the dry run needs nothing).
  Adapter: Feetech FE-URT-1 USB to serial bus board. The port name it gets
    (/dev/ttyUSB0, /dev/ttyACM0, COM3) is not on any page I read; pass it
    with --port. Whether the adapter echoes what is sent is also not on any
    page I read. A reply that is byte for byte the packet just sent is
    reported as an adapter echo, not as a servo fault.
    Bus speed 1,000,000 baud, the factory default.
  Supply: 12 V bench supply into the adapter's servo input, current limit
    set to 2 A on the supply. Waveshare's ST3215 page gives 6 to 12.6 V;
    this program refuses to run above 12.6 V or below 10 V.
  Clamping: servo body screwed to a plate or held in a vice. Horn free, with
    nothing in reach of it. Nothing hangs on the horn in this first test.
    Do not touch the horn between the two questions: the program checks it
    has not moved and stops if it has.

What it does, in order:
  1. Pings the servo and switches torque off (address 40 = 0).
  2. Reads id, phase byte (18), position, voltage, temperature, current.
     Bit 2 of the phase byte is the speed unit, bit 3 says what speed 0
     means. The speed count and the time limit are set from it.
  3. First question at the keyboard.
  4. Sets torque limit (48), speed (46), acceleration (41) in RAM, reads all
     three back, then reads torque enable (40). If any of those writes has
     switched torque on, it says so and stops.
  5. Second question at the keyboard, BEFORE the goal is written, because a
     goal write may switch torque on by itself.
  6. Reads the position again. If the horn moved more than RECHECK_STEPS
     since step 2, it stops: a goal of the old start would drive it back.
  7. Goal = present position, reads 40 back and logs it, torque on.
  8. Turns MOVE_DEG toward the middle of the range and back, reading state.
  9. Switches torque off.
It writes no EEPROM address and never unlocks the EEPROM (address 55).

Register map from Waveshare's ST servo memory table:
  https://docs.waveshare.com/Memory_Map_Explanation/ST_Servo_Memory_Map_Explanation
  Two-byte values are little-endian; bit 15 is the sign of position and
  speed, bit 10 the sign of load. Position 0.087 deg/step.
  Speed (46): unit 0.732 rpm (= 50 steps/s) when phase bit 2 is 0,
  0.0146 rpm (= 1 step/s) when it is 1; in that unit precision is still
  50 counts, so the count used there is a multiple of 50.
  Phase bit 3: 0 means speed 0 is stop, 1 means speed 0 is maximum.
  Either way this program never sends 0.
  Current 6.5 mA per unit. Torque limit 0..1000 in 0.1 %.
  Status byte bits (section 2.1): 1 voltage, 2 angle sensor, 4 temperature,
  8 current, 32 overload.
  The table does not say which writes switch torque on; step 4 and step 7
  record what the real servo does.
Packet: FF FF id len instr params checksum, len = params + 2,
  checksum = ~(id + len + instr + params) & 0xFF. Ping 1, read 2, write 3.

Review of v2 and what changed in v3:
  - position read again after the second question; stop if it moved;
  - torque enable (40) read right after the three settings, stop if 1;
  - a reply equal to the packet just sent is named as an adapter echo, and
    the torque-off message then points at the adapter, not the supply;
  - the pretend servo moves at the commanded speed in real time, so the
    dry run now exercises the time limit; it can also be told to echo,
    to switch torque on at a given write, or to have its horn turned while
    the second question waits (--fake-*, dry run only).

Default is a dry run with a pretend servo. A real run needs --real.
"""
import argparse, sys, time

# ---- Hard limits. Low on purpose for a first test. ----
TORQUE_LIMIT = 200      # 20 % of maximum torque, about 0.6 N m of the 2.94 N m listed. Enough for a free horn.
MAX_TORQUE_LIMIT = 300  # refuse anything above 30 % in this program
TARGET_DEG_S = 44.0     # wanted top speed; the acceleration below caps a 15 deg move near 36 deg/s anyway
MAX_DEG_S = 90.0        # refuse a speed count that would mean more than this
ACC = 10                # 87 deg/s^2; 0 would mean maximum acceleration
MOVE_DEG = 15.0         # the move away and back
MAX_MOVE_DEG = 20.0     # refuse any goal further than this from the start
RECHECK_STEPS = 12      # about 1 deg; more movement than this between the questions stops the run
MAX_CURRENT_A = 1.0     # stop if the servo reports more; a free horn should draw far less
MAX_TEMP_C = 60         # stop above this
VOLT_MIN, VOLT_MAX = 10.0, 12.6  # ST3215 page: 6 to 12.6 V; under 10 V something is wrong with the 12 V supply
REPLY_TIMEOUT_S = 0.05
STEP_DEG = 0.087
STEPS_PER_S_PER_COUNT = {0: 50.0, 1: 1.0}  # phase bit 2 -> steps/s per speed count (0.732 rpm / 0.0146 rpm)
COUNT_QUANTUM = {0: 1, 1: 50}              # in the 0.0146 rpm unit precision is 50 counts

ADDR_ID, ADDR_PHASE, ADDR_TORQUE_EN, ADDR_ACC, ADDR_GOAL = 5, 18, 40, 41, 42
ADDR_SPEED, ADDR_TQ_LIMIT, ADDR_POS = 46, 48, 56
ADDR_LOAD, ADDR_VOLT, ADDR_TEMP, ADDR_CURRENT = 60, 62, 63, 69
STATUS_BITS = {1: "voltage", 2: "angle sensor", 4: "temperature", 8: "current", 32: "overload"}


class Stop(Exception):
    pass


class Echo(Stop):
    pass


LOG = None
FAKE = None   # the pretend servo, in a dry run only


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


def status_names(b):
    names = [n for bit, n in STATUS_BITS.items() if b & bit]
    other = b & ~sum(STATUS_BITS)
    if other:
        names.append("undocumented bits 0x%02X" % other)
    return ", ".join(names)


def speed_plan(phase):
    """Speed count and time limit for one move, from the phase byte."""
    unit = (phase >> 2) & 1
    per = STEPS_PER_S_PER_COUNT[unit]
    q = COUNT_QUANTUM[unit]
    count = int(round(TARGET_DEG_S / STEP_DEG / per / q)) * q
    count = max(q, count)                      # never 0
    deg_s = count * per * STEP_DEG
    if deg_s > MAX_DEG_S:
        raise Stop("speed count %d would be %.0f deg/s, above %.0f" % (count, deg_s, MAX_DEG_S))
    # time for the move at that speed, plus the ramps at ACC, times 3, plus 2 s
    acc_deg_s2 = ACC * 8.7
    t = MOVE_DEG / deg_s + deg_s / acc_deg_s2
    return unit, count, deg_s, 3.0 * t + 2.0


class FakeServo:
    """Pretend servo on the same packet format, for dry runs only.
    phase: value of address 18; start: starting position;
    enable_on: address whose write switches torque on by itself (42 goal,
      46 speed, 48 torque limit, 41 acc) or None;
    echo: return every packet sent ahead of the reply, like an echoing adapter;
    nudge: steps the horn is turned by hand while the second question waits;
    real_unit: steps/s per count actually used, to test a lying phase byte;
    signed_current: sets bit 15 of current when turning down."""
    def __init__(self, sid, phase=0, start=2048, enable_on=ADDR_GOAL, echo=False,
                 nudge=0, real_unit=None, signed_current=True):
        self.sid, self.mem, self.out = sid, bytearray(80), b""
        self.enable_on, self.echo, self.nudge = enable_on, echo, nudge
        self.real_unit, self.signed_current = real_unit, signed_current
        self.mem[ADDR_ID], self.mem[ADDR_PHASE] = sid, phase
        self.pos = float(start)
        self._w2(ADDR_POS, start); self._w2(ADDR_GOAL, start)
        self.mem[ADDR_VOLT], self.mem[ADDR_TEMP] = 121, 28
        self.questions = 0
        self.t = time.time()

    def _w2(self, a, v):
        self.mem[a], self.mem[a + 1] = v & 0xFF, (v >> 8) & 0xFF

    def _r2(self, a):
        return self.mem[a] | (self.mem[a + 1] << 8)

    def question(self):
        """Called at each question in a dry run: the second one is where a hand may turn the horn."""
        self.questions += 1
        if self.questions == 2 and self.nudge:
            self.pos = max(0.0, min(4095.0, self.pos + self.nudge))
            self._w2(ADDR_POS, enc15(int(round(self.pos))))

    def _advance(self):
        now = time.time()
        dt, self.t = now - self.t, now
        if self.mem[ADDR_TORQUE_EN] == 1:   # move toward the goal at the commanded speed, in real time
            unit = (self.mem[ADDR_PHASE] >> 2) & 1
            per = self.real_unit if self.real_unit is not None else STEPS_PER_S_PER_COUNT[unit]
            sps = self._r2(ADDR_SPEED) * per
            goal = max(0, min(4095, signed15(self._r2(ADDR_GOAL))))
            d = goal - self.pos
            stepmax = sps * dt
            moving = abs(d) > 0.5
            self.pos += max(-stepmax, min(stepmax, d))
            self._w2(ADDR_POS, enc15(int(round(self.pos))))
            cur = 60 if moving else 15
            self._w2(ADDR_CURRENT, (cur | 0x8000) if (moving and d < 0 and self.signed_current) else cur)
            self._w2(ADDR_LOAD, 120 if moving else 30)
        else:
            self._w2(ADDR_CURRENT, 0); self._w2(ADDR_LOAD, 0)

    def write(self, data):
        sid, n, instr = data[2], data[3], data[4]
        params = data[5:5 + n - 2]
        assert data[-1] == checksum(list(data[2:-1])), "bad checksum"
        echo = bytes(data) if self.echo else b""
        if sid != self.sid:
            self.out = echo
            return
        self._advance()
        if instr == 3:
            a = params[0]
            assert a >= 40 and a != 55, "pretend servo: write to EEPROM or lock"
            self.mem[a:a + len(params) - 1] = bytes(params[1:])
            if a == self.enable_on:
                self.mem[ADDR_TORQUE_EN] = 1
        reply = []
        if instr == 2:
            a, ln = params[0], params[1]
            reply = list(self.mem[a:a + ln])
        body = [self.sid, len(reply) + 2, 0] + reply
        self.out = echo + bytes([0xFF, 0xFF] + body + [checksum(body)])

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
        sent = packet(self.sid, instr, params)
        self.port.write(sent)
        head = self.port.read(4)
        if len(head) < 4 or head[0] != 0xFF or head[1] != 0xFF or head[2] != self.sid:
            raise Stop("no or bad reply to instruction %d: %r" % (instr, head))
        rest = self.port.read(head[3])
        if len(rest) < head[3]:
            raise Stop("short reply")
        # A servo reply always has status where the packet has its instruction,
        # and instruction is 1, 2 or 3, never 0. So a reply with no fault can
        # never equal the packet sent; one that does is the adapter echoing.
        if bytes(head) + bytes(rest) == sent:
            raise Echo("the reply is the packet just sent: the adapter echoes. "
                       "Nothing was read from the servo")
        if rest[-1] != checksum(list(head[2:]) + list(rest[:-1])):
            raise Stop("reply checksum wrong")
        if rest[0] != 0:
            # status byte, section 2.1 of the memory table. Stop on any bit.
            # With a fault still set, even the final torque-off reply carries
            # it, so the log will say to cut the supply. That errs on the safe side.
            raise Stop("servo status 0x%02X: %s" % (rest[0], status_names(rest[0])))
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
        return d[0] | (d[1] << 8)

    def write1(self, addr, v):
        self.txrx(3, [addr, v & 0xFF])

    def write2(self, addr, v):
        self.txrx(3, [addr, v & 0xFF, (v >> 8) & 0xFF])


def state(bus):
    pos = signed15(bus.read2(ADDR_POS))
    raw = bus.read2(ADDR_LOAD)
    load = -(raw & 0x3FF) if raw & 0x400 else raw
    volt = bus.read1(ADDR_VOLT) / 10.0
    temp = bus.read1(ADDR_TEMP)
    cur = signed15(bus.read2(ADDR_CURRENT)) * 0.0065   # bit 15 as sign, from Waveshare's SMS_STS.cpp
    log("  state: pos %d steps (%.1f deg), load %.1f %%, %.1f V, %d C, %.3f A"
        % (pos, pos * STEP_DEG, load / 10.0, volt, temp, cur))
    if abs(cur) > MAX_CURRENT_A:
        raise Stop("current %.3f A beyond %.1f A" % (cur, MAX_CURRENT_A))
    if temp > MAX_TEMP_C:
        raise Stop("temperature %d C above %d C" % (temp, MAX_TEMP_C))
    if not VOLT_MIN <= volt <= VOLT_MAX:
        raise Stop("supply %.1f V outside %.1f..%.1f V" % (volt, VOLT_MIN, VOLT_MAX))
    return pos


def confirm(q, dry):
    if dry:
        log("DRY RUN, answering yes: " + q)
        if FAKE is not None:
            FAKE.question()
        return
    if input(q + " Type yes: ").strip().lower() != "yes":
        raise Stop("not confirmed at the keyboard")


def goto(bus, start, goal, limit_s, dry):
    if abs(goal - start) * STEP_DEG > MAX_MOVE_DEG:
        raise Stop("goal %d is more than %.0f deg from start" % (goal, MAX_MOVE_DEG))
    if not 0 <= goal <= 4095:
        raise Stop("goal %d outside the servo's 0..4095" % goal)
    log("COMMAND goal %d steps (%.1f deg)" % (goal, goal * STEP_DEG))
    bus.write2(ADDR_GOAL, enc15(goal))
    t0 = time.time()
    while True:
        pos = state(bus)
        if abs(pos - goal) <= 3:
            log("  reached in %.2f s" % (time.time() - t0))
            return
        if time.time() - t0 > limit_s:
            raise Stop("did not reach goal within %.1f s (limit from the speed unit)" % limit_s)
        time.sleep(0.02 if dry else 0.1)


def main(argv=None):
    global LOG, FAKE
    ap = argparse.ArgumentParser()
    ap.add_argument("--real", action="store_true", help="use the adapter, not the pretend servo")
    ap.add_argument("--port", default=None)
    ap.add_argument("--id", type=int, default=1)
    # dry run only: how the pretend servo misbehaves
    ap.add_argument("--fake-phase", type=int, default=0)
    ap.add_argument("--fake-start", type=int, default=2048)
    ap.add_argument("--fake-enable-on", type=int, default=ADDR_GOAL, help="address whose write switches torque on; -1 none")
    ap.add_argument("--fake-echo", action="store_true")
    ap.add_argument("--fake-nudge", type=int, default=0)
    ap.add_argument("--fake-real-unit", type=float, default=None)
    a = ap.parse_args(argv)
    dry = not a.real
    assert 0 < TORQUE_LIMIT <= MAX_TORQUE_LIMIT and ACC > 0
    assert MOVE_DEG <= MAX_MOVE_DEG
    LOG = open("sts3215_test_%s.log" % time.strftime("%Y%m%d_%H%M%S"), "a")
    log("STS3215 bench test v3, %s, servo id %d" % ("DRY RUN" if dry else "REAL", a.id))
    if dry:
        FAKE = FakeServo(a.id, phase=a.fake_phase, start=a.fake_start,
                         enable_on=None if a.fake_enable_on < 0 else a.fake_enable_on,
                         echo=a.fake_echo, nudge=a.fake_nudge, real_unit=a.fake_real_unit)
        port = FAKE
    else:
        if not a.port:
            log("STOPPED: a real run needs --port"); LOG.close(); return 1
        import serial
        port = serial.Serial(a.port, 1000000, timeout=REPLY_TIMEOUT_S)
    bus = Bus(port, a.id)
    code = 0
    echo_seen = False
    try:
        bus.ping()
        bus.write1(ADDR_TORQUE_EN, 0)   # torque off before anything else
        log("ping ok; torque off; id reads %d" % bus.read1(ADDR_ID))
        phase = bus.read1(ADDR_PHASE)
        unit, count, deg_s, limit_s = speed_plan(phase)
        log("phase byte (18) = %d: speed unit %s, speed 0 means %s"
            % (phase, "0.0146 rpm" if unit else "0.732 rpm",
               "maximum" if phase & 8 else "stop"))
        log("speed count %d = %.0f deg/s; time limit per move %.1f s" % (count, deg_s, limit_s))
        start = state(bus)
        confirm("Servo clamped, horn free, supply 12 V limited to 2 A?", dry)
        log("SET torque limit %d (%.0f %%), speed %d, acc %d (%.0f deg/s^2)"
            % (TORQUE_LIMIT, TORQUE_LIMIT / 10.0, count, ACC, ACC * 8.7))
        bus.write2(ADDR_TQ_LIMIT, TORQUE_LIMIT)
        bus.write2(ADDR_SPEED, count)
        bus.write1(ADDR_ACC, ACC)
        rb = (bus.read2(ADDR_TQ_LIMIT), bus.read2(ADDR_SPEED), bus.read1(ADDR_ACC))
        log("read back: torque limit %d, speed %d, acc %d" % rb)
        if rb != (TORQUE_LIMIT, count, ACC):
            raise Stop("torque limit, speed or acceleration did not read back")
        en = bus.read1(ADDR_TORQUE_EN)
        log("after the three settings, torque enable (40) reads %d" % en)
        if en != 0:
            raise Stop("a write to 48, 46 or 41 switched torque on by itself; "
                       "this program does not go on with torque on before the second question")
        confirm("Switch torque on and turn %.0f deg and back? Do not touch the horn now. "
                "Note: this servo has no communication timeout. If this program is killed "
                "or the adapter is unplugged while torque is on, the servo keeps holding at "
                "%.0f %% until the 12 V supply is cut." % (MOVE_DEG, TORQUE_LIMIT / 10.0), dry)
        now = state(bus)
        if abs(now - start) > RECHECK_STEPS:
            raise Stop("horn moved %d steps (%.1f deg) since it was first read; a goal of the "
                       "old start would drive it back. Run again with the horn still"
                       % (now - start, (now - start) * STEP_DEG))
        start = now   # the move and the limits are measured from here
        bus.write2(ADDR_GOAL, enc15(start))  # goal = where it is, so torque on does not jump
        log("goal = start written; torque enable (40) now reads %d" % bus.read1(ADDR_TORQUE_EN))
        bus.write1(ADDR_TORQUE_EN, 1)
        log("torque ON")
        step = int(round(MOVE_DEG / STEP_DEG))
        if start > 2048:
            step = -step                    # turn toward the middle, never past 0 or 4095
        goto(bus, start, start + step, limit_s, dry)
        goto(bus, start, start, limit_s, dry)
        log("DONE: moved %.1f deg and back" % MOVE_DEG)
    except (Stop, KeyboardInterrupt, Exception) as e:
        echo_seen = isinstance(e, Echo)
        log("STOPPED: %s" % (e.__class__.__name__ if isinstance(e, KeyboardInterrupt) else e))
        code = 1
    finally:
        try:
            bus.write1(ADDR_TORQUE_EN, 0)
            log("torque OFF")
        except Echo:
            # An echo means the servo's own replies were never read; torque was never
            # switched on by this program, but the off command cannot be confirmed.
            log("torque off sent but not confirmed: the ADAPTER ECHOES. Cut the 12 V "
                "supply to be sure, then fix the adapter (echo off or another board)")
        except Exception as e:
            if echo_seen:
                log("torque off not confirmed (%s): the ADAPTER ECHOES. Cut the 12 V supply "
                    "to be sure" % e)
            else:
                log("could not switch torque off (%s): CUT THE 12 V SUPPLY" % e)
        port.close()
        LOG.close()
    return code


if __name__ == "__main__":
    sys.exit(main())
