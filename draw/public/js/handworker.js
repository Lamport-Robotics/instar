// Classic Worker: the models run here so the screen stays smooth.
let C;
onmessage = async ({ data: m }) => {
  try {
    if (m.base) { C = await import(m.base + '../js/handcore.js'); const ms = await C.init(m.base); return postMessage({ ready: true, ms }); }
    const r = C.detect(m.img, m.t, m.near); m.img.close(); postMessage({ r, t: m.t }, r.k ? [r.k.data.buffer] : []);
  } catch (e) { postMessage({ fail: String(e?.message || e), init: !!m.base }); }
};
