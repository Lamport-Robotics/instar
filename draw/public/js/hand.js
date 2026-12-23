// Drawing with a finger in the air. The finger is followed from two sources:
//  1) optical flow, on every video frame: no gaps, no delay, but it drifts over time
//  2) two models (skin silhouette and hand landmarks, see handcore.js), as often as the device manages: they correct the drift, but sometimes miss the hand or put it in the wrong place
// A single wrong or empty result never cuts the line.
import { flow } from './track.js';
const med = a => a.sort((x, y) => x - y)[a.length >> 1], hyp = Math.hypot;

export class Hand {
  constructor() { this.clear(); }
  clear() { this.on = false; this.pen = false; this.tip = null; this.log = []; this.seeds = []; this.odd = []; this.hold = 0; this.open = this.palms = this.curl = this.curls = 0; this.cand = null; this.lastOk = -1e9; this.lastRes = 0; this.goneAt = 0; this.maskImg = null; this.fx = this.fy = null; this.rx = this.ry = 0; }

  async load() {
    const base = new URL('../vendor/', import.meta.url).href;
    try {
      const w = new Worker(new URL('./handworker.js', import.meta.url));
      await new Promise((ok, no) => { const t = setTimeout(no, 45000, new Error('timed out')); w.onerror = e => no(new Error(e.message || 'worker')); w.onmessage = e => { clearTimeout(t); if (e.data.ms) this.ms = e.data.ms; e.data.ready ? ok() : no(new Error(e.data.fail)); }; w.postMessage({ base }); });
      w.onmessage = ({ data: d }) => { this.busy = false; if (d.r) this.result(d.r, d.t); else console.warn('hand', d.fail); }; w.onerror = () => { this.busy = false; };
      this.send = async (c, t) => { const img = await createImageBitmap(c); w.postMessage({ img, t, near: this.on ? { x: this.x, y: this.y } : null }, [img]); };
    } catch (e) {
      console.warn('Hand model on the main thread:', e?.message); const C = await import('./handcore.js'); await C.init(base);
      this.send = async (c, t) => { const r = C.detect(c, t, this.on ? { x: this.x, y: this.y } : null); this.busy = false; this.result(r, t); };
    }
    this.m = true;
  }

  // Every video frame. A: previous grey pyramid, B: current one, c: small frame for the models
  frame(A, B, c, t) {
    this.now = t; this.asp = B[0].w / B[0].h;
    if (this.on && A && A[0].w === B[0].w) this.follow(A, B, t);
    if (this.on) { this.log.push({ t, x: this.x, y: this.y }); while (this.log.length > 60) this.log.shift(); }
    if (c && !this.busy && this.send) { this.busy = true; this.send(c, t).catch(e => { this.busy = false; console.warn(e); }); }
    this.decide(t);
  }

  // Follow the points on the finger from frame to frame and apply their median motion
  follow(A, B, t) {
    const w = B[0].w, h = B[0].h, D = [];
    for (const s of this.seeds) { const p = { x: (this.x + s[0]) * w, y: (this.y + s[1]) * h }, x = p.x, y = p.y; if (flow(A, B, p, 24)) D.push([p.x - x, p.y - y]); }
    this.flowOk = false; if (D.length < 4) return;
    const mx = med(D.map(d => d[0])), my = med(D.map(d => d[1])), near = D.filter(d => hyp(d[0] - mx, d[1] - my) < 2.5 + hyp(mx, my) * .25);
    if (near.length < Math.max(3, D.length * .45)) return;
    this.x += near.reduce((s, d) => s + d[0], 0) / near.length / w; this.y += near.reduce((s, d) => s + d[1], 0) / near.length / h; this.flowOk = true; this.flowAt = t; if (hyp(mx, my) > .6) this.movedAt = t;
  }

  gap(ax, ay, bx, by) { const a = this.asp || 1; return a > 1 ? hyp((ax - bx) * a, ay - by) : hyp(ax - bx, (ay - by) / a); }

