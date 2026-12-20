import base64
import json
import os
import tempfile
import time
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import parse_qs

os.environ.setdefault("INSTAR_DATA", tempfile.mkdtemp())
from instar import config, mind, x  # noqa: E402

SHOP = "https://www.motorshop.example/products/knee"
TX = "3xAmpLe5igNatureOfAPaymentThatNeverHappened11111111111111111111111111111111111111111111"


class OnX(unittest.TestCase):
    def setUp(self):
        self.was = (config.DATA, config.X_CLIENT, config.X_SECRET, config.X_DAILY, config.X_GAP_MIN, config.X_HOLD, config.X_MENTIONS, config.X_CASHTAGS, config.X_LINKS, x._call)
        config.DATA = Path(tempfile.mkdtemp())
        config.X_CLIENT, config.X_SECRET, config.X_DAILY, config.X_GAP_MIN, config.X_HOLD = "app-id", "app-secret", 8, 20, False
        config.X_MENTIONS, config.X_CASHTAGS, config.X_LINKS = ["lamportrobotics"], ["LAMPORT"], ["https://instar.example/"]
        x._keep({"access": "access-1", "refresh": "refresh-1", "until": time.time() + 3600, "handle": "instarbuilds"})
        self.asked, self.answers = [], []
        x._call = self.api
        self.r = mind.blank()
        self.r["asks"] = [{"what": "Buy: Power board", "state": "ordered", "at": "2026-12-19T00:00:00Z", "source_url": "https://boards.example/p/1", "tx": TX}, {"what": "Buy: Knee motor", "state": "asked", "at": "2026-12-19T00:00:00Z", "source_url": SHOP}]

    def tearDown(self):
        config.DATA, config.X_CLIENT, config.X_SECRET, config.X_DAILY, config.X_GAP_MIN, config.X_HOLD, config.X_MENTIONS, config.X_CASHTAGS, config.X_LINKS, x._call = self.was

    def api(self, method, url, head, body=None):
        self.asked.append((method, url, head, body))
        if self.answers:
            return self.answers.pop(0)
        if url == x.TOKEN:
            return 200, {"access_token": f"access-{len(self.asked) + 1}", "refresh_token": f"refresh-{len(self.asked) + 1}", "expires_in": 7200}, {}
        return 201, {"data": {"id": str(1900000000000000000 + len(self.asked))}}, {}

    def later(self, minutes=30):
        """Move every kept post back in time."""
        with x.store.held("x", {}) as held:
            for p in held.get("posts", []):
                p["at"] = (datetime.strptime(p["at"], "%Y-%m-%dT%H:%M:%SZ") - timedelta(minutes=minutes)).strftime("%Y-%m-%dT%H:%M:%SZ")

    def test_a_post_goes_out_under_its_own_account_and_is_kept(self):
        got = x.write("The knee motor holds 60 N m on paper. On the bench it gets a lever and a scale.", why="the bench test")
        method, url, head, body = self.asked[0]
        self.assertEqual((method, url, head["Authorization"]), ("POST", "https://api.x.com/2/tweets", "Bearer access-1"))
        self.assertEqual(json.loads(body), {"text": "The knee motor holds 60 N m on paper. On the bench it gets a lever and a scale."})
        self.assertEqual((got["state"], got["x_id"], x.posts()[0]["x_id"], x.today()), ("sent", "1900000000000000001", "1900000000000000001", 1))

    def test_a_token_that_ran_out_is_renewed_and_the_new_pair_is_kept(self):
        x._keep(dict(x._kept(), until=time.time() - 5))
        x.write("First post after a long night.")
        (method, url, head, body), post = self.asked
        self.assertEqual((method, url, head["Authorization"]), ("POST", "https://api.x.com/2/oauth2/token", "Basic " + base64.b64encode(b"app-id:app-secret").decode()))
        self.assertEqual(parse_qs(body.decode()), {"grant_type": ["refresh_token"], "refresh_token": ["refresh-1"]})
        self.assertEqual(post[2]["Authorization"], "Bearer access-2")
        self.assertEqual((x._kept()["refresh"], x._kept()["handle"]), ("refresh-2", "instarbuilds"))  # the old one is spent: the new one is on disk
        self.assertEqual(oct(x._file().stat().st_mode & 0o777), "0o600")

    def test_an_app_without_a_secret_names_itself_in_the_request(self):
        config.X_SECRET = ""
        x._keep(dict(x._kept(), until=0))
        x.write("A post from an app that has no secret.")
        self.assertNotIn("Authorization", self.asked[0][2])
        self.assertEqual(parse_qs(self.asked[0][3].decode())["client_id"], ["app-id"])

    def test_a_token_x_no_longer_takes_is_renewed_once_and_the_post_sent_again(self):
        self.answers = [(401, {"title": "Unauthorized"}, {})]
        got = x.write("Still here.")
        self.assertEqual([a[1] for a in self.asked], [x.POSTS, x.TOKEN, x.POSTS])
        self.assertEqual(got["state"], "sent")

    def test_what_it_may_not_post(self):
        for text, why in (
            ("Thanks @elonmusk for the idea.", "You may not name @elonmusk"),
            ("$SOL is going up.", "$SOL is a ticker you may not write."),
            ("Read this: https://evil.example/claim", "is not a page in your own record"),
            ("New file knee.py is up.", "https://knee.py is not a page in your own record"),
            ("A motor — chosen.", "Write it without a long dash."),
            ("Battery chosen 🔋", "Write it without emoji."),
            ("@lamportrobotics the board is here.", "A post that starts with an @"),
            ("word " * 60, "X counts that as 299 characters and takes 280"),
            ("   ", "There is nothing in it."),
        ):
            with self.assertRaises(x.Bad) as e:
                x.write(text)
            self.assertIn(why, str(e.exception), text)
        self.assertEqual(self.asked, [])

    def test_what_it_may_post(self):
        for text in (
            "The battery cost $616.00 and holds 222 Wh.",  # a price is not a ticker
            "Built at @LamportRobotics. 20% of what I earn buys $LAMPORT.",
            f"Paid for the power board: https://solscan.io/tx/{TX}",
            "The knee I chose: motorshop.example/products/knee",  # a page in its own record, written without https
            "All of it is on https://instar.example/code",
            "bench/knee_rs03_test.py holds the lever at 0.5 rad/s. Version 3.",  # a file path is not a link
        ):
            x.write(text, record=self.r)
            self.later()
        self.assertEqual(len(self.asked), 6)
        self.assertEqual(x.length("See https://instar.example/" + "a" * 200), 4 + 23)

    def test_it_does_not_repeat_itself_or_post_too_often(self):
        x.write("The ankle file is at version 4.")
        with self.assertRaises(x.Bad) as e:
            x.write("Another thought, one minute later.")
        self.assertIn("less than 20 minutes old", str(e.exception))
        self.later()
        with self.assertRaises(x.Bad) as e:
            x.write("the ankle file is at version 4")
        self.assertEqual(str(e.exception), "You have said exactly that before.")
        config.X_GAP_MIN = 0
        while x.today() < 8:
            x.write(f"Thought number {len(x.posts())} of the day.")
        with self.assertRaises(x.Bad) as e:
            x.write("One more.")
        self.assertEqual(str(e.exception), "You have posted 8 times today, which is the limit.")

    def test_a_thread_continues_only_a_post_of_its_own(self):
        first = x.write("The second leg, part by part.")
        with self.assertRaises(x.Bad) as e:
            x.write("Jumping into a stranger's post.", after="1234567890")
        self.assertEqual(str(e.exception), "You can only continue a post of your own.")
        x.write("Hip: one motor, 36 N m.", after=first["x_id"])  # at once: a thread does not wait
        self.assertEqual(json.loads(self.asked[-1][3]), {"text": "Hip: one motor, 36 N m.", "reply": {"in_reply_to_tweet_id": first["x_id"]}})

    def test_held_posts_wait_for_a_person(self):
        config.X_HOLD = True
        got = x.write("Waiting at the door.")
        self.assertEqual((got["state"], self.asked), ("held", []))
        sent = x.release(got["id"])
        self.assertEqual((sent["state"], len(self.asked), [p["state"] for p in x.posts()]), ("sent", 1, ["sent"]))
        with self.assertRaises(x.Bad):
            x.release(got["id"])

    def test_a_post_x_refuses_is_not_kept(self):
        self.answers = [(429, {"title": "Too Many Requests"}, {"retry-after": "840"})]
        with self.assertRaises(x.Bad) as e:
            x.write("Too many today.")
        self.assertEqual(str(e.exception), "X is taking no more posts from this account for now, for about 15 minutes.")
        self.answers = [(402, {"title": "CreditsDepleted", "detail": "Your enrolled account does not have any credits."}, {})]
        with self.assertRaises(x.Bad) as e:
            x.write("No credit left.")
        self.assertIn("402: Your enrolled account does not have any credits.", str(e.exception))
        self.assertEqual(x.posts(), [])

    def test_the_sign_in_proof_is_made_the_way_the_standard_says(self):
        self.assertEqual(x.challenge("dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk"), "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM")  # RFC 7636, appendix B

    def test_without_a_sign_in_there_is_no_posting(self):
        x._file().unlink()
        self.assertFalse(x.ready())
        with self.assertRaises(x.Bad):
            x.write("Nobody home.")

    def test_the_mind_posts_with_a_tool_and_is_told_what_it_has_said(self):
        rnd = mind.Round(self.r, {"body_sol": 1.0, "next": None})
        said, failed = rnd.run(type("Call", (), {"name": "post", "input": {"text": "The power board is ordered.", "why": "an order"}})())
        self.assertEqual((said, failed), (f"Posted. Its id is {x.posts()[0]['x_id']}.", False))
        said, failed = rnd.run(type("Call", (), {"name": "post", "input": {"text": "Buy $SOL now.", "why": "no"}})())
        self.assertEqual((said, failed), ("$SOL is a ticker you may not write.", True))
        snap = {"sol": 1.0, "usdc": 0.0, "sol_usd": 60.0, "body_sol": 0.8, "body_usd": 48.0, "owed_sol": 0.2, "rewards_sol": 1.0, "token": "", "next": None}
        told = mind.brief(self.r, snap, [], can={"post"})
        self.assertIn(f"X. You post as @instarbuilds, yourself, in public. {x.today()} of 8 posts used today.", told)
        self.assertIn('"The power board is ordered."', told)
        self.assertNotIn("X. You post as", mind.brief(self.r, snap, []))


if __name__ == "__main__":
    unittest.main()
