#!/usr/bin/env python3
"""Bench test of one Feetech STS3215 servo (12 V), for my wrists and neck.
Version 5 adds --torque-read: the torque the servo gives at the wrist's cap
of 440 (44 %), on a 150 mm lever and the AWS-SR-1 scale (1000 g x 1 g).

Needs: Python 3.8+, pyserial for a real run only. Adapter: Feetech FE-URT-1,
  1,000,000 baud; its port name and whether it echoes are on no page I read
  (--port; an echoed packet is reported as the adapter, not the servo).
  Supply 12 V, limit 2 A on the supply (ST3215 page: 6 to 12.6 V). Servo body screwed to a
  plate or in a vice. Runs A to D: horn free, nothing in reach.

Why the cap. sim/wrist_hollow.py v13: over 44 % the printed teeth pass their
  limit. 48 (torque limit) is RAM, loaded at power-up from 16 (EEPROM,
  factory 1000). 55 is the EEPROM lock (0 open, 1 locked). Sources,
  third-party, Feetech's own page not opened:
  https://docs.waveshare.com/Memory_Map_Explanation/ST_Servo_Memory_Map_Explanation
  github.com/Mickael-Roger/python-st3215
Why run E. The cap is a share of this servo's stall; the wrist needs N m.
  440 keeps the teeth under 25 MPa and the need under 40 % of the cap only
  if it gives 1.249 to 1.320 N m (stall 2.84 to 3.00 against the listed
  2.94): 849 to 897 g at 150 mm. Outside that, the wrist file is worked
  again from the reading, not from the listed stall.

Runs, in this order on the bench:
  A --set-eeprom : torque off; reads 16, 48, 55; asks; 55=0, 16=440, 55=1;
                   reads back. No motion.
  B cut the 12 V for 10 s, switch on.
  C --check-only : reads 16 and 48 before any other write; both must be 440.
  D (no flag)    : motion test, 48=200, 15 deg and back; refuses torque on
                   if 16 or 48 is over 440.
  E --torque-read --pull-sign +1|-1 : after A to D passed. Set-up: a stiff
     lever on the horn, pull point LEVER_MM from the axis, level; the scale
     hung from a fixed point straight above it, a short cord plumb from its
     hook to the lever; with torque off and the lever hanging, TARE the
     scale so the lever's weight is not counted. --pull-sign is the way the
     goal moves to pull the lever DOWN; known only after run D, so a real
     run has no default. 48=440, goal PULL_DEG past the lever, hold HOLD_S
     reading state, torque off, then asks the steady grams. Stops at once
     if the lever moves over SLACK_DEG (cord slack or sign wrong). Supply at
     12.0 V: how the stall moves with volts is on no page I read; logged.
     Exit 2 if out of the window. Writes no EEPROM address.

Map (Waveshare table): see the constants below. OPEN: EEPROM write endurance; whether writing 16
  changes 48 at once; whether 48 limits torque or duty (run E reads what it
  gives). Packet FF FF id len instr params sum, len = params + 2, sum =
  ~(id+len+instr+params) & 0xFF. Ping 1, read 2, write 3.
Default is a dry run with a pretend servo. A real run needs --real.
"""
import argparse, sys, time

