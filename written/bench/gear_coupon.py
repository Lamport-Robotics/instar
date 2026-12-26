#!/usr/bin/env python3
"""Gear coupon: how much load my printed 28 tooth wrist gear takes before its teeth mark.

No motor, no electronics. A person turns the steel pinion by hand; the printed gear
lifts a weight on a string wound on a drum on its own shaft. Load goes up in steps.
After each step the teeth are looked at and photographed. The program asks, logs and
does the sums. It never decides a weight is safe to hang: the person does.

NEEDS
- Python 3.8 or newer, standard library only. No packages.
- A rig holding two shafts 24.0 mm apart (module 1: (20 + 28) / 2 = 24 mm), each
  on its own bearings, clamped to a bench. The pinion shaft is 8 mm: the pinion
  asked for, KHK SS1-20, has an 8 mm bore (KHK catalogue page for SS1-20).
- The steel pinion: module 1, 20 teeth, 20 degree pressure angle. The SS1-20 has a
  10 mm face. Its part code and face are typed in at the start; the program uses
  what is typed, not this note.
- The printed coupon gear: module 1, 28 teeth, face 7.5 mm by default (--face sets
  it). It must be narrower than the pinion so the coupon's own face is what meshes.
  A narrower coupon needs a lighter weight for the same tooth stress; the load is
  scaled, see below. Printed the way the wrist gear will be printed.
- A drum on the printed gear's shaft, radius typed in at the start (default 5 mm: the
  smaller the drum, the lighter the weight), and a cord wound on it. The cord must be
  rated well above the heaviest weight.
- A hanging scale to weigh the weights. Two are named: --scale small, 1000 g in 1 g
  steps (AWS-SR-1), or --scale big, 50 kg in 20 g steps (AWS H-110, the default,
  since the heavy steps are near 18 kg). Each part is weighed hanging straight down
  on a scale zeroed while it hangs empty the same way. Whether either scale shows
  values below zero is not known; the program asks for the empty reading and refuses
  to go on unless it is 0.
- A tray or box of soft material under the weight, no more than 100 mm below it,
  so a slipping tooth or a snapped cord drops the weight a short way. Feet out
  from under it. The handle on the pinion must be let go if the gear slips.

THE SUM (same as sim/wrist_hollow.py)
- Torque at the printed gear T = m * g * r_drum.
- Tooth force at the pitch circle F = T / r_gear, r_gear = 14.0 mm.
- Lewis bending stress s = F / (face * module * Y). Y = 0.349 for 28 teeth is the
  factor that gives my wrist file's tooth limit: 1.83 N m at 25 MPa on a 15 mm face.
- With a narrower face the same stress comes at face/15 of the torque, so every
  result is also given as "torque at 15 mm", the figure that matters for the wrist.
- My rule: the wrist's need, 0.70 N m at the hand gear, must be no more than 40 %
  of the torque at 15 mm at which the teeth first mark.

Run:  python3 gear_coupon.py            (dry run, a pretend gear, the default)
      python3 gear_coupon.py --real     (a person types what they see)
      python3 gear_coupon.py --selftest
"""
import argparse, datetime, json, math, platform, random, sys, os

G = 9.81
MODULE_MM = 1.0
TEETH_GEAR = 28
R_GEAR_MM = MODULE_MM * TEETH_GEAR / 2      # 14.0 mm pitch radius
Y_LEWIS = 0.349                              # see docstring
FACE_WRIST_MM = 15.0                         # the face the wrist will have
NEED_NM = 0.70                               # wrist need at the hand gear
RULE = 0.40                                  # need <= 40 % of first-mark torque
PINION_FACE_DEFAULT_MM = 10.0                # KHK SS1-20, as its catalogue page gives it
PINION_BORE_MM = 8.0                         # KHK SS1-20; logged so the rig is built to it
# Steps as a share of the tooth limit (1.83 N m at 15 mm). Start low so a bad print
# shows itself before the weights get heavy.
STEPS = [0.20, 0.30, 0.40, 0.50, 0.60, 0.70, 0.80, 0.90, 1.00, 1.15, 1.30]
GEAR_TURNS = 5        # turns of the printed gear per step, up and back down
MAX_MASS_KG = 25.0    # refuse a heavier weight. Torque is mass times drum radius, and the
                      # rule needs the teeth taken to about 1.75 N m at 15 mm: on a 5 mm drum
                      # and a 7.5 mm coupon that is about 18 kg. 25 kg is the most a bench
                      # rig, tray and cord are meant for here.
