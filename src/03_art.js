/* =====================================================================
 *  03 美术：所有像素画都在启动时由代码绘制（地图块 / 角色 / 敌人 / 背景）
 * ===================================================================== */
function mk(w, h, fn) { const c = document.createElement('canvas'); c.width = w; c.height = h; fn(c.getContext('2d'), w, h); return c; }
function hexRGB(c) { const n = parseInt(c.slice(1), 16); return [n >> 16, n >> 8 & 255, n & 255]; }
const P = {
  r(g, x, y, w, h, c) { g.fillStyle = c; g.fillRect(Math.round(x), Math.round(y), Math.round(w), Math.round(h)); },
  e(g, x, y, rx, ry, c) {
    g.fillStyle = c;
    for (let j = -ry; j <= ry; j++) { const s = Math.round(rx * Math.sqrt(Math.max(0, 1 - j * j / ((ry + .4) * (ry + .4))))); g.fillRect(x - s, y + j, s * 2 + 1, 1); }
  },
  l(g, x0, y0, x1, y1, c, t) {
    t = t || 1; g.fillStyle = c;
    const n = Math.max(Math.abs(x1 - x0), Math.abs(y1 - y0)) || 1;
    for (let i = 0; i <= n; i++) g.fillRect(Math.round(x0 + (x1 - x0) * i / n), Math.round(y0 + (y1 - y0) * i / n), t, t);
  }
};
/* 自动描边：给不透明像素外圈加一圈深色，立刻就有“精灵图”的质感 */
function outline(c, col) {
  const g = c.getContext('2d'), w = c.width, h = c.height, im = g.getImageData(0, 0, w, h), d = im.data, src = new Uint8Array(w * h);
  for (let i = 0; i < w * h; i++) src[i] = d[i * 4 + 3] > 0 ? 1 : 0;
  const [r, gg, b] = hexRGB(col || '#1a1018');
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const i = y * w + x; if (src[i]) continue;
    if ((x > 0 && src[i - 1]) || (x < w - 1 && src[i + 1]) || (y > 0 && src[i - w]) || (y < h - 1 && src[i + w])) { d[i * 4] = r; d[i * 4 + 1] = gg; d[i * 4 + 2] = b; d[i * 4 + 3] = 255; }
  }
  g.putImageData(im, 0, 0); return c;
}
function whiten(c) { return mk(c.width, c.height, g => { g.drawImage(c, 0, 0); g.globalCompositeOperation = 'source-in'; g.fillStyle = '#fff'; g.fillRect(0, 0, c.width, c.height); }); }
function flipC(c) { return mk(c.width, c.height, g => { g.translate(c.width, 0); g.scale(-1, 1); g.drawImage(c, 0, 0); }); }

const T = {
  SAND: 0, DUNE: 1, GRASS: 2, ROCK: 3, WATER: 4, ROAD: 5, RUIN: 6, TREE: 7, TOWN: 8, CAVE: 9, FORT: 10,
  DIRT: 11, PAVE: 12, WALL: 13, ROOF: 14, DOOR: 15, FENCE: 16, DTREE: 17, BARREL: 18,
  FLOOR: 19, CWALL: 20, EXIT: 21, METAL: 22, MWALL: 23, CRATE: 24, MEXIT: 25
};
const SOLID = [];
[T.ROCK, T.WATER, T.RUIN, T.TREE, T.WALL, T.ROOF, T.DOOR, T.FENCE, T.DTREE, T.BARREL, T.CWALL, T.MWALL, T.CRATE].forEach(i => SOLID[i] = 1);
const TILE = [], SPR = {}, SPRW = {}, BG = {};
const MINI_COL = ['#d9b36c', '#c9a058', '#a89a52', '#6a5a4e', '#2f7f78', '#a08a6c', '#8a8a8a', '#6a5a36', '#fff', '#fff', '#fff'];

