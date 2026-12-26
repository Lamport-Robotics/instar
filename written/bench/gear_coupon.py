#!/usr/bin/env python3
"""Gear coupon: how much load my printed 28 tooth wrist gear takes before its teeth mark.

No motor. A person turns the steel pinion by a crank; the printed gear lifts a weight
on a cord round a drum on its shaft, in steps, and the teeth are photographed after
each. The program asks, logs and sums. Only the person decides a weight is safe to hang.

Version 4 fits the rig of sim/gear_rig.py v4: drum face 13.0 mm (cord centre 13.25);
2 crank turns a step (1.43 coupon turns, every tooth meshes, 119 mm lift); no step
or typed weight over the rig's 0.85 N m fence on the coupon; up with the pawl down,
down by hand with the pawl lifted; a pawl catch (up to ~2.9x on the teeth) ends the
run and voids what is not yet settled; a slip test of the pinion's set screw first;
the small scale is the default.

NEEDS
- Python 3.8 or newer, standard library only.
- The rig of sim/gear_rig.py v4, clamped to a bench: shafts 24.0 mm apart in one
  cradle, ratchet and pawl and a ~100 mm crank on the pinion shaft. Pinion KHK SS1-20,
  8 mm bore, 10 mm face, M4 set screw in its hub; code and face are typed in.
- The printed coupon gear: module 1, 28 teeth, face 5 mm by default (--face). It must
  be narrower than the pinion so the coupon's own face is what meshes.
- A cord on the drum; its rating is typed in; no step over half of it.
- A hanging scale, tared hanging empty: --scale small, AWS-SR-1, 1000 g x 1 g (default)
  or --scale big, AWS H-110, 50 kg x 20 g.
- A soft tray at most 20 mm below the weight's lowest point: a slip at the top
  drops it about 139 mm. Feet clear. Let go of the crank if it slips.

THE SUM (as sim/wrist_hollow.py): T = m g r_drum; F = T / 14.0 mm; Lewis stress
s = F / (face * module * 0.349), which gives 1.83 N m at 25 MPa on a 15 mm face. Each
result is also given as torque at 15 mm. Rule: the wrist's 0.70 N m is at most 40 %
of the first-mark torque at 15 mm, so the first mark must come at or above 1.750 N m.

Run: python3 gear_coupon.py [--real] [--selftest]   (dry run with a pretend gear by default)
"""
import argparse, datetime, math, platform, random, sys

G = 9.81
MODULE_MM = 1.0
TEETH_GEAR = 28
TEETH_PINION = 20
R_GEAR_MM = MODULE_MM * TEETH_GEAR / 2      # 14.0 mm pitch radius
Y_LEWIS = 0.349
FACE_WRIST_MM = 15.0                         # the face the wrist will have
NEED_NM = 0.70                               # wrist need at the hand gear
RULE = 0.40                                  # need <= 40 % of first-mark torque
PINION_FACE_DEFAULT_MM = 10.0                # KHK SS1-20 catalogue page
PINION_BORE_MM = 8.0                         # KHK SS1-20
DRUM_FACE_DEFAULT_MM = 13.0                  # sim/gear_rig.py v4: the drum's printed face
CORD_DEFAULT_MM = 0.5                        # 65 lb braid, not yet measured
# Steps as a share of the 1.83 N m limit; start low. 0.96 is 1.757 N m at 15 mm, just
# over the 1.750 the rule needs: a gear clean there passes.
STEPS = [0.20, 0.30, 0.40, 0.50, 0.60, 0.70, 0.80, 0.90, 0.96, 1.00, 1.15, 1.30]
PINION_TURNS = 2      # crank turns per step, up; the same back down with the pawl lifted
GEAR_TURNS = PINION_TURNS * TEETH_PINION / TEETH_GEAR   # 1.43: every coupon tooth meshes
FENCE_COUPON_NM = 0.85  # sim/gear_rig.py v4: the most the rig's drum, flats and line are worked for
SLIP_FACTOR = 1.5       # set screw slip test at 1.5 x the most the pinion ever carries
SLIP_NM = SLIP_FACTOR * FENCE_COUPON_NM * TEETH_PINION / TEETH_GEAR   # 0.911 N m on the pinion
CRANK_DEFAULT_MM = 100.0
MAX_MASS_KG = 25.0    # the most a bench rig and tray are meant for here
CORD_SHARE = 0.5      # no step over half the cord's rating: a knot, and a catch at ~2x
MAX_DRUM_MM = 20.0    # a bigger drum lifts too far a turn
TRAY_MM = 20          # tray at most this far below the weight's lowest point
SCALES = {"small": {"name": "AWS-SR-1", "top_g": 1000.0, "step_g": 1.0},
          "big": {"name": "AWS H-110", "top_g": 50000.0, "step_g": 20.0}}
