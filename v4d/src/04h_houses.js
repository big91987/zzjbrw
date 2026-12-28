/* =====================================================================
 *  04h 可进入的房屋：真实厚度的墙体（带门洞）、室内地板 / 内墙 / 天花 / 吊灯 / 家具
 *      覆盖 04_models.js 里的旧 makeHouse（后加载的函数声明覆盖先前的）
 *      局部坐标：x 向右，z 向正面（门在 +z 面），y 向上；1 单位 = 1 米（世界坐标也按 1:1 使用）
 *      尺度基准：主角身高 ≈1.6 m（头顶）；门洞 1.32×2.05 m；檐口 2.85~3.1 m（含石基）；窗台 1.0 m；室内净高 ≈2.7 m
 * ===================================================================== */
function makeHouse(o) {
  o = Object.assign({ w: 8, d: 6.5, h: 2.9, roof: 'gable', wall: '#b89a74', roofCol: '#8a3a2a', floors: 1, lit: true, door: true, doorX: 0, sideWins: 2, base: 0.36 }, o);
  const wall = C(o.wall), wallD = mul3(wall, 0.72), wallIn = mix3(wall, [0.86, 0.80, 0.70], 0.55), wallIn2 = mul3(wallIn, 0.82);
  const roofC = C(o.roofCol), roofD = mul3(roofC, 0.68), dark = C('#221a18'), wood = C('#5a3e28'), woodL = C('#7a5636'), woodD = C('#3e2a1c');
  const win = C('#2a3a52'), winL = C('#ffd890'), glow = C('#3a3028'), stone = C('#8a8278'), stoneD = C('#6a6258');
  const h = new MB();
  const W2 = o.w / 2, D2 = o.d / 2, T = 0.3, base = o.base, H = o.h, top = base + H;
  const doorHalf = o.door === false ? 0 : 0.66, doorH = Math.min(2.05, H - 0.55), dTop = base + doorH;   // 门洞 1.32 × 2.05 m
  /* ---------- 地基 + 室内地板 ---------- */
  h.box(0, base / 2 - 0.06, 0, o.w + 0.34, base + 0.1, o.d + 0.34, glow, { spec: .1, top: stoneD });                       // 石基（外露 ~0.35）
  h.box(0, (base - 0.04) / 2, D2 + 0.38, 1.7, base - 0.04, 0.42, stone, { spec: .08, top: stone });                          // 门前踏步（贴地基）
  const wk = o.key || '', woodFloor = /inn|bar|item|weapon|office|house|home/.test(wk) || !/tank|garage/.test(wk);
  const floorC = /tank|garage/.test(wk) ? C('#6e6a62') : (wk === 'bobu_bar' ? C('#5a3a28') : (/inn/.test(wk) ? C('#8a6038') : C('#94703f')));
  const floorD = mul3(floorC, 0.72);
  // 地板：木地板条纹（沿 z 向的板条明暗交替）
  { const y = base + 0.005, iw = o.w - T * 2, id = o.d - T * 2; let nb = Math.max(4, Math.round(iw / 0.24));
    for (let i = 0; i < nb; i++) { const x0 = -iw / 2 + i * iw / nb, x1 = x0 + iw / nb; const cc = i % 2 ? floorC : mix3(floorC, floorD, 0.45); h.face([x0, y, id / 2], [x1, y, id / 2], [x1, y, -id / 2], [x0, y, -id / 2], cc, .2, 0); }
    // 门内踏垫
    if (o.door !== false) h.box(o.doorX || 0, y + 0.012, D2 - T - 0.38, 0.86, 0.024, 0.5, C('#7a3a2a'), { spec: .05, top: C('#a04a34') });
  }

  /* ---------- 墙体：外皮 / 内皮 / 顶面（厚 T） ---------- */
  // 一段墙（沿局部轴）：中心 (cx, cz)，尺寸 (sx, sz)，y0..y1
  const wallBox = (cx, cz, sx, sz, y0, y1, colOut, topCol) => {
    h.box(cx, (y0 + y1) / 2, cz, sx, y1 - y0, sz, colOut, { spec: .05, top: topCol || wallD });
    // 内衬（稍微向内缩，覆盖在内侧面上，颜色更浅）
    h.box(cx, y0 + (y1 - y0) * 0.5 + 0.02, cz, sx - 0.04, y1 - y0 - 0.08, sz + 0.02, wallIn, { spec: .04 });
    // 墙裙（内侧下部木护板）
    h.box(cx, y0 + 0.45, cz, sx + (Math.abs(sx) > Math.abs(sz) ? -0.05 : 0.06), 0.9, sz + (Math.abs(sz) >= Math.abs(sx) ? -0.05 : 0.06), wood, { spec: .12 });
  };
  // 把墙体做成有内衬的“空腔”结构：外皮 box，内侧再贴一层浅色板
  const wallPanel = (cx, cz, sx, sz, y0, y1) => {
    h.box(cx, (y0 + y1) / 2, cz, sx, y1 - y0, sz, wall, { spec: .05, top: wallD });
    // 内侧粉刷层：沿朝室内一侧缩进 0.02
    const thin = 0.035;
    if (Math.abs(sx) > Math.abs(sz)) {          // 沿 x 走向（前/后墙）
      const szSign = cz > 0 ? -1 : 1;           // 朝室内
      h.box(cx, (y0 + y1) / 2, cz + szSign * (sz / 2 + 0.001 - thin / 2 + 0.001), sx - T * 2 + 0.04, y1 - y0 - 0.02, thin, wallIn, { spec: .04 });
      h.box(cx, y0 + 0.42, cz + szSign * (sz / 2 + 0.004), sx - T * 2 + 0.06, 0.84, 0.03, woodL, { spec: .14 });   // 墙裙（约 0.85 m 高）
      h.box(cx, y0 + 0.86, cz + szSign * (sz / 2 + 0.006), sx - T * 2 + 0.06, 0.06, 0.045, woodD, { spec: .14 });
    } else {                                     // 沿 z 走向（左/右墙）
      const sxSign = cx > 0 ? -1 : 1;
      h.box(cx + sxSign * (sx / 2 + 0.001 - thin / 2), (y0 + y1) / 2, cz, thin, y1 - y0 - 0.02, sz - T * 2 + 0.04, wallIn, { spec: .04 });
      h.box(cx + sxSign * (sx / 2 + 0.004), y0 + 0.42, cz, 0.03, 0.84, sz - T * 2 + 0.06, woodL, { spec: .14 });
      h.box(cx + sxSign * (sx / 2 + 0.006), y0 + 0.86, cz, 0.045, 0.06, sz - T * 2 + 0.06, woodD, { spec: .14 });
    }
  };
  // 后墙、左墙、右墙
  wallPanel(0, -(D2 - T / 2), o.w, T, base, top);
  wallPanel(-(W2 - T / 2), 0, T, o.d - T * 2, base, top);
  wallPanel(W2 - T / 2, 0, T, o.d - T * 2, base, top);
  // 前墙：门洞两侧 + 门楣
  const dx0 = o.doorX || 0;
  if (o.door !== false) {
    const segW = W2 - doorHalf;
    wallPanel(-(doorHalf + segW / 2), D2 - T / 2, segW, T, base, top);
    wallPanel(doorHalf + segW / 2, D2 - T / 2, segW, T, base, top);
    wallPanel(0, D2 - T / 2, doorHalf * 2, T, dTop, top);      // 门楣
    // 门框（木）
    h.box(-(doorHalf + 0.06), base + doorH / 2, D2 - T / 2, 0.12, doorH + 0.08, T + 0.08, woodL, { spec: .15 });
    h.box(doorHalf + 0.06, base + doorH / 2, D2 - T / 2, 0.12, doorH + 0.08, T + 0.08, woodL, { spec: .15 });
    h.box(0, dTop + 0.06, D2 - T / 2, doorHalf * 2 + 0.24, 0.12, T + 0.1, woodL, { spec: .15 });
    h.box(0, base + 0.03, D2 - T / 2, doorHalf * 2 + 0.08, 0.06, T + 0.06, woodD, { spec: .15 }); // 门槛
    // 门扇：向外敞开（绕左侧门框旋转 ~105°）
    const leafW = doorHalf * 2 - 0.04, leafC = C(o.doorCol || '#5a3a22'), leafD = mul3(leafC, 0.7);
    const f0 = h.nv;
    h.box(leafW / 2, doorH / 2, 0, leafW, doorH - 0.06, 0.08, leafC, { spec: .2, top: leafD });
    // 门板竖条 + 横档 + 门把
    for (let i = 0; i < 2; i++) h.box(leafW / 2, 0.42 + i * 0.75, 0.045, leafW - 0.14, 0.1, 0.03, leafD, { spec: .15 });
    h.box(leafW - 0.15, doorH * 0.48, 0.058, 0.07, 0.07, 0.06, C('#e8c050'), { spec: .9 });
    // 旋转并放到门框外侧左缘
    h.rotY(f0, -o.ryLeaf || -1.85, 0, 0, 0);
    h.move(f0, -(doorHalf + 0.02), base, D2 + 0.06);
  } else { wallPanel(0, D2 - T / 2, o.w, T, base, top); }

  /* ---------- 天花 + 屋顶 ---------- */
  // 室内天花（浅色木板），压在墙顶之下
  h.box(0, top - 0.06, 0, o.w - T * 2 + 0.06, 0.12, o.d - T * 2 + 0.06, woodL, { spec: .08, top: woodD, bot: woodD });
  // 天花横梁
  { const nb = Math.max(2, Math.round(o.d / 2.4)); for (let i = 0; i < nb; i++) { const z = -D2 + T + (i + 0.5) * (o.d - T * 2) / nb; h.box(0, top - 0.17, z, o.w - T * 2, 0.14, 0.14, woodD, { spec: .1 }); } }
  // 吊灯：木杆 + 灯罩 + 发光灯泡（晚上/室内照明）
  { const ly = top - 0.16; h.cyl(0, ly, 0, 0, ly - 0.34, 0, 0.02, 0.02, 6, dark, {}); h.cyl(0, ly - 0.34, 0, 0, ly - 0.46, 0, 0.07, 0.22, 10, C('#c88a3a'), { spec: .5, colB: C('#e8b250') }); h.sph(0, ly - 0.52, 0, 0.09, 0.1, 0.09, 8, 5, C('#fff0c0'), { emit: o.lit ? 1.0 : 0.15 }); }
  if (o.roof === 'gable') {
    const rh = o.roofH || 1.35, ow = W2 + 0.4, od = D2 + 0.4;
    h.face([-ow, top, od], [0, top + rh, od], [0, top + rh, -od], [-ow, top, -od], roofC, .15, 0);
    h.face([0, top + rh, od], [ow, top, od], [ow, top, -od], [0, top + rh, -od], roofD, .15, 0);
    // 前后山墙三角
    h.face([-W2, top, od - 0.3], [W2, top, od - 0.3], [0, top + rh - 0.15, od - 0.3], [0, top + rh - 0.15, od - 0.3], wall, .05, 0);
    h.face([W2, top, -od + 0.3], [-W2, top, -od + 0.3], [0, top + rh - 0.15, -od + 0.3], [0, top + rh - 0.15, -od + 0.3], wall, .05, 0);
    // 屋脊梁
    h.box(0, top + rh + 0.04, 0, 0.22, 0.2, o.d + 0.5, roofD, { spec: .15 });
    // 檐口压条（贴在屋面内缘，略高于墙顶）
    for (const sx of [-1, 1]) h.box(sx * (ow - 0.03), top + 0.02, 0, 0.1, 0.1, o.d + 0.86, roofD, {});
  } else if (o.roof === 'flat') {
    h.box(0, top + 0.18, 0, o.w + 0.5, 0.36, o.d + 0.5, wallD, { spec: .15, top: mul3(wall, 0.9) });
    for (const sx of [-1, 1]) h.box(sx * (W2 + 0.1), top + 0.6, 0, 0.3, 0.5, o.d + 0.5, wallD, { spec: .1 });
    for (const sz of [-1, 1]) h.box(0, top + 0.6, sz * (D2 + 0.1), o.w + 0.5, 0.5, 0.3, wallD, { spec: .1 });
    h.box(W2 - 1.0, top + 0.55, -D2 + 0.95, 0.9, 0.7, 0.8, C('#6a6a70'), { spec: .5 }); h.cyl(W2 - 1.0, top + 0.9, -D2 + 0.95, W2 - 1.0, top + 1.2, -D2 + 0.95, 0.44, 0.4, 8, C('#4a4a50'), {});
  } else if (o.roof === 'dome') {
    h.sph(0, top, 0, W2 * 0.95, o.roofH || 1.6, D2 * 0.95, 12, 6, roofC, { col2: roofD, spec: .3 });
    h.cyl(0, top + (o.roofH || 1.6) - 0.1, 0, 0, top + (o.roofH || 1.6) + 0.9, 0, 0.1, 0.04, 6, dark, {});
  }
  // 四角木柱（外侧装饰）
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) h.box(sx * (W2 - 0.09), base + H / 2, sz * (D2 - 0.09), 0.24, H + 0.03, 0.24, wood, { spec: .1 });

  /* ---------- 窗（外）：发光窗玻璃 + 窗框；内侧同位置有窗台 ---------- */
  // 窗尺寸 0.9 × 1.1 m，窗台距室内地板 1.0 m、窗顶距地板 2.1 m（略低于门楣，不会顶到檐口）
  const wins = o.wins !== undefined ? o.wins : Math.max(2, Math.floor(o.w / 2.6));
  const wy = base + 1.55;
  for (let i = 0; i < wins; i++) {
    const x = -W2 + (i + 0.5) * o.w / wins;
    if (Math.abs(x - dx0) < doorHalf + 0.8) continue;           // 给门让位
    for (const sz of [-1, 1]) {
      if (sz < 0 && o.noBack) continue;
      h.box(x, wy, sz * (D2 + 0.03), 0.9, 1.1, 0.08, win, { spec: .8, emit: o.lit ? 0.75 : 0 });
      h.box(x, wy, sz * (D2 + 0.07), 1.04, 0.09, 0.1, wood, { spec: .1, top: woodL }); h.box(x, wy + 0.59, sz * (D2 + 0.07), 1.12, 0.1, 0.12, wood, {}); h.box(x - 0.52, wy, sz * (D2 + 0.07), 0.1, 1.2, 0.1, wood, {}); h.box(x + 0.52, wy, sz * (D2 + 0.07), 0.1, 1.2, 0.1, wood, {});
      h.box(x, wy, sz * (D2 + 0.075), 0.06, 1.1, 0.09, wood, {}); h.box(x, wy, sz * (D2 + 0.075), 0.92, 0.06, 0.09, wood, {});
      h.box(x, wy - 0.62, sz * (D2 + 0.1), 1.16, 0.11, 0.24, woodL, { spec: .12 });   // 窗台
      if (sz < 0) h.box(x, wy, -(D2 - T - 0.02), 0.94, 1.1, 0.04, win, { spec: .8, emit: o.lit ? 0.45 : 0 });  // 内侧窗
    }
    if (o.sideWins) for (const sx of [-1, 1]) for (let k = 0; k < o.sideWins; k++) {
      const z = -D2 + T + (k + 0.5) * (o.d - T * 2) / o.sideWins;
      h.box(sx * (W2 + 0.03), wy, z, 0.08, 1.05, 0.85, win, { spec: .8, emit: o.lit ? 0.75 : 0 });
      h.box(sx * (W2 + 0.07), wy, z, 0.1, 1.18, 0.09, wood, {}); h.box(sx * (W2 + 0.07), wy, z, 0.1, 0.09, 1.04, wood, {});
      h.box(sx * (W2 - T - 0.02), wy, z, 0.04, 1.06, 0.88, win, { spec: .8, emit: o.lit ? 0.45 : 0 });        // 内侧窗
      h.box(sx * (W2 - T - 0.06), wy - 0.58, z, 0.26, 0.09, 1.04, woodL, { spec: .12 });
    }
  }
  /* ---------- 招牌 / 遮阳棚（门外，位于门楣与檐口之间） ---------- */
  if (o.sign) {
    const sgW = o.signW || 2.4, sgY = dTop + 0.6;
    h.box(dx0, sgY, D2 + 0.25, sgW, 0.46, 0.09, C(o.signCol || '#e8d8a0'), { spec: .2, emit: o.signGlow !== undefined ? o.signGlow : 0.25 });
    h.box(dx0, sgY + 0.25, D2 + 0.27, sgW + 0.14, 0.07, 0.12, wood, {});
    h.box(dx0, sgY - 0.25, D2 + 0.27, sgW + 0.14, 0.07, 0.12, wood, {});
    // 遮阳棚：装在门楣上方（下沿高于 2.05 m 门洞，不挡进门），向门外斜下伸出
    { const f0 = h.nv; h.box(dx0, dTop + 0.26, D2 + 0.56, sgW + 0.24, 0.06, 0.82, C(o.awning || '#a83020'), { spec: .08 }); h.rotX(f0, -0.42, dx0, dTop + 0.26, D2 + 0.24); }
    for (const sx of [-1, 1]) { const f0 = h.nv; h.box(dx0 + sx * (sgW / 2 + 0.08), dTop + 0.12, D2 + 0.5, 0.055, 0.055, 0.76, woodD, {}); h.rotX(f0, -0.42, dx0 + sx * (sgW / 2 + 0.08), dTop + 0.12, D2 + 0.24); }
  }

  /* ---------- 室内家具 ---------- */
  const furFrom = h.nv;                                        // 家具起点：收边时只夹家具顶点，不动墙体/屋顶
  const IX = o.w / 2 - T - 0.06, IZ = o.d / 2 - T - 0.06;      // 室内半宽 / 半深（可用范围）
  const fy = base + 0.02;
  const crateC = C('#9a7a4a'), crateD = C('#6a5230'), metal = C('#6a7078'), metalD = C('#444a52'), cloth = C('#d8c8a8'), red = C('#a83028'), green = C('#4a6a3a'), blue = C('#3a5a8a');
  // 柜台（朝向门的 L 形 / 长条）：在室内后半部
  const counter = (cx, cz, w, d, col, topCol) => {
    h.box(cx, fy + 0.46, cz, w, 0.92, d, col || woodL, { spec: .12, top: topCol || woodD });
    h.box(cx, fy + 0.95, cz, w + 0.12, 0.07, d + 0.12, topCol || C('#c8a06a'), { spec: .2 });
    for (let i = 0; i < Math.floor(w / 0.8); i++) h.box(cx - w / 2 + 0.4 + i * 0.8, fy + 0.46, cz + d / 2 + 0.012, 0.05, 0.82, 0.03, mul3(col || woodL, 0.65), {});
  };
  // 小物件：瓶 / 罐 / 箱 / 书
  const bottles = (cx, cy, cz, n) => { for (let i = 0; i < n; i++) { const cc = rpick([green, C('#2a6a5a'), C('#8a5a2a'), C('#b8a040'), blue, C('#7a3a3a')]); h.cyl(cx - n * 0.09 + i * 0.18, cy, cz, cx - n * 0.09 + i * 0.18, cy + 0.26, cz, 0.045, 0.03, 7, cc, { spec: .6 }); } };
  const shelf = (cx, cz, w, alongX, col) => {
    const s = alongX ? [w, 0.05, 0.42] : [0.42, 0.05, w];
    for (let lv = 0; lv < 3; lv++) {
      const yy = fy + 0.55 + lv * 0.55;
      h.box(cx, yy, cz, s[0], s[1], s[2], col || woodD, { spec: .15 });
      const n = Math.max(2, Math.floor(w / 0.42));
      for (let i = 0; i < n; i++) { const off = -w / 2 + (i + 0.5) * w / n; const cc = rpick([crateC, red, green, blue, C('#c8b070'), C('#8a8a90'), C('#6a4a3a')]); const hh = 0.16 + (i * 37 % 5) * 0.035; if (alongX) h.box(cx + off, yy + 0.03 + hh / 2, cz, 0.24, hh, 0.24, cc, { spec: .2 }); else h.box(cx, yy + 0.03 + hh / 2, cz + off, 0.24, hh, 0.26, cc, { spec: .2 }); }
    }
    // 立柱
    for (const sgn of [-1, 1]) { if (alongX) h.box(cx + sgn * w / 2, fy + 1.1, cz, 0.07, 2.2, 0.44, wood, {}); else h.box(cx, fy + 1.1, cz + sgn * w / 2, 0.44, 2.2, 0.07, wood, {}); }
  };
  const bed = (cx, cz, alongZ) => {
    const sx = alongZ ? 0.95 : 2.0, sz = alongZ ? 2.0 : 0.95;
    h.box(cx, fy + 0.28, cz, sx, 0.32, sz, woodD, { spec: .1 });                        // 床架
    h.box(cx, fy + 0.52, cz, sx - 0.1, 0.2, sz - 0.1, cloth, { spec: .02, top: C('#f0e8d8') });   // 床垫
    const px = alongZ ? cx : cx - sx / 2 + 0.28, pz = alongZ ? cz - sz / 2 + 0.28 : cz;
    h.box(px, fy + 0.66, pz, alongZ ? 0.6 : 0.36, 0.12, alongZ ? 0.36 : 0.6, C('#f8f4ea'), { spec: .02 });  // 枕头
    const bx = alongZ ? cx : cx + 0.2, bz = alongZ ? cz + 0.2 : cz;
    h.box(bx, fy + 0.635, bz, alongZ ? sx - 0.14 : sz ? sx - 0.9 : 1, 0.06, alongZ ? sz - 0.9 : sz - 0.14, rpick([red, blue, green, C('#7a5a8a')]), { spec: .02 });   // 被子
    if (alongZ) h.box(cx, fy + 0.72, cz - sz / 2 + 0.05, sx, 0.7, 0.07, wood, {}); else h.box(cx - sx / 2 + 0.05, fy + 0.72, cz, 0.07, 0.7, sz, wood, {});
  };
  const table = (cx, cz, s) => {
    s = s || 0.95; h.box(cx, fy + 0.74, cz, s, 0.07, s, woodL, { spec: .18, top: C('#b08852') });
    for (const ax of [-1, 1]) for (const az of [-1, 1]) h.box(cx + ax * (s / 2 - 0.07), fy + 0.36, cz + az * (s / 2 - 0.07), 0.08, 0.72, 0.08, woodD, {});
  };
  const stool = (cx, cz) => { h.cyl(cx, fy + 0.46, cz, cx, fy + 0.5, cz, 0.19, 0.19, 9, woodL, { spec: .15 }); h.cyl(cx, fy + 0.46, cz, cx, fy, cz, 0.05, 0.07, 6, woodD, {}); };
  const barrel = (cx, cz, s) => { s = s || 1; h.cyl(cx, fy, cz, cx, fy + 0.92 * s, cz, 0.3 * s, 0.3 * s, 10, rpick([C('#4a6a4a'), C('#7a3a2a'), C('#5a6068')]), { spec: .35 }); h.cyl(cx, fy + 0.25 * s, cz, cx, fy + 0.31 * s, cz, 0.32 * s, 0.32 * s, 10, metalD, { spec: .4 }); h.cyl(cx, fy + 0.62 * s, cz, cx, fy + 0.68 * s, cz, 0.32 * s, 0.32 * s, 10, metalD, { spec: .4 }); };
  const crateS = (cx, cz, s, yy) => { s = s || 0.8; h.box(cx, (yy === undefined ? fy : yy) + s / 2, cz, s, s, s, crateC, { spec: .1, top: mul3(crateC, 1.1) }); for (const ax of [-1, 1]) for (const az of [-1, 1]) h.box(cx + ax * s * 0.47, (yy === undefined ? fy : yy) + s / 2, cz + az * s * 0.47, s * 0.1, s * 1.04, s * 0.1, crateD, {}); };
  const bench = (cx, cz, w, alongX) => { const sx = alongX ? w : 0.42, sz = alongX ? 0.42 : w; h.box(cx, fy + 0.44, cz, sx, 0.07, sz, woodL, { spec: .16 }); for (const sgn of [-1, 1]) { if (alongX) h.box(cx + sgn * (w / 2 - 0.08), fy + 0.21, cz, 0.09, 0.42, sz - 0.04, woodD, {}); else h.box(cx, fy + 0.21, cz + sgn * (w / 2 - 0.08), sx - 0.04, 0.42, 0.09, woodD, {}); } };
  const tire = (cx, cy, cz, s) => { h.cyl(cx, cy, cz, cx, cy + 0.26 * s, cz, 0.42 * s, 0.42 * s, 14, C('#1c1c20'), { spec: .2 }); h.cyl(cx, cy - 0.01, cz, cx, cy + 0.27 * s, cz, 0.2 * s, 0.2 * s, 10, C('#3a3e48'), { spec: .5 }); };

  if (wk === 'lado_inn' || wk === 'bobu_inn') {
    // 旅馆：两张床 + 柜台 + 小桌
    bed(-IX + 0.95, -IZ + 1.15, false); bed(-IX + 0.95, -IZ + 2.55, false); bed(IX - 0.95, -IZ + 1.15, false);
    counter(IX - 1.0, IZ - 2.6, 2.0, 0.75, woodL, C('#c8a06a')); bottles(IX - 1.2, fy + 0.99, IZ - 2.6, 2);
    table(-IX + 1.4, IZ - 2.4, 0.9); stool(-IX + 2.1, IZ - 2.4); stool(-IX + 1.4, IZ - 1.75);
    h.cyl(-IX + 1.4, fy + 0.78, IZ - 2.4, -IX + 1.4, fy + 1.02, IZ - 2.4, 0.07, 0.11, 8, C('#e8c060'), { emit: o.lit ? 0.9 : 0.1 });
  } else if (wk === 'lado_item' || wk === 'bobu_item') {
    // 杂货 / 道具店：三排货架 + 柜台
    shelf(-IX + 2.2, -IZ + 0.32, 2.8, true); shelf(IX - 2.2, -IZ + 0.32, 2.8, true); shelf(-IX + 0.3, 0.4, 2.4, false);
    counter(0.9, IZ - 2.4, 2.4, 0.78); bottles(0.5, fy + 0.99, IZ - 2.4, 3); crateS(IX - 0.6, IZ - 1.0, 0.7); crateS(IX - 0.7, IZ - 1.75, 0.55); crateS(IX - 0.6, IZ - 1.0, 0.55, fy + 0.7);
  } else if (wk === 'lado_office') {
    // 猎人办事处：办公桌 + 公告板 + 长椅
    counter(-IX + 1.5, IZ - 2.3, 2.2, 0.8, woodL); h.box(-IX + 1.1, fy + 1.02, IZ - 2.3, 0.3, 0.05, 0.22, C('#f0e8d0'), { spec: .05 }); h.box(-IX + 1.6, fy + 1.02, IZ - 2.25, 0.44, 0.04, 0.32, C('#e8e0c0'), { spec: .05 });
    shelf(IX - 2.0, -IZ + 0.3, 2.6, true); bench(-IX + 2.2, 0.3, 1.8, false); crateS(IX - 0.7, IZ - 1.1, 0.75);
    // 后墙公告板
    h.box(0.6, fy + 1.95, -IZ + 0.1, 2.2, 1.05, 0.07, C('#6a4a2a'), { spec: .15 });
    for (let i = 0; i < 4; i++) h.box(-0.15 + i * 0.5, fy + 1.92 + (i % 2) * 0.12, -IZ + 0.145, 0.32, 0.42, 0.02, i === 1 ? C('#f0d890') : C('#ece6d6'), { spec: .05 });
  } else if (wk === 'lado_weapon') {
    // 武器店：后墙枪架 + 柜台 + 木箱
    for (let lv = 0; lv < 2; lv++) { const yy = fy + 1.25 + lv * 0.55; h.box(-0.4, yy - 0.1, -IZ + 0.14, 3.4, 0.07, 0.28, woodD, { spec: .15 }); for (let i = 0; i < 4; i++) { const gx = -1.7 + i * 0.9; h.box(gx, yy + 0.05, -IZ + 0.16, 0.72, 0.11, 0.07, C('#34383e'), { spec: .6 }); h.box(gx - 0.2, yy + 0.03, -IZ + 0.16, 0.2, 0.16, 0.09, C('#6a4a2a'), {}); h.box(gx + 0.05, yy + 0.12, -IZ + 0.16, 0.08, 0.1, 0.05, C('#22262c'), { spec: .6 }); } }
    counter(-IX + 2.3, IZ - 2.6, 2.2, 0.78); crateS(IX - 0.75, -IZ + 1.0, 0.85); crateS(IX - 0.7, -IZ + 1.9, 0.65); crateS(IX - 0.75, -IZ + 1.0, 0.6, fy + 0.85);
    h.box(IX - 0.75, fy + 0.9, -IZ + 1.45, 0.7, 0.5, 0.6, C('#7a5a3a'), { spec: .1 });
  } else if (wk === 'lado_tank' || wk === 'bobu_tank') {
    // 战车装备店：铁地板 + 工作台 + 轮胎堆 + 油桶 + 备件架
    h.box(-IX + 2.0, fy + 0.25, -IZ + 1.5, 2.2, 0.5, 1.0, metalD, { spec: .45, top: metal });
    for (let i = 0; i < 3; i++) h.box(-IX + 2.0, fy + 0.06 - i * 0.0, -IZ + 1.1 + i * 0.4, 2.1, 0.05, 0.08, C('#2c3038'), { spec: .4 });
    shelf(IX - 1.8, -IZ + 0.3, 2.6, true, metalD);
    tire(IX - 0.65, fy, -IZ + 1.4, 1); tire(IX - 0.65, fy + 0.27, -IZ + 1.4, 1); tire(IX - 0.65, fy, -IZ + 2.45, 0.9);
    barrel(-IX + 0.55, IZ - 1.05, 1); barrel(-IX + 1.2, IZ - 0.95, 0.9);
    counter(IX - 1.7, IZ - 2.5, 1.8, 0.75, metalD, metal);
  } else if (wk === 'lado_garage' || wk === 'bobu_garage') {
    // 修理店：工具台 + 三个油桶 + 轮胎 + 吊链
    counter(-IX + 1.9, -IZ + 0.9, 2.4, 0.85, metalD, metal);
    for (let i = 0; i < 3; i++) h.box(-IX + 1.0 + i * 0.7, fy + 1.0, -IZ + 0.86, 0.08, 0.3, 0.06, i ? metal : red, { spec: .5 });
    barrel(IX - 0.6, -IZ + 0.95, 1); barrel(IX - 1.25, -IZ + 0.85, 0.95); barrel(IX - 0.62, -IZ + 1.75, 0.95);
    tire(IX - 0.65, fy, IZ - 1.1, 1.05); tire(IX - 0.65, fy + 0.28, IZ - 1.1, 1.05);
    crateS(-IX + 0.7, IZ - 1.05, 0.75);
    { const f0 = h.nv; h.box(IX - 1.6, fy + 2.1, 0.6, 0.07, 0.7, 0.07, metalD, { spec: .5 }); h.cyl(IX - 1.6, fy + 1.72, 0.6, IX - 1.6, fy + 1.45, 0.6, 0.1, 0.06, 6, red, { spec: .5 }); h.rotZ(f0, 0.18, IX - 1.6, fy + 2.1, 0.6); }
  } else if (wk === 'bobu_bar') {
    // 酒吧：吧台 + 后墙酒架 + 圆桌 + 酒桶
    counter(-IX + 1.8, -IZ + 1.25, 3.2, 0.75, woodD, C('#b8844a'));
    for (const zz of [-IX + 3.0, -IX + 2.1, -IX + 1.15]) { stool(zz, -IZ + 1.92); }
    shelf(-IX + 1.8, -IZ + 0.25, 3.0, true, woodD); bottles(-IX + 1.8, fy + 1.68, -IZ + 0.25, 5);
    barrel(-IX + 0.5, IZ - 1.2, 1.0); barrel(IX - 0.5, -IZ + 0.8, 0.95);
    for (const [tx, tz] of [[1.3, 1.3], [IX - 1.2, -1.2], [1.0, -2.0]]) { h.cyl(tx, fy + 0.76, tz, tx, fy + 0.81, tz, 0.52, 0.52, 12, woodL, { spec: .18, colB: C('#b08852') }); h.cyl(tx, fy, tz, tx, fy + 0.76, tz, 0.07, 0.07, 6, woodD, {}); h.cyl(tx, fy + 0.03, tz, tx, fy + 0.07, tz, 0.3, 0.26, 9, woodD, {}); }
    bottles(1.2, fy + 0.82, 1.3, 3);
  } else {
    // 通用 / 营房：床 + 桌 + 箱
    bed(-IX + 0.95, -IZ + 1.1, false); bed(-IX + 0.95, -IZ + 2.35, false); table(IX - 1.5, -IZ + 1.5, 0.9); stool(IX - 2.2, -IZ + 1.5); crateS(IX - 0.65, IZ - 1.0, 0.78); barrel(-IX + 0.55, IZ - 1.0, 0.9);
  }
  // 家具统一收进室内净空：任何伸出内墙面的顶点都夹回墙内（不同户型 / 家具组合都不会穿墙）
  { const fx0 = -(W2 - T) + 0.03, fx1 = (W2 - T) - 0.03, fz0 = -(D2 - T) + 0.03, fz1 = (D2 - T) - 0.03, P = h.p;
    for (let v = furFrom; v < h.nv; v++) { const o3 = v * 3; if (P[o3] < fx0) P[o3] = fx0; else if (P[o3] > fx1) P[o3] = fx1; if (P[o3 + 2] < fz0) P[o3 + 2] = fz0; else if (P[o3 + 2] > fz1) P[o3 + 2] = fz1; } }
  if (/inn/.test(wk)) {
    // 旅馆后墙：挂钟 + 登记牌
    h.cyl(-0.9, fy + 2.05, -IZ + 0.18, -0.9, fy + 2.05, -IZ + 0.24, 0.24, 0.24, 16, woodD, { spec: .2 });
    h.cyl(-0.9, fy + 2.05, -IZ + 0.24, -0.9, fy + 2.05, -IZ + 0.26, 0.2, 0.2, 16, C('#f0e8d0'), { spec: .05 });
    h.box(-0.9, fy + 2.1, -IZ + 0.27, 0.025, 0.14, 0.02, C('#2a2018'), {}); h.box(-0.84, fy + 2.05, -IZ + 0.27, 0.1, 0.025, 0.02, C('#2a2018'), {});
    h.box(0.35, fy + 1.95, -IZ + 0.2, 0.66, 0.84, 0.05, C('#3a2a1c'), { spec: .15 });
    for (let i = 0; i < 4; i++) h.box(0.35, fy + 2.22 - i * 0.17, -IZ + 0.23, 0.5, 0.04, 0.02, C('#d8c8a0'), {});
    h.box(0.35, fy + 1.62, -IZ + 0.235, 0.3, 0.08, 0.02, C('#c8a050'), { spec: .3 });
  }
  const out = h.build(); out.house = true; out.inner = { w: o.w - T * 2, d: o.d - T * 2, h: H - 0.13 };
  return out;
}