function buildTiles() {
  const sp = (g, seed, base, cs, n) => { const r = mulberry(seed); P.r(g, 0, 0, 16, 16, base); for (let i = 0; i < n; i++) P.r(g, r() * 16 | 0, r() * 16 | 0, 1, 1, cs[i % cs.length]); };
  const sand = (g, s) => sp(g, s || 1, '#d9b36c', ['#c79f58', '#e9cc8c', '#c79f58'], 16);
  const dirt = (g, s) => sp(g, s || 2, '#b9976a', ['#a38358', '#cbab7e'], 14);
  const cave = (g, s) => sp(g, s || 3, '#4c423c', ['#3e3632', '#5c5048'], 14);
  const metal = g => {
    P.r(g, 0, 0, 16, 16, '#5a5e6c'); P.r(g, 0, 0, 16, 1, '#6e7282'); P.r(g, 0, 0, 1, 16, '#6e7282'); P.r(g, 0, 15, 16, 1, '#444856'); P.r(g, 15, 0, 1, 16, '#444856');
    for (const [x, y] of [[2, 2], [13, 2], [2, 13], [13, 13]]) P.r(g, x, y, 1, 1, '#8a8e9c');
  };
  const tree = (g) => {
    const c = '#4a3626';
    P.r(g, 7, 6, 2, 9, c); P.l(g, 8, 8, 4, 4, c); P.l(g, 8, 7, 12, 3, c); P.l(g, 8, 10, 12, 8, c); P.l(g, 4, 4, 3, 2, c); P.l(g, 12, 3, 13, 1, c); P.r(g, 6, 14, 4, 1, '#3a2a1c');
  };
  const t = (id, fn) => { TILE[id] = mk(16, 16, fn); };
  t(T.SAND, g => sand(g));
  t(T.DUNE, g => {
    sand(g, 5);
    for (const y of [3, 9, 14]) for (let x = 0; x < 16; x++) { const yy = y + Math.round(Math.sin(x * Math.PI / 8 + y) * 1.2); P.r(g, x, yy, 1, 1, '#b98d48'); P.r(g, x, yy - 1, 1, 1, '#f0d898'); }
  });
  t(T.GRASS, g => {
    sp(g, 7, '#c6ab66', ['#a89a4e', '#d8bc78'], 14);
    for (const [x, y] of [[2, 4], [9, 2], [12, 9], [5, 11], [14, 14]]) { P.r(g, x, y, 1, 3, '#6f7a36'); P.r(g, x - 1, y + 1, 1, 2, '#8a8a42'); P.r(g, x + 1, y + 1, 1, 2, '#58642c'); }
  });
  t(T.ROCK, g => {
    sand(g, 8);
    const peak = (cx0, top, hh, l, d) => { for (let i = 0; i < hh; i++) { const w = Math.round(i * .7) + 1; P.r(g, cx0 - w, top + i, w, 1, l); P.r(g, cx0, top + i, w, 1, d); } };
    peak(6, 2, 12, '#a8927a', '#6a5a4e'); peak(11, 6, 9, '#98846e', '#58493e'); P.r(g, 5, 2, 2, 2, '#c8b8a0');
  });
  TILE[T.WATER] = [0, 1].map(f => mk(16, 16, g => {
    P.r(g, 0, 0, 16, 16, '#2f7f78'); const r = mulberry(11);
    for (let i = 0; i < 6; i++) { const x = r() * 16 | 0, y = r() * 16 | 0; P.r(g, (x + f * 4) % 13, y, 3, 1, '#7fd0b8'); P.r(g, (x + 5 + f * 2) % 14, (y + 7) % 16, 2, 1, '#1f5f5c'); }
  }));
  t(T.ROAD, g => sp(g, 13, '#a08a6c', ['#8c7658', '#b49e80'], 20));
  t(T.RUIN, g => {
    sand(g, 14);
    P.r(g, 2, 6, 5, 9, '#8a8a8a'); P.r(g, 2, 6, 5, 1, '#b4b4b4'); P.r(g, 4, 3, 2, 3, '#8a8a8a'); P.r(g, 9, 9, 5, 6, '#767676'); P.r(g, 9, 9, 5, 1, '#a0a0a0');
    P.r(g, 3, 9, 1, 3, '#5a5a5a'); P.r(g, 11, 11, 2, 1, '#565656'); P.r(g, 6, 14, 3, 1, '#6a6a6a');
  });
  t(T.TREE, g => { sand(g, 15); tree(g); });
  t(T.TOWN, g => {
    sand(g, 16);
    P.r(g, 2, 7, 6, 7, '#e8dcc0'); P.r(g, 1, 5, 8, 3, '#b84a30'); P.r(g, 4, 11, 2, 3, '#5a3820');
    P.r(g, 9, 9, 5, 5, '#e0d2b4'); P.r(g, 8, 7, 7, 3, '#8a5a3a'); P.r(g, 11, 12, 1, 2, '#5a3820'); P.r(g, 1, 14, 14, 1, '#b08a50');
  });
  t(T.CAVE, g => {
    sand(g, 17);
    P.e(g, 8, 10, 7, 5, '#7a6858'); P.e(g, 7, 8, 5, 3, '#9a8672'); P.e(g, 8, 11, 3, 3, '#100c10'); P.r(g, 5, 12, 7, 3, '#100c10');
  });
  t(T.FORT, g => {
    sand(g, 18);
    P.r(g, 1, 6, 14, 9, '#4a4a56'); P.r(g, 1, 6, 14, 1, '#6e6e7c'); for (const x of [1, 5, 9, 13]) P.r(g, x, 4, 2, 2, '#4a4a56');
    P.r(g, 6, 10, 4, 5, '#18141c'); P.r(g, 8, 0, 1, 5, '#aaa'); P.r(g, 9, 0, 4, 3, '#d02818'); P.r(g, 3, 9, 1, 1, '#f0d060'); P.r(g, 12, 9, 1, 1, '#f0d060');
  });
  t(T.DIRT, g => dirt(g));
  t(T.PAVE, g => {
    P.r(g, 0, 0, 16, 16, '#a9a39a'); const c = '#8e8880';
    P.r(g, 0, 7, 16, 1, c); P.r(g, 0, 15, 16, 1, c); P.r(g, 7, 0, 1, 8, c); P.r(g, 15, 0, 1, 8, c); P.r(g, 3, 8, 1, 8, c); P.r(g, 11, 8, 1, 8, c);
    P.r(g, 2, 2, 2, 1, '#bcb6ae'); P.r(g, 10, 11, 2, 1, '#bcb6ae');
  });
  t(T.WALL, g => {
    P.r(g, 0, 0, 16, 16, '#dccdae'); P.r(g, 0, 5, 16, 1, '#c4b594'); P.r(g, 0, 11, 16, 1, '#c4b594'); P.r(g, 0, 15, 16, 1, '#a89878');
    P.r(g, 4, 3, 8, 8, '#6a4a30'); P.r(g, 5, 4, 6, 6, '#7fb0cc'); P.r(g, 5, 4, 6, 2, '#b8dcec'); P.r(g, 8, 4, 1, 6, '#6a4a30');
  });
  t(T.ROOF, g => {
    P.r(g, 0, 0, 16, 16, '#b24a32');
    for (let k = 0; k < 4; k++) { P.r(g, 0, k * 4 + 3, 16, 1, '#8a3422'); P.r(g, 0, k * 4, 16, 1, '#c85e44'); for (let x = (k & 1) * 4; x < 16; x += 8) P.r(g, x, k * 4, 1, 3, '#8a3422'); }
  });
  t(T.DOOR, g => {
    P.r(g, 0, 0, 16, 16, '#dccdae'); P.r(g, 0, 15, 16, 1, '#a89878');
    P.r(g, 3, 2, 10, 14, '#5a3820'); P.r(g, 4, 3, 8, 13, '#8a5c38'); P.r(g, 4, 3, 8, 1, '#a87848'); P.r(g, 10, 9, 1, 2, '#f0d060'); P.r(g, 7, 3, 1, 13, '#74482a');
  });
  t(T.FENCE, g => {
    dirt(g, 21); P.r(g, 0, 6, 16, 2, '#8f6c46'); P.r(g, 0, 10, 16, 2, '#8f6c46'); P.r(g, 0, 8, 16, 1, '#6a4c30');
    P.r(g, 1, 3, 2, 11, '#7a5a3a'); P.r(g, 13, 3, 2, 11, '#7a5a3a'); P.r(g, 1, 3, 2, 1, '#a88a60'); P.r(g, 13, 3, 2, 1, '#a88a60');
  });
  t(T.DTREE, g => { dirt(g, 22); tree(g); });
  t(T.BARREL, g => {
    dirt(g, 23); P.r(g, 4, 4, 8, 10, '#6a7a5a'); P.r(g, 4, 4, 2, 10, '#8a9a7a'); P.r(g, 4, 6, 8, 1, '#39452e'); P.r(g, 4, 11, 8, 1, '#39452e');
    P.r(g, 5, 3, 6, 1, '#9aaa8a'); P.r(g, 4, 14, 8, 1, '#2c3424');
  });
  t(T.FLOOR, g => cave(g));
  t(T.CWALL, g => {
    sp(g, 24, '#241e24', ['#322a32', '#1a161a'], 22); P.r(g, 2, 2, 5, 3, '#3a323a'); P.r(g, 9, 6, 5, 3, '#342c34'); P.r(g, 3, 9, 4, 2, '#302830');
    P.r(g, 0, 13, 16, 3, '#151118'); P.r(g, 2, 2, 5, 1, '#4a404a'); P.r(g, 9, 6, 5, 1, '#443a44');
  });
  t(T.EXIT, g => { cave(g, 25); P.r(g, 2, 1, 12, 14, '#8a7a5a'); P.r(g, 3, 2, 10, 12, '#e8dca8'); P.r(g, 4, 3, 8, 10, '#fff8d8'); for (let i = 0; i < 4; i++) P.r(g, 3, 4 + i * 3, 10, 1, '#c8b888'); });
  t(T.METAL, g => metal(g));
  t(T.MWALL, g => {
    P.r(g, 0, 0, 16, 16, '#2c2e3a'); P.r(g, 0, 0, 16, 2, '#454858'); P.r(g, 0, 11, 16, 3, '#e0b020');
    for (let x = 0; x < 16; x += 6) { P.r(g, x, 11, 3, 1, '#181818'); P.r(g, x + 1, 12, 3, 1, '#181818'); P.r(g, x + 2, 13, 3, 1, '#181818'); }
    P.r(g, 0, 14, 16, 2, '#1c1e28'); P.r(g, 3, 5, 1, 1, '#6a6e7e'); P.r(g, 12, 5, 1, 1, '#6a6e7e');
  });
  t(T.CRATE, g => {
    metal(g); P.r(g, 2, 2, 12, 12, '#8a6a3a'); P.r(g, 2, 2, 12, 1, '#b08a50'); P.r(g, 2, 13, 12, 1, '#5a4424');
    P.l(g, 3, 3, 12, 12, '#5a4424'); P.l(g, 12, 3, 3, 12, '#5a4424'); P.r(g, 2, 2, 1, 12, '#a07a44'); P.r(g, 13, 2, 1, 12, '#5a4424');
  });
  t(T.MEXIT, g => { metal(g); P.r(g, 2, 2, 12, 12, '#c8b888'); P.r(g, 3, 3, 10, 10, '#fff8d8'); P.r(g, 7, 5, 2, 6, '#c08a30'); P.r(g, 5, 9, 6, 1, '#c08a30'); P.r(g, 6, 10, 4, 1, '#c08a30'); });
}

