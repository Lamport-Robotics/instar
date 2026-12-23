import { Tracker, apply, invert, ident } from './track.js';
import { makeToon, trace, bounds, PALETTES } from './toon.js';
import { Actor, Dust } from './actor.js';
import { Sound } from './sound.js';
import { Hand } from './hand.js';
import { interpret, keep, viaPage, viaServer } from './interpret.js';
import { scene, DOODLES } from './scene.js';
import { cv } from './toon.js';

const $ = id => document.getElementById(id), Q = new URLSearchParams(location.search);
const stage = $('stage'), G = stage.getContext('2d'), video = $('video');
const snd = new Sound(), dust = new Dust(), trk = new Tracker(), hand = new Hand();
const over = cv(1, 1), O = over.getContext('2d'), tiny = cv(1, 1), Y = tiny.getContext('2d', { willReadFrequently: true }), hs = cv(1, 1), HS = hs.getContext('2d', { willReadFrequently: true });
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
let W, H, u, inkW, bg, T = ident(), mode = 'home', tool = 'touch', live = false, mirror = false, facing = 'environment', stream, lastFrame = -1;
let strokes = [], cur = null, actors = [], charge = null, pal = 0, last = 0, demo = { i: 0, t: 0 }, chalk = false, sample = null, job = null, penSpeed = 0, lost = 0, prevPyr = null, slow = false;

function resize() {
  const b = stage.getBoundingClientRect(), k = Math.min(devicePixelRatio || 1, 2, 1600 / Math.max(b.width, b.height));
  const w = Math.round(b.width * k), h = Math.round(b.height * k); if (!w || !h || w === W && h === H) return;
  W = stage.width = over.width = w; H = stage.height = over.height = h; u = Math.min(W, H); inkW = Math.max(5, u * .0135);
  const s = 320 / Math.max(W, H); tiny.width = Math.round(W * s); tiny.height = Math.round(H * s);
  const m = 512 / Math.max(W, H); hs.width = Math.round(W * m); hs.height = Math.round(H * m);
  bg = null; fresh();
}
function fresh() { trk.reset(); T = ident(); hand.clear(); prevPyr = null; strokes = []; cur = null; actors = []; charge = null; demo = { i: demo.i, t: 0 }; job?.abort(); note(''); ui(); }

// ---- camera
async function openCam() {
  stream?.getTracks().forEach(t => t.stop());
  if (!navigator.mediaDevices?.getUserMedia) throw new Error('none');
  stream = await navigator.mediaDevices.getUserMedia({ audio: false, video: { facingMode: { ideal: facing }, width: { ideal: 1280 }, height: { ideal: 720 }, frameRate: { ideal: 30 } } });
  video.srcObject = stream; await video.play();
  const f = stream.getVideoTracks()[0].getSettings().facingMode; mirror = Q.has('mirror') ? Q.get('mirror') === '1' : f ? f === 'user' : !/Android|iPhone|iPad/i.test(navigator.userAgent);
  live = true; lastFrame = -1;
}
async function start(cam) {
  snd.start(); $('go').disabled = true; let why = '';
  if (cam) try { await openCam(); } catch (e) { live = false; why = e.name === 'NotAllowedError' ? window.claude ? 'The camera is blocked. In the Claude app, open this page in Safari or Chrome instead.' : 'Camera access was denied. You can draw on paper for now.' : 'No camera found on this device. You can draw on paper for now.'; }
  $('go').disabled = false; mode = 'draw'; document.body.dataset.mode = 'app'; fresh(); if (why) note(why, 9);
}
function cover(g, w, h) {
  const a = video.videoWidth, b = video.videoHeight, k = Math.max(w / a, h / b); g.save(); if (mirror) { g.translate(w, 0); g.scale(-1, 1); }
  g.drawImage(video, (w - a * k) / 2, (h - b * k) / 2, a * k, b * k); g.restore();
}

