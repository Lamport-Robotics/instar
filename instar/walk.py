"""Teaches a body model to walk. This is what is run when the mind asks for walking.

    python -m instar.walk written/sim/instar.xml --out out/walk             # the real run, on a graphics card
    python -m instar.walk written/sim/instar.xml --out out/try --smoke      # seconds, on anything: proves the loop
    python -m instar.walk written/sim/instar.xml --out out/soft --cap 0.6   # the same, with knees and ankles held to 60% of their peak
    python -m instar.walk written/sim/instar.xml --play out/walk/policy.json    # walk a saved policy, learn nothing
    python -m instar.walk written/sim/instar.xml --play out/walk/policy.json --cap 0.4   # the same walk, knees and ankles held to 40%
    python -m instar.walk written/sim/instar.xml --out out/arms --cap 0.4 --also waist,shoulder,elbow   # it drives those too
    python -m instar.walk written/sim/instar.xml --out out/arms --also waist,shoulder,elbow --touching hand+thigh,fore+thigh   # and those parts may meet while it learns
    python -m instar.walk written/sim/instar.xml --out out/swing --also waist,shoulder,elbow --steady waist --against shoulder_pitch+hip_pitch   # a little for a still waist and arms that swing against the legs
    python -m instar.walk written/sim/instar.xml --out out/stops --ramped       # each try starts standing, walks, may change speed, and stops
    python -m instar.walk written/sim/instar.xml --play out/stops/policy.json --profile 0:0,1:0,3:0.45,14:0.45,16:0,20:0   # the asked speed over time

MJX runs thousands of copies of the body at once and PPO (Brax) learns from all of them. The policy sees
what the body will be able to sense: how it is turning, which way is down, how far it has turned from
the way it was asked to face, its joints, a clock for its steps and the speed it is asked to walk at. Fifty times a second it answers with a target angle for each
of the twelve leg joints. The waist, the arms and the neck are held where they start, unless --also
names some of them by the start of their motors' names: those it then drives as it drives the legs.
Nothing it is rewarded for names a joint above the hips unless asked: --steady waist gives it a little for
each such joint that stays near the pose it stands in, and --against shoulder_pitch+hip_pitch a little for
each side on which the first joint's angle from the pose is the opposite of the second's.

Each motor follows its target with a position hold and gives no more than the file allows: its peak
torque, falling in a straight line to nothing at the no-load speed written as user="..." on the motor.
With --cap 0.6 the knee and ankle motors are held to that share of their peak, while it learns and when
its walk is measured: a walk that still works then leaves the rest of the motor spare.

It learns with one asked speed for each try, drawn once and kept. With --ramped the asked speed moves inside
each try of 20 s instead: nothing for up to 1.5 s, then up to a speed drawn between nothing and the most, at
5 to 10 s in half of the tries on to a second speed drawn the same way, and at 12 to 16 s back to nothing,
where it stays. Each of those changes is a straight ramp at a rate drawn between 0.15 and 0.45 m/s a second.
While the asked speed is nothing the clock wants both feet on the floor, so it is paid for standing and not
for stepping on the spot. Nothing else it is paid for changes.

--level pays for a level trunk, forward and sideways alike: most with no lean, 37% of that at 3.6 degrees and
15% at 5. --home, with --ramped, pays while the asked speed is nothing for the driven joints being at the
pose it stands in: most at the pose, 37% when they are 0.1 rad from it on average.

--gentle pays for targets that move little from one decision to the next: most when none moves, 37% of that
when the one that moves furthest moves 0.1 rad, 2% at 0.2. --apart names pairs from --touching that are to
stay off each other: the two still collide while it learns, and every decision that ends with a pair in
contact costs it.

While it learns only the soles touch the floor and the legs pass through each other; a penalty keeps the
feet apart instead. --touching names more parts that may meet while it learns, as pairs: hand+thigh is each
hand with the thigh on its own side, and whole names such as hand_l+shank_r pair across. Every pair costs
learning speed, so name the ones the driven joints can bring together. What comes out is then walked on
the file as it was written, with everything the file lets collide, on plain MuJoCo. That walk is the one report.json measures. For each motor it gives the most torque and speed it
reached, the share of the time it gave more than 40% of its peak, and the longest single stretch it spent
there, and which parts of the body touched each other and for how long. A new target arrives fifty times a second and the hold answers the step in it at once, so the most
torque is also given with the first physics tick after each new target left out, and beside it how far
each joint went from the pose it stands in. A walk learned with more than that is then walked again with the knees and ankles held to 40%,
without learning it again, to see what is left of it.

    policy.json   the network and everything needed to run it; numpy is enough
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

DT, FRAMES = 0.002, 10      # the physics step, and how many of them one decision lasts
PERIOD = 0.64               # seconds for a left step and a right step
STANCE = 0.55               # the share of that each foot spends on the floor
REACH = 0.5                 # rad a target may sit from the standing pose
SPEEDS = (0.15, 0.45)       # m/s it is asked for while learning
RAMPS = (0.15, 0.45)        # --ramped: m/s the asked speed gains or loses in a second
LIFT = 0.05                 # m a swinging sole should clear
DOWN = 0.006                # m: a sole this close to the floor is on it
LEGS = ("hip_", "knee_", "ankle_")
CAPPED = ("knee_", "ankle_")  # the motors --cap holds back
MARGIN = 0.4                # the share of its peak a motor is meant to stay under; the measurements say how long it spent past it
STEADY = (0.1, 0.01)        # --steady: what a joint at its pose earns, and the rad squared at which that has fallen to 37%
AGAINST = (0.05, 0.05)      # --against: the same for a pair whose two angles from the pose add up to nothing
LEVEL = (0.5, 0.004)        # --level: what a level trunk earns, and the squared sine of its lean at which that has fallen to 37%: 3.6 degrees
HOME = (0.5, 0.01)          # --home: what it earns at its pose while asked for nothing, and the mean rad squared of the driven joints from the pose at which that has fallen to 37%
GENTLE = (0.5, 0.01)        # --gentle: what it earns when no target moves between two decisions, and the square of the furthest move, rad, at which that has fallen to 37%: 0.1 rad
APART = 1.0                 # --apart: what each named pair of parts costs in every decision that ends with the two in contact
SEEN = "turning(3) down(3) turned from the way asked, rad(1) asked speed(1) step clock sin cos(2) joint angles from the pose(n) joint speeds*0.05(n) last answer(legs)"


def motors(m):
    """Each motor: its joint, its peak torque, the torque it is allowed, its no-load speed and the hold that drives it."""
    joint = m.actuator_trnid[:, 0]
    peak = m.actuator_ctrlrange[:, 1].copy()
    w0 = m.actuator_user[:, 0].copy() if m.nuser_actuator > 0 else np.zeros(m.nu)
    kp = np.where(peak >= 20, 200.0, np.where(peak >= 10, 30.0, 5.0))  # the same hold stand.py stands it up with
    limited = m.jnt_limited[joint].astype(bool)
    names = [m.actuator(i).name for i in range(m.nu)]
    return {
        "names": names, "q": m.jnt_qposadr[joint], "v": m.jnt_dofadr[joint],
        "peak": peak, "limit": peak.copy(), "w0": np.where(w0 > 0, w0, np.inf), "kp": kp, "kd": kp / 25,
        "lo": np.where(limited, m.jnt_range[joint, 0], -math.pi), "hi": np.where(limited, m.jnt_range[joint, 1], math.pi),
        "legs": np.array([i for i, n in enumerate(names) if n.startswith(LEGS)]),
        "driven": np.array([i for i, n in enumerate(names) if n.startswith(LEGS)]),  # the ones the policy answers for
        "hips": np.array([i for i, n in enumerate(names) if n.startswith(("hip_yaw", "hip_roll"))]),
        "steady": np.array([], dtype=int), "one": np.array([], dtype=int), "other": np.array([], dtype=int),  # what --steady and --against name
    }


def torque(xp, mo, target, q, qd, kp):
    """The hold, cut to what the motor can give each way at the speed its joint is turning."""
    u = kp * (target - q) - mo["kd"] * qd
    return xp.clip(u, -mo["limit"] * xp.clip(1 + qd / mo["w0"], 0, 1), mo["limit"] * xp.clip(1 - qd / mo["w0"], 0, 1))


def driving(mo, also):
    """The same motors with more of them answered by the policy: the legs, and any whose name starts with one of these."""
    more = tuple(a.strip() for a in also if a.strip())
    for a in more:
        if not any(n.startswith(a) for n in mo["names"]):
            raise SystemExit(f"--also {a}: no motor's name starts with that. The motors are: " + ", ".join(mo["names"]))
    return dict(mo, driven=np.array([i for i, n in enumerate(mo["names"]) if n.startswith(LEGS + more)]))


def preferring(mo, steady, against):
    """The same motors with the joints it earns a little for holding near the pose, and the pairs it earns a
    little for moving opposite ways: shoulder_pitch+hip_pitch is left with left and right with right."""
    names = mo["names"]
    still = [a.strip() for a in steady if a.strip()]
    for a in still:
        if not any(n.startswith(a) for n in names):
            raise SystemExit(f"--steady {a}: no motor's name starts with that. The motors are: " + ", ".join(names))
    one, other = [], []
    for pair in (p.strip() for p in against if p.strip()):
        a, _, b = pair.partition("+")
        both = [(a, b)] if {a, b} <= set(names) else [(a + side, b + side) for side in ("_l", "_r") if {a + side, b + side} <= set(names)]
        if not both:
            raise SystemExit(f"--against {pair}: no such motors in this file. The motors are: " + ", ".join(names))
        one += [names.index(x) for x, _ in both]
        other += [names.index(y) for _, y in both]
    return dict(mo, steady=np.array([i for i, n in enumerate(names) if n.startswith(tuple(still))] if still else [], dtype=int),
                one=np.array(one, dtype=int), other=np.array(other, dtype=int))


def capped(mo, share):
    """The same motors with the knees and ankles held to a share of their peak."""
    held = np.array([n.startswith(CAPPED) for n in mo["names"]])
    return dict(mo, limit=mo["peak"] * np.where(held, share, 1.0))


def soles(m):
    """The two foot plates, left first, and the four bottom corners of each in its own frame."""
    ids = sorted((g for g in range(m.ngeom) if (m.geom(g).name or "").startswith("foot")), key=lambda g: m.geom(g).name)
    if len(ids) != 2:
        raise SystemExit("this file needs two geoms named foot_l and foot_r")
    corners = np.array([[(sx * m.geom_size[g][0], sy * m.geom_size[g][1], -m.geom_size[g][2]) for sx in (1, -1) for sy in (1, -1)] for g in ids])
    return np.array(ids), corners


def feet(xp, pos, mat, corners):
    """Per foot: how high its lowest corner is, and the middle of its sole."""
    c = pos[:, None, :] + xp.einsum("fij,fcj->fci", mat.reshape(-1, 3, 3), corners)
    return c[..., 2].min(axis=1), c.mean(axis=1)


def standing(mujoco, m, mo):
    """The pose it walks from, settled on its feet for a second: the keyframe bent when the file has one."""
    d = mujoco.MjData(m)
    key = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_KEY, "bent")
    if key >= 0:
        mujoco.mj_resetDataKeyframe(m, d, key)
    mujoco.mj_forward(m, d)
    pose = d.qpos[mo["q"]].copy()
    for _ in range(int(1.0 / DT)):
        d.ctrl[:] = torque(np, mo, pose, d.qpos[mo["q"]], d.qvel[mo["v"]], mo["kp"])
        mujoco.mj_step(m, d)
    return pose, d.qpos.copy()


def for_learning(mujoco, path, touching=()):
    """The file as MJX wants it: only soles and floor collide, no sensors, a short solver.
    touching adds pairs of parts that may meet as well: hand+thigh is left with left and right with right."""
    spec = mujoco.MjSpec.from_file(str(path))
    spec.option.timestep = DT
    spec.option.integrator = mujoco.mjtIntegrator.mjINT_IMPLICITFAST
    spec.option.iterations, spec.option.ls_iterations = 6, 10
    spec.option.cone = mujoco.mjtCone.mjCONE_PYRAMIDAL
    spec.option.disableflags |= int(mujoco.mjtDisableBit.mjDSBL_SENSOR)
    for g in spec.geoms:
        floor = g.type == mujoco.mjtGeom.mjGEOM_PLANE
        g.contype, g.conaffinity = (0, 1) if floor else (1, 0) if (g.name or "").startswith("foot") else (0, 0)
    named = {g.name for g in spec.geoms}
    for pair in touching:
        a, _, b = pair.partition("+")
        both = [(a, b)] if {a, b} <= named else [(a + side, b + side) for side in ("_l", "_r") if {a + side, b + side} <= named]
        if not both:
            raise SystemExit(f"--touching {pair}: no such parts in this file")
        for one, other in both:
            spec.add_pair(geomname1=one, geomname2=other)
    return spec.compile()


def environment(m, mo, pose, qpos0, ramped=False, level=False, home=False, gentle=False, apart=()):
    import jax
    import jax.numpy as jp
    from brax import math as bmath
    from brax.envs.base import PipelineEnv, State
    from brax.io import mjcf

    J = {k: jp.array(v) for k, v in mo.items() if k != "names"}
    foot, corners = (jp.array(x) for x in soles(m))
    stand, start, h0 = jp.array(pose), jp.array(qpos0), float(qpos0[2])
    legs, step = len(mo["driven"]), FRAMES * DT  # how many joints it answers for: the legs, and any --also added
    off = jp.array(apart, dtype=jp.int32).reshape(-1, 2)  # --apart: the pairs of parts that are to stay off each other

    def facing(q):
        return jp.arctan2(2 * (q[0] * q[3] + q[1] * q[2]), 1 - 2 * (q[2] * q[2] + q[3] * q[3]))  # turned from the way it is asked to walk, +x

    def course(key):
        """--ramped: what one try asks for. When it sets off, the first speed, when that may change, the second
        speed, when it stops, and the rate of each of the three ramps."""
        a, b, c, d, e, f, g = jax.random.split(key, 7)
        first = jax.random.uniform(b, minval=0.0, maxval=SPEEDS[1])
        second = jp.where(jax.random.uniform(d) < 0.5, jax.random.uniform(e, minval=0.0, maxval=SPEEDS[1]), first)
        times = jp.stack([jax.random.uniform(a, minval=0.0, maxval=1.5), first, jax.random.uniform(c, minval=5.0, maxval=10.0), second, jax.random.uniform(f, minval=12.0, maxval=16.0)])
        return jp.concatenate([times, jax.random.uniform(g, (3,), minval=RAMPS[0], maxval=RAMPS[1])])

    def sense(ps, last, clock, ask):
        down = bmath.rotate(jp.array([0.0, 0.0, -1.0]), bmath.quat_inv(ps.qpos[3:7]))
        turn = 2 * jp.pi * clock
        return jp.concatenate([ps.qvel[3:6], down, facing(ps.qpos[3:7])[None], ask[None], jp.sin(turn)[None], jp.cos(turn)[None], ps.qpos[J["q"]] - stand, ps.qvel[J["v"]] * 0.05, last])

    class Walk(PipelineEnv):
        def __init__(self):
            super().__init__(sys=mjcf.load_model(m), backend="mjx", n_frames=FRAMES)

        @property
        def action_size(self):
            return legs

        def reset(self, rng):
            rng, a, b, c, e, f = jax.random.split(rng, 6)
            q = start.at[J["q"][J["driven"]]].add(jax.random.uniform(a, (legs,), minval=-0.05, maxval=0.05))
            off = jax.random.uniform(f, minval=-0.2, maxval=0.2)  # it starts a little turned away, so it learns to come back
            q = q.at[3:7].set(bmath.quat_mul(jp.array([jp.cos(off / 2), 0.0, 0.0, jp.sin(off / 2)]), start[3:7]))
            ps = self.pipeline_init(q, jp.zeros(self.sys.qd_size()))
            info = {
                "rng": rng, "t": jp.zeros(()), "last": jp.zeros(legs),
                "clock": jax.random.uniform(b), "ask": jp.zeros(()) if ramped else jax.random.uniform(c, minval=SPEEDS[0], maxval=SPEEDS[1]),
                **({"plan": course(c)} if ramped else {}),
                "stiff": jax.random.uniform(e, minval=0.85, maxval=1.15),  # the hold is never exactly the hold it learned on
                "soles": feet(jp, ps.geom_xpos[foot], ps.geom_xmat[foot], corners)[1],
            }
            seen = sense(ps, info["last"], info["clock"], info["ask"])
            obs = {"state": seen, "privileged_state": jp.concatenate([seen, jp.zeros(3), ps.qpos[1:3], jp.ones(2)])}
            return State(ps, obs, jp.zeros(()), jp.zeros(()), {"speed": jp.zeros(()), "in step": jp.zeros(()), "fell": jp.zeros(()), "turned": jp.zeros(()), "torque": jp.zeros(())}, info)

        def step(self, state, action):
            info = state.info
            fresh = (info["steps"] if "steps" in info else info["t"]) == 0  # the wrapper puts a fallen body back on its feet without asking
            t, last = jp.where(fresh, 0.0, info["t"]), jp.where(fresh, 0.0, info["last"])
            if ramped:
                rng, k1, k2, k3 = jax.random.split(info["rng"], 4)
                plan, ask = jp.where(fresh, course(k3), info["plan"]), jp.where(fresh, 0.0, info["ask"])  # every try has its own
            else:
                rng, k1, k2 = jax.random.split(info["rng"], 3)
                ask = info["ask"]
            ps = state.pipeline_state
            shove = jp.where(t % 200 == 199, 1.0, 0.0) * jax.random.uniform(k1, (2,), minval=-0.3, maxval=0.3)  # every four seconds
            ps = ps.replace(qvel=ps.qvel.at[:2].add(shove))
            target = jp.clip(stand.at[J["driven"]].add(REACH * action), J["lo"], J["hi"])

            def tick(ps, _):
                u = torque(jp, J, target, ps.qpos[J["q"]], ps.qvel[J["v"]], J["kp"] * info["stiff"])
                share = jp.abs(u / J["peak"])[J["driven"]]
                return self._pipeline.step(self.sys, ps, u, self._debug), (jp.sum(jp.square(share)), jp.max(share))

            ps, (effort, hardest) = jax.lax.scan(tick, ps, (), FRAMES)
            inv = bmath.quat_inv(ps.qpos[3:7])
            v, w = bmath.rotate(ps.qvel[0:3], inv), ps.qvel[3:6]
            down = bmath.rotate(jp.array([0.0, 0.0, -1.0]), inv)
            h, turned, aside = ps.qpos[2], facing(ps.qpos[3:7]), ps.qpos[1] - start[1]
            low, mid = feet(jp, ps.geom_xpos[foot], ps.geom_xmat[foot], corners)
            on = low < DOWN
            slid = jp.sum(jp.square((mid - jp.where(fresh, mid, info["soles"]))[:, :2] / step), axis=1)
            clock = (info["clock"] + t * step / PERIOD) % 1.0
            due = ((clock + jp.array([0.0, 0.5])) % 1.0) < STANCE  # which feet the clock wants on the floor
            if ramped:
                due = due | (ask <= 0.0)  # asked to stand: both
            apart = bmath.rotate(mid[0] - mid[1], inv)[1]
            bend = ps.qpos[J["q"]] - stand
            r = (
                1.0 * jp.exp(-(jp.square(v[0] - ask) + jp.square(v[1])) / 0.06)      # walk at the speed asked, straight
                + 0.5 * jp.exp(-jp.square(turned) / 0.1)                            # facing the way it was asked to
                + 0.2 * jp.sum(on == due)                                           # feet down and up on the clock
                + 0.15                                                              # still up
                - 2.0 * jp.square(ps.qvel[2])                                       # no bobbing
                - 0.05 * jp.sum(jp.square(w))                                       # no rocking, no spinning
                - 0.5 * jp.clip(jp.square(aside), 0.0, 1.0)                         # on its line, not beside it
                - 2.0 * (jp.square(down[0]) + jp.square(down[1]))                   # upright
                - 10.0 * jp.square(h - h0)                                          # at its own height
                - 20.0 * jp.sum(jp.square(mid[:, 2] - LIFT) * (1 - on))             # a swinging sole clears the floor
                - 0.2 * jp.sum(slid * on)                                           # a planted sole does not slide
                - 10.0 * jp.clip(0.10 - apart, 0.0, 0.1)                            # feet stay apart
                - 1.0 * jp.sum(jp.square(bend[J["hips"]]))                          # legs point forward
                - 0.01 * jp.sum(jp.square(action - last))                           # smooth answers
                - 1e-3 * jp.sum(jp.square(ps.qvel[J["v"]][J["driven"]]))            # slow joints
                - 0.1 * jp.mean(effort)                                             # little of each motor: the sum of (torque / peak) squared
                + STEADY[0] * jp.sum(jp.exp(-jp.square(bend[J["steady"]]) / STEADY[1]))                      # --steady: these stay near the pose
                + AGAINST[0] * jp.sum(jp.exp(-jp.square(bend[J["one"]] + bend[J["other"]]) / AGAINST[1]))    # --against: these pairs move opposite ways
            )
            if level:  # --level: the trunk leans neither forward nor sideways
                r = r + LEVEL[0] * jp.exp(-(jp.square(down[0]) + jp.square(down[1])) / LEVEL[1])
            if home:   # --home: asked for nothing, the driven joints are back at the pose it stands in
                r = r + HOME[0] * jp.where(ask <= 0.0, jp.exp(-jp.mean(jp.square(bend[J["driven"]])) / HOME[1]), 0.0)
            if gentle:  # --gentle: no target jumps from the last decision to this one
                r = r + GENTLE[0] * jp.exp(-jp.square(REACH * jp.max(jp.abs(action - last))) / GENTLE[1])
            if off.shape[0]:  # --apart: each named pair that ends this decision in contact
                cg = ps.contact.geom
                met = ((cg[:, None, 0] == off[None, :, 0]) & (cg[:, None, 1] == off[None, :, 1])) | ((cg[:, None, 0] == off[None, :, 1]) & (cg[:, None, 1] == off[None, :, 0]))
                r = r - APART * jp.sum(jp.any(met & (ps.contact.dist[:, None] < 0), axis=0))
            sound = jp.all(jp.isfinite(ps.qpos)) & jp.all(jp.isfinite(ps.qvel)) & (jp.max(jp.abs(jp.nan_to_num(ps.qvel))) < 200.0)
            fell = (-down[2] < 0.8) | (h < 0.7 * h0) | jp.logical_not(sound)
            reward = jp.nan_to_num(jp.where(fell, -1.0, r * step), nan=-1.0, posinf=-1.0, neginf=-1.0)
            if ramped:  # what it is asked for next: towards what the plan wants by then, no faster than the ramp it is on
                s = (t + 1) * step
                want = jp.where(s < plan[0], 0.0, jp.where(s < plan[2], plan[1], jp.where(s < plan[4], plan[3], 0.0)))
                rate = jp.where(s < plan[2], plan[5], jp.where(s < plan[4], plan[6], plan[7])) * step
                ask = ask + jp.clip(want - ask, -rate, rate)
                info.update(plan=plan)
            seen = sense(ps, action, (info["clock"] + (t + 1) * step / PERIOD) % 1.0, ask)
            obs = {
                "state": jp.nan_to_num(seen + 0.02 * jax.random.normal(k2, seen.shape)),
                "privileged_state": jp.nan_to_num(jp.concatenate([seen, v, ps.qpos[1:3], on.astype(jp.float32)])),
            }
            info.update(rng=rng, t=t + 1, last=action, soles=mid, ask=ask)
            state.metrics.update(speed=jp.nan_to_num(v[0]), turned=jp.nan_to_num(jp.abs(turned)), torque=jp.nan_to_num(jp.max(hardest)), **{"in step": jp.mean(on == due), "fell": fell.astype(jp.float32)})
            return state.replace(pipeline_state=ps, obs=obs, reward=reward, done=fell.astype(jp.float32))

    return Walk()


def shaken(jax):
    """Each copy of the body gets its own floor grip, its own masses and its own joint drag."""
    def shake(sys, rng):
        @jax.vmap
        def one(key):
            a, b, c = jax.random.split(key, 3)
            grip = sys.geom_friction.at[:, 0].set(sys.geom_friction[:, 0] * jax.random.uniform(a, minval=0.6, maxval=1.2))
            return grip, sys.body_mass * jax.random.uniform(b, (sys.nbody,), minval=0.9, maxval=1.1), sys.dof_damping * jax.random.uniform(c, minval=0.7, maxval=1.5)
        grip, mass, drag = one(rng)
        axes = jax.tree_util.tree_map(lambda _: None, sys).tree_replace({"geom_friction": 0, "body_mass": 0, "dof_damping": 0})
        return sys.tree_replace({"geom_friction": grip, "body_mass": mass, "dof_damping": drag}), axes
    return shake


def plain(x, nd=6):
    if isinstance(x, (list, tuple)):
        return [plain(v, nd) for v in x]
    if isinstance(x, (float, np.floating)):
        return round(float(x), nd) if np.isfinite(x) else 0.0
    return int(x) if isinstance(x, (int, np.integer)) else x


def save(out, params, mo, pose, qpos0, hidden, steps, ramped=False):
    """policy.json: the network as plain numbers, with everything a walk needs beside it."""
    norm, policy, _ = params
    layers = [{"w": plain(np.asarray(policy["params"][f"hidden_{i}"]["kernel"]).tolist()), "b": plain(np.asarray(policy["params"][f"hidden_{i}"]["bias"]).tolist())} for i in range(len(hidden) + 1)]
    doc = {
        "format": "instar-walk/2", "made": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "steps": int(steps),
        "hz": round(1 / (FRAMES * DT)), "physics_dt": DT, "period_s": PERIOD, "stance": STANCE, "reach_rad": REACH, "speeds_mps": [0.0, SPEEDS[1]] if ramped else list(SPEEDS),
        **({"ramped_mps2": list(RAMPS)} if ramped else {}),
        "sees": SEEN, "answers": "tanh of the first half of the last layer, times reach_rad, added to the pose of the joints listed under legs: the leg joints, and any others it was given to drive",
        "joints": mo["names"], "legs": plain(mo["driven"].tolist()), "pose": plain(pose.tolist()), "start": plain(qpos0.tolist()),
        "kp": plain(mo["kp"].tolist()), "kd": plain(mo["kd"].tolist()), "limit_nm": plain(mo["limit"].tolist()),
        "mean": plain(np.asarray(norm.mean["state"]).tolist()), "std": plain(np.asarray(norm.std["state"]).tolist()),
        "activation": "silu", "layers": layers,
    }
    (out / "policy.json").write_text(json.dumps(doc, allow_nan=False))
    return doc


def answer(doc, obs):
    x = (obs - np.array(doc["mean"])) / (np.array(doc["std"]) + 1e-8)
    for i, l in enumerate(doc["layers"]):
        x = x @ np.array(l["w"]) + np.array(l["b"])
        if i < len(doc["layers"]) - 1:
            x = x / (1 + np.exp(-x))
    return np.tanh(x[: len(doc["legs"])])


def there_and_back(v, rate=0.225):
    """A profile for play: stand for a second, up to v at this many m/s a second, walk, back down from 14 s, stand until 20 s."""
    return [(0.0, 0.0), (1.0, 0.0), (round(1.0 + v / rate, 3), v), (14.0, v), (round(14.0 + v / rate, 3), 0.0), (20.0, 0.0)]


def play(mujoco, m, doc, ask=0.3, seconds=20.0, gif=None, cap=1.0, margin=MARGIN, ramp=0.0, profile=None):
    """Walks a saved policy on a file with plain MuJoCo and measures what happens. With cap under 1 the knee
    and ankle motors give no more than that share of their peak, whatever the walk was learned with. With ramp
    the speed it is asked for rises from nothing in a straight line over that many seconds, then stays. With
    profile, a list of (seconds, m/s), the asked speed follows straight lines between those points and the
    walk lasts until the last of them."""
    if profile:
        when, what = [float(p[0]) for p in profile], [float(p[1]) for p in profile]
        if when != sorted(when) or when[0] != 0 or min(what) < 0:
            raise SystemExit("--profile: seconds:m/s points in order, the first at 0 s, no speed under 0")
        ask, seconds = max(what), when[-1]
    mo = motors(m)
    if mo["names"] != doc["joints"]:
        raise SystemExit("this policy was learned on other motors than this file has")
    mo["limit"] = np.minimum(np.array(doc.get("limit_nm", mo["peak"])), capped(mo, cap)["limit"])  # the torque it learned with, or less
    faces = doc["format"] != "instar-walk/1"                  # the first walks were not told which way they faced
    kp, pose, legs = np.array(doc["kp"]), np.array(doc["pose"]), np.array(doc["legs"])
    foot, corners = soles(m)
    m.opt.timestep = DT
    d = mujoco.MjData(m)
    d.qpos[:] = doc["start"]
    mujoco.mj_forward(m, d)
    layers = [(np.array(l["w"]), np.array(l["b"])) for l in doc["layers"]]
    mean, std = np.array(doc["mean"]), np.array(doc["std"])
    step, last = FRAMES * DT, np.zeros(len(legs))
    used, spun, later, bent, sat = np.zeros(m.nu), np.zeros(m.nu), np.zeros(m.nu), np.zeros(m.nu), np.zeros(m.nu)
    past, run, longest, ticks = np.zeros(m.nu), np.zeros(m.nu), np.zeros(m.nu), 0
    was_on, landings, heights, tilt, fell_at, touched = np.array([True, True]), [[], []], [], 0.0, None, {}
    went, leaned, landed = [float(d.qpos[0])], [], []  # for a profile: where it was after each decision, how far it leaned, when a foot came down
    renderer, frames = None, []
    if gif:
        try:
            renderer, cam = mujoco.Renderer(m, 360, 480), mujoco.MjvCamera()
            cam.type, cam.trackbodyid = mujoco.mjtCamera.mjCAMERA_TRACKING, 1
            cam.distance, cam.azimuth, cam.elevation, cam.lookat[2] = 2.2, 120, -12, 0.45
        except Exception as e:
            print("cannot draw here:", e)
    for k in range(int(seconds / step)):
        w, x, y, z = d.qpos[3:7]
        rot = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])
        down = rot.T @ np.array([0.0, 0.0, -1.0])
        turn = 2 * math.pi * ((k * step / doc["period_s"]) % 1.0)
        turned = [math.atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z))] if faces else []
        now = float(np.interp(k * step, when, what)) if profile else ask * min(1.0, k * step / ramp) if ramp > 0 else ask
        obs = np.concatenate([d.qvel[3:6], down, turned, [now], [math.sin(turn)], [math.cos(turn)], d.qpos[mo["q"]] - pose, d.qvel[mo["v"]] * 0.05, last])
        h = (obs - mean) / (std + 1e-8)
        for i, (a, b) in enumerate(layers):
            h = h @ a + b
            if i < len(layers) - 1:
                h = h / (1 + np.exp(-h))
        last = np.tanh(h[: len(legs)])
        target = pose.copy()
        target[legs] += doc["reach_rad"] * last
        target = np.clip(target, mo["lo"], mo["hi"])
        for tick in range(FRAMES):
            d.ctrl[:] = torque(np, mo, target, d.qpos[mo["q"]], d.qvel[mo["v"]], kp)
            mujoco.mj_step(m, d)
            used, spun = np.maximum(used, np.abs(d.ctrl)), np.maximum(spun, np.abs(d.qvel[mo["v"]]))
            for pair in {(c.geom1, c.geom2) for c in d.contact[: d.ncon] if m.geom_bodyid[c.geom1] and m.geom_bodyid[c.geom2]}:  # part on part, not on the floor
                touched[pair] = touched.get(pair, 0) + 1
            if tick:
                later = np.maximum(later, np.abs(d.ctrl))  # the first tick answers the step in the target; this is the rest
            over = np.abs(d.ctrl) > margin * mo["peak"]
            past, run, ticks = past + over, np.where(over, run + 1, 0), ticks + 1
            longest = np.maximum(longest, run)
        on = feet(np, d.geom_xpos[foot], d.geom_xmat[foot], corners)[0] < DOWN
        for f in range(2):
            if on[f] and not was_on[f]:
                landings[f].append(float(d.geom_xpos[foot[f]][0]))
                landed.append((k + 1) * step)
        was_on = on
        heights.append(float(d.qpos[2]))
        bent = np.maximum(bent, np.abs(d.qpos[mo["q"]] - pose))
        sat += d.qpos[mo["q"]] - pose
        tilt = max(tilt, math.degrees(math.acos(max(-1.0, min(1.0, -down[2])))))
        went.append(float(d.qpos[0]))
        leaned.append(math.degrees(math.acos(max(-1.0, min(1.0, -down[2])))))
        if renderer is not None and k % 2 == 0 and k * step < 12:
            renderer.update_scene(d, cam)
            frames.append(renderer.render().copy())
        if -down[2] < 0.5 or d.qpos[2] < 0.5 * doc["start"][2]:
            fell_at = round((k + 1) * step, 2)
            break
    lasted = (k + 1) * step
    strides = [b - a for f in range(2) for a, b in zip(landings[f], landings[f][1:])]
    w, x, y, z = d.qpos[3:7]
    kinds = {}
    for i, n in enumerate(mo["names"]):
        kind = n.rsplit("_", 1)[0] if n.endswith(("_l", "_r")) else n
        torque_share = float(used[i] / mo["peak"][i])
        speed_share = float(spun[i] / mo["w0"][i]) if np.isfinite(mo["w0"][i]) else None
        old = kinds.get(kind, {"torque": 0.0, "speed": None, "past": 0.0, "long": 0.0, "later": 0.0, "bent": 0.0})
        kinds[kind] = {"torque": round(max(old["torque"], torque_share), 3), "speed": None if speed_share is None else round(max(old["speed"] or 0.0, speed_share), 3),
                       "later": round(max(old["later"], float(later[i] / mo["peak"][i])), 3), "bent": round(max(old["bent"], math.degrees(float(bent[i]))), 1),
                       "past": round(max(old["past"], float(past[i] / max(1, ticks))), 3), "long": round(max(old["long"], float(longest[i] * DT)), 3)}
    held = [mo["limit"][i] / mo["peak"][i] for i, n in enumerate(mo["names"]) if n.startswith(CAPPED)]
    stood = []  # for a profile: each stretch in which it was asked for no speed at all
    for (t0, v0), (t1, v1) in zip(profile or [], (profile or [])[1:]):
        if v0 == 0 and v1 == 0 and t0 < lasted:
            i0, i1 = int(round(t0 / step)), min(int(round(t1 / step)), k + 1)
            stood.append({"from_s": t0, "to_s": round(i1 * step, 2), "forward_m": round(went[i1] - went[i0], 3), "feet_came_down": sum(t0 < s <= t1 for s in landed),
                          "last_came_down_at_s": max([round(s, 2) for s in landed if t0 < s <= t1], default=None), "most_tilt_deg": round(max(leaned[i0:i1], default=0.0), 1)})
    rep = {
        "asked_mps": ask, **({"ramp_s": ramp} if ramp > 0 else {}), **({"asked_at_s": [list(p) for p in profile], "asked_to_stand": stood} if profile else {}),
        "seconds": round(lasted, 2), "fell_at_s": fell_at,
        "forward_m": round(float(d.qpos[0] - doc["start"][0]), 3), "sideways_m": round(float(d.qpos[1] - doc["start"][1]), 3),
        "speed_mps": round(float(d.qpos[0] - doc["start"][0]) / lasted, 3),
        "turned_deg": round(math.degrees(math.atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z))), 1),
        "height_m": round(float(np.mean(heights)), 3), "most_tilt_deg": round(tilt, 1),
        "steps": len(landings[0]) + len(landings[1]), "stride_m": round(float(np.mean(strides)), 3) if strides else None,
        "share_of_peak_torque": {k: v["torque"] for k, v in kinds.items()}, "share_of_no_load_speed": {k: v["speed"] for k, v in kinds.items()},
        "share_of_peak_torque_after_first_tick": {k: v["later"] for k, v in kinds.items()}, "most_deg_from_pose": {k: v["bent"] for k, v in kinds.items()},
        "mean_deg_from_pose": {n: round(math.degrees(float(sat[i]) / (k + 1)), 1) for i, n in enumerate(mo["names"])},
        "driven": sorted({n.rsplit("_", 1)[0] if n.endswith(("_l", "_r")) else n for n in (mo["names"][i] for i in legs)}),
        "knees_and_ankles_held_to": round(float(min(held)), 3) if held else 1.0, "margin": margin,
        "share_of_time_past_margin": {k: v["past"] for k, v in kinds.items()}, "longest_s_past_margin": {k: v["long"] for k, v in kinds.items()},
        "touched_s": {"+".join(sorted(m.geom(g).name for g in pair)): round(n * DT, 3) for pair, n in sorted(touched.items(), key=lambda kv: -kv[1])},
    }
    if frames and gif:
        from PIL import Image
        ims = [Image.fromarray(f) for f in frames]
        ims[0].save(gif, save_all=True, append_images=ims[1:], duration=int(2000 * step), loop=0, optimize=True)
    return rep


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
    mo = preferring(driving(capped(motors(m), a.cap), a.also.split(",")), a.steady.split(","), a.against.split(","))
    pose, qpos0 = standing(mujoco, m, mo)
    limits = sorted({(float(p), float(w)) for p, w in zip(mo["peak"], mo["w0"])}, reverse=True)
    print(f"{m.nu} motors, {len(mo['driven'])} of them driven, {m.body_mass.sum():.3f} kg, pelvis at {qpos0[2]:.3f} m, on {jax.devices()[0]}")
    if len(mo["driven"]) > len(mo["legs"]):
        print("beside the legs it drives: " + ", ".join(mo["names"][i] for i in mo["driven"] if i not in set(mo["legs"].tolist())), flush=True)
    if len(mo["steady"]) or len(mo["one"]):
        print("a little is given for: " + ", ".join([f"{mo['names'][i]} near its pose" for i in mo["steady"]] + [f"{mo['names'][i]} against {mo['names'][j]}" for i, j in zip(mo["one"], mo["other"])]), flush=True)
    if m.npair:
        print("while it learns these may meet: " + ", ".join(f"{m.geom(int(m.pair_geom1[i])).name}+{m.geom(int(m.pair_geom2[i])).name}" for i in range(m.npair)), flush=True)
    print("speed limits: " + ", ".join(f"{p:g} N m to {w:.1f} rad/s" if np.isfinite(w) else f"{p:g} N m none" for p, w in limits), flush=True)
    if a.cap < 1:
        print(f"knees and ankles held to {a.cap:.0%} of their peak: " + ", ".join(f"{n} {l:g} N m" for n, l, p in zip(mo["names"], mo["limit"], mo["peak"]) if l < p and n.endswith("_l")), flush=True)
    if a.ramped:
        print(f"the asked speed moves inside each try: from nothing to at most {SPEEDS[1]:g} m/s and back to nothing, at {RAMPS[0]:g} to {RAMPS[1]:g} m/s a second; asked for nothing, it is to stand", flush=True)
    if a.level:
        print(f"it earns {LEVEL[0]:g} for a level trunk, 37% of that at {math.degrees(math.asin(math.sqrt(LEVEL[1]))):.1f} degrees of lean", flush=True)
    if a.home:
        print(f"asked for nothing, it earns {HOME[0]:g} for its driven joints at the pose it stands in, 37% of that at {math.sqrt(HOME[1]):g} rad from it on average", flush=True)
    if a.gentle:
        print(f"it earns {GENTLE[0]:g} when no target moves between two decisions, 37% of that when the one that moves furthest moves {math.sqrt(GENTLE[1]):g} rad", flush=True)
    apart, parts = [], {m.geom(g).name for g in range(m.ngeom)}
    for pair in (p for p in a.apart.split(",") if p):
        if pair not in touching:
            raise SystemExit(f"--apart {pair}: name it under --touching as well, or the two pass through each other while it learns")
        x, _, y = pair.partition("+")
        apart += [(int(m.geom(one).id), int(m.geom(other).id)) for one, other in ([(x, y)] if {x, y} <= parts else [(x + side, y + side) for side in ("_l", "_r")])]
    if apart:
        print(f"these are to stay off each other, at a cost of {APART:g} for every decision that ends with a pair in contact: " + ", ".join(f"{m.geom(x).name}+{m.geom(y).name}" for x, y in apart), flush=True)
    env = environment(m, mo, pose, qpos0, a.ramped, a.level, a.home, a.gentle, apart)
    hidden = (256, 128, 128)
    if a.smoke:
        a.steps, a.envs = 20_000, 8
    began, curve, kept = time.time(), [], {}

    class Enough(Exception):
        pass

    def keep(steps, make_policy, params):
        kept.update(params=params, steps=steps)
        save(out, params, mo, pose, qpos0, hidden, steps, a.ramped)

    def progress(steps, metrics):
        n = max(1.0, float(metrics.get("eval/avg_episode_length", 1.0)))
        row = {"steps": int(steps), "reward": round(float(metrics.get("eval/episode_reward", 0.0)), 3), "stayed_up_s": round(n * FRAMES * DT, 2),
               "speed_mps": round(float(metrics.get("eval/episode_speed", 0.0)) / n, 3), "in_step": round(float(metrics.get("eval/episode_in step", 0.0)) / n, 3),
               "turned_deg": round(math.degrees(float(metrics.get("eval/episode_turned", 0.0)) / n), 1), "hardest_share": round(float(metrics.get("eval/episode_torque", 0.0)) / n, 3), "minutes": round((time.time() - began) / 60, 1)}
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
            learning_rate=3e-4, entropy_cost=5e-3, discounting=0.97, reward_scaling=1.0, max_grad_norm=1.0, normalize_observations=True,
            network_factory=factory, seed=a.seed, num_evals=2 if a.smoke else 21, num_eval_envs=min(128, a.envs), deterministic_eval=True,
            progress_fn=progress, policy_params_fn=keep, randomization_fn=shaken(jax),
        )
    except Enough:
        print(f"stopped at {a.minutes:g} minutes, keeping what it had learned by then")
    doc = save(out, kept["params"], mo, pose, qpos0, hidden, kept["steps"], a.ramped)
    asked = sorted({SPEEDS[0], a.ask, SPEEDS[1]})
    if a.ramped:  # measured the way it learned: from standing, up, along, down, standing. And asked at once beside it
        rep = {"walks": [play(mujoco, written, doc, profile=there_and_back(v), gif=out / "walk.gif" if v == a.ask else None) for v in asked],
               "asked_at_once": [play(mujoco, written, doc, ask=v) for v in asked]}
    else:
        rep = {"walks": [play(mujoco, written, doc, ask=v, gif=out / "walk.gif" if v == a.ask else None) for v in asked]}
    if a.cap > MARGIN:
        rep["held_to_margin"] = [play(mujoco, written, doc, ask=v, cap=MARGIN) for v in asked]
    rep.update(learned_steps=int(kept["steps"]), copies=a.envs, met_while_learning=["soles+floor"] + touching, kept_apart=[f"{m.geom(x).name}+{m.geom(y).name}" for x, y in apart], ramped=bool(a.ramped),
               a_little_for={"near_its_pose": [mo["names"][i] for i in mo["steady"]], "against": [f"{mo['names'][i]}+{mo['names'][j]}" for i, j in zip(mo["one"], mo["other"])],
                             **({"level_trunk": list(LEVEL)} if a.level else {}), **({"its_pose_when_asked_for_nothing": list(HOME)} if a.home else {}), **({"targets_that_move_little": list(GENTLE)} if a.gentle else {})}, minutes=round((time.time() - began) / 60, 1), device=str(jax.devices()[0]), curve=curve)
    (out / "report.json").write_text(json.dumps(rep, indent=1))
    for walk in rep["walks"] + rep.get("asked_at_once", []) + rep.get("held_to_margin", []):
        print(json.dumps(walk))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("model")
    ap.add_argument("--out", default="out/walk")
    ap.add_argument("--steps", type=int, default=150_000_000)
    ap.add_argument("--envs", type=int, default=4096, help="copies of the body walking at once")
    ap.add_argument("--minutes", type=float, default=0, help="stop learning after this long and keep what there is")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--cap", type=float, default=1.0, help="the share of its peak torque a knee or ankle motor may give, 0.6 for 60%%; with --play it holds a saved walk back")
    ap.add_argument("--also", default="", help="more motors for it to drive beside the legs, by the start of their names: waist,shoulder,elbow")
    ap.add_argument("--touching", default="", help="parts that may meet while it learns, beside soles and floor: hand+thigh,fore+thigh")
    ap.add_argument("--steady", default="", help="joints it earns a little for keeping near the pose it stands in, by the start of their motors' names: waist")
    ap.add_argument("--against", default="", help="pairs of joints it earns a little for moving opposite ways, each side with its own: shoulder_pitch+hip_pitch")
    ap.add_argument("--margin", type=float, default=MARGIN, help="with --play: the share of its peak past which a motor's time is counted")
    ap.add_argument("--ask", type=float, default=0.3, help="m/s the finished walk is asked for")
    ap.add_argument("--ramp", type=float, default=0.0, help="with --play: seconds over which the asked speed rises from nothing, instead of being asked at once")
    ap.add_argument("--ramped", action="store_true", help="while it learns, the asked speed starts at nothing in each try, rises, may change, and falls back to nothing, where it is to stand")
    ap.add_argument("--level", action="store_true", help="while it learns, it earns for a trunk that leans neither forward nor sideways")
    ap.add_argument("--home", action="store_true", help="with --ramped: while the asked speed is nothing, it earns for its driven joints being at the pose it stands in")
    ap.add_argument("--gentle", action="store_true", help="while it learns, it earns for targets that move little from one decision to the next")
    ap.add_argument("--apart", default="", help="pairs from --touching that are to stay off each other while it learns, at a cost for every decision that ends with them in contact: hand+thigh")
    ap.add_argument("--profile", default="", help="with --play: the asked speed over time as seconds:m/s points, 0:0,1:0,3:0.45,14:0.45,16:0,20:0; straight lines between them, and the walk lasts until the last")
    ap.add_argument("--smoke", action="store_true", help="a few seconds of learning, to see that everything runs")
    ap.add_argument("--play", help="a policy.json: walk it on the model and print the measurements")
    a = ap.parse_args()
    try:
        import mujoco
    except ImportError:
        raise SystemExit("pip install mujoco")
    if a.play:
        doc = json.loads(Path(a.play).read_text())
        print(json.dumps(play(mujoco, mujoco.MjModel.from_xml_path(a.model), doc, ask=a.ask, gif=Path(a.out) / "walk.gif" if a.out != "out/walk" else None, cap=a.cap, margin=a.margin, ramp=a.ramp,
                              profile=[tuple(float(x) for x in p.split(":")) for p in a.profile.split(",") if p] or None), indent=1))
        return
    if a.home and not a.ramped:
        raise SystemExit("--home needs --ramped: without it the asked speed is never nothing")
    try:
        learn(a, mujoco)
    except ImportError as e:
        raise SystemExit(f"{e}. Learning needs: pip install jax mujoco-mjx brax pillow")


if __name__ == "__main__":
    main()