# ---- Hard limits. Low on purpose for a first test. ----
TORQUE_LIMIT = 200      # 20 % in RAM for the motion test, about 0.6 N m of the 2.94 listed. Enough for a free horn.
MAX_TORQUE_LIMIT = 300  # refuse a RAM limit above 30 % in the motion test
EEPROM_CAP = 440        # 44 %: 1.29 N m, the wrist's tooth limit (sim/wrist_hollow.py v13). Written to 16 by --set-eeprom.
TARGET_DEG_S = 44.0     # wanted top speed; the acceleration caps a 15 deg move near 36 deg/s anyway
MAX_DEG_S = 90.0        # refuse a speed count that would mean more than this
ACC = 10                # 87 deg/s^2; 0 would mean maximum acceleration
MOVE_DEG = 15.0         # the move away and back
MAX_MOVE_DEG = 20.0     # refuse any goal further than this from the start
RECHECK_STEPS = 12      # about 1 deg; more movement than this between the questions stops the run
MAX_CURRENT_A = 1.0     # motion test: stop if the servo reports more; a free horn should draw far less
MAX_TEMP_C = 60         # stop above this
VOLT_MIN, VOLT_MAX = 10.0, 12.6  # ST3215 page: 6 to 12.6 V; under 10 V something is wrong with the 12 V supply
REPLY_TIMEOUT_S = 0.05
STEP_DEG = 0.087
STEPS_PER_S_PER_COUNT = {0: 50.0, 1: 1.0}  # phase bit 2 -> steps/s per speed count
COUNT_QUANTUM = {0: 1, 1: 50}              # in the 0.0146 rpm unit precision is 50 counts

# ---- Run E, the torque reading ----
LEVER_MM = 150.0        # pull point from the axis; the window below is worked for 150
LEVER_MIN_MM, LEVER_MAX_MM = 150.0, 200.0  # shorter would put 1.32 N m past the 1000 g scale's range
SCALE_MAX_G = 1000.0    # AWS-SR-1 range
TQ_MIN_NM, TQ_MAX_NM = 1.249, 1.320  # wrist_hollow v13: 440 holds both checks only in this band (stall 2.84..3.00 N m)
TQ_NEED_NM = 1.294      # what the wrist wants at the servo: 44 % of 2.94
PULL_DEG = 5.0          # goal this far past the lever: enough for the limit to saturate, little run if the cord fails
SLACK_DEG = 3.0         # the lever moving more than this means the cord is not holding: stop
HOLD_S = 4.0            # long enough for the scale to settle; short so the windings barely warm
HOLD_MAX_CURRENT_A = 1.8  # under the supply's 2 A. The stall current at 44 % is not on a page I opened; logged, not assumed
G = 9.80665

ADDR_ID, ADDR_MAX_TORQUE, ADDR_PHASE = 5, 16, 18
ADDR_TORQUE_EN, ADDR_ACC, ADDR_GOAL = 40, 41, 42
ADDR_SPEED, ADDR_TQ_LIMIT, ADDR_LOCK, ADDR_POS = 46, 48, 55, 56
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
    count = max(q, int(round(TARGET_DEG_S / STEP_DEG / per / q)) * q)   # never 0
    deg_s = count * per * STEP_DEG
    if deg_s > MAX_DEG_S:
        raise Stop("speed count %d would be %.0f deg/s, above %.0f" % (count, deg_s, MAX_DEG_S))
    t = MOVE_DEG / deg_s + deg_s / (ACC * 8.7)   # move plus ramps, times 3, plus 2 s
    return unit, count, deg_s, 3.0 * t + 2.0


def grams_to_nm(g, lever_mm):
    return g / 1000.0 * G * lever_mm / 1000.0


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
        # A fault-free reply has status 0 where a packet has instruction 1-3,
        # so a reply equal to the packet sent is the adapter echoing.
        if bytes(head) + bytes(rest) == sent:
            raise Echo("the reply is the packet just sent: the adapter echoes")
        if rest[-1] != checksum(list(head[2:]) + list(rest[:-1])):
            raise Stop("reply checksum wrong")
        if rest[0] != 0:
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


def limits(bus, when):
    """Read the EEPROM cap (16), the working limit (48) and the lock (55), and log them."""
    m16, m48, lk = bus.read2(ADDR_MAX_TORQUE), bus.read2(ADDR_TQ_LIMIT), bus.read1(ADDR_LOCK)
    log("%s: max torque (16, EEPROM) %d = %.1f %%, torque limit (48) %d = %.1f %%, lock (55) %d"
        % (when, m16, m16 / 10.0, m48, m48 / 10.0, lk))
    return m16, m48, lk


