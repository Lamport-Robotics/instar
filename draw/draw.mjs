// POST /api/draw: a PNG of the doodle in, one JSON object per line out: the head, then each part as Claude finishes writing it.
// The last line carries an id when the drawing may go in the sketchbook; the page sends its lines to /api/keep with it.
import Anthropic from '@anthropic-ai/sdk';
import path from 'node:path'; import { fileURLToPath } from 'node:url';
import { prompt } from './public/js/prompt.js';
import { offer } from './book.mjs';

try { process.loadEnvFile(path.join(path.dirname(fileURLToPath(import.meta.url)), '.env')); } catch { /* no .env: use the environment */ }
export const ready = !!process.env.ANTHROPIC_API_KEY;
const client = ready ? new Anthropic({ timeout: 60_000, maxRetries: 1 }) : null;
const MODEL = 'claude-haiku-5-5', PER_VISITOR = +process.env.PER_VISITOR || 40, PER_DAY = +process.env.PER_DAY || 1000, MAX_BYTES = 600_000;

const str = { type: 'string' }, num = { type: 'number' }, obj = properties => ({ type: 'object', properties, required: Object.keys(properties), additionalProperties: false }), pick = (...e) => ({ type: 'string', enum: e });
const schema = obj({ name: str, show: { type: 'boolean' }, move: pick('drive', 'hop', 'fly', 'swim', 'walk'), facing: pick('right', 'left'), parts: { type: 'array', items: obj({ motion: pick('none', 'spin', 'flap', 'swing', 'blink', 'bob'), px: num, py: num, svg: str }) } });

// Counts reset at midnight UTC and when the server restarts
let day = '', total = 0, seen = new Map();
function allowed(ip) {
  const d = new Date().toISOString().slice(0, 10); if (d !== day) { day = d; total = 0; seen = new Map(); }
  const n = seen.get(ip) || 0; if (n >= PER_VISITOR || total >= PER_DAY) return false; seen.set(ip, n + 1); total++; return true;
}
async function body(q) { const c = []; let n = 0; for await (const b of q) { n += b.length; if (n <= MAX_BYTES) c.push(b); else if (n > MAX_BYTES * 8) return null; } return n > MAX_BYTES ? null : Buffer.concat(c); }

// Finds finished pieces in JSON that is still being written
function reader(emit) {
  let s = '', i = 0, depth = 0, quoted = false, start = -1, head = false;
  return text => {
    s += text;
    for (; i < s.length; i++) {
      const c = s[i]; if (quoted) { if (c === '\\') i++; else if (c === '"') quoted = false; continue; }
      if (c === '"') quoted = true;
      else if (c === '[' && !head) { head = true; emit(JSON.parse(s.slice(0, i) + '[]}')); }
      else if (c === '{') { if (++depth === 2) start = i; }
      else if (c === '}' && --depth === 1) emit({ part: JSON.parse(s.slice(start, i + 1)) });
    }
  };
}

export async function draw(q, r) {
  if (!client) return r.writeHead(503).end();
  const u = new URL(q.url, 'http://x').searchParams, w = +u.get('w'), h = +u.get('h'), hint = (u.get('hint') || '').slice(0, 60), png = await body(q).catch(() => null);
  if (!png || png.length < 60 || png.readUInt32BE(0) !== 0x89504e47 || !(w > 0 && w <= 1000 && h > 0 && h <= 1000)) return r.writeHead(400).end();
  if (!allowed(process.env.TRUST_PROXY && q.headers['x-forwarded-for']?.split(',').at(-1).trim() || q.socket.remoteAddress)) return r.writeHead(429).end();
  const send = o => r.write(JSON.stringify(o) + '\n'), stop = new AbortController(); r.on('close', () => stop.abort());
  r.writeHead(200, { 'Content-Type': 'application/x-ndjson; charset=utf-8', 'Cache-Control': 'no-store', 'X-Accel-Buffering': 'no' });
  const t0 = Date.now(); let first = 0, head = null;
  try {
    const st = client.messages.stream({
      model: MODEL, max_tokens: 16000, output_config: { effort: 'low', format: { type: 'json_schema', schema } },
      messages: [{ role: 'user', content: [{ type: 'image', source: { type: 'base64', media_type: 'image/png', data: png.toString('base64') } }, { type: 'text', text: prompt(Math.round(w), Math.round(h), hint) }] }],
    }, { signal: stop.signal });
    const read = reader(o => { if (o.part) first ||= Date.now() - t0; else head = o; send(o); });
    for await (const e of st) if (e.type === 'content_block_delta' && e.delta.type === 'text_delta') read(e.delta.text);
    const m = await st.finalMessage(); console.log(`redraw: first part ${first} ms, all ${Date.now() - t0} ms, ${m.usage.input_tokens} in, ${m.usage.output_tokens} out, ${m.stop_reason}`);
    // Kept only if Claude says it can be shown and the name is a plain word or two
    const ok = m.stop_reason === 'end_turn', fit = ok && head?.show === true && /^[a-z][a-z' -]{0,39}$/.test(head.name);
    send(ok ? { done: true, id: fit ? offer(head.name, !!hint) : undefined } : { error: 'failed' });
  } catch (e) {
    if (stop.signal.aborted) return;
    const why = e instanceof Anthropic.AuthenticationError ? 'the API key was refused' : e instanceof Anthropic.RateLimitError ? 'rate limited' : e instanceof Anthropic.APIConnectionError ? 'no connection' : e instanceof Anthropic.APIError ? `API error ${e.status}` : e.message;
    console.error('redraw failed:', why, e.error?.error?.message || ''); send({ error: e instanceof Anthropic.RateLimitError ? 'rate_limited' : 'failed' });
  }
  r.end();
}
