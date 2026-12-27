#!/usr/bin/env python3
"""Sheath friction rig: how much of a pull on a line gets through a bend.

Why: my thumb lines run from forearm servos in PTFE sheaths, cross the
wrist bare and turn across it in an S on two 90 degree idlers. Wrist layout
v14 asks each idler to pass 90.4 % on the inner line and 92.3 % on the outer,
which also rubs its guide pin and eyelet (taken there at mu 0.15; if the pin
row here differs, the 92.3 must be worked again in the wrist file).

Version 6, after the v5 review: both wrist lines; the pulley asked and
flagged unless a 694ZZ on its bare 11 mm ring; a share over 100 % not
counted; readings logged as typed; every pin and pulley row closed; heavy
weight 1900 to 2500 g; ranges carry the weight's step and a full zero
error. AWS-SR-1 holds a steady figure (HOLD); whether it follows a changing
pull is not in its manual, so a hand test comes first. H-110: kg or lb,
no grams, Peak Hold must be off; typed in kg, its kg step asked.

Needs: Python 3.8+, no packages, no motor, no power. Parts: Capricorn XS PTFE
tube 1.9/4.0 mm; PowerPro Spectra 65 lb; a former of about 20 mm radius; a
rigid smooth steel pin (3 to 6 mm); the idler (694ZZ if it can be had); a
printed 90 degree template; scales AWS-SR-1 and AWS H-110; weights of about
200 g, 300 g and 2 kg.
SAFETY: the 2 kg weight hangs 2 to 5 cm above something soft; keep hands
and feet from under it. A knot or a sharp pin edge can cut the line.

Rig: weight on the far end of the line, scale hook on the near end. Sheath
rows wrap the sheath 0, 90 or 180 degrees round the former. Bare rows: the
line straight, over the pin (90), over the pulley (90). The empty scale is
zeroed held the way it will pull. LIFT: pull slowly so the weight rises;
LOWER: let it down slowly; read while it moves.
Capstan: F_lift = W exp(mu th) k, F_lower = W exp(-mu th) / k, so
  mu = [ln(lift/lower) - same at the reference row] / (2 th)
  bend only passes exp(-[ln(lift/lower) - reference] / 2)  (pulleys too)
Rule, written before the test: if under 60 % arrives AS MEASURED (W/lift)
through the sheath at 180 deg with the light weights, I try a spring tube.

Dry run is the default: a pretend rig and scales. --real to type readings.
Every line is also written to sheath_rig_<time>.log.
"""
import argparse, math, random, sys, time

# Scales: name -> (top g, step g, zero tolerance g, clipped from g)
SCALES = {
    "AWS-SR-1": (1000, 1, 1, 990),
    "AWS H-110": (50000, 20, 20, 49000),   # step and tolerance: asked when real
}
# Sets: weights (nominal g), scale, lightest and heaviest allowed g
SETS = {
    "light": ((200, 300), "AWS-SR-1", 100, 400),  # 400: at mu 0.3 lift tops 1 kg
    "heavy": ((2000,), "AWS H-110", 1900, 2500),  # 1900: a 22.7 g step is 1.2 %
}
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
LINES = (("inner", 0.904), ("outer", 0.923))   # wrist_hollow.py v14, per idler
DRAWN_PULLEY = ("694", 11.0)                   # 694ZZ, line on the bare 11 mm ring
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

def ask_yes(prompt):
    while True:
        s = input(prompt + " (y/n) ").strip().lower()
        if s in ("y", "n"):
            return s == "y"
        print("  y or n, please")

