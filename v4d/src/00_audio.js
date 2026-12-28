/* =====================================================================
 *  02 音频：WebAudio 合成的 2A03 风格芯片音乐 + 音效（无任何外部素材）
 * ===================================================================== */
const NOTE = { c: 0, d: 2, e: 4, f: 5, g: 7, a: 9, b: 11 };
function parseSeq(s) {
  const out = []; let len = 2;
  for (const tk of s.trim().split(/\s+/)) {
    const [a, b] = tk.split(':'); if (b) len = +b;
    if (a === '-') out.push({ len });
    else if (a === 'k' || a === 's' || a === 'h') out.push({ len, dr: a });
    else {
      const m = /^([a-g])(#?)(\d)$/.exec(a);
      if (!m) { console.error('bad note', tk); out.push({ len }); continue; }
      const midi = 12 * (+m[3] + 1) + NOTE[m[1]] + (m[2] ? 1 : 0);
      out.push({ len, f: 440 * Math.pow(2, (midi - 69) / 12) });
    }
  }
  return out;
}
const rep = (s, n) => (s + ' ').repeat(n);
const arp = (a, b, c) => `${a}:2 ${b}:2 ${c}:2 ${b}:2 `;
const SONGS = {
  /* 标题：荒野与落日 —— Em C D Em / Em C D B */
  title: {
    bpm: 100, ch: [
      { w: 'p25', v: .10, s: 'e4:4 g4:2 b4:2 e5:6 d5:2  c5:4 b4:2 c5:2 e5:8  d5:4 f#5:2 a5:2 f#5:6 e5:2  b4:4 e5:8 -:4 ' +
          'e5:2 g5:2 b5:4 a5:2 g5:2 e5:4  g5:6 e5:2 c5:4 e5:4  a5:6 f#5:2 d5:4 f#5:4  f#5:4 d#5:4 b4:8' },
      { w: 'p12', v: .045, s: rep(arp('e3', 'b3', 'e4') + arp('g3', 'b3', 'e4'), 1) + arp('c3', 'g3', 'c4') + arp('e3', 'g3', 'c4') +
          arp('d3', 'a3', 'd4') + arp('f#3', 'a3', 'd4') + arp('e3', 'b3', 'e4') + arp('g3', 'b3', 'e4') +
          arp('e3', 'b3', 'e4') + arp('g3', 'b3', 'e4') + arp('c3', 'g3', 'c4') + arp('e3', 'g3', 'c4') +
          arp('d3', 'a3', 'd4') + arp('f#3', 'a3', 'd4') + arp('b2', 'f#3', 'b3') + arp('d#3', 'f#3', 'b3') },
      { w: 'triangle', v: .2, s: 'e2:8 e2:4 b1:4 c2:8 c2:4 g2:4 d2:8 d2:4 a2:4 e2:8 e2:4 b1:4 e2:8 e2:4 b1:4 c2:8 c2:4 g2:4 d2:8 d2:4 a2:4 b1:8 b1:4 f#2:4' },
      { w: 'dr', v: .09, s: rep('k:4 h:4 s:4 h:4', 8) }
    ]
  },
  /* 大地图：履带与引擎 —— Am Am F G / Am Am F-G Am */
  field: {
    bpm: 132, ch: [
      { w: 'p25', v: .10, s: 'a4:2 c5:2 e5:4 d5:2 c5:2 d5:2 e5:2  c5:4 a4:4 g4:2 a4:6  f4:2 a4:2 c5:4 a4:2 c5:2 f5:4  g5:3 f5:1 e5:2 d5:2 b4:4 d5:4 ' +
          'e5:2 a5:2 g5:2 e5:2 d5:2 e5:2 c5:4  a4:2 c5:2 e5:2 a5:6 g5:2 e5:2  f5:4 c5:2 f5:2 g5:4 d5:2 g5:2  a5:6 e5:2 a4:4 -:4' },
      { w: 'p12', v: .04, s: rep('-:2 c4:2 -:2 e4:2', 4) + rep('-:2 c4:2 -:2 f4:2', 2) + rep('-:2 b3:2 -:2 d4:2', 2) +
          rep('-:2 c4:2 -:2 e4:2', 4) + '-:2 c4:2 -:2 f4:2 -:2 b3:2 -:2 d4:2 ' + rep('-:2 c4:2 -:2 e4:2', 2) },
      { w: 'triangle', v: .22, s: rep('a2:2 a2:2 a3:2 a2:2 a2:2 a2:2 a3:2 g2:2', 2) + 'f2:2 f2:2 f3:2 f2:2 f2:2 f2:2 f3:2 f2:2 g2:2 g2:2 g3:2 g2:2 g2:2 g2:2 g3:2 g2:2 ' +
          rep('a2:2 a2:2 a3:2 a2:2 a2:2 a2:2 a3:2 g2:2', 2) + 'f2:2 f2:2 f3:2 f2:2 g2:2 g2:2 g3:2 g2:2 a2:2 a2:2 a3:2 a2:2 a2:2 e2:2 g2:2 g#2:2' },
      { w: 'dr', v: .10, s: rep('k:2 h:2 s:2 h:2 k:2 k:2 s:2 h:2', 8) }
    ]
  },
  /* 城镇：片刻的安宁 —— C Am F G */
  town: {
    bpm: 104, ch: [
      { w: 'p25', v: .085, s: 'e5:4 g5:2 e5:2 c5:4 d5:2 e5:2  c5:6 a4:2 c5:4 e5:4  f5:4 e5:2 f5:2 a5:4 f5:4  d5:4 e5:2 d5:2 b4:4 g4:4 ' +
          'e5:2 g5:2 c6:4 b5:2 g5:2 e5:4  a5:6 g5:2 e5:4 c5:4  f5:2 a5:2 c6:4 a5:2 f5:2 a5:4  g5:8 d5:4 b4:4' },
      { w: 'p12', v: .04, s: rep(rep(arp('c4', 'e4', 'g4'), 2) + rep(arp('a3', 'c4', 'e4'), 2) + rep(arp('f3', 'a3', 'c4'), 2) + rep(arp('g3', 'b3', 'd4'), 2), 2) },
      { w: 'triangle', v: .2, s: rep('c3:4 g3:4 e3:4 g3:4 a2:4 e3:4 c3:4 e3:4 f2:4 c3:4 a2:4 c3:4 g2:4 d3:4 b2:4 d3:4', 2) },
      { w: 'dr', v: .07, s: rep('k:4 h:2 h:2 s:4 h:2 h:2', 8) }
    ]
  },
  /* 战斗 —— Em Em C D / Em Em C B */
  battle: {
    bpm: 168, ch: [
      { w: 'p25', v: .10, s: 'e5:2 e5:1 e5:1 g5:2 e5:2 b4:2 d5:2 e5:4  e5:2 e5:1 e5:1 g5:2 a5:2 b5:4 a5:2 g5:2 ' +
          'c5:2 c5:1 c5:1 e5:2 g5:2 c6:4 b5:2 g5:2  d5:2 d5:1 d5:1 f#5:2 a5:2 d6:4 c6:2 a5:2 ' +
          'b5:4 g5:2 e5:2 b5:4 g5:2 e5:2  a5:2 g5:2 e5:2 d5:2 e5:4 b4:4 ' +
          'c5:2 e5:2 g5:2 e5:2 c6:2 g5:2 e5:2 g5:2  b4:2 d#5:2 f#5:2 d#5:2 b5:4 f#5:2 d#5:2' },
      { w: 'p12', v: .045, s: 'g4:8 b4:8 g4:8 b4:8 e4:8 g4:8 f#4:8 a4:8 g4:8 b4:8 g4:8 b4:8 e4:8 g4:8 f#4:8 d#4:8' },
      { w: 'triangle', v: .22, s: rep('e2:2 e2:1 e2:1', 8) + rep('c2:2 c2:1 c2:1', 4) + rep('d2:2 d2:1 d2:1', 4) + rep('e2:2 e2:1 e2:1', 8) + rep('c2:2 c2:1 c2:1', 4) + rep('b1:2 b1:1 b1:1', 4) },
      { w: 'dr', v: .11, s: rep('k:2 h:1 h:1 s:2 h:2 k:1 k:1 h:2 s:2 h:1 h:1', 8) }
    ]
  },
  /* 赏金首 WANTED！ —— Dm Dm Bb C / Dm Dm Bb A */
  boss: {
    bpm: 176, ch: [
      { w: 'p25', v: .10, s: 'd5:1 -:1 d5:1 -:1 f5:2 d5:2 a4:2 c5:2 d5:4  d5:1 -:1 d5:1 -:1 f5:2 g5:2 a5:4 g5:2 f5:2 ' +
          'a#4:2 d5:2 f5:2 a#5:2 a5:2 f5:2 d5:2 f5:2  c5:2 e5:2 g5:2 c6:2 a#5:2 g5:2 e5:2 g5:2 ' +
          'a5:4 f5:2 d5:2 a5:4 f5:2 d5:2  g5:2 f5:2 e5:2 d5:2 f5:4 d5:4 ' +
          'a#5:6 a5:2 f5:4 d5:4  a5:2 c#6:2 e6:4 c#6:2 a5:2 e5:4' },
      { w: 'p12', v: .045, s: 'f4:8 a4:8 f4:8 a4:8 d4:8 f4:8 e4:8 g4:8 f4:8 a4:8 f4:8 a4:8 d4:8 f4:8 c#4:8 e4:8' },
      { w: 'triangle', v: .22, s: rep('d2:1 d2:1 d3:1 d2:1', 8) + rep('a#1:1 a#1:1 a#2:1 a#1:1', 4) + rep('c2:1 c2:1 c3:1 c2:1', 4) +
          rep('d2:1 d2:1 d3:1 d2:1', 8) + rep('a#1:1 a#1:1 a#2:1 a#1:1', 4) + rep('a1:1 a1:1 a2:1 a1:1', 4) },
      { w: 'dr', v: .12, s: rep('k:1 k:1 s:2 k:1 k:1 s:2 k:1 k:1 s:2 k:2 s:1 s:1', 8) }
    ]
  },
  /* 洞窟 / 据点 */
  dungeon: {
    bpm: 84, ch: [
      { w: 'triangle', v: .2, s: 'a3:4 e4:4 d#4:8 a3:4 e4:4 f4:8 a3:4 c4:4 b3:8 g#3:8 e3:8' },
      { w: 'p12', v: .04, s: '-:8 e5:2 d#5:2 e5:4 -:8 e5:2 d#5:2 e5:4 -:8 c5:2 b4:2 c5:4 -:16' },
      { w: 'p25', v: .05, s: 'a2:16 a2:16 a2:16 e2:16' },
      { w: 'dr', v: .06, s: rep('k:8 h:4 h:4', 4) }
    ]
  },
  /* 胜利 */
  win: {
    bpm: 150, once: true, ch: [
      { w: 'p25', v: .11, s: 'g4:2 b4:2 d5:2 g5:4 d5:2 g5:2 b5:8 -:2 a5:2 b5:2 c6:2 b5:2 a5:2 b5:8' },
      { w: 'p12', v: .06, s: 'd4:2 g4:2 b4:2 d5:4 b4:2 d5:2 g5:8 -:2 f#5:2 g5:2 a5:2 g5:2 f#5:2 g5:8' },
      { w: 'triangle', v: .22, s: 'g2:6 g2:4 d3:4 g2:8 c3:6 d3:6 g2:8' }
    ]
  },
  /* 妮娜 —— Am F C G / Am F G Am */
  nina: {
    bpm: 76, ch: [
      { w: 'p25', v: .09, s: 'e5:6 c5:2 a4:8  f5:6 c5:2 a4:8  g5:6 e5:2 c5:4 e5:4  d5:8 b4:4 d5:4 ' +
          'e5:4 a5:4 g5:4 e5:4  f5:6 a5:2 c6:8  b5:6 g5:2 d5:4 g5:4  a5:16' },
      { w: 'p12', v: .04, s: arp('a3', 'e4', 'a4') + arp('c4', 'e4', 'a4') + arp('f3', 'c4', 'f4') + arp('a3', 'c4', 'f4') +
          arp('c4', 'g4', 'c5') + arp('e4', 'g4', 'c5') + arp('g3', 'd4', 'g4') + arp('b3', 'd4', 'g4') +
          arp('a3', 'e4', 'a4') + arp('c4', 'e4', 'a4') + arp('f3', 'c4', 'f4') + arp('a3', 'c4', 'f4') +
          arp('g3', 'd4', 'g4') + arp('b3', 'd4', 'g4') + arp('a3', 'e4', 'a4') + arp('c4', 'e4', 'a4') },
      { w: 'triangle', v: .18, s: 'a2:16 f2:16 c3:16 g2:16 a2:16 f2:16 g2:16 a2:16' }
    ]
  }
};

const Snd = {
  ac: null, out: null, bus: null, muted: false, cur: null, timer: 0, nb: null, w25: null, w12: null,
  init() {
    if (this.ac) { if (this.ac.state === 'suspended') this.ac.resume(); return; }
    const AC = window.AudioContext || window.webkitAudioContext; if (!AC) return;
    try { this.ac = new AC(); } catch (e) { this.ac = null; return; }
    const ac = this.ac;
    this.out = ac.createGain(); this.out.gain.value = this.muted ? 0 : 0.6;
    const comp = ac.createDynamicsCompressor(); this.out.connect(comp); comp.connect(ac.destination);
    const b = ac.createBuffer(1, ac.sampleRate, ac.sampleRate), d = b.getChannelData(0);
    let l = 1;                                          // 15 位 LFSR，和红白机噪声通道同一原理
    for (let i = 0; i < d.length; i++) { const bit = (l ^ (l >> 1)) & 1; l = (l >> 1) | (bit << 14); d[i] = (l & 1) ? 0.7 : -0.7; }
    this.nb = b; this.w25 = this._wave(0.25); this.w12 = this._wave(0.125);
    const w = this.cur; this.cur = null; if (w) this.bgm(w);
  },
  _wave(duty) {
    const n = 32, re = new Float32Array(n), im = new Float32Array(n);
    for (let i = 1; i < n; i++) re[i] = 2 / (i * Math.PI) * Math.sin(i * Math.PI * duty);
    return this.ac.createPeriodicWave(re, im);
  },
  toggle() { this.muted = !this.muted; if (this.out) this.out.gain.value = this.muted ? 0 : 0.6; },
  /* 持续引擎声：按油门与速度调整音高和音量 */
  engine(level, speed, on) {
    if (!this.ac || this.muted) { if (this.eng) { try { this.eng.g.gain.setTargetAtTime(0, this.ac.currentTime, 0.1); } catch (e) { } } return; }
    if (!this.eng) {
      try {
        const ac = this.ac, o = ac.createOscillator(), g = ac.createGain(), f = ac.createBiquadFilter(), o2 = ac.createOscillator(), g2 = ac.createGain();
        o.type = 'sawtooth'; o2.type = 'square'; f.type = 'lowpass'; f.frequency.value = 320; f.Q.value = 2;
        g.gain.value = 0; g2.gain.value = 0; o.connect(f); o2.connect(g2); g2.connect(f); f.connect(g); g.connect(this.out);
        o.start(); o2.start(); this.eng = { o, g, o2, g2, f };
      } catch (e) { this.eng = null; return; }
    }
    const e = this.eng, t = this.ac.currentTime;
    if (!on) { e.g.gain.setTargetAtTime(0, t, 0.15); return; }
    const base = 46 + speed * 3.4 + level * 22;
    e.o.frequency.setTargetAtTime(base, t, 0.08); e.o2.frequency.setTargetAtTime(base * 0.5, t, 0.08);
    e.f.frequency.setTargetAtTime(260 + level * 380 + speed * 16, t, 0.1);
    e.g.gain.setTargetAtTime(0.035 + level * 0.05 + speed * 0.004, t, 0.1); e.g2.gain.setTargetAtTime(0.012, t, 0.1);
  },
  tone(w, f, t, d, v, f2, dest) {
    const ac = this.ac, o = ac.createOscillator(), g = ac.createGain();
    if (w === 'p25') o.setPeriodicWave(this.w25); else if (w === 'p12') o.setPeriodicWave(this.w12); else o.type = w;
    o.frequency.setValueAtTime(f, t); if (f2) o.frequency.exponentialRampToValueAtTime(f2, t + d);
    g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(v, t + 0.004);
    g.gain.linearRampToValueAtTime(v * 0.6, t + d * 0.8); g.gain.linearRampToValueAtTime(0, t + d);
    o.connect(g); g.connect(dest || this.out); o.start(t); o.stop(t + d + 0.03);
  },
  noise(t, d, v, rate, dest) {
    const ac = this.ac, s = ac.createBufferSource(), g = ac.createGain();
    s.buffer = this.nb; s.loop = true; s.playbackRate.value = rate || 1;
    g.gain.setValueAtTime(v, t); g.gain.exponentialRampToValueAtTime(0.001, t + d);
    s.connect(g); g.connect(dest || this.out); s.start(t, Math.random() * 0.5); s.stop(t + d + 0.03);
  },
  bgm(name) {
    if (this.cur === name) return;
    this.cur = name;
    if (this.timer) { clearInterval(this.timer); this.timer = 0; }
    if (!this.ac) return;
    const ac = this.ac;
    if (this.bus) { const old = this.bus; old.gain.setTargetAtTime(0, ac.currentTime, 0.03); setTimeout(() => old.disconnect(), 400); this.bus = null; }
    const s = SONGS[name]; if (!s) return;
    const bus = this.bus = ac.createGain(); bus.connect(this.out);
    const stepT = 60 / s.bpm / 4;
    if (!s.ev) s.ev = s.ch.map(c => parseSeq(c.s));
    let chs;
    const start = () => { chs = s.ch.map((c, i) => ({ c, ev: s.ev[i], i: 0, t: ac.currentTime + 0.08 })); };
    start();
    const pump = () => {
      const now = ac.currentTime;
      if (chs.some(c => c.t < now - 0.4)) start();      // 标签页被挂起后重新对齐
      for (const c of chs) {
        while (c.t < now + 0.3) {
          const e = c.ev[c.i], d = e.len * stepT;
          if (e.dr === 'k') { this.tone('triangle', 150, c.t, 0.12, c.c.v * 2.4, 45, bus); this.noise(c.t, 0.03, c.c.v * 0.6, 1.5, bus); }
          else if (e.dr === 's') this.noise(c.t, 0.12, c.c.v * 1.2, 1.4, bus);
          else if (e.dr === 'h') this.noise(c.t, 0.03, c.c.v * 0.5, 4, bus);
          else if (e.f) this.tone(c.c.w, e.f, c.t, d * 0.94, c.c.v, 0, bus);
          c.t += d; c.i++;
          if (c.i >= c.ev.length) { if (s.once) { c.t = Infinity; break; } c.i = 0; }
        }
      }
    };
    pump(); this.timer = setInterval(pump, 70);
  },
  sfx(n) {
    if (!this.ac || this.muted) return;
    const t = this.ac.currentTime, T = (w, f, dt, d, v, f2) => this.tone(w, f, t + dt, d, v, f2), N = (dt, d, v, r) => this.noise(t + dt, d, v, r);
    switch (n) {
      case 'blip': T('square', 880, 0, .02, .03); break;
      case 'cur': T('square', 660, 0, .035, .07); break;
      case 'ok': T('square', 880, 0, .05, .08); T('square', 1320, .05, .07, .08); break;
      case 'cancel': T('square', 440, 0, .09, .08, 220); break;
      case 'no': T('square', 140, 0, .14, .1); break;
      case 'hit': N(0, .09, .3, 1.2); T('square', 220, 0, .08, .1, 70); break;
      case 'hurt': N(0, .16, .4, .7); T('square', 160, 0, .16, .14, 50); break;
      case 'gun': N(0, .1, .4, 1.6); T('square', 320, 0, .07, .12, 90); break;
      case 'shot': N(0, .4, .6, .45); T('triangle', 190, 0, .32, .6, 38); break;
      case 'bigshot': N(0, .5, .7, .38); T('triangle', 150, 0, .42, .72, 28); T('square', 90, 0, .12, .22, 45); break;
      case 'mg': { const t0 = Math.random() * 0.02; N(t0, .028, .34, 2.6); T('square', 260 + Math.random() * 40, t0, .022, .05, 110); T('triangle', 150, t0, .04, .04, 60); } break;
      case 'mg_heavy': { const t0 = Math.random() * 0.015; N(t0, .07, .46, 1.5); T('square', 170 + Math.random() * 30, t0, .045, .11, 70); T('triangle', 100, t0, .07, .1, 42); } break;
      case 'boom': N(0, .75, .7, .28); N(.05, .5, .4, .9); T('triangle', 110, 0, .6, .6, 28); break;
      case 'die': N(0, .3, .35, .8); T('square', 500, 0, .3, .08, 60); break;
      case 'miss': T('square', 700, 0, .1, .06, 300); break;
      case 'heal': [523, 659, 784, 1047].forEach((f, i) => T('triangle', f, i * .06, .12, .2)); break;
      case 'lvup': [523, 659, 784, 1047, 784, 1047, 1319].forEach((f, i) => T('p25', f, i * .08, .12, .1)); break;
      case 'coin': T('square', 1200, 0, .05, .07); T('square', 1600, .05, .1, .07); break;
      case 'chest': [392, 523, 659, 784].forEach((f, i) => T('p25', f, i * .07, .1, .09)); break;
      case 'engine': T('sawtooth', 55, 0, .5, .2, 110); N(0, .5, .12, .2); T('sawtooth', 82, .1, .4, .1, 150); break;
      case 'door': N(0, .12, .2, .5); T('square', 110, 0, .1, .08, 70); break;
      case 'enc': for (let i = 0; i < 4; i++) T('p25', 300 + i * 140, i * .07, .07, .1, 600 + i * 140); break;
      case 'alarm': for (let i = 0; i < 3; i++) { T('square', 880, i * .24, .12, .09); T('square', 660, i * .24 + .12, .12, .09); } break;
      case 'charge': T('sawtooth', 110, 0, .5, .1, 660); break;
      case 'repair': for (let i = 0; i < 4; i++) { N(i * .12, .04, .2, 3); T('square', 1500, i * .12, .03, .05); } break;
      case 'thunder': for (let i = 0; i < 3; i++) { N(i * .09, 1.4, .5 - i * .1, .12 + i * .02); T('triangle', 70, i * .09, .9, .35, 24); } break;
      case 'cannon': N(0, .55, .8, .35); T('triangle', 150, 0, .45, .7, 30); N(.02, .2, .4, 1.2); break;
      case 'rocket': N(0, .6, .35, .5); T('sawtooth', 420, 0, .5, .08, 180); break;
      case 'lock': T('square', 1320, 0, .04, .06); T('square', 1320, .07, .04, .06); break;
      case 'cash': [1568, 2093, 2637].forEach((f, i) => T('square', f, i * .04, .07, .06)); break;
      case 'crash': N(0, .25, .5, .5); T('triangle', 90, 0, .2, .5, 40); break;
      case 'splash': N(0, .5, .35, .4); N(.05, .2, .2, 1.5); break;
      case 'charge2': T('sawtooth', 80, 0, .9, .1, 520); break;
      case 'sonar': T('square', 980, 0, .3, .05, 600); N(0, .3, .05, .3); break;
    }
  }
};
