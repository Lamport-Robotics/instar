// A drawing that has come alive: birth, ways of moving, shadow and particles.
import { cv } from './toon.js';
const { sin, cos, abs, min, max, hypot, PI, random } = Math;
const lerp = (a, b, t) => a + (b - a) * t, cl = (x, a = 0, b = 1) => min(b, max(a, x));
const back = t => 1 + 2.7 * (t - 1) ** 3 + 1.7 * (t - 1) ** 2;

export class Dust {
  constructor() { this.p = []; }
  add(o) { if (this.p.length < 260) this.p.push({ t: 0, life: .6, vx: 0, vy: 0, g: 0, r: 6, kind: 'puff', ...o }); }
  burst(x, y, u, cols, n = 26) {
    for (let i = 0; i < n; i++) { const a = random() * PI * 2, v = u * (1.2 + random() * 2.6); this.add({ x, y, vx: cos(a) * v, vy: sin(a) * v - u, g: u * 5, r: u * (.05 + random() * .07), life: .5 + random() * .5, kind: 'drop', c: cols[i % cols.length] }); }
  }
  ring(x, y, u, n = 14) { for (let i = 0; i < n; i++) { const a = i / n * PI * 2; this.add({ x: x + cos(a) * u * .4, y: y + sin(a) * u * .1, vx: cos(a) * u * 1.7, vy: sin(a) * u * .4 - u * .15, r: u * .1, life: .5 + random() * .2 }); } }
  draw(g, dt) {
    this.p = this.p.filter(p => (p.t += dt) < p.life);
    for (const p of this.p) {
      const k = p.t / p.life; p.vy += p.g * dt; p.vx *= 1 - 2 * dt; p.x += p.vx * dt; p.y += p.vy * dt;
      if (p.kind === 'puff') { const R = p.r * (.8 + k * 1.5), q = g.createRadialGradient(p.x, p.y, 0, p.x, p.y, R); q.addColorStop(0, `rgba(176,168,172,${.5 * (1 - k)})`); q.addColorStop(1, 'rgba(176,168,172,0)'); g.fillStyle = q; g.beginPath(); g.arc(p.x, p.y, R, 0, 7); g.fill(); }
      else if (p.kind === 'line') { g.globalAlpha = 1 - k; g.strokeStyle = '#fffaf0'; g.lineWidth = p.r; g.lineCap = 'round'; g.beginPath(); g.moveTo(p.x, p.y); g.lineTo(p.x - p.len * (1 - k), p.y); g.stroke(); }
      else if (p.kind === 'spark') { g.globalAlpha = 1 - k; g.fillStyle = k < .4 ? '#fffbe0' : '#ffb52e'; g.beginPath(); g.arc(p.x, p.y, p.r * (1 - k), 0, 7); g.fill(); }
      else { g.globalAlpha = 1; g.fillStyle = p.c; g.beginPath(); g.arc(p.x, p.y, p.r * .7 * (1 - k * k), 0, 7); g.fill(); }   // a drop of wet paint
    }
    g.globalAlpha = 1;
  }
}

export class Actor {
  constructor(sp, snd, dust, pal) {
    this.snd = snd; this.dust = dust; this.pal = pal; this.t = 0; this.set(sp);
    this.x = sp.ox + sp.cx * sp.k; this.y = this.y0 = sp.oy + sp.ground * sp.k;
    this.vx = 0; this.dir = 1; this.face = 1; this.sq = 0; this.sqv = 0; this.z = 0; this.lean = 0; this.dist = 0; this.wait = .5; this.goal = null; this.spin = 0; this.born = 0; this.landed = false; this.hop = 0;
  }
  set(sp) { this.sp = sp; this.move = this.move || sp.move; this.tmp = null; }
  get size() { return max(this.sp.bw, this.sp.bh) * this.sp.k; }
  depth(H) { return cl(1 + (this.y - this.y0) / H * .9, .45, 1.9); }

  evolve(sp) {                                // Claude's version: same place, same size
    const old = this.sp, k = old.bh * old.k / sp.bh, kw = old.bw * old.k / sp.bw;
    sp.k = (k + kw) / 2; this.move = null; this.set(sp); this.dir = this.turn = this.face = sp.facing; this.born = .56; this.landed = false; this.snd.pop();
    this.dust.burst(this.x, this.y - this.size * .4, this.size * .55, [this.pal.main, this.pal.pop, this.pal.second, '#fff'], 34);
  }
  hit(x, y, H) { const s = this.depth(H) * this.sp.k; return abs(x - this.x) < this.sp.bw * s * .6 && y < this.y + 20 && y > this.y - this.z - this.sp.bh * s * 1.1; }
  poke() { this.sqv = -9; this.joy = .7; this.snd.hop(); this.dust.burst(this.x, this.y - this.size * .5, this.size * .4, [this.pal.pop, this.pal.main, '#fff'], 14); }

