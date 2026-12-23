// The sketchbook page: the newest drawings first, more as you scroll.
const NS = 'http://www.w3.org/2000/svg', book = document.getElementById('book'), count = document.getElementById('count');
const el = (tag, text) => { const e = document.createElement(tag); if (text != null) e.textContent = text; return e; };
let next, busy = false, end = false;

// A line through the middle of each pair of points, so corners come out round like the marker on the drawing page
function path(s) {
  if (s.length < 3) return `M${s[0][0]} ${s[0][1]}L${s.at(-1)[0]} ${s.at(-1)[1]}`;
  let d = `M${s[0][0]} ${s[0][1]}`; for (let i = 1; i < s.length - 1; i++) d += `Q${s[i][0]} ${s[i][1]} ${(s[i][0] + s[i + 1][0]) / 2} ${(s[i][1] + s[i + 1][1]) / 2}`;
  return d + `L${s.at(-1)[0]} ${s.at(-1)[1]}`;
}
function sheet(d) {
  const f = el('figure'), box = el('div'), svg = document.createElementNS(NS, 'svg'), p = document.createElementNS(NS, 'path'), cap = el('figcaption');
  svg.setAttribute('viewBox', `0 0 ${Math.max(1, d.w)} ${Math.max(1, d.h)}`); svg.setAttribute('role', 'img'); svg.setAttribute('aria-label', d.name);
  p.setAttribute('d', d.strokes.map(path).join('')); p.setAttribute('stroke-width', d.ink); svg.append(p);
  box.className = 'sheet'; box.append(svg); cap.append(el('b', d.name), el('span', `No. ${d.n}`)); f.append(box, cap);
  f.style.setProperty('--r', `${((d.n * 37) % 9 - 4) * .3}deg`); return f;
}
async function more() {
  if (busy || end) return; busy = true;
  try {
    const r = await fetch('api/book' + (next ? `?from=${next}` : ''), { cache: 'no-store' }); if (!r.ok) throw new Error(r.status);
    const j = await r.json(); book.append(...j.items.map(sheet)); next = j.next; end = !j.next;
    count.textContent = j.total === 1 ? '1 drawing so far' : `${j.total.toLocaleString('en-GB')} drawings so far`;
    if (!j.total) { const n = el('p', 'Nothing here yet. The first sheet is yours.'); n.id = 'none'; book.append(n); count.textContent = ''; }
  } catch { if (!book.children.length) count.textContent = 'The sketchbook did not open. Try again in a moment.'; end = true; }
  busy = false;
}
const foot = el('div'); foot.style.height = '1px'; book.after(foot);
new IntersectionObserver(e => e[0].isIntersecting && more(), { rootMargin: '900px' }).observe(foot);
more();
