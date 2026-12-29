#!/usr/bin/env python3
"""Gear coupon: how much load my printed 28 tooth wrist gear takes before its teeth mark.

No motor. A person cranks a steel pinion; the coupon lifts a weight on a line round its
drum, in steps. The program asks, logs and sums; the person decides what is safe.

v8, for gear_rig v9: ratchet 30 teeth; Y 0.352; knot 17.2 kg; slip 1.70 N m at the
largest drum; line floor 0.391 mm; crank forward 2.6 degrees before the pawl lifts.
Exit 0 PASSES, 2 other result, 1 stop.

NEEDS: Python 3.8+, rig of gear_rig v9, coupon m1 z28 face 5 with drum, 10 mm rig
coupon, AWS-SR-1, H-110, fixed hook, tray, blocks, bar clamp, calliper. Line: 20
turns side by side on an 8 mm rod under 2 kg; --drum-for first.
Rule: 0.70 N m <= 40 % of the first torque that marks, scaled to 15 mm.
Run: gear_coupon.py [--real] [--selftest] [--drum-for WIDTH_OF_20_TURNS]
"""
import argparse, datetime, math, platform, random, sys

G = 9.81
R_GEAR_MM = 14.0  # 28 teeth, module 1
RATIO = 20 / 28  # pinion to coupon
Y_LEWIS = 0.352  # as the wrist file
FACE_WRIST_MM = 15.0
NEED_NM, RULE = 0.70, 0.40
MEAS = 0.01  # a pass holds with 1 % off
STEPS = [0.20, 0.30, 0.40, 0.50, 0.60, 0.70, 0.80, 0.90, 0.98, 1.05, 1.15, 1.30]
LINE_STEP = STEPS.index(0.98)  # first share that can pass
PINION_TURNS = 2
TURNS_MEASURED = 20
MEASURE_KG = 2.0
LINE_LO, LINE_HI = 0.391, 0.80  # lip >= 2 lines
FLANGE_R = 15.0
LIP_LINES = 2.0
DRUM_TOL = 0.10  # mm under plan allowed
DRUM_ROUND = 0.05
DRUM_MPA = 10.0
FENCE_CAP = 0.85
COUPON_FACE = 5.0
RATCHET_TEETH = 30  # gear_rig v9
SETDOWN_DEG = 2.6  # face over nose 0.93 mm
GIVE_MIN, GIVE_MAX = 1.9, 5.0  # mm
KNOT_KG = 17.2  # fixed hook, 1 minute (gear_rig v9)
KNOT_SHARE = 0.60  # of the line's rating
CORD_SHARE = 0.5
CRANK_DEFAULT = 100.0
LEVEL_DEG = 5
RIG_FACE = 10.0
SMALL = {"name": "AWS-SR-1", "top": 1000.0, "step": 1.0, "kg": False}
BIG = {"name": "AWS H-110", "top": 50000.0, "step": 20.0, "kg": True}
OVER, UNDER = 0.01, 0.01
TRAY_MM = 20

class Stop(Exception):
    pass

def stress(t_nm, face):
    return t_nm * 1000 / R_GEAR_MM / (face * Y_LEWIS)

LIMIT15 = 25.0 * FACE_WRIST_MM * Y_LEWIS * R_GEAR_MM / 1000  # 1.848 N m
LAST_NM = STEPS[-1] * LIMIT15 * COUPON_FACE / FACE_WRIST_MM  # 0.801 N m

def fence_nm(drum, line):
    return min(FENCE_CAP, DRUM_MPA * drum * line * (drum + line / 2) / 1000)

def drum_exact(line):
    # 10 d r (r + d/2) = 1000 T
    b, c = line / 2, -1000 * LAST_NM / (DRUM_MPA * line)
    return (-b + math.sqrt(b * b - 4 * c)) / 2

def drum_top(line):
    return FLANGE_R - LIP_LINES * line

def drum_plan(line):
    up = math.ceil(drum_exact(line) / DRUM_ROUND - 1e-9) * DRUM_ROUND
    return min(up, drum_top(line))

def lip(drum, line):
    return (FLANGE_R - drum) / line

