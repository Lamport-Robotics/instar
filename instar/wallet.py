"""Instar's wallet, read from the chain. Nothing in this file signs or sends: paying is pay.py."""
import json
import re
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

from . import config, store

LAMPORTS = 1_000_000_000
WSOL = "So11111111111111111111111111111111111111112"
PUMP = {
    "6EF8rrecthR5Dkzon8Nwu78hRvfCKubJ14M5uBEwF6P",  # pump.fun
    "pAMMBay6oceH9fJKBRHGP5D4bD4sWpmSwMn52FMfXEA",  # pump swap
    "pfeeUxB6jkeY1Hxd7CsFCAjcbHA9rWtchMGdZ6VojVZ",  # pump fees
}
FEES = "https://frontend-api-v3.pump.fun/fees/creator/{address}?mint={mint}"
BROWSER = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
DUST = 0.00005  # a bare network fee, not worth a line
REWARD = "Creator rewards"
BUYBACK = "$LAMPORT buyback"
OPENED = "Opened its token on pump.fun"
LOCKED = "Locked its own tokens"
USDC = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"
STREAMFLOW = "strmRqUCoQUgGUan5YhzUZa6KqdzwX5L6FpUxfmKg5m"  # token locks
GIVE_UP = 6  # rounds one unreadable transaction may hold the ledger up


RATE = "https://api.coinbase.com/v2/prices/SOL-USD/spot"


class ReadError(Exception):
    pass


def _fetch(url, body=None, agent="instar"):
    head = {"Content-Type": "application/json", "Accept": "application/json", "User-Agent": agent}
    with urllib.request.urlopen(urllib.request.Request(url, data=body, headers=head), timeout=20) as r:
        return json.loads(r.read())


def rpc(method, params, tries=4):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    last = None
    for n in range(tries):
        try:
            out = _fetch(config.RPC, body)
            if "error" in out:
                raise ReadError(out["error"].get("message", "rpc error"))
            return out["result"]
        except (urllib.error.URLError, TimeoutError, ValueError, ReadError) as e:
            last = e
            time.sleep(1.5 * (n + 1))
    raise ReadError(f"{method}: {type(last).__name__}")


def sol_usd():
    """What one SOL costs in dollars right now, or None if it cannot be read."""
    try:
        return float(_fetch(RATE)["data"]["amount"])
    except (OSError, KeyError, ValueError, TypeError):
        return None


def balance(address):
    return rpc("getBalance", [address, {"commitment": "confirmed"}])["value"] / LAMPORTS


def usdc(address):
    """The dollars in the wallet, held as USDC."""
    found = rpc("getTokenAccountsByOwner", [address, {"mint": USDC}, {"encoding": "jsonParsed", "commitment": "confirmed"}])["value"]
    return sum(float(a["account"]["data"]["parsed"]["info"]["tokenAmount"]["uiAmountString"]) for a in found)


def earned(address, mint):
    """Every creator reward the token has paid this wallet, as pump.fun counts it."""
    if not mint:
        return None
    try:
        d = _fetch(FEES.format(address=address, mint=mint), agent=BROWSER)
        sol = 0.0
        for e in (d or {}).get("earned", []):
            a = e.get("amount") or {}
            if (e.get("quote") or {}).get("address") == WSOL and a.get("raw") is not None:
                sol += int(a["raw"]) / 10 ** a.get("decimals", 0)
        return sol
    except (OSError, ValueError, TypeError, AttributeError, KeyError):
        return None  # pump.fun did not answer, or answered in a shape this does not know


def _tokens(meta, address):
    """How much of each token the wallet gained or lost in one transaction."""
    moved = {}
    for field, sign in (("preTokenBalances", -1), ("postTokenBalances", 1)):
        for t in meta.get(field) or []:
            if t.get("owner") == address:
                amount = float((t.get("uiTokenAmount") or {}).get("uiAmountString") or 0)
                moved[t["mint"]] = moved.get(t["mint"], 0.0) + sign * amount
    return moved


