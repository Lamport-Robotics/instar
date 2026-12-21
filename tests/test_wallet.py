import unittest
from datetime import date

from instar import config, wallet

ME = "HtZJ8d8YsAL4k1twhYHnvspSjt6KELTPN9zaC94pXBTE"
SHOP = "ShopShopShopShopShopShopShopShopShopShopShop"
TOKEN = "TokenTokenTokenTokenTokenTokenTokenTokenToken"
LAMPORT = "LampLampLampLampLampLampLampLampLampLampLamp"
PUMP = "pAMMBay6oceH9fJKBRHGP5D4bD4sWpmSwMn52FMfXEA"


def tx(keys, pre, post, tokens=(), err=None, at=1797638400):
    def side(i):
        return [{"owner": o, "mint": m, "uiTokenAmount": {"uiAmountString": str(a[i])}} for o, m, a in tokens]

    return {
        "blockTime": at,
        "transaction": {"message": {"accountKeys": [{"pubkey": k} for k in keys]}},
        "meta": {"err": err, "preBalances": pre, "postBalances": post, "preTokenBalances": side(0), "postTokenBalances": side(1)},
    }


class Read(unittest.TestCase):
    def line(self, t, **kw):
        return wallet.read(t, "sig", ME, **kw)

    def test_reward(self):
        row = self.line(tx([ME, PUMP], [1_000_000_000, 0], [1_065_000_000, 0]))
        self.assertEqual((row["dir"], row["sol"], row["what"]), ("in", 0.065, wallet.REWARD))

    def test_plain_deposit(self):
        self.assertEqual(self.line(tx([ME, SHOP], [0, 9_000_000_000], [1_000_000_000, 8_000_000_000]))["what"], "Deposit")

    def test_selling_tokens_is_not_a_reward(self):
        row = self.line(tx([ME, PUMP], [0, 0], [500_000_000, 0], [(ME, TOKEN, (1000, 0))]), mint=TOKEN)
        self.assertEqual(row["what"], "Sold tokens")

    def test_opening_the_token(self):
        t = tx([ME, TOKEN, PUMP], [2_000_000_000, 0, 0], [1_121_000_000, 0, 0], [(ME, TOKEN, (0, 30_000_000))])
        t["transaction"]["message"]["accountKeys"][1]["signer"] = True
        self.assertEqual(self.line(t, mint=TOKEN)["what"], wallet.OPENED)

    def test_buying_its_token_later_is_a_plain_buy(self):
        t = tx([ME, TOKEN, PUMP], [2_000_000_000, 0, 0], [1_500_000_000, 0, 0], [(ME, TOKEN, (0, 1000))])
        self.assertEqual(self.line(t, mint=TOKEN)["what"], "Bought its own token")

    def test_locking_its_tokens(self):
        t = tx([ME, wallet.STREAMFLOW], [1_000_000_000, 0], [785_000_000, 0], [(ME, TOKEN, (30_000_000, 0))])
        self.assertEqual(self.line(t, mint=TOKEN)["what"], wallet.LOCKED)

    def test_dollars_to_the_card(self):
        t = tx([ME, SHOP], [1_000_000_000, 0], [999_920_000, 0], [(ME, wallet.USDC, (323.78, 0.78)), (SHOP, wallet.USDC, (0, 323))])
        row = self.line(t, payees={"Card top-up": SHOP})
        self.assertEqual((row["dir"], row["what"]), ("out", "Paid: Card top-up, 323 USDC"))
        self.assertIsNone(self.line(tx([ME, SHOP], [1_000_000_000, 0], [999_995_000, 0], [(ME, wallet.USDC, (5, 0)), (SHOP, wallet.USDC, (0, 5))])))

    def test_swapping_sol_for_dollars(self):
        t = tx([ME, PUMP], [9_000_000_000, 0], [3_600_000_000, 0], [(ME, wallet.USDC, (0, 322.78))])
        self.assertEqual(self.line(t)["what"], "Swapped SOL for 323 USDC")

    def test_buyback(self):
        row = self.line(tx([ME, PUMP], [1_000_000_000, 0], [987_000_000, 0], [(ME, LAMPORT, (0, 5000))]), lamport_mint=LAMPORT)
        self.assertEqual((row["dir"], row["sol"], row["what"]), ("out", 0.013, wallet.BUYBACK))

    def test_payment_to_a_listed_address(self):
        row = self.line(tx([ME, SHOP], [3_000_000_000, 0], [1_100_000_000, 1_900_000_000]), payees={"Parts": SHOP})
        self.assertEqual(row["what"], "Paid: Parts")

    def test_payment_to_an_unlisted_address_is_not_named(self):
        self.assertEqual(self.line(tx([ME, SHOP], [3_000_000_000, 0], [1_100_000_000, 1_900_000_000]))["what"], "Other")

    def test_failed_and_fee_only_are_left_out(self):
        self.assertIsNone(self.line(tx([ME], [1_000_000_000], [900_000_000], err={"x": 1})))
        self.assertIsNone(self.line(tx([ME], [1_000_000_000], [999_995_000])))

    def test_someone_elses_transaction(self):
        self.assertIsNone(self.line(tx([SHOP], [1], [2])))


