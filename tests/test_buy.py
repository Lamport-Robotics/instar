import glob
import json
import os
import re
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("INSTAR_DATA", tempfile.mkdtemp())
from instar import buy, config, mind  # noqa: E402

try:
    from playwright.sync_api import sync_playwright

    def _browser():
        """A Chromium this machine has: the one Playwright installed, or one named or left by an earlier version."""
        found = [os.environ.get("INSTAR_BROWSER", "")] + [""] + sorted(glob.glob(os.path.expanduser("~/Library/Caches/ms-playwright/chromium_headless_shell-*/*/chrome-headless-shell")) + glob.glob(os.path.expanduser("~/.cache/ms-playwright/chromium_headless_shell-*/*/chrome-headless-shell")), reverse=True)
        with sync_playwright() as p:
            for exe in dict.fromkeys(found):
                try:
                    p.chromium.launch(headless=True, **({"executable_path": exe} if exe else {})).close()
                    return exe
                except Exception:
                    continue
        return None

    BROWSER = _browser()
except ImportError:
    BROWSER = None

from tests.shop import Shop  # noqa: E402

WHO = {
    "ship": {"email": "parts@robots.example", "first_name": "Ada", "last_name": "Lovelace", "address1": "12/3 Analytical Road", "address2": "Unit 7B", "city": "Portsmouth", "province": "Hampshire", "postal_code": "40110", "country": "Freedonia", "country_code": "FD", "phone": "+99 81 234 5678"},
    "card": {"number": "4242 4242 4242 4242", "exp_month": "7", "exp_year": "2031", "cvc": "314"},
}
PRIVATE = ["Ada", "Lovelace", "12/3", "Analytical", "7B", "Portsmouth", "Hampshire", "40110", "Freedonia", "234 5678", "2345678", "4242", "314", "07 / 31", "parts@robots.example"]


def at(said, pattern):
    """The number of the first thing on the page whose line matches."""
    m = re.search(r"\[(\d+) " + pattern, said)
    assert m, f"nothing like {pattern!r} on the page:\n{said}"
    return int(m.group(1))


class Driver:
    """Stands in for the model: a fixed list of actions, each found on the page it is shown."""

    spent = 0.0

    def __init__(self, steps):
        self.steps, self.shown, self.told = list(steps), [], []

    def next(self, said, failed=False):
        self.shown.append(said)
        self.told.append((said.splitlines()[0], failed))
        if not failed:
            self.page = said  # after an action that was not done the page is as it was
        return self.steps.pop(0)(self.page) if self.steps else ("stop", {"why": "unclear", "note": "out of steps"})


def press(pattern):
    return lambda s: ("click", {"n": at(s, pattern)})


def fill(pattern, what):
    return lambda s: ("fill", {"n": at(s, pattern), "what": what})


TO_CHECKOUT = [press(r'button "Close"'), press(r'button "Add to cart"'), press(r'link "Check out"')]
ADDRESS = [
    fill(r'field "Email"', "ship.email"),
    press(r'tick "Email me with news'),
    fill(r'list "Country/Region"', "ship.country"),
    fill(r'field "First name"', "ship.first_name"),
    fill(r'field "Last name"', "ship.last_name"),
    fill(r'field "Address"', "ship.address1"),
    fill(r'field "Apartment', "ship.address2"),
    fill(r'field "City"', "ship.city"),
    fill(r'field "State or province"', "ship.province"),
    fill(r'field "Postal code"', "ship.postal_code"),
    fill(r'field "Phone"', "ship.phone"),
    press(r'choice "Standard'),
]
CARD = [fill(r'field "Card number"', "card.number"), fill(r'field "Expiration date', "card.expiry"), fill(r'field "Security code"', "card.cvc"), fill(r'field "Name on card"', "card.name")]
TOTAL = [lambda s: ("total", {"usd": 132.99, "delivery_usd": 18.0})]
PAY = [lambda s: ("pay_now", {"n": at(s, r'button "Pay now"')})]
DONE = [lambda s: ("done", {"order_number": "#IN-1042"})]