def read(tx, signature, address, mint="", lamport_mint="", payees=None):
    """One line of the ledger from one transaction, or None if it moved none of Instar's SOL."""
    meta = (tx or {}).get("meta") or {}
    if not tx or meta.get("err"):
        return None
    keys = [k["pubkey"] if isinstance(k, dict) else k for k in tx["transaction"]["message"]["accountKeys"]]
    signers = {k["pubkey"] for k in tx["transaction"]["message"]["accountKeys"] if isinstance(k, dict) and k.get("signer")}
    if address not in keys:
        return None
    i = keys.index(address)
    delta = (meta["postBalances"][i] - meta["preBalances"][i]) / LAMPORTS
    tokens = _tokens(meta, address)
    at = datetime.fromtimestamp(tx.get("blockTime") or 0, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if tokens.get(USDC, 0) < 0:  # dollars sent on: to a listed address this is a payment, whatever the network fee was
        for name, to in (payees or {}).items():
            got = _tokens(meta, to).get(USDC, 0)
            if got > 0:
                return {"at": at, "dir": "out", "sol": round(abs(delta), 6), "what": f"Paid: {name}, {got:,.0f} USDC", "tx": signature}
    if abs(delta) < DUST:
        return None
    what = "Other"
    if delta < 0 and tokens.get(USDC, 0) > 0:
        what = f"Swapped SOL for {tokens[USDC]:,.0f} USDC"
    elif delta > 0:
        if any(v < 0 for v in tokens.values()):
            what = "Sold tokens"
        elif PUMP & set(keys):
            what = REWARD
        else:
            what = "Deposit"
    elif lamport_mint and tokens.get(lamport_mint, 0) > 0:
        what = BUYBACK
    elif mint and tokens.get(mint, 0) > 0:
        what = OPENED if mint in signers else "Bought its own token"  # a mint signs only the transaction that makes it
    elif mint and tokens.get(mint, 0) < 0 and STREAMFLOW in keys:
        what = LOCKED
    else:
        for name, to in (payees or {}).items():
            if to in keys and meta["postBalances"][keys.index(to)] > meta["preBalances"][keys.index(to)]:
                what = f"Paid: {name}"
                break
    return {"at": at, "dir": "in" if delta > 0 else "out", "sol": round(abs(delta), 6), "what": what, "tx": signature}


def sync(address, limit=200, pause=0.3):
    """Bring the ledger up to date with the chain. Returns its rows, newest first."""
    book = store.load("ledger", {})
    if book.get("address") != address:
        book = {"address": address, "last": None, "rows": []}
    opts = {"limit": limit}
    if book["last"]:
        opts["until"] = book["last"]
    found = rpc("getSignaturesForAddress", [address, opts])
    for s in reversed(found):  # oldest first, so stopping half way loses nothing
        if not s.get("err"):
            try:
                tx = rpc("getTransaction", [s["signature"], {"encoding": "jsonParsed", "maxSupportedTransactionVersion": 1, "commitment": "confirmed"}])
            except ReadError:
                # one transaction the node will not give must not stop the ledger for good
                stuck = book.get("stuck") or {}
                tries = stuck.get("n", 0) + 1 if stuck.get("sig") == s["signature"] else 1
                book["stuck"] = {"sig": s["signature"], "n": tries}
                store.save("ledger", book)
                if tries < GIVE_UP:
                    raise
                print("wallet: left out, could not be read:", s["signature"], flush=True)
                tx = False
            if tx is None:
                break  # the node does not have it yet: pick it up next round
            row = read(tx, s["signature"], address, config.MINT, config.LAMPORT_MINT, config.payees()) if tx else None
            if row:
                book["rows"].insert(0, row)
            time.sleep(pause)
        book["last"] = s["signature"]
        store.save("ledger", book)
    return book["rows"]


SENT = re.compile(r"^Paid: .*, ([\d,]+) USDC$")


def sent_on(rows):
    """The dollars paid out to the listed addresses, and in how many payments."""
    paid = [float(m.group(1).replace(",", "")) for m in (SENT.match(r["what"]) for r in rows if r["dir"] == "out") if m]
    return round(sum(paid), 2), len(paid)


def view(address, rows, sol, usdc, rate, earned_sol, wishlist, today=None):
    """The wallet as the page shows it. It holds SOL and USDC; rate is what one SOL costs in dollars.
    What is Instar's is counted in dollars: the USDC, and the SOL that is not waiting for the buyback."""
    arrived = sum(r["sol"] for r in rows if r["what"] == REWARD)
    bought = sum(r["sol"] for r in rows if r["what"] == BUYBACK)
    owed = max(0.0, arrived * config.SPLIT["buyback"] / 100 - bought)
    mine = max(0.0, (sol or 0.0) - owed)
    usd = max(0.0, (usdc or 0.0) + ((sol or 0.0) - owed) * rate) if rate else None
    today = today or datetime.now(timezone.utc).date()
    days = []
    for back in range(6, -1, -1):
        day = (today - timedelta(days=back)).isoformat()
        days.append({"day": day, "rewards_sol": round(sum(r["sol"] for r in rows if r["what"] == REWARD and r["at"][:10] == day), 6)})
    saving = next((w for w in wishlist if w.get("status") == "saving" and w.get("price_usd")), None)
    paid_usd, payments = sent_on(rows)
    return {
        "address": address or None,
        "token": config.MINT or None,
        "sol": None if sol is None else round(sol, 6),
        "usdc": None if usdc is None else round(usdc, 2),
        "body_sol": round(mine, 6),
        "body_usd": None if usd is None else round(usd, 2),
        "buyback_owed_sol": round(owed, 6),
        "paid_usd": paid_usd,
        "payments": payments,
        "rewards_sol": round(max(arrived, earned_sol or 0.0), 6),  # pump.fun's count can run behind what has already arrived
        "split": config.SPLIT,
        "payees": [{"name": k, "address": v} for k, v in config.payees().items()],
        "next": saving and {"part": saving["part"], "price_usd": saving["price_usd"], "have_usd": round(min(usd or 0.0, saving["price_usd"]), 2), "price_sol": saving["price_sol"]},
        "days": days,
        "ledger": rows[:200],
    }


if __name__ == "__main__":
    import sys

    who = sys.argv[1] if len(sys.argv) > 1 else config.WALLET
    print("balance", balance(who), "SOL and", usdc(who), "USDC")
    print("earned ", earned(who, config.MINT))
    print("ledger ", len(sync(who)), "rows")