// ---- drawing
const world = (x, y) => invert(T, x, y);
function penDown(x, y) { if (!strokes.length && !cur) { trk.reset(); if (live) reanchor(); chalk = darkAt(x, y); } cur = [{ ...world(x, y), t: performance.now() }]; strokes.push(cur); ui(); }
function penMove(x, y) {
  if (!cur) return; const p = world(x, y), q = cur[cur.length - 1], d = Math.hypot(p.x - q.x, p.y - q.y); if (d < inkW * .3) return;
  cur.push({ x: q.x + (p.x - q.x) * .72, y: q.y + (p.y - q.y) * .72, t: performance.now() }); penSpeed = Math.min(1, penSpeed + d / u * 6);
  if (Math.random() < .4) dust.add({ kind: 'spark', x: p.x, y: p.y, vx: (Math.random() - .5) * u * .3, vy: -Math.random() * u * .3, g: u * .9, r: inkW * .45, life: .5 });
}
function penUp() { if (cur && cur.length < 3) cur.push({ x: cur[0].x + inkW * .4, y: cur[0].y, t: performance.now() }); cur = null; ui(); }
// When a new drawing starts, move the world origin to the current frame and leave everything on the table where it is
function reanchor() { const o = T; for (const a of actors) { const p = apply(o, a.x, a.y); a.x = p.x; a.y = p.y; a.y0 = p.y; const s = Math.hypot(o.a, o.b); a.sp.k *= s; a.goal = null; } T = ident(); dust.p = []; }
function darkAt(x, y) { if (!live) return false; const s = tiny.width / W, d = Y.getImageData(Math.max(0, x * s - 12), Math.max(0, y * s - 12), 24, 24).data; let l = 0; for (let i = 0; i < d.length; i += 4) l += d[i] * .3 + d[i + 1] * .59 + d[i + 2] * .11; return l / (d.length / 4) < 78; }

function animate() {
  const S = strokes.filter(s => s.length > 1); if (!S.length || charge) return; cur = null;
  const p = PALETTES[pal++ % PALETTES.length], B = bounds(S); if (Math.max(B.w, B.h) < inkW * 4) return note('Draw it a little bigger', 2);
  charge = { t: 0, S }; snd.charge(); navigator.vibrate?.(20);
  setTimeout(() => {
    const a = new Actor(makeToon(S, inkW, p), snd, dust, p); a.src = S; a.ink = inkW; a.tool = !live ? 'paper' : S.some(q => q.stamp) ? 'hand' : 'touch'; a.born = charge ? charge.t : .5; actors.push(a); if (actors.length > 4) actors.shift();
    charge && (charge.a = a); if (mode === 'home') a.move = DOODLES[demo.i % DOODLES.length].move; else { mode = 'play'; ui(); ask(a); }
  }, 60);
}
async function ask(a, hint) {
  if (!sample) return; job?.abort(); const ctl = job = new AbortController(); $('fix').hidden = true; note('Claude is looking at your drawing', 0, true);
  try {
    const sp = await interpret(sample, a.src, a.ink, hint, ctl.signal, n => ctl.signal.aborted || note(`Claude is redrawing your ${n}`, 0, true)); if (ctl.signal.aborted || !actors.includes(a)) return;
    a.evolve(sp); navigator.vibrate?.(30); note(sp.name ? `Claude sees: ${sp.name}` : '', 0); $('fix').hidden = false; a.name = sp.name; ui();
    // The lines go in Instar's sketchbook. A redraw after "Not right?" takes the place of the first entry.
    const k = sp.id && mode !== 'home' && await keep(sp.id, a).catch(() => null); if (k?.kept) { a.kept = sp.id; if (job === ctl && actors.includes(a)) { note(`Kept in Instar's sketchbook: ${sp.name}`, 0); $('fix').hidden = false; } }
  } catch (e) {
    if (e?.code === 'cancelled' || ctl.signal.aborted) return; if (['not_granted', 'sampling_disabled', 'not_declared', 'images_unavailable'].includes(e?.code)) sample = null;
    note(e?.code === 'rate_limited' ? 'No more redraws for now, so it stays as you drew it.' : e?.code === 'invalid_json' ? 'Claude could not make this one out, so it stays as you drew it.' : sample ? 'The redraw did not come through, so it stays as you drew it.' : '', 4); console.warn('interpret', e?.code, e?.message);
  }
}
const lead = () => actors[actors.length - 1];

// ---- touch
const pos = e => { const b = stage.getBoundingClientRect(); return [(e.clientX - b.left) / b.width * W, (e.clientY - b.top) / b.height * H]; };
let pid = null;
stage.addEventListener('pointerdown', e => {
  if (mode === 'home' || charge || pid !== null) return; const [x, y] = pos(e); snd.start(); e.preventDefault();
  if (mode === 'draw') { pid = e.pointerId; stage.setPointerCapture(pid); penDown(x, y); return; }
  const p = world(x, y), hit = [...actors].reverse().find(a => a.hit(p.x, p.y, H));
  if (hit) { hit.poke(); actors = [...actors.filter(a => a !== hit), hit]; ui(); } else if (lead()) { pid = e.pointerId; lead().goal = p; mark = { ...p, t: 0 }; }
});
stage.addEventListener('pointermove', e => { if (e.pointerId !== pid) return; if (mode === 'draw') for (const c of e.getCoalescedEvents?.().length ? e.getCoalescedEvents() : [e]) penMove(...pos(c)); else if (lead()) { lead().goal = world(...pos(e)); } });
for (const n of ['pointerup', 'pointercancel']) stage.addEventListener(n, e => { if (e.pointerId === pid) { pid = null; if (mode === 'draw') penUp(); } });
let mark = null;

