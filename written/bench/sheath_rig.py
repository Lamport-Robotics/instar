#!/usr/bin/env python3
"""Sheath friction rig: how much of a pull on a line gets through a bend.

Why: my thumb lines run in PTFE sheaths from forearm servos, cross the wrist
bare and turn in an S on two 90 degree idlers. Wrist layout v14 asks each
idler to pass 90.4 % (inner line) and, for the outer line that also rubs a
guide pin, 91.0 / 92.3 / 93.7 % at pin mu 0.05 / 0.15 / 0.25. The outer line
here comes from the pin row's own mu (top of its range).

Version 7, after the v6 review: a share over 100 % is kept unless its whole
range is; a typo is a reading over 15 % from its row's median. The small
scale's test presses the weight; if its figure holds, HOLD is cleared before
each reading. The pulley is asked as a size. Closing lines carry the flag.
How long AWS-SR-1 takes to show HOLD is not in its manual.

Needs: Python 3.8+, no packages. PTFE tube 1.9/4.0; Spectra 65 lb; a former
of ~20 mm radius; a smooth steel pin 3-6 mm; the idler (694ZZ); a printed 90
degree template; scales AWS-SR-1 and H-110 (kg, Peak Hold off); weights of
about 200 g, 300 g and 2 kg.
SAFETY: the 2 kg weight hangs 2 to 5 cm over something soft; nothing under
it. A knot or a sharp pin edge can cut the line.

Rig: weight on the far end, scale hook on the near end; the empty scale is
zeroed held the way it pulls. LIFT: pull so the weight rises slowly; LOWER:
let it down slowly; read while it moves.
Capstan: lift = W exp(mu th) k, lower = W exp(-mu th) / k, so
  mu = [ln(lift/lower) - reference row's] / (2 th); bend passes exp(-[..]/2)
Rule set before the test: under 60 % arriving as measured (W/lift) through
the sheath at 180 deg (light weights) -> try a spring tube.
Dry run by default; --real to type readings. Log: sheath_rig_<time>.log
Self test: python3 sheath_rig_test.py (same folder).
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
PIN_ROW = {"light": "pin 90", "heavy": "pin 90 H"}
RULE_ROW = "sheath 180"
RULE_SHARE = 0.60
INNER_LINE = 0.904                             # wrist_hollow.py v14, per idler
# Outer line against the guide pin's friction, from the wrist file's sum
OUTER_BY_MU = ((0.05, 0.910), (0.15, 0.923), (0.25, 0.937))
OUTER_FALLBACK_MU = 0.15                       # what the wrist file took
DRAWN_OD = 11.0                                # 694ZZ, line on its bare ring
TYPO_FRAC = 0.15        # a reading this far from its row's median: mistyped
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

def outer_line(mu):
    """(line, inside the wrist file's span). Straight between its points,
    carried on at the end slopes outside them."""
    pts = OUTER_BY_MU
    if mu <= pts[0][0]:
        (a, la), (b, lb) = pts[0], pts[1]
    elif mu >= pts[-1][0]:
        (a, la), (b, lb) = pts[-2], pts[-1]
    else:
        for (a, la), (b, lb) in zip(pts, pts[1:]):
            if a <= mu <= b:
                break
    line = la + (lb - la) * (mu - a) / (b - a)
    return line, pts[0][0] <= mu <= pts[-1][0]

class RealRig:
    def setup(self):
        d = ask_number("Line diameter by calipers, mm:", 0.05, 2.0)
        r = ask_number("Former radius to the sheath's middle, mm:", 5, 100)
        p = ask_number("Pin diameter, mm:", 1, 20)
        model = input("Pulley: maker and bearing number (e.g. 694ZZ): ").strip()
        size = ask_yes("Is it a 694 size bearing: 4 mm bore, 11 mm outside, "
                       "4 mm wide?")
        od = ask_number("Pulley diameter where the line runs, mm:", 2, 60)
        bare = ask_yes("Does the line run on the bearing's bare outer ring?")
        return d, r, p, {"model": model, "is694": size, "od": od, "bare": bare}
    def scale_ok(self, name):
        """(mode, step g, zero tolerance g); mode 'follows', 'clear', or None."""
        input(f"Use the {name} scale now, press Enter")
        self.clear = False
        if name == "AWS-SR-1":
            self.unit = 1.0
            st, tol = SCALES[name][1], SCALES[name][2]
            if ask_yes("Hang 200 g and wait for HOLD. Then press the weight "
                       "down gently with one finger, not touching the scale. "
                       "Did the figure rise with your finger?"):
                return "follows", st, tol
            if ask_yes("Take the 200 g off the hook until HOLD goes out, hang "
                       "it again. Did it show a new figure?"):
                self.clear = True
                return "clear", st, tol
            return None, 0, 0
        self.unit = 1000.0              # the H-110 shows kg; grams = kg x 1000
        if not ask_yes("Is the H-110 set to kg, with Peak Hold OFF?"):
            return None, 0, 0
        st = ask_number("Smallest change the display shows, kg (e.g. 0.02):",
                        0.001, 0.1) * 1000
        return "follows", st, st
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
        c = (" Slacken the line until HOLD goes out first." if self.clear
             else "")
        input(f"  {name}, weight {w:.0f} g, {kind} #{i+1}:{c} set up, press Enter")
        return self._g("  scale while moving (overload: the scale's top)",
                       self.top)

class FakeRig:
    """Pretend rig. dir_deg: way the scale pulls, 0 up, 180 down."""
    def __init__(self, mu=0.15, pin_mu=0.05, pulley_share=0.95, k=1.0,
                 hook_g=0.0, floor0=False, tare_err_g=0.0, scatter=0.01,
                 bad_zero_rows=(), seed=1, wfac=1.01, sr1_follows=True,
                 sr1_clears=True, pulley=None, typo=None):
        self.mu, self.pin_mu, self.ps, self.k = mu, pin_mu, pulley_share, k
        self.hook, self.floor0, self.err = hook_g, floor0, tare_err_g
        self.sc, self.bad, self.wfac = scatter, set(bad_zero_rows), wfac
        self.follows, self.clears = sr1_follows, sr1_clears
        self.pulley = pulley or {"model": "694ZZ", "is694": True, "od": 11.0,
                                 "bare": True}
        self.typo = typo                # (row, kind, index, value typed)
        self.rng = random.Random(seed)
        self.tare = 0.0; self.dir_deg = 0; self.row = None
        self.use_scale("AWS-SR-1")
    def scale_ok(self, name):
        st, tol = SCALES[name][1], SCALES[name][2]
        if name != "AWS-SR-1" or self.follows:
            return "follows", st, tol
        return ("clear" if self.clears else None), st, tol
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
def median(xs):
    s = sorted(xs); n = len(s)
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2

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

def pin_mu_hi(results, set_name):
    """Upper end of the pin's friction: this set's pin row, else the other's."""
    for s in (set_name, "heavy" if set_name == "light" else "light"):
        v = [x["mu_hi"] for k, x in results.items()
             if k[0] == PIN_ROW[s] and x.get("mu_hi") is not None]
        if v:
            return max(v), PIN_ROW[s]
    return None, None

def run(rig, log, rows=ROWS, results=None):
    """results[(row, nominal)] fills as it goes; closing lines always run."""
    results = {} if results is None else results
    names = [r[0] for r in rows]
    for name, by, ang, ref, _, _ in rows:
        assert ref is None or names.index(ref) < names.index(name), name
        assert by not in ("pin", "pulley") or ang == 90, name  # wrist idlers
    ws_all = {}
    flag = {"pulley": ""}
    try:
        d, r, p, pul = rig.setup()
        log(f"line {d:.2f} mm; former radius {r:.1f} mm; pin {p:.1f} mm "
            "(recorded only: the sums do not use them)")
        log(f"pulley: '{pul['model']}', "
            f"{'694 size' if pul['is694'] else 'NOT 694 size'}, line on "
            f"{pul['od']:.2f} mm, "
            f"{'bare ring' if pul['bare'] else 'not the bare ring'}")
        if (not pul["is694"] or not pul["bare"]
                or abs(pul["od"] - DRAWN_OD) > 0.2):
            flag["pulley"] = " [NOT the wrist's part]"
            log("  NOT the part drawn in the wrist (694ZZ, line on the bare "
                "11 mm ring): the pulley rows speak only for the part measured")
        lr_of = {}                    # (row, nominal) -> (ln lift/lower, var, df, zero term)
        done_sets = {}
        for name, bend_by, ang, ref, n, set_name in rows:
            weights, scale, wmin, wmax = SETS[set_name]
            top, _, _, clip = SCALES[scale]
            if set_name not in done_sets:
                rig.use_scale(scale)
                mode, step, tol = rig.scale_ok(scale)
                ws = {}
                if mode is None:
                    log(f"{scale} cannot read a moving pull as set, nor clear "
                        f"its HOLD: every '{set_name}' row is skipped")
                else:
                    log(f"{scale}: step {step:.0f} g, zero allowed within "
                        f"{tol:.0f} g" + ("; figure follows the pull"
                        if mode == "follows" else
                        "; figure holds, HOLD cleared before every reading"))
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
                    results[(name, nominal)] = {"why": "clipped"}
                    continue
                if min(lifts + lowers) <= 0:
                    log("  a reading of zero or less: no figure from this row")
                    results[(name, nominal)] = {"why": "zero reading"}
                    continue
                odd = [x for xs in (lifts, lowers) for x in xs
                       if abs(x - median(xs)) > TYPO_FRAC * median(xs)]
                if odd:
                    log(f"  {', '.join(f'{x:.0f}' for x in odd)} g more than "
                        f"{TYPO_FRAC*100:.0f} % from the row's middle: likely "
                        "mistyped. Row not counted: do it again.")
                    results[(name, nominal)] = {"why": "a reading far off, "
                                                "not counted"}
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
                b_lo, b_hi = math.exp(-(extra + half) / 2), math.exp(-(extra - half) / 2)
                if b_lo > 1.0 or res["m_lo"] > 1.0:
                    # Scatter alone can put a good bearing's figure over 100 %;
                    # only a whole range over 100 % cannot be.
                    log(s + f"; bend only {bend*100:.1f} % with its whole range "
                        "over 100 %: that cannot be. Row not counted: do it again.")
                    res["why"] = "whole range over 100 %, not counted"
                    continue
                res.update(bend=bend, b_lo=b_lo, b_hi=b_hi)
                s += (f"; bend only passes {bend*100:.1f} % "
                      f"(90 %: {b_lo*100:.1f} to {b_hi*100:.1f})")
                if bend > 1.0:
                    s += " (over 100 % within its scatter: kept)"
                if bend_by != "pulley":
                    th = math.radians(ang)
                    res["mu"] = extra / (2 * th)
                    res["mu_hi"] = (extra + half) / (2 * th)
                    s += f", mu {res['mu']:.3f} +- {half / (2 * th):.3f} (90 %)"
                else:
                    s += " (a pulley: share only, at this angle and load)"
                log(s)
                if bend_by in ("pin", "pulley"):
                    mu_hi, src = pin_mu_hi(results, set_name)
                    if mu_hi is None:
                        mu_hi, src = OUTER_FALLBACK_MU, "none measured"
                    outer, inside = outer_line(max(mu_hi, 0.0))
                    res["outer_line"], res["outer_from"] = outer, (mu_hi, src)
                    res["inner"] = verdict(b_lo, b_hi, INNER_LINE)
                    res["outer"] = verdict(b_lo, b_hi, outer)
                    log(f"  against the wrist's inner line {INNER_LINE*100:.1f} %: "
                        f"{res['inner']}")
                    log(f"  against the outer line {outer*100:.1f} % (pin mu up "
                        f"to {mu_hi:.3f}, {src}): {res['outer']}")
                    if src == "none measured":
                        log("  no pin figure: outer line at the wrist file's "
                            "own mu 0.15")
                    elif not inside:
                        log("  pin mu outside the wrist file's span 0.05 to "
                            "0.25: rework the outer line there")
                    if bend_by == "pin" and abs(outer - 0.923) > 0.003:
                        log(f"  the wrist file holds 92.3 % at mu 0.15; this pin "
                            f"asks {outer*100:.1f} %: rework it there")
    finally:
        closing(results, ws_all, log, flag["pulley"])
    return results

def closing(results, ws_all, log, pflag=""):
    log("--- closing lines ---")
    for nominal in SETS["light"][0]:
        s = results.get((RULE_ROW, nominal))
        wtxt = (f"{ws_all[('light', nominal)]:.0f} g"
                if ("light", nominal) in ws_all else f"near {nominal} g")
        if s and s.get("measured") is not None:
            v = "keep PTFE" if s["measured"] >= RULE_SHARE else "try a spring tube"
            log(f"W {wtxt}, {RULE_ROW}: {s['measured']*100:.1f} % arrives as "
                f"measured; rule {RULE_SHARE*100:.0f} % on the measured share: {v}")
        else:
            log(f"W {wtxt}, {RULE_ROW}: no figure")
    for name, bend_by, _, _, _, set_name in ROWS:
        if bend_by not in ("pin", "pulley"):
            continue
        f = pflag if bend_by == "pulley" else ""
        for nominal in SETS[set_name][0]:
            s = results.get((name, nominal))
            if s and s.get("bend") is not None:
                log(f"{name} at {nominal} g{f}: bend {s['bend']*100:.1f} % "
                    f"({s['b_lo']*100:.1f} to {s['b_hi']*100:.1f}), inner "
                    f"{INNER_LINE*100:.1f} {s['inner']}, outer "
                    f"{s['outer_line']*100:.1f} {s['outer']} (pin mu "
                    f"{s['outer_from'][0]:.3f}, {s['outer_from'][1]})")
            else:
                why = s.get("why", "") if s else ""
                log(f"{name} at {nominal} g{f}: no bend figure"
                    + (f" ({why})" if why else ""))
    for name, *_ in ROWS:
        if not any(k[0] == name for k in results):
            log(f"{name}: no figure")

def avg(res, row, key):
    v = [x[key] for k, x in res.items() if k[0] == row and x.get(key) is not None]
    return mean(v) if v else None

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    for f in ("--real", "--fake-floor0", "--fake-sr1-holds"):
        ap.add_argument(f, action="store_true")
    for f, v in (("mu", 0.15), ("pin-mu", 0.05), ("pulley", 0.95), ("k", 1.03),
                 ("hook", 20.0), ("scatter", 0.01)):
        ap.add_argument("--fake-" + f, type=float, default=v)
    a = ap.parse_args()
    log = Log()
    log("REAL readings" if a.real else
        f"DRY RUN, pretend mu {a.fake_mu}, pin {a.fake_pin_mu}, pulley "
        f"{a.fake_pulley}, straight loss {a.fake_k}, hook {a.fake_hook} g, "
        f"scatter {a.fake_scatter}")
    try:
        run(RealRig() if a.real else
            FakeRig(a.fake_mu, a.fake_pin_mu, a.fake_pulley, a.fake_k,
                    a.fake_hook, a.fake_floor0, scatter=a.fake_scatter,
                    sr1_follows=not a.fake_sr1_holds), log)
    except (KeyboardInterrupt, EOFError):
        log("stopped by the person at the rig; readings so far are above")
        sys.exit(1)