class AtTheShop:
    mode = "ok"

    def setUp(self):
        self.was = (config.DATA, config.BUYER, config.SHOPS, config.CARD_HOSTS, config.CARD_WAIT, config.BROWSER, config.BUY_MAX_USD, config.BUY_OVER, config.CARD_MARGIN)
        self.shop = Shop(self.mode)
        folder = Path(tempfile.mkdtemp())
        who = folder / "buyer.json"
        who.write_text(json.dumps(WHO))
        who.chmod(0o600)
        config.DATA, config.BUYER, config.SHOPS, config.CARD_HOSTS, config.CARD_WAIT, config.BROWSER = folder / "data", str(who), [self.shop.host], [self.shop.card_host], 0, BROWSER
        config.BUY_MAX_USD, config.BUY_OVER, config.CARD_MARGIN = 700.0, 0.25, 0.02
        self.sent = []

    def tearDown(self):
        self.shop.close()
        config.DATA, config.BUYER, config.SHOPS, config.CARD_HOSTS, config.CARD_WAIT, config.BROWSER, config.BUY_MAX_USD, config.BUY_OVER, config.CARD_MARGIN = self.was

    def send(self, usd, what, log=print):
        self.sent.append((usd, what))
        return {"sig": "5igOfThePayment", "sent": f"{usd:,.2f} USDC"}

    def buy(self, steps, dry=False, **more):
        self.driver = Driver(steps)
        return buy.order(self.shop.url, "Knee Drive K1", 114.99, key="Buy: Knee motor (2026-12-20T00:00:00Z)", brain=self.driver, send=self.send, dry=dry, log=lambda *a: None, **more)

    def seen(self):
        return "\n".join(self.driver.shown)


