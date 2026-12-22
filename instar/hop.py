"""Teaches a body model a small hop on the spot. This is what is run when a jump is asked for.

    python -m instar.hop written/sim/instar.xml --out out/hop --push 1.5 --shown 1   # the real run, on a graphics card
    python -m instar.hop written/sim/instar.xml --out out/try --smoke                # seconds, on anything: proves the loop
    python -m instar.hop written/sim/instar.xml --play out/hop/policy.json           # hop a saved policy, learn nothing
    python -m instar.hop written/sim/instar.xml --play out/hop/policy.json --cap 0.4 # the same hop, knees and ankles held to 40% of their peak

It learns the way walk.py does, with the same motors and the same limits: each one follows its target
with a position hold and gives no more than its peak torque, falling to nothing at its no-load speed.
Nothing is held back while it learns, because the point of a hop is to see how much of each motor it takes.

A clock runs through one hop every 1.6 seconds. For the first part the body stands still. Then it may
crouch. Around the middle both soles are asked to be off the floor, following the arc of a body thrown
up to the height asked for (2 to 5 cm under the soles). Then it lands and stands still again. The policy
sees what walk.py's sees, with the height asked in place of the speed.

Left to that alone it learns to stand still: nothing tells it that going up starts with going down.
Two things can be added. --push pays for rising fast in the last moments on the floor. --shown pays for
staying near a crouch and a push written by hand and played once before the learning starts. That
written one leaves the floor by under 2 cm; how high to go and how to land it learns itself.

What comes out is hopped on the file as it was written, legs colliding, on plain MuJoCo, and measured:
how many hops, how far the soles and the pelvis really rose, how long it was in the air, whether it
fell, how much of each motor it used, and for what share of the time each motor was asked for more
torque than it can give. Then the same hop is measured again with the knee and ankle motors held back,
without learning it again, to see what is left of it.

    policy.json   the network and everything needed to run it; numpy is enough
    report.json   the hops measured, and how the learning went
    hop.gif       the hops, where the machine can draw
"""
import argparse
import json
import math
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

try:
    from .walk import CAPPED, DOWN, DT, FRAMES, feet, for_learning, motors, plain, shaken, soles, standing, torque
except ImportError:  # run as a plain file with walk.py beside it, as on a rented machine
    from walk import CAPPED, DOWN, DT, FRAMES, feet, for_learning, motors, plain, shaken, soles, standing, torque

PERIOD = 1.6                # seconds from one hop to the next
HEIGHTS = (0.02, 0.05)      # m under the soles it is asked for while learning
HELD = (0.8, 0.6, 0.4)      # the shares of their peak the knees and ankles are held to when the hop is measured again
UNIT = 0.05                 # the height is shown to the policy as a share of this
REACH = 0.9                 # rad a target may sit from the standing pose: a crouch needs more than a step
CALM = (0.22, 0.80)         # before the first and after the second share of the period it stands still
G = 9.81
SEEN = "turning(3) down(3) turned from the way asked, rad(1) asked height / 0.05 m(1) hop clock sin cos(2) joint angles from the pose(n) joint speeds*0.05(n) last answer(legs)"


def plan(xp, clock, ask):
    """Where in a hop the clock is: in the air or not, how high the soles should be, and whether to stand still."""
    half = xp.sqrt(8.0 * ask / G) / PERIOD / 2.0  # half the share of the period a body thrown that high is in the air
    x = (clock - 0.5) / half
    up = xp.abs(x) < 1.0
    leaving = (clock >= 0.5 - half - 0.04) & (clock < 0.5 - half + 0.015)  # the last moments on the floor and the first off it
    return up, xp.where(up, ask * (1.0 - x * x), 0.0), (clock < CALM[0]) | (clock >= CALM[1]), leaving


def over_standing(xp, rose, z, wide):
    """How well a height follows the arc, counted over what staying on the floor would get: nothing for standing still."""
    return xp.exp(-xp.square((rose - z) / wide)) - xp.exp(-xp.square(z / wide))