MAX_STEP_SHARE = 0.01  # scale step <= 1 % of a step
OVER_SHARE = 0.01      # hung total may be at most 1 % over plan, plus one scale step
UNDER_SHARE = 0.01     # and must reach at least 99 % of plan


def stress_mpa(torque_nm, face_mm):
    return torque_nm * 1000.0 / R_GEAR_MM / (face_mm * MODULE_MM * Y_LEWIS)


def torque_for_stress(s_mpa, face_mm):
    return s_mpa * face_mm * MODULE_MM * Y_LEWIS * R_GEAR_MM / 1000.0


LIMIT_NM_15 = torque_for_stress(25.0, FACE_WRIST_MM)    # about 1.83 N m


def plan(face_mm, drum_mm):
    rows = []
    for share in STEPS:
        t15 = share * LIMIT_NM_15
        t = t15 * face_mm / FACE_WRIST_MM
        rows.append({"share": share, "torque_nm": t, "torque_at_15_nm": t15,
                     "stress_mpa": stress_mpa(t, face_mm),
                     "mass_kg": t / (G * drum_mm / 1000.0)})
    return rows


class Log:
    def __init__(self, path):
        self.f = open(path, "w")
        self.path = path

    def say(self, text):
        print(text)
        self.f.write(text + "\n")
        self.f.flush()

    def close(self):
        self.f.close()


class Person:
    """Asks a real person at the keyboard."""
    def ask(self, q):
        return input(q + " ").strip()


class PretendGear:
    """Dry run stand-in: sees marks from a hidden stress, weighs with 0.5 % scatter and
    tops up if short; can be told the set screw slips or the pawl catches at a step."""
    def __init__(self, marks_at_mpa, seed=1, empty_g=0.0, hanger_g=150.0, cord_kg=29.5,
                 slips=False, catch_step=None):
        self.marks_at = marks_at_mpa
        self.rnd = random.Random(seed)
        self.pending, self.target_g, self.sum_g = [], 0.0, 0.0
        self.step_g, self.top_g = 1.0, 1000.0
        self.empty_g, self.hanger_g, self.cord_kg = empty_g, hanger_g, cord_kg
        self.slips, self.catch_step = slips, catch_step
        self.stress, self.step, self.slip_g = 0.0, 0, 0.0

    def ask(self, q):
        if q.startswith("Part code"):
            return "PRETEND-20T"
        if q.startswith(("Pinion face", "Drum face", "Cord diameter", "Crank radius")):
            return ""
        if q.startswith("Cord rated"):
            return "%.1f" % self.cord_kg
        if q.startswith("Scale empty"):
            return "%.0f" % self.empty_g
        if q.startswith("Hanger"):
            return "%.0f" % self.hanger_g
        if q.startswith("Hung on the crank"):
            return "%.0f" % (math.ceil(self.slip_g / self.step_g) * self.step_g)
        if q.startswith("Did the pinion turn"):
            return "y" if self.slips else "n"
        if q.startswith("Did the pawl catch"):
            return "y" if self.step == self.catch_step else "n"
        if q.startswith("Weigh part"):
            if self.pending:
                g = self.pending.pop(0) * (1 + self.rnd.uniform(-0.005, 0.005))
            else:   # top up what is missing
                g = self.target_g - self.sum_g + self.step_g
            g = max(self.step_g, math.ceil(g / self.step_g) * self.step_g)
            g = min(g, self.top_g - self.step_g)
            self.sum_g += g
            return "%.0f" % g
        if q.startswith(("Coupon out", "Tray", "Raised", "Go on")):
            return "yes"
        if q.startswith("Marks"):
            return "y" if self.stress >= self.marks_at else "n"
        if q.startswith("Photo"):
            return "pretend-%d" % self.rnd.randint(100, 999)
        return ""

    def will_weigh(self, parts_g, top_g):
        n = max(1, math.ceil(parts_g / (0.95 * top_g)))
        self.pending = [parts_g / n] * n
        self.target_g, self.sum_g = parts_g, 0.0


