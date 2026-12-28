/* =====================================================================
 *  04n 末世道具模型：报废车辆 / 战车残骸 / 高压线杆 / 广告牌 / 路障拒马 /
 *      废料堆 / 帐篷 / 焚烧桶 / 水塔 / 断壁残垣。纯程序化、确定性。
 * ===================================================================== */

/* 车轮：轴向沿 x 的圆柱（r 半径，w 宽） */
function _wheel(m, x, y, z, r, w, flat) {
  const T = C('#16161a'), T2 = C('#2a2a30'), H = C('#5a5e66');
  if (flat) {
    m.cyl(x - w / 2, y, z, x + w / 2, y, z, r, r, 12, T, { spec: 0.18 });
    m.cyl(x - w / 2 - 0.005, y, z, x + w / 2 + 0.005, y, z, r * 0.55, r * 0.55, 10, T2, { spec: 0.25 });
    m.cyl(x - w / 2 - 0.01, y, z, x + w / 2 + 0.01, y, z, r * 0.22, r * 0.22, 8, H, { spec: 0.6 });
  } else {
    // 只有轮辋和碎片残胎
    m.cyl(x - w * 0.3, y, z, x + w * 0.3, y, z, r * 0.62, r * 0.62, 10, T2, { spec: 0.3 });
    m.cyl(x - w * 0.31, y, z, x + w * 0.31, y, z, r * 0.3, r * 0.3, 8, H, { spec: 0.62 });
  }
}

