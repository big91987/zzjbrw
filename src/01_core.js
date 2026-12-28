'use strict';
/* =====================================================================
 *  重装机兵外传 · 红狼历险记  —— 单文件引擎
 *  01 核心：画布 / 输入 / 协程式 UI / 渲染基元
 * ===================================================================== */
const W = 320, H = 240;
const FONT = '"PingFang SC","Hiragino Sans GB","Microsoft YaHei","Noto Sans CJK SC","Source Han Sans SC","WenQuanYi Micro Hei",sans-serif';
const cv = document.getElementById('scr'), cx = cv.getContext('2d');
let K = 2, FR = 0;
const isTouch = ('ontouchstart' in window) || navigator.maxTouchPoints > 0;
if (isTouch) document.body.classList.add('touch');

function fit() {
  const dpr = window.devicePixelRatio || 1;
  const aw = window.innerWidth - 12;
  let ah = window.innerHeight - (isTouch ? 190 : 52);
  if (ah < 180) ah = window.innerHeight - 8;
  const s = Math.max(0.5, Math.min(aw / W, ah / H) * dpr);   // 理想放大倍数（设备像素）
  K = Math.max(2, Math.floor(s));                            // 够大时取整数倍，像素锐利
  const css = Math.min(s, K) / dpr;                          // 窗口太小时：仍按 2 倍渲染，再平滑缩小
  cv.width = W * K; cv.height = H * K;
  cv.style.imageRendering = s < K ? 'auto' : 'pixelated';
  const wr = document.getElementById('wrap');
  wr.style.width = (W * css) + 'px'; wr.style.height = (H * css) + 'px';
  cx.imageSmoothingEnabled = false;
}
window.addEventListener('resize', fit);

/* ---------- 工具 ---------- */
function mulberry(a) {
  return function () {
    a |= 0; a = a + 0x6D2B79F5 | 0;
    let t = Math.imul(a ^ a >>> 15, 1 | a);
    t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
    return ((t ^ t >>> 14) >>> 0) / 4294967296;
  };
}
const rnd = Math.random;
const ri = (a, b) => a + Math.floor(rnd() * (b - a + 1));
const pick = a => a[Math.floor(rnd() * a.length)];
const clamp = (v, a, b) => v < a ? a : v > b ? b : v;
function hash2(x, y) {
  let h = Math.imul(x, 374761393) + Math.imul(y, 668265263) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return (h ^ (h >>> 16)) >>> 0;
}

/* ---------- 输入 ---------- */
const In = {
  down: {}, hit: {}, hold: {},
  press(k) { if (!this.down[k]) { this.down[k] = true; this.hit[k] = true; this.hold[k] = 0; } },
  release(k) { this.down[k] = false; },
  tick() { for (const k of ['up', 'down', 'left', 'right']) this.hold[k] = this.down[k] ? (this.hold[k] || 0) + 1 : 0; },
  rep(k) { return !!this.hit[k] || (this.hold[k] > 18 && this.hold[k] % 5 === 0); },
  end() { this.hit = {}; }
};
const KEYS = {
  ArrowUp: 'up', KeyW: 'up', ArrowDown: 'down', KeyS: 'down', ArrowLeft: 'left', KeyA: 'left', ArrowRight: 'right', KeyD: 'right',
  KeyZ: 'a', Enter: 'a', Space: 'a', KeyJ: 'a', KeyX: 'b', Escape: 'b', KeyK: 'b', Backspace: 'b'
};
addEventListener('keydown', e => {
  const k = KEYS[e.code]; Snd.init();
  if (k) { In.press(k); e.preventDefault(); }
  else if (e.code === 'KeyM') Snd.toggle();
  else if (e.code === 'KeyC') document.getElementById('crt').classList.toggle('off');
});
addEventListener('keyup', e => { const k = KEYS[e.code]; if (k) In.release(k); });
addEventListener('blur', () => { In.down = {}; });
document.querySelectorAll('#pad b').forEach(b => {
  const k = b.dataset.k;
  b.addEventListener('pointerdown', e => { e.preventDefault(); Snd.init(); In.press(k); });
  for (const ev of ['pointerup', 'pointerleave', 'pointercancel']) b.addEventListener(ev, () => In.release(k));
});
cv.addEventListener('pointerdown', () => { Snd.init(); if (isTouch) { In.press('a'); setTimeout(() => In.release('a'), 60); } });

