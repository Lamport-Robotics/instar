#!/usr/bin/env python3
"""Sheath friction rig: how much of a pull on a line gets through a bend.

Why: my thumb servos sit in the forearm. Their lines run in PTFE sheaths
along the forearm and in the palm, and cross the wrist bare, through the
hollow wrist's bore, turning over fixed edges or small pulleys (two turns of
about 64 degrees each in my wrist layout). My thumb design needs the measured
share of pull that arrives, not my 61 % guess (cable-in-conduit mu 0.147,
not my parts).

Version 4 answers the review of version 3:
  - ZERO AS HELD. At every wrap, and before the weights are weighed, the
    scale is held empty the way it will pull and zeroed (tare) there. Then it
    reads 0 empty whatever its hook weighs and whether or not its display
    can show less than zero. The program asks for the empty reading after
    zeroing and will not go on unless it is within ZERO_TOL_G of 0. Whether
    the AWS-SR-1 shows negative values is not known to me; this way it does
    not matter.
  - The scale is zeroed hanging straight down, empty, BEFORE the weights are
    weighed, and that empty reading is checked too.
  - New rows: a bare line over a fixed steel pin at 64 degrees, the angle of
    one turn in my wrist, and the same line over a small pulley at 64
    degrees. Both use a straight bare row (no sheath, no pin) as their
    reference. For the pin, mu is given. For the pulley only the share is
    given: a pulley does not follow the capstan sum, so a mu would mean
    nothing. The share is what that pulley passed at that angle and those
    loads, no others.
  - At 64 degrees lift and lower differ less, so each reading weighs more:
    those rows take 5 readings each, not 3.
  - The header no longer has the sheaths crossing the wrist.

Version 3 named the scale, AWS-SR-1, 1000 g x 1 g, hanging (awscales.com),
cut the second weight to 300 g and gives no figure for a row with a reading
at the scale's top. Version 2 read both weights on one wrap, took the
straight row's loss off each bend, gave the share both ways and named the
weights as weighed.

Needs: Python 3.8+, no packages, no motor, no power.
Parts: Capricorn XS PTFE tube 1.9 mm ID / 4.0 mm OD; PowerPro Spectra 65 lb
line (diameter measured with calipers, entered below); a former about 20 mm
in radius; a smooth steel pin (a drill shank, 3 to 6 mm) held rigid; a small
ball-bearing pulley; a protractor or a printed 64 degree template; the
HANGING digital scale, 1000 g x 1 g, with a tare (zero) button; weights of
about 200 g and 300 g. A kitchen pan scale will not do: a pan reads a push.

The rig:
  - A weight hangs on the far end of the line, 2 to 5 cm above something
    soft. Keep hands and feet out from under it.
  - The near end of the line is tied to the scale's hook.
  - Sheath rows: the sheath is wrapped round the former by 0, 90 or 180
    degrees, both ends taped down so it cannot slide.
  - Bare rows: the line alone. Straight (0): nothing touches it. Pin (64):
    the line turns 64 degrees over the fixed pin. Pulley (64): the same over
    the pulley. The angle is the change in the line's direction.
  - Before each row: hold the scale empty, pointing the way it will pull,
    press zero, and type what it then shows.
  - LIFT: pull slowly and steadily so the weight rises; read the scale while
    it moves, not at the start (the start can stick).
  - LOWER: let the weight down slowly against the scale; read it while it
    moves.
  - If the scale shows overload or its top, type 1000.

Sum (capstan): lifting, F_lift = W * exp(mu * theta) * k; lowering,
F_lower = W * exp(-mu * theta) / k, where k is what the rig loses with no
bend. At 0 degrees ln(F_lift / F_lower) = 2 ln k. So the bend's own
  mu = [ln(F_lift/F_lower) at theta - same at the reference row] / (2 theta)
  bend only passes exp(-[ln(F_lift/F_lower) - reference] / 2)
The second line holds for a pulley too; the first only for sliding contact.
As measured: W / F_lift, the bend plus the rig's own loss.
My rule, written before the test, is read off the share AS MEASURED through
the sheath at 180 degrees: below 60 %, I try a metal spring tube next. The
pin and pulley rows have no rule yet; they choose between a fixed edge and a
pulley in the wrist, and that choice is mine after I see them.

Dry run is the default: a pretend rig and scale, so the whole program can be
tried with nobody at it. Use --real to type readings. Every line is also
written to sheath_rig_<time>.log.
"""
import argparse, math, random, sys, time

