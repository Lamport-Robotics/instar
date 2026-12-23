// Every sound is made in the browser; there are no audio files.
export class Sound {
  constructor() { this.on = true; }
  start() {
    if (this.c) return this.c.resume?.();
    const C = window.AudioContext || window.webkitAudioContext; if (!C) return;
    const c = this.c = new C(); this.out = c.createGain(); this.out.gain.value = this.on ? .5 : 0; this.out.connect(c.destination);
    const b = this.noise = c.createBuffer(1, c.sampleRate, c.sampleRate), d = b.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
    const s = c.createBufferSource(); s.buffer = b; s.loop = true; const f = this.sf = c.createBiquadFilter(); f.type = 'bandpass'; f.frequency.value = 2600; f.Q.value = .8;
    this.sg = c.createGain(); this.sg.gain.value = 0; s.connect(f).connect(this.sg).connect(this.out); s.start();
    const o = this.eo = c.createOscillator(); o.type = 'sawtooth'; o.frequency.value = 40; const l = c.createBiquadFilter(); l.type = 'lowpass'; l.frequency.value = 260;
    this.eg = c.createGain(); this.eg.gain.value = 0; o.connect(l).connect(this.eg).connect(this.out); o.start();
    c.resume?.();
  }
  mute(m) { this.on = !m; if (this.c) this.out.gain.setTargetAtTime(m ? 0 : .5, this.c.currentTime, .03); }
  tone(f0, f1, t, type = 'sine', v = .3, at = 0) {
    if (!this.c) return; const c = this.c, n = c.currentTime + at, o = c.createOscillator(), g = c.createGain(); o.type = type;
    o.frequency.setValueAtTime(f0, n); o.frequency.exponentialRampToValueAtTime(f1, n + t); g.gain.setValueAtTime(0, n); g.gain.linearRampToValueAtTime(v, n + .008); g.gain.exponentialRampToValueAtTime(.001, n + t);
    o.connect(g).connect(this.out); o.start(n); o.stop(n + t + .02);
  }
  hiss(f0, f1, t, v = .3) {
    if (!this.c) return; const c = this.c, n = c.currentTime, s = c.createBufferSource(), f = c.createBiquadFilter(), g = c.createGain(); s.buffer = this.noise; f.type = 'bandpass'; f.Q.value = 1.2;
    f.frequency.setValueAtTime(f0, n); f.frequency.exponentialRampToValueAtTime(f1, n + t); g.gain.setValueAtTime(v, n); g.gain.exponentialRampToValueAtTime(.001, n + t); s.connect(f).connect(g).connect(this.out); s.start(n); s.stop(n + t);
  }
  scratch(v) { if (this.c) { const t = this.c.currentTime; this.sg.gain.setTargetAtTime(Math.min(.16, v * .16), t, .02); this.sf.frequency.setTargetAtTime(1800 + v * 1800, t, .03); } }
  engine(f) { if (this.c) { const t = this.c.currentTime; this.eg.gain.setTargetAtTime(f > .05 ? .05 + Math.min(.1, f * .05) : 0, t, .08); this.eo.frequency.setTargetAtTime(38 + f * 38, t, .08); } }
  charge() { this.hiss(400, 5200, .55, .16); [0, .09, .18, .27, .36, .45].forEach((a, i) => this.tone(520 * 1.19 ** i, 560 * 1.19 ** i, .16, 'triangle', .13, a)); }
  pop() { this.tone(180, 820, .16, 'sine', .5); this.hiss(1200, 300, .22, .3); [784, 988, 1175, 1568].forEach((f, i) => this.tone(f, f, .3, 'triangle', .12, .08 + i * .06)); }
  land() { this.tone(150, 44, .24, 'sine', .8); this.hiss(700, 160, .2, .35); }
  hop() { this.tone(230, 560, .15, 'sine', .28); }
  go(m) { if (m === 'drive') { this.tone(392, 392, .11, 'square', .1); this.tone(392, 392, .2, 'square', .1, .15); } else this.hop(); }
}
