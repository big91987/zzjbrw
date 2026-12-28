/* =====================================================================
 *  08A 天气视觉：雨丝 / 尘卷风 / 雪 / 暴雪 / 余烬 / 闪电 / 雷暴乌云
 * ===================================================================== */
const WxFx = {
  drops: [], t: 0, acc: 0, bolt: null, boltT: 0, shown: 0,
  reset() { this.drops.length = 0; this.bolt = null; this.boltT = 0; },
  /* 相机位置与朝向（驱动/徒步/标题都可用） */
  camInfo() {
    const c = GLR.cam, eye = c.eye || [0, 5, 0], t = c.target || [0, 0, 10];
    let fx = t[0] - eye[0], fy = t[1] - eye[1], fz = t[2] - eye[2]; const l = Math.hypot(fx, fy, fz) || 1; fx /= l; fy /= l; fz /= l;
    // 右向量 = forward × up
    let rx = -fz, rz = fx; const rl = Math.hypot(rx, rz) || 1; rx /= rl; rz /= rl;
    return { eye, fx, fy, fz, rx, rz };
  },
  groundAt(mode, x, z, gyFn) { try { return gyFn(x, z); } catch (e) { return 0; } },
  spawnRain(c, n, col, a) {
    const cam = GLR.cam, eye = this.camInfo().eye; const mode = Game.mode;
    for (let i = 0; i < n && this.drops.length < 5200; i++) {
      // 在以相机前方为中心的盒子里随机生成
      const d = rr(1.5, 46), lat = rr(-30, 30), up = rr(-6, 24);
      const ci = this.camInfo();
      const x = eye[0] + ci.fx * d + ci.rx * lat, y = eye[1] + up, z = eye[2] + ci.fz * d + ci.rz * lat;
      const sp = rr(38, 54);
      this.drops.push({ kind: 'rain', x, y, z, vx: ci.fx * 6 - 2.5, vy: -sp, vz: ci.fz * 6 - 2.5, life: rr(0.7, 1.4), max: 1.4, r: col[0], g: col[1], b: col[2], a: a * rr(0.55, 1), w: rr(0.09, 0.16), len: rr(1.5, 2.6), shape: 2, ground: 0 });
    }
  },
  spawnSnow(c, n, col, a, storm) {
    const eye = this.camInfo().eye, ci = this.camInfo();
    for (let i = 0; i < n && this.drops.length < 8000; i++) {
      const d = rr(1.5, 52), lat = rr(-34, 34), up = rr(-5, 26);
      const x = eye[0] + ci.fx * d + ci.rx * lat, y = eye[1] + up, z = eye[2] + ci.fz * d + ci.rz * lat;
      const fall = rr(2.6, 5.2) * (storm ? 1.6 : 1);
      this.drops.push({ kind: 'snow', x, y, z, vx: (storm ? 14 : 2.6) + rr(-1.5, 1.5), vy: -fall, vz: (storm ? 12 : 2.6) + rr(-1.5, 1.5), life: rr(1.4, 2.6), max: 2.6, r: col[0], g: col[1], b: col[2], a: a * rr(0.55, 1), w: rr(0.035, 0.11) * (storm ? 0.85 : 1), shape: 1, wob: rnd() * 9, ground: 0 });
    }
  },
  spawnDust(c, n, col, a) {
    const eye = this.camInfo().eye, ci = this.camInfo();
    for (let i = 0; i < n && this.drops.length < 9000; i++) {
      const d = rr(1, 46), lat = rr(-28, 28), up = rr(-1.5, 9);
      const x = eye[0] + ci.fx * d + ci.rx * lat, y = eye[1] + up, z = eye[2] + ci.fz * d + ci.rz * lat;
      const sp = rr(14, 26);
      const grain = rnd() < 0.18;      // 小沙粒（亮、小，数量少）
      this.drops.push({ kind: 'dust', x, y, z, vx: -ci.fx * sp * 0.95 + rr(-5, 5), vy: rr(-0.4, 2.0), vz: -ci.fz * sp * 0.95 + rr(-5, 5), life: rr(1.0, 2.6), max: 2.6, r: col[0] * (grain ? 0.98 : 0.78), g: col[1] * (grain ? 0.86 : 0.7), b: col[2] * (grain ? 0.7 : 0.64), a: a * (grain ? rr(0.3, 0.6) : rr(0.1, 0.26)), w: grain ? rr(0.02, 0.045) : rr(0.3, 0.9), len: 0, shape: 0, wob: rnd() * 9, ground: 0 });
    }
  },
  spawnEmber(c, n, col, a) {
    const eye = this.camInfo().eye, ci = this.camInfo();
    for (let i = 0; i < n && this.drops.length < 9000; i++) {
      const d = rr(3, 30), lat = rr(-16, 16), up = rr(-2, 10);
      const x = eye[0] + ci.fx * d + ci.rx * lat, y = eye[1] + up, z = eye[2] + ci.fz * d + ci.rz * lat;
      this.drops.push({ kind: 'ember', x, y, z, vx: rr(-1.5, 1.5) + 1.2, vy: rr(1.5, 4.5), vz: rr(-1.5, 1.5) + 1.2, life: rr(1.4, 3.0), max: 3.0, r: 1.0, g: rr(0.45, 0.75), b: 0.2, a: a * rr(0.5, 1), w: rr(0.04, 0.1), shape: 0, wob: rnd() * 9, ground: 0 });
    }
  },
  update(dt) {
    this.t += dt; const W = Wx.cur, c = this.camInfo();
    if (Game.mode === 'cave' || Game.mode === 'ending') { if (this.drops.length) this.drops.length = 0; this.bolt = null; return; }
    const on = Game.mode !== 'cave' && Game.mode !== 'ending' && W && (W.rain > 0.02 || W.dust > 0.02 || W.snow > 0.02 || W.ember > 0.02);
    if (on) {
      if (W.rain > 0.03) this.spawnRain(c, Math.min(70, Math.round(W.rain * 90 * dt)), GLR.wxRainCol, 0.55 + 0.3 * W.rain);
      if (W.snow > 0.03) this.spawnSnow(c, Math.min(90, Math.round(W.snow * 150 * dt)), GLR.wxSnowCol, 0.85, W.snow > 0.62);
      if (W.dust > 0.03) this.spawnDust(c, Math.min(70, Math.round(W.dust * 85 * dt)), GLR.wxDustCol, 0.6 + 0.3 * W.dust);
      if (W.ember > 0.03) this.spawnEmber(c, Math.min(30, Math.round(W.ember * 40 * dt)), [1, 0.6, 0.25], 0.9);
    }
    // 更新粒子
    const L = this.drops, eye = c.eye; let n = 0;
    for (let i = 0; i < L.length; i++) {
      const p = L[i]; p.life -= dt; if (p.life <= 0) continue;
      if (p.kind === 'snow') { p.vx += Math.sin(this.t * 1.7 + p.wob) * 3.2 * dt; p.vz += Math.cos(this.t * 1.3 + p.wob) * 3.2 * dt; }
      else if (p.kind === 'ember') { p.vx += Math.sin(this.t * 3 + p.wob) * 2.5 * dt; p.vy += 0.4 * dt; }
      else if (p.kind === 'rain') { p.vx += (W.wind * 6 - p.vz * 0 + Math.sin(Sk.windAng) * 5) * dt; p.vz += Math.cos(Sk.windAng) * 5 * dt; }
      p.x += p.vx * dt; p.y += p.vy * dt; p.z += p.vz * dt;
      // 离相机太远 / 落到地面以下 → 回收
      const dx = p.x - eye[0], dy = p.y - eye[1], dz = p.z - eye[2]; const d2 = dx * dx + dy * dy + dz * dz;
      if (d2 > 78 * 78) continue;
      if (p.kind !== 'ember' && p.y < eye[1] - 30) continue;
      // 雨落地水花
      if (p.kind === 'rain' && p.y < eye[1] - 9 + (p.wob || 0)) { p.life = 0; continue; }
      L[n++] = p;
    }
    L.length = n;
    this.splashes(dt);
    // 闪电折线：平滑跟随 Wx.bolt（新闪电时重新采样折线）
    if (Wx.bolt && Wx.bolt !== this.boltRef) { this.boltRef = Wx.bolt; this.bolt = this.buildBolt(Wx.bolt); }
    if (!Wx.bolt) this.boltRef = null;
  },
  buildBolt(b) {
    const seg = [];
    const push = (pts, w0, w1) => { for (let i = 0; i < pts.length - 1; i++) { const a = pts[i], c = pts[i + 1]; const wA = lerp(w0, w1, i / (pts.length - 1)), wB = lerp(w0, w1, (i + 1) / (pts.length - 1)); const mx = (a[0] + c[0]) / 2 + rr(-1.6, 1.6), my = (a[1] + c[1]) / 2 + rr(-1.2, 1.2), mz = (a[2] + c[2]) / 2 + rr(-1.6, 1.6); seg.push([a[0], a[1], a[2], mx, my, mz, wA]); seg.push([mx, my, mz, c[0], c[1], c[2], wB]); } };
    push(b.pts, 1.9, 0.75);
    for (const br of b.branches) push(br, 0.62, 0.16);
    return seg;
  },
  /* 闪电绘制：世界空间折线，用带状公告板 */
  drawBolt(vp, eye) {
    const I = Wx.lightning; if (!this.bolt || I < 0.02 || Game.mode === 'cave') return;
    const list = [], seg = this.bolt;
    for (const s of seg) {
      const ax = s[0], ay = s[1], az = s[2], bx = s[3], by = s[4], bz = s[5], w = s[6] * (1.2 + I * 1.1);
      const mx = (ax + bx) / 2, my = (ay + by) / 2, mz = (az + bz) / 2;
      // 面向相机的侧向量
      const vx = eye[0] - mx, vy = eye[1] - my, vz = eye[2] - mz;
      const tx = bx - ax, ty = by - ay, tz = bz - az;
      let sx = ty * vz - tz * vy, sy = tz * vx - tx * vz, sz = tx * vy - ty * vx; const sl = Math.hypot(sx, sy, sz) || 1; sx *= w / sl; sy *= w / sl; sz *= w / sl;
      const k = 5.5 + I * 9.0;
      list.push({ x: mx, y: my, z: mz, ax: (bx - ax) / 2, ay: (by - ay) / 2, az: (bz - az) / 2, bx: sx, by: sy, bz: sz, r: 0.72 * k, g: 0.82 * k, b: 1.0 * k, a: Math.min(1, I * 1.5), shape: 0 });
      // 外层紫色辉光
      list.push({ x: mx, y: my, z: mz, ax: (bx - ax) / 2, ay: (by - ay) / 2, az: (bz - az) / 2, bx: sx * 4.5, by: sy * 4.5, bz: sz * 4.5, r: 0.32 * k, g: 0.42 * k, b: 0.95 * k, a: Math.min(0.42, I * 0.6), shape: 0 });
    }
    GLR.drawWeather(vp, eye, list);
  },
  /* 天气粒子（雨/雪/沙/余烬）——在粒子通道之后、后期之前调用 */
  draw(vp, eye) {
    if (!this.drops.length) return;
    const list = [], cap = 9000; let cnt = 0;
    // 视空间深度用于近处淡出
    const m2 = vp[2], m6 = vp[6], m10 = vp[10], m14 = vp[14];
    for (const p of this.drops) {
      if (cnt >= cap) break;
      const dx = p.x - eye[0], dy = p.y - eye[1], dz = p.z - eye[2]; const d = Math.hypot(dx, dy, dz);
      if (d < 0.9 || d > 70) continue;
      let ax, ay, az, bx, by, bz, a = p.a;
      if (p.kind === 'rain') {
        // 雨丝：沿速度方向的细长公告板，面向相机
        const vl = Math.hypot(p.vx, p.vy, p.vz) || 1; const ux = p.vx / vl, uy = p.vy / vl, uz = p.vz / vl;
        const hl = p.len * 0.5;
        let sx = uy * dz - uz * dy, sy = uz * dx - ux * dz, sz = ux * dy - uy * dx; const sl = Math.hypot(sx, sy, sz) || 1; sx *= p.w / sl; sy *= p.w / sl; sz *= p.w / sl;
        ax = ux * hl; ay = uy * hl; az = uz * hl; bx = sx; by = sy; bz = sz;
        a *= clamp((d - 0.9) / 2.5, 0, 1) * clamp((70 - d) / 20, 0, 1);
      } else if (p.kind === 'dust') {
        // 尘团 / 沙粒：面向相机的柔和圆片（不用长条，避免出现“波纹”）
        const s = p.w; ax = -dz / d * s; ay = 0.15 * s; az = dx / d * s; bx = (-dy * dx / d) * s * 0.5; by = s; bz = (-dy * dz / d) * s * 0.5;
        a *= clamp((d - 1.4) / 3.2, 0, 1) * clamp((70 - d) / 22, 0, 1);
      } else {
        // 雪 / 余烬：球状公告板
        const s = p.w * (p.kind === 'ember' ? (0.6 + 0.4 * Math.sin(this.t * 8 + p.wob)) : 1);
        ax = vp[0] * s; ay = vp[4] * s; az = vp[8] * s; bx = vp[1] * s; by = vp[5] * s; bz = vp[9] * s;
        a *= clamp((d - 1.0) / 1.8, 0, 1);
      }
      list.push({ x: p.x, y: p.y, z: p.z, ax, ay, az, bx, by, bz, r: p.r, g: p.g, b: p.b, a, shape: p.shape });
      cnt++;
    }
    this.shown = list.length;
    if (list.length) GLR.drawWeather(vp, eye, list);
  },
  /* 地面水花粒子（下雨时调用，由 Part 绘制） */
  splashes(dt) {
    const W = Wx.cur; if (Game.mode === 'cave' || Game.mode === 'title' || Game.mode === 'ending' || W.rain < 0.05) return;
    const n = Math.round(W.rain * 90 * dt * 2.5);
    for (let i = 0; i < n; i++) {
      const a = rnd() * TAU, r = rr(2, 24); const eye = this.camInfo().eye;
      const x = eye[0] + Math.cos(a) * r, z = eye[2] + Math.sin(a) * r;
      let gy; try { gy = (typeof Combat !== 'undefined' && Combat.gy) ? Combat.gy(x, z) : World.heightAt(x, z); } catch (e) { gy = 0; }
      Part.spawn(x, gy + 0.12, z, rr(-1.2, 1.2), rr(1.6, 3.4), rr(-1.2, 1.2), rr(0.14, 0.3), rr(0.06, 0.13), [0.62, 0.7, 0.82], { grav: 12, drag: 0.5, a0: 0.55 });
    }
  },
};
