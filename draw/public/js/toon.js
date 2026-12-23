// Turns a doodle into a painted toy with volume, without any API.
export const PALETTES = [
  { main: '#ffc21a', second: '#ff7a1a', glass: '#2fb5c4', pop: '#ff4f5e', light: '#fff3d1' },
  { main: '#ff5a4a', second: '#ffc93c', glass: '#7fd8f2', pop: '#2a6df4', light: '#fff1e6' },
  { main: '#2f7bff', second: '#ff9f1c', glass: '#bdeaff', pop: '#ff5d8f', light: '#f3f8ff' },
  { main: '#21b573', second: '#ffd23f', glass: '#9be7ff', pop: '#ff6b4a', light: '#f4ffe9' },
  { main: '#ff7fb0', second: '#ffd447', glass: '#8ee3f5', pop: '#7a4dff', light: '#fff0f6' },
  { main: '#8b5cf6', second: '#2ee6c5', glass: '#ffd9f3', pop: '#ffb703', light: '#f6f0ff' },
];
const INK = '#161514';

export const cv = (w, h) => { const c = document.createElement('canvas'); c.width = Math.max(1, Math.ceil(w)); c.height = Math.max(1, Math.ceil(h)); return c; };

export function trace(g, P, close) {
  g.beginPath();
  if (P.length < 3) {
    g.moveTo(P[0].x, P[0].y); const q = P[P.length - 1]; g.lineTo(q.x + .01, q.y);
  } else {
    g.moveTo(P[0].x, P[0].y);
    for (let i = 1; i < P.length - 1; i++) g.quadraticCurveTo(P[i].x, P[i].y, (P[i].x + P[i + 1].x) / 2, (P[i].y + P[i + 1].y) / 2);
    g.lineTo(P[P.length - 1].x, P[P.length - 1].y);
    if (close) g.closePath();
  }
}

export function bounds(strokes) {
  let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
  for (const s of strokes) for (const p of s) { x0 = Math.min(x0, p.x); y0 = Math.min(y0, p.y); x1 = Math.max(x1, p.x); y1 = Math.max(y1, p.y); }
  return { x: x0, y: y0, w: x1 - x0, h: y1 - y0 };
}
const len = P => { let l = 0; for (let i = 1; i < P.length; i++) l += Math.hypot(P[i].x - P[i - 1].x, P[i].y - P[i - 1].y); return l; };
const rgb = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
const mix = (a, b, t) => a.map((v, i) => v + (b[i] - v) * t);
const css = c => `rgb(${c.map(Math.round)})`;
const ss = (a, b, x) => { x = Math.min(1, Math.max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x); };

function findWheels(strokes, B) {
  const diag = Math.hypot(B.w, B.h), W = [];
  strokes.forEach((s, i) => {
    if (s.length < 8) return;
    const b = bounds([s]), cx = b.x + b.w / 2, cy = b.y + b.h / 2, r = (b.w + b.h) / 4;
    if (r < diag * .045 || r * 2 > B.w * .46 || cy + r < B.y + B.h * .84 || Math.abs(b.w - b.h) > r * .55) return;
    const L = len(s), e = s[s.length - 1];
    if (Math.hypot(e.x - s[0].x, e.y - s[0].y) > r * .8 || L < r * 4.8) return;
    let v = 0; for (const p of s) v += Math.abs(Math.hypot(p.x - cx, p.y - cy) - r);
    if (v / s.length > r * .17) return;
    W.push({ i, cx, cy, r, inner: [] });
  });
  W.sort((a, b) => b.r - a.r);
  const keep = [];
  for (const w of W) if (!keep.some(k => Math.hypot(k.cx - w.cx, k.cy - w.cy) < k.r)) keep.push(w);
  for (const w of keep) strokes.forEach((s, i) => {
    if (i !== w.i && s.every(p => Math.hypot(p.x - w.cx, p.y - w.cy) < w.r * 1.12)) w.inner.push(i);
  });
  return keep;
}