MAX_DRUM_MM = 20.0    # a bigger drum lifts more cord per turn than a bench allows
# The two scales: top of range and step, in grams. A part must read under the top.
SCALES = {"small": {"name": "AWS-SR-1", "top_g": 1000.0, "step_g": 1.0},
          "big": {"name": "AWS H-110", "top_g": 50000.0, "step_g": 20.0}}
MAX_STEP_SHARE = 0.01  # the scale's step must be no more than 1 % of a step's weight,
                       # or the stress it reports is unsure by more than that


def stress_mpa(torque_nm, face_mm):
    f = torque_nm * 1000.0 / R_GEAR_MM        # N
    return f / (face_mm * MODULE_MM * Y_LEWIS)


def torque_for_stress(s_mpa, face_mm):
    return s_mpa * face_mm * MODULE_MM * Y_LEWIS * R_GEAR_MM / 1000.0


LIMIT_NM_15 = torque_for_stress(25.0, FACE_WRIST_MM)    # about 1.83 N m


def plan(face_mm, drum_mm):
    rows = []
    for share in STEPS:
        t15 = share * LIMIT_NM_15
        t = t15 * face_mm / FACE_WRIST_MM               # same stress on this face
        m = t / (G * drum_mm / 1000.0)
        rows.append({"share": share, "torque_nm": t, "torque_at_15_nm": t15,
                     "stress_mpa": stress_mpa(t, face_mm), "mass_kg": m,
                     "cord_mm_per_turn": 2 * math.pi * drum_mm})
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
    """Stands in for the person in a dry run: it 'sees' marks once stress passes
    a hidden figure, and weighs parts with up to 1 % scatter, rounded to the
    scale's step. empty_g is what its scale shows hanging empty."""
    def __init__(self, marks_at_mpa, seed=1, empty_g=0.0):
        self.marks_at = marks_at_mpa
        self.rnd = random.Random(seed)
        self.pending = []
        self.step_g = 1.0
        self.empty_g = empty_g
        self.stress = 0.0

    def ask(self, q):
        if q.startswith("Part code"):
            return "PRETEND-20T"
        if q.startswith("Pinion face"):
            return ""
        if q.startswith("Drum radius"):
            return ""
        if q.startswith("Scale empty"):
            return "%.0f" % self.empty_g
        if q.startswith("Weigh part"):
            g = self.pending.pop(0) * (1 + self.rnd.uniform(-0.01, 0.01))
            return "%.0f" % (round(g / self.step_g) * self.step_g)
        if q.startswith("Tray"):
            return "y"
        if q.startswith("Turned"):
            return "y"
        if q.startswith("Marks"):
            return "y" if self.stress >= self.marks_at else "n"
        if q.startswith("Photo"):
            return "pretend-%d" % self.rnd.randint(100, 999)
        if q.startswith("Go on"):
            return "y"
        return ""

    def will_weigh(self, total_kg, top_g):
        # split into parts each well under the scale's top
        n = math.ceil(total_kg * 1000 / (0.95 * top_g))
        self.pending = [total_kg * 1000 / n] * n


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


def header(log, args, run_id):
    log.say("gear_coupon.py run %s, %s UTC" % (run_id, datetime.datetime.utcnow().isoformat(timespec="seconds")))
    log.say("python %s at %s" % (sys.version.split()[0], sys.executable))
    log.say("os %s, folder %s, mode %s" % (platform.platform(), os.getcwd(), "REAL" if args.real else "DRY RUN"))
    log.say("packages: none beyond the standard library")
    # No hostname and no environment variables are read or written, on purpose.