@unittest.skipUnless(BROWSER is not None, "needs Playwright and a Chromium")
class Buying(AtTheShop, unittest.TestCase):
    def test_it_orders_and_pays_and_whoever_drives_never_sees_the_address_or_the_card(self):
        got = self.buy(TO_CHECKOUT + ADDRESS + TOTAL + CARD + PAY + DONE)
        self.assertEqual((got["outcome"], got["order"], got["total"], got["delivery"], got["tx"]), ("ordered", "IN-1042", 132.99, 18.0, "5igOfThePayment"))
        self.assertEqual(self.sent, [(135.65, "Buy: Knee motor (2026-12-20T00:00:00Z)")])  # the total and two percent, once
        order, card = self.shop.orders[0], self.shop.cards[0]
        self.assertEqual((order["first"], order["last"], order["address1"], order["address2"], order["city"], order["province"], order["zip"], order["country"], order["phone"], order["email"]), ("Ada", "Lovelace", "12/3 Analytical Road", "Unit 7B", "Portsmouth", "Hampshire", "40110", "Freedonia", "+99 81 234 5678", "parts@robots.example"))
        self.assertEqual((order["ship"], "news" in order, order["basket"]), ("standard", False, [{"variant": "Standard", "qty": 1, "insurance": False}]))
        self.assertEqual(card, {"number": "4242 4242 4242 4242", "expiry": "07 / 31", "cvc": "314", "name": "Ada Lovelace"})
        seen = self.seen()
        for secret in PRIVATE:
            self.assertNotIn(secret, seen)
        for name in ("[ship.city]", "[ship.country]", "[ship.address1]", "[card.number]", "[card.cvc]", "[card.expiry]"):
            self.assertIn(name, seen)
        self.assertIn("Thank you, [ship.first_name]!", self.driver.shown[-1])  # the confirmation, with the address taken out of it
        self.assertFalse(any(failed for _, failed in self.driver.told))
        self.assertEqual(buy.tries()[0]["state"], "ordered")
        self.assertTrue((config.DATA / "orders" / f"{buy.tries()[0]['id']}.png").exists())
        with self.assertRaises(buy.Bad) as e:  # the same order is not placed a second time
            self.buy(TO_CHECKOUT)
        self.assertEqual(str(e.exception), "That order has been placed already.")
        for secret in PRIVATE:  # the trail that is kept names fields, never what went into them
            self.assertNotIn(secret, (config.DATA / "orders" / f"{buy.tries()[0]['id']}.txt").read_text())

    def test_the_card_goes_in_only_after_the_total_was_read_and_only_in_its_own_frame(self):
        wrong_place = [fill(r'field "Search"', "card.number"), fill(r'field "Company', "card.number")]
        got = self.buy(TO_CHECKOUT + [fill(r'field "Card number"', "card.number")] + ADDRESS + [lambda s: ("total", {"usd": 114.99})] + PAY + TOTAL + wrong_place + [lambda s: ("type", {"n": at(s, r'field "Card number"'), "text": "1234"})] + PAY)
        told = [first for first, failed in self.driver.told if failed]
        self.assertEqual(told, [
            "The card is filled in after the total has been read. Call total first.",
            "The page does not give that amount as its total in US dollars. Read the total again.",  # that was the subtotal
            "Call total first.",
            "That is not a field for the card.",
            "That is not a field for the card.",
            "That cannot be written into.",  # nothing is typed into the card's frame by hand
            "The card is not filled in yet.",
        ])
        self.assertEqual((got["outcome"], self.sent, self.shop.orders, self.shop.cards), ("unclear", [], [], []))
        self.assertNotIn("4242", self.seen())
        self.assertEqual(self.shop.orders, [])

    def test_a_button_that_pays_or_an_express_way_cannot_be_pressed_like_any_other(self):
        got = self.buy([press(r'button "Close"'), press(r'button "Buy with Shop Pay"'), press(r'button "Add to cart"'), press(r'button "PayPal Checkout"'), press(r'link "Check out"'), press(r'button "Pay now"'), press(r'link "Our partner site"')])
        told = [first for first, failed in self.driver.told if failed]
        self.assertEqual(told, ["That is an express way to pay. Check out as a guest and pay by card."] * 2 + ["That button pays. Use pay_now for it, after total."])
        self.assertEqual((got["outcome"], got["said"], self.sent), ("left_shop", "The shop sent the browser to another site.", []))

    def test_a_trial_reads_the_total_and_pays_nothing(self):
        got = self.buy(TO_CHECKOUT + ADDRESS + TOTAL + CARD + PAY, dry=True)
        self.assertEqual((got["outcome"], got["total"], self.sent, self.shop.orders, self.shop.cards), ("dry", 132.99, [], [], []))

    def test_a_shop_it_was_not_given_is_not_bought_from(self):
        config.SHOPS = []
        with self.assertRaises(buy.Bad) as e:
            self.buy(TO_CHECKOUT)
        self.assertIn("is not a shop Instar buys from by itself", str(e.exception))
        record = {"asks": [{"what": "Buy: Knee motor", "state": "ordered", "source_url": self.shop.url}]}  # a shop a part was already ordered from
        self.assertEqual(self.buy(TO_CHECKOUT + ADDRESS + TOTAL, dry=True, record=record)["outcome"], "dry")

    def test_a_buyer_file_others_can_read_is_not_used(self):
        Path(config.BUYER).chmod(0o644)
        with self.assertRaises(buy.Bad):
            self.buy(TO_CHECKOUT)


@unittest.skipUnless(BROWSER is not None, "needs Playwright and a Chromium")
class Declined(AtTheShop, unittest.TestCase):
    mode = "decline"

    def test_a_card_the_shop_does_not_take_is_not_tried_twice(self):
        got = self.buy(TO_CHECKOUT + ADDRESS + TOTAL + CARD + PAY + PAY + [press(r'link "Cart')] + [lambda s: ("stop", {"why": "card_declined", "note": "Your card was declined."})])
        self.assertIn("Your card was declined", self.seen())
        self.assertEqual([first for first, failed in self.driver.told if failed], ["The button has been pressed already.", "The order has been sent. Only look, then done or stop."])
        self.assertEqual((got["outcome"], got["tx"], len(self.sent), len(self.shop.orders)), ("card_declined", "5igOfThePayment", 1, 1))


