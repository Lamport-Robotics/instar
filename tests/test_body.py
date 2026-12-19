import unittest

from instar import body


def motor(name, usd, nm=20, kg=0.5):
    return {"motor": name, "peak_nm": nm, "mass_kg": kg, "price_usd": usd, "source_url": f"https://example.com/{name}"}


class Body(unittest.TestCase):
    def test_same_on_both_sides_and_scaled(self):
        b = body.build(1.19, {}, {})
        by = {p["id"]: p for p in b["parts"]}
        self.assertEqual(len(b["parts"]), 30)
        self.assertEqual(by["knee_l"]["pos"][0], -by["knee_r"]["pos"][0])
        tall = {p["id"]: p for p in body.build(1.5, {}, {})["parts"]}
        self.assertAlmostEqual(tall["head"]["pos"][1] / by["head"]["pos"][1], 1.5 / 1.19, places=3)
        self.assertEqual(b["numbers"]["joints"], 22)
        self.assertIsNone(b["numbers"]["mass_kg"])  # no weight until every motor and the frame are chosen

    def test_a_chosen_motor_is_named_on_its_parts(self):
        b = body.build(1.0, {"knee": motor("K1", 300, nm=120)}, {})
        by = {p["id"]: p for p in b["parts"]}
        self.assertEqual(by["knee_l"]["detail"], "K1, 120 N m peak")
        self.assertNotIn("detail", by["hip_l"])

    def test_list_is_priced_only_where_motors_are_chosen(self):
        picks = {"knee": motor("K1", 300), "hip": motor("H1", 250), "ankle": motor("A1", 100)}
        w = body.wishlist(picks, {}, 60.0, "2026-12-20")
        first, legs, torso = w[0], w[1], w[2]
        self.assertEqual((first["part"], first["price_sol"], first["status"]), ("First knee motor", 5.0, "saving"))
        self.assertEqual(legs["price_usd"], 250 * 6 + 300 * 2 + 100 * 4)
        self.assertEqual(legs["status"], "next")
        self.assertIsNone(torso["price_sol"])
        self.assertIn("waist", torso["detail"])
        self.assertEqual(first["sources"][0]["url"], "https://example.com/K1")

    def test_nothing_chosen(self):
        w = body.wishlist({}, {}, 60.0, "2026-12-20")
        self.assertEqual([x["part"] for x in w], ["Legs", "Torso", "Arms", "Head"])
        self.assertTrue(all(x["price_sol"] is None and x["status"] == "later" for x in w))


if __name__ == "__main__":
    unittest.main()
