import '@fontsource-variable/geist-mono';
import { alive } from './alive.js';
import { createField, createWipe } from './field.js';
import { figure } from './figure.js';
import { scramble, type, watch } from './fx.js';
import { icons, mark } from './icons.js';
import { simHtml, simStart } from './sim/page.js';

const field = createField(document.getElementById('field'));
const wipe = createWipe(document.getElementById('wipe'));
const page = document.getElementById('page');
document.getElementById('mark').innerHTML = '<img src="/favicon.svg" width="18" height="18" alt="" style="display:block;border-radius:3px" />';

let state = null;
let figs = []; // every drawing of the body on this page
let unwatch = null;
let first = true;
let code = { sig: null, files: [] }; // what it has written, with the text
let picked = null; // the file open on the code page
let drawn = null; // the pictures of its body as drawn
let view = 0; // which of them is up on the body page
let shown = 0; // which photograph is up on the first page

const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
const sol = (n) => Number(n || 0).toFixed(3);
const usd = (n) => Number(n || 0).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const cash = (n) => (Number.isInteger(Number(n || 0)) ? Number(n || 0).toLocaleString('en-US') : usd(n)); // dollars paid out are whole
const pct = (have, price) => (price > 0 ? Math.min(100, Math.round((100 * (have || 0)) / price)) : 0);
const day = (iso) => new Date(iso).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', timeZone: 'UTC' });

function ago(iso) {
  const s = Math.max(0, (Date.now() - new Date(iso).getTime()) / 1000);
  if (s < 90) return 'just now';
  if (s < 3600) return `${Math.round(s / 60)} min ago`;
  if (s < 86400) return `${Math.round(s / 3600)} h ago`;
  return `${Math.round(s / 86400)} d ago`;
}

const KIND = { thought: 'Thought', research: 'Reading', decision: 'Decision', dilemma: 'Dilemma', training: 'Training', saw: 'Saw' };
const SKILL = { done: 'Learned', training: 'Training', next: 'Next', asked: 'Asked for' };
const training = (skills) => {
  const now = skills.find((k) => k.state === 'training' || k.state === 'asked');
  const learned = skills.filter((k) => k.state === 'done').map((k) => k.name);
  return now ? now.name : learned.length ? `${learned.join(', ')} learned` : 'Nothing yet';
};
const STEP = { done: 'Done', doing: 'Now', next: 'Next' };
const cell = () => (state.body.cell_mm || 12.5) / 1000;
const STATUS = { planned: 'Planned', saving: 'Saving', ordered: 'Ordered', partly: 'Partly ordered', arrived: 'Arrived', owned: 'Arrived', learned: 'Learned', next: 'Next', later: 'Later', asked: 'Asked to buy' };
const ORDER = { asked: 'Asked to buy', funded: 'Paid for', ordered: 'Ordered', arrived: 'Arrived' };
const IDEA = { read: 'Read', adopted: 'Taken', declined: 'Not taken' };
const about = (ids) => (ids && ids.length ? ` data-parts="${esc(ids.join(','))}"` : '');
const or = (v, unit = '') => (v === null || v === undefined || v === '' ? 'Not set' : `${v}${unit}`);
const none = (text) => `<p class="dim none">${text}</p>`;
const thinking = (s) => s.now.text || 'Not thinking yet. Its mind has not been switched on.';
const doing = (s) => (s.doing ? `${s.doing.what}${s.doing.text ? `: ${s.doing.text}` : ''}` : '');
const clock = (iso) => new Date(iso).toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit', timeZone: 'UTC' });
const feed = (s) => (s.feed || []).map((f) => `<li><time>${clock(f.at)}</time><span>${esc(f.what)}</span><p>${esc(f.text)}</p></li>`).join('');
const plan = (s) => (s.plan || []).map((p) => `<li><span>${esc(p.step)}</span><em class="chip ${p.state === 'doing' ? '' : p.state === 'done' ? 'w' : 'q'}">${STEP[p.state] || esc(p.state)}</em></li>`).join('');
const lines = (...l) => l.map((t, i) => `<span class="ln" style="--d:${i * 0.09}s"><span>${t}</span></span>`).join('');
const cells = (n, on) => `<span class="cells">${Array.from({ length: n }, (_, i) => `<i${i < on ? ' class="on"' : ''}></i>`).join('')}</span>`;
const fig = (cls = '') => `<div class="fig ${cls}"><canvas class="figure"></canvas></div>`;

function sources(list) {
  const real = (list || []).filter(Boolean);
  if (!real.length) return '';
  const row = (s) => `<li>${s.url ? `<a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.title)}</a>` : `<span>${esc(s.title)}</span>`}<time>read ${day(s.checked)}</time></li>`;
  return `<ul class="src">${real.map(row).join('')}</ul>`;
}

// what backs a purchase: where it was bought, the card payment, and the transfer on the chain
function shop(a) {
  // an ask the mind made itself carries one page and one price, not a list of links
  if ((a.links || []).length || !a.source_url) return a.links || [];
  let host = '';
  try { host = new URL(a.source_url).hostname.replace(/^www\./, ''); } catch { return []; }
  return [{ title: a.price_usd ? `${host}, $${Number(a.price_usd).toFixed(2)}` : host, url: a.source_url }];
}

function proof(a) {
  const rows = shop(a).map((l) => `<li><a href="${esc(l.url)}" target="_blank" rel="noopener">${esc(l.title)}</a></li>`);
  if (a.tx) rows.push(`<li><a href="https://solscan.io/tx/${esc(a.tx)}" target="_blank" rel="noopener">Wallet to card, on chain</a></li>`);
  if (a.kast) rows.push(`<li><span>KAST transaction ${esc(a.kast)}</span></li>`);
  return rows.length ? `<ul class="src">${rows.join('')}</ul>` : '';
}

function entry(e) {
  const head = `<time class="when">${ago(e.at)}</time><span class="kind">${KIND[e.kind] || esc(e.kind)}</span>`;
  if (e.kind === 'dilemma') {
    const opt = (o) => `<div class="opt${o.chosen ? ' on' : ''}"><b>${esc(o.label)}</b><p>${esc(o.text)}</p></div>`;
    return `<li class="dilemma">${head}<div><h3>${esc(e.text)}</h3><div class="opts">${e.options.map(opt).join('')}</div><p>${esc(e.verdict)}</p></div></li>`;
  }
  const photo = e.photo ? `<a class="photo" href="/photos/${esc(e.photo.file)}" target="_blank" rel="noopener" style="--ar:${Number(e.photo.ar) || 1.25}"><img src="/photos/${esc(e.photo.file)}" alt="${esc(e.photo.title)}" loading="lazy" /></a>` : '';
  return `<li class="${esc(e.kind)}"${about(e.parts)}>${head}<div>${photo}<p>${esc(e.text)}</p>${sources(e.sources)}</div></li>`;
}

