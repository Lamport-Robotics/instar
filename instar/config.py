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
