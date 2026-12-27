#!/usr/bin/env python3
"""Sheath friction rig: how much of a pull on a line gets through a bend.

Why: my thumb servos sit in the forearm. Their lines run in PTFE sheaths
along the forearm and in the palm, and cross the wrist bare, through the
hollow wrist's bore, then turn across the arm in an S of two turns on
idlers (90 degrees each in wrist layout version 8). My thumb design needs
the measured share of pull that arrives, not a guess. The wrist layout asks
each turn of the S to pass 90.4 %.

Version 5 answers the review of version 4:
  - A ZERO THAT WILL NOT TAKE SKIPS ITS ROW ONLY. The sentence goes into the
    log, the rows after it still run, and the closing lines (the rule, each
    row's result) are always written, also after Ctrl-C or the end of input.
    Only the first zero, hanging down to weigh the weights of a set, stops
    that whole set, since no row of it can be worked without them.
  - SPREAD. Each mean is printed with its standard deviation and n. Each
    share and mu is printed with a 90 % range (Student t on n-1, errors of
    the row and its reference added). Against the 90.4 % line a pin or
    pulley row says "clears" only if the whole range is above it, "fails"
    only if the whole range is below it, else "not shown either way".
  - HEAVY SET. Three rows (bare, pin, pulley) at about 2 kg on the 50 kg x
    20 g hanging scale (American Weigh Scales H-110), nearer the 47.5 N
    stall pull at the spool than 200 and 300 g are (4 and 6 % of it). 20 g
    steps are 1 % of 2 kg; under 2 kg the program refuses that scale.
  - ANGLE 90, the wrist's own turn. The pin and pulley rows ask for a
    printed 90 degree template taped behind the pin, the line kept on its
    two marks, and print what mu would be if the angle were 10 deg off.
  - The pretend rig's hanging scale now pulls up on the weight with its hook
    below it, as a real one does (was turned the wrong way; no figure moved).

Needs: Python 3.8+, no packages, no motor, no power.
Parts: Capricorn XS PTFE tube 1.9 mm ID / 4.0 mm OD; PowerPro Spectra 65 lb
line (diameter by calipers, entered below); a former about 20 mm in radius;
a smooth steel pin (a drill shank, 3 to 6 mm) held rigid; a small
ball-bearing pulley; a printed 90 degree template; two HANGING digital
scales with a zero (tare) button: AWS-SR-1, 1000 g x 1 g, and AWS H-110,
50 kg x 20 g; weights of about 200 g, 300 g and 2 kg. Whether each scale
zeroes while held sideways or upside down is not known to me; a row whose
zero will not take is skipped and logged.

SAFETY: the 2 kg weight hangs 2 to 5 cm above something soft. Keep hands and
feet out from under it. The line (65 lb) is far stronger than 2 kg, but a
knot or a sharp pin edge can cut it.

The rig:
  - A weight hangs on the far end of the line; the near end is tied to the
    scale's hook.
  - Sheath rows: the sheath wrapped round the former by 0, 90 or 180
    degrees, both ends taped down.
  - Bare rows: the line alone. Straight (0): nothing touches it. Pin (90):
    it turns 90 degrees over the fixed pin. Pulley (90): the same over the
    pulley. The angle is the change in the line's direction.
  - Before each row: hold the scale empty, pointing the way it will pull,
    press zero, and type what it shows.
  - LIFT: pull slowly and steadily so the weight rises; read while it moves.
  - LOWER: let the weight down slowly against the scale; read while it moves.
  - Overload or the scale's top: type the scale's top.

Sum (capstan): lifting, F_lift = W exp(mu theta) k; lowering,
F_lower = W exp(-mu theta) / k, k the rig's loss with no bend. So
  mu = [ln(F_lift/F_lower) - same at the reference row] / (2 theta)
  bend only passes exp(-[ln(F_lift/F_lower) - reference] / 2)
The second holds for a pulley too; the first only for sliding contact.
As measured: W / F_lift, the bend plus the rig's own loss.
Rule, written before the test, on the share AS MEASURED through the sheath
at 180 degrees with the light weights: below 60 %, I try a metal spring
tube next. Pin and pulley rows are read against the 90.4 % line.

Dry run is the default: a pretend rig and scales. --real to type readings.
Every line is also written to sheath_rig_<time>.log.
"""
import argparse, math, random, sys, time

