"""The body, built from two things the mind decides: how tall it is and which
motor goes in which joint. The skeleton is fixed for now: a humanoid with 22
joints. Sizes are for a body 1.19 m tall and are scaled from there."""

BASE = 1.19
# joint: (name on the page, how many motors a whole body needs, where it belongs)
JOINTS = {
    "hip": ("hip", 6, "legs"),
    "knee": ("knee", 2, "legs"),
    "ankle": ("ankle", 4, "legs"),
    "waist": ("waist", 1, "torso"),
    "shoulder": ("shoulder", 4, "arm"),
    "elbow": ("elbow", 2, "arm"),
    "wrist": ("wrist", 2, "arm"),
    "neck": ("neck", 1, "head"),
}
OTHER = {"feet": "legs", "frame": "torso", "battery": "torso", "computer": "torso", "hands": "arm", "depth camera": "head"}
ORDER = [("Legs", "legs"), ("Torso", "torso"), ("Arms", "arm"), ("Head", "head")]
# the parts each of those things is
MAKES = {
    "feet": ("foot_l", "foot_r"),
    "frame": ("head", "chest", "pelvis", "upper_l", "upper_r", "fore_l", "fore_r", "thigh_l", "thigh_r", "shank_l", "shank_r"),
    "battery": ("battery",),
    "computer": ("compute",),
    "hands": ("hand_l", "hand_r"),
    "depth camera": ("eyes",),
}


def _part(id, name, group, shape, size, pos):
    return {"id": id, "name": name, "group": group, "shape": shape, "size": list(size), "pos": list(pos), "rot": [0, 0, 0], "status": "planned"}


def skeleton():
    """Every part at the base height, seen from the front: across, up, and how near."""
    p = [
        _part("head", "Head", "head", "box", (0.13, 0.15, 0.14), (0, 1.115, 0)),
        _part("eyes", "Depth camera", "head", "box", (0.09, 0.025, 0.02), (0, 1.13, 0.08)),
        _part("neck", "Neck motor", "head", "cyl", (0.025, 0.04), (0, 1.02, 0)),
        _part("chest", "Chest frame", "torso", "box", (0.27, 0.26, 0.16), (0, 0.87, 0)),
        _part("compute", "Computer", "torso", "box", (0.09, 0.045, 0.04), (0, 0.945, 0.06)),
        _part("battery", "Battery", "torso", "box", (0.13, 0.11, 0.06), (0, 0.83, 0.06)),
    ]
    sides = (("l", 1, "Left"), ("r", -1, "Right"))
    for s, x, n in sides:
        p.append(_part(f"shoulder_{s}", f"{n} shoulder motors", "arm", "sphere", (0.044,), (0.186 * x, 0.955, 0.05)))
        p.append(_part(f"upper_{s}", f"{n} upper arm", "arm", "box", (0.058, 0.2, 0.06), (0.2 * x, 0.81, 0)))
        p.append(_part(f"elbow_{s}", f"{n} elbow motor", "arm", "sphere", (0.033,), (0.2 * x, 0.69, 0.05)))
        p.append(_part(f"fore_{s}", f"{n} forearm", "arm", "box", (0.05, 0.18, 0.05), (0.2 * x, 0.575, 0)))
        p.append(_part(f"hand_{s}", f"{n} hand", "arm", "box", (0.056, 0.085, 0.03), (0.2 * x, 0.435, 0)))
    p.append(_part("waist", "Waist motor", "torso", "box", (0.13, 0.06, 0.12), (0, 0.71, 0)))
    p.append(_part("pelvis", "Pelvis", "legs", "box", (0.24, 0.08, 0.14), (0, 0.64, 0)))
    for s, x, n in sides:
        p.append(_part(f"hip_{s}", f"{n} hip motors", "legs", "sphere", (0.049,), (0.08 * x, 0.615, 0.05)))
        p.append(_part(f"thigh_{s}", f"{n} thigh", "legs", "box", (0.082, 0.2, 0.09), (0.08 * x, 0.48, 0)))
        p.append(_part(f"knee_{s}", f"{n} knee motor", "legs", "sphere", (0.043,), (0.08 * x, 0.34, 0.05)))
        p.append(_part(f"shank_{s}", f"{n} shin", "legs", "box", (0.062, 0.21, 0.07), (0.08 * x, 0.205, 0)))
        p.append(_part(f"ankle_{s}", f"{n} ankle motors", "legs", "sphere", (0.034,), (0.08 * x, 0.072, 0.05)))
        p.append(_part(f"foot_{s}", f"{n} foot", "legs", "box", (0.095, 0.05, 0.2), (0.08 * x, 0.025, 0)))
    return p


def parts_of(joint):
    """The ids of the parts a joint's motor sits in."""
    return [joint] if joint in ("waist", "neck") else [f"{joint}_l", f"{joint}_r"] if joint != "wrist" else ["hand_l", "hand_r"]


def needs():
    """What has to be bought for each part: the motors that sit in it, and one more where the part is itself bought or made."""
    seats, made = {}, {}
    for joint, (_, count, _) in JOINTS.items():
        ids = parts_of(joint)
        for id in ids:
            seats[id] = count // len(ids)
    for ids in MAKES.values():
        for id in ids:
            made[id] = 1
    return seats, made


def on_order(asks, states=("ordered", "arrived")):
    """How much of each part is ordered, or with other states, how much of it has arrived.
    An order says what it covers: part -> how many of the things that part needs."""
    have = {}
    for a in asks or []:
        if a.get("kind") == "purchase" and a.get("state") in states:
            for id, n in (a.get("covers") or {}).items():
                have[id] = have.get(id, 0) + n
    return have