# (name, what bends the line, angle deg, reference row, readings each way)
# A reference row must come before the rows that use it.
ROWS = [
    ("sheath 0",   "sheath", 0,   None,       3),
    ("sheath 90",  "sheath", 90,  "sheath 0", 3),
    ("sheath 180", "sheath", 180, "sheath 0", 3),
    ("bare 0",     "bare",   0,   None,       5),
    ("pin 64",     "pin",    64,  "bare 0",   5),
    ("pulley 64",  "pulley", 64,  "bare 0",   5),
]
RULE_ROW = "sheath 180"
RULE_SHARE = 0.60           # below this, measured, try a spring tube
SCALE_MAX_G = 1000          # AWS-SR-1 range, from the maker's page
SCALE_TOP_G = 990           # a reading this high may be clipped: no figure
ZERO_TOL_G = 1              # after zeroing, the empty scale must read 0 +-1
MAX_WEIGHT_G = 400          # refuse heavier: lift would leave the scale at
                            # mu 0.3, and a falling weight is the hazard here
WEIGHTS_G = (200, 300)      # nominal; each is weighed before use

class Log:
    def __init__(self, path=None):
        self.f = open(path or time.strftime("sheath_rig_%Y%m%d_%H%M%S.log"), "w")
    def __call__(self, *a):
        s = " ".join(str(x) for x in a)
        print(s); self.f.write(s + "\n"); self.f.flush()

def ask_number(prompt, lo, hi):
    while True:
        s = input(prompt + " ").strip()
        try:
            v = float(s)
        except ValueError:
            print("  a number, please"); continue
        if not math.isfinite(v) or v < lo or v > hi:
            print(f"  must be between {lo} and {hi}"); continue
        return v

class RealRig:
    def setup(self):
        d = ask_number("Line diameter by calipers, mm:", 0.05, 2.0)
        r = ask_number("Former radius to the sheath's middle, mm:", 5, 100)
        p = ask_number("Pin diameter, mm:", 1, 20)
        return d, r, p
    def zero(self, where):
        input(f"Hold the scale EMPTY, {where}, press its zero button, "
              "press Enter")
        return ask_number("  What does the empty scale show now, g:",
                          -SCALE_MAX_G, SCALE_MAX_G)
    def set_row(self, name, angle):
        input(f"Set up row '{name}' ({angle} deg), press Enter")
    def weight(self, nominal):
        return ask_number(f"Weight near {nominal} g, hanging straight down, g:",
                          1, SCALE_MAX_G)
    def reading(self, kind, name, w, i):
        input(f"  {name}, weight {w:.0f} g, {kind} #{i+1}: set up, press Enter")
        return ask_number(f"  scale while moving, g (overload: type "
                          f"{SCALE_MAX_G}):", -SCALE_MAX_G, SCALE_MAX_G)

class FakeRig:
    """Pretend rig and scale. mu for the sheath and the pin, a pulley that
    passes pulley_share each way, a straight loss k, a hook of hook_g, 1 %
    scatter, a display that stops at SCALE_MAX_G and, if floor0, at 0.
    tare_err_g: the scale reads this empty after zeroing (a bad zero)."""
    def __init__(self, mu=0.15, pin_mu=0.2, pulley_share=0.95, k=1.0,
                 hook_g=0.0, floor0=False, tare_err_g=0.0, seed=1):
        self.mu, self.pin_mu, self.ps, self.k = mu, pin_mu, pulley_share, k
        self.hook, self.floor0, self.err = hook_g, floor0, tare_err_g
        self.rng = random.Random(seed)
        self.tare = 0.0; self.dir_deg = 180
    def _hook_now(self):
        # the hook's weight along the pull: pulling up (0) it adds, down subtracts
        return self.hook * math.cos(math.radians(self.dir_deg))
    def _show(self, true_g):
        v = true_g + self._hook_now() - self.tare
        if self.floor0: v = max(0.0, v)
        return min(SCALE_MAX_G, round(v))
    def setup(self):
        return 0.40, 20.0, 4.0
    def zero(self, where):
        self.tare = self._hook_now() - self.err
        return self._show(0.0)
    def set_row(self, name, angle):
        self.dir_deg = angle
        self.kind = name.split()[0]
    def point_down(self):
        self.dir_deg = 180
    def weight(self, nominal):
        # zeroed hanging down, the weight reads itself plus any bad zero
        return min(SCALE_MAX_G, round(nominal * 1.01 + self.err))
    def reading(self, kind, name, w, i):
        th = math.radians(self.dir_deg)
        if self.kind == "pulley":
            f = w / self.ps * self.k if kind == "lift" else w * self.ps / self.k
        else:
            mu = {"sheath": self.mu, "pin": self.pin_mu, "bare": 0.0}[self.kind]
            f = (w * math.exp(mu * th) * self.k if kind == "lift"
                 else w * math.exp(-mu * th) / self.k)
        return self._show(f * (1 + self.rng.gauss(0, 0.01)))

