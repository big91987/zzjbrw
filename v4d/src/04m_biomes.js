/* =====================================================================
 *  04m 生态模型：末世荒漠植被（焦枯树 / 巨人柱 / 枯灌丛 / 绿洲棕榈 / 柽柳 / 草丛）
 *      + 高细节风蚀岩石（平滑法线 + 层理色带）。纯程序化、确定性种子。
 * ===================================================================== */

/* ---------- 通用小工具 ---------- */
/* 双面带状面片：pts=[[x,y,z]...]，widths 每点半宽，法线朝上（side 向量 = 段落方向 × up） */
function _ribbon(m, pts, widths, colA, colB, spec, droop) {
  const n = pts.length;
  for (let i = 0; i < n - 1; i++) {
    const a = pts[i], b = pts[i + 1];
    let tx = b[0] - a[0], ty = b[1] - a[1], tz = b[2] - a[2]; const tl = Math.hypot(tx, ty, tz) || 1; tx /= tl; ty /= tl; tz /= tl;
    // side = t × up(约) ，并带一点卷曲
    let sx = tz, sy = 0, sz = -tx; const sl = Math.hypot(sx, sz) || 1; sx /= sl; sz /= sl;
    const wa = widths[i], wb = widths[i + 1], cu = droop ? 0.4 : 0;
    const L0 = [a[0] - sx * wa, a[1] - cu * wa, a[2] - sz * wa], R0 = [a[0] + sx * wa, a[1] - cu * wa, a[2] + sz * wa];
    const L1 = [b[0] - sx * wb, b[1] - cu * wb, b[2] - sz * wb], R1 = [b[0] + sx * wb, b[1] - cu * wb, b[2] + sz * wb];
    const c0 = mix3(colA, colB, i / (n - 1));
    const ua = -1 - i / (n - 1), ub = -1 - (i + 1) / (n - 1);
    m.face(L0, R0, R1, L1, c0, spec, 0, [[ua, 0], [ua, 0], [ub, 0], [ub, 0]]);
    m.face(R0, L0, L1, R1, mul3(c0, 0.82), spec, 0, [[ua, 0], [ua, 0], [ub, 0], [ub, 0]]);
  }
}

/* 递归枝干：从 (x,y,z) 出发，方向 (dx,dy,dz) 单位向量 */
function _branch(m, x, y, z, dx, dy, dz, len, r, depth, col, col2, rng, spread) {
  const segs = depth > 2 ? 3 : 2; let px = x, py = y, pz = z, rr0 = r, ddx = dx, ddy = dy, ddz = dz;
  for (let s = 0; s < segs; s++) {
    const sl = len / segs; const nx = px + ddx * sl, ny = py + ddy * sl, nz = pz + ddz * sl, nr = rr0 * (0.78 - s * 0.04);
    m.cyl(px, py, pz, nx, ny, nz, rr0, nr, depth > 2 ? 6 : (depth > 1 ? 5 : 4), mix3(col, col2, s / segs), { spec: 0.06, cap: s === segs - 1, flat: 0 });
    px = nx; py = ny; pz = nz; rr0 = nr;
    // 每段轻微弯折
    ddx += (rng() - 0.5) * 0.36 * spread; ddy += (rng() - 0.3) * 0.22; ddz += (rng() - 0.5) * 0.36 * spread;
    const l = Math.hypot(ddx, ddy, ddz) || 1; ddx /= l; ddy /= l; ddz /= l;
  }
  if (depth <= 0 || r < 0.035) return;
  const nb = depth > 2 ? (rng() < 0.35 ? 3 : 2) : (rng() < 0.45 ? 3 : 2);
  for (let b = 0; b < nb; b++) {
    const a = rng() * TAU, out = (0.45 + rng() * 0.5) * spread;
    // 围绕当前方向构造正交基并向外分叉
    let ux = -ddz, uy = 0, uz = ddx; let ul = Math.hypot(ux, uy, uz); if (ul < 0.01) { ux = 1; uy = 0; uz = 0; ul = 1; } ux /= ul; uz /= ul;
    const vx = ddy * uz - ddz * uy, vy = ddz * ux - ddx * uz, vz = ddx * uy - ddy * ux;
    const ca = Math.cos(a), sa = Math.sin(a);
    let bx = ddx * 0.62 + (ux * ca + vx * sa) * out, by = ddy * 0.72 + (uy * ca + vy * sa) * out + 0.12, bz = ddz * 0.62 + (uz * ca + vz * sa) * out;
    const bl = Math.hypot(bx, by, bz) || 1; bx /= bl; by /= bl; bz /= bl;
    _branch(m, px, py, pz, bx, by, bz, len * (0.62 + rng() * 0.2), rr0 * 0.72, depth - 1, col, col2, rng, spread);
  }
}

/* ---------- 植被 ---------- */
/* 焦枯 / 枯死树（分 3 个形态变体） */
function makeDeadTree(v) {
  v = v | 0; const rng = mulberry(911 + v * 37); const m = new MB();
  const COL = [C('#4a3a2e'), C('#3a2e26'), C('#5a4636')][v % 3], COL2 = [C('#2e241e'), C('#221a16'), C('#3a2c22')][v % 3];
  if (v === 1) {
    // 焦黑断桩 + 残枝（雷击木）
    const c = C('#231d1b'), c2 = C('#3a2f2a');
    m.cyl(0, -0.2, 0, 0.05, 1.9, 0.02, 0.42, 0.3, 7, c, { spec: 0.05, colB: c2 });
    m.cyl(0.05, 1.9, 0.02, 0.1, 2.5, 0.05, 0.3, 0.12, 6, c, { spec: 0.05, colB: c });
    for (let i = 0; i < 4; i++) { const a = rng() * TAU, r = 0.22; m.cyl(Math.cos(a) * r, 0.2, Math.sin(a) * r, Math.cos(a) * 0.8, -0.2, Math.sin(a) * 0.8, 0.16, 0.05, 5, c2, { spec: 0.04 }); }
    _branch(m, 0.08, 2.2, 0.04, 0.7, 0.5, 0.3, 1.5, 0.11, 2, c, c2, rng, 0.9);
    _branch(m, 0.04, 1.7, 0.0, -0.8, 0.45, -0.3, 1.3, 0.1, 2, c, c2, rng, 0.9);
    return m.build();
  }
  // 主干：略倾斜、分叉
  const lean = (rng() - 0.5) * 0.35, lean2 = (rng() - 0.5) * 0.35;
  m.cyl(0, -0.3, 0, lean * 0.6, 1.1, lean2 * 0.6, 0.3 + v * 0.05, 0.2, 7, COL2, { spec: 0.05, colB: COL });
  m.cyl(lean * 0.6, 1.1, lean2 * 0.6, lean * 1.6, 2.2, lean2 * 1.6, 0.2, 0.15, 6, COL2, { spec: 0.05, colB: COL });
  // 根部隆起
  for (let i = 0; i < 4; i++) { const a = i / 4 * TAU + rng(); m.cyl(Math.cos(a) * 0.2, 0.22, Math.sin(a) * 0.2, Math.cos(a) * (0.7 + rng() * 0.3), -0.18, Math.sin(a) * (0.7 + rng() * 0.3), 0.13, 0.04, 5, COL2, { spec: 0.05 }); }
  const nb = v === 2 ? 4 : 3;
  for (let b = 0; b < nb; b++) {
    const a = b / nb * TAU + rng() * 0.8;
    _branch(m, lean * 1.6, 2.05 + rng() * 0.15, lean2 * 1.6, Math.cos(a) * 0.7, 0.62 + rng() * 0.2, Math.sin(a) * 0.7, 1.5 + rng() * 0.6, 0.14 + rng() * 0.03, 3, COL, COL2, rng, 0.85);
  }
  return m.build();
}

