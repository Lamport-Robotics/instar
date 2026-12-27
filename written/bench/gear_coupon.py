#!/usr/bin/env python3
"""Gear coupon: how much load my printed 28 tooth wrist gear takes before its teeth mark.

No motor. A person turns a steel pinion by a crank; the printed coupon lifts a weight on
a line round a drum printed with it, in steps; the teeth are photographed after each.
The program asks, logs and sums. Only the person decides a weight is safe to hang.

Version 6 follows sim/gear_rig.py v7. The line is measured as it lies: 20 turns side by
side on an 8 mm rod under 2 kg, calliper along the rod (a calliper on the braid alone
reads it squeezed). The drum is the smallest whose 10 MPa fence reaches the 5 mm
coupon's last step, 0.794 N m; run --drum-for WIDTH before printing. Under 0.387 mm no
drum keeps 2 lines of lip under the 15.0 mm flange: stop. The printed drum must be
within 0.10 mm of plan. Wedges are pushed by the bar clamp, never by hand.

NEEDS: Python 3.8+, standard library. Rig of gear_rig.py v7 clamped to a bench (24.0 mm
centres, 36 tooth ratchet and pawl, ~100 mm crank, KHK SS1-20 pinion on a filed flat).
Coupon m1 z28 face 5 mm with its drum; a solid 10 mm rig coupon for the knot test only.
AWS-SR-1 (1000 g x 1 g) for steps; AWS H-110 (50 kg x 20 g) for slip, knot and the 2 kg.
Soft tray <= 20 mm under the weight, blocks to ~146 mm, bar clamp, calliper, fixed mark.

SUM (as sim/wrist_hollow.py): T = m g r, r = drum + half line; F = T / 14 mm; Lewis
s = F / (face * 0.349): 1.83 N m at 25 MPa on 15 mm. Rule: 0.70 N m <= 40 % of first mark.

Run: python3 gear_coupon.py [--real] [--selftest] [--drum-for WIDTH_OF_20_TURNS_MM]
"""
import argparse, datetime, math, platform, random, sys

G = 9.81
R_GEAR_MM = 14.0            # 28 teeth, module 1
RATIO = 20 / 28             # pinion turns to coupon turns
Y_LEWIS = 0.349
FACE_WRIST_MM = 15.0
NEED_NM, RULE = 0.70, 0.40
MEAS = 0.01                 # a pass must hold with 1 % off the torque
# Shares of the 1.83 N m limit; 0.98 is the first that can pass.
STEPS = [0.20, 0.30, 0.40, 0.50, 0.60, 0.70, 0.80, 0.90, 0.98, 1.05, 1.15, 1.30]
LINE_STEP = STEPS.index(0.98)
PINION_TURNS = 2
TURNS_MEASURED = 20         # turns wound side by side for the line measure
MEASURE_KG = 2.0            # hung on the line while it is wound and read
LINE_LO, LINE_HI = 0.387, 0.80   # gear_rig v7: under 0.387 no drum fits
FLANGE_R = 15.0             # drum flange radius, gear_rig v7
LIP_LINES = 2.0             # flange stands at least 2 lines over the drum face
DRUM_TOL = 0.10             # printed drum within this of the plan
DRUM_MPA = 10.0             # line on the printed drum
FENCE_CAP = 0.85            # N m at the coupon, whatever the line
COUPON_FACE = 5.0           # the drum is sized so this face reaches its last step
RATCHET_TEETH = 36
GIVE_MIN = 1.9              # mm under the fence weight (gear_rig v7)
CORD_SHARE = 0.5
CRANK_DEFAULT = 100.0
LEVEL_DEG = 5               # crank level within this
RIG_FACE = 10.0             # rig coupon, knot and give test only
SMALL = {"name": "AWS-SR-1", "top": 1000.0, "step": 1.0}
BIG = {"name": "AWS H-110", "top": 50000.0, "step": 20.0}
OVER, UNDER = 0.01, 0.01    # hung 99 % to 101 % of plan (+ one step)
TRAY_MM = 20


def stress(t_nm, face):
    return t_nm * 1000 / R_GEAR_MM / (face * Y_LEWIS)