export function makeToon(strokesW, inkW, pal) {
  const BW = bounds(strokesW), big = Math.max(BW.w, BW.h, inkW * 6), k = 600 / big;
  const lw = Math.max(5, inkW * k), pad = lw * 2 + 46;
  const S = strokesW.map(s => s.map(p => ({ x: (p.x - BW.x) * k + pad, y: (p.y - BW.y) * k + pad })));
  const w = Math.ceil(BW.w * k + pad * 2), h = Math.ceil(BW.h * k + pad * 2);
  const B = bounds(S), diag = Math.hypot(B.w, B.h);
  const wheels = findWheels(S, B), used = new Set(wheels.flatMap(q => [q.i, ...q.inner]));
  const body = S.filter((_, i) => !used.has(i));
  const C = Object.fromEntries(Object.entries(pal).map(([n, v]) => [n, rgb(v)]));

  // Ink, plus extra lines that close small gaps
  const ink = cv(w, h), g = ink.getContext('2d', { willReadFrequently: true });
  g.lineCap = g.lineJoin = 'round'; g.strokeStyle = INK; g.lineWidth = lw;
  for (const s of body) {
    const e = s[s.length - 1], d = Math.hypot(e.x - s[0].x, e.y - s[0].y);
    trace(g, s, s.length > 6 && d < len(s) * .2 && d < diag * .22); g.stroke();
    for (const p of [s[0], e]) {
      let bd = diag * .075, q = null;
      for (const o of S) if (o !== s) for (const r of o) { const D = Math.hypot(r.x - p.x, r.y - p.y); if (D < bd) { bd = D; q = r; } }
      if (q && bd > lw * .4) { g.beginPath(); g.moveTo(p.x, p.y); g.lineTo(q.x, q.y); g.stroke(); }
    }
  }
  const wall = cv(w, h), wg = wall.getContext('2d', { willReadFrequently: true });
  wg.drawImage(ink, 0, 0); wg.lineWidth = lw; wg.strokeStyle = '#000';
  for (const q of wheels) { wg.beginPath(); wg.arc(q.cx, q.cy, q.r, 0, 7); wg.stroke(); }
  const N = w * h, bar = new Uint8Array(N), wd = wg.getImageData(0, 0, w, h).data;
  for (let i = 0; i < N; i++) bar[i] = wd[i * 4 + 3] > 110 ? 1 : 0;

  // Flood from outside: whatever it cannot reach is inside the shape. If the drawing is open, thicken the walls and try again.
  let inside = null, area = 0;
  for (const r of [0, Math.round(lw * 1.1), Math.round(lw * 2.4)]) {
    const wl = r ? near(bar, w, h, r) : bar, out = flood(wl, w, h);
    let m = new Uint8Array(N); for (let i = 0; i < N; i++) m[i] = !out[i] && !wl[i] ? 1 : 0;
    if (r) m = near(m, w, h, r);
    let a = 0; for (let i = 0; i < N; i++) { if (bar[i]) m[i] = 0; a += m[i]; }
    if (!inside || a > area * 1.18 + N * .01) { inside = m; area = a; }
  }
  for (const q of wheels) disc(q, w, h, q.r, i => { inside[i] = 0; });
  const front = cv(w, h), f = front.getContext('2d');
  let solid = 0; for (let i = 0; i < N; i++) solid += inside[i];

  if (solid > B.w * B.h * .035) {
    const { lab, regs } = label(inside, w, h);
    paint(regs, B, wheels.length, C);
    const px = shade(lab, regs, w, h, dome(lab, regs, bar, w, h, solid)), fill = cv(w, h);
    fill.getContext('2d').putImageData(px, 0, 0);
    for (const [x, y] of [[0, 0], [3, 0], [-3, 0], [0, 3], [0, -3], [2, 2], [-2, 2], [2, -2], [-2, -2]]) { f.globalCompositeOperation = 'destination-over'; f.drawImage(fill, x, y); }
    f.globalCompositeOperation = 'source-over';
    f.drawImage(ink, 0, 0);
  } else if (body.length) {
    // No closed area: paint the lines like balloon animals
    f.lineCap = f.lineJoin = 'round';
    const col = [C.main, C.second, C.pop, C.glass], T = lw * 2.7;
    f.strokeStyle = INK; f.lineWidth = T + lw * 1.3; for (const s of body) { trace(f, s); f.stroke(); }
    body.forEach((s, i) => {
      const c = col[i % 4];
      f.strokeStyle = css(mix(c, [60, 10, 40], .28)); f.lineWidth = T; trace(f, s); f.stroke();
      f.save(); f.translate(-T * .06, -T * .1); f.strokeStyle = css(c); f.lineWidth = T * .76; trace(f, s); f.stroke(); f.restore();
      f.save(); f.translate(-T * .14, -T * .2); f.strokeStyle = 'rgba(255,255,255,.75)'; f.lineWidth = T * .15; trace(f, s); f.stroke(); f.restore();
    });
  }

  // Depth, going back
  const ex = Math.min(26, w * .045), ey = -ex * .72, bodyC = cv(w, h), b = bodyC.getContext('2d');
  const dark = tint(front, INK), side = tint(front, css(mix(C.second, [70, 10, 30], .34))), o = lw * .5;
  for (let t = 1; t > 0; t -= .08) for (const [x, y] of [[o, 0], [0, -o], [o * .7, -o * .7]]) b.drawImage(dark, ex * t + x, ey * t + y);
  for (let t = 1; t > 0; t -= .06) b.drawImage(side, ex * t, ey * t);
  b.drawImage(front, 0, 0);

  const parts = [];
  for (const q of wheels) parts.push({ img: wheelImg(q, S, lw, C, true), x: q.cx + ex * 1.5, y: q.cy + ey * .55, motion: 'spin', r: q.r, wheel: true });
  parts.push({ img: bodyC, x: w / 2, y: h / 2, px: w / 2, py: h / 2, motion: 'none' });
  for (const q of wheels) parts.push({ img: wheelImg(q, S, lw, C), x: q.cx, y: q.cy, motion: 'spin', r: q.r, wheel: true, gloss: true });
  const tall = B.h / Math.max(1, B.w);
  return {
    w, h, k: 1 / k, ox: BW.x - pad / k, oy: BW.y - pad / k, parts,
    ground: Math.max(B.y + B.h + lw / 2, ...wheels.map(q => q.cy + q.r * 1.1)), cx: B.x + B.w / 2, top: B.y, bw: B.w, bh: B.h,
    move: wheels.length ? 'drive' : tall > 1.25 ? 'walk' : 'hop', facing: 1,
  };
}

