#!/usr/bin/env python3
"""Bench test of one Feetech STS3215 servo (12 V), for my wrists and neck.
v7 answers the v6 review: 1.5 s press, every answer logged, two-way tare,
load on the last second, scale hand test, real reload in C, sign from D.
Needs: Python 3.8+, pyserial (real run). Feetech FE-URT-1 at 1,000,000 baud,
  port and echo on no page I read (--port). 12 V supply limited to 2 A. Servo
  screwed to a plate or in a vice; runs A-D horn free. AWS-SR-1 scale and one
  known weight of 300-900 g.
Why: sim/wrist_hollow.py v14 caps the servo at 440 (44 %) for its teeth and
  needs 1.249-1.320 N m: 850-897 g at 150 mm. 48 (RAM limit) loads from 16
  (EEPROM, factory 1000) at power-up; 55 lock. Protection 19/34/35/36: is 36
  of full scale or of 16? Not said, so the press stays inside 35's time.
  docs.waveshare.com/Memory_Map_Explanation/ST_Servo_Memory_Map_Explanation
  github.com/Mickael-Roger/python-st3215
Runs: A --set-eeprom (16=440, then 48=200, no motion). B cut 12 V for 10 s.
  C --check-only (16 and 48 read 440). D no flag (48=200, 15 deg and back).
  E --torque-read --pull-sign +1|-1: stiff lever on the horn, pull point
  LEVER_MM out, level, scale above, short cord plumb; tare; press at 440;
  exit 0 in window, 2 out, 3 undecided. Writes no EEPROM.
OPEN: EEPROM endurance; duty; how fast the load comes up at the stall.
Default: dry run on a pretend servo; --real for the bench.
"""
import argparse, math, sys, time

# ---- Hard limits. Low on purpose for a first test. ----
TORQUE_LIMIT = 200      # 20 %, about 0.6 N m: enough for a free horn
MAX_TORQUE_LIMIT = 300  # refuse over 30 % in run D
EEPROM_CAP = 440        # 44 %, the wrist's tooth limit (sim/wrist_hollow.py v14)
STALL_NM = 2.94         # listed stall at 12 V (robotshop page)
TARGET_DEG_S = 44.0
MAX_DEG_S = 90.0        # refuse faster
ACC = 10                # 87 deg/s^2; 0 means maximum
MOVE_DEG = 15.0
MAX_MOVE_DEG = 20.0     # refuse a goal further from the start
RECHECK_STEPS = 12      # 1 deg drift stops
MAX_CURRENT_A = 1.0     # motion test: a free horn should draw far less
MAX_TEMP_C = 60
VOLT_MIN, VOLT_MAX = 10.0, 12.6  # supply fault
REPLY_TIMEOUT_S = 0.05
STEP_DEG = 0.087
STEPS_PER_S_PER_COUNT = {0: 50.0, 1: 1.0}  # by phase bit 2
COUNT_QUANTUM = {0: 1, 1: 50}

# ---- Run E, the torque reading ----
LEVER_MM = 150.0
LEVER_MIN_MM, LEVER_MAX_MM = 150.0, 200.0  # shorter: 1.32 N m is past the scale
SCALE_MAX_G = 1000.0    # AWS-SR-1 range
SCALE_TOL = 0.01        # hand test: within 1 %, a fifth of the window
SCALE_ZERO_G = 2.0      # hand test: back to 2 g of zero, weight off
KNOWN_MIN_G, KNOWN_MAX_G = 300.0, 900.0
TQ_MIN_NM, TQ_MAX_NM = 1.249, 1.320  # wrist_hollow v14 window
TQ_NEED_NM = 1.294      # 44 % of 2.94
PULL_DEG = 5.0          # goal this far past the lever
SLACK_DEG = 3.0         # lever moving more: cord not holding
HOLD_S = 1.5            # press length from the goal write to torque off
PRESS_OVER_S = 0.15     # one read and torque off past HOLD_S
LAST_S = 1.0            # load rule on the reads of the last 1 s
LAST_MIN_READS = 3
HOLD_READ_S = 0.2       # gap between reads inside the press
PROTECT_SPARE_S = 0.5   # 35 x 10 ms must exceed HOLD_S by this
HOLD_VOLT, HOLD_VOLT_TOL = 12.0, 0.1  # 0.24 V would eat the window's top
AT_LIMIT = 0.97         # mean load of the last second, as a share of 48
HOLD_MAX_CURRENT_A = 1.8  # under 2 A
G = 9.80665