/* 巨人柱仙人掌（带棱、侧臂、花） */
function makeSaguaro(v) {
  v = v | 0; const rng = mulberry(431 + v * 13); const m = new MB();
  const G = C('#4e7a46'), G2 = C('#3a6238'), G3 = C('#6a9458'), SP = C('#d8cfb0');
  // 带棱的柱体：棱脊/棱谷交替明暗
  const ribCol = (h, i, n) => { const k = (i % 2 === 0) ? 1.12 : 0.72; return mix3(mul3(G, k), mul3(G2, k), clamp(h, 0, 1)); };
  const column = (x0, y0, z0, x1, y1, z1, r0, r1, seg, nRib) => {
    const d = [x1 - x0, y1 - y0, z1 - z0], L = Math.hypot(d[0], d[1], d[2]) || 1, u = [d[0] / L, d[1] / L, d[2] / L];
    const t = Math.abs(u[1]) < 0.9 ? [0, 1, 0] : [1, 0, 0];
    const e1 = V3.norm(V3.cross(t, u)), e2 = V3.cross(u, e1);
    // 用 nRib 个“棱”：每个棱由 2 个相邻顶点构成谷→脊→谷
    const ring = (x, y, z, r, k) => { const a = k / (nRib * 2) * TAU, rr = r * (k % 2 === 0 ? 1.0 : 1.13), c = Math.cos(a), s = Math.sin(a); return [x + (e1[0] * c + e2[0] * s) * rr, y + (e1[1] * c + e2[1] * s) * rr, z + (e1[2] * c + e2[2] * s) * rr, c, s]; };
    const base = m.nv; const n = nRib * 2;
    for (let k = 0; k <= n; k++) {
      const a = ring(x0, y0, z0, r0, k), b = ring(x1, y1, z1, r1, k);
      const nx = (e1[0] * a[3] + e2[0] * a[4]), ny = (e1[1] * a[3] + e2[1] * a[4]), nz = (e1[2] * a[3] + e2[2] * a[4]);
      m.vert(a[0], a[1], a[2], nx, ny, nz, ribCol(0.1, k, n), 0.12, 0, k / n, 0);
      m.vert(b[0], b[1], b[2], nx, ny, nz, ribCol(0.7, k, n), 0.12, 0, k / n, 1);
    }
    for (let k = 0; k < n; k++) { const a = base + k * 2; m.tri(a, a + 2, a + 1); m.tri(a + 1, a + 2, a + 3); }
  };
  const cap = (x, y, z, r) => { m.sph(x, y, z, r, r * 0.62, r, 10, 4, G, { col2: G3, spec: 0.12 }); };
  // 主柱
  const H = 2.4 + v * 0.45, R = 0.26 + v * 0.03;
  column(0, -0.15, 0, 0, H, 0, R * 1.08, R, 10, 8); cap(0, H, 0, R);
  // 侧臂（先水平再向上，像手肘）
  const arms = v === 0 ? [[-1, 1.15, 1.05]] : v === 1 ? [[-1, 1.0, 1.0], [1, 1.35, 0.9]] : [[1, 0.95, 1.15], [-1, 1.45, 0.8], [-1, 0.8, 0.6]];
  for (const [sx, ay, al] of arms) {
    const az = (rng() - 0.5) * 0.4;
    column(0, ay, 0, sx * 0.62, ay + 0.08, az, R * 0.6, R * 0.58, 8, 7);
    column(sx * 0.62, ay + 0.04, az, sx * 0.66, ay + al, az, R * 0.58, R * 0.5, 8, 7);
    cap(sx * 0.66, ay + al, az, R * 0.52);
    // 顶花
    for (let f = 0; f < 3; f++) { const a = f / 3 * TAU + rng(); m.sph(sx * 0.66 + Math.cos(a) * R * 0.3, ay + al + R * 0.55, az + Math.sin(a) * R * 0.3, 0.07, 0.05, 0.07, 5, 3, C('#f0d070'), { spec: 0.2, emit: 0.08 }); }
  }
  // 柱顶花
  for (let f = 0; f < 4; f++) { const a = f / 4 * TAU + rng(); m.sph(Math.cos(a) * R * 0.42, H + R * 0.55, Math.sin(a) * R * 0.42, 0.075, 0.055, 0.075, 5, 3, C('#f2d478'), { spec: 0.2, emit: 0.08 }); }
  // 棱脊刺点（近看可见）
  for (let i = 0; i < 26; i++) { const h = 0.3 + i * (H - 0.5) / 26, a = rng() * TAU, rr0 = R * 1.1; m.box(Math.cos(a) * rr0, h, Math.sin(a) * rr0, 0.03, 0.07, 0.03, SP, { spec: 0.1 }); }
  return m.build();
}