/* ---------- 报废车辆 / 卡车 / 侧翻车 / 大巴残骸 ---------- */
function makeWreckCar(v) {
  v = v | 0; const rng = mulberry(733 + v * 41); const m = new MB();
  const PAINT = [C('#7d8a6e'), C('#8e7d5c'), C('#5e6f80'), C('#93705a'), C('#6d7a5a')][v % 5];
  const RUST = C('#6e4a34'), RUST2 = C('#52382a'), DARK = C('#26262a'), GLASS = C('#1c262e'), STEEL = C('#55585e'), CHROME = C('#8a8e94');
  const pcol = (k) => mix3(mul3(PAINT, k), RUST, rng() < 0.35 ? 0.75 : 0.15 + rng() * 0.3);
  if (v === 3) {
    // 大巴 / 房车残骸
    const P = mul3(C('#8a8a78'), 0.9), L = 6.6, Wd = 2.3, H = 2.5;
    m.box(0, 0.55, 0, Wd, 0.5, L, DARK, { spec: 0.2 });
    m.box(0, 1.15, 0, Wd, 0.75, L, pcol(0.9), { spec: 0.3, top: pcol(1.12) });
    m.box(0, 1.95, 0, Wd - 0.06, 0.85, L - 0.08, pcol(0.82), { spec: 0.28, top: pcol(1.05) });
    m.box(0, 2.42, 0, Wd - 0.2, 0.1, L - 0.3, pcol(1.1), { spec: 0.2 });
    // 窗带（部分破裂 / 黑暗）
    for (const sx of [-1, 1]) for (let i = 0; i < 6; i++) { const z = -L / 2 + 0.75 + i * 1.02; const broke = rng() < 0.4; m.box(sx * (Wd / 2 - 0.02), 1.95, z, 0.04, 0.62, 0.78, broke ? C('#0a0b0d') : GLASS, { spec: broke ? 0.1 : 0.85 }); m.box(sx * (Wd / 2 - 0.01), 1.95, z - 0.47, 0.05, 0.7, 0.08, RUST2, { spec: 0.3 }); }
    // 前挡风 + 车头
    m.box(0, 1.95, L / 2 - 0.02, Wd - 0.3, 0.72, 0.06, GLASS, { spec: 0.85 }); m.box(0, 0.95, L / 2 + 0.03, Wd - 0.2, 0.5, 0.1, DARK, { spec: 0.4 });
    for (const sx of [-1, 1]) m.box(sx * 0.78, 1.05, L / 2 + 0.06, 0.3, 0.22, 0.05, C('#b8b090'), { spec: 0.6 });
    m.box(0, 0.6, L / 2 + 0.14, Wd, 0.18, 0.14, STEEL, { spec: 0.5 });
    // 车顶行李架 + 破洞
    for (const sx of [-1, 1]) m.cyl(sx * 0.85, 2.6, -2.8, sx * 0.85, 2.6, 1.6, 0.03, 0.03, 5, RUST2, { spec: 0.3 });
    for (let i = 0; i < 5; i++) m.cyl(-0.85, 2.6, -2.8 + i * 1.1, 0.85, 2.6, -2.8 + i * 1.1, 0.028, 0.028, 5, RUST, { spec: 0.3 });
    for (const sx of [-1, 1]) for (const wz of [2.0, -1.6, -2.4]) _wheel(m, sx * 0.98, 0.46, wz, 0.46, 0.3, !(sx < 0 && wz === -1.6));
    // 脱落的引擎盖 / 车门
    const f0 = m.nv; m.box(1.9, 0.06, 2.2, 1.1, 0.06, 1.9, pcol(0.8), { spec: 0.3 }); m.rotZ(f0, 0.22, 1.9, 0.06, 2.2); m.rotY(f0, 0.5, 1.9, 0.06, 2.2);
    return m.build();
  }
  if (v === 2) {
    // 侧翻的轿车（底朝天斜靠）
    const f0 = m.nv;
    m.box(0, 0.62, 0, 1.72, 0.62, 4.1, pcol(0.9), { spec: 0.38, top: pcol(1.08) });
    m.box(0, 1.08, -0.15, 1.56, 0.5, 2.05, pcol(0.82), { spec: 0.36, top: pcol(1.02) });
    // 倾斜的引擎盖与后备箱
    m.face([-0.86, 0.93, 0.95], [0.86, 0.93, 0.95], [0.84, 0.93, 2.05], [-0.84, 0.93, 2.05], pcol(0.95), 0.4, 0);
    m.box(0, 0.52, 2.0, 1.74, 0.3, 0.16, CHROME, { spec: 0.7 });
    m.box(0, 0.52, -2.0, 1.74, 0.3, 0.16, CHROME, { spec: 0.7 });
    // 车窗
    for (const sx of [-1, 1]) { m.box(sx * 0.79, 1.1, 0.25, 0.03, 0.36, 0.72, C('#0b0d10'), { spec: 0.2 }); m.box(sx * 0.79, 1.1, -0.62, 0.03, 0.36, 0.72, rng() < 0.5 ? GLASS : C('#0b0d10'), { spec: 0.7 }); }
    m.box(0, 1.1, 0.9, 1.3, 0.36, 0.03, GLASS, { spec: 0.85 }); m.box(0, 1.1, -1.2, 1.3, 0.36, 0.03, C('#0b0d10'), { spec: 0.2 });
    // 一扇打开的门
    const d0 = m.nv; m.box(-0.9, 0.85, 0.55, 0.06, 0.6, 1.05, pcol(0.86), { spec: 0.36 }); m.rotY(d0, -0.7, -0.9, 0.85, 0.05);
    for (const sx of [-1, 1]) for (const wz of [1.3, -1.3]) _wheel(m, sx * 0.86, 0.36, wz, 0.36, 0.24, rng() < 0.55);
    m.cyl(-0.86, 0.36, 0.2, -0.86, 0.36, -0.2, 0.32, 0.32, 10, C('#3c3c42'), { spec: 0.5 }); // 掉落的备胎
    // 翻滚侧倾：绕 z 轴和 x 轴（用顶点后处理）
    const RZ = 1.15, RX = 0.16, cy = 0.5, sx0 = Math.sin(RZ), cx0 = Math.cos(RX), sx1 = Math.sin(RX);
    for (let i = f0; i < m.nv; i++) {
      let x = m.p[i * 3], y = m.p[i * 3 + 1] - cy, z = m.p[i * 3 + 2];
      // R = Rx(RX) * Rz(RZ)
      let x1 = x * Math.cos(RZ) - y * Math.sin(RZ), y1 = x * Math.sin(RZ) + y * Math.cos(RZ), z1 = z;
      let y2 = y1 * cx0 - z1 * sx1, z2 = y1 * sx1 + z1 * cx0;
      m.p[i * 3] = x1; m.p[i * 3 + 1] = y2 + cy + 0.36; m.p[i * 3 + 2] = z2;
      let nx = m.n[i * 3], ny = m.n[i * 3 + 1], nz = m.n[i * 3 + 2];
      let nx1 = nx * Math.cos(RZ) - ny * Math.sin(RZ), ny1 = nx * Math.sin(RZ) + ny * Math.cos(RZ);
      let ny2 = ny1 * cx0 - nz * sx1, nz2 = ny1 * sx1 + nz * cx0;
      m.n[i * 3] = nx1; m.n[i * 3 + 1] = ny2; m.n[i * 3 + 2] = nz2;
    }
    void sx0;
    return m.build();
  }
  // v0: 皮卡 / 旅行车（倾斜半埋）；v1: 轿车半埋车头向下
  const truck = v === 1;
  const L = truck ? 4.9 : 4.3, Wd = truck ? 1.86 : 1.76, bh = truck ? 0.72 : 0.6;
  m.box(0, 0.42, 0, Wd - 0.16, 0.3, L - 0.2, DARK, { spec: 0.2 });
  m.box(0, 0.42 + bh / 2 + 0.1, 0, Wd, bh, L, pcol(0.9), { spec: 0.4, top: pcol(1.1) });
  if (truck) {
    // 驾驶室 + 货斗
    m.box(0, 0.52 + bh + 0.42, 0.55, Wd - 0.08, 0.84, 1.75, pcol(0.84), { spec: 0.4, top: pcol(1.04) });
    m.box(0, 0.52 + bh + 0.42, 1.44, Wd - 0.28, 0.56, 0.05, GLASS, { spec: 0.85 });
    for (const sx of [-1, 1]) m.box(sx * (Wd / 2 - 0.05), 0.52 + bh + 0.42, 0.6, 0.04, 0.5, 0.9, rng() < 0.5 ? GLASS : C('#0b0d10'), { spec: 0.7 });
    // 货斗栏板 + 货物
    for (const sx of [-1, 1]) m.box(sx * (Wd / 2 - 0.06), 0.52 + bh + 0.2, -1.25, 0.07, 0.42, 2.3, pcol(0.82), { spec: 0.35 });
    m.box(0, 0.52 + bh + 0.2, -2.38, Wd, 0.42, 0.07, pcol(0.78), { spec: 0.35 });
    m.box(0.2, 0.52 + bh + 0.16, -1.3, 0.9, 0.34, 0.8, RUST, { spec: 0.2 }); m.box(-0.35, 0.52 + bh + 0.28, -1.8, 0.5, 0.5, 0.5, C('#6e6246'), { spec: 0.15 });
    m.cyl(-0.62, 0.52 + bh + 0.02, -0.3, -0.62, 0.52 + bh + 0.62, -0.55, 0.045, 0.045, 6, RUST2, { spec: 0.4 });
  } else {
    m.box(0, 0.52 + bh + 0.38, -0.2, Wd - 0.14, 0.62, 2.1, pcol(0.84), { spec: 0.4, top: pcol(1.04) });
    m.face([-Wd / 2 + 0.05, 0.52 + bh, 0.85], [0.0, 0.52 + bh, 0.9], [0.0, 0.52 + bh + 0.66, -0.1], [-Wd / 2 + 0.09, 0.52 + bh, -0.1], pcol(0.88), 0.4, 0);
    m.face([0.0, 0.52 + bh, 0.9], [Wd / 2 - 0.05, 0.52 + bh, 0.85], [Wd / 2 - 0.09, 0.52 + bh, -0.1], [0.0, 0.52 + bh + 0.66, -0.1], pcol(0.88), 0.4, 0);
    for (const sx of [-1, 1]) m.box(sx * (Wd / 2 - 0.08), 0.52 + bh + 0.4, -0.35, 0.04, 0.42, 1.5, rng() < 0.5 ? GLASS : C('#0b0d10'), { spec: 0.75 });
    m.box(0, 0.52 + bh + 0.4, 0.86, Wd - 0.3, 0.44, 0.04, GLASS, { spec: 0.85 }); m.box(0, 0.52 + bh + 0.4, -1.27, Wd - 0.3, 0.44, 0.04, C('#0b0d10'), { spec: 0.15 });
  }
  // 保险杠 / 车灯 / 格栅
  m.box(0, 0.46, L / 2 + 0.05, Wd + 0.04, 0.16, 0.14, CHROME, { spec: 0.72 }); m.box(0, 0.46, -L / 2 - 0.05, Wd + 0.04, 0.16, 0.14, CHROME, { spec: 0.72 });
  m.box(0, 0.62, L / 2 + 0.02, Wd * 0.5, 0.2, 0.05, C('#1c1c20'), { spec: 0.4 });
  for (const sx of [-1, 1]) { m.cyl(sx * (Wd / 2 - 0.26), 0.64, L / 2 - 0.02, sx * (Wd / 2 - 0.26), 0.64, L / 2 + 0.04, 0.09, 0.085, 8, rng() < 0.5 ? C('#b8b6a8') : C('#2a2a28'), { spec: 0.7 }); }
  // 车门缝 + 把手
  for (const sx of [-1, 1]) { m.box(sx * (Wd / 2 + 0.01), 0.42 + bh / 2 + 0.1, truck ? 0.55 : 0.15, 0.02, bh * 0.9, 0.03, RUST2, { spec: 0.2 }); m.box(sx * (Wd / 2 + 0.01), 0.42 + bh / 2 + 0.1, truck ? -0.35 : -0.9, 0.02, bh * 0.9, 0.03, RUST2, { spec: 0.2 }); }
  // 车轮（有的只剩轮辋）
  for (const sx of [-1, 1]) for (const wz of [1.32, -1.32]) _wheel(m, sx * (Wd / 2 - 0.05), 0.36, wz, 0.36, 0.24, rng() < 0.62);
  // 散落的零件
  { const f0 = m.nv; m.box(1.55, 0.05, -0.9, 1.0, 0.05, 0.85, pcol(0.78), { spec: 0.35 }); m.rotZ(f0, 0.12, 1.55, 0.05, -0.9); m.rotY(f0, 0.7, 1.55, 0.05, -0.9); }
  m.cyl(-1.3, 0.3, 1.5, -1.3, 0.3, 1.9, 0.3, 0.3, 10, C('#3a3a40'), { spec: 0.5 });
  // 整体姿态：半埋倾斜（车头扎进沙里）
  const pitch = (v === 1 ? 0.16 : -0.07) + (rng() - 0.5) * 0.06, roll = (v === 1 ? -0.12 : 0.08) + (rng() - 0.5) * 0.08, sink = -0.22;
  const cp = Math.cos(pitch), sp = Math.sin(pitch), cr = Math.cos(roll), sr = Math.sin(roll);
  for (let i = 0; i < m.nv; i++) {
    let x = m.p[i * 3], y = m.p[i * 3 + 1], z = m.p[i * 3 + 2];
    let y1 = y * cr - x * sr, x1 = x * cr + y * sr;        // roll about z
    let y2 = y1 * cp - z * sp, z2 = y1 * sp + z * cp;      // pitch about x
    m.p[i * 3] = x1; m.p[i * 3 + 1] = y2 + sink; m.p[i * 3 + 2] = z2;
    let nx = m.n[i * 3], ny = m.n[i * 3 + 1], nz = m.n[i * 3 + 2];
    let ny1 = ny * cr - nx * sr, nx1 = nx * cr + ny * sr; let ny2 = ny1 * cp - nz * sp, nz2 = ny1 * sp + nz * cp;
    m.n[i * 3] = nx1; m.n[i * 3 + 1] = ny2; m.n[i * 3 + 2] = nz2;
  }
  // 沙土掩埋：底部加一圈土堆
  const SAND = C('#b89462');
  m.sph(0.2, -0.05, 0.5, 1.5, 0.32, 2.3, 9, 4, SAND, { col2: C('#9a7a50'), spec: 0.03 });
  m.sph(-0.3, -0.02, -1.6, 1.4, 0.28, 1.2, 8, 4, mul3(SAND, 0.92), { col2: C('#8a6e48'), spec: 0.03 });
  return m.build();
}