def ask_number(who, q, default=None, lo=None, hi=None):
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


def ask_yn(who, q):
    """True for y/yes, False for n/no; anything else is asked again."""
    while True:
        a = who.ask(q + " (y/n)").strip().lower()
        if a in ("y", "yes"):
            return True
        if a in ("n", "no"):
            return False
        print("  please answer y or n")


def header(log, args, run_id):
    log.say("gear_coupon.py v4 run %s, %s UTC" % (run_id, datetime.datetime.utcnow().isoformat(timespec="seconds")))
    log.say("python %s, os %s, mode %s" % (sys.version.split()[0], platform.system(),
                                          "REAL" if args.real else "DRY RUN"))
    log.say("packages: none beyond the standard library")
    # No hostname, paths, working folder or environment variables, on purpose.


def verdict(clean, marked):
    """The first mark lies between the last clean step and the step where marks were
    seen. Return the need as a share of each, and what follows for the rule."""
    hi = NEED_NM / clean["torque_at_15_nm"] if clean else None     # worst case
    lo = NEED_NM / marked["torque_at_15_nm"] if marked else None    # best case
    if hi is not None and hi <= RULE:
        return lo, hi, "PASSES"
    if lo is not None and lo > RULE:
        return lo, hi, "FAILS"
    if marked is None:
        return lo, hi, "NO FIGURE"
    return lo, hi, "UNDECIDED: the line lies between the two steps"


def slip_test(who, log, sc):
    """The pinion's set screw must pass the crank's torque. Coupon not fitted, so no
    printed tooth is loaded; the pinion's teeth are held and a weight hangs on the crank."""
    if not ask_yn(who, "Coupon out, pinion teeth held to the cradle by a steel block or pliers, "
                       "a pen line across hub and shaft?"):
        log.say("STOP: slip test not set up. Nothing was hung.")
        return False
    crank = ask_number(who, "Crank radius in mm, axis to where the weight hangs (Enter for %.0f):"
                       % CRANK_DEFAULT_MM, CRANK_DEFAULT_MM, 50.0, 200.0)
    need_g = SLIP_NM / (G * crank / 1000.0) * 1000.0
    hi_g = need_g * (1 + OVER_SHARE) + sc["step_g"]
    if isinstance(who, PretendGear):
        who.slip_g = need_g
    log.say("slip test: %.3f N m on the pinion (%.1f x the fence's %.3f), crank %.0f mm: hang %.0f to %.0f g"
            % (SLIP_NM, SLIP_FACTOR, SLIP_NM / SLIP_FACTOR, crank, need_g, hi_g))
    while True:
        g = ask_number(who, "Hung on the crank, weighed with its hanger, grams?", None, 0.0, 30000.0)
        if need_g <= g <= hi_g:
            break
        print("  %.0f g is outside %.0f to %.0f g, again" % (g, need_g, hi_g))
    slipped = ask_yn(who, "Did the pinion turn on its shaft (pen line broken) in 10 s with %.0f g hung?" % g)
    log.say("  hung %.0f g on the crank = %.3f N m; slipped: %s" % (g, g / 1000.0 * G * crank / 1000.0,
                                                                    "yes" if slipped else "no"))
    if slipped:
        log.say("STOP: the set screw slipped. Tighten it on a filed flat, or pin the hub, and test again.")
        return False
    return True


