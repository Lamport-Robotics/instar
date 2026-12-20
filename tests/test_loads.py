import unittest

from instar import loads


def motor(nm, kg):
    return {"motor": "M", "peak_nm": nm, "mass_kg": kg, "price_usd": 100, "source_url": "https://example.com/m"}


class Loads(unittest.TestCase):
    def test_mass_adds_up(self):
        picks = {"knee": motor(100, 1.0), "hip": motor(100, 1.0)}
        rows, total = loads.check(1.2, picks, {"battery": {"name": "B", "mass_kg": 2.0, "price_usd": 50, "source_url": "https://example.com/b"}}, 10.0)
        # frame 10 + two knees + six hip motors + battery
        self.assertAlmostEqual(total, 10 + 2 + 6 + 2, places=1)

    def test_feet_and_hands_weigh_what_was_recorded(self):
        thing = lambda kg: {"name": "T", "mass_kg": kg, "price_usd": 10, "source_url": "https://example.com/t"}
        picks = {"wrist": motor(3, 0.05)}
        other = {"feet": thing(0.3), "hands": thing(0.4)}
        built = loads.body.build(0.9, picks, other)
        m = loads.masses(built, picks, other, 3.0)
        self.assertAlmostEqual(m["foot_l"], 0.15)
        self.assertAlmostEqual(m["hand_r"], 0.2 + 0.05)  # half the pair, and the wrist servo
        self.assertAlmostEqual(sum(m.values()), 3.0 + 0.3 + 0.4 + 2 * 0.05)  # the same sum the page shows

    def test_knee_by_hand(self):
        # a body with all its weight in the frame: the knee holds what is above it, a known distance back
        rows, total = loads.check(1.19, {}, {}, 30.0)
        knee = next(r for r in rows if r["joint"] == "knee")
        self.assertIn("60", knee["pose"])  # the deeper bend is the harder one
        self.assertTrue(20 < knee["need_nm"] < 60, knee)
        self.assertIsNone(knee["used"])

    def test_taller_and_heavier_is_harder(self):
        small = {r["joint"]: r["need_nm"] for r in loads.check(1.0, {}, {}, 20.0)[0]}
        big = {r["joint"]: r["need_nm"] for r in loads.check(1.5, {}, {}, 20.0 * 1.5**3)[0]}
        for joint in ("knee", "hip", "ankle"):
            self.assertAlmostEqual(big[joint] / small[joint], 1.5**4, delta=0.05)  # weight cubed, lever once more

    def test_share_of_the_motor(self):
        rows, _ = loads.check(1.19, {"knee": motor(80, 1.2)}, {}, 30.0)
        knee = next(r for r in rows if r["joint"] == "knee")
        self.assertEqual(knee["have_nm"], 80)
        self.assertAlmostEqual(knee["used"], knee["need_nm"] / 80, places=2)

    def test_hip_roll_matches_a_hand_sum(self):
        # everything but the standing leg, about 8 cm from the hip at this height
        rows, total = loads.check(1.19, {}, {}, 30.0)
        hip = next(r for r in rows if r["joint"] == "hip")
        self.assertEqual(hip["pose"], "standing on one leg")
        self.assertTrue(0.06 * 9.81 * total * 0.7 < hip["need_nm"] < 0.11 * 9.81 * total, hip)


if __name__ == "__main__":
    unittest.main()