function wheelImg(q, S, lw, C, back) {
  const r = q.r, R = r * 1.2, c = cv(R * 2, R * 2), g = c.getContext('2d');
  g.translate(R, R); g.lineCap = 'round';
  const n = 14; g.fillStyle = INK;
  for (let i = 0; i < n; i++) { g.save(); g.rotate(i / n * Math.PI * 2); g.beginPath(); g.roundRect(r * .86, -r * .13, r * .28, r * .26, r * .06); g.fill(); g.restore(); }
  g.beginPath(); g.arc(0, 0, r * 1.02, 0, 7); g.fill();
  if (back) return c;
  g.fillStyle = '#35302d'; g.beginPath(); g.arc(0, 0, r * .92, 0, 7); g.fill();
  g.strokeStyle = '#5d5550'; g.lineWidth = r * .045;
  for (let i = 0; i < n; i++) { g.save(); g.rotate((i + .5) / n * Math.PI * 2); g.beginPath(); g.moveTo(r * .74, 0); g.lineTo(r * .88, 0); g.stroke(); g.restore(); }
  g.fillStyle = INK; g.beginPath(); g.arc(0, 0, r * .66, 0, 7); g.fill();
  g.fillStyle = css(C.light); g.beginPath(); g.arc(0, 0, r * .56, 0, 7); g.fill();
  if (q.inner.length) {
    g.save(); g.beginPath(); g.arc(0, 0, r * .56, 0, 7); g.clip(); g.scale(.75, .75); g.translate(-q.cx, -q.cy);
    g.strokeStyle = INK; g.lineWidth = lw * .9; for (const i of q.inner) { trace(g, S[i]); g.stroke(); }
    g.restore();
  } else for (let i = 0; i < 5; i++) {
    g.save(); g.rotate(i / 5 * Math.PI * 2); g.fillStyle = INK; g.beginPath(); g.moveTo(r * .2, 0); g.lineTo(r * .5, -r * .15); g.lineTo(r * .5, r * .15); g.fill(); g.restore();
  }
  g.fillStyle = INK; g.beginPath(); g.arc(0, 0, r * .2, 0, 7); g.fill();
  g.fillStyle = css(C.main); g.beginPath(); g.arc(0, 0, r * .13, 0, 7); g.fill();
  return c;
}