# Scales: name -> (top g, step g, zero tolerance g, top reading treated as clipped)
SCALES = {
    "AWS-SR-1": (1000, 1, 1, 990),
    "AWS H-110": (50000, 20, 20, 49000),
}
# Sets: weights (nominal g), scale, heaviest allowed g
SETS = {
    "light": ((200, 300), "AWS-SR-1", 400),    # 400: at mu 0.3 lift tops 1 kg
    "heavy": ((2000,), "AWS H-110", 2500),     # nearer the working pull
}
HEAVY_MIN_G = 2000          # 20 g steps: under 2 kg a step is over 1 %
# (name, what bends the line, angle deg, reference row, readings, set)
ROWS = [
    ("sheath 0",   "sheath", 0,   None,       3, "light"),
    ("sheath 90",  "sheath", 90,  "sheath 0", 3, "light"),
    ("sheath 180", "sheath", 180, "sheath 0", 3, "light"),
    ("bare 0",     "bare",   0,   None,       5, "light"),
    ("pin 90",     "pin",    90,  "bare 0",   5, "light"),
    ("pulley 90",  "pulley", 90,  "bare 0",   5, "light"),
    ("bare 0 H",   "bare",   0,   None,       5, "heavy"),
    ("pin 90 H",   "pin",    90,  "bare 0 H", 5, "heavy"),
    ("pulley 90 H","pulley", 90,  "bare 0 H", 5, "heavy"),
]
RULE_ROW = "sheath 180"
RULE_SHARE = 0.60
IDLER_LINE = 0.904          # each turn of the wrist's S must pass this
T90 = {2: 2.920, 3: 2.353, 4: 2.132, 5: 2.015, 6: 1.943}  # t, 90 % two-sided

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
    def use_scale(self, name):
        self.top = SCALES[name][0]
        input(f"Use the {name} scale now, press Enter")
    def hang_scale(self):
        pass
    def zero(self, where):
        input(f"Hold the scale EMPTY, {where}, press its zero button, "
              "press Enter")
        return ask_number("  What does the empty scale show now, g:",
                          -self.top, self.top)
    def set_row(self, name, angle):
        extra = (" Tape the 90 degree template behind the pin; keep the line "
                 "on its marks." if angle == 90 and "sheath" not in name else "")
        input(f"Set up row '{name}' ({angle} deg).{extra} Press Enter")
    def weight(self, nominal):
        return ask_number(f"Weight near {nominal} g, hanging straight down, g:",
                          1, self.top)
    def reading(self, kind, name, w, i):
        input(f"  {name}, weight {w:.0f} g, {kind} #{i+1}: set up, press Enter")
        return ask_number(f"  scale while moving, g (overload: type "
                          f"{self.top}):", -self.top, self.top)

class FakeRig:
    """Pretend rig and scales. dir_deg is the way the scale pulls on the line:
    0 straight up (the scale hangs, its hook below it, as when weighing),
    180 straight down. The hook's weight adds to the reading at 0 and takes
    off at 180. bad_zero_rows: rows whose zero will not take."""
    def __init__(self, mu=0.15, pin_mu=0.05, pulley_share=0.95, k=1.0,
                 hook_g=0.0, floor0=False, tare_err_g=0.0, scatter=0.01,
                 bad_zero_rows=(), seed=1):
        self.mu, self.pin_mu, self.ps, self.k = mu, pin_mu, pulley_share, k
        self.hook, self.floor0, self.err = hook_g, floor0, tare_err_g
        self.sc, self.bad = scatter, set(bad_zero_rows)
        self.rng = random.Random(seed)
        self.tare = 0.0; self.dir_deg = 0; self.row = None
        self.use_scale("AWS-SR-1")
    def use_scale(self, name):
        self.top, self.step = SCALES[name][0], SCALES[name][1]
    def _hook_now(self):
        return self.hook * math.cos(math.radians(self.dir_deg))
    def _show(self, true_g):
        v = true_g + self._hook_now() - self.tare
        if self.floor0: v = max(0.0, v)
        return min(self.top, self.step * round(v / self.step))
    def setup(self):
        return 0.40, 20.0, 4.0
    def hang_scale(self):
        self.dir_deg = 0; self.row = None
    def zero(self, where):
        bad = 7 * self.step if self.row in self.bad else 0
        self.tare = self._hook_now() - self.err - bad
        return self._show(0.0)
    def set_row(self, name, angle):
        self.dir_deg = angle; self.row = name
        self.kind = name.split()[0]
    def weight(self, nominal):
        return self._show(nominal * 1.01)
    def reading(self, kind, name, w, i):
        th = math.radians(self.dir_deg)
        if self.kind == "pulley":
            f = w / self.ps * self.k if kind == "lift" else w * self.ps / self.k
        else:
            mu = {"sheath": self.mu, "pin": self.pin_mu, "bare": 0.0}[self.kind]
            f = (w * math.exp(mu * th) * self.k if kind == "lift"
                 else w * math.exp(-mu * th) / self.k)
        return self._show(f * (1 + self.rng.gauss(0, self.sc)))

