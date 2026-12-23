// Table tracking: sparse optical flow (pyramidal Lucas-Kanade) plus a similarity transform from RANSAC.
// T maps world coordinates (the screen in the first frame) to the current screen: x' = aX - bY + tx, y' = bX + aY + ty
const LV = 3, R = 4, MAX = 130;

export const ident = () => ({ a: 1, b: 0, tx: 0, ty: 0 });
export const apply = (T, x, y) => ({ x: T.a * x - T.b * y + T.tx, y: T.b * x + T.a * y + T.ty });
export const invert = (T, x, y) => {
  const d = T.a * T.a + T.b * T.b, u = x - T.tx, v = y - T.ty;
  return { x: (T.a * u + T.b * v) / d, y: (T.a * v - T.b * u) / d };
};

export class Tracker {
  constructor() { this.reset(); }
  reset() { this.T = ident(); this.pts = []; this.prev = null; this.quality = 1; }

  // pyr: grey pyramid of the small frame. focus: screen point to favour, in small-frame units
  step(pyr, focus, skip = () => false) {
    const w = pyr[0].w, h = pyr[0].h;
    if (!this.prev || this.prev[0].w !== w || this.prev[0].h !== h) {
      this.prev = pyr; this.pts = []; this.refill(pyr[0], skip); return this.T;
    }
    const ok = [];
    for (const p of this.pts) if (!skip(p.x, p.y) && flow(this.prev, pyr, p)) ok.push(p);
    const T = this.fit(ok, focus, w);
    if (T) {
      this.T = T;
      this.pts = ok.filter(p => { const q = apply(T, p.X, p.Y); return Math.hypot(q.x - p.x, q.y - p.y) < 3.5; });
      this.quality = Math.min(1, this.pts.length / 30);
    } else { this.pts = []; this.quality = 0; }
    if (this.pts.length < MAX * .6) this.refill(pyr[0], skip);
    this.prev = pyr;
    return this.T;
  }

  pyramid(img) {
    const { width: w, height: h, data } = img, g = new Float32Array(w * h);
    for (let i = 0, j = 0; i < g.length; i++, j += 4) g[i] = data[j] * .3 + data[j + 1] * .59 + data[j + 2] * .11;
    const out = [{ w, h, g }];
    for (let l = 1; l < LV; l++) {
      const s = out[l - 1], W = s.w >> 1, H = s.h >> 1, d = new Float32Array(W * H);
      for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
        const k = 2 * y * s.w + 2 * x;
        d[y * W + x] = (s.g[k] + s.g[k + 1] + s.g[k + s.w] + s.g[k + s.w + 1]) / 4;
      }
      out.push({ w: W, h: H, g: d });
    }
    return out;
  }

  fit(P, f, w) {
    if (P.length < 8) return null;
    const W = P.map(p => f ? 1 / (1 + ((p.x - f.x) ** 2 + (p.y - f.y) ** 2) / (w * w * .16)) : 1);
    let best = null, top = 0;
    for (let i = 0; i < 60; i++) {
      const m = Math.random() * P.length | 0, n = Math.random() * P.length | 0;
      if (m === n || Math.hypot(P[m].X - P[n].X, P[m].Y - P[n].Y) < w * .08) continue;
      const T = solve([P[m], P[n]], [1, 1]); let s = 0;
      for (let k = 0; k < P.length; k++) if (gap(T, P[k]) < 2) s += W[k];
      if (s > top) { top = s; best = T; }
    }
    if (!best) return null;
    let n = 0;
    for (let it = 0; it < 4; it++) {
      n = 0;
      const v = P.map((p, k) => { const e = gap(best, p); if (e < 2.5) n++; return W[k] / (1 + e * e); });
      best = solve(P, v);
    }
    const s = Math.hypot(best.a, best.b);
    return n >= 8 && s > .15 && s < 8 ? best : null;
  }

  // Take the strongest corner of every grid cell and find its place in the world with the inverse of T
  refill(L, skip) {
    const { w, h, g } = L, C = Math.max(12, Math.round(Math.sqrt(w * h / MAX))), found = [];
    for (let cy = 8; cy < h - 8; cy += C) for (let cx = 8; cx < w - 8; cx += C) {
      if (this.pts.some(p => p.x >= cx - 3 && p.x < cx + C + 3 && p.y >= cy - 3 && p.y < cy + C + 3)) continue;
      let bs = 0, bx = 0, by = 0;
      for (let y = cy; y < Math.min(cy + C, h - 8); y += 2) for (let x = cx; x < Math.min(cx + C, w - 8); x += 2) {
        let xx = 0, xy = 0, yy = 0;
        for (let v = -2; v <= 2; v++) for (let u = -2; u <= 2; u++) {
          const k = (y + v) * w + x + u, gx = g[k + 1] - g[k - 1], gy = g[k + w] - g[k - w];
          xx += gx * gx; xy += gx * gy; yy += gy * gy;
        }
        const e = (xx + yy) / 2 - Math.sqrt(((xx - yy) / 2) ** 2 + xy * xy);
        if (e > bs) { bs = e; bx = x; by = y; }
      }
      if (bs > 60 && !skip(bx, by)) found.push({ s: bs, x: bx, y: by });
    }
    found.sort((p, q) => q.s - p.s);
    for (const p of found.slice(0, MAX - this.pts.length)) {
      const W = invert(this.T, p.x, p.y);
      this.pts.push({ x: p.x, y: p.y, X: W.x, Y: W.y });
    }
  }
}

