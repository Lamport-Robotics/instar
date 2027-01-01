"""Teaches a body model a walk that was recorded from a person and fitted to this body.

    python -m instar.mimic written/sim/instar.xml motions/human-walk-056.json --out out/mimic       # the real run, on a graphics card
    python -m instar.mimic written/sim/instar.xml motions/human-walk-056.json --out out/try --smoke # seconds, on anything: proves the loop
    python -m instar.mimic written/sim/instar.xml motions/human-walk-056.json --check               # the motion itself through what is paid for, nothing learned
    python -m instar.mimic written/sim/instar.xml --play out/mimic/policy.json                      # walk a saved policy and measure it
    python -m instar.mimic written/sim/instar.xml --play out/mimic/policy.json --cap 0.4            # the same walk, knees and ankles held to 40%
    python -m instar.mimic written/sim/instar.xml motions/human-strides-015-045.json --out out/paced # a file of strides: stand, start, walk at the speed asked, stop
    python -m instar.mimic written/sim/instar.xml --play out/paced/policy.json --profile 0:0,1:0,3:0.45,14:0.45,16:0,20:0

walk.py pays for a speed and a step clock and lets the body find its own steps. Here the steps are given: a
motion file holds one stride, sample by sample: every joint's angle and speed, where the pelvis is and how it
moves, which soles are planted, how high each sole's lowest corner is, and where feet and hands are from the
pelvis. The files under motions/ say which recording each came from. This is steady straight walking at the
motion's own speed and nothing else: no start from standing, no stop, no turn, no other speed.

Everything about the body is walk.py's: the same motors, the same position hold on each, the same torque each
may give at the speed it turns, the same --cap on knees and ankles, the same --also, --touching and --apart.

Fifty times a second the policy sees how the body is turning, which way is down, how far it has turned from
straight ahead, where in the stride it is (a clock, once and twice round per stride), its joints, and where the
motion wants the joints it drives. It answers with a correction for each of those joints, at most REACH rad. A
target is the motion's angle LEAD seconds ahead plus that correction: with the hold's damping, the motion alone
is then a hold on the motion's angle and on its speed. Between two decisions the targets follow the motion
tick by tick, so no target steps when a decision arrives.

Each try starts somewhere in the stride, drawn at random, in the motion's pose and moving as the motion moves.
It ends when the body falls or its pelvis is more than STRAY from the motion's height.

It earns for being like the motion (PAY: joint angles, legs most; joint speeds; trunk tilt; facing; pelvis
height, pace and line; feet and hands from the pelvis; how high each sole is) and for having each sole on or off
the floor when the motion does. It pays for a sole on the floor whose lowest corner moves along it, for torque,
for corrections that jump from one decision to the next, and for each pair named under --apart that touches.

A file of strides (instar-motion/2) holds the standing pose and a stride for each of a few speeds, slowest first;
under the slowest whole stride it holds that stride grown part of the way from standing. With such a file the
asked speed moves inside each try as walk.py --ramped moves it: it stands, sets off, walks, perhaps changes
speed, stops and stands. What the body is to be like is the strides at its place in the stride and at a speed,
between the two nearest strides of the file. That speed goes after the asked speed only while the stride has
one sole clear of the floor, and the clock runs at that speed over the stride's length there: a stride that
grows or shrinks puts its feet down elsewhere and never moves two planted soles against each other. At no speed
it is the standing pose, the clock waits, and every start begins from the same place in the stride. The policy
also sees the asked speed and the speed the strides are at. Half the copies start each try standing, half walking.
The walk that comes out is measured along courses: up to a speed, along, down and standing, each speed asked at
once, and standing only; over the whole course and stretch by stretch.

What comes out is walked on the file as it was written, with everything the file lets collide, on plain MuJoCo,
and measured as walk.py measures a walk, and also: how far each group of joints is from the motion, how high
the soles clear the floor in each swing, how much of a sole's way forward it makes while touching the floor,
how many times a second a foot lands, the stride, and each arm against its own leg.

    policy.json   the network, the motion and everything needed to run them; numpy is enough
    report.json   the walk measured, and how the learning went
    walk.gif      the walk, where the machine can draw
"""
import argparse
import json
import math
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

try:
    from .walk import APART, CAPPED, DOWN, DT, FRAMES, GENTLE, MARGIN, RAMPS, capped, driving, for_learning, motors, plain, shaken, soles, there_and_back, torque
except ImportError:  # run as a file with walk.py beside it
    from walk import APART, CAPPED, DOWN, DT, FRAMES, GENTLE, MARGIN, RAMPS, capped, driving, for_learning, motors, plain, shaken, soles, there_and_back, torque

REACH = 0.3                 # rad its answer may move a target from the motion
LEAD = 0.04                 # s a target runs ahead of the motion: the hold's kd / kp
STRAY = 0.10                # m the pelvis may be from the motion's height before a try ends
FOLLOW = RAMPS[1]           # with a file of strides: m/s the speed the strides are at gains or loses in a second at most while it goes after the asked speed
WEIGH = (("hip_", 1.0), ("knee_", 1.0), ("ankle_", 1.0), ("waist", 0.5), ("shoulder", 0.3), ("elbow", 0.3))  # what a joint counts for when it is compared with the motion; any other 0.1
ENDS = (1.0, 1.0, 0.25, 0.25)  # the same for the feet and the hands
PAY = {                     # being like the motion: what it earns at most, and the squared miss at which that has fallen to 37%
    "angles": (2.0, 0.2),       # joint angles: the weighted sum of squared misses, rad
    "speeds": (0.5, 50.0),      # joint speeds: the same, rad/s
    "level": (0.5, 0.01),       # the trunk tilted as the motion's: the two down directions apart, about 0.1 rad
    "facing": (0.5, 0.05),      # facing where the motion faces: 0.22 rad
    "height": (0.5, 0.0004),    # the pelvis as high: 2 cm
    "pace": (1.0, 0.04),        # the pelvis moving forward and sideways as fast: 0.2 m/s
    "line": (0.3, 0.0025),      # the pelvis as far to the side: 5 cm
    "reach": (1.0, 0.01),       # feet and hands where the motion has them from the pelvis: the weighted sum of squared misses, m
    "soles": (1.0, 0.000225),   # each sole's lowest corner as high as the motion's: summed over the two, 15 mm
}
CONTACT = 0.5               # both soles on or off the floor as the motion has them; half of it for one
SLIDE = 2.0                 # a sole on the floor whose lowest corner moves along it costs this per m/s, counted up to 0.5 m/s
UP = 0.15                   # still up
MOST = sum(v[0] for v in PAY.values()) + CONTACT + GENTLE[0] + UP  # what one decision can earn
SEEN = "turning(3) down(3) turned from straight ahead, rad(1) stride clock sin cos, and twice round sin cos(4) joint angles from the pose(n) joint speeds*0.05(n) the motion's angles at the next decision from the pose, driven joints(d) last answer(d)"
SEEN_ASKED = "turning(3) down(3) turned from straight ahead, rad(1) asked speed, m/s(1) the speed the strides are at, m/s(1) stride clock sin cos, and twice round sin cos(4) joint angles from the standing pose(n) joint speeds*0.05(n) the strides' angles at the next decision from the standing pose, driven joints(d) last answer(d)"


def motion(path_or_doc, names):
    """A motion file as arrays over one stride. A file of strides comes back as strides() has it."""
    doc = path_or_doc if isinstance(path_or_doc, dict) else json.loads(Path(path_or_doc).read_text())
    if doc.get("format") == "instar-motion/2":
        return strides(doc, names)
    if doc.get("format") != "instar-motion/1":
        raise SystemExit("this is not a motion file: its format is not instar-motion/1")
    if doc["joints"] != names:
        raise SystemExit("this motion was fitted to other motors than this file has")
    n, period, p = int(doc["samples"]), float(doc["period_s"]), doc["pelvis"]
    quat = np.array(p["quat"], dtype=float)
    dq = (np.roll(quat, -1, 0) - np.roll(quat, 1, 0)) / (2 * period / n)
    w, x, y, z = quat.T
    turn = 2 * np.stack([w * dq[:, 1] - x * dq[:, 0] - y * dq[:, 3] + z * dq[:, 2],     # how the pelvis turns, in its own frame
                         w * dq[:, 2] + x * dq[:, 3] - y * dq[:, 0] - z * dq[:, 1],
                         w * dq[:, 3] - x * dq[:, 2] + y * dq[:, 1] - z * dq[:, 0]], 1)
    q = np.array(doc["angles"], dtype=float)
    return {
        "doc": doc, "n": n, "period": period, "speed": float(doc["speed_mps"]), "stride": float(doc["stride_m"]), "pose": q.mean(0),
        "ends": list(doc["from_pelvis"]["order"]),
        "over": {"q": q, "qd": np.array(doc["speeds"], dtype=float), "y": np.array(p["y"], dtype=float), "z": np.array(p["z"], dtype=float), "quat": quat,
                 "vel": np.array(p["velocity"], dtype=float), "turn": turn, "on": np.array(doc["planted"], dtype=float),
                 "at": np.array(doc["from_pelvis"]["at"], dtype=float), "low": np.array(doc["sole_lowest_m"], dtype=float)},
    }


def look(xp, M, n, phase):
    """The motion at a place in the stride, 0 to 1, between its two nearest samples."""
    i = phase * n
    i0 = xp.floor(i).astype("int32") % n
    i1, f = (i0 + 1) % n, i - xp.floor(i)
    ref = {k: v[i0] * (1 - f) + v[i1] * f for k, v in M.items() if k not in ("on", "quat")}
    quat = M["quat"][i0] * (1 - f) + M["quat"][i1] * f
    return dict(ref, on=M["on"][i0], quat=quat / xp.sqrt(xp.sum(xp.square(quat))))


def strides(path_or_doc, names):
    """A file of strides as arrays, one row for each stride, slowest first: the first is standing still, the ones
    after it the slowest stride grown part of the way, then a whole stride for each speed."""
    doc = path_or_doc if isinstance(path_or_doc, dict) else json.loads(Path(path_or_doc).read_text())
    if doc.get("format") != "instar-motion/2":
        raise SystemExit("this is not a file of strides: its format is not instar-motion/2")
    if doc["joints"] != names:
        raise SystemExit("these strides were fitted to other motors than this file has")
    S = doc["strides"]
    if len(S) < 2 or S[0]["speed_mps"] != 0 or S[0]["stride_m"] != 0 or any(a["speed_mps"] >= b["speed_mps"] for a, b in zip(S, S[1:])):
        raise SystemExit("the strides in this file do not run from standing still to the fastest")
    over = lambda f: np.array([f(s) for s in S], dtype=float)
    whole = [s["speed_mps"] for s in S if s.get("grown", 1.0) >= 1.0]
    q, n, planted = over(lambda s: s["angles"]), int(doc["samples"]), np.array(S[-1]["planted"], dtype=float)
    free = ((planted.sum(1) == 1) & (np.array(S[-1]["sole_lowest_m"], dtype=float).max(1) > DOWN)) * 1.0  # where in the stride one sole is planted and the other clear of the floor
    if not free[int(float(doc["stands_at"]) * n) % n]:
        raise SystemExit("the place this file's clock waits at while standing has no foot clear of the floor: no stride could grow from there")
    return {
        "doc": doc, "n": n, "pose": q[0].mean(0), "ends": list(doc["ends"]), "stands_at": float(doc["stands_at"]), "walks": (min(whole), max(whole)),
        "over": {"planted": planted, "free": free, "speeds": over(lambda s: s["speed_mps"]), "lengths": over(lambda s: s["stride_m"]), "q": q, "x": over(lambda s: s["pelvis"]["x_minus_steady"]), "y": over(lambda s: s["pelvis"]["y"]),
                 "z": over(lambda s: s["pelvis"]["z"]), "quat": over(lambda s: s["pelvis"]["quat"]), "at": over(lambda s: s["from_pelvis"]), "low": over(lambda s: s["sole_lowest_m"])},
    }