/* ---------- 渲染基元（逻辑坐标 320x240，按 K 倍放大，文字高清） ---------- */
const CW = {};
function chW(ch, size) {
  let w = CW[ch];
  if (w === undefined) { cx.font = `500 48px ${FONT}`; w = CW[ch] = cx.measureText(ch).width / 48; }
  return w * size;
}
const R = {
  ox: 0, oy: 0,
  rect(x, y, w, h, c) { cx.fillStyle = c; cx.fillRect(Math.round(x + R.ox) * K, Math.round(y + R.oy) * K, Math.round(w) * K, Math.round(h) * K); },
  spr(im, x, y, flip, sc, alpha) {
    sc = sc || 1;
    const w = im.width * sc * K, h = im.height * sc * K, X = Math.round(x + R.ox) * K, Y = Math.round(y + R.oy) * K;
    if (alpha !== undefined && alpha !== 1) cx.globalAlpha = clamp(alpha, 0, 1);
    if (flip) { cx.save(); cx.translate(X + w, Y); cx.scale(-1, 1); cx.drawImage(im, 0, 0, w, h); cx.restore(); }
    else cx.drawImage(im, X, Y, w, h);
    cx.globalAlpha = 1;
  },
  text(s, x, y, c, o) {
    o = o || {};
    const sz = o.size || 12;
    cx.font = `${o.bold ? 'bold' : '500'} ${sz * K}px ${FONT}`;
    cx.textBaseline = 'top'; cx.textAlign = o.align || 'left';
    const X = Math.round(x + R.ox) * K, Y = Math.round(y + R.oy) * K;
    if (o.alpha !== undefined) cx.globalAlpha = clamp(o.alpha, 0, 1);
    if (o.stroke) { cx.lineWidth = K * (o.sw || 2); cx.strokeStyle = o.stroke; cx.lineJoin = 'round'; cx.strokeText(s, X, Y); }
    if (o.sh) { cx.fillStyle = o.sh; cx.fillText(s, X + K, Y + K); }
    cx.fillStyle = c || '#fff'; cx.fillText(s, X, Y);
    cx.globalAlpha = 1;
  },
  tw(s, size) { let w = 0; for (const ch of s) w += chW(ch, size || 12); return w; },
  win(x, y, w, h) {
    R.rect(x, y, w, h, '#000');
    R.rect(x + 4, y + 2, w - 8, 2, '#fff'); R.rect(x + 4, y + h - 4, w - 8, 2, '#fff');
    R.rect(x + 2, y + 4, 2, h - 8, '#fff'); R.rect(x + w - 4, y + 4, 2, h - 8, '#fff');
    R.rect(x + 3, y + 3, 1, 1, '#fff'); R.rect(x + w - 4, y + 3, 1, 1, '#fff');
    R.rect(x + 3, y + h - 4, 1, 1, '#fff'); R.rect(x + w - 4, y + h - 4, 1, 1, '#fff');
  }
};
function wrapText(s, maxW, size) {
  const out = [];
  for (const para of String(s).split('\n')) {
    let line = '', w = 0;
    for (const ch of para) {
      const c = chW(ch, size || 12);
      if (w + c > maxW && !'，。！？、」…—）'.includes(ch)) { out.push(line); line = ''; w = 0; }
      line += ch; w += c;
    }
    out.push(line);
  }
  return out;
}

/* ---------- 主循环 / 场景 / 协程 ---------- */
let scene = null, busy = 0;
const ui = [], timers = [];
const FX = { fade: 0, flash: 0, shake: 0 };
const Blank = { update() { }, draw() { } };