def run_back(r):
    return 2 * math.pi * r * RATIO / RATCHET_TEETH

def catch(r, give):
    return 1 + math.sqrt(1 + 2 * run_back(r) / give)

R_MAX = drum_top(LINE_LO) + LINE_LO / 2
SLIP_NM = catch(R_MAX, GIVE_MIN) * FENCE_CAP * RATIO  # 1.70 N m

class Log:
    def __init__(self, path):
        self.f, self.path = open(path, "w"), path

    def say(self, t):
        print(t)
        self.f.write(t + "\n")
        self.f.flush()

class Person:
    def ask(self, q):
        return input(q + " ").strip()

class Pretend:
    def __init__(self, marks_at, seed=1, empty=0.0, hanger=150.0, give=3.0, slips=False,
                 catch_step=None, knot_slips=False, width="9.0", drum="", setup="yes"):
        self.marks_at, self.rnd = marks_at, random.Random(seed)
        self.empty, self.hanger, self.give = empty, hanger, give
        self.slips, self.catch_step, self.knot_slips = slips, catch_step, knot_slips
        self.width, self.drum, self.setup = width, drum, setup
        self.pending, self.target, self.sum, self.sc = [], 0, 0, SMALL
        self.s, self.step = 0.0, 0

    def expect(self, g, sc):
        self.sc = sc
        n = max(1, math.ceil(g / (0.95 * sc["top"])))
        self.pending, self.target, self.sum = [g / n] * n, g, 0

    def ask(self, q):
        k = " ".join(w.strip(":,") for w in q.split()[:2])
        fixed = {"Part code": "PRETEND-20T", "Width of": self.width, "Drum face": self.drum,
                 "Pinion face": "", "Crank radius": "", "Line rated": "29.5", "Smallest step": "0.02"}
        if k in fixed:
            return fixed[k]
        if k == "Scale empty":
            return "%.3f" % (self.empty / 1000) if "kg" in q else "%.0f" % self.empty
        if k == "Hanger on":
            return "%.0f" % self.hanger
        if k == "Height with":
            return "100.0" if "only" in q else "%.1f" % (100 - self.give)
        yes = {"pinion turn": self.slips, "knot move": self.knot_slips, "Marks on": self.s >= self.marks_at,
               "pawl catch": self.step == self.catch_step}
        for w, v in yes.items():
            if w in q:
                return "y" if v else "n"
        if k == "Photo name":
            return "p%d" % self.step
        if k in ("Weigh part", "Weigh the"):
            st = self.sc["step"]
            g = self.pending.pop(0) * (1 + self.rnd.uniform(-.005, .005)) if self.pending else self.target - self.sum
            g = min(max(st, math.ceil(g / st) * st), self.sc["top"] - st)
            self.sum += g
            return "%.3f" % (g / 1000) if self.sc["kg"] else "%.0f" % g
        return self.setup if "(y/n)" in q else "yes"

    def refused(self, g):
        self.sum, self.pending = self.sum - g, []

def num(who, log, q, default=None, lo=None, hi=None):
    while True:
        a = who.ask(q)
        if a == "" and default is not None:
            log.say("  [Enter: %.4g taken, not measured] %s" % (default, q[:50]))
            return default
        try:
            v = float(a)
        except ValueError:
            log.say("  refused %r: not a number, again" % a[:20])
            continue
        if not math.isfinite(v) or (lo is not None and v < lo) or (hi is not None and v > hi):
            log.say("  refused %r: outside %.4g to %.4g, again" % (a[:20], lo, hi))
            continue
        return v

def yn(who, q):
    while True:
        a = who.ask(q + " (y/n)").strip().lower()
        if a in ("y", "yes"):
            return True
        if a in ("n", "no"):
            return False
        print("  please answer y or n")

def need(who, log, q, why):
    if not yn(who, q):
        log.say("STOP: " + why)
        raise Stop()

def setdown_words(r):
    # the face leans over the nose: ratchet forward first
    return ("crank turned FORWARD %.1f degrees (%.2f mm of line, the weight still on the blocks) "
            "before the pawl is lifted" % (SETDOWN_DEG, 2 * math.pi * r * RATIO * SETDOWN_DEG / 360))

