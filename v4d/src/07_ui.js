/* =====================================================================
 *  07 UI 层：高清 2D 画布上的菜单 / 对话 / 字幕 / HUD 绘制
 * ===================================================================== */
const FONT = '"PingFang SC","Hiragino Sans GB","Microsoft YaHei","Noto Sans CJK SC","Source Han Sans SC",sans-serif';
const UI = {
  g: null, stack: [], frames: 0, ts: 1, hudDraw: null, toastList: [], banner: null,
  init() {
    Scr.cv = document.getElementById('ui'); Scr.cx = Scr.cv.getContext('2d');
    this.g = Scr.cx;
  },
  resize() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2), cw = window.innerWidth, ch = window.innerHeight;
    const cv = Scr.cv;
    if (cv.width !== Math.round(cw * dpr) || cv.height !== Math.round(ch * dpr)) { cv.width = Math.round(cw * dpr); cv.height = Math.round(ch * dpr); }
    cv.style.width = cw + 'px'; cv.style.height = ch + 'px';
    Scr.w = cw; Scr.h = ch; Scr.dpr = dpr;
  },
  /* UI 坐标：以 1280×720 为基准的设计空间，等比缩放到屏幕上（同时处理竖屏） */
  sc() { const k = Math.min(Scr.w / 1280, Scr.h / 720); return { k: Math.max(0.45, k), ox: (Scr.w - 1280 * Math.max(0.45, k)) / 2, oy: (Scr.h - 720 * Math.max(0.45, k)) / 2 }; },
  begin() { this.resize(); const g = this.g; g.setTransform(Scr.dpr, 0, 0, Scr.dpr, 0, 0); g.clearRect(0, 0, Scr.w, Scr.h); g.textBaseline = 'top'; const he = document.getElementById('hint'); if (he) he.classList.toggle('compact', Scr.w < 1100); },
  /* 设计坐标绘制辅助 */
  X(x) { const s = this.sc(); return s.ox + x * s.k; }, Y(y) { const s = this.sc(); return s.oy + y * s.k; }, S(v) { return v * this.sc().k; },
  /* 屏幕实际可见范围（设计坐标）：宽屏时 x0<0 / x1>1280，竖屏时 y0<0 / y1>720，HUD 用它贴住真正的屏幕四角 */
  vp() { const s = this.sc(), k = s.k; const x0 = -s.ox / k, y0 = -s.oy / k; return { x0, y0, x1: x0 + Scr.w / k, y1: y0 + Scr.h / k, w: Scr.w / k, h: Scr.h / k, k }; },
  /* 整屏压暗（覆盖到屏幕四边之外，任何宽高比都不留边） */
  dim(g, a) { g.save(); g.fillStyle = 'rgba(0,0,0,' + a + ')'; g.fillRect(-4000, -4000, 9280, 8720); g.restore(); },
  busy() { return this.stack.length > 0; },
  push(w) { w.t = 0; this.stack.push(w); return w; },
  remove(w) { const i = this.stack.indexOf(w); if (i >= 0) this.stack.splice(i, 1); },
  update(dt) {
    this.frames++;
    // 提示条
    for (const t of this.toastList) t.life -= dt; this.toastList = this.toastList.filter(t => t.life > 0);
    if (this.banner) { this.banner.t += dt; if (this.banner.t > this.banner.life) this.banner = null; }
    // 只让最顶层、未阻塞的组件更新
    for (let i = this.stack.length - 1; i >= 0; i--) { const w = this.stack[i]; w.t += dt; if (w.update && w.update(dt) === 'close') this.stack.splice(i, 1); if (w.modal) break; }
    if (Keys3.uiKey) { const k = Keys3.uiKey; Keys3.uiKey = null; this.key(k); }
  },
  draw(dt) {
    this.begin(); const g = this.g, s = this.sc();
    g.save(); g.translate(s.ox, s.oy); g.scale(s.k, s.k);
    if (this.hudDraw) { g.save(); this.hudDraw(g, dt); g.restore(); }
    for (const w of this.stack) { g.save(); if (w.draw) w.draw(g, dt); g.restore(); }
    // 提示条
    let ty = this.vp().y0 + 120;
    for (const t of this.toastList) { const a = Math.min(1, t.life / 0.4, t.t / 0.2); g.globalAlpha = a; this.toast(g, t.text, t.sub, 640, ty, t.col); ty += 54; g.globalAlpha = 1; }
    if (this.banner) { const b = this.banner, a = Math.min(1, (b.life - b.t) / 0.6, b.t / 0.4); g.globalAlpha = clamp(a, 0, 1); this.bannerDraw(g, b); g.globalAlpha = 1; }
    g.restore();
  },
  /* 通用样式 ---------- */
  font(g, size, bold) { g.font = `${bold ? '700' : '500'} ${size}px ${FONT}`; },
  text(g, s, x, y, o) {
    o = o || {}; this.font(g, o.size || 24, o.bold); g.textAlign = o.align || 'left'; g.textBaseline = o.base || 'top';
    if (o.shadow !== false) { g.fillStyle = 'rgba(0,0,0,.75)'; g.fillText(s, x + (o.sx === undefined ? 2 : o.sx), y + (o.sy === undefined ? 2 : o.sy)); }
    if (o.stroke) { g.lineWidth = o.sw || 4; g.strokeStyle = o.stroke; g.lineJoin = 'round'; g.strokeText(s, x, y); }
    g.fillStyle = o.col || '#fff'; g.fillText(s, x, y);
  },
  tw(g, s, size, bold) { this.font(g, size, bold); return g.measureText(s).width; },
  roundRect(g, x, y, w, h, r) { g.beginPath(); g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + h, r); g.arcTo(x + w, y + h, x, y + h, r); g.arcTo(x, y + h, x, y, r); g.arcTo(x, y, x + w, y, r); g.closePath(); },
  panelBox(g, x, y, w, h, o) {
    o = o || {}; const r = o.r === undefined ? 12 : o.r;
    g.save();
    g.shadowColor = 'rgba(0,0,0,.6)'; g.shadowBlur = 24; g.shadowOffsetY = 6;
    this.roundRect(g, x, y, w, h, r); g.fillStyle = o.bg || 'rgba(14,11,16,.9)'; g.fill();
    g.restore();
    this.roundRect(g, x, y, w, h, r);
    g.lineWidth = 2; g.strokeStyle = o.border || 'rgba(255,190,120,.35)'; g.stroke();
    // 顶部高光
    g.save(); this.roundRect(g, x, y, w, h, r); g.clip();
    const gr = g.createLinearGradient(0, y, 0, y + h); gr.addColorStop(0, 'rgba(255,255,255,.07)'); gr.addColorStop(0.25, 'rgba(255,255,255,0)'); gr.addColorStop(1, 'rgba(0,0,0,.18)');
    g.fillStyle = gr; g.fillRect(x, y, w, h); g.restore();
  },
  wrap(g, text, maxW, size, bold) {
    this.font(g, size, bold); const out = [];
    for (const para of String(text).split('\n')) {
      let line = '', w = 0;
      for (const ch of para) {
        const cw = g.measureText(ch).width;
        if (w + cw > maxW && line && !'，。！？、」』）…—》'.includes(ch)) { out.push(line); line = ''; w = 0; }
        line += ch; w += cw;
      }
      out.push(line);
    }
    return out;
  },
  /* 顶部横幅（地名 / 任务） */
  showBanner(title, sub, life, col) { this.banner = { title, sub, life: life || 3.2, t: 0, col: col || '#ffd890' }; },
  bannerDraw(g, b) {
    const vp = this.vp(), w = Math.max(this.tw(g, b.title, 40, true), b.sub ? this.tw(g, b.sub, 20) : 0) + 100, x = 640 - w / 2, y = vp.y0 + 86 - (1 - Math.min(1, b.t / 0.35)) * 14;
    g.fillStyle = 'rgba(10,8,12,.62)'; g.fillRect(vp.x0, y - 14, vp.w, 112);
    const gr = g.createLinearGradient(x, 0, x + w, 0); gr.addColorStop(0, 'rgba(255,180,90,0)'); gr.addColorStop(0.5, 'rgba(255,190,100,.9)'); gr.addColorStop(1, 'rgba(255,180,90,0)');
    g.fillStyle = gr; g.fillRect(x, y - 14, w, 2); g.fillRect(x, y + 90, w, 2);
    this.text(g, b.title, 640, y, { size: 40, bold: true, align: 'center', col: b.col, stroke: 'rgba(20,10,8,.9)', sw: 6 });
    if (b.sub) this.text(g, b.sub, 640, y + 52, { size: 20, align: 'center', col: '#e8dcc8' });
  },
  toast(g, text, sub, x, y, col) {
    const w = Math.max(this.tw(g, text, 26, true), sub ? this.tw(g, sub, 18) : 0) + 64, h = sub ? 78 : 50, bx = x - w / 2;
    this.panelBox(g, bx, y, w, h, { r: 10, bg: 'rgba(16,12,14,.88)', border: 'rgba(255,190,110,.4)' });
    g.fillStyle = col || '#ffd060'; g.fillRect(bx, y + 10, 4, h - 20);
    this.text(g, text, x, y + 10, { size: 26, bold: true, align: 'center', col: '#fff' });
    if (sub) this.text(g, sub, x, y + 46, { size: 18, align: 'center', col: '#d8c8a8' });
  },
  toastMsg(text, sub, col, life) { this.toastList.push({ text, sub, col, life: life || 2.6, t: 0 }); if (this.toastList.length > 3) this.toastList.shift(); },
  /* 按键路由（键盘/点击） */
  key(k) {
    if (!this.stack.length) return;
    const w = this.stack[this.stack.length - 1]; if (w.onKey && w.onKey(k) === true) return;
    if (w.rawKey && w.rawKey(k)) return;
    if (k === 'a') { w.onConfirm && w.onConfirm(); }
    else if (k === 'b') { w.onCancel && w.onCancel(); }
    else if (k === 'up' || k === 'down' || k === 'left' || k === 'right') { w.onMove && w.onMove(k); }
  },
  mousedown(e) {
    for (let i = this.stack.length - 1; i >= 0; i--) { const w = this.stack[i]; if (w.onClick) { if (w.onClick(e) !== false) return; } if (w.modal) { w.onClickAny && w.onClickAny(e); return; } }
  },
  mouseup() { },
  /* ---------- 对话 ---------- */
  say(text, name, o) {
    if (typeof text === 'string' && text.indexOf("\n") >= 0 && text.indexOf("\n") !== text.length - 1 && !(o && o.nobreak)) text = text.split("\n").filter(s => s.length);
    o = o || {};
    if (Array.isArray(text)) return (async () => { for (const t of text) await UI.say(t, name, o); })();
    return new Promise(res => {
      const g0 = this.g; const full = String(text); let shown = 0, done = false, t = 0, pages = null, pageIdx = 0;
      const W = 980, LH = 38, maxLines = 3;
      const w = {
        modal: true, modalType: 'say',
        init() { const g = UI.g; this.lines = UI.wrap(g, full, W - 76, 26); this.pages = []; for (let i = 0; i < this.lines.length; i += maxLines) this.pages.push(this.lines.slice(i, i + maxLines)); this.page = 0; this.shown = 0; this.done = false; this.t = 0; this.full = this.pages.map(p => p.join('')).join(''); },
        startPage() { this.shown = 0; this.done = false; },
        update(dt) { this.t += dt; const cur = this.pages[this.page].join(''); if (!this.done) { const before = Math.floor(this.shown); this.shown = Math.min(cur.length, this.shown + dt * 46); if (Math.floor(this.shown) > before && Math.floor(this.shown) % 2 === 0) Snd.sfx('blip'); if (this.shown >= cur.length) this.done = true; } },
        confirm() {
          const cur = this.pages[this.page].join('');
          if (!this.done) { this.shown = cur.length; this.done = true; Snd.sfx('cur'); return; }
          if (this.page < this.pages.length - 1) { this.page++; this.startPage(); Snd.sfx('cur'); return; }
          Snd.sfx('cancel'); UI.remove(w); res();
        },
        onKey(k) { if (k === 'a' || k === 'b') { this.confirm(); return true; } if (k === 'up') { if (this.page > 0) { this.page--; this.startPage(); } return true; } },
        onClick() { this.confirm(); },
        draw(g) {
          const h = 186, y = UI.vp().y1 - h - 34, x = 640 - W / 2;
          UI.panelBox(g, x, y, W, h, { bg: 'rgba(10,8,12,.9)', border: 'rgba(255,200,130,.42)' });
          // 名字牌
          if (name) { const nw = UI.tw(g, name, 24, true) + 44; UI.panelBox(g, x + 26, y - 28, nw, 46, { r: 10, bg: 'rgba(60,20,18,.96)', border: 'rgba(255,140,100,.55)' }); UI.text(g, name, x + 26 + nw / 2, y - 20, { size: 24, bold: true, align: 'center', col: '#ffe2a0' }); }
          const cur = this.pages[this.page]; let left = Math.floor(this.shown);
          for (let i = 0; i < cur.length; i++) { const s = cur[i]; const take = Math.max(0, Math.min(s.length, left)); if (take > 0) UI.text(g, s.slice(0, take), x + 38, y + 30 + i * LH, { size: 26, col: '#f2ece0' }); left -= s.length; }
          if (this.done && (this.t * 2.5 | 0) % 2 === 0) UI.text(g, this.page < this.pages.length - 1 ? '▼' : '◆', x + W - 46, y + h - 46, { size: 22, col: '#ffcf70' });
        }
      };
      w.init(); this.push(w);
    });
  },
  /* ---------- 菜单 ---------- */
  menu(o) {
    o = Object.assign({ x: 0, y: 0, w: 320, items: [], sel: 0, cols: 1, lh: 44, size: 24, title: '', cancel: true, onSel: null, dim: false, desc: null }, o);
    return new Promise(res => {
      const items = o.items.map(it => typeof it === 'string' ? { t: it } : it);
      const cols = o.cols, rows = Math.ceil(items.length / cols), vis = Math.min(rows, o.rows || rows);
      let sel = clamp(o.sel || 0, 0, items.length - 1), top = 0, t = 0, clickRects = [];
      const fix = () => { const r = Math.floor(sel / cols); if (r < top) top = r; if (r >= top + vis) top = r - vis + 1; };
      fix();
      const w = {
        modal: true, modalType: 'menu',
        update(dt) { this.t += dt; },
        onKey(k) {
          let s = sel;
          if (k === 'up') s -= cols; if (k === 'down') s += cols; if (cols > 1) { if (k === 'left') s -= 1; if (k === 'right') s += 1; }
          if (k === 'left' && cols === 1 && o.onLeft) { o.onLeft(s); return true; } if (k === 'right' && cols === 1 && o.onRight) { o.onRight(s); return true; }
          if (s !== sel) { if (s < 0) s = items.length - 1; if (s >= items.length) s = 0; sel = s; fix(); Snd.sfx('cur'); o.onSel && o.onSel(sel); return true; }
          if (k === 'a' || k === 'confirm') { if (items[sel].dis) { Snd.sfx('no'); return true; } Snd.sfx('ok'); UI.remove(w); res(sel); return true; }
          if (k === 'b' || k === 'cancel') { if (o.cancel !== false) { Snd.sfx('cancel'); UI.remove(w); res(-1); } return true; }
        },
        confirm() { this.onKey('a'); }, onCancel() { if (o.cancel !== false) this.onKey('b'); },
        onClick(e) { const s = UI.sc(); const mx = (e.clientX - s.ox) / s.k, my = (e.clientY - s.oy) / s.k; for (const r of clickRects) if (mx >= r.x && mx <= r.x + r.w && my >= r.y && my <= r.y + r.h) { if (r.i === sel) this.onKey('a'); else { sel = r.i; fix(); Snd.sfx('cur'); o.onSel && o.onSel(sel); } return true; } return false; },
        draw(g) {
          const lh = o.lh, pad = 18, titleH = o.title ? 40 : 0, h = vis * lh + pad * 2 + titleH;
          if (o.dim) { UI.dim(g, 0.45); }
          UI.panelBox(g, o.x, o.y, o.w, h);
          let y0 = o.y + pad;
          if (o.title) { UI.text(g, o.title, o.x + 22, y0 + 2, { size: 22, bold: true, col: '#ffd680' }); g.fillStyle = 'rgba(255,190,110,.25)'; g.fillRect(o.x + 18, y0 + 32, o.w - 36, 1.5); y0 += titleH; }
          clickRects = [];
          const cw = (o.w - pad * 2 - 28) / cols;
          for (let r = 0; r < vis; r++) for (let c = 0; c < cols; c++) {
            const i = (top + r) * cols + c; if (i >= items.length) continue;
            const it = items[i], x = o.x + pad + 26 + c * cw, y = y0 + r * lh + 6;
            clickRects.push({ x: o.x + pad + c * cw, y: y0 + r * lh, w: cw, h: lh, i });
            if (i === sel) { UI.roundRect(g, o.x + pad + 6 + c * cw, y0 + r * lh + 1, cw - 4, lh - 2, 8); g.fillStyle = 'rgba(255,170,80,.16)'; g.fill(); g.fillStyle = '#ffc860'; g.fillRect(o.x + pad + 6 + c * cw, y0 + r * lh + 1, 4, lh - 2); }
            const col = it.dis ? '#7a7268' : (it.c || '#f4eee2');
            UI.text(g, it.t, x, y, { size: o.size, bold: i === sel, col });
            if (it.r) UI.text(g, it.r, o.x + o.w - 22 + c * 0 - (cols > 1 ? (cols - 1 - c) * cw * 0 : 0), y, { size: o.size - 3, align: 'right', col: it.dis ? '#7a7268' : '#ffd060' });
            if (i === sel) { const bob = Math.sin(this.t * 7) * 2; UI.text(g, '▶', x - 26 + bob, y + 2, { size: o.size - 6, col: '#ffc860' }); }
          }
          if (top > 0) UI.text(g, '▲', o.x + o.w - 30, o.y + 6, { size: 14, col: '#ffc860' });
          if (top + vis < rows) UI.text(g, '▼', o.x + o.w - 30, o.y + h - 22, { size: 14, col: '#ffc860' });
        }
      };
      w.items = items; w.pick = i => { UI.remove(w); res(i); };
      this.push(w); if (o.onSel) o.onSel(sel);
    });
  },
  async ask(text, opts, name) {
    opts = opts || ['是', '否'];
    const pw = 290, lh = 42, ph = opts.length * lh + 36, pn = this.panel(() => { });
    // 直接复用 say 的布局：先显示文本，同时右侧选项
    return new Promise(res => {
      const W = 980, x = 640 - W / 2, y = UI.vp().y1 - 186 - 34;
      const w = {
        modal: true, modalType: 'ask',
        update(dt) { this.t += dt; },
        onKey(k) {
          if (k === 'up') { sel = (sel + opts.length - 1) % opts.length; Snd.sfx('cur'); return true; }
          if (k === 'down') { sel = (sel + 1) % opts.length; Snd.sfx('cur'); return true; }
          if (k === 'left' || k === 'right') { sel = (sel + 1) % opts.length; Snd.sfx('cur'); return true; }
          if (k === 'a') { Snd.sfx('ok'); UI.remove(w); res(sel); return true; }
          if (k === 'b') { Snd.sfx('cancel'); UI.remove(w); res(-1); return true; }
          return true;
        },
        draw(g) {
          UI.panelBox(g, x, y, W, 186, { bg: 'rgba(10,8,12,.9)', border: 'rgba(255,200,130,.42)' });
          if (name) { const nw = UI.tw(g, name, 24, true) + 44; UI.panelBox(g, x + 26, y - 28, nw, 46, { r: 10, bg: 'rgba(60,20,18,.96)', border: 'rgba(255,140,100,.55)' }); UI.text(g, name, x + 26 + nw / 2, y - 20, { size: 24, bold: true, align: 'center', col: '#ffe2a0' }); }
          const lines = UI.wrap(g, text, W - 76 - pw - 10, 26); lines.slice(0, 3).forEach((s, i) => UI.text(g, s, x + 38, y + 30 + i * 38, { size: 26, col: '#f2ece0' }));
          const bx = x + W - pw - 10, bw = pw;
          UI.panelBox(g, bx, y + 12, bw, ph, { r: 10, bg: 'rgba(20,14,16,.96)', border: 'rgba(255,190,110,.5)' });
          opts.forEach((t, i) => { const yy = y + 30 + i * lh; if (i === sel) { UI.roundRect(g, bx + 8, yy - 2, bw - 16, lh - 4, 8); g.fillStyle = 'rgba(255,170,80,.2)'; g.fill(); } UI.text(g, t, bx + 44, yy + 4, { size: 24, bold: i === sel, col: i === sel ? '#ffe2a0' : '#e4dcd0' }); if (i === sel) UI.text(g, '▶', bx + 16, yy + 6, { size: 20, col: '#ffc860' }); });
        }
      };
      let sel = 0; w.t = 0; UI.push(w);
      pn.close();
    });
  },
  /* 黑底字幕页 */
  crawl(pages, o) {
    o = o || {};
    return new Promise(res => {
      let p = 0, n = 0;
      const w = {
        modal: true,
        update(dt) { n += dt * 30; },
        onKey(k) { if (k === 'a' || k === 'b') { const len = [...pages[p]].length; if (n < len * 3.2) n = len * 3.2; else if (p < pages.length - 1) { p++; n = 0; Snd.sfx('cur'); } else { UI.remove(w); res(); } } return true; },
        onClick() { this.onKey('a'); },
        draw(g) {
          g.fillStyle = '#000'; g.fillRect(-2000, -2000, 6000, 6000);
          const ls = pages[p].split('\n'), size = o.size || 30, lh = size * 2.1, y0 = 360 - ls.length * lh / 2;
          let left = Math.floor(n / 3.2);
          ls.forEach((l, i) => { const ch = [...l]; const take = Math.min(ch.length, Math.max(0, left)); if (take > 0) UI.text(g, ch.slice(0, take).join(''), 640, y0 + i * lh, { size, align: 'center', col: o.color || '#e8e0d0', shadow: false }); left -= ch.length; });
          if (n > [...pages[p]].length * 3.2 + 30 && ((UI.frames / 20) | 0) % 2 === 0) UI.text(g, '▼', 640, 660, { size: 22, align: 'center', col: '#b8a888', shadow: false });
        }
      };
      UI.push(w);
    });
  },
  /* 面板：返回 {close, w} */
  panel(draw, o) { const w = { draw, update: null, modal: !!(o && o.modal), onKey: o && o.onKey }; this.push(w); return { close() { UI.remove(w); }, w }; },
  /* 按键等待 */
  waitKey() { return new Promise(res => { const w = { update() { }, onKey(k) { if (k === 'a' || k === 'b') { UI.remove(w); Snd.sfx('cur'); res(k); } return true; } }; this.push(w); }); },
  wait(sec) { return new Promise(res => { let t = 0; const w = { update(dt) { t += dt; if (t >= sec) { UI.remove(w); res(); } } }; this.push(w); }); },
  /* HUD 辅助：左上角战车状态框 等由游戏层绘制 */
};
