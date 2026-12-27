#!/usr/bin/env python3
"""Bench test of one Feetech STS3215 servo (12 V), for my wrists and neck.
Version 6 answers the review of v5: protection (19, 34, 35, 36) read and the
hold kept inside its time; 48 checked as loaded; each run asks that the one
before it passed; hold at 12.0 V +-0.1; mistyped grams asked again; reading
before the tare logged; load must reach the limit; voltage bit is not echo.

Needs: Python 3.8+, pyserial for a real run. Adapter Feetech FE-URT-1 at
  1,000,000 baud; port name and echo on no page I read (--port). Supply 12 V
  limited to 2 A. Servo body screwed to a plate or in a vice. Runs A to D:
  horn free, nothing in reach.
Why: sim/wrist_hollow.py v14 caps the servo at 440 (44 %) for its printed
  teeth, and needs 1.249 to 1.320 N m from it: 850 to 897 g at 150 mm.
  48 (limit, RAM) loads at power-up from 16 (EEPROM, factory 1000); 55 is
  the EEPROM lock. Protection: 36 overload %, initial 80; 35 time in 10 ms,
  initial 200; 34 torque after it, initial 20 %; 19 which are on, no initial
  given; status bit 5 load. Whether 36 is of full scale or of 16 is not said,
  so the hold is shorter than 35's time. Third-party sources:
  https://docs.waveshare.com/Memory_Map_Explanation/ST_Servo_Memory_Map_Explanation
  github.com/Mickael-Roger/python-st3215
Runs, in order:
  A --set-eeprom : torque off; 55=0, 16=440, 55=1; read back. No motion.
  B cut the 12 V for 10 s, switch on.
  C --check-only : asks B was done; 16 and 48 must both read 440.
  D (no flag)    : asks C passed; 48=200, 15 deg and back.
  E --torque-read --pull-sign +1|-1 : asks C and D passed. Stiff lever on
     the horn, pull point LEVER_MM out, level; scale hung above, short cord
     plumb to the lever. Reading with the lever hanging logged, then TARE.
     --pull-sign pulls the lever DOWN, known from run D. 48=440, goal
     PULL_DEG past the lever, hold, torque off, then the grams.
     Exit 0 in window, 2 out, 3 undecided. Writes no EEPROM.
OPEN: EEPROM endurance; torque or duty; gear friction at the tare.
Packet FF FF id len instr params sum; len = params+2; sum = ~(id..)&0xFF.
Default: dry run, pretend servo. A real run needs --real.
"""
import argparse, math, sys, time

# ---- Hard limits. Low on purpose for a first test. ----
TORQUE_LIMIT = 200      # 20 %, about 0.6 N m: enough for a free horn
MAX_TORQUE_LIMIT = 300  # refuse more than 30 % in the motion test
EEPROM_CAP = 440        # 44 %, the wrist's tooth limit (sim/wrist_hollow.py v14)
TARGET_DEG_S = 44.0     # wanted top speed
MAX_DEG_S = 90.0        # refuse a faster speed count
ACC = 10                # 87 deg/s^2; 0 means maximum
MOVE_DEG = 15.0         # the move away and back
MAX_MOVE_DEG = 20.0     # refuse a goal further from the start
RECHECK_STEPS = 12      # about 1 deg of movement between the questions stops the run
MAX_CURRENT_A = 1.0     # motion test: a free horn should draw far less
MAX_TEMP_C = 60
VOLT_MIN, VOLT_MAX = 10.0, 12.6  # under 10 V something is wrong with the supply
REPLY_TIMEOUT_S = 0.05
STEP_DEG = 0.087
STEPS_PER_S_PER_COUNT = {0: 50.0, 1: 1.0}  # phase bit 2 -> steps/s per speed count
COUNT_QUANTUM = {0: 1, 1: 50}

# ---- Run E, the torque reading ----
LEVER_MM = 150.0
LEVER_MIN_MM, LEVER_MAX_MM = 150.0, 200.0  # shorter would put 1.32 N m past the 1000 g scale
SCALE_MAX_G = 1000.0    # AWS-SR-1 range; the lever's part and the reading together must stay under it
TQ_MIN_NM, TQ_MAX_NM = 1.249, 1.320  # wrist_hollow v14 window
TQ_NEED_NM = 1.294      # 44 % of 2.94
PULL_DEG = 5.0          # goal this far past the lever
SLACK_DEG = 3.0         # the lever moving more than this: cord not holding, stop
HOLD_S = 1.5            # under the 2 s protection time (35 = 200), with 0.5 s to spare
HOLD_READ_S = 0.2       # several reads inside the hold
PROTECT_SPARE_S = 0.5   # 35 x 10 ms must exceed HOLD_S by this
HOLD_VOLT, HOLD_VOLT_TOL = 12.0, 0.1  # if 48 limits duty, 0.24 V eats the window's top
AT_LIMIT = 0.97         # mean load after the first read, as a share of 48
HOLD_MAX_CURRENT_A = 1.8  # under the supply's 2 A
G = 9.80665

