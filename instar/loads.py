"""Static load check: the torque each joint has to hold in a few still poses,
worked out from the body's own height and the masses chosen so far.
This is the floor. Walking and catching a stumble ask for more."""
import math

from . import body

G = 9.81
MOTOR_AT = {"hip": 3, "knee": 1, "ankle": 2, "shoulder": 2, "elbow": 1, "wrist": 1, "waist": 1, "neck": 1}
LINKS = ("head", "chest", "pelvis", "upper", "fore", "hand", "thigh", "shank", "foot")
ITEM = {"battery": "battery", "compute": "computer", "eyes": "depth camera"}
OWN = {"foot": "feet", "hand": "hands"}  # links recorded as things of their own, a pair at a time


def masses(built, picks, other, structure_kg):
    """Mass of every part in kg. Motors sit where their joint is; the frame is spread over the links by volume.
    Feet and hands, once chosen, weigh what was recorded for the pair and take no share of the frame."""
    parts = built["parts"]
    link = [p for p in parts if p["id"].split("_")[0] in LINKS]
    own = {}
    for p in link:
        pair = (other.get(OWN.get(p["id"].split("_")[0])) or {}).get("mass_kg")
        if pair:
            own[p["id"]] = pair / 2
    volume = {p["id"]: math.prod(p["size"]) for p in link if p["id"] not in own}
    whole = sum(volume.values())
    out = {}
    for p in parts:
        stem = p["id"].split("_")[0]
        m = own.get(p["id"], structure_kg * volume[p["id"]] / whole if p["id"] in volume else 0.0)
        if stem in MOTOR_AT and stem in picks:
            m += picks[stem]["mass_kg"] * MOTOR_AT[stem]
        if stem == "hand" and "wrist" in picks:
            m += picks["wrist"]["mass_kg"]
        if p["id"] in ITEM and ITEM[p["id"]] in other:
            m += other[ITEM[p["id"]]].get("mass_kg") or 0.0
        out[p["id"]] = m
    return out


def check(height, picks, other, structure_kg, payload_kg=1.0):
    """Returns (rows, total mass). A row: joint, pose, need_nm, have_nm, used (need / have)."""
    built = body.build(height, picks, other)
    at = {p["id"]: p["pos"] for p in built["parts"]}
    m = masses(built, picks, other, structure_kg)
    total = sum(m.values())
    y = lambda id: at[id][1]
    leg = ("hip_l", "thigh_l", "knee_l", "shank_l", "ankle_l", "foot_l")
    need = {}

    def worst(joint, pose, nm):
        if nm > need.get(joint, (0, ""))[0]:
            need[joint] = (nm, pose)

    # one leg on the ground, knee bent: the whole body over one knee
    thigh, shank = y("hip_l") - y("knee_l"), y("knee_l") - y("ankle_l")
    above = total - m["shank_l"] - m["ankle_l"] - m["foot_l"] - m["knee_l"] - m["thigh_l"]
    for bend, pose in ((30, "one leg, knee bent 30 degrees"), (60, "one leg, knee bent 60 degrees, as on a stair")):
        lo, hi = 0.0, math.radians(bend)
        for _ in range(40):  # lean the shin until the weight is over the ankle
            lean = (lo + hi) / 2
            knee_x = shank * math.sin(lean)
            hip_x = knee_x - thigh * math.sin(math.radians(bend) - lean)
            moment = m["shank_l"] * knee_x / 2 + m["knee_l"] * knee_x + m["thigh_l"] * (knee_x + hip_x) / 2 + above * hip_x
            lo, hi = (lean, hi) if moment < 0 else (lo, lean)
        worst("knee", pose, G * abs(m["thigh_l"] * (hip_x - knee_x) / 2 + above * (hip_x - knee_x)))
    # the same leg, seen from the front: everything else hangs off one hip
    worst("hip", "standing on one leg", G * sum(m[i] * (at["hip_l"][0] - at[i][0]) for i in m if i not in leg))
    # leaning the torso 30 degrees forward, both hips sharing it
    upper = [i for i in m if y(i) > y("hip_l") and i not in ("hip_l", "hip_r")]
    worst("hip", "torso leaning 30 degrees forward", G * sum(m[i] * (y(i) - y("hip_l")) for i in upper) * 0.5 / 2)
    # weight a quarter of a foot ahead of the ankle
    foot = next(p["size"][2] for p in built["parts"] if p["id"] == "foot_l")
    worst("ankle", "one leg, weight forward on the foot", G * (total - m["foot_l"]) * foot / 4)
    # one arm straight out to the side holding something
    arm = ("upper_l", "elbow_l", "fore_l", "hand_l")
    reach = y("shoulder_l") - y("hand_l")
    worst("shoulder", f"arm straight out holding {payload_kg:g} kg", G * (sum(m[i] * (y("shoulder_l") - y(i)) for i in arm) + payload_kg * reach))
    fore = y("elbow_l") - y("hand_l")
    worst("elbow", f"forearm level holding {payload_kg:g} kg", G * (m["fore_l"] * (y("elbow_l") - y("fore_l")) + m["hand_l"] * fore + payload_kg * fore))
    hand = next(p["size"][1] for p in built["parts"] if p["id"] == "hand_l")
    worst("wrist", f"hand level holding {payload_kg:g} kg", G * (m["hand_l"] * hand / 2 + payload_kg * hand))
    worst("neck", "head tipped 30 degrees", G * (m["head"] + m["eyes"]) * (y("head") - y("neck")) * 0.5)
    rows = []
    for joint in ("knee", "hip", "ankle", "shoulder", "elbow", "wrist", "neck"):
        nm, pose = need[joint]
        have = picks[joint]["peak_nm"] if joint in picks else None
        rows.append({"joint": joint, "pose": pose, "need_nm": round(nm, 1), "have_nm": have, "used": round(nm / have, 2) if have else None})
    return rows, round(total, 1)
