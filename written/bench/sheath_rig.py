#!/usr/bin/env python3
"""Sheath friction rig: how much of a pull on a line gets through a bent sheath.

Why: my thumb servos sit in the forearm and pull their lines through sheaths
across the wrist. My thumb design needs the measured share of pull that
arrives, not my 61 % guess (cable-in-conduit mu 0.147, not my parts).

Version 3: the scale is now a named one, the American Weigh Scales AWS-SR-1,
1000 g x 1 g, hanging (awscales.com). The 5 kg x 1 g hanging scales I looked
for were out of stock. So the second weight drops from 500 g to 300 g: at
mu 0.3 and 180 degrees a 300 g weight needs about 770 g of lift, inside the
scale. Any reading at or above SCALE_TOP_G is called off the scale and that
row gives no figure, instead of a wrong one. Nothing else in the sums changed.

Version 2 answered the review of version 1:
  - both weights are read on the same wrap, so the sheath is wrapped three
    times, not six;
  - the 0 degree row's loss is taken off each bend's before mu is worked out,
    so mu is the bend's own; the share arriving is given both ways;
  - a hanging scale only, and its reading with nothing on the hook, held in
    the direction of that wrap's pull, is asked for and taken off;
  - the last lines name the weights as weighed;
  - the former's radius is logged for the record only.

Needs: Python 3.8+, no packages, no motor, no power.
Parts: Capricorn XS PTFE tube 1.9 mm ID / 4.0 mm OD; PowerPro Spectra 65 lb
line (diameter to be measured with calipers, entered below); a former about
20 mm in radius (a 40 mm tube or can, measured); a HANGING digital scale,
1000 g x 1 g (AWS-SR-1 or the same range); weights of about 200 g and 300 g,
weighed first. A kitchen pan scale will not do: a pan reads a push only.

The rig:
  - The sheath is wrapped round the former by the angle under test: 0, 90,
    180 degrees. Both ends of the sheath are taped down so it cannot slide.
  - A weight hangs on the far end of the line, 2 to 5 cm above something
    soft. Keep hands and feet out from under it.
  - The near end of the line is tied to the scale's hook. At each wrap the
    pull goes another way (up at 0, sideways at 90, down at 180), and the
    hook's own weight then adds, vanishes or subtracts. So at each wrap the
    program asks for the scale's reading with nothing on the hook, held the
    way it will pull, and takes it off every reading at that wrap.
  - LIFT: pull slowly and steadily so the weight rises; note the scale while
    it moves, not at the start (the start can stick).
  - LOWER: let the weight down slowly against the scale; note it while it
    moves.
  - If the scale shows overload or its top, type 1000.

Sum (capstan): lifting, F_lift = W * exp(mu * theta) * k; lowering,
F_lower = W * exp(-mu * theta) / k, where k is what the rig loses with no
bend (straight sheath, line stiffness, the knot). At 0 degrees,
ln(F_lift / F_lower) = 2 ln k. So the bend's own
  mu = [ln(F_lift/F_lower) at theta - ln(F_lift/F_lower) at 0] / (2 theta).
Share arriving, two ways:
  - bend only: exp(-mu * theta), what the bend alone passes;
  - as measured: W / F_lift, the bend plus the rig's own loss.
My rule, written before the test, is read off the share AS MEASURED at 180
degrees, the stricter of the two: below 60 %, I try a metal spring tube next.

Dry run is the default and invents readings from a chosen mu and a chosen
straight-sheath loss, so the whole program can be tried with nobody at the
rig. Use --real to type readings. Every line is also written to
sheath_rig_<time>.log.
"""
import argparse, math, random, sys, time

ANGLES_DEG = [0, 90, 180]   # wraps under test; 0 must come first
REPEATS = 3                 # lift and lower readings per angle and weight
RULE_SHARE_180 = 0.60       # below this at 180 deg, try a spring tube
SCALE_MAX_G = 1000          # AWS-SR-1 range, from the maker's page
SCALE_TOP_G = 990           # a reading this high may be clipped: no figure
MAX_WEIGHT_G = 400          # refuse heavier: lift would leave the scale's
                            # range at mu 0.3, and a falling weight is the
                            # real hazard here