def judge(xp, clock, ask, low, on, h, h0, turned, down, w, off, v, bend_legs, bend_hips, slid, apart, qd_legs, change, effort, rising=0.0, push=0.0, strayed=0.0, shown=0.0):
    """What one fiftieth of a second of hopping is worth. Written once for the learning and for checking it by hand."""
    up, z, calm, leaving = plan(xp, clock, ask)
    air, still = xp.where(up, 1.0, 0.0), xp.where(calm, 1.0, 0.0)
    planted = xp.where(on, 1.0, 0.0)
    return (
        0.15                                                                    # still up
        + 0.15 * xp.sum(planted == (1.0 - air))                                 # soles off the floor when the clock says so, on it otherwise
        + air * 4.0 * over_standing(xp, xp.min(low), z, 0.6 * ask)              # the lowest corner of the soles follows the arc
        + air * 2.0 * over_standing(xp, h - h0, z, 0.8 * ask + 0.01)            # and so does the pelvis: a hop, not tucked legs
        + push * xp.where(leaving, 1.0, 0.0) * xp.clip(rising / xp.sqrt(2.0 * G * ask), 0.0, 1.0)  # with --push: rising as fast as that height needs
        + shown * xp.exp(-strayed / 0.5)                                        # with --shown: near the crouch and push written by hand
        + 0.5 * xp.exp(-xp.square(turned) / 0.1)                                # facing the way it was asked to
        - still * 10.0 * xp.square(h - h0)                                      # between hops: at its own height
        - still * 0.3 * xp.sum(xp.square(bend_legs))                            # and in its own pose
        - 2.0 * (xp.square(down[0]) + xp.square(down[1]))                       # upright
        - 0.05 * xp.sum(xp.square(w))                                           # no rocking, no spinning
        - 1.0 * xp.clip(xp.sum(xp.square(off)), 0.0, 1.0)                       # on its spot
        - 0.5 * (xp.square(v[0]) + xp.square(v[1]))                             # not travelling
        - 50.0 * xp.square(low[0] - low[1])                                     # both feet together
        - 0.2 * xp.sum(slid * planted)                                          # a planted sole does not slide
        - 10.0 * xp.clip(0.10 - apart, 0.0, 0.1)                                # feet stay apart
        - 1.0 * xp.sum(xp.square(bend_hips))                                    # legs point forward
        - 0.01 * change                                                         # smooth answers
        - 5e-4 * xp.sum(xp.square(qd_legs))                                     # no faster than it has to
        - 0.02 * effort                                                         # little of each motor: the sum of (torque / peak) squared
    )


def by_hand(mujoco, m, mo, pose, qpos0, depth=0.5, push=0.6):
    """A crouch and a push written by hand, played once on plain MuJoCo: how far each leg joint was from
    the standing pose at every fiftieth of a second. It barely leaves the floor. With --shown the learning
    is paid for staying near it, which is how it finds the crouch; how high and how to land it learns itself."""
    n, legs = round(PERIOD / (FRAMES * DT)), mo["legs"]
    part = np.array([-0.5 if mo["names"][i].startswith(("hip_pitch", "ankle_pitch")) else 1.0 if mo["names"][i].startswith("knee") else 0.0 for i in legs])
    d = mujoco.MjData(m)
    d.qpos[:] = qpos0
    mujoco.mj_forward(m, d)
    table = np.zeros((n, len(legs)))
    for k in range(n):
        clock = k / n
        s = depth * (clock - 0.22) / 0.20 if 0.22 <= clock < 0.42 else -push if 0.42 <= clock < 0.47 else 0.3 * depth if 0.47 <= clock < 0.59 else 0.0
        target = pose.copy()
        target[legs] += s * part
        target = np.clip(target, mo["lo"], mo["hi"])
        for _ in range(FRAMES):
            d.ctrl[:] = torque(np, mo, target, d.qpos[mo["q"]], d.qvel[mo["v"]], mo["kp"])
            mujoco.mj_step(m, d)
        table[k] = d.qpos[mo["q"]][legs] - pose[legs]
    return table


