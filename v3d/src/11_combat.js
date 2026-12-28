/* =====================================================================
 *  11 实时战斗系统：炮弹、导弹、爆炸、敌人 AI、四场 Boss 战、掉落与经验
 * ===================================================================== */
const Combat = {
  gy(x, z) { return (Game.mode === 'cave' && typeof Cave !== 'undefined') ? Cave.height(x, z) : World.heightAt(x, z); },
  projectiles: [], enemies: [], parts: [], waves: [], timers: [], decals: [], spawnList: [], boss: null, active: false,
  stats: { fired: 0, hits: 0 }, spec: null, waveCool: 0,
  /* 开始一组敌人：list = [{id, x, z, y?}] */
  start(spec) { this.spec = spec; this.active = true; this.t = 0; this.spawnList = spec.list.slice(); this.spawnT = 0; this.pendingWin = false; this.intro = 1.4; },
  stop() { this.spec = null; this.active = false; this.enemies.length = 0; this.projectiles.length = 0; this.parts.length = 0; this.waves.length = 0; this.timers.length = 0; this.boss = null; this.pendingWin = false; },
  get alive() { return this.enemies.filter(e => !e.dead); },
  spawnEnemy(id, x, z, o) {
    o = o || {}; const d = EN[id], meshes = ensureMesh('enemy_' + id, () => makeEnemyMesh(id));
    const e = { id, d, name: d.n, hp: d.hp * (o.hpMul || 1), maxHp: d.hp * (o.hpMul || 1), x, z, y: World.heightAt(x, z), hx: x, hz: z, yaw: 0, mesh: meshes, r: d.r, scale: d.scale || 1, dead: false, flash: 0, t: 0, turn: 0, st: {}, cd: rr(0.8, 2.0), state: 'idle', stateT: 0, angle: rnd() * TAU, bob: rnd() * 9, vel: [0, 0, 0], height: o.y !== undefined ? o.y : d.fly || 0, hitStop: 0, alpha: 1 };
    if (d.static) { e.y = World.heightAt(x, z); e.height = 0; }
    if (Game.mode === 'cave' && typeof Cave !== 'undefined') { e.y = Cave.height(x, z); this.bossFloor(e, 1); }
    this.enemies.push(e);
    if (d.boss) { this.boss = e; UI.bossHp = { e }; }
    return e;
  },
  /* ---- 炮弹 ---- */
  /* 主炮弹：直线+轻微重力，落点爆炸 */
  fireShell(x, y, z, dx, dy, dz, spd, dmg, o) {
    o = o || {};
    this.projectiles.push({ kind: 'shell', x, y, z, vx: dx * spd, vy: dy * spd, vz: dz * spd, dmg, t: 0, life: o.life || 3.2, grav: o.grav === undefined ? 9.8 : o.grav, r: o.r || 0.35, col: o.col || [1, 0.85, 0.5], size: o.size || 0.28, trail: o.trail === undefined ? 0.035 : o.trail, team: o.team || 'p', splash: o.splash === undefined ? 3.0 : o.splash, sound: o.sound, big: o.big || 0, hitE: o.hitE || 0, pierce: o.pierce || 0, homing: o.homing || 0, target: o.target || null, weapon: o.weapon, sw: 0 });
    this.stats.fired++;
  },
  /* 子弹（机枪/步枪）：快、小、无重力 */
  fireBullet(x, y, z, dx, dy, dz, spd, dmg, o) {
    o = o || {};
    this.projectiles.push({ kind: 'bullet', x, y, z, vx: dx * spd, vy: dy * spd, vz: dz * spd, dmg, t: 0, life: o.life || 1.6, grav: 0, r: 0.1, col: o.col || [1, 0.8, 0.35], size: o.size || 0.11, trail: 0.02, team: o.team || 'p', splash: 0, big: 0, pierce: o.pierce || 0, sound: o.sound, spread: 0, hitE: 0, target: o.target || null, homing: o.homing || 0, weapon: o.weapon });
    this.stats.fired++;
  },
  /* 火箭（S-E）：自动追踪最近敌人 */
  fireRocket(x, y, z, dx, dy, dz, spd, dmg, o) {
    o = o || {};
    this.projectiles.push({ kind: 'rocket', x, y, z, vx: dx * spd, vy: dy * spd, vz: dz * spd, dmg, t: 0, life: 4.5, grav: 0, r: 0.4, col: o.col || [1, 0.6, 0.3], size: o.size || 0.34, trail: 0.04, team: 'p', splash: o.splash === undefined ? 4.0 : o.splash, big: o.big === undefined ? 1 : o.big, homing: o.homing === undefined ? 5.5 : o.homing, target: o.target || null, smokeT: 0, weapon: o.weapon || 'se' });
    this.stats.fired++;
  },
  /* 敌人子弹 */
  efire(x, y, z, tx, ty, tz, spd, dmg, o) {
    o = o || {};
    let dx = tx - x, dy = ty - y, dz = tz - z; const l = Math.hypot(dx, dy, dz) || 1; dx /= l; dy /= l; dz /= l;
    this.projectiles.push({ kind: o.kind || 'eshell', x, y, z, vx: dx * spd, vy: dy * spd, vz: dz * spd, dmg, t: 0, life: o.life || 4.5, grav: o.grav === undefined ? 2.2 : o.grav, r: o.r || 0.4, col: o.col || [1, 0.35, 0.2], size: o.size || 0.34, trail: 0.05, team: 'e', splash: o.splash === undefined ? 3.2 : o.splash, big: o.big || 0, target: o.target || null, homing: o.homing || 0 });
  },

  /* ---- 爆炸 ---- */
  explode(x, y, z, radius, dmg, o) {
    o = o || {}; const big = o.big || 1;
    // 视觉
    boomFx(x, y, z, big, o.col);
    Tank.shake(0.25 + 0.2 * big); lightFlash(0.9 * big, [1, 0.6, 0.25]);
    Snd.sfx(o.sfx || (big > 1.5 ? 'cannon' : 'boom'));
    // 伤害：对敌人（玩家团队）
    if (o.team !== 'e') {
      for (const e of this.enemies) {
        if (e.dead) continue;
        const ex = e.x, ey = e.y + (e.height || 0) + (e.d.static ? e.d.height * 0.45 : 1.0 * e.scale), ez = e.z;
        const d = Math.hypot(ex - x, ey - y, ez - z); const rr2 = radius + e.r * e.scale;
        if (d < rr2) {
          const fall = clamp(1 - d / rr2, 0.25, 1);
          this.damageEnemy(e, dmg * fall, { big: o.big, kind: o.weapon, sx: x, sy: y, sz: z });
        }
      }
      // 可破坏物
      World.destroyAt && World.destroyAt(x, z, radius, dmg);
    }
    // 伤害：对玩家（敌方爆炸）
    if (o.team !== 'p' && radius > 0) {
      const p = Tank.pos, ty = p[1] + 1.2; const d = Math.hypot(p[0] - x, ty - y, p[2] - z);
      if (d < radius + 2.2) { const fall = clamp(1 - d / (radius + 2.2), 0.3, 1); this.damagePlayer(dmg * fall); }
    }
  },
  damageEnemy(e, dmg, o) {
    o = o || {}; if (e.dead) return;
    dmg = Math.max(1, Math.round(dmg * (.88 + rnd() * .24)));
    if (e.st.invuln > 0) { Num.spawn(e.x, e.y + 4, e.z, '无效', '#a0a0a0'); return; }
    if (e.st.def && e.st.def > 0) dmg = Math.max(1, Math.round(dmg - e.st.def));
    const cr = !o.noCrit && rnd() < 0.1; if (cr) dmg = Math.round(dmg * 1.5);
    e.hp -= dmg; e.flash = 0.18; e.lastHitT = FRAME;
    this.stats.hits++;
    Num.spawn(e.x + rr(-0.6, 0.6), e.y + (e.height || 0) + (e.d.static ? (e.d.height || 6) * 0.7 : 2.2 * e.scale + 0.6), e.z + rr(-0.6, 0.6), (cr ? '会心 ' : '') + dmg, cr ? '#ff9050' : '#fff2b0', cr ? 1.35 : 1);
    if (e.d.boss) UI.bossHp = { e, t: 0 };
    if (e.onDamage) e.onDamage(e);
    if (e.hp <= 0) this.killEnemy(e);
  },
  damagePlayer(dmg) {
    if (Game.god) return;
    if (Game.mode === 'cave') { if (typeof Cave !== 'undefined') Cave.hurt(dmg); return; }
    const t = G.tank, h = G.hero; dmg = Math.max(1, Math.round(dmg * (.9 + rnd() * .2)));
    if (t.sp > 0) { const a = Math.min(t.sp, Math.max(1, Math.round(dmg - t.def * 0.35))); t.sp -= a; Num.spawn(Tank.pos[0], Tank.pos[1] + 2.6, Tank.pos[2], '-' + a, '#ffd040'); Snd.sfx('hit'); Tank.shake(0.3);
      if (t.sp <= 0) { t.sp = 0; Snd.sfx('alarm'); UI.toastMsg('装甲片全部剥落！', '炮弹会直接伤到红狼', '#ff6050'); }
    } else {
      const d = Math.max(1, Math.round((dmg - t.def * 0.35) / 2.6)); h.hp = Math.max(0, h.hp - d); Num.spawn(Tank.pos[0], Tank.pos[1] + 2.6, Tank.pos[2], '-' + d, '#ff5040'); Snd.sfx('hurt'); Tank.shake(0.5); GLR.damage = 1;
      if (h.hp > 0 && !t.brk && rnd() < 0.22) { t.brk = true; Snd.sfx('alarm'); UI.toastMsg('主炮被打坏了！', '用修理工具或去修理店', '#ff6050'); }
    }
    if (h.hp <= 0) Game.onPlayerDown();
  },
  killEnemy(e) {
    if (e.dead) return; e.dead = true; const big = !!e.d.boss, x = e.x, y = e.y + (e.height || 0) + (e.d.static ? (e.d.height || 6) * 0.5 : 1.2 * e.scale), z = e.z;
    if (big) {
      Fx.slow(0.25, 1.3); Fx.letter = 0.1; Fx.white(0.9); Tank.shake(1.4);
      let n = 0; const iv = setInterval(() => { if (!Combat.active && Game.mode !== 'boss') { } boomFx(x + rr(-3, 3), y + rr(-1, 3), z + rr(-3, 3), rr(1.2, 2.4), [1, 0.6, 0.3], true); Snd.sfx('boom'); if (++n >= 7) clearInterval(iv); }, 180);
      lightFlash(2.2, [1, 0.7, 0.3]);
    } else { boomFx(x, y, z, 1, [1, 0.65, 0.3]); lightFlash(0.5); }
    Snd.sfx(big ? 'cannon' : 'dx');
    const d = e.d; G.gold += d.g; G.kills++;
    if (d.exp) { Num.spawn(x, y + 1.4, z, '+' + d.exp + ' EXP', '#8fd0ff', .9); this.gainExp(d.exp); }
    if (d.g) Num.spawn(x, y + 0.4, z, '+' + d.g + ' G', '#ffd040', .9);
    this.rollDrops(e, x, y, z);
    if (e.isWave) { const w = Combat.spawnWaves; void w; this.waveAlive = (this.waveAlive || 1) - 1; }
    if (Combat.spec && Combat.spec.onKill) Combat.spec.onKill(e);
    if (this.alive.length === 0 && this.spawnList.length === 0) { this.pendingWin = true; this.winT = 0.9; }
  },
  /* 怪物掉落：武器 / 强化合金（已拥有的武器改为折价 + 合金） */
  rollDrops(e, x, y, z) {
    const d = e.d; if (!d.drops) return;
    let n = 0;
    for (const [kind, id, ch] of d.drops) {
      if (rnd() > ch) continue;
      const it = DB[kind][id]; if (!it) continue;
      if (haveWeapon(kind, id)) {
        const g2 = Math.round(Math.max(60, (it.p || 0) * 0.08) + rr(0, 40)); G.gold += g2;
        if (rnd() < 0.5) { G.inv.alloy = (G.inv.alloy || 0) + 1; Num.spawn(e.x + rr(-1.2, 1.2), y + 0.9 + n * 0.4, e.z + rr(-1.2, 1.2), '强化合金 +1', '#9fe6ff', 1.0); }
        else Num.spawn(e.x + rr(-1.2, 1.2), y + 0.9 + n * 0.4, e.z + rr(-1.2, 1.2), '重复武器 折价 +' + g2 + 'G', '#ffd040', 0.85);
        continue;
      }
      G.owned[kind][id] = { lv: 1 };
      Num.spawn(e.x + rr(-1.2, 1.2), y + 1.3 + n * 0.4, e.z + rr(-1.2, 1.2), '获得 ' + it.n + '！', RAR[it.r || 0].c, 1.25, { life: 1.8 });
      if (typeof Game !== 'undefined' && Game.onWeaponDrop) Game.onWeaponDrop(kind, id);
      n++;
    }
    if (d.boss) { G.inv.alloy = (G.inv.alloy || 0) + 3; }
    else if (rnd() < 0.2) { G.inv.alloy = (G.inv.alloy || 0) + 1; Num.spawn(e.x + rr(-1, 1), y + 0.7, e.z + rr(-1, 1), '强化合金 +1', '#9fe6ff', 0.95, { life: 1.4 }); }
  },
  gainExp(n) {
    const h = G.hero; h.exp += n;
    while (h.exp >= needExp(h.lv)) { h.exp -= needExp(h.lv); h.lv++; h.mhp += 14; h.hp = h.mhp; h.atk += 3; h.def += 2; Snd.sfx('lvup'); UI.toastMsg(`红狼升到了 Lv ${h.lv}！`, 'HP、攻击、防御都提升了', '#8fd0ff'); Fx.white(0.4); }
  },
  /* ---- 敌人 AI ---- */
  update(dt) {
    if (!this.active) return;
    this.t += dt;
    // 刷怪
    if (this.spawnList.length) {
      this.spawnT -= dt;
      if (this.spawnT <= 0) { const s = this.spawnList.shift(); this.spawnEnemy(s.id, s.x, s.z, s); this.spawnT = s.delay === undefined ? 0.15 : s.delay; }
    }
    if (this.intro > 0) this.intro -= dt;
    const px = Tank.pos[0], py = Tank.pos[1] + 1.4, pz = Tank.pos[2];
    for (const e of this.enemies) {
      if (e.dead) continue;
      e.flash = Math.max(0, e.flash - dt);
      if (e.st.hitStop > 0) { e.st.hitStop -= dt; continue; }
      e.t += dt; const d = e.d;
      if (e.st.invuln > 0) e.st.invuln -= dt;
      if (e.st.defT > 0) { e.st.defT -= dt; if (e.st.defT <= 0) e.st.def = 0; }
      if (!Game.god) this.ai(e, dt, px, py, pz);
    }
    this.enemies = this.enemies.filter(e => !(e.dead && e.deadT > 1.2) );
    for (const e of this.enemies) if (e.dead) e.deadT = (e.deadT || 0) + dt;
    // 弹丸
    this.updateProjectiles(dt);
    // 警告圈 / 波
    for (const w of this.waves) w.t += dt;
    for (let i = this.waves.length - 1; i >= 0; i--) { const w = this.waves[i]; if (w.t >= w.delay) { const fn = w.fn; this.waves.splice(i, 1); if (fn) fn(); } }
    // 定时器
    for (let i = this.timers.length - 1; i >= 0; i--) { const tm = this.timers[i]; tm.t -= dt; if (tm.t <= 0) { this.timers.splice(i, 1); tm.fn(); } }
    // 胜利判定
    if (this.pendingWin) { this.winT -= dt; if (this.winT <= 0) { this.pendingWin = false; if (this.spec && this.spec.onWin) { const f = this.spec.onWin; this.spec.onWin = null; this.spec = null; this.active = false; this.enemies.length = 0; this.projectiles.length = 0; f(); } } }
  },
  after(t, fn) { this.timers.push({ t, fn }); },
  /* 敌人行为 */
  ai(e, dt, px, py, pz) {
    const d = e.d, dx = px - e.x, dz = pz - e.z, dist = Math.hypot(dx, dz) || 1, ax = dx / dist, az = dz / dist;
    const sy = e.y + (e.height || 0) + 1.0 * e.scale;
    const face = (tx, tz) => { e.yaw += angDiff(e.yaw, Math.atan2(tx - e.x, tz - e.z)) * Math.min(1, dt * 5); };
    const aimAtPlayer = (spd, o) => { return { x: e.x, y: sy, z: e.z, tx: px + (o && o.lead !== undefined ? Tank.vel ? 0 : 0 : 0), ty: py, tz: pz }; };
    const ai = d.ai;
    e.cd -= dt; e.turn += dt;
    /* 近战：蚂蚁 / 老鼠 —— 追上来撞 */
    if (ai === 'melee') {
      face(px, pz);
      const near = dist < e.r * e.scale + 2.6;
      const sp = d.spd * (e.st.rage ? 1.3 : 1) * (near ? 0.2 : 1);
      e.x += ax * sp * dt; e.z += az * sp * dt;
      if (near && e.cd <= 0) { e.cd = 0.9; this.damageEnemy !== null; this.damagePlayer(d.atk * 0.9); e.lunge = 0.2; }
      e.lunge = Math.max(0, (e.lunge || 0) - dt);
    }
    /* 固定炮台：跟踪 + 射击 */
    else if (ai === 'turret') {
      face(px, pz);
      if (dist < 75 && e.cd <= 0 && this.intro <= 0) {
        e.cd = d.shotCd * rr(0.85, 1.2); e.recoil = 0.25;
        if (e.id === 'cactus') { Snd.sfx('shot'); this.efire(e.x, sy + 0.6, e.z, px, py, pz, 30, d.atk, { col: [1, 0.7, 0.3], grav: 1.2, splash: 2.4, size: 0.3 }); }
        else {
          // 自走炮 / 装甲车：单发或双发炮弹
          const n = e.id === 'acar' ? 3 : 1;
          for (let i = 0; i < n; i++) this.after(i * 0.14, () => { if (e.dead) return; Snd.sfx('shot'); this.efire(e.x + Math.sin(e.yaw) * e.r * 0.8, sy + 0.3, e.z + Math.cos(e.yaw) * e.r * 0.8, px + rr(-2, 2), py + rr(-0.5, 0.5), pz + rr(-2, 2), 36, d.atk * (n > 1 ? 0.55 : 1), { col: [1, 0.5, 0.25], grav: 1.6, splash: 2.6, size: 0.3 }); });
        }
      }
      e.recoil = Math.max(0, (e.recoil || 0) - dt);
    }
    /* 飞行：绕圈扫射 */
    else if (ai === 'flyer') {
      e.angle += dt * 0.55; const R = 17; const tx = px + Math.cos(e.angle) * R, tz = pz + Math.sin(e.angle) * R;
      e.x = damp(e.x, tx, 1.6, dt); e.z = damp(e.z, tz, 1.6, dt); face(px, pz);
      e.height = d.fly + Math.sin(e.t * 2.1) * 1.0 + 0.5;
      if (e.cd <= 0 && dist < 60 && this.intro <= 0) { e.cd = d.shotCd * rr(0.8, 1.2); e.cd = 0.9; for (let i = 0; i < 3; i++) this.after(i * 0.12, () => { if (!e.dead) { Snd.sfx('mg'); this.efire(e.x, sy, e.z, px + rr(-2, 2), py, pz + rr(-2, 2), 42, d.atk * 0.6, { kind: 'ebullet', size: 0.16, col: [1, 0.5, 0.25] }); } }); e.cd = d.shotCd + 0.9; }
    }
    /* 冲撞：飞车 */
    else if (ai === 'ram') {
      face(px, pz);
      if (dist > 10) { e.x += ax * d.spd * dt; e.z += az * d.spd * dt; }
      else { e.angle += dt * 1.5; e.x += (ax * 0.6 + -az * 0.8) * d.spd * 0.6 * dt; e.z += (az * 0.6 + ax * 0.8) * d.spd * 0.6 * dt; }
      if (dist < e.r * e.scale + 2.8 && e.cd <= 0) { e.cd = 1.0; this.damagePlayer(d.atk); Tank.shake(0.35); Snd.sfx('crash'); }
    }
    /* 抛射：软泥 / 火炮弹抛物 */
    else if (ai === 'lob') {
      face(px, pz); if (dist > 22) { e.x += ax * d.spd * dt; e.z += az * d.spd * dt; } else if (dist < 14) { e.x -= ax * d.spd * dt; e.z -= az * d.spd * dt; }
      if (e.cd <= 0 && this.intro <= 0) { e.cd = d.shotCd * rr(0.85, 1.2); const t = dist / 16 + 0.4; this.efire(e.x, sy + 0.5, e.z, px + rr(-1.5, 1.5) + ax * 0, py - 0.6 + rr(-0.5, 0.5), pz + rr(-1.5, 1.5), Math.max(10, dist / t), d.atk, { col: [0.5, 1, 0.35], grav: 9.8, splash: 2.6 }); }
    }
    /* 铁甲巨蟹：横移逼近，巨钳拍击（近战扇形），每 6 秒缩壳硬化 3 秒 */
    else if (ai === 'crab') {
      face(px, pz); const enraged = e.hp < e.maxHp * 0.5;
      this.bossFloor(e, dt);
      if (!e.st.closed) { const sp = d.spd * (enraged ? 1.3 : 1); if (dist > 6) { e.x += ax * sp * dt; e.z += az * sp * dt; } }
      e.st.closeT = (e.st.closeT || 0) - dt;
      if (e.st.closed) { e.yaw += 0.25 * dt; e.st.closeT -= dt; if (e.st.closeT <= 0) { e.st.closed = false; e.st.def = 0; e.cd = 0.6; UI.toastMsg('铁甲巨蟹探出头来了！', '', '#ffd890', 1.6); } }
      else if (e.cd <= 0 && this.intro <= 0) {
        if (e.turn < 1) { }
        const wave = (e.waveCount = (e.waveCount || 0) + 1);
        if (wave % 4 === 0) { e.st.closed = true; e.st.def = 36; e.st.closeT = 3.2; e.cd = 3.2; Snd.sfx('repair'); this.telegraph(e.x, e.z, 5, 0.5, [0.6, 0.8, 1]); UI.toastMsg('铁甲巨蟹缩进了硬壳！', '这时候打它效果很差', '#9ac8ff', 1.8); }
        else if (dist < 9) {
          this.telegraph(px, pz, 6.5, 0.55, [1, 0.3, 0.2]); e.pose = 'slam'; e.cd = enraged ? 1.0 : 1.5;
          this.after(0.55, () => { if (e.dead) return; const ddx = Tank.pos[0] - e.x, ddz = Tank.pos[2] - e.z; if (Math.hypot(ddx, ddz) < 8.5) this.damagePlayer(d.atk * 1.25); boomFx(e.x + ax * 3.4, e.y + 0.4, e.z + az * 3.4, 0.8, [1, 0.6, 0.3]); });
        } else {
          // 远程：向玩家砸石块（抛物线），怒吼
          e.cd = enraged ? 1.4 : 1.9; Snd.sfx('bash');
          for (let i = -1; i <= 1; i++) { const a = Math.atan2(dx, dz) + i * 0.28; const tx = px + Math.sin(a) * 4, tz = pz + Math.cos(a) * 4; this.telegraph(tx, tz, 3.2, 0.7, [1, 0.45, 0.2]); this.after(0.7, () => { boomFx(tx, Tank.pos[1] + 0.4, tz, 0.8, [1, 0.65, 0.3]); const dd = Math.hypot(Tank.pos[0] - tx, Tank.pos[2] - tz); if (dd < 3.4) this.damagePlayer(d.atk * 0.9); }); }
        }
      }
    }
    /* 巨炮：固定在炮台，周期性发射炮弹幕，每第 3 轮装填巨型炮弹 */
    else if (ai === 'cannon') {
      const tx = e.x, tz = e.z; e.y = World.heightAt(tx, tz);
      const want = Math.atan2(dx, dz); e.yaw += angDiff(e.yaw, want) * Math.min(1, dt * 1.6);
      this.bossFloor(e, dt);
      if (e.cd <= 0 && this.intro <= 0 && dist < 110) {
        e.waveCount = (e.waveCount || 0) + 1;
        if (e.st.charging) {
          e.st.charging = 0; e.cd = 2.4; Snd.sfx('cannon'); Tank.shake(0.8); lightFlash(1.4, [1, 0.5, 0.2]);
          const mx = tx + Math.sin(e.yaw) * 9.2, my = e.y + 6.8, mz = tz + Math.cos(e.yaw) * 9.2;
          // 巨型炮弹：三发扇形，落点带大范围爆炸
          for (let i = -1; i <= 1; i++) {
            const a = Math.atan2(dx, dz) + i * 0.2; const tx2 = px + Math.sin(a) * rr(0, 8) + i * 5, tz2 = pz + Math.cos(a) * rr(0, 8);
            this.telegraph(tx2, tz2, 7.5, 1.25, [1, 0.25, 0.15], true);
            this.after(1.25, () => { boomFx(tx2, Tank.pos[1] + 0.5, tz2, 1.8, [1, 0.55, 0.25]); lightFlash(1.6, [1, 0.6, 0.3]); Snd.sfx('cannon'); Tank.shake(0.9); if (Math.hypot(Tank.pos[0] - tx2, Tank.pos[2] - tz2) < 7.8) this.damagePlayer(d.atk * 2.0); });
          }
          for (let i = 0; i < 16; i++) { const a = rnd() * TAU, s = rr(4, 16); Part.spawn(mx, my, mz, Math.cos(a) * s, rr(2, 9), Math.sin(a) * s, rr(0.5, 1.2), rr(0.2, 0.5), [1, 0.7, 0.3], { grav: 6, glow: 1 }); }
        } else if (e.waveCount % 3 === 0) {
          e.st.charging = 1; e.cd = 1.4; Snd.sfx('charge2'); UI.toastMsg('巨炮正在装填巨型炮弹……', '', '#ffb060', 1.3);
          for (let i = 0; i < 12; i++) this.after(i * 0.1, () => { const mx = tx + Math.sin(e.yaw) * 8.2 + rr(-2, 2), my = e.y + 6.5 + rr(0, 2), mz = tz + Math.cos(e.yaw) * 8.2 + rr(-2, 2); Part.spawn(mx, my, mz, rr(-3, 3), rr(2, 6), rr(-3, 3), rr(0.3, 0.6), rr(0.15, 0.35), [1, 0.75, 0.4], { grav: -2, glow: 1 }); });
        } else {
          e.cd = 1.5; Snd.sfx('shot'); e.recoil = 0.3;
          // 三连落点：在玩家周围标记后落下
          for (let i = 0; i < 3; i++) { const tx2 = px + rr(-8, 8), tz2 = pz + rr(-8, 8); this.telegraph(tx2, tz2, 4.2, 0.95, [1, 0.4, 0.2]); this.after(0.95, () => { boomFx(tx2, Tank.pos[1] + 0.4, tz2, 1.0, [1, 0.6, 0.3]); if (Math.hypot(Tank.pos[0] - tx2, Tank.pos[2] - tz2) < 4.4) this.damagePlayer(d.atk * 0.85); }); }
        }
      }
    }
    /* 沙鲨：沙中巡游 → 靠近后跃出撕咬 → 潜沙（无敌）→ 换位 */
    else if (ai === 'shark') {
      if (e.state === 'idle') { e.state = 'swim'; e.stateT = 0; e.st.invuln = 0; }
      if (e.state === 'swim') {
        e.stateT += dt; face(px, pz); const sp = (e.hp < e.maxHp * 0.5 ? 1.25 : 1) * d.spd;
        // 绕玩家弧形靠近
        const ang = Math.atan2(e.x - px, e.z - pz); const tang = ang + Math.PI * 0.5 * (e.orbitSig || (e.orbitSig = 1));
        const tvx = Math.cos(ang) * 0.4 + Math.sin(tang) * 0.6 * 0 + ax, tvz = Math.sin(ang) * 0.4 + az;
        e.x += (ax + Math.cos(tang) * 0.45 * e.orbitSig) * sp * dt * 0.9; e.z += (az - Math.sin(tang) * 0.45 * e.orbitSig) * sp * dt * 0.9;
        // 限制在沙地
        this.keepInArena(e);
        e.height = -0.6 + Math.sin(e.t * 3) * 0.35;   // 半埋在沙里，露出背鳍
        if (dist < 12) { e.state = 'rise'; e.stateT = 0; this.telegraph(px, pz, 8, 0.8, [1, 0.35, 0.2], true); Snd.sfx('alarm'); }
      } else if (e.state === 'rise') {
        e.stateT += dt; e.height = lerp(-0.6, 3.2, Math.min(1, e.stateT / 0.5)) - Math.max(0, e.stateT - 0.5) * 2.2;
        if (e.stateT > 0.15) { e.x += ax * 15 * dt; e.z += az * 15 * dt; }
        if (e.stateT >= 0.8) {
          e.state = 'bite'; e.stateT = 0; const bx = e.x + ax * 4, bz = e.z + az * 4;
          boomFx(bx, e.y + 1, bz, 2.0, [1, 0.7, 0.4]); lightFlash(0.9, [1, 0.65, 0.35]); Tank.shake(0.9); Snd.sfx('bash');
          if (Math.hypot(Tank.pos[0] - bx, Tank.pos[2] - bz) < 7.5) this.damagePlayer(d.atk * 1.3);
          this.after(0.5, () => { if (e.dead) return; e.state = 'dive'; e.stateT = 0; e.st.invuln = 99; Snd.sfx('splash'); Snd.sfx('sonar'); UI.toastMsg('沙鲨潜入了沙中！', '打不中它——等它浮出来再开火', '#ffd890', 2.0); });
        }
      } else if (e.state === 'dive') {
        e.stateT += dt; e.height = lerp(e.height, -3.5, dt * 4);
        // 沙下潜行：随机换位 / 绕到玩家侧后
        const a2 = rr(0, TAU); if (e.stateT < 0.1) { e.tx = clamp(px + Math.cos(a2 + Math.PI * 0.5 * e.orbitSig) * rr(24, 34), POI.shark.x - 68, POI.shark.x + 68); e.tz = clamp(pz + Math.sin(a2 + Math.PI * 0.5 * e.orbitSig) * rr(24, 34), POI.shark.z - 52, POI.shark.z + 52); }
        e.x = damp(e.x, e.tx, 1.3, dt); e.z = damp(e.z, e.tz, 1.3, dt); face(px, pz);
        // 沙面隆起波纹轨迹
        if (FRAME % 4 === 0) { const gy = World.heightAt(e.x, e.z); Part.spawn(e.x + rr(-1, 1), gy + 0.3, e.z + rr(-1, 1), rr(-1, 1), 1.5 + rnd() * 1.5, rr(-1, 1), rr(0.5, 0.9), 0.25 + rnd() * 0.2, [0.75, 0.55, 0.32], { grav: -0.3, drag: 1.5, grow: 0.9, a0: 0.4 }); }
        const wait = e.hp < e.maxHp * 0.5 ? 2.0 : 2.8;
        if (e.stateT > wait) { e.state = 'swim'; e.stateT = 0; e.st.invuln = 0; e.yaw = e.orbitSig * 0 + e.yaw; Snd.sfx('splash'); e.orbitSig = rnd() < 0.5 ? 1 : -1; }
      } else if (e.state === 'bite') { e.stateT += dt; if (e.stateT > 1.2) { e.state = 'swim'; e.stateT = 0; } }
    }
    /* 黑鬃：重战车。绕行 + 主炮 + 双联机炮扫射 + 半血过载 + 30% 应急修复 */
    else if (ai === 'mane') {
      const enraged = !!e.st.rage;
      this.bossFloor(e, dt);
      const want = Math.atan2(dx, dz); e.yaw += angDiff(e.yaw, want) * Math.min(1, dt * (enraged ? 2.6 : 1.8));
      // 移动：保持 18-30m 的距离，绕圈
      const R = 22; const err = dist - R; const sp = d.spd * (enraged ? 1.25 : 1);
      const mov = clamp(err * 0.12, -1, 1) * 0.8;
      e.x += (ax * mov + Math.cos(want) * 0.5 * 0) * sp * dt; e.z += (az * mov) * sp * dt;
      this.keepInArena(e, POI.fort.x, POI.fort.z, 28, 23);
      e.moving = Math.abs(mov) > 0.1;
      if (!e.st.rage && e.hp < e.maxHp * 0.5) { e.st.rage = 1; Snd.sfx('engine'); Snd.sfx('alarm'); Fx.white(0.5); Tank.shake(0.8); UI.toastMsg('黑鬃的引擎发出咆哮——过载运转！', '火炮的射速和威力都提升了', '#ff6050', 2.6); for (let i = 0; i < 30; i++) { const a = rnd() * TAU; Part.spawn(e.x + Math.cos(a) * 2, e.y + 1.5, e.z + Math.sin(a) * 2, Math.cos(a) * 8, rr(2, 6), Math.sin(a) * 8, rr(0.4, 0.9), rr(0.25, 0.5), [1, 0.55, 0.25], { glow: 1, grav: 2 }); } }
      if (!e.st.fix && e.hp < e.maxHp * 0.3) { e.st.fix = 1; e.st.fixing = 1.6; e.st.invuln = 1.6; UI.toastMsg('黑鬃启动了应急修复装置！', '', '#8fd0ff', 2.0); Snd.sfx('repair'); this.after(1.6, () => { if (e.dead) return; e.hp = Math.min(e.maxHp, e.hp + 300); Num.spawn(e.x, e.y + 5, e.z, '+300', '#70ff90', 1.4); }); }
      if (e.cd <= 0 && this.intro <= 0) {
        const tx = e.x, tz = e.z, ty0 = e.y + 2.2 * e.scale;
        e.waveCount = (e.waveCount || 0) + 1;
        if (e.waveCount % 2 === 0) {
          // 双联机炮扫射：一阵连发，每发打向玩家附近
          e.cd = enraged ? 1.5 : 2.2; Snd.sfx('mg'); e.mgBurst = 10;
          for (let i = 0; i < 10; i++) this.after(i * 0.09, () => { if (e.dead) return; const a = Math.atan2(Tank.pos[0] - e.x, Tank.pos[2] - e.z) + rr(-0.12, 0.12); this.efire(e.x + Math.sin(a) * 3.5, ty0, e.z + Math.cos(a) * 3.5, Tank.pos[0] + rr(-2.5, 2.5), Tank.pos[1] + 1.2, Tank.pos[2] + rr(-2.5, 2.5), 52, d.atk * 0.42, { kind: 'ebullet', col: [1, 0.55, 0.25], grav: 0.5, size: 0.2, splash: 0 }); });
        } else {
          e.cd = enraged ? 1.6 : 2.4; Snd.sfx('shot'); e.recoil = 0.35;
          // 主炮：对玩家前方预判落点（三发散射）或蓄力大炮弹（过载时）
          if (enraged) {
            for (let i = -1; i <= 1; i++) { const tx2 = Tank.pos[0] + rr(-3, 3) + i * 4, tz2 = Tank.pos[2] + rr(-3, 3) + i * 4; this.telegraph(tx2, tz2, 5.5, 0.85, [1, 0.3, 0.2]); this.after(0.85, () => { boomFx(tx2, Tank.pos[1] + 0.4, tz2, 1.3, [1, 0.6, 0.3]); Snd.sfx('boom'); if (Math.hypot(Tank.pos[0] - tx2, Tank.pos[2] - tz2) < 5.7) this.damagePlayer(d.atk * 1.15); }); }
          } else {
            const tx2 = Tank.pos[0] + Tank.speed * 0.3 * Math.sin(Tank.yaw), tz2 = Tank.pos[2] + Tank.speed * 0.3 * Math.cos(Tank.yaw);
            this.telegraph(tx2, tz2, 5.0, 0.8, [1, 0.35, 0.2]); this.after(0.8, () => { boomFx(tx2, Tank.pos[1] + 0.4, tz2, 1.3, [1, 0.6, 0.3]); Snd.sfx('boom'); if (Math.hypot(Tank.pos[0] - tx2, Tank.pos[2] - tz2) < 5.2) this.damagePlayer(d.atk * 1.05); });
          }
        }
      }
    }
    // 通用：轻推离玩家过近的敌人（防止重叠）
    if (dist < e.r * e.scale + 1.8 && !d.static && ai !== 'crab' && ai !== 'mane') { const push = (e.r * e.scale + 1.8 - dist); e.x -= ax * push * 0.6; e.z -= az * push * 0.6; }
    // 贴地 & 限制在世界内
    if (!d.static && ai !== 'flyer') { e.y = this.gy(e.x, e.z); if (!this.inArena(e, ai)) { const p = World.arena; } }
  },
  bossFloor(e, dt) { /* 让 Boss 不卡进地形 */ const gy = (Game.mode === 'cave' && typeof Cave !== 'undefined') ? Cave.height(e.x, e.z) : World.heightAt(e.x, e.z); e.y = lerp(e.y === undefined ? gy : e.y, gy, Math.min(1, dt * 6)); },
  inArena() { return true; },
  keepInArena(e, cx, cz, rx, rz) {
    if (cx === undefined) { cx = POI.shark.x; cz = POI.shark.z; rx = 70; rz = 56; }
    const dx = e.x - cx, dz = e.z - cz; const k = Math.max(0, (Math.hypot(dx / rx, dz / rz) - 1)); if (k > 0) { e.x -= e.x === e.x ? dx * (k / (Math.hypot(dx / rx, dz / rz) || 1)) * 0.6 : 0; e.z -= dz * (k / (Math.hypot(dx / rx, dz / rz) || 1)) * 0.6; }
  },
  /* 地面预警圈 */
  telegraph(x, z, r, delay, col, big) { this.waves.push({ x, z, r, delay, t: 0, col: col || [1, 0.3, 0.2], big: !!big, kind: 'circle' }); },
  /* 更新弹丸 */
  updateProjectiles(dt) {
    const P = this.projectiles, px = Tank.pos[0], py = Tank.pos[1] + 1.3, pz = Tank.pos[2];
    for (let i = P.length - 1; i >= 0; i--) {
      const p = P[i]; p.t += dt; if (p.t > p.life) { P.splice(i, 1); continue; }
      if (p.homing && p.team !== 'e') {
        // 追踪：最近的存活敌人
        let best = null, bd = 1e9; for (const e of this.enemies) { if (e.dead) continue; const d = Math.hypot(e.x - p.x, e.z - p.z); if (d < bd) { bd = d; best = e; } }
        if (best) { const tx = best.x, ty = best.y + (best.height || 0) + 1.2 * best.scale, tz = best.z; let dx = tx - p.x, dy = ty - p.y, dz = tz - p.z; const l = Math.hypot(dx, dy, dz) || 1; const sp = Math.hypot(p.vx, p.vy, p.vz); dx /= l; dy /= l; dz /= l; const k = Math.min(1, p.homing * dt); p.vx = lerp(p.vx, dx * sp, k); p.vy = lerp(p.vy, dy * sp, k); p.vz = lerp(p.vz, dz * sp, k); }
      }
      p.vy -= p.grav * dt; p.x += p.vx * dt; p.y += p.vy * dt; p.z += p.vz * dt;
      // 轨迹
      if (p.trail && FRAME % 1 === 0) { if (p.kind === 'rocket') { Part.spawn(p.x - p.vx * 0.02, p.y - p.vy * 0.02, p.z - p.vz * 0.02, rr(-0.5, 0.5), rr(-0.2, 0.6), rr(-0.5, 0.5), rr(0.4, 0.9), rr(0.18, 0.38), [0.75, 0.72, 0.68], { grav: -0.4, drag: 1.2, grow: 0.8, a0: 0.42 }); if (FRAME % 2 === 0) Part.spawn(p.x, p.y, p.z, rr(-0.6, 0.6), rr(-0.3, 0.6), rr(-0.6, 0.6), 0.18, 0.22, [1, 0.7, 0.3], { grav: 0, glow: 1 }); }
        else if (FRAME % 1 === 0) Part.spawn(p.x, p.y, p.z, 0, 0.15, 0, 0.16, p.size * 0.55, p.col.map(v => v * 0.6), { glow: 1, grad: 0, drag: 1, a0: 0.4 }); }
      if (p.kind === 'eshell') { if (FRAME % 1 === 0) Part.spawn(p.x, p.y, p.z, 0, 0.1, 0, 0.3, p.size * 0.6, [p.col[0], p.col[1] * 0.6, p.col[2] * 0.4], { glow: 1, a0: 0.5 }); }
      let hit = false;
      // 命中地形
      if (p.kind !== 'bullet' || p.team === 'e') { const gh = this.gy(p.x, p.z); if (p.y < gh + 0.15 - (p.team === 'e' && p.grav === 0 ? 99 : 0)) hit = true; }
      if (p.x < 2 || p.z < 2 || p.x > World.W - 2 || p.z > World.H - 2) { P.splice(i, 1); continue; }
      // 命中敌人
      if (!hit && p.team !== 'e') {
        for (const e of this.enemies) {
          if (e.dead) continue;
          const ey = e.y + (e.height || 0) + (e.d.static ? (e.d.height || 6) * 0.45 : 1.1 * e.scale);
          const d = Math.hypot(e.x - p.x, ey - p.y, e.z - p.z), rr2 = e.r * e.scale + p.r + (e.d.static ? 1.5 : 0.4) + p.big * 0.6;
          if (d < rr2) {
            if (p.kind === 'bullet') { this.damageEnemy(e, p.dmg, { kind: p.weapon, sx: p.x, sy: p.y, sz: p.z }); Part.burst(p.x, p.y, p.z, 4, 5, [1, 0.8, 0.4], 0.08, 0.25, { glow: 1, grav: 2 }); Snd.sfx('hit'); if (!p.pierce) hit = true; }
            else if (p.pierce > 0) {
              // 贯穿弹（狙击/电磁炮）：直接结算伤害并继续飞行
              this.damageEnemy(e, p.dmg, { kind: p.weapon, sx: p.x, sy: p.y, sz: p.z, noCrit: p.kind === 'shell' });
              Part.burst(p.x, p.y, p.z, 8, 9, p.col || [1, 0.9, 0.5], 0.1, 0.3, { glow: 1, grav: 2 });
              Snd.sfx('hit');
              p.pierce--;
              if (p.pierce <= 0) hit = true;
              if (!hit) continue;
            }
            else { this.explode(p.x, p.y, p.z, p.splash, p.dmg, { big: p.big ? 1.6 : 1, weapon: p.weapon, team: 'p' }); hit = true; }
            if (hit) break;
          }
        }
      }
      // 命中玩家
      if (!hit && p.team === 'e') {
        const d = Math.hypot(p.x - px, p.y - py, p.z - pz);
        if (d < p.r + 2.0) {
          if (p.kind === 'ebullet') { this.damagePlayer(p.dmg); Part.burst(p.x, p.y, p.z, 5, 6, [1, 0.7, 0.3], 0.08, 0.25, { glow: 1, grav: 2 }); hit = true; }
          else { this.explode(p.x, p.y, p.z, p.splash, p.dmg, { big: p.big ? 1.7 : 1, team: 'e' }); hit = true; }
        }
      }
      // 命中物体（可破坏物）— 仅玩家炮弹
      if (!hit && p.team !== 'e' && World.things) { for (const th of World.things) { if (th.dead) continue; const d = Math.hypot(th.x - p.x, th.ez ? th.ez - p.z : th.z - p.z, th.pos[1] - p.y); if (d < th.r + p.r + 0.3) { if (p.kind === 'bullet') { Part.burst(p.x, p.y, p.z, 3, 4, [1, 0.8, 0.5], 0.07, 0.2, { glow: 1 }); } else { this.explode(p.x, p.y, p.z, p.splash, p.dmg, { big: p.big ? 1.4 : 0.9, team: 'p' }); } hit = true; break; } } }
      if (hit) { if (p.kind === 'bullet') { Part.burst(p.x, p.y, p.z, 3, 5, p.col, 0.07, 0.2, { glow: 1 }); } P.splice(i, 1); }
    }
  },
  /* 绘制预告圈 */
  drawTelegraphs() {
    const vp = GLR.cam.vp, eye = GLR.cam.eye, list = this.waves, data = Part.list;
    for (const w of list) {
      const k = clamp(w.t / w.delay, 0, 1), rr2 = w.r * (0.35 + 0.65 * k);
      const N = 26, col = w.col, gy = this.gy(w.x, w.z) + 0.12;
      for (let i = 0; i < N; i++) {
        const a = i / N * TAU, x = w.x + Math.cos(a) * rr2, z = w.z + Math.sin(a) * rr2, y = this.gy(x, z) + 0.12;
        const c = [col[0] * (0.5 + k), col[1] * (0.5 + k), col[2] * (0.5 + k)], s = w.big ? 0.3 : 0.2;
        Part.list.push({ x, y, z, vx: 0, vy: 0, vz: 0, life: 1, max: 1, size: s, col: c, grav: 0, drag: 0, alpha: 0.75, a0: 0.75, fadeIn: 0, grow: 0, streak: 0, bounce: 0, glow: 1 });
      }
      // 中心填充：向内收缩的圈提示时机
      if (k > 0.62) { const r2 = rr2 * (1 - (k - 0.62) / 0.38 * 0.95); for (let i = 0; i < 14; i++) { const a = i / 14 * TAU, x = w.x + Math.cos(a) * r2, z = w.z + Math.sin(a) * r2; Part.list.push({ x, y: World.heightAt(x, z) + 0.14, z, vx: 0, vy: 0, vz: 0, life: 1, max: 1, size: 0.11, col, grav: 0, drag: 0, alpha: 0.9, a0: 0.9, fadeIn: 0, grow: 0, streak: 0, bounce: 0, glow: 1 }); } }
    }
    // 玩家炮弹的瞄准落点标记（小的准星）
  },
  /* 绘制敌人 */
  drawEnemies() {
    const eye = GLR.cam.eye, M = MATX;
    for (const e of this.enemies) {
      if (e.dead && (e.deadT || 0) > 0.6) continue;
      const d = e.d, dx = e.x - eye[0], dz = e.z - eye[2]; if (dx * dx + dz * dz > 260 * 260) continue;
      const deadK = e.dead ? clamp(1 - ((e.deadT || 0) - 0.2) / 0.5, 0, 1) : 1;
      if (d.static) {
        // 巨炮炮台主体在 props 中；这里只绘制血条相关/受击闪烁——炮塔沿用 passTurret，不重复画
        continue;
      }
      const gy = this.gy(e.x, e.z) + (e.height || 0) + (e.d.fly || 0 ? 0 : 0);
      const bob = d.fly ? 0 : Math.abs(Math.sin(e.t * 7 + e.bob)) * 0.1 * (Math.hypot(e.vx || 0, e.vz || 0) > 0 ? 1 : 0.3);
      let y = gy + bob; if (d.fly) y = this.gy(e.x, e.z) + (e.height || d.fly) + Math.sin(e.t * 2 + e.bob) * 0.5;
      // 潜沙：只露背鳍
      if (d.ai === 'shark' && (e.state === 'dive' || (e.state === 'swim' && e.height < -0.2))) {
        const finY = this.gy(e.x, e.z) + Math.max(-0.1, e.height + 0.6);
        const sw = Math.sin(e.t * 5) * 0.12; M4.trs(M, [e.x, finY, e.z], e.yaw, 0.0, sw, 2.3, 2.3, 2.3); GLR.draw(e.mesh.fin || e.mesh.body, M, { flash: e.flash > 0 ? 0.6 : 0, noShadow: true });
        if (e.state === 'swim') { for (let k = 0; k < 3; k++) Part.list.push({ x: e.x + rr(-1.4, 1.4) - Math.sin(e.yaw) * rr(1, 5), y: this.gy(e.x, e.z) + 0.35, z: e.z + rr(-1.4, 1.4) - Math.cos(e.yaw) * rr(1, 5), vx: rr(-1, 1), vy: rr(0.6, 1.6), vz: rr(-1, 1), life: 0.9, max: 0.9, size: rr(0.5, 1.1), col: [0.85, 0.66, 0.42], grav: -0.2, drag: 1.4, alpha: 0.42, a0: 0.42, fadeIn: 0, grow: 1.1, streak: 0, bounce: 0, glow: 0 }); }
        continue;
      }
      const tilt = d.ai === 'mane' ? 0 : 0;
      M4.trs(M, [e.x, y, e.z], e.yaw + (d.fly ? Math.sin(e.t * 0.7) * 0.1 : 0), d.fly ? 0 : -0.05 * Math.sin(e.t * 3 + e.bob), Math.sin(e.t * 4 + e.bob) * 0.04 * (d.ai === 'melee' ? 1 : 0.4), e.scale * deadK, e.scale * deadK, e.scale * deadK);
      const opt = { flash: e.flash > 0 ? Math.min(0.7, e.flash * 2.6) : 0, alpha: undefined };
      if (d.ai === 'crab' && e.st.closed) opt.tint = [0.55, 0.62, 0.85];
      if (e.mesh.turret) {
        // 分件敌人：车体 + 炮塔
        GLR.draw(e.mesh.body, M, opt);
        M4.trs(MATX2, [e.x, y, e.z], e.yaw, 0, 0, e.scale * deadK);
        GLR.draw(e.mesh.turret, MATX2, opt);
      } else GLR.draw(e.mesh.body, M, opt);
    }
  },
  drawShadowEnemies() {
    const eye = GLR.cam.eye, M = MATX;
    for (const e of this.enemies) {
      if (e.dead || e.d.static) continue; const dx = e.x - eye[0], dz = e.z - eye[2]; if (dx * dx + dz * dz > 110 * 110) continue;
      if (e.d.ai === 'shark' && (e.state === 'dive' || e.height < -0.2)) continue;
      M4.trs(M, [e.x, World.heightAt(e.x, e.z) + (e.d.fly ? 0 : (e.height || 0)), e.z], e.yaw, 0, 0, e.scale); GLR.drawShadowMesh(e.mesh.body, M);
      if (e.mesh.turret) { M4.trs(MATX2, [e.x, World.heightAt(e.x, e.z), e.z], e.yaw, 0, 0, e.scale); GLR.drawShadowMesh(e.mesh.turret, MATX2); }
    }
  },
  /* 世界空间的进度条 / Boss 血条由 HUD 画 */
  drawProjectiles() {
    // 弹体本身用粒子绘制（发光球 + 拖尾）
    for (const p of this.projectiles) {
      Part.list.push({ x: p.x, y: p.y, z: p.z, vx: p.vx * 0.03, vy: p.vy * 0.03, vz: p.vz * 0.03, life: 1, max: 1, size: p.size, col: [p.col[0] * 2.2, p.col[1] * 2.2, p.col[2] * 2.2], grav: 0, drag: 0, alpha: 1, a0: 1, fadeIn: 0, grow: 0, streak: 0.05, bounce: 0, glow: 1 });
      if (p.kind === 'rocket') Part.list.push({ x: p.x, y: p.y, z: p.z, vx: p.vx * 0.02, vy: p.vy * 0.02, vz: p.vz * 0.02, life: 1, max: 1, size: p.size * 0.9, col: [1.6, 0.9, 0.4], grav: 0, drag: 0, alpha: 1, a0: 1, fadeIn: 0, grow: 0, streak: 0, bounce: 0, glow: 1 });
    }
  },
};
const MATX = new Float32Array(16), MATX2 = new Float32Array(16);