WEIGHTS_G = (200, 300)      # nominal; each is weighed before use
MAX_OFFSET_G = 100          # a hook weighing more than this is not a
                            # small hanging scale; ask again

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
        return d, r
    def weight(self, nominal):
        return ask_number(f"Weight near {nominal} g, as the scale reads it "
                          "hanging straight down, g:", 1, MAX_WEIGHT_G)
    def offset(self, ang):
        input(f"Wrap the sheath {ang} deg round the former, tape both ends, "
              "press Enter")
        return ask_number(f"  Scale with NOTHING on the hook, held the way it "
                          f"will pull at {ang} deg, g (may be negative):",
                          -MAX_OFFSET_G, MAX_OFFSET_G)
    def reading(self, kind, ang, w, i):
        input(f"  Wrap {ang} deg, weight {w:.0f} g, {kind} #{i+1}: "
              "set up, press Enter")
        return ask_number(f"  scale while moving, g (overload: type "
                          f"{SCALE_MAX_G}):", -MAX_OFFSET_G, SCALE_MAX_G)

class FakeRig:
    """Pretend rig: true mu, a straight-sheath loss k, a hook that weighs
    hook_g, a little scatter, and a scale that stops at SCALE_MAX_G."""
    def __init__(self, mu, k=1.0, hook_g=0.0, seed=1):
        self.mu, self.k, self.hook = mu, k, hook_g
        self.rng = random.Random(seed)
    def setup(self):
        return 0.40, 20.0
    def weight(self, nominal):
        return nominal * 1.01
    def _hook(self, ang):
        # pulls up at 0: hook adds; sideways at 90: none; down at 180: subtracts
        return {0: self.hook, 90: 0.0, 180: -self.hook}[ang]
    def offset(self, ang):
        return self._hook(ang)
    def reading(self, kind, ang, w, i):
        th = math.radians(ang)
        f = (w * math.exp(self.mu * th) * self.k if kind == "lift"
             else w * math.exp(-self.mu * th) / self.k)
        return min(SCALE_MAX_G, f * (1 + self.rng.gauss(0, 0.01)) + self._hook(ang))

def mean(xs): return sum(xs) / len(xs)

def run(rig, log, weights=WEIGHTS_G):
    assert ANGLES_DEG[0] == 0, "the straight row must come first"
    d, r = rig.setup()
    log(f"line diameter {d:.2f} mm; former radius {r:.1f} mm "
        "(recorded only: the capstan sum does not use the radius)")
    ws = {}
    for nominal in weights:
        w = rig.weight(nominal)
        if w > MAX_WEIGHT_G:
            raise SystemExit("weight above limit, stopping")
        ws[nominal] = w
        log(f"weight near {nominal} g weighs {w:.0f} g")
    straight = {}   # nominal -> ln(lift/lower) at 0 deg
    results = {}
    for ang in ANGLES_DEG:          # one wrap per angle, both weights on it
        off = rig.offset(ang)
        log(f"wrap {ang} deg: scale reads {off:+.0f} g with nothing on the "
            "hook, taken off every reading at this wrap")
        for nominal in weights:
            w = ws[nominal]
            raw_l = [rig.reading("lift", ang, w, i) for i in range(REPEATS)]
            raw_d = [rig.reading("lower", ang, w, i) for i in range(REPEATS)]
            lifts = [x - off for x in raw_l]
            lowers = [x - off for x in raw_d]
            fl, fd = mean(lifts), mean(lowers)
            log(f"W {w:.0f} g  wrap {ang:3d} deg  lift {fl:.0f} g "
                f"({', '.join(f'{x:.0f}' for x in lifts)})  lower {fd:.0f} g "
                f"({', '.join(f'{x:.0f}' for x in lowers)})")
            if max(raw_l + raw_d) >= SCALE_TOP_G:
                log(f"  a reading at the scale's top ({SCALE_TOP_G} g or more): "
                    "may be clipped, no figure from this row")
                continue
            if fd <= 0 or fl <= 0:
                log("  a zero or negative reading: no figure from this row")
                continue
            lr = math.log(fl / fd)
            measured = w / fl
            if ang == 0:
                straight[nominal] = lr
                log(f"  straight: rig loses {(1 - measured)*100:.1f} % lifting "
                    f"(ln lift/lower {lr:.3f}, taken off the bends)")
                results[(nominal, 0)] = (measured, None, None)
                continue
            if nominal not in straight:
                log("  no straight row for this weight: no bend-only mu")
                mu = None; bend = None
            else:
                th = math.radians(ang)
                mu = (lr - straight[nominal]) / (2 * th)
                bend = math.exp(-mu * th)
            log(f"  arrives as measured {measured*100:.1f} %"
                + (f"; bend only: mu {mu:.3f}, passes {bend*100:.1f} %"
                   if mu is not None else ""))
            results[(nominal, ang)] = (measured, mu, bend)
    for nominal in weights:
        s = results.get((nominal, 180))
        if s:
            verdict = "keep PTFE" if s[0] >= RULE_SHARE_180 else "try a spring tube"
            extra = f", bend only {s[2]*100:.1f} %" if s[2] is not None else ""
            log(f"W {ws[nominal]:.0f} g at 180 deg: {s[0]*100:.1f} % arrives as "
                f"measured{extra}; rule {RULE_SHARE_180*100:.0f} % on the "
                f"measured share: {verdict}")
        else:
            log(f"W {ws[nominal]:.0f} g at 180 deg: no figure")
    return results