  update(dt, zone, H) {
    { const m = min(zone.w / 2, max(0, this.sp.bw * this.sp.k * .5 - zone.w * .25)); zone = { ...zone, x: zone.x + m, w: zone.w - 2 * m }; }   // keep large drawings inside the frame
    this.t += dt; this.born += dt;
    const u = this.size, D = this.depth(H);
    if (this.joy > 0) this.joy -= dt;
    // spring: squash and stretch
    this.sqv += (-this.sq * 190 - this.sqv * 11) * dt; this.sq += this.sqv * dt;
    if (!this.landed) {
      const b = this.born - .55;
      this.z = b < 0 ? 0 : u * .34 * (b < .75 ? back(cl(b / .45)) + sin(b * 9) * .03 : 1 - cl((b - .75) / .16) ** 2);
      if (b > .91) { this.landed = true; this.z = 0; this.sqv = -11; this.snd.land(); this.dust.ring(this.x, this.y, u * .8); this.wait = .45; this.goal = { x: max(zone.x, min(zone.x + zone.w, this.x + zone.w * .5 * this.dir)), y: this.y, first: true }; }
      return;
    }
    if (!this.goal && (this.wait -= dt) < 0) this.goal = { x: zone.x + random() * zone.w, y: zone.y + random() * zone.h };
    if (this.wait > 0 && this.goal?.first) { this.wait -= dt; if (this.wait > 0) return this.idle(dt, u); this.snd.go(this.move); }
    const G = this.goal, m = this.move; let dx = 0, dy = 0, d = 0;
    if (G) { dx = G.x - this.x; dy = G.y - this.y; d = hypot(dx, dy * 1.6); if (d < u * .06) { this.goal = null; this.wait = 1 + random() * 2.2; if (m === 'drive') this.sqv = -3; } }
    if (G && abs(dx) > u * .08) this.dir = dx > 0 ? 1 : -1;
    const want = G ? min({ drive: 2.6, hop: 1.5, fly: 1.7, swim: 1.35, walk: .85 }[m] * u * D, d * 3.2) : 0;
    this.v = lerp(this.v || 0, want, 1 - Math.exp(-dt * (want > (this.v || 0) ? 2.6 : 7)));
    let go = m === 'hop' ? (this.z > 0 || this.hop > 0 ? 1.4 : 0) : 1;
    if (d > 1) { const s = min(1, this.v * go * dt / d); this.x += dx * s; this.y += dy * s; this.dist += this.v * go * dt / D; }
    this.vx = this.v * this.dir;
    if (m === 'drive') {
      this.z = 0; const f = this.v / (u * D);
      this.lean = lerp(this.lean, -(want - this.v) / (u * D) * .05, .15) ;
      this.bounce = sin(this.t * 21) * .009 * min(1, f) + sin(this.t * 13 + 1) * .008 * min(1, f);
      if (f > .7 && random() < dt * 16) this.dust.add({ x: this.x - this.dir * u * .42 * D, y: this.y - u * .03, vx: -this.vx * .25, vy: -u * .2, r: u * .045 * D, life: .55 });
      if (f > 1.3 && random() < dt * 9) this.dust.add({ kind: 'line', x: this.x - this.dir * u * .62 * D, y: this.y - u * D * (.2 + random() * .45), vx: this.vx * .2, len: this.dir * u * .3, r: u * .013, life: .3 });
      this.snd.engine(f);
    } else if (m === 'hop') {
      if (this.z <= 0 && this.goal) { if (this.hop <= 0) { this.hop = .16; this.sqv = -5; } else if ((this.hop -= dt) <= 0) { this.vz = u * 2.7 * D; this.z = .01; this.sqv = 6; this.snd.hop(); } }
      if (this.z > 0) { this.vz -= u * 9.5 * D * dt; this.z += this.vz * dt; this.lean = -this.vz / u * .05; if (this.z <= 0) { this.z = 0; this.lean = 0; this.sqv = -7; this.dust.ring(this.x, this.y, u * .45 * D, 7); } }
    } else if (m === 'fly') { this.z = lerp(this.z, u * (.55 + .07 * sin(this.t * 2.6)), dt * 3); this.lean = lerp(this.lean, -this.v / u * .1 + sin(this.t * 1.7) * .04, dt * 4); }
    else if (m === 'swim') { this.z = lerp(this.z, u * (.24 + .05 * sin(this.t * 2)), dt * 3); this.lean = lerp(this.lean, sin(this.t * 1.6) * .06, dt * 4); if (random() < dt * 2.2) this.dust.add({ x: this.x + this.dir * u * .45 * D, y: this.y - this.z - u * .3 * D, vy: -u * .5, r: u * .03, life: 1 }); }
    else { const f = cl(this.v / (u * D) * 1.6), ph = this.dist / u * 11; this.lean = sin(ph) * .11 * f; this.z = abs(cos(ph)) * u * .05 * f; }
    this.idle(dt, u);
  }
  idle() { this.breathe = sin(this.t * 3.1) * .014 * (this.v > 5 ? .3 : 1); }
  flip() { this.face *= -1; this.dir *= -1; this.turn = this.dir; this.goal = null; this.wait = 1.2; }

