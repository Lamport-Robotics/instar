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


if __name__ == "__main__":
    unittest.main()