def run(args, who, log):
    sc = SCALES[args.scale]
    if isinstance(who, PretendGear):
        who.step_g = sc["step_g"]
    part = who.ask("Part code of the steel pinion, copied from its label or page:") or "unknown"
    face_p = ask_number(who, "Pinion face in mm (Enter for %.0f):" % PINION_FACE_DEFAULT_MM,
                        PINION_FACE_DEFAULT_MM, 5.0, 30.0)
    if args.face > face_p:
        # the pinion would then set the meshing face and part of the coupon would not carry
        log.say("STOP: coupon face %.1f mm is wider than the pinion's %.1f mm. Print a narrower coupon."
                % (args.face, face_p))
        return None
    face = args.face
    drum = ask_number(who, "Drum radius in mm to the cord centre, measured (Enter for 5):", 5.0, 3.0, MAX_DRUM_MM)
    log.say("pinion %s, face %.1f mm, rig shaft %.0f mm; coupon face %.1f mm (meshing); drum %.1f mm"
            % (part, face_p, PINION_BORE_MM, face, drum))
    log.say("scale %s, top %.0f g, step %.0f g" % (sc["name"], sc["top_g"], sc["step_g"]))
    log.say("tooth limit at 15 mm: %.2f N m (25 MPa); need %.2f N m; rule need <= %d %% of first mark"
            % (LIMIT_NM_15, NEED_NM, RULE * 100))
    if who.ask("Tray of soft material under the weight, at most 100 mm below, feet clear? (y/n)").lower() != "y":
        log.say("STOP: no tray. Nothing was hung.")
        return None
    # Zero: the scale hangs empty, hook down, the way it weighs, and must show 0.
    # Whether it can show less than 0 is not known, so a 0 is only trusted after Tare.
    empty = ask_number(who, "Scale empty, hanging straight down, after pressing Tare: what does it show, grams?",
                       None, -sc["top_g"], sc["top_g"])
    log.say("scale empty reading: %.0f g" % empty)
    if abs(empty) > sc["step_g"] / 2:
        log.say("STOP: the scale does not read 0 hanging empty. Tare it hanging and start again.")
        return None
    first = None
    for i, row in enumerate(plan(face, drum)):
        if row["mass_kg"] > MAX_MASS_KG:
            log.say("STOP: step %d asks %.1f kg, over the %.0f kg this rig is meant for. "
                    "Use a smaller drum or a narrower coupon." % (i + 1, row["mass_kg"], MAX_MASS_KG))
            break
        if sc["step_g"] > MAX_STEP_SHARE * row["mass_kg"] * 1000:
            log.say("STOP: step %d hangs %.0f g; the %s's %.0f g step is over 1 %% of it. "
                    "Weigh this step on the small scale (--scale small)."
                    % (i + 1, row["mass_kg"] * 1000, sc["name"], sc["step_g"]))
            break
        log.say("step %d: %.0f %% of limit, %.3f N m on this face = %.3f N m at 15 mm, %.1f MPa; hang %.0f g"
                % (i + 1, row["share"] * 100, row["torque_nm"], row["torque_at_15_nm"],
                   row["stress_mpa"], row["mass_kg"] * 1000))
        if isinstance(who, PretendGear):
            who.will_weigh(row["mass_kg"], sc["top_g"])
            who.stress = row["stress_mpa"]
        parts, total = 0, 0.0
        while total < row["mass_kg"] * 1000 * 0.99:
            parts += 1
            g = ask_number(who, "Weigh part %d on the hanging scale, grams (so far %.0f of %.0f):"
                           % (parts, total, row["mass_kg"] * 1000), None, 0.0, sc["top_g"] - sc["step_g"])
            total += g
        t_real = total / 1000.0 * G * drum / 1000.0
        s_real = stress_mpa(t_real, face)
        t15_real = t_real * FACE_WRIST_MM / face
        log.say("  hung %.0f g in %d parts: %.3f N m, %.1f MPa, %.3f N m at 15 mm"
                % (total, parts, t_real, s_real, t15_real))
        if who.ask("Turned the pinion so the gear made %d turns up and %d down, slowly? (y/n)"
                   % (GEAR_TURNS, GEAR_TURNS)).lower() != "y":
            log.say("STOP: step not run as planned.")
            break
        marks = who.ask("Marks on any printed tooth, under a lamp, compared with the last photo? (y/n)").lower()
        photo = who.ask("Photo name for this step:")
        log.say("  marks: %s, photo: %s" % (marks, photo))
        if marks == "y":
            first = {"step": i + 1, "torque_nm": t_real, "torque_at_15_nm": t15_real, "stress_mpa": s_real}
            break
        if who.ask("Go on to the next step? (y/n)").lower() != "y":
            log.say("STOP by the person.")
            break
    if first is None:
        log.say("RESULT: no first-mark figure from this run.")
        return None
    share = NEED_NM / first["torque_at_15_nm"]
    log.say("RESULT: first marks at step %d, %.1f MPa, %.3f N m at 15 mm. Need is %.1f %% of that: %s"
            % (first["step"], first["stress_mpa"], first["torque_at_15_nm"], share * 100,
               "PASSES" if share <= RULE else "FAILS"))
    first["need_share"] = share
    return first