ADDR_ID, ADDR_MAX_TORQUE, ADDR_PHASE, ADDR_PROT_ON = 5, 16, 18, 19
ADDR_HOLD_TQ, ADDR_PROT_TIME, ADDR_OVERLOAD = 34, 35, 36
ADDR_TORQUE_EN, ADDR_ACC, ADDR_GOAL = 40, 41, 42
ADDR_SPEED, ADDR_TQ_LIMIT, ADDR_LOCK, ADDR_POS = 46, 48, 55, 56
ADDR_LOAD, ADDR_VOLT, ADDR_TEMP, ADDR_CURRENT = 60, 62, 63, 69
STATUS_BITS = {1: "voltage", 2: "angle sensor", 4: "temperature", 8: "current",
               32: "load (overload protection?)"}

class Stop(Exception):
    pass

LOG = None
FAKE = None   # the pretend servo, in a dry run only
FAKE_SLACK = False
FAKE_ANS = {}  # dry run answers to typed questions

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
        names.append("other 0x%02X" % b)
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
            more = self.port.read(4)
            if len(more) == 4 and more[0] == 0xFF and more[1] == 0xFF:
                raise Stop("my packet came back, then a reply: the adapter echoes")
            raise Stop("only my own packet came back: no servo answered (supply, id?), "
                       "or a ping answered with status 1 (voltage)")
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
    log("%s: 16 = %d, 48 = %d, 55 = %d" % (when, m16, m48, lk))
    return m16, m48, lk

def close_lock(bus):
    bus.write1(ADDR_LOCK, 1)
    log("lock (55) = 1")

def typed(q, dry, key, fake):
    """Every question and answer is logged."""
    if dry:
        a = FAKE_ANS.get(key, fake)
        log("DRY RUN, answering %r: %s" % (a, q))
        return str(a)
    log("ASKED: " + q)
    a = input(q + " ").strip()
    log("ANSWER typed: %r" % a)
    return a

def confirm(q, dry):
    if dry and FAKE is not None:
        FAKE.question()
    if typed(q + " Type yes:", dry, "yes", "yes").lower() != "yes":
        raise Stop("not confirmed at the keyboard")

def set_eeprom(bus, dry):
    m16, m48, lk = limits(bus, "before")
    if m16 == EEPROM_CAP:
        log("16 already holds %d; nothing written to 16" % EEPROM_CAP)
        if lk != 1:
            close_lock(bus)
            if limits(bus, "after closing the lock")[2] != 1:
                raise Stop("the lock did not read back as 1")
    else:
        confirm("Write %d to EEPROM 16, lock open for that write? Torque off." % EEPROM_CAP, dry)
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
    # 48 is set apart from 440 in RAM, so 440 after the cut can only come from EEPROM
    bus.write2(ADDR_TQ_LIMIT, TORQUE_LIMIT)
    if bus.read2(ADDR_TQ_LIMIT) != TORQUE_LIMIT or bus.read1(ADDR_TORQUE_EN) != 0:
        raise Stop("48 not %d, or torque on" % TORQUE_LIMIT)
    log("48 = %d in RAM; after the cut it must read %d from 16. NEXT: cut 12 V for 10 s, "
        "then --check-only" % (TORQUE_LIMIT, EEPROM_CAP))

def check_power_cycle(bus, dry):
    confirm("Run B done: 12 V cut for 10 s since run A, nothing written since?", dry)
    m16, m48, lk = limits(bus, "after power-up")
    if m48 == TORQUE_LIMIT:
        raise Stop("48 still %d: the supply was not cut" % TORQUE_LIMIT)
    if m16 != EEPROM_CAP or m48 != EEPROM_CAP:
        raise Stop("power-cycle check FAILED: 16 = %d, 48 = %d" % (m16, m48))
    log("power-cycle check PASSED: 16 and 48 both %d after power-up" % EEPROM_CAP)