/* ---------- 角色生成器：一套参数画出 3 个朝向 x 2 帧 ---------- */
function charSet(o) {
  const f = (dir, fr) => outline(mk(16, 16, g => {
    const r = (x, y, w, h, c) => P.r(g, x, y, w, h, c), bt = o.boots || '#3a2820', ey = '#20141c', hl = o.long ? 7 : 3;
    if (dir === 's') {
      if (fr) { r(5, 12, 2, 3, o.pants); r(9, 12, 2, 3, o.pants); r(4, 14, 3, 1, bt); r(9, 14, 3, 1, bt); }
      else { r(6, 12, 4, 3, o.pants); r(5, 14, 5, 1, bt); }
      r(5, 7, 6, 5, o.coat); r(7, 8, 2, 3, o.coat2 || o.coat); r(7, 11, 2, 1, o.skin);
      if (o.scarf) { r(5, 7, 6, 1, o.scarf); r(11, 7, 2, 1, o.scarf); r(12, 8, 1, 2, o.scarf); }
      r(5, 3, 6, 4, o.skin); r(5, 1, 7, 2, o.hair); r(9, 3, 3, hl, o.hair); r(6, 4, 1, 2, ey);
      if (o.beard) r(5, 6, 3, 1, o.beard);
      if (o.hat) { r(4, 1, 8, 2, o.hat); r(3, 3, 6, 1, o.hat); }
    } else {
      const a = fr ? 1 : 0;
      r(5, 12, 2, 3 - a, o.pants); r(9, 12, 2, 2 + a, o.pants); r(5, 14 - a, 2, 1, bt); r(9, 13 + a, 2, 1, bt);
      r(4, 7, 8, 5, o.coat); r(3, 8, 1, 3, o.coat2 || o.coat); r(12, 8, 1, 3, o.coat2 || o.coat); r(3, 11, 1, 1, o.skin); r(12, 11, 1, 1, o.skin);
      if (dir === 'd') {
        if (o.scarf) r(5, 7, 6, 1, o.scarf);
        if (o.apron) r(6, 8, 4, 4, o.apron);
        r(4, 3, 8, 4, o.skin); r(4, 1, 8, 2, o.hair); r(3, 2, 1, hl, o.hair); r(12, 2, 1, hl, o.hair); r(6, 4, 1, 2, ey); r(9, 4, 1, 2, ey);
        if (o.beard) r(5, 6, 6, 1, o.beard);
      } else {
        if (o.scarf) { r(5, 7, 6, 1, o.scarf); r(7, 8, 2, 4, o.scarf); }
        r(4, 1, 8, o.long ? 8 : 5, o.hair); r(3, 2, 1, hl, o.hair); r(12, 2, 1, hl, o.hair); if (!o.long) r(5, 6, 6, 1, o.skin);
      }
      if (o.hat) { r(3, 1, 10, 2, o.hat); r(2, 3, 12, 1, o.hat); }
    }
  }));
  return { d: [f('d', 0), f('d', 1)], u: [f('u', 0), f('u', 1)], s: [f('s', 0), f('s', 1)] };
}
function tankSet(p) {
  const f = (dir, fr) => outline(mk(16, 16, g => {
    const r = (x, y, w, h, c) => P.r(g, x, y, w, h, c);
    if (dir === 's') {
      r(2, 10, 12, 4, p.t); for (let i = 0; i < 6; i++) r(2 + i * 2 + fr, 11, 1, 2, '#6a6a72');
      r(3, 6, 10, 5, p.h); r(3, 6, 10, 1, p.hl); r(3, 10, 10, 1, p.hd); r(6, 3, 6, 4, p.h); r(6, 3, 6, 1, p.hl); r(1, 4, 5, 2, p.b); r(1, 4, 5, 1, '#ccc');
    } else {
      r(2, 2, 3, 12, p.t); r(11, 2, 3, 12, p.t);
      for (let i = 0; i < 6; i++) { r(2, 2 + i * 2 + fr, 3, 1, '#6a6a72'); r(11, 2 + i * 2 + fr, 3, 1, '#6a6a72'); }
      r(4, 3, 8, 10, p.h); r(4, 3, 8, 1, p.hl); r(4, 12, 8, 1, p.hd); r(5, 5, 6, 6, p.hl); r(6, 6, 4, 4, p.h);
      if (dir === 'd') r(7, 9, 2, 6, p.b); else r(7, 1, 2, 6, p.b);
    }
  }));
  return { d: [f('d', 0), f('d', 1)], u: [f('u', 0), f('u', 1)], s: [f('s', 0), f('s', 1)] };
}
/* 战斗画面用的侧视战车（朝左） */
function tankArt(g, p, o) {
  o = o || {};
  P.r(g, 7, 24, 42, 8, p.t); P.r(g, 5, 26, 46, 4, p.t); P.r(g, 7, 24, 42, 1, '#55555c');
  for (let i = 0; i < 5; i++) { const x = 11 + Math.round(i * 8.5); P.e(g, x, 28, 3, 3, '#3a3a42'); P.r(g, x - 1, 27, 2, 2, '#8a8a92'); }
  P.r(g, 5, 17, 46, 8, p.h); P.r(g, 3, 20, 3, 4, p.h); P.r(g, 5, 17, 46, 1, p.hl); P.r(g, 5, 23, 46, 2, p.hd);
  for (let x = 9; x < 50; x += 8) P.r(g, x, 20, 1, 1, p.hd);
  P.r(g, 19, 8, 22, 9, p.h); P.r(g, 17, 10, 2, 6, p.h); P.r(g, 19, 8, 22, 1, p.hl); P.r(g, 19, 15, 22, 2, p.hd);
  P.r(g, 31, 5, 8, 3, p.hd); P.r(g, 31, 5, 8, 1, p.hl);
  P.r(g, 2, 11, 16, 3, p.b); P.r(g, 1, 10, 3, 5, p.b); P.r(g, 2, 11, 16, 1, '#c8c8d0');
  if (o.twin) { P.r(g, 3, 15, 15, 2, p.b); P.r(g, 2, 14, 2, 4, p.b); }
  P.r(g, 44, 1, 1, 8, '#8a8a8a'); P.r(g, 24, 4, 6, 2, '#55555c'); P.r(g, 21, 5, 4, 1, '#55555c');
  if (o.mark) o.mark(g);
}