def environment(m, mo, pose, qpos0, push=0.0, shown=0.0, table=None):
    import jax
    import jax.numpy as jp
    from brax import math as bmath
    from brax.envs.base import PipelineEnv, State
    from brax.io import mjcf

    J = {k: jp.array(v) for k, v in mo.items() if k != "names"}
    foot, corners = (jp.array(x) for x in soles(m))
    stand, start, h0 = jp.array(pose), jp.array(qpos0), float(qpos0[2])
    legs, step = len(mo["legs"]), FRAMES * DT
    ref = jp.array(table if table is not None else np.zeros((1, legs)))

    def facing(q):
        return jp.arctan2(2 * (q[0] * q[3] + q[1] * q[2]), 1 - 2 * (q[2] * q[2] + q[3] * q[3]))

    def sense(ps, last, clock, ask):
        down = bmath.rotate(jp.array([0.0, 0.0, -1.0]), bmath.quat_inv(ps.qpos[3:7]))
        turn = 2 * jp.pi * clock
        return jp.concatenate([ps.qvel[3:6], down, facing(ps.qpos[3:7])[None], (ask / UNIT)[None], jp.sin(turn)[None], jp.cos(turn)[None], ps.qpos[J["q"]] - stand, ps.qvel[J["v"]] * 0.05, last])

    class Hop(PipelineEnv):
        def __init__(self):
            super().__init__(sys=mjcf.load_model(m), backend="mjx", n_frames=FRAMES)

        @property
        def action_size(self):
            return legs

        def reset(self, rng):
            rng, a, b, c, e, f = jax.random.split(rng, 6)
            q = start.at[J["q"][J["legs"]]].add(jax.random.uniform(a, (legs,), minval=-0.05, maxval=0.05))
            off = jax.random.uniform(f, minval=-0.2, maxval=0.2)
            q = q.at[3:7].set(bmath.quat_mul(jp.array([jp.cos(off / 2), 0.0, 0.0, jp.sin(off / 2)]), start[3:7]))
            ps = self.pipeline_init(q, jp.zeros(self.sys.qd_size()))
            info = {
                "rng": rng, "t": jp.zeros(()), "last": jp.zeros(legs),
                "clock": jax.random.uniform(b, minval=0.0, maxval=CALM[0]),  # every body starts in the part where it stands
                "ask": jax.random.uniform(c, minval=HEIGHTS[0], maxval=HEIGHTS[1]),
                "stiff": jax.random.uniform(e, minval=0.85, maxval=1.15),
                "soles": feet(jp, ps.geom_xpos[foot], ps.geom_xmat[foot], corners)[1],
            }
            seen = sense(ps, info["last"], info["clock"], info["ask"])
            obs = {"state": seen, "privileged_state": jp.concatenate([seen, jp.zeros(3), ps.qpos[1:3], jp.ones(2)])}
            return State(ps, obs, jp.zeros(()), jp.zeros(()), {"air": jp.zeros(()), "in step": jp.zeros(()), "rise": jp.zeros(()), "fell": jp.zeros(()), "turned": jp.zeros(()), "torque": jp.zeros(())}, info)

        def step(self, state, action):
            info = state.info
            fresh = (info["steps"] if "steps" in info else info["t"]) == 0  # the wrapper puts a fallen body back on its feet without asking
            t, last = jp.where(fresh, 0.0, info["t"]), jp.where(fresh, 0.0, info["last"])
            rng, k1, k2 = jax.random.split(info["rng"], 3)
            ps = state.pipeline_state
            shove = jp.where(t % 200 == 199, 1.0, 0.0) * jax.random.uniform(k1, (2,), minval=-0.2, maxval=0.2)  # every four seconds
            ps = ps.replace(qvel=ps.qvel.at[:2].add(shove))
            target = jp.clip(stand.at[J["legs"]].add(REACH * action), J["lo"], J["hi"])

            def tick(ps, _):
                u = torque(jp, J, target, ps.qpos[J["q"]], ps.qvel[J["v"]], J["kp"] * info["stiff"])
                share = jp.abs(u / J["peak"])[J["legs"]]
                return self._pipeline.step(self.sys, ps, u, self._debug), (jp.sum(jp.square(share)), jp.max(share))

            ps, (effort, hardest) = jax.lax.scan(tick, ps, (), FRAMES)
            inv = bmath.quat_inv(ps.qpos[3:7])
            v, w = bmath.rotate(ps.qvel[0:3], inv), ps.qvel[3:6]
            down = bmath.rotate(jp.array([0.0, 0.0, -1.0]), inv)
            h, ask, turned = ps.qpos[2], info["ask"], facing(ps.qpos[3:7])
            low, mid = feet(jp, ps.geom_xpos[foot], ps.geom_xmat[foot], corners)
            on = low < DOWN
            slid = jp.sum(jp.square((mid - jp.where(fresh, mid, info["soles"]))[:, :2] / step), axis=1)
            clock = (info["clock"] + t * step / PERIOD) % 1.0
            up = plan(jp, clock, ask)[0]
            bend = ps.qpos[J["q"]] - stand
            r = judge(
                jp, clock, ask, low, on, h, h0, turned, down, w, ps.qpos[0:2] - start[0:2], v,
                bend[J["legs"]], bend[J["hips"]], slid, bmath.rotate(mid[0] - mid[1], inv)[1], ps.qvel[J["v"]][J["legs"]],
                jp.sum(jp.square(action - last)), jp.mean(effort), ps.qvel[2], push,
                jp.sum(jp.square(bend[J["legs"]] - ref[jp.floor(clock * ref.shape[0]).astype(jp.int32) % ref.shape[0]])), shown,
            )
            sound = jp.all(jp.isfinite(ps.qpos)) & jp.all(jp.isfinite(ps.qvel)) & (jp.max(jp.abs(jp.nan_to_num(ps.qvel))) < 200.0)
            fell = (-down[2] < 0.8) | (h < 0.6 * h0) | jp.logical_not(sound)
            reward = jp.nan_to_num(jp.where(fell, -1.0, r * step), nan=-1.0, posinf=-1.0, neginf=-1.0)
            seen = sense(ps, action, (info["clock"] + (t + 1) * step / PERIOD) % 1.0, ask)
            obs = {
                "state": jp.nan_to_num(seen + 0.02 * jax.random.normal(k2, seen.shape)),
                "privileged_state": jp.nan_to_num(jp.concatenate([seen, v, ps.qpos[1:3], on.astype(jp.float32)])),
            }
            info.update(rng=rng, t=t + 1, last=action, soles=mid)
            both_off = jp.logical_not(jp.any(on))
            state.metrics.update(
                air=both_off.astype(jp.float32), rise=jp.nan_to_num(jp.clip(jp.min(low), 0.0, 1.0)), turned=jp.nan_to_num(jp.abs(turned)),
                torque=jp.nan_to_num(jp.max(hardest)), **{"in step": jp.mean(on == jp.logical_not(up)), "fell": fell.astype(jp.float32)},
            )
            return state.replace(pipeline_state=ps, obs=obs, reward=reward, done=fell.astype(jp.float32))

    return Hop()


