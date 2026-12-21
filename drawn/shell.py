#!/usr/bin/env python3
"""The outside of Instar's body: a faceted body on every link, flat plates with cut corners on it, a
machined cap on every joint. The joints and the parts inside are those of build.py; nothing here moves
a joint or changes a part.

    python shell.py        ->  out/instar_shell.obj, one object per part named material__link__name

World coordinates, metres, x forward, y left, z up, standing straight. The left side is built and
mirrored.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from shapes import AXIS, Mesh, Section, _ring, capsule, cbox, disc, lathe, merge, panel, rot_x, rot_y, rot_z, sellipsoid, tube, z_to

OUT = Path(__file__).resolve().parent / "out"

HIP = (0.0378, 0.0605, 0.4651)
KNEE = (0.0378, 0.0605, 0.2571)
ANK = (0.0378, 0.0605, 0.0650)
SHO = (0.0378, 0.1407, 0.7223)
ELB = (0.0378, 0.1513, 0.5218)
C = -0.28          # corner cut of the limb sections
RAISE = 0.010      # everything above the feet stands this much higher than build.py draws it: ankle axis 75 mm
SIDED = {"hipyaw", "hiproll", "thigh", "shank", "anklep", "foot", "shoulderp", "upper", "fore", "hand"}

PARTS: list[tuple[str, Mesh]] = []


def add(mat: str, link: str, name: str, *meshes: Mesh) -> None:
    PARTS.append((f"{mat}__{link}__{name}", merge(*meshes)))


# a tube built along z, laid along x: world x = its z, world z = minus its x
XR = np.array([[0.0, 0.0, 1.0], [0.0, 1.0, 0.0], [-1.0, 0.0, 0.0]])
DIR = {"+x": rot_y(math.pi / 2), "-x": rot_y(-math.pi / 2), "+y": rot_x(-math.pi / 2), "-y": rot_x(math.pi / 2),
       "+z": np.eye(3), "-z": rot_x(math.pi)}


def xkeys(keys):
    return [(x, hz, hy, p, -cz, cy) for x, hz, hy, p, cz, cy in keys]


def xtube(keys, **kw) -> Mesh:
    """keys: (x, half height, half width, cut, centre z, centre y)."""
    return tube(xkeys(keys), **kw).rot(XR)


def surf(keys, th, z, off):
    """A point on the section at angle th (degrees) and height z, pushed out by off, and the outward normal there."""
    sec = Section(keys)
    r = [float(v) for v in sec.at(z)]

    def pt(t):
        x, y = _ring(np.array([t]), r[0] + off, r[1] + off, r[2], r[3], r[4])
        return np.array([float(x[0]), float(y[0]), z])

    p = pt(th)
    t = pt(th + 0.4) - pt(th - 0.4)
    n = np.array([t[1], -t[0], 0.0])
    return p, n / max(np.linalg.norm(n), 1e-12)


def screw(p, n, r=0.0017, proud=0.0004) -> Mesh:
    return disc(r, 0.0016, f=0.0004, n=12).rot(z_to(n)).move(*(p + n * (proud - 0.0008 + 0.0008)))


def plate(mat, link, name, keys, th0, th1, z0, z1, corner=0.012, thick=0.0040, gap=0.0012, screws=True, x=False):
    k = xkeys(keys) if x else keys
    m = panel(k, th0, th1, z0, z1, gap=gap, thick=thick, corner=corner)
    sc = []
    if screws:
        sec = Section(k)
        r = [float(v) for v in sec.at(0.5 * (z0 + z1))]
        rbar = 0.5 * (r[0] + r[1]) + gap + thick
        ins = 0.5 * corner + 0.0048
        dth = math.degrees(ins / rbar)
        for th in (th0 + dth, th1 - dth):
            for z in (z0 + ins, z1 - ins):
                p, n = surf(k, th, z, gap + thick)
                sc.append(screw(p, n))
    if x:
        m = m.rot(XR)
        sc = [s.rot(XR) for s in sc]
    add(mat, link, name, m)
    if sc:
        add("screw", link, name + "_screws", *sc)


def capdisc(r, h, n=64) -> Mesh:
    f, d = 0.0012, 0.0016
    pts = [(1e-4, 0.0), (r, 0.0), (r, h - f), (r - f, h), (0.46 * r, h), (0.42 * r, h - d), (1e-4, h - d)]
    return lathe(pts, n, "z")


def joint_cap(link, name, r, h, d, at, bolts=6, tick=True):
    """A dark anodised cap on a joint with a bright machined rim: it sits with its back at `at` and
    stands h out along d."""
    R = DIR[d]

    def put(m: Mesh) -> Mesh:
        return m.rot(R).move(*at)

    add("cap", link, name, put(capdisc(r, h)))
    add("alu", link, name + "_rim", put(disc(r + 0.0014, 0.0016, f=0.0004, n=64).move(0, 0, 0.0008)))
    sc = []
    for k in range(bolts):
        a = 2 * math.pi * (k + 0.5) / bolts
        sc.append(disc(0.0025, 0.0020, f=0.0005, n=14).move(0.73 * r * math.cos(a), 0.73 * r * math.sin(a), h + 0.0002))
    add("bolt", link, name + "_screws", put(merge(*sc)))
    add("alu", link, name + "_hub", put(disc(0.30 * r, 0.0020, f=0.0005, n=40).move(0, 0, h - 0.0016 + 0.0010)))
    if tick:
        up = np.array([1.0, 0.0, 0.0]) if d[1] == "z" else np.array([0.0, 0.0, 1.0])
        u = R.T @ up
        ang = math.atan2(u[1], u[0])
        t = cbox(0.0046, 0.0020, 0.0007, c=0.0002).rot(rot_z(ang)).move(u[0] * (r - 0.0034), u[1] * (r - 0.0034), h + 0.0001)
        add("accent", link, name + "_tick", put(t))


# ------------------------------------------------------------------------------------------------ leg
YR = rot_x(-math.pi / 2)   # a tube built along z, laid along y: 0 deg = front, 90 = down, 180 = back, 270 = up


def ytube(keys, at, **kw) -> Mesh:
    return tube(keys, **kw).rot(YR).move(*at)


def leg() -> None:
    """No joint shows its motor as a drum. The hip motors sit in faceted pods, the knee motor sits up in
    the thigh and turns the knee through a link inside the thigh's lower front, the ankle roll motor sits
    in the calf and works the foot through a rod at the heel, the ankle pitch motor sits in the flared
    bottom of the shin."""
    hx, hy, hz = HIP
    kx, kz = KNEE[0], KNEE[2]
    ax, az = ANK[0], ANK[2]

    # hip: the roll motor behind the joint, in a tapered pod under the pelvis
    L = "hipyaw"
    GL = [(-0.0790, 0.0350, 0.0360, -0.30, hz, hy), (-0.0640, 0.0462, 0.0472, -0.30, hz, hy), (-0.0125, 0.0462, 0.0472, -0.30, hz, hy)]
    add("graphite", L, "block", xtube(GL, n=32, cap0=0.003, cap1=0.002, res=0.005))
    plate("armor", L, "glute", GL, 44, 136, -0.0600, -0.0170, corner=0.011, x=True)
    add("armor2", L, "glute_end", cbox(0.0040, 0.0520, 0.0500, c=0.013).move(-0.0812, hy, hz))
    add("graphite", L, "neck", cbox(0.104, 0.052, 0.0068, c=0.002).move(-0.012, hy, 0.5152))
    add("alu", L, "yaw_ring", disc(0.040, 0.0056, f=0.0014, n=64).move(hx, hy, 0.5200))

    # hip: the pitch motor across the joint, in a pod with tapered ends
    L = "hiproll"
    HP = [(0.0330, 0.0385, 0.0385, -0.30), (0.0400, 0.0460, 0.0460, -0.30), (0.0800, 0.0460, 0.0460, -0.30), (0.0870, 0.0385, 0.0385, -0.30)]
    add("graphite", L, "pod", ytube(HP, (hx, 0.0, hz), n=32, cap0=0.002, cap1=0.002, res=0.004))
    add("armor", L, "guard", panel(HP, -62, 62, 0.0415, 0.0785, gap=0.0012, thick=0.0040, corner=0.010).rot(YR).move(hx, 0.0, hz))
    add("graphite", L, "hub", cbox(0.0120, 0.0480, 0.0600, c=0.004).move(-0.0100, hy, hz))

    # thigh: broad at the top around the knee motor, down to a narrow knuckle at the knee
    L = "thigh"
    ty = hy + 0.002
    TH = [(0.2640, 0.0250, 0.0178, C, kx, hy), (0.2860, 0.0345, 0.0295, C, 0.0362, ty), (0.3080, 0.0465, 0.0322, C, 0.0328, ty),
          (0.3450, 0.0560, 0.0335, C, 0.0300, ty), (0.3850, 0.0545, 0.0335, C, 0.0300, ty), (0.4110, 0.0470, 0.0322, C, 0.0320, ty)]
    add("graphite", L, "body", tube(TH, n=32, cap0=0.004, cap1=0.006, res=0.005))
    plate("armor", L, "front", TH, -60, 60, 0.3230, 0.4040, corner=0.016)
    plate("armor", L, "knee", TH, -54, 54, 0.2740, 0.3150, corner=0.010)
    plate("armor2", L, "back", TH, 120, 240, 0.2980, 0.4020, corner=0.014)
    plate("armor2", L, "side", TH, 70, 110, 0.3040, 0.3980, corner=0.008, screws=False)
    plate("armor2", L, "inner", TH, 250, 290, 0.3040, 0.3980, corner=0.008, screws=False)
    add("cap", L, "knuckle", disc(0.0205, 0.0360, f=0.0020, n=40, axis="y").move(kx, hy, kz))
    add("graphite", L, "hip_arm", cbox(0.0560, 0.0060, 0.0800, c=0.013).move(hx - 0.0020, 0.0902, hz - 0.0230))
    joint_cap(L, "hip_cap", 0.0240, 0.0045, "+y", (hx, 0.0932, hz))

    # shin: the calf round the roll motor, the flared bottom round the pitch motor, two cheeks at the knee
    L = "shank"
    SH = [(0.0300, 0.0400, 0.0310, C, ax, hy), (0.0650, 0.0500, 0.0330, C, ax, hy), (0.1150, 0.0540, 0.0332, C, 0.0240, hy),
          (0.1575, 0.0525, 0.0332, C, 0.0070, hy), (0.2000, 0.0450, 0.0315, C, 0.0150, hy), (0.2200, 0.0330, 0.0290, C, 0.0280, hy)]
    add("graphite", L, "body", tube(SH, n=32, cap0=0.004, cap1=0.005, res=0.005))
    plate("armor", L, "shin", SH, -60, 60, 0.1130, 0.2120, corner=0.015)
    plate("armor", L, "ankle", SH, -58, 58, 0.0800, 0.1070, corner=0.010)
    plate("armor", L, "calf", SH, 120, 240, 0.1150, 0.2040, corner=0.016)
    plate("armor2", L, "heel", SH, 124, 236, 0.0400, 0.1080, corner=0.012)
    plate("armor2", L, "side", SH, 70, 110, 0.0960, 0.2000, corner=0.008, screws=False)
    plate("armor2", L, "inner", SH, 250, 290, 0.0960, 0.2000, corner=0.008, screws=False)
    joint_cap(L, "ankle_cap", 0.0215, 0.0045, "+y", (ax, hy + 0.0332, az), bolts=5)
    for sg, d, nm in ((1.0, "+y", "o"), (-1.0, "-y", "i")):
        add("graphite", L, "cheek_" + nm, cbox(0.0400, 0.0060, 0.0620, c=0.010).move(0.0340, hy + sg * 0.0215, 0.2310))
        joint_cap(L, "knee_" + nm, 0.0180, 0.0040, d, (kx, hy + sg * 0.0245, kz), bolts=5, tick=sg > 0)

    # ankle: the pitch motor's output on the inside carries a cradle round the shin's bottom; the foot rolls in it
    L = "anklep"
    joint_cap(L, "cheek", 0.0250, 0.0045, "-y", (ax, hy - 0.0332, az), bolts=5, tick=False)
    for nm, sg in (("front", 1.0), ("rear", -1.0)):
        add("graphite", L, "arm_" + nm, cbox(0.0340, 0.0050, 0.0180, c=0.002).move(ax + sg * 0.0420, hy - 0.0355, az))
        add("graphite", L, "cross_" + nm, cbox(0.0060, 0.0400, 0.0160, c=0.002).move(ax + sg * 0.0575, hy - 0.0180, az))


# ------------------------------------------------------------------------------------------------ foot
LUG = (-0.0350, HIP[1] + 0.0300, 0.0590)   # where the roll rod meets the foot, as it finally stands
ROD_TOP = (-0.0100, HIP[1] + 0.0270, 0.1050)   # where it leaves the shin, before the raise


def foot() -> None:
    """A foot 190 x 80 mm: toe 105 mm ahead of the ankle, heel 85 mm behind. The upper is low under the
    shin's bottom and rises in front to an instep and behind to a heel counter. Drawn where it finally
    stands (not raised with the rest)."""
    L = "foot"
    hy = HIP[1]
    ax, az = ANK[0], ANK[2] + RAISE
    cy = hy + 0.001

    def key(x, top, w, base=0.0100):
        return (x, 0.5 * (top - base), w, -0.30, 0.5 * (top + base), cy)

    SHOE = [key(-0.0470, 0.0300, 0.0330), key(-0.0340, 0.0460, 0.0385), key(-0.0200, 0.0480, 0.0400), key(-0.0082, 0.0420, 0.0400),
            key(0.0098, 0.0265, 0.0400), key(0.0378, 0.0255, 0.0400), key(0.0658, 0.0265, 0.0400), key(0.0838, 0.0420, 0.0400),
            key(0.0980, 0.0480, 0.0400), key(0.1150, 0.0420, 0.0395), key(0.1320, 0.0300, 0.0375), key(0.1430, 0.0200, 0.0335)]
    add("graphite", L, "shoe", xtube(SHOE, n=32, cap0=0.004, cap1=0.004, res=0.004))
    SOLE = [(x, 0.0055, w, -0.22, 0.0055, cy) for x, w in ((-0.0490, 0.0345), (-0.0340, 0.0400), (0.1150, 0.0410), (0.1320, 0.0390), (0.1450, 0.0350))]
    add("sole", L, "sole", xtube(SOLE, n=32, cap0=0.002, cap1=0.002, res=0.006))
    plate("armor", L, "toe", SHOE, 122, 238, 0.1010, 0.1400, corner=0.010, thick=0.0032, x=True, screws=False)
    plate("armor", L, "heel", SHOE, 122, 238, -0.0440, -0.0110, corner=0.009, thick=0.0032, x=True, screws=False)
    plate("armor2", L, "quarter_o", SHOE, 68, 112, -0.0400, 0.1320, corner=0.006, thick=0.0030, x=True, screws=False)
    plate("armor2", L, "quarter_i", SHOE, 248, 292, -0.0400, 0.1320, corner=0.006, thick=0.0030, x=True, screws=False)
    top = az + 0.0110
    for nm, x0, sgn in (("tongue", ax + 0.0660, 1.0), ("tab", ax - 0.0660, -1.0)):
        up = [(0.0400, 0.0042, 0.0220, -0.30, x0, hy), (az - 0.0120, 0.0040, 0.0160, -0.30, x0, hy), (top, 0.0040, 0.0120, -0.30, x0, hy)]
        add("graphite", L, nm, tube(up, n=24, cap0=0.002, cap1=0.003, res=0.004))
        add("alu", L, nm + "_pivot", disc(0.0074, 0.0028, f=0.0008, n=32, axis="x").move(x0 + sgn * 0.0052, hy, az))
        add("screw", L, nm + "_pin", disc(0.0030, 0.0016, f=0.0004, n=6, axis="x").move(x0 + sgn * 0.0070, hy, az))
    add("graphite", L, "lug", cbox(0.0120, 0.0080, 0.0180, c=0.002).move(LUG[0], LUG[1], LUG[2] - 0.0070))


# ------------------------------------------------------------------------------------------------ hand
S = 0.68   # scale of the hand: 4 fingers and a thumb, about 125 mm from wrist to fingertip
THUMB = np.array([0.4226, 0.0, -0.9063])


def phalanx(length, r, tip):
    """A finger segment hanging along -z from its joint: (material, mesh) pairs."""
    if tip:
        body = tube([(-length + r * 0.7, r * 0.66, r * 0.7, 3.0), (-length * 0.5, r * 0.8, r * 0.84, 3.0), (-0.004 * S, r * 0.9, r * 0.92, 3.0)],
                    n=16, cap0=r * 0.66, cap1=0.003 * S, res=0.005)
        return [("pad", body), ("pad", sellipsoid(r * 0.95, r * 0.95, r * 0.95, p=2.0, n=5))]
    core = tube([(-length, r * 0.86, r * 0.86), (0.0, r * 0.86, r * 0.86)], n=14, cap0=0.003 * S, cap1=0.003 * S, res=0.02)
    sleeve = tube([(-length + 0.008 * S, r * 1.04, r * 1.04, -0.3), (-0.009 * S, r * 1.1, r * 1.1, -0.3)], n=16, cap0=0.002 * S, cap1=0.002 * S, res=0.02)
    return [("graphite", core), ("graphite", sellipsoid(r, r, r, p=2.0, n=5)), ("armor", sleeve)]


def hand() -> None:
    """Left hand, hanging from the wrist with the palm towards the thigh, fingers at rest."""
    L = "hand"
    W = np.array([0.0, ELB[1], 0.3668])
    got: dict[str, list[Mesh]] = {}

    def put(mat, m, R=None, at=(0.0, 0.0, 0.0)):
        if R is not None:
            m = m.rot(R)
        got.setdefault(mat, []).append(m.move(*(W + np.asarray(at))))

    put("graphite", cbox(0.082 * S, 0.027 * S, 0.086 * S, c=0.007 * S).move(0, 0, -0.057 * S))
    put("armor", cbox(0.066 * S, 0.008 * S, 0.062 * S, c=0.004 * S).move(0, 0.0125 * S, -0.055 * S))
    put("pad", cbox(0.058 * S, 0.004 * S, 0.05 * S, c=0.0015 * S).move(-0.002 * S, -0.0128 * S, -0.064 * S))
    put("alu", capsule(0.0072 * S, 0.06 * S, n=14, axis="x").move(0, 0.001 * S, -0.1 * S))
    put("graphite", tube([(-0.016 * S, 0.021 * S, 0.017 * S, 3.0), (0.004 * S, 0.026 * S, 0.021 * S, 3.0)], n=28, cap0=0.002, cap1=0.002, res=0.01))
    fingers = ((0.029, -0.102, 16, 22), (0.0097, -0.104, 20, 26), (-0.0097, -0.101, 25, 30), (-0.029, -0.095, 31, 34))
    for fx, fz, c1, c2 in fingers:
        R1 = rot_x(-math.radians(c1))
        base = np.array([fx * S, 0.0, fz * S])
        for mat, m in phalanx(0.042 * S, 0.0088 * S, False):
            put(mat, m, R1, base)
        R2 = rot_x(-math.radians(c1 + c2))
        for mat, m in phalanx(0.0415 * S, 0.0083 * S, True):
            put(mat, m, R2, base + R1 @ np.array([0.0, 0.0, -0.042 * S]))
    # thumb: down beside the index finger, a little forward and turned in
    at = np.array([0.034 * S, -0.008 * S, -0.03 * S])
    d = THUMB.copy()
    for i, (ln, r, tip) in enumerate(((0.038, 0.0098, False), (0.032, 0.0093, False), (0.0335, 0.0088, True))):
        Rt = rot_x(-math.radians(6 + 7 * i)) @ z_to(-d)
        for mat, m in phalanx(ln * S, r * S, tip):
            put(mat, m, Rt, at)
        at = at + Rt @ np.array([0.0, 0.0, -ln * S])
    for mat, ms in got.items():
        add(mat, L, "hand_" + mat, *ms)


# ------------------------------------------------------------------------------------------------ arm
def arm() -> None:
    sx, sy, sz = SHO
    ex, ey, ez = ELB

    L = "shoulderp"
    add("alu", L, "ring", disc(0.031, 0.0042, f=0.001, n=64, axis="y").move(sx, 0.1096, sz))
    PD = [(0.004, 0.0335, 0.0325, -0.3, sz, 0.1445), (0.040, 0.0350, 0.0335, -0.3, sz, 0.1447), (0.074, 0.0325, 0.0315, -0.3, sz, 0.1445)]
    add("graphite", L, "pod", xtube(PD, n=32, cap0=0.005, cap1=0.005, res=0.006))
    plate("armor", L, "pauldron", PD, 64, 206, 0.011, 0.069, corner=0.012, x=True)
    joint_cap(L, "front", 0.0235, 0.004, "+x", (0.0788, sy, sz))

    # upper arm: it carries the elbow motor and runs down over it
    L = "upper"
    joint_cap(L, "hub", 0.027, 0.006, "-x", (-0.0008, sy, sz))
    add("graphite", L, "strap", cbox(0.0065, 0.044, 0.066, c=0.003).move(-0.0042, 0.1460, 0.699))
    UA = [(0.5235, 0.0318, 0.0272, C, 0.0372, ey + 0.002), (0.560, 0.0322, 0.0285, C, 0.0300, ey + 0.001),
          (0.610, 0.0335, 0.0305, C, 0.0200, ey), (0.686, 0.0330, 0.0305, C, 0.0150, ey)]
    add("graphite", L, "body", tube(UA, n=32, cap0=0.003, cap1=0.005, res=0.006))
    plate("armor", L, "outer", UA, 28, 152, 0.572, 0.678, corner=0.013)
    plate("armor2", L, "front", UA, -19, 19, 0.534, 0.672, corner=0.006, screws=False)
    joint_cap(L, "elbow_cap", 0.0235, 0.005, "+y", (ex, ey + 0.002 + 0.0274, ez))

    L = "fore"
    joint_cap(L, "elbow_in", 0.0235, 0.005, "-y", (ex, 0.1256, ez))
    add("graphite", L, "yoke", cbox(0.040, 0.005, 0.046, c=0.002).move(0.026, 0.1232, 0.4975))
    FA = [(0.375, 0.0275, 0.0235, C, 0.010, ey), (0.420, 0.0290, 0.0255, C, 0.011, ey), (0.490, 0.0300, 0.0270, C, 0.012, ey)]
    add("graphite", L, "body", tube(FA, n=32, cap0=0.003, cap1=0.004, res=0.006))
    plate("armor", L, "outer", FA, 28, 152, 0.387, 0.482, corner=0.012)
    plate("armor2", L, "front", FA, -19, 19, 0.392, 0.476, corner=0.006, screws=False)
    cuff = [(0.3690, 0.0290, 0.0250, C, 0.010, ey), (0.3735, 0.0290, 0.0250, C, 0.010, ey)]
    add("alu", L, "cuff", tube(cuff, n=32, cap0=0.0012, cap1=0.0012, res=0.01))


# ------------------------------------------------------------------------------------------------ trunk
def trunk() -> None:
    L = "pelvis"
    PV = [(0.5225, 0.060, 0.100, -0.24, 0.020), (0.548, 0.070, 0.109, -0.24, 0.018), (0.5745, 0.068, 0.106, -0.24, 0.016)]
    add("graphite", L, "body", tube(PV, n=32, cap0=0.004, cap1=0.012, res=0.006))
    plate("armor", L, "belt", PV, -21, 21, 0.529, 0.572, corner=0.010)
    plate("armor2", L, "belt_l", PV, 26, 63, 0.529, 0.572, corner=0.009)
    plate("armor2", L, "belt_r", PV, -63, -26, 0.529, 0.572, corner=0.009)
    plate("armor", L, "hip_l", PV, 70, 110, 0.529, 0.572, corner=0.010)
    plate("armor", L, "hip_r", PV, 250, 290, 0.529, 0.572, corner=0.010)
    plate("armor2", L, "back", PV, 118, 242, 0.529, 0.572, corner=0.012)
    add("armor", L, "skirt", tube([(0.4680, 0.0028, 0.0125, -0.25, 0.0730), (0.5250, 0.0028, 0.0240, -0.25, 0.0670)], n=24, cap0=0.001, cap1=0.001, res=0.006))
    add("graphite", L, "skirt_back", tube([(0.4740, 0.0030, 0.0095, -0.25, 0.0690), (0.5250, 0.0030, 0.0200, -0.25, 0.0630)], n=24, cap0=0.001, cap1=0.001, res=0.006))

    # the torso turns on the waist motor and comes down over it: a narrow waist under a broad chest
    L = "torso"
    K = -0.20
    TS = [(0.5925, 0.0495, 0.0560, K, 0.000), (0.614, 0.0540, 0.0630, K, 0.001), (0.640, 0.0650, 0.0770, K, 0.003),
          (0.690, 0.0725, 0.0880, K, 0.006), (0.735, 0.0740, 0.0920, K, 0.008), (0.763, 0.0690, 0.0870, K, 0.008)]
    add("graphite", L, "body", tube(TS, n=32, cap0=0.003, cap1=0.009, res=0.005))
    plate("armor", L, "chest", TS, -60, 60, 0.699, 0.758, corner=0.020)
    plate("armor2", L, "abdomen", TS, -55, 55, 0.645, 0.6905, corner=0.012)
    plate("armor2", L, "waist", TS, -44, 44, 0.598, 0.637, corner=0.010)
    add("accent", L, "line", panel(TS, 11, 41, 0.6933, 0.6962, gap=0.0006, thick=0.0020, corner=0.0008, edge=0.0005, res=0.02))
    plate("armor2", L, "flank_l", TS, 70, 110, 0.646, 0.686, corner=0.008)
    plate("armor2", L, "flank_r", TS, 250, 290, 0.646, 0.686, corner=0.008)
    plate("armor", L, "back", TS, 122, 238, 0.699, 0.758, corner=0.016)
    plate("armor2", L, "hatch", TS, 128, 232, 0.600, 0.6905, corner=0.014)
    add("graphite", L, "neck", tube([(0.762, 0.0250, 0.0250, 2.0), (0.776, 0.0215, 0.0215, 2.0), (0.7885, 0.0225, 0.0225, 2.0)], n=40, cap0=0.001, cap1=0.001, res=0.003))
    add("alu", L, "neck_ring", disc(0.0242, 0.0028, f=0.0008, n=48).move(0, 0, 0.7885))

    L = "head"
    HK = -0.22
    HD = [(0.7915, 0.0440, 0.0400, HK, 0.0060), (0.8120, 0.0600, 0.0530, HK, 0.0120), (0.8550, 0.0640, 0.0560, HK, 0.0135),
          (0.8820, 0.0600, 0.0530, HK, 0.0080), (0.8970, 0.0480, 0.0430, HK, 0.0020)]
    add("graphite", L, "body", tube(HD, n=32, cap0=0.004, cap1=0.006, res=0.005))
    plate("armor", L, "crown", HD, -64, 64, 0.8765, 0.8950, corner=0.008, screws=False)
    plate("armor", L, "jaw", HD, -62, 62, 0.7970, 0.8345, corner=0.012)
    plate("armor", L, "back", HD, 72, 288, 0.8010, 0.8900, corner=0.014)
    add("visor", L, "visor", panel(HD, -66, 66, 0.8385, 0.8715, gap=0.0005, thick=0.0020, corner=0.004, edge=0.0008))
    xf = 0.0135 + 0.0640 + 0.0026
    add("lens", L, "lenses", *[disc(r, 0.0010, f=0.0003, n=28, axis="x").move(xf, y, 0.8548)
                              for y, r in ((0.0320, 0.0052), (0.0120, 0.0040), (-0.0120, 0.0052), (-0.0320, 0.0052))])
    for sg in (1.0, -1.0):
        add("alu", L, "ear" + ("_l" if sg > 0 else "_r"), disc(0.0105, 0.0030, f=0.0008, n=40, axis="y").move(0.0110, sg * 0.0572, 0.8548))
    # two blade aerials of unequal length at the back of the crown
    for nm, yy, hh in (("aerial_a", -0.0270, 0.0400), ("aerial_b", 0.0270, 0.0230)):
        fin = tube([(0.0, 0.0115, 0.0015, -0.25, 0.0, 0.0), (hh, 0.0036, 0.0011, -0.25, -0.45 * hh, 0.0)], n=16, cap0=0.0004, cap1=0.001, res=0.004)
        add("graphite", L, nm, fin.move(-0.0260, yy, 0.9000))
        add("accent", L, nm + "_tip", cbox(0.0062, 0.0024, 0.0030, c=0.0006).move(-0.0260 - 0.45 * hh, yy, 0.9000 + hh - 0.0030))


def write_all(path: Path, parts, crease=38.0) -> None:
    lines, vo, no = [], 0, 0
    for name, m in parts:
        n = np.round(m.corner_normals(crease), 4) + 0.0
        un, inv = np.unique(n, axis=0, return_inverse=True)
        ni = inv.reshape(-1, 3) + 1 + no
        lines.append(f"o {name}")
        lines += [f"v {x:.5f} {y:.5f} {z:.5f}" for x, y, z in m.V]
        lines += [f"vn {x:.4f} {y:.4f} {z:.4f}" for x, y, z in un]
        lines += [f"f {a}//{i} {b}//{j} {c}//{k}" for (a, b, c), (i, j, k) in zip(m.F + 1 + vo, ni, strict=True)]
        vo += len(m.V)
        no += len(un)
    path.write_text("\n".join(lines) + "\n")


def main() -> int:
    leg()
    arm()
    hand()
    for i, (name, m) in enumerate(PARTS):
        PARTS[i] = (name, m.move(0, 0, RAISE))
    foot()
    left = list(PARTS)
    PARTS.clear()
    final = []
    for sfx, mirror in (("_l", False), ("_r", True)):
        for name, m in left:
            mat, link, nm = name.split("__")
            final.append((f"{mat}__{link}{sfx}__{nm}", m.mirror_y() if mirror else m))
    trunk()
    final += [(name, m.move(0, 0, RAISE)) for name, m in PARTS]
    OUT.mkdir(exist_ok=True)
    write_all(OUT / "instar_shell.obj", final)
    rods = []
    for sfx, sg in (("_l", 1.0), ("_r", -1.0)):
        top = [ROD_TOP[0], sg * ROD_TOP[1], ROD_TOP[2] + RAISE]
        rods.append(dict(a_link="shank" + sfx, a=top, b_link="foot" + sfx, b=[LUG[0], sg * LUG[1], LUG[2]], r=0.0032))
    (OUT / "rods.json").write_text(json.dumps(rods, indent=1))
    tris = sum(len(m.F) for _, m in final)
    print(f"instar_shell.obj: {len(final)} parts, {tris} triangles, {(OUT / 'instar_shell.obj').stat().st_size / 1e6:.1f} MB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