  shadow(g, H) {
    const s = this.depth(H) * this.sp.k, w = this.sp.bw * s * .56, k = 1 - cl(this.z / this.size * .7, 0, .55), a = cl((this.born - .5) * 4);
    if (!a) return;
    g.save(); g.translate(this.x, this.y - w * .02); g.scale(w * (1.25 - k * .15), w * .2);
    const q = g.createRadialGradient(0, 0, .1, 0, 0, 1); q.addColorStop(0, `rgba(20,12,8,${.5 * k * a})`); q.addColorStop(.55, `rgba(20,12,8,${.3 * k * a})`); q.addColorStop(1, 'rgba(20,12,8,0)');
    g.fillStyle = q; g.beginPath(); g.arc(0, 0, 1, 0, 7); g.fill(); g.restore();
  }

  draw(g, H) {
    const sp = this.sp, D = this.depth(H), b = this.born - .5; if (b < 0) return;
    const pop = b < .4 ? back(cl(b / .32)) * .25 + .75 : 1, s = sp.k * D * pop;
    this.turn = lerp(this.turn ?? this.dir, this.dir, .16);
    const sx = (abs(this.turn) < .12 ? .12 * (this.turn < 0 ? -1 : 1) : this.turn) * this.face, st = cl(this.sq * .12, -.32, .32) + (this.breathe || 0);
    g.save(); g.translate(this.x, this.y - this.z);
    if (this.joy > 0) { const j = 1 - this.joy / .7; g.translate(0, -sin(j * PI) * this.size * .3); g.translate(0, -sp.bh * s / 2); g.rotate(j * PI * 2 * this.dir); g.translate(0, sp.bh * s / 2); }
    g.scale(sx * s * (1 - st * .8), s * (1 + st)); g.rotate(this.lean * this.face);
    if (b < .3) { g.beginPath(); g.arc(0, -sp.bh / 2, hypot(sp.bw, sp.bh) * cl(b / .26), 0, 7); g.clip(); }
    g.translate(-sp.cx, -sp.ground);
    if (this.move === 'swim') this.wave(g); else this.parts(g);
    g.restore();
  }
  parts(g) {
    const sp = this.sp, amp = cl((this.v || 0) / this.size, .25, 1.4);
    sp.parts.forEach((p, i) => {
      g.save(); const ph = this.t * 9 + i * .7;
      if (p.wheel) {
        g.translate(p.x, p.y); g.save(); g.rotate(this.dist / (p.r * sp.k) * this.face); g.drawImage(p.img, -p.img.width / 2, -p.img.height / 2); g.restore();
        if (p.gloss) { g.strokeStyle = 'rgba(255,255,255,.5)'; g.lineWidth = p.r * .06; g.lineCap = 'round'; g.beginPath(); g.arc(0, 0, p.r * .82, -2.5, -1.7); g.stroke(); }
      } else {
        g.translate(p.px, p.py + (sp.wheeled !== false && this.move === 'drive' && p.motion !== 'spin' ? (this.bounce || 0) * sp.bh : 0));
        if (p.motion === 'spin') g.rotate(this.move === 'drive' && p.rad ? this.dist / (p.rad * sp.k) * this.face : this.t * 7);
        else if (p.motion === 'swing') g.rotate(sin(ph * (this.move === 'walk' ? .9 : .6)) * .28 * amp);
        else if (p.motion === 'flap') g.scale(1, .25 + .75 * abs(cos(this.t * (this.move === 'fly' ? 11 : 3))));
        else if (p.motion === 'blink') g.scale(1, (this.t + i * .02) % 3.4 < .13 ? .1 : 1);
        else if (p.motion === 'bob') g.translate(0, sin(this.t * 4 + i) * sp.bh * .012);
        g.drawImage(p.img, -p.px, -p.py, sp.w, sp.h);
      }
      g.restore();
    });
  }
  wave(g) {
    const sp = this.sp, c = this.tmp ||= cv(sp.w, sp.h), q = c.getContext('2d'); q.clearRect(0, 0, c.width, c.height); this.parts(q);
    const n = 40, sw = c.width / n, face = this.face; for (let i = 0; i < n; i++) {
      const u = (i + .5) / n, tail = face > 0 ? 1 - u : u, dy = sin(this.t * 8 + tail * 4.5) * sp.bh * .085 * tail ** 1.4 * 1.6;
      g.drawImage(c, i * sw, 0, sw + 1, c.height, i * sw, dy, sw + 1.2, c.height);
    }
  }
}