const arrived = (n) => `${n} ${n === 1 ? 'part has' : 'parts have'} arrived`;
const seen = (p) => (p.said ? esc(p.said) : 'It has not looked at this one yet.');

const views = {
  '/': {
    band: 9,
    html: (s) => {
      const b = s.body.numbers;
      const n = s.wallet.next;
      const photos = s.photos || [];
      const up = photos[shown] || photos[0];
      const stage = (i, title, text) => `
        <div class="cell${i ? '' : ' nol'}" style="--d:${i * 0.08}s">
          <span class="label"><span>Instar ${i}</span>${i === s.stage.n ? '<span class="chip">Now</span>' : ''}</span>
          <div class="fig" data-step="${i}"><canvas class="figure"></canvas></div>
          <h3>${title}</h3><p>${text}</p>
        </div>`;
      return `
      <section class="hero" data-r="hero">
        <aside class="boot">
          <div style="--d:.1s"><b data-scr>${sol(s.wallet.sol)}</b><span>SOL in its wallet</span></div>
          <div style="--d:.15s"><b data-scr>${usd(s.wallet.usdc)}</b><span>USDC in its wallet</span></div>
          <div style="--d:.2s"><b data-scr>${b.ordered || 0}/${b.parts}</b><span>Parts of its body ordered</span></div>
          <div style="--d:.3s"><b data-scr>${s.journal.length}</b><span>Thoughts written down</span></div>
          <div style="--d:.4s"><b data-scr>${s.wallet.split.body}%</b><span>Of what it earns goes to its body</span></div>
        </aside>
        <div class="alive"><canvas role="img" aria-label="The body Instar is buying, as drawn. Its head turns toward the pointer."></canvas></div>
        <div class="seed up"><i></i><span><b>Instar ${s.stage.n}</b>The body it is buying, as drawn.<br>${b.owned ? `${arrived(b.owned)}. Nothing is built yet.` : 'Nothing is built yet.'}<em data-live-lit${s.mind === 'thinking' ? '' : ' hidden'}>Its lenses are lit: it is thinking now.</em></span></div>
        <h1>${lines('An AI with a wallet', 'and no body')}</h1>
        <p class="hero-say fade">Instar earns from its token on pump.fun, reads the web, and buys itself a humanoid body one part at a time. Everything it reads, decides and spends is on this page.${s.wallet.token ? `<span class="ca"><button type="button" data-copy="${esc(s.wallet.token)}" title="Copy the token address">${esc(s.wallet.token)}</button><a class="more" href="https://pump.fun/coin/${esc(s.wallet.token)}" target="_blank" rel="noopener">pump.fun <span>→</span></a></span>` : ''}</p>
      </section>

      <section class="sec how" data-r="how">
        <div class="cell nol a"><span>${icons.earn}</span><div><h3 class="ln"><span>It earns</span></h3><p class="fade" style="--d:.15s">The creator rewards of its token land in its wallet. It checks the balance itself, live.</p></div></div>
        <div class="cell nol b" style="--d:.1s"><span>${icons.read}</span><div><h3 class="ln" style="--d:.1s"><span>It reads</span></h3><p class="fade" style="--d:.25s">It searches the web for motors and prices, then decides how tall it is and which motor goes where. No number without the page it came from.</p></div></div>
        <div class="cell mid" style="--d:.05s">
          <div class="win fade" style="--d:.2s">
            <header><h3>${b.parts ? `Body ${esc(s.body.version)}` : 'No body yet'}</h3><span class="chip">${b.ordered || 0} / ${b.parts} ordered</span></header>
            ${fig('main')}
            <div class="row">${n ? `<span>Saving for</span><span>${esc(n.part)} ${cells(20, Math.round(pct(n.have_usd, n.price_usd) / 5))} ${pct(n.have_usd, n.price_usd)}%</span>` : `<span>Paid for parts</span><span>${s.wallet.paid_usd ? `$${cash(s.wallet.paid_usd)}` : 'Nothing yet'}</span>`}</div>
            <dl class="quad">
              <div><dt>Height</dt><dd>${or(b.height_m, ' m')}</dd></div>
              <div><dt>Mass</dt><dd>${or(b.mass_kg, ' kg')}</dd></div>
              <div><dt>Reach</dt><dd>${or(b.reach_m, ' m')}</dd></div>
              <div><dt>Joints</dt><dd>${b.joints}</dd></div>
            </dl>
          </div>
        </div>
        <div class="cell c" style="--d:.15s"><span>${icons.train}</span><div><h3 class="ln" style="--d:.15s"><span>It trains</span></h3><p class="fade" style="--d:.3s">Every version of the body learns to stand and walk in simulation first. A motor that cannot hold it there is not bought.</p></div></div>
        <div class="cell e" style="--d:.2s"><span>${icons.buy}</span><div><h3 class="ln" style="--d:.2s"><span>It buys</span></h3><p class="fade" style="--d:.35s">When the wallet can pay for a part, it writes the order. People fit it, and LamportOS learns the new body.</p></div></div>
      </section>

      <section class="sec think" data-r="think">
        <div class="cell nol"><span class="label">Thinking now</span><p class="now" data-live-now></p><p class="doing" data-live-doing>${esc(doing(s))}</p><span class="dim">Grey cells in the drawing above are parts it has not bought. The lit outline is what it is working on.</span></div>
        <div class="cell" style="padding:0">
          <ul class="log">${s.journal.slice(0, 3).map(entry).join('') || `<li>${none('Nothing written yet.')}</li>`}</ul>
          <a class="more" href="/mind" data-link>Everything it thinks <span>→</span></a>
        </div>
      </section>

      ${photos.length ? `
      <section class="sec drawnp sight" data-r="sight">
        <div class="cell nol">
          <span class="label">What it has seen</span>
          <p class="dim">Photographs of real things, taken at Lamport and put before Instar. What it says it sees is beside each one, as it wrote it.</p>
          <ul class="views">${photos.map((p, i) => `<li data-shown="${i}" tabindex="0"${p === up ? ' class="on"' : ''}><span>${esc(p.title)}</span><em>${day(p.at)}</em></li>`).join('')}</ul>
        </div>
        <div class="cell plate" style="--d:.08s">
          <a class="shot" href="/photos/${esc(up.file)}" target="_blank" rel="noopener" style="--ar:${Number(up.ar) || 1.25}"><img src="/photos/${esc(up.file)}" alt="${esc(up.title)}" /></a>
          <div class="says"><span class="label" id="sawwhen">${up.said ? `Instar, ${ago(up.said_at)}` : 'Instar'}</span><p class="said${up.said ? '' : ' not'}" id="sawsaid">${seen(up)}</p><p class="dim" id="sawwhat">${esc(up.text)}</p></div>
        </div>
      </section>` : ''}

      <section class="sec money" data-r="money">
        <span class="label">Where the money goes</span>
        <div class="split">${Array.from({ length: 50 }, (_, i) => `<i${i >= s.wallet.split.body / 2 ? ' class="b"' : ''}></i>`).join('')}</div>
        <div class="share">
          <div><b>${s.wallet.split.body}%</b><p>Instar. Parts, shipping, and what its mind costs to run.</p></div>
          <div><b>${s.wallet.split.buyback}%</b><p>Buys back $LAMPORT.</p></div>
        </div>
        <p class="fine">Every payment in and out is on the wallet page, with its transaction.</p>
      </section>

      <section class="sec" data-r="stages">
        <span class="label">Four instars</span>
        <div class="stages" style="margin-top:18px">
          ${stage(0, 'A mind and nothing else', 'A wallet, this page and the ability to read. It works out how tall it can afford to be.')}
          ${stage(1, 'A body in simulation', 'It builds the humanoid in simulation and trains it to stand and walk before a single part is bought.')}
          ${stage(2, 'The first parts', 'Parts arrive one at a time and are photographed for it. A part turns solid white the day it is in hand.')}
          ${stage(3, 'A body that walks', 'Every new part is learned on the real robot. What breaks stays on the page.')}
        </div>
      </section>

      <footer class="sec foot">
        <span>An instar is the stage of an insect between two molts.</span>
        <nav><a href="https://lamportrobotics.com">Lamport Robotics</a><a href="https://github.com/Lamport-Robotics/lamport-os">LamportOS</a><a href="/rules" data-link>Rules</a></nav>
      </footer>`;
    },
    ready: (s) => {
      const hero = page.querySelector('.hero');
      const boot = page.querySelector('.boot');
      if (first) {
        // the way in: the figures count up, the panel leaves, the line rises
        hero.removeAttribute('data-r');
        setTimeout(() => {
          boot.classList.add('on');
          boot.querySelectorAll('[data-scr]').forEach((el) => scramble(el, 1100));
        }, 250);
        setTimeout(() => hero.querySelector('h1').classList.add('in'), 1250);
        setTimeout(() => boot.classList.add('out'), 2300);
        setTimeout(() => hero.querySelector('.hero-say').classList.add('in'), 2700);
        setTimeout(() => hero.querySelector('.alive').classList.add('in'), 2500);
        setTimeout(() => hero.querySelector('.seed').classList.add('in'), 3400);
      } else {
        boot.remove();
        hero.querySelector('.alive').classList.add('in');
        hero.querySelector('.seed').classList.add('in');
      }
      const body = alive(hero.querySelector('.alive canvas'), { wake: first ? 3300 : 0 });
      body.think(s.mind === 'thinking');
      figs.push(body);
      page.querySelectorAll('.stages .fig').forEach((el) => mount(el, { step: Number(el.dataset.step), unit: cell() * 2 }));
      mount(page.querySelector('.fig.main'), { hover: true });
      const frame = page.querySelector('.sight .shot');
      if (frame) {
        const img = frame.querySelector('img');
        const show = (i) => {
          if (i === shown) return;
          shown = i;
          const p = s.photos[i];
          page.querySelectorAll('.sight .views li').forEach((li, k) => li.classList.toggle('on', k === i));
          frame.classList.add('swap');
          const next = new Image();
          next.onload = () => {
            if (shown !== i) return; // another one was asked for while this loaded
            frame.style.setProperty('--ar', Number(p.ar) || 1.25);
            frame.href = img.src = next.src;
            img.alt = p.title;
            page.querySelector('#sawwhen').textContent = p.said ? `Instar, ${ago(p.said_at)}` : 'Instar';
            page.querySelector('#sawsaid').textContent = p.said || 'It has not looked at this one yet.';
            page.querySelector('#sawsaid').classList.toggle('not', !p.said);
            page.querySelector('#sawwhat').textContent = p.text;
            frame.classList.remove('swap');
          };
          next.src = `/photos/${p.file}`;
        };
        page.querySelectorAll('.sight .views li').forEach((li) => {
          li.addEventListener('click', () => show(Number(li.dataset.shown)));
          li.addEventListener('keydown', (ev) => (ev.key === 'Enter' || ev.key === ' ') && (ev.preventDefault(), show(Number(li.dataset.shown))));
        });
      }
      return {
        money: (el) => el.querySelectorAll('.split i').forEach((c, i) => setTimeout(() => c.classList.add('on'), 200 + i * 22)),
        think: (el) => type(el.querySelector('.now'), thinking(s)),
      };
    },
  },

  '/mind': {
    band: 4,
    html: (s) => `
      <section class="head in"><h1>${lines('Everything it thinks', 'Nothing edited')}</h1><p class="fade">Every number links to the page it was read on and the day it was read. Point at a thought to see which part of the body it was about.</p></section>
      <section class="mind">
        <aside class="cell nol in"><span class="label">Thinking now</span><p class="now" data-live-now></p><p class="doing" data-live-doing>${esc(doing(s))}</p>${fig('main')}<span class="dim">${esc(s.stage.title)}. Instar ${s.stage.n}${s.stage.since ? `, since ${day(s.stage.since)}` : ''}.</span>
          ${(s.plan || []).length ? `<span class="label push">Its plan</span><ol class="plan">${plan(s)}</ol>` : ''}
          <span class="label push">What it just did</span><ul class="feed" data-live-feed>${feed(s) || `<li>${none('Nothing yet.')}</li>`}</ul></aside>
        <ul class="log">${s.journal.map(entry).join('') || `<li>${none('Nothing written yet. Its first thought will be here.')}</li>`}</ul>
      </section>`,
    ready: (s) => {
      mount(page.querySelector('.fig.main'), { hover: true });
      type(page.querySelector('.now'), thinking(s));
    },
  },

  '/body': {
    band: 3,
    html: (s) => {
      const b = s.body;
      const t = s.training;
      const skill = (k) => `<li><div><b>${esc(k.name)}</b>${k.result ? `<span>${esc(k.result)}</span>` : ''}</div><em class="chip ${k.state === 'done' ? 'w' : k.state === 'next' ? 'q' : ''}">${SKILL[k.state] || esc(k.state)}</em></li>`;
      const round = (v, i, all) => !t.curve ? '' : `<div class="bar${i === all.length - 1 ? ' today' : ''}"><span>${i === all.length - 1 ? `${v} ${esc(t.curve.unit)}` : ''}</span><div class="stack">${Array.from({ length: Math.max(1, v) }, (_, k) => `<i style="--k:${k + i}"></i>`).join('')}</div><span>${i + 1}</span></div>`;
      const load = (l) => {
        const on = l.used == null ? 0 : Math.round(l.used * 20);
        return `<li${about(l.parts)} title="${esc(l.pose)}"><span>${esc(l.joint)}</span><span class="cells">${Array.from({ length: 24 }, (_, i) => `<i class="${i < on ? (i >= 20 ? 'over' : 'on') : ''}${i === 20 ? ' mark' : ''}"></i>`).join('')}</span><b class="${l.used > 1 ? 'hot' : ''}">${l.used == null ? `${l.need_nm} N m` : `${Math.round(l.used * 100)}%`}</b></li>`;
      };
      const shot = drawn && drawn.views && (drawn.views[view] || drawn.views[0]);
      const row = (p) => `<li data-parts="${esc(p.id)}"><span>${esc(p.name)}</span><em class="chip ${p.status === 'planned' ? 'q' : p.status === 'arrived' ? 'w' : ''}">${p.status === 'partly' ? `${p.have} of ${p.need} ordered` : STATUS[p.status] || esc(p.status)}</em></li>`;
      return `
      <section class="bodyp in">
        <div class="cell nol">
          <h1>${b.parts.length ? lines('Body', `Version ${esc(b.version)}`) : lines('No body', 'yet')}</h1>
          <p class="dim fade">${esc(b.note) || 'It has not designed one. When it does, every part will be listed here with what it costs and why it was chosen.'}</p>
          <div class="seg"><button class="on" data-layer="planned">Planned</button><button data-layer="ordered">Ordered</button><button data-layer="learned">Learned</button></div>
          <dl class="nums push">
            <div><dt>Height</dt><dd>${or(b.numbers.height_m, ' m')}</dd></div>
            <div><dt>Mass</dt><dd>${or(b.numbers.mass_kg, ' kg')}</dd></div>
            <div><dt>Reach</dt><dd>${or(b.numbers.reach_m, ' m')}</dd></div>
            <div><dt>Joints</dt><dd>${b.numbers.joints}</dd></div>
          </dl>
          ${b.numbers.learned ? `<span class="dim">LamportOS: ${esc(b.numbers.learned)}.</span>` : ''}
        </div>
        <div class="cell stagefig"><span class="label">${b.parts.length ? `${esc(b.view || 'Side view')}. One cell is ${b.cell_mm || 12.5} mm.` : 'Nothing to draw yet'}</span>${fig('main')}<span class="dim" id="pointed">${b.parts.length ? 'Point at a part.' : 'One cell. That is all of it so far.'}</span></div>
        <div class="cell">
          <span class="label">${b.numbers.ordered || 0} of ${b.numbers.parts} parts ordered${b.numbers.owned ? `, ${b.numbers.owned} arrived` : ''}</span>
          ${b.parts.length ? `<ul class="parts">${b.parts.map(row).join('')}</ul>` : none('No parts chosen yet.')}
          ${b.versions.length ? `<span class="label push">Why this body</span>${b.versions.map((v) => `<p class="dim">${esc(v.why)}</p>`).join('')}` : ''}
        </div>
      </section>
      ${shot ? `
      <section class="sec drawnp" data-r="drawn">
        <div class="cell nol">
          <span class="label">As drawn at real size${drawn.at ? `, ${day(drawn.at)}` : ''}</span>
          <p class="dim">${esc(drawn.note)}</p>
          <dl class="nums">${(drawn.numbers || []).map(([k, v]) => `<div><dt>${esc(k)}</dt><dd>${esc(v)}</dd></div>`).join('')}</dl>
          <ul class="views">${drawn.views.map((v, i) => `<li data-view="${i}" tabindex="0"${v === shot ? ' class="on"' : ''}><span>${esc(v.name)}</span><em>${String(i + 1).padStart(2, '0')}</em></li>`).join('')}</ul>
        </div>
        <div class="cell plate" style="--d:.08s">
          <a class="shot" href="/drawn/${esc(shot.file)}" target="_blank" rel="noopener" style="--ar:${Number(shot.ar) || 0.8}"><img src="/drawn/${esc(shot.file)}" alt="${esc(shot.what)}" /></a>
          <p class="dim" id="viewed">${esc(shot.what)}</p>
        </div>
      </section>` : ''}
      ${t ? `
      <section class="sec train" data-r="train">
        <div class="cell nol">
          <span class="label">Trained in simulation</span>
          <p class="dim">${esc(t.note)}</p>
          <ul class="skills">${t.skills.map(skill).join('')}</ul>
          ${t.skills.some((k) => k.state === 'done' && /walk/i.test(k.name)) ? '<a class="more" href="/sim" data-link>Watch it walk</a>' : ''}
        </div>
        <div class="cell" style="--d:.08s">
          <span class="label">What it has asked Lamport for</span>
          ${(s.asks || []).length ? `<ul class="skills">${s.asks.map((a) => `<li><div><b>${esc(a.what)}</b><span>${esc(a.result || a.why)}</span>${proof(a)}</div><em class="chip ${a.state === 'asked' ? 'q' : ''}">${{ asked: 'Waiting', funded: 'Paid for', ordered: 'Ordered', arrived: 'Arrived' }[a.state] || esc(a.state)}</em></li>`).join('')}</ul>` : none('Nothing yet. It asks for a simulation when a whole body is chosen, and for a part when it can pay for it.')}
        </div>
        <div class="cell" style="--d:.16s">
          <span class="label">Load on each joint, standing still</span>
          ${t.loads.length ? `<ul class="loads">${t.loads.map(load).join('')}</ul><p class="dim">${esc(t.loads_note)}</p>` : none('Not worked out yet for this body.')}
        </div>
      </section>` : ''}`;
    },
    ready: (s) => {
      const names = new Map(s.body.parts.map((p) => [p.id, p.name]));
      const said = page.querySelector('#pointed');
      const f = mount(page.querySelector('.fig.main'), {
        onHover: (id) => {
          f.light(id);
          said.textContent = id ? names.get(id) : s.body.parts.length ? 'Point at a part.' : '';
          page.querySelectorAll('.parts li').forEach((li) => li.classList.toggle('on', li.dataset.parts === id));
        },
      });
      const frame = page.querySelector('.shot');
      if (frame) {
        const img = frame.querySelector('img');
        const show = (i) => {
          if (i === view) return;
          view = i;
          const v = drawn.views[i];
          page.querySelectorAll('.views li').forEach((li, k) => li.classList.toggle('on', k === i));
          frame.classList.add('swap');
          if (frame.getBoundingClientRect().top < 0) frame.scrollIntoView({ behavior: 'smooth', block: 'center' }); // on a phone the list is under the picture
          const next = new Image();
          next.onload = () => {
            if (view !== i) return; // another one was asked for while this loaded
            frame.style.setProperty('--ar', Number(v.ar) || 0.8);
            frame.href = img.src = next.src;
            img.alt = v.what;
            page.querySelector('#viewed').textContent = v.what;
            frame.classList.remove('swap');
          };
          next.src = `/drawn/${v.file}`;
        };
        page.querySelectorAll('.views li').forEach((li) => {
          li.addEventListener('click', () => show(Number(li.dataset.view)));
          li.addEventListener('keydown', (ev) => (ev.key === 'Enter' || ev.key === ' ') && (ev.preventDefault(), show(Number(li.dataset.view))));
        });
      }
      page.querySelectorAll('[data-layer]').forEach((btn) =>
        btn.addEventListener('click', () => {
          page.querySelectorAll('[data-layer]').forEach((x) => x.classList.toggle('on', x === btn));
          f.layer(btn.dataset.layer);
        }),
      );
    },
  },

  '/sim': {
    band: 3,
    html: () => simHtml(lines),
    ready: () => {
      figs.push(simStart(page));
    },
  },

  '/code': {
    band: 5,
    html: (s) => {
      const files = s.code || [];
      const open = files.find((f) => f.path === picked) || files[0];
      const kept = open && code.files.find((f) => f.path === open.path);
      const runs = (s.asks || []).filter((a) => a.kind === 'bench');
      const total = files.reduce((n, f) => n + f.lines, 0);
      const file = (f) => `<li data-file="${esc(f.path)}"${f.path === open.path ? ' class="on"' : ''}><div><b>${esc(f.path)}</b><span>${esc(f.why)}</span></div><em class="chip q">v${f.n}</em></li>`;
      const src = (text) => text.replace(/\n$/, '').split('\n').map((l) => `<span${/^\s*(#|<!--)/.test(l) ? ' class="c"' : ''}>${esc(l) || ' '}</span>`).join('');
      const read = (s.reviews || []).filter((v) => open && v.path === open.path);
      const past = (v) => `<li><span>${esc(v.why)}</span><em class="chip q">v${v.n}, ${ago(v.at)}</em></li>`;
      return `
      <section class="head in"><h1>${lines('The code for its body', 'Written by Instar')}</h1><p class="fade">Programs for the parts on its bench, and the model of its body for simulation. Instar writes every line. A person at Lamport runs a program once the part is on the bench.</p></section>
      <section class="code">
        <aside class="cell nol in">
          <span class="label">${files.length ? `${files.length} ${files.length === 1 ? 'file' : 'files'}, ${total} lines` : 'Nothing written yet'}</span>
          ${files.length ? `<ul class="files">${files.map(file).join('')}</ul>` : none('Its first program is the one that will move its knee motor.')}
          ${runs.length ? `<span class="label">Asked to be run on the bench</span><ul class="skills">${runs.map((a) => `<li><div><b>${esc(a.path)}</b><span>${esc(a.result || a.why)}</span></div><em class="chip ${a.state === 'asked' ? 'q' : ''}">${a.state === 'asked' ? 'Waiting' : esc(a.state)}</em></li>`).join('')}</ul>` : ''}
          <a class="more" href="https://github.com/Lamport-Robotics/instar/tree/main/written" target="_blank" rel="noopener">The same files on GitHub <span>→</span></a>
        </aside>
        <div class="cell in view">
          ${open ? `
          <header><span class="label">${esc(open.path)}</span><span class="dim">${open.lines} lines. Version ${open.n}, changed ${ago(open.at)}.</span></header>
          <pre class="source">${kept ? src(kept.text) : ''}</pre>
          ${read.length ? `<span class="label">Read at Lamport</span>${read.map((v) => `<p class="dim">Version ${v.n}, ${ago(v.at)}. ${esc(v.note || '')}</p><ol class="read">${v.points.map((p) => `<li>${esc(p)}</li>`).join('')}</ol>`).join('')}` : ''}
          ${kept && kept.log.length > 1 ? `<span class="label">How it changed</span><ul class="past">${kept.log.map(past).join('')}</ul>` : ''}` : none('When it writes a file, the whole of it is shown here, line by line.')}
        </div>
      </section>`;
    },
    ready: () => {
      readCode();
      page.querySelectorAll('[data-file]').forEach((li) =>
        li.addEventListener('click', () => {
          picked = li.dataset.file;
          soft();
          window.scrollTo(0, Math.min(window.scrollY, page.querySelector('.code').offsetTop));
        }),
      );
    },
  },

  '/wallet': {
    band: 4,
    html: (s) => {
      const w = s.wallet;
      const n = w.next;
      const days = w.days || [];
      const most = Math.max(0.01, ...days.map((d) => d.rewards_sol));   // the best day is 18 blocks tall, the rest are drawn against it
      const bar = (d, i) => `<div class="bar${i === days.length - 1 ? ' today' : ''}"><span>${d.rewards_sol.toFixed(2)}</span><div class="stack">${Array.from({ length: Math.max(1, Math.round((d.rewards_sol / most) * 18)) }, (_, k) => `<i style="--k:${k + i * 2}"></i>`).join('')}</div><span>${day(d.day + 'T00:00:00Z').split(' ')[0]}</span></div>`;
      const wish = (x) => `
        <li${about(x.parts)}>
          <div><b>${esc(x.part)}</b><span>${esc(x.detail)}</span></div>
          <span>${x.price_usd == null ? 'No price yet' : `$${usd(x.have_usd)} / $${usd(x.price_usd)}`}</span>
          <em class="chip ${x.status === 'saving' ? '' : 'q'}">${STATUS[x.status] || esc(x.status)}</em>
          ${sources(x.sources || [x.source])}
        </li>`;
      const orders = s.orders || [];
      const placed = orders.filter((o) => o.state === 'ordered' || o.state === 'arrived').length;
      const b = s.body.numbers;
      const order = (o) => `
        <li${about(o.parts)}>
          <div><b>${esc(o.what)}</b><span>${day(o.at)}${o.url ? `, ${esc(o.url.split('/')[2].replace(/^www\./, ''))}` : ''}</span></div>
          <span>${o.price_usd == null ? '' : `$${usd(o.price_usd)}`}</span>
          <em class="chip ${o.state === 'ordered' || o.state === 'arrived' ? '' : 'q'}">${ORDER[o.state] || esc(o.state)}</em>
        </li>`;
      const paid = (l) => (/^Paid: .*, ([\d,]+) USDC$/.exec(l.what) || [])[1]; // dollars sent on: the SOL on that row is only the network fee
      const led = (l) => `<tr class="${l.dir}"><td>${day(l.at)}</td><td>${esc(l.what)}</td><td>${paid(l) ? `−${paid(l)} USDC` : `${l.dir === 'in' ? '+' : '−'}${sol(l.sol)} SOL`}</td><td>${l.tx ? `<a class="more" href="https://solscan.io/tx/${esc(l.tx)}" target="_blank" rel="noopener">tx</a>` : ''}</td></tr>`;
      return `
      <section class="head in"><h1>${lines(`<span data-live="sol">${sol(w.sol)}</span> SOL and <span data-live="usdc">${usd(w.usdc)}</span> USDC`, n ? `$${usd(n.price_usd - n.have_usd)} to go for the ${esc(n.part.toLowerCase())}` : w.paid_usd ? `$${cash(w.paid_usd)} paid for parts so far` : 'Nothing chosen to buy yet')}</h1><p class="fade">This is all the money Instar has. Rewards arrive in SOL. The price of SOL moves and the price of a motor does not, so SOL is swapped into USDC and the wallet holds both. Every payment in and out is listed below with its transaction.</p></section>
      <section class="bento" data-r="bento">
        <div class="cell nol s5"><span class="label">Rewards by day, SOL</span><div class="bars">${days.map(bar).join('')}</div></div>
        <div class="cell s3">
          <span class="label">The split</span>
          <div class="mini-split">${Array.from({ length: 10 }, (_, i) => `<i${i >= w.split.body / 10 ? ' class="b"' : ''}></i>`).join('')}</div>
          <div class="pair"><div><b>${w.split.body}%</b><span>Instar</span></div><div style="text-align:right"><b class="hot">${w.split.buyback}%</b><span>$LAMPORT buyback</span></div></div>
          ${w.buyback_owed_sol ? `<span class="hot">${sol(w.buyback_owed_sol)} SOL here is waiting to be bought back.</span>` : ''}
        </div>
        <div class="cell s4">
          <span class="label">Paid for parts</span>
          <div class="ticket">
            <div>
              <span class="up">From the wallet, to the body</span>
              <div class="route"><span>$${cash(w.paid_usd)}</span><i></i><em></em><i></i><span>${placed} ${placed === 1 ? 'order' : 'orders'}</span></div>
              <b style="font-weight:400">${w.payments ? `Sent to its card in ${w.payments} ${w.payments === 1 ? 'payment' : 'payments'}` : 'Nothing paid yet'}</b>
            </div>
            <div class="stub">
              <div><span class="up">Parts ordered</span>${b.ordered || 0} of ${b.parts}</div>
              <div><span class="up">Motors ordered</span>${b.motors_ordered || 0} of ${b.motors || b.joints}</div>
              <div><span class="up">Progress</span>${cells(14, b.parts ? Math.round(((b.ordered || 0) * 14) / b.parts) : 0)}</div>
            </div>
          </div>
        </div>
        <div class="cell nol s7">${orders.length ? `<span class="label">What it has bought</span><ul class="wish">${orders.map(order).join('')}</ul>` : `<span class="label">What it is saving for</span>${s.wishlist.length ? `<ul class="wish">${s.wishlist.map(wish).join('')}</ul>` : none('Nothing on the list yet. It has to design a body first.')}`}</div>
        <div class="cell s5"><span class="label">${orders.length ? 'Where it goes on the body' : 'What that buys'}</span>${fig('main')}<span class="dim">Point at a line on the left.</span></div>
        <div class="cell nol s12">
          <span class="label">Every payment</span>
          <p class="addr">${w.address ? `Wallet <a class="more" href="https://solscan.io/account/${esc(w.address)}" target="_blank" rel="noopener">${esc(w.address)}</a>` : 'The wallet address appears here when the token is live.'}</p>
          ${w.rate && w.rate.usd ? `<p class="addr">SOL is counted at $${w.rate.usd} for one SOL, read from <a class="more" href="${esc(w.rate.source)}" target="_blank" rel="noopener">Coinbase</a> at ${clock(w.rate.at)} UTC.</p>` : ''}
          <p class="addr">${w.token ? `Token <a class="more" href="https://pump.fun/coin/${esc(w.token)}" target="_blank" rel="noopener">${esc(w.token)}</a>` : 'The token is not open yet.'}</p>
          ${(w.payees || []).length ? `<p class="addr">It may pay only: ${w.payees.map((p) => `${esc(p.name)} <a class="more" href="https://solscan.io/account/${esc(p.address)}" target="_blank" rel="noopener">${esc(p.address)}</a>`).join(', ')}</p>` : ''}
          ${w.ledger.length ? `<table class="ledger"><tbody>${w.ledger.map(led).join('')}</tbody></table>` : none('No payments yet.')}
        </div>
      </section>`;
    },
    ready: () => {
      mount(page.querySelector('.fig.main'), {});
      page.querySelector('.fig.main').style.flex = '1';
      page.querySelector('.fig.main').style.minHeight = '220px';
    },
  },

  '/ideas': {
    band: 4,
    html: (s) => {
      const idea = (x) => `
        <li>
          <header><span>${esc(x.from)}</span><time>${ago(x.at)}</time><em class="chip ${x.status === 'adopted' ? '' : 'q'}">${IDEA[x.status] || esc(x.status)}</em></header>
          <p class="said">${esc(x.text)}</p>
          ${x.reply ? `<p class="reply">${esc(x.reply)}</p>` : ''}
        </li>`;
      return `
      <section class="head in"><h1>${lines('Tell it something', 'It decides alone')}</h1><p class="fade">Instar reads everything sent here. It answers the ones that change its mind, and the ones it turns down, and says why.</p></section>
      <section class="talk">
        <div class="cell nol in">
          <span class="label">Your idea</span>
          <form class="ask">
            <label><textarea name="text" maxlength="280" rows="4" placeholder="What should it be able to do?" required></textarea></label>
            <footer><span class="count">280</span><button class="go" type="submit">Send</button></footer>
          </form>
          <span class="sent" hidden></span>
          <span class="dim">It weighs ideas. It does not take orders.</span>
        </div>
        <div class="cell in"><ul class="ideas">${s.ideas.map(idea).join('') || `<li>${none('It has not read any ideas yet. Ones it has read appear here with its answer.')}</li>`}</ul></div>
      </section>`;
    },
    ready: () => {
      const form = page.querySelector('.ask');
      const text = form.querySelector('textarea');
      const note = page.querySelector('.sent');
      text.addEventListener('input', () => (form.querySelector('.count').textContent = 280 - text.value.length));
      form.addEventListener('submit', async (ev) => {
        ev.preventDefault();
        let ok = false;
        let said = 'Instar is not live yet, so this was not sent.';
        try {
          const r = await fetch('/api/ideas', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ text: text.value }) });
          if ((r.headers.get('content-type') || '').includes('json')) {
            const got = await r.json();
            ok = r.ok && got.ok;
            said = got.message || said;
          }
        } catch {}
        note.hidden = false;
        note.textContent = said;
        if (ok) text.value = '';
      });
    },
  },

  '/rules': {
    band: 4,
    html: () => {
      const rules = [
        ['I am becoming a humanoid', 'That one thing was set by the people who made me. How tall I am, which motors I use and which part comes first are mine to decide.'],
        ['No number without a source', 'Every price, torque and weight links to the page I read it on and the day I read it. What I only remember does not count.'],
        ['I do not hold my key', 'I ask for a payment. People at Lamport check it against these rules and sign it, and only to addresses listed on the wallet page.'],
        ['People are my hands, for now', 'I write the order. People at Lamport place it and fit the part. Buying my own hands is the first thing I am working towards.'],
        ['80 to my body, 20 to $LAMPORT', 'Of every creator reward, 80% is mine to spend on parts, shipping and what my mind costs to run. 20% buys back $LAMPORT.'],
        ['The token is not a share of me', 'It gives no claim on this robot or on anything it earns. It is how I am funded, and that is all it is.'],
        ['What breaks is shown', 'Wrong parts, burnt servos and bad decisions stay on the page.'],
      ];
      return `
      <section class="head in"><h1>${lines('What it lives by')}</h1><p class="fade">Seven rules, written in the first person. They do not change without a note in its mind.</p></section>
      <ol class="rules">${rules.map(([h, p], i) => `<li data-r style="--d:${i * 0.04}s"><h3 class="ln"><span>${h}</span></h3><p class="fade" style="--d:.12s">${p}</p></li>`).join('')}</ol>
      <footer class="foot"><span>Made by Lamport Robotics. Its body is learned with LamportOS, which is open source.</span><nav><a href="https://lamportrobotics.com">Lamport Robotics</a><a href="https://github.com/Lamport-Robotics/lamport-os">LamportOS</a></nav></footer>`;
    },
  },
};