/* 荒漠枯灌丛（放射细枝 + 干叶簇） */
function makeScrub(v) {
  v = v | 0; const rng = mulberry(77 + v * 29); const m = new MB();
  const cols = [[C('#7a6a48'), C('#9a8a60')], [C('#6a6a44'), C('#8a8a58')], [C('#8a6a4a'), C('#b09a68')], [C('#5a5a3a'), C('#7a7a50')]][v % 4];
  const n = 16 + v * 3;
  for (let i = 0; i < n; i++) {
    const a = i / n * TAU + rng() * 0.5, rad = 0.35 + rng() * 0.95, h = 0.5 + rng() * 0.95, bend = 0.2 + rng() * 0.35;
    const mx = Math.cos(a) * rad * 0.45, mz = Math.sin(a) * rad * 0.45, my = h * 0.62;
    const ex = Math.cos(a) * rad, ez = Math.sin(a) * rad, ey = h + bend * 0.3;
    const c0 = rng() < 0.5 ? cols[0] : cols[1];
    m.cyl(0, -0.05, 0, mx, my, mz, 0.035 + rng() * 0.02, 0.018, 4, mul3(c0, 0.7), { spec: 0.05, cap: false });
    m.cyl(mx, my, mz, ex, ey, ez, 0.018, 0.007, 4, c0, { spec: 0.05, cap: false });
    // 小枝
    for (let k = 0; k < 2; k++) { const b = rng() * TAU, l2 = 0.25 + rng() * 0.3; const bx = mx + (ex - mx) * (0.4 + k * 0.3), by = my + (ey - my) * (0.4 + k * 0.3), bz = mz + (ez - mz) * (0.4 + k * 0.3); m.cyl(bx, by, bz, bx + Math.cos(b) * l2, by + l2 * 0.8, bz + Math.sin(b) * l2, 0.012, 0.004, 3, cols[1], { spec: 0.05, cap: false }); }
    // 干叶簇（稀疏小团）
    if (rng() < 0.7) { m.sph(ex, ey + 0.02, ez, 0.1 + rng() * 0.1, 0.07 + rng() * 0.05, 0.1 + rng() * 0.1, 5, 3, mul3(cols[1], 0.85 + rng() * 0.3), { col2: cols[0], spec: 0.04 }); }
  }
  // 基部枯草叶
  for (let i = 0; i < 9; i++) { const a = i / 9 * TAU + rng() * 0.6; _ribbon(m, [[Math.cos(a) * 0.1, 0.02, Math.sin(a) * 0.1], [Math.cos(a) * 0.34, 0.26, Math.sin(a) * 0.34], [Math.cos(a) * 0.52, 0.2 + rng() * 0.2, Math.sin(a) * 0.52]], [0.035, 0.03, 0.006], cols[0], cols[1], 0.05); }
  return m.build();
}

/* 草丛（十字交叉叶片，适合草地/绿洲/路边） */
function makeGrassTuft(v) {
  v = v | 0; const rng = mulberry(313 + v * 17); const m = new MB();
  const cols = [[C('#6a7a3e'), C('#a8a860')], [C('#5a6e3a'), C('#8e9a52')], [C('#7a7a44'), C('#b8a868')], [C('#4e6a3a'), C('#7e9450')]][v % 4];
  const blades = 9 + v * 2;
  for (let i = 0; i < blades; i++) {
    const a = rng() * TAU, r0 = 0.04 + rng() * 0.16, h = 0.36 + rng() * 0.44, lean = 0.14 + rng() * 0.3;
    const bx = Math.cos(a) * r0, bz = Math.sin(a) * r0, tx = bx + Math.cos(a) * lean, tz = bz + Math.sin(a) * lean;
    const mx2 = bx + Math.cos(a) * lean * 0.35, mz2 = bz + Math.sin(a) * lean * 0.35;
    const col = mix3(cols[0], cols[1], rng() * 0.8);
    _ribbon(m, [[bx, 0, bz], [mx2, h * 0.55, mz2], [tx, h, tz]], [0.028, 0.022, 0.004], mul3(col, 0.72), col, 0.08);
  }
  return m.build();
}

/* 绿洲棕榈：带环纹的弯曲树干 + 羽状叶 + 果穗 */
function makePalm(v) {
  v = v | 0; const rng = mulberry(523 + v * 19); const m = new MB();
  const TR = C('#7a6244'), TR2 = C('#5a4630'), TR3 = C('#9a8260');
  const H = 3.4 + v * 0.9, lean = (rng() - 0.5) * 0.8, lean2 = (rng() - 0.5) * 0.8;
  const N = 9; let px = 0, py = 0, pz = 0, pr = 0.3;
  const top = [];
  for (let i = 1; i <= N; i++) {
    const t = i / N, x = lean * t * t, z = lean2 * t * t, y = H * t, r = lerp(0.3, 0.16, Math.pow(t, 0.7)) + (i % 2 ? 0.018 : -0.01); // 环纹
    m.cyl(px, py, pz, x, y, z, pr, r, 8, i % 2 ? TR : TR2, { spec: 0.22, colB: i % 2 ? TR3 : TR, cap: i === N });
    px = x; py = y; pz = z; pr = r; top.push([x, y, z]);
  }
  // 叶冠：羽状复叶（中轴 + 两侧下垂小叶）
  const FR = 12 + v * 2, LEN = 2.2 + v * 0.3;
  for (let f = 0; f < FR; f++) {
    const a = f / FR * TAU + rng() * 0.3, up = 0.35 + rng() * 0.55, L = LEN * (0.8 + rng() * 0.35);
    const dx = Math.cos(a), dz = Math.sin(a);
    const dry = rng() < 0.18; // 部分枯黄叶
    const cA = dry ? C('#9a8444') : C('#4a7038'), cB = dry ? C('#b8a058') : C('#7ea24e');
    const pts = []; const segs = 7;
    for (let s = 0; s <= segs; s++) {
      const t = s / segs; const d = L * t, droop = t * t * (1.1 - up * 0.7);
      pts.push([px + dx * d, py + 0.12 + up * L * t * 0.5 - droop * L * 0.5, pz + dz * d]);
    }
    // 中轴
    for (let s = 0; s < segs; s++) { const a0 = pts[s], b0 = pts[s + 1]; m.cyl(a0[0], a0[1], a0[2], b0[0], b0[1], b0[2], 0.045 * (1 - s / segs * 0.7), 0.04 * (1 - (s + 1) / segs * 0.7), 4, mul3(cA, 1.15), { spec: 0.15, cap: false }); }
    // 小叶
    for (let s = 1; s <= segs; s++) {
      const a0 = pts[s - 1], b0 = pts[s]; const t = s / segs; const w = (0.2 + Math.sin(t * Math.PI) * 0.32) * (1 - t * 0.35);
      const sx = dz, sz = -dx; // 垂直于叶轴
      const droopY = -0.16 - t * 0.1;
      const bc = mix3(cA, cB, s / segs);
      for (const sgn of [-1, 1]) {
        // 小叶用菱形双面片（两片近似弯曲）
        const p0 = a0, p1 = [lerp(a0[0], b0[0], 0.5) + sx * sgn * w, lerp(a0[1], b0[1], 0.5) + droopY * w, lerp(a0[2], b0[2], 0.5) + sz * sgn * w];
        const p2 = [b0[0] + sx * sgn * w * 0.55, b0[1] + droopY * w * 0.6, b0[2] + sz * sgn * w * 0.55];
        m.face(p0, p2, p1, p1, mul3(bc, sgn > 0 ? 1.0 : 0.86), 0.12, 0);
        m.face(p2, p0, p1, p1, mul3(bc, sgn > 0 ? 0.8 : 0.68), 0.12, 0);
      }
    }
  }
  // 果穗（椰枣）
  for (let k = 0; k < 3; k++) { const a = rng() * TAU; m.cyl(px, py, pz, px + Math.cos(a) * 0.35, py - 0.35, pz + Math.sin(a) * 0.35, 0.03, 0.025, 4, C('#6a5a34'), { spec: 0.1 }); for (let j = 0; j < 4; j++) m.sph(px + Math.cos(a) * 0.35 + rr2(rng) * 0.12, py - 0.38 - rng() * 0.12, pz + Math.sin(a) * 0.35 + rr2(rng) * 0.12, 0.055, 0.07, 0.055, 5, 3, C('#b4622a'), { spec: 0.35 }); }
  return m.build();
  function rr2(r) { return r() - 0.5; }
}

