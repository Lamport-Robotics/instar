import unittest

from instar import state


class Training(unittest.TestCase):
    def test_a_test_asked_for_twice_shows_the_last_time(self):
        rec = {"asks": [
            {"kind": "training", "test": "stand", "state": "tested", "result": "second"},
            {"kind": "purchase", "state": "ordered"},
            {"kind": "training", "test": "stand", "state": "tested", "result": "first"},
        ]}  # newest first, as the mind keeps them
        stand, walk = state._training(rec)["skills"][:2]
        self.assertEqual((stand["name"], stand["state"], stand["result"]), ("Stand", "tested", "second"))
        self.assertEqual((walk["state"], walk["result"]), ("next", None))

    def test_the_note_says_what_is_being_learned_and_what_has_been(self):
        ask = lambda test, state: {"kind": "training", "test": test, "state": state}
        note = lambda *asks: state._training({"asks": list(asks)})["note"]
        self.assertIn("Nothing has been trained yet", note(ask("stand", "tested")))
        self.assertEqual(note(ask("walk", "training")), "Learning to walk now, in simulation. Nothing has been learned yet.")
        self.assertEqual(note(ask("walk", "done")), "Learned in simulation so far: walk. No body has been built yet.")
        self.assertEqual(note(ask("climb stairs", "training"), ask("walk", "done")), "Learning to climb stairs now, in simulation. Learned so far: walk.")

    def test_asking_to_learn_it_again_does_not_unlearn_it(self):
        ask = lambda state, result=None: {"kind": "training", "test": "walk", "state": state, "result": result}
        shown = lambda *asks: state._training({"asks": list(asks)})
        t = shown(ask("asked"), ask("done", "first walk"))
        self.assertEqual((t["skills"][1]["state"], t["skills"][1]["result"]), ("done", "first walk"))
        self.assertEqual(t["note"], "Learned in simulation so far: walk. No body has been built yet.")
        t = shown(ask("training", "second walk"), ask("done", "first walk"))
        self.assertEqual((t["skills"][1]["state"], t["skills"][1]["result"]), ("training", "second walk"))
        self.assertEqual(t["note"], "Learning to walk again now, in simulation. Learned so far: walk.")


class Orders(unittest.TestCase):
    def test_every_purchase_is_listed_with_the_parts_it_is_for(self):
        rec = {"asks": [
            {"kind": "purchase", "what": "Buy: Waist motor", "state": "ordered", "at": "2026-12-20T19:24:00Z", "price_usd": 256.99, "source_url": "https://example.com/w", "tx": "abc", "covers": {"waist": 1}},
            {"kind": "training", "test": "walk", "state": "done"},
            {"kind": "purchase", "what": "Buy: Power board", "state": "funded", "at": "2026-12-19T21:51:00Z"},
        ]}
        waist, board = state._orders(rec)
        self.assertEqual((waist["what"], waist["price_usd"], waist["state"], waist["parts"], waist["tx"]), ("Waist motor", 256.99, "ordered", ["waist"], "abc"))
        self.assertEqual((board["what"], board["price_usd"], board["parts"]), ("Power board", None, []))


class Stage(unittest.TestCase):
    def test_the_instar_follows_what_has_happened(self):
        rec = {"born": "2026-12-19T18:11:22Z", "asks": [{"kind": "purchase", "state": "ordered", "at": "2026-12-20T02:54:06Z"}]}
        self.assertEqual(state._stage(rec), {"n": 0, "title": "Mind only", "since": "2026-12-19T18:11:22Z"})
        rec["asks"].insert(0, {"kind": "training", "test": "stand", "state": "tested", "at": "2026-12-20T05:00:00Z", "tested_at": "2026-12-20T09:00:00Z"})
        self.assertEqual(state._stage(rec), {"n": 1, "title": "A body in simulation", "since": "2026-12-20T09:00:00Z"})
        rec["asks"][1].update(state="arrived", arrived_at="2026-12-24T06:00:00Z")
        self.assertEqual(state._stage(rec), {"n": 2, "title": "The first parts", "since": "2026-12-24T06:00:00Z"})


class Photos(unittest.TestCase):
    def test_a_photograph_is_shown_with_what_it_said_and_nothing_else(self):
        rec = {"photos": [{"id": "ab12cd", "at": "2026-12-24T06:00:00Z", "title": "Camera", "text": "Taken at Lamport.", "file": "camera.jpg", "ar": 1.25, "shown_at": "2026-12-24T06:10:00Z", "said": "A dark bar with four windows.", "said_at": "2026-12-24T06:11:00Z"}]}
        (shown,) = state._photos(rec)
        self.assertEqual((shown["file"], shown["said"], shown["ar"]), ("camera.jpg", "A dark bar with four windows.", 1.25))
        self.assertNotIn("shown_at", shown)
        self.assertEqual(state._photos({}), [])


if __name__ == "__main__":
    unittest.main()
