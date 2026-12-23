// Serves the page, asks Claude to redraw doodles and keeps the sketchbook. Run: npm install, then node server.mjs
import http from 'node:http'; import https from 'node:https'; import fs from 'node:fs'; import path from 'node:path'; import os from 'node:os'; import { execFileSync } from 'node:child_process'; import { fileURLToPath } from 'node:url';
import { draw, ready } from './draw.mjs';
import { keep, book } from './book.mjs';
const here = path.dirname(fileURLToPath(import.meta.url)), root = path.join(here, 'public'), PORT = +process.env.PORT || 3000;
const TYPE = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.mjs': 'text/javascript; charset=utf-8', '.wasm': 'application/wasm', '.woff2': 'font/woff2', '.txt': 'text/plain; charset=utf-8' };
const serve = (q, r) => {
  let p; try { p = decodeURIComponent(new URL(q.url, 'http://x').pathname); } catch { return r.writeHead(400).end(); }
  if (p === '/api/draw') return q.method === 'POST' ? draw(q, r) : r.writeHead(ready ? 204 : 503).end();
  if (p === '/api/keep') return q.method === 'POST' ? keep(q, r).catch(() => r.headersSent || r.writeHead(500).end()) : r.writeHead(405).end();
  if (p === '/api/book') return book(q, r);
  if (p === '/book') p = '/book.html';
  const f = path.join(root, p.endsWith('/') ? p + 'index.html' : p);
  if (!f.startsWith(root + path.sep) || !fs.existsSync(f)) return r.writeHead(404).end('Not found');
  const st = fs.statSync(f); if (!st.isFile()) return r.writeHead(404).end('Not found');
  // The models and fonts never change under the same name. Everything else is checked against the server each time.
  const tag = `"${st.size.toString(36)}-${Math.round(st.mtimeMs).toString(36)}"`, long = /^\/(vendor|fonts)\//.test(p);
  const head = { 'Content-Type': TYPE[path.extname(f)] || 'application/octet-stream', 'Cache-Control': long ? 'public, max-age=2592000' : 'no-cache', ETag: tag };
  if (q.headers['if-none-match'] === tag) return r.writeHead(304, head).end();
  r.writeHead(200, head); if (q.method === 'HEAD') return r.end(); fs.createReadStream(f).pipe(r);
};
http.createServer(serve).listen(PORT, process.env.HOST || '127.0.0.1', () => console.log(`\nOn this computer:  http://localhost:${PORT}`));
// Phone cameras only open over HTTPS, so make a self-signed certificate for this computer. Not on a public server: the proxy in front has a real one.
if (!process.env.TRUST_PROXY) try {
  const d = path.join(here, '.cert'), k = path.join(d, 'key.pem'), c = path.join(d, 'cert.pem');
  if (!fs.existsSync(c)) { fs.mkdirSync(d, { recursive: true }); execFileSync('openssl', ['req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-keyout', k, '-out', c, '-days', '365', '-subj', '/CN=instar.local'], { stdio: 'ignore' }); }
  const ip = Object.values(os.networkInterfaces()).flat().filter(a => a.family === 'IPv4' && !a.internal).map(a => a.address);
  https.createServer({ key: fs.readFileSync(k), cert: fs.readFileSync(c) }, serve).listen(PORT + 443, '0.0.0.0', () => { for (const a of ip) console.log(`On a phone (same Wi-Fi):  https://${a}:${PORT + 443}`); console.log('The phone will warn that the connection is not private. That is expected: this computer made the certificate.\n'); });
} catch { console.log('openssl not found, so there is no phone address.\n'); }