def selftest():
    assert abs(LIMIT_NM_15 - 1.83) < 0.01, LIMIT_NM_15
    assert abs(stress_mpa(LIMIT_NM_15, 15) - 25.0) < 1e-9
    p10 = plan(10.0, 10.0)
    p15 = plan(15.0, 10.0)
    assert all(abs(a["stress_mpa"] - b["stress_mpa"]) < 1e-9 for a, b in zip(p10, p15))
    assert abs(p10[0]["torque_nm"] / p15[0]["torque_nm"] - 10 / 15) < 1e-9
    class Quiet(Log):
        def __init__(self): self.path = None; self.lines = []
        def say(self, t): self.lines.append(t)
        def close(self): pass
    ns = lambda face, scale: argparse.Namespace(face=face, real=False, scale=scale)
    # marks at 15 MPa on a 7.5 mm coupon, big scale: first mark well under the rule, fails
    r = run(ns(7.5, "big"), PretendGear(15.0), Quiet())
    assert r and r["need_share"] > RULE, r
    # marks at 24 MPa on 7.5 mm, big scale: needs heavy steps, passes near the line
    r = run(ns(7.5, "big"), PretendGear(24.0), Quiet())
    assert r and r["need_share"] <= RULE + 0.02, r
    # never marks on 7.5 mm: every step run (the last is about 24 kg), no figure
    q = Quiet()
    r = run(ns(7.5, "big"), PretendGear(99.0), q)
    assert r is None and any(l.startswith("step 11") for l in q.lines)
    # never marks on a 10 mm coupon: stops at the 25 kg fence with no figure
    q = Quiet()
    r = run(ns(10.0, "big"), PretendGear(99.0), q)
    assert r is None and any("over the 25 kg" in l for l in q.lines)
    # coupon wider than the 10 mm pinion: refused before anything is hung
    q = Quiet()
    r = run(ns(15.0, "big"), PretendGear(15.0), q)
    assert r is None and any("wider than the pinion" in l for l in q.lines)
    # scale not reading 0 empty: refused
    q = Quiet()
    r = run(ns(7.5, "big"), PretendGear(15.0, empty_g=40.0), q)
    assert r is None and any("does not read 0" in l for l in q.lines)
    # small scale on a 7.5 mm coupon: the first step (about 3.7 kg) is weighed in parts
    r = run(ns(7.5, "small"), PretendGear(15.0), Quiet())
    assert r and r["need_share"] > RULE, r
    # big scale on a 5 mm coupon: first step about 2.5 kg, 20 g is 0.8 % of it, allowed
    r = run(ns(5.0, "big"), PretendGear(15.0), Quiet())
    assert r is not None
    print("selftest passed")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--real", action="store_true", help="a person types what they see")
    ap.add_argument("--face", type=float, default=7.5, help="coupon gear face, mm")
    ap.add_argument("--scale", choices=sorted(SCALES), default="big", help="which hanging scale weighs the parts")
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