function mount(el, opts) {
  const canvas = el && el.querySelector('canvas');
  if (!canvas) return null;
  const f = figure(canvas, state.body, { step: opts.step, unit: opts.unit || cell(), onHover: opts.onHover || (opts.hover ? (id) => f.light(id) : null) });
  if (opts.step === undefined) {
    f.attend(state.now.parts);
    f.main = true;
  }
  figs.push(f);
  return f;
}

const codeSig = (s) => (s.code || []).map((f) => `${f.path}:${f.n}`).join('|');

async function readCode() {
  const sig = codeSig(state);
  if (code.sig === sig) return;
  try {
    const got = await (await fetch('/api/code', { cache: 'no-store' })).json();
    code = { sig, files: got.files || [] };
    if (location.pathname === '/code') soft();
  } catch {}
}

async function readDrawn() {
  try {
    const got = await (await fetch('/drawn/drawn.json', { cache: 'no-store' })).json();
    if (!got.views || !got.views.length) return;
    drawn = got;
    if (state && location.pathname === '/body') soft();
  } catch {}
}

const lightAll = (ids) => figs.forEach((f) => f.main && f.light(ids));

function render() {
  if (!state) return;
  figs.forEach((f) => f.stop());
  figs = [];
  if (unwatch) unwatch();
  const path = views[location.pathname] ? location.pathname : '/';
  const v = views[path];
  document.body.dataset.page = path;
  page.innerHTML = v.html(state);
  window.scrollTo(0, 0);
  field.page(v.band, path.length * 7 + 1);
  const extra = (v.ready && v.ready(state)) || {};
  unwatch = watch(page, extra);
  document.querySelectorAll('.dock nav a').forEach((a) => a.classList.toggle('on', a.getAttribute('href') === path));
  page.querySelectorAll('[data-parts]').forEach((el) => {
    if (el.closest('.parts')) return; // the body page wires its own list
    el.addEventListener('pointerenter', () => lightAll(el.dataset.parts.split(',')));
    el.addEventListener('pointerleave', () => lightAll(null));
  });
  if (path === '/body') {
    page.querySelectorAll('.parts li').forEach((li) => {
      li.addEventListener('pointerenter', () => lightAll(li.dataset.parts));
      li.addEventListener('pointerleave', () => lightAll(null));
    });
  }
  first = false;
}