function wait(n) { return new Promise(r => timers.push({ n, r })); }
function run(fn) { busy++; return Promise.resolve().then(fn).catch(e => console.error(e)).finally(() => { busy--; }); }
async function fadeOut(n) { n = n || 12; for (let i = 1; i <= n; i++) { FX.fade = i / n; await wait(1); } }
async function fadeIn(n) { n = n || 12; for (let i = n - 1; i >= 0; i--) { FX.fade = i / n; await wait(1); } }

function step() {
  FR++; In.tick();
  for (let i = timers.length - 1; i >= 0; i--) { const t = timers[i]; if (--t.n <= 0) { timers.splice(i, 1); t.r(); } }
  if (ui.length) ui[ui.length - 1].update();
  else if (scene && !busy) scene.update();
  if (scene && scene.tick) scene.tick();
  if (FX.shake > 0) FX.shake--;
  if (FX.flash > 0) FX.flash--;
  In.end();
}
function render() {
  cx.fillStyle = '#000'; cx.fillRect(0, 0, cv.width, cv.height);
  R.ox = R.oy = 0;
  if (FX.shake > 0) { R.ox = ri(-2, 2); R.oy = ri(-2, 2); }
  if (scene) scene.draw();
  R.ox = R.oy = 0;
  for (const w of ui) w.draw();
  if (FX.flash > 0) { cx.globalAlpha = Math.min(1, FX.flash / 5); cx.fillStyle = '#fff'; cx.fillRect(0, 0, cv.width, cv.height); cx.globalAlpha = 1; }
  if (FX.fade > 0) { cx.globalAlpha = FX.fade; cx.fillStyle = '#000'; cx.fillRect(0, 0, cv.width, cv.height); cx.globalAlpha = 1; }
}
let lastT = 0, acc = 0;
function loop(t) {
  const dt = Math.min(0.1, (t - lastT) / 1000); lastT = t; acc += dt;
  render();                                             // 先画再算：协程在上一帧末尾打开的窗口，这一帧就能看到，不会闪
  let n = 0;
  while (acc >= 1 / 60 && n < 4) { step(); acc -= 1 / 60; n++; }
  if (n >= 4) acc = 0;
  requestAnimationFrame(loop);
}

