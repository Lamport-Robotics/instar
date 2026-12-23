// Hand detection. Runs in a Worker, or on the main thread if the Worker fails.
//  - skin segmentation: the outline of the hand. Works close up and with the wrist out of frame. The fingertip comes from this outline.
//  - hand landmarks: tells curled fingers from straight ones when the whole hand is visible.
const mk = (w, h) => { if (typeof OffscreenCanvas !== 'undefined') return new OffscreenCanvas(w, h); const c = document.createElement('canvas'); c.width = w; c.height = h; return c; };
let hands, skin, sc, turn = 0, segMs = 0, miss = 0;

export async function init(base) {
  const { FilesetResolver, HandLandmarker, ImageSegmenter } = await import(base + 'vision_bundle.mjs'), fs = await FilesetResolver.forVisionTasks(base + 'wasm');
  const cv = d => d === 'GPU' ? mk(1, 1) : undefined, c = mk(256, 256); c.getContext('2d').fillRect(0, 0, 256, 256);
  // The GPU is not faster on every device: time both, keep the faster one
  const pick = async (make, run) => {
    let best = null;
    for (const d of ['GPU', 'CPU']) {
      try { const m = await make(d); run(m, 1); run(m, 2); const t = performance.now(); run(m, 3); const ms = performance.now() - t; if (!best || ms < best.ms) { best?.m.close(); best = { m, ms }; } else m.close(); } catch (e) { console.warn(d, e?.message); }
      if (best && best.ms < 35) break;
    }
    if (!best) throw new Error('model failed to load'); return best;
  };
  const S = await pick(d => ImageSegmenter.createFromOptions(fs, { baseOptions: { modelAssetPath: base + 'skin_segmenter.tflite', delegate: d }, canvas: cv(d), runningMode: 'VIDEO', outputCategoryMask: true, outputConfidenceMasks: false }), (m, t) => { const M = m.segmentForVideo(c, t).categoryMask; M.getAsUint8Array(); M.close(); });
  const H = await pick(d => HandLandmarker.createFromOptions(fs, { baseOptions: { modelAssetPath: base + 'hand_landmarker.task', delegate: d }, canvas: cv(d), runningMode: 'VIDEO', numHands: 1, minHandDetectionConfidence: .35, minHandPresenceConfidence: .35, minTrackingConfidence: .35 }), (m, t) => m.detectForVideo(c, t));
  skin = S.m; hands = H.m; segMs = S.ms; return { skin: S.ms, hands: H.ms };
}

// near: where the finger should be now (0..1), or null
export function detect(img, t, near) {
  const out = { l: null, s: null, f: null, k: null }; turn++;
  const L = hands.detectForVideo(img, t); if (L.landmarks[0]) { out.l = L.landmarks[0].map(p => [p.x, p.y]); out.s = pose(L.worldLandmarks[0].map(p => [p.x, p.y, p.z])); miss = 0; } else miss++;
  // Fast device: silhouette every time. Slow device: only when landmarks fail, and now and then for the mask
  if (segMs < 60 || miss || turn % 5 === 0) {
    const k = 256 / Math.max(img.width, img.height), w = Math.round(img.width * k), h = Math.round(img.height * k), t0 = performance.now();
    if (!sc || sc.width !== w || sc.height !== h) sc = mk(w, h); const g = sc.getContext('2d', { willReadFrequently: true }); g.drawImage(img, 0, 0, w, h);
    const M = skin.segmentForVideo(sc, t).categoryMask, T = tip(M.getAsUint8Array(), M.width, M.height, g.getImageData(0, 0, w, h).data, w, h, near); M.close(); segMs = segMs * .7 + (performance.now() - t0) * .3; if (T) { out.f = T.f; out.k = T.k; }
  }
  return out;
}
// Finger straightness from the 3D points (1 straight, <0 folded): index, middle, ring, little
export const pose = W => [[5, 6, 8], [9, 10, 12], [13, 14, 16], [17, 18, 20]].map(([a, b, c]) => { let d = 0, u = 0, v = 0; for (let k = 0; k < 3; k++) { const p = W[b][k] - W[a][k], q = W[c][k] - W[b][k]; d += p * q; u += p * p; v += q * q; } return d / Math.sqrt(u * v || 1); });

