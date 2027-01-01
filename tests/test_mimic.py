import json
import unittest
from pathlib import Path

try:
    import numpy as np
    from instar import mimic
except ImportError:  # the walks need numpy; the rest of Instar does not
    np = None

HERE = Path(__file__).resolve().parent.parent
FILE = HERE / "motions" / "human-strides-015-045.json"


@unittest.skipIf(np is None, "numpy is not installed")
class Strides(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = json.loads(FILE.read_text())
        cls.R = mimic.strides(cls.doc, cls.doc["joints"])
        cls.T, cls.n = cls.R["over"], cls.R["n"]

    def at(self, place, speed, keys=("q", "x", "y", "z", "quat", "at", "low")):
        return mimic.where(np, self.T, self.n, place, speed, keys)

    def test_the_file_runs_from_standing_to_the_fastest(self):
        speeds = [s["speed_mps"] for s in self.doc["strides"]]
        self.assertEqual(speeds[0], 0.0)
        self.assertEqual(speeds, sorted(speeds))
        self.assertEqual(self.R["walks"], (0.15, 0.45))
        self.assertIn("mocap.cs.cmu.edu", self.doc["from"]["acknowledgement"])

    def test_standing_is_the_pose_everywhere_in_the_stride(self):
        pose = self.R["pose"]
        for place in (0.0, 0.13, self.R["stands_at"], 0.5, 0.77, 0.999):
            r = mimic.reference(np, self.T, self.n, place, 0.0, place, 0.0, mimic.DT)
            np.testing.assert_allclose(r["q"], pose, atol=1e-9)
            np.testing.assert_allclose(r["qd"], 0.0, atol=1e-9)
            np.testing.assert_allclose(r["vel"], 0.0, atol=1e-9)
            np.testing.assert_allclose(r["turn"], 0.0, atol=1e-9)
            np.testing.assert_allclose(r["on"], 1.0)
        # the standing pose of the model: hips and ankles a little bent, knees 20 degrees, arms down
        names = self.doc["joints"]
        self.assertAlmostEqual(float(np.degrees(pose[names.index("knee_l")])), 20.0, places=2)
        self.assertAlmostEqual(float(pose[names.index("shoulder_pitch_l")]), 0.0, places=6)

    def test_nothing_jumps_across_the_asked_speed(self):
        # 5 mm/s more never moves a joint by more than a tenth of a rad, at the strides of the file, between them or as the stride grows out of standing
        for place in np.linspace(0.0, 1.0, 41):
            for speed in np.linspace(0.0, 0.45, 91)[:-1]:
                a, b = self.at(place, speed), self.at(place, speed + 0.005)
                self.assertLess(float(np.abs(a["q"] - b["q"]).max()), 0.1, (place, speed))
                self.assertLess(float(np.abs(a["z"] - b["z"])), 0.002, (place, speed))
                self.assertLess(float(np.abs(a["at"] - b["at"]).max()), 0.02, (place, speed))

    def test_the_stride_grows_out_of_the_standing_pose(self):
        pose = self.R["pose"]
        for place in np.linspace(0.0, 1.0, 21):
            far = [float(np.abs(self.at(place, v, ("q",))["q"] - pose).max()) for v in (1e-6, 1e-4, 1e-3, 1e-2)]
            self.assertLess(far[0], 1e-4)
            self.assertEqual(far, sorted(far))

    def test_nothing_jumps_round_the_stride(self):
        for speed in (0.03, 0.15, 0.2, 0.3, 0.45):
            a, b = self.at(0.999999, speed), self.at(0.0, speed)
            self.assertLess(float(np.abs(a["q"] - b["q"]).max()), 1e-3)
            self.assertLess(float(np.abs(a["x"] - b["x"])), 1e-4)

    def test_the_clock_runs_at_the_speed_over_the_stride(self):
        for s in self.doc["strides"][1:]:
            per = float(mimic.rate(np, self.T, s["speed_mps"]))
            if s["grown"] >= 1.0:
                self.assertAlmostEqual(per, 1 / s["period_s"], places=3)      # a whole stride of the file: its own period
            self.assertAlmostEqual(per, s["speed_mps"] / s["stride_m"], places=6)
        slowest = next(s for s in self.doc["strides"] if s["grown"] >= 1.0)
        for v in (0.001, 0.02, 0.08, 0.149):                                  # under the slowest whole stride: the slowest stride's rate
            self.assertAlmostEqual(float(mimic.rate(np, self.T, v)), 1 / slowest["period_s"], places=3)
        self.assertEqual(float(mimic.rate(np, self.T, 0.0)), 0.0)            # at no speed it waits
        rates = [float(mimic.rate(np, self.T, v)) for v in np.linspace(0.001, 0.45, 200)]
        self.assertTrue(all(b >= a - 1e-9 for a, b in zip(rates, rates[1:])))

    def test_a_steady_speed_walks_one_stride_in_one_period(self):
        for s in self.doc["strides"]:
            if s["grown"] < 1.0:
                continue
            place, pace, ticks = 0.0, s["speed_mps"], int(round(s["period_s"] / mimic.DT))
            for _ in range(ticks):
                place, pace = mimic.follow(np, self.T, self.n, place, pace, s["speed_mps"])
            self.assertAlmostEqual(float(place), 1.0, delta=0.002)
            self.assertAlmostEqual(float(pace), s["speed_mps"], places=9)

    def test_the_speed_moves_as_the_joints_move(self):
        # the speeds the reference gives are the differences of its own angles, and at a steady pace the pelvis goes at that pace on average
        for speed in (0.15, 0.3, 0.45):
            per, dt = float(mimic.rate(np, self.T, speed)), mimic.DT
            ahead = []
            for place in np.linspace(0.0, 1.0, 50, endpoint=False):
                r = mimic.reference(np, self.T, self.n, place, speed, place - dt * per, speed, dt)
                b = self.at(place - dt * per, speed, ("q",))
                np.testing.assert_allclose(r["qd"] * dt, r["q"] - b["q"], atol=1e-12)
                ahead.append(float(r["vel"][0]))
            self.assertAlmostEqual(float(np.mean(ahead)), speed, delta=0.01)

    def test_the_speed_is_held_while_both_soles_are_down(self):
        free, n = self.T["free"], self.n
        self.assertEqual(float(free[int(self.R["stands_at"] * n)]), 1.0)     # a stride can grow from where the clock waits
        self.assertGreater(float(free.mean()), 0.4)
        self.assertLess(float(free.mean()), 0.7)
        both = int(np.argmax(self.T["planted"].sum(1) > 1.5)) / n
        place, pace = mimic.follow(np, self.T, n, both, 0.3, 0.0)
        self.assertEqual(float(pace), 0.3)                                   # both planted: the speed stays, the clock goes on
        self.assertGreater(float(place), both)
        place, pace = mimic.follow(np, self.T, n, self.R["stands_at"], 0.3, 0.0)
        self.assertAlmostEqual(float(pace), 0.3 - mimic.FOLLOW * mimic.DT, places=9)
        place, pace = mimic.follow(np, self.T, n, self.R["stands_at"], 0.0, 0.0)
        self.assertEqual((float(place), float(pace)), (self.R["stands_at"], 0.0))

    def test_a_start_and_a_stop_end_where_they_should(self):
        rest, place, pace, step = self.R["stands_at"], self.R["stands_at"], 0.0, mimic.FRAMES * mimic.DT
        profile = mimic.there_and_back(0.3)
        when, what = [p[0] for p in profile], [p[1] for p in profile]
        seen = []
        for k in range(int(round(when[-1] / step))):
            ask, then = float(np.interp(k * step, when, what)), float(np.interp((k + 1) * step, when, what))
            for tick in range(mimic.FRAMES):
                was = (place, pace)
                place, pace = (float(v) for v in mimic.follow(np, self.T, self.n, place, pace, ask + (then - ask) * (tick + 1) / mimic.FRAMES))
                r = mimic.reference(np, self.T, self.n, place, pace, was[0], was[1], mimic.DT)
                self.assertLess(float(np.abs(r["qd"]).max()), 12.0)           # no joint is asked to jump
            place = place % 1.0 if pace > 0 else rest
            seen.append(pace)
        self.assertEqual(seen[0], 0.0)
        self.assertAlmostEqual(max(seen), 0.3, places=6)
        self.assertAlmostEqual(seen[int(10 / step)], 0.3, places=6)
        self.assertEqual(seen[-1], 0.0)
        self.assertEqual(place, rest)
        np.testing.assert_allclose(self.at(place, pace, ("q",))["q"], self.R["pose"], atol=1e-9)

    def test_one_stride_files_still_load(self):
        old = json.loads((HERE / "motions" / "human-walk-056.json").read_text())
        R = mimic.motion(old, old["joints"])
        self.assertNotIn("speeds", R["over"])
        self.assertEqual(R["period"], 1.08)
        r = mimic.look(np, R["over"], R["n"], np.float64(0.25))
        self.assertEqual(r["q"].shape, (len(old["joints"]),))


if __name__ == "__main__":
    unittest.main()