ADDR_ID, ADDR_MAX_TORQUE, ADDR_PHASE, ADDR_PROT_ON = 5, 16, 18, 19
ADDR_HOLD_TQ, ADDR_PROT_TIME, ADDR_OVERLOAD = 34, 35, 36
ADDR_TORQUE_EN, ADDR_ACC, ADDR_GOAL = 40, 41, 42
ADDR_SPEED, ADDR_TQ_LIMIT, ADDR_LOCK, ADDR_POS = 46, 48, 55, 56
ADDR_LOAD, ADDR_VOLT, ADDR_TEMP, ADDR_CURRENT = 60, 62, 63, 69
STATUS_BITS = {1: "voltage", 2: "angle sensor", 4: "temperature", 8: "current",
               32: "load (overload protection may have come in)"}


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
    if b & ~sum(STATUS_BITS):
        names.append("undocumented 0x%02X" % (b & ~sum(STATUS_BITS)))
    return ", ".join(names)


def speed_plan(phase):
    unit = (phase >> 2) & 1
    per, q = STEPS_PER_S_PER_COUNT[unit], COUNT_QUANTUM[unit]
    count = max(q, int(round(TARGET_DEG_S / STEP_DEG / per / q)) * q)   # never 0
    deg_s = count * per * STEP_DEG
    if deg_s > MAX_DEG_S:
        raise Stop("speed count %d would be %.0f deg/s, above %.0f" % (count, deg_s, MAX_DEG_S))
    t = MOVE_DEG / deg_s + deg_s / (ACC * 8.7)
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
        if bytes(head) + bytes(rest) == sent:
            # a ping answered with status 1 equals the ping; an echo has a reply after it
            more = self.port.read(4)
            if len(more) == 4 and more[0] == 0xFF and more[1] == 0xFF:
                raise Echo("the packet came back, then a reply: the adapter echoes")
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
    m16, m48, lk = bus.read2(ADDR_MAX_TORQUE), bus.read2(ADDR_TQ_LIMIT), bus.read1(ADDR_LOCK)
    log("%s: 16 (EEPROM cap) %d, 48 (limit) %d, in 0.1 %%; lock (55) %d" % (when, m16, m48, lk))
    return m16, m48, lk


def close_lock(bus):
    bus.write1(ADDR_LOCK, 1)
    log("lock (55) = 1")


def set_eeprom(bus, dry):
    m16, m48, lk = limits(bus, "before")
    if m16 == EEPROM_CAP:
        log("16 already holds %d; nothing written to 16" % EEPROM_CAP)
        if lk != 1:
            close_lock(bus)
            if limits(bus, "after closing the lock")[2] != 1:
                raise Stop("the lock did not read back as 1")
        return
    confirm("Write %d to EEPROM 16, lock open for that one write? Torque stays off." % EEPROM_CAP, dry)
    if bus.read1(ADDR_TORQUE_EN) != 0:
        raise Stop("torque is on; no EEPROM write with torque on")
    bus.write1(ADDR_LOCK, 0)
    log("lock (55) = 0")
    try:
        bus.write2(ADDR_MAX_TORQUE, EEPROM_CAP)
        log("WRITE 16 = %d" % EEPROM_CAP)
    finally:
        close_lock(bus)   # even if the write failed
    m16, n48, lk = limits(bus, "after")
    if m16 != EEPROM_CAP or lk != 1:
        raise Stop("16 or the lock did not read back as written")
    log("48 was %d, now %d: %s" % (m48, n48, "changed by the write" if n48 != m48 else "unchanged"))
    log("NEXT: cut the 12 V supply for 10 s, switch it on, run with --check-only")


def check_power_cycle(bus, dry):
    confirm("Run B done: 12 V cut for 10 s since run A, nothing written since?", dry)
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
    cur = signed15(bus.read2(ADDR_CURRENT)) * 0.0065   # bit 15 as sign, Waveshare's SMS_STS.cpp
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
            raise Stop("goal not reached in %.1f s" % limit_s)
        time.sleep(0.02 if dry else 0.1)