def hang(who, log, sc, plan_g, start_g, lo_g, hi_g, what):
    if isinstance(who, Pretend):
        who.expect(plan_g - start_g, sc)
    u = 1000.0 if sc["kg"] else 1.0
    total, n = start_g, 0
    while total < lo_g:
        g = u * num(who, log, "Weigh %s %d on the %s, %s (so far %.0f of %.0f g):"
                    % (what, n + 1, sc["name"], "kg" if sc["kg"] else "grams", total, plan_g),
                    None, sc["step"] / u, (sc["top"] - sc["step"]) / u)
        if total + g > hi_g:
            log.say("  refused %.0f g: over the %.0f g allowed" % (total + g, hi_g))
            if isinstance(who, Pretend):
                who.refused(g)
            continue
        total, n = total + g, n + 1
        log.say("  part %d: %.0f g, total %.0f g" % (n, g, total))
    return total, n

def verdict(clean, marked):
    hi = NEED_NM / (clean["t15"] * (1 - MEAS)) if clean else None
    lo = NEED_NM / (marked["t15"] * (1 + MEAS)) if marked else None
    if hi is not None and hi <= RULE:
        return lo, hi, "PASSES"
    if lo is not None and lo > RULE:
        return lo, hi, "FAILS"
    if marked is None:
        return lo, hi, "NO FIGURE"
    return lo, hi, "UNDECIDED: between two steps"

def measure_line(who, log):
    w = num(who, log, "Width of %d turns side by side on the 8 mm rod, %.0f kg on the line, "
                      "calliper along the rod, mm?" % (TURNS_MEASURED, MEASURE_KG), None, 1.0, 40.0)
    line = w / TURNS_MEASURED
    log.say("line: %.2f mm over %d turns under %.0f kg = %.4f mm" % (w, TURNS_MEASURED, MEASURE_KG, line))
    if line < LINE_LO:
        log.say("STOP: %.4f mm line: no drum reaches the last step." % line)
        raise Stop()
    if line > LINE_HI:
        log.say("STOP: %.4f mm line, over the rig's range." % line)
        raise Stop()
    return line

