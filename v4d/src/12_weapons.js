/* =====================================================================
 *  12 HUD / 武器系统 / 交互 / 可破坏物 / 遭遇战
 * ===================================================================== */
/* 炮口方向辅助（用于侧向激波） */
function ty2(m) { return Math.atan2(m.dx, m.dz); }
const Weapons = {
  gunCd: 0, mgCd: 0, seCd: 0, mgBurst: 0, heat: 0, lastFire: -9,
  /* 主炮 */
  fireGun() {
    const t = G.tank, g = GUN[t.gun], lv = lvOf('gun', t.gun), lm = wlvMul(lv);
    if (t.brk) { Snd.sfx('no'); UI.toastMsg('主炮破损！', '去「装备」界面强化修复，或去修理店', '#ff7060', 1.6); return false; }
    if (t.ammo <= 0) { Snd.sfx('no'); UI.toastMsg('主炮弹药耗尽！', '用副炮或回城补给', '#ff7060', 1.6); return false; }
    t.ammo--; this.gunCd = g.cd; Tank.recoil = 1; Tank.shake(g.kind === 'salvo' ? 0.45 : 0.32 + (g.big || 0.8) * 0.12);
    const m = Tank.muzzle();
    // 方向：由炮塔决定；若前方 40m 内存在敌人且鼠标指向其附近，则自动吸附
    let aim = this.lockTarget, dx, dy, dz;
    if (aim) { const tx = aim.x - m.x, ty = aim.y + (aim.height || 0) + (aim.d.static ? (aim.d.height || 6) * 0.45 : 1.1 * aim.scale) - m.y, tz = aim.z - m.z; const l = Math.hypot(tx, ty, tz) || 1; dx = tx / l; dy = ty / l; dz = tz / l; }
    else { dx = m.dx; dy = m.dy; dz = m.dz; }
    const dist = aim ? Math.hypot(aim.x - m.x, aim.z - m.z) : Math.max(8, Tank.aimDist);
    const dmg = g.a * lm;
    if (g.kind === 'salvo') {
      // 多管火箭炮：一次齐射 n 发，扇形散布，带轻微追踪
      for (let i = 0; i < g.cnt; i++) {
        const a = (i - (g.cnt - 1) / 2) * g.spread, ca = Math.cos(a), sa = Math.sin(a);
        const sx2 = dx * ca + dz * sa, sz2 = dz * ca - dx * sa, sy2 = dy + 0.10 + i * 0.015;
        const sl = Math.hypot(sx2, sy2, sz2) || 1;
        Combat.fireShell(m.x + dx * 0.6, m.y + 0.4 + dy * 0.6, m.z + dz * 0.6, sx2 / sl * 0.9 + 0, (sy2 / sl + 0.5) / 1.09 * 0.95, sz2 / sl, g.spd, dmg, { weapon: 'gun', big: g.big, splash: g.splash, col: g.col, size: g.bsize || 0.22, grav: 3.2, homing: 0.9, target: aim || null, pierce: 0, trail: 0.05 });
        FxB.plume(m.x, m.y, m.z, m.dx + Math.sin(a) * 0.35, m.dy + 0.15, m.dz, rr(1.8, 3.2), 0.34, rr(0.09, 0.14), [2.8, 1.2, 0.38], 14 + rr(0, 8));
        for (let k = 0; k < 3; k++) FxB.puff(m.x + Math.sin(a) * 0.4, m.y, m.z, -m.dx * rr(1.5, 4) + Math.sin(a) * rr(1.5, 3) + rr(-1, 1), rr(0.4, 1.6), -m.dz * rr(1.5, 4) + rr(-1, 1), rr(0.7, 1.3), rr(0.32, 0.6), [0.62, 0.58, 0.54], { a0: 0.44, grav: -0.2, drag: 1.8, grow: 1.1 });
      }
      Part.spawn(m.x + m.dx * 0.5, m.y + m.dy * 0.5, m.z + m.dz * 0.5, 0, 0.5, 0, 0.16, 1.9, [3.2, 1.9, 0.8], { kind: 4, grav: 0, drag: 0, glow: 1, a0: 0.9 });
      FxB.sparks(m.x, m.y, m.z, 10, 12, [2.6, 1.6, 0.7], 0.07, 0.4, { dx: m.dx * 0.8, dy: m.dy * 0.8 + 0.3, dz: m.dz * 0.8, spread: 0.7, grav: 8, streak: 0.04 });
      Snd.sfx('rocket'); lightFlash(0.7, [1, 0.62, 0.3]); return true;
    }
    const spd = g.kind === 'rail' ? 320 : 95;
    if (g.kind === 'rail') {
      // 电磁轨道炮：无重力超高速贯穿弹
      Combat.fireShell(m.x + dx * 0.8, m.y + dy * 0.8, m.z + dz * 0.8, dx, dy, dz, spd, dmg, { weapon: 'gun', big: g.big || 0.8, splash: g.splash || 2.4, col: g.col, size: 0.2, grav: 0, pierce: 99, trail: 0.075, life: 1.4 });
      for (let i = 0; i < 14; i++) Part.spawn(m.x, m.y, m.z, m.dx * rr(8, 26) + rr(-2, 2), m.dy * rr(8, 26) + rr(-2, 2), m.dz * rr(8, 26) + rr(-2, 2), 0.22, rr(0.08, 0.16), [0.5, 0.82, 1.0], { kind: 3, grav: 0, glow: 1, streak: 0.05 });
      // 电磁炮：白蓝核心闪光 + 沿炮管方向的电弧 + 锥形等离子尾流
      Part.spawn(m.x + m.dx * 0.4, m.y + m.dy * 0.4, m.z + m.dz * 0.4, m.dx * 8, m.dy * 8, m.dz * 8, 0.2, 2.4, [1.4, 2.2, 3.6], { kind: 4, grav: 0, drag: 2.5, glow: 1, a0: 1.0 });
      FxB.plume(m.x, m.y, m.z, m.dx, m.dy, m.dz, rr(4.5, 7.5), 0.42, rr(0.1, 0.16), [1.3, 2.1, 3.4], 40);
      FxB.plume(m.x, m.y, m.z, m.dx, m.dy, m.dz, rr(2.2, 3.6), 0.3, 0.08, [2.6, 3.0, 3.8], 28);
      for (let i = 0; i < 6; i++) { const d = FxB.dir(); FxB.arc(m.x, m.y, m.z, d[0] + m.dx * 0.8, d[1] + m.dy * 0.8, d[2] + m.dz * 0.8, rr(1.8, 3.6), rr(0.14, 0.24), rr(0.08, 0.14), [1.5, 2.3, 3.6]); }
      for (let i = 0; i < 6; i++) FxB.puff(m.x - m.dx * rr(0.5, 2), m.y - m.dy, m.z - m.dz * rr(0.5, 2), -m.dx * rr(1, 3) + rr(-1.5, 1.5), rr(0.3, 1.4), -m.dz * rr(1, 3) + rr(-1.5, 1.5), rr(0.6, 1.1), rr(0.3, 0.55), [0.55, 0.62, 0.72], { a0: 0.4, grav: -0.2, drag: 2.0, grow: 1.0 });
      Snd.sfx('charge2'); Snd.sfx('cannon'); lightFlash(1.1, [0.45, 0.75, 1.0]); return true;
    }
    // 抛物线补偿：按飞行时间抬一点
    const tt = dist / spd; dy += 0.5 * 9.8 * tt / spd * 0.55;
    const l2 = Math.hypot(dx, dy, dz) || 1;
    Combat.fireShell(m.x + dx * 0.6, m.y + dy * 0.6, m.z + dz * 0.6, dx / l2, dy / l2, dz / l2, spd, dmg, { weapon: 'gun', big: g.big || 0.8, splash: g.splash || 3.2, col: g.col || [1, 0.82, 0.45], size: 0.3 + (g.big || 0.8) * 0.08, weaponKind: g.kind });
    // 炮口焰：白热小核 + 顺炮管方向的三叉长焰舌（像炮口制退器喷出的形状）+ 侧向短焰 + 淡烟 + 火星
    const bw = (g.big || 0.8);
    // 白热核：小、极亮、一闪即逝（不再是一大团黄光）
    Part.spawn(m.x + m.dx * 0.45, m.y + m.dy * 0.45, m.z + m.dz * 0.45, m.dx * 6, m.dy * 6, m.dz * 6, 0.08 + 0.03 * bw, 0.5 + bw * 0.32, [2.8, 2.4, 1.7], { kind: 4, grav: 0, drag: 2.2, glow: 1, a0: 0.95 });
    Part.spawn(m.x + m.dx * 0.7, m.y + m.dy * 0.7, m.z + m.dz * 0.7, m.dx * 10, m.dy * 10, m.dz * 10, 0.11 + 0.03 * bw, 0.58 + bw * 0.34, [2.0, 1.25, 0.62], { kind: 4, grav: 0, drag: 2.6, glow: 1, a0: 0.7 });
    // 主焰舌：细长、前端分叉成两股，越往外越冷（橙 → 灰白收束）
    FxB.plume(m.x, m.y, m.z, m.dx, m.dy, m.dz, rr(2.4, 3.6) * (0.7 + bw * 0.4), 0.2 + bw * 0.07, rr(0.07, 0.1), [2.0, 1.15, 0.5], 36);
    for (let i = 0; i < 2; i++) {
      const k = i ? 1 : -1, off = 0.05 + 0.02 * bw;
      FxB.plume(m.x + m.dx * 0.5, m.y + m.dy * 0.5, m.z + m.dz * 0.5, m.dx + Math.cos(ty2(m)) * k * off, m.dy + 0.02 * k, m.dz - Math.sin(ty2(m)) * k * off, rr(1.4, 2.2) * (0.7 + bw * 0.4), 0.14 + bw * 0.04, 0.065, [2.2, 1.45, 0.7], 26);
    }
    // 侧向制退焰：从炮口向两侧短促喷出两道细焰
    for (let i = 0; i < 2; i++) { const side = i ? 1 : -1; FxB.plume(m.x + m.dx * 0.3, m.y, m.z + m.dz * 0.3, m.dx * 0.25 + Math.cos(ty2(m)) * side * 0.95, 0.1, m.dz * 0.25 - Math.sin(ty2(m)) * side * 0.95, rr(1.0, 1.7), 0.12, 0.07, [1.8, 0.95, 0.42], 20); }
    // 炮口烟：比之前少而淡，近处一丝暖灰、远处冷灰
    const nb = Math.round(7 + bw * 4);
    for (let i = 0; i < nb; i++) {
      const sp = rr(2, 8) * (0.6 + bw * 0.5), a = rnd() * TAU, lat = rr(0.1, 0.8) * sp, hk = Math.max(0, 1 - i / (nb * 0.42));
      const c = [0.36 + 0.16 * hk, 0.35 + 0.08 * hk, 0.34 + 0.02 * hk];
      FxB.puff(m.x + m.dx * rr(0.3, 1.3), m.y + rr(-0.1, 0.15), m.z + m.dz * rr(0.3, 1.3), m.dx * sp + Math.cos(a) * lat, m.dy * sp + rr(0.1, 1.4), m.dz * sp + Math.sin(a) * lat, rr(0.5, 1.1), rr(0.22, 0.42) * (0.7 + bw * 0.3), c, { a0: 0.34, grav: -0.3, drag: 2.1, grow: 1.1 });
    }
    FxB.sparks(m.x, m.y, m.z, Math.round(8 + bw * 6), 15 + bw * 8, [2.9, 2.2, 1.2], 0.075, 0.5, { dx: m.dx * 0.85, dy: m.dy * 0.85 + 0.2, dz: m.dz * 0.85, spread: 0.55, grav: 9, drag: 0.9, streak: 0.05 });
    Snd.sfx(g.big >= 1.0 ? 'bigshot' : 'shot'); lightFlash(0.32 + bw * 0.1, [1, 0.78, 0.5]);
    return true;
  },
  /* 副炮：按住连射（炮塔左右两侧机枪交替开火；曳光弹道 + 枪口焰 + 抛壳 + 命中火花） */
  fireMG(dt) {
    const t = G.tank, g = MG[t.mg], lm = wlvMul(lvOf('mg', t.mg));
    if (this.mgCd > 0) return;
    this.mgCd = g.cd;
    const isP = !!TANK_MG_PLASMA[t.mg], isH = !!g.pierce || g.a >= 36;   // 大口径 / 穿甲副炮
    const side = (this.mgSide = -(this.mgSide || 1));
    const mm = Tank.mgMuzzle(side);
    if (this.mgKick === undefined) this.mgKick = [0, 0];
    this.mgKick[side > 0 ? 0 : 1] = 1;
    // 瞄准点：锁定目标 > 准星平面交点（不打提前量也一样能扫中）
    let tx, ty, tz, aimE = null;
    if (this.lockTarget) { aimE = this.lockTarget; tx = aimE.x; ty = aimE.y + (aimE.height || 0) + 1.15 * aimE.scale; tz = aimE.z; }
    else { tx = Tank.aim[0]; ty = Tank.aim[1]; tz = Tank.aim[2]; }
    // 枪口 → 目标的方向（枪身射向），再加散布
    const spreadA = isH ? rr(-0.028, 0.028) : rr(-0.038, 0.038);
    const dx0 = tx - mm.x, dy0 = ty - mm.y, dz0 = tz - mm.z; const l0 = Math.hypot(dx0, dy0, dz0) || 1;
    // 绕 y 轴偏转 spreadA
    const ca = Math.cos(spreadA), sa = Math.sin(spreadA);
    const dx = dx0 / l0 * ca + dz0 / l0 * sa, dz = dz0 / l0 * ca - dx0 / l0 * sa, dy = dy0 / l0 + rr(-0.012, 0.012); const l = Math.hypot(dx, dy, dz) || 1;
    const spd = isP ? 210 : (isH ? 190 : 175);
    // 弹道颜色：等离子蓝白 / 大口径橙红曳光 / 普通副炮金橙曳光
    const trCol = isP ? [0.42 * 2.2, 0.78 * 2.2, 1.0 * 2.3] : isH ? [2.6, 1.0, 0.44] : [2.5, 1.55, 0.62];
    const vx = dx / l * spd, vy = dy / l * spd, vz = dz / l * spd;
    const aimT = () => {
      if (aimE && !aimE.dead) return [aimE.x, aimE.y + (aimE.height || 0) + 1.15 * aimE.scale, aimE.z];
      return [Tank.aim[0], Tank.aim[1], Tank.aim[2]];
    };
    Combat.fireBullet(mm.x, mm.y, mm.z, dx / l, dy / l, dz / l, spd, g.a * lm, { weapon: 'mg', col: g.col || [1, 0.85, 0.4], size: isP ? 0.19 : (isH ? 0.16 : 0.115), life: 1.35, pierce: g.pierce || 0, mg: true, plasma: isP, heavy: isH, trCol, tracer: isP ? [0.6, 1.3, 2.6] : isH ? [2.9, 1.1, 0.45] : [3.0, 1.75, 0.62], aimT, aimSpd: isP ? 11 : 8 });
    // —— 枪口焰：三叉星形焰（不是一个大黄球）：白热小核 + 顺枪管方向的细长亮舌 + 两条斜向短焰 + 少量火星 ——
    const mc = isP ? [0.62, 0.86, 1.0] : (g.col || [1, 0.82, 0.42]);
    const fx = dx / l, fy = dy / l, fz = dz / l;
    // 星形核心：很小很亮
    const kc = isP ? [1.3, 1.9, 2.7] : [2.3, 1.7, 0.85];
    Part.spawn(mm.x + fx * 0.16, mm.y + fy * 0.16, mm.z + fz * 0.16, fx * 3, fy * 3, fz * 3, 0.05, isP ? 0.3 : (isH ? 0.34 : 0.22), kc, { kind: 4, grav: 0, drag: 2.5, glow: 1, a0: 0.95 });
    // 顺枪管的前向焰舌
    FxB.plume(mm.x, mm.y, mm.z, fx, fy, fz, isP ? rr(1.2, 1.7) : (isH ? rr(1.0, 1.4) : rr(0.6, 0.9)), isP ? 0.1 : (isH ? 0.1 : 0.065), 0.045, isP ? [0.7, 1.3, 2.3] : (isH ? [1.75, 1.1, 0.55] : [1.55, 1.15, 0.7]), 26 + (isH ? 8 : 0));
    // 两条斜向分叉（让枪口焰看起来像“星”而不是“球”）
    const yaw0 = Math.atan2(fx, fz), rollA = (FRAME % 2 ? 1 : -1) * (0.55 + rr(-0.15, 0.15));
    for (let k = -1; k <= 1; k += 2) {
      const sx = Math.cos(yaw0) * k * 0.85, sz = -Math.sin(yaw0) * k * 0.85, sy = rollA * k * 0.55;
      FxB.plume(mm.x, mm.y, mm.z, fx * 0.55 + sx, fy * 0.55 + sy, fz * 0.55 + sz, rr(0.26, 0.42) * (isH ? 1.25 : 1), isH ? 0.07 : 0.05, 0.035, isP ? [0.6, 1.2, 2.2] : (isH ? [1.6, 1.0, 0.52] : [1.35, 1.05, 0.66]), 16);
    }
    // 枪口火星：每发少量，向前喷
    FxB.sparks(mm.x, mm.y, mm.z, isH ? 4 : 2, isH ? 15 : 11, isP ? [1.2, 1.8, 2.8] : mc.map(v => v * 1.9), isH ? 0.055 : 0.042, 0.22, { dx: fx * 0.9, dy: fy * 0.9 + 0.12, dz: fz * 0.9, spread: 0.42, grav: 7, drag: 1.3, streak: 0.04 });
    // 枪口轻烟：大口径才明显，细而短
    if (isH && FRAME % 2 === 0) FxB.puff(mm.x + fx * 0.2, mm.y + fy * 0.2, mm.z + fz * 0.2, fx * rr(1.5, 3.5) + rr(-0.4, 0.4), rr(0.2, 0.9), fz * rr(1.5, 3.5) + rr(-0.4, 0.4), rr(0.35, 0.65), rr(0.12, 0.22), [0.78, 0.74, 0.68], { a0: 0.26, grav: -0.3, drag: 2.0, grow: 1.2 });
    // 抛壳：从枪机侧面弹出，落地弹跳
    this.mgShellT = (this.mgShellT || 0) - 1;
    if (!isP && this.mgShellT <= 0) {
      this.mgShellT = isH ? 1 : 2;
      const tyaw = Tank.yaw + Tank.turretYaw, rxk = Math.cos(tyaw), rzk = -Math.sin(tyaw);
      const ejx = rxk * side, ejz = rzk * side;
      const p = Tank.pos;
      Part.spawn(mm.px - fx * 0.15, mm.py + 0.06, mm.pz - fz * 0.15, ejx * rr(1.6, 2.8) - fx * rr(0.2, 0.9), rr(1.6, 2.6), ejz * rr(1.6, 2.8) - fz * rr(0.2, 0.9), rr(0.9, 1.3), isH ? 0.085 : 0.06, [0.92, 0.72, 0.34], { kind: 6, grav: 16, drag: 0.3, glow: 0, a0: 1, spin: rr(-14, 14), bounce: true, ground: World.heightAt(p[0], p[2]) + 0.06, fadeIn: 0, rot: rnd() * TAU });
    }
    Snd.sfx(isP ? 'charge' : isH ? 'mg_heavy' : 'mg'); Tank.recoil = Math.max(Tank.recoil, isP ? 0.4 : isH ? 0.32 : 0.2); if (isH || isP || FRAME % 2 === 0) lightFlash(isH ? 0.1 : 0.06, mc);
    // 后坐力：车身后挫一点点（副炮不需要 Tank.recoil 那么大，否则画面抖得厉害）
  },
  /* S-E：特殊装备齐射 */
  fireSE() {
    const t = G.tank, s = SE[t.se], lm = wlvMul(lvOf('se', t.se));
    if (this.seCd > 0) return false;
    if (t.seAmmo <= 0) { Snd.sfx('no'); UI.toastMsg('S-E 弹药耗尽！', '回城补给', '#ff7060', 1.6); return false; }
    t.seAmmo--; this.seCd = s.cd; Snd.sfx('charge'); Tank.shake(0.4 + (s.big || 1) * 0.12);
    const m = Tank.muzzle();
    const live = Combat.enemies.filter(e => !e.dead);
    const n = s.cnt || 3;
    for (let i = 0; i < n; i++) {
      const tg = live.length ? live[i % live.length] : null;
      const side = n === 1 ? 0 : (i - (n - 1) / 2) * (n > 3 ? 0.22 : 0.35);
      const dx = m.dx + side * 0.35, dy = m.dy + 0.45 + (i % 2) * 0.16, dz = m.dz + side * 0.1; const l = Math.hypot(dx, dy, dz) || 1;
      Combat.fireRocket(m.x, m.y + 0.2, m.z, dx / l, dy / l, dz / l, s.spd || 34, s.a * lm, { target: tg, homing: s.homing, splash: s.splash, big: s.big, col: s.col, size: n === 1 ? 0.5 : 0.34 });
    }
    // 发射烟：向后喷出的浓烟 + 尾焰 + 火星
    const sb = s.big || 1;
    for (let i = 0; i < 4; i++) FxB.plume(m.x, m.y + 0.2, m.z, m.dx * rr(0.6, 1.0), m.dy + rr(0.1, 0.4), m.dz * rr(0.6, 1.0), rr(1.8, 3.4), 0.36, rr(0.1, 0.16), [2.8, 1.25, 0.4], 22);
    for (let i = 0; i < 18; i++) { const s2 = rr(2, 10); FxB.puff(m.x - m.dx * rr(0, 0.8), m.y + 0.1 + rr(-0.2, 0.3), m.z - m.dz * rr(0, 0.8), -m.dx * s2 + rr(-3, 3), rr(-0.6, 2.2), -m.dz * s2 + rr(-3, 3), rr(0.7, 1.5), rr(0.3, 0.62), [0.6, 0.56, 0.52], { a0: 0.5, grav: -0.2, drag: 1.9, grow: 1.15 }); }
    Part.spawn(m.x + m.dx, m.y + 0.2, m.z + m.dz, m.dx * 6, m.dy * 6 + 1, m.dz * 6, 0.16, 2.4, [3.2, 1.8, 0.7], { kind: 4, grav: 0, drag: 2.4, glow: 1, a0: 0.95 });
    FxB.sparks(m.x, m.y + 0.2, m.z, 14, 16, [2.6, 1.6, 0.7], 0.075, 0.45, { dx: m.dx * 0.5, dy: 0.4, dz: m.dz * 0.5, spread: 0.9, grav: 8, streak: 0.045 });
    Snd.sfx('rocket'); Snd.sfx('charge'); lightFlash(0.7 + sb * 0.2, [1, 0.6, 0.3]);
    return true;
  },
  update(dt) {
    this.gunCd = Math.max(0, this.gunCd - dt); this.mgCd = Math.max(0, this.mgCd - dt); this.seCd = Math.max(0, this.seCd - dt);
    const on = Game.mode === 'drive' || Game.mode === 'boss';
    // 锁定目标：准星 7° 以内最近的敌人
    this.lockTarget = null;
    if (on && Combat.enemies.length) {
      let best = 1e9; const m = Tank.muzzle(); const tyaw = Tank.yaw + Tank.turretYaw; const fx = Math.sin(tyaw), fz = Math.cos(tyaw);
      for (const e of Combat.enemies) {
        if (e.dead) continue; const dx = e.x - m.x, dz = e.z - m.z, d = Math.hypot(dx, dz); if (d > 130) continue;
        const dot = (dx * fx + dz * fz) / (d || 1); const ang = Math.acos(clamp(dot, -1, 1));
        const score = ang + d * 0.002; if (ang < 0.22 && score < best) { best = score; this.lockTarget = e; }
      }
    }
    if (!on || UI.busy() || Game.paused) return;
    // 开火
    if (In3.mouse.l || In3.mouse.dl || In3.key('fire') || In3.hitK('fire')) { if (this.gunCd <= 0) { if (this.fireGun() && this.lockTarget) {} else if (this.gunCd <= 0) { this.gunCd = 0.3; } } }
    if (In3.mouse.r || In3.key('mg')) this.fireMG(dt);
    if (In3.hitK('se')) this.fireSE();
    if (In3.hitK('mute')) { Snd.toggle(); }
    if (In3.hitK('crt')) { GLR.scan = GLR.scan ? 1 : 0; }
    if (In3.hitK('photo')) Photo.take();
  },
  /* 重置（复活等） */
  reset() { this.gunCd = this.mgCd = this.seCd = 0; },
};
const TANK_MG_PLASMA = { plasma_m: 1, sharktooth: 1 };
/* 光照闪光 */
function lightFlash(int, col) { Lights.flash = Math.max(Lights.flash, int); if (col) Lights.flashCol = col; }