function tint(src, col) {
  const c = cv(src.width, src.height), g = c.getContext('2d');
  g.drawImage(src, 0, 0); g.globalCompositeOperation = 'source-in'; g.fillStyle = col; g.fillRect(0, 0, c.width, c.height);
  return c;
}
function disc(q, w, h, r, f) {
  for (let y = Math.max(0, q.cy - r | 0); y < Math.min(h, q.cy + r); y++) for (let x = Math.max(0, q.cx - r | 0); x < Math.min(w, q.cx + r); x++)
    if ((x - q.cx) ** 2 + (y - q.cy) ** 2 < r * r) f(y * w + x);
}
function dist(on, w, h) {               // approximate distance to the nearest on=0 pixel
  const d = new Float32Array(w * h), I = 1e6;
  for (let i = 0; i < d.length; i++) d[i] = on[i] ? I : 0;
  for (let y = 1; y < h - 1; y++) for (let x = 1; x < w - 1; x++) { const i = y * w + x; if (d[i]) d[i] = Math.min(d[i], d[i - 1] + 1, d[i - w] + 1, d[i - w - 1] + 1.414, d[i - w + 1] + 1.414); }
  for (let y = h - 2; y > 0; y--) for (let x = w - 2; x > 0; x--) { const i = y * w + x; if (d[i]) d[i] = Math.min(d[i], d[i + 1] + 1, d[i + w] + 1, d[i + w + 1] + 1.414, d[i + w - 1] + 1.414); }
  return d;
}
function near(m, w, h, r) {
  const inv = new Uint8Array(m.length); for (let i = 0; i < m.length; i++) inv[i] = m[i] ? 0 : 1;
  const d = dist(inv, w, h), o = new Uint8Array(m.length); for (let i = 0; i < m.length; i++) o[i] = d[i] <= r ? 1 : 0;
  return o;
}
function flood(wl, w, h) {
  const o = new Uint8Array(w * h), q = new Int32Array(w * h); let a = 0, b = 0;
  const add = i => { if (!o[i] && !wl[i]) { o[i] = 1; q[b++] = i; } };
  for (let x = 0; x < w; x++) { add(x); add((h - 1) * w + x); } for (let y = 0; y < h; y++) { add(y * w); add(y * w + w - 1); }
  while (a < b) { const i = q[a++], x = i % w; if (x) add(i - 1); if (x < w - 1) add(i + 1); if (i >= w) add(i - w); if (i < w * (h - 1)) add(i + w); }
  return o;
}
function label(m, w, h) {
  const lab = new Int32Array(w * h), q = new Int32Array(w * h), regs = [null];
  for (let s = 0; s < m.length; s++) if (m[s] && !lab[s]) {
    const id = regs.length, r = { n: 0, x: 0, y: 0, x0: w, x1: 0, y0: h, y1: 0 }; let a = 0, b = 0; q[b++] = s; lab[s] = id;
    while (a < b) {
      const i = q[a++], x = i % w, y = i / w | 0; r.n++; r.x += x; r.y += y;
      r.x0 = Math.min(r.x0, x); r.x1 = Math.max(r.x1, x); r.y0 = Math.min(r.y0, y); r.y1 = Math.max(r.y1, y);
      for (const j of [i - 1, i + 1, i - w, i + w]) if (m[j] && !lab[j]) { lab[j] = id; q[b++] = j; }
    }
    r.x /= r.n; r.y /= r.n; regs.push(r);
  }
  return { lab, regs };
}
function paint(regs, B, wheels, C) {
  const L = regs.slice(1).sort((a, b) => b.n - a.n), all = L.reduce((s, r) => s + r.n, 0), seq = [C.second, C.pop, C.light, C.glass];
  let k = 0; const seen = [];
  L.forEach((r, i) => {
    const fill = r.n / ((r.x1 - r.x0 + 1) * (r.y1 - r.y0 + 1)), up = r.y < B.y + B.h * .5;
    const twin = seen.find(o => Math.abs(Math.log(o.n / r.n)) < .4 && o !== L[0]);
    if (i === 0) r.c = C.main;
    else if (twin) r.c = twin.c;                                                     // pairs such as eyes and wings share a colour
    else if (wheels && up && r.n > all * .03) r.c = C.glass;                         // upper area on a vehicle: glass
    else if (!wheels && r.n < all * .06 && fill > .6 && up) r.c = [255, 255, 255];   // small and round: an eye
    else r.c = seq[k++ % 4];
    seen.push(r);
  });
}
// Small lines floating inside a shape (eyes, mouth) should not split it: shade the face as one dome
function dome(lab, regs, bar, w, h, solid) {
  const on = new Uint8Array(w * h), ink = label(bar, w, h), wall = new Uint8Array(ink.regs.length);
  for (let i = w; i < on.length - w; i++) if (ink.lab[i]) for (const j of [i - 1, i + 1, i - w, i + w]) if (!bar[j] && (!lab[j])) wall[ink.lab[i]] = 1;
  ink.regs.forEach((r, k) => { if (r && regs.some(q => q && q.n > solid * .05 && q.x0 >= r.x0 && q.x1 <= r.x1 && q.y0 >= r.y0 && q.y1 <= r.y1)) wall[k] = 1; });
  for (let i = 0; i < on.length; i++) on[i] = lab[i] || ink.lab[i] && !wall[ink.lab[i]] ? 1 : 0;
  return on;
}
function shade(lab, regs, w, h, on) {
  const d = dist(on, w, h), T = label(on, w, h), mx = new Float32Array(T.regs.length);
  for (let i = 0; i < d.length; i++) if (d[i] > mx[T.lab[i]]) mx[T.lab[i]] = d[i];
  let H = new Float32Array(w * h);
  for (let i = 0; i < H.length; i++) if (on[i]) { const R = Math.min(70, Math.max(10, mx[T.lab[i]] * .85)), t = 1 - Math.min(1, d[i] / R); H[i] = Math.sqrt(1 - t * t) * R; }
  for (let p = 0; p < 2; p++) H = blur(H, w, h, 4);
  const im = new ImageData(w, h), o = im.data;
  for (let y = 1; y < h - 1; y++) for (let x = 1; x < w - 1; x++) {
    const i = y * w + x, r = regs[lab[i]]; if (!lab[i]) continue;
    const nx = -(H[i + 1] - H[i - 1]) * .5, ny = -(H[i + w] - H[i - w]) * .5, L = Math.hypot(nx, ny, 1);
    const l = (-nx * .42 - ny * .72 + .55) / L, v = (y - r.y0) / (r.y1 - r.y0 + 1);
    let c = r.c;
    c = mix(c, [255, 255, 255], .3 * ss(.72, .8, l));
    c = mix(c, [c[0] * .66, c[1] * .5, c[2] * .62], ss(.34, .24, l) * .85);
    c = mix(c, [c[0] * .9, c[1] * .74, c[2] * .8], ss(.62, .66, v) * .45);
    c = mix(c, [255, 255, 255], .85 * ss(.925, .955, l) * ss(4, 8, d[i]));
    o[i * 4] = c[0]; o[i * 4 + 1] = c[1]; o[i * 4 + 2] = c[2]; o[i * 4 + 3] = 255;
  }
  return im;
}
function blur(s, w, h, r) {
  const t = new Float32Array(s.length), o = new Float32Array(s.length), n = 2 * r + 1;
  for (let y = 0; y < h; y++) { let a = 0; for (let x = -r; x < w; x++) { if (x + r < w) a += s[y * w + x + r]; if (x - r - 1 >= 0) a -= s[y * w + x - r - 1]; if (x >= 0) t[y * w + x] = a / n; } }
  for (let x = 0; x < w; x++) { let a = 0; for (let y = -r; y < h; y++) { if (y + r < h) a += t[(y + r) * w + x]; if (y - r - 1 >= 0) a -= t[(y - r - 1) * w + x]; if (y >= 0) o[y * w + x] = a / n; } }
  return o;
}