/* 荒漠柽柳 / 胡杨类阔叶树（多团冠层 + 扭曲树干） */
function makeTamarisk(v) {
  v = v | 0; const rng = mulberry(271 + v * 23); const m = new MB();
  const TR = C('#5a4a3a'), TR2 = C('#3e3228');
  const cols = [[C('#5a6e40'), C('#8a8a4e')], [C('#4e6a44'), C('#7a8a52')], [C('#6e7444'), C('#a09a5a')]][v % 3];
  const sx = (rng() - 0.5) * 0.4, sz = (rng() - 0.5) * 0.4;
  m.cyl(0, -0.2, 0, sx * 0.5, 1.1, sz * 0.5, 0.22, 0.15, 7, TR2, { spec: 0.06, colB: TR });
  m.cyl(sx * 0.5, 1.1, sz * 0.5, sx, 2.0, sz, 0.15, 0.1, 6, TR2, { spec: 0.06, colB: TR });
  for (let i = 0; i < 3; i++) { const a = rng() * TAU; m.cyl(Math.cos(a) * 0.15, 0.15, Math.sin(a) * 0.15, Math.cos(a) * 0.6, -0.18, Math.sin(a) * 0.6, 0.1, 0.035, 5, TR2, { spec: 0.05 }); }
  const lobes = 7 + v * 2;
  for (let i = 0; i < lobes; i++) {
    const a = i / lobes * TAU + rng() * 0.6, R = 0.5 + rng() * 0.75, h = 2.1 + rng() * 0.9;
    const lx = sx + Math.cos(a) * R, lz = sz + Math.sin(a) * R, ly = h;
    m.cyl(sx, 1.9, sz, lx * 0.8, ly - 0.15, lz * 0.8, 0.075, 0.035, 5, TR, { spec: 0.06, cap: false });
    const c0 = mix3(cols[0], cols[1], rng()), c1 = mul3(cols[0], 0.62);
    m.sph(lx, ly, lz, 0.55 + rng() * 0.42, 0.4 + rng() * 0.3, 0.55 + rng() * 0.42, 8, 5, c0, { col2: c1, spec: 0.06 });
    if (rng() < 0.5) m.sph(lx + rr2(rng) * 0.6, ly + 0.25 + rng() * 0.2, lz + rr2(rng) * 0.6, 0.32, 0.26, 0.32, 6, 4, mul3(c0, 1.12), { col2: c0, spec: 0.06 });
  }
  // 冠顶亮色叶团
  m.sph(sx, 3.25 + v * 0.1, sz, 0.72, 0.5, 0.72, 8, 5, mix3(cols[1], cols[0], 0.35), { col2: cols[0], spec: 0.07 });
  return m.build();
  function rr2(r) { return r() - 0.5; }
}

/* 芦苇（绿洲水边） */
function makeReeds(v) {
  v = v | 0; const rng = mulberry(661 + v * 11); const m = new MB();
  const c0 = C('#7a8a4a'), c1 = C('#b0a868'), head = C('#6a4a2e');
  for (let i = 0; i < 14; i++) {
    const a = rng() * TAU, r = rng() * 0.32, x = Math.cos(a) * r, z = Math.sin(a) * r, h = 1.1 + rng() * 0.9, lx = (rng() - 0.5) * 0.35, lz = (rng() - 0.5) * 0.35;
    m.cyl(x, -0.1, z, x + lx, h, z + lz, 0.025, 0.012, 4, mix3(c0, c1, rng()), { spec: 0.1, cap: false });
    if (rng() < 0.55) m.cyl(x + lx * 0.94, h * 0.92, z + lz * 0.94, x + lx, h + 0.16, z + lz, 0.045, 0.035, 5, head, { spec: 0.05 });
  }
  for (let i = 0; i < 8; i++) { const a = i / 8 * TAU + rng(); _ribbon(m, [[Math.cos(a) * 0.06, 0, Math.sin(a) * 0.06], [Math.cos(a) * 0.3, 0.7 + rng() * 0.3, Math.sin(a) * 0.3], [Math.cos(a) * 0.62, 0.8 + rng() * 0.5, Math.sin(a) * 0.62]], [0.03, 0.028, 0.005], mul3(c0, 0.8), c1, 0.08); }
  return m.build();
}

