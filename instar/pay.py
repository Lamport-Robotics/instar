"""Paying for its own parts. The wallet signs one kind of transaction: dollars or SOL from Instar's wallet to the
one address its card is topped up at. Nothing here can send anything anywhere else, and what it may send in one
payment and in one day is capped. Off until INSTAR_KEYPAIR and INSTAR_CARD are set."""
import base64
import json
import struct
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from . import config, store, wallet

SYSTEM = "11111111111111111111111111111111"
ASSOCIATED = "ATokenGPvbdGVxr1b2hvZbsiqW5xWH25efTNsLJA8knL"
BUDGET = "ComputeBudget111111111111111111111111111111"
TOKEN_PROGRAMS = {"TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA", "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"}
UNITS = 60_000  # compute a transfer may use
TIP = 20_000  # micro-lamports per unit of compute, so a busy network still takes it
KEEP_SOL = 0.02  # always left in the wallet for network fees
SETTLED = 0.5  # dollars: a payment this close to what was asked counts as made
KEPT = 300
WAIT = 75  # seconds a payment is watched for after it is sent
EARLIER = 90  # seconds an earlier payment that is still open is watched for before a new one is refused


class Bad(Exception):
    """A payment that was not made, and why."""


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def card():
    """The one address that can be paid, or None."""
    return config.payees().get(config.CARD) if config.CARD else None


def ready():
    return bool(config.WALLET and config.KEYPAIR and Path(config.KEYPAIR).is_file() and card() and config.PAY_IN in ("usdc", "sol"))


def _key():
    from solders.keypair import Keypair

    try:
        if Path(config.KEYPAIR).stat().st_mode & 0o077:
            raise Bad("The wallet's key file can be read by other users of this machine. Make it readable by its owner only.")
        kp = Keypair.from_bytes(bytes(json.loads(Path(config.KEYPAIR).read_text())))
    except (OSError, ValueError, TypeError):
        raise Bad("The wallet's key file could not be read.") from None
    if str(kp.pubkey()) != config.WALLET:
        raise Bad("The key file is not the key of Instar's wallet.")
    return kp


def _rpc(method, params):
    try:
        return wallet.rpc(method, params)
    except wallet.ReadError as e:
        raise Bad(f"The chain could not be reached ({e}).") from None


def _account(address):
    return _rpc("getAccountInfo", [address, {"encoding": "base64", "commitment": "confirmed"}])["value"]


def _ata(owner, mint, program):
    from solders.pubkey import Pubkey

    found, _ = Pubkey.find_program_address([bytes(Pubkey.from_string(owner)), bytes(Pubkey.from_string(program)), bytes(Pubkey.from_string(mint))], Pubkey.from_string(ASSOCIATED))
    return str(found)


def _ix(program, accounts, data):
    """accounts: (address, signs, is written to)."""
    from solders.instruction import AccountMeta, Instruction
    from solders.pubkey import Pubkey

    return Instruction(Pubkey.from_string(program), data, [AccountMeta(Pubkey.from_string(a), s, w) for a, s, w in accounts])


def dollars(usd):
    """The transfer of this many dollars of USDC from the wallet to the card: (instructions, units sent, what is shown)."""
    mint = _account(config.USDC_MINT)
    if not mint or mint["owner"] not in TOKEN_PROGRAMS:
        raise Bad("The dollar token could not be read from the chain.")
    program = mint["owner"]
    decimals = base64.b64decode(mint["data"][0])[44]  # a mint keeps its decimals in byte 44
    units = round(usd * 10**decimals)
    source, dest = _ata(config.WALLET, config.USDC_MINT, program), _ata(card(), config.USDC_MINT, program)
    there = _account(dest)
    if not there or there["owner"] != program:
        raise Bad("The card's address has no dollar account on the chain, so nothing was sent.")
    mine = _account(source)
    have = int(_rpc("getTokenAccountBalance", [source, {"commitment": "confirmed"}])["value"]["amount"]) if mine else 0
    if have < units:
        raise Bad(f"The wallet holds {have / 10**decimals:,.2f} USDC and this needs {usd:,.2f}. SOL has to be turned into USDC first.")
    data = bytes([12]) + struct.pack("<Q", units) + bytes([decimals])  # TransferChecked
    return [_ix(program, [(source, False, True), (config.USDC_MINT, False, False), (dest, False, True), (config.WALLET, True, False)], data)], units, f"{units / 10**decimals:,.2f} USDC"


def sol(usd):
    """The transfer of this many dollars' worth of SOL, at the price of this minute plus the card's spread."""
    rate = wallet.sol_usd()
    if not rate:
        raise Bad("The dollar price of SOL could not be read, so nothing was sent.")
    lamports = round(usd / rate * (1 + config.PAY_SPREAD) * wallet.LAMPORTS)
    have = _rpc("getBalance", [config.WALLET, {"commitment": "confirmed"}])["value"]
    if have - lamports < KEEP_SOL * wallet.LAMPORTS:
        raise Bad(f"The wallet holds {have / wallet.LAMPORTS:.4f} SOL and this needs {lamports / wallet.LAMPORTS:.4f}.")
    data = struct.pack("<IQ", 2, lamports)  # system program, transfer
    return [_ix(SYSTEM, [(config.WALLET, True, True), (card(), False, True)], data)], lamports, f"{lamports / wallet.LAMPORTS:.4f} SOL"


