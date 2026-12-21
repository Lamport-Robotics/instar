#!/usr/bin/env python3
"""Instar's body, drawn at Lamport from its own model (written/sim/instar.xml, version 6).

Joint places, link lines, sole size and the choice of every motor are Instar's. What is added here is
the real outline of each part at true size and a way to hold the parts together that could be built:
printed brackets and 20 mm carbon tube, as Instar recorded for its frame.

    python build.py        ->  out/instar_body.glb (metres) and out/meta.json (joints, links, cables)

Frame as in the model: x forward, y left, z up. Millimetres here, metres in the file.
Part names are  material__link__name  so the renderer can give materials and pose the links.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import cadquery as cq

OUT = Path(__file__).resolve().parent / "out"

# ------------------------------------------------------------------ what Instar decided (mm)
HIP = (37.8, 60.5, 465.1)
KNEE = (37.8, 60.5, 257.1)
ANK_MODEL_Z = 54.5
SHO = (37.8, 140.7, 722.3)
ELB = (37.8, 151.3, 521.8)
LINK_X = 0.0  # its links run 37.8 mm behind the joint line
ARM_Y = 151.3
WRIST_Z = 366.8
NECK_Z = 786.5
HEAD = dict(cx=0.0, cz=843.3, dx=105.8, dy=98.2, dz=113.4)
CAM = (60.5, 0.0, 854.6)
SOLE = dict(lx=160.0, ly=70.0, cx=HIP[0] - 11.0, t=11.0)
TUBE = 20.0

# ------------------------------------------------------------------ real parts (mm), from their pages
RS03 = (106.0, 56.0)   # knee
RS06 = (88.0, 49.0)    # hip x3, waist
RS00 = (57.0, 51.0)    # shoulder x2, elbow
GIM = (92.0, 55.0)     # ankle x2, with its driver
STS = (45.2, 24.7, 35.0, 10.2)  # length, width, height, shaft from the near end
D435 = (25.0, 90.0, 25.0)
JETSON = (79.0, 100.0, 21.0)
BATT = (137.0, 101.0, 47.0)     # estimate from the maker's 2S, 3S and 5S sheets of the same cell
PSU = (125.2, 102.0, 32.0)

# ------------------------------------------------------------------ what the real sizes forced
ANK = (37.8, 60.5, 65.0)   # a 92 mm motor on the ankle axis needs the axis 65 mm up, not 54.5
WRIST = (LINK_X, ARM_Y, WRIST_Z)  # the model's twist axis sits 50 mm ahead of the forearm; drawn on it

Part = tuple[str, cq.Workplane]
PARTS: list[Part] = []
BOLTS: dict[str, list] = {}
CABLE_PTS: dict[str, list] = {}


# ------------------------------------------------------------------ small helpers
def add(mat: str, link: str, name: str, wp: cq.Workplane) -> None:
    PARTS.append((f"{mat}__{link}__{name}", wp))


def box(x0, x1, y0, y1, z0, z1) -> cq.Workplane:
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def cham(wp: cq.Workplane, d: float = 0.8) -> cq.Workplane:
    try:
        return wp.edges().chamfer(d)
    except Exception:
        return wp


def orient(wp: cq.Workplane, axis: str) -> cq.Workplane:
    """Turn a shape built along +z so that its z points along the named world axis."""
    if axis == "z":
        return wp
    if axis == "-z":
        return wp.rotate((0, 0, 0), (1, 0, 0), 180)
    if axis == "x":
        return wp.rotate((0, 0, 0), (0, 1, 0), 90)
    if axis == "-x":
        return wp.rotate((0, 0, 0), (0, 1, 0), -90)
    if axis == "y":
        return wp.rotate((0, 0, 0), (1, 0, 0), -90)
    if axis == "-y":
        return wp.rotate((0, 0, 0), (1, 0, 0), 90)
    raise ValueError(axis)


def place(wp, axis, pos):
    return orient(wp, axis).translate(pos)


def disc(d, h, axis, pos, bore=0.0, ch=0.8) -> cq.Workplane:
    w = cq.Workplane("XY").circle(d / 2)
    if bore:
        w = w.circle(bore / 2)
    return place(cham(w.extrude(h), ch), axis, pos)


def octo(cx, cy, w, h, c):
    x0, x1, y0, y1 = cx - w / 2, cx + w / 2, cy - h / 2, cy + h / 2
    return [(x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c), (x1 - c, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c)]


def plate(plane: str, at: float, t: float, outer, holes=(), ch=0.8) -> cq.Workplane:
    """A flat plate. plane 'XZ': points are (x, z), from y=at towards -y. 'YZ': (y, z), from x=at towards +x.
    'XY': (x, y), from z=at upwards."""
    origin = {"XZ": (0, at, 0), "YZ": (at, 0, 0), "XY": (0, 0, at)}[plane]
    w = cq.Workplane(plane, origin=origin).polyline(outer).close()
    for h in holes:
        if isinstance(h, tuple) and h[0] == "c":
            w = w.moveTo(h[1], h[2]).circle(h[3])
        else:
            w = w.polyline(h).close()
    return cham(w.extrude(t), ch)


def tube(x, y, z0, z1, link, name, d=TUBE):
    w = cq.Workplane("XY", origin=(x, y, z0)).circle(d / 2).circle(d / 2 - 1.0).extrude(z1 - z0)
    add("tube", link, name, w)


def clamp(x, y, z0, z1, link, name, y0=None, y1=None, x0=None, x1=None):
    """A printed block that grips a vertical tube: cut corners, a bore, a slit and two pinch bolts."""
    x0 = x - 18 if x0 is None else x0
    x1 = x + 18 if x1 is None else x1
    y0 = y - 18 if y0 is None else y0
    y1 = y + 18 if y1 is None else y1
    pts = octo((x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0, 5.0)
    w = cq.Workplane("XY", origin=(0, 0, z0)).polyline(pts).close().moveTo(x, y).circle(TUBE / 2).extrude(z1 - z0)
    w = cham(w, 0.8)
    w = w.cut(box(x0 - 1, x - TUBE / 2 + 1, y - 0.9, y + 0.9, z0 - 1, z1 + 1))  # the slit, to the back
    add("print", link, name, w)
    zc = (z0 + z1) / 2
    n = 2 if z1 - z0 > 20 else 1
    for i in range(n):
        zb = zc + (i - (n - 1) / 2) * 12.0
        bolt(link, "y", (x0 + 5.5, y + 9.0, zb))


BOLT_HEAD = None


def bolt(link: str, axis: str, pos, d: float = 6.2, h: float = 3.4) -> None:
    """A socket head, its underside at pos, standing along the named axis."""
    global BOLT_HEAD
    if BOLT_HEAD is None:
        b = cq.Workplane("XY").circle(0.5).extrude(1.0)  # replaced below; keeps the type
        b = cq.Workplane("XY").circle(d / 2).extrude(h).faces(">Z").edges().chamfer(0.5)
        b = b.cut(cq.Workplane("XY", origin=(0, 0, h - 1.8)).polygon(6, 3.4).extrude(2.0))
        BOLT_HEAD = b
    BOLTS.setdefault(link, []).append(place(BOLT_HEAD, axis, pos).val())


def bolt_circle(link, axis, center, r, n, phase=0.0):
    """Heads on a face whose outward normal is axis, centred at center (a point on that face)."""
    for k in range(n):
        a = math.radians(phase + 360.0 * k / n)
        local = cq.Workplane("XY").add(BOLT_HEAD if BOLT_HEAD is not None else None)
        u, v = r * math.cos(a), r * math.sin(a)
        off = {"z": (u, v, 0), "-z": (u, -v, 0), "x": (0, v, -u), "-x": (0, v, u), "y": (u, 0, -v), "-y": (u, 0, v)}[axis]
        bolt(link, axis, (center[0] + off[0], center[1] + off[1], center[2] + off[2]))


# ------------------------------------------------------------------ bought parts, drawn at true size
def motor(D, L, kind, link, name, axis, pos, conn_deg=180.0):
    """A joint motor. Built along +z: its back face at z=0, its turning output face at z=L."""
    r = D / 2
    back = 11.0 if kind == "gim" else 0.0  # the Steadywin carries its driver on the back
    can = cq.Workplane("XY", origin=(0, 0, back)).circle(r).extrude(L - back - 3.0)
    try:
        can = can.faces("<Z").edges().chamfer(1.4)
    except Exception:
        pass
    grooves = (0.26, 0.38, 0.50) if kind == "rs" else (0.42,)
    for g in grooves:
        z = back + (L - back) * g
        can = can.cut(cq.Workplane("XY", origin=(0, 0, z)).circle(r + 1).circle(r - 0.9).extrude(1.5))
    add("motor", link, name + "_can", place(can, axis, pos))
    ring = cq.Workplane("XY", origin=(0, 0, L - 3.0)).circle(r - 1.2).circle(r * 0.62).extrude(1.6)
    add("cap", link, name + "_ring", place(ring, axis, pos))
    fl = cq.Workplane("XY", origin=(0, 0, L - 3.0)).circle(r * 0.60).circle(r * 0.17).extrude(3.0)
    for k in range(6):
        a = math.radians(60 * k + 30)
        fl = fl.cut(cq.Workplane("XY", origin=(r * 0.42 * math.cos(a), r * 0.42 * math.sin(a), L - 2.0)).circle(1.7).extrude(3))
    add("steel", link, name + "_out", place(fl, axis, pos))
    if kind == "gim":
        drv = cq.Workplane("XY").circle(r - 4).extrude(back)
        try:
            drv = drv.faces("<Z").edges().chamfer(1.5)
        except Exception:
            pass
        add("cap", link, name + "_drv", place(drv, axis, pos))
        bev = cq.Workplane("XY", origin=(0, 0, L - 4.6)).circle(r + 0.4).circle(r - 2.2).extrude(1.6)
        add("steel", link, name + "_bev", place(bev, axis, pos))
    # the plug block on the side, near the back, and its two yellow sockets
    zc = back + 4.0
    blk = cham(box(r - 3, r + 7.5, -10.5, 10.5, zc, zc + 13.0), 0.8).rotate((0, 0, 0), (0, 0, 1), conn_deg)
    add("cap", link, name + "_plug", place(blk, axis, pos))
    for sy in (-1, 1):
        s = box(r + 7.4, r + 8.3, sy * 5.2 - 3.6, sy * 5.2 + 3.6, zc + 2.4, zc + 10.6).rotate((0, 0, 0), (0, 0, 1), conn_deg)
        add("conn", link, f"{name}_sock{sy}", place(s, axis, pos))
    # where a cable leaves, for the harness
    a = math.radians(conn_deg)
    p = cq.Vector((r + 9.0) * math.cos(a), (r + 9.0) * math.sin(a), zc + 6.5)
    q = cq.Vector((r + 39.0) * math.cos(a), (r + 39.0) * math.sin(a), zc + 6.5)
    tip = orient(cq.Workplane("XY").add(cq.Solid.makeSphere(0.5).translate(p)), axis).translate(pos).val().Center()
    far = orient(cq.Workplane("XY").add(cq.Solid.makeSphere(0.5).translate(q)), axis).translate(pos).val().Center()
    CABLE_PTS[name] = dict(link=link, p=[tip.x, tip.y, tip.z], q=[far.x, far.y, far.z])


def servo(link, name, axis, pos, turn=0.0):
    """Feetech STS3215. Built with its shaft along +z through the origin, top face at z=0, body below."""
    ln, wd, ht, off = STS
    b = cq.Workplane("XY").box(ln, wd, ht, centered=(False, True, False)).translate((-(ln - off), 0, -ht))
    try:
        b = b.edges("|Z").fillet(1.6).faces(">Z or <Z").edges().chamfer(0.6)
    except Exception:
        pass
    for z in (-ht * 0.36, -ht * 0.70):  # the case is three shells
        b = b.cut(box(-(ln - off) - 1, off + 1, -wd / 2 - 1, wd / 2 + 1, z, z + 0.7).cut(
            box(-(ln - off) + 0.6, off - 0.6, -wd / 2 + 0.6, wd / 2 - 0.6, z - 1, z + 2)))
    boss = cq.Workplane("XY").circle(6.6).extrude(1.2)
    plug = box(-(ln - off) - 3.2, -(ln - off), -6, 6, -ht + 5, -ht + 12)
    horn = cq.Workplane("XY", origin=(0, 0, 1.2)).circle(10.5).circle(2.2).extrude(2.6)
    for k in range(4):
        a = math.radians(90 * k + 45)
        horn = horn.cut(cq.Workplane("XY", origin=(7.0 * math.cos(a), 7.0 * math.sin(a), 0)).circle(1.2).extrude(6))

    def put(w):
        return place(w.rotate((0, 0, 0), (0, 0, 1), turn), axis, pos)

    add("servo", link, name + "_body", put(b))
    add("servo", link, name + "_boss", put(boss))
    add("cap", link, name + "_plug", put(plug))
    add("steel", link, name + "_horn", put(horn))


# ------------------------------------------------------------------ one leg (left; the right is its mirror)
def leg() -> None:
    hx, hy, hz = HIP
    kx, ky, kz = KNEE
    ax, ay, az = ANK

    # hip yaw motor hangs from the pelvis plate, output down
    motor(*RS06, "rs", "pelvis", "hip_yaw", "-z", (hx, hy, 572.0), conn_deg=150)

    # yaw output -> an arm to the back that carries the roll motor
    L = "hipyaw"
    add("print", L, "yaw_disc", disc(66, 6, "z", (hx, hy, 517), ch=0.9))
    add("print", L, "yaw_arm", plate("XY", 517, 6, [(-72, hy - 30), (hx - 8, hy - 30), (hx + 20, hy - 12), (hx + 20, hy + 12), (hx - 8, hy + 30), (-72, hy + 30)],
                                     holes=[[(-56, hy - 16), (-24, hy - 16), (-24, hy + 16), (-56, hy + 16)]]))
    add("print", L, "roll_back", plate("YZ", -72, 6, octo(hy, hz + 6, 94, 106, 16), holes=[("c", hy, hz, 15)]))
    for sy in (-1, 1):
        add("print", L, f"rib{sy}", plate("XZ", hy + sy * 26 + 2, 4, [(-66, 517), (-66, 488), (-40, 517)], ch=0.5))
    bolt_circle(L, "-z", (hx, hy, 517), 25, 6)
    bolt_circle(L, "-x", (-72, hy, hz), 36, 8, 22.5)
    motor(*RS06, "rs", L, "hip_roll", "x", (-66, hy, hz), conn_deg=90)

    # roll output -> an inner cheek that carries the pitch motor
    L = "hiproll"
    add("print", L, "roll_disc", disc(66, 6, "x", (-17, hy, hz), ch=0.9))
    cheek = octo(hx, hz, 96, 96, 22) + []
    cheek = [(-17, hz - 30), (-17, hz + 30)] + [(hx - 26, hz + 48), (hx + 26, hz + 48), (hx + 48, hz + 26), (hx + 48, hz - 26), (hx + 26, hz - 48), (hx - 26, hz - 48)]
    add("print", L, "cheek", plate("XZ", 36, 6, cheek, holes=[("c", hx, hz, 13), [(-6, hz - 12), (6, hz - 20), (6, hz + 20), (-6, hz + 12)]]))
    bolt_circle(L, "x", (-11, hy, hz), 25, 6)
    bolt_circle(L, "-y", (hx, 30, hz), 36, 8, 22.5)
    motor(*RS06, "rs", L, "hip_pitch", "y", (hx, 36, hz), conn_deg=100)

    # pitch output -> thigh: outer plate, clamp, tube, clamp, knee motor
    L = "thigh"
    add("print", L, "pitch_disc", disc(66, 6, "y", (hx, 85, hz), ch=0.9))
    arm = [(hx - 30, hz + 14), (hx + 6, hz + 30), (hx + 30, hz + 10), (hx + 24, hz - 26), (18, 392), (-18, 392), (-18, 418), (hx - 34, hz - 16)]
    add("print", L, "upper_arm", plate("XZ", 91, 6, arm, holes=[[(4, 404), (10, 430), (hx - 6, hz - 34), (hx - 20, hz - 34)]]))
    bolt_circle(L, "y", (hx, 91, hz), 25, 6)
    clamp(LINK_X, hy, 392, 418, L, "upper_clamp", y1=91)
    tube(LINK_X, hy, 314, 414, L, "tube")
    clamp(LINK_X, hy, 310, 336, L, "lower_clamp", y1=94.5)
    lower = [(-18, 336), (18, 336), (kx + 20, kz + 55), (kx + 55, kz + 22), (kx + 55, kz - 22), (kx + 24, kz - 55), (kx - 24, kz - 55), (kx - 55, kz - 24), (kx - 55, kz + 20), (-18, 310)]
    add("print", L, "knee_plate", plate("XZ", 94.5, 6, lower, holes=[("c", kx, kz, 17), [(kx - 20, kz + 46), (kx + 14, kz + 46), (10, 322), (-8, 322)]]))
    bolt_circle(L, "y", (kx, 94.5, kz), 44, 8, 22.5)
    motor(*RS03, "rs", L, "knee", "-y", (kx, 88.5, kz), conn_deg=-90)

    # knee output -> shank: inner plate, clamp, tube, clamp, ankle pitch motor
    L = "shank"
    add("print", L, "knee_disc", disc(74, 6, "y", (kx, 26.5, kz), ch=0.9))
    arm = [(kx - 34, kz + 14), (kx + 8, kz + 34), (kx + 34, kz + 10), (kx + 26, kz - 30), (18, 176), (-18, 176), (-18, 204), (kx - 38, kz - 18)]
    add("print", L, "upper_arm", plate("XZ", 32.5, 6, arm, holes=[[(4, 190), (10, 214), (kx - 6, kz - 40), (kx - 22, kz - 40)]]))
    bolt_circle(L, "-y", (kx, 26.5, kz), 28, 6)
    clamp(LINK_X, hy, 176, 204, L, "upper_clamp", y0=26.5)
    tube(LINK_X, hy, 116, 200, L, "tube")
    clamp(LINK_X, hy, 112, 138, L, "lower_clamp", y1=94)
    lower = [(-18, 138), (18, 138), (ax + 18, az + 48), (ax + 48, az + 20), (ax + 48, az - 20), (ax + 22, az - 46), (ax - 22, az - 46), (ax - 48, az - 22), (ax - 48, az + 18), (-18, 112)]
    add("print", L, "ankle_plate", plate("XZ", 94, 6, lower, holes=[("c", ax, az, 15)]))
    bolt_circle(L, "y", (ax, 94, az), 38, 8, 22.5)
    motor(*GIM, "gim", L, "ankle_pitch", "-y", (ax, 88, az), conn_deg=-90)

    # ankle pitch output -> a cheek to the back that carries the roll motor
    L = "anklep"
    add("print", L, "pitch_disc", disc(62, 6, "y", (ax, 27, az), ch=0.9))
    cheek = [(-81, az - 30), (-81, az + 34), (-30, az + 34), (ax - 14, az + 30), (ax + 22, az + 22), (ax + 30, az), (ax + 22, az - 22), (ax - 14, az - 30)]
    add("print", L, "cheek", plate("XZ", 33, 6, cheek, holes=[("c", ax, az, 12), [(-66, az - 18), (-30, az - 18), (-30, az + 20), (-66, az + 20)]]))
    add("print", L, "roll_back", plate("YZ", -81, 6, octo(ay, az + 1, 94, 92, 16), holes=[("c", ay, az, 14)]))
    bolt_circle(L, "-y", (ax, 27, az), 23, 6)
    bolt_circle(L, "-x", (-81, ay, az), 38, 8, 22.5)
    motor(*GIM, "gim", L, "ankle_roll", "x", (-75, ay, az), conn_deg=90)

    # roll output -> foot: upright, plate and Instar's 160 x 70 mm sole, centre 11 mm behind the ankle
    L = "foot"
    sx0, sx1 = SOLE["cx"] - SOLE["lx"] / 2, SOLE["cx"] + SOLE["lx"] / 2
    sy0, sy1 = hy - SOLE["ly"] / 2, hy + SOLE["ly"] / 2
    add("print", L, "roll_disc", disc(62, 5, "x", (-20, ay, az), ch=0.9))
    up = [(38, 17), (sy1, 17), (sy1, 60), (sy1 - 18, az + 36), (48, az + 36), (38, az + 20)]
    add("print", L, "upright", plate("YZ", -20, 7, up, holes=[("c", ay, az, 12)]))
    bolt_circle(L, "x", (-13, ay, az), 23, 6)
    top = [(sx0, sy0 + 8), (sx0 + 8, sy0), (sx1 - 26, sy0), (sx1, sy0 + 16), (sx1, sy1 - 16), (sx1 - 26, sy1), (sx0 + 8, sy1), (sx0, sy1 - 8)]
    add("print", L, "plate", plate("XY", SOLE["t"], 6, top, holes=[[(sx1 - 60, hy - 14), (sx1 - 24, hy - 10), (sx1 - 24, hy + 10), (sx1 - 60, hy + 14)]]))
    sole = cq.Workplane("XY").polyline(top).close().extrude(SOLE["t"])
    try:
        sole = sole.faces("<Z").edges().chamfer(2.5)
    except Exception:
        pass
    for i in range(9):  # tread
        xg = sx0 + 14 + i * 16.5
        sole = sole.cut(box(xg, xg + 3.0, sy0 - 1, sy1 + 1, -0.1, 1.6))
    add("sole", L, "sole", sole)
    for yy in (44, sy1 - 6):
        add("print", L, f"gusset{yy}", plate("XZ", yy + 2, 4, [(-13, 17), (-13, 52), (22, 17)], ch=0.5))
    for bx, by in ((sx0 + 12, sy0 + 9), (sx0 + 12, sy1 - 9), (sx1 - 34, sy0 + 9), (sx1 - 34, sy1 - 9)):
        bolt(L, "z", (bx, by, SOLE["t"] + 6))


# ------------------------------------------------------------------ one arm (left)
def arm() -> None:
    sx, sy, sz = SHO
    ex, ey, ez = ELB

    motor(*RS00, "rs", "torso", "sho_pitch", "y", (sx, 56.5, sz), conn_deg=180)

    L = "shoulderp"
    add("print", L, "pitch_disc", disc(50, 4.5, "y", (sx, 107.5, sz), ch=0.7))
    side = [(sx - 24, sz - 12), (sx - 12, sz + 24), (sx + 12, sz + 26), (71, sz + 26), (71, sz - 26), (sx + 12, sz - 26)]
    add("print", L, "side", plate("XZ", 112, 4.5, side, holes=[("c", sx, sz, 9)]))
    add("print", L, "cap", plate("YZ", 66, 5, octo(sy, sz, 64, 64, 15), holes=[("c", sy, sz, 10)]))
    bolt_circle(L, "y", (sx, 112, sz), 18, 6)
    bolt_circle(L, "x", (71, sy, sz), 23, 6, 30)
    motor(*RS00, "rs", L, "sho_roll", "-x", (66, sy, sz), conn_deg=90)

    L = "upper"
    add("print", L, "roll_disc", disc(50, 5, "x", (10, sy, sz), ch=0.7))
    back = [(sy - 22, sz + 16), (sy + 8, sz + 26), (sy + 26, sz + 6), (ARM_Y + 17, 664), (ARM_Y - 17, 664), (sy - 26, sz - 10)]
    add("print", L, "back", plate("YZ", 10, 5, back, holes=[[(sy - 6, sz - 34), (sy + 10, sz - 34), (ARM_Y + 6, 676), (ARM_Y - 6, 676)]]))
    bolt_circle(L, "-x", (10, sy, sz), 18, 6)
    clamp(LINK_X, ARM_Y, 660, 686, L, "upper_clamp", x1=15)
    tube(LINK_X, ARM_Y, 552, 682, L, "tube")
    clamp(LINK_X, ARM_Y, 548, 574, L, "lower_clamp", y1=181.8)
    outer = [(-18, 574), (18, 574), (ex + 14, ez + 32), (ex + 32, ez + 14), (ex + 32, ez - 14), (ex + 14, ez - 32), (ex - 14, ez - 32), (ex - 32, ez - 14), (ex - 32, ez + 12), (-18, 548)]
    add("print", L, "elbow_plate", plate("XZ", 181.8, 5, outer, holes=[("c", ex, ez, 10)]))
    bolt_circle(L, "y", (ex, 181.8, ez), 23, 6, 30)
    motor(*RS00, "rs", L, "elbow", "-y", (ex, 176.8, ez), conn_deg=-60)

    L = "fore"
    add("print", L, "elbow_disc", disc(50, 5, "y", (ex, 120.8, ez), ch=0.7))
    inner = [(ex - 22, ez + 12), (ex + 6, ez + 24), (ex + 24, ez + 4), (ex + 16, ez - 22), (18, 474), (-18, 474), (-18, 500), (ex - 26, ez - 12)]
    add("print", L, "inner", plate("XZ", 125.8, 5, inner))
    bolt_circle(L, "-y", (ex, 120.8, ez), 18, 6)
    clamp(LINK_X, ARM_Y, 474, 500, L, "upper_clamp", y0=120.8)
    tube(LINK_X, ARM_Y, 414, 496, L, "tube")
    clamp(LINK_X, ARM_Y, 410, 430, L, "wrist_clamp")
    # the wrist servo hangs under the clamp between two cheeks, shaft down on the forearm's line
    for s in (-1, 1):
        yy = ARM_Y + s * (STS[1] / 2 + 0.4)
        add("print", L, f"wrist_cheek{s}", plate("XZ", yy + (3.5 if s > 0 else 0), 3.5, [(-14, 410), (-14, 376), (-8, 370), (30, 370), (38, 378), (38, 398), (18, 410)]))
    servo(L, "wrist", "-z", (LINK_X, ARM_Y, 372.2), turn=180)

    # hand: a printed palm with the gripper servo across it and two flat fingers
    L = "hand"
    z1 = WRIST_Z - 1.6
    palm = cq.Workplane("XY", origin=(0, 0, 332)).polyline(octo(LINK_X + 2, ARM_Y, 40, 58, 7)).close().extrude(z1 - 332)
    palm = cham(palm, 0.9).cut(box(-12, 30, ARM_Y - 23.2, ARM_Y + 23.2, 336.5, 361.5))
    add("print", L, "palm", palm)
    add("servo", L, "grip_servo", cham(box(-11.5, 23.5, ARM_Y - 22.6, ARM_Y + 22.6, 337, 361), 0.8))
    add("steel", L, "grip_horn", disc(18, 2.4, "x", (23.5, ARM_Y + 12.4, 349), bore=4, ch=0.4))
    add("print", L, "rail", cham(box(-9, 13, ARM_Y - 27, ARM_Y + 27, 327, 332), 0.6))
    for s in (-1, 1):
        y0 = ARM_Y + s * 17
        f = [(-7, 332), (11, 332), (11, 300), (6, 288), (-3, 288), (-7, 296)]
        add("print", L, f"finger{s}", plate("XZ", y0 + (7 if s > 0 else 0), 7, f, ch=0.7))
        add("pad", L, f"pad{s}", box(-5, 9, y0 - (1.8 if s > 0 else -7), y0 - (0 if s > 0 else -8.8), 291, 318))


# ------------------------------------------------------------------ pelvis, chest and head
def pelvis() -> None:
    L = "pelvis"
    out = [(-52, -72), (-52, 72), (-22, 108), (70, 108), (88, 90), (88, -90), (70, -108), (-22, -108)]
    add("print", L, "deck", plate("XY", 572, 8, out, holes=[("c", 0, 0, 12), [(52, -10), (76, -18), (76, 18), (52, 10)]]))
    # a turned-down lip at the front and the sides, so the deck reads as a tray
    add("print", L, "lip_front", plate("YZ", 84, 4, [(-90, 572), (-90, 560), (-82, 552), (82, 552), (90, 560), (90, 572)], holes=[[(-60, 566), (60, 566), (56, 558), (-56, 558)]], ch=0.6))
    for s in (-1, 1):
        add("print", L, f"lip_side{s}", plate("XZ", s * 108 + (4 if s > 0 else 0) - (0 if s > 0 else 0), 4, [(-22, 572), (-22, 562), (-12, 554), (62, 554), (70, 562), (70, 572)], ch=0.6))
    for s in (-1, 1):
        bolt_circle(L, "z", (HIP[0], s * HIP[1], 580), 36, 8, 22.5)
    bolt_circle(L, "z", (0, 0, 580), 0, 0)
    motor(*RS06, "rs", L, "waist", "z", (0, 0, 580), conn_deg=180)


def chest() -> None:
    L = "torso"
    hw = 51.5  # half width of the bay the three boxes sit in
    add("print", L, "base", plate("XY", 629, 7, octo(0, 0, 148, 2 * (hw + 5), 14), holes=[("c", 0, 0, 9)]))
    bolt_circle(L, "z", (0, 0, 636), 25, 6)
    # battery on the base, 137 mm along x
    bx, by, bz = BATT
    b = cq.Workplane("XY").box(bx, by, bz, centered=(True, True, False)).translate((0, 0, 637.5))
    try:
        b = b.edges().fillet(3.0)
    except Exception:
        pass
    add("batt", L, "battery", b)
    add("label", L, "battery_label", box(bx / 2 - 0.2, bx / 2 + 0.5, -34, 34, 646, 676))
    for xs in (-34, 34):
        strap = box(xs - 11, xs + 11, -by / 2 - 1.4, by / 2 + 1.4, 636.6, 637.5 + bz + 1.4).cut(box(xs - 12, xs + 12, -by / 2, by / 2, 637.5, 637.5 + bz))
        add("strap", L, f"strap{xs}", strap)
    # shelf, then the 12 V converter lying flat with its terminals to the front and back
    add("print", L, "shelf1", plate("XY", 686.5, 2.5, octo(0, 0, 140, 2 * hw, 8)))
    px, py, pz = PSU
    p = cham(box(-px / 2, px / 2, -py / 2, py / 2, 689.2, 689.2 + pz), 0.6)
    for i in range(14):  # vent slots along both long sides
        xs = -px / 2 + 16 + i * 6.8
        p = p.cut(box(xs, xs + 2.6, -py / 2 - 1, -py / 2 + 1.2, 696, 714)).cut(box(xs, xs + 2.6, py / 2 - 1.2, py / 2 + 1, 696, 714))
    add("psu", L, "converter", p)
    for sx in (-1, 1):
        t = cham(box(sx * px / 2 - (0 if sx > 0 else 9), sx * px / 2 + (9 if sx > 0 else 0), -30, 30, 691.5, 706.5), 0.5)
        for k in range(5):
            yy = -24 + k * 12
            t = t.cut(cq.Workplane("XY", origin=(sx * (px / 2 + 4.5), yy, 703)).circle(2.0).extrude(5))
        add("term", L, f"terminals{sx}", t)
    # shelf, then the computer with its ports to the front and its fan up
    add("print", L, "shelf2", plate("XY", 722.2, 2.5, octo(0, 0, 140, 2 * hw, 8)))
    jx, jy, jz = JETSON
    x0 = 66 - jx
    add("pcb", L, "carrier", box(x0, 66 - 3, -jy / 2, jy / 2, 727.5, 729.1))
    sink = cham(box(x0 + 6, 66 - 22, -34, 34, 729.1, 746.0), 0.6)
    for i in range(11):
        yy = -31 + i * 6.0
        sink = sink.cut(box(x0 + 5, 66 - 21, yy, yy + 2.2, 738, 747))
    sink = sink.cut(cq.Workplane("XY", origin=(x0 + 6 + (jx - 28) / 2, 0, 741)).circle(19).extrude(6))
    add("sink", L, "heatsink", sink)
    add("servo", L, "fan", disc(36, 3.0, "z", (x0 + 6 + (jx - 28) / 2, 0, 741.2), bore=10, ch=0.4))
    for (y0, y1, zh, nm) in ((-48, -32, 15.5, "usb_a"), (-30, -14, 15.5, "usb_b"), (-11, 6, 13.5, "eth"), (9, 28, 6.5, "dp"), (31, 40, 3.4, "usbc"), (42, 49, 10.5, "dc")):
        add("port", L, "port_" + nm, cham(box(66 - 17, 66, y0, y1, 729.1, 729.1 + zh), 0.4))
    add("servo", L, "header", box(x0 + 3, x0 + 8, -26, 26, 729.1, 737.5))
    # side plates: windows on the boxes, a solid ring where the shoulder motor bolts on
    sx, sy, sz = SHO
    outer = [(-74, 636), (74, 636), (74, 742), (62, 756), (-62, 756), (-74, 744)]
    win_b = [(-60, 644), (60, 644), (60, 680), (-60, 680)]
    win_p = [(-60, 694), (0, 694), (6, 700), (6, 716), (-60, 716)]
    for s in (-1, 1):
        y_at = s * hw + (5 if s > 0 else 0)
        add("print", L, f"side{s}", plate("XZ", y_at, 5, outer, holes=[win_b, win_p, ("c", sx, sz, 9), [(-60, 728), (-8, 728), (-8, 744), (-52, 744), (-60, 738)]]))
        bolt_circle(L, "y" if s > 0 else "-y", (sx, s * (hw + 5), sz), 22, 6, 30)
    # front and back frames, a bar on each shelf line
    for nm, xa in (("front", 74), ("back", -78)):
        fr = [(-56.5, 636), (56.5, 636), (56.5, 742), (44, 756), (-44, 756), (-56.5, 742)]
        holes = [[(-49, 643), (49, 643), (49, 683), (-49, 683)], [(-49, 691), (49, 691), (49, 719), (-49, 719)], [(-49, 727), (49, 727), (49, 740), (40, 749), (-40, 749), (-49, 740)]]
        add("print", L, "frame_" + nm, plate("YZ", xa, 4, fr, holes=holes, ch=0.7))
    # the shoulder deck: over the stack and out over both shoulder motors, as wide as the model's chest
    deck = [(-74, -62), (-74, 62), (-40, 112), (58, 112), (74, 96), (74, -96), (58, -112), (-40, -112)]
    slots = [[(8, -30 + i * 10.0), (44, -30 + i * 10.0), (44, -25 + i * 10.0), (8, -25 + i * 10.0)] for i in range(7)]
    servo_cut = [(-37, -13.4), (11.5, -13.4), (11.5, 13.4), (-37, 13.4)]
    add("print", L, "deck", plate("XY", 756, 6, deck, holes=slots + [servo_cut]))
    for (bx_, by_) in ((-66, -50), (-66, 50), (66, -50), (66, 50), (30, -100), (30, 100), (-20, -100), (-20, 100)):
        bolt(L, "z", (bx_, by_, 762))
    # neck servo through the deck, shaft up on the model's neck axis
    servo(L, "neck", "z", (0, 0, NECK_Z - 3.8), turn=0)


def head() -> None:
    L = "head"
    cx, cz, dx, dy, dz = HEAD["cx"], HEAD["cz"], HEAD["dx"], HEAD["dy"], HEAD["dz"]
    z0, z1 = cz - dz / 2, cz + dz / 2
    x0, x1 = cx - dx / 2, cx + dx / 2
    side = [(x0 + 16, z0), (x1 - 22, z0), (x1 - 4, z0 + 20), (x1, z0 + 44), (x1, z1 - 34), (x1 - 26, z1), (x0 + 18, z1), (x0, z1 - 22), (x0, z0 + 18)]
    a = cq.Workplane("XZ", origin=(0, dy / 2, 0)).polyline(side).close().extrude(dy)
    b = cq.Workplane("YZ", origin=(x0 - 2, 0, 0)).polyline(octo(0, cz, dy, dz, 17)).close().extrude(dx + 4)
    c = cq.Workplane("XY", origin=(0, 0, z0 - 2)).polyline(octo(cx, 0, dx, dy, 15)).close().extrude(dz + 4)
    shell = a.intersect(b).intersect(c)
    # the camera sits in a bay across the face, as wide as the head allows
    cam_x0 = x1 - 9
    shell = shell.cut(box(cam_x0, x1 + 5, -dy / 2 - 1, dy / 2 + 1, CAM[2] - 15.5, CAM[2] + 15.5))
    for s in (-1, 1):  # three vent cuts on each side
        for i in range(3):
            shell = shell.cut(box(x0 + 22 + i * 9, x0 + 26 + i * 9, s * dy / 2 - 3 if s > 0 else -dy / 2 - 1, s * dy / 2 + 1 if s > 0 else -dy / 2 + 3, cz - 30, cz + 2 + i * 6))
    shell = cham(shell, 0.9)
    add("print", L, "shell", shell)
    add("print", L, "neck_plate", disc(40, 3.0, "z", (0, 0, NECK_Z), ch=0.6))
    # Intel RealSense D435i: a 90 x 25 x 25 bar with round ends, dark glass across the front
    cd, cw, chh = D435
    bar = (cq.Workplane("YZ", origin=(cam_x0, 0, 0)).moveTo(0, CAM[2]).slot2D(cw, chh, 0).extrude(cd))
    bar = cham(bar, 0.5)
    add("cam", L, "d435i", bar)
    glass = cq.Workplane("YZ", origin=(cam_x0 + cd, 0, 0)).moveTo(0, CAM[2]).slot2D(cw - 5, chh - 5, 0).extrude(0.5)
    add("glass", L, "d435i_glass", glass)
    for (yy, rr, nm) in ((-37.5, 4.2, "rgb"), (-22.5, 4.6, "ir_l"), (0.0, 3.6, "dot"), (27.5, 4.6, "ir_r")):
        add("lens", L, "lens_" + nm, disc(rr * 2, 0.5, "x", (cam_x0 + cd + 0.45, yy, CAM[2]), ch=0.1))
    # two aerials for the computer's radio, of unequal length
    for s, ln in ((1, 62.0), (-1, 96.0)):
        base = (x0 + 26, s * 27, z1)
        add("steel", L, f"aerial_base{s}", disc(9, 7, "z", base, ch=0.6))
        rod = cq.Workplane("XY").circle(3.0).extrude(ln).faces(">Z").edges().fillet(2.4)
        rod = rod.union(cq.Workplane("XY", origin=(0, 0, 0)).circle(4.0).extrude(9))
        rod = rod.rotate((0, 0, 0), (1, 0, 0), -s * 17).rotate((0, 0, 0), (0, 1, 0), -11).translate((base[0], base[1], base[2] + 6))
        add("ant", L, f"aerial{s}", rod)
        band = cq.Workplane("XY", origin=(0, 0, ln - 16)).circle(3.25).extrude(3.5)
        band = band.rotate((0, 0, 0), (1, 0, 0), -s * 17).rotate((0, 0, 0), (0, 1, 0), -11).translate((base[0], base[1], base[2] + 6))
        add("strap", L, f"aerial_band{s}", band)


# ------------------------------------------------------------------ joints, for posing
def joints() -> list[dict]:
    J = []

    def j(name, parent, child, pos, axis):
        J.append(dict(name=name, parent=parent, child=child, pos=list(pos), axis=list(axis)))

    for s, sfx in ((1, "_l"), (-1, "_r")):
        H, K, A = (HIP[0], s * HIP[1], HIP[2]), (KNEE[0], s * KNEE[1], KNEE[2]), (ANK[0], s * ANK[1], ANK[2])
        j("hip_yaw" + sfx, "pelvis", "hipyaw" + sfx, H, (0, 0, 1))
        j("hip_roll" + sfx, "hipyaw" + sfx, "hiproll" + sfx, H, (1, 0, 0))
        j("hip_pitch" + sfx, "hiproll" + sfx, "thigh" + sfx, H, (0, 1, 0))
        j("knee" + sfx, "thigh" + sfx, "shank" + sfx, K, (0, 1, 0))
        j("ankle_pitch" + sfx, "shank" + sfx, "anklep" + sfx, A, (0, 1, 0))
        j("ankle_roll" + sfx, "anklep" + sfx, "foot" + sfx, A, (1, 0, 0))
        S, E, W = (SHO[0], s * SHO[1], SHO[2]), (ELB[0], s * ELB[1], ELB[2]), (WRIST[0], s * WRIST[1], WRIST[2])
        j("shoulder_pitch" + sfx, "torso", "shoulderp" + sfx, S, (0, 1, 0))
        j("shoulder_roll" + sfx, "shoulderp" + sfx, "upper" + sfx, S, (1, 0, 0))
        j("elbow" + sfx, "upper" + sfx, "fore" + sfx, E, (0, 1, 0))
        j("wrist" + sfx, "fore" + sfx, "hand" + sfx, W, (0, 0, 1))
    j("waist", "pelvis", "torso", (0, 0, 629), (0, 0, 1))
    j("neck", "torso", "head", (0, 0, NECK_Z), (0, 0, 1))
    return J


SIDED = {"hipyaw", "hiproll", "thigh", "shank", "anklep", "foot", "shoulderp", "upper", "fore", "hand"}


def main() -> int:
    bolt("_", "z", (0, 0, -1e4))  # makes the head shape
    BOLTS.clear()
    n0 = len(PARTS)
    leg()
    arm()
    left, left_bolts, left_cables = PARTS[n0:], dict(BOLTS), dict(CABLE_PTS)
    del PARTS[n0:]
    BOLTS.clear()
    CABLE_PTS.clear()
    final: list[Part] = []
    bolts: dict[str, list] = {}
    cables: dict[str, list] = {}
    for sfx, mirror in (("_l", False), ("_r", True)):
        for name, wp in left:
            mat, link, nm = name.split("__")
            lk = link + sfx if link in SIDED else link
            final.append((f"{mat}__{lk}__{nm}{sfx}", wp.mirror("XZ") if mirror else wp))
        for link, shapes in left_bolts.items():
            lk = link + sfx if link in SIDED else link
            for sh in shapes:
                bolts.setdefault(lk, []).append(sh.mirror("XZ") if mirror else sh)
        for nm, c in left_cables.items():
            lk = c["link"] + sfx if c["link"] in SIDED else c["link"]
            sgn = -1.0 if mirror else 1.0
            cables[nm + sfx] = dict(link=lk, p=[c["p"][0], sgn * c["p"][1], c["p"][2]], q=[c["q"][0], sgn * c["q"][1], c["q"][2]])
    pelvis()
    chest()
    head()
    final += PARTS[n0:]
    for link, shapes in BOLTS.items():
        bolts.setdefault(link, []).extend(shapes)
    for nm, p in CABLE_PTS.items():
        cables[nm] = p

    OUT.mkdir(exist_ok=True)
    assy = cq.Assembly(name="instar")
    skipped = 0
    for name, wp in final:
        try:
            shape = wp.val().scale(0.001)
        except Exception as exc:
            skipped += 1
            print(f"skip {name}: {exc}", file=sys.stderr)
            continue
        assy.add(shape, name=name)
    for link, shapes in bolts.items():
        assy.add(cq.Compound.makeCompound(shapes).scale(0.001), name=f"bolt__{link}__heads")
    glb = OUT / "instar_body.glb"
    assy.save(str(glb), exportType="GLTF", tolerance=0.08e-3, angularTolerance=0.18)
    mm = lambda v: [v[0] / 1000, v[1] / 1000, v[2] / 1000]
    js = joints()
    for j in js:
        j["pos"] = mm(j["pos"])
    meta = dict(joints=js, cables={k: dict(link=v["link"], p=mm(v["p"]), q=mm(v["q"])) for k, v in cables.items()},
                ankle_z=ANK[2] / 1000, ankle_model_z=ANK_MODEL_Z / 1000)
    (OUT / "meta.json").write_text(json.dumps(meta, indent=1))
    print(f"{glb.name}: {len(final)} parts, {sum(len(v) for v in bolts.values())} bolt heads, {skipped} skipped, {glb.stat().st_size / 1e6:.1f} MB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