def save(out, params, mo, pose, qpos0, hidden, steps):
    """policy.json: the network as plain numbers, with everything a hop needs beside it."""
    norm, policy, _ = params
    layers = [{"w": plain(np.asarray(policy["params"][f"hidden_{i}"]["kernel"]).tolist()), "b": plain(np.asarray(policy["params"][f"hidden_{i}"]["bias"]).tolist())} for i in range(len(hidden) + 1)]
    doc = {
        "format": "instar-hop/1", "made": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "steps": int(steps),
        "hz": round(1 / (FRAMES * DT)), "physics_dt": DT, "period_s": PERIOD, "calm": list(CALM), "reach_rad": REACH, "heights_m": list(HEIGHTS), "height_unit_m": UNIT,
        "sees": SEEN, "answers": "tanh of the first half of the last layer, times reach_rad, added to the pose of the leg joints",
        "joints": mo["names"], "legs": plain(mo["legs"].tolist()), "pose": plain(pose.tolist()), "start": plain(qpos0.tolist()),
        "kp": plain(mo["kp"].tolist()), "kd": plain(mo["kd"].tolist()), "limit_nm": plain(mo["limit"].tolist()),
        "mean": plain(np.asarray(norm.mean["state"]).tolist()), "std": plain(np.asarray(norm.std["state"]).tolist()),
        "activation": "silu", "layers": layers,
    }
    (out / "policy.json").write_text(json.dumps(doc, allow_nan=False))
    return doc


