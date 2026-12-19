import tempfile
import unittest
from pathlib import Path

from instar import config, ideas, store


class Ideas(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        config.DATA = Path(self.dir.name)
        ideas._recent.clear()

    def tearDown(self):
        self.dir.cleanup()

    def test_kept_but_not_shown_until_read(self):
        ok, _ = ideas.accept("Give it hands that can hold a cup", "1.2.3.4", now=1000)
        self.assertTrue(ok)
        held = store.load("ideas", [])
        self.assertEqual(held[0]["status"], "new")
        self.assertNotIn("1.2.3.4", str(held))  # the address itself is never stored
        self.assertEqual(ideas.shown(), [])
        held[0]["status"] = "read"
        store.save("ideas", held)
        self.assertEqual(len(ideas.shown()), 1)

    def test_cleaned_and_cut(self):
        self.assertEqual(ideas.clean("  a\x00b\n\tc\u202e  "), "a b c")
        self.assertEqual(len(ideas.clean("x" * 999)), ideas.LONGEST)
        self.assertEqual(ideas.clean(None), "")
        self.assertFalse(ideas.accept("  \n ", "1.2.3.4")[0])

    def test_three_an_hour(self):
        for n in range(3):
            self.assertTrue(ideas.accept(f"idea number {n}", "5.6.7.8", now=1000 + n)[0])
        self.assertFalse(ideas.accept("one more", "5.6.7.8", now=1010)[0])
        self.assertTrue(ideas.accept("someone else", "9.9.9.9", now=1010)[0])
        self.assertTrue(ideas.accept("an hour on", "5.6.7.8", now=1000 + 3601)[0])


if __name__ == "__main__":
    unittest.main()