def set_eeprom(bus, dry):
    """Write EEPROM_CAP into 16, with the lock opened only around that write."""
    m16, m48, lk = limits(bus, "before")
    if m16 == EEPROM_CAP:
        log("16 already holds %d; nothing written" % EEPROM_CAP)
        return
    confirm("Write %d (%.0f %%) to EEPROM address 16, opening the lock (55) for that one write? "
            "Torque is off and stays off." % (EEPROM_CAP, EEPROM_CAP / 10.0), dry)
    if bus.read1(ADDR_TORQUE_EN) != 0:
        raise Stop("torque is on; no EEPROM write with torque on")
    bus.write1(ADDR_LOCK, 0)
    log("lock (55) = 0")
    try:
        bus.write2(ADDR_MAX_TORQUE, EEPROM_CAP)
        log("WRITE 16 = %d" % EEPROM_CAP)
    finally:
        bus.write1(ADDR_LOCK, 1)   # close the lock even if the write failed
        log("lock (55) = 1")
    m16, m48, lk = limits(bus, "after")
    if m16 != EEPROM_CAP or lk != 1:
        raise Stop("16 or the lock did not read back as written")
    log("NEXT: cut the 12 V supply for 10 s, switch it on, run with --check-only")


def check_power_cycle(bus):
    """After a power cut: 48 must have been loaded from 16, and both must be the cap."""
    m16, m48, lk = limits(bus, "after power-up, before any write but torque off")
    if m16 != EEPROM_CAP or m48 != EEPROM_CAP:
        raise Stop("power-cycle check FAILED: 16 = %d and 48 = %d, both should be %d"
                   % (m16, m48, EEPROM_CAP))
    log("power-cycle check PASSED: 16 and 48 both %d after power-up" % EEPROM_CAP)


def state(bus, max_a=MAX_CURRENT_A):
    pos = signed15(bus.read2(ADDR_POS))
    raw = bus.read2(ADDR_LOAD)
    load = -(raw & 0x3FF) if raw & 0x400 else raw
    volt = bus.read1(ADDR_VOLT) / 10.0
    temp = bus.read1(ADDR_TEMP)
    cur = signed15(bus.read2(ADDR_CURRENT)) * 0.0065   # bit 15 as sign, from Waveshare's SMS_STS.cpp
    log("  state: pos %d steps (%.1f deg), load %.1f %%, %.1f V, %d C, %.3f A"
        % (pos, pos * STEP_DEG, load / 10.0, volt, temp, cur))
    if abs(cur) > max_a:
        raise Stop("current %.3f A beyond %.1f A" % (cur, max_a))
    if temp > MAX_TEMP_C:
        raise Stop("temperature %d C above %d C" % (temp, MAX_TEMP_C))
    if not VOLT_MIN <= volt <= VOLT_MAX:
        raise Stop("supply %.1f V outside %.1f..%.1f V" % (volt, VOLT_MIN, VOLT_MAX))
    return pos, load, volt, cur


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
        pos = state(bus)[0]
        if abs(pos - goal) <= 3:
            log("  reached in %.2f s" % (time.time() - t0))
            return
        if time.time() - t0 > limit_s:
            raise Stop("did not reach goal within %.1f s (limit from the speed unit)" % limit_s)
        time.sleep(0.02 if dry else 0.1)


def prepare(bus, ram_limit):
    """Start of runs D and E: cap check and phase byte; torque still off."""
    m16, m48, lk = limits(bus, "at start, before any write but torque off")
    if m16 > EEPROM_CAP:
        raise Stop("16 holds %d, over the cap %d: run --set-eeprom and --check-only first"
                   % (m16, EEPROM_CAP))
    log("id reads %d" % bus.read1(ADDR_ID))
    phase = bus.read1(ADDR_PHASE)
    unit, count, deg_s, limit_s = speed_plan(phase)
    log("phase byte (18) = %d: speed unit %s, speed 0 means %s"
        % (phase, "0.0146 rpm" if unit else "0.732 rpm", "maximum" if phase & 8 else "stop"))
    log("speed count %d = %.0f deg/s; time limit per move %.1f s" % (count, deg_s, limit_s))
    return count, limit_s, ram_limit