LIMIT15 = 25.0 * FACE_WRIST_MM * Y_LEWIS * R_GEAR_MM / 1000     # 1.83 N m
LAST_NM = STEPS[-1] * LIMIT15 * COUPON_FACE / FACE_WRIST_MM      # 0.794 N m


def fence_nm(drum, line):
    pull = DRUM_MPA * drum * line              # N: p = 2T/(D d)
    return min(FENCE_CAP, pull * (drum + line / 2) / 1000)


def drum_for(line):
    """Smallest drum radius whose fence reaches LAST_NM: 10 d r (r + d/2) = 1000 T."""
    b, c = line / 2, -1000 * LAST_NM / (DRUM_MPA * line)
    return (-b + math.sqrt(b * b - 4 * c)) / 2


def lip(drum, line):
    return (FLANGE_R - drum) / line            # in lines


def run_back(r):
    return 2 * math.pi * r * RATIO / RATCHET_TEETH


def catch(r, give):
    return 1 + math.sqrt(1 + 2 * run_back(r) / give)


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
    """Dry run person and rig: marks at a hidden stress, 0.5 % scatter, `give` mm."""
    def __init__(self, marks_at, seed=1, empty=0.0, hanger=150.0, give=3.0, slips=False,
                 catch_step=None, knot_slips=False, scale_pct=100.0, width="", drum=""):
        self.marks_at, self.rnd = marks_at, random.Random(seed)
        self.empty, self.hanger, self.give = empty, hanger, give
        self.slips, self.catch_step, self.knot_slips = slips, catch_step, knot_slips
        self.pct, self.width, self.drum = scale_pct / 100, width, drum
        self.pending, self.target, self.sum, self.top, self.sstep = [], 0, 0, 1000, 1
        self.s, self.step = 0.0, 0

    def expect(self, g, top=1000.0, sstep=1.0):
        self.top, self.sstep = top, sstep
        n = max(1, math.ceil(g / (0.95 * top)))
        self.pending, self.target, self.sum = [g * self.pct / n] * n, g * self.pct, 0

    def ask(self, q):
        k = " ".join(w.strip(":,") for w in q.split()[:2])
        if k == "Part code":
            return "PRETEND-20T"
        if k == "Width of":
            return self.width
        if k == "Drum face":
            return self.drum
        if k in ("Pinion face", "Crank radius"):
            return ""
        if k == "Line rated":
            return "29.5"
        if k == "Scale empty":
            return "%.0f" % self.empty
        if k == "Hanger on":
            return "%.0f" % self.hanger
        if k == "Height with":
            return "100.0" if "only" in q else "%.1f" % (100 - self.give)
        if k == "Did the" and "pinion turn" in q:
            return "y" if self.slips else "n"
        if k == "Did the" and "knot" in q:
            return "y" if self.knot_slips else "n"
        if k == "Did the" and "pawl catch" in q:
            return "y" if self.step == self.catch_step else "n"
        if k == "Marks on":
            return "y" if self.s >= self.marks_at else "n"
        if k == "Photo name":
            return "pretend-%d" % self.rnd.randint(100, 999)
        if k in ("Weigh part", "Weigh the"):
            if self.pending:
                g = self.pending.pop(0) * (1 + self.rnd.uniform(-0.005, 0.005))
            else:
                g = self.target - self.sum
            g = min(max(self.sstep, math.ceil(g / self.sstep) * self.sstep), self.top - self.sstep)
            self.sum += g
            return "%.0f" % g
        return "yes"   # every set-up question

    def refused(self, g):
        self.sum -= g
        self.pending = []


def num(who, q, default=None, lo=None, hi=None):
    while True:
        a = who.ask(q)
        if a == "" and default is not None:
            return default
        try:
            v = float(a)
        except ValueError:
            print("  not a number, again")
            continue
        if not math.isfinite(v) or (lo is not None and v < lo) or (hi is not None and v > hi):
            print("  outside %s to %s, again" % (lo, hi))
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