/* ---------- 风蚀岩石 / 巨石（硬朗切面法线 + 层理色带 + 风化棱角） ---------- */
function makeBoulder(seed, colHex, flat) {
  const s = (seed | 0) || 1; const rng = mulberry(s * 7919 + 13);
  const seg = flat ? 12 : 11, rings = flat ? 8 : 8;
  const base = C(colHex || '#8a7260');
  const P = [];
  const o1 = rng() * 50, o2 = rng() * 50, o3 = rng() * 50;
  const lump = flat ? [1.2, 0.5, 1.0] : [1.0 + rng() * 0.35, 0.7 + rng() * 0.3, 1.0 + rng() * 0.35];
  for (let j = 0; j <= rings; j++) {
    const v = j / rings, phi = v * Math.PI;
    for (let i = 0; i <= seg; i++) {
      const th = (i % seg) / seg * TAU;
      const dx = Math.cos(th) * Math.sin(phi), dy = Math.cos(phi), dz = Math.sin(th) * Math.sin(phi);
      // 方向性多频噪声（投影到多个平面，天然无接缝）
      const n1 = simplex(dx * 1.25 + o1, dy * 1.25 + dz * 0.9 + o2);
      const n2 = simplex(dx * 2.7 + dz * 1.6 + o3, dy * 2.7 - dx * 0.8 + o1);
      const n3 = simplex(dx * 5.4 + o2, dz * 5.4 + dy * 3.9 + o3);
      let r = 1 + n1 * 0.30 + n2 * 0.15 + n3 * 0.06;
      // 台地：中段外扩、顶部收窄（风蚀蘑菇 / 方山轮廓）
      if (flat) r *= 1 + 0.26 * Math.pow(Math.max(0, 1 - Math.abs(dy)), 1.6) - 0.16 * Math.max(0, dy);
      let y = dy * r * lump[1];
      if (y < -0.4) { const k = (-0.4 - y); y = -0.4 - k * 0.3; r += k * 0.32; }
      P.push([dx * r * lump[0], y, dz * r * lump[2]]);
    }
  }
  const idx = (i, j) => j * (seg + 1) + (i % seg);
  const F = [];
  for (let j = 0; j < rings; j++) for (let i = 0; i < seg; i++) {
    const a = idx(i, j), b = idx(i, j + 1), c = idx(i + 1, j + 1), d = idx(i + 1, j);
    if (j === 0) F.push([a, c, d]); else if (j === rings - 1) F.push([a, b, d]); else { F.push([a, b, c]); F.push([a, c, d]); }
  }
  // 面片法线（硬朗切面），朝向按面中心校正
  const m = new MB();
  for (const f of F) {
    let A = P[f[0]], B = P[f[1]], Cc = P[f[2]];
    let e1 = [B[0] - A[0], B[1] - A[1], B[2] - A[2]], e2 = [Cc[0] - A[0], Cc[1] - A[1], Cc[2] - A[2]];
    let nn = V3.cross(e1, e2);
    const cx = (A[0] + B[0] + Cc[0]) / 3, cy = (A[1] + B[1] + Cc[1]) / 3, cz = (A[2] + B[2] + Cc[2]) / 3;
    if (nn[0] * cx + nn[1] * cy + nn[2] * cz < 0) { const t = B; B = Cc; Cc = t; nn = [-nn[0], -nn[1], -nn[2]]; }
    const nl = Math.hypot(nn[0], nn[1], nn[2]) || 1; nn = [nn[0] / nl, nn[1] / nl, nn[2] / nl];
    // 颜色：层理色带（随高度波动）+ 每面轻微色差 + 顶面晒白 / 底面偏暗
    const w = simplex(cy * 2.6 + o1, o3 * 0.1 + cx * 0.7);
    const band = 0.5 + 0.5 * Math.sin(cy * 10.5 + w * 2.6 + o2 * 0.2);
    const band2 = 0.5 + 0.5 * Math.sin(cy * 27.0 + w * 4.0 + o1 * 0.3);
    const up = clamp(nn[1] * 0.5 + 0.5, 0, 1);
    const jit = 0.9 + (Math.sin(f[0] * 12.9898 + f[2] * 78.233) * 0.5 + 0.5) * 0.2;
    let k = (0.7 + band * 0.2 + band2 * 0.08 + up * 0.18) * jit;
    let col = mul3(base, k);
    col[0] *= 0.97 + band * 0.12; col[2] *= 1.08 - band * 0.16;
    if (flat && nn[1] > 0.55) col = mix3(col, mul3(base, 1.3), 0.45);
    if (cy < -0.15) col = mul3(col, 0.72);
    // 用面法线绘制（三角三个顶点同法线）
    const sp = 0.05 + (1 - band) * 0.04;
    const va = m.vert(A[0], A[1], A[2], nn[0], nn[1], nn[2], col, sp, 0), vb = m.vert(B[0], B[1], B[2], nn[0], nn[1], nn[2], col, sp, 0), vc = m.vert(Cc[0], Cc[1], Cc[2], nn[0], nn[1], nn[2], col, sp, 0);
    m.tri(va, vb, vc);
  }
  const mesh = m.build(); mesh.radius = 1.0;
  return mesh;
}

/* =====================================================================
 *  04m-2 地表细节扩展：针叶松 / 羽状阔叶树 / 野花 / 茂密草丛 / 灌木 / 碎石
 *  （供 04z Foliage 实例化系统批量绘制）
 * ===================================================================== */
/* 松针叶簇：沿枝条方向的椭球针叶团 + 抖散轮廓，形成羽状、不规则的针叶质感 */
function _needleClump(m, x, y, z, rx, ry, rz, yaw, colA, colB, rng) {
  const f0 = m.nv;
  m.sph(x, y, z, rx, ry, rz, 7, 4, colA, { col2: colB, spec: 0.04 });
  const c = Math.cos(yaw), s = Math.sin(yaw);
  for (let q = f0; q < m.nv; q++) {
    const j = 0.74 + rng() * 0.52;
    const px = (m.p[q * 3] - x) * j, py = (m.p[q * 3 + 1] - y) * j, pz = (m.p[q * 3 + 2] - z) * j;
    m.p[q * 3] = x + px * c + pz * s; m.p[q * 3 + 1] = y + py; m.p[q * 3 + 2] = z - px * s + pz * c;
    const nx = m.n[q * 3] * j, ny = m.n[q * 3 + 1] * j, nz = m.n[q * 3 + 2] * j; const l = Math.hypot(nx, ny, nz) || 1;
    m.n[q * 3] = (nx * c + nz * s) / l; m.n[q * 3 + 1] = ny / l; m.n[q * 3 + 2] = (-nx * s + nz * c) / l;
  }
}

