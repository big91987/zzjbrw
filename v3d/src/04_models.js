/* =====================================================================
 *  04 世界模型：程序化贴图 + 战车 / 敌人 / 建筑 / 道具的网格工厂
 *  坐标约定：模型本地 y 向上，车头朝 +z，单位约等于米。
 * ===================================================================== */
const MESH = {}; const TEX = {};

/* ---------- 程序化贴图（Canvas） ---------- */
function mkCanvas(w, h, fn) { const c = document.createElement('canvas'); c.width = w; c.height = h; fn(c.getContext('2d'), w, h); return c; }
function noiseFill(g, w, h, fn) { const im = g.createImageData(w, h); for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const c = fn(x, y); const o = (y * w + x) * 4; im.data[o] = c[0]; im.data[o + 1] = c[1]; im.data[o + 2] = c[2]; im.data[o + 3] = c[3]; } g.putImageData(im, 0, 0); }
/* 返回带 alpha 的细节贴图：albedo 乘性叠加（偏亮/偏暗的斑驳），alpha=混合强度 */
function makeDetailTex(kind) {
  return mkCanvas(256, 256, (g, w, h) => {
    const im = g.createImageData(w, h), d = im.data;
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
      let v = 1, a = 0.5, r = 1, gg = 1, b = 1;
      const n = fbm2(x / 70, y / 70, 3, 2.1, .5), n2 = fbm2(x / 14 + 9, y / 14, 2, 2, .5), n3 = simplex(x / 4.3, y / 4.3);
      if (kind === 'metal') { // 铆钉板
        const px = x % 64, py = y % 64; const seam = (px < 2 || py < 2) ? 0.55 : 1; v = seam * (0.92 + n2 * 0.12 + (hash2(x, y) & 255) / 255 * 0.04);
        const rx = px - 6, ry = py - 6; if (rx * rx + ry * ry < 9) v *= 0.62; const rx2 = px - 58, ry2 = py - 58; if (rx2 * rx2 + ry2 * ry2 < 9) v *= 0.7;
        a = 0.7;
      } else if (kind === 'paint') { // 战车漆面：轻微划痕与褪色
        v = 0.9 + n2 * 0.14 + n * 0.08; const sc = Math.abs(simplex(x / 9, y / 2.2)) < 0.06 ? 0.78 : 1; v *= sc; a = 0.55;
      } else if (kind === 'rock') { // 岩壁：层理 + 裂纹
        const layer = Math.sin((y + n * 30) * 0.22 + n2 * 4) * 0.5 + 0.5; const crack = Math.abs(simplex(x / 22 + n * 2, y / 30)) < 0.05 ? 0.5 : 1;
        v = (0.74 + layer * 0.22 + n2 * 0.16) * crack; a = 0.85;
      } else if (kind === 'plaster') { // 墙面
        v = 0.86 + n * 0.2 + n2 * 0.08; if (hash2(x >> 1, y >> 1) % 97 === 0) v *= 0.78; a = 0.75;
      } else if (kind === 'wood') { // 木板
        const px = x % 42; v = (px < 2 ? 0.55 : 1) * (0.82 + Math.sin(y * 0.35 + n * 6 + (x - px) * 0.4) * 0.08 + n2 * 0.16); a = 0.8;
      } else if (kind === 'rust') { // 锈迹
        const m = sstep(0.35, 0.8, n * 0.5 + 0.5) * (0.5 + n2 * 0.5); v = 0.85 + n2 * 0.25; r = 1; gg = 1 - m * 0.22; b = 1 - m * 0.42; a = 0.8 * m + 0.15;
      } else if (kind === 'ground') { // 地表：碎石 + 颗粒
        const st = hash2(x, y) % 64 === 0 ? 0.72 : 1; v = (0.88 + n * 0.18 + n2 * 0.1 + n3 * 0.04) * st; a = 0.7;
      } else if (kind === 'camo') { // 荒漠迷彩
        const c1 = fbm2(x / 40, y / 40, 2, 2, .5); v = 0.82 + c1 * 0.3; gg = 1 - (c1 > 0 ? c1 * 0.12 : 0); b = 1 - (c1 > 0 ? c1 * 0.3 : 0); a = 0.7;
      } else if (kind === 'window') { // 窗户：十字窗框
        const px = x % 64, py = y % 64; const fr = (px < 5 || py < 5 || Math.abs(px - 32) < 2.5 || Math.abs(py - 32) < 2.5) ? 0 : 1; v = fr ? (0.7 + n2 * 0.4) : 0.08; a = 0.95;
      }
      const o = (y * w + x) * 4; d[o] = clamp(v * r, 0, 1.4) * 255; d[o + 1] = clamp(v * gg, 0, 1.4) * 255; d[o + 2] = clamp(v * b, 0, 1.4) * 255; d[o + 3] = a * 255;
    }
    g.putImageData(im, 0, 0);
  });
}
function makeGlowTex() { return mkCanvas(128, 128, (g, w, h) => { const gr = g.createRadialGradient(64, 64, 0, 64, 64, 64); gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.25, 'rgba(255,255,255,.55)'); gr.addColorStop(0.6, 'rgba(255,255,255,.12)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = gr; g.fillRect(0, 0, w, h); }); }
function makeTrackTex() { return mkCanvas(64, 64, (g, w, h) => { g.fillStyle = '#2a2a2e'; g.fillRect(0, 0, w, h); g.fillStyle = '#111114'; for (let x = 0; x < w; x += 16) g.fillRect(x, 0, 5, h); g.fillStyle = '#4a4a50'; for (let x = 0; x < w; x += 16) g.fillRect(x + 8, 0, 4, h); return; }); }

/* ---------- 红狼战车（可动部件分开） ----------
 * 本地尺寸：车长 ~4.2（z: -2.0..2.2），宽 2.3，履带底 y=0。 */
function makeTank() {
  const RED = C('#c8201a'), RED_D = C('#8a1410'), RED_L = C('#e84030'), DARK = C('#2a2a30'), STEEL = C('#5a5f68'), STEEL_L = C('#8890a0'), GUN = C('#3a3f48'), TIRE = C('#16161a'), WHITE = C('#f0e8d8'), GLASS = C('#6ab0d8');
  const parts = {};
  /* --- 底盘 / 车体 --- */
  let h = new MB();
  // 下车体（深色底盘）
  h.box(0, 0.55, -0.05, 1.7, 0.5, 3.5, DARK, { spec: .2 });
  // 上车体：带斜面的主体
  const body = new MB();
  // 主体盒：前低后高，带透视感
  body.box(0, 1.05, -0.15, 2.0, 0.62, 3.3, RED, { spec: .55, top: RED_L });
  // 前装甲斜面（首上装甲）
  body.face([-1.0, 0.72, 1.5], [1.0, 0.72, 1.5], [0.86, 1.36, 0.92], [-0.86, 1.36, 0.92], RED_L, .7, 0);       // 朝上斜
  body.face([1.0, 0.72, 1.5], [1.0, 0.74, 2.02], [0.86, 1.2, 1.42], [0.86, 1.36, 0.92], RED_D, .5, 0);          // 右前侧
  body.face([-1.0, 0.74, 2.02], [-1.0, 0.72, 1.5], [-0.86, 1.36, 0.92], [-0.86, 1.2, 1.42], RED_D, .5, 0);       // 左前侧
  // 车首箱（前突起）
  body.box(0, 0.86, 1.72, 1.6, 0.36, 0.5, RED, { spec: .5, top: RED_L });
  // 首下装甲
  body.face([-1.0, 0.74, 2.02], [1.0, 0.74, 2.02], [1.0, 0.5, 2.1], [-1.0, 0.5, 2.1], RED_D, .4, 0);
  // 两侧裙板 / 挡泥板
  for (const sgn of [-1, 1]) {
    body.box(sgn * 1.18, 1.1, 0.0, 0.32, 0.16, 3.7, RED_D, { spec: .4, top: RED });
    body.box(sgn * 1.22, 0.86, 1.72, 0.3, 0.5, 0.3, DARK, { spec: .3 });   // 泥挡前
    body.box(sgn * 1.22, 0.86, -1.78, 0.3, 0.5, 0.3, DARK, { spec: .3 }); // 泥挡后
    // 车灯
    body.box(sgn * 0.68, 0.92, 2.0, 0.26, 0.2, 0.12, C('#ffe9a0'), { emit: 1.0 });
    body.box(sgn * 0.68, 0.92, 2.03, 0.3, 0.24, 0.06, STEEL, { spec: .6 });
  }
  // 车体侧面白色条纹 + 编号
  for (const sgn of [-1, 1]) {
    body.box(sgn * 1.005, 1.12, -0.1, 0.03, 0.1, 1.6, WHITE, { spec: .3 });
    body.box(sgn * 1.005, 1.12, -1.25, 0.03, 0.2, 0.5, WHITE, { spec: .3 });
  }
  // 后部：引擎舱 + 排气管
  body.box(0, 1.12, -1.5, 1.7, 0.5, 0.62, RED_D, { spec: .45, top: RED });
  body.box(0, 1.42, -1.55, 1.2, 0.08, 0.5, STEEL, { spec: .7 });
  for (const sgn of [-1, 1]) {
    body.cyl(sgn * 0.62, 1.2, -1.82, sgn * 0.62, 1.62, -2.02, 0.085, 0.085, 8, STEEL, { spec: .8 });
    body.cyl(sgn * 0.62, 1.62, -2.02, sgn * 0.62, 1.7, -2.06, 0.11, 0.1, 8, DARK, { spec: .5 });
  }
  // 备用油桶 / 工具
  body.box(-0.55, 1.48, -1.85, 0.3, 0.3, 0.22, C('#4a5030'), { spec: .4 });
  body.box(0.55, 1.48, -1.88, 0.34, 0.14, 0.3, C('#6a5a3a'), { spec: .3 });
  // 天线
  body.cyl(0.92, 1.35, -1.0, 0.98, 3.1, -1.25, 0.025, 0.012, 5, STEEL, { spec: .8, cap: false });
  // 红狼徽记：白色狼头剪影（由若干小方块拼成）
  const wolf = [[0, 0.16, .16], [-.1, .09, .12], [.1, .09, .12], [0, .02, .1], [0, .2, .08], [0, .1, .08], [-.14, .12, .05], [.14, .12, .05], [0, .26, .06], [0, .06, .05], [-.06, .22, .05], [.06, .22, .05]];
  for (const sgn of [-1, 1]) for (const [wz, wy, s] of wolf) body.box(sgn * 1.03, 1.02 + wy * 0.9, 0.6 + wz * 1.7, 0.035, s * 0.3, s * 0.36, WHITE, { spec: .2 });
  // 装甲板纹理厚度：附加几个细节块
  for (const sgn of [-1, 1]) { body.box(sgn * 1.01, 0.95, 1.0, 0.03, 0.06, 0.6, DARK, {}); body.box(sgn * 1.01, 0.95, -0.8, 0.03, 0.06, 0.8, DARK, {}); }
  parts.body = body;
  /* --- 炮塔 --- */
  let t = new MB();
  const TCOL = RED, TCOL_D = RED_D, TCOL_L = RED_L;
  // 座圈
  t.cyl(0, 0, 0, 0, 0.08, 0, 0.74, 0.78, 16, DARK, { spec: .3 });
  t.cyl(0, 0.08, 0, 0, 0.14, 0, 0.72, 0.7, 16, TCOL_D, { spec: .4 });
  // 炮塔主体：低矮多边形（用圆柱 8 边 + 顶盖）
  t.cyl(0, 0.14, -0.04, 0, 0.5, -0.04, 0.74, 0.56, 8, TCOL, { spec: .55, colB: TCOL_L, flat: 0 });
  t.cyl(0, 0.5, -0.04, 0, 0.56, -0.04, 0.56, 0.44, 8, TCOL_L, { spec: .6 });
  // 指挥塔 / 舱盖
  t.cyl(-0.06, 0.56, -0.18, -0.06, 0.68, -0.18, 0.27, 0.25, 10, TCOL_D, { spec: .45, colB: TCOL });
  t.cyl(-0.06, 0.68, -0.18, -0.06, 0.72, -0.18, 0.2, 0.17, 10, STEEL, { spec: .6 });
  // 炮盾
  t.box(0, 0.36, 0.56, 0.66, 0.4, 0.3, TCOL_D, { spec: .5, tap: 0 });
  t.box(0, 0.36, 0.68, 0.5, 0.3, 0.14, DARK, { spec: .4 });
  // 附加：烟幕发射器（炮塔两侧小管）
  for (const sgn of [-1, 1]) for (let i = 0; i < 3; i++) t.cyl(sgn * 0.5, 0.44, 0.22 - i * 0.14, sgn * 0.62, 0.56, 0.26 - i * 0.14, 0.045, 0.045, 6, STEEL, { spec: .6 });
  // 车长探照灯
  t.box(0.42, 0.62, 0.1, 0.16, 0.16, 0.22, STEEL, { spec: .6 });
  t.cyl(0.42, 0.62, 0.2, 0.42, 0.62, 0.26, 0.08, 0.09, 8, C('#fff2c0'), { emit: 1 });
  parts.turret = t;
  /* --- 主炮（独立，带后坐） --- */
  let g = new MB();
  g.cyl(0, 0, 0, 0, 0, 0.5, 0.14, 0.12, 10, GUN, { spec: .7 });
  g.cyl(0, 0, 0.5, 0, 0, 1.6, 0.115, 0.09, 10, GUN, { spec: .7 });
  g.cyl(0, 0, 1.25, 0, 0, 1.38, 0.13, 0.13, 10, C('#6a7078'), { spec: .8 }); // 抽气装置
  g.cyl(0, 0, 1.6, 0, 0, 1.86, 0.105, 0.125, 10, GUN, { spec: .8 });       // 炮口制退器
  g.cyl(0, 0, 1.86, 0, 0, 1.88, 0.075, 0.075, 10, C('#050506'), { spec: .2 });
  parts.gun = g;
  /* --- 副炮（炮塔侧小机枪） --- */
  let m = new MB();
  m.cyl(0, 0, 0, 0, 0, 0.3, 0.07, 0.06, 8, STEEL, { spec: .7 });
  m.cyl(0, 0, 0.3, 0, 0, 0.95, 0.055, 0.042, 8, GUN, { spec: .8 });
  m.cyl(0, 0, 0.7, 0, 0, 0.78, 0.07, 0.07, 8, DARK, { spec: .5 });
  parts.mg = m;
  /* --- 履带 --- */
  let tr = new MB();
  for (const sgn of [-1, 1]) {
    // 履带外框
    tr.box(sgn * 1.15, 0.52, -0.02, 0.42, 0.86, 4.0, TIRE, { spec: .15 });
    // 履带齿（上下两排）
    for (let i = 0; i < 12; i++) { tr.box(sgn * 1.15, 0.965, -1.75 + i * 0.32, 0.44, 0.05, 0.17, C('#3a3a42'), {}); tr.box(sgn * 1.15, 0.075, -1.75 + i * 0.32, 0.44, 0.05, 0.17, C('#3a3a42'), {}); }
    // 侧面负重轮（可见圆盘）
    for (let i = 0; i < 5; i++) {
      const z = -1.45 + i * 0.72;
      tr.cyl(sgn * 1.37, 0.42, z, sgn * 1.47, 0.42, z, 0.3, 0.24, 12, C('#3c4048'), { spec: .5 });
      tr.cyl(sgn * 1.47, 0.42, z, sgn * 1.49, 0.42, z, 0.1, 0.08, 8, STEEL, { spec: .6 });
    }
    // 主动轮 / 诱导轮
    tr.cyl(sgn * 1.36, 0.78, 1.72, sgn * 1.46, 0.78, 1.72, 0.33, 0.26, 12, C('#343840'), { spec: .5 });
    tr.cyl(sgn * 1.36, 0.78, -1.76, sgn * 1.46, 0.78, -1.76, 0.33, 0.26, 12, C('#343840'), { spec: .5 });
    // 履带侧护板
    tr.box(sgn * 1.375, 0.9, 0.0, 0.06, 0.2, 3.3, RED_D, { spec: .4 });
  }
  parts.track = tr;
  parts.meshes = {}; for (const k in parts) if (parts[k] && parts[k].build) parts.meshes[k] = parts[k].build();
  return parts.meshes;
}

/* ---------- 红狼（徒步形态：很小但要有辨识度） ---------- */
function makeWolf() {
  const RED = C('#c8201a'), SKIN = C('#e8b890'), COAT = C('#3a3238'), CLOTH = C('#4a4e5a'), BOOT = C('#2a1e1a'), HAIR = C('#a02820'), BAND = C('#e83020'), GUNM = C('#3a3f48');
  const h = new MB(), g = new MB();
  // 腿
  h.box(-0.14, 0.38, 0, 0.2, 0.76, 0.24, CLOTH, {}); h.box(0.14, 0.38, 0, 0.2, 0.76, 0.24, CLOTH, {});
  h.box(-0.14, 0.06, 0.04, 0.24, 0.14, 0.34, BOOT, { spec: .3 }); h.box(0.14, 0.06, 0.04, 0.24, 0.14, 0.34, BOOT, { spec: .3 });
  // 躯干 + 红夹克
  h.box(0, 1.02, 0, 0.56, 0.62, 0.36, RED, { spec: .2, top: COAT }); h.box(0, 1.02, -0.17, 0.58, 0.64, 0.1, COAT, {});
  // 肩甲
  h.box(-0.38, 1.24, 0, 0.24, 0.16, 0.3, COAT, { spec: .3 }); h.box(0.38, 1.24, 0, 0.24, 0.16, 0.3, COAT, { spec: .3 });
  // 手臂
  h.box(-0.4, 0.96, 0.06, 0.18, 0.56, 0.2, RED, {}); h.box(0.4, 0.96, 0.06, 0.18, 0.56, 0.2, RED, {});
  // 头
  h.box(0, 1.5, 0, 0.34, 0.36, 0.34, SKIN, {}); h.box(0, 1.72, -0.02, 0.38, 0.16, 0.38, HAIR, {}); h.box(0, 1.66, -0.16, 0.36, 0.34, 0.12, HAIR, {});
  // 红发带
  h.box(0, 1.68, 0.02, 0.4, 0.07, 0.4, BAND, { spec: .2 }); h.box(0.0, 1.64, -0.22, 0.1, 0.08, 0.3, BAND, {}); h.box(-0.1, 1.5, -0.24, 0.06, 0.28, 0.04, BAND, {}); h.box(0.06, 1.52, -0.24, 0.06, 0.24, 0.04, BAND, {});
  // 眼睛
  h.box(-0.09, 1.53, 0.172, 0.06, 0.04, 0.02, C('#1a1010'), {}); h.box(0.09, 1.53, 0.172, 0.06, 0.04, 0.02, C('#1a1010'), {});
  // 枪
  g.box(0, 0, 0, 0.08, 0.12, 0.5, GUNM, { spec: .6 }); g.box(0, -0.02, 0.34, 0.05, 0.06, 0.3, C('#2a2e36'), { spec: .5 }); g.box(0, 0, -0.2, 0.09, 0.16, 0.14, C('#5a4030'), {});
  return { body: h.build(), gun: g.build() };
}

/* ---------- 敌人 ---------- */
function makeEnemy(kind) {
  const E = {}, K = C('#141418');
  if (kind === 'ant') { // 沙漠巨蚁
    const A = C('#c8703a'), B = C('#8a4a26');
    const h = new MB();
    for (const sgn of [-1, 1]) for (let i = 0; i < 3; i++) { const z = 0.5 - i * 0.55; h.cyl(sgn * 0.45, 0.3, z, sgn * 0.95, 0.05, z + (i - 1) * 0.2, 0.09, 0.04, 6, B, {}); h.box(sgn * 0.5, 0.42, z, 0.16, 0.4, 0.16, A, {}); }
    h.sph(0, 0.62, -0.3, 0.5, 0.42, 0.62, 10, 7, A, { col2: B, spec: .25 }); h.sph(0, 0.66, -0.85, 0.62, 0.52, 0.62, 10, 7, B, { col2: K, spec: .3 });
    h.sph(0, 0.6, 0.38, 0.36, 0.34, 0.4, 8, 6, A, { col2: B, spec: .3 });
    h.sph(0, 0.7, 0.82, 0.36, 0.34, 0.34, 8, 6, K, { col2: B, spec: .4 });
    for (const sgn of [-1, 1]) { h.cyl(sgn * 0.2, 0.6, 1.05, sgn * 0.5, 0.5, 1.5, 0.08, 0.02, 5, C('#d8c8a0'), {}); h.cyl(sgn * 0.16, 0.8, 0.95, sgn * 0.4, 1.3, 1.3, 0.035, 0.01, 4, K, {}); h.box(sgn * 0.2, 0.86, 0.98, 0.08, 0.08, 0.06, C('#ff3020'), { emit: 1 }); }
    E.body = h;
  } else if (kind === 'cactus') { // 火炮仙人掌
    const G = C('#3a8a3a'), G2 = C('#256028'), Y = C('#d8c040'), D = C('#1a2a18');
    const h = new MB();
    h.cyl(0, 0, 0, 0, 2.1, 0, 0.5, 0.42, 10, G, { colB: G2, spec: .1 });
    h.sph(0, 2.1, 0, 0.42, 0.34, 0.42, 10, 5, G, { col2: G2 });
    h.cyl(-0.45, 1.25, 0, -1.05, 1.35, 0, 0.22, 0.2, 8, G2, {}); h.cyl(-1.05, 1.35, 0, -1.05, 2.05, 0, 0.2, 0.18, 8, G, {});
    h.cyl(0.45, 1.0, 0, 1.0, 1.1, 0, 0.2, 0.18, 8, G2, {}); h.cyl(1.0, 1.1, 0, 1.0, 1.7, 0, 0.18, 0.16, 8, G, {});
    // 炮管（前上方）+ 花
    h.cyl(0, 1.55, 0.3, 0, 1.75, 1.3, 0.2, 0.16, 9, D, { spec: .6 }); h.cyl(0, 1.75, 1.3, 0, 1.79, 1.62, 0.18, 0.2, 9, C('#444a50'), { spec: .7 });
    for (let i = 0; i < 5; i++) { const a = i / 5 * TAU; h.box(Math.cos(a) * 0.26, 2.42, Math.sin(a) * 0.26, 0.22, 0.06, 0.22, Y, { ry: a, emit: .3 }); }
    h.sph(0, 2.46, 0, 0.16, 0.12, 0.16, 6, 4, C('#e86a20'), { spec: .2 });
    for (let i = 0; i < 14; i++) { const a = i * 2.4, y = 0.2 + i * 0.13; h.box(Math.cos(a) * 0.48, y, Math.sin(a) * 0.48, 0.05, 0.16, 0.05, C('#e8e0c0'), {}); }
    // 眼睛
    for (const sgn of [-1, 1]) { h.box(sgn * 0.22, 1.5, 0.44, 0.16, 0.08, 0.04, C('#fff8d0'), {}); h.box(sgn * 0.2, 1.5, 0.47, 0.07, 0.1, 0.02, K, {}); }
    E.body = h;
  } else if (kind === 'drone') { // 侦察无人机
    const M = C('#5a6270'), D = C('#2c3038'), R = C('#c83020'), G = C('#80d0e0');
    const h = new MB();
    h.box(0, 0, 0, 0.9, 0.3, 1.1, M, { spec: .6, top: C('#7a8494') }); h.sph(0, -0.08, 0.42, 0.34, 0.3, 0.4, 8, 5, D, { spec: .6 }); h.sph(0, -0.02, 0.62, 0.16, 0.16, 0.12, 7, 4, G, { emit: 1, spec: .5 });
    for (const sgn of [-1, 1]) { h.box(sgn * 0.62, 0.02, 0, 0.16, 0.1, 1.2, D, { spec: .4 }); h.cyl(sgn * 0.72, 0.12, 0.5, sgn * 0.72, 0.3, 0.5, 0.06, 0.06, 6, D, {}); }
    h.box(0, 0.28, -0.4, 0.12, 0.3, 0.5, R, { spec: .4 });
    for (const sgn of [-1, 1]) h.cyl(sgn * 0.72, 0.32, 0.5, sgn * 0.72, 0.36, 0.5, 0.46, 0.46, 4, C('#3a4048'), { spec: .6, flat: 1 }); // 旋翼片
    E.rotor = h.build();
    const r = new MB(); for (const sgn of [-1, 1]) r.box(sgn * 0.72, 0.36, 0.5, 1.0, 0.02, 0.1, C('#aab0b8'), { spec: .5 });
    E.blades = r.build();
  } else if (kind === 'biker') { // 流氓飞车（摩托）
    const R = C('#b8241c'), D = C('#22242a'), M = C('#6a727e'), S = C('#d8b088');
    const h = new MB();
    for (const z of [0.72, -0.72]) h.cyl(-0.1, 0.42, z, 0.1, 0.42, z, 0.42, 0.42, 12, D, { spec: .2 });
    h.box(0, 0.75, 0, 0.34, 0.34, 1.4, R, { spec: .5 }); h.box(0, 0.98, 0.2, 0.4, 0.2, 0.7, D, { spec: .4 });
    h.box(0, 0.95, 0.62, 0.3, 0.5, 0.12, C('#a8b8c8'), { spec: .8, rx: 0 }); // 风挡
    // 骑手
    h.box(0, 1.32, -0.1, 0.42, 0.44, 0.34, D, {}); h.box(0, 1.7, -0.02, 0.3, 0.3, 0.3, S, {}); h.sph(0, 1.82, -0.02, 0.21, 0.16, 0.23, 8, 5, C('#c83020'), { spec: .3 }); h.box(0, 1.78, 0.14, 0.26, 0.1, 0.06, C('#101418'), { spec: .8 });
    h.box(-0.42, 1.42, 0.2, 0.16, 0.16, 0.56, D, {}); h.box(0.42, 1.42, 0.2, 0.16, 0.16, 0.56, D, {});
    h.cyl(0.42, 0.95, -0.1, 1.0, 1.1, -0.5, 0.04, 0.02, 4, M, {}); // 铁链
    E.body = h;
  } else if (kind === 'spg') { // 自走炮
    const G = C('#6a6a4a'), G2 = C('#4a4a34'), D = C('#2a2a20'), S = C('#3a3a38');
    const h = new MB();
    h.box(0, 0.6, 0, 1.9, 0.7, 3.6, G2, { spec: .3 }); h.box(0, 1.3, -0.2, 2.0, 0.6, 2.6, G, { spec: .35, top: g_light(G) });
    for (const sgn of [-1, 1]) { h.box(sgn * 1.05, 0.42, 0, 0.36, 0.7, 3.8, D, { spec: .15 }); for (let i = 0; i < 4; i++) h.cyl(sgn * 1.25, 0.4, -1.3 + i * 0.86, sgn * 1.34, 0.4, -1.3 + i * 0.86, 0.26, 0.2, 10, S, { spec: .4 }); }
    h.box(0, 1.72, -0.4, 1.2, 0.4, 1.3, G2, { spec: .4 }); E.turret = h.build();
    const g = new MB(); g.cyl(0, 0, 0, 0, 0.35, 2.6, 0.14, 0.11, 9, C('#3a3f48'), { spec: .7 }); g.cyl(0, 0.35, 2.6, 0, 0.37, 2.95, 0.16, 0.17, 9, C('#2a2e36'), { spec: .7 });
    E.gun = g.build();
  } else if (kind === 'acar') { // 匪帮装甲车
    const D = C('#3a3c44'), D2 = C('#25272c'), R = C('#7a1c18'), M = C('#5a626e');
    const h = new MB();
    for (const sgn of [-1, 1]) for (const z of [1.25, -1.25]) h.cyl(sgn * 0.86, 0.48, z, sgn * 1.08, 0.48, z, 0.48, 0.44, 12, C('#141416'), { spec: .15 });
    h.box(0, 0.95, 0, 1.8, 0.8, 3.8, D, { spec: .45, top: D2 }); h.face([-0.9, 1.35, 1.1], [0.9, 1.35, 1.1], [0.6, 1.9, 0.5], [-0.6, 1.9, 0.5], D2, .5, 0);
    h.box(0, 1.1, 1.9, 1.6, 0.5, 0.2, R, { spec: .4 }); h.box(0, 1.55, -0.4, 1.3, 0.5, 1.6, D, { spec: .4 });
    for (const sgn of [-1, 1]) h.box(sgn * 0.68, 1.12, 1.96, 0.24, 0.16, 0.1, C('#ffe090'), { emit: 1 });
    E.turret = h.build();
    const g = new MB(); g.cyl(0, 0, 0, 0, 0.1, 1.3, 0.07, 0.05, 8, M, { spec: .8 }); g.cyl(0, -0.14, 0, 0, -0.14, 1.0, 0.06, 0.045, 8, M, { spec: .8 }); E.gun = g.build();
  } else if (kind === 'rat') { // 变异鼠
    const F = C('#6a5a52'), B = C('#d8a0a0'), K = C('#181014'), T = C('#c86a6a');
    const h = new MB(); h.sph(0, 0.42, 0, 0.42, 0.36, 0.7, 9, 6, F, { col2: C('#4a3e3a') }); h.sph(0, 0.5, 0.62, 0.3, 0.28, 0.36, 8, 6, F, { col2: B });
    for (const sgn of [-1, 1]) { h.sph(sgn * 0.24, 0.78, 0.6, 0.16, 0.2, 0.06, 6, 4, B, {}); h.box(sgn * 0.14, 0.56, 0.9, 0.07, 0.07, 0.06, C('#ff3020'), { emit: 1 }); }
    h.cyl(0, 0.42, -0.64, 0, 0.9, -1.5, 0.07, 0.03, 6, T, {}); h.box(0, 0.36, 0.94, 0.08, 0.06, 0.1, C('#fff0f0'), {});
    for (const sgn of [-1, 1]) { h.box(sgn * 0.4, 0.2, 0.3, 0.16, 0.2, 0.3, C('#3a2e2a'), {}); h.box(sgn * 0.4, 0.2, -0.3, 0.16, 0.2, 0.3, C('#3a2e2a'), {}); }
    E.body = h;
  } else if (kind === 'slime') { // 酸液软泥
    const G = C('#6ad040'), G2 = C('#2a8a30'), Y = C('#d8f060');
    const h = new MB(); h.sph(0, 0.55, 0, 0.75, 0.6, 0.75, 12, 8, G, { col2: G2, spec: .8 });
    for (let i = 0; i < 6; i++) { const a = i * 1.1; h.sph(Math.cos(a) * 0.4, 0.75 + (i % 3) * 0.14, Math.sin(a) * 0.4, 0.16, 0.16, 0.16, 6, 4, Y, { emit: .8, spec: .5 }); }
    for (const sgn of [-1, 1]) { h.sph(sgn * 0.26, 0.85, 0.6, 0.12, 0.16, 0.08, 6, 4, C('#0a1a10'), { spec: .9 }); h.sph(sgn * 0.26, 0.88, 0.66, 0.04, 0.06, 0.03, 5, 3, C('#ffffff'), { emit: 1 }); }
    E.body = h;
  }
  return E;
  function g_light(c) { return mul3(c, 1.35); }
}

/* ---------- 建筑部件 ---------- */
function makeHouse(o) {
  // o: {w,d,h,roof:'gable'|'flat'|'dome', wall:hex, roofCol:hex, floors, bal}
  o = Object.assign({ w: 6, d: 5, h: 3.2, roof: 'gable', wall: '#b89a74', roofCol: '#8a3a2a', floors: 1 }, o);
  const wall = C(o.wall), wallD = mul3(wall, 0.72), roofC = C(o.roofCol), roofD = mul3(roofC, 0.68), dark = C('#221a18'), wood = C('#5a3e28'), win = C('#2a3a52'), winL = C('#ffd890'), glow = C('#3a3028');
  const h = new MB(), W2 = o.w / 2, D2 = o.d / 2, base = o.base || 0.4, top = base + o.h * o.floors;
  // 地基
  h.box(0, base / 2, 0, o.w + 0.3, base, o.d + 0.3, glow, { spec: .1 });
  // 墙体
  h.box(0, base + o.h * o.floors / 2, 0, o.w, o.h * o.floors, o.d, wall, { spec: .05, top: wallD });
  // 木梁（四角柱 + 腰线）
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) h.box(sx * (W2 - 0.12), base + o.h * o.floors / 2, sz * (D2 - 0.12), 0.3, o.h * o.floors + 0.05, 0.3, wood, { spec: .1 });
  for (let f = 1; f < o.floors; f++) h.box(0, base + o.h * f, 0, o.w + 0.12, 0.18, o.d + 0.12, wood, { spec: .1 });
  // 屋顶
  if (o.roof === 'gable') {
    const rh = o.roofH || 1.5, ow = W2 + 0.45, od = D2 + 0.45;
    // 屋脊沿 z 方向
    h.face([-ow, top, od], [0, top + rh, od], [0, top + rh, -od], [-ow, top, -od], roofC, .15, 0);
    h.face([0, top + rh, od], [ow, top, od], [ow, top, -od], [0, top + rh, -od], roofD, .15, 0);
    // 前后山墙三角
    h.face([-W2, top, od - 0.3], [W2, top, od - 0.3], [0, top + rh - 0.15, od - 0.3], [0, top + rh - 0.15, od - 0.3], wall, .05, 0);
    h.face([W2, top, -od + 0.3], [-W2, top, -od + 0.3], [0, top + rh - 0.15, -od + 0.3], [0, top + rh - 0.15, -od + 0.3], wall, .05, 0);
    // 屋脊梁
    h.box(0, top + rh + 0.04, 0, 0.22, 0.2, o.d + 0.5, roofD, { spec: .15 });
    // 屋檐
    for (const sx of [-1, 1]) h.box(sx * (ow + 0.08), top - 0.02, 0, 0.14, 0.14, o.d + 0.9, roofD, {});
  } else if (o.roof === 'flat') {
    h.box(0, top + 0.18, 0, o.w + 0.5, 0.36, o.d + 0.5, wallD, { spec: .15, top: mul3(wall, 0.9) });
    // 女儿墙
    for (const sx of [-1, 1]) h.box(sx * (W2 + 0.1), top + 0.6, 0, 0.3, 0.5, o.d + 0.5, wallD, { spec: .1 });
    for (const sz of [-1, 1]) h.box(0, top + 0.6, sz * (D2 + 0.1), o.w + 0.5, 0.5, 0.3, wallD, { spec: .1 });
    // 屋顶设备
    h.box(W2 - 1.2, top + 0.75, -D2 + 1.1, 1.0, 0.8, 0.9, C('#6a6a70'), { spec: .5 }); h.cyl(W2 - 1.2, top + 1.15, -D2 + 1.1, W2 - 1.2, top + 1.5, -D2 + 1.1, 0.5, 0.46, 8, C('#4a4a50'), {});
  } else if (o.roof === 'dome') {
    h.sph(0, top, 0, W2 * 0.95, o.roofH || 1.6, D2 * 0.95, 12, 6, roofC, { col2: roofD, spec: .3 });
    h.cyl(0, top + (o.roofH || 1.6) - 0.1, 0, 0, top + (o.roofH || 1.6) + 0.9, 0, 0.1, 0.04, 6, dark, {});
  }
  // 窗（前后左右面）
  const wins = o.wins !== undefined ? o.wins : Math.max(2, Math.floor(o.w / 2.2));
  for (let f = 0; f < o.floors; f++) {
    const wy = base + o.h * f + o.h * 0.55;
    for (let i = 0; i < wins; i++) {
      const x = -W2 + (i + 0.5) * o.w / wins;
      for (const sz of [-1, 1]) {
        if (sz < 0 && o.noBack) continue;
        h.box(x, wy, sz * (D2 + 0.03), 0.84, 1.0, 0.08, win, { spec: .8, emit: o.lit ? 0.75 : 0 });
        h.box(x, wy, sz * (D2 + 0.06), 0.98, 0.1, 0.08, wood, { spec: .1 }); h.box(x, wy + 0.56, sz * (D2 + 0.06), 1.06, 0.1, 0.1, wood, {}); h.box(x - 0.5, wy, sz * (D2 + 0.06), 0.1, 1.1, 0.08, wood, {}); h.box(x + 0.5, wy, sz * (D2 + 0.06), 0.1, 1.1, 0.08, wood, {});
        h.box(x, wy - 0.56, sz * (D2 + 0.06), 1.06, 0.1, 0.14, wallD, {});
      }
    }
    if (o.sideWins) for (const sx of [-1, 1]) for (let i = 0; i < o.sideWins; i++) {
      const z = -D2 + (i + 0.5) * o.d / o.sideWins;
      h.box(sx * (W2 + 0.03), wy, z, 0.08, 1.0, 0.84, win, { spec: .8, emit: o.lit ? 0.75 : 0 });
      h.box(sx * (W2 + 0.06), wy, z, 0.08, 1.1, 0.1, wood, {}); h.box(sx * (W2 + 0.06), wy, z, 0.08, 0.1, 1.06, wood, {});
    }
  }
  // 门（正面 +z）
  if (o.door !== false) {
    const dx = o.doorX || 0;
    h.box(dx, base + 1.05, D2 + 0.04, 1.2, 2.1, 0.14, dark, {}); h.box(dx, base + 1.05, D2 + 0.06, 1.0, 2.0, 0.1, C(o.doorCol || '#5a3a22'), { spec: .2 });
    h.box(dx, base + 2.2, D2 + 0.12, 1.5, 0.16, 0.3, wood, {}); h.box(dx - 0.7, base + 1.1, D2 + 0.12, 0.16, 2.2, 0.26, wood, {}); h.box(dx + 0.7, base + 1.1, D2 + 0.12, 0.16, 2.2, 0.26, wood, {});
    h.box(dx + 0.3, base + 1.0, D2 + 0.12, 0.09, 0.09, 0.06, C('#e8c050'), { spec: .9 });
    // 台阶
    h.box(dx, base - 0.12, D2 + 0.5, 1.6, 0.22, 0.7, glow, {});
  }
  // 招牌 / 遮阳棚
  if (o.sign) {
    h.box(o.doorX || 0, base + 2.75, D2 + 0.25, o.signW || 2.4, 0.56, 0.1, C(o.signCol || '#e8d8a0'), { spec: .2, emit: o.signGlow || 0.25 });
    h.box(o.doorX || 0, base + 2.42, D2 + 0.55, (o.signW || 2.4) + 0.3, 0.08, 0.8, C(o.awning || '#a83020'), {});
  }
  return h.build();
}

/* 简单地标 ---------- */
function makeRock(size, col) {
  // 多面体岩石：球体顶点加噪声扰动，法线重新计算为面法线（低多边形）
  const r = new MB(); reseed((size * 97) | 0 || 7);
  const seg = 7, rings = 5, pts = [];
  for (let j = 0; j <= rings; j++) { const v = j / rings, phi = v * Math.PI; for (let i = 0; i <= seg; i++) { const th = i / seg * TAU; const n = 0.75 + rnd() * 0.5; pts.push([Math.cos(th) * Math.sin(phi) * n * size, Math.cos(phi) * n * size * 0.8, Math.sin(th) * Math.sin(phi) * n * size]); } }
  const base = C(col || '#8a6e58'), base2 = mul3(base, 0.7);
  for (let j = 0; j < rings; j++) for (let i = 0; i < seg; i++) {
    const a = pts[j * (seg + 1) + i], b = pts[(j + 1) * (seg + 1) + i], c = pts[(j + 1) * (seg + 1) + i + 1], d = pts[j * (seg + 1) + i + 1];
    const cc = j > rings * 0.6 ? base : base2;
    if (j > 0) r.face(a, b, c, d, cc, .08, 0);
  }
  return r.build();
}
function makeTree(kind) {
  const h = new MB();
  if (kind === 'dead') {
    const c = C('#5a4636'), c2 = C('#3e3026');
    h.cyl(0, 0, 0, 0.05, 2.4, 0, 0.22, 0.12, 7, c, { spec: .1 });
    h.cyl(0.02, 1.6, 0, 1.0, 2.7, 0.2, 0.11, 0.03, 5, c, {}); h.cyl(0, 1.9, 0, -0.9, 2.9, -0.3, 0.1, 0.03, 5, c2, {}); h.cyl(0, 2.3, 0, 0.3, 3.3, -0.2, 0.08, 0.02, 5, c, {});
    h.cyl(-0.5, 2.3, 0.1, -0.9, 2.2, 0.5, 0.05, 0.02, 4, c2, {}); h.cyl(0.6, 2.6, 0.1, 1.1, 3.1, 0.3, 0.05, 0.02, 4, c, {});
  } else if (kind === 'cactus') {
    const g = C('#4a8a4a'), g2 = C('#2f6a36');
    h.cyl(0, 0, 0, 0, 2.0, 0, 0.3, 0.26, 8, g, { colB: g2 });
    h.cyl(-0.25, 1.1, 0, -0.75, 1.16, 0, 0.15, 0.13, 7, g2, {}); h.cyl(-0.75, 1.16, 0, -0.75, 1.9, 0, 0.14, 0.12, 7, g, {});
    h.cyl(0.25, 0.85, 0, 0.7, 0.92, 0, 0.13, 0.12, 7, g2, {}); h.cyl(0.7, 0.92, 0, 0.7, 1.5, 0, 0.12, 0.1, 7, g, {});
    h.sph(0, 2.0, 0, 0.26, 0.16, 0.26, 8, 4, g, {});
  } else if (kind === 'bush') {
    reseed(11); for (let i = 0; i < 5; i++) h.sph(rr(-0.5, 0.5), rr(0.25, 0.5), rr(-0.5, 0.5), rr(0.35, 0.55), rr(0.3, 0.45), rr(0.35, 0.55), 6, 4, C(rpick(['#6a7a4a', '#8a7a4a', '#5a6a3e'])), { col2: C('#4a4a2e') });
  } else {
    const g = C('#5a7a3e'), g2 = C('#3a5528');
    reseed(kind === 'palm' ? 21 : 17);
    for (let i = 0; i < 6; i++) { const a = i / 6 * TAU + rr(-0.3, 0.3), l = rr(1.3, 1.9); const cx = Math.cos(a), cz = Math.sin(a); h.cyl(cx * 0.2, 2.3, cz * 0.2, cx * l, rr(2.6, 3.2), cz * l, 0.16, 0.05, 5, g2, { cap: false }); h.cyl(cx * 0.5, 2.45, cz * 0.5, cx * l, rr(2.7, 3.2), cz * l, 0.12, 0.04, 4, g, { cap: false }); }
    if (kind !== 'palm') { h.cyl(0, 0, 0, 0, 2.4, 0, 0.24, 0.16, 7, C('#5a4636'), { spec: .05 }); h.sph(0, 1.0, 0, 0.5, 0.7, 0.5, 6, 4, g, {}); }
    else h.cyl(0, 0, 0, 0.1, 2.4, 0, 0.26, 0.18, 7, C('#8a6e4a'), {});
  }
  return h.build();
}
function makeBarrel() {
  const h = new MB(), c = C('#8a2a22'), c2 = C('#5a1a16'), m = C('#c8c0b0');
  h.cyl(0, 0, 0, 0, 1.15, 0, 0.46, 0.46, 12, c, { colB: c2, spec: .55 });
  for (const y of [0.2, 0.55, 0.9]) h.cyl(0, y, 0, 0, y + 0.07, 0, 0.5, 0.5, 12, c2, { spec: .5 });
  h.cyl(0, 1.15, 0, 0, 1.18, 0, 0.4, 0.4, 12, m, { spec: .7 });
  h.box(0, 0.7, 0.45, 0.36, 0.36, 0.06, C('#f0e0a0'), { spec: .1 });
  return h.build();
}
function makeCrate() {
  const h = new MB(), c = C('#9a7a4a'), c2 = C('#6a5230'), c3 = C('#3a2c1a');
  h.box(0, 0.55, 0, 1.1, 1.1, 1.1, c, { spec: .1, top: C('#b08a56') });
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) h.box(sx * 0.52, 0.55, sz * 0.52, 0.12, 1.16, 0.12, c2, {});
  for (const y of [0.02, 1.08]) { h.box(0, y, 0.56, 1.14, 0.12, 0.08, c2, {}); h.box(0, y, -0.56, 1.14, 0.12, 0.08, c2, {}); h.box(0.56, y, 0, 0.08, 0.12, 1.14, c2, {}); h.box(-0.56, y, 0, 0.08, 0.12, 1.14, c2, {}); }
  h.box(0, 0.55, 0.565, 0.9, 0.14, 0.04, c3, {}); h.box(0, 0.55, -0.565, 0.9, 0.14, 0.04, c3, {});
  return h.build();
}
function makeChest(open) {
  const h = new MB(), c = C('#3a5a8a'), c2 = C('#223a5e'), g = C('#e0b040');
  h.box(0, 0.35, 0, 1.1, 0.7, 0.75, c, { spec: .4, top: c2 });
  for (const sx of [-1, 1]) h.box(sx * 0.42, 0.35, 0, 0.12, 0.74, 0.79, g, { spec: .8 });
  h.box(0, 0.42, 0.39, 0.2, 0.24, 0.08, g, { spec: .9 });
  const lid = new MB(); lid.box(0, 0.22, 0, 1.14, 0.44, 0.8, c2, { spec: .4, top: c }); for (const sx of [-1, 1]) lid.box(sx * 0.42, 0.22, 0, 0.12, 0.48, 0.84, g, { spec: .8 });
  const m = { base: h.build(), lid: lid.build() };
  return m;
}
function makeFence(len) {
  const h = new MB(), c = C('#7a5a3a'), c2 = C('#5a4028');
  const n = Math.round(len / 1.5);
  for (let i = 0; i <= n; i++) h.box(-len / 2 + i * len / n, 0.6, 0, 0.16, 1.25, 0.16, c2, {});
  for (const y of [0.45, 0.95]) h.box(0, y, 0, len, 0.14, 0.08, c, {});
  return h.build();
}
function makeLamp() {
  const h = new MB(), m = C('#2e3238'), g = C('#ffe2a0');
  h.cyl(0, 0, 0, 0, 3.6, 0, 0.12, 0.07, 8, m, { spec: .6 }); h.cyl(0, 3.5, 0, 0.9, 3.75, 0, 0.06, 0.05, 6, m, {}); h.box(0.95, 3.66, 0, 0.44, 0.14, 0.3, m, { spec: .5 }); h.box(0.95, 3.54, 0, 0.34, 0.1, 0.22, g, { emit: 1 });
  h.cyl(0, 0, 0, 0, 0.15, 0, 0.26, 0.22, 8, m, {}); return h.build();
}
function makeSign() {
  const h = new MB(), c = C('#8a6a3e'), c2 = C('#5a4226');
  h.cyl(-0.7, 0, 0, -0.7, 1.9, 0, 0.09, 0.08, 6, c2, {}); h.cyl(0.7, 0, 0, 0.7, 1.9, 0, 0.09, 0.08, 6, c2, {});
  h.box(0, 2.0, 0, 2.1, 0.8, 0.12, c, { spec: .1 }); h.box(0, 2.0, 0.07, 1.7, 0.2, 0.04, C('#e8d8a8'), {}); h.box(0.2, 2.0, 0.07, 0.5, 0.2, 0.04, C('#c83020'), {});
  return h.build();
}

/* ---------- 仙人掌方向路牌：文字牌（贴图） ---------- */
function makeTexSign() { return mkCanvas(128, 128, (g, w, h) => { g.fillStyle = '#1e0c0a'; g.fillRect(0, 0, w, h); g.strokeStyle = '#ffd040'; g.lineWidth = 6; g.strokeRect(8, 8, w - 16, h - 16); g.fillStyle = '#ff5050'; g.font = 'bold 54px "PingFang SC","Microsoft YaHei",sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('危险', 64, 46); g.fillStyle = '#ffe8a0'; g.font = 'bold 30px "PingFang SC","Microsoft YaHei",sans-serif'; g.fillText('WANTED', 64, 96); }); }