def state(bus, max_a=MAX_CURRENT_A):
    pos = signed15(bus.read2(ADDR_POS))
    raw = bus.read2(ADDR_LOAD)
    load = -(raw & 0x3FF) if raw & 0x400 else raw
    volt = bus.read1(ADDR_VOLT) / 10.0
    temp = bus.read1(ADDR_TEMP)
    cur = signed15(bus.read2(ADDR_CURRENT)) * 0.0065   # bit 15 as sign, Waveshare's SMS_STS.cpp
    log("  pos %d (%.1f deg), load %.1f %%, %.1f V, %d C, %.3f A"
        % (pos, pos * STEP_DEG, load / 10.0, volt, temp, cur))
    if abs(cur) > max_a:
        raise Stop("current %.3f A beyond %.1f A" % (cur, max_a))
    if temp > MAX_TEMP_C:
        raise Stop("temperature %d C above %d C" % (temp, MAX_TEMP_C))
    if not VOLT_MIN <= volt <= VOLT_MAX:
        raise Stop("supply %.1f V outside %.1f..%.1f V" % (volt, VOLT_MIN, VOLT_MAX))
    return pos, load, volt, cur

def goto(bus, start, goal, limit_s, dry):
    if abs(goal - start) * STEP_DEG > MAX_MOVE_DEG:
        raise Stop("goal %d too far from start" % goal)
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
            raise Stop("goal not reached")
        time.sleep(0.02 if dry else 0.1)

def prepare(bus, exact):
    m16, m48, lk = limits(bus, "as loaded")
    if m16 > EEPROM_CAP or m48 > EEPROM_CAP:
        raise Stop("16 = %d or 48 = %d over %d: run A, B, C first" % (m16, m48, EEPROM_CAP))
    if exact and (m16 != EEPROM_CAP or m48 != EEPROM_CAP):
        raise Stop("16 = %d, 48 = %d: run E needs %d" % (m16, m48, EEPROM_CAP))
    log("id reads %d" % bus.read1(ADDR_ID))
    phase = bus.read1(ADDR_PHASE)
    unit, count, deg_s, limit_s = speed_plan(phase)
    log("phase (18) %d; speed count %d = %.0f deg/s; %.1f s a move" % (phase, count, deg_s, limit_s))
    return count, limit_s

def apply_settings(bus, ram_limit, count):
    log("SET 48 = %d, speed %d, acc %d" % (ram_limit, count, ACC))
    bus.write2(ADDR_TQ_LIMIT, ram_limit)
    bus.write2(ADDR_SPEED, count)
    bus.write1(ADDR_ACC, ACC)
    rb = (bus.read2(ADDR_TQ_LIMIT), bus.read2(ADDR_SPEED), bus.read1(ADDR_ACC))
    if rb != (ram_limit, count, ACC):
        raise Stop("48, 46, 41 read back %r" % (rb,))
    en = bus.read1(ADDR_TORQUE_EN)
    if en != 0:
        raise Stop("torque enable reads %d after 48, 46, 41" % en)

def torque_on_here(bus, start):
    now = state(bus)[0]
    if abs(now - start) > RECHECK_STEPS:
        raise Stop("horn moved %d steps since first read" % (now - start))
    m16, m48, lk = limits(bus, "just before torque on")
    if m16 > EEPROM_CAP or m48 > EEPROM_CAP:
        raise Stop("16 = %d or 48 = %d is over the cap %d" % (m16, m48, EEPROM_CAP))
    bus.write2(ADDR_GOAL, enc15(now))  # goal = where it is, so torque on does not jump
    bus.write1(ADDR_TORQUE_EN, 1)
    log("torque ON")
    return now