/* 针叶松（云杉 / 冷杉类）：笔直树干 + 层层轮生枝 + 锥形针叶冠，高 9–13 m */
function makePine(v) {
  v = v | 0; const rng = mulberry(1301 + v * 41); const m = new MB();
  const H = 9.2 + v * 1.5 + rng() * 0.6;
  const BARK = C('#6a5138'), BARK_D = C('#403022'), BARK_L = C('#8f7450');
  const G0 = C('#1f3a1c'), G1 = C('#35602a'), G2 = C('#5a8a34'), G3 = C('#93b24c'), G4 = C('#c2cc74');
  // 树干：分段 + 轻微弯曲 + 逐段变细
  const NS = 7; let x = 0, z = 0, y = -0.4; const lean = (rng() - 0.5) * 0.8, lean2 = (rng() - 0.5) * 0.8;
  const trunkAt = [[0, 0, 0]];
  for (let s = 0; s <= NS; s++) {
    const t = s / NS; const nx = lean * t * t * 0.55 + Math.sin(t * 2.6 + v) * 0.1 * t, nz = lean2 * t * t * 0.55 + Math.cos(t * 2.1 + v * 1.7) * 0.1 * t, ny = -0.4 + (H + 0.4) * t;
    const r0 = lerp(0.30 + v * 0.03, 0.045, Math.pow(t, 0.85));
    if (s > 0) m.cyl(x, y, z, nx, ny, nz, lerp(0.30 + v * 0.03, 0.045, Math.pow((s - 1) / NS, 0.85)), r0, 7, s % 2 ? BARK : BARK_D, { colB: s % 2 ? BARK_D : BARK_L, spec: 0.05, cap: s === NS });
    x = nx; z = nz; y = ny; trunkAt.push([x, y, z]);
  }
  for (let i = 0; i < 4; i++) { const a = i / 4 * TAU + rng(); m.cyl(Math.cos(a) * 0.16, 0.25, Math.sin(a) * 0.16, Math.cos(a) * 0.66, -0.24, Math.sin(a) * 0.66, 0.13, 0.03, 5, BARK_D, { spec: 0.05 }); }
  const at = (t) => { const f = t * NS, i = Math.min(NS - 1, Math.floor(f)), k = f - i; return [lerp(trunkAt[i][0], trunkAt[i + 1][0], k), lerp(trunkAt[i][1], trunkAt[i + 1][1], k), lerp(trunkAt[i][2], trunkAt[i + 1][2], k)]; };
  // 轮生枝：自下而上（约 15 层），枝长随高度递减 → 锥形树冠
  const WH = 15 + v;
  const crown0 = 0.16;                                  // 树冠从 16% 高度开始
  for (let w = 0; w < WH; w++) {
    const t = w / (WH - 1), ty = crown0 + t * (0.985 - crown0);
    const [tx, tyy, tz] = at(ty);
    const n = Math.round(lerp(6, 3, t)); const baseLen = lerp(3.3, 0.45, Math.pow(t, 0.8)) * (0.82 + rng() * 0.34) * (H / 11);
    const a0 = rng() * TAU;
    for (let b = 0; b < n; b++) {
      const a = a0 + b / n * TAU + (rng() - 0.5) * 0.45, dx = Math.cos(a), dz = Math.sin(a), len = baseLen * (0.72 + rng() * 0.5);
      const droop = lerp(0.42, 0.04, t) * (0.7 + rng() * 0.6);         // 下部枝条明显下垂
      const ex = tx + dx * len, ez = tz + dz * len, ey = tyy - droop * len * 0.9 + len * 0.22;
      if (t < 0.10 && rng() < 0.5) { m.cyl(tx, tyy, tz, ex, ey + 0.15, ez, 0.05, 0.012, 4, BARK_D, { spec: 0.05, cap: false }); continue; } // 冠下枯枝
      m.cyl(tx, tyy, tz, ex, ey, ez, 0.07 * (1 - t * 0.45), 0.02, 5, BARK_D, { spec: 0.05, cap: false, colB: BARK });
      // 沿枝 4 簇针叶：向梢端逐渐收小，外缘更亮（受光）
      const yaw = Math.atan2(dx, dz);
      for (let k = 0; k < 4; k++) {
        const u = 0.36 + k * 0.215, px = lerp(tx, ex, u) + (k % 2 ? 1 : -1) * dz * len * 0.07, pz = lerp(tz, ez, u) - (k % 2 ? 1 : -1) * dx * len * 0.07, py = lerp(tyy, ey, u) + 0.10 * (1 - u) + 0.05;
        const sz = len * lerp(0.34, 0.21, k) * (0.82 + rng() * 0.36);
        const lit = clamp(0.35 + t * 0.55 + k * 0.12, 0, 1);
        const cA = mix3(mul3(G0, 0.9), G1, clamp(t * 1.1 + 0.1, 0, 1)), cB = mix3(G2, k >= 2 ? G4 : G3, clamp(t * 0.75 + k * 0.08 + rng() * 0.2, 0, 1));
        _needleClump(m, px, py, pz, sz, sz * 0.46, sz * 0.5, yaw + (k % 2 ? 0.5 : -0.3), mul3(mix3(cA, cB, 0.25 + lit * 0.3), 0.92), cB, rng);
      }
    }
  }
  // 树顶尖梢（三层递减的锥簇）
  const tp = trunkAt[NS];
  for (let k = 0; k < 3; k++) _needleClump(m, tp[0], tp[1] + 0.05 + k * 0.34, tp[2], 0.44 - k * 0.11, 0.62 - k * 0.16, 0.44 - k * 0.11, k * 1.1, mix3(G2, G3, 0.3 + k * 0.25), mix3(G3, G4, 0.3 + k * 0.2), rng);
  return m.build();
}