def prepare(bus, ram_limit):
    """Start of D and E: 48 checked as loaded, before this program writes it."""
    m16, m48, lk = limits(bus, "at start, before any write but torque off")
    if m16 > EEPROM_CAP or m48 > EEPROM_CAP:
        raise Stop("16 = %d or 48 = %d as loaded is over the cap %d: run A, B and C first"
                   % (m16, m48, EEPROM_CAP))
    log("id reads %d" % bus.read1(ADDR_ID))
    phase = bus.read1(ADDR_PHASE)
    unit, count, deg_s, limit_s = speed_plan(phase)
    log("phase byte (18) = %d: speed unit %s, speed 0 means %s"
        % (phase, "0.0146 rpm" if unit else "0.732 rpm", "maximum" if phase & 8 else "stop"))
    log("speed count %d = %.0f deg/s; limit per move %.1f s" % (count, deg_s, limit_s))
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
        raise Stop("a write to 48, 46 or 41 switched torque on")


def torque_on_here(bus, start, dry):
    now = state(bus)[0]
    if abs(now - start) > RECHECK_STEPS:
        raise Stop("horn moved %d steps since it was first read" % (now - start))
    m16, m48, lk = limits(bus, "just before torque on")
    if m16 > EEPROM_CAP or m48 > EEPROM_CAP:
        raise Stop("16 = %d or 48 = %d is over the cap %d" % (m16, m48, EEPROM_CAP))
    bus.write2(ADDR_GOAL, enc15(now))  # goal = where it is, so torque on does not jump
    log("goal = start written; torque enable (40) now reads %d" % bus.read1(ADDR_TORQUE_EN))
    bus.write1(ADDR_TORQUE_EN, 1)
    log("torque ON")
    return now


def motion_test(bus, dry):
    confirm("Run C (--check-only) passed after a real cut of the supply?", dry)
    count, limit_s, lim = prepare(bus, TORQUE_LIMIT)
    start = state(bus)[0]
    confirm("Servo clamped, horn free, supply 12 V limited to 2 A?", dry)
    apply_settings(bus, lim, count)
    confirm("Torque on, %.0f deg and back? Hands off. No comms timeout: if this program dies, "
            "the servo holds at %.0f %% until the 12 V is cut." % (MOVE_DEG, lim / 10.0), dry)
    start = torque_on_here(bus, start, dry)
    step = int(round(MOVE_DEG / STEP_DEG))
    if start > 2048:
        step = -step                    # turn toward the middle
    goto(bus, start, start + step, limit_s, dry)
    goto(bus, start, start, limit_s, dry)
    log("DONE: %.1f deg and back" % MOVE_DEG)


def ask_grams(q, dry, fake_g, lo=0.0):
    """A mistyped figure is asked again."""
    if dry:
        log("DRY RUN, answering %.0f g: %s" % (fake_g, q))
        return fake_g
    while True:
        s = input(q + " Whole grams: ").strip().lower().rstrip("g").strip()
        try:
            g = float(s)
        except ValueError:
            print("not a number, again"); log("typed %r, not a number; asked again" % s); continue
        if lo < g <= SCALE_MAX_G:
            log("typed %.0f g" % g)
            return g
        print("outside %.0f..%.0f g, again" % (lo, SCALE_MAX_G))
        log("typed %.0f g, outside %.0f..%.0f; asked again" % (g, lo, SCALE_MAX_G))


def protection(bus):
    on, hold, t, ovl = (bus.read1(ADDR_PROT_ON), bus.read1(ADDR_HOLD_TQ),
                        bus.read1(ADDR_PROT_TIME), bus.read1(ADDR_OVERLOAD))
    log("protection: on bits (19) 0x%02X, holding torque (34) %d %%, time (35) %d = %.2f s, "
        "overload torque (36) %d %%" % (on, hold, t, t * 0.01, ovl))
    if t * 0.01 < HOLD_S + PROTECT_SPARE_S:
        raise Stop("protection time %.2f s too short for a %.1f s hold plus %.1f s"
                   % (t * 0.01, HOLD_S, PROTECT_SPARE_S))