def apply_settings(bus, ram_limit, count):
    log("SET torque limit %d (%.0f %%), speed %d, acc %d (%.0f deg/s^2)"
        % (ram_limit, ram_limit / 10.0, count, ACC, ACC * 8.7))
    bus.write2(ADDR_TQ_LIMIT, ram_limit)
    bus.write2(ADDR_SPEED, count)
    bus.write1(ADDR_ACC, ACC)
    rb = (bus.read2(ADDR_TQ_LIMIT), bus.read2(ADDR_SPEED), bus.read1(ADDR_ACC))
    log("read back: torque limit %d, speed %d, acc %d" % rb)
    if rb != (ram_limit, count, ACC):
        raise Stop("torque limit, speed or acceleration did not read back")
    en = bus.read1(ADDR_TORQUE_EN)
    log("after the three settings, torque enable (40) reads %d" % en)
    if en != 0:
        raise Stop("a write to 48, 46 or 41 switched torque on by itself; "
                   "this program does not go on with torque on before the second question")


def torque_on_here(bus, start, dry):
    """Re-read, refuse if moved or over the cap, goal = here, torque on. Returns the new start."""
    now = state(bus)[0]
    if abs(now - start) > RECHECK_STEPS:
        raise Stop("horn moved %d steps (%.1f deg) since it was first read; run again with it still"
                   % (now - start, (now - start) * STEP_DEG))
    m16, m48, lk = limits(bus, "just before torque on")
    if m16 > EEPROM_CAP or m48 > EEPROM_CAP:
        raise Stop("16 = %d or 48 = %d is over the cap %d" % (m16, m48, EEPROM_CAP))
    bus.write2(ADDR_GOAL, enc15(now))  # goal = where it is, so torque on does not jump
    log("goal = start written; torque enable (40) now reads %d" % bus.read1(ADDR_TORQUE_EN))
    bus.write1(ADDR_TORQUE_EN, 1)
    log("torque ON")
    return now


def motion_test(bus, dry):
    count, limit_s, lim = prepare(bus, TORQUE_LIMIT)
    start = state(bus)[0]
    confirm("Servo clamped, horn free, supply 12 V limited to 2 A?", dry)
    apply_settings(bus, lim, count)
    confirm("Switch torque on and turn %.0f deg and back? Do not touch the horn now. "
            "Note: this servo has no communication timeout. If this program is killed "
            "or the adapter is unplugged while torque is on, the servo keeps holding at "
            "%.0f %% until the 12 V supply is cut." % (MOVE_DEG, lim / 10.0), dry)
    start = torque_on_here(bus, start, dry)
    step = int(round(MOVE_DEG / STEP_DEG))
    if start > 2048:
        step = -step                    # turn toward the middle, never past 0 or 4095
    goto(bus, start, start + step, limit_s, dry)
    goto(bus, start, start, limit_s, dry)
    log("DONE: moved %.1f deg and back" % MOVE_DEG)


def ask_grams(dry, fake_g):
    if dry:
        log("DRY RUN, answering %.0f g for the scale" % fake_g)
        return fake_g
    s = input("Steady scale reading during the hold, in grams (blank if none): ").strip()
    if not s:
        raise Stop("no scale reading given")
    g = float(s)
    if not 0.0 <= g <= SCALE_MAX_G:
        raise Stop("%.0f g is outside the scale's 0..%.0f g" % (g, SCALE_MAX_G))
    return g