def run(args, who, log):
    sc = SCALES[args.scale]
    if isinstance(who, PretendGear):
        who.step_g, who.top_g = sc["step_g"], sc["top_g"]
    part = who.ask("Part code of the steel pinion, copied from its label or page:") or "unknown"
    face_p = ask_number(who, "Pinion face in mm (Enter for %.0f):" % PINION_FACE_DEFAULT_MM,
                        PINION_FACE_DEFAULT_MM, 5.0, 30.0)
    if args.face > face_p:
        log.say("STOP: coupon face %.1f mm is wider than the pinion's %.1f mm." % (args.face, face_p))
        return None
    face = args.face
    dface = ask_number(who, "Drum face radius in mm, measured (Enter for %.1f):" % DRUM_FACE_DEFAULT_MM,
                       DRUM_FACE_DEFAULT_MM, 3.0, MAX_DRUM_MM)
    cord = ask_number(who, "Cord diameter in mm, measured (Enter for %.2f):" % CORD_DEFAULT_MM,
                      CORD_DEFAULT_MM, 0.1, 3.0)
    drum = dface + cord / 2      # the cord pulls at its own centre
    cord_kg = ask_number(who, "Cord rated load in kg, from its label (65 lb is 29.5):", None, 1.0, 500.0)
    fence_kg = FENCE_COUPON_NM / (G * drum / 1000.0)
    cap_kg = min(MAX_MASS_KG, CORD_SHARE * cord_kg, fence_kg)
    lift = GEAR_TURNS * 2 * math.pi * drum
    log.say("pinion %s, face %.1f mm, rig shaft %.0f mm; coupon face %.1f mm (meshing)"
            % (part, face_p, PINION_BORE_MM, face))
    log.say("drum face %.2f mm + half of a %.2f mm cord = %.2f mm to the cord's centre"
            % (dface, cord, drum))
    log.say("a step: %d crank turns = %.2f coupon turns, lift %.0f mm" % (PINION_TURNS, GEAR_TURNS, lift))
    log.say("heaviest allowed %.2f kg: the lowest of %.0f kg, %.0f %% of the %.1f kg cord, "
            "and the rig's %.2f N m fence (%.2f kg)"
            % (cap_kg, MAX_MASS_KG, CORD_SHARE * 100, cord_kg, FENCE_COUPON_NM, fence_kg))
    log.say("scale %s, top %.0f g, step %.0f g" % (sc["name"], sc["top_g"], sc["step_g"]))
    log.say("tooth limit at 15 mm: %.3f N m (25 MPa); need %.2f N m; rule: first mark at or above %.3f N m"
            % (LIMIT_NM_15, NEED_NM, NEED_NM / RULE))
    if not slip_test(who, log, sc):
        return None
    if not ask_yn(who, "Tray of soft material at most %d mm below the weight's lowest point, feet clear? "
                       "A slip at the top drops it about %.0f mm." % (TRAY_MM, lift + TRAY_MM)):
        log.say("STOP: no tray. Nothing was hung.")
        return None
    empty = ask_number(who, "Scale empty, hanging straight down, after pressing Tare: what does it show, grams?",
                       None, -sc["top_g"], sc["top_g"])
    log.say("scale empty reading: %.0f g" % empty)
    if abs(empty) > sc["step_g"] / 2:
        log.say("STOP: the scale does not read 0 hanging empty. Tare it hanging.")
        return None
    rows = plan(face, drum)
    hanger = ask_number(who, "Hanger on the scale: hook, bag and the cord below the drum together, grams?",
                        None, 0.0, sc["top_g"] - sc["step_g"])
    log.say("hanger: %.0f g, counted in every step" % hanger)
    if hanger > 0.5 * rows[0]["mass_kg"] * 1000:
        log.say("STOP: the hanger is over half of step 1 (%.0f g)." % (rows[0]["mass_kg"] * 1000))
        return None
    photo0 = who.ask("Photo name of the printed teeth before any load:")
    log.say("photo before load: %s" % photo0)
    clean, marked, caught = None, None, None
    for i, row in enumerate(rows):
        plan_g = row["mass_kg"] * 1000
        if row["torque_nm"] > FENCE_COUPON_NM:
            log.say("STOP: step %d asks %.3f N m on the coupon, over the rig's %.2f N m fence."
                    % (i + 1, row["torque_nm"], FENCE_COUPON_NM))
            break
        if row["mass_kg"] > cap_kg:
            log.say("STOP: step %d asks %.2f kg, over the %.2f kg allowed." % (i + 1, row["mass_kg"], cap_kg))
            break
        if sc["step_g"] > MAX_STEP_SHARE * plan_g:
            log.say("STOP: step %d hangs %.0f g; the %s's %.0f g step is over 1 %% of it. "
                    "Weigh on the small scale (--scale small)." % (i + 1, plan_g, sc["name"], sc["step_g"]))
            break
        hi_g = min(plan_g * (1 + OVER_SHARE) + sc["step_g"], cap_kg * 1000)
        lo_g = plan_g * (1 - UNDER_SHARE)
        log.say("step %d: %.0f %% of limit, %.3f N m on this face = %.3f N m at 15 mm, %.1f MPa; "
                "hang %.0f g in all (%.0f to %.0f), hanger included"
                % (i + 1, row["share"] * 100, row["torque_nm"], row["torque_at_15_nm"],
                   row["stress_mpa"], plan_g, lo_g, hi_g))
        if isinstance(who, PretendGear):
            who.will_weigh(plan_g - hanger, sc["top_g"])
            who.stress, who.step = row["stress_mpa"], i + 1
        parts, total = 0, hanger
        while total < lo_g:
            g = ask_number(who, "Weigh part %d on the hanging scale, grams (so far %.0f of %.0f, hanger in):"
                           % (parts + 1, total, plan_g), None, 0.0, sc["top_g"] - sc["step_g"])
            if total + g > hi_g:
                # fence the typed weight: too much is refused, not logged as load
                print("  that makes %.0f g, over the %.0f g allowed for this step. Weigh a lighter part."
                      % (total + g, hi_g))
                if isinstance(who, PretendGear):
                    who.sum_g -= g
                continue
            parts += 1
            total += g
        t_real = total / 1000.0 * G * drum / 1000.0
        s_real = stress_mpa(t_real, face)
        t15_real = t_real * FACE_WRIST_MM / face
        log.say("  hung %.0f g (hanger and %d parts): %.3f N m, %.1f MPa, %.3f N m at 15 mm"
                % (total, parts, t_real, s_real, t15_real))
        if not ask_yn(who, "Raised it %d crank turns with the pawl down, slowly, then lowered it %d turns "
                           "by hand with the pawl lifted?" % (PINION_TURNS, PINION_TURNS)):
            log.say("STOP: step not run as planned.")
            break
        if ask_yn(who, "Did the pawl catch at any moment: the weight dropped and was stopped by the ratchet?"):
            # a catch loads the teeth up to ~2.9x this step (sim/gear_rig.py v4); this coupon is spent
            caught = i + 1
            photo = who.ask("Photo name for this step:")
            log.say("  PAWL CAUGHT at step %d, photo: %s. The teeth may have seen up to %.0f MPa. "
                    "This step and any after it do not count." % (caught, photo, 2.9 * s_real))
            break
        marks = ask_yn(who, "Marks on any printed tooth, under a lamp, compared with the last photo?")
        photo = who.ask("Photo name for this step:")
        log.say("  marks: %s, photo: %s" % ("yes" if marks else "no", photo))
        this = {"step": i + 1, "torque_nm": t_real, "torque_at_15_nm": t15_real, "stress_mpa": s_real}
        if marks:
            marked = this
            break
        clean = this
        if not ask_yn(who, "Go on to the next step?"):
            log.say("STOP by the person.")
            break
    lo, hi, word = verdict(clean, marked)
    if caught and word != "PASSES":
        word = "VOID: the pawl caught at step %d before the line was settled. Print a new coupon." % caught
    if clean:
        log.say("last clean step %d: %.1f MPa, %.3f N m at 15 mm; need is at most %.1f %% of the first mark"
                % (clean["step"], clean["stress_mpa"], clean["torque_at_15_nm"], hi * 100))
    else:
        log.say("no clean step under load")
    if marked:
        log.say("marks seen at step %d: %.1f MPa, %.3f N m at 15 mm; need is at least %.1f %% of the first mark"
                % (marked["step"], marked["stress_mpa"], marked["torque_at_15_nm"], lo * 100))
    else:
        log.say("no marks seen")
    log.say("RESULT: %s (rule: need <= %d %%)" % (word, RULE * 100))
    return {"clean": clean, "marked": marked, "lo": lo, "hi": hi, "verdict": word, "caught": caught}


