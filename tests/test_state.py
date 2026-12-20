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


if __name__ == "__main__":
    unittest.main()