// ---- loop
function frame(now) {
  requestAnimationFrame(frame); const dt = Math.min(.05, (now - last) / 1000 || .016); last = now; if (!W) return;
  const isNew = live && video.readyState > 1 && video.currentTime !== lastFrame;
  if (live && video.videoWidth) cover(G, W, H); else G.drawImage(bg ||= scene(W, H), 0, 0);
  let P = null;
  if (isNew) {
    lastFrame = video.currentTime; cover(Y, tiny.width, tiny.height); const K = W / tiny.width;
    const air = tool === 'hand' && hand.m && mode !== 'home', busy = strokes.length || actors.length, pyr = air || busy ? trk.pyramid(Y.getImageData(0, 0, tiny.width, tiny.height)) : null;
    if (air) { if (!hand.busy) cover(HS, hs.width, hs.height); hand.frame(prevPyr, pyr, hs, now); }
    prevPyr = pyr;
    if (busy) {
      const c = cur?.at(-1) || (lead() ? lead() : null) || strokes[0]?.[0], f = c && apply(T, c.x, c.y);
      const t = trk.step(pyr, f && { x: f.x / K, y: f.y / K }, air ? (x, y) => onHand(x / tiny.width, y / tiny.height) : undefined);
      T = { a: t.a, b: t.b, tx: t.tx * K, ty: t.ty * K }; lost = trk.quality < .25 ? lost + dt : 0; if (lost > .6 && mode !== 'home') { note('The table is too plain to follow. Put an object or two in view.', 2); lost = -3; }
    }
  }
  if (tool === 'hand') handDraw(dt);
  if (mode === 'home') attract(dt);
  if (charge && (charge.t += dt) > .62) { charge = null; strokes = []; ui(); if (lead()) { snd.pop(); const a = lead(); dust.burst(a.x, a.y - a.sp.bh * a.sp.k * .5, a.size * .55, [a.pal.main, a.pal.pop, a.pal.second, '#fff']); } }

  const hm = mode === 'home' ? (W > H ? .5 : .42) : .2, A = invert(T, W * hm, H * (mode === 'home' ? .74 : .56)), B = invert(T, W * (mode === 'home' ? hm + .18 : .8), H * .8), z = { x: Math.min(A.x, B.x), y: Math.min(A.y, B.y), w: Math.abs(B.x - A.x), h: Math.abs(B.y - A.y) };
  snd.engine(0); for (const a of actors) a.update(dt, z, H);
  penSpeed *= Math.exp(-dt * 9); snd.scratch(cur ? penSpeed : 0);

  const cut = tool === 'hand' && maskNow(), g = cut ? O : G; if (cut) { O.setTransform(1, 0, 0, 1, 0, 0); O.clearRect(0, 0, W, H); }
  g.setTransform(T.a, T.b, -T.b, T.a, T.tx, T.ty);
  const order = [...actors].sort((a, b) => a.y - b.y); for (const a of order) a.shadow(g, H);
  if (mark && (mark.t += dt) < .5) { g.strokeStyle = '#161514'; g.lineWidth = inkW * .6 * (1 - mark.t * 2); g.beginPath(); g.ellipse(mark.x, mark.y, u * .09 * mark.t * 2 + 4, u * .035 * mark.t * 2 + 2, 0, 0, 7); g.stroke(); }
  for (const a of order) a.draw(g, H);
  if (strokes.length) inkDraw(g);
  if (cut) { O.setTransform(1, 0, 0, 1, 0, 0); O.globalCompositeOperation = 'destination-out'; O.imageSmoothingQuality = 'high'; O.drawImage(cut, (hand.x - hand.maskX) * W, (hand.y - hand.maskY) * H, W, H); O.globalCompositeOperation = 'source-over'; G.setTransform(1, 0, 0, 1, 0, 0); G.drawImage(over, 0, 0); }
  G.setTransform(T.a, T.b, -T.b, T.a, T.tx, T.ty); dust.draw(G, dt);
  if (cur?.length) glow(cur.at(-1), 1); G.setTransform(1, 0, 0, 1, 0, 0);
  if (tool === 'hand' && hand.tip && mode !== 'home') { const k = (hand.hold || 0) / .18, x = hand.tip.x * W, y = hand.tip.y * H; if (!hand.pen && mode === 'draw') { G.strokeStyle = '#ffc21a'; G.lineWidth = u * .009; G.lineCap = 'round'; G.beginPath(); G.arc(x, y, u * .035, -1.57, -1.57 + 6.29 * Math.min(1, k)); G.stroke(); } }
  if (rec) recDraw();
}
function inkDraw(g) {
  g.lineCap = g.lineJoin = 'round'; const f = charge ? Math.min(1, charge.t / .5) : 0;
  for (const [w, c] of [[inkW * 1.75, chalk ? 'rgba(0,0,0,.35)' : 'rgba(255,255,255,.5)'], [inkW, chalk ? '#fffdf6' : '#161514']]) { g.lineWidth = w; g.strokeStyle = c; for (const s of strokes) { trace(g, s); g.stroke(); } }
  if (!f) return; const all = strokes.reduce((n, s) => n + s.length, 0); let n = all * f;
  for (const s of strokes) { if (n < 1) break; const k = Math.min(s.length, Math.ceil(n)), h = s.slice(0, k); n -= s.length; for (const [w, c] of [[2.6, 'rgba(255,190,40,.4)'], [1.5, '#ffc21a'], [.7, '#fffbe6']]) { g.lineWidth = inkW * w; g.strokeStyle = c; trace(g, h); g.stroke(); } if (k < s.length) dust.add({ kind: 'spark', x: h[k - 1].x, y: h[k - 1].y, vx: (Math.random() - .5) * u * .5, vy: -Math.random() * u * .5, g: u, r: inkW * .6, life: .5 }); }
}
function glow(p) { const r = inkW * 3.4, q = G.createRadialGradient(p.x, p.y, 0, p.x, p.y, r); q.addColorStop(0, 'rgba(255,253,230,1)'); q.addColorStop(.25, 'rgba(255,205,70,.85)'); q.addColorStop(1, 'rgba(255,150,20,0)'); G.fillStyle = q; G.beginPath(); G.arc(p.x, p.y, r, 0, 7); G.fill(); }

