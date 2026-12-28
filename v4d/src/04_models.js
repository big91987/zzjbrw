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
 * 本地尺寸：车长 ~4.2（z: -2.0..2.2），宽 2.3，履带底 y=0。
 * 材质约定（PBR）：spec ≥ 0.86 裸金属；0.55–0.7 漆面/抛光装甲；0.2–0.4 粗糙漆/橡胶；emit 自发光。 */
function makeTank() {
  const RED = C('#c8201a'), RED_D = C('#8a1410'), RED_L = C('#e84030'), DARK = C('#2a2a30'), DARK2 = C('#1b1b20'), STEEL = C('#5a5f68'), STEEL_L = C('#8890a0'), STEEL_D = C('#3e434c'), GUN = C('#3a3f48'), TIRE = C('#141418'), RUB = C('#1e1e22'), WHITE = C('#efe6d4'), GLASS = C('#6ab0d8'), LAMP = C('#ffe9a0'), RUST = C('#6a4a34'), BRASS = C('#b08a3a');
  const parts = {};
  /* 小工具：绕自身中心旋转的盒（rx 绕 X，ry 绕 Y，rz 绕 Z） */
  const rbox = (m, cx, cy, cz, sx, sy, sz, col, o) => {
    o = o || {}; const from = m.nv; m.box(cx, cy, cz, sx, sy, sz, col, o);
    if (o.rz) m.rotZ(from, o.rz, cx, cy, cz); if (o.rx) m.rotX(from, o.rx, cx, cy, cz); if (o.ry) m.rotY(from, o.ry, cx, cy, cz);
    return m;
  };
  /* 铆钉排：沿 (x,y,z) 起点方向 (dx,dy,dz) 排布 n 颗 */
  const studs = (m, x, y, z, dx, dy, dz, n, s, col, sp) => { for (let i = 0; i < n; i++) m.box(x + dx * i, y + dy * i, z + dz * i, s, s, s, col, { spec: sp === undefined ? 0.86 : sp, top: STEEL_L }); };
  /* 散热格栅：一个框 + 若干叶片 */
  const grille = (m, cx, cy, cz, w, h, n, col, o) => {
    o = o || {}; const from = m.nv; m.box(cx, cy, cz, w, 0.05, h, DARK2, { spec: 0.35 });
    for (let i = 0; i < n; i++) m.box(cx, cy + 0.035, cz - h / 2 + (i + 0.5) * h / n, w * 0.86, 0.035, h / n * 0.42, col || STEEL_D, { spec: 0.6, top: STEEL });
    if (o.rx) m.rotX(from, o.rx, cx, cy, cz); if (o.rz) m.rotZ(from, o.rz, cx, cy, cz);
  };

  /* ================= 车体 ================= */
  const body = new MB();
  // 下车体（深色底盘）
  body.box(0, 0.55, -0.05, 1.74, 0.52, 3.56, DARK, { spec: 0.28 });
  rbox(body, 0, 0.34, -0.05, 1.5, 0.14, 3.1, DARK2, { spec: 0.3 });
  // 主体装甲盒（前低后高的主车体）
  body.box(0, 1.05, -0.15, 2.0, 0.62, 3.3, RED, { spec: 0.58, top: RED_L });
  // 首上装甲（大倾角斜面）
  body.face([-1.0, 0.72, 1.5], [1.0, 0.72, 1.5], [0.86, 1.37, 0.92], [-0.86, 1.37, 0.92], RED_L, 0.68, 0);
  // 首上附加反应装甲块（两排）
  for (const row of [0, 1]) for (let i = 0; i < 4; i++) {
    const x = -0.62 + i * 0.41, y = 0.84 + row * 0.24, z = 1.44 - row * 0.25;
    rbox(body, x, y, z, 0.34, 0.09, 0.24, row ? RED : RED_D, { spec: 0.5, top: RED_L, rx: -0.75 });
    studs(body, x - 0.13, y + 0.07, z + 0.09, 0.26, 0, 0, 2, 0.035, STEEL_D, 0.85);
  }
  // 首上备用履带条（两条）
  for (const sx of [-1, 1]) { for (let i = 0; i < 6; i++) rbox(body, sx * 0.13 + (sx > 0 ? 0.36 : 0), 1.08, 1.36, 0.28, 0.06, 0.11, C('#33343a'), { spec: 0.55, rx: -0.75 }); }
  // 右前侧 / 左前侧斜装甲
  body.face([1.0, 0.72, 1.5], [1.0, 0.74, 2.02], [0.86, 1.2, 1.42], [0.86, 1.37, 0.92], RED_D, 0.5, 0);
  body.face([-1.0, 0.74, 2.02], [-1.0, 0.72, 1.5], [-0.86, 1.37, 0.92], [-0.86, 1.2, 1.42], RED_D, 0.5, 0);
  for (const sgn of [-1, 1]) rbox(body, sgn * 0.94, 1.02, 1.32, 0.05, 0.34, 0.5, RED_D, { spec: 0.5, ry: sgn * 0.42 });
  // 车首箱（前突起）
  body.box(0, 0.86, 1.74, 1.62, 0.38, 0.5, RED, { spec: 0.55, top: RED_L });
  studs(body, -0.7, 1.06, 1.74, 0.2, 0, 0, 8, 0.04, RED_D, 0.7);
  // 首下装甲（斜的）
  body.face([-1.0, 0.74, 2.02], [1.0, 0.74, 2.02], [1.0, 0.5, 2.1], [-1.0, 0.5, 2.1], RED_D, 0.42, 0);
  body.box(0, 0.52, 2.06, 1.9, 0.08, 0.08, STEEL_D, { spec: 0.8 });
  // 拖车钩 ×2（前）
  for (const sgn of [-1, 1]) { body.box(sgn * 0.72, 0.58, 2.14, 0.1, 0.14, 0.16, STEEL_D, { spec: 0.85 }); body.cyl(sgn * 0.72, 0.58, 2.06, sgn * 0.72, 0.58, 2.2, 0.045, 0.045, 6, STEEL_L, { spec: 0.9 }); }
  // 驾驶员观察窗（首上左侧小窗 + 装甲盖）
  rbox(body, 0.0, 1.24, 1.06, 0.44, 0.16, 0.1, DARK2, { spec: 0.5, rx: -0.75 });
  rbox(body, 0.0, 1.25, 1.08, 0.36, 0.05, 0.06, GLASS, { spec: 0.95, rx: -0.75, emit: 0.12 });
  // 车体前部航向机枪球座
  body.sph(0.62, 0.92, 1.96, 0.12, 0.12, 0.1, 8, 5, STEEL_D, { spec: 0.8 });
  body.cyl(0.62, 0.92, 1.98, 0.62, 0.92, 2.3, 0.035, 0.03, 6, GUN, { spec: 0.85 });
  // 两侧裙板 / 挡泥板
  for (const sgn of [-1, 1]) {
    body.box(sgn * 1.17, 1.1, 0.0, 0.34, 0.15, 3.7, RED_D, { spec: 0.45, top: RED });
    // 裙板分块 + 螺栓
    for (let i = 0; i < 4; i++) { body.box(sgn * 1.35, 1.06, -1.35 + i * 0.9, 0.04, 0.1, 0.82, RED, { spec: 0.6 }); studs(body, sgn * 1.375, 1.06, -1.7 + i * 0.9, 0, 0, 0.22, 4, 0.04, STEEL_L, 0.88); }
    // 前部挡泥板 + 泥挡
    rbox(body, sgn * 1.12, 0.99, 1.9, 0.5, 0.06, 0.5, RED_D, { spec: 0.45, rx: 0.38 });
    body.box(sgn * 1.2, 0.78, 2.04, 0.56, 0.36, 0.06, RUB, { spec: 0.2 });
    body.box(sgn * 1.2, 0.8, -1.84, 0.56, 0.4, 0.06, RUB, { spec: 0.2 });
    // 车灯：灯碗 + 发光透镜 + 护栏
    body.cyl(sgn * 0.68, 0.93, 1.99, sgn * 0.68, 0.93, 2.06, 0.135, 0.15, 10, DARK, { spec: 0.5 });
    body.cyl(sgn * 0.68, 0.93, 2.06, sgn * 0.68, 0.93, 2.075, 0.12, 0.1, 10, LAMP, { emit: 1.0 });
    for (const a of [-1, 0, 1]) { body.box(sgn * (0.68 + a * 0.07), 0.93, 2.085, 0.02, 0.28, 0.02, STEEL_D, { spec: 0.85 }); }
    body.box(sgn * 0.68, 1.07, 2.085, 0.3, 0.02, 0.02, STEEL_D, { spec: 0.85 });
    // 小示宽灯（琥珀色）
    body.box(sgn * 0.93, 1.02, 1.99, 0.07, 0.05, 0.05, C('#ff9a2a'), { emit: 0.9 });
  }
  // 车体侧面白条 + 编号
  for (const sgn of [-1, 1]) {
    body.box(sgn * 1.005, 1.14, -0.1, 0.03, 0.09, 1.6, WHITE, { spec: 0.35 });
    body.box(sgn * 1.005, 1.14, -1.25, 0.03, 0.18, 0.5, WHITE, { spec: 0.35 });
    for (let i = 0; i < 4; i++) body.box(sgn * 1.006, 1.14, -0.5 + i * 0.24, 0.03, 0.05, 0.1, DARK, { spec: 0.3 }); // 编号 "0 0 0 0" 块
  }
  // 红狼徽记：白色狼头剪影（更致密的像素块）
  const wolf = [[0, 0.16, .16], [-.1, .09, .12], [.1, .09, .12], [0, .02, .1], [0, .2, .08], [0, .1, .08], [-.14, .12, .05], [.14, .12, .05], [0, .26, .06], [0, .06, .05], [-.06, .22, .05], [.06, .22, .05], [-.18, .2, .04], [.18, .2, .04], [-.19, .25, .035], [.19, .25, .035], [0, .3, .05], [-.05, .33, .04], [.05, .33, .04], [-.09, .15, .04], [.09, .15, .04], [-.09, .155, .02], [.09, .155, .02], [0, .13, .04], [0, .22, .03], [-.03, .05, .04], [.03, .05, .04]];
  for (const sgn of [-1, 1]) for (const [wz, wy, s] of wolf) body.box(sgn * 1.03, 1.0 + wy * 0.95, 0.62 + wz * 1.75, 0.035, s * 0.3, s * 0.38, (Math.abs(wz) < 0.1 && wy > 0.145 && wy < 0.165 && s < 0.03) ? DARK : WHITE, { spec: 0.25 });
  // 车体侧面装甲接缝 / 加强筋
  for (const sgn of [-1, 1]) { for (const z of [-0.85, 1.0]) body.box(sgn * 1.012, 0.98, z, 0.04, 0.16, 0.1, RED_D, { spec: 0.5 }); body.box(sgn * 1.01, 0.86, 0.1, 0.035, 0.07, 2.6, DARK, { spec: 0.4 }); }
  // 后部：引擎舱 + 格栅 + 排气管
  body.box(0, 1.12, -1.5, 1.72, 0.5, 0.64, RED_D, { spec: 0.5, top: RED });
  body.box(0, 1.42, -1.55, 1.3, 0.08, 0.54, STEEL, { spec: 0.82 });
  grille(body, 0, 1.47, -1.56, 1.05, 0.36, 7, STEEL_D, {});
  grille(body, 0, 1.47, -1.22, 1.05, 0.22, 4, STEEL_D, {});
  for (const sgn of [-1, 1]) {
    // 排气管（带隔热罩与烧蓝的管口）
    body.cyl(sgn * 0.62, 1.2, -1.82, sgn * 0.62, 1.62, -2.02, 0.085, 0.085, 8, STEEL, { spec: 0.86 });
    body.cyl(sgn * 0.62, 1.36, -1.91, sgn * 0.62, 1.52, -1.98, 0.11, 0.11, 8, RUST, { spec: 0.35 });
    body.cyl(sgn * 0.62, 1.62, -2.02, sgn * 0.62, 1.7, -2.06, 0.11, 0.1, 8, DARK, { spec: 0.55 });
    body.cyl(sgn * 0.62, 1.7, -2.06, sgn * 0.62, 1.715, -2.07, 0.075, 0.07, 8, C('#060607'), { spec: 0.2 });
    // 尾部示宽灯（红）
    body.box(sgn * 0.7, 1.05, -1.9, 0.16, 0.08, 0.05, C('#ff2a1a'), { emit: 0.85 });
    // 尾部牵引钩
    body.box(sgn * 0.45, 0.6, -1.86, 0.09, 0.12, 0.12, STEEL_D, { spec: 0.85 });
  }
  // 备用油桶 / 工具 / 储物箱
  body.box(-0.55, 1.5, -1.85, 0.3, 0.3, 0.22, C('#4a5030'), { spec: 0.4, top: C('#5c6440') });
  body.box(-0.55, 1.5, -1.985, 0.26, 0.26, 0.02, C('#343a22'), { spec: 0.3 });
  body.box(0.55, 1.48, -1.86, 0.36, 0.14, 0.3, C('#6a5a3a'), { spec: 0.3 });
  body.cyl(0.32, 1.5, -1.82, 0.78, 1.5, -1.86, 0.03, 0.03, 6, C('#7a7a80'), { spec: 0.8 }); // 撬棍
  // 车载工具：铁锹 + 镐头（左侧）
  body.cyl(-1.03, 1.2, -1.2, -1.03, 1.2, -0.5, 0.025, 0.025, 5, C('#7a6244'), { spec: 0.25 });
  body.box(-1.03, 1.2, -0.42, 0.025, 0.16, 0.22, STEEL_D, { spec: 0.82 });
  // 拖车钢缆（沿车体侧面的一圈细管）
  body.cyl(1.02, 1.22, -1.0, 1.02, 1.22, 0.9, 0.022, 0.022, 5, C('#4a4a50'), { spec: 0.8, cap: false });
  body.cyl(1.02, 1.22, 0.9, 1.02, 1.08, 1.0, 0.022, 0.022, 5, C('#4a4a50'), { spec: 0.8, cap: false });
  // 天线（带弹簧座）
  body.cyl(0.9, 1.36, -1.0, 0.9, 1.42, -1.0, 0.05, 0.04, 6, DARK, { spec: 0.5 });
  body.cyl(0.92, 1.42, -1.0, 0.98, 3.1, -1.25, 0.02, 0.009, 5, STEEL, { spec: 0.86, cap: false });
  body.sph(0.985, 3.1, -1.255, 0.03, 0.03, 0.03, 5, 3, C('#c8201a'), { spec: 0.4 });
  // 车体顶面：炮塔座圈、工具箱、小格栅
  body.cyl(0, 1.36, -0.25, 0, 1.395, -0.25, 0.8, 0.8, 18, DARK, { spec: 0.4 });
  body.box(-0.62, 1.42, 0.35, 0.34, 0.1, 0.6, RED_D, { spec: 0.45, top: RED });
  body.box(0.62, 1.42, 0.3, 0.34, 0.1, 0.5, RED_D, { spec: 0.45, top: RED });
  grille(body, 0.0, 1.38, 0.62, 0.66, 0.24, 4, STEEL_D, {});
  parts.body = body;

  /* ================= 炮塔 ================= */
  const t = new MB();
  const TCOL = RED, TCOL_D = RED_D, TCOL_L = RED_L;
  // 座圈
  t.cyl(0, 0, 0, 0, 0.08, 0, 0.74, 0.78, 18, DARK, { spec: 0.35 });
  t.cyl(0, 0.08, 0, 0, 0.14, 0, 0.72, 0.7, 18, TCOL_D, { spec: 0.45 });
  // 炮塔主体：低矮多边形铸造炮塔（8 边柱 + 顶盖 + 过渡环）
  { const f0 = t.nv; t.cyl(0, 0.14, -0.04, 0, 0.48, -0.04, 0.76, 0.58, 8, TCOL, { spec: 0.6, colB: TCOL_L, flat: 1 }); t.rotY(f0, Math.PI / 8, 0, 0, -0.04); }
  { const f0 = t.nv; t.cyl(0, 0.48, -0.04, 0, 0.57, -0.04, 0.58, 0.46, 8, TCOL_L, { spec: 0.64, flat: 1 }); t.rotY(f0, Math.PI / 8, 0, 0, -0.04); }
  // 炮塔前脸加厚装甲 + 螺栓
  rbox(t, 0, 0.36, 0.52, 0.86, 0.3, 0.16, TCOL_D, { spec: 0.55 });
  studs(t, -0.36, 0.45, 0.6, 0.12, 0, 0, 7, 0.04, STEEL_L, 0.86);
  // 炮塔侧面附加裙板 + 螺栓
  for (const sgn of [-1, 1]) {
    rbox(t, sgn * 0.6, 0.34, -0.12, 0.06, 0.26, 0.86, TCOL_D, { spec: 0.55, ry: sgn * 0.38 });
    studs(t, sgn * 0.645, 0.36, -0.44, 0, 0, 0.21, 5, 0.04, STEEL_L, 0.86);
    // 炮塔侧面储物箱
    rbox(t, sgn * 0.68, 0.3, -0.52, 0.14, 0.2, 0.34, C('#4a4e3a'), { spec: 0.4, ry: sgn * 0.38 });
  }
  // 炮塔尾部储物篮（细杆框架）
  for (const yy of [0.22, 0.42]) { t.cyl(-0.42, yy, -0.72, 0.42, yy, -0.72, 0.022, 0.022, 5, STEEL_D, { spec: 0.86 }); t.cyl(-0.42, yy, -0.98, 0.42, yy, -0.98, 0.022, 0.022, 5, STEEL_D, { spec: 0.86 }); }
  for (const xx of [-0.42, -0.14, 0.14, 0.42]) { t.cyl(xx, 0.2, -0.72, xx, 0.2, -0.98, 0.02, 0.02, 5, STEEL_D, { spec: 0.86 }); if (Math.abs(xx) > 0.2) { t.cyl(xx, 0.22, -0.72, xx, 0.42, -0.72, 0.02, 0.02, 5, STEEL_D, { spec: 0.86 }); t.cyl(xx, 0.22, -0.98, xx, 0.42, -0.98, 0.02, 0.02, 5, STEEL_D, { spec: 0.86 }); } }
  for (const xx of [-0.42, 0, 0.42]) t.cyl(xx, 0.22, -0.98, xx, 0.42, -0.98, 0.02, 0.02, 5, STEEL_D, { spec: 0.86 });
  // 篮内杂物（帆布卷 + 弹药箱）
  t.cyl(-0.18, 0.3, -0.85, 0.16, 0.3, -0.85, 0.09, 0.09, 8, C('#6a6248'), { spec: 0.25 });
  t.box(0.28, 0.31, -0.85, 0.2, 0.16, 0.22, C('#4a5030'), { spec: 0.4 });
  // 指挥塔 / 舱盖
  t.cyl(-0.06, 0.57, -0.18, -0.06, 0.69, -0.18, 0.28, 0.26, 12, TCOL_D, { spec: 0.5 });
  for (let i = 0; i < 5; i++) { const a = i / 5 * TAU + 0.3; rbox(t, -0.06 + Math.cos(a) * 0.265, 0.64, -0.18 + Math.sin(a) * 0.265, 0.1, 0.05, 0.04, GLASS, { spec: 0.95, emit: 0.1, ry: -a + Math.PI / 2 }); }
  t.cyl(-0.06, 0.69, -0.18, -0.06, 0.73, -0.18, 0.21, 0.185, 12, STEEL, { spec: 0.62 });
  t.cyl(-0.06, 0.73, -0.18, -0.06, 0.76, -0.18, 0.1, 0.07, 8, STEEL_L, { spec: 0.85 });
  t.box(-0.27, 0.74, -0.18, 0.06, 0.05, 0.12, DARK, { spec: 0.6 }); // 铰链
  // 装填手舱盖
  t.cyl(0.3, 0.57, -0.14, 0.3, 0.61, -0.14, 0.19, 0.18, 10, TCOL_D, { spec: 0.5 });
  t.box(0.3, 0.62, -0.14, 0.06, 0.04, 0.3, STEEL, { spec: 0.62 });
  // 炮盾（防盾）
  t.box(0, 0.36, 0.56, 0.66, 0.4, 0.3, TCOL_D, { spec: 0.55 });
  t.box(0, 0.36, 0.68, 0.5, 0.3, 0.14, DARK, { spec: 0.45 });
  t.cyl(0, 0.36, 0.66, 0, 0.36, 0.78, 0.17, 0.15, 12, RUB, { spec: 0.22 }); // 防尘帆布套
  // 烟幕发射器 ×2 组（每侧 3 管，斜向前上）
  for (const sgn of [-1, 1]) for (let i = 0; i < 3; i++) { const bx = sgn * 0.5, bz = 0.22 - i * 0.14; t.cyl(bx, 0.44, bz, bx + sgn * 0.12, 0.58, bz + 0.06, 0.048, 0.048, 7, STEEL_D, { spec: 0.7 }); t.cyl(bx + sgn * 0.12, 0.58, bz + 0.06, bx + sgn * 0.128, 0.592, bz + 0.064, 0.038, 0.038, 7, C('#0c0c0e'), { spec: 0.4 }); }
  // 车长探照灯（带支架与镜面）
  t.box(0.42, 0.62, 0.1, 0.18, 0.16, 0.22, STEEL, { spec: 0.62 });
  t.cyl(0.42, 0.62, 0.2, 0.42, 0.62, 0.27, 0.085, 0.1, 10, DARK, { spec: 0.5 });
  t.cyl(0.42, 0.62, 0.27, 0.42, 0.62, 0.278, 0.088, 0.085, 10, C('#fff2c0'), { emit: 0.9 });
  t.cyl(0.42, 0.62, -0.02, 0.42, 0.62, 0.12, 0.02, 0.02, 5, STEEL_D, { spec: 0.8 });
  // 尾舱指示灯（红）+ 炮塔侧面白条
  t.box(0, 0.5, -0.5, 0.14, 0.05, 0.05, C('#ff3020'), { emit: 0.85 });
  for (const sgn of [-1, 1]) { rbox(t, sgn * 0.665, 0.4, 0.12, 0.03, 0.06, 0.36, WHITE, { spec: 0.35, ry: sgn * 0.38 }); rbox(t, sgn * 0.665, 0.4, 0.3, 0.03, 0.1, 0.08, WHITE, { spec: 0.35, ry: sgn * 0.38 }); }
  // 吊环
  for (const [hx, hz] of [[-0.36, -0.36], [0.36, -0.36]]) t.cyl(hx, 0.56, hz, hx, 0.63, hz, 0.03, 0.03, 5, STEEL_D, { spec: 0.86 });
  parts.turret = t;

  /* ================= 主炮（独立，带后坐） ================= */
  const g = new MB();
  g.cyl(0, 0, 0, 0, 0, 0.5, 0.15, 0.135, 12, GUN, { spec: 0.72 });
  g.cyl(0, 0, 0.5, 0, 0, 0.62, 0.17, 0.17, 12, STEEL_D, { spec: 0.78 }); // 锁环
  g.cyl(0, 0, 0.62, 0, 0, 1.2, 0.115, 0.1, 12, GUN, { spec: 0.74 });
  g.cyl(0, 0, 0.66, 0, 0, 0.86, 0.132, 0.132, 12, C('#4a505a'), { spec: 0.6 }); // 隔热套节
  g.cyl(0, 0, 1.0, 0, 0, 1.03, 0.128, 0.128, 12, STEEL_D, { spec: 0.8 });
  // 抽气装置（鼓包）
  g.cyl(0, 0, 1.2, 0, 0, 1.42, 0.165, 0.165, 12, C('#666c76'), { spec: 0.82 });
  g.cyl(0, 0, 1.19, 0, 0, 1.23, 0.175, 0.175, 12, STEEL_D, { spec: 0.84 });
  g.cyl(0, 0, 1.39, 0, 0, 1.43, 0.175, 0.175, 12, STEEL_D, { spec: 0.84 });
  g.cyl(0, 0, 1.42, 0, 0, 1.68, 0.1, 0.095, 12, GUN, { spec: 0.76 });
  // 炮口制退器（带侧向排气口）
  g.cyl(0, 0, 1.66, 0, 0, 1.72, 0.13, 0.14, 12, GUN, { spec: 0.78 });
  g.cyl(0, 0, 1.72, 0, 0, 1.9, 0.14, 0.14, 12, C('#454b55'), { spec: 0.82 });
  for (const sgn of [-1, 1]) for (const zz of [1.76, 1.83]) rbox(g, sgn * 0.13, 0, zz, 0.07, 0.11, 0.05, C('#0a0a0c'), { spec: 0.3 });
  g.cyl(0, 0, 1.9, 0, 0, 1.93, 0.1, 0.085, 12, C('#050506'), { spec: 0.25 });
  g.cyl(0, 0, 1.925, 0, 0, 1.936, 0.06, 0.055, 10, C('#000000'), { spec: 0.1 });
  parts.gun = g;

  /* ================= 副炮（炮塔侧小机枪） ================= */
  const m = new MB();
  m.box(0, -0.02, 0.05, 0.16, 0.14, 0.26, DARK, { spec: 0.5 });
  m.cyl(0, 0, 0, 0, 0, 0.34, 0.07, 0.062, 8, STEEL, { spec: 0.74 });
  for (let i = 0; i < 4; i++) m.cyl(0, 0, 0.34 + i * 0.07, 0, 0, 0.38 + i * 0.07, 0.075, 0.075, 8, STEEL_D, { spec: 0.8 }); // 散热套环
  m.cyl(0, 0, 0.62, 0, 0, 0.98, 0.05, 0.042, 8, GUN, { spec: 0.82 });
  m.cyl(0, 0, 0.98, 0, 0, 1.03, 0.058, 0.058, 8, STEEL_D, { spec: 0.85 });
  m.box(-0.11, -0.1, 0.08, 0.08, 0.16, 0.2, C('#4a5030'), { spec: 0.4 }); // 弹箱
  parts.mg = m;

  /* ================= 履带 ================= */
  const tr = new MB();
  for (const sgn of [-1, 1]) {
    // 履带外框（上下两条履带带 + 前后弧形包络）
    tr.box(sgn * 1.15, 0.52, -0.02, 0.42, 0.86, 4.0, TIRE, { spec: 0.18 });
    // 履带齿：上排 + 下排（交替纹理）
    for (let i = 0; i < 22; i++) {
      const z = -1.86 + i * 0.175;
      tr.box(sgn * 1.15, 0.975, z, 0.46, 0.055, 0.11, (i & 1) ? C('#3c3c44') : C('#2c2c32'), { spec: 0.35, top: C('#55555e') });
      tr.box(sgn * 1.15, 0.065, z, 0.46, 0.055, 0.11, (i & 1) ? C('#3c3c44') : C('#2c2c32'), { spec: 0.35 });
      tr.box(sgn * 1.38, 0.52, z, 0.035, 0.5, 0.06, C('#26262c'), { spec: 0.3 });
    }
    // 前后弧形履带包络（上下之间的齿）
    for (let i = 0; i < 5; i++) { const a = i / 4 * Math.PI * 0.5; tr.box(sgn * 1.15, 0.8 + Math.sin(a) * 0.17, 1.88 + Math.cos(a) * 0.1, 0.46, 0.06, 0.12, C('#303036'), { spec: 0.3, rx: -(a - 0.4) }); tr.box(sgn * 1.15, 0.22 - Math.sin(a) * 0.16, 1.88 + Math.cos(a) * 0.1, 0.46, 0.06, 0.12, C('#303036'), { spec: 0.3, rx: (a - 0.4) }); tr.box(sgn * 1.15, 0.8 + Math.sin(a) * 0.17, -1.92 - Math.cos(a) * 0.1, 0.46, 0.06, 0.12, C('#303036'), { spec: 0.3, rx: (a - 0.4) }); tr.box(sgn * 1.15, 0.22 - Math.sin(a) * 0.16, -1.92 - Math.cos(a) * 0.1, 0.46, 0.06, 0.12, C('#303036'), { spec: 0.3, rx: -(a - 0.4) }); }
    // 侧面负重轮（外盘 + 轮辐 + 轮毂）
    for (let i = 0; i < 5; i++) {
      const z = -1.45 + i * 0.72;
      tr.cyl(sgn * 1.37, 0.42, z, sgn * 1.47, 0.42, z, 0.30, 0.25, 14, C('#3c4048'), { spec: 0.55 });
      tr.cyl(sgn * 1.47, 0.42, z, sgn * 1.485, 0.42, z, 0.2, 0.17, 12, C('#2c3036'), { spec: 0.5 });
      for (let k = 0; k < 5; k++) { const a = k / 5 * TAU; rbox(tr, sgn * 1.49, 0.42 + Math.sin(a) * 0.12, z + Math.cos(a) * 0.12, 0.03, 0.07, 0.07, C('#4a4e56'), { spec: 0.6 }); }
      tr.cyl(sgn * 1.48, 0.42, z, sgn * 1.52, 0.42, z, 0.1, 0.075, 10, STEEL, { spec: 0.85 });
      tr.cyl(sgn * 1.52, 0.42, z, sgn * 1.535, 0.42, z, 0.05, 0.04, 8, STEEL_L, { spec: 0.9 });
    }
    // 主动轮 / 诱导轮（带齿）
    for (const wz of [1.72, -1.76]) {
      tr.cyl(sgn * 1.36, 0.78, wz, sgn * 1.46, 0.78, wz, 0.33, 0.26, 14, C('#343840'), { spec: 0.55 });
      tr.cyl(sgn * 1.46, 0.78, wz, sgn * 1.49, 0.78, wz, 0.12, 0.09, 10, STEEL, { spec: 0.85 });
      for (let k = 0; k < 8; k++) { const a = k / 8 * TAU; tr.box(sgn * 1.44, 0.78 + Math.sin(a) * 0.3, wz + Math.cos(a) * 0.3, 0.06, 0.08, 0.08, C('#2a2c32'), { spec: 0.5 }); }
    }
    // 托带轮
    for (const wz of [-0.9, 0.0, 0.9]) tr.cyl(sgn * 1.0, 0.86, wz, sgn * 1.36, 0.86, wz, 0.08, 0.08, 8, C('#343840'), { spec: 0.55 });
    // 履带侧护板
    tr.box(sgn * 1.375, 0.9, 0.0, 0.06, 0.2, 3.3, RED_D, { spec: 0.42 });
  }
  parts.track = tr;
  parts.meshes = {}; for (const k in parts) if (parts[k] && parts[k].build) parts.meshes[k] = parts[k].build();
  return parts.meshes;
}

