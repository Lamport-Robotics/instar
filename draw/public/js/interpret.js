// Shows the drawing to Claude and gets back an SVG character split into moving parts.
import { cv, trace, bounds } from './toon.js';
import { prompt } from './prompt.js';
const MOVES = ['drive', 'hop', 'fly', 'swim', 'walk'], MOT = ['none', 'spin', 'flap', 'swing', 'blink', 'bob'];

export function sketch(strokes, inkW) {
  const B = bounds(strokes), p = Math.max(B.w, B.h) * .14 + inkW * 2, k = 900 / (Math.max(B.w, B.h) + p * 2), c = cv((B.w + p * 2) * k, (B.h + p * 2) * k), g = c.getContext('2d');
  g.fillStyle = '#fff'; g.fillRect(0, 0, c.width, c.height); g.scale(k, k); g.translate(p - B.x, p - B.y); g.lineCap = g.lineJoin = 'round'; g.lineWidth = inkW; g.strokeStyle = '#000';
  for (const s of strokes) { trace(g, s); g.stroke(); }
  return c;
}

// ask: one of the two ways to reach Claude below. onName runs as soon as Claude knows what the drawing is.
export async function interpret(ask, strokes, inkW, hint, signal, onName) {
  const c = sketch(strokes, inkW), blob = await new Promise(r => c.toBlob(r, 'image/png'));
  const J = await ask({ blob, w: c.width, h: c.height, hint, signal, onName });
  const sp = await build(J, c.width, c.height); sp.id = J.id; return sp;
}
// On claude.ai: the viewer's own Claude
export const viaPage = sample => ({ blob, w, h, hint, signal }) => sample.json(prompt(w, h, hint), { images: [blob], signal, effort: 'low', cache: false });
// Anywhere else: server.mjs, which holds the API key. One JSON object per line: the head, then each part as it is written.
export async function viaServer({ blob, w, h, hint, signal, onName }) {
  const r = await fetch('api/draw?' + new URLSearchParams({ w, h, hint: hint || '' }), { method: 'POST', body: blob, headers: { 'Content-Type': 'image/png' }, signal });
  if (!r.ok) throw { code: r.status === 429 ? 'rate_limited' : r.status === 503 ? 'not_granted' : 'failed' };
  const J = { parts: [] }, rd = r.body.pipeThrough(new TextDecoderStream()).getReader(); let s = '', done = false;
  for (;;) {
    const x = await rd.read(); if (x.done) break; s += x.value;
    for (let i; (i = s.indexOf('\n')) >= 0; s = s.slice(i + 1)) { const o = JSON.parse(s.slice(0, i)); if (o.error) throw { code: o.error }; if (o.done) { done = true; J.id = o.id; } else if (o.part) J.parts.push(o.part); else { Object.assign(J, o, { parts: J.parts }); onName?.(String(o.name).slice(0, 40)); } }
  }
  if (!done) throw { code: 'failed' }; return J;
}

// Sends the lines of a drawing Claude has named to the sketchbook. a: the actor it became. Resolves to { kept, n } or null.
export async function keep(id, a) {
  const r1 = v => Math.round(v * 10) / 10, strokes = a.src.map(s => s.map(p => p.t == null ? [r1(p.x), r1(p.y)] : [r1(p.x), r1(p.y), Math.round(p.t)]));
  const r = await fetch('api/keep?' + new URLSearchParams({ id }), { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ tool: a.tool, ink: r1(a.ink), replaces: a.kept, strokes }) });
  return r.ok ? r.json() : null;
}

export async function build(J, W, H) {
  const parts = [], k = 760 / Math.max(W, H), w = W * k, h = H * k, num = (v, d) => Number.isFinite(+v) ? +v : d;
  for (const p of (Array.isArray(J?.parts) ? J.parts : []).slice(0, 14)) {
    // The SVG is only ever drawn through <img>: no scripts run, no outside files load.
    const s = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" width="${w}" height="${h}">${String(p.svg || '').replace(/<foreignObject[\s\S]*?<\/foreignObject>/gi, '')}</svg>`;
    const im = new Image(); im.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(s);
    try { await im.decode(); } catch { continue; }
    const c = cv(w, h); c.getContext('2d').drawImage(im, 0, 0, w, h);
    parts.push({ img: c, motion: MOT.includes(p.motion) ? p.motion : 'none', px: num(p.px, W / 2) * k, py: num(p.py, H / 2) * k });
  }
  if (!parts.length) throw { code: 'invalid_json' };
  const all = cv(w, h), g = all.getContext('2d', { willReadFrequently: true }); for (const p of parts) { if (p.motion === 'spin') p.rad = radius(p); g.drawImage(p.img, 0, 0); }
  const b = box(all); if (!b || b.w < 20) throw { code: 'invalid_json' };
  return { w: Math.ceil(w), h: Math.ceil(h), k: 1, ox: 0, oy: 0, parts, ground: b.y + b.h, cx: b.x + b.w / 2, top: b.y, bw: b.w, bh: b.h, move: MOVES.includes(J.move) ? J.move : 'hop', facing: J.facing === 'left' ? -1 : 1, name: String(J.name || '').slice(0, 40) };
}
function box(c) {
  const w = c.width, h = c.height, d = c.getContext('2d', { willReadFrequently: true }).getImageData(0, 0, w, h).data; let x0 = w, y0 = h, x1 = 0, y1 = 0;
  for (let y = 0; y < h; y += 2) for (let x = 0; x < w; x += 2) if (d[(y * w + x) * 4 + 3] > 60) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
  return x1 > x0 ? { x: x0, y: y0, w: x1 - x0, h: y1 - y0 } : null;
}
function radius(p) { const b = box(p.img); return b ? Math.max(8, Math.max(b.x + b.w - p.px, p.px - b.x, b.y + b.h - p.py)) : 40; }