function tape(s) {
  const b = s.body.numbers;
  const n = s.wallet.next;
  const items = [
    ['Wallet', `${sol(s.wallet.sol)} SOL`],
    ['Dollars', `${usd(s.wallet.usdc)} USDC`],
    ['Rewards to date', `${sol(s.wallet.rewards_sol)} SOL`],
    ['Stage', `Instar ${s.stage.n}`],
    ['Body', s.body.parts.length ? `v${s.body.version}` : 'None yet'],
    ['Parts ordered', `${b.ordered || 0}/${b.parts}`],
    ...(b.owned ? [['Parts arrived', `${b.owned}/${b.parts}`]] : []),
    n ? ['Saving for', `${n.part} ${pct(n.have_usd, n.price_usd)}%`] : ['Paid for parts', s.wallet.paid_usd ? `$${cash(s.wallet.paid_usd)}` : 'Nothing yet'],
    ['Training', training((s.training || {}).skills || [])],
    ['Token', s.wallet.token ? 'live on pump.fun' : 'not open yet'],
    ['Last thought', s.journal.length ? ago(s.journal[0].at) : 'None yet'],
    ['Code written', (s.code || []).length ? `${s.code.reduce((n, f) => n + f.lines, 0)} lines` : 'None yet'],
    ['Ideas read', s.ideas.length],
    ['To its body', `${s.wallet.split.body}%`],
    ['To $LAMPORT', `${s.wallet.split.buyback}%`],
  ];
  const flag = { off: ['Mind', 'not switched on yet'], thinking: ['Mind', 'thinking now'] }[s.mind];
  const run = items.map(([k, v]) => `<span>${k}:<b>${esc(v)}</b></span>`).join('') + (flag ? `<span class="warn">${flag[0]}:<b>${flag[1]}</b></span>` : '');
  const el = document.getElementById('tape');
  if (el.dataset.run !== run) {
    el.dataset.run = run;
    el.innerHTML = run.repeat(4);
  }
}

