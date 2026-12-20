import base64
import json
import os
import struct
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("INSTAR_DATA", tempfile.mkdtemp())
from instar import config, pay, wallet  # noqa: E402

try:
    from solders.hash import Hash
    from solders.keypair import Keypair
    from solders.pubkey import Pubkey
    from solders.transaction import Transaction
except ImportError:
    Keypair = None

TOKEN = "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
MINT = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"


@unittest.skipUnless(Keypair, "needs solders")
class Paying(unittest.TestCase):
    def setUp(self):
        self.was = (config.DATA, config.WALLET, config.KEYPAIR, config.CARD, config.PAY_IN, config.PAY_SPREAD, config.USDC_MINT, config.BUY_MAX_USD, config.BUY_DAILY_USD, wallet.rpc, wallet.sol_usd, pay.WAIT, pay.EARLIER, os.environ.get("INSTAR_PAYEES"))
        folder = Path(tempfile.mkdtemp())
        self.key, self.card, self.other = Keypair(), Keypair().pubkey(), Keypair().pubkey()
        self.keyfile = folder / "wallet.json"
        self.keyfile.write_text(json.dumps(list(bytes(self.key))))
        self.keyfile.chmod(0o600)
        os.environ["INSTAR_PAYEES"] = f"Card={self.card},Someone={self.other}"
        config.DATA, config.WALLET, config.KEYPAIR, config.CARD, config.PAY_IN, config.PAY_SPREAD, config.USDC_MINT = folder / "data", str(self.key.pubkey()), str(self.keyfile), "Card", "usdc", 0.02, MINT
        config.BUY_MAX_USD, config.BUY_DAILY_USD, pay.WAIT, pay.EARLIER = 700.0, 1500.0, 0, 0
        self.sent, self.usdc, self.lamports, self.height, self.status, self.card_has_account = [], 1000.0, 5_000_000_000, 100, {"confirmationStatus": "confirmed", "err": None}, True
        wallet.rpc, wallet.sol_usd = self.chain, lambda: 60.0

    def tearDown(self):
        config.DATA, config.WALLET, config.KEYPAIR, config.CARD, config.PAY_IN, config.PAY_SPREAD, config.USDC_MINT, config.BUY_MAX_USD, config.BUY_DAILY_USD, wallet.rpc, wallet.sol_usd, pay.WAIT, pay.EARLIER, payees = self.was
        os.environ.pop("INSTAR_PAYEES") if payees is None else os.environ.__setitem__("INSTAR_PAYEES", payees)

    def account_of(self, owner):
        return str(Pubkey.find_program_address([bytes(owner), bytes(Pubkey.from_string(TOKEN)), bytes(Pubkey.from_string(MINT))], Pubkey.from_string(pay.ASSOCIATED))[0])

    def chain(self, method, params, tries=4):
        """A stub RPC: it answers what the wallet asks and keeps what it is sent."""
        if method == "getAccountInfo":
            if params[0] == MINT:
                return {"value": {"owner": TOKEN, "data": [base64.b64encode(bytes(44) + bytes([6]) + bytes(37)).decode(), "base64"]}}
            there = params[0] == self.account_of(self.key.pubkey()) or (params[0] == self.account_of(self.card) and self.card_has_account)
            return {"value": {"owner": TOKEN, "data": ["", "base64"]} if there else None}
        if method == "getTokenAccountBalance":
            return {"value": {"amount": str(round(self.usdc * 1e6))}}
        if method == "getBalance":
            return {"value": self.lamports}
        if method == "getLatestBlockhash":
            return {"value": {"blockhash": str(Hash.new_unique()), "lastValidBlockHeight": 250}}
        if method == "sendTransaction":
            self.sent.append(Transaction.from_bytes(base64.b64decode(params[0])))
            return str(self.sent[-1].signatures[0])
        if method == "getSignatureStatuses":
            return {"value": [self.status]}
        if method == "getBlockHeight":
            return self.height
        raise AssertionError(method)

    def moved(self, tx):
        """What a transaction that was sent does: every instruction as (program, accounts, data)."""
        keys = [str(k) for k in tx.message.account_keys]
        return [(keys[i.program_id_index], [keys[a] for a in i.accounts], bytes(i.data)) for i in tx.message.instructions]

    def test_dollars_go_to_the_card_and_nowhere_else(self):
        got = pay.send(120.86, "Buy: Power board", log=lambda *a: None)
        tx = self.sent[0]
        self.assertTrue(tx.signatures[0].verify(self.key.pubkey(), bytes(tx.message)))
        budget, tip, move = self.moved(tx)
        self.assertEqual((budget[0], tip[0]), (pay.BUDGET, pay.BUDGET))
        self.assertEqual(move, (TOKEN, [self.account_of(self.key.pubkey()), MINT, self.account_of(self.card), str(self.key.pubkey())], bytes([12]) + struct.pack("<Q", 120_860_000) + bytes([6])))
        self.assertEqual(len(tx.message.instructions), 3)
        self.assertEqual((got["state"], got["sent"], got["to"], got["sig"]), ("paid", "120.86 USDC", str(self.card), str(tx.signatures[0])))
        self.assertEqual((pay.paid("Buy: Power board"), pay.today()), (120.86, 120.86))

    def test_asking_twice_pays_once_and_a_higher_total_pays_only_the_rest(self):
        first = pay.send(120.86, "Buy: Power board", log=lambda *a: None)
        again = pay.send(120.86, "Buy: Power board", log=lambda *a: None)
        self.assertEqual((again["sig"], len(self.sent)), (first["sig"], 1))
        pay.send(150.0, "Buy: Power board", log=lambda *a: None)
        self.assertEqual(self.moved(self.sent[1])[2][2], bytes([12]) + struct.pack("<Q", 29_140_000) + bytes([6]))
        self.assertEqual((pay.paid("Buy: Power board"), len(self.sent)), (150.0, 2))

    def test_it_pays_no_more_than_one_order_or_one_day_allows(self):
        with self.assertRaises(pay.Bad) as e:
            pay.send(700.01, "Buy: Too much", log=lambda *a: None)
        self.assertEqual(str(e.exception), "One payment may be at most $700.00.")
        self.usdc = 5000.0
        for what in ("Buy: A", "Buy: B"):
            pay.send(600.0, what, log=lambda *a: None)
        with self.assertRaises(pay.Bad) as e:
            pay.send(600.0, "Buy: C", log=lambda *a: None)
        self.assertEqual(str(e.exception), "$1,200.00 has been paid today and the limit for a day is $1,500.00.")
        self.assertEqual(len(self.sent), 2)

    def test_it_does_not_send_what_the_wallet_does_not_hold(self):
        self.usdc = 80.0
        with self.assertRaises(pay.Bad) as e:
            pay.send(120.86, "Buy: Power board", log=lambda *a: None)
        self.assertEqual(str(e.exception), "The wallet holds 80.00 USDC and this needs 120.86. SOL has to be turned into USDC first.")
        self.assertEqual((self.sent, pay._book()), ([], []))

    def test_a_key_that_is_not_the_wallets_signs_nothing(self):
        self.keyfile.write_text(json.dumps(list(bytes(Keypair()))))
        with self.assertRaises(pay.Bad) as e:
            pay.send(20.0, "Buy: Cable", log=lambda *a: None)
        self.assertEqual(str(e.exception), "The key file is not the key of Instar's wallet.")
        self.keyfile.write_text(json.dumps(list(bytes(self.key))))
        self.keyfile.chmod(0o644)
        with self.assertRaises(pay.Bad) as e:
            pay.send(20.0, "Buy: Cable", log=lambda *a: None)
        self.assertIn("can be read by other users", str(e.exception))
        self.assertEqual(self.sent, [])

    def test_only_the_card_can_be_paid(self):
        config.CARD = "Nobody"
        self.assertFalse(pay.ready())
        with self.assertRaises(pay.Bad):
            pay.send(20.0, "Buy: Cable", log=lambda *a: None)
        config.CARD, self.card_has_account = "Card", False
        with self.assertRaises(pay.Bad) as e:
            pay.send(20.0, "Buy: Cable", log=lambda *a: None)
        self.assertEqual(str(e.exception), "The card's address has no dollar account on the chain, so nothing was sent.")
        self.assertEqual(self.sent, [])
        self.assertNotIn("to", pay.send.__code__.co_varnames[: pay.send.__code__.co_argcount])  # there is no way to name another receiver

    def test_a_payment_the_chain_never_took_is_written_off_and_can_be_made_again(self):
        self.status, self.height = None, 300  # never seen, and its time is over
        with self.assertRaises(pay.Bad) as e:
            pay.send(50.0, "Buy: Resistor", log=lambda *a: None)
        self.assertEqual(str(e.exception), "The payment did not go through. Nothing left the wallet.")
        self.assertEqual((pay._book()[0]["state"], pay.paid("Buy: Resistor"), pay.today()), ("lost", 0, 0))
        self.status = {"confirmationStatus": "finalized", "err": None}
        self.assertEqual(pay.send(50.0, "Buy: Resistor", log=lambda *a: None)["state"], "paid")

    def test_while_a_payment_is_on_its_way_nothing_else_is_sent(self):
        self.status = None  # sent, not yet seen, still in time
        with self.assertRaises(pay.Bad) as e:
            pay.send(50.0, "Buy: Resistor", log=lambda *a: None)
        self.assertIn("has not confirmed it yet", str(e.exception))
        with self.assertRaises(pay.Bad) as e:
            pay.send(50.0, "Buy: Resistor", log=lambda *a: None)
        self.assertEqual(str(e.exception), "An earlier payment is still on its way. Nothing new is sent until it has arrived or failed.")
        self.assertEqual(len(self.sent), 1)
        self.status = {"confirmationStatus": "confirmed", "err": None}  # it arrived after all
        self.assertEqual((pay.send(50.0, "Buy: Resistor", log=lambda *a: None)["state"], len(self.sent)), ("paid", 1))

    def test_a_payment_that_failed_on_the_chain_is_not_counted(self):
        self.status = {"confirmationStatus": "confirmed", "err": {"InstructionError": [2, "Custom"]}}
        with self.assertRaises(pay.Bad):
            pay.send(50.0, "Buy: Resistor", log=lambda *a: None)
        self.assertEqual((pay._book()[0]["state"], pay.today()), ("failed", 0))

    def test_a_card_topped_up_in_sol_gets_the_dollars_worth_and_the_spread(self):
        config.PAY_IN = "sol"
        got = pay.send(60.0, "Buy: Resistor", log=lambda *a: None)
        budget, tip, move = self.moved(self.sent[0])
        self.assertEqual(move, (pay.SYSTEM, [str(self.key.pubkey()), str(self.card)], struct.pack("<IQ", 2, 1_020_000_000)))  # one SOL at $60, and two percent
        self.assertEqual(got["sent"], "1.0200 SOL")
        self.lamports = 1_030_000_000  # that would leave less than the fees need
        with self.assertRaises(pay.Bad):
            pay.send(60.0, "Buy: Another", log=lambda *a: None)


if __name__ == "__main__":
    unittest.main()