def between(xp, speeds, ask):
    """Which two strides an asked speed lies between, and how far from the slower to the faster."""
    k = xp.sum(ask >= speeds[1:-1]).astype("int32")
    return k, xp.clip((ask - speeds[k]) / (speeds[k + 1] - speeds[k]), 0.0, 1.0)


def rate(xp, T, ask):
    """Strides a second at an asked speed: the speed over the stride's length there. Under the slowest whole
    stride the length grows with the speed, so the rate stays the slowest stride's. Asked for nothing, none."""
    k, f = between(xp, T["speeds"], ask)
    f = xp.clip(f, 1e-6, 1.0)
    return xp.where(ask > 0, (T["speeds"][k] + (T["speeds"][k + 1] - T["speeds"][k]) * f) / (T["lengths"][k] + (T["lengths"][k + 1] - T["lengths"][k]) * f), 0.0)


def where(xp, T, n, phase, ask, keys=("q", "x", "y", "z", "quat", "at", "low")):
    """The strides at a place in the stride, 0 to 1, and an asked speed: between the two nearest samples of the
    two nearest strides."""
    k, f = between(xp, T["speeds"], ask)
    i = xp.asarray(phase) * n
    i0 = xp.floor(i).astype("int32") % n
    i1, g = (i0 + 1) % n, i - xp.floor(i)
    out = {key: (T[key][k, i0] * (1 - g) + T[key][k, i1] * g) * (1 - f) + (T[key][k + 1, i0] * (1 - g) + T[key][k + 1, i1] * g) * f for key in keys}
    if "quat" in out:
        out["quat"] = out["quat"] / xp.sqrt(xp.sum(xp.square(out["quat"])))
    return out


def follow(xp, T, n, place, pace, asked):
    """One physics tick of the clock. pace, the speed the strides are at, goes after the asked speed by FOLLOW
    m/s a second at most, and only while the stride has one sole clear of the floor: a stride that grows or
    shrinks puts its feet down elsewhere, and two soles that are both on the floor are never moved against each
    other. The place in the stride then moves on at that speed's rate."""
    i = xp.floor(xp.asarray(place) * n).astype("int32") % n
    pace = pace + T["free"][i] * xp.clip(asked - pace, -FOLLOW * DT, FOLLOW * DT)
    return place + DT * rate(xp, T, pace), pace


def reference(xp, T, n, place, pace, was_place, was_pace, dt):
    """What the strides want of the body at a place in the stride and a speed, and how fast it is to be moving
    there: the difference from the place and speed they were at dt earlier, so a changing speed is in it too.
    While the speed changes the pelvis moves as the planted foot has it: that foot stays where it is on the
    floor. A sole counts as down when the strides have its lowest corner under DOWN."""
    r, b, g = where(xp, T, n, place, pace), where(xp, T, n, was_place, was_pace), where(xp, T, n, was_place, pace, ("x", "at"))
    dq = (r["quat"] - b["quat"]) / dt
    w, x, y, z = r["quat"][0], r["quat"][1], r["quat"][2], r["quat"][3]
    turn = 2 * xp.stack([w * dq[1] - x * dq[0] - y * dq[3] + z * dq[2], w * dq[2] + x * dq[3] - y * dq[0] - z * dq[1], w * dq[3] - x * dq[2] + y * dq[1] - z * dq[0]])
    i = xp.floor(xp.asarray(was_place) * n).astype("int32") % n
    grown = xp.where(T["planted"][i, 0] > 0.5, g["at"][0, 0] - b["at"][0, 0], g["at"][1, 0] - b["at"][1, 0])  # how far the change of speed alone puts the planted foot from the pelvis
    vel = xp.stack([0.5 * (pace + was_pace) + (r["x"] - g["x"] - grown) / dt, (r["y"] - b["y"]) / dt, (r["z"] - b["z"]) / dt])
    return dict(r, qd=(r["q"] - b["q"]) / dt, vel=vel, turn=turn, on=(r["low"] < DOWN) * 1.0)


def weights(names):
    return np.array([next((w for start, w in WEIGH if n.startswith(start)), 0.1) for n in names])


def corners_of(xp, pos, mat, corners):
    """The four bottom corners of each sole, where they are."""
    return pos[:, None, :] + xp.einsum("fij,fcj->fci", mat.reshape(-1, 3, 3), corners)


def down_of(xp, q):
    """Which way is down, seen from a body with this attitude."""
    w, x, y, z = q[0], q[1], q[2], q[3]
    return xp.stack([-2 * (x * z - w * y), -2 * (y * z + w * x), -(1 - 2 * (x * x + y * y))])


def facing(xp, q):
    return xp.arctan2(2 * (q[0] * q[3] + q[1] * q[2]), 1 - 2 * (q[2] * q[2] + q[3] * q[3]))


def likeness(xp, ref, W, q, qd, quat, h, y, v, at, low):
    """What a body in this state earns for being like the motion there, term by term."""
    miss = {
        "angles": xp.sum(W * xp.square(q - ref["q"])), "speeds": xp.sum(W * xp.square(qd - ref["qd"])),
        "level": xp.sum(xp.square(down_of(xp, quat) - down_of(xp, ref["quat"]))), "facing": xp.square(facing(xp, quat) - facing(xp, ref["quat"])),
        "height": xp.square(h - ref["z"]), "pace": xp.square(v[0] - ref["vel"][0]) + xp.square(v[1] - ref["vel"][1]), "line": xp.square(y - ref["y"]),
        "reach": xp.sum(xp.sum(xp.square(at - ref["at"]), axis=1) * xp.array(ENDS)), "soles": xp.sum(xp.square(low - ref["low"])),
    }
    return {k: PAY[k][0] * xp.exp(-miss[k] / PAY[k][1]) for k in PAY}


def environment(m, mo, R, apart=()):
    if "speeds" in R["over"]:
        return paced(m, mo, R, apart)
    import jax
    import jax.numpy as jp
    from brax.envs.base import PipelineEnv, State
    from brax.io import mjcf

    J = {k: jp.array(v) for k, v in mo.items() if k != "names"}
    M = {k: jp.array(v) for k, v in R["over"].items()}
    foot, corners = (jp.array(x) for x in soles(m))
    n, period, step = R["n"], R["period"], FRAMES * DT
    pose, W, nd = jp.array(R["pose"]), jp.array(weights(mo["names"])), len(mo["driven"])
    pelvis, ends = int(m.body("pelvis").id), jp.array([int(m.body(b).id) for b in R["ends"]])
    off = jp.array(apart, dtype=jp.int32).reshape(-1, 2)  # --apart: the pairs of parts that are to stay off each other
    within = (jp.arange(FRAMES) + 1.0) / FRAMES           # each physics tick's place between two decisions

    def sense(ps, last, phase, aim):
        turn = 2 * jp.pi * phase
        return jp.concatenate([ps.qvel[3:6], down_of(jp, ps.qpos[3:7]), facing(jp, ps.qpos[3:7])[None], jp.stack([jp.sin(turn), jp.cos(turn), jp.sin(2 * turn), jp.cos(2 * turn)]),
                               ps.qpos[J["q"]] - pose, ps.qvel[J["v"]] * 0.05, (aim - pose)[J["driven"]], last])

    class Mimic(PipelineEnv):
        def __init__(self):
            super().__init__(sys=mjcf.load_model(m), backend="mjx", n_frames=FRAMES)

        @property
        def action_size(self):
            return nd

        def reset(self, rng):
            rng, a, b, e = jax.random.split(rng, 4)
            phase = jax.random.uniform(b)
            ref = look(jp, M, n, phase)
            q = jp.zeros(m.nq).at[1].set(ref["y"]).at[2].set(ref["z"] + 0.002).at[3:7].set(ref["quat"]).at[J["q"]].set(ref["q"])
            q = q.at[J["q"][J["driven"]]].add(jax.random.uniform(a, (nd,), minval=-0.02, maxval=0.02))
            qd = jp.zeros(m.nv).at[0:3].set(ref["vel"]).at[3:6].set(ref["turn"]).at[J["v"]].set(ref["qd"])
            ps = self.pipeline_init(q, qd)
            info = {
                "rng": rng, "t": jp.zeros(()), "last": jp.zeros(nd), "clock": phase,
                "stiff": jax.random.uniform(e, minval=0.85, maxval=1.15),  # the hold is never exactly the hold it learned on
                "corners": corners_of(jp, ps.geom_xpos[foot], ps.geom_xmat[foot], corners),
            }
            seen = sense(ps, info["last"], phase, look(jp, M, n, (phase + step / period) % 1.0)["q"])
            obs = {"state": seen, "privileged_state": jp.concatenate([seen, jp.zeros(3), jp.zeros(2), ref["on"], ref["on"], ref["low"]])}
            return State(ps, obs, jp.zeros(()), jp.zeros(()), {"speed": jp.zeros(()), "like": jp.zeros(()), "in step": jp.zeros(()), "fell": jp.zeros(()), "slid": jp.zeros(()), "torque": jp.zeros(())}, info)

        def step(self, state, action):
            info = state.info
            fresh = (info["steps"] if "steps" in info else info["t"]) == 0  # the wrapper puts a fallen body back at its start without asking
            t, last = jp.where(fresh, 0.0, info["t"]), jp.where(fresh, 0.0, info["last"])
            rng, k1, k2 = jax.random.split(info["rng"], 3)
            ps = state.pipeline_state
            shove = jp.where(t % 200 == 199, 1.0, 0.0) * jax.random.uniform(k1, (2,), minval=-0.3, maxval=0.3)  # every four seconds
            ps = ps.replace(qvel=ps.qvel.at[:2].add(shove))
            phase = (info["clock"] + t * step / period) % 1.0
            push = jp.zeros(m.nu).at[J["driven"]].set(REACH * action)

            def tick(ps, part):
                r = look(jp, M, n, (phase + part * step / period) % 1.0)
                target = jp.clip(r["q"] + LEAD * r["qd"] + push, J["lo"], J["hi"])
                u = torque(jp, J, target, ps.qpos[J["q"]], ps.qvel[J["v"]], J["kp"] * info["stiff"])
                share = jp.abs(u / J["peak"])[J["driven"]]
                return self._pipeline.step(self.sys, ps, u, self._debug), (jp.sum(jp.square(share)), jp.max(share))

            ps, (effort, hardest) = jax.lax.scan(tick, ps, within)
            now = (phase + step / period) % 1.0
            ref = look(jp, M, n, now)
            c = corners_of(jp, ps.geom_xpos[foot], ps.geom_xmat[foot], corners)
            low = c[..., 2].min(axis=1)
            on = low < DOWN
            moved = jp.einsum("fc,fcj->fj", jax.nn.one_hot(jp.argmin(c[..., 2], axis=1), 4), c - jp.where(fresh, c, info["corners"]))[:, :2]
            slid = jp.sqrt(jp.sum(jp.square(moved), axis=1) + 1e-12) / step  # how fast each sole's lowest corner moves along the floor
            at = (ps.xpos[ends] - ps.xpos[pelvis]) @ ps.xmat[pelvis].reshape(3, 3)
            like = likeness(jp, ref, W, ps.qpos[J["q"]], ps.qvel[J["v"]], ps.qpos[3:7], ps.qpos[2], ps.qpos[1], ps.qvel[0:2], at, low)
            alike = sum(like.values())
            r = (
                alike                                                                       # like the motion
                + CONTACT * jp.mean(on == (ref["on"] > 0.5))                                # soles down and up when the motion's are
                + UP                                                                        # still up
                - SLIDE * jp.sum(on * jp.clip(slid, 0.0, 0.5))                              # a planted sole does not slide
                - 0.01 * jp.sum(jp.square(action - last))                                   # smooth answers
                - 0.1 * jp.mean(effort)                                                     # little of each motor: the sum of (torque / peak) squared
                + GENTLE[0] * jp.exp(-jp.square(REACH * jp.max(jp.abs(action - last))) / GENTLE[1])  # no correction jumps from the last decision to this one
            )
            if off.shape[0]:  # --apart: each named pair that ends this decision in contact
                cg = ps.contact.geom
                met = ((cg[:, None, 0] == off[None, :, 0]) & (cg[:, None, 1] == off[None, :, 1])) | ((cg[:, None, 0] == off[None, :, 1]) & (cg[:, None, 1] == off[None, :, 0]))
                r = r - APART * jp.sum(jp.any(met & (ps.contact.dist[:, None] < 0), axis=0))
            down = down_of(jp, ps.qpos[3:7])
            sound = jp.all(jp.isfinite(ps.qpos)) & jp.all(jp.isfinite(ps.qvel)) & (jp.max(jp.abs(jp.nan_to_num(ps.qvel))) < 200.0)
            fell = (-down[2] < 0.8) | (jp.abs(ps.qpos[2] - ref["z"]) > STRAY) | jp.logical_not(sound)
            reward = jp.nan_to_num(jp.where(fell, -1.0, r * step), nan=-1.0, posinf=-1.0, neginf=-1.0)
            seen = sense(ps, action, now, look(jp, M, n, (now + step / period) % 1.0)["q"])
            obs = {
                "state": jp.nan_to_num(seen + 0.02 * jax.random.normal(k2, seen.shape)),
                "privileged_state": jp.nan_to_num(jp.concatenate([seen, ps.qvel[0:3], jp.stack([ps.qpos[1] - ref["y"], ps.qpos[2] - ref["z"]]), on.astype(jp.float32), ref["on"], low])),
            }
            info.update(rng=rng, t=t + 1, last=action, corners=c)
            state.metrics.update(speed=jp.nan_to_num(ps.qvel[0]), like=jp.nan_to_num(alike), slid=jp.nan_to_num(jp.sum(on * slid)), torque=jp.nan_to_num(jp.max(hardest)),
                                 **{"in step": jp.mean(on == (ref["on"] > 0.5)), "fell": fell.astype(jp.float32)})
            return state.replace(pipeline_state=ps, obs=obs, reward=reward, done=fell.astype(jp.float32))

    return Mimic()


