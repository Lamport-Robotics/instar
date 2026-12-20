"""Settings, read from the environment or from a .env file at the top of the repo.
Nothing in here is ever printed or sent to the page."""
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ADDRESS = re.compile(r"^[1-9A-HJ-NP-Za-km-z]{32,44}$")


def _dotenv(path):
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


def _address(name):
    value = os.environ.get(name, "").strip()
    if value and not ADDRESS.match(value):
        raise SystemExit(f"{name} is not a Solana address")
    return value


_dotenv(ROOT / ".env")

WALLET = _address("INSTAR_WALLET")
MINT = _address("INSTAR_MINT")
LAMPORT_MINT = _address("LAMPORT_MINT")
RPC = os.environ.get("INSTAR_RPC", "https://api.mainnet-beta.solana.com")
DATA = Path(os.environ.get("INSTAR_DATA", ROOT / "data"))
SITE = Path(os.environ.get("INSTAR_SITE", ROOT / "web" / "dist"))
PUBLIC = Path(os.environ.get("INSTAR_PUBLIC", DATA / "public"))  # the state as a plain file, for a web server to hand out
PORT = int(os.environ.get("INSTAR_PORT", "5331"))
SPLIT = {"body": 80, "buyback": 20}
# Its own mailbox. The address is public. The rest is only ever in .env on the machine that runs it.
MAIL = os.environ.get("INSTAR_MAIL_ADDRESS", "").strip().lower()
IMAP = {"host": os.environ.get("INSTAR_IMAP_HOST", "").strip(), "port": int(os.environ.get("INSTAR_IMAP_PORT") or 993), "user": os.environ.get("INSTAR_IMAP_USER", "").strip(), "password": os.environ.get("INSTAR_IMAP_PASSWORD", "")}
SMTP = {"host": os.environ.get("INSTAR_SMTP_HOST", "").strip(), "port": int(os.environ.get("INSTAR_SMTP_PORT") or 465), "user": os.environ.get("INSTAR_SMTP_USER", "").strip(), "password": os.environ.get("INSTAR_SMTP_PASSWORD", "")}
MAIL_DAILY = int(os.environ.get("INSTAR_MAIL_DAILY") or 8)  # letters it may write in one UTC day
MAIL_HOLD = os.environ.get("INSTAR_MAIL_HOLD", "").strip() == "1"  # 1: a letter waits until a person releases it


def _list(name):
    return [x.strip() for x in os.environ.get(name, "").split(",") if x.strip()]


# Paying for its own parts. The wallet's key and the card are files on the machine that runs it, never in the repository.
KEYPAIR = os.environ.get("INSTAR_KEYPAIR", "").strip()  # path of the wallet's key file, as the Solana CLI writes it
CARD = os.environ.get("INSTAR_CARD", "").strip()  # the name in INSTAR_PAYEES that is topped up to pay a shop
PAY_IN = (os.environ.get("INSTAR_PAY_IN") or "usdc").strip().lower()  # what the card is topped up with: usdc or sol
PAY_SPREAD = float(os.environ.get("INSTAR_PAY_SPREAD") or 0.02)  # sent on top when paying in SOL, for what the card takes to turn it into dollars
USDC_MINT = _address("INSTAR_USDC_MINT") or "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"
BUYER = os.environ.get("INSTAR_BUYER_FILE", "").strip()  # path of a file with where parcels go and the card: buyer.example.json shows the shape
SHOPS = [h.lower().removeprefix("www.") for h in _list("INSTAR_SHOPS")]  # shops it may buy from, besides those its parts were already ordered from
CHECKOUTS = [h.lower() for h in _list("INSTAR_CHECKOUT_HOSTS")]  # other sites a shop may send it to while it checks out
CARD_HOSTS = [h.lower() for h in _list("INSTAR_CARD_HOSTS")] or ["checkout.pci.shopifyinc.com", "checkout.shopifycs.com", "js.stripe.com"]  # whose frames may take the card
CARD_MARGIN = float(os.environ.get("INSTAR_CARD_MARGIN") or 0.02)  # sent to the card on top of an order's total
BROWSER = os.environ.get("INSTAR_BROWSER", "").strip()  # path of a Chromium to use instead of the one Playwright installs
BUY_MAX_USD = float(os.environ.get("INSTAR_BUY_MAX_USD") or 700)  # the most one order may cost, shipping and tax included
BUY_DAILY_USD = float(os.environ.get("INSTAR_BUY_DAILY_USD") or 1500)  # the most it may pay in one UTC day
BUY_OVER = float(os.environ.get("INSTAR_BUY_OVER") or 0.25)  # how far shipping and tax may lift an order above the price of its goods
CARD_WAIT = int(os.environ.get("INSTAR_CARD_WAIT") or 90)  # seconds between topping the card up and paying with it
# Its own account on X. The app's id and secret are only ever in .env on the machine that runs it.
X_CLIENT = os.environ.get("INSTAR_X_CLIENT_ID", "").strip()
X_SECRET = os.environ.get("INSTAR_X_CLIENT_SECRET", "").strip()  # empty for an app registered as a public client
X_PORT = int(os.environ.get("INSTAR_X_PORT") or 8723)  # where the one-time sign-in comes back to: http://127.0.0.1:<port>/callback
X_DAILY = int(os.environ.get("INSTAR_X_DAILY") or 8)  # posts in one UTC day
X_GAP_MIN = int(os.environ.get("INSTAR_X_GAP_MIN") or 20)  # minutes between two posts that are not one thread
X_HOLD = os.environ.get("INSTAR_X_HOLD", "").strip() == "1"  # 1: a post waits until a person releases it
X_MENTIONS = [h.lower().lstrip("@") for h in _list("INSTAR_X_MENTIONS")]  # accounts it may name with an @
X_CASHTAGS = [t.upper().lstrip("$") for t in _list("INSTAR_X_CASHTAGS")]  # tickers it may write with a $
X_LINKS = _list("INSTAR_X_LINKS")  # addresses a link in a post may start with, besides the pages in its own record


def payees():
    """Who may be paid, as name=address pairs: INSTAR_PAYEES="Parts=Abc...,Shipping=Def..." """
    out = {}
    for pair in os.environ.get("INSTAR_PAYEES", "").split(","):
        if "=" not in pair:
            continue
        name, address = (x.strip() for x in pair.split("=", 1))
        if not ADDRESS.match(address):
            raise SystemExit(f"INSTAR_PAYEES: {name} is not a Solana address")
        out[name] = address
    return out