/* ---------- 报废战车残骸（锈蚀炮塔 + 断炮管 + 缺失履带） ---------- */
function makeWreckTank() {
  const m = new MB(), rng = mulberry(4409);
  const R = C('#6a4030'), R2 = C('#4e2e24'), R3 = C('#8a5638'), O = C('#5a6048'), O2 = C('#3e4434'), D = C('#26262a'), S = C('#5a5c60');
  const rc = (k) => mix3(mul3(O, k), [R, R2, R3][Math.floor(rng() * 3)], 0.45 + rng() * 0.45);
  // 车体（略歪斜）
  m.box(0, 0.62, 0, 1.86, 0.5, 3.5, D, { spec: 0.2 });
  m.box(0, 1.08, -0.1, 2.0, 0.58, 3.2, rc(0.95), { spec: 0.32, top: rc(1.12) });
  m.face([-1.0, 0.79, 1.5], [1.0, 0.79, 1.5], [0.88, 1.37, 0.9], [-0.88, 1.37, 0.9], rc(1.0), 0.35, 0);
  m.box(0, 0.9, 1.7, 1.6, 0.36, 0.42, rc(0.85), { spec: 0.3, top: rc(1.0) });
  // 缺失的侧裙 + 破洞露出的内部暗色
  m.box(1.0, 1.0, 0.3, 0.05, 0.4, 1.2, O2, { spec: 0.25 }); m.box(-1.0, 0.95, -0.6, 0.05, 0.32, 0.8, R2, { spec: 0.2 });
  m.box(-1.02, 1.04, 0.9, 0.06, 0.36, 0.9, rc(0.9), { spec: 0.3 });
  // 履带：左完整但下垂，右只剩半截
  for (const sgn of [-1, 1]) {
    const full = sgn < 0;
    for (let i = 0; i < 5; i++) { const z = -1.42 + i * 0.71; m.cyl(sgn * 1.38, 0.42, z, sgn * 1.48, 0.42, z, 0.29, 0.24, 12, rc(0.6), { spec: 0.3 }); m.cyl(sgn * 1.48, 0.42, z, sgn * 1.53, 0.42, z, 0.11, 0.08, 8, R3, { spec: 0.45 }); }
    for (let i = 0; i < 16; i++) { const z = -1.86 + i * 0.24; if (!full && z > -0.2) break; const sag = full ? Math.sin(i / 15 * Math.PI) * 0.06 : 0; m.box(sgn * 1.15, 0.97 - sag, z, 0.44, 0.05, 0.15, (i & 1) ? R2 : R, { spec: 0.28, top: (i & 1) ? R3 : R2 }); m.box(sgn * 1.15, 0.07, z, 0.44, 0.05, 0.15, (i & 1) ? R2 : R, { spec: 0.28 }); }
    m.box(sgn * 1.15, 0.52, full ? -0.02 : -1.2, 0.42, 0.86, full ? 3.9 : 1.5, D, { spec: 0.15 });
  }
  // 炮塔（歪向一侧，舱盖掀开）
  const t0 = m.nv;
  m.cyl(0, 1.37, -0.25, 0, 1.44, -0.25, 0.78, 0.78, 16, R2, { spec: 0.25 });
  const tc = rc(0.95);
  { const f0 = m.nv; m.cyl(0, 1.44, -0.25, 0, 1.9, -0.25, 0.8, 0.6, 8, tc, { spec: 0.34, colB: rc(1.1), flat: 1 }); m.rotY(f0, Math.PI / 8, 0, 1.44, -0.25); }
  { const f0 = m.nv; m.cyl(0, 1.9, -0.25, 0, 2.0, -0.25, 0.6, 0.46, 8, rc(1.05), { spec: 0.34, flat: 1 }); m.rotY(f0, Math.PI / 8, 0, 1.9, -0.25); }
  // 舱盖（掀起）+ 黑洞洞的开口
  m.cyl(-0.08, 2.0, -0.4, -0.08, 2.03, -0.4, 0.27, 0.27, 10, C('#0a0a0c'), { spec: 0.1 });
  { const f0 = m.nv; m.cyl(-0.08, 2.03, -0.68, -0.08, 2.07, -0.68, 0.28, 0.26, 10, rc(0.9), { spec: 0.35 }); m.rotX(f0, -1.25, -0.08, 2.04, -0.68); }
  // 炮盾 + 折断的炮管（向下耷拉）
  m.box(0, 1.8, 0.34, 0.66, 0.4, 0.3, R2, { spec: 0.3 });
  m.cyl(0, 1.8, 0.46, 0, 1.66, 1.25, 0.13, 0.11, 10, S, { spec: 0.45 }); m.cyl(0, 1.66, 1.25, 0, 1.5, 2.05, 0.11, 0.1, 10, R3, { spec: 0.35 });
  m.cyl(0, 1.5, 2.05, 0, 1.46, 2.3, 0.14, 0.15, 10, R2, { spec: 0.3 });
  // 弹孔 / 熔穿的装甲（焦黑）
  for (let i = 0; i < 4; i++) { const a = rng() * TAU, yy = 1.4 + rng() * 0.5, rr0 = 0.62 + rng() * 0.12; m.box(Math.cos(a) * rr0, yy, -0.25 + Math.sin(a) * rr0, 0.16, 0.16, 0.16, C('#0c0b0b'), { spec: 0.15 }); }
  m.rotY(t0, 0.42, 0, 0, -0.25); // 炮塔歪斜
  // 整车姿态
  const roll = 0.1, pitch = -0.045, cy = Math.cos(roll), sy = Math.sin(roll), cp = Math.cos(pitch), sp = Math.sin(pitch);
  for (let i = 0; i < m.nv; i++) {
    let x = m.p[i * 3], y = m.p[i * 3 + 1] - 0.3, z = m.p[i * 3 + 2];
    let x1 = x * cy - y * sy, y1 = x * sy + y * cy; let y2 = y1 * cp - z * sp;
    m.p[i * 3] = x1; m.p[i * 3 + 1] = y2 + 0.3 - 0.12; m.p[i * 3 + 2] = z;
    let nx = m.n[i * 3], ny = m.n[i * 3 + 1]; let nx1 = nx * cy - ny * sy, ny1 = nx * sy + ny * cy; let ny2 = ny1 * cp - m.n[i * 3 + 2] * sp;
    m.n[i * 3] = nx1; m.n[i * 3 + 1] = ny2;
  }
  // 半埋的沙堆
  m.sph(0.1, -0.1, 0.6, 1.7, 0.34, 2.4, 9, 4, C('#b89462'), { col2: C('#9a7a50'), spec: 0.03 });
  return m.build();
}