def run(args, who, log, st):
    face = args.face
    part = who.ask("Part code of the steel pinion:") or "unknown"
    face_p = num(who, log, "Pinion face in mm (Enter for 10):", 10.0, 5.0, 30.0)
    if face > face_p:
        log.say("STOP: coupon face %.1f mm is wider than the pinion's %.1f mm." % (face, face_p))
        raise Stop()
    line = measure_line(who, log)
    plan, top = drum_plan(line), drum_top(line)
    log.say("drum to print for this line: %.2f mm radius (exact %.3f), accepted %.2f to %.2f"
            % (plan, drum_exact(line), plan - DRUM_TOL, top))
    drum = num(who, log, "Drum face radius in mm, measured on the printed coupon (Enter for %.2f):"
               % plan, plan, plan - DRUM_TOL, top)
    cord_kg = num(who, log, "Line rated load in kg, from its label (65 lb is 29.5):", None, 1.0, 500.0)
    if KNOT_KG > KNOT_SHARE * cord_kg:
        log.say("STOP: knot test over %.0f %% of the line." % (KNOT_SHARE * 100))
        raise Stop()
    BIG["step"] = 1000 * num(who, log, "Smallest step the H-110 shows in kg (as 0.02)?", None, 0.005, 0.05)
    r = drum + line / 2
    fence = fence_nm(drum, line)
    kg_n = 1 / (G * r / 1000)
    fence_kg = fence * kg_n
    cap_kg = min(CORD_SHARE * cord_kg, fence_kg)
    rows = []
    for sh in STEPS:
        t15 = sh * LIMIT15
        t = t15 * face / FACE_WRIST_MM
        rows.append({"share": sh, "t": t, "t15": t15, "s": stress(t, face), "kg": t * kg_n})
    fits = [x for x in rows if x["kg"] <= cap_kg * (1 + 1e-9)]
    lift = PINION_TURNS * RATIO * 2 * math.pi * r
    log.say("pinion %s %.1f mm, coupon %.1f mm; r = %.2f + %.4f / 2 = %.3f mm; lip %.2f lines"
            % (part, face_p, face, drum, line, r, lip(drum, line)))
    log.say("fence %.3f N m (%.0f MPa line on drum, cap %.2f) = %.2f kg; allowed %.2f kg"
            % (fence, DRUM_MPA, FENCE_CAP, fence_kg, cap_kg))
    log.say("lift %.0f mm in %d turns; run-back %.2f mm (%d ratchet teeth)"
            % (lift, PINION_TURNS, run_back(r), RATCHET_TEETH))
    log.say("tooth limit %.3f N m at 15 mm; mark must be >= %.3f" % (LIMIT15, NEED_NM / RULE))
    if len(fits) <= LINE_STEP:
        log.say("STOP: a %.1f mm face reaches only step %d; passing needs %d."
                % (face, len(fits), LINE_STEP + 1))
        raise Stop()
    log.say("%d of %d steps fit under the fence" % (len(fits), len(rows)))
    need(who, log, "Tray <= %d mm under the weight, feet clear, blocks to %.0f mm, wedges only by "
                   "the bar clamp?" % (TRAY_MM, lift + TRAY_MM),
         "no tray, blocks or clamp.")
    for sc in (SMALL, BIG):
        u = 1000.0 if sc["kg"] else 1.0
        e = u * num(who, log, "Scale empty: the %s, hanging, after Tare, shows %s?"
                    % (sc["name"], "kg" if sc["kg"] else "grams"), None, -sc["top"] / u, sc["top"] / u)
        log.say("%s empty: %.0f g" % (sc["name"], e))
        if abs(e) > sc["step"] / 2:
            log.say("STOP: the %s does not read 0 hanging empty. Tare it." % sc["name"])
            raise Stop()
    # 1. Slip test at the catch torque of the largest drum.
    need(who, log, "Slip test: coupon out, pinion held by a steel block, pawl LIFTED, pen line "
                   "on hub and rod?", "slip test not set up.")
    crank = num(who, log, "Crank radius in mm, axis to the hanging point (Enter for %.0f):" % CRANK_DEFAULT,
                CRANK_DEFAULT, 60.0, 200.0)
    need(who, log, "Crank pulled the way the weight falls, level within %d degrees?" % LEVEL_DEG,
         "crank not level.")
    need_g = SLIP_NM / (G * crank / 1000) * 1000
    log.say("slip test: %.2f N m on the pinion = %.0f g at %.0f mm" % (SLIP_NM, need_g, crank))
    g, _ = hang(who, log, BIG, need_g, 0, need_g + BIG["step"], need_g * 1.02 + 2 * BIG["step"],
                "the slip weight, part")
    slipped = yn(who, "Did the pinion turn on its rod (pen line broken) in 10 s with %.0f g hung?" % g)
    log.say("  hung %.0f g = %.2f N m; slipped: %s" % (g, g / 1000 * G * crank / 1000,
                                                        "yes" if slipped else "no"))
    if slipped:
        log.say("STOP: set screw slipped. Pin the hub or deepen the flat.")
        raise Stop()
    # 2. Knot on a fixed hook at the catch load, then give on the rig.
    need(who, log, "Knot test: line tied with its drum pocket knot, from a fixed hook, tray under, "
                   "no rig in the line?", "knot test not set up.")
    log.say("knot test: %.1f kg on the fixed hook for 1 minute" % KNOT_KG)
    kg, _ = hang(who, log, BIG, KNOT_KG * 1000, 0, KNOT_KG * 1000,
                 KNOT_KG * 1000 * (1 + OVER) + BIG["step"], "the knot weight, part")
    knot = yn(who, "Did the line or a knot move or fray in that minute?")
    log.say("  hung %.0f g; knot or line moved: %s" % (kg, "yes" if knot else "no"))
    if knot:
        log.say("STOP: the knot or the line moved at %.1f kg. Retie." % (kg / 1000))
        raise Stop()
    need(who, log, "Give test: %.0f mm rig coupon in, pinion back, pawl DOWN under its spring, the hook "
                   "test's knot in the pocket, hanger on?" % RIG_FACE, "give test not set up.")
    h0 = num(who, log, "Height with only the hanger on, at the top of a lift, pawl holding, at the mark, mm?",
             None, -1000, 1000)
    kg, _ = hang(who, log, BIG, fence_kg * 1000, 0, fence_kg * 990,
                 fence_kg * 1000 * (1 + OVER) + BIG["step"], "the give weight, part")
    h1 = num(who, log, "Height with the weight on, pawl holding, read within 5 s, at the same mark, mm?",
             None, -1000, 1000)
    give = h0 - h1
    log.say("  hung %.0f g; give %.1f mm" % (kg, give))
    if not GIVE_MIN <= give <= GIVE_MAX:
        log.say("STOP: the rig gives %.1f mm, outside %.1f to %.1f." % (give, GIVE_MIN, GIVE_MAX))
        raise Stop()
    k_f = catch(r, give)
    log.say("  a catch at the fence: x%.2f = %.1f kg on the line and knots (tested %.1f)"
            % (k_f, k_f * fence_kg, KNOT_KG))
    if k_f * fence_kg > KNOT_KG:
        log.say("STOP: a catch would pull more than the knot test.")
        raise Stop()
    give_per_kg = give / (kg / 1000)
    st["give"] = give
    need(who, log, "Weight on the blocks, line slack, %s, rig coupon out, test coupon in?" % setdown_words(r),
         "rig not changed over to the test coupon.")
    # 3. The coupon.
    hanger = num(who, log, "Hanger on the scale: hook, bag and line below the drum, grams?",
                 None, 0.0, SMALL["top"] - SMALL["step"])
    log.say("hanger %.0f g, in every step" % hanger)
    if hanger > 0.5 * rows[0]["kg"] * 1000:
        log.say("STOP: hanger over half of step 1.")
        raise Stop()
    log.say("photo before: %s" % who.ask("Photo name of the teeth now:"))
    for i, row in enumerate(fits):
        plan_g = row["kg"] * 1000
        hi_g = min(plan_g * (1 + OVER) + SMALL["step"], cap_kg * 1000 + SMALL["step"])
        k = catch(r, give_per_kg * row["kg"])
        log.say("step %d: %.0f %%, %.3f N m = %.3f at 15 mm, %.1f MPa; hang %.0f g (%.0f to %.0f); "
                "catch x%.1f, %.0f MPa"
                % (i + 1, row["share"] * 100, row["t"], row["t15"], row["s"], plan_g,
                   plan_g * (1 - UNDER), hi_g, k, k * row["s"]))
        if isinstance(who, Pretend):
            who.s, who.step = row["s"], i + 1
        total, n = hang(who, log, SMALL, plan_g, hanger, plan_g * (1 - UNDER), hi_g, "part")
        t = total / 1000 * G * r / 1000
        this = {"step": i + 1, "t": t, "t15": t * FACE_WRIST_MM / face, "s": stress(t, face)}
        log.say("  hung %.0f g (hanger and %d parts): %.3f N m, %.1f MPa, %.3f N m at 15 mm"
                % (total, n, t, this["s"], this["t15"]))
        if yn(who, "Did the pawl catch while raising (weight dropped, ratchet stopped it)?"):
            st["caught"] = i + 1
            log.say("  PAWL CAUGHT at step %d, photo %s, up to %.0f MPa: coupon spent, step void."
                    % (i + 1, who.ask("Photo name:"), k * this["s"]))
            break
        if not yn(who, "Raised %d turns, set on the blocks, line slack, %s, then unwound?"
                  % (PINION_TURNS, setdown_words(r))):
            log.say("STOP: step not run as planned.")
            break
        marks = yn(who, "Marks on any printed tooth, under a lamp, against the last photo?")
        log.say("  marks: %s, photo %s" % ("yes" if marks else "no", who.ask("Photo name:")))
        st["marked" if marks else "clean"] = this
        if marks:
            break
        if not yn(who, "Go on to the next step?"):
            log.say("STOP by the person.")
            break
    lo, hi, word = verdict(st["clean"], st["marked"])
    if st["caught"] and word != "PASSES":
        word = "VOID: the pawl caught at step %d first. Print a new coupon." % st["caught"]
    if st["marked"]:
        m = st["marked"]
        log.say("marks at step %d: %.1f MPa, %.3f N m at 15 mm; need >= %.1f %% of it"
                % (m["step"], m["s"], m["t15"], lo * 100))
    else:
        log.say("no marks seen")
    log.say("RESULT: %s (rule: need <= %d %%)" % (word, RULE * 100))
    return {"verdict": word, "lo": lo, "hi": hi, **st}