def paced(m, mo, R, apart=()):
    """The same for a file of strides. The asked speed moves inside each try as walk.py --ramped moves it: it
    stands, sets off, walks at a speed between the slowest and the fastest whole stride, perhaps changes to
    another, stops and stands. What it is to be like is the strides at its place in the stride and the speed
    asked. Half the copies start each try standing; the other half start it walking, each at its own place in
    the stride and its own speed, so steady walking is not only met after a start that works."""
    import jax
    import jax.numpy as jp
    from brax.envs.base import PipelineEnv, State
    from brax.io import mjcf

    J = {k: jp.array(v) for k, v in mo.items() if k != "names"}
    T = {k: jp.array(v) for k, v in R["over"].items()}
    foot, corners = (jp.array(x) for x in soles(m))
    n, step, rest, (slow, fast) = R["n"], FRAMES * DT, R["stands_at"], R["walks"]
    pose, W, nd = jp.array(R["pose"]), jp.array(weights(mo["names"])), len(mo["driven"])
    pelvis, ends = int(m.body("pelvis").id), jp.array([int(m.body(b).id) for b in R["ends"]])
    off = jp.array(apart, dtype=jp.int32).reshape(-1, 2)
    within = (jp.arange(FRAMES) + 1.0) / FRAMES

    def course(key, walking, speed):
        """What one try asks for: when it sets off, the first speed, when that may change, the second speed,
        when it stops, and the rate of each of the three ramps. A copy that starts walking is already at its first speed."""
        a, b, c, d, e, f, g = jax.random.split(key, 7)
        first = jp.where(walking, speed, jax.random.uniform(b, minval=slow, maxval=fast))
        second = jp.where(jax.random.uniform(d) < 0.5, jax.random.uniform(e, minval=slow, maxval=fast), first)
        times = jp.stack([jp.where(walking, 0.0, jax.random.uniform(a, minval=0.0, maxval=1.5)), first, jax.random.uniform(c, minval=5.0, maxval=10.0), second, jax.random.uniform(f, minval=12.0, maxval=16.0)])
        return jp.concatenate([times, jax.random.uniform(g, (3,), minval=RAMPS[0], maxval=RAMPS[1])])

    def sense(ps, last, phase, pace, ask):
        turn = 2 * jp.pi * phase
        aim = where(jp, T, n, phase + step * rate(jp, T, pace), pace, ("q",))["q"]
        return jp.concatenate([ps.qvel[3:6], down_of(jp, ps.qpos[3:7]), facing(jp, ps.qpos[3:7])[None], ask[None], pace[None], jp.stack([jp.sin(turn), jp.cos(turn), jp.sin(2 * turn), jp.cos(2 * turn)]),
                               ps.qpos[J["q"]] - pose, ps.qvel[J["v"]] * 0.05, (aim - pose)[J["driven"]], last])

    class Paced(PipelineEnv):
        def __init__(self):
            super().__init__(sys=mjcf.load_model(m), backend="mjx", n_frames=FRAMES)

        @property
        def action_size(self):
            return nd

        def reset(self, rng):
            rng, a, b, c, e, f, g = jax.random.split(rng, 7)
            walking = jax.random.uniform(f) < 0.5
            phase = jp.where(walking, jax.random.uniform(b), rest)
            ask = jp.where(walking, jax.random.uniform(g, minval=slow, maxval=fast), 0.0)
            ref = reference(jp, T, n, phase, ask, phase - DT * rate(jp, T, ask), ask, DT)
            q = jp.zeros(m.nq).at[1].set(ref["y"]).at[2].set(ref["z"] + 0.002).at[3:7].set(ref["quat"]).at[J["q"]].set(ref["q"])
            q = q.at[J["q"][J["driven"]]].add(jax.random.uniform(a, (nd,), minval=-0.02, maxval=0.02))
            qd = jp.zeros(m.nv).at[0:3].set(ref["vel"]).at[3:6].set(ref["turn"]).at[J["v"]].set(ref["qd"])
            ps = self.pipeline_init(q, qd)
            info = {
                "rng": rng, "t": jp.zeros(()), "last": jp.zeros(nd), "phase": phase, "ask": ask, "pace": ask,
                "began": jp.stack([phase, ask, walking * 1.0]),            # where this copy starts every try: place in the stride, asked speed, walking or standing
                "plan": course(c, walking, ask),
                "stiff": jax.random.uniform(e, minval=0.85, maxval=1.15),  # the hold is never exactly the hold it learned on
                "corners": corners_of(jp, ps.geom_xpos[foot], ps.geom_xmat[foot], corners),
            }
            seen = sense(ps, info["last"], phase, ask, ask)
            obs = {"state": seen, "privileged_state": jp.concatenate([seen, jp.zeros(3), jp.zeros(2), ref["on"], ref["on"], ref["low"]])}
            return State(ps, obs, jp.zeros(()), jp.zeros(()), {"speed": jp.zeros(()), "asked": jp.zeros(()), "like": jp.zeros(()), "in step": jp.zeros(()), "fell": jp.zeros(()), "slid": jp.zeros(()), "torque": jp.zeros(())}, info)

        def step(self, state, action):
            info = state.info
            fresh = (info["steps"] if "steps" in info else info["t"]) == 0  # the wrapper puts a fallen body back at its start without asking
            t, last = jp.where(fresh, 0.0, info["t"]), jp.where(fresh, 0.0, info["last"])
            rng, k1, k2, k3 = jax.random.split(info["rng"], 4)
            began = info["began"]
            phase, ask, pace = jp.where(fresh, began[0], info["phase"]), jp.where(fresh, began[1], info["ask"]), jp.where(fresh, began[1], info["pace"])
            plan = jp.where(fresh, course(k3, began[2] > 0.5, began[1]), info["plan"])  # every try has its own
            s = (t + 1) * step
            want = jp.where(s < plan[0], 0.0, jp.where(s < plan[2], plan[1], jp.where(s < plan[4], plan[3], 0.0)))
            ramp = jp.where(s < plan[2], plan[5], jp.where(s < plan[4], plan[6], plan[7])) * step
            then = ask + jp.clip(want - ask, -ramp, ramp)  # what it is asked for by the end of this decision: towards what the plan wants, no faster than the ramp it is on
            ps = state.pipeline_state
            shove = jp.where(t % 200 == 199, 1.0, 0.0) * jax.random.uniform(k1, (2,), minval=-0.3, maxval=0.3)  # every four seconds
            ps = ps.replace(qvel=ps.qvel.at[:2].add(shove))
            push = jp.zeros(m.nu).at[J["driven"]].set(REACH * action)

            def tick(carry, part):
                ps, at, pace, was, _ = carry
                to, speed = follow(jp, T, n, at, pace, ask + (then - ask) * part)
                q = where(jp, T, n, to, speed, ("q",))["q"]
                target = jp.clip(q + LEAD * (q - was) / DT + push, J["lo"], J["hi"])
                u = torque(jp, J, target, ps.qpos[J["q"]], ps.qvel[J["v"]], J["kp"] * info["stiff"])
                share = jp.abs(u / J["peak"])[J["driven"]]
                return (self._pipeline.step(self.sys, ps, u, self._debug), to, speed, q, jp.stack([at, pace])), (jp.sum(jp.square(share)), jp.max(share))

            (ps, now, pace, _, before), (effort, hardest) = jax.lax.scan(tick, (ps, phase, pace, where(jp, T, n, phase, pace, ("q",))["q"], jp.stack([phase, pace])), within)
            ref = reference(jp, T, n, now, pace, before[0], before[1], DT)
            now = jp.where(pace > 0, now % 1.0, rest)  # at no speed the clock waits at the place every start begins from
            c = corners_of(jp, ps.geom_xpos[foot], ps.geom_xmat[foot], corners)
            low = c[..., 2].min(axis=1)
            on = low < DOWN
            moved = jp.einsum("fc,fcj->fj", jax.nn.one_hot(jp.argmin(c[..., 2], axis=1), 4), c - jp.where(fresh, c, info["corners"]))[:, :2]
            slid = jp.sqrt(jp.sum(jp.square(moved), axis=1) + 1e-12) / step  # how fast each sole's lowest corner moves along the floor
            at = (ps.xpos[ends] - ps.xpos[pelvis]) @ ps.xmat[pelvis].reshape(3, 3)
            like = likeness(jp, ref, W, ps.qpos[J["q"]], ps.qvel[J["v"]], ps.qpos[3:7], ps.qpos[2], ps.qpos[1], ps.qvel[0:2], at, low)
            alike = sum(like.values())
            r = (
                alike                                                                       # like the strides
                + CONTACT * jp.mean(on == (ref["on"] > 0.5))                                # soles down and up when the strides have them so
                + UP                                                                        # still up
                - SLIDE * jp.sum(on * jp.clip(slid, 0.0, 0.5))                              # a planted sole does not slide
                - 0.01 * jp.sum(jp.square(action - last))                                   # smooth answers
                - 0.1 * jp.mean(effort)                                                     # little of each motor: the sum of (torque / peak) squared
                + GENTLE[0] * jp.exp(-jp.square(REACH * jp.max(jp.abs(action - last))) / GENTLE[1])  # no correction jumps from the last decision to this one
            )
            if off.shape[0]:  # --apart: each named pair that ends this decision in contact
                cg = ps.contact.geom
                met = ((cg[:, None, 0] == off[None, :, 0]) & (cg[:, None, 1] == off[None, :, 1])) | ((cg[:, None, 0] == off[None, :, 1]) & (cg[:, None, 1] == off[None, :, 0]))
                r = r - APART * jp.sum(jp.any(met & (ps.contact.dist[:, None] < 0), axis=0))
            down = down_of(jp, ps.qpos[3:7])
            sound = jp.all(jp.isfinite(ps.qpos)) & jp.all(jp.isfinite(ps.qvel)) & (jp.max(jp.abs(jp.nan_to_num(ps.qvel))) < 200.0)
            fell = (-down[2] < 0.8) | (jp.abs(ps.qpos[2] - ref["z"]) > STRAY) | jp.logical_not(sound)
            reward = jp.nan_to_num(jp.where(fell, -1.0, r * step), nan=-1.0, posinf=-1.0, neginf=-1.0)
            seen = sense(ps, action, now, pace, then)
            obs = {
                "state": jp.nan_to_num(seen + 0.02 * jax.random.normal(k2, seen.shape)),
                "privileged_state": jp.nan_to_num(jp.concatenate([seen, ps.qvel[0:3], jp.stack([ps.qpos[1] - ref["y"], ps.qpos[2] - ref["z"]]), on.astype(jp.float32), ref["on"], low])),
            }
            info.update(rng=rng, t=t + 1, last=action, corners=c, phase=now, ask=then, pace=pace, plan=plan)
            state.metrics.update(speed=jp.nan_to_num(ps.qvel[0]), asked=then, like=jp.nan_to_num(alike), slid=jp.nan_to_num(jp.sum(on * slid)), torque=jp.nan_to_num(jp.max(hardest)),
                                 **{"in step": jp.mean(on == (ref["on"] > 0.5)), "fell": fell.astype(jp.float32)})
            return state.replace(pipeline_state=ps, obs=obs, reward=reward, done=fell.astype(jp.float32))

    return Paced()