/* ---------- 高压线杆（木质，横担 + 绝缘子 + 垂落电缆） ---------- */
function makePowerPole(v) {
  v = v | 0; const rng = mulberry(881 + v * 7); const m = new MB();
  const W1 = C('#5e4c3a'), W2 = C('#3e3228'), MET = C('#4a4e54'), INS = C('#9ab0a0');
  const H = v === 1 ? 4.6 : 8.6; const r0 = 0.2, r1 = v === 1 ? 0.19 : 0.13;
  m.cyl(0, -0.4, 0, 0, H, 0, r0, r1, 8, W2, { spec: 0.08, colB: W1 });
  if (v === 1) { // 折断的上半截斜靠在地上
    const f0 = m.nv; m.cyl(0, 0, 0, 0, 5.2, 0, 0.13, 0.09, 8, W1, { spec: 0.08 }); m.box(0, 4.6, 0, 2.2, 0.12, 0.14, W2, {}); m.rotZ(f0, 1.05, 0, 0, 0); m.move(f0, 2.2, 0.15, 0.3);
    // 垂落电线
    m.cyl(0.5, H - 0.3, 0, 2.3, 3.8, 0.3, 0.022, 0.02, 4, C('#1a1a1c'), { spec: 0.3, cap: false });
    return m.build();
  }
  // 横担 ×2
  for (const [yy, len] of [[H - 0.7, 2.4], [H - 1.7, 1.8]]) {
    m.box(0, yy, 0, len, 0.13, 0.15, W2, { spec: 0.06, top: W1 });
    for (const sx of [-1, 0, 1]) { if (sx === 0 && yy < H - 1) continue; m.cyl(sx * len * 0.42, yy + 0.06, 0, sx * len * 0.42, yy + 0.3, 0, 0.06, 0.04, 6, INS, { spec: 0.5 }); m.cyl(sx * len * 0.42, yy + 0.3, 0, sx * len * 0.42, yy + 0.36, 0, 0.035, 0.035, 5, C('#3a3e44'), { spec: 0.4 }); }
    for (const sx of [-1, 1]) { const a0 = m.nv; m.box(sx * len * 0.3, yy - 0.3, 0, 0.06, 0.7, 0.07, MET, { spec: 0.4 }); m.rotZ(a0, sx * 0.75, sx * len * 0.3, yy, 0); }
  }
  // 变压器 / 踏钉
  m.box(0.28, H - 3.1, 0.12, 0.42, 0.62, 0.36, C('#555a54'), { spec: 0.35 }); m.cyl(0.28, H - 2.8, 0.12, 0.28, H - 2.62, 0.12, 0.05, 0.05, 6, INS, { spec: 0.5 });
  for (let i = 0; i < 9; i++) { const a = i % 2 ? 0.5 : -0.5; m.box(Math.cos(a) * 0.17, 1.2 + i * 0.62, a * 0.2, 0.2, 0.035, 0.035, MET, { spec: 0.5 }); }
  // 牌号牌
  m.box(0, 2.0, 0.17, 0.26, 0.34, 0.03, C('#b8a878'), { spec: 0.1 });
  // 垂落的断线（从横担垂到地面）
  const dropA = v === 2 ? -1 : 1;
  const P0 = [dropA * 1.0, H - 0.4, 0], P1 = [dropA * 1.25, H * 0.55, 0.25], P2 = [dropA * 1.05, 0.25, 0.75], P3 = [dropA * 1.5 + rng() * 0.3, 0.05, 1.7 + rng() * 0.8];
  const wire = C('#17171a');
  m.cyl(P0[0], P0[1], P0[2], P1[0], P1[1], P1[2], 0.022, 0.022, 4, wire, { spec: 0.35, cap: false });
  m.cyl(P1[0], P1[1], P1[2], P2[0], P2[1], P2[2], 0.022, 0.022, 4, wire, { spec: 0.35, cap: false });
  m.cyl(P2[0], P2[1], P2[2], P3[0], P3[1], P3[2], 0.022, 0.022, 4, wire, { spec: 0.35, cap: false });
  if (v === 2) { m.cyl(1.0, H - 0.4, 0, 1.6, H - 0.9, 0.4, 0.02, 0.02, 4, wire, { spec: 0.35, cap: false }); m.cyl(0, H - 1.7, 0, 0.4, H - 2.6, 0.2, 0.02, 0.02, 4, wire, { spec: 0.35, cap: false }); }
  // 轻微倾斜
  const f0 = m.nv; void f0;
  return m.build();
}

/* ---------- 路边广告牌（褪色巨幅） ---------- */
function makeBillboard(v) {
  v = v | 0; const m = new MB();
  const MET = C('#4a4a48'), RUST = C('#6a4632'), RUST2 = C('#4a3024'), BONE = C('#c8bca0'), RED = C('#9a3a2a'), TEAL = C('#4a7a7a'), DARK = C('#2a2c30'), YEL = C('#b8963e');
  if (v === 1) {
    // 倒塌的广告牌：面板斜躺在地上，钢架扭曲
    const f0 = m.nv;
    // 面板（正面：褪色广告色块）
    m.box(0, 3.8, 0, 7.6, 3.2, 0.16, mul3(BONE, 0.8), { spec: 0.1 });
    m.box(-1.4, 4.4, 0.1, 3.4, 1.8, 0.05, RED, { spec: 0.1 }); m.box(1.9, 4.3, 0.1, 2.8, 0.55, 0.05, TEAL, { spec: 0.1 }); m.box(1.9, 3.4, 0.1, 2.2, 0.3, 0.05, DARK, { spec: 0.1 }); m.box(1.6, 2.9, 0.1, 1.6, 0.22, 0.05, YEL, { spec: 0.1 });
    m.box(1.2, 4.6, 0.1, 1.1, 1.1, 0.05, mul3(BONE, 1.06), { spec: 0.1 });
    for (const sx of [-3.4, 3.4]) { m.box(sx, 3.8, -0.16, 0.18, 3.3, 0.18, RUST, { spec: 0.3 }); }
    // 背架
    for (let i = 0; i < 4; i++) m.box(-2.7 + i * 1.8, 3.8, -0.3, 0.12, 3.2, 0.12, RUST2, { spec: 0.3 });
    m.box(0, 3.8, -0.42, 7.2, 0.12, 0.12, RUST2, { spec: 0.3 });
    m.rotX(f0, -1.2, 0, 0.5, 0); m.rotZ(f0, 0.06, 0, 0.5, 0); m.move(f0, 0, -0.2, 0.6);
    // 两根断柱（独立于面板，立在旁边）
    for (const sx of [-2.4, 2.4]) { m.cyl(sx, -0.4, 2.6, sx, 1.9 + (sx > 0 ? 0.7 : 0.2), 2.2, 0.2, 0.17, 8, RUST2, { spec: 0.3 }); m.cyl(sx, 1.9 + (sx > 0 ? 0.7 : 0.2), 2.2, sx, 1.95 + (sx > 0 ? 0.7 : 0.2), 2.2, 0.17, 0.17, 8, RUST, { spec: 0.35 }); }
    return m.build();
  }
  // 直立（略歪）：两根钢柱 + 牌面 + 检修走道
  const lean = (v === 2 ? 0.1 : -0.025);
  const f0 = m.nv;
  for (const sx of [-2.3, 2.3]) { m.cyl(sx, -0.6, 0, sx, 6.6, 0, 0.2, 0.16, 8, RUST2, { spec: 0.32 }); m.box(sx, 6.0, 0, 0.08, 1.4, 0.5, RUST, { spec: 0.25 }); }
  for (const yy of [3.9, 6.1]) m.box(0, yy, -0.22, 5.4, 0.14, 0.14, RUST, { spec: 0.3 });
  // 牌面
  m.box(0, 6.3, 0, 8.0, 3.1, 0.16, mul3(BONE, 0.78), { spec: 0.08 });
  // 褪色画面：夕阳大圆 + 山脊剪影 + 大字块
  m.cyl(-1.9, 6.9, 0.09, -1.9, 6.92, 0.09, 0.95, 0.95, 18, RED, { spec: 0.08 });
  m.box(-2.0, 5.9, 0.1, 4.2, 0.5, 0.04, mul3(DARK, 1.1), { spec: 0.08 });
  m.face([-3.9, 5.2, 0.1], [-0.2, 5.2, 0.1], [-0.9, 6.25, 0.1], [-3.9, 6.25, 0.1], mul3(DARK, 1.2), 0.08, 0);
  m.box(1.75, 7.0, 0.1, 3.3, 0.52, 0.04, TEAL, { spec: 0.08 }); m.box(1.6, 6.3, 0.1, 2.9, 0.4, 0.04, DARK, { spec: 0.08 });
  m.box(1.4, 5.7, 0.1, 2.3, 0.3, 0.04, YEL, { spec: 0.08 }); m.box(1.9, 4.95, 0.1, 1.2, 0.16, 0.04, RED, { spec: 0.08 });
  // 撕裂 / 打补丁
  m.box(0.4, 5.05, 0.11, 0.9, 1.0, 0.03, mul3(RUST, 0.9), { spec: 0.2 });
  m.box(-3.2, 7.45, 0.1, 1.3, 0.36, 0.05, mul3(BONE, 1.05), { spec: 0.08 });
  // 走道 + 射灯
  m.box(0, 4.62, 0.4, 8.1, 0.08, 0.5, RUST, { spec: 0.3 });
  for (const sx of [-3, -1, 1, 3]) { m.cyl(sx, 4.66, 0.62, sx, 4.95, 0.62, 0.025, 0.025, 4, RUST, { spec: 0.3 }); m.cyl(sx, 4.95, 0.62, sx, 4.95, 0.38, 0.025, 0.025, 4, RUST, { spec: 0.3 }); }
  m.rotZ(f0, lean, 0, 0, 0);
  return m.build();
}