function handDraw(dt) {
  if (!hand.m || charge || mode === 'home') return; const t = hand.tip;
  if (mode === 'play') { if (t && hand.pen && lead()?.landed) lead().goal = world(t.x * W, Math.min(H * .95, t.y * H + u * .05)); return; }
  if (pid !== null) return;
  if (t && hand.pen && !hand.cut) { if (!cur) penDown(t.x * W, t.y * H); else penMove(t.x * W, t.y * H); cur.stamp ||= []; while (cur.stamp.length < cur.length) cur.stamp.push([performance.now(), hand.speed]); }
  else if (cur) { const s = cur; if (!hand.on) trimTail(s); if (s.length) { relax(s); penUp(); } else { strokes = strokes.filter(q => q !== s); cur = null; ui(); } }
  hand.cut = false;
  const S = strokes.filter(s => s.length > 4); if (!hand.on && S.length && hand.gone(performance.now()) > 1.6) { const B = bounds(S); if (Math.max(B.w, B.h) > u * .12) animate(); }
}
// When the hand leaves the frame: drop what came after the last confirmed position, and the fast exit before it
function trimTail(s) {
  const m = s.stamp || [], end = hand.goneAt; let n = Math.min(s.length, m.length); while (n && m[n - 1][0] > end) n--; while (n && end - m[n - 1][0] < 450 && m[n - 1][1] > .7) n--;
  let l = 0; for (let i = 1; i < n; i++) l += Math.hypot(s[i].x - s[i - 1].x, s[i].y - s[i - 1].y); s.length = l > inkW * 4 ? n : 0;
}
// Smooth the hand jitter in a finished air line, keep its ends in place
function relax(s) { for (let k = 0; k < 4; k++) { const o = s.map(p => ({ ...p })); for (let i = 1; i < s.length - 1; i++) { s[i].x = (o[i - 1].x + 2 * o[i].x + o[i + 1].x) / 4; s[i].y = (o[i - 1].y + 2 * o[i].y + o[i + 1].y) / 4; } } }
const maskC = cv(1, 1);
function maskNow() {
  if (!hand.on || !hand.maskImg) return null; const k = hand.maskImg;
  if (hand.maskNew) { hand.maskNew = false; if (maskC.width !== k.width || maskC.height !== k.height) { maskC.width = k.width; maskC.height = k.height; } maskC.getContext('2d').putImageData(new ImageData(k.data, k.width, k.height), 0, 0); } return maskC;
}
// Keep the table tracker off points that sit on the hand
function onHand(x, y) { const k = hand.maskImg; if (!hand.on || !k) return false; const X = (x - hand.x + hand.maskX) * k.width | 0, Y = (y - hand.y + hand.maskY) * k.height | 0; for (const [a, b] of [[0, 0], [5, 0], [-5, 0], [0, 5], [0, -5]]) { const u = X + a, v = Y + b; if (u >= 0 && v >= 0 && u < k.width && v < k.height && k.data[(v * k.width + u) * 4 + 3] > 60) return true; } return false; }
// The opening: a drawing that draws itself and comes alive
function attract(dt) {
  const D = DOODLES[demo.i % DOODLES.length]; demo.t += dt * (calm ? 9 : 1); const wide = W > H * 1.05, s = u * (wide ? .0056 : .0062), ox = wide ? W * .5 : W * .5 - 50 * s, oy = H * (wide ? .3 : .44);
  if (demo.t < 0) return; const all = D.s.reduce((n, q) => n + q.length, 0); let n = Math.floor(demo.t / 2.5 * all); 
  if (!actors.length && !charge) { strokes = []; cur = null; for (const q of D.s) { if (n < 2) break; const k = Math.min(q.length, n); strokes.push(q.slice(0, k).map(p => ({ x: ox + p.x * s, y: oy + p.y * s }))); if (k < q.length) cur = strokes.at(-1); n -= q.length; } if (demo.t > 2.8) { cur = null; pal = demo.i % 2 ? 1 : 0; animate(); } }
  if (demo.t > (calm ? 1e9 : 10)) { actors = []; strokes = []; demo = { i: demo.i + 1, t: -.3 }; }
}