/* ---------- 可破坏物 ---------- */
World.destroyAt = function (x, z, radius, dmg) {
  // 可破坏的植被 / 路障 / 残骸 / 民居
  if (this.dmgAt) this.dmgAt(x, z, radius, dmg);
  if (this.buildings) for (const b of this.buildings) {
    if (b.ruined) continue;
    // 世界点 → 建筑本地坐标（旋转 ry）后与矩形占地求距离
    const c = Math.cos(b.ry), sn = Math.sin(b.ry), lx = (x - b.x) * c - (z - b.z) * sn, lz = (x - b.x) * sn + (z - b.z) * c;
    const dx = Math.max(0, Math.abs(lx) - b.w * 0.45), dz = Math.max(0, Math.abs(lz) - b.d * 0.45);
    if (Math.hypot(dx, dz) < radius * 0.9 + 1.6) { b.hp -= dmg * 0.5; b.flash = 0.16; if (b.hp <= 0) this.breakBuilding(b, x, z); else { const gy0 = this.heightAt(b.x, b.z); for (let i = 0; i < 6; i++) Part.spawn(x + rr(-0.8, 0.8), gy0 + rr(0.8, b.h - 0.6), z + rr(-0.8, 0.8), rr(-4, 4), rr(1, 5), rr(-4, 4), rr(0.6, 1.3), rr(0.08, 0.2), [b.wallC[0] * 0.9, b.wallC[1] * 0.9, b.wallC[2] * 0.9], { kind: 6, grav: 15, drag: 0.3, a0: 1, spin: rr(-9, 9), bounce: true, ground: gy0 + 0.08, rot: rnd() * TAU }); } } }
  for (const t of (this.things || [])) {
    if (t.dead) continue; const d = Math.hypot(t.x - x, t.z - z);
    if (d < radius + t.r) this.hitThing(t, dmg);
  }
};
World.hitThing = function (t, dmg) {
  if (t.dead) return;
  t.hp -= (dmg === undefined ? 1 : dmg);
  Snd.sfx('hit');
  if (t.hp > 0) return;
  t.dead = true; t.prop.dead = true; const i = this.colliders.indexOf(t.col); if (i >= 0) this.colliders.splice(i, 1);
  const x = t.x, y = this.heightAt(x, t.z) + 0.45, z = t.z;
  if (t.kind === 'barrel') {
    // 油桶殉爆：连锁引燃附近的桶
    boomFx(x, y, z, 1.6, [1, 0.55, 0.25]); Snd.sfx('cannon'); Tank.shake(0.5); lightFlash(1.2, [1, 0.6, 0.3]);
    Combat.explode(x, y, z, 5.5, 110, { big: 1.5, team: 'p' });
    this.chain = this.chain || []; this.chain.push({ x, z, t: 0.12 });
  } else {
    for (let i = 0; i < 14; i++) Part.spawn(x + rr(-0.5, 0.5), y + rr(-0.3, 0.5), z + rr(-0.5, 0.5), rr(-5, 5), rr(2, 8), rr(-5, 5), rr(0.5, 1.1), rr(0.1, 0.22), rpick([[0.45, 0.32, 0.18], [0.6, 0.45, 0.25], [0.3, 0.22, 0.12]]), { grav: 12, drag: 0.6, bounce: true, ground: y - 0.6, streak: 0 });
    for (let i = 0; i < 6; i++) Part.spawn(x, y, z, rr(-1.5, 1.5), rr(1, 2.5), rr(-1.5, 1.5), rr(0.6, 1.1), rr(0.35, 0.6), [0.5, 0.42, 0.32], { grav: -0.2, drag: 1.5, grow: 1.2, a0: 0.4 });
    Snd.sfx('crash');
  }
  // 掉落
  if (rnd() < 0.45) { const g2 = Math.round(rr(20, 70) * (this.town?1:1)); G.gold += g2; Num.spawn(x, y + 1.4, z, '+' + g2 + ' G', '#ffd040', .9); Snd.sfx('cash'); }
  else if (rnd() < 0.3) { G.inv.cap = (G.inv.cap || 0) + 1; Num.spawn(x, y + 1.4, z, '回复胶囊 +1', '#9fe0a0', .8); }
};
World.updateThings = function (dt) {
  // 焚烧桶 / 营地篝火：火焰 + 上升烟柱 + 火星
  if (this.fires && this.fires.length) {
    const cam = GLR.cam.eye;
    for (const f of this.fires) {
      const dx = f.x - cam[0], dz = f.z - cam[2];
      if (dx * dx + dz * dz > 150 * 150) continue;
      if (Game.mode === 'title' || Game.mode === 'ending') continue;
      if (rnd() < dt * 26) Part.spawn(f.x + rr(-0.16, 0.16), f.y + 0.9, f.z + rr(-0.16, 0.16), rr(-0.25, 0.25), rr(1.2, 2.4), rr(-0.25, 0.25), rr(0.35, 0.7), rr(0.14, 0.3), rpick([[1, 0.55, 0.16], [1, 0.72, 0.28], [1, 0.4, 0.1]]), { grav: -1.2, drag: 1.0, glow: 1, grow: -0.6, a0: 0.85 });
      if (rnd() < dt * 7) Part.spawn(f.x + rr(-0.15, 0.15), f.y + 1.25, f.z + rr(-0.15, 0.15), rr(0.2, 0.7), rr(1.3, 2.1), rr(0.2, 0.7), rr(1.6, 2.8), rr(0.3, 0.55), [0.22, 0.2, 0.19], { kind: 1, grav: -0.25, drag: 0.35, grow: 1.25, a0: 0.34, fadeIn: 0.18, spin: rr(-0.8, 0.8), turb: 0.35, seed: rnd() * 9.7, glow: 0 });
      if (rnd() < dt * 6) Part.spawn(f.x + rr(-0.22, 0.22), f.y + 0.95, f.z + rr(-0.22, 0.22), rr(-0.6, 0.6), rr(1.4, 3.0), rr(-0.6, 0.6), rr(0.7, 1.5), rr(0.03, 0.06), [1, 0.55, 0.18], { grav: -0.3, drag: 0.6, glow: 1, kind: 5, a0: 0.9 });
    }
  }
  if (this.chain && this.chain.length) { for (const c of this.chain) c.t -= dt; const fire = this.chain.filter(c => c.t <= 0); this.chain = this.chain.filter(c => c.t > 0); for (const c of fire) { for (const t of this.things) if (!t.dead && t.kind === 'barrel' && Math.hypot(t.x - c.x, t.z - c.z) < 6.5) this.hitThing(t, 99); } }
  // 火焰特效：刚炸掉的油桶位置（用短时粒子代替）
  if (this.burning) { for (const b of this.burning) { b.t -= dt; if (rnd() < dt * 30) { Part.spawn(b.x + rr(-0.5, 0.5), this.heightAt(b.x, b.z) + 0.2, b.z + rr(-0.5, 0.5), rr(-0.5, 0.5), rr(1.5, 3.5), rr(-0.5, 0.5), rr(0.4, 0.9), rr(0.25, 0.5), rpick([[1, 0.55, 0.2], [1, 0.75, 0.3], [0.5, 0.14, 0.08]]), { grav: -1.5, drag: 1.2, glow: 1, grow: 0.6 }); } } this.burning = this.burning.filter(b => b.t > 0); }
};

