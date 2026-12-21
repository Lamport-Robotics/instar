// The body as drawn, standing on the first screen. Its head turns to whoever is looking and its
// lenses light while it thinks. Every frame is a render of the drawing: one picture of the body,
// one of the head for each angle, and one of the light alone for each angle. Nothing is drawn here.
const still = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
const SWING = 50; // degrees to either side the pointer can ask for
const SPEED = 180; // degrees a second. The neck servo it chose turns 270 with nothing on it.
const EASE = 0.2; // seconds to settle
const AWAY = -34; // where it is looking before it notices anyone

let info = null;
let base = null;
let heads = [];
let glows = [];
let started = false;

let canvas = null;
let ctx = null;
let seen = null; // watches whether the canvas is on screen
let onscreen = true;
let raf = 0;
let last = 0;

let at = AWAY; // degrees from facing the camera, as shown
let vel = 0;
let awake = false;
let px = null; // the pointer, and when it last moved
let moved = -1e9;
let glance = 0; // an idle look to one side, and when it ends or the next one starts
let until = 0;
let thinks = false;
let lit = 0;
let drawn = '';

const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const picture = (src) =>
  new Promise((done) => {
    const im = new Image();
    im.decoding = 'async';
    im.onload = () => done(im);
    im.onerror = () => done(null);
    im.src = src;
  });

async function start() {
  if (started) return;
  started = true;
  try {
    info = await (await fetch('/alive/alive.json')).json();
  } catch {
    return;
  }
  const size = window.innerWidth >= 760 && window.innerHeight * (window.devicePixelRatio || 1) >= 1100 ? '2x' : '1x';
  info.k = size === '2x' ? 1 : 0.5;
  const from = (name) => `/alive/${size}/${name}.webp`;
  const nn = (i) => String(i).padStart(2, '0');
  base = await picture(from('base'));
  fit();
  // from the front outwards, so the angles it reaches first are there first
  const order = Array.from({ length: info.frames }, (_, i) => i).sort((a, b) => Math.abs(a - info.front) - Math.abs(b - info.front));
  for (const set of [[heads, 'h'], [glows, 'g']]) {
    await Promise.all(order.map(async (i) => {
      set[0][i] = await picture(from(set[1] + nn(i)));
      drawn = '';
    }));
  }
}

// the picture nearest an angle that has arrived
function near(set, i) {
  for (let d = 0; d < info.frames; d++) {
    if (set[i - d]) return i - d;
    if (set[i + d]) return i + d;
  }
  return -1;
}

function fit() {
  if (!canvas || !info) return;
  canvas.width = info.w * info.k;
  canvas.height = info.h * info.k;
  drawn = '';
}

function draw(level) {
  if (!ctx || !base) return;
  const f = clamp(info.front + at / info.step, 0, info.frames - 1);
  const a = Math.floor(f);
  const t = f - a;
  const key = `${f.toFixed(2)}|${level.toFixed(2)}`;
  if (key === drawn) return;
  drawn = key;
  const k = info.k;
  const { x, y } = info.cut;
  ctx.globalAlpha = 1;
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  ctx.drawImage(base, 0, 0);
  const lay = (set, i, alpha) => {
    const n = near(set, i);
    if (n < 0 || alpha < 0.01) return;
    ctx.globalAlpha = alpha;
    ctx.drawImage(set[n], x * k, y * k);
  };
  lay(heads, a, 1);
  if (t > 0.02) lay(heads, a + 1, t);
  if (level > 0.01) {
    lay(glows, a, level * (t > 0.5 ? 2 - 2 * t : 1));
    if (t > 0.02) lay(glows, a + 1, level * (t < 0.5 ? 2 * t : 1));
  }
}

// where the pointer is, as an angle for the head
function toward() {
  const r = canvas.getBoundingClientRect();
  const head = r.left + (info.head.x / info.w) * r.width;
  return clamp((px - head) / Math.max(300, window.innerWidth * 0.4), -1, 1) * SWING;
}

function tick(now) {
  raf = 0;
  if (!canvas || !onscreen || document.hidden) return;
  raf = requestAnimationFrame(tick);
  if (!info || !base) return;
  const dt = Math.min(0.05, (now - last) / 1000) || 0.016;
  last = now;

  let aim = 0;
  if (!awake) aim = AWAY;
  else if (px !== null && now - moved < 5000) aim = toward();
  else if (!still) {
    // nobody is moving: it faces the visitor, and now and then looks to one side
    if (now > until) {
      glance = glance ? 0 : (Math.random() < 0.5 ? -1 : 1) * (12 + Math.random() * 20);
      until = now + (glance ? 1400 + Math.random() * 900 : 5000 + Math.random() * 6000);
    }
    aim = glance;
  }
  aim = Math.round(aim / info.step) * info.step; // rest on a rendered angle, not between two

  // settle on the aim without overshoot, no faster than the neck can turn
  const w = 2 / EASE;
  const e = 1 / (1 + w * dt + 0.48 * w * w * dt * dt + 0.235 * w * w * w * dt * dt * dt);
  const change = clamp(at - aim, -SPEED * EASE, SPEED * EASE);
  const temp = (vel + w * change) * dt;
  vel = (vel - w * temp) * e;
  at = at - change + (change + temp) * e;
  if (Math.abs(at - aim) < 0.02 && Math.abs(vel) < 0.5) {
    at = aim;
    vel = 0;
  }

  lit += ((thinks ? 1 : 0) - lit) * (1 - Math.exp(-dt / 0.5));
  if (lit < 0.004 && !thinks) lit = 0;
  draw(lit * (still ? 1 : 0.8 + 0.2 * Math.sin((now / 1000) * ((2 * Math.PI) / 2.8))));
}

function run() {
  if (!raf && canvas) {
    last = performance.now();
    raf = requestAnimationFrame(tick);
  }
}

window.addEventListener('pointermove', (ev) => {
  px = ev.clientX;
  moved = performance.now();
}, { passive: true });
window.addEventListener('pointerdown', (ev) => {
  px = ev.clientX;
  moved = performance.now();
}, { passive: true });
document.addEventListener('visibilitychange', run);

// Put it on a canvas. It keeps where it was looking from one drawing of the page to the next.
export function alive(el, { wake = 0 } = {}) {
  canvas = el;
  ctx = el.getContext('2d');
  drawn = '';
  fit();
  start();
  if (seen) seen.disconnect();
  seen = new IntersectionObserver(([entry]) => {
    onscreen = entry.isIntersecting;
    run();
  });
  seen.observe(el);
  const timer = setTimeout(() => {
    awake = true;
    until = performance.now() + 6000;
  }, awake ? 0 : wake);
  run();
  return {
    think(on) {
      thinks = !!on;
    },
    stop() {
      clearTimeout(timer);
      seen.disconnect();
      cancelAnimationFrame(raf);
      raf = 0;
      if (canvas === el) canvas = ctx = null;
    },
  };
}