/* ---------- 红狼（徒步形态：很小但要有辨识度） ---------- */
function makeRifle() {
  const g = new MB(), GUNM = C('#3a3f48'), WOOD = C('#6a4a2a');
  // 步枪：枪托（木）+ 机匣 + 枪管 + 弹匣 + 瞄具
  g.box(0, -0.02, -0.22, 0.045, 0.085, 0.3, WOOD, { spec: .2 });
  g.box(0, 0.0, 0.02, 0.05, 0.075, 0.34, GUNM, { spec: .65 });
  g.cyl(0, 0.012, 0.18, 0, 0.012, 0.78, 0.016, 0.014, 8, C('#2a2e36'), { spec: .75 });
  g.box(0, -0.075, 0.1, 0.035, 0.13, 0.06, C('#2a2e36'), { spec: .5 });
  g.cyl(0, 0.055, 0.0, 0, 0.055, 0.14, 0.02, 0.02, 8, C('#22262c'), { spec: .7 });
  g.box(0, 0.0, 0.3, 0.05, 0.05, 0.16, WOOD, { spec: .2 });
  return g.build();
}
function makeWolf() {
  // 徒步的红狼：优先使用 CC0 骨骼角色（People.LOOKS.wolf）+ 步枪；否则回退旧程序化人物
  const gun = ensureMesh('rifle', makeRifle);
  if (typeof People !== 'undefined' && People.ok()) return { body: null, parts: null, dims: null, gun, rig: null, people: true };
  if (typeof makePerson === 'function') {
    const rig = makePerson(PERSON_DEF.wolf);
    return { body: rig.body, parts: rig.parts, dims: rig.dims, gun, rig };
  }
  const h = new MB(); h.box(0, 1, 0, 0.4, 1.6, 0.3, C('#c8201a'), {}); return { body: h.build(), gun, parts: null };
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
  // 200L 标准油桶尺度：直径 ~0.62 m、高 ~0.95 m（对照 1.6 m 高的人物到腰腹）
  const h = new MB(), c = C('#8a2a22'), c2 = C('#5a1a16'), m = C('#c8c0b0'), R = 0.31, H = 0.95;
  h.cyl(0, 0, 0, 0, H, 0, R, R, 12, c, { colB: c2, spec: .55 });
  for (const y of [0.16, 0.44, 0.72]) h.cyl(0, y, 0, 0, y + 0.06, 0, R + 0.03, R + 0.03, 12, c2, { spec: .5 });
  h.cyl(0, H, 0, 0, H + 0.03, 0, R - 0.05, R - 0.05, 12, m, { spec: .7 });
  h.box(0, 0.56, R + 0.01, 0.26, 0.26, 0.03, C('#f0e0a0'), { spec: .1 });
  return h.build();
}
function makeCrate() {
  // 木箱：0.86 m 立方（约到人物腰胯）
  const h = new MB(), c = C('#9a7a4a'), c2 = C('#6a5230'), c3 = C('#3a2c1a'), S = 0.86, A = S / 2, B = A - 0.04, E = A - 0.028;
  h.box(0, A, 0, S, S, S, c, { spec: .1, top: C('#b08a56') });
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) h.box(sx * B, A, sz * B, 0.09, S + 0.05, 0.09, c2, {});
  for (const y of [0.03, S - 0.03]) { h.box(0, y, E, S + 0.03, 0.09, 0.06, c2, {}); h.box(0, y, -E, S + 0.03, 0.09, 0.06, c2, {}); h.box(E, y, 0, 0.06, 0.09, S + 0.03, c2, {}); h.box(-E, y, 0, 0.06, 0.09, S + 0.03, c2, {}); }
  h.box(0, A, E + 0.005, S * 0.7, 0.11, 0.03, c3, {}); h.box(0, A, -E - 0.005, S * 0.7, 0.11, 0.03, c3, {});
  return h.build();
}
function makeChest(open) {
  // 宝箱：0.82 × 0.55 × 总高 ~0.68 m（到人物膝盖上方）
  const h = new MB(), c = C('#3a5a8a'), c2 = C('#223a5e'), g = C('#e0b040');
  h.box(0, 0.25, 0, 0.82, 0.5, 0.55, c, { spec: .4, top: c2 });
  for (const sx of [-1, 1]) h.box(sx * 0.31, 0.25, 0, 0.09, 0.53, 0.58, g, { spec: .8 });
  h.box(0, 0.3, 0.285, 0.15, 0.17, 0.06, g, { spec: .9 });
  const lid = new MB(); lid.box(0, 0.15, 0, 0.85, 0.3, 0.59, c2, { spec: .4, top: c }); for (const sx of [-1, 1]) lid.box(sx * 0.31, 0.15, 0, 0.09, 0.33, 0.62, g, { spec: .8 });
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
  // 路牌：面板 1.7 × 0.62 m，牌面中心 1.62 m（略高于人物头顶），木桩通到 1.6 m
  const h = new MB(), c = C('#8a6a3e'), c2 = C('#5a4226');
  h.cyl(-0.55, 0, 0, -0.55, 1.6, 0, 0.075, 0.065, 6, c2, {}); h.cyl(0.55, 0, 0, 0.55, 1.6, 0, 0.075, 0.065, 6, c2, {});
  h.box(0, 1.66, 0, 1.7, 0.62, 0.1, c, { spec: .1 }); h.box(0, 1.66, 0.055, 1.36, 0.16, 0.03, C('#e8d8a8'), {}); h.box(0.18, 1.66, 0.055, 0.4, 0.16, 0.03, C('#c83020'), {});
  return h.build();
}

/* ---------- 仙人掌方向路牌：文字牌（贴图） ---------- */
function makeTexSign() { return mkCanvas(128, 128, (g, w, h) => { g.fillStyle = '#1e0c0a'; g.fillRect(0, 0, w, h); g.strokeStyle = '#ffd040'; g.lineWidth = 6; g.strokeRect(8, 8, w - 16, h - 16); g.fillStyle = '#ff5050'; g.font = 'bold 54px "PingFang SC","Microsoft YaHei",sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('危险', 64, 46); g.fillStyle = '#ffe8a0'; g.font = 'bold 30px "PingFang SC","Microsoft YaHei",sans-serif'; g.fillText('WANTED', 64, 96); }); }
