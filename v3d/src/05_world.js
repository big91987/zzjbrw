/* =====================================================================
 *  05 世界：640m × 440m 的荒野高度场、地貌着色、道路、地点与布景
 * ===================================================================== */
const TS = 10;                     // 一个“原版图块” = 10 米
const POI = {
  lado: { x: 100, z: 330, r: 46, name: '拉多镇', h: 2.2 },
  cave: { x: 220, z: 380, r: 34, name: '拉多南洞', h: 3.5 },
  bobu: { x: 420, z: 240, r: 46, name: '波布镇', h: 2.6 },
  fort: { x: 560, z: 86, r: 40, name: '匪帮据点', h: 5.0 },
  pass: { x: 305, z: 200, r: 26, name: '山口', h: 3.0 },
  shark: { x: 500, z: 342, r: 70, name: '大沙漠', h: 1.6 },
};
/* 道路折线（世界坐标 x,z），与 2D 版的铺路一致 */
const ROADS = [
  [[100, 330], [140, 336], [180, 356], [220, 380]],                     // 拉多 → 南洞
  [[100, 330], [150, 300], [200, 262], [250, 222], [285, 200], [325, 200]], // 拉多 → 山口
  [[325, 200], [360, 210], [390, 226], [420, 240]],                     // 山口 → 波布
  [[420, 240], [460, 210], [500, 160], [535, 115], [560, 90]],          // 波布 → 据点
  [[420, 240], [450, 270], [480, 310], [500, 342]],                     // 波布 → 大沙漠
];
const Water = { x: 200, z: 150, rx: 42, rz: 26, y: 0 };   // 小绿洲湖（西侧低地）