/* 敌人网格工厂（带分件） */
function makeEnemyMesh(id) {
  const kind = ({ ant: 'ant', cactus: 'cactus', drone: 'drone', biker: 'biker', spg: 'spg', acar: 'acar', rat: 'rat', slime: 'slime' })[id];
  if (kind) {
    const o = makeEnemy(kind);
    if (o.rotor) { const b = { body: o.rotor.build(), blades: o.blades }; return b; }
    if (o.turret && o.gun) { return { body: o.turret, turret: o.gun }; }
    if (o.turret) { return { body: o.turret, turret: null }; }
    return { body: o.body.build() };
  }
  if (id === 'crab') return { body: makeCrab().build() };
  if (id === 'cannon') return { body: makeCannonTower().build() };
  if (id === 'shark') { const s = makeShark(); return { body: s.body.build(), fin: s.fin.build() }; }
  if (id === 'mane') { const s = makeMane(); return { body: s.body.build(), turret: s.turret.build(), track: s.track.build() }; }
  return { body: new MB().build() };
}
/* 铁甲巨蟹 */
function makeCrab() {
  const b = new MB(), S = C('#7a8a9a'), S2 = C('#4a5a6a'), S3 = C('#a8b8c8'), R = C('#c8301c'), K = C('#141418'), CL = C('#8a4a3a');
  // 壳
  b.sph(0, 1.0, -0.4, 2.3, 1.15, 1.9, 12, 7, S, { col2: S2, spec: .55 });
  b.sph(0, 1.25, -0.5, 1.8, 0.9, 1.5, 10, 5, S3, { col2: S, spec: .6 });
  // 壳上的尖刺 / 铆钉
  for (let i = 0; i < 9; i++) { const a = i * 0.7, x = Math.cos(a) * 1.3, z = -0.5 + Math.sin(a) * 1.2; b.cyl(x, 1.9, z, x * 1.25, 2.7, z - 0.1, 0.22, 0.03, 6, S2, { spec: .5 }); }
  for (let i = 0; i < 10; i++) { const a = i / 10 * TAU; b.box(Math.cos(a) * 1.7, 0.75, -0.4 + Math.sin(a) * 1.4, 0.22, 0.16, 0.22, R, { emit: .3 }); }
  // 眼睛（红）
  for (const sx of [-1, 1]) { b.cyl(sx * 0.55, 1.2, 1.25, sx * 0.55, 1.65, 1.6, 0.16, 0.13, 7, S2, {}); b.sph(sx * 0.55, 1.7, 1.65, 0.15, 0.15, 0.15, 7, 4, R, { emit: 1 }); }
  // 大钳：左右各一，前伸
  for (const sx of [-1, 1]) {
    b.cyl(sx * 1.6, 0.9, 0.8, sx * 2.6, 0.7, 2.2, 0.34, 0.3, 8, CL, { spec: .3 });
    b.sph(sx * 3.0, 0.85, 2.9, 0.85, 0.55, 1.15, 9, 6, CL, { col2: C('#5a2e24'), spec: .4 });
    b.sph(sx * 2.5, 0.9, 3.8, 0.42, 0.3, 0.95, 8, 5, C('#a05a44'), { spec: .4 });  // 可动钳指
    b.box(sx * 2.55, 1.15, 3.3, 0.8, 0.14, 0.5, S2, { spec: .5 });
  }
  // 腿（每侧 3 条装甲腿）
  for (const sx of [-1, 1]) for (let i = 0; i < 3; i++) { const z = 0.5 - i * 0.75; b.cyl(sx * 1.9, 0.8, z, sx * 2.9, 1.15, z + 0.2, 0.16, 0.12, 6, S2, {}); b.cyl(sx * 2.9, 1.15, z + 0.2, sx * 3.4, 0.05, z + 0.35, 0.13, 0.05, 6, K, {}); }
  // 口器
  b.box(0, 0.55, 1.35, 0.9, 0.3, 0.3, K, {}); for (const sx of [-1, 1]) b.cyl(sx * 0.3, 0.5, 1.45, sx * 0.45, 0.4, 1.95, 0.08, 0.02, 5, C('#d8c8a0'), {});
  return b;
}
function makeCannonTower() { const b = new MB(); b.box(0, 2, 0, 4, 4, 4, C('#55585e'), {}); return b; }
/* 沙鲨 */
function makeShark() {
  const S = C('#b88a5a'), S2 = C('#8a6a46'), B = C('#e8dcc0'), K = C('#1a1418'), R = C('#c83020'), M = C('#5a5652');
  const b = new MB();
  // 身体：纺锤形（分段球体）
  b.sph(0, 0, 1.6, 1.5, 1.4, 2.2, 12, 8, S, { col2: S2, spec: .3 });
  b.sph(0, 0.1, -1.2, 1.9, 1.7, 2.6, 12, 8, S, { col2: S2, spec: .3 });
  b.sph(0, 0.0, -3.4, 1.2, 1.1, 1.8, 10, 7, S2, { col2: S, spec: .3 });
  // 腹部白
  b.sph(0, -0.45, 0.2, 1.55, 1.15, 3.8, 10, 6, B, { col2: S2, spec: .2 });
  // 背鳍
  b.face([0, 1.5, 1.4], [0, 1.5, -1.6], [0, 4.4, -1.0], [0, 4.4, -1.0], S2, .3, 0); b.face([0, 1.5, -1.6], [0, 1.5, 1.4], [0, 4.4, -1.0], [0, 4.4, -1.0], S2, .3, 0);
  b.face([0.5, 1.4, 0.6], [0.5, 1.4, -1.6], [0.5, 3.6, -1.3], [0.5, 3.6, -1.3], S, .3, 0); b.face([-0.5, 1.4, -1.6], [-0.5, 1.4, 0.6], [-0.5, 3.6, -1.3], [-0.5, 3.6, -1.3], S, .3, 0);
  // 头：扁吻
  b.sph(0, 0.05, 3.6, 1.25, 0.75, 1.5, 10, 6, S, { col2: S2, spec: .35 });
  b.box(0, -0.1, 4.9, 1.5, 0.45, 0.9, S2, { spec: .3 });
  // 嘴：张开的下颚 + 牙
  b.box(0, -0.62, 4.2, 1.9, 0.32, 2.0, B, { spec: .2 });
  for (let i = 0; i < 7; i++) { const x = -0.75 + i * 0.25; b.cyl(x, -0.05, 5.0 - (i % 2) * 0.35, x, -0.42, 5.0 - (i % 2) * 0.35, 0.09, 0.02, 5, C('#fff8e8'), {}); b.cyl(x, -0.42, 4.4 - (i % 2) * 0.3, x, -0.05, 4.4 - (i % 2) * 0.3, 0.085, 0.02, 5, C('#fff8e8'), {}); }
  // 眼
  for (const sx of [-1, 1]) { b.sph(sx * 0.95, 0.55, 3.3, 0.22, 0.22, 0.22, 7, 4, R, { emit: 1 }); b.box(sx * 0.95, 0.72, 3.3, 0.4, 0.1, 0.3, K, {}); }
  // 鳃裂（金属机械改造）
  for (const sx of [-1, 1]) for (let i = 0; i < 3; i++) b.box(sx * 1.42, 0.05, 1.6 - i * 0.5, 0.16, 0.7, 0.18, M, { spec: .6 });
  // 胸鳍 / 尾
  for (const sx of [-1, 1]) { b.face([sx * 1.2, -0.3, 1.2], [sx * 1.2, -0.3, 0.2], [sx * 3.6, -0.9, -0.4], [sx * 3.6, -0.9, -0.4], S2, .2, 0); b.face([sx * 1.2, -0.3, 0.2], [sx * 1.2, -0.3, 1.2], [sx * 3.6, -0.9, -0.4], [sx * 3.6, -0.9, -0.4], S2, .2, 0); }
  b.sph(0, 0, -5.2, 0.5, 0.6, 1.2, 8, 5, S2, { spec: .3 });
  b.face([0, 0.6, -5.4], [0, 0.4, -7.6], [0, 2.6, -7.2], [0, 2.6, -7.2], S2, .3, 0); b.face([0, 0.4, -7.6], [0, 0.6, -5.4], [0, 2.6, -7.2], [0, 2.6, -7.2], S2, .3, 0);
  // 背鳍（独立件，用于潜沙时只露鳍）
  const fin = new MB(); const FC = C('#3a302c'); fin.face([0, 0, 1.6], [0, 0, -1.5], [0, 3.6, -0.9], [0, 3.6, -0.9], FC, .3, 0); fin.face([0, 0, -1.5], [0, 0, 1.6], [0, 3.6, -0.9], [0, 3.6, -0.9], mul3(FC, 1.5), .3, 0); fin.face([0.05, 0, 1.5], [0.05, 0, -1.4], [0.05, 3.4, -0.9], [0.05, 3.4, -0.9], mul3(FC, 1.3), .3, 0); fin.box(0, 0.05, 0, 0.3, 0.35, 3.0, R, { emit: .4 });
  return { body: b, fin };
}
/* 黑鬃的重战车（黑色，比红狼的大一圈，双联机炮） */
function makeMane() {
  const B = C('#1c1c22'), B2 = C('#2e2e38'), B3 = C('#44444e'), S = C('#7a808c'), R = C('#b02018'), D = C('#101014');
  const b = new MB(), t = new MB(), tr = new MB();
  // 底盘 & 车体
  b.box(0, 0.6, 0, 2.1, 0.7, 4.4, D, { spec: .2 });
  b.box(0, 1.35, -0.2, 2.5, 0.9, 4.2, B, { spec: .55, top: B2, taper: .25 });
  b.box(0, 1.0, 2.0, 2.0, 0.55, 0.7, B2, { spec: .5 });
  // 推土铲（前）
  b.box(0, 0.62, 2.6, 3.0, 0.9, 0.25, S, { spec: .6 }); for (let i = -2; i <= 2; i++) b.box(i * 0.62, 0.55, 2.76, 0.14, 1.0, 0.18, B3, { spec: .5 });
  // 侧裙 + 红色危险条纹
  for (const sx of [-1, 1]) { b.box(sx * 1.5, 1.35, -0.1, 0.36, 0.22, 4.6, B2, { top: B3 }); b.box(sx * 1.27, 1.3, 0.2, 0.05, 0.16, 2.4, R, { spec: .3 }); b.box(sx * 1.27, 1.3, -1.5, 0.05, 0.3, 0.5, R, { spec: .3 }); }
  // 车灯（红）
  for (const sx of [-1, 1]) b.box(sx * 0.8, 1.05, 2.4, 0.34, 0.2, 0.14, C('#ff3020'), { emit: 1 });
  // 后部：双烟囱
  for (const sx of [-1, 1]) b.cyl(sx * 0.7, 1.7, -2.2, sx * 0.7, 2.6, -2.45, 0.12, 0.1, 8, B3, { spec: .6 });
  // 履带
  for (const sx of [-1, 1]) { tr.box(sx * 1.42, 0.62, -0.05, 0.52, 1.1, 4.9, D, { spec: .15 }); for (let i = 0; i < 14; i++) tr.box(sx * 1.42, 1.19, -2.3 + i * 0.36, 0.54, 0.06, 0.2, B3, {}); for (let i = 0; i < 6; i++) tr.cyl(sx * 1.7, 0.5, -1.8 + i * 0.72, sx * 1.82, 0.5, -1.8 + i * 0.72, 0.36, 0.28, 12, B2, { spec: .5 }); tr.box(sx * 1.7, 1.08, 0, 0.08, 0.24, 4.2, B2, { spec: .4 }); }
  // 炮塔：巨大低矮
  t.cyl(0, 0, 0, 0, 0.1, 0, 0.95, 1.0, 16, D, { spec: .3 }); t.cyl(0, 0.1, 0, 0, 0.62, 0, 1.0, 0.78, 9, B, { spec: .6, colB: B2, flat: 1 }); t.cyl(0, 0.62, 0, 0, 0.72, 0, 0.78, 0.6, 9, B3, { spec: .6 });
  t.box(0, 0.52, 0.82, 0.95, 0.52, 0.42, B2, { spec: .55 }); // 炮盾
  // 主炮 155mm
  t.cyl(0, 0.5, 0.9, 0, 0.58, 3.6, 0.17, 0.13, 10, C('#2e3038'), { spec: .7 }); t.cyl(0, 0.58, 3.6, 0, 0.6, 4.1, 0.16, 0.2, 10, C('#3a3c44'), { spec: .7 }); t.cyl(0, 0.6, 2.4, 0, 0.58, 2.65, 0.2, 0.2, 10, C('#44464e'), { spec: .8 });
  // 双联机炮（炮塔两侧）
  for (const sx of [-1, 1]) { t.box(sx * 0.86, 0.5, 0.2, 0.34, 0.34, 0.6, B2, { spec: .5 }); t.cyl(sx * 0.86, 0.5, 0.4, sx * 0.86, 0.5, 1.5, 0.07, 0.05, 8, S, { spec: .8 }); t.cyl(sx * 0.86, 0.38, 0.4, sx * 0.86, 0.38, 1.4, 0.06, 0.045, 8, S, { spec: .8 }); }
  // 车长塔 & 红旗/天线
  t.cyl(-0.2, 0.72, -0.3, -0.2, 0.98, -0.3, 0.3, 0.27, 10, B2, { spec: .5 }); t.cyl(0.6, 0.7, -0.5, 0.7, 2.8, -0.7, 0.03, 0.015, 5, S, { spec: .8, cap: false });
  t.box(0.7, 2.5, -0.9, 0.02, 0.5, 0.8, R, { spec: .2 });
  // 炮塔上的尖锐刺 / 徽记
  for (const sx of [-1, 1]) t.cyl(sx * 0.55, 0.6, -0.6, sx * 0.75, 1.2, -0.75, 0.07, 0.02, 5, B3, { spec: .6 });
  return { body: b, turret: t, track: tr };
}