// ---- recording
let rec = null;
const mime = ['video/mp4;codecs=avc1,mp4a.40.2', 'video/mp4', 'video/webm;codecs=vp9,opus', 'video/webm'].find(m => window.MediaRecorder?.isTypeSupported(m));
function recDraw() { const s = (performance.now() - rec.t0) / 1000; $('left').textContent = `0:${String(Math.max(0, Math.ceil(20 - s))).padStart(2, '0')}`; if (s > 20) rec.r.stop(); }
function record() {
  if (rec) return rec.r.stop(); snd.start(); const st = stage.captureStream(30); if (snd.c) { const d = snd.c.createMediaStreamDestination(); snd.out.connect(d); d.stream.getAudioTracks().forEach(t => st.addTrack(t)); }
  const r = new MediaRecorder(st, { mimeType: mime, videoBitsPerSecond: 9e6 }), parts = []; r.ondataavailable = e => e.data.size && parts.push(e.data);
  r.onstop = () => { rec = null; $('rec').classList.remove('on'); $('left').hidden = true; clip = new File([new Blob(parts, { type: mime.split(';')[0] })], `instar.${mime.includes('mp4') ? 'mp4' : 'webm'}`, { type: mime.split(';')[0] }); const v = $('clip'); URL.revokeObjectURL(v.src); v.src = URL.createObjectURL(clip); $('sheet').hidden = false; };
  rec = { r, t0: performance.now() }; r.start(500); $('rec').classList.add('on'); $('left').hidden = false;
}
let clip = null;
async function save() {
  const d = await Promise.race([window.claude?.use?.('downloads'), new Promise(r => setTimeout(r, 1500, null))]).catch(() => null);
  try { if (d) return void await d.save({ filename: clip.name, data: clip }); if (navigator.canShare?.({ files: [clip] })) return void await navigator.share({ files: [clip] }); } catch { return; }
  const a = document.createElement('a'); a.href = $('clip').src; a.download = clip.name; a.click();
}