def save(out, params, mo, R, hidden, steps):
    """policy.json: the network as plain numbers, with the motion and everything a walk needs beside it."""
    norm, policy, _ = params
    layers = [{"w": plain(np.asarray(policy["params"][f"hidden_{i}"]["kernel"]).tolist()), "b": plain(np.asarray(policy["params"][f"hidden_{i}"]["bias"]).tolist())} for i in range(len(hidden) + 1)]
    many = "speeds" in R["over"]  # a file of strides, walked at the speed asked
    doc = {
        "format": "instar-mimic/2" if many else "instar-mimic/1", "made": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "steps": int(steps),
        "hz": round(1 / (FRAMES * DT)), "physics_dt": DT,
        **({"speeds_mps": [0.0, R["walks"][0], R["walks"][1]], "ramped_mps2": list(RAMPS), "follows_mps2": FOLLOW, "stands_at": R["stands_at"], "down_m": DOWN} if many else {"period_s": R["period"], "speed_mps": R["speed"]}),
        "reach_rad": REACH, "lead_s": LEAD,
        "sees": SEEN_ASKED if many else SEEN, "answers": "tanh of the first half of the last layer, times reach_rad, added to the motion's angle lead_s ahead for the joints listed under legs: the leg joints, and any others it was given to drive; every other joint gets the motion's angle alone",
        "joints": mo["names"], "legs": plain(mo["driven"].tolist()), "pose": plain(R["pose"].tolist()),
        "kp": plain(mo["kp"].tolist()), "kd": plain(mo["kd"].tolist()), "limit_nm": plain(mo["limit"].tolist()),
        "mean": plain(np.asarray(norm.mean["state"]).tolist()), "std": plain(np.asarray(norm.std["state"]).tolist()),
        "activation": "silu", "layers": layers, "motion": R["doc"],
    }
    (out / "policy.json").write_text(json.dumps(doc, allow_nan=False))
    return doc


def placed(mujoco, m, d, mo, ref, x=0.0, lift=0.001):
    """Puts a body where the motion is, moving as the motion moves."""
    d.qpos[:] = 0
    d.qpos[0:3] = [x, ref["y"], ref["z"] + lift]
    d.qpos[3:7] = ref["quat"]
    d.qpos[mo["q"]] = ref["q"]
    d.qvel[:] = 0
    d.qvel[0:3], d.qvel[3:6], d.qvel[mo["v"]] = ref["vel"], ref["turn"], ref["qd"]
    mujoco.mj_forward(m, d)


