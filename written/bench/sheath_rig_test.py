#!/usr/bin/env python3
"""Self test of the sheath rig program, against its pretend rig.

Run in the folder that holds sheath_rig.py: python3 sheath_rig_test.py
Exits 0 and prints 'selftest passed' if every check holds. It tests only
the program's sums and paths, never a real line, sheath or scale.
Moved out of sheath_rig.py in its version 7 so both stay readable.
"""
import math, sys
from sheath_rig import FakeRig, run, avg, outer_line, INNER_LINE

def selftest():
    quiet = lambda *a: None
    def grab(out): return lambda *a: out.append(" ".join(map(str, a)))
    def has(out, t): return any(t in s for s in out)
    assert INNER_LINE == 0.904
    for mu, line in ((0.05, 0.910), (0.15, 0.923), (0.25, 0.937), (0.3, 0.944)):
        assert abs(outer_line(mu)[0] - line) < 1e-9, mu
    for mu in (0.05, 0.15, 0.3):
        res = run(FakeRig(mu, pin_mu=mu, seed=3), quiet)
        assert abs(avg(res, "sheath 180", "mu") - mu) < 0.012, mu
        assert abs(avg(res, "pin 90", "mu") - mu) < 0.015, mu
        assert abs(avg(res, "pin 90 H", "mu") - mu) < 0.02, mu
    res = run(FakeRig(0.100, k=1.03, seed=5), quiet)
    assert abs(avg(res, "sheath 90", "mu") - 0.100) < 0.01
    assert abs(avg(res, "sheath 180", "bend") - math.exp(-0.1 * math.pi)) < 0.02
    assert avg(res, "sheath 180", "measured") < avg(res, "sheath 180", "bend")
    out = []
    res = run(FakeRig(0.17, hook_g=25, floor0=True, seed=11), grab(out))
    assert abs(avg(res, "sheath 180", "mu") - 0.17) < 0.012
    assert has(out, "try a spring tube")
    out = []
    res = run(FakeRig(0.15, tare_err_g=5), grab(out))
    assert res and all(k[1] == 2000 for k in res) and has(out, "would not zero")
    out = []
    res = run(FakeRig(0.15, bad_zero_rows={"sheath 180"}), grab(out))
    assert ("sheath 180", 200) not in res and ("pin 90", 200) in res
    assert has(out, "sheath 180: no figure")
    class Ends(FakeRig):
        def reading(self, kind, name, w, i):
            if name == "pin 90" and kind == "lower" and i == 2: raise EOFError
            return super().reading(kind, name, w, i)
    out = []
    try:
        run(Ends(0.15), grab(out)); assert False
    except EOFError:
        pass
    assert has(out, "keep PTFE") and has(out, "pin 90 W 202 g lower #2")
    assert has(out, "pin 90 at 200 g: no bend figure")
    out = []
    run(FakeRig(pulley_share=0.904, scatter=0.03, seed=8), grab(out))
    assert not any(s.startswith("pulley 90 at") and "90.4 clears" in s
                   for s in out)
    res = run(FakeRig(pulley_share=0.98, k=1.03, seed=4), quiet)
    for key in (("pulley 90", 200), ("pulley 90 H", 2000)):
        assert res[key]["inner"] == res[key]["outer"] == "clears", res[key]
    # the outer line follows the pin
    p = ("pulley 90", 300)
    res = run(FakeRig(pulley_share=0.915, pin_mu=0.0, scatter=0.0), quiet)
    assert res[p]["inner"] == res[p]["outer"] == "clears", res[p]
    res = run(FakeRig(pulley_share=0.915, pin_mu=0.15, scatter=0.0), quiet)
    assert res[p]["outer"] == "fails" and abs(res[p]["outer_line"] - 0.923) < 0.002
    out = []
    res = run(FakeRig(pin_mu=0.25, scatter=0.0), grab(out))
    assert abs(res[p]["outer_line"] - 0.937) < 0.002
    assert has(out, "asks 93.7 %: rework it there")
    res = run(FakeRig(pulley_share=0.88, pin_mu=0.2, scatter=0.0), quiet)
    assert res[p]["inner"] == res[("pin 90", 300)]["inner"] == "fails"
    res = run(FakeRig(0.45, seed=9), quiet)
    assert res[("sheath 180", 300)].get("measured") is None
    assert res[("sheath 180", 200)].get("measured") is not None
    out = []
    res = run(FakeRig(wfac=0.90), grab(out))
    assert not any(k[1] == 2000 for k in res) and has(out, "outside 1900 to 2500")
    # a typo is caught by its distance from its row, not by the share
    out = []
    res = run(FakeRig(typo=("pulley 90", "lift", 0, 120)), grab(out))
    assert res[("pulley 90", 200)].get("bend") is None
    assert has(out, "pulley 90 at 200 g: no bend figure (a reading far off")
    # a good bearing: honest rows over 100 % are kept
    kept = over = 0
    for seed in range(40):
        res = run(FakeRig(pulley_share=0.995, scatter=0.03, seed=seed), quiet)
        for key in (("pulley 90", 200), p):
            if res[key].get("bend") is not None:
                kept += 1; over += res[key]["bend"] > 1.0
    assert kept >= 76 and over >= 10, (kept, over)
    # a small scale that holds: rows still read, HOLD cleared each time
    out = []
    res = run(FakeRig(sr1_follows=False), grab(out))
    assert ("pulley 90", 200) in res and ("sheath 180", 200) in res
    assert has(out, "HOLD cleared before every reading")
    res = run(FakeRig(sr1_follows=False, sr1_clears=False), quiet)
    assert res and all(k[1] == 2000 for k in res)
    out = []
    run(FakeRig(pulley={"model": "MR85ZZ", "is694": False, "od": 8.0,
                        "bare": True}), grab(out))
    assert has(out, "NOT the part drawn")
    assert has(out, "pulley 90 at 200 g [NOT the wrist's part]: bend")
    out = []
    run(FakeRig(pulley={"model": "SKF W 694", "is694": True, "od": 11.0,
                        "bare": True}), grab(out))
    assert not has(out, "NOT")
    print("selftest passed")

if __name__ == "__main__":
    selftest()
    sys.exit(0)
