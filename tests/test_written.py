import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace as N

os.environ.setdefault("INSTAR_DATA", tempfile.mkdtemp())
from instar import config, mind, state, written  # noqa: E402

GOOD = "LIMIT_NM = 2.0  # low, for the first run\n\ndef main():\n    print('dry run')\n"


def call(name, **input):
    return N(name=name, input=input, id="t1", type="tool_use")


class Written(unittest.TestCase):
    def setUp(self):
        config.DATA = Path(tempfile.mkdtemp())
        self.r = mind.blank()
        self.round = mind.Round(self.r, {"body_sol": 1.0, "next": None})

    def write(self, path="bench/knee_test.py", content=GOOD, why="Moves the knee motor a little."):
        return self.round.run(call("write_code", path=path, content=content, why=why))

    def test_a_file_is_kept_whole_and_counted(self):
        said, failed = self.write()
        self.assertFalse(failed, said)
        self.assertIn("version 1, 4 lines", said)
        self.write(content=GOOD + "\nmain()\n", why="Runs itself.")
        self.assertEqual(self.round.run(call("read_code", path="bench/knee_test.py"))[0], GOOD + "\nmain()\n")
        (f,) = written.listing()
        self.assertEqual((f["path"], f["n"], f["lines"], f["why"], len(f["log"])), ("bench/knee_test.py", 2, 6, "Runs itself.", 2))
        self.assertEqual(written.whole()["files"][0]["text"], GOOD + "\nmain()\n")
        self.assertEqual(self.r["feed"][0]["what"], "Wrote code")

    def test_only_its_own_two_folders_and_plain_names(self):
        for bad in ("knee.py", "../bench/knee.py", "bench/../../etc/x.py", "/etc/passwd", "instar/mind.py", "bench/Knee.py", "bench/a/b/c.py", "bench/run.sh", "bench/page.html", "sim/.env"):
            self.assertTrue(self.write(path=bad)[1], bad)
        self.assertEqual(written.listing(), [])
        self.assertFalse(self.write(path="sim/body.xml", content="<mujoco model='instar'><worldbody/></mujoco>")[1])

    def test_code_that_does_not_read_is_not_saved(self):
        said, failed = self.write(content="def main(:\n    pass\n")
        self.assertTrue(failed)
        self.assertIn("Line 1", said)
        self.assertTrue(self.write(path="sim/body.xml", content="<mujoco><worldbody></mujoco>")[1])
        self.assertTrue(self.write(path="sim/body.xml", content='<!DOCTYPE a [<!ENTITY b "c">]><mujoco/>')[1])
        self.assertTrue(self.write(path="sim/train.json", content="{nope}")[1])
        self.assertTrue(self.write(content="x = 1\n" * 5000)[1])  # too long
        self.assertEqual(written.listing(), [])

    def test_nothing_is_ever_run(self):
        mark = config.DATA / "ran"
        self.assertFalse(self.write(content=f"open({str(mark)!r}, 'w').write('x')\n")[1])
        self.assertFalse(mark.exists())

    def test_its_instructions_do_not_go_into_a_file(self):
        was, mind.SYSTEM = mind.SYSTEM, "You are Instar.\nThis one long line of its instructions must never be copied out into a public file.\n"
        try:
            self.assertTrue(self.write(content="# This one long line of its instructions must never be copied out into a public file.\n")[1])
        finally:
            mind.SYSTEM = was

    def test_dropping_a_file(self):
        self.write()
        self.assertFalse(self.round.run(call("drop_code", path="bench/knee_test.py", why="Renamed."))[1])
        self.assertTrue(self.round.run(call("read_code", path="bench/knee_test.py"))[1])
        self.assertTrue(self.round.run(call("drop_code", path="bench/knee_test.py", why="Again."))[1])

    def test_asking_for_a_run_needs_the_program(self):
        self.assertTrue(self.round.run(call("ask_to_run", path="bench/knee_test.py", why="Does it hold?"))[1])
        self.write()
        self.write(path="sim/body.xml", content="<mujoco/>")
        self.assertTrue(self.round.run(call("ask_to_run", path="sim/body.xml", why="x"))[1])
        self.assertFalse(self.round.run(call("ask_to_run", path="bench/knee_test.py", why="Does it hold?"))[1])
        self.assertEqual((self.r["asks"][0]["kind"], self.r["asks"][0]["path"], self.r["asks"][0]["state"]), ("bench", "bench/knee_test.py", "asked"))

    def test_the_body_as_numbers(self):
        self.assertTrue(self.round.run(call("body_numbers"))[1])  # no height
        self.round.run(call("set_height", height_m=0.9, why="Small."))
        said, failed = self.round.run(call("body_numbers"))
        self.assertFalse(failed, said)
        self.assertIn("no masses", said)
        self.assertIn("- knee_l: at", said)
        self.r["picks"]["knee"] = {"motor": "Acme K1", "peak_nm": 60, "mass_kg": 0.9, "price_usd": 300, "source_url": "https://acme.example/k1"}
        said, _ = self.round.run(call("body_numbers", frame_kg=6))
        self.assertIn("1 x Acme K1, 60 N m peak", said)
        self.assertIn("Whole body: 7.80 kg", said)

    def test_the_brief_and_the_page_list_its_files(self):
        snap = {"sol": 1.5, "usdc": 0.0, "sol_usd": 60.0, "body_sol": 1.5, "body_usd": 90.0, "owed_sol": 0, "rewards_sol": 0, "token": "", "next": None}
        self.assertIn("CODE YOU HAVE WRITTEN. read_code gives you a file whole.\n- none yet", mind.brief(self.r, snap, []))
        self.write()
        self.assertIn("- bench/knee_test.py: 4 lines, version 1", mind.brief(self.r, snap, []))
        self.r["reviews"] = [{"at": "2026-12-19T20:40:00Z", "path": "bench/knee_test.py", "n": 1, "note": "Read whole.", "points": ["Hold with damping."]}]
        self.assertIn("REVIEW OF YOUR CODE, from Lamport", mind.brief(self.r, snap, []))
        told = mind.brief(self.r, snap, [])
        self.assertIn("bench/knee_test.py, version 1, read 2026-12-19 20:40.", told)
        self.assertIn("- Hold with damping.", told)
        self.r["reviews"].insert(0, {"at": "2026-12-19T20:50:00Z", "path": "bench/knee_test.py", "n": 2, "points": ["More damping."]})
        told = mind.brief(self.r, snap, [])
        self.assertIn("- More damping.", told)
        self.assertNotIn("- Hold with damping.", told)
        live = N(address="", rows=[], sol=0.0, usdc=0.0, rate=None, earned=None, at=None)
        (shown,) = state.compose(live)["code"]
        self.assertEqual((shown["path"], shown["n"]), ("bench/knee_test.py", 1))
        self.assertNotIn("text", shown)


if __name__ == "__main__":
    unittest.main()