def build(height, picks, other, asks=None):
    """The body as the page draws it. picks: joint -> motor. other: item -> thing. asks: what has been asked for,
    so a part whose motors are ordered says so."""
    k = height / BASE
    parts = skeleton()
    for p in parts:
        p["size"] = [round(v * k, 4) for v in p["size"]]
        p["pos"] = [round(v * k, 4) for v in p["pos"]]
    by = {p["id"]: p for p in parts}
    for joint, m in picks.items():
        for id in parts_of(joint):
            by[id]["detail"] = f"{m['motor']}, {m['peak_nm']:g} N m peak"
            by[id]["source"] = m["source_url"]
    for item, id in (("battery", "battery"), ("computer", "compute"), ("depth camera", "eyes"), ("frame", "chest")):
        if item in other:
            by[id]["detail"] = other[item]["name"]
            by[id]["source"] = other[item]["source_url"]
    seats, made = needs()
    have, here = on_order(asks), on_order(asks, ("arrived",))
    for p in parts:
        p["need"] = seats.get(p["id"], 0) + made.get(p["id"], 0)
        p["have"] = min(have.get(p["id"], 0), p["need"])
        p["here"] = min(here.get(p["id"], 0), p["need"])
        if p["have"]:
            p["status"] = "arrived" if p["here"] == p["need"] else "ordered" if p["have"] == p["need"] else "partly"
    joints = []
    for joint, (_, _, _) in JOINTS.items():
        for id in parts_of(joint):
            at = by[id]["pos"] if joint != "wrist" else [by[id]["pos"][0], round(0.485 * k, 4), 0.05]
            joints.append({"id": f"{joint}_{id[-1]}" if id[-2:] in ("_l", "_r") else joint, "pos": at})
    motors = sum(m["mass_kg"] * JOINTS[j][1] for j, m in picks.items())
    things = sum(o.get("mass_kg") or 0 for o in other.values())
    whole = len(picks) == len(JOINTS) and "frame" in other
    return {
        "view": "Front view",
        "cell_mm": max(5, round(height * 1000 / 60)),
        "first": "legs",
        "parts": parts,
        "joints": joints,
        "numbers": {
            "parts": len(parts),
            "owned": sum(p["status"] == "arrived" for p in parts),  # in hand at Lamport
            "ordered": sum(p["status"] in ("ordered", "arrived") for p in parts),
            "partly": sum(p["status"] == "partly" for p in parts),
            "motors": sum(seats.values()),
            "motors_ordered": sum(min(have.get(id, 0), n) for id, n in seats.items()),  # a part's motors are counted before the part itself
            "joints": sum(n for _, n, _ in JOINTS.values()),
            "height_m": round(height, 2),
            "mass_kg": round(motors + things, 1) if whole else None,
            "reach_m": round(0.52 * k, 2),
            "learned": None,
        },
    }


def priced(record, sol_usd, today):
    """The list of things to buy, with anything already asked for marked."""
    wish = wishlist(record["picks"], record["other"], sol_usd, today)
    shown = {"asked": "asked", "funded": "asked", "ordered": "ordered", "arrived": "owned"}
    asks = {a.get("part"): a for a in reversed(record["asks"]) if a.get("kind") == "purchase" and a["state"] in shown}
    for w in wish:
        a = asks.get(w["part"])
        if not a:
            continue
        w["status"] = shown[a["state"]]
        if a.get("price_usd") and a.get("source_url"):  # where it is really being bought, and for how much
            w["price_usd"] = a["price_usd"]
            w["price_sol"] = round(a["price_usd"] / sol_usd, 3) if sol_usd else None
            w["sources"] = [{"title": a["source_url"].split("/")[2], "url": a["source_url"], "checked": today}]
    return wish


def wishlist(picks, other, sol_usd, checked):
    """What has to be bought, in the order it will be, priced in SOL at today's rate."""

    def priced(group):
        need = [j for j, (_, _, g) in JOINTS.items() if g == group]
        missing = [j for j in need if j not in picks]
        things = [o for i, o in other.items() if OTHER[i] == group]
        usd = sum(picks[j]["price_usd"] * JOINTS[j][1] for j in need if j in picks) + sum(o["price_usd"] for o in things)
        urls = [picks[j]["source_url"] for j in need if j in picks] + [o["source_url"] for o in things]
        return usd, missing, urls

    def line(part, detail, usd, urls, ids):
        return {
            "part": part,
            "detail": detail,
            "price_usd": round(usd, 2) if usd is not None else None,
            "price_sol": round(usd / sol_usd, 3) if usd is not None and sol_usd else None,
            "have_sol": 0,
            "status": "later",
            "sources": [{"title": u.split("/")[2], "url": u, "checked": checked} for u in dict.fromkeys(urls)][:4],
            "parts": ids,
        }

    out = []
    if "knee" in picks:
        m = picks["knee"]
        out.append(line("First knee motor", f"One {m['motor']} on a bench, to see if it does what its page says", m["price_usd"], [m["source_url"]], ["knee_l"]))
    ids = {}
    for p in skeleton():
        ids.setdefault(p["group"], []).append(p["id"])
    for name, group in ORDER:
        usd, missing, urls = priced(group)
        motors = sum(n for j, (_, n, g) in JOINTS.items() if g == group)
        detail = f"{motors} motors and what holds them" if not missing else "No motor chosen yet for the " + ", ".join(missing)
        out.append(line(name, detail, None if missing else usd, urls, ids[group]))
    todo = [w for w in out if w["price_sol"] is not None]
    for w, status in zip(todo, ["saving", "next"]):
        w["status"] = status
    return out