def closing(log, st):
    c = st["clean"]
    if c:
        log.say("last clean step %d: %.1f MPa, %.3f N m at 15 mm; need <= %.1f %% of it"
                % (c["step"], c["s"], c["t15"], NEED_NM / (c["t15"] * (1 - MEAS)) * 100))
    else:
        log.say("no clean step under load")

def new_state():
    return {"clean": None, "marked": None, "caught": None, "give": None}

def selftest():
    # shared with gear_rig v9: change both or neither
    assert (NEED_NM, RULE, MEAS, DRUM_TOL, DRUM_ROUND, KNOT_KG) == (0.70, 0.40, 0.01, 0.10, 0.05, 17.2)
    assert (GIVE_MIN, GIVE_MAX, FENCE_CAP, FLANGE_R, LIP_LINES, Y_LEWIS) == (1.9, 5.0, 0.85, 15.0, 2.0, 0.352)
    assert RATCHET_TEETH == 30 and LINE_LO == 0.391
    assert abs(LIMIT15 - 1.848) < 0.001 and abs(LAST_NM - 0.801) < 0.001 and abs(SLIP_NM - 1.70) < 0.01
    for d, want in ((0.41, 13.90), (0.45, 13.25), (0.50, 12.55)):
        assert abs(drum_plan(d) - want) < 1e-6, (d, drum_plan(d))
    assert lip(drum_exact(LINE_LO), LINE_LO) >= LIP_LINES > lip(drum_exact(LINE_LO - 0.001), LINE_LO - 0.001)
    for d in (LINE_LO, 0.41, 0.45, 0.5, 0.8):
        assert drum_exact(d) <= drum_plan(d) + 1e-9 and lip(drum_plan(d), d) >= LIP_LINES - 1e-9
        assert fence_nm(drum_plan(d), d) >= LAST_NM - 1e-9
    assert abs(catch(13.75, GIVE_MIN) - 2.78) < 0.01
    assert NEED_NM / (STEPS[LINE_STEP] * LIMIT15 * (1 - UNDER) * (1 - MEAS)) <= RULE
    assert NEED_NM / (STEPS[LINE_STEP - 1] * LIMIT15 * (1 + OVER) * (1 - MEAS)) > RULE

    class Q(Log):
        def __init__(self): self.lines = []
        def say(self, t): self.lines.append(t)

    def go(p, face=5.0):
        q, st = Q(), new_state()
        try:
            r = run(argparse.Namespace(face=face), p, q, st)
        except Stop:
            r = None
        closing(q, st)
        return r, q.lines
    has = lambda L, s: any(s in l for l in L)
    r, L = go(Pretend(15.0)); assert r["verdict"] == "FAILS", r
    assert has(L, "[Enter: 13.25 taken"), L
    r, L = go(Pretend(25.0)); assert r["verdict"] == "PASSES" and r["clean"]["step"] == 9, r
    r, L = go(Pretend(23.5)); assert r["verdict"].startswith("UNDECIDED"), r
    r, L = go(Pretend(99.0)); assert r["verdict"] == "PASSES" and r["clean"]["step"] == 12, L
    r, L = go(Pretend(99.0, drum="13.90")); assert r["clean"]["step"] == 12, L
    r, L = go(Pretend(99.0, width="8.2")); assert r["clean"]["step"] == 12, L
    r, L = go(Pretend(99.0, width="7.82")); assert r["clean"]["step"] == 12, L  # at the floor
    r, L = go(Pretend(99.0, width="7.80")); assert r is None and has(L, "no drum reaches"), L
    r, L = go(Pretend(99.0), 7.5); assert r is None and has(L, "reaches only step")
    assert not has(L, "slip test:")
    r, L = go(Pretend(15.0, slips=True)); assert r is None and has(L, "screw slipped")
    assert not has(L, "knot test:") and has(L, "no clean step")
    r, L = go(Pretend(15.0, knot_slips=True)); assert r is None and has(L, "knot or the line moved")
    assert has(L, "17.2 kg on the fixed hook") and has(L, "hung 172")
    r, L = go(Pretend(15.0, give=1.5)); assert r is None and has(L, "gives 1.5 mm")
    assert not has(L, "step 1:")
    r, L = go(Pretend(15.0, give=5.1)); assert r is None and has(L, "gives 5.1 mm"), L
    r, L = go(Pretend(15.0, setup="n")); assert r is None and has(L, "STOP: no tray")
    r, L = go(Pretend(25.0, catch_step=3))
    assert r["caught"] == 3 and r["verdict"].startswith("VOID") and r["clean"]["step"] == 2
    assert has(L, "PAWL CAUGHT") and has(L, "last clean step 2")
    r, L = go(Pretend(15.0, empty=4.0)); assert r is None and has(L, "does not read 0")
    r, L = go(Pretend(15.0, hanger=600.0)); assert r is None and has(L, "hanger over half")
    assert "FORWARD 2.6 degrees" in setdown_words(13.475)

    class Typed:
        def __init__(self, a): self.a = list(a)
        def ask(self, q): return self.a.pop(0)
    seq = ["X", "", "9", "13.10", "14.2", "", "29.5", "0.02", "y", "0", "0",
           "y", "", "y", "1.85", "1.78", "n",
           "y", "17.2", "n",
           "y", "100", "6.1", "97.5", "y",
           "150", "p0", "0", "7890", "801", "775", "n", "yes", "maybe", "y", "p1"]
    q, st = Q(), new_state()
    r = run(argparse.Namespace(face=5.0), Typed(seq), q, st)
    assert r["marked"]["step"] == 1 and r["verdict"] == "FAILS", (r, q.lines[-5:])
    assert has(q.lines, "hung 925 g") and has(q.lines, "refused '13.10'") and has(q.lines, "refused '14.2'")
    assert has(q.lines, "refused 1850 g") and has(q.lines, "hung 1780 g")
    print("selftest passed")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--real", action="store_true")
    ap.add_argument("--face", type=float, default=5.0)
    ap.add_argument("--marks-at", type=float, default=18.0)
    ap.add_argument("--drum-for", type=float)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if a.drum_for is not None:
        line = a.drum_for / TURNS_MEASURED
        if not LINE_LO <= line <= LINE_HI:
            sys.exit("line %.4f mm outside %.3f to %.2f" % (line, LINE_LO, LINE_HI))
        d = drum_plan(line)
        print("line %.4f mm: drum %.2f mm (exact %.3f), lip %.2f lines; accept %.2f to %.2f"
              % (line, d, drum_exact(line), lip(d, line), d - DRUM_TOL, drum_top(line)))
        return
    if not 3.0 <= a.face <= 10.0:
        sys.exit("face 3 to 10 mm")
    rid = "%06x" % random.getrandbits(24)
    log, st = Log("gear_coupon_%s.log" % rid), new_state()
    now = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    log.say("gear_coupon.py v8 run %s, %s; python %s, os %s, %s"
            % (rid, now, sys.version.split()[0], platform.system(), "REAL" if a.real else "DRY RUN"))
    # no hostname or paths, on purpose
    code = 1
    try:
        res = run(a, Person() if a.real else Pretend(a.marks_at), log, st)
        code = 0 if res["verdict"] == "PASSES" else 2
    except Stop:
        code = 1
    except (KeyboardInterrupt, EOFError):
        log.say("STOP: interrupted. Blocks under any weight before touching the pawl.")
    finally:
        closing(log, st)
        log.say("exit %d; log written to %s" % (code, log.path))
        log.f.close()
    sys.exit(code)

if __name__ == "__main__":
    main()