def selftest():
    quiet = lambda *a: None
    # 1. No rig loss, no hook: mu comes back.
    for mu in (0.05, 0.15, 0.3):
        res = run(FakeRig(mu, seed=3), quiet)
        got = mean([v[1] for k, v in res.items() if k[1] == 180])
        assert abs(got - mu) < 0.01, (mu, got)
    # 2. The review's case: true 0.100, rig loses 3 % each way with no bend.
    res = run(FakeRig(0.100, k=1.03, seed=5), quiet)
    for ang in (90, 180):
        got = mean([v[1] for k, v in res.items() if k[1] == ang])
        assert abs(got - 0.100) < 0.008, (ang, got)
    bend = mean([v[2] for k, v in res.items() if k[1] == 180])
    assert abs(bend - math.exp(-0.1 * math.pi)) < 0.02, bend
    meas = mean([v[0] for k, v in res.items() if k[1] == 180])
    assert meas < bend, (meas, bend)
    # 3. A 30 g hook: with its offset taken off, mu still comes back.
    res = run(FakeRig(0.15, hook_g=30, seed=7), quiet)
    got = mean([v[1] for k, v in res.items() if k[1] == 180])
    assert abs(got - 0.15) < 0.01, got
    # 4. High friction trips the rule, low does not; mu 0.3 with a 30 g hook
    #    and 3 % rig loss still stays on the 1000 g scale.
    out = []
    res = run(FakeRig(0.3, k=1.03, hook_g=30), lambda *a: out.append(" ".join(map(str, a))))
    assert (300, 180) in res, "300 g at mu 0.3 left the scale"
    assert any("try a spring tube" in s for s in out)
    out = []
    run(FakeRig(0.05), lambda *a: out.append(" ".join(map(str, a))))
    assert not any("try a spring tube" in s for s in out)
    # 5. The last lines name weighed weights.
    assert any("W 202 g at 180" in s for s in out), out[-2:]
    # 6. Very high friction: 300 g clips the scale and gives no figure,
    #    200 g still gives one.
    out = []
    res = run(FakeRig(0.45, seed=9), lambda *a: out.append(" ".join(map(str, a))))
    assert (300, 180) not in res and (200, 180) in res, sorted(res)
    assert any("scale's top" in s for s in out)
    print("selftest passed")

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--real", action="store_true", help="type real readings")
    p.add_argument("--fake-mu", type=float, default=0.15)
    p.add_argument("--fake-k", type=float, default=1.03,
                   help="pretend straight-sheath loss factor")
    p.add_argument("--fake-hook", type=float, default=20.0,
                   help="pretend hook weight, g")
    p.add_argument("--selftest", action="store_true")
    a = p.parse_args()
    if a.selftest:
        selftest(); sys.exit(0)
    log = Log()
    log("REAL readings" if a.real else
        f"DRY RUN, pretend mu {a.fake_mu}, straight loss {a.fake_k}, "
        f"hook {a.fake_hook} g")
    try:
        run(RealRig() if a.real else
            FakeRig(a.fake_mu, a.fake_k, a.fake_hook), log)
    except (KeyboardInterrupt, EOFError):
        log("stopped by the person at the rig; readings so far are above")
        sys.exit(1)