def hang(who, log, sc, plan_g, start_g, lo_g, hi_g, what):
    """Weigh parts until lo_g; refuse one that passes hi_g."""
    if isinstance(who, Pretend):
        who.expect(plan_g - start_g, sc["top"], sc["step"])
    total, n = start_g, 0
    while total < lo_g:
        g = num(who, "Weigh %s %d on the %s, grams (so far %.0f of %.0f):"
                % (what, n + 1, sc["name"], total, plan_g), None, sc["step"], sc["top"] - sc["step"])
        if total + g > hi_g:
            print("  %.0f g is over the %.0f g allowed; a lighter part" % (total + g, hi_g))
            if isinstance(who, Pretend):
                who.refused(g)
            continue
        total, n = total + g, n + 1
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
    w = num(who, "Width of %d turns wound side by side on the 8 mm rod with %.0f kg hung on the "
                 "line, calliper along the rod, mm (Enter for 9.0)?" % (TURNS_MEASURED, MEASURE_KG),
            9.0, 1.0, 40.0)
    line = w / TURNS_MEASURED
    log.say("line: %.2f mm over %d turns under %.0f kg = %.3f mm" % (w, TURNS_MEASURED, MEASURE_KG, line))
    if line < LINE_LO:
        log.say("STOP: %.3f mm line: no drum reaches the last step with %.0f lines of lip."
                % (line, LIP_LINES))
        return None
    if line > LINE_HI:
        log.say("STOP: %.3f mm line is outside what the rig is worked for." % line)
        return None
    return line