def mean(xs): return sum(xs) / len(xs)
def sd(xs):
    m = mean(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))

def checked_zero(rig, where, tol, log):
    """True if the empty scale reads within tol of 0 after zeroing."""
    for _ in range(3):
        z = rig.zero(where)
        if abs(z) <= tol:
            log(f"zeroed {where}: empty scale reads {z:+.0f} g")
            return True
        log(f"empty scale reads {z:+.0f} g after zeroing {where}: zero again")
    log(f"the scale would not zero {where}")
    return False

def ln_ratio_var(lifts, lowers, step):
    """Variance of ln(mean lift / mean lower). A row with no scatter still
    carries the scale's step (uniform, step^2/12)."""
    v = 0.0
    for xs in (lifts, lowers):
        s2 = max(sd(xs) ** 2, step ** 2 / 12)
        v += s2 / len(xs) / mean(xs) ** 2
    return v

def run(rig, log, rows=ROWS, results=None):
    """Fills results as it goes, so the closing lines can be written whatever
    stops it. results[(row, nominal)] = dict of figures."""
    results = {} if results is None else results
    names = [r[0] for r in rows]
    for name, _, _, ref, _, _ in rows:
        assert ref is None or names.index(ref) < names.index(name), name
    ws_all = {}
    try:
        d, r, p = rig.setup()
        log(f"line {d:.2f} mm; former radius {r:.1f} mm; pin {p:.1f} mm "
            "(recorded only: the sums do not use them)")
        lr_of = {}                    # (row, nominal) -> (ln lift/lower, var, df)
        done_sets = {}
        for name, bend_by, ang, ref, n, set_name in rows:
            weights, scale, wmax = SETS[set_name]
            top, step, tol, clip = SCALES[scale]
            if set_name not in done_sets:
                rig.use_scale(scale)
                rig.hang_scale()
                ok = checked_zero(rig, f"hanging straight down ({scale})", tol, log)
                ws = {}
                if ok:
                    for nominal in weights:
                        w = rig.weight(nominal)
                        if w > wmax:
                            log(f"weight {w:.0f} g above {wmax} g: refused")
                            continue
                        if set_name == "heavy" and w < HEAVY_MIN_G:
                            log(f"weight {w:.0f} g under {HEAVY_MIN_G} g on "
                                f"{scale}: steps too coarse, refused")
                            continue
                        ws[nominal] = w
                        log(f"weight near {nominal} g weighs {w:.0f} g")
                else:
                    log(f"no weights weighed: every '{set_name}' row is skipped")
                done_sets[set_name] = ws
                ws_all.update({(set_name, k): v for k, v in ws.items()})
            ws = done_sets[set_name]
            if not ws:
                continue
            rig.set_row(name, ang)
            if not checked_zero(rig, f"pointing the way it pulls for '{name}'",
                                tol, log):
                log(f"row '{name}' skipped: no zero, no figures")
                continue
            for nominal, w in ws.items():
                lifts = [rig.reading("lift", name, w, i) for i in range(n)]
                lowers = [rig.reading("lower", name, w, i) for i in range(n)]
                fl, fd = mean(lifts), mean(lowers)
                log(f"W {w:.0f} g  {name:11s}  lift {fl:.0f} g sd {sd(lifts):.1f} "
                    f"n {n} ({', '.join(f'{x:.0f}' for x in lifts)})  lower "
                    f"{fd:.0f} g sd {sd(lowers):.1f} n {n} "
                    f"({', '.join(f'{x:.0f}' for x in lowers)})")
                if max(lifts + lowers) >= clip:
                    log(f"  a reading at the scale's top ({clip} g or more): "
                        "may be clipped, no figure from this row")
                    continue
                if min(lifts + lowers) <= 0:
                    log("  a reading of zero or less: no figure from this row")
                    continue
                lr = math.log(fl / fd)
                var = ln_ratio_var(lifts, lowers, step)
                lr_of[(name, nominal)] = (lr, var, n - 1)
                measured = w / fl
                m_sd = measured * math.sqrt(max(sd(lifts) ** 2, step ** 2 / 12)
                                            / n) / fl
                t = T90[n - 1]
                res = {"measured": measured, "m_lo": measured - t * m_sd,
                       "m_hi": measured + t * m_sd, "mu": None, "bend": None}
                results[(name, nominal)] = res
                if ref is None:
                    log(f"  straight: rig loses {(1 - measured)*100:.1f} % lifting "
                        f"(ln lift/lower {lr:.3f} +- {math.sqrt(var):.3f}, taken "
                        "off the rows after it)")
                    continue
                s = (f"  arrives as measured {measured*100:.1f} % "
                     f"(90 %: {res['m_lo']*100:.1f} to {res['m_hi']*100:.1f})")
                if (ref, nominal) not in lr_of:
                    log(s + f"; no '{ref}' figure for this weight: as measured only")
                    continue
                rlr, rvar, rdf = lr_of[(ref, nominal)]
                extra = lr - rlr
                e_sd = math.sqrt(var + rvar)
                t = T90[min(n - 1, rdf)]          # the smaller df: wider range
                bend = math.exp(-extra / 2)
                b_lo = math.exp(-(extra + t * e_sd) / 2)
                b_hi = math.exp(-(extra - t * e_sd) / 2)
                res.update(bend=bend, b_lo=b_lo, b_hi=b_hi)
                s += (f"; bend only passes {bend*100:.1f} % "
                      f"(90 %: {b_lo*100:.1f} to {b_hi*100:.1f})")
                if bend_by != "pulley":
                    th = math.radians(ang)
                    mu = extra / (2 * th)
                    res["mu"] = mu
                    s += f", mu {mu:.3f} +- {t * e_sd / (2 * th):.3f} (90 %)"
                    if ang:
                        s += (f"; at {ang-10} / {ang+10} deg it would be "
                              f"{extra/(2*math.radians(ang-10)):.3f} / "
                              f"{extra/(2*math.radians(ang+10)):.3f}")
                else:
                    s += " (a pulley: share only, at this angle and load)"
                log(s)
                if bend_by in ("pin", "pulley"):
                    if b_lo > IDLER_LINE:   v = "clears"
                    elif b_hi < IDLER_LINE: v = "fails"
                    else:                   v = "not shown either way"
                    res["idler"] = v
                    log(f"  against the wrist's {IDLER_LINE*100:.1f} % a turn: {v}")
    finally:
        closing(results, ws_all, log)
    return results

