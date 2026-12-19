// The pixel field behind every page: a broken band of cells under the tape,
// a few strays, and the trail the cursor leaves. A second canvas wipes between pages.

const HOT = '255,90,31';
const still = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

export function hash(a, b, c = 0) {
  let h = (Math.imul(a, 374761393) + Math.imul(b, 668265263) + Math.imul(c, 1274126177)) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  h ^= h >>> 16;
  return (h >>> 0) / 4294967296;
}

function fit(canvas) {
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  const w = window.innerWidth;
  const h = window.innerHeight;
  canvas.width = Math.round(w * dpr);
  canvas.height = Math.round(h * dpr);
  const ctx = canvas.getContext('2d');
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  return { ctx, w, h };
}

export function createField(canvas) {
  let ctx, w, h, s, cols, top;
  let depth = 9; // how many rows deep the band is on this page
  let seed = 1;
  let born = performance.now();
  const heat = new Map();
  let last = '';

  function size() {
    ({ ctx, w, h } = fit(canvas));
    s = w < 700 ? 16 : w < 1300 ? 20 : 22;
    cols = Math.ceil(w / s);
    top = parseInt(getComputedStyle(document.documentElement).getPropertyValue('--top'), 10) || 30;
  }

  // 0: nothing, 1 and 2: the two greys of the band
  function tone(c, r) {
    if (r < 0) return 0;
    if (r >= depth) return hash(c, r, seed + 11) < 0.006 && r < depth + 26 ? 1 : 0;
    const edge = depth - r; // 1 on the last row
    const keep = edge > 3 ? 1 : [0.1, 0.34, 0.66][edge - 1];
    if (hash(c, r, seed + 5) > keep) return 0;
    const hole = hash(c, r, seed + 1) < 0.13 || hash(c >> 1, r, seed + 2) < 0.09 || hash(c, r >> 1, seed + 3) < 0.05;
    if (hole) return 0;
    return hash(c, r, seed + 4) < 0.2 ? 2 : 1;
  }

  function frame(now) {
    const scroll = window.scrollY;
    ctx.clearRect(0, 0, w, h);
    const gone = Math.min(1, scroll / (h * 0.75));
    const r0 = Math.max(0, Math.floor((scroll - top) / s));
    const r1 = Math.min(depth + 26, Math.ceil((scroll + h - top) / s));
    for (let r = r0; r <= r1; r++) {
      const y = Math.round(top + r * s - scroll);
      for (let c = 0; c < cols; c++) {
        const t = tone(c, r);
        if (!t) continue;
        if (hash(c, r, seed + 6) < gone * 1.2 - 0.1) continue;
        const age = still ? 1 : (now - born - hash(c, r, seed + 7) * 900 - r * 26) / 220;
        if (age <= 0) continue;
        ctx.globalAlpha = Math.min(1, age);
        ctx.fillStyle = t === 2 ? '#1c1c1c' : '#151515';
        ctx.fillRect(c * s, y, s, s);
      }
    }
    // strays that come and go, fixed to the window
    if (!still) {
      for (let i = 0; i < 12; i++) {
        const a = Math.sin(now / 1700 + i * 2.4) ** 8;
        if (a < 0.02) continue;
        ctx.globalAlpha = a * 0.9;
        ctx.fillStyle = '#171717';
        ctx.fillRect(Math.floor(hash(i, 3, seed) * cols) * s, top + Math.floor(hash(i, 9, seed) * ((h - top) / s)) * s, s, s);
      }
    }
    // the trail
    for (const [key, t] of heat) {
      const a = 1 - (now - t) / 620;
      if (a <= 0) {
        heat.delete(key);
        continue;
      }
      const [c, r] = key.split(',').map(Number);
      ctx.globalAlpha = a * a;
      ctx.fillStyle = `rgb(${HOT})`;
      ctx.fillRect(c * s + 1, Math.round(top + r * s - scroll) + 1, s - 2, s - 2);
    }
    ctx.globalAlpha = 1;
    requestAnimationFrame(frame);
  }

  window.addEventListener('pointermove', (ev) => {
    if (ev.pointerType === 'touch' || still) return;
    const key = `${Math.floor(ev.clientX / s)},${Math.floor((ev.clientY - top + window.scrollY) / s)}`;
    if (key === last) return;
    last = key;
    heat.set(key, performance.now());
  });
  window.addEventListener('resize', size);
  size();
  requestAnimationFrame(frame);

  return {
    // a new page: its own band, drawn in again
    page(rows, n) {
      depth = rows;
      seed = n;
      born = performance.now();
    },
  };
}

export function createWipe(canvas) {
  let ctx, w, h, s, cols, rows;
  let busy = false;

  function size() {
    ({ ctx, w, h } = fit(canvas));
    s = w < 700 ? 40 : 56;
    cols = Math.ceil(w / s);
    rows = Math.ceil(h / s);
  }
  window.addEventListener('resize', size);
  size();

  // 0..1 in, then 1..2 out. A cell is covered between the moment the front
  // reaches it going in and the moment it reaches it going out.
  function paint(p, n) {
    ctx.clearRect(0, 0, w, h);
    for (let r = 0; r < rows; r++) {
      for (let c = 0; c < cols; c++) {
        const at = hash(c, r, n) * 0.55 + (c / cols) * 0.3 + (r / rows) * 0.15;
        const d = p <= 1 ? p * 1.12 - at : at - (p - 1) * 1.12 + 0.12;
        if (d <= 0) continue;
        const fresh = d < 0.07;
        ctx.fillStyle = fresh ? (hash(c, r, n + 1) < 0.1 ? `rgb(${HOT})` : '#1e1e1e') : '#0a0a0a';
        ctx.fillRect(c * s, r * s, s, s);
      }
    }
  }

  return {
    run(swap) {
      if (busy) return;
      if (still) return swap();
      busy = true;
      canvas.style.pointerEvents = 'auto';
      const n = (Math.random() * 1000) | 0;
      const t0 = performance.now();
      let swapped = false;
      const step = (now) => {
        const t = (now - t0) / 380;
        if (t >= 1 && !swapped) {
          swapped = true;
          paint(1, n);
          swap();
        }
        if (t >= 2.15) {
          ctx.clearRect(0, 0, w, h);
          canvas.style.pointerEvents = 'none';
          busy = false;
          return;
        }
        paint(Math.min(2, t < 1 ? t : 1 + Math.max(0, t - 1.15)), n);
        requestAnimationFrame(step);
      };
      requestAnimationFrame(step);
    },
  };
}