def motion_test(bus, dry):
    confirm("Run C (--check-only) passed after a real cut of the supply?", dry)
    count, limit_s = prepare(bus, False)
    start = state(bus)[0]
    confirm("Servo clamped, horn free, supply 12 V limited to 2 A?", dry)
    apply_settings(bus, TORQUE_LIMIT, count)
    confirm("Torque on, %.0f deg and back? Hands off. If this program dies the servo "
            "holds until the 12 V is cut." % MOVE_DEG, dry)
    start = torque_on_here(bus, start)
    step = int(round(MOVE_DEG / STEP_DEG))
    if start > 2048:
        step = -step                    # turn toward the middle
    goto(bus, start, start + step, limit_s, dry)
    while True:
        w = typed("Facing the horn, did it just turn cw or ccw (goal %+d steps)?" % step,
                  dry, "turn", "cw").lower()
        if w in ("cw", "ccw"):
            break
    rising = w if step > 0 else {"cw": "ccw", "ccw": "cw"}[w]
    log("SIGN: a rising goal turns the horn %s, facing it" % rising)
    goto(bus, start, start, limit_s, dry)
    log("DONE. E: --pull-sign +1 if %s pulls the lever down" % rising)

def ask_grams(q, dry, key, fake_g, lo=0.0, hi=SCALE_MAX_G, over_ok=False):
    while True:
        s = typed(q + " Whole grams%s:" % (", or over" if over_ok else ""), dry, key, fake_g)
        s = s.lower().rstrip("g").strip()
        if over_ok and s == "over":
            return float("inf")
        try:
            g = float(s)
        except ValueError:
            log("not a number; asked again"); continue
        if lo <= g <= hi:
            return g
        log("outside %.0f..%.0f g; asked again" % (lo, hi))

def scale_test(dry):
    known = ask_grams("Scale hand test. Mass marked on the known weight.", dry, "known", 500.0,
                      KNOWN_MIN_G, KNOWN_MAX_G)
    confirm("Hook empty, scale zeroed. Hang the weight on the hook by hand, count 1.5 s, "
            "note the figure shown then, lift the weight off.", dry)
    shown = ask_grams("Figure shown at 1.5 s.", dry, "shown", known, over_ok=True)
    zero = ask_grams("Figure shown 3 s after the weight came off.", dry, "zero", 0.0)
    log("scale: %.0f g at 1.5 s for %.0f g; %.0f g after" % (shown, known, zero))
    if abs(shown - known) > SCALE_TOL * known:
        raise Stop("scale off by over 1 % in 1.5 s: too slow, or it holds a figure")
    if zero > SCALE_ZERO_G:
        raise Stop("scale did not let go of the figure")

def protection(bus):
    on, hold, t, ovl = (bus.read1(ADDR_PROT_ON), bus.read1(ADDR_HOLD_TQ),
                        bus.read1(ADDR_PROT_TIME), bus.read1(ADDR_OVERLOAD))
    log("protection: 19 0x%02X, 34 %d %%, 35 %d = %.2f s, 36 %d %%" % (on, hold, t, t * 0.01, ovl))
    if t * 0.01 < HOLD_S + PROTECT_SPARE_S:
        raise Stop("protection time %.2f s too short" % (t * 0.01))