/* ---------- 互动：附近的门 / NPC / 宝箱 / 路牌 ---------- */
const Interact = {
  cur: null, curList: [],
  scan() {
    // 每帧找可交互对象中最近的一个（玩家面朝方向 ±70° 且 5.5m 内）
    const p = Tank.pos; let best = null, bd = 1e9; const list = [];
    // 门
    for (const d of World.doors) { const dd = Math.hypot(d.x - p[0], d.z - p[2]); if (dd < 6.5) list.push({ kind: 'door', x: d.x, z: d.z, label: d.label, ref: d, d: dd }); }
    if (World.caveDoor) { const d = World.caveDoor, dd = Math.hypot(d.x - p[0], d.z - p[2]); if (dd < 22) list.push({ kind: 'door', x: d.x, z: d.z, label: d.label, ref: d, d: dd, big: true }); }
    if (World.fortGate) { const g = World.fortGate, dd = Math.hypot(g.x - p[0], g.z - p[2]); if (dd < 12) list.push({ kind: 'gate', x: g.x, z: g.z, label: g.open ? '' : '据点铁门', ref: g, d: dd }); }
    if (World.fortCell) { const c = World.fortCell, dd = Math.hypot(c.x - p[0], (c.z + 6.5) - p[2]); if (dd < 9) list.push({ kind: 'cell', x: c.x, z: c.z + 6.5, label: '牢房', ref: c, d: dd }); }
    for (const n of (World.npcs || [])) { if (n.hidden || !n.talk) continue; const dd = Math.hypot(n.x - p[0], n.z - p[2]); if (dd < 6.5) list.push({ kind: 'npc', x: n.x, z: n.z, label: n.name, ref: n, d: dd, y: n.y }); }
    for (const c of (World.chests || [])) { if (c.taken) continue; const dd = Math.hypot(c.x - p[0], c.z - p[2]); if (dd < 5.5) list.push({ kind: 'chest', x: c.x, z: c.z, label: '宝箱', ref: c, d: dd }); }
    for (const s of (World.signs || [])) { const dd = Math.hypot(s.x - p[0], s.z - p[2]); if (dd < 4.5) list.push({ kind: 'sign', x: s.x, z: s.z, label: '路牌', ref: s, d: dd }); }
    // 玩家朝向权重
    const fx = Math.sin(Tank.yaw), fz = Math.cos(Tank.yaw);
    for (const o of list) { const dx = o.x - p[0], dz = o.z - p[2], dd = Math.hypot(dx, dz) || 1; const dot = (dx * fx + dz * fz) / dd; o.score = o.d - dot * 2.2; if (o.score < bd) { bd = o.score; best = o; } }
    this.cur = best; this.curList = list;
  },
  /* 返回提示文本 */
  prompt() { const c = this.pick(); if (!c || UI.busy()) return null; return c.label ? `E  ${c.label}` : null; },
  pick() {
    if (!this.curList || !this.curList.length) return null; const p = Tank.pos, fx = Math.sin(Tank.yaw), fz = Math.cos(Tank.yaw);
    let best = null, bs = 1e9; for (const o of this.curList) { if (!o.label) continue; const dx = o.x - p[0], dz = o.z - p[2], dd = Math.hypot(dx, dz) || 1; const dot = (dx * fx + dz * fz) / dd; const score = o.d - dot * 2.2 - (o.big ? 3.0 : 0); if (score < bs) { bs = score; best = o; } }
    return best || this.cur;
  },
  trigger() {
    const c = this.pick(); if (!c || UI.busy()) return false;
    Snd.sfx('ok');
    if (c.kind === 'door') return Game.useDoor(c.ref);
    if (c.kind === 'gate') return Game.useGate();
    if (c.kind === 'cell') return Game.cellScene();
    if (c.kind === 'npc') return runScript(c.ref.talk, c.ref);
    if (c.kind === 'chest') return Game.openChest(c.ref);
    if (c.kind === 'sign') return runScript(c.ref.talk, c.ref);
    return false;
  },
};
/* 任务脚本包装：同一时间只跑一个；出错不崩 */
function runScript(fn, arg) { if (Game.scriptBusy) return; Game.scriptBusy = true; return Promise.resolve().then(() => fn(arg)).catch(e => ERR.push(e)).finally(() => { Game.scriptBusy = false; }); }