def play(mujoco, m, doc, seconds=20.0, gif=None, cap=1.0, margin=MARGIN, still=False, trace=None):
    """Walks a saved policy on a file with plain MuJoCo and measures what happens. With cap under 1 the knee and
    ankle motors give no more than that share of their peak, whatever the walk was learned with. With still the
    policy's answers are left out: the hold on the motion alone. trace, a dict, is filled with what happened
    tick by tick. A policy learned on a file of strides goes to play_course, up to the middle speed and back."""
    if doc.get("format") == "instar-mimic/2":
        return play_course(mujoco, m, doc, there_and_back(COURSES[1]), gif=gif, cap=cap, margin=margin, still=still, trace=trace)
    mo = motors(m)
    if mo["names"] != doc["joints"]:
        raise SystemExit("this policy was learned on other motors than this file has")
    R = motion(doc["motion"], mo["names"])
    M, n, period = R["over"], R["n"], R["period"]
    mo["limit"] = np.minimum(np.array(doc.get("limit_nm", mo["peak"])), capped(mo, cap)["limit"])  # the torque it learned with, or less
    kp, pose, legs, reach, lead = np.array(doc["kp"]), np.array(doc["pose"]), np.array(doc["legs"]), float(doc["reach_rad"]), float(doc["lead_s"])
    foot, corners = soles(m)
    pelvis, ends = int(m.body("pelvis").id), [int(m.body(b).id) for b in R["ends"]]
    m.opt.timestep = DT
    d = mujoco.MjData(m)
    placed(mujoco, m, d, mo, look(np, M, n, np.float64(0.0)))
    layers = [(np.array(l["w"]), np.array(l["b"])) for l in doc["layers"]]
    mean, std = np.array(doc["mean"]), np.array(doc["std"])
    step, last, W = FRAMES * DT, np.zeros(len(legs)), weights(mo["names"])
    used, spun, later, sq = np.zeros(m.nu), np.zeros(m.nu), np.zeros(m.nu), np.zeros(m.nu)
    past, run, longest, ticks = np.zeros(m.nu), np.zeros(m.nu), np.zeros(m.nu), 0
    was_on, landings, landed, heights, tilt, fell_at, touched = np.array([True, True]), [[], []], [], [], 0.0, None, {}
    c = corners_of(np, d.geom_xpos[foot], d.geom_xmat[foot], corners)
    was_c, was_touch, first_x = c.copy(), np.array([False, False]), c.mean(1)[:, 0].copy()
    on_floor, on_floor_abs, corner_slid, time_on = np.zeros(2), np.zeros(2), np.zeros(2), np.zeros(2)
    peak_up, clears, in_step, moves, like_sum, hist = np.zeros(2), [[], []], 0, [], {k: 0.0 for k in PAY}, []
    renderer, frames = None, []
    if gif:
        try:
            renderer, cam = mujoco.Renderer(m, 360, 480), mujoco.MjvCamera()
            cam.type, cam.trackbodyid = mujoco.mjtCamera.mjCAMERA_TRACKING, 1
            cam.distance, cam.azimuth, cam.elevation, cam.lookat[2] = 2.2, 120, -12, 0.45
        except Exception as e:
            print("cannot draw here:", e)
    for k in range(int(seconds / step)):
        phase = (k * step / period) % 1.0
        aim = look(np, M, n, np.float64((phase + step / period) % 1.0))["q"]
        turn = 2 * math.pi * phase
        obs = np.concatenate([d.qvel[3:6], down_of(np, d.qpos[3:7]), [facing(np, d.qpos[3:7])], [math.sin(turn), math.cos(turn), math.sin(2 * turn), math.cos(2 * turn)],
                              d.qpos[mo["q"]] - pose, d.qvel[mo["v"]] * 0.05, (aim - pose)[legs], last])
        h = (obs - mean) / (std + 1e-8)
        for i, (a, b) in enumerate(layers):
            h = h @ a + b
            if i < len(layers) - 1:
                h = h / (1 + np.exp(-h))
        answer = np.zeros(len(legs)) if still else np.tanh(h[: len(legs)])
        moves.append(reach * float(np.abs(answer - last).max()))
        last = answer
        push = np.zeros(m.nu)
        push[legs] = reach * last
        for tick in range(FRAMES):
            r = look(np, M, n, np.float64((phase + (tick + 1) / FRAMES * step / period) % 1.0))
            target = np.clip(r["q"] + lead * r["qd"] + push, mo["lo"], mo["hi"])
            d.ctrl[:] = torque(np, mo, target, d.qpos[mo["q"]], d.qvel[mo["v"]], kp)
            mujoco.mj_step(m, d)
            used, spun = np.maximum(used, np.abs(d.ctrl)), np.maximum(spun, np.abs(d.qvel[mo["v"]]))
            sq += np.square(d.qpos[mo["q"]] - r["q"])
            touch = np.array([False, False])
            for con in d.contact[: d.ncon]:
                b1, b2 = m.geom_bodyid[con.geom1], m.geom_bodyid[con.geom2]
                if b1 and b2:  # part on part, not on the floor
                    touched[(con.geom1, con.geom2)] = touched.get((con.geom1, con.geom2), 0) + 1
                elif con.dist < 0:
                    for f in range(2):
                        touch[f] |= foot[f] in (con.geom1, con.geom2)
            c = corners_of(np, d.geom_xpos[foot], d.geom_xmat[foot], corners)
            low, mid = c[..., 2].min(1), c.mean(1)
            for f in range(2):
                if touch[f] and was_touch[f]:
                    dx = mid[f, 0] - was_c[f].mean(0)[0]
                    on_floor[f] += dx
                    on_floor_abs[f] += abs(dx)
                    j = int(np.argmin(c[f, :, 2]))
                    corner_slid[f] += float(np.hypot(*(c[f, j, :2] - was_c[f, j, :2])))
                time_on[f] += touch[f]
            was_c, was_touch = c.copy(), touch
            peak_up = np.maximum(peak_up, low)
            if tick:
                later = np.maximum(later, np.abs(d.ctrl))  # the first tick answers the step in the target; this is the rest
            over = np.abs(d.ctrl) > margin * mo["peak"]
            past, run, ticks = past + over, np.where(over, run + 1, 0), ticks + 1
            longest = np.maximum(longest, run)
            if trace is not None:
                trace.setdefault("qpos", []).append(d.qpos.copy()); trace.setdefault("low", []).append(low.copy()); trace.setdefault("touch", []).append(touch.copy())
                trace.setdefault("share", []).append(np.abs(d.ctrl) / mo["peak"])
        ref = look(np, M, n, np.float64((phase + step / period) % 1.0))
        on = low < DOWN
        in_step += float(np.mean(on == (ref["on"] > 0.5)))
        at = (d.xpos[ends] - d.xpos[pelvis]) @ d.xmat[pelvis].reshape(3, 3)
        for key, v in likeness(np, ref, W, d.qpos[mo["q"]], d.qvel[mo["v"]], d.qpos[3:7], d.qpos[2], d.qpos[1], d.qvel[0:2], at, low).items():
            like_sum[key] += float(v)
        for f in range(2):
            if on[f] and not was_on[f]:
                landings[f].append(float(d.geom_xpos[foot[f]][0]))
                landed.append((k + 1) * step)
                clears[f].append(float(peak_up[f]))
            if on[f]:
                peak_up[f] = 0.0
        was_on = on
        heights.append(float(d.qpos[2]))
        lean = math.degrees(math.acos(max(-1.0, min(1.0, float(-down_of(np, d.qpos[3:7])[2])))))
        tilt = max(tilt, lean)
        hist.append(d.qpos[mo["q"]].copy())
        if renderer is not None and k % 2 == 0 and k * step < 12:
            renderer.update_scene(d, cam)
            frames.append(renderer.render().copy())
        if lean > 60 or d.qpos[2] < 0.5 * float(M["z"].mean()):
            fell_at = round((k + 1) * step, 2)
            break
    lasted, names = (k + 1) * step, mo["names"]
    strides = [b - a for f in range(2) for a, b in zip(landings[f], landings[f][1:])]
    w, x, y, z = d.qpos[3:7]
    kinds, far = {}, {}
    for i, nme in enumerate(names):
        kind = nme.rsplit("_", 1)[0] if nme.endswith(("_l", "_r")) else nme
        speed_share = float(spun[i] / mo["w0"][i]) if np.isfinite(mo["w0"][i]) else None
        old = kinds.get(kind, {"torque": 0.0, "speed": None, "past": 0.0, "long": 0.0, "later": 0.0})
        kinds[kind] = {"torque": round(max(old["torque"], float(used[i] / mo["peak"][i])), 3), "speed": None if speed_share is None else round(max(old["speed"] or 0.0, speed_share), 3),
                       "later": round(max(old["later"], float(later[i] / mo["peak"][i])), 3),
                       "past": round(max(old["past"], float(past[i] / max(1, ticks))), 3), "long": round(max(old["long"], float(longest[i] * DT)), 3)}
        far.setdefault(kind, []).append(float(sq[i] / max(1, ticks)))
    held = [mo["limit"][i] / mo["peak"][i] for i, nme in enumerate(names) if nme.startswith(CAPPED)]
    Q = np.array(hist)

    def against(a, b):
        """How one joint goes with another over the walk: -1 opposite ways, 1 the same way."""
        if a not in names or b not in names or len(Q) < 10:
            return None
        u, v = Q[:, names.index(a)] - Q[:, names.index(a)].mean(), Q[:, names.index(b)] - Q[:, names.index(b)].mean()
        den = float(np.sqrt((u ** 2).sum() * (v ** 2).sum()))
        return round(float((u * v).sum() / den), 2) if den > 1e-9 else None

    mid = c.mean(1)
    travel = [float(mid[f, 0] - first_x[f]) for f in range(2)]
    ups = [v for f in range(2) for v in clears[f][1:]]  # the first landing of each foot may be the start itself
    rep = {
        "motion": doc["motion"]["name"], "motion_speed_mps": R["speed"], "motion_stride_m": R["stride"], "motion_landings_per_s": round(2 / period, 2),
        **({"answers_left_out": True} if still else {}),
        "seconds": round(lasted, 2), "fell_at_s": fell_at,
        "forward_m": round(float(d.qpos[0]), 3), "sideways_m": round(float(d.qpos[1] - M["y"][0]), 3), "speed_mps": round(float(d.qpos[0]) / lasted, 3),
        "turned_deg": round(math.degrees(math.atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z))), 1),
        "height_m": round(float(np.mean(heights)), 3), "most_tilt_deg": round(tilt, 1),
        "steps": len(landings[0]) + len(landings[1]), "landings_per_s": round((len(landings[0]) + len(landings[1])) / lasted, 2),
        "stride_m": round(float(np.mean(strides)), 3) if strides else None,
        "sole_clears_mm": {"swings": len(ups), "mean": round(1000 * float(np.mean(ups)), 1) if ups else None, "least": round(1000 * float(np.min(ups)), 1) if ups else None, "most": round(1000 * float(np.max(ups)), 1) if ups else None},
        "sole_forward_while_touching_share": [round(float(on_floor[f] / travel[f]), 3) if travel[f] > 0.05 else None for f in range(2)],
        "sole_back_and_forth_while_touching_m": [round(float(v), 3) for v in on_floor_abs], "sole_forward_m": [round(v, 3) for v in travel],
        "lowest_corner_slid_m": [round(float(v), 3) for v in corner_slid], "sole_touching_share_of_time": [round(float(v / max(1, ticks)), 3) for v in time_on],
        "soles_as_the_motion_share": round(in_step / (k + 1), 3),
        "rms_deg_from_motion": {kind: round(math.degrees(math.sqrt(float(np.mean(v)))), 1) for kind, v in far.items()},
        "like_the_motion_share": {key: round(v / (k + 1) / PAY[key][0], 3) for key, v in like_sum.items()},
        "arm_against_own_leg": {"left": against("shoulder_pitch_l", "hip_pitch_l"), "right": against("shoulder_pitch_r", "hip_pitch_r")},
        "arm_swing_deg": {s: round(math.degrees(float(np.percentile(Q[:, names.index(f"shoulder_pitch_{s[0]}")], 98) - np.percentile(Q[:, names.index(f"shoulder_pitch_{s[0]}")], 2))), 1) for s in ("left", "right") if f"shoulder_pitch_{s[0]}" in names and len(Q) > 10},
        "furthest_correction_move_rad": {"mean": round(float(np.mean(moves)), 3), "p99": round(float(np.percentile(moves, 99)), 3), "most": round(float(np.max(moves)), 3)},
        "share_of_peak_torque": {kd: v["torque"] for kd, v in kinds.items()}, "share_of_no_load_speed": {kd: v["speed"] for kd, v in kinds.items()},
        "share_of_peak_torque_after_first_tick": {kd: v["later"] for kd, v in kinds.items()},
        "driven": sorted({nme.rsplit("_", 1)[0] if nme.endswith(("_l", "_r")) else nme for nme in (names[i] for i in legs)}),
        "knees_and_ankles_held_to": round(float(min(held)), 3) if held else 1.0, "margin": margin,
        "share_of_time_past_margin": {kd: v["past"] for kd, v in kinds.items()}, "longest_s_past_margin": {kd: v["long"] for kd, v in kinds.items()},
        "touched_s": {"+".join(sorted(m.geom(g).name for g in pair)): round(cnt * DT, 3) for pair, cnt in sorted(touched.items(), key=lambda kv: -kv[1])},
    }
    if frames and gif:
        from PIL import Image
        ims = [Image.fromarray(f) for f in frames]
        ims[0].save(gif, save_all=True, append_images=ims[1:], duration=int(2000 * step), loop=0, optimize=True)
    return rep


COURSES = (0.15, 0.30, 0.45)  # m/s a finished walk on a file of strides is measured at: up to each, along, down, standing; and each asked at once