def torque_read(bus, dry, sign, lever_mm, fake_g):
    """Run E: the servo presses the lever down on the tared scale at 48 = EEPROM_CAP."""
    if sign not in (1, -1):
        raise Stop("--pull-sign must be +1 or -1, the way that pulls the lever down")
    if not LEVER_MIN_MM <= lever_mm <= LEVER_MAX_MM:
        raise Stop("lever %.0f mm outside %.0f..%.0f mm" % (lever_mm, LEVER_MIN_MM, LEVER_MAX_MM))
    lo_g = TQ_MIN_NM / (G * lever_mm / 1000.0) * 1000.0
    hi_g = TQ_MAX_NM / (G * lever_mm / 1000.0) * 1000.0
    log("window at %.0f mm: %.0f to %.0f g (%.3f to %.3f N m)" % (lever_mm, lo_g, hi_g, TQ_MIN_NM, TQ_MAX_NM))
    count, limit_s, lim = prepare(bus, EEPROM_CAP)
    start = state(bus)[0]
    confirm("Lever on the horn, pull point %.0f mm from the axis and level; cord plumb from the "
            "AWS-SR-1 down to it; scale TARED with the lever hanging; supply 12.0 V limited to 2 A?"
            % lever_mm, dry)
    apply_settings(bus, lim, count)
    confirm("Switch torque on and press the lever down at %.0f %% for %.0f s? Hands off the lever. "
            "Watch the scale for its steady reading." % (lim / 10.0, HOLD_S), dry)
    start = torque_on_here(bus, start, dry)
    if dry:
        FAKE.cord = None if FAKE_SLACK else float(start)
    goal = start + sign * int(round(PULL_DEG / STEP_DEG))
    if not 0 <= goal <= 4095:
        raise Stop("goal %d outside the servo's 0..4095" % goal)
    log("COMMAND goal %d steps (%.1f deg), %.0f deg past the lever, to press at the limit"
        % (goal, goal * STEP_DEG, PULL_DEG))
    bus.write2(ADDR_GOAL, enc15(goal))
    t0, rows = time.time(), []
    while time.time() - t0 < HOLD_S:
        pos, load, volt, cur = state(bus, HOLD_MAX_CURRENT_A)
        if abs(pos - start) * STEP_DEG > SLACK_DEG:
            raise Stop("lever moved %.1f deg: the cord is slack or --pull-sign is the wrong way"
                       % ((pos - start) * STEP_DEG))
        rows.append((load, volt, cur))
        time.sleep(0.05 if dry else 0.5)
    bus.write1(ADDR_TORQUE_EN, 0)
    log("torque OFF after the hold")
    n = len(rows)
    log("hold: %d reads, load %.1f %% mean, %.2f V mean, %.3f A mean"
        % (n, sum(r[0] for r in rows) / n / 10.0, sum(r[1] for r in rows) / n,
           sum(abs(r[2]) for r in rows) / n))
    g = ask_grams(dry, fake_g)
    nm = grams_to_nm(g, lever_mm)
    stall = nm / (lim / 1000.0)
    reg = int(TQ_NEED_NM / stall * 1000.0)   # rounded down, toward the teeth's side
    log("READING: %.0f g at %.0f mm = %.3f N m at %d; stall by this reading %.2f N m (listed 2.94)"
        % (g, lever_mm, nm, lim, stall))
    if TQ_MIN_NM <= nm <= TQ_MAX_NM:
        log("IN WINDOW: 440 holds for this servo at this supply")
    else:
        log("OUT OF WINDOW: 440 does not hold; %d would give %.3f N m by this reading. "
            "Rework sim/wrist_hollow.py from the reading before writing 16 again" % (reg, TQ_NEED_NM))
        return 2
    return 0


FAKE_SLACK = False