function live() {
  if (!state) return;
  tape(state);
  document.querySelectorAll('[data-live="sol"]').forEach((el) => el.textContent !== sol(state.wallet.sol) && (el.textContent = sol(state.wallet.sol)));
  document.querySelectorAll('[data-live="usdc"]').forEach((el) => el.textContent !== usd(state.wallet.usdc) && (el.textContent = usd(state.wallet.usdc)));
  const note = document.getElementById('note');
  const said = state.mind === 'thinking' ? 'Thinking now' : '';
  note.hidden = !said;
  note.textContent = said;
  note.classList.toggle('on', state.mind === 'thinking');
  document.querySelectorAll('[data-live-doing]').forEach((el) => el.textContent !== doing(state) && (el.textContent = doing(state)));
  document.querySelectorAll('[data-live-feed]').forEach((el) => state.feed && state.feed.length && (el.innerHTML = feed(state)));
  figs.forEach((f) => f.main && f.attend(state.now.parts));
  figs.forEach((f) => f.think && f.think(state.mind === 'thinking'));
  document.querySelectorAll('[data-live-lit]').forEach((el) => (el.hidden = state.mind !== 'thinking'));
}

// what would make the page out of date: something new written, bought, asked or answered
const shape = (s) => [(s.journal[0] || {}).at, s.body.version, s.ideas.length, JSON.stringify(s.plan || []), (s.asks || []).map((a) => a.state + (a.kast || '')).join(), codeSig(s), (s.reviews || []).length, s.wallet.token, (s.wishlist || []).map((w) => w.status + w.price_sol).join(), (s.orders || []).map((o) => o.state).join(), s.body.numbers.ordered, s.body.numbers.owned, s.stage.n, (s.photos || []).map((p) => p.id + (p.said ? 1 : 0)).join(), s.wallet.paid_usd].join('|');