def _book():
    return store.load("pay", {}).get("payments", [])


def _keep(entry):
    with store.held("pay", {}) as held:
        rows = held.setdefault("payments", [])
        for i, row in enumerate(rows):
            if row["sig"] == entry["sig"]:
                rows[i] = entry
                break
        else:
            rows.insert(0, entry)
        del rows[KEPT:]


def _status(entry):
    """Where a payment that was sent stands on the chain: paid, failed, lost, or still sending."""
    got = _rpc("getSignatureStatuses", [[entry["sig"]], {"searchTransactionHistory": True}])["value"][0]
    if got and got.get("err"):
        return "failed"
    if got and got.get("confirmationStatus") in ("confirmed", "finalized"):
        return "paid"
    if not got and _rpc("getBlockHeight", [{"commitment": "confirmed"}]) > entry["until"]:
        return "lost"  # its blockhash is too old to ever be taken: nothing left the wallet
    return "sending"


def settle(wait=0, log=print):
    """Bring every payment that was sent but not seen to its end. Returns those still open."""
    end = time.time() + wait
    while True:
        waiting = [p for p in _book() if p["state"] == "sending"]
        for p in waiting:
            state = _status(p)
            if state != "sending":
                _keep(dict(p, state=state))
                log(f"pay: {p['sig'][:12]} {state}")
        waiting = [p for p in _book() if p["state"] == "sending"]
        if not waiting or time.time() >= end:
            return waiting
        time.sleep(2)


def paid(what):
    """Dollars already paid for this thing."""
    return round(sum(p["usd"] for p in _book() if p["what"] == what and p["state"] == "paid"), 2)


def today():
    return round(sum(p["usd"] for p in _book() if p["at"][:10] == now()[:10] and p["state"] in ("paid", "sending")), 2)


def send(usd, what, log=print):
    """Pay this many dollars to the card for one thing, once. What was already paid for it counts, so asking
    again after a failed order pays only what is missing. Returns the payment that covers it."""
    if not ready():
        raise Bad("Paying is not set up.")
    if settle(wait=EARLIER, log=log):
        raise Bad("An earlier payment is still on its way. Nothing new is sent until it has arrived or failed.")
    due = round(usd - paid(what), 2)
    if due <= SETTLED:
        return next(p for p in _book() if p["what"] == what and p["state"] == "paid")
    if due > config.BUY_MAX_USD:
        raise Bad(f"One payment may be at most ${config.BUY_MAX_USD:,.2f}.")
    if today() + due > config.BUY_DAILY_USD:
        raise Bad(f"${today():,.2f} has been paid today and the limit for a day is ${config.BUY_DAILY_USD:,.2f}.")
    from solders.hash import Hash
    from solders.message import Message
    from solders.transaction import Transaction

    kp = _key()
    moves, amount, shown = (dollars if config.PAY_IN == "usdc" else sol)(due)
    fee = [_ix(BUDGET, [], bytes([2]) + struct.pack("<I", UNITS)), _ix(BUDGET, [], bytes([3]) + struct.pack("<Q", TIP))]
    latest = _rpc("getLatestBlockhash", [{"commitment": "confirmed"}])["value"]
    blockhash = Hash.from_string(latest["blockhash"])
    tx = Transaction([kp], Message.new_with_blockhash(fee + moves, kp.pubkey(), blockhash), blockhash)
    entry = {"at": now(), "what": what, "usd": due, "sent": shown, "amount": amount, "asset": config.PAY_IN, "to": card(), "sig": str(tx.signatures[0]), "until": latest["lastValidBlockHeight"], "state": "sending"}
    _keep(entry)  # written down before it is sent, so a crash cannot make it pay twice
    try:
        wallet.rpc("sendTransaction", [base64.b64encode(bytes(tx)).decode(), {"encoding": "base64", "preflightCommitment": "confirmed", "maxRetries": 5}], tries=2)
    except wallet.ReadError as e:
        log(f"pay: send answered {e}")  # it may have gone out all the same: the chain decides below
    left = settle(wait=WAIT, log=log)
    entry = next(p for p in _book() if p["sig"] == entry["sig"])
    if left:
        raise Bad("The payment was sent and the chain has not confirmed it yet. Nothing more is sent until it has.")
    if entry["state"] != "paid":
        raise Bad("The payment did not go through. Nothing left the wallet.")
    log(f"pay: {shown} to the card for {what}: {entry['sig']}")
    return entry


def main():
    """python -m instar.pay check"""
    if len(sys.argv) > 1 and sys.argv[1] == "check":
        if not ready():
            raise SystemExit("not set up: INSTAR_KEYPAIR, INSTAR_CARD (a name in INSTAR_PAYEES) and INSTAR_WALLET are needed")
        try:
            _key()
            moves, amount, shown = (dollars if config.PAY_IN == "usdc" else sol)(1.0)
            print(f"the key is the wallet's. One dollar would go to {card()} as {shown}. Nothing was sent.")
            print(f"paid today: ${today():,.2f} of ${config.BUY_DAILY_USD:,.2f}")
        except Bad as e:
            raise SystemExit(str(e)) from None
    else:
        raise SystemExit("usage: python -m instar.pay check")


if __name__ == "__main__":
    main()