  // Model result for the frame taken at t (arrives a little late). r.f: finger from the silhouette, r.l + r.s: landmarks, r.k: mask
  result(r, t) {
    this.count = (this.count || 0) + 1;
    const dt = Math.min(.25, (t - this.lastRes) / 1000 || 0), p = this.on && (this.log.findLast?.(q => q.t <= t) || this.log[0]) || this; this.lastRes = t; const C = [];
    if (r.f) { const f = r.f; C.push({ x: f.x, y: f.y, src: 'f', point: f.ratio > 1.7, sure: f.ratio > 1.9 && f.ratio < 9 && f.area > .012, bent: f.ratio < 1.35, palm: false, seeds: this.seedsF(f) }); }
    if (r.l) { const L = r.l, s = r.s, o = (s[1] + s[2] + s[3]) / 3; C.push({ x: L[8][0] + (L[8][0] - L[7][0]) * .2, y: L[8][1] + (L[8][1] - L[7][1]) * .2, src: 'l', point: s[0] > .4 && o < s[0] - .15, bent: s[0] < .3, palm: s[0] > .8 && Math.min(s[1], s[2], s[3]) > .8, seeds: this.seedsL(L) }); }
    let c = null; const [F, L] = [C.find(q => q.src === 'f'), C.find(q => q.src === 'l')];
    if (F && L && this.gap(F.x, F.y, L.x, L.y) < .1) c = { ...F, src: 'fl', point: L.point || F.point && !L.bent, bent: L.bent, palm: L.palm };      // they agree: position from the silhouette, pose from the landmarks
    else if (F?.sure) c = F;                                                       // a clear finger silhouette is the most reliable source
    else if (this.on) c = C.sort((q, z) => this.gap(q.x, q.y, p.x, p.y) - this.gap(z.x, z.y, p.x, p.y))[0];
    else c = F?.point ? F : L?.point ? L : null;
    if (!c) { this.cand = null; return; }
    let take = false;
    if (!this.on) {
      const o = this.cand; if (o && c.point && t - o.t < 700 && this.gap(o.x, o.y, c.x, c.y) < .24) { this.on = true; this.x = c.x; this.y = c.y; this.log = []; this.fx = null; this.hold = this.open = this.palms = this.curl = this.curls = 0; take = true; }
      this.cand = c.point ? { x: c.x, y: c.y, t } : null;
    } else {
      const ex = c.x - p.x, ey = c.y - p.y, e = this.gap(c.x, c.y, p.x, p.y), okFlow = t - (this.flowAt || 0) < 120;
      // Curling the index finger lifts the pen; one wrong reading is not enough
      if (c.bent && e < .2) { this.curl += dt; this.curls++; if (this.curl > .1 && (this.curls >= 2 || dt > .14 && c.src === 'fl')) { this.pen = false; this.hold = 0; } } else if (c.point) this.curl = this.curls = 0;
      const lim = c.sure ? .75 : !this.pen && c.point ? .3 : okFlow ? (c.point || c.src === 'fl' ? .11 : .06) : c.point ? .3 : .1;
      if (e < lim) {
        const g = c.sure && e > .1 ? 1 : okFlow ? e < .03 ? .45 : .75 : 1; this.x += ex * g; this.y += ey * g; if (this.pen) { this.rx -= ex * g; this.ry -= ey * g; } for (const q of this.log) if (q.t >= t) { q.x += ex * g; q.y += ey * g; } take = true; this.odd = [];
      } else {                                      // far from where it should be: believe it only if it repeats
        this.odd = this.odd.filter(o => t - o.t < 900); const last = this.odd.at(-1); if (c.point && (!last || this.gap(last.x, last.y, c.x, c.y) < .14)) this.odd.push({ x: c.x, y: c.y, t }); else this.odd = c.point ? [{ x: c.x, y: c.y, t }] : [];
        if (this.odd.length >= 3) { this.x = c.x; this.y = c.y; this.log = []; this.odd = []; this.jump = true; take = true; }
      }
    }
    if (!take) return;
    this.lastOk = this.now; this.seeds = c.seeds; if (r.k && F && this.gap(F.x, F.y, c.x, c.y) < .1) { this.maskImg = r.k; this.maskX = c.x; this.maskY = c.y; this.maskNew = true; }
    // Hold the finger out for a moment to put the pen down
    const slow = this.speed == null || this.speed < .9; this.hold = Math.max(0, Math.min(.4, this.hold + (c.point ? (slow ? dt : 0) : -dt * .5))); this.open = c.palm ? this.open + dt : 0; this.palms = c.palm ? this.palms + 1 : 0;
    if (this.palms >= 3 && this.open > .22) { this.pen = false; this.hold = 0; } else if (this.hold >= .18 && !c.palm) this.pen = true;
  }
  // Points for the flow to follow, relative to the tip: the finger axis and both edges
  seedsF(f) {
    const A = this.asp || 1, o = [[0, 0]], P = [[f.x, f.y], ...f.line]; for (let i = 1; i < P.length; i++) {
      const dx = (P[i][0] - P[i - 1][0]) * A, dy = P[i][1] - P[i - 1][1], n = hyp(dx, dy) || 1, k = f.wd * .5; o.push([P[i][0] - f.x, P[i][1] - f.y]); for (const s of [k, -k]) o.push([P[i][0] - f.x - dy / n * s / A, P[i][1] - f.y + dx / n * s]);
    } return o;
  }
  seedsL(L) {
    const tx = L[8][0] + (L[8][0] - L[7][0]) * .2, ty = L[8][1] + (L[8][1] - L[7][1]) * .2, j = L.map(p => [p[0] - tx, p[1] - ty]), at = (a, b, k) => [j[a][0] + (j[b][0] - j[a][0]) * k, j[a][1] + (j[b][1] - j[a][1]) * k];
    const nx = (j[7][1] - j[8][1]) * .45, ny = -(j[7][0] - j[8][0]) * .45, add = (p, k) => [p[0] + nx * k, p[1] + ny * k];
    return [at(8, 7, 0), at(8, 7, .5), j[7], at(7, 6, .5), j[6], at(6, 5, .5), add(j[8], 1), add(j[8], -1), add(j[7], 1.2), add(j[7], -1.2), add(j[6], 1.4), add(j[6], -1.4)];
  }