def play(mujoco, m, doc, ask=0.035, seconds=20.0, gif=None, cap=1.0):
    """Hops a saved policy on a file with plain MuJoCo and measures what happens. With cap under 1 the knee
    and ankle motors give no more than that share of their peak."""
    mo = motors(m)
    if mo["names"] != doc["joints"]:
        raise SystemExit("this policy was learned on other motors than this file has")
    mo["limit"] = np.array(doc.get("limit_nm", mo["peak"])) * np.array([cap if n.startswith(CAPPED) else 1.0 for n in mo["names"]])
    kp, pose, legs = np.array(doc["kp"]), np.array(doc["pose"]), np.array(doc["legs"])
    foot, corners = soles(m)
    m.opt.timestep = DT
    d = mujoco.MjData(m)
    d.qpos[:] = doc["start"]
    mujoco.mj_forward(m, d)
    layers = [(np.array(l["w"]), np.array(l["b"])) for l in doc["layers"]]
    mean, std = np.array(doc["mean"]), np.array(doc["std"])
    step, last, h0 = FRAMES * DT, np.zeros(len(legs)), float(doc["start"][2])
    used, spun, short, ticks = np.zeros(m.nu), np.zeros(m.nu), np.zeros(m.nu), 0
    flights, now, tilt, fell_at, lowest = [], None, 0.0, None, h0
    renderer, frames = None, []
    if gif:
        try:
            renderer, cam = mujoco.Renderer(m, 360, 480), mujoco.MjvCamera()
            cam.type, cam.trackbodyid = mujoco.mjtCamera.mjCAMERA_TRACKING, 1
            cam.distance, cam.azimuth, cam.elevation, cam.lookat[2] = 2.0, 110, -8, 0.42
        except Exception as e:
            print("cannot draw here:", e)
    for k in range(int(seconds / step)):
        w, x, y, z = d.qpos[3:7]
        rot = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])
        down = rot.T @ np.array([0.0, 0.0, -1.0])
        turn = 2 * math.pi * ((k * step / doc["period_s"]) % 1.0)
        obs = np.concatenate([d.qvel[3:6], down, [math.atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z))], [ask / doc["height_unit_m"]], [math.sin(turn)], [math.cos(turn)], d.qpos[mo["q"]] - pose, d.qvel[mo["v"]] * 0.05, last])
        h = (obs - mean) / (std + 1e-8)
        for i, (a, b) in enumerate(layers):
            h = h @ a + b
            if i < len(layers) - 1:
                h = h / (1 + np.exp(-h))
        last = np.tanh(h[: len(legs)])
        target = pose.copy()
        target[legs] += doc["reach_rad"] * last
        target = np.clip(target, mo["lo"], mo["hi"])
        for _ in range(FRAMES):
            d.ctrl[:] = torque(np, mo, target, d.qpos[mo["q"]], d.qvel[mo["v"]], kp)
            short += np.abs(kp * (target - d.qpos[mo["q"]]) - mo["kd"] * d.qvel[mo["v"]]) > np.abs(d.ctrl) + 1e-6  # the hold wanted more than the motor can give
            ticks += 1
            mujoco.mj_step(m, d)
            used, spun = np.maximum(used, np.abs(d.ctrl)), np.maximum(spun, np.abs(d.qvel[mo["v"]]))
            low = float(feet(np, d.geom_xpos[foot], d.geom_xmat[foot], corners)[0].min())
            if low > DOWN:  # both soles off the floor
                if now is None:
                    now = {"ticks": 0, "soles": 0.0, "pelvis": 0.0}
                now["ticks"] += 1
                now["soles"], now["pelvis"] = max(now["soles"], low), max(now["pelvis"], float(d.qpos[2]) - h0)
            elif now is not None:
                flights.append(now)
                now = None
        lowest = min(lowest, float(d.qpos[2]))
        tilt = max(tilt, math.degrees(math.acos(max(-1.0, min(1.0, -down[2])))))
        if renderer is not None and k % 2 == 0 and k * step < 10:
            renderer.update_scene(d, cam)
            frames.append(renderer.render().copy())
        if -down[2] < 0.5 or d.qpos[2] < 0.5 * h0:
            fell_at = round((k + 1) * step, 2)
            break
    lasted = (k + 1) * step
    hops = [f for f in flights if f["soles"] >= 0.01]  # a hop is both soles at least a centimetre up
    w, x, y, z = d.qpos[3:7]
    kinds = {}
    for i, n in enumerate(mo["names"]):
        kind = n.rsplit("_", 1)[0] if n.endswith(("_l", "_r")) else n
        torque_share = float(used[i] / mo["peak"][i])
        speed_share = float(spun[i] / mo["w0"][i]) if np.isfinite(mo["w0"][i]) else None
        old = kinds.get(kind, {"torque": 0.0, "speed": None, "short": 0.0})
        kinds[kind] = {"torque": round(max(old["torque"], torque_share), 3), "speed": None if speed_share is None else round(max(old["speed"] or 0.0, speed_share), 3),
                       "short": round(max(old["short"], float(short[i] / max(ticks, 1))), 3)}
    cm = lambda key: [round(100 * f[key], 1) for f in hops]
    rep = {
        "asked_cm": round(100 * ask, 1), "knees_and_ankles_held_to": cap, "seconds": round(lasted, 2), "fell_at_s": fell_at,
        "hops": len(hops), "times_off_the_floor": len(flights),
        "soles_cm": {"least": min(cm("soles")), "mean": round(float(np.mean(cm("soles"))), 1), "most": max(cm("soles"))} if hops else None,
        "pelvis_cm": {"least": min(cm("pelvis")), "mean": round(float(np.mean(cm("pelvis"))), 1), "most": max(cm("pelvis"))} if hops else None,
        "in_the_air_s": round(float(np.mean([f["ticks"] for f in hops])) * DT, 3) if hops else None,
        "deepest_crouch_cm": round(100 * (h0 - lowest), 1),
        "moved_m": round(float(math.hypot(d.qpos[0] - doc["start"][0], d.qpos[1] - doc["start"][1])), 3),
        "turned_deg": round(math.degrees(math.atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z))), 1), "most_tilt_deg": round(tilt, 1),
        "share_of_peak_torque": {k: v["torque"] for k, v in kinds.items()}, "share_of_no_load_speed": {k: v["speed"] for k, v in kinds.items()},
        "share_of_time_at_its_limit": {k: v["short"] for k, v in kinds.items()},
    }
    if frames and gif:
        from PIL import Image
        ims = [Image.fromarray(f) for f in frames]
        ims[0].save(gif, save_all=True, append_images=ims[1:], duration=int(2000 * step), loop=0, optimize=True)
    return rep