/* ---------- 路障：混凝土隔离墩 / 反坦克拒马 / 铁丝网桩 ---------- */
function makeBarrier(v) {
  v = v | 0; const m = new MB(); const rng = mulberry(17 + v * 5);
  const CO = [C('#9a958a'), C('#8a857a'), C('#a8a498')][v % 3], CO2 = mul3(CO, 0.78), RUST = C('#5a4636');
  if (v === 2) {
    // 反坦克拒马（三根交叉钢梁）
    const S = C('#4a4a48'), S2 = C('#6a4634');
    const beam = (dx, dy, dz, col) => { const l = Math.hypot(dx, dy, dz), ux = dx / l, uy = dy / l, uz = dz / l; m.cyl(-ux * 1.25, 0.62 - uy * 1.25, -uz * 1.25, ux * 1.25, 0.62 + uy * 1.25, uz * 1.25, 0.09, 0.09, 4, col, { spec: 0.55, flat: 1 }); };
    beam(1, 0.62, 0, S); beam(-0.5, 0.62, 0.87, S2); beam(-0.5, 0.62, -0.87, S);
    for (const [x, z] of [[0, 0], [0.85, 0.1], [-0.7, 0.6]]) m.box(x, 0.62, z, 0.36, 0.36, 0.36, C('#3a3a3a'), { spec: 0.5 });
    return m.build();
  }
  if (v === 3) {
    // 混凝土块 + 伸出的钢筋
    m.box(0, 0.5, 0, 2.2, 1.0, 0.9, CO, { spec: 0.08, top: mul3(CO, 1.1), taper: 0.08 });
    for (let i = 0; i < 6; i++) { const x = -0.9 + i * 0.36; m.cyl(x, 0.98, (i % 2 ? 0.18 : -0.2), x + (rng() - 0.5) * 0.4, 1.5 + rng() * 0.5, (i % 2 ? 0.3 : -0.3), 0.035, 0.03, 4, RUST, { spec: 0.5 }); }
    return m.build();
  }
  // 隔离墩：梯形截面
  const L = 2.6, f0 = m.nv;
  m.box(0, 0.2, 0, 0.62, 0.4, L, CO2, { spec: 0.06 });
  m.box(0, 0.58, 0, 0.3, 0.38, L, CO, { spec: 0.07, top: mul3(CO, 1.12) });
  // 斜面过渡
  for (const sx of [-1, 1]) { const x0 = sx * 0.31, x1 = sx * 0.15; m.face(sx > 0 ? [x1, 0.77, L / 2] : [x1, 0.77, -L / 2], sx > 0 ? [x1, 0.77, -L / 2] : [x1, 0.77, L / 2], sx > 0 ? [x0, 0.4, -L / 2] : [x0, 0.4, L / 2], sx > 0 ? [x0, 0.4, L / 2] : [x0, 0.4, -L / 2], CO, 0.07, 0); }
  // 褪色警示条
  for (let i = 0; i < 3; i++) { m.box(0.155, 0.58, -0.8 + i * 0.8, 0.02, 0.26, 0.42, i % 2 ? C('#b8b0a0') : C('#9a3a2a'), { spec: 0.1 }); m.box(-0.155, 0.58, -0.8 + i * 0.8, 0.02, 0.26, 0.42, i % 2 ? C('#b8b0a0') : C('#9a3a2a'), { spec: 0.1 }); }
  // 缺角 / 裂纹（叠一块深色）
  m.box(0.05, 0.72, L / 2 - 0.3, 0.3, 0.14, 0.32, CO2, { spec: 0.05 });
  m.rotY(f0, (rng() - 0.5) * 0.25, 0, 0, 0);
  return m.build();
}

/* ---------- 废料堆：轮胎 / 铁皮 / 木板 / 油桶 / 管件 ---------- */
function makeJunkPile(v) {
  v = v | 0; const rng = mulberry(1301 + v * 53); const m = new MB();
  const RUB = C('#1a1a1e'), RUB2 = C('#2a2a2e'), SH = C('#7a7468'), SH2 = C('#5a564e'), RUST = C('#6e4a34'), RUST2 = C('#4e3426'), WOOD = C('#6a543a'), WOOD2 = C('#4a3a28'), STEEL = C('#5a5e64');
  // 轮胎堆
  const nT = 3 + (v % 3);
  for (let i = 0; i < nT; i++) {
    const f0 = m.nv, x = (rng() - 0.5) * 0.9 + i * 0.25, z = (rng() - 0.5) * 0.7;
    m.cyl(x, 0.16 + i * 0.3, z, x, 0.42 + i * 0.3, z, 0.48, 0.48, 12, i % 2 ? RUB : RUB2, { spec: 0.16, colB: RUB });
    m.cyl(x, 0.15 + i * 0.3, z, x, 0.43 + i * 0.3, z, 0.24, 0.24, 10, C('#08080a'), { spec: 0.08 });
    m.rotZ(f0, (rng() - 0.5) * 0.5, x, 0.3 + i * 0.3, z);
  }
  // 波纹铁皮（斜靠）
  for (let i = 0; i < 3; i++) {
    const f0 = m.nv, x = -1.2 + i * 0.8 + rng() * 0.3, z = -0.6 - rng() * 0.5, w = 1.2 + rng() * 0.5, h = 1.1 + rng() * 0.5;
    const col = i % 2 ? SH : SH2;
    m.box(x, h / 2, z, w, h, 0.04, col, { spec: 0.35, top: mul3(col, 1.1) });
    for (let k = -2; k <= 2; k++) m.box(x + k * w * 0.2, h / 2, z - 0.035, 0.07, h, 0.04, mul3(col, k % 2 ? 1.18 : 0.86), { spec: 0.4 });
    m.rotX(f0, -0.48 - rng() * 0.2, x, 0, z); m.rotY(f0, rng() * 0.5 - 0.25, x, h / 2, z);
  }
  // 木板 / 铁管
  for (let i = 0; i < 4; i++) { const f0 = m.nv; m.box(-0.4 + rng() * 1.4, 0.08 + i * 0.05, 0.5 + rng() * 0.6, 1.8 + rng() * 0.8, 0.06, 0.22, i % 2 ? WOOD : WOOD2, { spec: 0.08 }); m.rotY(f0, rng() * 3.1, 0, 0, 0.5); m.rotZ(f0, (rng() - 0.5) * 0.12, 0, 0, 0); }
  for (let i = 0; i < 2; i++) { const a = rng() * TAU; m.cyl(0.5 + Math.cos(a) * 1.0, 0.12 + i * 0.14, 0.2 + Math.sin(a) * 0.9, 0.5 - Math.cos(a) * 1.1, 0.2 + i * 0.14, 0.2 - Math.sin(a) * 0.9, 0.09, 0.09, 7, i ? RUST : STEEL, { spec: 0.45 }); }
  // 油桶（斜倒 / 直立）
  for (let i = 0; i < 2; i++) {
    const f0 = m.nv, x = 0.9 + i * 0.8, z = 0.4 - i * 0.7; const col = i ? RUST : C('#5a6a4a');
    m.cyl(x, 0, z, x, 0.9, z, 0.3, 0.3, 12, col, { spec: 0.32, colB: mul3(col, 0.75) });
    for (const yy of [0.18, 0.45, 0.72]) m.cyl(x, yy, z, x, yy + 0.05, z, 0.325, 0.325, 12, mul3(col, 0.7), { spec: 0.3 });
    if (i === 1) { m.rotZ(f0, 1.45, x, 0.3, z); m.move(f0, 0.35, 0.0, 0.2); }
  }
  // 红砖碎块
  for (let i = 0; i < 7; i++) { const f0 = m.nv; m.box(-0.9 + rng() * 2.2, 0.06 + (i % 2) * 0.06, 0.9 + rng() * 0.9, 0.24, 0.08, 0.12, C('#8e5a44'), { spec: 0.05 }); m.rotY(f0, rng() * 3, 0, 0, 0); }
  return m.build();
}