def torque_read(bus, dry, sign, lever_mm, fake_g, fake_pre):
    if sign not in (1, -1):
        raise Stop("--pull-sign must be +1 or -1, the way that pulls the lever down")
    if not LEVER_MIN_MM <= lever_mm <= LEVER_MAX_MM:
        raise Stop("lever %.0f mm outside %.0f..%.0f mm" % (lever_mm, LEVER_MIN_MM, LEVER_MAX_MM))
    k = G * lever_mm / 1000.0
    lo_g, hi_g = math.ceil(TQ_MIN_NM / k * 1000.0), math.floor(TQ_MAX_NM / k * 1000.0)
    log("window at %.0f mm: %d to %d g (%.3f to %.3f N m)" % (lever_mm, lo_g, hi_g, TQ_MIN_NM, TQ_MAX_NM))
    confirm("Runs C and D passed on this servo, and --pull-sign was read from run D?", dry)
    count, limit_s, lim = prepare(bus, EEPROM_CAP)
    protection(bus)
    start = state(bus)[0]
    confirm("Lever on, pull point %.0f mm out, level; cord plumb from the AWS-SR-1; "
            "lever hanging, scale NOT yet tared?" % lever_mm, dry)
    pre = ask_grams("Scale reading with the lever hanging, before the tare.", dry, fake_pre)
    log("NOTE: with torque off the gears hold part of the lever; how much is unknown, not corrected")
    confirm("Scale now TARED (reads 0)? Supply 12.0 V limited to 2 A?", dry)
    apply_settings(bus, lim, count)
    confirm("Torque on, press at %.0f %% for %.1f s? Hands off. If the scale shows HOLD, "
            "give that figure." % (lim / 10.0, HOLD_S), dry)
    start = torque_on_here(bus, start, dry)
    if dry:
        FAKE.cord = None if FAKE_SLACK else float(start)
    goal = start + sign * int(round(PULL_DEG / STEP_DEG))
    if not 0 <= goal <= 4095:
        raise Stop("goal %d outside the servo's 0..4095" % goal)
    log("COMMAND goal %d steps (%.1f deg), %.0f deg past the lever" % (goal, goal * STEP_DEG, PULL_DEG))
    bus.write2(ADDR_GOAL, enc15(goal))
    t0, rows = time.time(), []
    while time.time() - t0 < HOLD_S:
        pos, load, volt, cur = state(bus, HOLD_MAX_CURRENT_A)
        if abs(pos - start) * STEP_DEG > SLACK_DEG:
            raise Stop("lever moved %.1f deg: the cord is slack or --pull-sign is the wrong way"
                       % ((pos - start) * STEP_DEG))
        if abs(volt - HOLD_VOLT) > HOLD_VOLT_TOL + 1e-6:
            raise Stop("supply %.1f V during the hold, outside %.1f +- %.1f V"
                       % (volt, HOLD_VOLT, HOLD_VOLT_TOL))
        rows.append((abs(load), volt, abs(cur)))
        time.sleep(0.02 if dry else HOLD_READ_S)
    bus.write1(ADDR_TORQUE_EN, 0)
    log("torque OFF")
    late = rows[1:]   # the first read comes before the lever presses
    if not late:
        raise Stop("one read only")
    mload = sum(r[0] for r in late) / len(late)
    log("hold: %d reads; after the first: load %.1f %% mean, %.1f %% least, %.2f V, %.3f A"
        % (len(rows), mload / 10.0, min(r[0] for r in late) / 10.0,
           sum(r[1] for r in late) / len(late), sum(r[2] for r in late) / len(late)))
    g = ask_grams("Steady scale reading during the hold.", dry, fake_g)
    nm = grams_to_nm(g, lever_mm)
    stall = nm / (lim / 1000.0)
    reg = int(TQ_NEED_NM / stall * 1000.0)   # rounded down, toward the teeth's side
    log("READING: %.0f g at %.0f mm = %.4f N m at %d; stall %.2f N m (listed 2.94)"
        % (g, lever_mm, nm, lim, stall))
    if pre + g >= SCALE_MAX_G:
        log("UNDECIDED: %.0f g before the tare plus %.0f g is over the scale's %.0f g" % (pre, g, SCALE_MAX_G))
        return 3
    if mload < AT_LIMIT * lim:
        log("UNDECIDED: load %.1f %%, under %.0f %% of %d: not at the limit"
            % (mload / 10.0, AT_LIMIT * 100, lim))
        return 3
    if TQ_MIN_NM <= nm <= TQ_MAX_NM:
        log("IN WINDOW: %d holds for this servo at %.1f V" % (lim, HOLD_VOLT))
        return 0
    log("OUT OF WINDOW: %d does not hold; %d would give %.3f N m by this reading. "
        "Rework the wrist from it before writing 16 again" % (lim, reg, TQ_NEED_NM))
    return 2


