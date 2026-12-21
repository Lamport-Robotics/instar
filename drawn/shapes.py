"""Mesh kernel for the visual model: closed, outward-facing solids built from a few generators.

Everything returns a Mesh in metres. Solids are closed, which is what MuJoCo's OBJ loader wants. Normals
are written per face corner and split wherever two faces meet at more than the crease angle, so flat
facets stay flat and hard edges stay hard while curved surfaces still shade smooth.
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from scipy.interpolate import PchipInterpolator


class Mesh:
    def __init__(self, V, F):
        self.V = np.asarray(V, dtype=float).reshape(-1, 3)
        self.F = np.asarray(F, dtype=np.int64).reshape(-1, 3)

    def copy(self) -> "Mesh":
        return Mesh(self.V.copy(), self.F.copy())

    def move(self, x=0.0, y=0.0, z=0.0) -> "Mesh":
        return Mesh(self.V + np.array([x, y, z]), self.F)

    def rot(self, R) -> "Mesh":
        return Mesh(self.V @ np.asarray(R).T, self.F)

    def scale(self, sx, sy=None, sz=None) -> "Mesh":
        sy = sx if sy is None else sy
        sz = sx if sz is None else sz
        m = Mesh(self.V * np.array([sx, sy, sz]), self.F)
        return m.flip() if sx * sy * sz < 0 else m

    def flip(self) -> "Mesh":
        return Mesh(self.V, self.F[:, ::-1])

    def mirror_y(self) -> "Mesh":
        return Mesh(self.V * np.array([1.0, -1.0, 1.0]), self.F[:, ::-1])

    def volume(self) -> float:
        a, b, c = self.V[self.F[:, 0]], self.V[self.F[:, 1]], self.V[self.F[:, 2]]
        return float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6.0)

    def outward(self) -> "Mesh":
        return self.flip() if self.volume() < 0 else self

    def normals(self) -> np.ndarray:
        a, b, c = self.V[self.F[:, 0]], self.V[self.F[:, 1]], self.V[self.F[:, 2]]
        fn = np.cross(b - a, c - a)
        n = np.zeros_like(self.V)
        for k in range(3):
            np.add.at(n, self.F[:, k], fn)
        ln = np.linalg.norm(n, axis=1, keepdims=True)
        ln[ln < 1e-20] = 1.0
        return n / ln

    def bounds(self):
        return self.V.min(axis=0), self.V.max(axis=0)

    def corner_normals(self, crease=38.0) -> np.ndarray:
        """One normal per face corner (rows follow F.reshape(-1)): the area-weighted mean of the faces
        around that vertex that lie within the crease angle of the corner's own face."""
        V, F = self.V, self.F
        a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
        fa = np.cross(b - a, c - a)
        ln = np.linalg.norm(fa, axis=1, keepdims=True)
        fu = fa / np.maximum(ln, 1e-20)
        cos = math.cos(math.radians(crease))
        cv, cf = F.reshape(-1), np.repeat(np.arange(len(F)), 3)
        order = np.argsort(cv, kind="stable")
        sv, sf = cv[order], cf[order]
        count = np.bincount(cv, minlength=len(V))
        start = np.concatenate([[0], np.cumsum(count)[:-1]])
        K = 12
        rank = np.arange(len(sv)) - start[sv]
        table = np.full((len(V), K), -1, dtype=np.int64)
        ok = rank < K
        table[sv[ok], rank[ok]] = sf[ok]
        cand = table[cv]
        valid = cand >= 0
        safe = np.where(valid, cand, 0)
        use = valid & (np.einsum("ckj,cj->ck", fu[safe], fu[cf]) >= cos)
        out = np.einsum("ck,ckj->cj", use.astype(float), fa[safe])
        for v in np.nonzero(count > K)[0]:  # fan centres
            faces = sf[start[v] : start[v] + count[v]]
            near = fu[faces] @ fu[faces].T >= cos
            acc = near.astype(float) @ fa[faces]
            for f, n in zip(faces, acc, strict=True):
                out[3 * f + int(np.nonzero(F[f] == v)[0][0])] = n
        ln = np.linalg.norm(out, axis=1, keepdims=True)
        bad = ln[:, 0] < 1e-20
        out[bad] = fu[cf[bad]]
        ln[bad] = 1.0
        return out / ln

    def write_obj(self, path: Path, crease=38.0) -> None:
        n = np.round(self.corner_normals(crease), 4) + 0.0
        un, inv = np.unique(n, axis=0, return_inverse=True)
        ni = inv.reshape(-1, 3) + 1
        lines = [f"v {x:.5f} {y:.5f} {z:.5f}" for x, y, z in self.V]
        lines += [f"vn {x:.4f} {y:.4f} {z:.4f}" for x, y, z in un]
        lines += [f"f {a}//{i} {b}//{j} {c}//{k}" for (a, b, c), (i, j, k) in zip(self.F + 1, ni, strict=True)]
        Path(path).write_text("\n".join(lines) + "\n")


