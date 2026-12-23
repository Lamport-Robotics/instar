// The desk and paper used without a camera, and the opening drawings.
// Only things you draw have ink outlines. Everything here is plain shapes in window light.
import { cv } from './toon.js';

export function scene(W, H) {
  const c = cv(W, H), g = c.getContext('2d'), u = Math.min(W, H), wide = W > H * 1.05; let n = 7; const R = () => (n = n * 16807 % 2147483647) / 2147483647;
  const quad = (P, f) => { g.fillStyle = f; g.beginPath(); P.forEach(p => g.lineTo(...p)); g.closePath(); g.fill(); };
  let q = g.createLinearGradient(0, 0, W * .4, H); q.addColorStop(0, '#eda5aa'); q.addColorStop(1, '#df8f97'); g.fillStyle = q; g.fillRect(0, 0, W, H);
  // paper, seen from the front edge of the desk
  const y0 = H * (wide ? .13 : .135), a = wide ? .1 : .075, b = wide ? .035 : -.02, P = [[W * a, y0], [W * (1 - a - .012), y0 - u * .012], [W * (1 - b), H * 1.05], [W * b, H * 1.05]];
  g.save(); g.shadowColor = 'rgba(96,28,40,.5)'; g.shadowBlur = u * .045; g.shadowOffsetX = u * .012; g.shadowOffsetY = u * .014; quad(P, '#fff'); g.restore();
  g.save(); g.beginPath(); P.forEach(p => g.lineTo(...p)); g.closePath(); g.clip();
  q = g.createLinearGradient(0, y0, 0, H); q.addColorStop(0, '#eeedf0'); q.addColorStop(.5, '#f8f7f8'); q.addColorStop(1, '#fdfdfc'); g.fillStyle = q; g.fillRect(0, 0, W, H);
  for (let i = 0; i < 900; i++) { g.fillStyle = `rgba(70,60,80,${.02 + R() * .035})`; g.fillRect(R() * W, y0 + R() * (H - y0), u * (.002 + R() * .006), u * .0016); }
  g.restore();
  // window light: drawn tiny and scaled up, which leaves soft edges
  const l = cv(48, Math.max(8, Math.round(48 * H / W))), L = l.getContext('2d'), w = l.width, h = l.height; L.fillStyle = 'rgba(74,40,84,.15)'; L.fillRect(0, 0, w, h); L.globalCompositeOperation = 'destination-out'; L.fillStyle = '#000';
  for (const [x, y] of [[.3, -.1], [.64, -.1], [.12, .47], [.46, .47]]) { L.beginPath(); L.moveTo(w * x, h * y); L.lineTo(w * (x + .3), h * y); L.lineTo(w * (x + .14), h * (y + .52)); L.lineTo(w * (x - .16), h * (y + .52)); L.fill(); }
  g.imageSmoothingEnabled = true; g.imageSmoothingQuality = 'high'; g.drawImage(l, 0, 0, W, H);
  marker(g, W * (wide ? .3 : .3), y0 * .52, u * (wide ? .036 : .034), wide ? -.05 : -.07);
  return c;
}
// A black felt marker with its cap off. x, y: middle, r: half its thickness
function marker(g, x, y, r, a) {
  const tube = (x0, x1, r0, r1, dark, mid, light) => { const q = g.createLinearGradient(0, -r0, 0, r0); q.addColorStop(0, mid); q.addColorStop(.26, light); q.addColorStop(.46, mid); q.addColorStop(1, dark); g.fillStyle = q; g.beginPath(); g.moveTo(x0, -r0); g.lineTo(x1, -r1); g.quadraticCurveTo(x1 + r1 * .16, 0, x1, r1); g.lineTo(x0, r0); g.quadraticCurveTo(x0 - r0 * .16, 0, x0, -r0); g.fill(); };
  g.save(); g.translate(x, y); g.rotate(a);
  g.save(); g.shadowColor = 'rgba(96,28,40,.55)'; g.shadowBlur = r * .9; g.shadowOffsetX = r * .3; g.shadowOffsetY = r * .8; g.fillStyle = '#222'; g.fillRect(-r * 8, -r * .9, r * 14, r * 1.8); g.fillRect(r * 11.2, -r * .9, r * 4.4, r * 1.8); g.restore();
  tube(-r * 8, r * 4.6, r, r, '#0c0b0c', '#29272a', '#67636a'); tube(-r * 5.4, r * 2.2, r * 1.01, r * 1.01, '#c9c5c8', '#efedee', '#fff'); tube(r * 4.6, r * 6.1, r * .8, r * .5, '#0c0b0c', '#2b292c', '#5d5960'); tube(r * 6.1, r * 7, r * .34, r * .26, '#050505', '#161516', '#2c2a2e');
  tube(r * 11, r * 15.6, r * 1.06, r, '#0c0b0c', '#29272a', '#67636a');
  g.strokeStyle = '#161514'; g.lineWidth = r * .3; g.lineCap = 'round'; g.lineJoin = 'round'; g.beginPath(); g.moveTo(-r * 4.4, r * .2); g.bezierCurveTo(-r * 3.6, -r * .7, -r * 3.2, r * .8, -r * 2.4, 0); g.bezierCurveTo(-r * 1.6, -r * .8, -r * 1.2, r * .7, -r * .4, 0); g.stroke();
  g.restore();
}

const circ = (x, y, r, a0 = -1.2, n = 40) => Array.from({ length: n + 1 }, (_, i) => { const a = a0 + i / n * 6.45; return { x: x + Math.cos(a) * r * (1 + .015 * Math.sin(i)), y: y + Math.sin(a) * r }; });
const poly = (P, n = 9) => { const o = []; for (let i = 0; i < P.length - 1; i++) for (let k = 0; k < n; k++) o.push({ x: P[i][0] + (P[i + 1][0] - P[i][0]) * k / n, y: P[i][1] + (P[i + 1][1] - P[i][1]) * k / n }); o.push({ x: P.at(-1)[0], y: P.at(-1)[1] }); return o; };
const curve = (P, n = 14) => { const o = []; for (let i = 0; i < P.length - 1; i++) { const a = P[Math.max(0, i - 1)], b = P[i], c = P[i + 1], d = P[Math.min(P.length - 1, i + 2)]; for (let k = 0; k < n; k++) { const t = k / n, f = j => .5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t ** 3); o.push({ x: f(0), y: f(1) }); } } o.push({ x: P.at(-1)[0], y: P.at(-1)[1] }); return o; };

// Drawings in units of 0..100
export const DOODLES = [
  { move: 'drive', s: [circ(26, 78, 15), circ(76, 78, 15),
    curve([[4, 58], [3, 46], [8, 43], [24, 42], [30, 38], [33, 18], [40, 14], [58, 14], [64, 19], [71, 38], [90, 41], [97, 47], [97, 58], [94, 62], [50, 62], [7, 62], [4, 57]], 7), poly([[39, 38], [41, 22], [56, 22], [62, 38], [39, 38]])] },
  { move: 'swim', s: [curve([[92, 50], [80, 32], [58, 24], [38, 32], [24, 47], [8, 30], [5, 50], [8, 72], [24, 55], [38, 68], [58, 76], [80, 68], [92, 50]], 9), circ(76, 43, 4.5, 0, 16), curve([[52, 27], [46, 10], [66, 14], [68, 27]]), curve([[62, 36], [55, 50], [62, 64]])] },
];