def run(args, who, log, st):
    face = args.face
    part = who.ask("Part code of the steel pinion:") or "unknown"
    face_p = num(who, "Pinion face in mm (Enter for 10):", 10.0, 5.0, 30.0)
    if face > face_p:
        log.say("STOP: coupon face %.1f mm is wider than the pinion's %.1f mm." % (face, face_p))
        return None
    line = measure_line(who, log)
    if line is None:
        return None
    plan = drum_for(line)
    log.say("drum to print for this line: %.2f mm radius, lip %.1f lines" % (plan, lip(plan, line)))
    drum = num(who, "Drum face radius in mm, measured on the printed coupon (Enter for %.2f):" % plan,
               plan, plan - DRUM_TOL, plan + DRUM_TOL)
    if lip(drum, line) < LIP_LINES:
        log.say("STOP: lip only %.2f lines." % lip(drum, line))
        return None
    cord_kg = num(who, "Line rated load in kg, from its label (65 lb is 29.5):", None, 1.0, 500.0)
    r = drum + line / 2
    fence = fence_nm(drum, line)
    kg_n = 1 / (G * r / 1000)                  # kg per N m
    fence_kg = fence * kg_n
    cap_kg = min(CORD_SHARE * cord_kg, fence_kg)
    rows = []
    for sh in STEPS:
        t15 = sh * LIMIT15
        t = t15 * face / FACE_WRIST_MM
        rows.append({"share": sh, "t": t, "t15": t15, "s": stress(t, face), "kg": t * kg_n})
    fits = [x for x in rows if x["kg"] <= cap_kg * (1 + 1e-9)]
    lift = PINION_TURNS * RATIO * 2 * math.pi * r
    k_fence = catch(r, GIVE_MIN)
    slip_nm = k_fence * fence * RATIO
    log.say("pinion %s face %.1f mm; coupon face %.1f mm; drum %.2f + half of %.3f mm line = %.2f mm"
            % (part, face_p, face, drum, line, r))
    log.say("fence %.3f N m on the coupon (%.0f MPa of line on the drum, cap %.2f) = %.2f kg; "
            "allowed %.2f kg (also %.0f %% of %.1f kg line)"
            % (fence, DRUM_MPA, FENCE_CAP, fence_kg, cap_kg, CORD_SHARE * 100, cord_kg))
    log.say("step: %d crank turns, lift %.0f mm; ratchet run-back %.2f mm of line"
            % (PINION_TURNS, lift, run_back(r)))
    log.say("tooth limit %.3f N m at 15 mm; first mark must be >= %.3f N m" % (LIMIT15, NEED_NM / RULE))
    if len(fits) <= LINE_STEP:
        log.say("STOP: a %.1f mm face reaches only step %d; it can pass at %d. Nothing hung."
                % (face, len(fits), LINE_STEP + 1))
        return None
    log.say("%d of %d steps fit under the fence" % (len(fits), len(rows)))
    if not yn(who, "Tray at most %d mm under the weight, feet clear, blocks ready to stack up to "
                   "about %.0f mm, and wedges, if used, pushed only by the bar clamp?" % (TRAY_MM, lift + TRAY_MM)):
        log.say("STOP: no tray, blocks or clamp.")
        return None
    for sc in (SMALL, BIG):
        e = num(who, "Scale empty: the %s, hanging, after Tare, shows grams?" % sc["name"],
                None, -sc["top"], sc["top"])
        log.say("%s empty: %.0f g" % (sc["name"], e))
        if abs(e) > sc["step"] / 2:
            log.say("STOP: the %s does not read 0 hanging empty. Tare it hanging." % sc["name"])
            return None
    # 1. Set screw slip test at the catch torque.
    if not yn(who, "Slip test: coupon out, pinion held by a steel block, pawl LIFTED and tied, pen line on hub and rod?"):
        log.say("STOP: slip test not set up.")
        return None
    crank = num(who, "Crank radius in mm, axis to the hanging point (Enter for %.0f):" % CRANK_DEFAULT,
                CRANK_DEFAULT, 60.0, 200.0)
    if not yn(who, "Crank pulled the way the weight falls, level within %d degrees?" % LEVEL_DEG):
        log.say("STOP: crank not level.")
        return None
    need_g = slip_nm / (G * crank / 1000) * 1000
    log.say("slip test: %.2f N m on the pinion (catch %.2f x fence) = %.0f g at %.0f mm"
            % (slip_nm, k_fence, need_g, crank))
    g, _ = hang(who, log, BIG, need_g, 0, need_g, need_g * 1.02 + BIG["step"], "the slip weight, part")
    slipped = yn(who, "Did the pinion turn on its rod (pen line broken) in 10 s with %.0f g hung?" % g)
    log.say("  hung %.0f g = %.2f N m; slipped: %s" % (g, g / 1000 * G * crank / 1000,
                                                        "yes" if slipped else "no"))
    if slipped:
        log.say("STOP: the set screw slipped. Pin the hub or deepen the flat.")
        return None
    # 2. Knot and give test with the rig coupon.
    if not yn(who, "Knot test: rig coupon (%.0f mm face) fitted, pinion back, pawl DOWN, line "
                   "knotted in the drum pocket, hanger on?" % RIG_FACE):
        log.say("STOP: knot test not set up.")
        return None
    h0 = num(who, "Height with only the hanger on, pawl holding, at the mark, mm?", None, -1000, 1000)
    log.say("knot test: %.2f kg = the fence, %.1f MPa on the rig coupon's teeth"
            % (fence_kg, stress(fence, RIG_FACE)))
    kg, _ = hang(who, log, BIG, fence_kg * 1000, 0, fence_kg * 990, fence_kg * 1000 * (1 + OVER) + BIG["step"],
                 "the knot weight, part")
    h1 = num(who, "Height with the weight on, pawl holding, after 1 minute, mm?", None, -1000, 1000)
    give = h0 - h1
    knot = yn(who, "Did the line or either knot move or fray in that minute?")
    log.say("  hung %.0f g; give %.1f mm; knot or line moved: %s" % (kg, give, "yes" if knot else "no"))
    if knot:
        log.say("STOP: the knot or the line moved. Retie.")
        return None
    if give < GIVE_MIN:
        log.say("STOP: the rig gives %.1f mm under the fence weight, under %.1f." % (give, GIVE_MIN))
        return None
    give_per_kg = give / (kg / 1000)
    st["give"] = give
    yn(who, "Weight on the blocks, line slack, rig coupon out, test coupon in?")
    # 3. The coupon.
    hanger = num(who, "Hanger on the scale: hook, bag and line below the drum, grams?",
                 None, 0.0, SMALL["top"] - SMALL["step"])
    log.say("hanger %.0f g, in every step" % hanger)
    if hanger > 0.5 * rows[0]["kg"] * 1000:
        log.say("STOP: the hanger is over half of step 1.")
        return None
    log.say("photo before load: %s" % who.ask("Photo name of the teeth before load:"))
    for i, row in enumerate(fits):
        plan_g = row["kg"] * 1000
        hi_g = min(plan_g * (1 + OVER) + SMALL["step"], cap_kg * 1000 + SMALL["step"])
        k = catch(r, give_per_kg * row["kg"])
        log.say("step %d: %.0f %% of limit, %.3f N m = %.3f at 15 mm, %.1f MPa; hang %.0f g (%.0f to %.0f); "
                "a catch here: x%.1f, up to %.0f MPa"
                % (i + 1, row["share"] * 100, row["t"], row["t15"], row["s"], plan_g,
                   plan_g * (1 - UNDER), hi_g, k, k * row["s"]))
        if isinstance(who, Pretend):
            who.s, who.step = row["s"], i + 1
        total, n = hang(who, log, SMALL, plan_g, hanger, plan_g * (1 - UNDER), hi_g, "part")
        t = total / 1000 * G * r / 1000
        this = {"step": i + 1, "t": t, "t15": t * FACE_WRIST_MM / face, "s": stress(t, face)}
        log.say("  hung %.0f g (hanger and %d parts): %.3f N m, %.1f MPa, %.3f N m at 15 mm"
                % (total, n, t, this["s"], this["t15"]))
        if yn(who, "Did the pawl catch while raising: the weight dropped and the ratchet stopped it?"):
            st["caught"] = i + 1
            log.say("  PAWL CAUGHT at step %d, photo %s, up to %.0f MPa: coupon spent, step void."
                    % (i + 1, who.ask("Photo name for this step:"), k * this["s"]))
            break
        if not yn(who, "Raised %d turns, set on the blocks, line slack, pawl lifted, unwound?" % PINION_TURNS):
            log.say("STOP: step not run as planned.")
            break
        marks = yn(who, "Marks on any printed tooth, under a lamp, against the last photo?")
        log.say("  marks: %s, photo %s" % ("yes" if marks else "no", who.ask("Photo name for this step:")))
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
        log.say("marks at step %d: %.1f MPa, %.3f N m at 15 mm; need >= %.1f %% of it"
                % (st["marked"]["step"], st["marked"]["s"], st["marked"]["t15"], lo * 100))
    else:
        log.say("no marks seen")
    st["word"] = word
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
    return {"clean": None, "marked": None, "caught": None, "give": None, "word": None}


