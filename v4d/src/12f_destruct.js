/* =====================================================================
 *  12f 可破坏系统：植被 / 路障 / 残骸 / 小建筑 / 民居
 *       - 副炮子弹、主炮爆炸、战车冲撞都会造成伤害
 *       - 血量归零：碎成木屑 / 石块 / 瓦砾粒子，移除碰撞体，可继续行驶通过
 *       - 民居被摧毁后变成半埋的废墟堆；据点围墙 / 铁门 / 山口路障等剧情要害不受影响
 * ===================================================================== */
World.destruct = [];
World.destructByCol = null;
World.regDestruct = function (o) {
  (this.destruct = this.destruct || []).push(o); return o;
};
/* 通用：注册一个可破坏物体（供 populate / buildTown 调用） */
World.addBreakable = function (o) {
  // o:{ kind, x, z, y, r, hy, hp, label, col, cols:[colliders], prop, mesh, pieces, mat, size }
  o.hp = o.hp === undefined ? 30 : o.hp; o.maxHp = o.hp; o.dead = false; o.flash = 0;
  (this.destruct = this.destruct || []).push(o);
  return o;
};
/* 子弹线段 vs 可破坏物体（圆柱近似：水平距离 < r + pad，且高度在 [y, y+hy] 内）；返回最近命中 {t, x,y,z, d} */
World.segHitDestruct = function (ax, ay, az, bx, by, bz, pad) {
  const D = this.destruct; if (!D || !D.length) return null;
  const vx = bx - ax, vy = by - ay, vz = bz - az, L2 = vx * vx + vz * vz || 1e-6; let best = null, bt = 1e9;
  for (let i = 0; i < D.length; i++) {
    const d = D[i]; if (d.dead) continue;
    const dx = d.x - ax, dz = d.z - az; if (dx * dx + dz * dz > (d.r + 8 + (Math.hypot(vx, vz) + 2)) * (d.r + 8 + (Math.hypot(vx, vz) + 2))) continue;
    let t = (dx * vx + dz * vz) / L2; t = clamp(t, 0, 1);
    const qx = ax + vx * t, qz = az + vz * t, hd = Math.hypot(qx - d.x, qz - d.z);
    if (hd > d.r + (pad || 0)) continue;
    const qy = ay + vy * t; if (qy < d.y - 0.3 || qy > d.y + d.hy + 0.3) {
      // 可能线段在圆柱高度区间内更早相交：近似取 t 重新算高度（简单处理：检查两端高度）
      if (!((ay > d.y - 0.2 && ay < d.y + d.hy + 0.2) || (by > d.y - 0.2 && by < d.y + d.hy + 0.2))) continue;
    }
    if (t < bt) { bt = t; best = { t, x: ax + vx * t, y: clamp(qy, d.y + 0.2, d.y + d.hy), z: az + vz * t, d }; }
  }
  return best;
};
/* 范围伤害（主炮爆炸 / 油桶殉爆） */
World.dmgAt = function (x, z, radius, dmg) {
  const D = this.destruct; if (!D || !D.length) return false; let any = false;
  for (let i = 0; i < D.length; i++) {
    const d = D[i]; if (d.dead) continue;
    const dd = Math.hypot(d.x - x, d.z - z); if (dd > radius + d.r) continue;
    const fall = clamp(1 - dd / (radius + d.r), 0.3, 1);
    this.hitDestruct(d, dmg * fall, x, d.y + d.hy * 0.5, z); any = true;
  }
  return any;
};
/* 命中一次 */
World.hitDestruct = function (d, dmg, hx, hy, hz) {
  if (!d || d.dead) return;
  d.hp -= Math.max(1, dmg); d.flash = 0.16; d.lastHit = FRAME;
  if (d.hp <= 0) this.breakDestruct(d, hx, hy, hz);
};
/* 摧毁：粒子 + 移除碰撞 + 废墟 */
World.breakDestruct = function (d, hx, hy, hz) {
  if (d.dead) return; d.dead = true;
  const x = d.x, z = d.z, y = d.y, c = d.col || [0.5, 0.42, 0.32], big = !!(d.cols && d.cols.length);
  // 碰撞体失效
  if (d.cols) for (const cl of d.cols) { cl.dead = true; }
  if (d.col) d.col.dead = true;
  if (d.prop) d.prop.dead = true;
  const hx0 = hx === undefined ? x : hx, hz0 = hz === undefined ? z : hz;
  if (d.pieces === 'tree') {
    // 树 / 仙人掌 / 杆：木屑 / 叶片碎片 + 扬尘
    for (let i = 0; i < 26; i++) Part.spawn(x + rr(-0.4, 0.4), y + rr(0.4, d.hy || 3), z + rr(-0.4, 0.4), rr(-6, 6), rr(2, 9), rr(-6, 6), rr(0.6, 1.4), rr(0.07, 0.17), [c[0] * rr(0.7, 1.15), c[1] * rr(0.7, 1.15), c[2] * rr(0.7, 1.15)], { kind: 6, grav: 15, drag: 0.3, a0: 1, spin: rr(-12, 12), bounce: true, ground: y + 0.06, fadeIn: 0, rot: rnd() * TAU });
    for (let i = 0; i < 8; i++) FxB.puff(x + rr(-0.6, 0.6), y + rr(0.3, 1.6), z + rr(-0.6, 0.6), rr(-2.5, 2.5), rr(1, 3), rr(-2.5, 2.5), rr(0.8, 1.5), rr(0.5, 0.9), [0.55, 0.48, 0.36], { a0: 0.42, grav: -0.3, grow: 1.0 });
    Snd.sfx('crash');
  } else if (d.pieces === 'rubble') {
    // 路障 / 残骸 / 帐篷：大块碎片 + 浓烟
    boomFx(hx0, y + 1, hz0, 1.2, [1, 0.7, 0.4]);
    for (let i = 0; i < 30; i++) Part.spawn(x + rr(-d.r * 0.6, d.r * 0.6), y + rr(0.3, d.hy * 0.7), z + rr(-d.r * 0.6, d.r * 0.6), rr(-8, 8), rr(3, 11), rr(-8, 8), rr(0.8, 1.7), rr(0.1, 0.26), [c[0] * rr(0.7, 1.2), c[1] * rr(0.7, 1.2), c[2] * rr(0.7, 1.2)], { kind: 6, grav: 17, drag: 0.2, a0: 1, spin: rr(-11, 11), bounce: true, ground: y + 0.08, fadeIn: 0, rot: rnd() * TAU });
    for (let i = 0; i < 12; i++) FxB.puff(x + rr(-1, 1), y + rr(0.5, 2), z + rr(-1, 1), rr(-4, 4), rr(1, 4), rr(-4, 4), rr(1.2, 2.2), rr(0.7, 1.2), [0.4, 0.36, 0.32], { a0: 0.5, grav: -0.35, grow: 1.0 });
    Snd.sfx('boom');
  }
  if (d.onBreak) d.onBreak(d);
};
/* 民居摧毁：换成瓦砾堆并清掉墙体碰撞 */
World.breakBuilding = function (b, hx, hz) {
  if (!b || b.ruined) return; b.ruined = true;
  const x = b.x, z = b.z, y = b.y;
  b.prop.dead = true;
  for (const cl of b.cols) cl.dead = true;
  if (b.doorCol) b.doorCol.dead = true;
  const wallC = b.wallC || [0.6, 0.5, 0.4], roofC = b.roofC || [0.5, 0.3, 0.25];
  // 瓦砾堆（新的 prop）
  if (!b.rubbleMesh) b.rubbleMesh = makeRubble(b.w, b.d, b.h, b.wall || '#b89a74', b.roofCol || '#8a3a2a');
  b.rubbleProp = World.addProp(b.rubbleMesh, x, z, b.ry, 1, { shadow: true, y: y + 0.02, cull: 300, opt: { noCast: 1 } });
  // 局部坐标点 → 世界
  const cs = Math.cos(b.ry), sn = Math.sin(b.ry); const L2W = (lx, lz) => [x + lx * cs + lz * sn, z - lx * sn + lz * cs];
  const mx = hx === undefined ? x : hx, mz = hz === undefined ? z : hz;
  // 连锁大爆炸：中心 + 两翼
  boomFx(mx, y + 1.6, mz, 2.1, [1, 0.68, 0.36]); lightFlashAt(1.8, [1, 0.62, 0.3], mx, y + 2, mz);
  for (const [ox, oz, dl] of [[-b.w * 0.28, 0, 0.12], [b.w * 0.28, 0, 0.22], [0, -b.d * 0.2, 0.34], [0, b.d * 0.2, 0.42]]) { const p = L2W(ox, oz); Combat.after(dl, () => { if (Game.mode === 'title' || Game.mode === 'ending') return; boomFx(p[0], y + 1.4, p[1], 1.3, [1, 0.62, 0.32]); Snd.sfx('boom'); lightFlashAt(1.0, [1, 0.6, 0.3], p[0], y + 2, p[1]); }); }
  Tank.shake(1.2); Snd.sfx('cannon');
  // 飞溅的墙体 / 屋顶碎片
  for (let i = 0; i < 70; i++) {
    const p = L2W(rr(-b.w / 2, b.w / 2), rr(-b.d / 2, b.d / 2)); const cc = rnd() < 0.72 ? wallC : roofC;
    Part.spawn(p[0], y + rr(0.4, b.h), p[1], rr(-11, 11), rr(4, 17), rr(-11, 11), rr(1.2, 2.6), rr(0.14, 0.42), [cc[0] * rr(0.65, 1.2), cc[1] * rr(0.65, 1.2), cc[2] * rr(0.65, 1.2)], { kind: 6, grav: 17, drag: 0.18, a0: 1, spin: rr(-10, 10), bounce: true, ground: y + 0.1, fadeIn: 0, rot: rnd() * TAU });
  }
  // 大团烟尘
  for (let i = 0; i < 44; i++) { const p = L2W(rr(-b.w / 2, b.w / 2), rr(-b.d / 2, b.d / 2)); const hot = i < 14; FxB.puff(p[0], y + rr(0.6, b.h), p[1], rr(-4, 4), rr(1.2, 5.5), rr(-4, 4), rr(1.6, 3.4), rr(0.8, 1.7), hot ? [0.62, 0.38, 0.24] : [rr(0.3, 0.45), rr(0.27, 0.4), rr(0.24, 0.36)], { a0: hot ? 0.55 : 0.62, grav: -0.45, drag: 0.8, grow: 1.1, fadeIn: 0.05 }); }
  // 冲击波环
  FxB.ring(x, y + 0.25, z, 1.5, Math.max(b.w, b.d) * 1.25, 0.5, [1.7, 1.25, 0.8], 0.8);
  FxB.ring(x, y + 0.3, z, 0.8, Math.max(b.w, b.d) * 0.8, 0.36, [2.6, 2.1, 1.5], 0.6);
  // 该建筑里的可破坏道具也一并炸掉
  for (const t of (World.things || [])) { if (!t.dead && Math.abs(t.x - x) < b.w && Math.abs(t.z - z) < b.d) World.hitThing(t, 99); }
  // 建筑里外的行人被吓跑（无碰撞小事）
  UI.toastMsg(`${b.label} 被夷为平地！`, '', '#ffb070', 2.4);
  if (World.dmgLog) World.dmgLog.push(b.label);
};
/* 战车冲撞：撞墙时对正前方可破坏物体造成撞击伤害 */
World.tankRam = function (spd, px, pz, fx, fz) {
  if (spd < 9) return;
  // 检查车身前方（沿行进方向）的一小段路径：把正面墙体碰撞盒沿接触法向往外推一点作为撞击点
  let any = null, bt = null;
  for (const b of this.colliders) {
    if (b.open || b.dead || !b.owner || b.owner.ruined) continue;
    const bd = b.owner; if (bd.lastRam && FRAME - bd.lastRam <= 3) continue;
    for (let s = 0.5; s <= 4.2 && !any; s += 0.6) {
      const tx = px + fx * s, tz = pz + fz * s, dx = tx - b.x, dz = tz - b.z;
      if (!b.box) { const rr = (b.r || 1) + 0.6; if (dx * dx + dz * dz < rr * rr) { any = bd; bt = [tx, tz]; } }
      else { const c = Math.cos(-b.ry), sn = Math.sin(-b.ry), lx = dx * c + dz * sn, lz = -dx * sn + dz * c; if (Math.abs(lx) < b.hx + 1.7 && Math.abs(lz) < b.hz + 1.7) { any = bd; bt = [tx, tz]; } } // 战车宽约 3m：车身擦到就算撞上
    }
    if (any) break;
  }
  if (any) { any.lastRam = FRAME; this.hitDestruct(any, spd * 3.4, bt[0], any.y + 1, bt[1]); FxB.sparks(bt[0], any.y + 1.2, bt[1], 14, 13, [2.4, 1.6, 0.8], 0.08, 0.4, { dx: -fx, dy: 0.4, dz: -fz, spread: 0.9, grav: 12, streak: 0.04 }); }
};
/* 民居废墟网格：塌墙、断梁、瓦砾堆、残留地台 */
function makeRubble(w, d, h, wallHex, roofHex) {
  const m = new MB(), wall = C(wallHex || '#b89a74'), wallD = mul3(wall, 0.66), roofC = C(roofHex || '#8a3a2a'), roofD = mul3(roofC, 0.7), wood = C('#5a3e28'), stone = C('#6e665c');
  reseed(((w * 131 + d * 17 + h * 7) | 0) || 3);
  // 地基碎石圈
  m.box(0, 0.14, 0, w * 1.02, 0.3, d * 1.02, stone, { spec: .05, top: mul3(stone, 0.8) });
  // 四周残墙：每边 2~3 段参差不齐的低墙，朝外倾倒
  const segs = [[0, 0, 0, -d / 2, -1], [0, 0, 0, d / 2, 1], [0, -w / 2, 1, 0, -1], [0, w / 2, 1, 0, 1]];
  for (const [sx, cz, axis, fixed, side] of segs) {
    const L = axis === 0 ? w : d, n = Math.max(2, Math.round(L / 2.6));
    for (let i = 0; i < n; i++) {
      const u = -L / 2 + (i + 0.5) * L / n, hh = rr(0.5, 1.9), sl = rr(-0.35, 0.35), lean = rr(0.15, 0.55);
      const f0 = m.nv;
      if (axis === 0) { const zz = side * (d / 2 - 0.2); m.box(u, hh / 2, zz, L / n * rr(0.7, 0.98), hh, 0.34, i % 2 ? wall : wallD, { spec: .05, top: wallD }); m.rotZ(f0, sl, u, 0, 0); m.rotX(f0, lean * side, u, 0, zz); }
      else { const xx = side * (w / 2 - 0.2); m.box(xx, hh / 2, u, 0.34, hh, L / n * rr(0.7, 0.98), i % 2 ? wallD : wall, { spec: .05, top: wallD }); m.rotZ(f0, sl, 0, 0, u); m.rotZ(f0, -lean * side, xx, 0, u); }
    }
    void sx; void cz; void fixed;
  }
  // 中央瓦砾堆：多层带斜度的碎块
  for (let i = 0; i < 26; i++) {
    const a = rnd() * TAU, r = Math.sqrt(rnd()) * Math.min(w, d) * 0.42, px = Math.cos(a) * r, pz = Math.sin(a) * r * (d / w + 0.25);
    const hh = clamp(1.7 * (1 - r / (Math.min(w, d) * 0.5)) + rr(0.1, 0.6), 0.25, 2.0), sw = rr(0.4, 1.15), sd = rr(0.3, 0.9), sh2 = rr(0.25, 0.6);
    const f0 = m.nv; const cc = i % 4 === 0 ? roofD : (i % 4 === 1 ? wood : (i % 2 ? wall : wallD));
    m.box(px, hh, pz, sw, sh2, sd, cc, { spec: .05, top: mul3(cc, 1.1) }); m.rotY(f0, rnd() * TAU, px, hh, pz); m.rotX(f0, rr(-0.6, 0.6), px, hh, pz); m.rotZ(f0, rr(-0.5, 0.5), px, hh, pz);
  }
  // 断梁 / 屋架
  for (let i = 0; i < 5; i++) { const f0 = m.nv; const px = rr(-w * 0.3, w * 0.3), pz = rr(-d * 0.3, d * 0.3), hh = rr(0.7, 1.7); m.cyl(-1.1, 0, 0, 1.1, 0, 0, 0.09, 0.07, 6, wood, { spec: .08 }); m.rotZ(f0, rr(0.2, 0.75), 0, 0, 0); m.rotY(f0, rnd() * TAU, 0, 0, 0); m.move(f0, px, hh, pz); }
  // 屋顶铁皮 / 瓦片残片
  for (let i = 0; i < 6; i++) { const f0 = m.nv; const px = rr(-w * 0.36, w * 0.36), pz = rr(-d * 0.36, d * 0.36); m.box(px, rr(0.5, 1.3), pz, rr(0.8, 1.6), 0.07, rr(0.6, 1.2), i % 2 ? roofC : roofD, { spec: .2 }); m.rotY(f0, rnd() * TAU, px, 0, pz); m.rotX(f0, rr(-0.7, 0.7), px, 0.9, pz); m.rotZ(f0, rr(-0.5, 0.5), px, 0.9, pz); }
  return m.build();
}