/* ---------- 拾荒者帐篷（帆布 + 木杆 + 拉绳；前门半开） ---------- */
function makeTent(v) {
  v = v | 0; const m = new MB(); const rng = mulberry(301 + v * 9);
  const CV = [C('#9a8c6c'), C('#85826e'), C('#9c7a62')][v % 3], CV2 = mul3(CV, 0.74), CV3 = mul3(CV, 1.14), WOOD = C('#5e4a32'), ROPE = C('#b8a888');
  const W = 3.6, L = 3.4, H = 1.85, EY = 0.14;   // 半宽 / 长 / 脊高 / 檐高
  // 脊杆（两端外伸）+ 檐口横杆
  m.cyl(0, H, -L / 2 - 0.3, 0, H, L / 2 + 0.35, 0.045, 0.04, 6, WOOD, { spec: 0.1 });
  for (const sx of [-1, 1]) { m.cyl(sx * W / 2, EY, -L / 2 - 0.1, sx * W / 2, EY, L / 2 + 0.1, 0.035, 0.03, 5, WOOD, { spec: 0.1 }); m.cyl(sx * W / 2, -0.15, L / 2, sx * W / 2, 0.3, L / 2, 0.04, 0.035, 5, WOOD, { spec: 0.1 }); m.cyl(sx * W / 2, -0.15, -L / 2, sx * W / 2, 0.3, -L / 2, 0.04, 0.035, 5, WOOD, { spec: 0.1 }); }
  // 两坡帆布：沿长度分 4 段，段间明暗/方向轻微错落模拟褶皱与补丁
  for (const sx of [-1, 1]) {
    const N = 4;
    for (let k = 0; k < N; k++) {
      const z0 = -L / 2 + k * L / N, z1 = z0 + L / N;
      const bulge = 0.05 + rng() * 0.06;             // 帆布鼓包
      const top0 = [0, H, z0], top1 = [0, H, z1];
      const e0 = [sx * (W / 2 + 0.05), EY, z0], e1 = [sx * (W / 2 + 0.05), EY, z1];
      const mm = [sx * W * 0.27, lerp(H, EY, 0.44) + bulge, (z0 + z1) / 2];
      const cA = mul3(CV, 0.9 + ((k + (sx > 0 ? 1 : 0)) % 2) * 0.12 + rng() * 0.06);
      const cB = mul3(cA, 0.84 + rng() * 0.1);
      const seg = (a, b, c, col) => { if (sx > 0) m.face(a, b, c, c, col, 0.05, 0); else m.face(a, c, b, b, col, 0.05, 0); };
      if (sx > 0) {
        m.face(top0, mm, e0, e0, cA, 0.05, 0); m.face(top0, top1, mm, mm, cA, 0.05, 0);
        m.face(mm, top1, e1, e1, cB, 0.05, 0); m.face(mm, e1, e0, e0, cB, 0.05, 0);
        // 背面（内衬，较暗）
        m.face(e0, mm, top0, top0, CV2, 0.04, 0); m.face(mm, top1, top0, top0, CV2, 0.04, 0); m.face(e1, top1, mm, mm, CV2, 0.04, 0); m.face(e0, e1, mm, mm, CV2, 0.04, 0);
      } else {
        m.face(top0, e0, mm, mm, cA, 0.05, 0); m.face(top0, mm, top1, top1, cA, 0.05, 0);
        m.face(mm, e1, top1, top1, cB, 0.05, 0); m.face(mm, e0, e1, e1, cB, 0.05, 0);
        m.face(e0, top0, mm, mm, CV2, 0.04, 0); m.face(mm, top0, top1, top1, CV2, 0.04, 0); m.face(e1, mm, top1, top1, CV2, 0.04, 0); m.face(e0, mm, e1, e1, CV2, 0.04, 0);
      }
      void seg;
    }
    // 补丁布块
    const pz = -L / 2 + 0.5 + (sx > 0 ? 0.9 : 2.2), px0 = sx * W * 0.24, py0 = lerp(H, EY, 0.47) + 0.09;
    const pc = rng() < 0.5 ? mul3(CV, 1.24) : C('#7a5a48');
    if (sx > 0) m.face([px0 - 0.05, py0 + 0.42, pz - 0.5], [px0 + 0.3, py0 - 0.12, pz - 0.5], [px0 + 0.3, py0 - 0.12, pz + 0.45], [px0 - 0.05, py0 + 0.42, pz + 0.45], pc, 0.05, 0);
    else m.face([px0 + 0.05, py0 + 0.42, pz - 0.5], [px0 + 0.05, py0 + 0.42, pz + 0.45], [px0 - 0.3, py0 - 0.12, pz + 0.45], [px0 - 0.3, py0 - 0.12, pz - 0.5], pc, 0.05, 0);
  }
  // 后山墙（封死，带 X 形支撑绳）
  m.face([W / 2 + 0.05, EY, -L / 2], [-W / 2 - 0.05, EY, -L / 2], [0, H, -L / 2], [0, H, -L / 2], CV2, 0.05, 0);
  m.face([-W / 2 - 0.05, EY, -L / 2 + 0.02], [W / 2 + 0.05, EY, -L / 2 + 0.02], [0, H, -L / 2 + 0.02], [0, H, -L / 2 + 0.02], CV, 0.05, 0);
  // 前山墙：两侧帆布帘（中间开口，露出黑暗内部）
  const FZ = L / 2;
  for (const sx of [-1, 1]) {
    const xo = sx * (W / 2 + 0.05), xi = sx * 0.62, yi = 0.55;   // 开口半宽 0.62，帘底垂到 0.55
    const p0 = [xo, EY, FZ + 0.03], p1 = [xi, EY - 0.04, FZ + 0.03], p2 = [xi, yi, FZ + 0.1], p3 = [xo * 0.94, EY - 0.12, FZ + 0.16];
    if (sx > 0) { m.face(p0, p3, p2, p1, CV3, 0.05, 0); m.face(p1, p2, [0, H - 0.02, FZ + 0.03], [0, H - 0.02, FZ + 0.03], CV3, 0.05, 0); m.face(p1, p2, p3, p0, CV2, 0.04, 0); }
    else { m.face(p0, p1, p2, p3, CV3, 0.05, 0); m.face([0, H - 0.02, FZ + 0.03], p2, p1, p1, CV3, 0.05, 0); m.face(p3, p2, p1, p0, CV2, 0.04, 0); }
  }
  // 内部阴影（藏在帘后）
  m.face([-W / 2 + 0.1, EY, FZ - 0.5], [W / 2 - 0.1, EY, FZ - 0.5], [0, H - 0.05, FZ - 0.5], [0, H - 0.05, FZ - 0.5], C('#0e0b0b'), 0.02, 0);
  m.face([W / 2 - 0.1, EY, FZ - 0.5], [-W / 2 + 0.1, EY, FZ - 0.5], [0, H - 0.05, FZ - 0.5], [0, H - 0.05, FZ - 0.5], C('#0e0b0b'), 0.02, 0);
  // 地钉与拉绳
  for (const [sx, sz] of [[-1, 1], [1, 1], [-1, -1], [1, -1]]) {
    m.cyl(sx * W / 2, EY, sz * L / 2, sx * (W / 2 + 1.0), 0.04, sz * (L / 2 + 0.8), 0.016, 0.016, 4, ROPE, { spec: 0.05 });
    m.cyl(sx * (W / 2 + 1.0), -0.06, sz * (L / 2 + 0.8), sx * (W / 2 + 1.05), 0.2, sz * (L / 2 + 0.86), 0.028, 0.016, 4, C('#6a6a6a'), { spec: 0.4 });
  }
  // 门口杂物：帆布包 / 马灯（微弱暖光）/ 小箱子
  m.box(1.15, 0.24, FZ + 0.75, 0.55, 0.42, 0.42, C('#5a5a44'), { spec: 0.12, top: C('#6a6a50') }); m.cyl(1.15, 0.45, FZ + 0.98, 1.15, 0.7, FZ + 0.98, 0.03, 0.03, 5, C('#3a3a30'), {});
  m.cyl(-1.25, 0.0, FZ + 0.55, -1.25, 0.3, FZ + 0.55, 0.09, 0.08, 8, C('#3a3e44'), { spec: 0.5 }); m.cyl(-1.25, 0.3, FZ + 0.55, -1.25, 0.44, FZ + 0.55, 0.07, 0.06, 8, C('#ffd890'), { emit: 0.9 });
  m.box(-0.2, 0.2, FZ + 0.65, 0.62, 0.4, 0.42, C('#7a5a3a'), { spec: 0.1, top: C('#8e6a44') });
  return m.build();
}