def play_course(mujoco, m, doc, profile, gif=None, cap=1.0, margin=MARGIN, still=False, trace=None):
    """Walks a policy that was learned on a file of strides along a course, with plain MuJoCo, and measures what
    happens. profile is a list of (seconds, m/s): the asked speed follows straight lines between those points.
    It starts standing in the strides' standing pose, whatever is asked first. Measured over the whole course
    and over each of its stretches: standing, rising, walking, slowing."""
    when, what = [float(p[0]) for p in profile], [float(p[1]) for p in profile]
    if when != sorted(when) or when[0] != 0 or min(what) < 0:
        raise SystemExit("--profile: seconds:m/s points in order, the first at 0 s, no speed under 0")
    mo = motors(m)
    if mo["names"] != doc["joints"]:
        raise SystemExit("this policy was learned on other motors than this file has")
    R = strides(doc["motion"], mo["names"])
    T, n, rest = R["over"], R["n"], R["stands_at"]
    mo["limit"] = np.minimum(np.array(doc.get("limit_nm", mo["peak"])), capped(mo, cap)["limit"])  # the torque it learned with, or less
    kp, pose, legs, reach, lead = np.array(doc["kp"]), np.array(doc["pose"]), np.array(doc["legs"]), float(doc["reach_rad"]), float(doc["lead_s"])
    foot, corners = soles(m)
    pelvis, ends, names = int(m.body("pelvis").id), [int(m.body(b).id) for b in R["ends"]], mo["names"]
    m.opt.timestep = DT
    d = mujoco.MjData(m)
    placed(mujoco, m, d, mo, reference(np, T, n, rest, 0.0, rest, 0.0, DT))
    layers = [(np.array(l["w"]), np.array(l["b"])) for l in doc["layers"]]
    mean, std = np.array(doc["mean"]), np.array(doc["std"])
    step, last, W, phase, pace = FRAMES * DT, np.zeros(len(legs)), weights(names), rest, 0.0
    spun, sq, touched = np.zeros(m.nu), np.zeros(m.nu), {}
    share, touching, middle = [], [], []           # tick by tick: each motor's torque over its peak, which soles touch the floor, the middle of each sole
    went, leaned, apart, in_step, like_sum, moves, hist = [float(d.qpos[0])], [], [], [], {k: 0.0 for k in PAY}, [], []
    was_on, landings, peak_up = np.array([True, True]), [], np.zeros(2)  # each landing: when, which foot, where, how high its lowest corner had been
    fell_at, renderer, frames = None, None, []
    if gif:
        try:
            renderer, cam = mujoco.Renderer(m, 360, 480), mujoco.MjvCamera()
            cam.type, cam.trackbodyid = mujoco.mjtCamera.mjCAMERA_TRACKING, 1
            cam.distance, cam.azimuth, cam.elevation, cam.lookat[2] = 2.2, 120, -12, 0.45
        except Exception as e:
            print("cannot draw here:", e)
    for k in range(int(round(when[-1] / step))):
        ask, then = float(np.interp(k * step, when, what)), float(np.interp((k + 1) * step, when, what))
        aim = where(np, T, n, phase + step * rate(np, T, pace), pace, ("q",))["q"]
        turn = 2 * math.pi * phase
        obs = np.concatenate([d.qvel[3:6], down_of(np, d.qpos[3:7]), [facing(np, d.qpos[3:7])], [ask], [pace], [math.sin(turn), math.cos(turn), math.sin(2 * turn), math.cos(2 * turn)],
                              d.qpos[mo["q"]] - pose, d.qvel[mo["v"]] * 0.05, (aim - pose)[legs], last])
        h = (obs - mean) / (std + 1e-8)
        for i, (a, b) in enumerate(layers):
            h = h @ a + b
            if i < len(layers) - 1:
                h = h / (1 + np.exp(-h))
        answer = np.zeros(len(legs)) if still else np.tanh(h[: len(legs)])
        moves.append(reach * float(np.abs(answer - last).max()))
        last = answer
        push = np.zeros(m.nu)
        push[legs] = reach * last
        at, was = phase, where(np, T, n, phase, pace, ("q",))["q"]
        for tick in range(FRAMES):
            before, asked = (at, pace), ask + (then - ask) * (tick + 1) / FRAMES
            at, pace = (float(v) for v in follow(np, T, n, at, pace, asked))
            q = where(np, T, n, at, pace, ("q",))["q"]
            target = np.clip(q + lead * (q - was) / DT + push, mo["lo"], mo["hi"])
            was = q
            d.ctrl[:] = torque(np, mo, target, d.qpos[mo["q"]], d.qvel[mo["v"]], kp)
            mujoco.mj_step(m, d)
            spun = np.maximum(spun, np.abs(d.qvel[mo["v"]]))
            sq += np.square(d.qpos[mo["q"]] - q)
            touch = np.array([False, False])
            for con in d.contact[: d.ncon]:
                b1, b2 = m.geom_bodyid[con.geom1], m.geom_bodyid[con.geom2]
                if b1 and b2:  # part on part, not on the floor
                    touched[(con.geom1, con.geom2)] = touched.get((con.geom1, con.geom2), 0) + 1
                elif con.dist < 0:
                    for f in range(2):
                        touch[f] |= foot[f] in (con.geom1, con.geom2)
            c = corners_of(np, d.geom_xpos[foot], d.geom_xmat[foot], corners)
            low = c[..., 2].min(1)
            peak_up = np.maximum(peak_up, low)
            share.append(np.abs(d.ctrl) / mo["peak"]); touching.append(touch); middle.append(c.mean(1))
            if trace is not None:
                trace.setdefault("qpos", []).append(d.qpos.copy()); trace.setdefault("low", []).append(low.copy()); trace.setdefault("asked", []).append(asked); trace.setdefault("pace", []).append(pace); trace.setdefault("place", []).append(at % 1.0)
        ref = reference(np, T, n, at, pace, before[0], before[1], DT)
        phase = at % 1.0 if pace > 0 else rest
        on = low < DOWN
        in_step.append(float(np.mean(on == (ref["on"] > 0.5))))
        ends_at = (d.xpos[ends] - d.xpos[pelvis]) @ d.xmat[pelvis].reshape(3, 3)
        for key, v in likeness(np, ref, W, d.qpos[mo["q"]], d.qvel[mo["v"]], d.qpos[3:7], d.qpos[2], d.qpos[1], d.qvel[0:2], ends_at, low).items():
            like_sum[key] += float(v)
        for f in range(2):
            if on[f] and not was_on[f]:
                landings.append(((k + 1) * step, f, float(d.geom_xpos[foot[f]][0]), float(peak_up[f])))
            if on[f]:
                peak_up[f] = 0.0
        was_on = on
        went.append(float(d.qpos[0]))
        leaned.append(math.degrees(math.acos(max(-1.0, min(1.0, float(-down_of(np, d.qpos[3:7])[2]))))))
        apart.append(float(abs(c.mean(1)[0, 1] - c.mean(1)[1, 1])))
        hist.append(d.qpos[mo["q"]].copy())
        if renderer is not None and k % 2 == 0:
            renderer.update_scene(d, cam)
            frames.append(renderer.render().copy())
        if leaned[-1] > 60 or d.qpos[2] < 0.5 * float(T["z"][0].mean()):
            fell_at = round((k + 1) * step, 2)
            break
    lasted = (k + 1) * step
    A, touching, middle, went, leaned = np.array(share), np.array(touching), np.array(middle), np.array(went), np.array(leaned)
    ticks = len(A)
    t, first = np.arange(ticks) * DT, (np.arange(ticks) % FRAMES) == 0  # the first tick of a decision answers the step in the correction
    both = np.vstack([[False, False], touching[1:] & touching[:-1]])
    along = np.vstack([np.zeros((1, 2)), np.diff(middle[:, :, 0], axis=0)]) * both       # how far each sole's middle went forward in a tick it was touching through
    limit = mo["limit"] / mo["peak"]
    kind = [nme.rsplit("_", 1)[0] if nme.endswith(("_l", "_r")) else nme for nme in names]
    by_kind = lambda f: {kd: round(max(float(f(i)) for i in range(m.nu) if kind[i] == kd), 3) for kd in dict.fromkeys(kind)}
    hip = [i for i, nme in enumerate(names) if nme.startswith("hip_pitch")]
    ankle = [i for i, nme in enumerate(names) if nme.startswith("ankle_pitch")]

    def measured(sel, i0, i1, walks=False, stands=False):
        """One stretch: sel picks its ticks, i0 to i1 are its decisions."""
        if not sel.any() or i1 <= i0:
            return None
        t0, t1 = i0 * step, i1 * step
        ix = np.where(sel)[0]
        way = middle[ix[-1], :, 0] - middle[ix[0], :, 0]
        H, lands = A[sel][:, hip], [l for l in landings if t0 < l[0] <= t1]
        out = {
            "forward_m": round(float(went[i1] - went[i0]), 3), "most_tilt_deg": round(float(leaned[i0:i1].max()), 1), "most_tilt_at_s": round(float((i0 + int(np.argmax(leaned[i0:i1]))) * step), 2),
            "sole_forward_while_touching_share": [round(float(along[sel][:, f].sum() / way[f]), 3) if way[f] > 0.05 else None for f in range(2)],
            "sole_forward_m": [round(float(v), 3) for v in way], "sole_back_and_forth_while_touching_m": [round(float(np.abs(along[sel][:, f]).sum()), 3) for f in range(2)],
            "ankle_pitch_at_its_hold_share_of_time": round(max(float(np.mean(A[sel][:, i] >= limit[i] - 1e-3)) for i in ankle), 3),
            "hip_pitch_top_tick": round(float(H.max()), 3), "hip_pitch_outside_first_ticks": round(float(H[~first[sel]].max()), 3),
            "hip_pitch_ticks_past_half_outside_first": int((H[~first[sel]].max(axis=1) > 0.5).sum()), "ticks_outside_first": int((~first[sel]).sum()),
            "soles_as_the_strides_share": round(float(np.mean(in_step[i0:i1])), 3), "feet_came_down": len(lands),
        }
        if walks and t1 - t0 >= 2:
            same = [b[2] - a[2] for f in range(2) for a, b in zip([l for l in lands if l[1] == f], [l for l in lands if l[1] == f][1:])]
            ups = [l[3] for l in lands]
            out.update(speed_mps=round(float(went[i1] - went[i0]) / (t1 - t0), 3), landings_per_s=round(len(lands) / (t1 - t0), 2), stride_m=round(float(np.mean(same)), 3) if same else None,
                       sole_clears_mm={"swings": len(ups), "mean": round(1000 * float(np.mean(ups)), 1) if ups else None, "least": round(1000 * float(np.min(ups)), 1) if ups else None, "most": round(1000 * float(np.max(ups)), 1) if ups else None})
        if stands:
            out.update(last_came_down_at_s=round(max(l[0] for l in lands), 2) if lands else None, soles_apart_mm=round(1000 * float(np.mean(apart[max(i0, i1 - 50):i1])), 1))
        return out

    parts = []
    for (t0, v0), (t1, v1) in zip(profile, profile[1:]):
        it = "stands" if v0 == 0 and v1 == 0 else "rises" if v1 > v0 else "slows" if v1 < v0 else "walks"
        i0, i1 = int(round(t0 / step)), min(int(round(t1 / step)), k + 1)
        if it == "walks" and t1 - t0 >= 4:  # the first second at a speed still belongs to getting there
            i0 += int(round(1.0 / step))
        got = measured((t >= i0 * step) & (t < i1 * step), i0, i1, walks=it == "walks", stands=it == "stands")
        if got:
            parts.append({"it": it, "from_s": round(i0 * step, 2), "to_s": round(i1 * step, 2), "asked_mps": [v0, v1], **got})
    w, x, y, z = d.qpos[3:7]
    Q = np.array(hist)
    whole = measured(np.ones(ticks, bool), 0, k + 1)
    rep = {
        "strides": doc["motion"]["name"], "asked_at_s": [list(p) for p in profile], **({"answers_left_out": True} if still else {}),
        "seconds": round(lasted, 2), "fell_at_s": fell_at, "sideways_m": round(float(d.qpos[1]), 3),
        "turned_deg": round(math.degrees(math.atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z))), 1), **whole,
        "hip_pitch_top_tick_at_s": round(float(t[int(np.argmax(A[:, hip].max(axis=1)))]), 3),
        "rms_deg_from_strides": by_kind(lambda i: math.degrees(math.sqrt(sq[i] / ticks))),
        "like_the_strides_share": {key: round(v / (k + 1) / PAY[key][0], 3) for key, v in like_sum.items()},
        "furthest_correction_move_rad": {"mean": round(float(np.mean(moves)), 3), "p99": round(float(np.percentile(moves, 99)), 3), "most": round(float(np.max(moves)), 3)},
        "share_of_peak_torque": by_kind(lambda i: A[:, i].max()), "share_of_peak_torque_after_first_tick": by_kind(lambda i: A[~first][:, i].max()),
        "share_of_no_load_speed": by_kind(lambda i: spun[i] / mo["w0"][i] if np.isfinite(mo["w0"][i]) else 0.0),
        "share_of_time_at_what_it_may_give": by_kind(lambda i: np.mean(A[:, i] >= limit[i] - 1e-3)),
        "driven": sorted({kind[i] for i in legs}), "knees_and_ankles_held_to": round(float(min(limit[i] for i in range(m.nu) if names[i].startswith(CAPPED))), 3), "margin": margin,
        "share_of_time_past_margin": by_kind(lambda i: np.mean(A[:, i] > margin)),
        "arm_swing_deg": {s: round(math.degrees(float(np.percentile(Q[:, names.index(f"shoulder_pitch_{s[0]}")], 98) - np.percentile(Q[:, names.index(f"shoulder_pitch_{s[0]}")], 2))), 1) for s in ("left", "right") if f"shoulder_pitch_{s[0]}" in names and len(Q) > 10},
        "touched_s": {"+".join(sorted(m.geom(g).name for g in pair)): round(cnt * DT, 3) for pair, cnt in sorted(touched.items(), key=lambda kv: -kv[1])},
        "stretches": parts,
    }
    if trace is not None:
        trace.update(share=A, touching=touching, middle=middle, landings=landings, leaned=leaned, went=went)
    if frames and gif:
        from PIL import Image
        ims = [Image.fromarray(f) for f in frames]
        ims[0].save(gif, save_all=True, append_images=ims[1:], duration=int(2000 * step), loop=0, optimize=True)
    return rep