const World = {
  nx: 0, nz: 0, cell: 4, h: null, type: null, road: null, W: 640, H: 440,
  mesh: null, colliders: [], props: [], buildings: [], npcs: [], chests: [], gates: [], marks: {},
  /* ---------- 地形函数 ---------- */
  rawH(x, z) {
    const cx = x - 320, cz = z - 220;
    // 基础起伏
    let h = 1.2 + fbm2(x / 110, z / 110, 3, 2, .5) * 3.2 + simplex(x / 37, z / 37) * 0.9;
    // 沙漠东南：波状沙丘（正弦脊线 + 噪声）
    const dsh = Math.hypot((x - 500) / 120, (z - 342) / 95);
    const duneM = sstep(1.15, 0.45, dsh);
    if (duneM > 0) { const dn = Math.sin((x * 0.8 + z * 0.55) * 0.11 + simplex(x / 60, z / 60) * 2.2); h += (dn * 0.5 + 0.5) * 4.2 * duneM * duneM - 1.2 * duneM; }
    // 中央山脉（x 290..325），山口留缺口
    let ridge = 0;
    const rx = Math.abs(x - 305);
    if (rx < 26) {
      const gap = sstep(14, 44, Math.abs(z - 200));        // 山口处高度归零
      ridge = (1 - rx / 26) * gap;
      ridge = Math.pow(ridge, 1.3) * (26 + fbm2(x / 22 + 7, z / 22, 3, 2, .5) * 15 + Math.pow(1 - rx / 26, 0.5) * gap * 8);
      if (rx < 9 && gap > 0.6) h += ridge * 0.55 + (hash2(x | 0, z | 0) & 15) * 0.12; else h += ridge;
    }
    // 边界山脉
    const ed = Math.min(x, z, this.W - x, this.H - z);
    if (ed < 80) { const e = sstep(80, 8, ed); h += Math.pow(e, 1.6) * (34 + fbm2(x / 30, z / 30, 3, 2, .5) * 22); }
    // 西侧小石丘
    const hn = fbm2(x / 52 + 40, z / 52 + 11, 3, 2, .5);
    if (hn > 0.22) { const e = sstep(0.22, 0.5, hn); h += e * e * 9; }
    return h;
  },
  /* 道路距离（点到折线的最短距离） */
  roadDist(x, z) {
    let best = 1e9;
    for (const r of ROADS) for (let i = 0; i < r.length - 1; i++) {
      const ax = r[i][0], az = r[i][1], bx = r[i + 1][0], bz = r[i + 1][1];
      const dx = bx - ax, dz = bz - az, t = clamp(((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz), 0, 1);
      const d = Math.hypot(x - ax - dx * t, z - az - dz * t); if (d < best) best = d;
    }
    return best;
  },
  gen() {
    const nx = this.nx = Math.round(this.W / this.cell) + 1, nz = this.nz = Math.round(this.H / this.cell) + 1;
    const h = this.h = new Float32Array(nx * nz), type = this.type = new Uint8Array(nx * nz), road = this.road = new Float32Array(nx * nz);
    // 1) 原始高度
    for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) h[j * nx + i] = this.rawH(i * this.cell, j * this.cell);
    // 2) 地点平台：平滑压平
    const poiList = Object.values(POI);
    for (const p of poiList) {
      for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) {
        const x = i * this.cell, z = j * this.cell, d = Math.hypot(x - p.x, z - p.z);
        if (d > p.r + 26) continue;
        const k = sstep(p.r + 26, p.r * 0.72, d); h[j * nx + i] = lerp(h[j * nx + i], p.h, k);
      }
    }
    // 3) 道路走廊压平（先求道路距离，再做一次平滑）
    for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) road[j * nx + i] = this.roadDist(i * this.cell, j * this.cell);
    // 把道路高度改成沿路线的平滑值：对每个格取附近低权平均
    const h2 = new Float32Array(h);
    for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) {
      const d = road[j * nx + i]; if (d > 14) continue;
      // 用 3 格半径的加权均值（权重只取道路附近的点）
      let s = 0, w = 0;
      for (let dj = -3; dj <= 3; dj++) for (let di = -3; di <= 3; di++) {
        const ii = i + di, jj = j + dj; if (ii < 0 || jj < 0 || ii >= nx || jj >= nz) continue;
        const ww = road[jj * nx + ii] < 16 ? 1 : 0.25; s += h[jj * nx + ii] * ww; w += ww;
      }
      const k = sstep(12, 3.5, d);
      h2[j * nx + i] = lerp(h[j * nx + i], s / w, k * 0.85);
    }
    h.set(h2);
    // 3.5) 绿洲盆地：以中心高度定水面，再挖出碗形湖床
    { const ci = Math.round(Water.x / this.cell), cj = Math.round(Water.z / this.cell); Water.y = h[cj * nx + ci] - 0.45;
      for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) {
        const x = i * this.cell, z = j * this.cell, r = Math.sqrt(Math.pow((x - Water.x) / (Water.rx * 1.25), 2) + Math.pow((z - Water.z) / (Water.rz * 1.3), 2));
        if (r > 1.15) continue; const k = sstep(1.15, 0.5, r); h[j * nx + i] = lerp(h[j * nx + i], Water.y - 1.9 * (1 - r * 0.75), k);
      } }
    for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) {
      const x = i * this.cell, z = j * this.cell, hh = h[j * nx + i], rd = road[j * nx + i]; let t = 0;
      const wd = Math.pow((x - Water.x) / Water.rx, 2) + Math.pow((z - Water.z) / Water.rz, 2) + simplex(x / 23, z / 23) * 0.16;
      if (hh < Water.y - 0.05 && wd < 1.5) t = 1;
      else if (rd < 4.2 && hh < 14) t = 2;
      else if (wd < 1.05) t = 3;
      else if (hh > 13) t = 4;
      const nn = fbm2(x / 64 + 3, z / 64 + 9, 2, 2, .5);
      if (t === 0 && nn > 0.14 && hh < 9) t = 5;
      if (t === 0) { const dn = Math.hypot((x - 500) / 130, (z - 342) / 100); if (dn < 1.12) t = 6; }
      type[j * nx + i] = t;
    }
    // 5) 网格
    this.buildMesh();
  },
  roadDist2(x, z) { return this.roadDist(x, z); },
  /* 网格采样高度 / 法线 / 类型 */
  heightAt(x, z) {
    const c = this.cell, fx = clamp(x / c, 0, this.nx - 1.001), fz = clamp(z / c, 0, this.nz - 1.001);
    const i = Math.floor(fx), j = Math.floor(fz), tx = fx - i, tz = fz - j, nx = this.nx, h = this.h;
    const a = h[j * nx + i], b = h[j * nx + i + 1], d = h[(j + 1) * nx + i], e = h[(j + 1) * nx + i + 1];
    return lerp(lerp(a, b, tx), lerp(d, e, tx), tz);
  },
  normalAt(x, z, o) {
    const e = 1.5, hl = this.heightAt(x - e, z), hr = this.heightAt(x + e, z), hd = this.heightAt(x, z - e), hu = this.heightAt(x, z + e);
    o = o || []; const nx = hl - hr, ny = 2 * e, nz = hd - hu, l = Math.hypot(nx, ny, nz) || 1; o[0] = nx / l; o[1] = ny / l; o[2] = nz / l; return o;
  },
  typeAt(x, z) { const i = clamp(Math.round(x / this.cell), 0, this.nx - 1), j = clamp(Math.round(z / this.cell), 0, this.nz - 1); return this.type[j * this.nx + i]; },
  slopeAt(x, z) { const n = this.normalAt(x, z, [0, 0, 0]); return 1 - n[1]; },
  /* 地表是否可行驶：水、陡坡、出界不可 */
  drivable(x, z) {
    if (x < 8 || z < 8 || x > this.W - 8 || z > this.H - 8) return false;
    const hh = this.heightAt(x, z);
    if (hh < Water.y + 0.25) return false;
    if (this.slopeAt(x, z) > 0.42) return false;
    return true;
  },
  /* 地表着色：按位置/高度/坡度/道路距离平滑混合（顶点共享，无块状接缝） */
  groundColorAt(x, z, hh, slope, rd, out) {
    const n = fbm2(x / 19, z / 19, 2, 2, .5) * 0.5 + 0.5, n2 = simplex(x / 6.5, z / 6.5) * 0.5 + 0.5, n3 = fbm2(x / 47 + 11, z / 47 - 3, 2, 2, .5) * 0.5 + 0.5;
    let r, g, b;
    // 沙地底色
    const t1 = clamp(n * 0.75 + n3 * 0.25, 0, 1);
    r = lerp(0.78, 0.66, t1); g = lerp(0.56, 0.43, t1); b = lerp(0.30, 0.21, t1);
    // 草地 / 灌木
    const grassK = sstep(0.08, 0.2, fbm2(x / 64 + 3, z / 64 + 9, 2, 2, .5)) * (1 - sstep(6, 12, hh)) * (0.6 + 0.4 * n2);
    if (grassK > 0) { const gr = lerp(0.34, 0.46, n2), gg = lerp(0.36, 0.46, t1), gb = lerp(0.16, 0.24, t1); r = lerp(r, gr, grassK * 0.8); g = lerp(g, gg, grassK * 0.8); b = lerp(b, gb, grassK * 0.8); }
    // 沙丘：更亮的金色
    const dn = Math.hypot((x - 500) / 130, (z - 342) / 100); const duneK = sstep(1.1, 0.55, dn) * (0.7 + 0.3 * n);
    if (duneK > 0) { r = lerp(r, lerp(0.82, 0.9, n), duneK); g = lerp(g, lerp(0.56, 0.68, n), duneK); b = lerp(b, lerp(0.28, 0.4, n), duneK); }
    // 湖岸：潮湿的深色土
    const wd = Math.sqrt(Math.pow((x - Water.x) / (Water.rx * 1.2), 2) + Math.pow((z - Water.z) / (Water.rz * 1.25), 2));
    const shoreK = sstep(1.12, 0.82, wd) * sstep(Water.y + 2.6, Water.y + 0.2, hh);
    if (shoreK > 0) { r = lerp(r, 0.42, shoreK * 0.75); g = lerp(g, 0.40, shoreK * 0.75); b = lerp(b, 0.22, shoreK * 0.75); }
    // 道路：压实的土路
    const roadK = sstep(5.4, 3.6, rd) * (0.85 + 0.15 * n2);
    if (roadK > 0) { r = lerp(r, lerp(0.5, 0.58, n2), roadK); g = lerp(g, lerp(0.4, 0.47, n2), roadK); b = lerp(b, lerp(0.29, 0.35, n2), roadK); }
    // 岩石 / 高山
    const rockK = clamp(sstep(0.22, 0.42, slope) + sstep(12, 20, hh) * 0.85, 0, 1);
    if (rockK > 0) { const rr = lerp(0.42, 0.62, n3), rg = lerp(0.30, 0.44, n3), rb = lerp(0.24, 0.34, n3); r = lerp(r, rr, rockK); g = lerp(g, rg, rockK); b = lerp(b, rb, rockK); }
    if (hh > 26) { const k = sstep(26, 48, hh) * 0.6; r = lerp(r, 0.72, k); g = lerp(g, 0.6, k); b = lerp(b, 0.48, k); }
    // 水下更深更暗
    if (hh < Water.y + 0.3) { const k = sstep(Water.y + 0.3, Water.y - 1.5, hh); r = lerp(r, 0.2, k); g = lerp(g, 0.24, k); b = lerp(b, 0.2, k); }
    const k2 = 0.86 + n2 * 0.28;
    out[0] = Math.pow(clamp(r * k2, 0, 1), 2.2); out[1] = Math.pow(clamp(g * k2, 0, 1), 2.2); out[2] = Math.pow(clamp(b * k2, 0, 1), 2.2);
  },
  buildMesh() {
    const nx = this.nx, nz = this.nz, c = this.cell, mb = new MB(), col = [0, 0, 0];
    const vid = new Int32Array(nx * nz);
    for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) {
      const x = i * c, z = j * c, hh = this.h[j * nx + i];
      const hl = this.h[j * nx + Math.max(0, i - 1)], hr = this.h[j * nx + Math.min(nx - 1, i + 1)], hd = this.h[Math.max(0, j - 1) * nx + i], hu = this.h[Math.min(nz - 1, j + 1) * nx + i];
      const nxv = hl - hr, nyv = 2 * c, nzv = hd - hu; const slope = 1 - nyv / Math.hypot(nxv, nyv, nzv);
      this.groundColorAt(x, z, hh, slope, this.road[j * nx + i], col);
      vid[j * nx + i] = mb.vert(x, hh, z, nxv, nyv, nzv, col, 0.04, 0, 0, 0);
    }
    for (let j = 0; j < nz - 1; j++) for (let i = 0; i < nx - 1; i++) {
      const a = vid[j * nx + i], b = vid[j * nx + i + 1], d = vid[(j + 1) * nx + i], e = vid[(j + 1) * nx + i + 1];
      if (((i + j) & 1) === 0) { mb.tri(a, d, b); mb.tri(b, d, e); } else { mb.tri(a, d, e); mb.tri(a, e, b); }
    }
    this.mesh = mb.build();
    // 湖面网格
    const wm = new MB(); const seg = 16, x0 = Water.x - Water.rx * 1.3, z0 = Water.z - Water.rz * 1.35, x1 = Water.x + Water.rx * 1.3, z1 = Water.z + Water.rz * 1.35, wy = Water.y;
    const inside = (xx, zz) => Math.pow((xx - Water.x) / (Water.rx * 1.3), 2) + Math.pow((zz - Water.z) / (Water.rz * 1.35), 2) < 1.05;
    for (let j = 0; j < seg; j++) for (let i = 0; i < seg; i++) {
      const ax = lerp(x0, x1, i / seg), bx = lerp(x0, x1, (i + 1) / seg), az = lerp(z0, z1, j / seg), bz = lerp(z0, z1, (j + 1) / seg);
      if (!inside(ax, az) && !inside(bx, bz) && !inside(ax, bz) && !inside(bx, az)) continue;
      const a = wm.vert(ax, wy, az, 0, 1, 0, [1, 1, 1], 0, 0), b = wm.vert(ax, wy, bz, 0, 1, 0, [1, 1, 1], 0, 0), c2 = wm.vert(bx, wy, bz, 0, 1, 0, [1, 1, 1], 0, 0), d = wm.vert(bx, wy, az, 0, 1, 0, [1, 1, 1], 0, 0);
      wm.quad(a, b, c2, d);
    }
    this.waterMesh = wm.build();
  },
  /* ---------- 碰撞体 ---------- */
  addBox(x, z, hx, hz, ry) { this.colliders.push({ x, z, hx, hz, ry: ry || 0, box: true }); },
  addCircle(x, z, r) { this.colliders.push({ x, z, r }); },
  /* 把圆（半径 r）从碰撞体里推出来 */
  resolve(pos, r) {
    for (const b of this.colliders) {
      if (b.box) {
        const c = Math.cos(-b.ry), s = Math.sin(-b.ry), dx = pos[0] - b.x, dz = pos[2] - b.z;
        let lx = dx * c + dz * s, lz = -dx * s + dz * c;
        const qx = clamp(lx, -b.hx, b.hx), qz = clamp(lz, -b.hz, b.hz); let ox = lx - qx, oz = lz - qz, d = Math.hypot(ox, oz);
        if (d > r) continue;
        if (d < 1e-4) { // 在盒内：沿最浅方向推出
          const px = b.hx - Math.abs(lx), pz = b.hz - Math.abs(lz);
          if (px < pz) { lx += Math.sign(lx || 1) * (px + r); } else { lz += Math.sign(lz || 1) * (pz + r); }
        } else { const k = (r - d) / d; lx += ox * k; lz += oz * k; }
        const c2 = Math.cos(b.ry), s2 = Math.sin(b.ry); pos[0] = b.x + lx * c2 + lz * s2; pos[2] = b.z - lx * s2 + lz * c2;
      } else {
        const dx = pos[0] - b.x, dz = pos[2] - b.z, d = Math.hypot(dx, dz), rr = b.r + r; if (d < rr && d > 1e-4) { pos[0] = b.x + dx / d * rr; pos[2] = b.z + dz / d * rr; }
      }
    }
  },
};