/* 爆炸特效（粒子 + 冲击波环 + 烟柱） */
function boomFx(x, y, z, big, col, quiet) {
  col = col || [1, 0.65, 0.3]; big = big || 1;
  const n = Math.round(14 * big + 6);
  for (let i = 0; i < n; i++) { const a = rnd() * TAU, e = rnd() * 1.3, s = rr(3, 12) * Math.sqrt(big); Part.spawn(x, y, z, Math.cos(a) * Math.cos(e) * s, Math.sin(e) * s + 2 * big, Math.sin(a) * Math.cos(e) * s, rr(0.25, 0.7) * (0.7 + big * 0.2), rr(0.18, 0.5) * (0.7 + big * 0.3), [col[0] * 1.2, col[1] * rr(0.8, 1.2), col[2] * rr(0.6, 1.2)], { grav: 6, drag: 1.6, glow: 1, grow: 0.6, streak: rr(0, 0.035) }); }
  // 烟
  for (let i = 0; i < n * 0.7; i++) { const a = rnd() * TAU, s = rr(0.5, 4) * big; Part.spawn(x + rr(-0.5, 0.5) * big, y + rr(0, 1) * big, z + rr(-0.5, 0.5) * big, Math.cos(a) * s, rr(1.5, 4.5) * big, Math.sin(a) * s, rr(0.8, 1.8) * (0.6 + big * 0.25), rr(0.5, 1.0) * (0.5 + big * 0.4), [0.16, 0.14, 0.13], { grav: -0.8, drag: 1.4, grow: 1.8 * big, a0: 0.5, fadeIn: 0.05 }); }
  // 火花
  for (let i = 0; i < n * 0.8; i++) { const a = rnd() * TAU, s = rr(6, 18) * Math.sqrt(big); Part.spawn(x, y, z, Math.cos(a) * s, rr(2, 12) * big, Math.sin(a) * s, rr(0.3, 0.8), rr(0.05, 0.1), [1, 0.85, 0.5], { grav: 12, drag: 0.8, glow: 1, streak: 0.035 }); }
  // 冲击波：一圈沿地面的光点
  const N = 16 + Math.round(big * 8), R = 1.2 * big;
  for (let i = 0; i < N; i++) { const a = i / N * TAU, sx = x + Math.cos(a) * R, sz = z + Math.sin(a) * R; Part.spawn(sx, y, sz, Math.cos(a) * 16 * Math.sqrt(big), 0.3, Math.sin(a) * 16 * Math.sqrt(big), 0.35, 0.22, [col[0], col[1] * 0.8, col[2] * 0.6], { grav: 0, drag: 3, glow: 1, a0: 0.7 }); }
  void quiet;
}