function buildSprites() {
  const SK = '#f0c090';
  SPR.wolf = charSet({ hair: '#c82818', skin: SK, coat: '#2c3444', coat2: '#3a4458', pants: '#39404c', scarf: '#e83020' });
  SPR.man = charSet({ hair: '#5a3a20', skin: SK, coat: '#4a7a4a', pants: '#5a4a3a' });
  SPR.woman = charSet({ hair: '#8a4a2a', skin: '#f4d0a8', coat: '#b85a7a', pants: '#b85a7a', long: 1, apron: '#f0e8d8' });
  SPR.old = charSet({ hair: '#d8d8d8', skin: '#e0b088', coat: '#6a5a7a', pants: '#4a4050', beard: '#d8d8d8' });
  SPR.kid = charSet({ hair: '#3a2a20', skin: SK, coat: '#3a6ab0', pants: '#6a5a3a', hat: '#d8a020' });
  SPR.girl = charSet({ hair: '#e0b040', skin: '#f4d0a8', coat: '#e87a50', pants: '#e87a50', long: 1 });
  SPR.drunk = charSet({ hair: '#3a3a3a', skin: '#e89878', coat: '#8a7a4a', pants: '#4a4a5a', beard: '#3a3a3a' });
  SPR.hunter = charSet({ hair: '#6a6a6a', skin: '#d8a070', coat: '#6a4a2a', pants: '#3a3a3a', hat: '#4a3a2a', scarf: '#c8b060' });
  const dog = fr => outline(mk(16, 16, g => {
    const c = '#c89858', d = '#8a6a3a';
    P.r(g, 5, 8, 8, 4, c); P.r(g, 2, 6, 4, 4, c); P.r(g, 1, 8, 2, 2, c); P.r(g, 1, 8, 1, 1, '#201018'); P.r(g, 3, 7, 1, 1, '#201018'); P.r(g, 4, 4, 2, 3, d);
    P.r(g, 13, 6 - fr, 1, 3, d); P.r(g, 5 + fr, 12, 2, 2, d); P.r(g, 10 - fr, 12, 2, 2, d); P.r(g, 6, 8, 5, 1, d);
  }));
  SPR.dog = { d: [dog(0), dog(1)], u: [dog(0), dog(1)], s: [dog(0), dog(1)] };
  const RED = { h: '#c8281c', hl: '#f06048', hd: '#7a1410', t: '#2a2a30', b: '#8a8a94' };
  const BLK = { h: '#2c2834', hl: '#6a5a80', hd: '#100c18', t: '#18141c', b: '#5a5464' };
  SPR.tank = tankSet(RED);
  SPR.maneW = tankSet(BLK);
  SPR.chest = outline(mk(16, 16, g => { P.r(g, 2, 5, 12, 9, '#8a5a2a'); P.r(g, 2, 5, 12, 3, '#b07a3a'); P.r(g, 2, 8, 12, 1, '#e8c040'); P.r(g, 7, 8, 2, 3, '#e8c040'); P.r(g, 2, 13, 12, 1, '#5a3a1a'); }));
  SPR.chestO = outline(mk(16, 16, g => { P.r(g, 2, 2, 12, 4, '#6a4420'); P.r(g, 2, 2, 12, 1, '#b07a3a'); P.r(g, 2, 7, 12, 7, '#8a5a2a'); P.r(g, 3, 7, 10, 2, '#201008'); P.r(g, 2, 13, 12, 1, '#5a3a1a'); }));
  SPR.cannonW = outline(mk(16, 16, g => { P.r(g, 2, 10, 12, 5, '#55555e'); P.r(g, 2, 13, 12, 1, '#e0b020'); P.e(g, 7, 9, 4, 3, '#7a7a86'); P.l(g, 7, 6, 12, 1, '#44444c', 3); P.r(g, 5, 8, 2, 2, '#f22'); }));
  const fin = fr => outline(mk(16, 16, g => {
    for (let i = 0; i < 8; i++) P.r(g, 5 + Math.round(i * .5), 11 - i, 8 - i, 1, i < 2 ? '#465666' : '#5a6a7a');
    P.r(g, 2 + fr, 12, 5, 1, '#f0d898'); P.r(g, 9 - fr, 13, 5, 1, '#f0d898'); P.r(g, 4, 14, 8, 1, '#b98d48');
  }));
  SPR.fin = [fin(0), fin(1)];
  SPR.crabW = outline(mk(16, 16, g => { P.e(g, 8, 9, 5, 4, '#4a6a9a'); P.e(g, 7, 8, 3, 2, '#8ab0d8'); P.e(g, 2, 6, 2, 2, '#4a6a9a'); P.e(g, 13, 6, 2, 2, '#4a6a9a'); P.r(g, 6, 3, 1, 3, '#2a3a5a'); P.r(g, 9, 3, 1, 3, '#2a3a5a'); P.r(g, 4, 13, 1, 2, '#2a3a5a'); P.r(g, 11, 13, 1, 2, '#2a3a5a'); }));
  SPR.cell = outline(mk(16, 16, g => { P.r(g, 2, 2, 12, 13, '#3a3c48'); for (let x = 3; x < 14; x += 3) P.r(g, x, 3, 1, 11, '#8a8e9c'); P.r(g, 6, 8, 4, 2, '#e83020'); }));

  /* ---- 战斗用精灵 ---- */
  const E = (k, w, h, fn) => { SPR[k] = outline(mk(w, h, fn)); SPRW[k] = whiten(SPR[k]); };
  E('ptank', 56, 34, g => tankArt(g, RED, { mark: g2 => { P.r(g2, 27, 11, 5, 3, '#fff'); P.r(g2, 26, 10, 2, 1, '#fff'); P.r(g2, 31, 10, 2, 1, '#fff'); P.r(g2, 28, 13, 1, 1, RED.h); P.r(g2, 30, 13, 1, 1, RED.h); } }));
  SPRW.wolfS = whiten(SPR.wolf.s[0]);
  E('ant', 40, 26, g => {
    const d = '#6a2014', m = '#a03820', l = '#d86838';
    for (const [x, dx] of [[13, -5], [19, -1], [24, 5]]) { P.l(g, x, 15, x + dx, 23, d, 2); P.l(g, x + dx, 23, x + dx + 2, 24, d, 1); }
    P.e(g, 9, 14, 7, 6, d); P.e(g, 8, 13, 6, 5, m); P.e(g, 7, 11, 3, 2, l); P.r(g, 4, 15, 9, 1, d);
    P.e(g, 19, 14, 4, 4, d); P.e(g, 19, 13, 3, 3, m);
    P.e(g, 28, 12, 5, 5, d); P.e(g, 28, 11, 4, 4, m); P.r(g, 29, 9, 3, 3, '#fff'); P.r(g, 31, 10, 1, 1, '#000');
    P.l(g, 32, 13, 37, 10, '#e8d8b0'); P.l(g, 32, 15, 37, 18, '#e8d8b0'); P.l(g, 37, 10, 38, 13, '#e8d8b0'); P.l(g, 37, 18, 38, 15, '#e8d8b0');
    P.l(g, 27, 7, 24, 2, d); P.l(g, 29, 7, 32, 2, d);
  });
  E('cactus', 32, 36, g => {
    const d = '#2e6a34', m = '#4a9a4a', l = '#8ad07a';
    P.e(g, 15, 9, 5, 4, m); P.r(g, 10, 9, 11, 25, m); P.r(g, 10, 9, 3, 25, l); P.r(g, 18, 9, 3, 25, d);
    P.r(g, 3, 17, 7, 4, m); P.r(g, 3, 10, 4, 8, m); P.r(g, 3, 10, 1, 8, l); P.r(g, 21, 21, 6, 4, m); P.r(g, 24, 15, 4, 7, m); P.r(g, 27, 15, 1, 7, d);
    for (const [x, y] of [[13, 22], [16, 27], [12, 30], [17, 19], [5, 13], [25, 18]]) P.r(g, x, y, 1, 1, '#f0f0c0');
    P.r(g, 16, 10, 14, 4, '#55555c'); P.r(g, 16, 10, 14, 1, '#9a9aa2'); P.r(g, 28, 9, 2, 6, '#77777e');
    P.r(g, 12, 16, 2, 2, '#f33'); P.r(g, 16, 16, 2, 2, '#f33'); P.r(g, 12, 20, 6, 1, d);
  });
  E('drone', 32, 24, g => {
    P.r(g, 3, 2, 26, 1, '#c8c8d0'); P.r(g, 15, 3, 2, 3, '#55555c');
    P.e(g, 15, 11, 11, 6, '#565a6a'); P.e(g, 14, 10, 9, 4, '#8a8ea0'); P.e(g, 12, 8, 4, 1, '#c0c4d4');
    P.r(g, 20, 9, 5, 4, '#300'); P.r(g, 21, 10, 3, 2, '#f22'); P.r(g, 22, 10, 1, 1, '#fff');
    P.r(g, 16, 17, 12, 2, '#44444c'); P.r(g, 27, 16, 2, 4, '#66666e'); P.r(g, 5, 19, 12, 1, '#44444c'); P.r(g, 7, 17, 1, 2, '#44444c'); P.r(g, 14, 17, 1, 2, '#44444c');
  });
  E('biker', 46, 34, g => {
    P.r(g, 2, 21, 9, 2, '#b0b0b8'); P.r(g, 9, 19, 26, 4, '#983028'); P.r(g, 9, 19, 26, 1, '#d05040'); P.r(g, 16, 22, 11, 5, '#66666e'); P.r(g, 18, 23, 2, 3, '#9a9aa2');
    P.l(g, 33, 19, 37, 11, '#8a8a92', 2); P.r(g, 37, 14, 4, 4, '#ffe880'); P.l(g, 34, 20, 37, 25, '#8a8a92', 2);
    for (const x of [9, 36]) { P.e(g, x, 26, 6, 6, '#222228'); P.e(g, x, 26, 3, 3, '#8a8a92'); P.r(g, x, 26, 1, 1, '#222'); }
    P.r(g, 17, 9, 8, 10, '#44485a'); P.r(g, 17, 9, 8, 1, '#6a6e84'); P.r(g, 15, 9, 3, 3, '#b0b0b8'); P.l(g, 24, 12, 34, 13, '#44485a', 2); P.r(g, 34, 12, 3, 3, '#f0c090');
    P.r(g, 19, 17, 8, 3, '#39404c'); P.e(g, 22, 5, 3, 3, '#f0c090'); P.r(g, 20, 0, 5, 3, '#e040c0'); P.r(g, 23, 5, 3, 1, '#201018'); P.r(g, 23, 7, 2, 1, '#802020');
  });
  SPR.spg = outline(flipC(mk(56, 34, g => tankArt(g, { h: '#6a7a3a', hl: '#9aaa5a', hd: '#3a4a20', t: '#2a2a24', b: '#70705c' }, { mark: g2 => { P.r(g2, 26, 11, 6, 1, '#e0d8a0'); P.r(g2, 28, 10, 2, 4, '#e0d8a0'); } })))); SPRW.spg = whiten(SPR.spg);
  E('rat', 32, 22, g => {
    const d = '#5a4a4a', m = '#8a7878';
    P.l(g, 5, 13, 1, 8, '#d09090'); P.l(g, 1, 8, 3, 4, '#d09090');
    P.e(g, 14, 13, 9, 6, d); P.e(g, 13, 12, 7, 4, m); P.e(g, 24, 13, 5, 4, d); P.e(g, 24, 12, 4, 3, m); P.r(g, 28, 13, 3, 2, '#e8a0a0');
    P.e(g, 21, 7, 2, 2, '#d09090'); P.r(g, 25, 11, 2, 2, '#f22'); P.r(g, 27, 16, 1, 2, '#fff'); P.r(g, 8, 18, 3, 2, d); P.r(g, 18, 18, 3, 2, d); P.r(g, 10, 9, 6, 1, '#a89898');
  });
  E('slime', 30, 22, g => {
    P.e(g, 14, 15, 13, 5, '#2a7a3a'); P.e(g, 14, 12, 10, 8, '#4aaa4a'); P.e(g, 13, 11, 8, 6, '#6ac860'); P.e(g, 9, 7, 3, 2, '#c0f8b0');
    P.r(g, 14, 10, 3, 4, '#fff'); P.r(g, 20, 10, 3, 4, '#fff'); P.r(g, 16, 11, 1, 2, '#000'); P.r(g, 22, 11, 1, 2, '#000'); P.r(g, 15, 16, 7, 1, '#1a5a2a');
    P.r(g, 3, 18, 2, 2, '#4aaa4a'); P.r(g, 25, 19, 2, 1, '#4aaa4a'); P.r(g, 22, 4, 2, 2, '#6ac860');
  });
  E('acar', 52, 34, g => {
    P.r(g, 4, 13, 40, 12, '#5a5a66'); P.r(g, 4, 13, 40, 1, '#8a8a98'); P.r(g, 4, 23, 40, 2, '#3a3a44'); P.r(g, 44, 16, 4, 9, '#5a5a66'); P.r(g, 10, 7, 22, 6, '#4c4c58'); P.r(g, 10, 7, 22, 1, '#7a7a88');
    P.r(g, 24, 3, 9, 4, '#3a3a44'); P.r(g, 32, 4, 13, 2, '#8a8a92'); P.r(g, 34, 15, 8, 3, '#9cd0f0'); P.r(g, 34, 15, 8, 1, '#d0ecff');
    for (const x of [11, 25, 39]) { P.e(g, x, 27, 5, 5, '#222228'); P.e(g, x, 27, 2, 2, '#8a8a92'); }
    P.r(g, 14, 15, 6, 6, '#e0e0e0'); P.r(g, 15, 17, 1, 2, '#000'); P.r(g, 18, 17, 1, 2, '#000'); P.r(g, 16, 20, 2, 1, '#000');
    for (const y of [17, 20, 23]) P.r(g, 48, y, 3, 1, '#d0d0d8'); P.r(g, 6, 9, 3, 4, '#d02818');
  });
  E('crab', 70, 46, g => {
    const d = '#2a3a5a', m = '#4a6a9a', l = '#8ab0d8';
    for (const s of [0, 1]) {
      const X = x => s ? 69 - x : x;
      P.l(g, X(22), 28, X(8), 40, d, 2); P.l(g, X(25), 31, X(13), 43, d, 2); P.l(g, X(29), 33, X(21), 44, d, 2);
      P.l(g, X(19), 23, X(11), 18, d, 3); P.e(g, X(8), 14, 7, 6, d); P.e(g, X(8), 13, 6, 5, m); P.e(g, X(7), 11, 3, 2, l);
      g.clearRect(s ? 63 : 0, 13, 7, 2);
      P.r(g, X(29) - (s ? 1 : 0), 8, 2, 7, d); P.e(g, X(29), 7, 2, 2, '#fff'); P.r(g, X(29), 7, 1, 1, '#000');
    }
    P.e(g, 34, 26, 19, 12, d); P.e(g, 34, 24, 17, 10, m); P.e(g, 29, 19, 9, 4, l);
    for (const [x, y] of [[22, 27], [34, 31], [46, 27], [28, 33], [40, 33]]) P.r(g, x, y, 2, 2, d);
    P.r(g, 28, 34, 12, 1, '#101828'); P.r(g, 30, 35, 2, 2, '#fff'); P.r(g, 36, 35, 2, 2, '#fff');
  });
  E('cannon', 92, 60, g => {
    P.r(g, 6, 42, 64, 16, '#44444c'); P.r(g, 6, 42, 64, 1, '#7a7a86'); P.r(g, 12, 36, 52, 6, '#55555e'); P.r(g, 12, 36, 52, 1, '#8a8a96');
    for (let x = 8; x < 68; x += 8) { P.r(g, x, 52, 4, 4, '#e8c020'); P.r(g, x + 4, 52, 4, 4, '#181818'); }
    for (let x = 10; x < 68; x += 10) P.r(g, x, 46, 2, 2, '#8a8a96');
    P.l(g, 38, 22, 80, 6, '#3a3a42', 11); P.l(g, 39, 22, 80, 7, '#66666e', 6); P.l(g, 40, 23, 80, 8, '#9a9aa6', 2);
    P.e(g, 85, 11, 6, 7, '#2a2a32'); P.e(g, 86, 11, 3, 4, '#000'); P.l(g, 54, 21, 58, 30, '#3a3a42', 3); P.l(g, 66, 16, 69, 24, '#3a3a42', 3);
    P.e(g, 36, 34, 15, 13, '#5a5a66'); P.e(g, 33, 30, 10, 7, '#8a8a98'); P.e(g, 31, 27, 4, 2, '#b8b8c4');
    P.r(g, 26, 34, 7, 5, '#400'); P.r(g, 27, 35, 5, 3, '#f22'); P.r(g, 28, 35, 2, 1, '#fff');
  });
  E('shark', 88, 50, g => {
    const d = '#465666', m = '#5a6a7a', l = '#8a9aaa';
    for (let i = 0; i < 14; i++) P.r(g, 24 + Math.round(i * .6), 17 - i, 15 - i, 1, i < 3 ? m : d);
    P.e(g, 38, 31, 27, 14, m); P.e(g, 36, 27, 20, 7, l); P.e(g, 42, 38, 22, 7, '#c8d0d8');
    P.e(g, 64, 27, 15, 11, m); P.e(g, 62, 22, 10, 4, l);
    P.r(g, 58, 28, 22, 8, '#400a0a'); P.r(g, 60, 30, 18, 4, '#801818');
    for (let i = 0; i < 7; i++) { P.r(g, 59 + i * 3, 28, 2, 3, '#fff'); P.r(g, 60 + i * 3, 33, 2, 3, '#fff'); }
    P.r(g, 67, 18, 4, 4, '#ff0'); P.r(g, 69, 19, 1, 2, '#000'); P.l(g, 30, 26, 38, 30, d); P.l(g, 34, 23, 42, 27, d);
    P.r(g, 46, 22, 8, 5, '#8a8a92'); P.r(g, 46, 22, 8, 1, '#c8c8d0'); P.r(g, 47, 24, 1, 1, '#333'); P.r(g, 52, 24, 1, 1, '#333');
    P.e(g, 44, 46, 42, 4, '#c79f58'); P.e(g, 44, 45, 36, 2, '#f0d898');
    for (const [x, y] of [[6, 40], [14, 36], [78, 38], [84, 42], [20, 42]]) P.r(g, x, y, 2, 2, '#e9cc8c');
  });
  SPR.mane = outline(flipC(mk(56, 34, g => tankArt(g, BLK, {
    twin: 1, mark: g2 => {
      P.r(g2, 26, 10, 6, 4, '#e0e0e0'); P.r(g2, 27, 11, 1, 1, '#000'); P.r(g2, 30, 11, 1, 1, '#000'); P.r(g2, 27, 14, 4, 1, '#e0e0e0'); P.r(g2, 28, 14, 1, 1, '#000'); P.r(g2, 30, 14, 1, 1, '#000');
      for (let x = 8; x < 50; x += 6) P.r(g2, x, 15, 2, 2, '#b01818'); P.r(g2, 41, 9, 3, 2, '#b01818'); P.r(g2, 45, 2, 4, 3, '#d02818');
    }
  })))); SPRW.mane = whiten(SPR.mane);
}