def mean(xs): return sum(xs) / len(xs)

def checked_zero(rig, where, log):
    for _ in range(3):
        z = rig.zero(where)
        if abs(z) <= ZERO_TOL_G:
            log(f"zeroed {where}: empty scale reads {z:+.0f} g")
            return
        log(f"empty scale reads {z:+.0f} g after zeroing {where}: zero again")
    raise SystemExit("the scale would not zero; stopping with no figures")

def run(rig, log, weights=WEIGHTS_G, rows=ROWS):
    names = [r[0] for r in rows]
    for name, _, _, ref, _ in rows:
        assert ref is None or names.index(ref) < names.index(name), name
    d, r, p = rig.setup()
    log(f"line {d:.2f} mm; former radius {r:.1f} mm; pin {p:.1f} mm "
        "(recorded only: the sums do not use them)")
    if hasattr(rig, "point_down"): rig.point_down()
    checked_zero(rig, "hanging straight down", log)
    ws = {}
    for nominal in weights:
        w = rig.weight(nominal)
        if w > MAX_WEIGHT_G:
            raise SystemExit(f"weight {w:.0f} g above {MAX_WEIGHT_G} g, stopping")
        ws[nominal] = w
        log(f"weight near {nominal} g weighs {w:.0f} g")
    lr_of = {}      # (row, nominal) -> ln(lift/lower)
    results = {}
    for name, bend_by, ang, ref, n in rows:
        rig.set_row(name, ang)
        checked_zero(rig, f"pointing the way it pulls for '{name}'", log)
        for nominal in weights:
            w = ws[nominal]
            lifts = [rig.reading("lift", name, w, i) for i in range(n)]
            lowers = [rig.reading("lower", name, w, i) for i in range(n)]
            fl, fd = mean(lifts), mean(lowers)
            log(f"W {w:.0f} g  {name:10s}  lift {fl:.0f} g "
                f"({', '.join(f'{x:.0f}' for x in lifts)})  lower {fd:.0f} g "
                f"({', '.join(f'{x:.0f}' for x in lowers)})")
            if max(lifts + lowers) >= SCALE_TOP_G:
                log(f"  a reading at the scale's top ({SCALE_TOP_G} g or more): "
                    "may be clipped, no figure from this row")
                continue
            if min(lifts + lowers) <= 0:
                log("  a reading of zero or less: the scale may stop at 0, "
                    "no figure from this row")
                continue
            lr = math.log(fl / fd)
            lr_of[(name, nominal)] = lr
            measured = w / fl
            if ref is None:
                log(f"  straight: rig loses {(1 - measured)*100:.1f} % lifting "
                    f"(ln lift/lower {lr:.3f}, taken off the rows after it)")
                results[(name, nominal)] = (measured, None, None)
                continue
            if (ref, nominal) not in lr_of:
                log(f"  no '{ref}' figure for this weight: as measured only")
                mu = bend = None
            else:
                extra = lr - lr_of[(ref, nominal)]
                bend = math.exp(-extra / 2)
                mu = None if bend_by == "pulley" else extra / (2 * math.radians(ang))
            s = f"  arrives as measured {measured*100:.1f} %"
            if bend is not None:
                s += f"; bend only passes {bend*100:.1f} %"
            if mu is not None:
                s += f", mu {mu:.3f}"
            if bend_by == "pulley":
                s += " (a pulley: share only, at this angle and load)"
            log(s)
            results[(name, nominal)] = (measured, mu, bend)
    for nominal in weights:
        s = results.get((RULE_ROW, nominal))
        if s:
            verdict = "keep PTFE" if s[0] >= RULE_SHARE else "try a spring tube"
            extra = f", bend only {s[2]*100:.1f} %" if s[2] is not None else ""
            log(f"W {ws[nominal]:.0f} g, {RULE_ROW}: {s[0]*100:.1f} % arrives "
                f"as measured{extra}; rule {RULE_SHARE*100:.0f} % on the "
                f"measured share: {verdict}")
        else:
            log(f"W {ws[nominal]:.0f} g, {RULE_ROW}: no figure")
    return results

