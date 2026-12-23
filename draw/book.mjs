// The sketchbook. A drawing is kept as the lines the person drew, in the order they drew them, with the name it was given.
// Only drawings that were named and are fit to show are kept. No picture from the camera ever reaches this server.
import fs from 'node:fs'; import path from 'node:path'; import crypto from 'node:crypto'; import readline from 'node:readline'; import { fileURLToPath } from 'node:url';

const dir = process.env.DATA || path.join(path.dirname(fileURLToPath(import.meta.url)), 'data');
const file = path.join(dir, 'book.jsonl'), hiddenFile = path.join(dir, 'hidden.txt');
const PAGE = 48, RECENT = 960, MAX_BYTES = 400_000, MAX_STROKES = 80, MAX_POINTS = 6000, WAIT_MS = 10 * 60_000, TOOLS = ['touch', 'hand', 'paper'];

let lines = 0, kept = 0, recent = [], waiting = new Map(), tail = Promise.resolve();
const byId = new Map(), marks = new Set();

// Read what is already in the book. Only the newest drawings stay in memory.
fs.mkdirSync(dir, { recursive: true });
if (fs.existsSync(file)) for await (const l of readline.createInterface({ input: fs.createReadStream(file), crlfDelay: Infinity })) { if (!l) continue; try { add(JSON.parse(l)); } catch { lines++; } }
function add(d) {
  lines++; kept++;
  if (d.replaces && byId.has(d.replaces)) { const old = byId.get(d.replaces); byId.delete(d.replaces); recent = recent.filter(x => x !== old); marks.delete(old.mark); kept--; }
  recent.push(d); byId.set(d.id, d); marks.add(d.mark);
  while (recent.length > RECENT) { const old = recent.shift(); byId.delete(old.id); marks.delete(old.mark); }
}

// data/hidden.txt: one drawing number per line. Those drawings stay in the file but are not shown.
let hidden = new Set(), hiddenAt = 0, hiddenRead = 0;
function hid() {
  if (Date.now() - hiddenRead < 15_000) return hidden; hiddenRead = Date.now();
  try { const m = fs.statSync(hiddenFile).mtimeMs; if (m !== hiddenAt) { hiddenAt = m; hidden = new Set(fs.readFileSync(hiddenFile, 'utf8').split(/\s+/).map(Number).filter(Boolean)); } } catch { hidden = new Set(); hiddenAt = 0; }
  return hidden;
}

// draw.mjs calls this when Claude has named a drawing. The page then has ten minutes to send the lines.
export function offer(name, told) {
  const now = Date.now(); for (const [k, v] of waiting) if (now - v.at > WAIT_MS) waiting.delete(k);
  const id = crypto.randomBytes(9).toString('base64url'); waiting.set(id, { name, told, at: now }); return id;
}

// The lines as sent, moved to the corner and scaled so the longer side is 1000. Times count from the first point, in ms.
function tidy(b) {
  if (!b || !Array.isArray(b.strokes) || !b.strokes.length || b.strokes.length > MAX_STROKES) return null;
  let n = 0, x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity, t0 = Infinity, timed = true;
  for (const s of b.strokes) {
    if (!Array.isArray(s) || s.length < 2 || (n += s.length) > MAX_POINTS) return null;
    for (const p of s) {
      if (!Array.isArray(p) || p.length < 2 || p.length > 3 || !p.every(Number.isFinite)) return null;
      x0 = Math.min(x0, p[0]); x1 = Math.max(x1, p[0]); y0 = Math.min(y0, p[1]); y1 = Math.max(y1, p[1]);
      if (p.length === 3) t0 = Math.min(t0, p[2]); else timed = false;
    }
  }
  const k = 1000 / Math.max(x1 - x0, y1 - y0); if (!(k > 0) || !Number.isFinite(k)) return null;
  const strokes = b.strokes.map(s => s.map(p => { const q = [Math.round((p[0] - x0) * k), Math.round((p[1] - y0) * k)]; if (timed) q.push(Math.min(3_600_000, Math.max(0, Math.round(p[2] - t0)))); return q; }));
  return { strokes, ink: Math.min(60, Math.max(4, Math.round((+b.ink || 0) * k) || 14)), w: Math.round((x1 - x0) * k), h: Math.round((y1 - y0) * k) };
}

// An upload that is too large is read to its end and thrown away, so the connection stays usable. Far too large: hang up.
async function body(q) { const c = []; let n = 0; for await (const b of q) { n += b.length; if (n <= MAX_BYTES) c.push(b); else if (n > MAX_BYTES * 8) return null; } return n > MAX_BYTES ? null : Buffer.concat(c); }
const json = (r, code, o) => r.writeHead(code, { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store' }).end(JSON.stringify(o));

// POST /api/keep?id=…  the lines of a drawing that Claude has just named
export async function keep(q, r) {
  const id = new URL(q.url, 'http://x').searchParams.get('id'), w = waiting.get(id); if (!w) return json(r, 404, { kept: false });
  const raw = await body(q); if (!raw) return json(r, 413, { kept: false });
  let b; try { b = JSON.parse(raw.toString('utf8')); } catch { return json(r, 400, { kept: false }); }
  const t = tidy(b); if (!t) return json(r, 400, { kept: false });
  waiting.delete(id);
  const mark = crypto.createHash('sha256').update(JSON.stringify(t.strokes.map(s => s.map(p => [p[0], p[1]])))).digest('base64url').slice(0, 16);
  const replaces = typeof b.replaces === 'string' && byId.has(b.replaces) ? b.replaces : undefined;
  if (marks.has(mark) && !(replaces && byId.get(replaces).mark === mark)) return json(r, 200, { kept: false });        // the same drawing sent again
  const d = { n: lines + 1, id, at: new Date().toISOString(), name: w.name, told: !!w.told, tool: TOOLS.includes(b.tool) ? b.tool : 'touch', mark, replaces, ...t };
  add(d); tail = tail.then(() => fs.promises.appendFile(file, JSON.stringify(d) + '\n')).catch(e => console.error('book: could not write', e.message));
  json(r, 200, { kept: true, n: d.n });
}

// GET /api/book?from=N  the newest drawings, or the ones before number N. Times and ids are left out.
export function book(q, r) {
  const from = +new URL(q.url, 'http://x').searchParams.get('from') || Infinity, h = hid(), items = [];
  for (let i = recent.length - 1; i >= 0 && items.length < PAGE; i--) { const d = recent[i]; if (d.n < from && !h.has(d.n)) items.push({ n: d.n, name: d.name, ink: d.ink, w: d.w, h: d.h, strokes: d.strokes.map(s => s.map(p => [p[0], p[1]])) }); }
  const last = items.at(-1)?.n, more = last != null && recent.some(d => d.n < last && !h.has(d.n));
  json(r, 200, { total: Math.max(0, kept - h.size), items, next: more ? last : null });
}