/* 羽状阔叶树（胡杨 / 旱柳类）：多主枝 + 细碎叶簇 + 随风飘动的叶片（替换旧版“棒棒糖”柽柳） */
function makeTamarisk(v) {
  v = v | 0; const rng = mulberry(271 + v * 23); const m = new MB();
  const TR = C('#6a5440'), TR2 = C('#3e3228'), TR3 = C('#8a7052');
  const cols = [[C('#3f6a30'), C('#78a048'), C('#a8c060')], [C('#35602e'), C('#6a9644'), C('#9ab858')], [C('#4d6e2e'), C('#8a9e42'), C('#c0c064')]][v % 3];
  const H = 3.4 + v * 0.45;                       // 主干高
  const sx = (rng() - 0.5) * 0.5, sz = (rng() - 0.5) * 0.5;
  // 主干（三段，带树皮色差）
  m.cyl(0, -0.3, 0, sx * 0.3, H * 0.35, sz * 0.3, 0.30, 0.22, 8, TR2, { spec: 0.06, colB: TR });
  m.cyl(sx * 0.3, H * 0.35, sz * 0.3, sx * 0.7, H * 0.68, sz * 0.7, 0.22, 0.16, 7, TR2, { spec: 0.06, colB: TR3 });
  m.cyl(sx * 0.7, H * 0.68, sz * 0.7, sx, H, sz, 0.16, 0.11, 6, TR, { spec: 0.06, colB: TR3 });
  for (let i = 0; i < 4; i++) { const a = i / 4 * TAU + rng(); m.cyl(Math.cos(a) * 0.2, 0.2, Math.sin(a) * 0.2, Math.cos(a) * 0.72, -0.2, Math.sin(a) * 0.72, 0.13, 0.04, 5, TR2, { spec: 0.05 }); }
  // 主枝：5–7 根从主干分叉向外上方伸展
  const NB = 6 + v;
  const tips = [];
  for (let b = 0; b < NB; b++) {
    const a = b / NB * TAU + rng() * 0.7, spread = 1.1 + rng() * 1.15, rise = 1.5 + rng() * 1.5;
    const bx = sx + Math.cos(a) * spread, bz = sz + Math.sin(a) * spread, by = H * 0.72 + rise;
    const mx = sx + Math.cos(a) * spread * 0.45, mz = sz + Math.sin(a) * spread * 0.45, my = H * 0.72 + rise * 0.55;
    m.cyl(sx, H * 0.72, sz, mx, my, mz, 0.10, 0.065, 6, TR, { spec: 0.06, cap: false, colB: TR3 });
    m.cyl(mx, my, mz, bx, by, bz, 0.065, 0.03, 5, TR, { spec: 0.06, cap: false, colB: TR3 });
    tips.push([mx, my, mz, bx, by, bz, a]);
  }
  // 叶簇：每个枝梢周围若干扁平叶团（外亮内暗），外加风摆叶片
  for (const [mx, my, mz, bx, by, bz, a] of tips) {
    for (let k = 0; k < 5; k++) {
      const u = 0.45 + k * 0.16, px = lerp(mx, bx, u) + (rng() - 0.5) * 1.0, pz = lerp(mz, bz, u) + (rng() - 0.5) * 1.0, py = lerp(my, by, u) + (rng() - 0.3) * 0.5;
      const r = 0.42 + rng() * 0.42;
      const c0 = mix3(mul3(cols[0], 0.86), cols[1], rng()), c1 = mul3(cols[0], 0.66);
      const f0 = m.nv;
      m.sph(px, py, pz, r * 1.25, r * 0.62, r * 1.05, 7, 4, c0, { col2: c1, spec: 0.05 });
      // 抖散法线/顶点，打破球形感
      for (let q = f0; q < m.nv; q++) { const j = 0.82 + rng() * 0.36; m.p[q * 3] = px + (m.p[q * 3] - px) * j; m.p[q * 3 + 1] = py + (m.p[q * 3 + 1] - py) * j; m.p[q * 3 + 2] = pz + (m.p[q * 3 + 2] - pz) * j; }
    }
    // 风摆叶片：向外下垂的细长羽叶（vU.x<-0.5 触发风摆）
    for (let k = 0; k < 7; k++) {
      const ang = a + (rng() - 0.5) * 2.4, L = 0.7 + rng() * 0.9, h = 0.35 + rng() * 0.8;
      const ox = bx + (rng() - 0.5) * 0.8, oz = bz + (rng() - 0.5) * 0.8, oy = by + (rng() - 0.4) * 0.6;
      const dx = Math.cos(ang), dz = Math.sin(ang);
      const cA = mul3(cols[1], 0.9 + rng() * 0.25), cB = mix3(cols[1], cols[2], 0.35 + rng() * 0.5);
      _ribbon(m, [[ox, oy, oz], [ox + dx * L * 0.5, oy + h * 0.55 - L * 0.1, oz + dz * L * 0.5], [ox + dx * L, oy - L * 0.38 + h * 0.2, oz + dz * L]], [0.10, 0.17, 0.03], cA, cB, 0.07);
    }
  }
  // 冠顶亮叶
  m.sph(sx, H + 2.35 + v * 0.1, sz, 0.85, 0.6, 0.85, 8, 4, mix3(cols[1], cols[2], 0.4), { col2: cols[0], spec: 0.05 });
  return m.build();
}

/* 野花丛（3 色变体）：细茎 + 交叉花瓣 + 花蕊，随风轻摆 */
function makeWildflower(v) {
  v = v | 0; const rng = mulberry(701 + v * 37); const m = new MB();
  // 0 明黄雏菊 · 1 淡紫矢车菊 · 2 橙红罂粟 · 3 白色星花
  const PAL = [[C('#f6d23a'), C('#ffe98a'), C('#8a5a1a')], [C('#9d7ae0'), C('#d0b8ff'), C('#f0e070')], [C('#e8642a'), C('#ffb060'), C('#3a2414')], [C('#f4f0e4'), C('#ffffff'), C('#f0c840')]];
  const P = PAL[v % 4]; const STEM = C('#4e7a34'), LEAF = C('#6a9a44');
  const n = 7 + Math.floor(rng() * 4);
  for (let i = 0; i < n; i++) {
    const a = rng() * TAU, r = 0.04 + rng() * 0.3, bx = Math.cos(a) * r, bz = Math.sin(a) * r, h = 0.26 + rng() * 0.32, lean = (rng() - 0.5) * 0.22;
    const tx = bx + Math.cos(a) * lean + (rng() - 0.5) * 0.1, tz = bz + Math.sin(a) * lean + (rng() - 0.5) * 0.1;
    // 茎（风摆权重）
    _ribbon(m, [[bx, 0, bz], [(bx + tx) * 0.5, h * 0.55, (bz + tz) * 0.5], [tx, h, tz]], [0.018, 0.014, 0.010], mul3(STEM, 0.8), STEM, 0.06);
    // 花瓣：2–3 片交叉的菱形面片 + 小色环
    const pr = 0.055 + rng() * 0.045, tilt = 0.5 + rng() * 0.6, yaw0 = rng() * TAU;
    for (let k = 0; k < 2; k++) {
      const ya = yaw0 + k * Math.PI / 2, cx = Math.cos(ya), cz = Math.sin(ya);
      const c0 = k ? P[1] : P[0], c1 = k ? P[0] : P[1];
      m.face([tx - cx * pr, h + 0.01, tz - cz * pr], [tx + cx * pr, h + 0.01 + 0, tz + cz * pr], [tx + cz * pr * tilt, h + pr * 0.95, tz - cx * pr * tilt], [tx - cz * pr * tilt, h + pr * 0.95, tz + cx * pr * tilt], c0, 0.15, 0.06, [[-2.0, 0], [-1.6, 0], [-1.4, 0], [-1.0, 0]]);
      m.face([tx + cx * pr, h + 0.01, tz + cz * pr], [tx - cx * pr, h + 0.01, tz - cz * pr], [tx - cz * pr * tilt, h + pr * 0.95, tz + cx * pr * tilt], [tx + cz * pr * tilt, h + pr * 0.95, tz - cx * pr * tilt], c1, 0.15, 0.06, [[-1.6, 0], [-2.0, 0], [-1.0, 0], [-1.4, 0]]);
    }
    m.sph(tx, h + pr * 0.55, tz, pr * 0.36, pr * 0.22, pr * 0.36, 5, 2, P[2], { spec: 0.15, emit: 0.04 });
    // 叶片
    if (rng() < 0.7) { const la = rng() * TAU; _ribbon(m, [[bx, 0.04, bz], [bx + Math.cos(la) * 0.12, 0.10 + rng() * 0.06, bz + Math.sin(la) * 0.12], [bx + Math.cos(la) * 0.22, 0.14 + rng() * 0.08, bz + Math.sin(la) * 0.22]], [0.035, 0.045, 0.008], mul3(LEAF, 0.8), LEAF, 0.07); }
  }
  return m.build();
}