@unittest.skipUnless(BROWSER is not None, "needs Playwright and a Chromium")
class NoAnswer(AtTheShop, unittest.TestCase):
    mode = "hang"

    def test_paying_with_no_confirmation_is_left_to_a_person_and_blocks_another_try(self):
        got = self.buy(TO_CHECKOUT + ADDRESS + TOTAL + CARD + PAY + DONE + [lambda s: ("done", {"order_number": "none"})] + [lambda s: ("stop", {"why": "unclear", "note": "it only says one moment"})])
        self.assertEqual([first for first, failed in self.driver.told if failed], ["That order number is not on the page.", "The page does not confirm an order."])
        self.assertEqual((got["outcome"], len(self.sent)), ("unsure", 1))
        with self.assertRaises(buy.Bad) as e:
            self.buy(TO_CHECKOUT)
        self.assertIn("A person looks first", str(e.exception))


@unittest.skipUnless(BROWSER is not None, "needs Playwright and a Chromium")
class TooDear(AtTheShop, unittest.TestCase):
    mode = "dear"

    def test_a_total_above_what_it_may_cost_ends_it_before_the_card(self):
        got = self.buy(TO_CHECKOUT + ADDRESS + [lambda s: ("total", {"usd": 194.99, "delivery_usd": 80.0})] + CARD + PAY)
        self.assertEqual((got["outcome"], self.sent, self.shop.cards, self.shop.orders), ("too_dear", [], [], []))


@unittest.skipUnless(BROWSER is not None, "needs Playwright and a Chromium")
class Euros(AtTheShop, unittest.TestCase):
    mode = "euro"

    def test_a_total_that_is_not_in_dollars_is_not_taken(self):
        got = self.buy(TO_CHECKOUT + ADDRESS + TOTAL + [lambda s: ("stop", {"why": "not_dollars", "note": "prices are in euros"})])
        self.assertEqual(self.driver.told[-1], ("The page does not give that amount as its total in US dollars. Read the total again.", True))
        self.assertEqual((got["outcome"], self.sent), ("not_dollars", []))


@unittest.skipUnless(BROWSER is not None, "needs Playwright and a Chromium")
class AsksIfHuman(AtTheShop, unittest.TestCase):
    mode = "human"

    def test_a_question_whether_a_person_is_there_ends_it(self):
        got = self.buy(TO_CHECKOUT + ADDRESS + TOTAL + CARD + PAY)
        self.assertEqual((got["outcome"], got["said"], self.sent, self.shop.orders), ("asks_if_human", "The shop asked whoever is buying to prove they are a person. That is left to a person.", [], []))
        self.assertEqual(len(self.driver.shown), 3)  # it never got to fill anything in


