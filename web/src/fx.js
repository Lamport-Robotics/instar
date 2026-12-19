// Small moving parts: letters that settle, a line that types itself,
// and things that only start once they are on screen.
const still = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
const UP = 'ABCDEFGHJKLMNPQRSTUVWXYZ';
const any = (set) => set[(Math.random() * set.length) | 0];

export function scramble(el, ms = 520) {
  const text = el.dataset.text || (el.dataset.text = el.textContent);
  if (still) return (el.textContent = text);
  cancelAnimationFrame(el._raf);
  const t0 = performance.now();
  const tick = (now) => {
    const p = Math.min(1, (now - t0) / ms);
    const done = Math.floor(p * text.length);
    let out = text.slice(0, done);
    for (let i = done; i < text.length; i++) {
      const ch = text[i];
      out += /\d/.test(ch) ? any('0123456789') : /[a-z]/.test(ch) ? any(UP).toLowerCase() : /[A-Z]/.test(ch) ? any(UP) : ch;
    }
    el.textContent = out;
    if (p < 1) el._raf = requestAnimationFrame(tick);
  };
  el._raf = requestAnimationFrame(tick);
}

export function type(el, text, each = 22) {
  clearInterval(el._type);
  if (still) return (el.textContent = text);
  let n = 0;
  el.textContent = '';
  el._type = setInterval(() => {
    el.textContent = text.slice(0, ++n);
    if (n >= text.length) clearInterval(el._type);
  }, each);
}

// [data-r] gets .in the first time it is seen. [data-scr] settles its letters then.
export function watch(root, extra = {}) {
  const io = new IntersectionObserver(
    (seen) => {
      for (const e of seen) {
        if (!e.isIntersecting) continue;
        io.unobserve(e.target);
        e.target.classList.add('in');
        e.target.querySelectorAll('[data-scr]').forEach((el) => scramble(el, 700));
        const fn = extra[e.target.dataset.r];
        if (fn) fn(e.target);
      }
    },
    { rootMargin: '0px 0px -12% 0px', threshold: 0.05 },
  );
  root.querySelectorAll('[data-r]').forEach((el) => io.observe(el));
  return () => io.disconnect();
}