def measured(mujoco, path, doc, ask=0.035, gif=None):
    """The hop at three heights on the file as written, then the highest and the lowest again with the knees and ankles held back."""
    fresh = lambda: mujoco.MjModel.from_xml_path(str(path))
    return {
        "hopping": [play(mujoco, fresh(), doc, ask=v, gif=gif if v == ask else None) for v in sorted({HEIGHTS[0], ask, HEIGHTS[1]})],
        "held_back": [play(mujoco, fresh(), doc, ask=v, cap=c) for c in HELD for v in HEIGHTS],
    }


def learn(a, mujoco):
    import functools

    import jax
    jax.config.update("jax_default_matmul_precision", "highest")
    from brax.training.agents.ppo import networks, train as ppo

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    m = for_learning(mujoco, a.model)
    mo = motors(m)
    pose, qpos0 = standing(mujoco, m, mo)
    print(f"{m.nu} motors, {len(mo['legs'])} of them driven, {m.body_mass.sum():.3f} kg, pelvis at {qpos0[2]:.3f} m, on {jax.devices()[0]}", flush=True)
    env = environment(m, mo, pose, qpos0, a.push, a.shown, by_hand(mujoco, m, mo, pose, qpos0) if a.shown else None)
    hidden = (256, 128, 128)
    if a.smoke:
        a.steps, a.envs = 20_000, 8
    began, curve, kept = time.time(), [], {}

    class Enough(Exception):
        pass

    def keep(steps, make_policy, params):
        kept.update(params=params, steps=steps)
        save(out, params, mo, pose, qpos0, hidden, steps)

    def progress(steps, metrics):
        n = max(1.0, float(metrics.get("eval/avg_episode_length", 1.0)))
        per = lambda key: float(metrics.get(f"eval/episode_{key}", 0.0)) / n
        row = {"steps": int(steps), "reward": round(float(metrics.get("eval/episode_reward", 0.0)), 3), "stayed_up_s": round(n * FRAMES * DT, 2),
               "in_the_air": round(per("air"), 3), "on_the_clock": round(per("in step"), 3), "soles_cm_on_average": round(100 * per("rise"), 2),
               "turned_deg": round(math.degrees(per("turned")), 1), "hardest_share": round(per("torque"), 3), "minutes": round((time.time() - began) / 60, 1)}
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
            learning_rate=3e-4, entropy_cost=5e-3, discounting=0.98, reward_scaling=1.0, max_grad_norm=1.0, normalize_observations=True,
            network_factory=factory, seed=a.seed, num_evals=2 if a.smoke else 21, num_eval_envs=min(128, a.envs), deterministic_eval=True,
            progress_fn=progress, policy_params_fn=keep, randomization_fn=shaken(jax),
        )
    except Enough:
        print(f"stopped at {a.minutes:g} minutes, keeping what it had learned by then")
    doc = save(out, kept["params"], mo, pose, qpos0, hidden, kept["steps"])
    rep = measured(mujoco, a.model, doc, a.ask, out / "hop.gif")
    rep.update(push=a.push, shown=a.shown, learned_steps=int(kept["steps"]), copies=a.envs, minutes=round((time.time() - began) / 60, 1), device=str(jax.devices()[0]), curve=curve)
    (out / "report.json").write_text(json.dumps(rep, indent=1))
    for one in rep["hopping"] + rep["held_back"]:
        print(json.dumps(one))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("model")
    ap.add_argument("--out", default="out/hop")
    ap.add_argument("--steps", type=int, default=150_000_000)
    ap.add_argument("--envs", type=int, default=4096, help="copies of the body hopping at once")
    ap.add_argument("--minutes", type=float, default=0, help="stop learning after this long and keep what there is")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--ask", type=float, default=0.035, help="m under the soles the finished hop is asked for")
    ap.add_argument("--push", type=float, default=0.0, help="reward for rising fast just before the soles leave the floor; 0 leaves it out")
    ap.add_argument("--shown", type=float, default=0.0, help="reward for staying near a crouch and push written by hand; 0 leaves it out")
    ap.add_argument("--cap", type=float, default=1.0, help="with --play: the share of its peak torque a knee or ankle motor may give, 0.4 for 40%%")
    ap.add_argument("--smoke", action="store_true", help="a few seconds of learning, to see that everything runs")
    ap.add_argument("--play", help="a policy.json: hop it on the model and print the measurements")
    a = ap.parse_args()
    try:
        import mujoco
    except ImportError:
        raise SystemExit("pip install mujoco")
    if a.play:
        doc = json.loads(Path(a.play).read_text())
        print(json.dumps(play(mujoco, mujoco.MjModel.from_xml_path(a.model), doc, ask=a.ask, gif=Path(a.out) / "hop.gif" if a.out != "out/hop" else None, cap=a.cap), indent=1))
        return
    try:
        learn(a, mujoco)
    except ImportError as e:
        raise SystemExit(f"{e}. Learning needs: pip install jax mujoco-mjx brax pillow")


if __name__ == "__main__":
    main()