def closing(results, ws_all, log):
    log("--- closing lines ---")
    for nominal in SETS["light"][0]:
        s = results.get((RULE_ROW, nominal))
        wtxt = (f"{ws_all[('light', nominal)]:.0f} g"
                if ("light", nominal) in ws_all else f"near {nominal} g")
        if s:
            verdict = "keep PTFE" if s["measured"] >= RULE_SHARE else "try a spring tube"
            log(f"W {wtxt}, {RULE_ROW}: {s['measured']*100:.1f} % arrives as "
                f"measured; rule {RULE_SHARE*100:.0f} % on the measured share: "
                f"{verdict}")
        else:
            log(f"W {wtxt}, {RULE_ROW}: no figure")
    for (row, nominal), s in sorted(results.items()):
        if "idler" in s:
            log(f"{row} at {nominal} g: bend {s['bend']*100:.1f} % "
                f"({s['b_lo']*100:.1f} to {s['b_hi']*100:.1f}), {s['idler']}")
    for name, *_ in ROWS:
        if not any(k[0] == name for k in results):
            log(f"{name}: no figure")

def avg(res, row, key):
    v = [x[key] for k, x in res.items() if k[0] == row and x.get(key) is not None]
    return mean(v) if v else None

def selftest():
    quiet = lambda *a: None
    def grab(out): return lambda *a: out.append(" ".join(map(str, a)))
    # 1. No loss, no hook: sheath and pin mu come back, light and heavy.
    for mu in (0.05, 0.15, 0.3):
        res = run(FakeRig(mu, pin_mu=mu, seed=3), quiet)
        assert abs(avg(res, "sheath 180", "mu") - mu) < 0.012, mu
        assert abs(avg(res, "pin 90", "mu") - mu) < 0.015, (mu, avg(res, "pin 90", "mu"))
        assert abs(avg(res, "pin 90 H", "mu") - mu) < 0.02, avg(res, "pin 90 H", "mu")
    # 2. True 0.100, 3 % straight loss: mu and bend-only come back.
    res = run(FakeRig(0.100, k=1.03, seed=5), quiet)
    for row in ("sheath 90", "sheath 180"):
        assert abs(avg(res, row, "mu") - 0.100) < 0.01, row
    assert abs(avg(res, "sheath 180", "bend") - math.exp(-0.1 * math.pi)) < 0.02
    assert avg(res, "sheath 180", "measured") < avg(res, "sheath 180", "bend")
    # 3. Display stops at 0, 25 g hook: true 0.17 must fail the rule.
    out = []
    res = run(FakeRig(0.17, hook_g=25, floor0=True, seed=11), grab(out))
    assert abs(avg(res, "sheath 180", "mu") - 0.17) < 0.012
    assert any("try a spring tube" in s for s in out)
    # 4. A 5 g bad zero: past the 1 g scale's 1 g tolerance, so no light
    #    figures; within the 20 g scale's step, so the heavy rows stand.
    out = []
    res = run(FakeRig(0.15, tare_err_g=5), grab(out))
    assert res and all(k[1] == 2000 for k in res), list(res)
    assert any("closing lines" in s for s in out)
    assert any("would not zero" in s for s in out)
    # 5. The review's case: zero fails only pulling down (sheath 180); every
    #    other row still gives figures, the log says so, closing lines there.
    out = []
    res = run(FakeRig(0.15, bad_zero_rows={"sheath 180"}), grab(out))
    assert ("sheath 180", 200) not in res
    for row in ("sheath 90", "pin 90", "pulley 90", "pin 90 H"):
        assert any(k[0] == row for k in res), row
    assert any("row 'sheath 180' skipped" in s for s in out)
    assert any("sheath 180: no figure" in s for s in out)
    # 6. Input ends at the pin row: closing lines still written, then stops.
    class Ends(FakeRig):
        def set_row(self, name, angle):
            if name == "pin 90": raise EOFError
            super().set_row(name, angle)
    out = []
    try:
        run(Ends(0.15), grab(out)); assert False
    except EOFError:
        pass
    assert any("keep PTFE" in s for s in out), out[-4:]
    # 7. Pulley exactly on the line with 3 % scatter: not called a pass.
    out = []
    run(FakeRig(pulley_share=IDLER_LINE, scatter=0.03, seed=8), grab(out))
    assert not any(s.startswith("pulley 90 at") and "clears" in s for s in out)
    # 8. A good pulley, 98 %, 1 % scatter: clears, light and heavy.
    res = run(FakeRig(pulley_share=0.98, k=1.03, seed=4), quiet)
    assert res[("pulley 90", 200)]["idler"] == "clears"
    assert res[("pulley 90 H", 2000)]["idler"] == "clears", res[("pulley 90 H", 2000)]
    assert avg(res, "pulley 90", "mu") is None
    # 9. A pin at mu 0.2 fails the line (passes 73 %).
    res = run(FakeRig(pin_mu=0.2, seed=6), quiet)
    assert res[("pin 90", 300)]["idler"] == "fails"
    # 10. Very high friction: 300 g clips at 180, 200 g still gives a figure.
    out = []
    res = run(FakeRig(0.45, seed=9), grab(out))
    assert ("sheath 180", 300) not in res and ("sheath 180", 200) in res
    # 11. Spread is reported: sd and n on every reading line.
    out = []
    run(FakeRig(), grab(out))
    assert all(" sd " in s and " n " in s for s in out if s.startswith("W ") and "lift" in s)
    print("selftest passed")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--real", action="store_true", help="type real readings")
    ap.add_argument("--fake-mu", type=float, default=0.15)
    ap.add_argument("--fake-pin-mu", type=float, default=0.05)
    ap.add_argument("--fake-pulley", type=float, default=0.95)
    ap.add_argument("--fake-k", type=float, default=1.03)
    ap.add_argument("--fake-hook", type=float, default=20.0)
    ap.add_argument("--fake-scatter", type=float, default=0.01)
    ap.add_argument("--fake-floor0", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        selftest(); sys.exit(0)
    log = Log()
    log("REAL readings" if a.real else
        f"DRY RUN, pretend mu {a.fake_mu}, pin {a.fake_pin_mu}, pulley "
        f"{a.fake_pulley}, straight loss {a.fake_k}, hook {a.fake_hook} g, "
        f"scatter {a.fake_scatter}")
    try:
        run(RealRig() if a.real else
            FakeRig(a.fake_mu, a.fake_pin_mu, a.fake_pulley, a.fake_k,
                    a.fake_hook, a.fake_floor0, scatter=a.fake_scatter), log)
    except (KeyboardInterrupt, EOFError):
        log("stopped by the person at the rig; readings so far are above")
        sys.exit(1)
