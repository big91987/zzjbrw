/* =====================================================================
 *  14 拉多南洞：徒步探索 + 洞内实时战斗 + 铁甲巨蟹 Boss
 * ===================================================================== */
/* 洞穴布局：三条相连的洞室（用圆形的洞室 + 通道拼出），坐标在世界地图的远处（y 轴下方隔离），
 * 但更容易的做法是独立坐标系——洞内网格在 (0..Wc, 0..Hc)，渲染时相机/角色/敌人全部使用洞内坐标。 */
const Cave = {
  W: 96, D: 120, cx: 48, cz: 60,
  rooms: [
    { x: 48, z: 104, r: 10, h: 7, name: '入口' },        // 南端入口
    { x: 48, z: 84, r: 9, h: 7 },
    { x: 32, z: 68, r: 11, h: 8.5 },                    // 西洞室：宝箱
    { x: 64, z: 66, r: 10, h: 8, name: '符文室' },        // 东洞室：变异鼠
    { x: 48, z: 44, r: 15, h: 10, name: '巨蟹巢' },        // 北端 Boss 室
    { x: 56, z: 26, r: 9, h: 8.5 },                      // 最深处：宝箱 + 出口（打完后）
  ],
  tunnels: [
    { a: [48, 104], b: [48, 84], r: 4.2 }, { a: [48, 84], b: [32, 68], r: 4.0 }, { a: [48, 84], b: [64, 66], r: 4.0 },
    { a: [32, 68], b: [48, 44], r: 4.2 }, { a: [64, 66], b: [48, 44], r: 4.4 }, { a: [48, 44], b: [56, 26], r: 4.5 },
  ],
  /* 深度：返回 (x,z) 是否在洞内，以及该点到洞壁的距离（负数=岩壁内） */
  inside(x, z) {
    let best = -1e9;
    for (const r of this.rooms) { const d = r.r - Math.hypot(x - r.x, z - r.z); if (d > best) best = d; }
    for (const t of this.tunnels) {
      const ax = t.a[0], az = t.a[1], bx = t.b[0], bz = t.b[1]; const dx = bx - ax, dz = bz - az, k = clamp(((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz), 0, 1);
      const d = t.r - Math.hypot(x - ax - dx * k, z - az - dz * k); if (d > best) best = d;
    }
    return best;
  },
  height(x, z) { return simplex(x * 0.12, z * 0.12) * 0.35 + Math.sin(x * 0.31) * 0.12 + Math.cos(z * 0.27) * 0.12; },
  ceiling(x, z) { let h = 5.5; for (const r of this.rooms) { const d = 1 - Math.hypot(x - r.x, z - r.z) / r.r; if (d > 0) h = Math.max(h, r.h * (0.55 + 0.45 * Math.min(1, d * 2.4))); } return h; },
  floorMesh: null, wallMesh: null, ceilMesh: null, stal: null, torches: [], built: false,
  /* 玩家在洞内的状态 */
  P: { x: 48, z: 104, yaw: Math.PI, vy: 0, cd: 0, camYaw: 0, camPitch: 0.22, speed: 0, wx: 0, wz: 0, hp: 1 },
  cam: { eye: [48, 4, 112], look: [48, 1.5, 104] },
  active: false, bossStarted: false, bossDone: false, kid: { x: 48, z: 99, talk: null },
  chests: [{ x: 27, z: 70, taken: false, loot: ['item', 'cap', 3] }, { x: 61, z: 24, taken: false, loot: ['gold', 600] }, { x: 52, z: 22, taken: false, loot: ['item', 'pack', 2] }],
  /* ---------- 网格 ---------- */
  build() {
    if (this.built) return; this.built = true;
    // 地板：规则网格，只保留在洞内的格子（顶点共享）
    const step = 1.5, W = this.W, D = this.D, nx = Math.ceil(W / step) + 1, nz = Math.ceil(D / step) + 1;
    const vid = new Int32Array(nx * nz).fill(-1);
    const mf = new MB(), c1 = C('#5a4a3e'), c2 = C('#3a3028'), c3 = C('#7a6a58');
    const V = (i, j) => {
      const id = j * nx + i; if (vid[id] >= 0) return vid[id];
      const x = i * step, z = j * step, d = this.inside(x, z);
      const col = d > 1.6 ? mix3(c2, c1, 0.45 + 0.35 * simplex(x * 0.2, z * 0.2) + (d > 3 ? 0.1 : 0)) : mix3(c1, c3, clamp(d / 1.6, 0, 1) * 0.6 + 0.2);
      return vid[id] = mf.vert(x, this.height(x, z), z, 0, 1, 0, col, 0.12, 0, 0, 0);
    };
    for (let j = 0; j < nz - 1; j++) for (let i = 0; i < nx - 1; i++) {
      const x0 = i * step, z0 = j * step; if (this.inside(x0 + step / 2, z0 + step / 2) < -2.5) continue;
      if (this.inside(x0, z0) < -2 && this.inside(x0 + step, z0) < -2 && this.inside(x0, z0 + step) < -2 && this.inside(x0 + step, z0 + step) < -2) continue;
      const a = V(i, j), b = V(i + 1, j), c = V(i, j + 1), d2 = V(i + 1, j + 1);
      mf.tri(a, c, b); mf.tri(b, c, d2);
    }
    this.floorMesh = mf.build();
    // 岩壁：沿洞室与通道的边界生成一圈柱状墙体（朝内的面）
    const mw = new MB(), wr = C('#4a3e36'), wr2 = C('#2e2622'), wr3 = C('#6a5a4c');
    const addWall = (x, z, y0, y1, nxv, nzv, lit) => {
      // 一段面朝 (nxv,nzv) 的竖直四边形，从 (x,z) 的 y0 到 y1
      const tx = -nzv, tz = nxv, wd = 0.9; // 沿切向宽度
      const ax = x - tx * wd, az = z - tz * wd, bx = x + tx * wd, bz = z + tz * wd;
      const cA = mul3(lit ? wr : wr2, 0.85 + 0.3 * rnd()), cB = mul3(lit ? wr3 : wr, 0.85 + 0.3 * rnd());
      const i0 = mw.vert(ax, y0, az, nxv, 0.15, nzv, cA, 0.08, 0), i1 = mw.vert(bx, y0, bz, nxv, 0.15, nzv, cA, 0.08, 0), i2 = mw.vert(bx + nxv * 0.8, y1, bz + nzv * 0.8, nxv * 0.7, 0.6, nzv * 0.7, cB, 0.08, 0, 0, 1), i3 = mw.vert(ax + nxv * 0.8, y1, az + nzv * 0.8, nxv * 0.7, 0.6, nzv * 0.7, cB, 0.08, 0, 1, 1);
      mw.quad(i0, i1, i2, i3);
    };
    // 房间与通道边界：采样圆周
    const ring = (cx, cz, r, n) => {
      let prev = null;
      for (let k = 0; k < n; k++) {
        const a = k / n * TAU, x = cx + Math.cos(a) * r, z = cz + Math.sin(a) * r;
        const nxv = -Math.cos(a), nzv = -Math.sin(a);
        // 只有洞壁附近（不在其他洞室内部）的段才画
        const inOther = this.inside(x - nxv * 0.2, z - nzv * 0.2);
        if (inOther > 0.2) { prev = null; continue; }
        const y0 = this.height(x, z) - 0.3, y1 = this.ceiling(x, z) + 1.1 + rnd() * 0.4;
        const hh = (r * TAU / n) / 2 + 0.15;
        const tx = -Math.sin(a), tz = Math.cos(a);
        const cA = mul3(wr, 0.7 + rnd() * 0.5), cB = mul3(wr2, 0.8 + rnd() * 0.5), cT = mul3(wr3, 0.7 + rnd() * 0.4);
        const i0 = mw.vert(x - tx * hh, y0, z - tz * hh, nxv, 0.1, nzv, cA, 0.06, 0), i1 = mw.vert(x + tx * hh, y0, z + tz * hh, nxv, 0.1, nzv, cA, 0.06, 0), i2 = mw.vert(x + tx * hh + nxv * 0.35, y1, z + tz * hh + nzv * 0.35, nxv * 0.8, 0.5, nzv * 0.8, cB, 0.06, 0, 0, 1), i3 = mw.vert(x - tx * hh + nxv * 0.35, y1, z - tz * hh + nzv * 0.35, nxv * 0.8, 0.5, nzv * 0.8, cB, 0.06, 0, 1, 1);
        mw.quad(i0, i1, i2, i3);
        void prev; prev = a;
      }
    };
    for (const r of this.rooms) ring(r.x, r.z, r.r, Math.max(18, Math.round(r.r * 2.6)));
    // 通道边界：两条平行的墙
    for (const t of this.tunnels) {
      const ax = t.a[0], az = t.a[1], bx = t.b[0], bz = t.b[1]; const L = Math.hypot(bx - ax, bz - az), ux = (bx - ax) / L, uz = (bz - az) / L, px = -uz, pz = ux;
      const n = Math.ceil(L / 2);
      for (let k = 0; k < n; k++) {
        for (const sgn of [-1, 1]) {
          const cx = ax + ux * (k + 0.5) * (L / n) + px * sgn * t.r, cz = az + uz * (k + 0.5) * (L / n) + pz * sgn * t.r;
          // 若该点已在某个洞室内，跳过（让洞室边界接管）
          let inRoom = false; for (const r of this.rooms) if (Math.hypot(cx - r.x, cz - r.z) < r.r - 0.3) inRoom = true; if (inRoom) continue;
          const nxv = -px * sgn, nzv = -pz * sgn, y0 = this.height(cx, cz) - 0.3, y1 = 4.95, hh = L / n / 2 + 0.1;
          const cA = mul3(wr, 0.7 + rnd() * 0.5), cB = mul3(wr2, 0.8 + rnd() * 0.4);
          const i0 = mw.vert(cx - ux * hh, y0, cz - uz * hh, nxv, 0.1, nzv, cA, 0.06, 0), i1 = mw.vert(cx + ux * hh, y0, cz + uz * hh, nxv, 0.1, nzv, cA, 0.06, 0), i2 = mw.vert(cx + ux * hh + nxv * 0.8, y1, cz + uz * hh + nzv * 0.8, nxv * 0.7, 0.5, nzv * 0.7, cB, 0.06, 0), i3 = mw.vert(cx - ux * hh + nxv * 0.8, y1, cz - uz * hh + nzv * 0.8, nxv * 0.7, 0.5, nzv * 0.7, cB, 0.06, 0);
          mw.quad(i0, i1, i2, i3);
        }
      }
    }
    this.wallMesh = mw.build();
    // 顶部岩穹：沿房间与通道的网格覆盖（比较粗糙即可，光照很暗）
    const mc = new MB(), cc = C('#1c1614'), cc2 = C('#2c2420');
    for (const r of this.rooms) {
      const n = 12, R = r.r + 0.5;
      const pts = [];
      for (let j = 0; j <= n; j++) { pts.push([]); for (let i = 0; i <= n; i++) { const x = r.x - R + i / n * R * 2, z = r.z - R + j / n * R * 2; const dist = Math.hypot(x - r.x, z - r.z); const dd = clamp((1 - dist / r.r) * 2.4, 0, 1); const y = r.h * (0.55 + 0.45 * dd) + 0.5 + simplex(x * 0.3, z * 0.3) * 0.45; pts[j].push(mc.vert(x, y, z, 0, -1, 0, mix3(cc, cc2, clamp(dist / r.r, 0, 1)), 0.02, 0)); } }
      for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { const a = pts[j][i], b = pts[j][i + 1], c = pts[j + 1][i + 1], d = pts[j + 1][i]; mc.tri(a, c, b); mc.tri(a, b, c); mc.tri(a, d, c); mc.tri(a, c, d); }
    }
    for (const t of this.tunnels) {
      const ax = t.a[0], az = t.a[1], bx = t.b[0], bz = t.b[1]; const L = Math.hypot(bx - ax, bz - az), ux = (bx - ax) / L, uz = (bz - az) / L, px = -uz, pz = ux, n = Math.ceil(L / 3);
      for (let k = 0; k < n; k++) {
        const cxk = ax + ux * (k + 0.5) * (L / n), czk = az + uz * (k + 0.5) * (L / n); if (this.ceiling(cxk, czk) > 5.0) continue; const hh = L / n / 2 + 0.3, w = t.r + 0.8, yb = 5.05;
        const v0 = mc.vert(cxk - ux * hh - px * w, yb, czk - uz * hh - pz * w, 0, -1, 0, cc), v1 = mc.vert(cxk + ux * hh - px * w, yb, czk + uz * hh - pz * w, 0, -1, 0, cc), v2 = mc.vert(cxk + ux * hh + px * w, yb, czk + uz * hh + pz * w, 0, -1, 0, cc2), v3 = mc.vert(cxk - ux * hh + px * w, yb, czk - uz * hh + pz * w, 0, -1, 0, cc2);
        mc.quad(v0, v1, v2, v3); mc.quad(v3, v2, v1, v0);
      }
    }
    this.ceilMesh = mc.build();
    // 钟乳石 / 石笋
    const ms = new MB(); reseed(99);
    for (let i = 0; i < 90; i++) { const x = rr(8, W - 8), z = rr(8, D - 8), d = this.inside(x, z); if (d < -0.5 || d > 2.2) continue; const up = rnd() < 0.5, h = rr(1.2, 3.4); if (up) ms.cyl(x, this.height(x, z) - 0.1, z, x + rr(-0.3, 0.3), this.height(x, z) + h, z + rr(-0.3, 0.3), rr(0.35, 0.7), 0.04, 6, mul3(wr2, 1.1), {}); else ms.cyl(x, this.ceiling(x, z) + 0.3, z, x + rr(-0.3, 0.3), this.ceiling(x, z) - h, z + rr(-0.3, 0.3), rr(0.3, 0.65), 0.04, 6, mul3(wr, 0.9), {}); }
    this.stal = ms.build();
    // 火把位置
    this.torches = [[48, 92, 1], [55, 92, 1], [42, 74, 1], [55, 74, 1], [36, 62, 1], [63, 60, 1], [38, 52, 1], [58, 52, 1], [36, 41, 1], [60, 41, 1], [48, 31.5, 1], [59, 28, 1]];
    this.builtT = true;
    this.obj = { torchMesh: ensureMesh('torch', () => { const b = new MB(); b.cyl(0, 0, 0, 0, 0.9, 0, 0.08, 0.06, 6, C('#3a2e24'), {}); b.cyl(0, 0.9, 0, 0, 1.15, 0, 0.16, 0.2, 7, C('#6a5a48'), { spec: .3 }); b.sph(0, 1.3, 0, 0.16, 0.24, 0.16, 6, 4, C('#ffb040'), { emit: 1 }); return b.build(); }) };
  },
  /* ---------- 进入 / 离开 ---------- */
  enter() {
    if (Game.scriptBusy || this.active) return;
    if (!this.built) this.build();
    Game.scriptBusy = true;
    this.doEnter().catch(e => ERR.push(e)).finally(() => { Game.scriptBusy = false; });
  },
  async doEnter() {
    await fadeTo(1, 0.6);
    Game.mode = 'cave'; this.active = true;
    this.P.x = 48; this.P.z = 104; this.P.yaw = Math.PI; this.P.camYaw = Math.PI; this.P.cd = 0; this.P.camPitch = 0.22;
    this.kid.x = 46.5; this.kid.z = 97;
    Combat.stop(); Num.clear();
    Sk.override = null; Wx._lock = true; Wx.set('clear', 0);
    Snd.bgm('dungeon'); UI.showBanner('拉多南洞', '洞窟深处似乎有动静……', 3.0);
    await fadeTo(0, 0.6);
  },
  exit() {
    if (Game.scriptBusy) return;
    Game.scriptBusy = true;
    this.doExit().catch(e => ERR.push(e)).finally(() => { Game.scriptBusy = false; });
  },
  async doExit() {
    await fadeTo(1, 0.5); this.active = false; Game.mode = 'drive'; Combat.stop(); Num.clear();
    Tank.reset(World.caveDoor.x + 2, World.caveDoor.z + 14, Math.PI * 0.9); Tank.camYawT = 0;
    Sk.set(G.time); Wx._lock = false; if (!Wx.auto) Wx.auto = 1; Wx.timer = rr(8, 16);
    Snd.bgm('field'); await fadeTo(0, 0.6);
  },
  reset() {
    this.active = false; this.bossStarted = false; this.bossDone = false;
    this.kid = { x: 48, z: 99, talk: null };
    for (const c of this.chests) c.taken = false;
    if (this.P) { this.P.x = 48; this.P.z = 104; this.P.yaw = Math.PI; this.P.camYaw = Math.PI; this.P.cd = 0; }
  },
  /* ---------- 每帧更新 ---------- */
  update(dt, inp) {
    if (!this.active) return;
    const P = this.P, room = this.roomAt(P.x, P.z);
    // 输入：WASD 相对镜头方向移动（D 永远朝屏幕右方）
    let th = inp ? inp.th : ((In3.key('w') ? 1 : 0) - (In3.key('s') ? 1 : 0)), st = inp ? inp.st : ((In3.key('d') ? 1 : 0) - (In3.key('a') ? 1 : 0));
    if (Touch.active && !inp) { th = clamp(th - Touch.ay, -1, 1); st = clamp(st + Touch.ax, -1, 1); }
    // 镜头方位：camYaw 是绝对方位（Q/R 旋转，右转 = 方位减小）；按住右键拖动同样可以转视角
    if (!inp) {
      if (In3.key('camL')) P.camYaw += dt * 2.0; if (In3.key('camR')) P.camYaw -= dt * 2.0;
      // 洞穴里按住鼠标右键拖动转视角（左键是开火）
      if (In3.mouse.r && !UI.busy() && !In3.mouse.l) { P.camYaw -= (In3.mouse.dx || 0) * 0.0024; P.camPitch = clamp(P.camPitch - (In3.mouse.dy || 0) * 0.0024, -0.35, 0.95); }
    }
    In3.mouse.dx = 0; In3.mouse.dy = 0;
    const cy = P.camYaw, fx = Math.sin(cy), fz = Math.cos(cy), rxv = -Math.cos(cy), rzv = Math.sin(cy);
    // 徒步速度
    const sprint = !!(inp ? inp.boost : In3.key('boost')); const spd = sprint ? 9.5 : 6.2;
    let mx = fx * th + rxv * st, mz = fz * th + rzv * st; const ml = Math.hypot(mx, mz);
    if (ml > 0.01) { mx /= ml; mz /= ml; }
    const nx = P.x + mx * spd * dt * (ml > 0.01 ? 1 : 0), nz = P.z + mz * spd * dt * (ml > 0.01 ? 1 : 0);
    // 洞壁碰撞：inside >= 0.6 才行
    if (this.inside(nx, P.z) > 0.6) P.x = nx; if (this.inside(P.x, nz) > 0.6) P.z = nz;
    P.wx = mx; P.wz = mz; P.moving = ml > 0.01; P.sprinting = sprint;
    // 相机（越肩视角，贴墙自动拉近）
    const gy = this.height(P.x, P.z), cd = 8.2, ch = 3.1 + Math.sin(P.camPitch) * 4;
    let want = cd; for (let s = 0.8; s <= cd; s += 0.25) { const tx = P.x - fx * s, tz = P.z - fz * s; if (this.inside(tx, tz) < 0.55) { want = Math.max(1.8, s - 0.35); break; } }
    if (P.camD === undefined) P.camD = want; P.camD += (want - P.camD) * (want < P.camD ? 1 : Math.min(1, dt * 5)); const wv = P.camD;
    const sx = rxv * 0.85, sz = rzv * 0.85;
    const ex = P.x - fx * wv + sx, ez = P.z - fz * wv + sz, ey = gy + 1.8 + (ch - 1.75) * (wv / cd);
    P.cam = [ex, Math.min(ey, this.ceiling(P.x, P.z) - 0.1), ez]; P.look = [P.x + fx * 4.0 + sx, gy + 1.7, P.z + fz * 4.0 + sz];
    // 瞄准：鼠标位置 → 与脚下水平面求交
    const cam = GLR.cam; const dim = Math.hypot(P.look[0] - ex, P.look[1] - ey, P.look[2] - ez); let dirx = (P.look[0] - ex) / dim, diry = (P.look[1] - ey) / dim, dirz = (P.look[2] - ez) / dim;
    if (!inp) {
      const m = In3.mouse, mmx = (m.px === undefined ? GLR.W / 2 : m.px), mmy = (m.py === undefined ? GLR.H * 0.45 : m.py);
      const ndcX = (mmx / Math.max(1, GLR.W)) * 2 - 1, ndcY = -((mmy / Math.max(1, GLR.H)) * 2 - 1);
      const t = Math.tan(cam.fov / 2), asp = GLR.rw / GLR.rh;
      dirx += rxv * ndcX * t * asp; diry += ndcY * t; dirz += rzv * ndcX * t * asp;
    }
    const dl = Math.hypot(dirx, diry, dirz) || 1; dirx /= dl; diry /= dl; dirz /= dl;
    const gy2 = gy + 1.25; let tHit = diry < -0.001 ? (gy2 - ey) / diry : 22; tHit = clamp(tHit, 4, 40);
    const ax = ex + dirx * tHit, az = ez + dirz * tHit; P.aim = [ax, gy2, az];
    // 角色朝向准星方向
    P.wantYaw = Math.atan2(ax - P.x, az - P.z);
    P.yaw += angDiff(P.yaw, P.wantYaw) * Math.min(1, dt * 12);
    // 武器
    P.cd -= dt; if (P.cd < 0) P.cd = 0;
    const firing = inp ? inp.fire : (In3.mouse.l || In3.mouse.dl || In3.key('fire') || In3.hitK('fire'));
    this.firing = firing;
    if (firing && P.cd <= 0) this.fire(ax, gy2, az);
    // 互动
    if ((inp ? inp.e : In3.hitK('e')) && !UI.busy()) this.interact();
    // 主角位置同步到 Combat（作为敌方目标）
    this.syncTarget(gy);
    // 触发：洞内遭遇战 + Boss
    if (!Combat.active && !UI.busy() && !Game.scriptBusy) this.triggers(dt, room);
  },
  roomAt(x, z) { for (const r of this.rooms) if (Math.hypot(x - r.x, z - r.z) < r.r) return r; return null; },
  syncTarget(gy) { Tank.pos[0] = this.P.x; Tank.pos[1] = gy; Tank.pos[2] = this.P.z; Tank.yaw = this.P.yaw; },
  /* 徒步开火：由 G.hero.wpn 决定武器（冲锋枪 / 霰弹 / 火焰 / 狙击贯穿 / 等离子 / 电磁炮） */
  fire(ax, gy, az) {
    const P = this.P, id = G.hero.wpn, w = WPN[id], lm = wlvMul(lvOf('wpn', id));
    P.cd = w.cd; P.attacking = 0.25; Tank.recoil = 2;
    const gy0 = this.height(P.x, P.z); const ox = P.x + Math.sin(P.wantYaw) * 0.5, oz = P.z + Math.cos(P.wantYaw) * 0.5, oy = gy0 + 1.25;
    // 锁定：准星 12° 内的敌人
    let best = null, bs = 1e9; const fdx = Math.sin(P.wantYaw), fdz = Math.cos(P.wantYaw);
    for (const e of Combat.enemies) { if (e.dead) continue; const dx = e.x - ox, dz = e.z - oz, d = Math.hypot(dx, dz); const ang = Math.acos(clamp((dx * fdx + dz * fdz) / (d || 1), -1, 1)); if (ang < 0.2 && d < bs) { bs = d; best = e; } }
    const tx = best ? best.x : ax, ty = best ? best.y + (best.height || 0) + (best.static || best.d.static ? best.d.height * 0.45 : 1.0 * best.scale) : gy + 1.0, tz = best ? best.z : az;
    const dx = tx - ox, dy = ty - oy, dz = tz - oz; const l = Math.hypot(dx, dy, dz) || 1;
    const n = w.cnt || 1, sp = w.spread || 0.02, spd = w.spd || 90, life = w.life || 0.5, col = w.col || [1, 0.86, 0.45], bsize = w.bsize || 0.06;
    // 火焰喷射器：短射程锥形火舌
    const isFl = id === 'flamer';
    for (let i = 0; i < n; i++) {
      const sx = dx / l + rr(-1, 1) * sp, sy = dy / l + rr(-1, 1) * 0.02 + (isFl ? 0.03 : 0), sz = dz / l + rr(-1, 1) * sp; const sl = Math.hypot(sx, sy, sz) || 1;
      Combat.fireBullet(ox, oy, oz, sx / sl, sy / sl, sz / sl, spd * rr(0.92, 1.08), (w.pm || n > 1) ? w.a * lm : w.a * lm, { weapon: 'wpn', col, size: bsize, life: life * rr(0.9, 1.1), team: 'p', pierce: w.pierce || 0 });
      if (isFl) { /* 火焰弹丸加一点上升 */ }
    }
    // 枪口闪光
    for (let i = 0; i < (isFl ? 12 : 5); i++) Part.spawn(ox + fdx * 0.7, oy + 0.1, oz + fdz * 0.7, fdx * rr(2, isFl ? 14 : 6) + rr(-1, 1), rr(0, 2) + (isFl ? 0.5 : 0), fdz * rr(2, isFl ? 14 : 6) + rr(-1, 1), 0.09 + (isFl ? 0.12 : 0), isFl ? 0.16 : 0.1, col, { glow: 1, grav: isFl ? -1.5 : 0, streak: 0.025 });
    Snd.sfx(w.sfx || 'gun'); lightFlash(w.sfx === 'charge2' ? 0.8 : 0.35, col);
    G.caveShots = (G.caveShots || 0) + 1;
  },
  interact() {
    const P = this.P; const d = (x, z) => Math.hypot(x - P.x, z - P.z);
    if (this.kid && !G.flags.kidHome && !G.flags.crab && d(this.kid.x, this.kid.z) < 3.5) return this.caveBossIntro();
    if (d(48, 104) < 3.2) return this.exit();
    for (const c of this.chests) if (!c.taken && d(c.x, c.z) < 3) { c.taken = true; Snd.sfx('chest'); runScript(async () => { if (c.loot[0] === 'gold') { G.gold += c.loot[1]; await UI.say(`打开了宝箱。\n得到了 ${c.loot[1]} G！`); } else { G.inv[c.loot[1]] = (G.inv[c.loot[1]] || 0) + c.loot[2]; await UI.say(`打开了宝箱。\n得到了 ${ITEMS[c.loot[1]].n} ×${c.loot[2]}！`); } }); return; }
  },
  triggers(dt, room) {
    this.encT = (this.encT === undefined ? 5 : this.encT) - dt;
    // 深处出口：打赢巨蟹后提示
    const P = this.P;
    if (!G.flags.crab && !this.bossStarted && Math.hypot(P.x - 48, P.z - 44) < 14) { this.caveBossIntro(); return; }
    if (this.encT <= 0 && P.z < 80 && P.z > 28) { this.encT = rr(9, 15); if (this.roomAt(P.x, P.z) || this.inside(P.x, P.z) > 1) { const ids = rpick(GROUPS.cave); const list = ids.map((id, i) => { const a = rnd() * TAU, r = rr(7, 10); return { id, x: clamp(P.x + Math.cos(a) * r, 8, 88), z: clamp(P.z + Math.sin(a) * r, 8, 112) }; }); Combat.start({ list, onWin: () => { Snd.bgm('dungeon'); this.encT = rr(12, 20); } }); Snd.bgm('battle'); } }
  },
  caveBossIntro() {
    if (this.bossStarted) return; this.bossStarted = true;
    runScript(async () => {
      Snd.bgm(''); Game.mode = 'cine'; this.P.yaw = Math.PI; this.P.camYaw = Math.PI;
      await UI.say('呜哇啊啊！别、别过来！', '少年');
      await UI.say('一只披着铁甲的巨蟹，正把一个少年逼向墙角。');
      await UI.say('……趴下，小鬼。', '红狼');
      Snd.sfx('alarm'); UI.showBanner('WANTED！', '赏金首「铁甲巨蟹」', 2.2, '#ff5040'); await UI.wait(0.9);
      Snd.bgm('boss'); Game.mode = 'cave';
      Combat.start({ list: [{ id: 'crab', x: 48, z: 44 }], onWin: () => { G.flags.crab = 1; this.onBossWin(); }, boss: true });
      this.P.x = 48; this.P.z = 53.5; this.P.yaw = Math.PI; this.P.camYaw = Math.PI; this.P.camPitch = 0.36; this.P.camD = 5.6;
    });
  },
  onBossWin() {
    runScript(async () => {
      Snd.bgm(''); await UI.wait(0.6);
      await UI.say('好、好厉害……！\n大叔，你就是怪物猎人吗？', '少年');
      await UI.say('回家去。这儿不是小鬼该来的地方。', '红狼');
      await UI.say(['……我才不是小鬼！\n总有一天，我也会有一辆自己的战车！', '到那时候，我一定比大叔你还厉害！'], '少年');
      G.flags.kidHome = 1; this.kid = null; Snd.sfx('door');
      Snd.bgm('dungeon'); await UI.say('少年一溜烟跑出了山洞。\n…………倒是有几分骨气。');
      Game.mode = 'cave';
    });
  },
  /* 洞内伤害入口（Combat.damagePlayer 在 cave 模式调用） */
  hurt(dmg) {
    const h = G.hero; if (Game.god) return;
    const d = Math.max(1, Math.round(dmg - heroDef() * 0.5)); h.hp = Math.max(0, h.hp - d);
    Num.spawn(this.P.x, this.height(this.P.x, this.P.z) + 2.0, this.P.z, '-' + d, '#ff5040', 1); Snd.sfx('hurt'); GLR.damage = 0.8;
    if (h.hp <= 0) { this.active = false; Game.onPlayerDown(); }
  },
  /* ---------- 画面 ---------- */
  camGet() { const P = this.P; return { eye: P.cam || [48, 4, 112], look: P.look || [48, 1.5, 104], fov: 62, near: 0.2, far: 140, shake: (Tank.camShake || 0) * 0.25 }; },
  draw() {
    const R = GLR, gl = R.gl, P = this.P, t = GLR.time;
    // 环境：黑，火把点光（前 4 盏点光），雾很浓
    R.updateSunScreen();
    R.draw(this.floorMesh, IDENT, { noShadow: true, specMul: 0.6 });
    R.draw(this.wallMesh, IDENT, { noShadow: true });
    R.draw(this.ceilMesh, IDENT, { noShadow: true });
    R.draw(this.stal, IDENT, { noShadow: true });
    // 火把（最近的四盏占用点光源槽位）
    const torchD = this.torches.map(([x, z, on], i) => ({ i, x, z, on, d: Math.hypot(x - P.x, z - P.z) })).filter(o => o.on && o.d < 60).sort((x, y) => x.d - y.d);
    const slot = new Map(); for (let k = 0; k < 4 && k < torchD.length; k++) slot.set(torchD[k].i, k);
    for (const o of torchD) {
      const { i, x, z } = o; const gy = this.height(x, z); M4.trs(MATT, [x, gy, z], 0, 0, 0, 1); R.draw(this.obj.torchMesh, MATT, { noShadow: true });
      // 火焰：外焰尾迹（kind 8）+ 内焰亮核 + 上升余烬 + 零星烟团
      if (FRAME % 2 === 0) {
        Part.spawn(x + rr(-0.05, 0.05), gy + 1.40, z + rr(-0.05, 0.05), rr(-0.12, 0.12), 1.1 + Math.sin(t * 13 + i) * 0.3, rr(-0.12, 0.12), rr(0.22, 0.42), rr(0.16, 0.24), [2.6, 1.15, 0.35], { grav: -1.4, glow: 1, drag: 0.6, a0: 0.85, kind: 8, stretch: rr(0.5, 0.85), seed: i * 1.7 + FRAME * 0.13 });
        Part.spawn(x + rr(-0.06, 0.06), gy + 1.42, z + rr(-0.06, 0.06), rr(-0.15, 0.15), rr(0.4, 0.9), rr(-0.15, 0.15), rr(0.18, 0.3), rr(0.12, 0.18), [3.2, 2.0, 0.8], { grav: -1.0, glow: 1, drag: 0.8, a0: 0.9, kind: 4, seed: i * 3.1 });
      }
      if (rnd() < 0.22) Part.spawn(x + rr(-0.1, 0.1), gy + 1.5, z + rr(-0.1, 0.1), rr(-0.5, 0.5), rr(1.2, 2.6), rr(-0.5, 0.5), rr(0.7, 1.5), rr(0.035, 0.06), [2.4, 0.9, 0.25], { grav: -0.9, glow: 1, drag: 0.4, a0: 0.95, kind: 5, spin: rr(3, 9), turb: 0.35, seed: i * 5.3 });
      if (rnd() < 0.10) Part.spawn(x + rr(-0.05, 0.05), gy + 1.75, z + rr(-0.05, 0.05), rr(-0.2, 0.2), rr(0.7, 1.3), rr(-0.2, 0.2), rr(1.0, 1.8), rr(0.22, 0.36), [0.09, 0.085, 0.08], { grav: -0.5, drag: 0.9, grow: 0.42, a0: 0.30, fadeIn: 0.15, kind: 1, spin: rr(-0.8, 0.8), turb: 0.25, seed: i * 2.3 });
      const si = slot.get(i); if (si !== undefined) { const pl = R.pl[si], pc = R.plc[si]; const r = 13.5 + Math.sin(t * 9 + i) * 0.6; pl[0] = x; pl[1] = gy + 1.6; pl[2] = z; pl[3] = r; const k = 5.0 + Math.sin(t * 11 + i * 2) * 0.7; pc[0] = 1.0 * k; pc[1] = 0.52 * k; pc[2] = 0.2 * k; }
    }
    // 爆炸/枪口闪光
    { const pl = R.pl[1], pc = R.plc[1]; if (Lights.flash > 0.02) { const gy0 = this.height(P.x, P.z); pl[0] = P.x + Math.sin(P.wantYaw === undefined ? P.yaw : P.wantYaw) * 6; pl[1] = gy0 + 1.8; pl[2] = P.z + Math.cos(P.wantYaw === undefined ? P.yaw : P.wantYaw) * 6; pl[3] = 16; const k = Lights.flash * 6; pc[0] = 1 * k; pc[1] = 0.62 * k; pc[2] = 0.3 * k; } else { pl[3] = 0.01; pc[0] = pc[1] = pc[2] = 0; } }
    // 主角随身微光
    { const pl = R.pl[3], pc = R.plc[3]; const gy0 = this.height(P.x, P.z); pl[0] = P.x; pl[1] = gy0 + 2.6; pl[2] = P.z; pl[3] = 9; pc[0] = 1.1; pc[1] = 0.68; pc[2] = 0.45; }
    // 宝箱
    if (!this.obj.chestMesh) { const c = makeChest(); this.obj.chestMesh = c.base; this.obj.chestLid = c.lid; }
    for (const c of this.chests) { if (c.taken) continue; const gy = this.height(c.x, c.z); M4.trs(MATT, [c.x, gy - 0.14, c.z], 0.4, 0, 0, 0.85); R.draw(this.obj.chestMesh, MATT, { noShadow: true }); }
    const useP = typeof People !== 'undefined' && People.ok();
    const talking = UI.busy() && UI.stack.length && UI.stack[UI.stack.length - 1].modalType === 'say';
    // 少年
    if (this.kid && !G.flags.kidHome && !G.flags.crab) {
      const kgy = this.height(this.kid.x, this.kid.z), kyaw = Math.atan2(P.x - this.kid.x, P.z - this.kid.z);
      if (useP) {
        if (!this.obj.kidSt) this.obj.kidSt = People.state('idle', 0.3);
        People.advance(this.obj.kidSt, talking ? 'talk' : 'idle', 1 / 60, 1);
        People.draw(People.looks.kid, this.kid.x, kgy, this.kid.z, kyaw, this.obj.kidSt, { noShadow: true });
      } else { if (!this.obj.kid) this.obj.kid = makePerson(PERSON_DEF.kid).body; M4.trs(MATT, [this.kid.x, kgy, this.kid.z], kyaw, 0, 0, 1); R.draw(this.obj.kid, MATT, { noShadow: true }); }
    }
    // 红狼（徒步）：CC0 骨骼角色（待机 / 慢跑 / 冲刺 / 瞄准 / 射击），步枪随身
    const gy = this.height(P.x, P.z); const wyaw = P.wantYaw !== undefined && this.firing ? P.wantYaw : P.yaw;
    const rk = P.attacking > 0 ? 1 : 0; P.attacking = Math.max(0, (P.attacking || 0) - 1 / 60);
    if (useP) {
      if (!this.obj.wolfSt) this.obj.wolfSt = People.state('idle', 0);
      const ws = this.obj.wolfSt;
      if (this.firing && !this._wasFiring) { ws.clip = 'shoot'; ws.t = 0; ws.prev = null; ws.fade = 0; }
      this._wasFiring = this.firing;
      if (!this.firing && ws.clip === 'shoot' && ws.t < 0.5) People.advance(ws, 'shoot', 1 / 60, 1.3);
      else People.advance(ws, this.firing ? 'aim' : (P.moving ? (P.sprinting ? 'sprint' : 'run') : 'idle'), 1 / 60, 1);
      People.draw(People.LOOKS.wolf, P.x, gy, P.z, wyaw, ws, { noShadow: true });
      if (!this.obj.rifle) this.obj.rifle = ensureMesh('rifle', makeRifle);
      // 步枪：瞄准时端在胸前，行走时斜挎在身侧
      const aim = this.firing || ws.clip === 'shoot';
      const baseR = M4.trs(MATT, [P.x, gy, P.z], wyaw, 0, 0, 1);
      M4.trs(MATT2, aim ? [0.13, 1.36 - rk * 0.02, 0.34] : [0.27, 0.98, 0.12], 0, aim ? -0.02 : 0.55, 0, 1); const tg = new Float32Array(16); M4.mul(tg, baseR, MATT2); R.draw(this.obj.rifle, tg, { noShadow: true });
    } else {
      if (!this.obj.wolf) this.obj.wolf = makeWolf();
      if (P.moving) this.walkPh = (this.walkPh || 0) + 13 * 0.033; else this.walkPh = (this.walkPh || 0) * 0.85;
      const bob = P.moving ? Math.abs(Math.sin(this.walkPh || 0)) * 0.03 : 0;
      const base = M4.trs(MATT, [P.x, gy + bob, P.z], wyaw, rk ? -0.06 : 0, 0, 1);
      if (this.obj.wolf.parts) {
        drawPerson(MATT, this.obj.wolf, P.x, gy, P.z, wyaw, this.walkPh || 0, P.moving ? 0.55 : 0.05, { noShadow: true });
        M4.trs(MATT2, [0.3, 1.17 + bob, 0.2], 0, rk ? -0.05 : 0.3, 0, 1); const tg = new Float32Array(16); M4.mul(tg, base, MATT2); R.draw(this.obj.wolf.gun, tg, { noShadow: true });
      } else {
        R.draw(this.obj.wolf.body, base, { noShadow: true });
        M4.trs(MATT2, [0.42, 1.05, 0.42], 0, rk ? -0.15 : 0.1, 0, 1.15); const tg = new Float32Array(16); M4.mul(tg, base, MATT2); R.draw(this.obj.wolf.gun, tg, { noShadow: true });
      }
    }
    // 敌人
    Combat.drawEnemies && Combat.drawEnemies();
    Combat.drawTelegraphs && Combat.drawTelegraphs();
    Combat.drawProjectiles && Combat.drawProjectiles();
  },
  shadow() { },
  hud(g, dt) {
    const h = G.hero, P = this.P;
    // 洞内 HUD：HP + 武器 + 操作提示
    const vp = UI.vp(), hx = vp.x0 + 26, hy = vp.y0 + 22;
    UI.panelBox(g, hx, hy, 310, 96, { r: 10, bg: 'rgba(10,8,12,.66)', border: 'rgba(255,190,120,.28)' });
    UI.text(g, '红狼', hx + 16, hy + 8, { size: 22, bold: true, col: '#ff6050' }); UI.text(g, 'Lv ' + h.lv, hx + 64, hy + 12, { size: 17, col: '#c8c0b0' });
    UI.text(g, `HP ${h.hp}/${h.mhp}`, hx + 284, hy + 10, { size: 17, align: 'right', col: h.hp < h.mhp * .3 ? '#ff6050' : '#f0e8d8' });
    UI.bar(g, hx + 16, hy + 38, 278, 9, h.hp / h.mhp, h.hp < h.mhp * .3 ? '#ff4030' : '#58d068');
    UI.text(g, `${WPN[h.wpn].n} +${lvOf('wpn', h.wpn) - 1}　攻 ${atkOf('wpn', h.wpn)}`, hx + 16, hy + 62, { size: 15, col: '#e0d8c8' }); UI.text(g, '左键/J 射击　WASD 移动　Shift 疾跑　按住右键拖动 转视角　E 互动/离开', hx + 16, hy + 80, { size: 13, col: '#b8b0a0' });
    // 准星
    if (!UI.busy()) {
      let lt = null, bs = 1e9; const ox = P.x, oz = P.z, fdx = Math.sin(wyawOf(P)), fdz = Math.cos(wyawOf(P));
      for (const e of Combat.enemies) { if (e.dead) continue; const dx = e.x - ox, dz = e.z - oz, d = Math.hypot(dx, dz); const ang = Math.acos(clamp((dx * fdx + dz * fdz) / (d || 1), -1, 1)); if (ang < 0.2 && d < bs) { bs = d; lt = e; } }
      const p = lt ? Game.project(lt.x, lt.y + (lt.height || 0) + 1.0 * lt.scale, lt.z) : null;
      const sc0 = UI.sc(), mdx0 = In3.mouse.px === undefined ? 640 : (In3.mouse.px - sc0.ox) / sc0.k, mdy0 = In3.mouse.py === undefined ? 360 : (In3.mouse.py - sc0.oy) / sc0.k;
      const cx = p && p.vis ? p.x : mdx0, cy = p && p.vis ? p.y : mdy0;
      if (lt) { const s = 20 + Math.sin(UI.frames * 0.2) * 2; g.strokeStyle = '#ff5040'; g.lineWidth = 2.5; g.beginPath(); g.arc(cx, cy, s, 0, TAU); g.stroke(); g.beginPath(); g.moveTo(cx - s - 8, cy); g.lineTo(cx - s + 6, cy); g.moveTo(cx + s - 6, cy); g.lineTo(cx + s + 8, cy); g.stroke(); UI.text(g, `${lt.name}  ${Math.max(0, Math.ceil(lt.hp))}/${lt.maxHp}`, cx, cy - s - 30, { size: 17, bold: true, align: 'center', col: '#ffd0c0', stroke: 'rgba(20,6,6,.9)', sw: 4 }); }
      else { g.strokeStyle = 'rgba(255,255,255,.8)'; g.lineWidth = 2; g.beginPath(); g.arc(cx, cy, 9, 0, TAU); g.stroke(); g.beginPath(); g.moveTo(cx - 16, cy); g.lineTo(cx - 6, cy); g.moveTo(cx + 6, cy); g.lineTo(cx + 16, cy); g.moveTo(cx, cy - 16); g.lineTo(cx, cy - 6); g.moveTo(cx, cy + 6); g.lineTo(cx, cy + 16); g.stroke(); }
    }
    // 提示
    let tip = null; const d = (x, z) => Math.hypot(x - P.x, z - P.z);
    if (!UI.busy()) { if (this.kid && !G.flags.kidHome && !G.flags.crab && d(this.kid.x, this.kid.z) < 3.5) tip = 'E  查看少年'; else if (d(48, 104) < 3.2) tip = 'E  离开山洞'; else for (const c of this.chests) if (!c.taken && d(c.x, c.z) < 3) tip = 'E  打开宝箱'; }
    if (tip) { const w = UI.tw(g, tip, 24, true) + 60, ty = vp.y1 - 72; UI.panelBox(g, 640 - w / 2, ty, w, 46, { r: 23, bg: 'rgba(14,10,12,.82)', border: 'rgba(255,200,120,.6)' }); UI.text(g, tip, 640, ty + 8, { size: 24, bold: true, align: 'center', col: '#ffe6b0' }); }
    // Boss 血条
    const bh = UI.bossHp; if (bh && bh.e && !bh.e.dead && bh.e.hp > 0) { const e = bh.e, w = 560, bx = 640 - w / 2, by = vp.y0 + 112; UI.panelBox(g, bx - 16, by - 34, w + 32, 74, { r: 10, bg: 'rgba(10,6,8,.72)', border: 'rgba(255,90,70,.55)' }); UI.text(g, e.name + (e.st.closed ? '（硬化）' : ''), bx, by - 28, { size: 22, bold: true, col: '#ffd0c0' }); UI.text(g, `${Math.max(0, Math.ceil(e.hp))} / ${e.maxHp}`, bx + w, by - 26, { size: 17, align: 'right', col: '#ffe0d0' }); UI.bar(g, bx, by + 4, w, 14, clamp(e.hp / e.maxHp, 0, 1), '#e03028'); }
    Num.draw((wx, wy, wz) => { const p = Game.project(wx, wy, wz); return { ctx: g, x: p.x, y: p.y, vis: p.vis && p.d < 60 }; });
  },
};
const MATT = new Float32Array(16), MATT2 = new Float32Array(16);
function wyawOf(P) { return P.wantYaw !== undefined ? P.wantYaw : P.yaw; }
/* 让洞内也可以用键盘直接触发 */
function CaveEnter() { Cave.enter(); }

/* 调试/测试接口（只读为主；不影响正常游玩） */
window.RW3 = { G, Tank, World, Combat, Cave, UI, Sk, Wx, Fx, Weapons, Interact, Encounters, Game, GLR, In3, Part, Num, C, M4, V3, POI, Water, IDENT, render: (dt) => Render.draw(dt || 0.016), tick: (dt) => tick(dt || 0.016), Game_: null };
