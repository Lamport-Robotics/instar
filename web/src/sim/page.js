// The simulation page: the model it wrote of its body, walking with the walk it learned, in the
// visitor's browser. This file is the page and its controls. The physics (walk.js) and the picture
// (stage.js) are only fetched when the page is opened.
import xml from '../../../trained/walk-capped/instar.xml?raw';
import report from '../../../trained/walk-capped/report.json';
import walkUrl from '../../../trained/walk-capped/policy.json?url';

const still = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
const touch = window.matchMedia('(pointer: coarse)').matches;
const SPEEDS = [0.15, 0.3, 0.45];
const FORCES = [20, 40, 80];
const HELD = 0.6; // the knee and ankle are kept to this share of their peak torque
const JOINTS = [['hip', 1], ['knee', HELD], ['ankle', HELD]];
const HINT = touch ? 'Drag sideways to walk round it.' : 'Drag to walk round it.';
const REPO = 'https://github.com/Lamport-Robotics/instar/tree/main/trained/walk-capped';

const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
const million = (n) => `${Math.round(n / 1e6)} million`;
const bars = (limit) => Array.from({ length: 24 }, (_, i) => `<i class="${i === Math.round(limit * 20) ? 'mark' : ''}"></i>`).join('');

export function simHtml(lines) {
  const walks = report.walks || [];
  const measured = walks.map((w) => `${w.forward_m.toFixed(2)} m at ${w.asked_mps.toFixed(2)} m/s`).join(', ');
  const fell = walks.some((w) => w.fell_at_s !== null);
  return `
  <section class="simp in">
    <div class="cell nol">
      <h1>${lines('It walks', 'in simulation')}</h1>
      <p class="dim fade">The model it wrote of its own body, moved by the walk it learned. Nothing is replayed. The physics runs in your browser, and fifty times a second its walk decides what the legs do next.</p>
      <div class="ctl fade" style="--d:.1s">
        <span class="label">Speed it is asked for, m/s</span>
        <div class="seg">${SPEEDS.map((v) => `<button data-speed="${v}"${v === 0.3 ? ' class="on"' : ''}>${v.toFixed(2)}</button>`).join('')}</div>
      </div>
      <div class="ctl fade" style="--d:.16s">
        <span class="label">Push it</span>
        <div class="simrow"><div class="seg">${FORCES.map((f) => `<button data-force="${f}"${f === 40 ? ' class="on"' : ''}>${f} N</button>`).join('')}</div><button class="go" data-push disabled>Push</button></div>
        <span class="dim">Or ${touch ? 'tap' : 'click'} its body. The push lands on its chest for a tenth of a second, from where you are standing.</span>
      </div>
      <div class="simrow push"><button class="more" data-pause disabled>${still ? 'Play' : 'Pause'}</button><button class="more" data-stand disabled>Stand it up again</button></div>
    </div>
    <div class="cell simstage">
      <span class="label">Simulation. Not built yet.</span>
      <div class="simview"><canvas aria-label="Instar's body walking in simulation"></canvas><p class="simnote">Loading its model and the physics.</p></div>
      <span class="dim" id="simsay">${HINT}</span>
    </div>
    <div class="cell">
      <span class="label">Right now</span>
      <dl class="nums">
        <div><dt>Time</dt><dd data-n="time">0.0 s</dd></div>
        <div><dt>Walked</dt><dd data-n="far">0.00 m</dd></div>
        <div><dt>Speed</dt><dd data-n="speed">0.00 m/s</dd></div>
        <div><dt>Lean</dt><dd data-n="lean">0°</dd></div>
      </dl>
      <span class="label">Motors, share of peak torque</span>
      <ul class="loads">${JOINTS.map(([j, limit]) => `<li data-load="${j}"><span>${j}</span><span class="cells">${bars(limit)}</span><b>0%</b></li>`).join('')}</ul>
      <p class="dim">The mark is the most each may give. Knee and ankle are held to ${HELD * 100}% of what the motor can do, while it learned and here.</p>
      <dl class="nums push">
        <div><dt>Pushes</dt><dd data-n="pushes">0</dd></div>
        <div><dt>Falls</dt><dd data-n="falls">0</dd></div>
      </dl>
    </div>
  </section>
  <section class="sec train simfacts" data-r="facts">
    <div class="cell nol">
      <span class="label">What is real here</span>
      <p class="dim">The model is version 4 of the one it wrote: 0.9 m, 15.96 kg, 22 joints, every motor with the torque and the speed from its maker's page. The engine is MuJoCo 3.17, the one the walk was measured in.</p>
      <p class="dim">The outside is the drawing of its body, laid over that model. The model's own shapes are plainer, so a sole can sit a few millimetres off the floor.</p>
      <p class="dim">It has changed its model since. This walk has not been learned again on the newer one.</p>
    </div>
    <div class="cell" style="--d:.08s">
      <span class="label">How it learned this</span>
      <dl class="nums">
        <div><dt>Steps taken</dt><dd>${million(report.learned_steps)}</dd></div>
        <div><dt>Copies at once</dt><dd>${Number(report.copies).toLocaleString('en-US')}</dd></div>
        <div><dt>Time</dt><dd>${report.learning_minutes} min</dd></div>
        <div><dt>On</dt><dd>${esc(report.gpu.replace(/^one /, '1 '))}</dd></div>
      </dl>
      <p class="dim">Learned on 20 December on a rented GPU. Measured afterwards over 20 seconds: ${esc(measured)}${fell ? '' : ', without a fall'}.</p>
      <a class="more" href="${REPO}" target="_blank" rel="noopener">The walk and its report</a>
    </div>
    <div class="cell" style="--d:.16s">
      <span class="label">What should it learn next</span>
      <form class="ask simask">
        <label><textarea name="text" maxlength="240" rows="3" placeholder="Turn on the spot. Climb a step. Get up after a fall." required></textarea></label>
        <footer><span class="count">240</span><button class="go" type="submit">Send</button></footer>
      </form>
      <span class="sent" hidden></span>
      <span class="dim">It reads these with its ideas. Every new movement costs it a rented GPU, so it picks.</span>
    </div>
  </section>`;
}