class RealRig:
    def setup(self):
        d = ask_number("Line diameter by calipers, mm:", 0.05, 2.0)
        r = ask_number("Former radius to the sheath's middle, mm:", 5, 100)
        p = ask_number("Pin diameter, mm:", 1, 20)
        model = input("Pulley: maker and bearing number (e.g. 694ZZ): ").strip()
        od = ask_number("Pulley diameter where the line runs, mm:", 2, 60)
        bare = ask_yes("Does the line run on the bearing's bare outer ring?")
        return d, r, p, {"model": model, "od": od, "bare": bare}
    def scale_ok(self, name):
        """(usable, step g, zero tolerance g)."""
        input(f"Use the {name} scale now, press Enter")
        if name == "AWS-SR-1":
            self.unit = 1.0
            ok = ask_yes("Hang 200 g, wait for HOLD, pull up gently by "
                         "hand. Did the figure follow?")
            return ok, SCALES[name][1], SCALES[name][2]
        self.unit = 1000.0              # the H-110 shows kg; grams = kg x 1000
        if not ask_yes("Is the H-110 set to kg, with Peak Hold OFF?"):
            return False, 0, 0
        st = ask_number("Smallest change the display shows, kg (e.g. 0.02):",
                        0.001, 0.1) * 1000
        return True, st, st
    def _g(self, prompt, top_g):
        u = "kg" if self.unit > 1 else "g"
        return ask_number(f"{prompt}, {u}:", -top_g / self.unit,
                          top_g / self.unit) * self.unit
    def use_scale(self, name):
        self.top = SCALES[name][0]
    def hang_scale(self):
        pass
    def zero(self, where):
        input(f"Hold the scale EMPTY, {where}, press its zero button, "
              "press Enter")
        return self._g("  What does the empty scale show now", self.top)
    def set_row(self, name, angle):
        extra = (" Template behind it, line on its marks." if angle == 90
                 and "sheath" not in name else "")
        input(f"Set up row '{name}' ({angle} deg).{extra} Press Enter")
    def weight(self, nominal):
        return self._g(f"Weight near {nominal} g, hanging straight down", self.top)
    def reading(self, kind, name, w, i):
        input(f"  {name}, weight {w:.0f} g, {kind} #{i+1}: set up, press Enter")
        return self._g("  scale while moving (overload: the scale's top)",
                       self.top)

class FakeRig:
    """Pretend rig. dir_deg: way the scale pulls, 0 up, 180 down."""
    def __init__(self, mu=0.15, pin_mu=0.05, pulley_share=0.95, k=1.0,
                 hook_g=0.0, floor0=False, tare_err_g=0.0, scatter=0.01,
                 bad_zero_rows=(), seed=1, wfac=1.01, sr1_follows=True,
                 pulley=None, typo=None):
        self.mu, self.pin_mu, self.ps, self.k = mu, pin_mu, pulley_share, k
        self.hook, self.floor0, self.err = hook_g, floor0, tare_err_g
        self.sc, self.bad, self.wfac = scatter, set(bad_zero_rows), wfac
        self.follows = sr1_follows
        self.pulley = pulley or {"model": "694ZZ", "od": 11.0, "bare": True}
        self.typo = typo                # (row, kind, index, value typed)
        self.rng = random.Random(seed)
        self.tare = 0.0; self.dir_deg = 0; self.row = None
        self.use_scale("AWS-SR-1")
    def scale_ok(self, name):
        ok = self.follows if name == "AWS-SR-1" else True
        return ok, SCALES[name][1], SCALES[name][2]
    def use_scale(self, name):
        self.top, self.step = SCALES[name][0], SCALES[name][1]
    def _hook_now(self):
        return self.hook * math.cos(math.radians(self.dir_deg))
    def _show(self, true_g):
        v = true_g + self._hook_now() - self.tare
        if self.floor0: v = max(0.0, v)
        return min(self.top, self.step * round(v / self.step))
    def setup(self):
        return 0.40, 20.0, 4.0, self.pulley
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
        return self._show(nominal * self.wfac)
    def reading(self, kind, name, w, i):
        if self.typo and self.typo[:3] == (name, kind, i):
            return self.typo[3]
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
    """Variance of ln(mean lift/mean lower); never under the step's."""
    v = 0.0
    for xs in (lifts, lowers):
        s2 = max(sd(xs) ** 2, step ** 2 / 12)
        v += s2 / len(xs) / mean(xs) ** 2
    return v

def verdict(lo, hi, line):
    if lo > line: return "clears"
    if hi < line: return "fails"
    return "not shown either way"