/* ---------- 遭遇战：驾驶时随机遇敌 ---------- */
const Encounters = {
  meter: 120, cool: 2.5, invuln: 0,
  reset() { this.meter = rr(120, 200); this.cool = 3; },
  update(dt) {
    if (Game.mode !== 'drive' || Combat.active || this.cool > 0 || UI.busy() || Game.scriptBusy) { this.cool = Math.max(0, this.cool - dt); return; }
    const p = Tank.pos, spd = Math.abs(Tank.speed);
    if (spd < 3) return;
    this.meter -= spd * dt * (Tank.onRoad ? 0.5 : 1.0);
    if (this.meter <= 0) {
      this.meter = rr(150, 260);
      // 城镇附近、沙漠（Boss 区）、据点内不遇敌
      for (const k in World.towns) { const t = World.towns[k]; if (Math.hypot(p[0] - t.cx, p[2] - t.cz) < 40) return; }
      if (Math.hypot(p[0] - POI.shark.x, p[2] - POI.shark.z) < 80) return;
      if (Math.hypot(p[0] - POI.fort.x, p[2] - POI.fort.z) < 46) return;
      if (p[0] > 280 && p[0] < 330 && Math.hypot(p[2] - 200) < 60) return;
      const zone = p[0] < 290 ? 'w1' : (p[0] > 470 && p[2] < 190) ? 'w3' : 'w3';
      Game.startEncounter(rpick(GROUPS[zone]));
    }
  },
};