def selftest():
    assert abs(LIMIT_NM_15 - 1.83) < 0.01, LIMIT_NM_15
    assert abs(stress_mpa(LIMIT_NM_15, 15) - 25.0) < 1e-9
    assert NEED_NM / (0.96 * LIMIT_NM_15) <= RULE < NEED_NM / (0.90 * LIMIT_NM_15)
    assert abs(SLIP_NM - 0.911) < 0.001, SLIP_NM
    assert abs(GEAR_TURNS * 2 * math.pi * 13.25 - 119) < 1, GEAR_TURNS
    assert max(r["torque_nm"] for r in plan(5.0, 13.25)) < FENCE_COUPON_NM   # 5 mm passes the fence
    p10, p15 = plan(10.0, 10.0), plan(15.0, 10.0)
    assert all(abs(a["stress_mpa"] - b["stress_mpa"]) < 1e-9 for a, b in zip(p10, p15))

    class Quiet(Log):
        def __init__(self): self.path = None; self.lines = []
        def say(self, t): self.lines.append(t)
        def close(self): pass
    ns = lambda face, scale="small": argparse.Namespace(face=face, real=False, scale=scale)
    r = run(ns(5.0), PretendGear(15.0), Quiet())
    assert r["verdict"] == "FAILS", r
    r = run(ns(5.0), PretendGear(24.5), Quiet())          # clean at 24.0, marks at 25.0
    assert r["verdict"] == "PASSES" and r["clean"]["step"] == 9, r
    r = run(ns(5.0), PretendGear(23.0), Quiet())          # clean 22.5, marks 24.0
    assert r["verdict"].startswith("UNDECIDED"), r
    r = run(ns(5.0), PretendGear(99.0), Quiet())          # never marks: all 12 steps clean
    assert r["verdict"] == "PASSES" and r["clean"]["step"] == 12, r
    q = Quiet()                                           # 7.5 mm meets the rig's fence at step 9
    r = run(ns(7.5), PretendGear(99.0), q)
    assert any("STOP: step 9" in l and "fence" in l for l in q.lines), q.lines[-4:]
    q = Quiet()                                           # set screw slips: nothing on the coupon
    r = run(ns(5.0), PretendGear(15.0, slips=True), q)
    assert r is None and any("set screw slipped" in l for l in q.lines) \
        and not any(l.startswith("step 1") for l in q.lines)
    q = Quiet()                                           # catch at step 3 before any mark: void
    r = run(ns(5.0), PretendGear(24.5, catch_step=3), q)
    assert r["caught"] == 3 and r["verdict"].startswith("VOID") and r["clean"]["step"] == 2, r
    r = run(ns(5.0), PretendGear(24.5, catch_step=10), Quiet())   # catch after a passing clean step
    assert r["verdict"] == "PASSES" and r["clean"]["step"] == 9, r
    q = Quiet()
    r = run(ns(15.0), PretendGear(15.0), q)
    assert r is None and any("wider than the pinion" in l for l in q.lines)
    q = Quiet()
    r = run(ns(5.0), PretendGear(15.0, empty_g=4.0), q)
    assert r is None and any("does not read 0" in l for l in q.lines)
    q = Quiet()
    r = run(ns(5.0), PretendGear(15.0, hanger_g=600.0), q)
    assert r is None and any("hanger is over half" in l for l in q.lines)
    q = Quiet()                                           # big scale too coarse for step 1
    run(ns(5.0, "big"), PretendGear(15.0), q)
    assert any("STOP: step 1" in l for l in q.lines)

    class Typed:   # a person who types badly
        def __init__(self, answers): self.a = list(answers)
        def ask(self, q): return self.a.pop(0)
    # step 1 ~940 g: 7890 outside the scale, 801 makes 951 > 950, 790 taken; 'maybe' re-asked
    t = Typed(["X", "", "", "", "29.5",
               "y", "", "500", "929", "no",   # slip test: 500 g refused
               "y", "0", "150", "p0",
               "7890", "801", "790", "yes", "n", "maybe", "y", "p1"])
    q = Quiet()
    r = run(ns(5.0), t, q)
    assert r["marked"]["step"] == 1 and r["verdict"] == "FAILS", r
    assert any("hung 940 g" in l for l in q.lines), q.lines
    for s in range(400):
        for f in (5.0, 6.0, 6.5):
            run(ns(f), PretendGear(99.0, seed=s), Quiet())
        run(ns(5.0, "big"), PretendGear(99.0, seed=s), Quiet())
    print("selftest passed")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--real", action="store_true", help="a person types what they see")
    ap.add_argument("--face", type=float, default=5.0, help="coupon gear face, mm")
    ap.add_argument("--scale", choices=sorted(SCALES), default="small", help="which hanging scale weighs the parts")
    ap.add_argument("--marks-at", type=float, default=18.0, help="dry run: stress at which the pretend gear marks")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()
    if args.selftest:
        selftest()
        return
    if not 5.0 <= args.face <= 30.0:
        sys.exit("face outside 5 to 30 mm")
    run_id = "%06x" % random.getrandbits(24)
    log = Log("gear_coupon_%s.log" % run_id)
    try:
        header(log, args, run_id)
        who = Person() if args.real else PretendGear(args.marks_at)
        run(args, who, log)
    except (KeyboardInterrupt, EOFError):
        log.say("STOP: interrupted. Take the weight off by hand, onto the tray.")
    finally:
        log.say("log written to %s" % log.path)
        log.close()


if __name__ == "__main__":
    main()