def run(rig, log, rows=ROWS, results=None):
    """results[(row, nominal)] fills as it goes; closing lines always run."""
    results = {} if results is None else results
    names = [r[0] for r in rows]
    for name, _, _, ref, _, _ in rows:
        assert ref is None or names.index(ref) < names.index(name), name
    ws_all = {}
    try:
        d, r, p, pul = rig.setup()
        log(f"line {d:.2f} mm; former radius {r:.1f} mm; pin {p:.1f} mm "
            "(recorded only: the sums do not use them)")
        log(f"pulley: '{pul['model']}', line on {pul['od']:.2f} mm, "
            f"{'bare ring' if pul['bare'] else 'not the bare ring'}")
        if (DRAWN_PULLEY[0] not in pul["model"] or not pul["bare"]
                or abs(pul["od"] - DRAWN_PULLEY[1]) > 0.2):
            log("  NOT the part drawn in the wrist (694ZZ, line on the bare "
                "11 mm ring): the pulley rows speak only for the part measured")
        lr_of = {}                    # (row, nominal) -> (ln lift/lower, var, df, zero term)
        done_sets = {}
        for name, bend_by, ang, ref, n, set_name in rows:
            weights, scale, wmin, wmax = SETS[set_name]
            top, _, _, clip = SCALES[scale]
            if set_name not in done_sets:
                rig.use_scale(scale)
                ok, step, tol = rig.scale_ok(scale)
                ws = {}
                if not ok:
                    log(f"{scale} cannot read a moving pull as set: every "
                        f"'{set_name}' row is skipped")
                else:
                    log(f"{scale}: step {step:.0f} g, zero allowed within "
                        f"{tol:.0f} g")
                    rig.hang_scale()
                    if checked_zero(rig, f"hanging straight down ({scale})",
                                    tol, log):
                        for nominal in weights:
                            w = rig.weight(nominal)
                            if not wmin <= w <= wmax:
                                log(f"weight {w:.0f} g outside {wmin} to "
                                    f"{wmax} g on {scale}: refused")
                                continue
                            ws[nominal] = w
                            log(f"weight near {nominal} g weighs {w:.0f} g")
                    else:
                        log(f"no weights weighed: every '{set_name}' row is skipped")
                done_sets[set_name] = (ws, step, tol)
                ws_all.update({(set_name, k): v for k, v in ws.items()})
            ws, step, tol = done_sets[set_name]
            if not ws:
                continue
            rig.set_row(name, ang)
            if not checked_zero(rig, f"pointing the way it pulls for '{name}'",
                                tol, log):
                log(f"row '{name}' skipped: no zero, no figures")
                continue
            for nominal, w in ws.items():
                got = {"lift": [], "lower": []}
                for kind in ("lift", "lower"):
                    for i in range(n):
                        x = rig.reading(kind, name, w, i)
                        got[kind].append(x)
                        log(f"  {name} W {w:.0f} g {kind} #{i+1}: {x:.0f} g")
                lifts, lowers = got["lift"], got["lower"]
                fl, fd = mean(lifts), mean(lowers)
                log(f"W {w:.0f} g  {name:11s}  lift {fl:.0f} g sd {sd(lifts):.1f} "
                    f"n {n}  lower {fd:.0f} g sd {sd(lowers):.1f} n {n}")
                if max(lifts + lowers) >= clip:
                    log(f"  a reading at the scale's top ({clip} g or more): "
                        "may be clipped, no figure from this row")
                    continue
                if min(lifts + lowers) <= 0:
                    log("  a reading of zero or less: no figure from this row")
                    continue
                lr = math.log(fl / fd)
                var = ln_ratio_var(lifts, lowers, step)
                zt = tol * abs(1 / fd - 1 / fl)    # a zero off by tol, in ln
                lr_of[(name, nominal)] = (lr, var, n - 1, zt)
                measured = w / fl
                m_sd = measured * math.sqrt(
                    max(sd(lifts) ** 2, step ** 2 / 12) / n / fl ** 2
                    + step ** 2 / 12 / w ** 2)
                m_z = measured * tol * (1 / w + 1 / fl)
                t = T90[n - 1]
                res = {"measured": measured, "m_lo": measured - t * m_sd - m_z,
                       "m_hi": measured + t * m_sd + m_z, "mu": None, "bend": None}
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
                    res["why"] = f"no '{ref}' figure"
                    continue
                rlr, rvar, rdf, rzt = lr_of[(ref, nominal)]
                extra = lr - rlr
                half = T90[min(n - 1, rdf)] * math.sqrt(var + rvar) + zt + rzt
                bend = math.exp(-extra / 2)
                if bend > 1.0 or measured > 1.0:
                    log(s + f"; bend only {bend*100:.1f} %: a share over 100 % "
                        "cannot be. A reading was likely mistyped. Row not "
                        "counted: do it again.")
                    res["why"] = "share over 100 %, not counted"
                    continue
                b_lo, b_hi = math.exp(-(extra + half) / 2), math.exp(-(extra - half) / 2)
                res.update(bend=bend, b_lo=b_lo, b_hi=b_hi)
                s += (f"; bend only passes {bend*100:.1f} % "
                      f"(90 %: {b_lo*100:.1f} to {b_hi*100:.1f})")
                if bend_by != "pulley":
                    th = math.radians(ang)
                    res["mu"] = extra / (2 * th)
                    s += f", mu {res['mu']:.3f} +- {half / (2 * th):.3f} (90 %)"
                    s += (f"; at {ang-10} / {ang+10} deg it would be "
                          f"{extra/(2*math.radians(ang-10)):.3f} / "
                          f"{extra/(2*math.radians(ang+10)):.3f}")
                else:
                    s += " (a pulley: share only, at this angle and load)"
                log(s)
                if bend_by in ("pin", "pulley"):
                    for lname, line in LINES:
                        res[lname] = verdict(b_lo, b_hi, line)
                        log(f"  against the wrist's {lname} line "
                            f"{line*100:.1f} %: {res[lname]}")
                    if bend_by == "pin":
                        log("  wrist file took mu 0.15 on its guide pin; if "
                            "this differs, rework 92.3 % there")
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
            v = "keep PTFE" if s["measured"] >= RULE_SHARE else "try a spring tube"
            log(f"W {wtxt}, {RULE_ROW}: {s['measured']*100:.1f} % arrives as "
                f"measured; rule {RULE_SHARE*100:.0f} % on the measured share: {v}")
        else:
            log(f"W {wtxt}, {RULE_ROW}: no figure")
    for name, bend_by, _, _, _, set_name in ROWS:
        if bend_by not in ("pin", "pulley"):
            continue
        for nominal in SETS[set_name][0]:
            s = results.get((name, nominal))
            if s and s.get("bend") is not None:
                log(f"{name} at {nominal} g: bend {s['bend']*100:.1f} % "
                    f"({s['b_lo']*100:.1f} to {s['b_hi']*100:.1f}), inner "
                    f"{s['inner']}, outer {s['outer']}")
            else:
                why = s.get("why", "") if s else ""
                log(f"{name} at {nominal} g: no bend figure"
                    + (f" ({why})" if why else ""))
    for name, *_ in ROWS:
        if not any(k[0] == name for k in results):
            log(f"{name}: no figure")