def courses(mujoco, path, doc, cap=1.0, margin=MARGIN, still=False, gif=None):
    """A policy learned on a file of strides on the courses it is measured on: to each speed and back, each speed
    asked at once, and standing."""
    fresh = lambda: mujoco.MjModel.from_xml_path(str(path))
    go = lambda profile, g=None: play_course(mujoco, fresh(), doc, profile, gif=g, cap=cap, margin=margin, still=still)
    return {"walks": [go(there_and_back(v), gif if v == COURSES[1] else None) for v in COURSES],
            "asked_at_once": [go([(0.0, v), (20.0, v)]) for v in COURSES],
            "stands": [go([(0.0, 0.0), (20.0, 0.0)])]}


def along_a_course(mujoco, m, mo, R, profile, rest=None, held=True):
    """The strides themselves followed exactly along a course, no physics: how far they move the two soles
    against each other along the floor while they have the lowest corner of both on it, for each kind of
    stretch. A stride of the file does not, but for about a millimetre each time a sole lands or leaves; one
    that grows or shrinks while both are down would. With held False the speed the strides are at is the asked
    speed itself at every tick, as it would be without follow()."""
    T, n, step = R["over"], R["n"], FRAMES * DT
    rest = R["stands_at"] if rest is None else rest
    foot, corners = soles(m)
    d, when, what = mujoco.MjData(m), [p[0] for p in profile], [p[1] for p in profile]
    phase, pace, x, was, moved = rest, 0.0, 0.0, None, {}
    for k in range(int(round(when[-1] / step))):
        ask, then = float(np.interp(k * step, when, what)), float(np.interp((k + 1) * step, when, what))
        at = phase
        for tick in range(FRAMES):
            before, asked = (at, pace), ask + (then - ask) * (tick + 1) / FRAMES
            at, pace = (float(v) for v in follow(np, T, n, at, pace, asked)) if held else (at + DT * float(rate(np, T, asked)), asked)
            x += float(reference(np, T, n, at, pace, before[0], before[1], DT)["vel"][0]) * DT
        ref = where(np, T, n, at, pace)
        placed(mujoco, m, d, mo, dict(ref, vel=0.0, turn=0.0, qd=0.0), x=x, lift=0.0)
        c = corners_of(np, d.geom_xpos[foot], d.geom_xmat[foot], corners)
        it = next(("stands" if v0 == 0 and v1 == 0 else "rises" if v1 > v0 else "slows" if v1 < v0 else "walks") for (t0, v0), (t1, v1) in zip(profile, profile[1:]) if t0 <= k * step < t1)
        j = np.argmin(c[..., 2], axis=1)
        if was is not None and max(c[0, j[0], 2], c[1, j[1], 2], was[0, j[0], 2], was[1, j[1], 2]) < 0.001:
            moved[it] = moved.get(it, 0.0) + abs(float((c[0, j[0], 0] - c[1, j[1], 0]) - (was[0, j[0], 0] - was[1, j[1], 0])))
        was, phase = c, (at % 1.0 if pace > 0 else rest)
    return {it: round(1000 * v, 1) for it, v in moved.items()}


def check_strides(a, mujoco):
    """A file of strides, nothing learned. At each of its speeds and between them: what it earns where it is
    exactly followed, and where the body's soles then are. Along a course with a start and a stop: how far the
    strides themselves move a sole along the floor while they have it down. And what the hold on the strides
    alone does on the courses."""
    m = mujoco.MjModel.from_xml_path(a.model)
    mo = capped(motors(m), a.cap)
    R = strides(a.motion, mo["names"])
    T, n, W, rest = R["over"], R["n"], weights(mo["names"]), R["stands_at"]
    foot, corners = soles(m)
    pelvis, ends = int(m.body("pelvis").id), [int(m.body(b).id) for b in R["ends"]]
    d, rows = mujoco.MjData(m), []
    speeds = [float(v) for v in T["speeds"]]
    for ask in sorted(speeds + [0.5 * (u + v) for u, v in zip(speeds, speeds[1:])]):
        per = float(rate(np, T, ask))
        least, total, down, up = {k: 1.0 for k in PAY}, [], [], []
        for i in range(n):
            ref = reference(np, T, n, i / n, ask, i / n - DT * per, ask, DT)
            placed(mujoco, m, d, mo, ref, lift=0.0)
            c = corners_of(np, d.geom_xpos[foot], d.geom_xmat[foot], corners)
            low = c[..., 2].min(1)
            at = (d.xpos[ends] - d.xpos[pelvis]) @ d.xmat[pelvis].reshape(3, 3)
            like = likeness(np, ref, W, d.qpos[mo["q"]], d.qvel[mo["v"]], d.qpos[3:7], d.qpos[2], d.qpos[1], d.qvel[0:2], at, low)
            for key, v in like.items():
                least[key] = min(least[key], float(v) / PAY[key][0])
            total.append(sum(like.values()) + CONTACT * float(np.mean((low < DOWN) == (ref["on"] > 0.5))) + UP + GENTLE[0])
            for f in range(2):
                (down if ref["on"][f] > 0.5 else up).append(float(low[f]))
        rows.append({"asked_mps": round(ask, 4), "a_stride_of_the_file": ask in speeds, "strides_per_s": round(per, 4), "stride_m": round(ask / per, 4) if per else 0.0,
                     "followed_exactly_it_earns": {"least": round(min(total), 3), "mean": round(float(np.mean(total)), 3)}, "least_share_of_each": {key: round(v, 3) for key, v in least.items()},
                     "sole_lowest_corner_mm": {"down": [round(1000 * min(down), 2), round(1000 * max(down), 2)], "up": [round(1000 * min(up), 2), round(1000 * max(up), 2)] if up else None}})
    out = {"strides": R["doc"]["name"], "stands_at": rest, "walks_mps": list(R["walks"]), "most_one_decision_can_earn": round(MOST, 3), "at_each_speed": rows}
    out["the_strides_along_a_course"] = [{"to_mps": v, "two_soles_the_strides_have_on_the_floor_are_moved_against_each_other_mm": along_a_course(mujoco, m, mo, R, there_and_back(v)),
                                          "the_same_if_the_strides_were_at_the_asked_speed_at_every_tick": along_a_course(mujoco, m, mo, R, there_and_back(v), held=False)} for v in COURSES]
    doc = {"format": "instar-mimic/2", "joints": mo["names"], "legs": mo["driven"].tolist(), "pose": R["pose"].tolist(), "kp": mo["kp"].tolist(), "limit_nm": mo["limit"].tolist(), "reach_rad": REACH, "lead_s": LEAD,
           "mean": [0.0], "std": [1.0], "layers": [], "motion": R["doc"]}
    held = courses(mujoco, a.model, doc, cap=a.cap, still=True)
    out["hold_on_the_strides_alone"] = [{"asked_at_s": r["asked_at_s"], "fell_at_s": r["fell_at_s"], "forward_m": r["forward_m"], "most_tilt_deg": r["most_tilt_deg"]} for r in held["stands"] + held["walks"]]
    print(json.dumps(out, indent=1))
    return out


def check(a, mujoco):
    """The motion itself, nothing learned: what it earns where it is exactly followed, and what the hold on it
    alone does from sixteen places in the stride."""
    if json.loads(Path(a.motion).read_text()).get("format") == "instar-motion/2":
        return check_strides(a, mujoco)
    m = mujoco.MjModel.from_xml_path(a.model)
    mo = capped(motors(m), a.cap)
    R = motion(a.motion, mo["names"])
    M, n, W = R["over"], R["n"], weights(mo["names"])
    foot, corners = soles(m)
    pelvis, ends = int(m.body("pelvis").id), [int(m.body(b).id) for b in R["ends"]]
    d, least, total, low_on, low_off = mujoco.MjData(m), {k: 1.0 for k in PAY}, [], [], []
    for i in range(n):
        ref = look(np, M, n, np.float64(i / n))
        placed(mujoco, m, d, mo, ref, lift=0.0)
        c = corners_of(np, d.geom_xpos[foot], d.geom_xmat[foot], corners)
        low = c[..., 2].min(1)
        at = (d.xpos[ends] - d.xpos[pelvis]) @ d.xmat[pelvis].reshape(3, 3)
        like = likeness(np, ref, W, d.qpos[mo["q"]], d.qvel[mo["v"]], d.qpos[3:7], d.qpos[2], d.qpos[1], d.qvel[0:2], at, low)
        for k, v in like.items():
            least[k] = min(least[k], float(v) / PAY[k][0])
        total.append(sum(like.values()) + CONTACT * float(np.mean((low < DOWN) == (ref["on"] > 0.5))) + UP + GENTLE[0])
        (low_on if ref["on"][0] > 0.5 else low_off).append(float(low[0]))
    out = {"motion": R["doc"]["name"], "period_s": R["period"], "speed_mps": R["speed"], "most_one_decision_can_earn": round(MOST, 3),
           "followed_exactly_it_earns": {"least": round(min(total), 3), "mean": round(float(np.mean(total)), 3)},
           "least_share_of_each": {k: round(v, 3) for k, v in least.items()},
           "left_sole_lowest_corner_mm": {"planted": [round(1000 * min(low_on), 2), round(1000 * max(low_on), 2)], "swinging": [round(1000 * min(low_off), 2), round(1000 * max(low_off), 2)]}}
    starts = []
    for s in range(16):  # the hold on the motion alone, no policy: how long each start lasts before a try would end
        mm = mujoco.MjModel.from_xml_path(a.model)
        mm.opt.timestep = DT
        dd = mujoco.MjData(mm)
        placed(mujoco, mm, dd, mo, look(np, M, n, np.float64(s / 16)))
        lasted, worst = None, 0.0
        for k in range(int(3.0 / DT)):
            r = look(np, M, n, np.float64((s / 16 + (k + 1) * DT / R["period"]) % 1.0))
            dd.ctrl[:] = torque(np, mo, np.clip(r["q"] + LEAD * r["qd"], mo["lo"], mo["hi"]), dd.qpos[mo["q"]], dd.qvel[mo["v"]], mo["kp"])
            mujoco.mj_step(mm, dd)
            worst = max(worst, float(np.abs(dd.qvel).max()))
            if not np.all(np.isfinite(dd.qpos)) or -down_of(np, dd.qpos[3:7])[2] < 0.8 or abs(dd.qpos[2] - r["z"]) > STRAY:
                lasted = round((k + 1) * DT, 2)
                break
        starts.append({"from": round(s / 16, 3), "ended_at_s": lasted, "forward_m": round(float(dd.qpos[0]), 3), "fastest_rad_s": round(worst, 1)})
    out["hold_on_the_motion_alone_3_s"] = starts
    print(json.dumps(out, indent=1))
    return out


