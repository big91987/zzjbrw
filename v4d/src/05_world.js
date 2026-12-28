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
      if (t === 0 && nn > 0.06 && hh < 10) t = 5;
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
  /* 绿洲湖面范围（与世界水面网格同一椭圆） */
  inLake(x, z) { return Math.pow((x - Water.x) / (Water.rx * 1.3), 2) + Math.pow((z - Water.z) / (Water.rz * 1.35), 2) < 1.05; },
  /* 地表是否可行驶：开放世界 —— 只有湖里的深水、世界边界、真正的悬崖（约 50° 以上，基本都是外围山脉）不可通行；
   * 其余丘陵、沙丘、山脊都能开过去（陡坡只减速，不封路） */
  SLOPE_BLOCK: 0.58,
  drivable(x, z) {
    if (x < 8 || z < 8 || x > this.W - 8 || z > this.H - 8) return false;
    if (this.inLake(x, z) && this.heightAt(x, z) < Water.y + 0.25) return false;
    if (this.slopeAt(x, z) > this.SLOPE_BLOCK) return false;
    return true;
  },
  /* 地表着色：按位置/高度/坡度/道路距离平滑混合（顶点共享，无块状接缝）
   * 调色板：暖赭沙地 / 茂盛草甸（黄绿→深绿斑块）/ 红土 / 金黄山脊 / 层理岩壁 */
  groundColorAt(x, z, hh, slope, rd, out) {
    const n = fbm2(x / 19, z / 19, 2, 2, .5) * 0.5 + 0.5, n2 = simplex(x / 6.5, z / 6.5) * 0.5 + 0.5, n3 = fbm2(x / 47 + 11, z / 47 - 3, 2, 2, .5) * 0.5 + 0.5;
    const n4 = fbm2(x / 9.5 + 31, z / 9.5 - 17, 2, 2, .5) * 0.5 + 0.5, n5 = fbm2(x / 130 + 5, z / 130 + 2, 2, 2, .5) * 0.5 + 0.5;
    let r, g, b;
    // —— 沙地底色：暖赭 / 浅杏 / 红陶 三色过渡 ——
    const t1 = clamp(n * 0.7 + n3 * 0.3, 0, 1);
    r = lerp(0.80, 0.69, t1); g = lerp(0.58, 0.44, t1); b = lerp(0.31, 0.21, t1);
    const clay = sstep(0.52, 0.78, n5) * sstep(0.42, 0.62, n4);
    if (clay > 0) { r = lerp(r, 0.70, clay * 0.55); g = lerp(g, 0.42, clay * 0.55); b = lerp(b, 0.24, clay * 0.55); }   // 红陶土斑块
    const pale = sstep(0.5, 0.8, n4) * sstep(0.45, 0.65, n);
    if (pale > 0) { r = lerp(r, 0.88, pale * 0.4); g = lerp(g, 0.70, pale * 0.4); b = lerp(b, 0.45, pale * 0.4); }       // 被晒白的浅色浮沙
    // —— 草地 / 草甸：与地貌类型同一噪声场的平滑过渡 ——
    const gn = fbm2(x / 64 + 3, z / 64 + 9, 2, 2, .5);
    const grassK = sstep(0.015, 0.11, gn) * (1 - sstep(7, 11.5, hh)) * (0.78 + 0.22 * n2);
    if (grassK > 0) {
      // 三种草色：深绿（湿润低地）/ 黄绿 / 枯草金（受 n4、n 斑块调制）
      const lush = sstep(0.30, 0.72, n4);
      let gr = lerp(0.47, 0.27, lush), gg = lerp(0.57, 0.46, lush), gb = lerp(0.21, 0.15, lush);
      const dry = sstep(0.55, 0.85, n) * (0.4 + 0.6 * n2);                        // 干草斑
      gr = lerp(gr, 0.72, dry * 0.55); gg = lerp(gg, 0.64, dry * 0.55); gb = lerp(gb, 0.30, dry * 0.55);
      // 靠近沙地边缘时过渡成黄褐短草
      gr *= 0.86 + 0.28 * n2; gg *= 0.86 + 0.24 * n2; gb *= 0.84 + 0.22 * n2;
      const kk = grassK * 0.92;
      r = lerp(r, gr, kk); g = lerp(g, gg, kk); b = lerp(b, gb, kk);
    }
    // 沙地里稀疏散布的枯草 / 苔斑（让草地外围不显突兀）
    { const moss = sstep(0.05, -0.02, gn) * (1 - sstep(7, 11.5, hh)) * sstep(0.45, 0.75, n4);
      if (moss > 0) { r = lerp(r, 0.52, moss * 0.45); g = lerp(g, 0.56, moss * 0.45); b = lerp(b, 0.28, moss * 0.45); } }
    // —— 沙丘：更亮的金色 ——
    const dn = Math.hypot((x - 500) / 130, (z - 342) / 100); const duneK = sstep(1.1, 0.55, dn) * (0.7 + 0.3 * n);
    if (duneK > 0) { r = lerp(r, lerp(0.86, 0.94, n), duneK); g = lerp(g, lerp(0.60, 0.72, n), duneK); b = lerp(b, lerp(0.31, 0.43, n), duneK); }
    // —— 湖岸：潮湿的深色泥岸 + 一圈浅色盐边 ——
    const wd = Math.sqrt(Math.pow((x - Water.x) / (Water.rx * 1.2), 2) + Math.pow((z - Water.z) / (Water.rz * 1.25), 2));
    const saltK = sstep(1.32, 1.08, wd) * sstep(1.0, 1.12, wd) * sstep(Water.y + 3.2, Water.y + 0.8, hh);
    if (saltK > 0) { r = lerp(r, 0.80, saltK * 0.4); g = lerp(g, 0.74, saltK * 0.4); b = lerp(b, 0.58, saltK * 0.4); }
    const shoreK = sstep(1.14, 0.84, wd) * sstep(Water.y + 2.4, Water.y + 0.2, hh);
    if (shoreK > 0) { r = lerp(r, 0.40, shoreK * 0.78); g = lerp(g, 0.37, shoreK * 0.78); b = lerp(b, 0.21, shoreK * 0.78); }
    // —— 道路：压实的土路（带车辙深浅） ——
    const roadK = sstep(5.4, 3.6, rd) * (0.85 + 0.15 * n2);
    if (roadK > 0) { const rut = 0.88 + 0.12 * Math.sin(rd * 5.2 + n2 * 2.0); r = lerp(r, lerp(0.52, 0.60, n2) * rut, roadK); g = lerp(g, lerp(0.42, 0.49, n2) * rut, roadK); b = lerp(b, lerp(0.29, 0.35, n2) * rut, roadK); }
    // —— 岩石 / 高山：带层理的暖灰岩 ——
    const rockK = clamp(sstep(0.20, 0.40, slope) + sstep(12, 20, hh) * 0.85, 0, 1);
    if (rockK > 0) {
      const st = 0.5 + 0.5 * Math.sin(hh * 0.9 + n3 * 4.2 + n * 2.0);
      const rr2 = lerp(0.40, 0.64, n3) * lerp(0.86, 1.14, st), rg = lerp(0.28, 0.45, n3) * lerp(0.86, 1.12, st), rb = lerp(0.23, 0.36, n3) * lerp(0.88, 1.10, st);
      r = lerp(r, rr2, rockK); g = lerp(g, rg, rockK); b = lerp(b, rb, rockK);
    }
    // 高山苔原：岩石上方的缓坡带一点暗绿
    { const alp = sstep(0.55, 0.85, n4) * sstep(14, 24, hh) * (1 - sstep(0.25, 0.5, slope)) * 0.5;
      if (alp > 0) { r = lerp(r, 0.36, alp); g = lerp(g, 0.44, alp); b = lerp(b, 0.28, alp); } }
    // 雪线：高处逐渐泛白
    if (hh > 30) { const k = sstep(30, 52, hh) * 0.72; r = lerp(r, 0.88, k); g = lerp(g, 0.84, k); b = lerp(b, 0.78, k); }
    // 水下更深更暗
    if (hh < Water.y + 0.3) { const k = sstep(Water.y + 0.3, Water.y - 1.5, hh); r = lerp(r, 0.20, k); g = lerp(g, 0.25, k); b = lerp(b, 0.21, k); }
    const k2 = 0.86 + n2 * 0.26 + (n4 - 0.5) * 0.14;
    out[0] = Math.pow(clamp(r * k2, 0, 1), 2.2); out[1] = Math.pow(clamp(g * k2, 0, 1), 2.2); out[2] = Math.pow(clamp(b * k2, 0, 1), 2.2);
  },
  /* 地表细节贴图（512²，严格周期平铺，无接缝）：
   *   R = 反照率细节（0.5 为中性，着色器里 ×2 解码）
   *   G = 高度（着色器采样相邻纹素求梯度做凹凸法线：卵石 / 碎石 / 风成沙纹）
   *   B = 积水 / 低粗糙度遮罩（低洼光滑处偏高）
   *   A = 细节强度 */
  makeGroundDetail() {
    const S = 512;
    const pn = (x, y, per, s) => {
      const xi = Math.floor(x), yi = Math.floor(y), fx = x - xi, fy = y - yi;
      const sx = fx * fx * (3 - 2 * fx), sy = fy * fy * (3 - 2 * fy);
      const x0 = ((xi % per) + per) % per, x1 = (x0 + 1) % per, y0 = ((yi % per) + per) % per, y1 = (y0 + 1) % per;
      const a = hashF(x0, y0, s), b = hashF(x1, y0, s), c = hashF(x0, y1, s), d = hashF(x1, y1, s);
      return a + (b - a) * sx + (c - a) * sy + (a - b - c + d) * sx * sy;
    };
    const pfbm = (u, v, f, oct, gain, s) => { let a = 1, sum = 0, n = 0, fr = f; for (let o = 0; o < oct; o++) { sum += a * pn(u * fr, v * fr, fr, s + o * 7); n += a; a *= gain; fr *= 2; } return sum / n; };
    const sm = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
    const c = mkCanvas(S, S, (g, w, h) => {
      const im = g.createImageData(w, h), d = im.data;
      for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
        const u = x / w, v = y / h;
        const hl = pfbm(u, v, 6, 4, .5, 11);            // 大起伏（~1.2m 团块）
        const hm = pfbm(u, v, 20, 3, .5, 23);           // 中团块（~35cm）
        const hf = pfbm(u, v, 72, 2, .5, 37);           // 细颗粒（~10cm）
        const ripM = sm(0.42, 0.62, pfbm(u, v, 5, 2, .5, 71));
        // 风成沙纹：周期 18 条 / 7.14m ≈ 40cm 波长，带域扭曲（保证首尾相接）
        const rip = Math.sin((v * 18 + hl * 2.4 + 0.30 * Math.sin(u * TAU * 2 + 1.0)) * TAU) * 0.5 + 0.5;
        const peb = sm(0.64, 0.80, pfbm(u, v, 44, 2, .5, 51));   // 卵石（~12cm）
        const grav = sm(0.60, 0.76, pfbm(u, v, 118, 1, .5, 57)); // 碎石（~5cm）
        const hgt = clamp(0.5 + (hl - 0.5) * 0.46 + (hm - 0.5) * 0.42 + (hf - 0.5) * 0.30 + (rip - 0.5) * 0.16 * ripM + peb * 0.30 + grav * 0.12, 0, 1);
        const aMul = 0.97 + (hl - 0.5) * 0.30 + (hm - 0.5) * 0.22 + (hf - 0.5) * 0.20 + (rip - 0.5) * 0.10 * ripM + peb * 0.12 + grav * 0.06;
        const pool = pfbm(u, v, 9, 2, .5, 131);
        const B = clamp(0.5 + (0.5 - hgt) * 1.15 + (pool - 0.5) * 0.85, 0, 1);
        const A = clamp(0.80 + (hl - 0.5) * 0.3 + peb * 0.2, 0.6, 1);
        const o = (y * w + x) * 4;
        d[o] = clamp(aMul * 0.5, 0, 1) * 255; d[o + 1] = hgt * 255; d[o + 2] = B * 255; d[o + 3] = A * 255;
      }
      g.putImageData(im, 0, 0);
    });
    const t = GLR.texFromCanvas(c, { wrap: GLR.gl.REPEAT, aniso: 16 });
    return t;
  },
  buildMesh() {
    const nx = this.nx, nz = this.nz, c = this.cell, mb = new MB(), col = [0, 0, 0];
    const vid = new Int32Array(nx * nz);
    for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) {
      const x = i * c, z = j * c, hh = this.h[j * nx + i];
      const hl = this.h[j * nx + Math.max(0, i - 1)], hr = this.h[j * nx + Math.min(nx - 1, i + 1)], hd = this.h[Math.max(0, j - 1) * nx + i], hu = this.h[Math.min(nz - 1, j + 1) * nx + i];
      const nxv = hl - hr, nyv = 2 * c, nzv = hd - hu; const slope = 1 - nyv / Math.hypot(nxv, nyv, nzv);
      this.groundColorAt(x, z, hh, slope, this.road[j * nx + i], col);
      vid[j * nx + i] = mb.vert(x, hh, z, nxv, nyv, nzv, col, 0.04, 0, x, z);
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
  /* 相机遮挡检测：只考虑大型碰撞体（建筑 / 残垣 / 残骸 / 巨石 / 水塔） */
  camBlocked(x, z, y) {
    const cs = this.colliders;
    for (let i = 0; i < cs.length; i++) {
      const b = cs[i];
      if (!b.ht || b.noCam) continue;
      const dx = x - b.x, dz = z - b.z;
      if (b.box) {
        if (dx * dx + dz * dz > (b.hx + b.hz + 2) * (b.hx + b.hz + 2)) continue;
        const c = Math.cos(-b.ry), s = Math.sin(-b.ry), lx = dx * c + dz * s, lz = -dx * s + dz * c;
        if (Math.abs(lx) < b.hx + 0.6 && Math.abs(lz) < b.hz + 0.6) { if (y === undefined || y < b.base + b.ht) return true; }
      } else {
        const rr = b.r + 0.6; if (dx * dx + dz * dz < rr * rr) { if (y === undefined || y < b.base + b.ht) return true; }
      }
    }
    return false;
  },
  /* 世界坐标 → 某建筑的本地坐标（建筑网格绕 y 旋转 ry、缩放 s） */
  toLocal(b, x, z) { const dx = (x - b.x) / b.s, dz = (z - b.z) / b.s, c = Math.cos(-b.ry), s = Math.sin(-b.ry); return [dx * c + dz * s, -dx * s + dz * c]; },
  /* 某点（世界坐标）所处建筑的室内信息：在室内返回 {b, floorY, lx, lz}，否则 null */
  interiorAt(x, z) {
    const bs = this.buildings; if (!bs || !bs.length) return null;
    for (let i = 0; i < bs.length; i++) {
      const b = bs[i]; if (!b.enter || b.ruined) continue;
      const dx = x - b.x, dz = z - b.z; if (dx * dx + dz * dz > b.rad2) continue;
      const l = this.toLocal(b, x, z);
      if (Math.abs(l[0]) < b.inW / 2 && Math.abs(l[1]) < b.inD / 2) return { b, floorY: b.floorY, lx: l[0], lz: l[1] };
    }
    return null;
  },
  /* 步行时脚下的地面高度（室内是地板，室外是地形） */
  walkHeight(x, z) { const it = this.interiorAt(x, z); return it ? it.floorY : this.heightAt(x, z); },
  /* 把圆（半径 r）从碰撞体里推出来（open / dead 的碰撞体已失效：门打开、物体被摧毁） */
  resolve(pos, r) {
    for (const b of this.colliders) {
      if (b.open || b.dead) continue;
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