  decide(t) {
    if (!this.on) { this.tip = null; return; }
    const quiet = t - this.lastOk, max = this.flowOk && t - (this.movedAt || 0) < 200 ? 1100 : 600;     // with no hand the points stick to the table and stand still
    if (quiet > max) { this.on = false; this.pen = false; this.tip = null; this.goneAt = this.lastOk; this.seeds = []; this.maskImg = null; this.hold = 0; return; }
    // One Euro filter: removes jitter when slow, cuts lag when fast
    const dt = Math.min(.1, Math.max(.004, (t - (this.ft || t - 33)) / 1000)); this.ft = t; const a = f => 1 / (1 + 1 / (2 * Math.PI * f * dt));
    if (this.fx == null || this.jump) { this.rx = this.ry = 0; this.fx = this.x; this.fy = this.y; this.vx = this.vy = 0; if (this.jump) this.cut = true; this.jump = false; }
    // Corrections are spread over about 0.1 s so the line gets no notches
    const z = Math.exp(-dt / .09); this.rx *= z; this.ry *= z; const X = this.x + this.rx, Y = this.y + this.ry;
    const k = a(1.5); this.vx += ((X - this.fx) / dt - this.vx) * k; this.vy += ((Y - this.fy) / dt - this.vy) * k; this.speed = hyp(this.vx, this.vy);
    const m = a(2.2 + this.speed * 14); this.fx += (X - this.fx) * m; this.fy += (Y - this.fy) * m; this.tip = { x: this.fx, y: this.fy };
  }
  gone(t) { return this.on ? 0 : (t - this.goneAt) / 1000; }
}