/* 茂密草丛（绿洲 / 草甸）：更密更多的叶片 + 稀疏抽穗 */
function makeGrassLush(v) {
  v = v | 0; const rng = mulberry(313 + v * 17); const m = new MB();
  const cols = [[C('#4a7a32'), C('#8fc058')], [C('#3f7030'), C('#7ab04e')], [C('#5a8a36'), C('#b0c868')], [C('#356a32'), C('#6aa850')], [C('#6a8a3a'), C('#c8c070')]][v % 5];
  const blades = 20 + v * 2;
  for (let i = 0; i < blades; i++) {
    const a = rng() * TAU, r0 = 0.03 + rng() * 0.26, h = 0.26 + rng() * 0.36, lean = 0.14 + rng() * 0.34;
    const bx = Math.cos(a) * r0, bz = Math.sin(a) * r0, tx = bx + Math.cos(a) * lean, tz = bz + Math.sin(a) * lean;
    const mx2 = bx + Math.cos(a) * lean * 0.35, mz2 = bz + Math.sin(a) * lean * 0.35;
    const col = mix3(cols[0], cols[1], rng() * 0.9), w = 0.020 + rng() * 0.014;
    _ribbon(m, [[bx, 0, bz], [mx2, h * 0.58, mz2], [tx, h, tz]], [w, w * 0.82, 0.003], mul3(col, 0.62), col, 0.09, 1);
    if (i % 9 === 3) { // 细小的草穗
      const c = mix3(cols[1], C('#e0d29a'), 0.6); m.sph(tx, h + 0.045, tz, 0.016, 0.055, 0.016, 4, 2, c, { spec: 0.05 });
    }
  }
  return m.build();
}

/* 茂盛灌木（绿色叶团 + 细枝），供草甸 / 林地散布 */
function makeBush(v) {
  v = v | 0; const rng = mulberry(881 + v * 31); const m = new MB();
  const cols = [[C('#35602c'), C('#6a9a44'), C('#a2c060')], [C('#2e5a30'), C('#5a8e48'), C('#8eb862')], [C('#48682a'), C('#8a9e42'), C('#c2c264')], [C('#3a6234'), C('#5f924a'), C('#86b25c')]][v % 4];
  const n = 11 + v * 2;
  for (let i = 0; i < n; i++) {
    const a = i / n * TAU + rng() * 0.6, rad = 0.14 + rng() * 0.52, h = 0.34 + rng() * 0.56;
    const lx = Math.cos(a) * rad, lz = Math.sin(a) * rad;
    m.cyl(0, -0.05, 0, lx * 0.7, h * 0.72, lz * 0.7, 0.035, 0.014, 4, C('#4a3a26'), { spec: 0.05, cap: false });
    const r = 0.26 + rng() * 0.26, c0 = mix3(cols[0], cols[1], rng()), c1 = mul3(cols[0], 0.66);
    const f0 = m.nv;
    m.sph(lx, h, lz, r * 1.15, r * 0.86, r * 1.08, 7, 4, c0, { col2: c1, spec: 0.05 });
    for (let q = f0; q < m.nv; q++) { const j = 0.82 + rng() * 0.36; m.p[q * 3] = lx + (m.p[q * 3] - lx) * j; m.p[q * 3 + 1] = h + (m.p[q * 3 + 1] - h) * j; m.p[q * 3 + 2] = lz + (m.p[q * 3 + 2] - lz) * j; }
  }
  for (let i = 0; i < 16; i++) { // 外层亮叶
    const a = rng() * TAU, rad = 0.3 + rng() * 0.5, h = 0.45 + rng() * 0.6; const c0 = mix3(cols[1], cols[2], rng());
    m.sph(Math.cos(a) * rad, h, Math.sin(a) * rad, 0.12 + rng() * 0.1, 0.07 + rng() * 0.05, 0.12 + rng() * 0.1, 5, 3, c0, { col2: cols[1], spec: 0.06 });
  }
  for (let i = 0; i < 8; i++) { const a = i / 8 * TAU + rng() * 0.6; _ribbon(m, [[Math.cos(a) * 0.08, 0.02, Math.sin(a) * 0.08], [Math.cos(a) * 0.36, 0.3 + rng() * 0.2, Math.sin(a) * 0.36], [Math.cos(a) * 0.58, 0.3 + rng() * 0.3, Math.sin(a) * 0.58]], [0.04, 0.035, 0.006], mul3(cols[0], 0.82), cols[1], 0.07); }
  return m.build();
}

/* 小碎石堆（3 块石头，低矮，可被实例化大量散布） */
function makePebbles(seed) {
  const s0 = (seed | 0) || 1; const rng = mulberry(s0 * 613 + 7); const m = new MB();
  const cols = ['#8a7a68', '#9c8a74', '#6e6258', '#a8947c'].map(h => C(h));
  const n = 3 + Math.floor(rng() * 3);
  for (let i = 0; i < n; i++) {
    const a = rng() * TAU, r = i === 0 ? 0 : 0.16 + rng() * 0.32, sz = i === 0 ? 0.22 + rng() * 0.12 : 0.08 + rng() * 0.12;
    const col = cols[Math.floor(rng() * cols.length)];
    const f0 = m.nv;
    m.sph(Math.cos(a) * r, sz * 0.42, Math.sin(a) * r, sz * 1.25, sz * 0.8, sz * 1.05, 6, 4, col, { col2: mul3(col, 0.72), spec: 0.06 });
    for (let q = f0; q < m.nv; q++) { const j = 0.78 + rng() * 0.44; m.p[q * 3] = Math.cos(a) * r + (m.p[q * 3] - Math.cos(a) * r) * j; m.p[q * 3 + 2] = Math.sin(a) * r + (m.p[q * 3 + 2] - Math.sin(a) * r) * j; }
  }
  return m.build();
}