def merge(*meshes: Mesh) -> Mesh:
    V, F, off = [], [], 0
    for m in meshes:
        if m is None or len(m.F) == 0:
            continue
        V.append(m.V)
        F.append(m.F + off)
        off += len(m.V)
    return Mesh(np.vstack(V), np.vstack(F))


def weld(m: Mesh, tol=1e-6) -> Mesh:
    key = np.round(m.V / tol).astype(np.int64)
    _, idx, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    F = inv.reshape(-1)[m.F]
    keep = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])
    return Mesh(m.V[idx], F[keep])


# ---------------------------------------------------------------------------------------------- frames


def rot_x(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def rot_y(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rot_z(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def z_to(d) -> np.ndarray:
    """Rotation taking +z onto d."""
    d = np.asarray(d, float)
    d = d / np.linalg.norm(d)
    z = np.array([0.0, 0.0, 1.0])
    v = np.cross(z, d)
    c = float(z @ d)
    if np.linalg.norm(v) < 1e-9:
        return np.eye(3) if c > 0 else rot_x(math.pi)
    vx = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + vx + vx @ vx / (1 + c)


def quat_of(R) -> list[float]:
    """w x y z of a rotation matrix."""
    R = np.asarray(R)
    t = np.trace(R)
    if t > 0:
        s = math.sqrt(t + 1.0) * 2
        q = [0.25 * s, (R[2, 1] - R[1, 2]) / s, (R[0, 2] - R[2, 0]) / s, (R[1, 0] - R[0, 1]) / s]
    else:
        i = int(np.argmax(np.diag(R)))
        j, k = (i + 1) % 3, (i + 2) % 3
        s = math.sqrt(1.0 + R[i, i] - R[j, j] - R[k, k]) * 2
        q = [0.0, 0.0, 0.0, 0.0]
        q[0] = (R[k, j] - R[j, k]) / s
        q[1 + i] = 0.25 * s
        q[1 + j] = (R[j, i] + R[i, j]) / s
        q[1 + k] = (R[k, i] + R[i, k]) / s
    return [round(float(x), 6) for x in q]


AXIS = {"x": rot_y(math.pi / 2), "y": rot_x(-math.pi / 2), "z": np.eye(3)}


# ---------------------------------------------------------------------------------------------- grids


def _grid_faces(nv: int, nu: int, wrap_u: bool) -> np.ndarray:
    """Triangles for an nv x nu vertex grid stored row by row."""
    cols = nu if wrap_u else nu - 1
    i = np.arange(nv - 1)[:, None]
    j = np.arange(cols)[None, :]
    a = i * nu + j
    b = i * nu + (j + 1) % nu
    c = (i + 1) * nu + (j + 1) % nu
    d = (i + 1) * nu + j
    return np.concatenate(
        [np.stack([a, b, c], -1).reshape(-1, 3), np.stack([a, c, d], -1).reshape(-1, 3)]
    )


def _spow(x, e):
    return np.sign(x) * np.abs(x) ** e


_OCT_X = (np.array([1, 1, -1, -1, -1, -1, 1, 1.0]), np.array([0, 1, 1, 0, 0, 1, 1, 0.0]))
_OCT_Y = (np.array([1, 1, 1, 1, -1, -1, -1, -1.0]), np.array([1, 0, 0, 1, 1, 0, 0, 1.0]))


def _ring(deg, rx, ry, p, cx=0.0, cy=0.0):
    """Section outline at angle deg (0 = +x, counter-clockwise seen from +z).
    p > 0: superellipse with that exponent. p < 0: a box with its corners cut by the fraction -p, an
    octagon whose corners sit at 22.5 + 45 i degrees whatever the proportions."""
    deg = np.asarray(deg, dtype=float)
    if np.all(np.asarray(p) < 0):
        k = -np.asarray(p, dtype=float)
        a = np.mod(deg - 22.5, 360.0) / 45.0
        i = np.floor(a).astype(int) % 8
        t = a - np.floor(a)
        j = (i + 1) % 8
        x = _OCT_X[0][i] * (1 - _OCT_X[1][i] * k) * (1 - t) + _OCT_X[0][j] * (1 - _OCT_X[1][j] * k) * t
        y = _OCT_Y[0][i] * (1 - _OCT_Y[1][i] * k) * (1 - t) + _OCT_Y[0][j] * (1 - _OCT_Y[1][j] * k) * t
        return cx + rx * x, cy + ry * y
    th = np.radians(deg)
    e = 2.0 / p
    return cx + rx * _spow(np.cos(th), e), cy + ry * _spow(np.sin(th), e)


class Section:
    """Tube cross-sections interpolated along z: keys are (z, rx, ry[, p[, cx[, cy]]])."""

    def __init__(self, keys):
        k = [tuple(key) + (2.0, 0.0, 0.0)[len(key) - 3 :] for key in keys]
        k = sorted(k, key=lambda t: t[0])
        a = np.array(k, dtype=float)
        self.z0, self.z1 = a[0, 0], a[-1, 0]
        self._f = [PchipInterpolator(a[:, 0], a[:, i]) for i in range(1, 6)]

    def at(self, z):
        z = np.clip(z, self.z0, self.z1)
        return [f(z) for f in self._f]  # rx, ry, p, cx, cy


def tube(keys, n=48, cap0=0.004, cap1=0.004, res=0.008, grow=0.0) -> Mesh:
    """Closed tube along z through the key sections. cap0/cap1: fillet depth at the low/high end
    (>= ~half the radius turns the end into a dome; on octagons it is a chamfer). grow offsets the
    radii (for shells). n: points around a superellipse, or 8 x (n // 8) around an octagon."""
    sec = Section(keys)
    m = max(2, int(math.ceil((sec.z1 - sec.z0) / res)) + 1)
    zs = np.linspace(sec.z0, sec.z1, m)
    poly = float(sec.at(sec.z0)[2]) < 0
    if poly:
        per = max(1, n // 8)
        theta = 22.5 + 45.0 * np.arange(8 * per) / per
    else:
        theta = np.linspace(0, 360.0, n, endpoint=False)
    n = len(theta)
    rings = []  # (z, rx, ry, p, cx, cy)

    def cap(z_end, depth, sign):
        rx, ry, p, cx, cy = [float(v) for v in sec.at(z_end)]
        rx, ry = rx + grow, ry + grow
        out = []
        dome = depth >= 0.6 * min(rx, ry)
        k = 9 if dome else (1 if poly else 5)  # octagons get a plain chamfer
        for phi in np.linspace(0, math.pi / 2, k + 1)[1:]:
            if dome:
                s = math.cos(phi) if phi < math.pi / 2 - 1e-6 else 0.0
                out.append((z_end + sign * depth * math.sin(phi), rx * s, ry * s, p, cx, cy))
            else:
                ins = depth * (1 - math.cos(phi))
                out.append((z_end + sign * depth * math.sin(phi), rx - ins, ry - ins, p, cx, cy))
        return out, dome

    c0, dome0 = cap(sec.z0, cap0, -1)
    c1, dome1 = cap(sec.z1, cap1, +1)
    for r in reversed(c0):
        rings.append(r)
    for z in zs:
        rx, ry, p, cx, cy = [float(v) for v in sec.at(z)]
        rings.append((z, rx + grow, ry + grow, p, cx, cy))
    rings.extend(c1)
    if dome0:
        rings = rings[1:]
    if dome1:
        rings = rings[:-1]

    V = []
    for z, rx, ry, p, cx, cy in rings:
        x, y = _ring(theta, max(rx, 1e-5), max(ry, 1e-5), p, cx, cy)
        V.append(np.stack([x, y, np.full_like(x, z)], -1))
    V = np.vstack(V)
    F = _grid_faces(len(rings), n, True)
    # poles
    zb, _, _, _, cxb, cyb = rings[0]
    zt, _, _, _, cxt, cyt = rings[-1]
    if dome0:
        zb = sec.z0 - cap0
    if dome1:
        zt = sec.z1 + cap1
    ib, it = len(V), len(V) + 1
    V = np.vstack([V, [[cxb, cyb, zb], [cxt, cyt, zt]]])
    j = np.arange(n)
    last = (len(rings) - 1) * n
    Fb = np.stack([np.full(n, ib), (j + 1) % n, j], -1)
    Ft = np.stack([np.full(n, it), last + j, last + (j + 1) % n], -1)
    return Mesh(V, np.vstack([F, Fb, Ft])).outward()


def panel(keys, th0, th1, z0, z1, gap=0.0015, thick=0.0045, edge=None, corner=0.014, res=0.008, cut=True, soft=False):
    """An armour plate riding on the tube described by keys: covers angles th0..th1 (degrees, 0 = +x,
    counter-clockwise seen from +z) and heights z0..z1. A closed solid with a flat top, a bevelled rim
    and cut corners; soft=True gives the pillowed plate with a rounded outline instead."""
    sec = Section(keys)
    poly = float(sec.at(0.5 * (z0 + z1))[2]) < 0
    if edge is None:
        edge = 0.006 if soft else 0.7 * thick
    d0 = th0
    th0, th1 = math.radians(th0), math.radians(th1)
    zc = 0.5 * (z0 + z1)
    rx, ry, *_ = [float(v) for v in sec.at(zc)]
    rbar = 0.5 * (rx + ry) + gap + thick
    W, H = (th1 - th0) * rbar, (z1 - z0)
    corner = min(corner, 0.45 * W, 0.45 * H)
    edge = min(edge, 0.3 * W, 0.3 * H)
    nu = max(4, int(math.ceil(W / res)) + 1)
    nv = max(4, int(math.ceil(H / res)) + 1)

    def samples(length, count, extra=()):
        rim = edge * (np.array([0.0, 0.12, 0.3, 0.55, 0.8]) if soft else np.array([0.0]))
        mid = np.linspace(edge, length - edge, max(count, 3))
        both = np.concatenate([rim, mid, length - rim[::-1], np.array(list(extra), dtype=float)])
        both = np.sort(both)
        return both[np.concatenate([[True], np.diff(both) > 1e-5])]

    # grid lines on the section's own corners, so its creases run clean through the plate
    creases = []
    if poly:
        c = 22.5 + 45.0 * math.floor((d0 - 22.5) / 45.0)
        while c < math.degrees(th1):
            sc = math.radians(c - d0) * rbar
            if edge * 1.5 < sc < W - edge * 1.5:
                creases.append(sc)
            c += 45.0
    s = samples(W, nu, creases)
    t = samples(H, nv)
    nu, nv = len(s), len(t)
    S, T = np.meshgrid(s, t)
    qx = np.clip(S, corner, W - corner)
    qy = np.clip(T, corner, H - corner)
    dx, dy = S - qx, T - qy
    if soft:
        # pull the corner squares onto the corner arcs (rounded outline)
        d = np.hypot(dx, dy)
        k = np.where(d > corner, corner / np.maximum(d, 1e-12), 1.0)
        S, T = qx + dx * k, qy + dy * k
        ax = np.abs(S - W / 2) - (W / 2 - corner)
        ay = np.abs(T - H / 2) - (H / 2 - corner)
        sd = np.hypot(np.maximum(ax, 0), np.maximum(ay, 0)) + np.minimum(np.maximum(ax, ay), 0) - corner
        dist = np.clip(-sd, 0.0, None)
        w = np.sqrt(np.clip(1.0 - (1.0 - np.minimum(dist / edge, 1.0)) ** 2, 0.0, 1.0))
        lo = 0.12
    else:
        px = np.abs(S - W / 2) - W / 2
        py = np.abs(T - H / 2) - H / 2
        if cut:  # pull the corner squares onto the 45 degree cut
            d = np.abs(dx) + np.abs(dy)
            k = np.where(d > corner, corner / np.maximum(d, 1e-12), 1.0)
            S, T = qx + dx * k, qy + dy * k
            px = np.abs(S - W / 2) - W / 2
            py = np.abs(T - H / 2) - H / 2
            sd = np.maximum(np.maximum(px, py), (px + py + corner) / math.sqrt(2))
        else:
            sd = np.maximum(px, py)
        dist = np.clip(-sd, 0.0, None)
        w = np.minimum(dist / edge, 1.0)
        lo = 0.3

    theta = np.degrees(th0 + S / rbar)
    z = z0 + T

    def surf(offset):
        r = sec.at(z)
        x, y = _ring(theta, r[0] + offset, r[1] + offset, r[2], r[3], r[4])
        return np.stack([x, y, z], -1).reshape(-1, 3)

    outer = surf(gap + thick * (lo + (1 - lo) * w))
    inner_v = surf(gap * np.ones_like(w))
    no = nu * nv
    F_out = _grid_faces(nv, nu, False)
    F_in = _grid_faces(nv, nu, False)[:, ::-1] + no
    # stitch the outline
    loop = (
        [(0, j) for j in range(nu)]
        + [(i, nu - 1) for i in range(1, nv)]
        + [(nv - 1, j) for j in range(nu - 2, -1, -1)]
        + [(i, 0) for i in range(nv - 2, 0, -1)]
    )
    idx = np.array([i * nu + j for i, j in loop])
    a, b = idx, np.roll(idx, -1)
    side = np.concatenate([np.stack([a, b + no, b], -1), np.stack([a, a + no, b + no], -1)])
    return Mesh(np.vstack([outer, inner_v]), np.vstack([F_out, F_in, side])).outward()


# ---------------------------------------------------------------------------------------------- solids


def _star(m: Mesh) -> Mesh:
    """Orient every triangle away from the origin (for solids that are star-shaped about it)."""
    a, b, c = m.V[m.F[:, 0]], m.V[m.F[:, 1]], m.V[m.F[:, 2]]
    out = np.einsum("ij,ij->i", np.cross(b - a, c - a), a + b + c) < 0
    F = m.F.copy()
    F[out] = F[out][:, ::-1]
    return Mesh(m.V, F)


def _cube_faces(samples):
    """Six grids on the unit cube; samples[k] are the coordinates used along axis k."""
    V, F, off = [], [], 0
    for ax in range(3):
        u, v = (ax + 1) % 3, (ax + 2) % 3
        U, W = np.meshgrid(samples[u], samples[v])
        for sgn in (1.0, -1.0):
            P = np.zeros(U.shape + (3,))
            P[..., ax], P[..., u], P[..., v] = sgn, U, W
            V.append(P.reshape(-1, 3))
            F.append(_grid_faces(U.shape[0], U.shape[1], False) + off)
            off += U.size
    return Mesh(np.vstack(V), np.vstack(F))


def sellipsoid(a, b, c, p=2.6, n=20) -> Mesh:
    """Superellipsoid |x/a|^p + |y/b|^p + |z/c|^p = 1: a pebble at p~2.5, a soft box at p~5."""
    t = np.linspace(-1, 1, n + 1)
    m = _cube_faces([t, t, t])
    q = m.V
    s = (np.abs(q) ** p).sum(axis=1, keepdims=True) ** (1.0 / p)
    return _star(weld(Mesh(q / s * np.array([a, b, c]), m.F), 1e-7))


def rbox(sx, sy, sz, r=0.006, n=6) -> Mesh:
    """Box of full extents sx, sy, sz with edge radius r."""
    h = np.array([sx, sy, sz]) / 2.0
    r = min(r, 0.499 * float(h.min()))

    def samples(hh):
        flat = np.linspace(-(hh - r), hh - r, n + 1)
        e = r * np.tan(np.linspace(0, math.pi / 4, 5)[1:])
        return np.concatenate([-(hh - r) - e[::-1], flat, (hh - r) + e]) / hh

    m = _cube_faces([samples(h[0]), samples(h[1]), samples(h[2])])
    P = m.V * h
    core = np.clip(P, -(h - r), h - r)
    d = P - core
    ln = np.linalg.norm(d, axis=1, keepdims=True)
    ln[ln < 1e-12] = 1.0
    return _star(weld(Mesh(core + d / ln * r, m.F), 1e-7))


def cbox(sx, sy, sz, c=0.004) -> Mesh:
    """Box of full extents sx, sy, sz with its edges cut at 45 degrees by c."""
    h = np.array([sx, sy, sz]) / 2.0
    c = min(c, 0.49 * float(h.min()))
    m = _cube_faces([np.array([-hh, -(hh - c), hh - c, hh]) / hh for hh in h])
    P = m.V * h
    core = np.clip(P, -(h - c), h - c)
    d = np.abs(P - core)
    worst = np.maximum.reduce([d[:, 0] + d[:, 1], d[:, 1] + d[:, 2], d[:, 0] + d[:, 2]])
    k = np.where(worst > c, c / np.maximum(worst, 1e-12), 1.0)[:, None]
    return _star(weld(Mesh(core + (P - core) * k, m.F), 1e-7))


def fillet(points, radius, k=4):
    """Round the interior corners of a polyline of (r, z) points."""
    pts = [np.asarray(p, float) for p in points]
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        a, b, c = pts[i - 1], pts[i], pts[i + 1]
        u, v = a - b, c - b
        lu, lv = np.linalg.norm(u), np.linalg.norm(v)
        if lu < 1e-9 or lv < 1e-9:
            out.append(b)
            continue
        u, v = u / lu, v / lv
        ang = math.acos(float(np.clip(u @ v, -1, 1)))
        if abs(ang - math.pi) < 1e-3:
            out.append(b)
            continue
        rr = min(radius, 0.45 * lu * math.tan(ang / 2), 0.45 * lv * math.tan(ang / 2))
        dist = rr / math.tan(ang / 2)
        p0, p1 = b + u * dist, b + v * dist
        for t in np.linspace(0, 1, k + 1):
            # quadratic bezier through the corner: close to an arc for these angles
            out.append((1 - t) ** 2 * p0 + 2 * (1 - t) * t * b + t**2 * p1)
    out.append(pts[-1])
    return out


def lathe(profile, n=48, axis="z", closed=False) -> Mesh:
    """Revolve (r, z) profile points about z, then lay the axis along x, y or z. Open profiles are
    capped on the axis at both ends; closed ones (rings) loop."""
    pr = np.array(profile, dtype=float)
    theta = np.linspace(0, 2 * math.pi, n, endpoint=False)
    c, s = np.cos(theta), np.sin(theta)
    rows = [np.stack([r * c, r * s, np.full(n, z)], -1) for r, z in pr]
    V = np.vstack(rows)
    k = len(pr)
    if closed:
        F = _grid_faces(k + 1, n, True)
        F = np.where(F >= k * n, F - k * n, F)
        m = Mesh(V, F)
    else:
        F = _grid_faces(k, n, True)
        ib, it = len(V), len(V) + 1
        V = np.vstack([V, [[0, 0, pr[0, 1]], [0, 0, pr[-1, 1]]]])
        j = np.arange(n)
        last = (k - 1) * n
        Fb = np.stack([np.full(n, ib), (j + 1) % n, j], -1)
        Ft = np.stack([np.full(n, it), last + j, last + (j + 1) % n], -1)
        m = Mesh(V, np.vstack([F, Fb, Ft]))
    return m.outward().rot(AXIS[axis])


def disc(r, h, f=0.002, n=48, axis="z") -> Mesh:
    """Cylinder of radius r and height h centred on the origin, edges filleted by f."""
    f = min(f, 0.45 * h, 0.45 * r)
    prof = fillet([(1e-4, -h / 2), (r, -h / 2), (r, h / 2), (1e-4, h / 2)], f)
    return lathe(prof, n, axis)


def drum(r, h, f=0.003, groove=0.0015, n=56, axis="z") -> Mesh:
    """Actuator housing: a cylinder with a recessed face ring on both ends."""
    f = min(f, 0.3 * h)
    g = groove
    pts = [
        (1e-4, -h / 2 + g),
        (0.52 * r, -h / 2 + g),
        (0.56 * r, -h / 2),
        (r, -h / 2),
        (r, h / 2),
        (0.56 * r, h / 2),
        (0.52 * r, h / 2 - g),
        (1e-4, h / 2 - g),
    ]
    prof = [pts[0], pts[1], pts[2], *fillet(pts[2:6], f)[1:-1], pts[5], pts[6], pts[7]]
    return lathe(prof, n, axis)


def torus(R, r, n=48, k=12, axis="z") -> Mesh:
    a = np.linspace(0, 2 * math.pi, k, endpoint=False)
    prof = [(R + r * math.cos(t), r * math.sin(t)) for t in a]
    return lathe(prof, n, axis, closed=True)


def capsule(r, length, n=24, axis="z") -> Mesh:
    """Capsule: cylinder part of the given length, hemispherical ends, centred on the origin."""
    m = tube([(-length / 2, r, r), (length / 2, r, r)], n=n, cap0=r, cap1=r, res=max(length, 1e-3))
    return m.rot(AXIS[axis])


def is_closed(m: Mesh) -> bool:
    e = np.sort(np.vstack([m.F[:, [0, 1]], m.F[:, [1, 2]], m.F[:, [2, 0]]]), axis=1)
    _, counts = np.unique(e, axis=0, return_counts=True)
    return bool((counts == 2).all())
