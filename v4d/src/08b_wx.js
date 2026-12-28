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
      this.drops.push({ kind: 'rain', x, y, z, vx: ci.fx * 6 - 2.5, vy: -sp, vz: ci.fz * 6 - 2.5, life: rr(0.7, 1.4), max: 1.4, r: col[0], g: col[1], b: col[2], a: a * rr(0.55, 1), w: rr(0.035, 0.07), len: rr(1.7, 3.0), shape: 2, ground: 0 });
    }
  },
  spawnSnow(c, n, col, a, storm) {
    const eye = this.camInfo().eye, ci = this.camInfo();
    for (let i = 0; i < n && this.drops.length < 8000; i++) {
      const d = rr(1.5, 52), lat = rr(-34, 34), up = rr(-5, 26);
      const x = eye[0] + ci.fx * d + ci.rx * lat, y = eye[1] + up, z = eye[2] + ci.fz * d + ci.rz * lat;
      const fall = rr(2.6, 5.2) * (storm ? 1.6 : 1);
      this.drops.push({ kind: 'snow', x, y, z, vx: (storm ? 14 : 2.6) + rr(-1.5, 1.5), vy: -fall, vz: (storm ? 12 : 2.6) + rr(-1.5, 1.5), life: rr(1.4, 2.6), max: 2.6, r: col[0], g: col[1], b: col[2], a: a * rr(0.55, 1), w: rr(0.028, 0.085) * (storm ? 0.85 : 1), shape: 1, wob: rnd() * 9, ground: 0 });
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
      this.drops.push({ kind: 'ember', x, y, z, vx: rr(-1.5, 1.5) + 1.2, vy: rr(1.5, 4.5), vz: rr(-1.5, 1.5) + 1.2, life: rr(1.4, 3.0), max: 3.0, r: 2.2, g: rr(0.85, 1.3), b: 0.3, a: a * rr(0.5, 1), w: rr(0.04, 0.1), shape: 0, wob: rnd() * 9, ground: 0 });
    }
  },
  /* 贴近镜头的雨滴（屏幕空间水花用）：在相机前方很近的锥体里快速下落 */
  spawnRainSplashes(c, n) {
    const eye = c.eye;
    for (let i = 0; i < n && this.drops.length < 5400; i++) {
      const d = rr(1.6, 5.5), lat = rr(-1, 1) * d * 0.95, up = rr(0.2, 2.4);
      const x = eye[0] + c.fx * d + c.rx * lat, y = eye[1] + up + 1.2, z = eye[2] + c.fz * d + c.rz * lat;
      this.drops.push({ kind: 'splash', x, y, z, vx: 0, vy: -rr(11, 15), vz: 0, life: 1.4, max: 1.4, r: 0.8, g: 0.88, b: 1.0, a: 0, w: rr(0.03, 0.06), shape: 0, ground: 0, near: 1 });
    }
  },
  update(dt) {
    this.t += dt; const W = Wx.cur, c = this.camInfo();
    if (Game.mode === 'cave' || Game.mode === 'ending') { if (this.drops.length) this.drops.length = 0; this.bolt = null; return; }
    const on = Game.mode !== 'cave' && Game.mode !== 'ending' && W && (W.rain > 0.02 || W.dust > 0.02 || W.snow > 0.02 || W.ember > 0.02);
    if (on) {
      const wq = (typeof Gfx !== 'undefined' && Gfx.cfg) ? Math.max(0.3, Gfx.cfg.wx) : 1;
      if (W.rain > 0.03) { this.spawnRain(c, Math.min(120, Math.round(W.rain * 170 * dt * wq)), GLR.wxRainCol, 0.5 + 0.3 * W.rain); if (W.rain > 0.3) this.spawnRainSplashes(c, Math.min(60, Math.round(W.rain * 90 * dt * wq))); }
      if (W.dust > 0.75 && wq > 0.5) this.spawnDevil(W.dust);
      if (W.snow > 0.03) this.spawnSnow(c, Math.min(90, Math.round(W.snow * 120 * dt)), GLR.wxSnowCol, 0.8, W.snow > 0.62);
      if (W.dust > 0.03) this.spawnDust(c, Math.min(70, Math.round(W.dust * 85 * dt)), GLR.wxDustCol, 0.6 + 0.3 * W.dust);
      if (W.ember > 0.03) this.spawnEmber(c, Math.min(34, Math.round(W.ember * 40 * dt)), [1, 0.6, 0.25], 0.9);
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
      if (p.kind === 'splash') { const gy = World.heightAt(p.x, p.z); if (p.y <= gy + 0.25) { if (W.rain > 0.05) GLR.tickSplash(p.x, gy + 0.03, p.z, this.t); continue; } }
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
  /* 闪电绘制：世界空间折线，能量束带状公告板（内芯 + 外晕），落点附加地面爆闪 */
  drawBolt(vp, eye) {
    const I = Wx.lightning; if (!this.bolt || I < 0.02 || Game.mode === 'cave') return;
    const list = [], seg = this.bolt, t = this.t;
    // 抖动：逐帧微扰让闪电有"电流窜动"感
    const flick = 0.86 + 0.14 * Math.sin(t * 97.0) + 0.08 * Math.sin(t * 41.0);
    for (const s of seg) {
      const ax = s[0], ay = s[1], az = s[2], bx = s[3], by = s[4], bz = s[5], w0 = s[6];
      const w = w0 * (0.85 + I * 0.55);
      const mx = (ax + bx) / 2, my = (ay + by) / 2, mz = (az + bz) / 2;
      // 面向相机的侧向量
      const vx = eye[0] - mx, vy = eye[1] - my, vz = eye[2] - mz;
      const tx = bx - ax, ty = by - ay, tz = bz - az;
      let sx = ty * vz - tz * vy, sy = tz * vx - tx * vz, sz = tx * vy - ty * vx; const sl = Math.hypot(sx, sy, sz) || 1;
      const ux = sx / sl, uy = sy / sl, uz = sz / sl;
      const k = (1.5 + I * 2.4) * flick;
      const hx = (bx - ax) / 2, hy = (by - ay) / 2, hz = (bz - az) / 2;
      // 内芯：蓝白高能束
      list.push({ x: mx, y: my, z: mz, ax: hx * 1.08, ay: hy * 1.08, az: hz * 1.08, bx: ux * w * 1.15, by: uy * w * 1.15, bz: uz * w * 1.15, r: 1.05 * k, g: 1.18 * k, b: 1.45 * k, a: Math.min(1.25, I * 1.7), shape: 3 });
      // 外层紫色辉光（更宽更淡）
      list.push({ x: mx, y: my, z: mz, ax: hx * 1.02, ay: hy * 1.02, az: hz * 1.02, bx: ux * w * 3.2, by: uy * w * 3.2, bz: uz * w * 3.2, r: 0.30 * k, g: 0.42 * k, b: 1.15 * k, a: Math.min(0.28, I * 0.42), shape: 3 });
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
      if (d < 0.9 || d > 70 || p.kind === 'splash') continue;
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
  /* 沙暴中的尘卷风：远处地面升起的旋转尘柱（烟团 + 颗粒） */
  spawnDevil(strength) {
    const eye = this.camInfo().eye;
    if (!this._devils) this._devils = [];
    if (this._devils.length < 3 && rnd() < 0.12) {
      const a = rnd() * TAU, r = rr(22, 46); const x = eye[0] + Math.cos(a) * r, z = eye[2] + Math.sin(a) * r;
      let gy = 0; try { gy = World.heightAt(x, z); } catch (e) { }
      this._devils.push({ x, z, gy, t: 0, life: rr(5, 9), h: rr(10, 17), r: rr(1.6, 2.8), ang: rnd() * TAU, vx: rr(-2.5, 2.5), vz: rr(-2.5, 2.5) });
    }
    for (const d of this._devils) {
      d.t += 1 / 60; d.ang += 0.09; d.x += d.vx * 0.016; d.z += d.vz * 0.016;
      const k = Math.sin(clamp(d.t / d.life, 0, 1) * Math.PI);
      if (rnd() < 0.55 * strength) {
        const hh = rnd(), a = d.ang + hh * 5.0, rr0 = d.r * (0.35 + hh * 1.3) * (0.6 + 0.4 * k);
        const col = GLR.wxDustCol;
        Part.spawn(d.x + Math.cos(a) * rr0, d.gy + hh * d.h * k + 0.3, d.z + Math.sin(a) * rr0, -Math.sin(a) * 3.5 + d.vx, 1.4 + hh * 2.2, Math.cos(a) * 3.5 + d.vz, rr(0.9, 1.8), rr(0.6, 1.3) * (0.5 + hh * 0.7) * k, [col[0] * 0.82, col[1] * 0.76, col[2] * 0.68], { kind: 1, grav: -0.4, drag: 0.5, grow: 1.1, a0: 0.16 + 0.14 * hh, fadeIn: 0.2, spin: rr(-1.5, 1.5), turb: 0.5, seed: rnd() * 9.7, glow: 0 });
      }
    }
    if (this._devils.length) { for (let i = this._devils.length - 1; i >= 0; i--) if (this._devils[i].t > this._devils[i].life) this._devils.splice(i, 1); }
  },
  /* 地面水花粒子（下雨时调用，由 Part 绘制）：贴地水环 + 溅起的小水滴 */
  splashes(dt) {
    const W = Wx.cur; if (Game.mode === 'cave' || Game.mode === 'title' || Game.mode === 'ending' || W.rain < 0.05) return;
    const n = Math.round(W.rain * 110 * dt * 2.2);
    const eye = this.camInfo().eye;
    for (let i = 0; i < n; i++) {
      const a = rnd() * TAU, r = rr(2.5, 24); const x = eye[0] + Math.cos(a) * r, z = eye[2] + Math.sin(a) * r;
      let gy; try { gy = (typeof Combat !== 'undefined' && Combat.gy) ? Combat.gy(x, z) : World.heightAt(x, z); } catch (e) { gy = 0; }
      if (rnd() < 0.55) {
        // 贴地扩散的水环（很小的涟漪）
        Part.spawn(x, gy + 0.05, z, 0, 0, 0, rr(0.28, 0.5), rr(0.06, 0.14), [0.62, 0.72, 0.86], { kind: 2, grav: 0, drag: 0, grow: rr(0.7, 1.5), a0: 0.32 + 0.2 * W.rain, glow: 0, fadeIn: 0, seed: rnd() * 9.7 });
      } else {
        Part.spawn(x, gy + 0.1, z, rr(-0.9, 0.9), rr(1.4, 3.0), rr(-0.9, 0.9), rr(0.16, 0.34), rr(0.04, 0.09), [0.66, 0.74, 0.86], { kind: 0, grav: 12, drag: 0.5, a0: 0.6, glow: 0 });
      }
    }
  },
};