export function simStart(page) {
  const $ = (q) => page.querySelector(q);
  const box = $('.simview');
  const canvas = box.querySelector('canvas');
  const note = $('.simnote');
  const say = $('#simsay');
  const out = Object.fromEntries([...page.querySelectorAll('[data-n]')].map((el) => [el.dataset.n, el]));
  const loads = JOINTS.map(([j]) => {
    const li = $(`[data-load="${j}"]`);
    return { cells: [...li.querySelectorAll('i')], b: li.querySelector('b'), on: -1 };
  });
  const set = (el, text) => el.textContent !== text && (el.textContent = text);

  let stage = null;
  let walk = null;
  let gone = false;
  let raf = 0;
  let before = 0;
  let owed = 0; // seconds of physics not yet run
  let running = !still;
  let force = 40;
  let pushes = 0;
  let falls = 0;
  let origin = [0, 0];
  let downAt = null; // when it was seen to have fallen
  let shown = 0;
  let hush = 0; // when the line under the picture goes back to its hint
  const trail = []; // where it was over the last second, for its speed

  const tell = (text, ms = 2600) => {
    say.textContent = text;
    hush = performance.now() + ms;
  };

  function standUp() {
    walk.stand();
    const r = walk.root;
    origin = [r[0], r[1]];
    stage.jump(r[0], r[1]);
    trail.length = 0;
    downAt = null;
    owed = 0;
  }

  function push() {
    if (!walk || walk.fell !== null) return;
    const [fx, fy] = stage.facing();
    walk.push(fx * force, fy * force);
    stage.flash();
    pushes += 1;
    if (!running) play(true);
    tell(`Pushed with ${force} N.`);
  }

  function play(on) {
    running = on;
    $('[data-pause]').textContent = on ? 'Pause' : 'Play';
    before = 0;
  }

  function numbers(now) {
    const r = walk.root;
    const t = walk.seconds;
    trail.push([t, r[0], r[1]]);
    while (trail.length > 2 && t - trail[0][0] > 1) trail.shift();
    const a = trail[0];
    const speed = trail.length > 1 && t > a[0] ? Math.hypot(r[0] - a[1], r[1] - a[2]) / (t - a[0]) : 0;
    set(out.time, `${t.toFixed(1)} s`);
    set(out.far, `${Math.hypot(r[0] - origin[0], r[1] - origin[1]).toFixed(2)} m`);
    set(out.speed, `${speed.toFixed(2)} m/s`);
    set(out.lean, `${Math.round(walk.tilt)}°`);
    set(out.pushes, String(pushes));
    set(out.falls, String(falls));
    const used = walk.used;
    loads.forEach((l, k) => {
      const on = Math.round(used[k] * 20);
      if (on !== l.on) {
        l.on = on;
        l.cells.forEach((c, i) => c.classList.toggle('on', i < on));
      }
      set(l.b, `${Math.round(used[k] * 100)}%`);
    });
    if (hush && now > hush) {
      hush = 0;
      say.textContent = HINT;
    }
  }

  function frame(now) {
    raf = requestAnimationFrame(frame);
    const dt = before ? Math.min(0.12, (now - before) / 1000) : 0; // a slow screen still gets real time, down to eight frames a second
    before = now;
    if (running) {
      owed += dt;
      const n = Math.floor(owed / walk.dt);
      owed -= n * walk.dt;
      for (let i = 0; i < n; i++) walk.tick();
      if (walk.fell !== null && downAt === null) {
        downAt = walk.seconds;
        falls += 1;
        tell(`It fell after ${walk.fell.toFixed(1)} s. Standing it up again.`, 4200);
      }
      if (downAt !== null && walk.seconds - downAt > 2.4) standUp();
    }
    const r = walk.root;
    stage.pose(r, walk.angle);
    stage.follow(r[0], r[1], dt || 0.016);
    stage.draw(now / 1000);
    // a phone that takes too long over each picture is given fewer pixels to draw
    if (touch && dt) {
      slow = dt > 0.034 ? slow + 1 : Math.max(0, slow - 2);
      if (slow > 90) {
        slow = 0;
        stage.lighter();
      }
    }
    if (now - shown > 100) {
      shown = now;
      numbers(now);
    }
  }

  // the picture: a drag turns the view, a click on the body pushes it
  let held = null;
  let asked = 0;
  let slow = 0;
  const onDown = (ev) => {
    held = { x: ev.clientX, y: ev.clientY, moved: 0, touch: ev.pointerType === 'touch' };
    canvas.setPointerCapture?.(ev.pointerId);
  };
  const onMove = (ev) => {
    if (!held || !stage) {
      // is the pointer on its body: asked a few times a second, not on every move
      if (stage && ev.pointerType !== 'touch' && ev.timeStamp - asked > 90) {
        asked = ev.timeStamp;
        canvas.style.cursor = over(ev) ? 'pointer' : 'grab';
      }
      return;
    }
    const dx = ev.clientX - held.x;
    const dy = ev.clientY - held.y;
    held.x = ev.clientX;
    held.y = ev.clientY;
    held.moved += Math.abs(dx) + Math.abs(dy);
    stage.turn(dx, held.touch ? 0 : dy); // on a phone an up or down drag scrolls the page
  };
  const over = (ev) => {
    const b = canvas.getBoundingClientRect();
    return stage.hit(((ev.clientX - b.left) / b.width) * 2 - 1, -(((ev.clientY - b.top) / b.height) * 2 - 1));
  };
  const onUp = (ev) => {
    const was = held;
    held = null;
    if (was && stage && was.moved < 6 && over(ev)) push();
  };
  const onCancel = () => (held = null);
  canvas.addEventListener('pointerdown', onDown);
  canvas.addEventListener('pointermove', onMove);
  canvas.addEventListener('pointerup', onUp);
  canvas.addEventListener('pointercancel', onCancel);

  page.querySelectorAll('[data-speed]').forEach((b) =>
    b.addEventListener('click', () => {
      page.querySelectorAll('[data-speed]').forEach((x) => x.classList.toggle('on', x === b));
      if (walk) walk.ask(Number(b.dataset.speed));
    }),
  );
  page.querySelectorAll('[data-force]').forEach((b) =>
    b.addEventListener('click', () => {
      page.querySelectorAll('[data-force]').forEach((x) => x.classList.toggle('on', x === b));
      force = Number(b.dataset.force);
    }),
  );
  $('[data-push]').addEventListener('click', push);
  $('[data-pause]').addEventListener('click', () => walk && play(!running));
  $('[data-stand]').addEventListener('click', () => walk && (standUp(), tell('Stood up again.')));

  // a movement asked for goes where its ideas go
  const form = $('.simask');
  const text = form.querySelector('textarea');
  const sent = $('.sent');
  text.addEventListener('input', () => (form.querySelector('.count').textContent = 240 - text.value.length));
  form.addEventListener('submit', async (ev) => {
    ev.preventDefault();
    let ok = false;
    let said = 'Instar is not live yet, so this was not sent.';
    try {
      const r = await fetch('/api/ideas', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ text: `A movement to learn: ${text.value}` }) });
      if ((r.headers.get('content-type') || '').includes('json')) {
        const got = await r.json();
        ok = r.ok && got.ok;
        said = got.message || said;
      }
    } catch {}
    sent.hidden = false;
    sent.textContent = said;
    if (ok) {
      text.value = '';
      form.querySelector('.count').textContent = 240;
    }
  });

  const sized = new ResizeObserver(() => {
    if (!stage) return;
    const b = box.getBoundingClientRect();
    if (b.width > 0 && b.height > 0) stage.frame(Math.round(b.width), Math.round(b.height));
  });

  (async () => {
    try {
      const [{ createStage }, { createWalk }, doc] = await Promise.all([import('./stage.js'), import('./walk.js'), fetch(walkUrl).then((r) => r.json())]);
      if (gone) return;
      const [s, w] = await Promise.all([createStage(canvas), createWalk(xml, doc)]);
      if (gone) return (s.stop(), w.stop());
      stage = s;
      walk = w;
      walk.ask(Number((page.querySelector('[data-speed].on') || {}).dataset?.speed || 0.3));
      standUp();
      const b = box.getBoundingClientRect();
      stage.frame(Math.max(2, Math.round(b.width)), Math.max(2, Math.round(b.height)));
      sized.observe(box);
      page.querySelectorAll('.simp button[disabled]').forEach((x) => (x.disabled = false));
      box.classList.add('on');
      note.hidden = true;
      canvas.style.cursor = 'grab';
      raf = requestAnimationFrame(frame);
    } catch (err) {
      console.error(err);
      note.textContent = 'This page needs WebGL and WebAssembly, and this browser did not give them.';
    }
  })();

  return {
    stop() {
      gone = true;
      cancelAnimationFrame(raf);
      sized.disconnect();
      if (stage) stage.stop();
      if (walk) walk.stop();
      stage = walk = null;
    },
  };
}
