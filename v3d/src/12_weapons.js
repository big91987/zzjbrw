/* =====================================================================
 *  12 HUD / 武器系统 / 交互 / 可破坏物 / 遭遇战
 * ===================================================================== */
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
        for (let k = 0; k < 5; k++) Part.spawn(m.x, m.y, m.z, m.dx * rr(2, 6) + rr(-2, 2) + Math.sin(a) * 5, rr(1, 3), m.dz * rr(2, 6) + rr(-2, 2), rr(0.4, 0.8), rr(0.25, 0.45), [0.6, 0.55, 0.5], { grav: -0.2, drag: 2.2, grow: 1.2, a0: 0.45 });
      }
      Snd.sfx('rocket'); lightFlash(0.7, [1, 0.62, 0.3]); return true;
    }
    const spd = g.kind === 'rail' ? 320 : 95;
    if (g.kind === 'rail') {
      // 电磁轨道炮：无重力超高速贯穿弹
      Combat.fireShell(m.x + dx * 0.8, m.y + dy * 0.8, m.z + dz * 0.8, dx, dy, dz, spd, dmg, { weapon: 'gun', big: g.big || 0.8, splash: g.splash || 2.4, col: g.col, size: 0.2, grav: 0, pierce: 99, trail: 0.075, life: 1.4 });
      for (let i = 0; i < 14; i++) Part.spawn(m.x, m.y, m.z, m.dx * rr(8, 26) + rr(-2, 2), m.dy * rr(8, 26) + rr(-2, 2), m.dz * rr(8, 26) + rr(-2, 2), 0.22, rr(0.08, 0.16), [0.5, 0.82, 1.0], { grav: 0, glow: 1, streak: 0.05 });
      Snd.sfx('charge2'); Snd.sfx('cannon'); lightFlash(1.1, [0.45, 0.75, 1.0]); return true;
    }
    // 抛物线补偿：按飞行时间抬一点
    const tt = dist / spd; dy += 0.5 * 9.8 * tt / spd * 0.55;
    const l2 = Math.hypot(dx, dy, dz) || 1;
    Combat.fireShell(m.x + dx * 0.6, m.y + dy * 0.6, m.z + dz * 0.6, dx / l2, dy / l2, dz / l2, spd, dmg, { weapon: 'gun', big: g.big || 0.8, splash: g.splash || 3.2, col: g.col || [1, 0.82, 0.45], size: 0.3 + (g.big || 0.8) * 0.08, weaponKind: g.kind });
    // 炮口烟
    const nb = Math.round(10 + (g.big || 0.8) * 6);
    for (let i = 0; i < nb; i++) Part.spawn(m.x, m.y, m.z, m.dx * rr(3, 10) + rr(-2, 2), m.dy * 6 + rr(-1, 2), m.dz * rr(3, 10) + rr(-2, 2), rr(0.4, 0.9), rr(0.25, 0.5), [0.55, 0.5, 0.45], { grav: -0.3, drag: 2, grow: 1.4, a0: 0.5 });
    for (let i = 0; i < 6; i++) Part.spawn(m.x, m.y, m.z, m.dx * rr(6, 16) + rr(-3, 3), m.dy * 8 + rr(-2, 3), m.dz * rr(6, 16) + rr(-3, 3), 0.16, 0.16, [1, 0.8, 0.4], { grav: 4, glow: 1, streak: 0.03 });
    Snd.sfx('shot'); lightFlash(0.45 + (g.big || 0.8) * 0.12, [1, 0.75, 0.4]);
    return true;
  },
  /* 副炮：按住连射 */
  fireMG(dt) {
    const t = G.tank, g = MG[t.mg], lm = wlvMul(lvOf('mg', t.mg));
    if (this.mgCd > 0) return;
    this.mgCd = g.cd;
    const m = Tank.muzzle();
    let tx, ty, tz;
    if (this.lockTarget) { tx = this.lockTarget.x; ty = this.lockTarget.y + 1.2 * this.lockTarget.scale; tz = this.lockTarget.z; }
    else { tx = Tank.aim[0]; ty = Tank.aim[1]; tz = Tank.aim[2]; }
    const side = (this.mgSide = -(this.mgSide || 1));
    const tyaw = Tank.yaw + Tank.turretYaw, rx2 = Math.cos(tyaw), rz2 = -Math.sin(tyaw);
    const mx = m.px + rx2 * 0.55 * side + m.dx * 0.6, my = m.py - 0.1, mz = m.pz + rz2 * 0.55 * side + m.dz * 0.6;
    const dx = tx - mx + rr(-1.5, 1.5), dy = ty - my + rr(-0.5, 0.5), dz = tz - mz + rr(-1.5, 1.5); const l = Math.hypot(dx, dy, dz) || 1;
    const isP = TANK_MG_PLASMA[t.mg];
    Combat.fireBullet(mx, my, mz, dx / l, dy / l, dz / l, isP ? 170 : 130, g.a * lm, { weapon: 'mg', col: g.col || [1, 0.85, 0.4], size: isP ? 0.16 : 0.12, life: 1.3, pierce: g.pierce || 0 });
    Snd.sfx(isP ? 'charge' : 'mg'); Tank.recoil = Math.max(Tank.recoil, 0.25); lightFlash(0.12, g.col || [1, 0.8, 0.4]);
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
    for (let i = 0; i < 16; i++) Part.spawn(m.x, m.y, m.z, -m.dx * rr(3, 9) + rr(-2, 2), rr(-1, 2.5), -m.dz * rr(3, 9) + rr(-2, 2), rr(0.4, 0.8), rr(0.25, 0.45), [0.6, 0.55, 0.5], { grav: -0.2, drag: 2.2, grow: 1.2, a0: 0.5 });
    Snd.sfx('rocket'); Snd.sfx('charge'); lightFlash(0.7 + (s.big || 1) * 0.2, [1, 0.6, 0.3]);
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
  const x = t.x, y = this.heightAt(x, t.z) + 0.6, z = t.z;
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