class View(unittest.TestCase):
    def test_a_fifth_of_what_arrived_waits_for_the_buyback(self):
        rows = [
            {"at": "2026-12-20T10:00:00Z", "dir": "in", "sol": 1.0, "what": wallet.REWARD, "tx": "a"},
            {"at": "2026-12-20T11:00:00Z", "dir": "out", "sol": 0.05, "what": wallet.BUYBACK, "tx": "b"},
        ]
        wish = [{"part": "First knee motor", "price_usd": 30.0, "price_sol": 0.5, "status": "saving"}]
        v = wallet.view(ME, rows, 0.95, 0.0, 60.0, None, wish, today=date(2026, 12, 20))
        self.assertAlmostEqual(v["buyback_owed_sol"], 0.15)
        self.assertAlmostEqual(v["body_sol"], 0.80)
        self.assertAlmostEqual(v["body_usd"], 48.0)
        self.assertEqual(v["next"]["have_usd"], 30.0)  # never more than the part costs
        self.assertEqual(v["rewards_sol"], 1.0)
        self.assertEqual(len(v["days"]), 7)
        self.assertEqual(v["days"][-1], {"day": "2026-12-20", "rewards_sol": 1.0})
        self.assertEqual(config.SPLIT, {"body": 80, "buyback": 20})

    def test_dollars_it_holds_are_its_own(self):
        rows = [{"at": "2026-12-20T10:00:00Z", "dir": "in", "sol": 10.0, "what": wallet.REWARD, "tx": "a"}]
        wish = [{"part": "Legs", "price_usd": 2000.0, "price_sol": 20.0, "status": "saving"}]
        v = wallet.view(ME, rows, 5.0, 400.0, 100.0, None, wish, today=date(2026, 12, 20))
        self.assertEqual((v["sol"], v["usdc"]), (5.0, 400.0))
        self.assertAlmostEqual(v["buyback_owed_sol"], 2.0)
        self.assertAlmostEqual(v["body_usd"], 700.0)  # 400 USDC and 3 SOL at 100
        self.assertEqual(v["next"]["have_usd"], 700.0)

    def test_what_is_owed_comes_out_of_the_dollars_once_the_sol_is_swapped(self):
        rows = [{"at": "2026-12-20T10:00:00Z", "dir": "in", "sol": 10.0, "what": wallet.REWARD, "tx": "a"}]
        v = wallet.view(ME, rows, 0.5, 950.0, 100.0, None, [], today=date(2026, 12, 20))
        self.assertEqual(v["body_sol"], 0.0)
        self.assertAlmostEqual(v["body_usd"], 800.0)  # 950 USDC less the 1.5 SOL still owed

    def test_without_a_price_for_sol_nothing_is_counted_in_dollars(self):
        v = wallet.view(ME, [], 1.0, 50.0, None, None, [])
        self.assertEqual((v["sol"], v["usdc"], v["body_usd"]), (1.0, 50.0, None))

    def test_dollars_paid_out_are_added_up(self):
        rows = [
            {"at": "2026-12-20T10:00:00Z", "dir": "out", "sol": 0.00008, "what": "Paid: Card top-up, 2,293 USDC", "tx": "a"},
            {"at": "2026-12-20T09:00:00Z", "dir": "out", "sol": 23.0, "what": "Swapped SOL for 1,355 USDC", "tx": "b"},
            {"at": "2026-12-19T09:00:00Z", "dir": "out", "sol": 0.00008, "what": "Paid: Card top-up, 121 USDC", "tx": "c"},
            {"at": "2026-12-19T08:00:00Z", "dir": "in", "sol": 5.0, "what": wallet.REWARD, "tx": "d"},
        ]
        v = wallet.view(ME, rows, 1.0, 0.0, 60.0, None, [], today=date(2026, 12, 20))
        self.assertEqual((v["paid_usd"], v["payments"]), (2414.0, 2))
        self.assertEqual(wallet.sent_on([]), (0, 0))

    def test_an_empty_wallet(self):
        v = wallet.view(ME, [], 0.0, 0.0, 60.0, None, [])
        self.assertEqual((v["body_sol"], v["body_usd"], v["buyback_owed_sol"], v["next"]), (0.0, 0.0, 0.0, None))