def avg(res, row, key):
    v = [x[key] for k, x in res.items() if k[0] == row and x.get(key) is not None]
    return mean(v) if v else None

def selftest():
    quiet = lambda *a: None
    def grab(out): return lambda *a: out.append(" ".join(map(str, a)))
    assert LINES == (("inner", 0.904), ("outer", 0.923))
    for mu in (0.05, 0.15, 0.3):
        res = run(FakeRig(mu, pin_mu=mu, seed=3), quiet)
        assert abs(avg(res, "sheath 180", "mu") - mu) < 0.012, mu
        assert abs(avg(res, "pin 90", "mu") - mu) < 0.015, mu
        assert abs(avg(res, "pin 90 H", "mu") - mu) < 0.02, mu
    res = run(FakeRig(0.100, k=1.03, seed=5), quiet)
    for row in ("sheath 90", "sheath 180"):
        assert abs(avg(res, row, "mu") - 0.100) < 0.01, row
    assert abs(avg(res, "sheath 180", "bend") - math.exp(-0.1 * math.pi)) < 0.02
    assert avg(res, "sheath 180", "measured") < avg(res, "sheath 180", "bend")
    out = []
    res = run(FakeRig(0.17, hook_g=25, floor0=True, seed=11), grab(out))
    assert abs(avg(res, "sheath 180", "mu") - 0.17) < 0.012
    assert any("try a spring tube" in s for s in out)
    out = []
    res = run(FakeRig(0.15, tare_err_g=5), grab(out))
    assert res and all(k[1] == 2000 for k in res), list(res)
    assert any("would not zero" in s for s in out)
    out = []
    res = run(FakeRig(0.15, bad_zero_rows={"sheath 180"}), grab(out))
    assert ("sheath 180", 200) not in res
    for row in ("sheath 90", "pin 90", "pulley 90", "pin 90 H"):
        assert any(k[0] == row for k in res), row
    assert any("sheath 180: no figure" in s for s in out)
    class Ends(FakeRig):
        def reading(self, kind, name, w, i):
            if name == "pin 90" and kind == "lower" and i == 2: raise EOFError
            return super().reading(kind, name, w, i)
    out = []
    try:
        run(Ends(0.15), grab(out)); assert False
    except EOFError:
        pass
    assert any("keep PTFE" in s for s in out)
    assert any(s.startswith("  pin 90 W") and "lower #2" in s for s in out)
    assert any(s.startswith("pin 90 at 200 g: no bend figure") for s in out)
    out = []
    run(FakeRig(pulley_share=0.904, scatter=0.03, seed=8), grab(out))
    assert not any(s.startswith("pulley 90 at") and "inner clears" in s for s in out)
    res = run(FakeRig(pulley_share=0.98, k=1.03, seed=4), quiet)
    for key in (("pulley 90", 200), ("pulley 90 H", 2000)):
        assert res[key]["inner"] == res[key]["outer"] == "clears", res[key]
    assert avg(res, "pulley 90", "mu") is None
    res = run(FakeRig(pulley_share=0.915, scatter=0.0, seed=2), quiet)
    assert res[("pulley 90", 300)]["inner"] == "clears"
    assert res[("pulley 90", 300)]["outer"] == "fails"
    res = run(FakeRig(pulley_share=0.88, pin_mu=0.2, scatter=0.0, seed=6), quiet)
    assert res[("pulley 90", 300)]["inner"] == "fails"
    assert res[("pin 90", 300)]["inner"] == "fails"
    res = run(FakeRig(0.45, seed=9), quiet)
    assert ("sheath 180", 300) not in res and ("sheath 180", 200) in res
    res = run(FakeRig(wfac=0.99), quiet)
    assert ("pulley 90 H", 2000) in res
    out = []
    res = run(FakeRig(wfac=0.90), grab(out))
    assert not any(k[1] == 2000 for k in res)
    assert any("outside 1900 to 2500" in s for s in out)
    res = run(FakeRig(bad_zero_rows={"pin 90 H"}), quiet)
    assert ("pin 90 H", 2000) not in res and ("pulley 90 H", 2000) in res
    out = []
    res = run(FakeRig(typo=("pulley 90", "lift", 0, 120)), grab(out))
    assert res[("pulley 90", 200)].get("bend") is None
    assert any("cannot be" in s for s in out)
    assert any("pulley 90 at 200 g: no bend figure (share over 100 %" in s
               for s in out)
    res = run(FakeRig(sr1_follows=False), quiet)
    assert res and all(k[1] == 2000 for k in res)
    out = []
    run(FakeRig(pulley={"model": "MR85ZZ", "od": 8.0, "bare": True}), grab(out))
    assert any("NOT the part drawn" in s for s in out)
    out = []
    run(FakeRig(), grab(out))
    assert not any("NOT the part drawn" in s for s in out)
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
