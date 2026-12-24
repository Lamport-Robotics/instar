// The body Instar wants, drawn as cells from the same list of parts it keeps,
// flat on, at the scale the list gives. A part it only plans is dim,
// a part it owns is white, and whatever is pointed at is lit.
import { hash } from './field.js';

const HOT = [255, 90, 31];
const still = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

function inside(p, x, y) {
  const dx = x - p.pos[0];
  const dy = y - p.pos[1];
  const s = p.size;
  if (p.shape === 'sphere') return dx * dx + dy * dy <= s[0] * s[0];
  if (p.shape === 'cyl') {
    // lying across the view it is seen end on, standing it is seen from the side
    if (Math.abs(p.rot[0]) > 0.5) return dx * dx + dy * dy <= s[0] * s[0];
    return Math.abs(dx) <= s[0] && Math.abs(dy) <= s[1] / 2;
  }
  const a = -p.rot[2];
  const lx = dx * Math.cos(a) - dy * Math.sin(a);
  const ly = dx * Math.sin(a) + dy * Math.cos(a);
  return Math.abs(lx) <= s[0] / 2 && Math.abs(ly) <= s[1] / 2;
}

export function rasterise(spec, unit = 0.0125) {
  const parts = spec.parts;
  if (!parts.length) return { cols: 25, rows: 25, cells: new Int16Array(625).fill(-1), edge: new Uint8Array(625), joints: [], parts };
  let x0 = Infinity;
  let x1 = -Infinity;
  let y1 = 0;
  for (const p of parts) {
    const reach = p.shape === 'box' ? Math.hypot(p.size[0], p.size[1]) / 2 : Math.max(p.size[0], (p.size[1] || 0) / 2);
    x0 = Math.min(x0, p.pos[0] - reach);
    x1 = Math.max(x1, p.pos[0] + reach);
    y1 = Math.max(y1, p.pos[1] + reach);
  }
  const rows = Math.ceil(y1 / unit) + 1;
  // start on a whole cell, so a body that is the same on both sides is drawn the same on both sides
  x0 = Math.floor(x0 / unit) * unit - unit;
  x1 = Math.ceil(x1 / unit) * unit;
  const cols = Math.round((x1 - x0) / unit) + 1;
  const near = parts.map((_, i) => i).sort((a, b) => parts[a].pos[2] - parts[b].pos[2]);
  const cells = new Int16Array(cols * rows).fill(-1);
  for (let r = 0; r < rows; r++) {
    for (let c = 0; c < cols; c++) {
      const x = x0 + (c + 0.5) * unit;
      const y = (rows - r - 0.5) * unit;
      for (const i of near) if (inside(parts[i], x, y)) cells[r * cols + c] = i;
    }
  }
  const edge = new Uint8Array(cols * rows);
  for (let r = 0; r < rows; r++) {
    for (let c = 0; c < cols; c++) {
      const i = r * cols + c;
      const v = cells[i];
      if (v < 0) continue;
      const other = (cc, rr) => cc < 0 || rr < 0 || cc >= cols || rr >= rows || cells[rr * cols + cc] !== v;
      if (other(c - 1, r) || other(c + 1, r) || other(c, r - 1) || other(c, r + 1)) edge[i] = 1;
    }
  }
  const joints = (spec.joints || []).map((j) => [Math.round((j.pos[0] - x0) / unit - 0.5), Math.round(rows - j.pos[1] / unit - 0.5)]);
  return { cols, rows, cells, edge, joints, parts };
}

const there = (p) => p.status === 'ordered' || p.status === 'arrived' || p.status === 'owned' || p.status === 'learned'; // bought, as far as the page can say
const here = (p) => p.status === 'arrived'; // in hand
const half = (p) => p.status === 'partly';
const grey = (v) => [v, v, v];
const mix = (a, b, t) => a.map((v, i) => Math.round(v + (b[i] - v) * t));