// ---- interface
const MV = { drive: 'Drive', hop: 'Hop', fly: 'Fly', swim: 'Swim', walk: 'Walk' };
$('moves').innerHTML = Object.entries(MV).map(([k, v]) => `<button id="mv-${k}" data-m="${k}">${v}</button>`).join('');
$('moves').onclick = e => { const m = e.target.dataset.m, a = lead(); if (!m || !a) return; a.move = m; a.z = Math.max(0, a.z); a.lean = 0; a.hop = 0; if (m === 'drive' || m === 'walk') a.z = 0; a.poke(); ui(); };
// One line of text in the dock: a passing note if there is one, otherwise what to do next
let nt, said = ''; function note(s, sec = 0, busy) { clearTimeout(nt); said = s || ''; $('msg').classList.toggle('busy', !!busy); if (!s) $('fix').hidden = true; if (sec) nt = setTimeout(note, sec * 1000, ''); tell(); }
function tell() {
  const n = strokes.length, s = said || (mode === 'home' ? 'Draw something on your table with your finger. It gets up and moves.' : charge ? '' : mode === 'play' ? 'Tap it to make it jump. Drag on the table to lead it around.'
    : tool === 'hand' && hand.m ? cur ? 'Drawing. Curl your finger to lift the pen.' : n ? 'Point again for the next line, or take your hand away to finish.' : slow ? 'Tracking is slow on this device. Move slowly, or draw on the screen.' : 'Hold one finger over the table until the ring fills, then draw.'
    : n ? 'Keep going, or make it move.' : live ? 'Draw on the table with your finger.' : 'Draw anything on the paper.'); if ($('note').textContent !== s) $('note').textContent = s;
}
function ui() {
  const d = mode === 'draw', p = mode === 'play'; $('drawbar').hidden = !d; $('playbar').hidden = !p; const n = strokes.length;
  $('magic').disabled = !n || !!charge; $('undo').disabled = $('clear').disabled = !n || !!charge;
  $('touch').ariaPressed = tool === 'touch'; $('air').ariaPressed = tool === 'hand'; $('tools').hidden = !live; $('cam').hidden = !live; $('rec').hidden = !mime || mode === 'home';
  const a = lead(); for (const b of $('moves').children) b.ariaPressed = a?.move === b.dataset.m; tell();
}
$('go').onclick = () => start(true); $('nocam').onclick = () => start(false);
$('magic').onclick = () => animate(); $('undo').onclick = () => { strokes.pop(); ui(); }; $('clear').onclick = () => { strokes = []; ui(); };
$('again').onclick = () => { mode = 'draw'; note(''); ui(); };
$('turn').onclick = () => { lead()?.flip(); };
$('sweep').onclick = () => { fresh(); mode = 'draw'; ui(); };
$('snd').onclick = () => { snd.mute(snd.on); $('snd').ariaPressed = snd.on; };
$('cam').onclick = async () => { facing = facing === 'user' ? 'environment' : 'user'; try { await openCam(); fresh(); mode = 'draw'; ui(); } catch { note('The other camera did not open', 3); facing = 'environment'; openCam().catch(() => { live = false; ui(); }); } };
$('rec').onclick = record; $('save').onclick = save; $('close').onclick = () => { $('sheet').hidden = true; $('clip').pause(); };
$('touch').onclick = () => { tool = 'touch'; hand.clear(); ui(); };
$('air').onclick = async () => { tool = 'hand'; ui(); if (hand.m) return; note('Loading finger tracking, 38 MB the first time', 0, true); try { await hand.load(); note(''); } catch (e) { console.warn(e); tool = 'touch'; note('Finger tracking does not run in this browser. Draw on the screen instead.', 4); ui(); } };
$('fix').onclick = () => { $('say').hidden = false; $('what').focus(); };
$('say').onsubmit = e => { e.preventDefault(); const v = $('what').value.trim(); $('say').hidden = true; $('what').value = ''; if (v && lead()) ask(lead(), v); };
$('nosay').onclick = () => { $('say').hidden = true; };
// How many detections a second this device manages; below 5 the page says so
let seen = 0; setInterval(() => { const n = hand.count || 0, v = (n - seen) / 2; seen = n; slow = tool === 'hand' && !!hand.m && n > 6 && v < 5; if (Q.has('debug')) console.log('detections/s', v); tell(); }, 2000);
document.addEventListener('visibilitychange', () => { if (!document.hidden && live) video.play().catch(() => {}); });
new ResizeObserver(resize).observe(stage); resize(); ui(); requestAnimationFrame(frame);
(async () => {
  if (window.claude) { const c = await window.claude.use?.('sample'); if (c && (await c.limits().catch(() => null))?.images) sample = viaPage(c); }
  else if ((await fetch('api/draw')).status === 204) sample = viaServer;
})().catch(() => {});
if (Q.has('debug')) window.app = { get s() { return { T, mode, tool, strokes, actors, trk, hand, live }; }, animate, start, ask, lead, set sample(v) { sample = viaPage(v); } };