def main(argv=None):
    global LOG, FAKE, FAKE_SLACK
    ap = argparse.ArgumentParser()
    ap.add_argument("--real", action="store_true", help="use the adapter, not the pretend servo")
    ap.add_argument("--port", default=None)
    ap.add_argument("--id", type=int, default=1)
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--set-eeprom", action="store_true", help="write the cap to 16, then stop")
    mode.add_argument("--check-only", action="store_true", help="after a power cut: read 16 and 48, then stop")
    mode.add_argument("--torque-read", action="store_true", help="press a lever on the scale at the cap")
    ap.add_argument("--pull-sign", type=int, default=None, help="run E: +1 or -1, the way that pulls the lever down")
    ap.add_argument("--lever-mm", type=float, default=LEVER_MM)
    # dry run only: how the pretend servo misbehaves
    ap.add_argument("--fake-phase", type=int, default=0)
    ap.add_argument("--fake-start", type=int, default=2048)
    ap.add_argument("--fake-eeprom16", type=int, default=1000, help="address 16 at power-up")
    ap.add_argument("--fake-forget", action="store_true", help="pretend the EEPROM write is not kept")
    ap.add_argument("--fake-power-cycle", action="store_true", help="after --set-eeprom, power-cycle and check")
    ap.add_argument("--fake-enable-on", type=int, default=ADDR_GOAL, help="address whose write switches torque on; -1 none")
    ap.add_argument("--fake-echo", action="store_true")
    ap.add_argument("--fake-nudge", type=int, default=0)
    ap.add_argument("--fake-real-unit", type=float, default=None)
    ap.add_argument("--fake-grams", type=float, default=880.0, help="run E: the scale reading to pretend")
    ap.add_argument("--fake-slack", action="store_true", help="run E: the cord does not hold the lever")
    a = ap.parse_args(argv)
    dry = not a.real
    FAKE_SLACK = a.fake_slack
    assert 0 < TORQUE_LIMIT <= MAX_TORQUE_LIMIT <= EEPROM_CAP and ACC > 0
    assert MOVE_DEG <= MAX_MOVE_DEG and SLACK_DEG < PULL_DEG
    assert grams_to_nm(SCALE_MAX_G, LEVER_MIN_MM) > TQ_MAX_NM * 1.05   # the scale covers the window and 5 % over
    LOG = open("sts3215_test_%s.log" % time.strftime("%Y%m%d_%H%M%S"), "a")
    what = ("set eeprom" if a.set_eeprom else "check only" if a.check_only
            else "torque read" if a.torque_read else "motion test")
    log("STS3215 bench test v5, %s, %s, servo id %d" % ("DRY RUN" if dry else "REAL", what, a.id))
    sign = a.pull_sign
    if a.torque_read and sign is None:
        if not dry:
            log("STOPPED: a real torque read needs --pull-sign +1 or -1"); LOG.close(); return 1
        sign = 1
    if dry:
        from sts3215_fake import FakeServo   # the pretend servo lives in its own file
        FAKE = FakeServo(a.id, phase=a.fake_phase, start=a.fake_start,
                         eeprom16=EEPROM_CAP if a.torque_read else a.fake_eeprom16,
                         keep_ok=not a.fake_forget,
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
        log("ping ok; torque off")
        if a.set_eeprom:
            set_eeprom(bus, dry)
            if dry and a.fake_power_cycle:
                log("DRY RUN: pretend 12 V cut and restored")
                FAKE.power_up()
                bus.write1(ADDR_TORQUE_EN, 0)
                check_power_cycle(bus)
        elif a.check_only:
            check_power_cycle(bus)
        elif a.torque_read:
            code = torque_read(bus, dry, sign, a.lever_mm, a.fake_grams)
        else:
            motion_test(bus, dry)
    except (Stop, KeyboardInterrupt, Exception) as e:
        echo_seen = isinstance(e, Echo)
        log("STOPPED: %s" % (e.__class__.__name__ if isinstance(e, KeyboardInterrupt) else e))
        code = 1
    finally:
        try:
            bus.write1(ADDR_TORQUE_EN, 0)
            log("torque OFF")
        except Echo:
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
