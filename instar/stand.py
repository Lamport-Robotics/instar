"""Stands a body model up in MuJoCo and pushes it. This is what is run when the mind asks for a standing test.

    python -m instar.stand written/sim/instar.xml
    python -m instar.stand written/sim/instar.xml bent

Every joint is held at the pose it starts in by a plain position hold, capped at the motor's own limit.
That pose is the one the file opens in, or a keyframe of the file when its name is given.
A motor that carries user="..." in the file has that as its no-load speed in rad/s: its torque then
falls in a straight line from the peak at rest to nothing at that speed. Braking keeps the full peak.
Nothing here is learned: it shows whether the body as drawn can stand at all, and what that costs each joint."""
import sys

import numpy as np

SECONDS = 10.0
PUSH_AT, PUSH_FOR = 3.0, 0.1
PUSHES = [(name, n, np.array(way) * n) for n in (20, 40) for name, way in (("forward", (1, 0, 0)), ("back", (-1, 0, 0)), ("sideways", (0, 1, 0)))]


def gains(peak):
    """Stiffness and damping of the hold, from how strong the motor is."""
    kp = np.where(peak >= 20, 200.0, np.where(peak >= 10, 30.0, 5.0))
    return kp, kp / 25


def speeds(m):
    """Each motor's no-load speed in rad/s, from user="..." on the motor. None where the file gives none."""
    if m.nuser_actuator < 1:
        return None
    w = m.actuator_user[:, 0].copy()
    return np.where(w > 0, w, np.inf)


def reach(peak, w0, qd):
    """The most torque a motor can give each way at the speed its joint is turning."""
    if w0 is None:
        return -peak, peak
    return -peak * np.clip(1 + qd / w0, 0, 1), peak * np.clip(1 - qd / w0, 0, 1)


def pose(mujoco, m, d, key):
    """Back to the starting pose, standing still."""
    if key < 0:
        mujoco.mj_resetData(m, d)
    else:
        mujoco.mj_resetDataKeyframe(m, d, key)
    mujoco.mj_forward(m, d)


def run(mujoco, m, d, root, chest, push=None, seconds=SECONDS, hold=True, key=-1):
    pose(mujoco, m, d, key)
    joint = m.actuator_trnid[:, 0]
    q, v = m.jnt_qposadr[joint], m.jnt_dofadr[joint]
    start, height = d.qpos[q].copy(), d.xpos[root][2]
    peak = m.actuator_ctrlrange[:, 1]
    kp, kd = gains(peak)
    w0 = speeds(m)
    used, sway = np.zeros(m.nu), 0.0
    for k in range(int(seconds / m.opt.timestep)):
        t = k * m.opt.timestep
        if hold:
            d.ctrl[:] = np.clip(kp * (start - d.qpos[q]) - kd * d.qvel[v], *reach(peak, w0, d.qvel[v]))
            if t > 0.5:  # after it has settled on its feet
                used = np.maximum(used, np.abs(d.ctrl))
        d.xfrc_applied[:] = 0
        if push is not None and PUSH_AT <= t < PUSH_AT + PUSH_FOR:
            d.xfrc_applied[chest, :3] = push
        mujoco.mj_step(m, d)
        lean = float(np.degrees(np.arccos(np.clip(d.xmat[root][8], -1, 1))))
        sway = max(sway, lean)
    return {"stood": bool(d.xpos[root][2] > height - 0.06 and lean < 10), "lean": lean, "sway": sway, "used": used / peak, "nm": used}


def main():
    if len(sys.argv) not in (2, 3):
        raise SystemExit(__doc__)
    try:
        import mujoco
    except ImportError:
        raise SystemExit("pip install mujoco")
    m = mujoco.MjModel.from_xml_path(sys.argv[1])
    d = mujoco.MjData(m)
    key = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_KEY, sys.argv[2]) if len(sys.argv) == 3 else -1
    if len(sys.argv) == 3 and key < 0:
        raise SystemExit(f"no keyframe named {sys.argv[2]} in this file")
    pose(mujoco, m, d, key)
    name = lambda kind, i: mujoco.mj_id2name(m, kind, i)
    root = int(m.jnt_bodyid[list(m.jnt_type).index(mujoco.mjtJoint.mjJNT_FREE)])
    chest = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, "torso")
    chest = chest if chest >= 0 else root
    motors = [name(mujoco.mjtObj.mjOBJ_ACTUATOR, i) for i in range(m.nu)]
    top = max(d.geom_xpos[g][2] + (m.geom_size[g][2] if m.geom_type[g] == mujoco.mjtGeom.mjGEOM_BOX else m.geom_size[g][0]) for g in range(m.ngeom) if m.geom_bodyid[g])
    print(f"mujoco {mujoco.__version__}: {m.njnt - 1} joints, {m.nu} motors, {m.body_mass.sum():.3f} kg, {top:.3f} m tall" + (f", from the pose {sys.argv[2]}" if key >= 0 else ""))
    w0 = speeds(m)
    if w0 is None:
        print("no motor has a speed limit in this file: each gives its full torque at any speed")
    else:
        kinds = sorted({(float(m.actuator_ctrlrange[i, 1]), float(w0[i])) for i in range(m.nu)}, reverse=True)
        print("speed limits: " + ", ".join(f"{t:g} N m motors to {w:.1f} rad/s" if np.isfinite(w) else f"{t:g} N m motors none" for t, w in kinds))
    low = min(d.geom_xpos[g][2] - m.geom_size[g][2] for g in range(m.ngeom) if (name(mujoco.mjtObj.mjOBJ_GEOM, g) or "").startswith("foot"))
    print(f"soles start {1000 * low:+.1f} mm from the floor")
    weight = d.subtree_com[root][0]
    for g in range(m.ngeom):
        if (name(mujoco.mjtObj.mjOBJ_GEOM, g) or "").startswith("foot"):
            x, y, half = d.geom_xpos[g][0], d.geom_xpos[g][1], m.geom_size[g]
            print(f"{name(mujoco.mjtObj.mjOBJ_GEOM, g)}: {2000 * half[0]:.0f} by {2000 * half[1]:.0f} mm, {1000 * (x + half[0] - weight):.0f} mm of sole ahead of the body's weight and {1000 * (weight - x + half[0]):.0f} mm behind")
    r = run(mujoco, m, d, root, chest, seconds=2.0, hold=False, key=key)
    print("no torque, 2 s:", "still up, which is wrong" if r["stood"] else "falls, as it should")
    r = run(mujoco, m, d, root, chest, key=key)
    print(f"held, {SECONDS:g} s: {'stood' if r['stood'] else 'fell'}, leaning {r['lean']:.1f} degrees")
    for i in np.argsort(-r["used"])[:8]:
        if r["nm"][i] >= 0.05:
            print(f"  {motors[i]}: {r['nm'][i]:.2f} N m, {100 * r['used'][i]:.0f}% of its limit")
    for way, n, force in PUSHES:
        r = run(mujoco, m, d, root, chest, push=force, key=key)
        i = int(np.argmax(r["used"]))
        print(f"push {way}, {n} N for {PUSH_FOR:g} s at the chest: {'stood' if r['stood'] else 'fell'}, swayed {r['sway']:.1f} degrees, {motors[i]} at {100 * r['used'][i]:.0f}% of its limit")


if __name__ == "__main__":
    main()