/* 飘字（DOM-free：用粒子 + UI 层太麻烦；直接作为粒子列表旁的文字层） */
const Num = {
  list: [],
  spawn(x, y, z, text, col, scale, o) { this.list.push({ x, y, z, text: String(text), col: col || '#fff', scale: scale || 1, t: 0, life: (o && o.life) || 1.1, vy: 2.4, vx: rr(-0.6, 0.6), vz: rr(-0.6, 0.6) }); if (this.list.length > 30) this.list.shift(); },
  update(dt) { for (const n of this.list) { n.t += dt; n.y += n.vy * dt; n.vy *= Math.exp(-1.8 * dt); n.x += n.vx * dt; n.z += n.vz * dt; } this.list = this.list.filter(n => n.t < n.life); },
  draw(project) {
    // project(world) → {x,y,vis} 屏幕坐标；由 HUD 层调用
    for (const n of this.list) { const p = project(n.x, n.y, n.z); if (!p.vis) continue; const k = n.t / n.life, a = k < 0.1 ? k / 0.1 : k > 0.65 ? (1 - k) / 0.35 : 1; const sc = n.scale * (k < 0.12 ? 0.6 + k / 0.12 * 0.4 : 1); p.ctx.globalAlpha = clamp(a, 0, 1); UI.text(p.ctx, n.text, p.x, p.y, { size: 30 * sc, bold: true, align: 'center', col: n.col, stroke: 'rgba(10,6,6,.92)', sw: 6 }); p.ctx.globalAlpha = 1; }
  },
  clear() { this.list.length = 0; },
};