/* ---------- 战斗 / 标题背景 ---------- */
const BGP = {
  day: { sky: ['#3f7fc0', '#5c9bd0', '#86b9dc', '#b4d6e2', '#e4e2c4'], sun: [252, 22, 9, '#fff8d0'], mesa: '#b98f62', mesa2: '#9a7450', gr: '#d9b36c', ga: '#c79f58', gb: '#ecd090' },
  dusk: { sky: ['#241536', '#4c1d48', '#8c2a44', '#cc4a36', '#ee8a3c', '#f8c45c'], sun: [236, 56, 17, '#ffe890'], mesa: '#3a1830', mesa2: '#52203a', gr: '#9a5234', ga: '#7c3e2a', gb: '#c07848' },
  dawn: { sky: ['#28305c', '#5a4a80', '#b0688c', '#f09a78', '#fcd088', '#fff0c0'], sun: [64, 58, 17, '#fffbe0'], mesa: '#5a4468', mesa2: '#74587c', gr: '#c89460', ga: '#a87848', gb: '#e8bc84' }
};
function makeBG(k) {
  return mk(320, 160, g => {
    const r = mulberry(k.length * 77 + k.charCodeAt(0));
    if (k === 'cave') {
      P.r(g, 0, 0, 320, 160, '#120e16'); P.r(g, 0, 0, 320, 78, '#231c28');
      for (let i = 0; i < 60; i++) P.r(g, r() * 320, r() * 74, 4 + r() * 14, 2 + r() * 4, r() < .5 ? '#2e2634' : '#1b1520');
      for (let i = 0; i < 16; i++) { const x = r() * 320 | 0, n = 8 + r() * 26 | 0, w = 4 + r() * 6 | 0; for (let j = 0; j < n; j++) { const ww = Math.max(1, Math.round(w * (1 - j / n))); P.r(g, x - ww, j, ww * 2, 1, '#151018'); } }
      P.r(g, 0, 78, 320, 82, '#3c3430'); P.r(g, 0, 78, 320, 1, '#5a4e48');
      for (let i = 0; i < 120; i++) { const y = 80 + (r() * 80 | 0); P.r(g, r() * 320, y, 2 + r() * 8, 1, r() < .5 ? '#2e2826' : '#4c423c'); }
    } else if (k === 'fort') {
      P.r(g, 0, 0, 320, 80, '#262834'); P.r(g, 0, 20, 320, 2, '#3a3d4e'); P.r(g, 0, 50, 320, 1, '#1a1c26');
      for (let x = 0; x < 320; x += 40) { P.r(g, x, 0, 2, 80, '#1a1c26'); P.r(g, x + 2, 0, 1, 80, '#343746'); P.r(g, x + 18, 30, 6, 3, '#d02818'); P.r(g, x + 19, 31, 2, 1, '#ff8070'); }
      P.r(g, 0, 72, 320, 8, '#d8a820'); for (let x = 0; x < 320; x += 12) for (let j = 0; j < 8; j++) P.r(g, x + j, 72 + j, 5, 1, '#181818');
      P.r(g, 0, 80, 320, 80, '#4c505e'); let y = 80, s = 3; while (y < 160) { P.r(g, 0, y, 320, 1, '#3a3d4a'); y += s; s += 2; }
      for (let i = 0; i < 9; i++) P.l(g, 160 + (i - 4) * 14, 80, 160 + (i - 4) * 70, 160, '#3a3d4a');
    } else {
      const p = BGP[k], n = p.sky.length, bh = Math.ceil(74 / n);
      p.sky.forEach((c, i) => { P.r(g, 0, i * bh, 320, bh, c); if (i < n - 1) for (let x = 0; x < 320; x += 2) { P.r(g, x + (i & 1), i * bh + bh - 1, 1, 1, p.sky[i + 1]); P.r(g, x + 1 - (i & 1), i * bh + bh - 2, 1, 1, x % 4 ? c : p.sky[i + 1]); } });
      P.e(g, p.sun[0], p.sun[1], p.sun[2], p.sun[2], p.sun[3]);
      for (let i = 0; i < 7; i++) { const x = r() * 340 - 20 | 0, w = 24 + r() * 60 | 0, h = 5 + r() * 16 | 0, c = i & 1 ? p.mesa : p.mesa2; P.r(g, x, 74 - h, w, h, c); P.r(g, x + 4, 74 - h - 2, w - 8, 2, c); }
      P.r(g, 0, 74, 320, 86, p.gr);
      for (let i = 0; i < 170; i++) { const y = 75 + (r() * r() * 85 | 0), x = r() * 320 | 0, w = 3 + (y - 70) / 6 + r() * 8 | 0; P.r(g, x, y, w, 1, r() < .5 ? p.ga : p.gb); }
    }
  });
}
function buildArt() {
  buildTiles(); buildSprites();
  for (const k of ['day', 'dusk', 'dawn', 'cave', 'fort']) BG[k] = makeBG(k);
}