def learn(a, mujoco):
    import functools

    import jax
    jax.config.update("jax_default_matmul_precision", "highest")  # the default is too coarse for the contact solver on some cards
    from brax.training.agents.ppo import networks, train as ppo

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    written = mujoco.MjModel.from_xml_path(a.model)
    touching = [p for p in a.touching.split(",") if p]
    m = for_learning(mujoco, a.model, touching)
    mo = driving(capped(motors(m), a.cap), a.also.split(","))
    R = motion(a.motion, mo["names"])
    many = "speeds" in R["over"]  # a file of strides: it learns to stand, start, walk at the speed asked, and stop
    print(f"{m.nu} motors, {len(mo['driven'])} of them driven, {m.body_mass.sum():.3f} kg, on {jax.devices()[0]}")
    if many:
        print(f"the strides: {R['doc']['name']}, from {json.dumps(R['doc'].get('from', {}).get('trials'))}: " + ", ".join(
            "standing" if not s["speed_mps"] else f"{s['stride_m']:g} m every {s['period_s']:g} s at {s['speed_mps']:g} m/s" + ("" if s.get("grown", 1.0) >= 1.0 else f" ({s['grown']:g} of the slowest)") for s in R["doc"]["strides"]), flush=True)
        print(f"the asked speed moves inside each try: it stands, sets off, walks at {R['walks'][0]:g} to {R['walks'][1]:g} m/s, may change, stops and stands, at {RAMPS[0]:g} to {RAMPS[1]:g} m/s a second; "
              f"half the copies start a try standing, half walking; standing, its clock waits at {R['stands_at']:g} of the stride", flush=True)
    else:
        print(f"the motion: {R['doc']['name']}, a stride of {R['stride']:g} m every {R['period']:g} s, {R['speed']:g} m/s, from {json.dumps(R['doc'].get('from', {}).get('trials'))}", flush=True)
    print(f"one decision can earn {MOST:g}: " + ", ".join(f"{k} {v[0]:g}" for k, v in PAY.items()) + f", soles in step {CONTACT:g}, corrections that do not jump {GENTLE[0]:g}, still up {UP:g}", flush=True)
    if m.npair:
        print("while it learns these may meet: " + ", ".join(f"{m.geom(int(m.pair_geom1[i])).name}+{m.geom(int(m.pair_geom2[i])).name}" for i in range(m.npair)), flush=True)
    if a.cap < 1:
        print(f"knees and ankles held to {a.cap:.0%} of their peak: " + ", ".join(f"{n} {l:g} N m" for n, l, p in zip(mo["names"], mo["limit"], mo["peak"]) if l < p and n.endswith("_l")), flush=True)
    apart, parts = [], {m.geom(g).name for g in range(m.ngeom)}
    for pair in (p for p in a.apart.split(",") if p):
        if pair not in touching:
            raise SystemExit(f"--apart {pair}: name it under --touching as well, or the two pass through each other while it learns")
        x, _, y = pair.partition("+")
        apart += [(int(m.geom(one).id), int(m.geom(other).id)) for one, other in ([(x, y)] if {x, y} <= parts else [(x + side, y + side) for side in ("_l", "_r")])]
    if apart:
        print(f"these are to stay off each other, at a cost of {APART:g} for every decision that ends with a pair in contact: " + ", ".join(f"{m.geom(x).name}+{m.geom(y).name}" for x, y in apart), flush=True)
    env = environment(m, mo, R, apart)
    hidden = (256, 128, 128)
    if a.smoke:
        a.steps, a.envs = 20_000, 8
    began, curve, kept = time.time(), [], {}

    class Enough(Exception):
        pass

    def keep(steps, make_policy, params):
        kept.update(params=params, steps=steps)
        save(out, params, mo, R, hidden, steps)

    def progress(steps, metrics):
        n = max(1.0, float(metrics.get("eval/avg_episode_length", 1.0)))
        row = {"steps": int(steps), "reward": round(float(metrics.get("eval/episode_reward", 0.0)), 3), "stayed_up_s": round(n * FRAMES * DT, 2),
               "speed_mps": round(float(metrics.get("eval/episode_speed", 0.0)) / n, 3), **({"asked_mps": round(float(metrics.get("eval/episode_asked", 0.0)) / n, 3)} if many else {}),
               "like": round(float(metrics.get("eval/episode_like", 0.0)) / n / sum(v[0] for v in PAY.values()), 3),
               "in_step": round(float(metrics.get("eval/episode_in step", 0.0)) / n, 3), "slid_mps": round(float(metrics.get("eval/episode_slid", 0.0)) / n, 3),
               "hardest_share": round(float(metrics.get("eval/episode_torque", 0.0)) / n, 3), "minutes": round((time.time() - began) / 60, 1)}
        curve.append(row)
        print(json.dumps(row), flush=True)
        (out / "curve.json").write_text(json.dumps(curve))
        if a.minutes and row["minutes"] > a.minutes:
            raise Enough

    factory = functools.partial(networks.make_ppo_networks, policy_hidden_layer_sizes=hidden, value_hidden_layer_sizes=(512, 256, 128), policy_obs_key="state", value_obs_key="privileged_state")
    try:
        ppo.train(
            environment=env, num_timesteps=a.steps, num_envs=a.envs, episode_length=1000, unroll_length=20,
            batch_size=min(256, a.envs), num_minibatches=max(1, min(32, a.envs // 8)), num_updates_per_batch=4,
            learning_rate=3e-4, entropy_cost=a.entropy, discounting=0.97, reward_scaling=1.0, max_grad_norm=1.0, normalize_observations=True,
            network_factory=factory, seed=a.seed, num_evals=2 if a.smoke else 21, num_eval_envs=min(128, a.envs), deterministic_eval=True,
            progress_fn=progress, policy_params_fn=keep, randomization_fn=shaken(jax),
        )
    except Enough:
        print(f"stopped at {a.minutes:g} minutes, keeping what it had learned by then")
    doc = save(out, kept["params"], mo, R, hidden, kept["steps"])
    if many:  # measured the way it learned: from standing, up, along, down, standing. Each speed asked at once beside it, and standing
        rep = courses(mujoco, a.model, doc, gif=out / "walk.gif")
        if a.cap > MARGIN:
            rep["held_to_margin"] = courses(mujoco, a.model, doc, cap=MARGIN)["walks"]
    else:
        rep = {"walks": [play(mujoco, written, doc, gif=out / "walk.gif")]}
        if a.cap > MARGIN:
            rep["held_to_margin"] = [play(mujoco, written, doc, cap=MARGIN)]
    rep.update(learned_steps=int(kept["steps"]), copies=a.envs, met_while_learning=["soles+floor"] + touching, kept_apart=[f"{m.geom(x).name}+{m.geom(y).name}" for x, y in apart],
               paid_for={**{k: list(v) for k, v in PAY.items()}, "soles_in_step": CONTACT, "corrections_that_do_not_jump": list(GENTLE), "still_up": UP, "sliding_sole_per_mps": -SLIDE},
               minutes=round((time.time() - began) / 60, 1), device=str(jax.devices()[0]), curve=curve)
    (out / "report.json").write_text(json.dumps(rep, indent=1))
    for walk in rep["walks"] + rep.get("asked_at_once", []) + rep.get("stands", []) + rep.get("held_to_margin", []):
        print(json.dumps(walk))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("model")
    ap.add_argument("motion", nargs="?", help="a motion file: one stride fitted to this body, or a file of strides from standing to the fastest")
    ap.add_argument("--out", default="out/mimic")
    ap.add_argument("--steps", type=int, default=150_000_000)
    ap.add_argument("--envs", type=int, default=4096, help="copies of the body walking at once")
    ap.add_argument("--minutes", type=float, default=0, help="stop learning after this long and keep what there is")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--entropy", type=float, default=5e-3, help="how much it is paid for still trying other answers")
    ap.add_argument("--cap", type=float, default=1.0, help="the share of its peak torque a knee or ankle motor may give, 0.4 for 40%%; with --play it holds a saved walk back")
    ap.add_argument("--also", default="", help="more motors for it to drive beside the legs, by the start of their names: waist,shoulder,elbow")
    ap.add_argument("--touching", default="", help="parts that may meet while it learns, beside soles and floor: hand+thigh,fore+thigh")
    ap.add_argument("--apart", default="", help="pairs from --touching that are to stay off each other while it learns: hand+thigh")
    ap.add_argument("--margin", type=float, default=MARGIN, help="with --play: the share of its peak past which a motor's time is counted")
    ap.add_argument("--seconds", type=float, default=20.0, help="with --play: how long it walks")
    ap.add_argument("--still", action="store_true", help="with --play: leave the policy's answers out, the hold on the motion alone")
    ap.add_argument("--profile", default="", help="with --play, for a policy learned on a file of strides: the asked speed over time as seconds:m/s points, 0:0,1:0,3:0.45,14:0.45,16:0,20:0; straight lines between them")
    ap.add_argument("--smoke", action="store_true", help="a few seconds of learning, to see that everything runs")
    ap.add_argument("--check", action="store_true", help="nothing learned: the motion itself through what is paid for, and the hold on it alone")
    ap.add_argument("--play", help="a policy.json: walk it on the model and print the measurements")
    a = ap.parse_args()
    try:
        import mujoco
    except ImportError:
        raise SystemExit("pip install mujoco")
    if a.play:
        doc = json.loads(Path(a.play).read_text())
        if doc.get("format") == "instar-mimic/2":  # along the course named, or on all the courses it is measured on
            profile = [tuple(float(x) for x in p.split(":")) for p in a.profile.split(",") if p]
            gif = Path(a.out) / "walk.gif" if a.out != "out/mimic" else None
            print(json.dumps(play_course(mujoco, mujoco.MjModel.from_xml_path(a.model), doc, profile, gif=gif, cap=a.cap, margin=a.margin, still=a.still) if profile
                             else courses(mujoco, a.model, doc, cap=a.cap, margin=a.margin, still=a.still, gif=gif), indent=1))
            return
        print(json.dumps(play(mujoco, mujoco.MjModel.from_xml_path(a.model), doc, seconds=a.seconds, gif=Path(a.out) / "walk.gif" if a.out != "out/mimic" else None, cap=a.cap, margin=a.margin, still=a.still), indent=1))
        return
    if not a.motion:
        raise SystemExit("name a motion file after the model, for example motions/human-walk-056.json")
    if a.check:
        check(a, mujoco)
        return
    try:
        learn(a, mujoco)
    except ImportError as e:
        raise SystemExit(f"{e}. Learning needs: pip install jax mujoco-mjx brax pillow")


if __name__ == "__main__":
    main()