export function figure(canvas, spec, opts = {}) {
  const map = rasterise(spec, opts.unit);
  const ctx = canvas.getContext('2d');
  const index = new Map(map.parts.map((p, i) => [p.id, i]));
  let lit = new Set();
  let focus = new Set();
  let layer = 'planned';
  let step = opts.step ?? null; // null: what is true now. 0..3: an instar, told ahead
  if (!spec.parts.length && (step === null || step === 0)) step = 0; // nothing designed yet: the one cell
  let born = null;
  let px = 6;
  let ox = 0;
  let oy = 0;
  let w = 0;
  let h = 0;
  let seen = false;
  let raf = 0;

  function size() {
    const box = canvas.getBoundingClientRect();
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    w = box.width;
    h = box.height;
    canvas.width = Math.round(w * dpr);
    canvas.height = Math.round(h * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    px = Math.max(2, Math.floor(Math.min(w / map.cols, (h - 6) / (map.rows + 2))));
    ox = Math.round((w - map.cols * px) / 2);
    oy = Math.round((h - (map.rows + 2) * px) / 2);
  }

  const has = (p) => {
    if (step === null) return there(p);
    if (step < 2) return false;
    return step === 3 || p.group === spec.first;
  };

  function draw(now) {
    raf = 0;
    ctx.clearRect(0, 0, w, h);
    const gap = px >= 7 ? 2 : 1;
    const beat = 0.5 + 0.5 * Math.sin(now / 420);
    const age = born === null ? -1 : now - born;
    let moving = false;

    // the ground it stands on
    for (let c = 0; c < map.cols; c += 2) {
      const a = still ? 1 : Math.min(1, (age - c * 6) / 200);
      if (a <= 0) continue;
      ctx.fillStyle = `rgba(255,255,255,${0.11 * a})`;
      ctx.fillRect(ox + c * px, oy + (map.rows + 1) * px, px - gap, px - gap);
    }

    if (step === 0) {
      // no body yet: one cell, waiting
      if (age > 0) {
        ctx.fillStyle = `rgba(${HOT},${0.35 + 0.65 * beat})`;
        ctx.fillRect(ox + Math.floor(map.cols / 2) * px, oy + (map.rows - 1) * px, px - gap, px - gap);
      }
      moving = true;
    } else {
      for (let r = 0; r < map.rows; r++) {
        for (let c = 0; c < map.cols; c++) {
          const i = r * map.cols + c;
          const v = map.cells[i];
          if (v < 0) continue;
          const a = still ? 1 : (age - hash(c, r, 3) * 420 - (map.rows - r) * 11) / 180;
          if (a <= 0) {
            moving = true;
            continue;
          }
          if (a < 1) moving = true;
          const p = map.parts[v];
          const e = map.edge[i];
          let col;
          if (lit.has(p.id)) col = e ? HOT : mix(grey(20), HOT, 0.62);
          else if (step === null && here(p)) col = e ? grey(255) : grey(238);
          else if (has(p)) col = e ? grey(245) : grey(176);
          else if (step === null && half(p)) col = e ? grey(178) : grey(96);
          else if (step === null && layer === 'ordered') col = e ? grey(40) : grey(22);
          else col = e ? grey(118) : grey(40);
          if (!lit.size && step === null && focus.has(p.id) && e) {
            col = mix(col, HOT, 0.25 + 0.75 * beat);
            moving = true;
          }
          ctx.globalAlpha = Math.min(1, a);
          ctx.fillStyle = `rgb(${col})`;
          ctx.fillRect(ox + c * px, oy + r * px, px - gap, px - gap);
        }
      }
      ctx.globalAlpha = 1;
      // where it bends, once the body has been learned
      if (step === 3 || (step === null && layer === 'learned')) {
        moving = true;
        ctx.fillStyle = `rgba(${HOT},${0.45 + 0.55 * beat})`;
        for (const [c, r] of map.joints) {
          for (const [dc, dr] of [[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1]]) {
            ctx.fillRect(ox + (c + dc) * px, oy + (r + dr) * px, px - gap, px - gap);
          }
        }
      }
    }
    if (moving && seen && !still) raf = requestAnimationFrame(draw);
  }

  const kick = () => {
    if (!raf) raf = requestAnimationFrame(draw);
  };

  const io = new IntersectionObserver(([e]) => {
    seen = e.isIntersecting;
    if (seen && born === null) born = performance.now() + (opts.delay || 0);
    if (seen) kick();
  }, { threshold: 0.15 });
  io.observe(canvas);
  const ro = new ResizeObserver(() => {
    size();
    kick();
  });
  ro.observe(canvas);
  size();

  if (opts.onHover) {
    canvas.addEventListener('pointermove', (ev) => {
      const box = canvas.getBoundingClientRect();
      const c = Math.floor((ev.clientX - box.left - ox) / px);
      const r = Math.floor((ev.clientY - box.top - oy) / px);
      const v = c >= 0 && r >= 0 && c < map.cols && r < map.rows ? map.cells[r * map.cols + c] : -1;
      opts.onHover(v < 0 ? null : map.parts[v].id);
    });
    canvas.addEventListener('pointerleave', () => opts.onHover(null));
  }

  return {
    light(ids) {
      lit = new Set([].concat(ids || []).filter((id) => index.has(id)));
      kick();
    },
    attend(ids) {
      focus = new Set(ids || []);
      kick();
    },
    layer(name) {
      layer = name;
      kick();
    },
    stop() {
      io.disconnect();
      ro.disconnect();
      cancelAnimationFrame(raf);
    },
  };
}