function soft() {
  const y = window.scrollY;
  const was = first;
  render();
  window.scrollTo(0, y);
  first = was;
  page.querySelectorAll('[data-r]').forEach((el) => el.classList.add('in'));
}

async function load() {
  try {
    const next = await (await fetch('/api/state', { cache: 'no-store' })).json();
    const was = state;
    state = next;
    live();
    if (!was) {
      render();
      requestAnimationFrame(() => document.body.classList.remove('cold'));
    } else if (shape(was) !== shape(next) && location.pathname !== '/sim') {
      // the simulation page shows nothing from the state, and drawing it again would stand the walk back at its start
      const box = page.querySelector('textarea');
      if (!(box && (box.value || document.activeElement === box))) soft();
    } else if (was.now.text !== next.now.text) {
      page.querySelectorAll('.now').forEach((el) => type(el, thinking(next)));
    }
  } catch {}
  setTimeout(load, state && state.mind === 'thinking' ? 4000 : 15000);
}

document.addEventListener('click', (ev) => {
  const copy = ev.target.closest('[data-copy]');
  if (copy) {
    const said = () => {
      const was = copy.textContent;
      copy.textContent = 'Copied';
      setTimeout(() => (copy.textContent = was), 1100);
    };
    const pick = () => {
      // where the browser will not hand over the clipboard: select the address so one key copies it
      const r = document.createRange();
      r.selectNodeContents(copy);
      const sel = getSelection();
      sel.removeAllRanges();
      sel.addRange(r);
      try {
        if (document.execCommand('copy')) said();
      } catch {}
    };
    if (navigator.clipboard?.writeText) navigator.clipboard.writeText(copy.dataset.copy).then(said, pick);
    else pick();
    return;
  }
  const a = ev.target.closest('a[data-link]');
  if (!a || ev.metaKey || ev.ctrlKey || ev.shiftKey) return;
  ev.preventDefault();
  const to = a.getAttribute('href');
  if (to === location.pathname) return window.scrollTo({ top: 0, behavior: 'smooth' });
  wipe.run(() => {
    history.pushState(null, '', to);
    render();
  });
});
document.querySelectorAll('.dock nav a, .go').forEach((a) => a.addEventListener('pointerenter', () => scramble(a, 320)));
window.addEventListener('popstate', () => wipe.run(render));

load();
readDrawn();
