"""Everything the page shows, put together from the wallet and what the mind has written."""
from datetime import datetime, timezone

from . import ideas, store, wallet

UNBORN = {
    "stage": {"n": 0, "title": "Mind only", "since": None},
    "now": {"text": "", "since": None, "parts": []},
    "body": {
        "version": "0",
        "note": "",
        "numbers": {"parts": 0, "owned": 0, "joints": 0, "height_m": None, "mass_kg": None, "reach_m": None, "learned": None},
        "versions": [],
        "parts": [],
        "joints": [],
    },
    "training": None,
    "wishlist": [],
    "journal": [],
}


def compose(live):
    mind = store.load("mind", None)
    s = dict(UNBORN, **(mind or {}))
    s["name"] = "Instar"
    s["preview"] = False
    s["mind"] = "on" if mind else "off"
    s["wallet"] = wallet.view(live.address, live.rows, live.sol, live.earned, s["wishlist"])
    s["wallet"]["read_at"] = live.at
    for w in s["wishlist"]:
        if w.get("status") == "saving":
            w["have_sol"] = s["wallet"]["next"]["have_sol"]
    s["ideas"] = ideas.shown()
    s["at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return s