/* ---------- 焚烧桶（拾荒者营地篝火，带火光） ---------- */
function makeFireBarrel() {
  const m = new MB(), R = C('#3a2c26'), R2 = C('#2a1e1a'), EMB = C('#ff7a24'), EMB2 = C('#ffc050'), BR = 0.31, BH = 0.9;
  m.cyl(0, 0, 0, 0, BH, 0, BR, BR, 12, R, { spec: 0.4, colB: R2, cap: false });
  for (const yy of [0.15, 0.42, 0.69]) m.cyl(0, yy, 0, 0, yy + 0.055, 0, BR + 0.025, BR + 0.025, 12, R2, { spec: 0.35, cap: false });
  // 桶壁通风孔（透出火光）
  for (let i = 0; i < 10; i++) { const a = i / 10 * TAU; m.box(Math.cos(a) * (BR - 0.005), 0.3 + (i % 3) * 0.13, Math.sin(a) * (BR - 0.005), 0.08, 0.07, 0.04, i % 2 ? EMB : EMB2, { emit: 0.95, ry: -a }); }
  // 炭堆
  m.cyl(0, 0.68, 0, 0, 0.9, 0, 0.27, 0.24, 10, C('#2a1c14'), { spec: 0.05 });
  for (let i = 0; i < 7; i++) { const a = i * 1.9; m.box(Math.cos(a) * 0.14, 0.92, Math.sin(a) * 0.14, 0.1, 0.08, 0.1, i % 2 ? EMB : EMB2, { emit: 1.0, spec: 0.05, ry: a }); }
  return m.build();
}

/* ---------- 水塔（锈蚀钢架） ---------- */
function makeWaterTower() {
  const m = new MB(), R = C('#6a4632'), R2 = C('#4a3226'), GR = C('#5a6068');
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) m.cyl(sx * 1.9, -0.4, sz * 1.9, sx * 1.25, 6.2, sz * 1.25, 0.14, 0.11, 6, R2, { spec: 0.32 });
  for (const yy of [1.8, 3.6, 5.2]) { const w = lerp(1.9, 1.25, (yy + 0.4) / 6.6); for (const s of [-1, 1]) { m.cyl(-w, yy, s * w, w, yy, s * w, 0.05, 0.05, 4, R, { spec: 0.3 }); m.cyl(s * w, yy, -w, s * w, yy, w, 0.05, 0.05, 4, R, { spec: 0.3 }); } m.cyl(-w, yy, -w, w, yy, w, 0.035, 0.035, 4, R2, { spec: 0.3 }); m.cyl(-w, yy, w, w, yy, -w, 0.035, 0.035, 4, R2, { spec: 0.3 }); }
  // 罐体
  m.cyl(0, 6.2, 0, 0, 9.2, 0, 2.9, 2.9, 18, R, { spec: 0.34, colB: R2 });
  for (const yy of [6.5, 7.5, 8.5, 9.1]) m.cyl(0, yy, 0, 0, yy + 0.12, 0, 2.94, 2.94, 18, R2, { spec: 0.3 });
  m.cyl(0, 9.2, 0, 0, 9.8, 0, 2.9, 0.4, 18, GR, { spec: 0.4 });
  m.cyl(0, 9.8, 0, 0, 10.5, 0, 0.06, 0.04, 5, GR, { spec: 0.4 });
  // 爬梯
  for (const sx of [-0.28, 0.28]) m.cyl(sx, -0.2, 2.92, sx, 9.0, 2.92, 0.035, 0.035, 4, GR, { spec: 0.45 });
  for (let i = 0; i < 22; i++) m.cyl(-0.28, 0.3 + i * 0.4, 2.92, 0.28, 0.3 + i * 0.4, 2.92, 0.025, 0.025, 4, GR, { spec: 0.45 });
  // 顺塔身而下的锈水痕（深色细条）
  for (let i = 0; i < 5; i++) { const a = 0.6 + i * 0.9; m.box(Math.cos(a) * 2.92, 7.4, Math.sin(a) * 2.92, 0.28, 2.4 + (i % 3) * 0.5, 0.05, C('#3a2418'), { spec: 0.15, ry: -a + Math.PI / 2 }); }
  return m.build();
}