def avg(res, row, i):
    v = [x[i] for k, x in res.items() if k[0] == row and x[i] is not None]
    return mean(v) if v else None

def selftest():
    quiet = lambda *a: None
    grab = lambda out: (lambda *a: out.append(" ".join(map(str, a))))
    # 1. No loss, no hook: sheath and pin mu come back.
    for mu in (0.05, 0.15, 0.3):
        res = run(FakeRig(mu, pin_mu=mu, seed=3), quiet)
        assert abs(avg(res, "sheath 180", 1) - mu) < 0.012, mu
        assert abs(avg(res, "pin 64", 1) - mu) < 0.02, (mu, avg(res, "pin 64", 1))
    # 2. True 0.100, 3 % straight loss: mu and bend-only come back, measured lower.
    res = run(FakeRig(0.100, k=1.03, seed=5), quiet)
    for row in ("sheath 90", "sheath 180"):
        assert abs(avg(res, row, 1) - 0.100) < 0.01, row
    assert abs(avg(res, "sheath 180", 2) - math.exp(-0.1 * math.pi)) < 0.02
    assert avg(res, "sheath 180", 0) < avg(res, "sheath 180", 2)
    # 3. The review's case: display stops at 0, 25 g hook, true 0.17 must
    #    FAIL the rule (arrives 56.9 %), and true 0.15 read near 0.15.
    out = []
    res = run(FakeRig(0.17, k=1.0, hook_g=25, floor0=True, seed=11), grab(out))
    assert abs(avg(res, "sheath 180", 1) - 0.17) < 0.012, avg(res, "sheath 180", 1)
    assert any("try a spring tube" in s for s in out)
    res = run(FakeRig(0.15, hook_g=25, floor0=True, seed=12), quiet)
    assert abs(avg(res, "sheath 90", 1) - 0.15) < 0.015
    # 4. A bad zero is caught: the program stops, gives no figures.
    try:
        run(FakeRig(0.15, tare_err_g=5), quiet); assert False, "bad zero passed"
    except SystemExit as e:
        assert "would not zero" in str(e)
    # 5. Pulley: share only, no mu, share back within 2 points.
    res = run(FakeRig(pulley_share=0.93, k=1.03, seed=4), quiet)
    assert avg(res, "pulley 64", 1) is None
    assert abs(avg(res, "pulley 64", 2) - 0.93) < 0.02, avg(res, "pulley 64", 2)
    # 6. mu 0.3 with a 30 g hook and 3 % loss stays on the scale at 300 g and
    #    trips the rule; mu 0.05 does not; last lines name weighed weights.
    out = []
    res = run(FakeRig(0.3, k=1.03, hook_g=30), grab(out))
    assert ("sheath 180", 300) in res
    assert any("try a spring tube" in s for s in out)
    out = []
    run(FakeRig(0.05), grab(out))
    assert not any("try a spring tube" in s for s in out)
    assert any("W 202 g, sheath 180" in s for s in out), out[-2:]
    # 7. Very high friction: 300 g clips and gives no figure, 200 g still does.
    out = []
    res = run(FakeRig(0.45, seed=9), grab(out))
    assert ("sheath 180", 300) not in res and ("sheath 180", 200) in res
    assert any("scale's top" in s for s in out)
    print("selftest passed")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--real", action="store_true", help="type real readings")
    ap.add_argument("--fake-mu", type=float, default=0.15)
    ap.add_argument("--fake-pin-mu", type=float, default=0.20)
    ap.add_argument("--fake-pulley", type=float, default=0.95,
                    help="pretend share a pulley passes each way")
    ap.add_argument("--fake-k", type=float, default=1.03,
                    help="pretend straight loss factor")
    ap.add_argument("--fake-hook", type=float, default=20.0,
                    help="pretend hook weight, g")
    ap.add_argument("--fake-floor0", action="store_true",
                    help="pretend display cannot show below 0")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        selftest(); sys.exit(0)
    log = Log()
    log("REAL readings" if a.real else
        f"DRY RUN, pretend mu {a.fake_mu}, pin {a.fake_pin_mu}, pulley "
        f"{a.fake_pulley}, straight loss {a.fake_k}, hook {a.fake_hook} g")
    try:
        run(RealRig() if a.real else
            FakeRig(a.fake_mu, a.fake_pin_mu, a.fake_pulley, a.fake_k,
                    a.fake_hook, a.fake_floor0), log)
    except (KeyboardInterrupt, EOFError):
        log("stopped by the person at the rig; readings so far are above")
        sys.exit(1)