// Fingertip from the silhouette: the point farthest from the frame edge where the hand enters, walking inside the hand
export function tip(m, mw, mh, px, pw, ph, near) {
  const D = Math.max(1, Math.round(Math.max(mw, mh) / 128)), w = mw / D | 0, h = mh / D | 0, N = w * h, on = new Uint8Array(N), lab = new Int16Array(N), q = new Int32Array(N);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const c = m[y * D * mw + x * D]; if (c === 2 || c === 3) on[y * w + x] = 1; }
  let best = null, id = 0;
  for (let s = 0; s < N; s++) {
    if (!on[s] || lab[s]) continue; id++; let a = 0, b = 0, r = 0, g = 0, l = 0, d = 1e9; const E = [0, 0, 0, 0]; q[b++] = s; lab[s] = id;
    while (a < b) {
      const i = q[a++], x = i % w, y = i / w | 0, p = ((y * ph / h | 0) * pw + (x * pw / w | 0)) * 4; r += px[p]; g += px[p + 1]; l += px[p + 2]; if (near) d = Math.min(d, Math.hypot(x / w - near.x, y / h - near.y));
      if (x > 0 && on[i - 1] && !lab[i - 1]) { lab[i - 1] = id; q[b++] = i - 1; } if (x < w - 1 && on[i + 1] && !lab[i + 1]) { lab[i + 1] = id; q[b++] = i + 1; }
      if (y > 0 && on[i - w] && !lab[i - w]) { lab[i - w] = id; q[b++] = i - w; } if (y < h - 1 && on[i + w] && !lab[i + w]) { lab[i + w] = id; q[b++] = i + w; }
      if (x < 2) E[0]++; if (x > w - 3) E[1]++; if (y < 2) E[2]++; if (y > h - 3) E[3]++;
    }
    const edge = E[0] + E[1] + E[3] + E[2] * .3; if (b < N * .008 || !edge) continue;
    r /= b; g /= b; l /= b; if (r < 45 || r < l * 1.08 || r < g * 1.02) continue;                    // dark or cold-coloured object: not skin
    const sc = Math.sqrt(b / N) * (E[1] + E[0] + E[3] > E[2] ? 1 : .35) * (near ? 1 / (.08 + d) : 1); if (!best || sc > best.sc) best = { sc, id, n: b, top: E[2] > (E[0] + E[1] + E[3]) };
  }
  if (!best) return null;
  // Spread a wave inward from the edge (8 directions, approximate distance)
  const G = new Float32Array(N).fill(-1); let cur = []; for (let i = 0; i < N; i++) if (lab[i] === best.id) { const x = i % w, y = i / w | 0; if (best.top ? y < 2 : x < 2 || x > w - 3 || y > h - 3) { G[i] = 0; cur.push(i); } }
  const B = Array.from({ length: 4 * (w + h) }, () => []); B[0] = cur; let far = cur[0];
  for (let k = 0; k < B.length; k++) for (const i of B[k]) {
    if (Math.round(G[i]) !== k) continue; if (G[i] > G[far]) far = i; const x = i % w, y = i / w | 0;
    for (let v = -1; v <= 1; v++) for (let u = -1; u <= 1; u++) { const X = x + u, Y = y + v; if (!u && !v || X < 0 || Y < 0 || X >= w || Y >= h) continue; const j = Y * w + X; if (lab[j] !== best.id) continue; const d = G[i] + (u && v ? 1.414 : 1); if (G[j] < 0 || d < G[j] - .01) { G[j] = d; B[Math.min(B.length - 1, Math.round(d))].push(j); } }
  }
  // The farthest point is sometimes the thumb: prefer another bump near the expected place
  if (near && Math.hypot(far % w / w - near.x, (far / w | 0) / h - near.y) > .13) {
    let b2 = -1; for (let i = 0; i < N; i++) if (G[i] > 6 && Math.hypot(i % w / w - near.x, (i / w | 0) / h - near.y) < .13 && (b2 < 0 || G[i] > G[b2])) b2 = i;
    if (b2 >= 0) { let peak = true; const x0 = b2 % w, y0 = b2 / w | 0; for (let y = -5; y <= 5 && peak; y++) for (let x = -5; x <= 5; x++) { const X = x0 + x, Y = y0 + y; if (X >= 0 && Y >= 0 && X < w && Y < h && G[Y * w + X] > G[b2] + .01) { peak = false; break; } } if (peak) far = b2; }
  }
  const top = G[far]; if (top < 8) return null;
  // Width profile back from the tip: thin and long means an extended finger
  const fx = far % w, fy = far / w | 0, W = new Float32Array(64), sx = new Float32Array(64), sy = new Float32Array(64), near2 = new Int32Array(N).fill(-1); let a = 0, b = 0; q[b++] = far; near2[far] = 0;
  while (a < b) { const i = q[a++], d = near2[i]; if (d >= 63) continue; const e = Math.hypot(i % w - fx, (i / w | 0) - fy) | 0; if (e < 64) { W[e]++; sx[e] += i % w; sy[e] += i / w | 0; } const x = i % w; for (const j of [x > 0 ? i - 1 : -1, x < w - 1 ? i + 1 : -1, i - w, i + w]) if (j >= 0 && j < N && near2[j] < 0 && lab[j] === best.id) { near2[j] = d + 1; q[b++] = j; } }
  const wd = Math.max(3, (W[4] + W[5] + W[6] + W[7] + W[8]) / 5); let len = 0; while (len < 62 && W[len + 1] > 0 && W[len + 1] < wd * 1.75 + 2) len++;
  const line = []; for (const k of [.45, 1, 1.6, 2.3]) { const e = Math.min(62, Math.max(1, Math.round(wd * k))); if (W[e]) line.push([sx[e] / W[e] / w, sy[e] / W[e] / h]); }
  // Tip: mean of the few pixels around the farthest one, which reduces jitter
  let mx = 0, my = 0, c = 0; for (let y = -3; y <= 3; y++) for (let x = -3; x <= 3; x++) { const X = fx + x, Y = fy + y; if (X >= 0 && Y >= 0 && X < w && Y < h && G[Y * w + X] > top - 2.2 && G[Y * w + X] < top + .01) { mx += X; my += Y; c++; } }
  const k = new Uint8ClampedArray(N * 4); for (let i = 0; i < N; i++) if (lab[i] === best.id) k[i * 4 + 3] = 255;
  return { f: { x: (mx / c + .5) / w, y: (my / c + .5) / h, wd: wd / h, ratio: len / wd, area: best.n / N, line }, k: { data: k, width: w, height: h } };
}