FAKE_SLACK = False


def main(argv=None):
    global LOG, FAKE, FAKE_SLACK
    ap = argparse.ArgumentParser()
    ap.add_argument("--real", action="store_true")
    ap.add_argument("--port", default=None)
    ap.add_argument("--id", type=int, default=1)
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--set-eeprom", action="store_true")
    mode.add_argument("--check-only", action="store_true")
    mode.add_argument("--torque-read", action="store_true")
    ap.add_argument("--pull-sign", type=int, default=None)
    ap.add_argument("--lever-mm", type=float, default=LEVER_MM)
    # dry run only: how the pretend servo misbehaves
    ap.add_argument("--fake-phase", type=int, default=0)
    ap.add_argument("--fake-start", type=int, default=2048)
    ap.add_argument("--fake-eeprom16", type=int, default=None)
    ap.add_argument("--fake-forget", action="store_true")
    ap.add_argument("--fake-power-cycle", action="store_true")
    ap.add_argument("--fake-enable-on", type=int, default=ADDR_GOAL)
    ap.add_argument("--fake-echo", action="store_true")
    ap.add_argument("--fake-volt-fault", action="store_true")
    ap.add_argument("--fake-nudge", type=int, default=0)
    ap.add_argument("--fake-real-unit", type=float, default=None)
    ap.add_argument("--fake-grams", type=float, default=880.0)
    ap.add_argument("--fake-pre", type=float, default=60.0)
    ap.add_argument("--fake-weak", type=int, default=None)
    ap.add_argument("--fake-prot-time", type=int, default=200)
    ap.add_argument("--fake-volt", type=int, default=120)
    ap.add_argument("--fake-slack", action="store_true")
    a = ap.parse_args(argv)
    dry = not a.real
    FAKE_SLACK = a.fake_slack
    assert 0 < TORQUE_LIMIT <= MAX_TORQUE_LIMIT <= EEPROM_CAP and ACC > 0
    assert MOVE_DEG <= MAX_MOVE_DEG and SLACK_DEG < PULL_DEG
    assert grams_to_nm(SCALE_MAX_G, LEVER_MIN_MM) > TQ_MAX_NM * 1.05   # scale covers window +5 %
    assert HOLD_S + PROTECT_SPARE_S <= 2.0   # the table's initial protection time
    LOG = open("sts3215_test_%s.log" % time.strftime("%Y%m%d_%H%M%S"), "a")
    what = ("set eeprom" if a.set_eeprom else "check only" if a.check_only
            else "torque read" if a.torque_read else "motion test")
    log("STS3215 bench test v6, %s, %s, servo id %d" % ("DRY RUN" if dry else "REAL", what, a.id))
    sign = a.pull_sign
    if a.torque_read and sign is None:
        if not dry:
            log("STOPPED: a real torque read needs --pull-sign +1 or -1"); LOG.close(); return 1
        sign = 1
    if dry:
        from sts3215_fake import FakeServo
        e16 = a.fake_eeprom16
        if e16 is None:
            e16 = EEPROM_CAP if (a.torque_read or a.check_only) else 1000
        FAKE = FakeServo(a.id, phase=a.fake_phase, start=a.fake_start, eeprom16=e16,
                         keep_ok=not a.fake_forget,
                         enable_on=None if a.fake_enable_on < 0 else a.fake_enable_on,
                         echo=a.fake_echo, nudge=a.fake_nudge, real_unit=a.fake_real_unit,
                         weak=a.fake_weak, prot_time=a.fake_prot_time, volt=a.fake_volt,
                         volt_fault=a.fake_volt_fault)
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
                check_power_cycle(bus, dry)
        elif a.check_only:
            check_power_cycle(bus, dry)
        elif a.torque_read:
            code = torque_read(bus, dry, sign, a.lever_mm, a.fake_grams, a.fake_pre)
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
            log("torque off not confirmed, the adapter echoes: CUT THE 12 V SUPPLY")
        except Exception as e:
            log("torque off not confirmed (%s)%s: CUT THE 12 V SUPPLY"
                % (e, ", the adapter echoes" if echo_seen else ""))
        port.close()
        LOG.close()
    return code


if __name__ == "__main__":
    sys.exit(main())