class Dollars(unittest.TestCase):
    def test_usdc_is_summed_over_its_accounts(self):
        def account(amount):
            return {"account": {"data": {"parsed": {"info": {"tokenAmount": {"uiAmountString": amount}}}}}}

        real, asked = wallet.rpc, []
        wallet.rpc = lambda method, params: asked.append((method, params)) or {"value": [account("1032.332622"), account("0.5")]}
        try:
            self.assertAlmostEqual(wallet.usdc(ME), 1032.832622)
            wallet.rpc = lambda method, params: {"value": []}
            self.assertEqual(wallet.usdc(ME), 0)
        finally:
            wallet.rpc = real
        self.assertEqual((asked[0][0], asked[0][1][0], asked[0][1][1]), ("getTokenAccountsByOwner", ME, {"mint": wallet.USDC}))



class Sync(unittest.TestCase):
    def setUp(self):
        self.kept = {}
        self.real = wallet.rpc, wallet.store.load, wallet.store.save, wallet.time.sleep
        wallet.store.load = lambda name, default=None: self.kept.get(name, default)
        wallet.store.save = lambda name, value: self.kept.__setitem__(name, value)
        wallet.time.sleep = lambda s: None

    def tearDown(self):
        wallet.rpc, wallet.store.load, wallet.store.save, wallet.time.sleep = self.real

    def test_one_unreadable_transaction_does_not_stop_the_ledger_for_good(self):
        good = tx([ME, SHOP], [0, 9_000_000_000], [1_000_000_000, 8_000_000_000])

        def rpc(method, params, tries=4):
            if method == "getSignaturesForAddress":
                return [] if params[1].get("until") == "new" else [{"signature": "new"}, {"signature": "bad"}]
            if params[0] == "bad":
                raise wallet.ReadError("getTransaction: ReadError")
            return good

        wallet.rpc = rpc
        for _ in range(wallet.GIVE_UP - 1):
            with self.assertRaises(wallet.ReadError):
                wallet.sync(ME)
        rows = wallet.sync(ME)
        self.assertEqual([r["what"] for r in rows], ["Deposit"])
        self.assertEqual(self.kept["ledger"]["last"], "new")

if __name__ == "__main__":
    unittest.main()