/* ---------- 断壁残垣：一段带窗洞 / 门洞的残墙（v=0 带窗墙，v=1 带门框 + 残柱，v=2 断墙垛） ---------- */
function makeRuinWall(v) {
  v = v | 0; const m = new MB(); const rng = mulberry(61 + v * 31);
  const ST = [C('#b09a7c'), C('#a08a6e'), C('#bca688')][v % 3], ST2 = mul3(ST, 0.76), BR = C('#8e5a44'), BR2 = C('#6e4434'), RUST = C('#5a4030'), CON = C('#8a8880');
  const T = 0.42, H = 4.2, L = 6.4;
  // 墙片辅助：从 x0..x1，y0..y1 的带厚度墙段（含顶部参差）
  const seg = (x0, x1, y0, y1, z = 0, col) => { if (x1 - x0 < 0.05 || y1 - y0 < 0.05) return; m.box((x0 + x1) / 2, (y0 + y1) / 2, z, x1 - x0, y1 - y0, T, col || ST, { spec: 0.06, top: mul3(col || ST, 1.1) }); };
  const breakTop = (x0, x1, yBase, hMax, z = 0) => {
    // 阶梯状断口：沿 x 分成小段，高度随机递减
    const n = Math.max(2, Math.round((x1 - x0) / 0.62)); let h = hMax;
    for (let i = 0; i < n; i++) { const a = lerp(x0, x1, i / n), b = lerp(x0, x1, (i + 1) / n); h = clamp(h + (rng() - 0.55) * 0.7, hMax - 1.6, hMax); seg(a, b, yBase, yBase + h, z); }
  };
  if (v === 0) {
    // 带两个窗洞的山墙
    seg(-L / 2, L / 2, -0.4, 1.0); seg(-L / 2, L / 2, 2.6, H * 0.82, 0, mul3(ST, 1.04));
    for (const [a, b] of [[-L / 2, -2.1], [-1.1, 1.1], [2.1, L / 2]]) seg(a, b, 1.0, 2.6);
    // 断口顶
    breakTop(-L / 2, -0.4, H * 0.82, 0.9); breakTop(0.6, L / 2, H * 0.82, 1.1);
    seg(-0.4, 0.6, H * 0.82, H * 0.82 + 0.25);
    // 窗台
    for (const [a, b] of [[-2.1, -1.1], [1.1, 2.1]]) { m.box((a + b) / 2, 1.02, 0, b - a + 0.16, 0.14, T + 0.16, CON, { spec: 0.08 }); m.box((a + b) / 2, 2.56, 0, b - a + 0.12, 0.12, T, CON, { spec: 0.08 }); }
    // 裸露红砖（断口处 + 踢脚）
    for (let i = 0; i < 7; i++) { const x = -L / 2 + 0.3 + i * 0.42 + (rng() - 0.5) * 0.2, y = H * 0.82 + 0.1 + rng() * 0.6; if (x > -0.5 && x < 0.7) continue; m.box(x, y, (rng() < 0.5 ? 1 : -1) * (T / 2 - 0.02), 0.36, 0.13, 0.06, i % 2 ? BR : BR2, { spec: 0.04 }); }
    // 窗框残木
    for (const [a, b] of [[-2.1, -1.1], [1.1, 2.1]]) { m.box((a + b) / 2, 1.85, 0, 0.07, 1.5, T + 0.06, RUST, { spec: 0.15 }); m.box((a + b) / 2, 2.1, 0, b - a, 0.07, T + 0.05, RUST, { spec: 0.15 }); }
    // 窗洞下的碎石堆
    for (let i = 0; i < 6; i++) { const f0 = m.nv; m.box(-2.2 + rng() * 4.6, 0.08 + rng() * 0.1, 0.5 + rng() * 0.5, 0.3 + rng() * 0.3, 0.16 + rng() * 0.14, 0.24 + rng() * 0.2, i % 2 ? ST2 : ST, { spec: 0.05 }); m.rotY(f0, rng() * 3, 0, 0, 0); }
  } else if (v === 1) {
    // 带门洞的墙 + 一根残柱 + 横梁
    seg(-L / 2, -1.3, -0.4, H * 0.9); seg(-1.3, -1.0, 2.7, H * 0.9);
    seg(1.0, 1.3, 2.7, H * 0.9); seg(1.3, 2.0, -0.4, H * 0.9);
    seg(-L / 2, -2.2, 2.7, H * 0.9);
    breakTop(2.0, L / 2, 0, H * 0.8); seg(-L / 2, -1.0, H * 0.9, H * 0.9 + 0.2);
    m.box(0, 2.74, 0, 2.3, 0.16, T + 0.1, CON, { spec: 0.08 });
    // 门框木梁（烧焦）
    m.box(-1.15, 1.4, 0, 0.16, 2.7, T + 0.1, C('#2e221c'), { spec: 0.08 }); m.box(1.15, 1.4, 0, 0.16, 2.7, T + 0.1, C('#2e221c'), { spec: 0.08 });
    // 残柱
    m.cyl(2.4, 0, 1.6, 2.4, 3.1, 1.6, 0.34, 0.3, 10, ST, { spec: 0.06 }); m.cyl(2.4, 3.1, 1.6, 2.4, 3.3, 1.6, 0.3, 0.36, 10, CON, { spec: 0.08 }); m.box(2.4, 0.16, 1.6, 0.95, 0.32, 0.95, ST2, { spec: 0.06 });
    for (let i = 0; i < 5; i++) m.cyl(2.4 + (rng() - 0.5) * 0.3, 3.3, 1.6 + (rng() - 0.5) * 0.3, 2.4 + (rng() - 0.5) * 0.6, 3.9 + rng() * 0.5, 1.6 + (rng() - 0.5) * 0.6, 0.025, 0.02, 4, RUST, { spec: 0.5 });
    // 落下的横梁
    { const f0 = m.nv; m.box(-0.4, 0.22, 2.3, 3.6, 0.24, 0.26, C('#3a2a20'), { spec: 0.1 }); m.rotY(f0, 0.45, -0.4, 0.22, 2.3); m.rotZ(f0, 0.12, -0.4, 0.22, 2.3); }
    for (let i = 0; i < 5; i++) { const f0 = m.nv; m.box(-1.5 + rng() * 3, 0.1, 0.4 + rng() * 0.8, 0.32, 0.22, 0.26, i % 2 ? ST2 : ST, { spec: 0.05 }); m.rotY(f0, rng() * 3, 0, 0, 0); }
  } else {
    // 参差断墙垛（两段错落）
    seg(-L / 2, -0.6, -0.4, 2.6); breakTop(-L / 2, -0.3, 2.6, 1.5);
    seg(0.2, L / 2 - 0.6, -0.4, 1.5); breakTop(0.2, L / 2 - 0.4, 1.5, 0.9);
    // 外露箍筋 / 碎砖
    for (let i = 0; i < 6; i++) { const x = -L / 2 + 0.5 + i * 0.55; m.cyl(x, 2.5 + rng() * 0.8, 0, x + (rng() - 0.5) * 0.3, 3.1 + rng() * 0.5, (rng() < 0.5 ? 1 : -1) * 0.16, 0.03, 0.025, 4, RUST, { spec: 0.5 }); }
    for (let i = 0; i < 8; i++) { const f0 = m.nv; m.box(-3 + rng() * 5.6, 0.1 + rng() * 0.2, 0.5 + rng() * 0.8, 0.36, 0.12, 0.16, i % 2 ? BR : BR2, { spec: 0.04 }); m.rotY(f0, rng() * 3, 0, 0, 0); }
  }
  // 整体轻微歪斜
  const f0 = 0; void f0;
  return m.build();
}

/* ---------- 路面 / 荒漠散落小件 ---------- */
function makeRoadSign(v) {
  // 旧时代的公路指示牌：褪色绿底白字块（v=0 直立，v=1 弯折），单柱
  v = v | 0; const m = new MB(); const GR = C('#3e6a58'), GR2 = C('#2e5044'), WH = C('#cfc8b4'), MET = C('#5a5c60'), RUST = C('#6a4632');
  const f0 = m.nv;
  m.cyl(0, -0.4, 0, 0, 3.1, 0, 0.075, 0.06, 6, MET, { spec: 0.45 }); m.cyl(0, 1.8, 0, 0, 2.6, 0, 0.08, 0.08, 6, MET, { spec: 0.4 });
  m.box(0.3, 2.9, 0.04, 2.1, 0.9, 0.06, GR, { spec: 0.2, top: mul3(GR, 1.15) });
  m.box(0.3, 2.9, 0.075, 2.14, 0.94, 0.02, GR2, { spec: 0.2 });
  // 白色条块 + 指向箭头
  m.box(0.1, 3.1, 0.09, 1.3, 0.16, 0.02, WH, { spec: 0.1 }); m.box(0.4, 2.9, 0.09, 0.9, 0.12, 0.02, WH, { spec: 0.1 }); m.box(0.05, 2.72, 0.09, 1.1, 0.1, 0.02, WH, { spec: 0.1 });
  m.box(0.95, 2.98, 0.09, 0.45, 0.12, 0.02, WH, { spec: 0.1 }); m.cyl(1.2, 3.1, 0.09, 1.42, 2.98, 0.09, 0.02, 0.02, 4, WH, { spec: 0.1 }); m.cyl(1.2, 2.86, 0.09, 1.42, 2.98, 0.09, 0.02, 0.02, 4, WH, { spec: 0.1 });
  // 弹孔 / 锈斑
  m.box(-0.3, 2.8, 0.1, 0.14, 0.14, 0.02, RUST, { spec: 0.2 }); m.box(0.7, 3.12, 0.1, 0.1, 0.1, 0.02, RUST, { spec: 0.2 });
  if (v === 1) { m.rotZ(f0, 0.34, 0, 0.5, 0); }
  return m.build();
}