// Carry point p from frame A to frame B. lim: largest mean difference accepted
export function flow(A, B, p, lim = 16) {
  let dx = 0, dy = 0, err = 0;
  for (let l = LV - 1; l >= 0; l--) {
    const a = A[l], b = B[l], s = 1 / (1 << l), px = p.x * s, py = p.y * s;
    dx *= 2; dy *= 2;
    if (px < R + 2 || py < R + 2 || px > a.w - R - 3 || py > a.h - R - 3) { if (l) continue; return false; }
    const I = [], Gx = [], Gy = []; let xx = 0, xy = 0, yy = 0;
    for (let v = -R; v <= R; v++) for (let u = -R; u <= R; u++) {
      const gx = (smp(a, px + u + 1, py + v) - smp(a, px + u - 1, py + v)) / 2;
      const gy = (smp(a, px + u, py + v + 1) - smp(a, px + u, py + v - 1)) / 2;
      I.push(smp(a, px + u, py + v)); Gx.push(gx); Gy.push(gy);
      xx += gx * gx; xy += gx * gy; yy += gy * gy;
    }
    const det = xx * yy - xy * xy;
    if (det < 1) { if (l) continue; return false; }
    for (let it = 0; it < 8; it++) {
      const qx = px + dx, qy = py + dy;
      if (qx < R + 1 || qy < R + 1 || qx > b.w - R - 2 || qy > b.h - R - 2) return false;
      let ex = 0, ey = 0, k = 0; err = 0;
      for (let v = -R; v <= R; v++) for (let u = -R; u <= R; u++, k++) {
        const d = I[k] - smp(b, qx + u, qy + v);
        ex += d * Gx[k]; ey += d * Gy[k]; err += Math.abs(d);
      }
      const sx = (yy * ex - xy * ey) / det, sy = (xx * ey - xy * ex) / det;
      dx += sx; dy += sy;
      if (sx * sx + sy * sy < 4e-4) break;
    }
  }
  if (!(err / 81 < lim)) return false;
  p.x += dx; p.y += dy;
  return true;
}

function smp(L, x, y) {
  const i = x | 0, j = y | 0, u = x - i, v = y - j, k = j * L.w + i, g = L.g;
  return (g[k] * (1 - u) + g[k + 1] * u) * (1 - v) + (g[k + L.w] * (1 - u) + g[k + L.w + 1] * u) * v;
}
function gap(T, p) { return Math.hypot(T.a * p.X - T.b * p.Y + T.tx - p.x, T.b * p.X + T.a * p.Y + T.ty - p.y); }
function solve(P, W) {
  let s = 0, X = 0, Y = 0, x = 0, y = 0;
  P.forEach((p, i) => { const w = W[i]; s += w; X += w * p.X; Y += w * p.Y; x += w * p.x; y += w * p.y; });
  X /= s; Y /= s; x /= s; y /= s;
  let a = 0, b = 0, d = 1e-9;
  P.forEach((p, i) => {
    const w = W[i], U = p.X - X, V = p.Y - Y, u = p.x - x, v = p.y - y;
    a += w * (U * u + V * v); b += w * (U * v - V * u); d += w * (U * U + V * V);
  });
  a /= d; b /= d;
  return { a, b, tx: x - a * X + b * Y, ty: y - b * X - a * Y };
}