/* ---------- UI 部件（全部返回 Promise，可在剧情脚本里 await） ---------- */
function closeW(w) { const i = ui.indexOf(w); if (i >= 0) ui.splice(i, 1); }
function panel(draw) { const w = { update() { }, draw }; ui.push(w); return { close() { closeW(w); } }; }
function waitKey() {
  return new Promise(res => { const w = { update() { if (In.hit.a || In.hit.b) { closeW(w); res(); } }, draw() { } }; ui.push(w); });
}
function drawLines(lines, n) {
  R.win(8, 168, 304, 66);
  let left = n;
  lines.forEach((l, i) => { if (left > 0) R.text(l.slice(0, left), 18, 177 + i * 18); left -= l.length; });
}
function say(text, name) {
  if (Array.isArray(text)) return (async () => { for (const t of text) await say(t, name); })();
  return new Promise(res => {
    const lines = wrapText(text, 284), per = 3;
    let page = 0, n = 0, done = false;
    const cur = () => lines.slice(page * per, page * per + per);
    const total = () => cur().join('').length;
    const w = {
      update() {
        if (!done) {
          n++; if (n % 3 === 1) Snd.sfx('blip');
          if (n >= total() || In.hit.a || In.hit.b) { n = total(); done = true; }
        } else if (In.hit.a || In.hit.b) {
          if ((page + 1) * per < lines.length) { page++; n = 0; done = false; }
          else { closeW(w); res(); }
        }
      },
      draw() {
        drawLines(cur(), n);
        if (name) { const nw = R.tw(name) + 20; R.win(12, 150, nw, 22); R.text(name, 22, 155, '#ffd040'); }
        if (done && (FR >> 4) & 1) R.text('▼', 294, 219, '#fff', { size: 9 });
      }
    };
    ui.push(w);
  });
}
function menu(o) {
  return new Promise(res => {
    const items = o.items.map(i => typeof i === 'string' ? { t: i } : i);
    const cols = o.cols || 1, rows = Math.ceil(items.length / cols), vis = Math.min(rows, o.rows || rows), lh = o.lh || 16;
    const cw = (o.w - 20) / cols, h = o.h || (vis * lh + 16 + (o.title ? 18 : 0));
    let sel = clamp(o.sel || 0, 0, items.length - 1), top = 0;
    const fix = () => { const r = Math.floor(sel / cols); if (r < top) top = r; if (r >= top + vis) top = r - vis + 1; };
    fix();
    const w = {
      update() {
        let s = sel;
        if (In.rep('up')) s -= cols; if (In.rep('down')) s += cols;
        if (cols > 1) { if (In.rep('left')) s -= 1; if (In.rep('right')) s += 1; }
        if (s !== sel) {
          if (s < 0) s = items.length - 1; if (s >= items.length) s = 0;
          sel = s; fix(); Snd.sfx('cur'); if (o.onSel) o.onSel(sel);
        }
        if (In.hit.a) { if (items[sel].dis) Snd.sfx('no'); else { Snd.sfx('ok'); closeW(w); res(sel); } }
        else if (In.hit.b && o.cancel !== false) { Snd.sfx('cancel'); closeW(w); res(-1); }
      },
      draw() {
        R.win(o.x, o.y, o.w, h);
        let y0 = o.y + 9;
        if (o.title) { R.text(o.title, o.x + 12, y0, '#ffd040'); y0 += 18; }
        for (let r = 0; r < vis; r++) for (let c = 0; c < cols; c++) {
          const i = (top + r) * cols + c; if (i >= items.length) continue;
          const it = items[i], x = o.x + 22 + c * cw, y = y0 + r * lh, col = it.dis ? '#777' : (it.c || '#fff');
          R.text(it.t, x, y, col);
          if (it.r) R.text(it.r, o.x + o.w - 12, y, it.dis ? '#777' : '#ffd040', { align: 'right' });
          if (i === sel && ((FR >> 3) & 3) !== 3) R.text('▶', x - 12, y + 1, '#fff', { size: 9 });
        }
        if (top > 0) R.text('▲', o.x + o.w - 16, o.y + 4, '#fff', { size: 7 });
        if (top + vis < rows) R.text('▼', o.x + o.w - 16, o.y + h - 12, '#fff', { size: 7 });
      }
    };
    w.items = items; w.pick = i => { closeW(w); res(i); };   // 供自动测试脚本直接选择
    ui.push(w); if (o.onSel) o.onSel(sel);
  });
}
async function ask(text, opts, name) {
  opts = opts || ['是', '否'];
  const lines = wrapText(text, 284).slice(0, 3);
  const pn = panel(() => {
    drawLines(lines, 999);
    if (name) { const nw = R.tw(name) + 20; R.win(12, 150, nw, 22); R.text(name, 22, 155, '#ffd040'); }
  });
  const w = Math.max(...opts.map(o => R.tw(o))) + 40;
  const i = await menu({ x: 312 - w, y: 164 - opts.length * 16 - 16, w, items: opts });
  pn.close();
  return i;
}
/* 黑底字幕 */
function crawl(pages, o) {
  o = o || {};
  return new Promise(res => {
    let p = 0, n = 0;
    const w = {
      update() {
        n++;
        if (In.hit.a || In.hit.b) {
          const len = pages[p].length;
          if (n < len * 3) n = len * 3;
          else if (p + 1 < pages.length) { p++; n = 0; }
          else { closeW(w); res(); }
        }
      },
      draw() {
        const ls = pages[p].split('\n'), y0 = 120 - ls.length * 11;
        let left = Math.floor(n / 3);
        ls.forEach((l, i) => {
          if (left > 0) R.text(l.slice(0, left), 160 - R.tw(l, o.size || 12) / 2, y0 + i * 22, o.color || '#e8e0d0', { size: o.size || 12 });
          left -= l.length;
        });
        if (n > pages[p].length * 3 + 20 && (FR >> 4) & 1) R.text('▼', 156, 214, '#888', { size: 9 });
      }
    };
    ui.push(w);
  });
}