class TheMindBuys(unittest.TestCase):
    """The mind's own tool, with the browser left out."""

    PAGE = "https://www.motorshop.example/products/knee"

    def setUp(self):
        self.was = (config.DATA, config.SHOPS, config.BUY_MAX_USD, config.BUY_OVER, config.CARD_MARGIN, buy.order)
        config.DATA, config.SHOPS, config.BUY_MAX_USD, config.BUY_OVER, config.CARD_MARGIN = Path(tempfile.mkdtemp()), ["motorshop.example"], 700.0, 0.25, 0.02
        self.asked, self.ends = [], {"outcome": "ordered", "said": "Ordered.", "total": 132.99, "delivery": 18.0, "order": "IN-1042", "tx": "5igOfThePayment", "sent": "135.65 USDC", "spent": 0.21, "why": ""}
        buy.order = lambda *a, **k: (self.asked.append((a, k)), dict(self.ends))[1]
        self.r = mind.blank()
        self.round = mind.Round(self.r, {"body_usd": 300.0, "sol_usd": 60.0, "next": None})
        self.round.seen = {mind.page(self.PAGE), ("unknownshop.example", "/p/1")}

    def tearDown(self):
        config.DATA, config.SHOPS, config.BUY_MAX_USD, config.BUY_OVER, config.CARD_MARGIN, buy.order = self.was

    def run_buy(self, **given):
        given = {"name": "Knee Drive K1", "source_url": self.PAGE, "unit_price_usd": 114.99, "why": "The first joint to test."} | given
        return self.round.run(type("Call", (), {"name": "buy", "input": given})())

    def test_an_order_it_placed_itself_is_on_its_record_with_what_was_paid(self):
        said, failed = self.run_buy()
        self.assertEqual((said, failed), ("Ordered. 1 × Knee Drive K1 at motorshop.example, $132.99 with delivery, order IN-1042. 135.65 USDC went from the wallet to the card for it.", False))
        ask = self.r["asks"][0]
        self.assertEqual((ask["what"], ask["state"], ask["price_usd"], ask["tx"], ask["by"], ask["kind"]), ("Buy: Knee Drive K1", "ordered", 132.99, "5igOfThePayment", "instar", "purchase"))
        self.assertEqual(ask["result"], "Bought by Instar itself: 1 × Knee Drive K1 at motorshop.example, $132.99 with delivery, order IN-1042. 135.65 USDC went from the wallet to the card for it.")
        (url, name, unit, quantity, option), more = self.asked[0]
        self.assertEqual((url, name, unit, quantity, option, more["key"]), (self.PAGE, "Knee Drive K1", 114.99, 1, "", f"Buy: Knee Drive K1 ({ask['at']})"))
        self.assertEqual(self.round.extra, 0.21)  # what driving the browser cost counts as thinking
        said, failed = self.run_buy()
        self.assertEqual((said, failed, len(self.asked)), ("You ordered exactly that today. If you need more of it, give the next one a name of its own.", True, 1))

    def test_what_it_asked_lamport_for_and_then_buys_itself_keeps_one_line(self):
        self.r["asks"] = [{"kind": "purchase", "part": "Knee Drive K1", "what": "Buy: Knee Drive K1", "at": "2026-12-19T10:00:00Z", "state": "asked", "why": "earlier"}]
        self.run_buy()
        self.assertEqual([(a["what"], a["state"], a["at"]) for a in self.r["asks"]], [("Buy: Knee Drive K1", "ordered", "2026-12-19T10:00:00Z")])

    def test_an_order_that_did_not_go_through_says_what_became_of_the_money(self):
        self.ends.update(outcome="asks_if_human", said=buy.STOPS["asks_if_human"], total=None, order="", tx="", sent="")
        said, failed = self.run_buy()
        self.assertEqual(said, "Not ordered. The shop asked whoever is buying to prove they are a person. That is left to a person. Nothing was paid.")
        self.assertEqual((self.r["asks"][0]["state"], self.r["asks"][0]["result"]), ("asked", said))
        self.ends.update(outcome="card_declined", said=buy.STOPS["card_declined"], tx="5igOfThePayment", sent="135.65 USDC")
        said, failed = self.run_buy()
        self.assertEqual(said, "Not ordered. The shop did not take the card. What was sent for it is on the card and counts when it is tried again.")
        self.assertEqual(([a["state"] for a in self.r["asks"]], self.r["asks"][0]["tx"]), (["funded"], "5igOfThePayment"))  # the same line, now with the payment on it
        self.assertEqual(len({k["key"] for a, k in self.asked}), 1)  # and the same payment is counted on the next try

    def test_what_it_will_not_buy(self):
        for given, why in (
            ({"source_url": "https://www.motorshop.example/products/hip"}, "You have not opened"),
            ({"source_url": "https://unknownshop.example/p/1"}, "You do not buy from unknownshop.example by yourself. Ask Lamport for it."),
            ({"unit_price_usd": 690.0}, "One order may cost $700 at most."),
            ({"unit_price_usd": 114.99, "quantity": 3}, "Your share of the wallet is $300.00. This needs $431.21 with room for delivery."),
            ({"quantity": 0}, "quantity must be a number from 1 to 8"),
        ):
            said, failed = self.run_buy(**given)
            self.assertTrue(failed and why in said, (given, said))
        self.assertEqual((self.asked, self.r["asks"]), ([], []))

    def test_it_is_told_where_it_can_buy_only_while_it_can(self):
        snap = {"sol": 6.0, "usdc": 0.0, "sol_usd": 60.0, "body_sol": 5.0, "body_usd": 300.0, "owed_sol": 1.0, "rewards_sol": 6.0, "token": "", "next": None}
        self.assertIn("BUYING. You can buy by yourself at: motorshop.example. One order may cost $700 with delivery, one day $1,500, and $0.00 has been paid today.", mind.brief(self.r, snap, [], can={"buy"}))
        self.assertNotIn("BUYING.", mind.brief(self.r, snap, []))