def torque_read(bus, dry, sign, lever_mm):
    if sign not in (1, -1):
        raise Stop("--pull-sign must be +1 or -1")
    if not LEVER_MIN_MM <= lever_mm <= LEVER_MAX_MM:
        raise Stop("lever %.0f mm outside %.0f..%.0f mm" % (lever_mm, LEVER_MIN_MM, LEVER_MAX_MM))
    k = G * lever_mm / 1000.0
    lo_g, hi_g = math.ceil(TQ_MIN_NM / k * 1000.0), math.floor(TQ_MAX_NM / k * 1000.0)
    log("window at %.0f mm: %d to %d g" % (lever_mm, lo_g, hi_g))
    confirm("Runs C and D passed, --pull-sign from run D's SIGN line?", dry)
    count, limit_s = prepare(bus, True)
    protection(bus)
    scale_test(dry)
    start = state(bus)[0]
    confirm("Lever on, pull point %.0f mm out, level, cord plumb, not tared?" % lever_mm, dry)
    # gears resist motion: let down and lifted lie either side of the lever's pull
    down = ask_grams("Lower the scale by its ring till the lever hangs on the cord.", dry, "down", 50.0)
    up = ask_grams("Raise the scale by its ring a little, lifting the lever.", dry, "up", 70.0)
    pre = ask_grams("Let it hang as it will be tared. Reading.", dry, "pre", 60.0)
    if up < down:
        raise Stop("lifted under let down: read both again")
    lever_g, gear_g = (down + up) / 2.0, (up - down) / 2.0
    log("lever pulls %.1f g (mean), gears hold %.1f g (half the gap), %.0f g at the tare"
        % (lever_g, gear_g, pre))
    confirm("Scale now TARED (reads 0)? Supply 12.0 V limited to 2 A?", dry)
    apply_settings(bus, EEPROM_CAP, count)
    confirm("Torque on, press at %.0f %% for %.1f s? Hands off. Read the scale near the end"
            " of the press." % (EEPROM_CAP / 10.0, HOLD_S), dry)
    start = torque_on_here(bus, start)
    if dry:
        FAKE.cord = None if FAKE_SLACK else float(start)
    goal = start + sign * int(round(PULL_DEG / STEP_DEG))
    if not 0 <= goal <= 4095:
        raise Stop("goal %d outside the servo's 0..4095" % goal)
    log("COMMAND goal %d steps, %.0f deg past the lever" % (goal, PULL_DEG))
    bus.write2(ADDR_GOAL, enc15(goal))
    t0, rows = time.time(), []
    while time.time() - t0 < HOLD_S:
        pos, load, volt, cur = state(bus, HOLD_MAX_CURRENT_A)
        if abs(pos - start) * STEP_DEG > SLACK_DEG:
            raise Stop("lever moved %.1f deg: cord slack or --pull-sign wrong"
                       % ((pos - start) * STEP_DEG))
        if abs(volt - HOLD_VOLT) > HOLD_VOLT_TOL + 1e-6:
            raise Stop("supply %.2f V in the press" % volt)
        rows.append((time.time() - t0, abs(load), volt, abs(cur)))
        left = HOLD_S - (time.time() - t0)
        if left > 0:
            time.sleep(min(0.02 if dry else HOLD_READ_S, left))   # never past the press
    bus.write1(ADDR_TORQUE_EN, 0)
    press = time.time() - t0
    log("torque OFF after a press of %.2f s" % press)
    if press > HOLD_S + PRESS_OVER_S:
        raise Stop("press lasted %.2f s, over %.2f s" % (press, HOLD_S + PRESS_OVER_S))
    late = [r for r in rows if r[0] >= HOLD_S - LAST_S]
    if len(late) < LAST_MIN_READS:
        raise Stop("%d reads in the last second" % len(late))
    mload = sum(r[1] for r in late) / len(late)
    mvolt = sum(r[2] for r in late) / len(late)
    log("press %d reads; last %.1f s %d: load %.1f %% mean, %.1f %% least, %.2f V, %.3f A"
        % (len(rows), LAST_S, len(late), mload / 10.0, min(r[1] for r in late) / 10.0,
           mvolt, sum(r[3] for r in late) / len(late)))
    g = ask_grams("Scale reading near the end of the press.", dry, "press", 880.0, over_ok=True)
    if pre + g >= SCALE_MAX_G:
        log("UNDECIDED: %.0f g at the tare + %.0f g reaches the scale's %.0f g"
            % (pre, g, SCALE_MAX_G))
        return 3
    servo_g = g + pre - lever_g
    nm = grams_to_nm(servo_g, lever_mm)
    stall = nm / (EEPROM_CAP / 1000.0)
    log("READING: %.0f g + %.0f g at the tare - %.1f g lever = %.1f g at %.0f mm = %.4f N m at %d"
        " (%.4f to %.4f by the gears' part); stall %.2f N m (listed %.2f)"
        % (g, pre, lever_g, servo_g, lever_mm, nm, EEPROM_CAP, grams_to_nm(servo_g - gear_g, lever_mm),
           grams_to_nm(servo_g + gear_g, lever_mm), stall, STALL_NM))
    if mload < AT_LIMIT * EEPROM_CAP:
        log("UNDECIDED: load %.1f %% in the last second, under %.0f %% of %d"
            % (mload / 10.0, AT_LIMIT * 100, EEPROM_CAP))
        return 3
    if TQ_MIN_NM <= nm <= TQ_MAX_NM:
        log("IN WINDOW: %d holds for this servo at %.2f V" % (EEPROM_CAP, mvolt))
        return 0
    reg = int(TQ_NEED_NM / stall * 1000.0) if stall > 0 else 10**6   # rounded down
    log("OUT OF WINDOW: %d does not hold at %.2f V; %s gives %.3f N m by it. Rework the wrist "
        "first" % (EEPROM_CAP, mvolt, reg if reg <= 1000 else "no setting to 1000", TQ_NEED_NM))
    return 2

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
    # dry run only: pretend servo k=v (FakeServo's arguments, slack=1, power_cycle=1)
    # and typed answers k=v (yes, turn, known, shown, zero, down, up, pre, press)
    ap.add_argument("--fake", action="append", default=[])
    ap.add_argument("--fake-answer", action="append", default=[])
    a = ap.parse_args(argv)
    dry = not a.real
    fk = {k: float(v) for k, v in (kv.split("=", 1) for kv in a.fake)}
    FAKE_SLACK = bool(fk.pop("slack", 0))
    FAKE_ANS.clear()
    FAKE_ANS.update(kv.split("=", 1) for kv in a.fake_answer)
    assert 0 < TORQUE_LIMIT <= MAX_TORQUE_LIMIT <= EEPROM_CAP and ACC > 0
    assert MOVE_DEG <= MAX_MOVE_DEG and SLACK_DEG < PULL_DEG
    assert TQ_MIN_NM < TQ_NEED_NM < TQ_MAX_NM
    assert abs(TQ_NEED_NM - EEPROM_CAP / 1000.0 * STALL_NM) < 0.001
    assert grams_to_nm(SCALE_MAX_G, LEVER_MIN_MM) > TQ_MAX_NM * 1.05   # scale covers it
    assert HOLD_S + PROTECT_SPARE_S <= 2.0 and PRESS_OVER_S < PROTECT_SPARE_S
    assert 0.9 <= AT_LIMIT < 1.0 and 0 < HOLD_VOLT_TOL <= 0.1 and LAST_S < HOLD_S
    LOG = open("sts3215_test_%s.log" % time.strftime("%Y%m%d_%H%M%S"), "a")
    what = ("set eeprom" if a.set_eeprom else "check only" if a.check_only
            else "torque read" if a.torque_read else "motion test")
    log("STS3215 bench test v7, %s, %s, servo id %d" % ("DRY RUN" if dry else "REAL", what, a.id))
    sign = a.pull_sign
    if a.torque_read and sign is None:
        if not dry:
            log("STOPPED: needs --pull-sign"); LOG.close(); return 1
        sign = 1
    if dry:
        from sts3215_fake import FakeServo
        fk = {k: (v if k == "real_unit" else int(v)) for k, v in fk.items()}
        fk.setdefault("eeprom16", EEPROM_CAP if (a.torque_read or a.check_only) else 1000)
        cyc = fk.pop("power_cycle", 0)
        FAKE = FakeServo(a.id, **fk)
        port = FAKE
    else:
        if not a.port:
            log("STOPPED: needs --port"); LOG.close(); return 1
        import serial
        port = serial.Serial(a.port, 1000000, timeout=REPLY_TIMEOUT_S)
    bus = Bus(port, a.id)
    code = 0
    try:
        bus.ping()
        bus.write1(ADDR_TORQUE_EN, 0)   # torque off before anything else
        log("ping ok; torque off")
        if a.set_eeprom:
            set_eeprom(bus, dry)
            if dry and cyc:
                log("DRY RUN: pretend 12 V cut and restored")
                FAKE.power_up()
                bus.write1(ADDR_TORQUE_EN, 0)
                check_power_cycle(bus, dry)
        elif a.check_only:
            check_power_cycle(bus, dry)
        elif a.torque_read:
            code = torque_read(bus, dry, sign, a.lever_mm)
        else:
            motion_test(bus, dry)
    except (Stop, KeyboardInterrupt, Exception) as e:
        log("STOPPED: %s" % (e.__class__.__name__ if isinstance(e, KeyboardInterrupt) else e))
        code = 1
    finally:
        try:
            bus.write1(ADDR_TORQUE_EN, 0)
            log("torque OFF")
        except Exception as e:
            log("torque off not confirmed (%s): CUT THE 12 V SUPPLY" % e)
        port.close()
        LOG.close()
    return code


if __name__ == "__main__":
    sys.exit(main())