def selftest():
    assert abs(LIMIT15 - 1.83) < 0.01 and abs(LAST_NM - 0.794) < 0.001
    assert abs(drum_for(0.408) - 13.85) < 0.01          # gear_rig v7 and its review
    assert abs(drum_for(0.387) - 14.23) < 0.01 and lip(drum_for(0.387), 0.387) >= LIP_LINES - 0.01
    assert lip(drum_for(0.38), 0.38) < LIP_LINES        # why 0.387 is the floor
    for d in (0.387, 0.41, 0.45, 0.5, 0.8):
        assert abs(fence_nm(drum_for(d), d) - LAST_NM) < 1e-6
    assert abs(catch(13.75, GIVE_MIN) - 2.67) < 0.01
    assert NEED_NM / (STEPS[LINE_STEP] * LIMIT15 * (1 - UNDER) * (1 - MEAS)) <= RULE
    assert NEED_NM / (STEPS[LINE_STEP - 1] * LIMIT15 * (1 + OVER) * (1 - MEAS)) > RULE

    class Q(Log):
        def __init__(self): self.lines = []
        def say(self, t): self.lines.append(t)
    def go(p, face=5.0):
        q, st = Q(), new_state()
        r = run(argparse.Namespace(face=face), p, q, st)
        closing(q, st)
        return r, q.lines
    has = lambda L, s: any(s in l for l in L)
    r, L = go(Pretend(15.0)); assert r["verdict"] == "FAILS", r
    r, L = go(Pretend(25.0)); assert r["verdict"] == "PASSES" and r["clean"]["step"] == 9, r
    r, L = go(Pretend(23.5)); assert r["verdict"].startswith("UNDECIDED"), r
    r, L = go(Pretend(99.0)); assert r["verdict"] == "PASSES" and r["clean"]["step"] == 12, L
    r, L = go(Pretend(99.0, width="8.2")); assert r["clean"]["step"] == 12, L      # 0.41 mm
    r, L = go(Pretend(99.0, scale_pct=99.0)); assert r["verdict"] == "PASSES"
    r, L = go(Pretend(99.0, width="7.6")); assert r is None and has(L, "no drum reaches"), L
    r, L = go(Pretend(99.0, width="17")); assert r is None and has(L, "outside what the rig")
    r, L = go(Pretend(99.0, drum="13.12")); assert r["clean"]["step"] == 11, L     # 0.05 under plan
    r, L = go(Pretend(99.0), 7.5); assert r is None and has(L, "reaches only step")
    assert not has(L, "slip test:")
    r, L = go(Pretend(15.0, slips=True)); assert r is None and has(L, "set screw slipped")
    assert not has(L, "knot test:") and has(L, "no clean step")
    r, L = go(Pretend(15.0, knot_slips=True)); assert r is None and has(L, "knot or the line moved")
    r, L = go(Pretend(15.0, give=1.5)); assert r is None and has(L, "gives 1.5 mm")
    assert not has(L, "step 1:")
    r, L = go(Pretend(25.0, catch_step=3))
    assert r["caught"] == 3 and r["verdict"].startswith("VOID") and r["clean"]["step"] == 2
    assert has(L, "PAWL CAUGHT") and has(L, "last clean step 2")
    r, L = go(Pretend(25.0, catch_step=10)); assert r["verdict"] == "PASSES"
    r, L = go(Pretend(15.0), 15.0); assert r is None and has(L, "wider than the pinion")
    r, L = go(Pretend(15.0, empty=4.0)); assert r is None and has(L, "does not read 0")
    r, L = go(Pretend(15.0, hanger=600.0)); assert r is None and has(L, "hanger is over half")

    class Typed:
        def __init__(self, a): self.a = list(a)
        def ask(self, q):
            if not self.a:
                raise EOFError
            return self.a.pop(0)
    seq = ["X", "", "", "3", "", "29.5", "y", "0", "0",
           "y", "", "y", "1600", "1550", "n",              # slip: 1600 over 1589, 1550 taken
           "y", "100", "6100", "97.5", "n", "y",           # knot: 6100 g, give 2.5 mm
           "150", "p0", "0", "7890", "801", "775", "n", "yes", "maybe", "y", "p1"]
    q, st = Q(), new_state()
    r = run(argparse.Namespace(face=5.0), Typed(seq), q, st)
    assert r["marked"]["step"] == 1 and r["verdict"] == "FAILS", (r, q.lines[-5:])
    assert has(q.lines, "hung 925 g"), q.lines
    q, st = Q(), new_state()                               # input ends mid run
    try:
        run(argparse.Namespace(face=5.0), Typed(seq[:22]), q, st)
    except EOFError:
        closing(q, st)
    assert has(q.lines, "no clean step")
    for s in range(200):
        go(Pretend(99.0, seed=s, give=2 + s % 5, width="%.1f" % (7.8 + s % 9)), 5.0 + s % 2)
    print("selftest passed")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--real", action="store_true", help="a person types what they see")
    ap.add_argument("--face", type=float, default=5.0, help="coupon face, mm")
    ap.add_argument("--marks-at", type=float, default=18.0, help="dry run: MPa at which it marks")
    ap.add_argument("--drum-for", type=float, help="width of 20 turns, mm: drum radius")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if a.drum_for is not None:
        line = a.drum_for / TURNS_MEASURED
        if not LINE_LO <= line <= LINE_HI:
            sys.exit("line %.3f mm outside %.3f to %.2f: no drum for it" % (line, LINE_LO, LINE_HI))
        d = drum_for(line)
        print("line %.3f mm: drum %.2f mm radius, lip %.1f lines" % (line, d, lip(d, line)))
        return
    if not 3.0 <= a.face <= 10.0:
        sys.exit("face outside 3 to 10 mm")
    rid = "%06x" % random.getrandbits(24)
    log, st = Log("gear_coupon_%s.log" % rid), new_state()
    now = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    log.say("gear_coupon.py v6 run %s, %s; python %s, os %s, %s; standard library only"
            % (rid, now, sys.version.split()[0], platform.system(), "REAL" if a.real else "DRY RUN"))
    # No hostname, paths or environment, on purpose.
    try:
        run(a, Person() if a.real else Pretend(a.marks_at), log, st)
    except (KeyboardInterrupt, EOFError):
        log.say("STOP: interrupted. Stack the blocks under the weight before touching the pawl.")
    finally:
        closing(log, st)
        log.say("log written to %s" % log.path)
        log.f.close()


if __name__ == "__main__":
    main()