/* 受损裂纹（世界空间贴花，加法混合，按剩余血量显现）+ 民居受击闪光 */
World._crackVao = null; World._crackBuf = null;
World.drawDestruct = function (vp, eye) {
  const D = this.destruct; if (!D || !D.length) return;
  if (this.buildings) for (const b of this.buildings) if (b.flash > 0) b.flash = Math.max(0, b.flash - 0.03);
  // 只画 90m 内、且已经受过伤的
  const list = [];
  for (let i = 0; i < D.length; i++) { const d = D[i]; if (d.dead || d.hp >= d.maxHp) continue; const dx = d.x - eye[0], dz = d.z - eye[2]; if (dx * dx + dz * dz > 110 * 110) continue; const k = 1 - clamp(d.hp / d.maxHp, 0, 1); if (k > 0.02) list.push([d, k]); }
  for (const b of (this.buildings || [])) { if (b.ruined || b.hp >= b.maxHp) continue; const dx = b.x - eye[0], dz = b.z - eye[2]; if (dx * dx + dz * dz > 110 * 110) continue; const k = 1 - clamp(b.hp / b.maxHp, 0, 1); if (k > 0.02) { list.push([{ x: b.x, z: b.z, y: b.y, hy: b.h, r: Math.min(b.w, b.d) * 0.5, _bld: b }, k]); } }
  if (!list.length) return;
  const gl = GLR.gl, pr = GLR._progs.partAdd; if (!pr || !pr.p) return;
  if (!this._crackBuf) { this._crackBuf = gl.createBuffer(); this._crackVao = gl.createVertexArray(); }
  const dat = (this._crackData || (this._crackData = new Float32Array(64 * 120))); let q = 0;
  const put = (x, y, z, u, v, r, g, b, a, seed) => { if (q >= 64 * 10) return; const o = q * 12; dat[o] = x; dat[o + 1] = y; dat[o + 2] = z; dat[o + 3] = u; dat[o + 4] = v; dat[o + 5] = r; dat[o + 6] = g; dat[o + 7] = b; dat[o + 8] = a; dat[o + 9] = 10; dat[o + 10] = seed; dat[o + 11] = 0; q++; };
  for (const [d, k] of list) {
    const n = Math.round(3 + k * 9), seed = ((d.x * 13.7 + d.z * 7.3) % 10 + 10) % 10;
    for (let i = 0; i < n; i++) {
      const a = (seed * 1.7 + i * 2.4) % TAU, cw = Math.cos(a), sw = Math.sin(a);
      const cy = d.y + d.hy * (0.25 + ((i * 0.37) % 0.6)), len = (0.5 + ((i * 0.61) % 0.9)) * Math.min(d.r, 2.2) * 1.15, wd = 0.07 + k * 0.12;
      // 切线方向 + 上方向，拼一个面向相机的细长条（近似屏幕朝向）
      const tx = cw, tz = sw, sx = vp[0] * wd, sy = vp[4] * wd, sz = vp[8] * wd;
      const x0 = d.x - tx * len * 0.5, x1 = d.x + tx * len * 0.5, z0 = d.z - tz * len * 0.5, z1 = d.z + tz * len * 0.5, yy = cy;
      const col = [0.03, 0.025, 0.02], al = 0.86 * k;
      put(x0 - sx, yy - sy, z0 - sz, 0, 0, col[0], col[1], col[2], al, seed + i); put(x1 - sx, yy - sy, z1 - sz, 1, 0, col[0], col[1], col[2], al, seed + i); put(x1 + sx, yy + sy, z1 + sz, 1, 1, col[0], col[1], col[2], al, seed + i);
      put(x0 - sx, yy - sy, z0 - sz, 0, 0, col[0], col[1], col[2], al, seed + i); put(x1 + sx, yy + sy, z1 + sz, 1, 1, col[0], col[1], col[2], al, seed + i); put(x0 + sx, yy + sy, z0 + sz, 0, 1, col[0], col[1], col[2], al, seed + i);
    }
  }
  if (!q) return;
  gl.useProgram(pr.p); GLR._curProg = null;
  gl.uniformMatrix4fv(pr.u.uVP, false, vp); gl.uniform1f(pr.u.uTime, GLR.time);
  gl.bindVertexArray(GLR._partVao); gl.bindBuffer(gl.ARRAY_BUFFER, GLR._partBuf);
  gl.disable(gl.CULL_FACE); gl.depthMask(true);
  gl.bufferData(gl.ARRAY_BUFFER, dat.subarray(0, q * 12), gl.DYNAMIC_DRAW); gl.drawArrays(gl.TRIANGLES, 0, q * 6);
  gl.enable(gl.CULL_FACE); gl.bindVertexArray(null); GLR._curProg = null; GLR.setupLit();
};
