"""Everything the page shows, put together from the wallet and what the mind has written."""
from copy import deepcopy
from datetime import datetime, timezone

from . import body, ideas, store, wallet, written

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
    "plan": [],
    "asks": [],
    "orders": [],
    "photos": [],
}
TESTS = [("stand", "Stand"), ("walk", "Walk"), ("climb stairs", "Climb stairs"), ("carry something", "Carry something")]
STAGES = ["Mind only", "A body in simulation", "The first parts", "A body that walks"]


def _stage(rec):
    """Which instar it is in, from what has happened: something tried in simulation, then a first part in hand."""
    here = sorted(a.get("arrived_at") or a["at"] for a in rec["asks"] if a.get("kind") == "purchase" and a.get("state") == "arrived")
    if here:
        return {"n": 2, "title": STAGES[2], "since": here[0]}
    tried = sorted(a.get("tested_at") or a["at"] for a in rec["asks"] if a.get("kind") == "training" and a.get("state") in ("tested", "done"))
    if tried:
        return {"n": 1, "title": STAGES[1], "since": tried[0]}
    return {"n": 0, "title": STAGES[0], "since": rec.get("born")}


def _photos(rec):
    """The photographs taken at Lamport, newest first, each with what it said it saw."""
    keep = ("id", "at", "title", "text", "file", "ar", "said", "said_at")
    return [{k: p.get(k) for k in keep} for p in (rec.get("photos") or [])[:40]]


def _note(skills):
    learned = ", ".join(k["name"].lower() for k in skills if k["learned"])
    now = [k for k in skills if k["state"] == "training"]
    if now:
        again = " again" if now[0]["learned"] else ""
        return f"Learning to {now[0]['name'].lower()}{again} now, in simulation. " + (f"Learned so far: {learned}." if learned else "Nothing has been learned yet.")
    if learned:
        return f"Learned in simulation so far: {learned}. No body has been built yet."
    return "Nothing has been trained yet. A whole body has to be chosen first, then it is tested standing, then walking."


def _training(rec):
    asked = {}
    for a in rec["asks"]:  # newest first
        if a.get("kind") == "training":
            asked.setdefault(a.get("test"), []).append(a)
    skills = []
    for test, name in TESTS:
        runs = asked.get(test, [])
        learned = next((r for r in runs if r["state"] == "done"), None)
        a = runs[0] if runs else None
        if a and a["state"] == "asked" and learned:
            a = learned  # asking to learn it again does not unlearn it: what was learned shows until the new run starts
        skills.append({"name": name, "state": a["state"] if a else "next", "result": (a.get("result") or "Asked for, not run yet") if a else None, "learned": bool(learned)})
    out = {"note": _note(skills), "skills": skills, "loads": [], "loads_note": ""}
    lo = rec.get("loads")
    if lo:
        out["loads"] = [dict(r, parts=body.parts_of(r["joint"])) for r in lo["rows"]]
        frame = "an assumed" if lo["assumed"] else "the chosen"
        out["loads_note"] = f"Still poses, worked out for a body of {lo['mass_kg']} kg with {frame} frame of {lo['frame_kg']:g} kg. Moving asks for more than this."
    return out


def _orders(rec):
    """Everything it has asked to buy, newest first, with the parts of the body each one is for."""
    bought = [
        {"what": a["what"].removeprefix("Buy: "), "price_usd": a.get("price_usd"), "state": a["state"], "at": a["at"], "url": a.get("source_url"), "tx": a.get("tx"), "parts": sorted(a.get("covers") or {})}
        for a in rec["asks"]
        if a.get("kind") == "purchase"
    ]
    return sorted(bought, key=lambda o: o["at"], reverse=True)


def compose(live):
    rec = store.load("mind", None)
    s = deepcopy(UNBORN)
    rate = max((r for r in (store.load("rate", None), getattr(live, "rate", None)) if r), key=lambda r: r["at"], default=None)  # the newer reading
    if rec:
        s["now"] = rec["now"]
        s["stage"] = _stage(rec)
        s["photos"] = _photos(rec)
        s["journal"] = rec["journal"][:80]
        s["plan"] = rec["plan"]
        s["asks"] = rec["asks"][:12]
        s["orders"] = _orders(rec)
        s["reviews"] = (rec.get("reviews") or [])[:12]
        if rec["height_m"]:
            versions = rec["versions"]
            s["body"] = dict(body.build(rec["height_m"], rec["picks"], rec["other"], rec["asks"]), version=versions[0]["v"] if versions else "0", note=versions[0]["why"] if versions else "", versions=versions)
            s["training"] = _training(rec)
        s["wishlist"] = body.priced(rec, rate and rate["usd"], datetime.now(timezone.utc).strftime("%Y-%m-%d"))
        s["next_at"] = rec.get("next_at")
        s["doing"] = rec.get("doing") if rec.get("thinking") else None
        s["feed"] = rec.get("feed", [])[:14]
    s["name"] = "Instar"
    s["mind"] = "off" if not rec else "thinking" if rec.get("thinking") else "resting" if rec.get("resting") else "on"
    s["wallet"] = wallet.view(live.address, live.rows, live.sol, getattr(live, "usdc", None), rate and rate["usd"], live.earned, s["wishlist"])
    s["wallet"]["read_at"] = live.at
    s["wallet"]["rate"] = rate
    for w in s["wishlist"]:
        if w.get("status") == "saving" and s["wallet"]["next"]:
            w["have_usd"] = s["wallet"]["next"]["have_usd"]
    s["code"] = [{k: f[k] for k in ("path", "lines", "n", "at", "first", "why")} for f in written.listing()]
    s["ideas"] = ideas.shown()
    s["at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return s