class Words(unittest.TestCase):
    def test_private_values_are_taken_out_however_a_page_sets_them_out(self):
        scrub = buy.scrubber({"ship.first_name": "Ada", "ship.last_name": "Lovelace", "ship.address1": "12/3 Analytical Road", "ship.city": "Portsmouth", "ship.postal_code": "40110", "ship.country": "Freedonia", "ship.phone": "+99 81 234 5678", "card.number": "4242424242424242"})
        got = scrub("Ship to ADA LOVELACE, 12/3 Analytical Rd, portsmouth 40110, Freedonia. Tel 081-234-5678 or +99 (81) 234-5678. Visa ending 4242 (4242-4242-4242-4242). Total $4242.00. Adapter for the road, 12 left. A dab of ada.")
        self.assertEqual(got, "Ship to [ship.first_name] [ship.last_name], [ship.address1] [ship.address1] Rd, [ship.city] [ship.postal_code], [ship.country]. Tel [ship.phone] or [ship.phone]. Visa ending [card.number] ([card.number]). Total $4242.00. Adapter for the road, 12 left. A dab of ada.")

    def test_a_total_is_the_highest_amount_the_page_calls_a_total_in_dollars(self):
        for text, usd, there in (
            ("Total USD $1,234.50", 1234.5, True),
            ("Total\nUSD\n$1234.50", 1234.5, True),
            ("Order total: 114.99 USD", 114.99, True),
            ("Total $120", 120.0, True),
            ("Total €114.99", 114.99, False),
            ("Total $114.995", 114.99, False),
            ("Total $1,114.99", 114.99, False),
            ("Subtotal $114.99\nShipping $18.00\nTotal $132.99", 114.99, False),  # the subtotal is not the total
            ("Subtotal $114.99\nShipping $18.00\nTotal $132.99", 132.99, True),
            ("Estimated total $132.99\nTotal with duties $161.20", 132.99, False),  # the lower of two totals is not it
            ("Sub-total $90.00 Shipping $18.00", 90.0, False),
            ("Price $114.99", 114.99, False),
        ):
            self.assertEqual(buy.shows(text, usd), there, text)

    def test_the_driver_is_offered_names_and_never_values(self):
        names = next(t for t in buy.tools() if t["name"] == "fill")["input_schema"]["properties"]["what"]["enum"]
        self.assertIn("card.number", names)
        self.assertIn("ship.address1", names)
        with self.assertRaises(mind.Refused):
            mind.valid(next(t for t in buy.tools() if t["name"] == "fill")["input_schema"], {"n": 3, "what": "4242424242424242"})


if __name__ == "__main__":
    unittest.main()
