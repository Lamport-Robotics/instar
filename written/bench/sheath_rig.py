#!/usr/bin/env python3
"""Sheath friction rig: how much of a pull on a line gets through a bent sheath.

Why: my thumb servos sit in the forearm and pull their lines through sheaths
across the wrist. My thumb design needs the measured share of pull that
arrives, not my 61 % guess (cable-in-conduit mu 0.147, not my parts).

Needs: Python 3.8+, no packages, no motor, no power.
Parts: Capricorn XS PTFE tube 1.9 mm ID / 4.0 mm OD; PowerPro Spectra 65 lb
line (diameter to be measured with calipers, entered below); a 20 mm radius
former (a 40 mm tube or can, measured); a kitchen scale reading grams; known
weights of about 200 g and 500 g (weigh them on the scale first).

The rig, as I plan it:
  - The sheath is wrapped round the former by the angle under test: 0, 90,
    180 degrees. Both ends of the sheath are taped down so it cannot slide.
  - A weight hangs on the far end of the line, clear of the floor by 2 to
    5 cm, over something soft. Keep hands and feet out from under it.
  - The near end of the line is tied to a loop held by the scale's hook,
    or pulls down on the scale pan through a small pulley. The procedure
    below assumes a hanging scale; with a pan, write the reading the same.
  - LIFT reading: pull slowly and steadily so the weight rises; note the
    scale while it moves, not at the start (the start can stick).
  - LOWER reading: let the weight down slowly against the scale; note it
    while it moves.

Sum (capstan): lifting, F_lift = W * exp(mu * theta); lowering,
F_lower = W * exp(-mu * theta). Then mu = ln(F_lift / F_lower) / (2 theta),
which does not depend on knowing W exactly. The share of pull that reaches
the thumb is W / F_lift = exp(-mu * theta).
The 0 degree reading tells how much friction the rig has without a bend
(straight sheath, the line's own stiffness); it is reported, not subtracted.

My rule, written before the test: if less than 60 % arrives at 180 degrees
with the PTFE tube, I try a metal spring tube next.

Dry run is the default and invents readings from a chosen mu, so the whole
program can be tried with nobody at the rig. Use --real to type readings.
Every line printed is also written to sheath_rig_<time>.log.
"""
import argparse, math, random, sys, time

ANGLES_DEG = [0, 90, 180]   # wraps under test
REPEATS = 3                 # lift and lower readings per angle and weight
RULE_SHARE_180 = 0.60       # below this at 180 deg, try a spring tube
MAX_WEIGHT_G = 1000         # refuse heavier: line is far stronger, but a
                            # falling kilogram is the real hazard here

class Log:
    def __init__(self):
        self.f = open(time.strftime("sheath_rig_%Y%m%d_%H%M%S.log"), "w")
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
    def setup(self, log):
        d = ask_number("Line diameter by calipers, mm:", 0.05, 2.0)
        r = ask_number("Former radius to the sheath's middle, mm:", 5, 100)
        return d, r
    def weight(self, nominal):
        return ask_number(f"Weight near {nominal} g, as the scale reads it, g:",
                          1, MAX_WEIGHT_G)
    def reading(self, kind, ang, w, i):
        input(f"  Wrap {ang} deg, weight {w:.0f} g, {kind} #{i+1}: set up, press Enter")
        return ask_number(f"  scale while moving, g:", 0, 5 * MAX_WEIGHT_G)

class FakeRig:
    """Pretend rig: readings from a chosen mu with a little scatter."""
    def __init__(self, mu, seed=1):
        self.mu, self.rng = mu, random.Random(seed)
    def setup(self, log):
        return 0.40, 20.0
    def weight(self, nominal):
        return nominal * 1.01
    def reading(self, kind, ang, w, i):
        th = math.radians(ang)
        sign = 1 if kind == "lift" else -1
        return w * math.exp(sign * self.mu * th) * (1 + self.rng.gauss(0, 0.02))

def mean(xs): return sum(xs) / len(xs)

def run(rig, log, weights=(200, 500)):
    d, r = rig.setup(log)
    log(f"line diameter {d:.2f} mm, former radius {r:.1f} mm")
    results = {}
    for nominal in weights:
        w = rig.weight(nominal)
        if w > MAX_WEIGHT_G:
            raise SystemExit("weight above limit, stopping")
        for ang in ANGLES_DEG:
            lifts = [rig.reading("lift", ang, w, i) for i in range(REPEATS)]
            lowers = [rig.reading("lower", ang, w, i) for i in range(REPEATS)]
            fl, fd = mean(lifts), mean(lowers)
            log(f"W {w:.0f} g  wrap {ang:3d} deg  lift {fl:.0f} g "
                f"({', '.join(f'{x:.0f}' for x in lifts)})  lower {fd:.0f} g "
                f"({', '.join(f'{x:.0f}' for x in lowers)})")
            if fd <= 0 or fl <= 0:
                log("  a zero reading: no friction figure from this row"); continue
            share = w / fl
            mu = math.log(fl / fd) / (2 * math.radians(ang)) if ang else None
            log(f"  share arriving {share*100:.1f} %"
                + (f", mu {mu:.3f}" if mu is not None else ", straight: rig loss only"))
            results[(nominal, ang)] = (share, mu)
    for nominal in weights:
        s = results.get((nominal, 180))
        if s:
            verdict = "keep PTFE" if s[0] >= RULE_SHARE_180 else "try a spring tube"
            log(f"W {nominal} g at 180 deg: {s[0]*100:.1f} % arrives, rule "
                f"{RULE_SHARE_180*100:.0f} %: {verdict}")
    return results

def selftest():
    # The sum must give back the mu the pretend rig was built with.
    for mu in (0.05, 0.15, 0.3):
        res = run(FakeRig(mu, seed=3), lambda *a: None)
        got = mean([v[1] for k, v in res.items() if k[1] == 180])
        assert abs(got - mu) < 0.02, (mu, got)
        share = mean([v[0] for k, v in res.items() if k[1] == 180])
        assert abs(share - math.exp(-mu * math.pi) / 1.0) < 0.05, (mu, share)
    # High friction must trip the rule, low must not.
    out = []
    run(FakeRig(0.3), lambda *a: out.append(" ".join(map(str, a))))
    assert any("try a spring tube" in s for s in out)
    out = []
    run(FakeRig(0.05), lambda *a: out.append(" ".join(map(str, a))))
    assert not any("try a spring tube" in s for s in out)
    print("selftest passed")

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--real", action="store_true", help="type real readings")
    p.add_argument("--fake-mu", type=float, default=0.15)
    p.add_argument("--selftest", action="store_true")
    a = p.parse_args()
    if a.selftest:
        selftest(); sys.exit(0)
    log = Log()
    log("REAL readings" if a.real else f"DRY RUN, pretend mu {a.fake_mu}")
    try:
        run(RealRig() if a.real else FakeRig(a.fake_mu), log)
    except (KeyboardInterrupt, EOFError):
        log("stopped by the person at the rig; readings so far are above")
        sys.exit(1)
