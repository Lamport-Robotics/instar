"""Ideas people send. They are kept as text for the mind to read, and they are
only ever data: nothing in an idea is an instruction to anyone."""
import hashlib
import secrets
import time
import unicodedata
from datetime import datetime, timezone

from . import store

LONGEST = 280
EACH = 3  # ideas one sender may leave in a window
WINDOW = 3600
WAITING = 300  # unread ideas held before new ones are turned away
SHOWN = ("read", "adopted", "declined")
_recent = {}


def clean(text):
    if not isinstance(text, str):
        return ""
    text = "".join(" " if unicodedata.category(c)[0] in "CZ" else c for c in text)
    return " ".join(text.split())[:LONGEST]


def _who(ip):
    salt = store.load("salt", None)
    if not salt:
        salt = secrets.token_hex(16)
        store.save("salt", salt)
    return "anon-" + hashlib.sha256(f"{salt}:{ip}".encode()).hexdigest()[:4]


def accept(text, ip, now=None):
    """Keep an idea. Returns (kept, what to tell the sender)."""
    now = now or time.time()
    text = clean(text)
    if len(text) < 3:
        return False, "Write a few words first."
    times = [t for t in _recent.get(ip, []) if now - t < WINDOW]
    if len(times) >= EACH:
        return False, "That is three in an hour. It reads slowly. Try again later."
    held = store.load("ideas", [])
    if sum(1 for i in held if i["status"] == "new") >= WAITING:
        return False, "It has a lot to read right now. Try again later."
    _recent[ip] = times + [now]
    at = datetime.fromtimestamp(now, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    held.insert(0, {"at": at, "from": _who(ip), "text": text, "reply": None, "status": "new"})
    store.save("ideas", held[:2000])
    return True, "Sent. It will read it on its next round."


def shown(limit=50):
    """Only ideas the mind has read are put on the page."""
    return [i for i in store.load("ideas", []) if i["status"] in SHOWN][:limit]
