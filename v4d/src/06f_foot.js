/* =====================================================================
 *  06f 徒步模式（乘降）：按 F 下车 / 上车。真实的红狼在 3D 世界里行走：
 *       - 参考 GTA5 / GTA6 的徒步操作：
 *           下车默认空手：没有任何准星。按住鼠标左键拖动转视角（拖动时不显示准星），右键不作用。
 *           按 G 掏枪 / 收枪（GTA：长按/点按 L1·LB 收枪）：
 *             掏枪后进入 GTA 式「自由瞄准」视角 —— 点击画面锁定鼠标指针（光标隐藏、准星居中），
 *             直接移动鼠标即可转视角；Esc（或再次按 G 收枪）释放鼠标。
 *             待机 / 行走时端枪（Pistol_Idle_Loop），准星在屏幕中心。
 *             按住右键 = 瞄准（GTA 的 L2/LT）：举枪瞄准姿势 + 镜头拉近越肩 + 视野收窄 + 准星收紧 + 移速放慢。
 *             左键 = 开火（GTA 的 R2/RT）：单发武器点射、连发武器按住连射，带后坐动作与枪口焰。
 *           浏览器不支持指针锁定时自动退化为「掏枪后移动鼠标转视角」，不影响游玩。
 *       - WASD 行走（相对镜头），Shift 奔跑，E 互动（对话 / 进门 / 开宝箱 / 路牌 / 上战车）
 *       - 门洞与室内地板真实可走（World.interiorAt / walkHeight），墙、树、石头、建筑都有碰撞
 * ===================================================================== */
const Foot = {
  active: false, pos: [0, 0, 0], yaw: 0, vy: 0, camYaw: 0, camPitch: -0.2, camDist: 5.6, cam: null, look: null,
  anim: 0, moving: false, speed: 0, stepT: 0, cur: null, label: '', saved: null, camD: 5.6,
  sens: 0.0024, pitchMin: -0.9, pitchMax: 0.6,
  armed: false, aiming: false, firing: false, fireCd: 0, shootT: 0, kick: 0, fovS: 58, animRate: 1, rifle: null, locked: false, freeLook: false,
  canEnter() { return Game.mode === 'drive'; },
  /* 鼠标视角：dx 向右为正、dy 向下为正；鼠标右移 → 视线右转（camYaw 减小），下移 → 低头（camPitch 减小） */
  turn(dx, dy) {
    if (dx) this.camYaw -= dx * this.sens;
    if (dy) this.camPitch = clamp(this.camPitch - dy * this.sens, this.pitchMin, this.pitchMax);
  },
  /* 指针锁定的浏览器实现：优先 canvas.requestPointerLock()（老版返回 undefined、新版返回 Promise），失败则回退到自由视角 */
  _lockPointer() {
    const cv = (GLR && GLR.canvas) || $('gl'); if (!cv || !cv.requestPointerLock || document.pointerLockElement) return;
    try { const r = cv.requestPointerLock(); if (r && typeof r.catch === 'function') r.catch(() => { this.freeLook = true; }); } catch (e) { this.freeLook = true; }
  },
  _unlockPointer() { try { if (document.pointerLockElement && document.exitPointerLock) document.exitPointerLock(); } catch (e) { } this.freeLook = false; },
  _setCursor() {
    const c = (this.active && this.armed && !UI.busy() && !Game.scriptBusy && (this.locked || this.freeLook)) ? 'none' : '';
    if (this._cur !== c) { this._cur = c; document.body.style.cursor = c; const cv = (GLR && GLR.canvas) || (typeof $ === 'function' ? $('gl') : null); if (cv) cv.style.cursor = c; }
  },
  /* 掏枪 / 收枪（G） */
  toggleWeapon() {
    this.armed = !this.armed; this.aiming = false; this.fireCd = 0; this.shootT = 0;
    if (this.armed) {
      this.freeLook = false;
      this._lockPointer();
      Snd.sfx('cur'); UI.toastMsg('掏枪 · ' + WPN[G.hero.wpn].n, '移动鼠标 瞄准 · 按住右键 瞄准 · 左键 开火 · G 收枪', '#ffe0a0', 2.8);
    } else {
      this._unlockPointer();
      if (document.pointerLockElement) { try { document.exitPointerLock(); } catch (e) { } }
      Snd.sfx('blip'); UI.toastMsg('收枪', '', '#c8c0a0', 1.2);
    }
    this._setCursor();
  },
  /* 下车：在战车左后方着地；若左侧被占则尝试右侧 / 后方 */
  enter() {
    if (!this.canEnter() || !World.buildings) return false;
    const tp = Tank.pos, yaw = Tank.yaw, rx = Math.cos(yaw), rz = -Math.sin(yaw), fx = Math.sin(yaw), fz = Math.cos(yaw);
    const cands = [[tp[0] - rx * 2.9 - fx * 0.6, tp[2] - rz * 2.9 - fz * 0.6], [tp[0] + rx * 2.9 - fx * 0.6, tp[2] + rz * 2.9 - fz * 0.6], [tp[0] - fx * 4.2, tp[2] - fz * 4.2], [tp[0] + rx * 3.6, tp[2] + rz * 3.6]];
    let sp = null;
    for (const c of cands) { const q = [clamp(c[0], 10, World.W - 10), 0, clamp(c[1], 10, World.H - 10)]; World.resolve(q, 0.42); if (Math.hypot(q[0] - c[0], q[2] - c[1]) < 0.4 && (World.interiorAt(q[0], q[2]) || World.drivable(q[0], q[2]))) { sp = q; break; } }
    if (!sp) sp = [tp[0] - rx * 2.9, 0, tp[2] - rz * 2.9];
    this.saved = { pos: tp.slice(), yaw: Tank.yaw }; Tank.speed = 0;
    this.pos = [sp[0], World.walkHeight(sp[0], sp[2]), sp[2]]; this.yaw = yaw; this.camYaw = yaw; this.camPitch = -0.2; this.camD = 5.6; this.camDist = 5.6;
    Game.mode = 'foot'; this.active = true; this.moving = false;
    this.armed = false; this.aiming = false; this.firing = false; this.fireCd = 0; this.shootT = 0; this.kick = 0; this.fovS = 58; this._aimS = 0;
    this.locked = false; this.freeLook = false; this._setCursor();
    if (this.pst) { this.pst.clip = 'idle'; this.pst.prev = null; this.pst.fade = 0; }
    Snd.sfx('door'); UI.toastMsg('已下车', '按住鼠标左键拖动转视角 · G 掏枪 · WASD 行走 · Shift 奔跑 · E 互动 · F 回到战车', '#bfe4ff', 3.4);
    return true;
  },
  /* 上车：走到战车旁边按 F（或用鼠标点 HUD 的 F 提示） */
  exit() {
    if (!this.active) return false;
    this._unlockPointer();
    if (document.pointerLockElement) { try { document.exitPointerLock(); } catch (e) { } }
    this.armed = false; this.aiming = false; this.firing = false; this.fireCd = 0; this.shootT = 0; this.kick = 0; this._aimS = 0; this.locked = false; this.freeLook = false; this._setCursor();
    Game.mode = 'drive'; this.active = false; Tank.camYawT = 0; Tank.camYawS = Tank.yaw; Snd.sfx('door'); UI.toastMsg('回到战车', '', '#bfe4ff', 1.4);
    return true;
  },
  nearTank() { return Math.hypot(this.pos[0] - Tank.pos[0], this.pos[2] - Tank.pos[2]); },
  /* 徒步时能互动的东西（比开车时范围小一些，且要贴近） */
  scan() {
    const p = this.pos; let best = null, bs = 1e9; const fx = Math.sin(this.camYaw), fz = Math.cos(this.camYaw); // 以镜头朝向为准（准星指哪就互动哪）
    const add = (o, r) => { const dx = o.x - p[0], dz = o.z - p[2], dd = Math.hypot(dx, dz); if (dd > r) return; const dot = (dx * fx + dz * fz) / (dd || 1); const s = dd - dot * 0.9 - (o.prio || 0); if (s < bs) { bs = s; best = o; } };
    // 门洞交互点放在门框外侧一点（与碰撞门洞开口严格对齐：门框内侧半宽 0.66 m，角色半径 0.36 m 能走进门洞），
    // 避免站在门洞里时被“战车”提示抢走
    for (const d of World.doors) { const fx = Math.sin(d.ry), fz = Math.cos(d.ry); add({ kind: 'door', x: d.x - fx * 1.4, z: d.z - fz * 1.4, label: '进入' + d.label, ref: d }, 2.9); }
    if (World.caveDoor) add({ kind: 'cave', x: World.caveDoor.x, z: World.caveDoor.z, label: World.caveDoor.label, ref: World.caveDoor }, 4.2);
    if (World.fortGate) add({ kind: 'gate', x: World.fortGate.x, z: World.fortGate.z, label: World.fortGate.open ? '' : '据点铁门', ref: World.fortGate }, 3.4);
    for (const n of (World.npcs || [])) { if (n.hidden || !n.talk) continue; add({ kind: 'npc', x: n.x, z: n.z, label: n.name, ref: n }, 3.0); }
    for (const c of (World.chests || [])) { if (c.taken) continue; add({ kind: 'chest', x: c.x, z: c.z, label: '宝箱', ref: c }, 2.6); }
    for (const s of (World.signs || [])) add({ kind: 'sign', x: s.x, z: s.z, label: '路牌', ref: s }, 2.2);
    if (this.nearTank() < 4.6) add({ kind: 'tank', x: Tank.pos[0], z: Tank.pos[2], label: '登上战车', ref: null, prio: 2.6 }, 9);
    this.cur = best; return best;
  },
  prompt() { const c = this.cur; if (!c || UI.busy() || !c.label) return null; return 'E  ' + c.label; },
  /* 徒步开火：使用主角当前装备的武器（WPN[G.hero.wpn]），沿准星（屏幕中心）射线射击 */
  fire() {
    const id = G.hero.wpn, w = WPN[id]; if (!w) return;
    this.fireCd = w.cd; this.kick = Math.min(0.085, this.kick + (this.aiming ? 0.015 : 0.032) * (w.cd > 0.4 ? 1.5 : 1));
    const lm = wlvMul(lvOf('wpn', id)), p = this.pos, cy = this.yaw, aim = this.aiming;
    const eye = this.cam || [p[0], p[1] + 1.6, p[2]], lk = this.look || [p[0] + Math.sin(this.camYaw) * 4, p[1] + 1.5, p[2] + Math.cos(this.camYaw) * 4];
    const fx = Math.sin(cy), fz = Math.cos(cy);
    const ox = p[0] + fx * 0.55, oy = p[1] + (aim ? 1.36 : 1.22), oz = p[2] + fz * 0.55;
    // 准星落点：沿镜头射线找地面；子弹从枪口射向这个落点（收敛到准星，避免越肩偏移导致弹着点偏左）
    let dx = lk[0] - eye[0], dy = lk[1] - eye[1], dz = lk[2] - eye[2]; const dl = Math.hypot(dx, dy, dz) || 1; dx /= dl; dy /= dl; dz /= dl;
    let T = 45; for (let t = 4; t <= 60; t += 1.5) { if (eye[1] + dy * t < World.walkHeight(eye[0] + dx * t, eye[2] + dz * t) + 0.08) { T = t; break; } }
    const tx = eye[0] + dx * T, ty = eye[1] + dy * T, tz = eye[2] + dz * T;
    let bx = tx - ox, by = ty - oy, bz = tz - oz; const bl = Math.hypot(bx, by, bz) || 1; bx /= bl; by /= bl; bz /= bl;
    const n = w.cnt || 1, isFl = id === 'flamer';
    const sp = (w.spread || 0.02) * (aim ? 0.3 : 1) + (aim ? 0.003 : 0.012);
    const spd = w.spd || 90, life = w.life || 1.0, col = w.col || [1, 0.86, 0.45], bsize = w.bsize || 0.06;
    for (let i = 0; i < n; i++) {
      const sx = bx + rr(-1, 1) * sp, sy = by + rr(-1, 1) * (isFl ? 0.02 : sp * 0.45) + (isFl ? 0.03 : 0), sz = bz + rr(-1, 1) * sp; const sl = Math.hypot(sx, sy, sz) || 1;
      Combat.fireBullet(ox, oy, oz, sx / sl, sy / sl, sz / sl, spd * rr(0.92, 1.08), w.a * lm, { weapon: 'wpn', col, size: bsize, life: life * rr(0.9, 1.1), team: 'p', pierce: w.pierce || 0 });
    }
    // 枪口焰
    for (let i = 0; i < (isFl ? 12 : 4); i++) Part.spawn(ox + fx * 0.4, oy + 0.04, oz + fz * 0.4, fx * rr(2, isFl ? 14 : 6) + rr(-1, 1), rr(0, 1.6) + (isFl ? 0.5 : 0), fz * rr(2, isFl ? 14 : 6) + rr(-1, 1), 0.07 + (isFl ? 0.12 : 0), isFl ? 0.16 : 0.09, col, { glow: 1, grav: isFl ? -1.5 : 0, streak: 0.025 });
    Snd.sfx(w.sfx || 'gun'); lightFlash(w.sfx === 'charge2' ? 0.8 : 0.3, col);
    // 射击动作（Pistol_Shoot 短促后坐，随后回到瞄准 / 端枪待机）
    if (typeof People !== 'undefined' && People.ok()) { if (!this.pst) this.pst = People.state('idle', rnd() * 2); this.pst.clip = 'shoot'; this.pst.t = 0; this.pst.prev = null; this.pst.fade = 0; }
    this.shootT = 0.5;
  },
  update(dt, inp) {
    const p = this.pos, W = World, mm = In3.mouse, uiLock = UI.busy() || Game.scriptBusy;
    // 指针锁定状态同步：
    //  · Esc / 切出窗口 被浏览器解除 → 松手收枪，回到空手（GTA 的「松开瞄准就垂下枪」）
    //  · 打开菜单 / 对话时我们自己 unlock → 保留枪，菜单关闭后自动重新锁定
    const nowLocked = !!document.pointerLockElement;
    if (this.locked && !nowLocked) {
      if (this._unlockForUI) { this._relock = this.armed; }
      else if (this.armed) { this.armed = false; this.aiming = false; this.firing = false; this.freeLook = false; UI.toastMsg('已松开鼠标 · 收枪', '按 G 再次掏枪', '#c8c0a0', 1.6); }
      this._unlockForUI = false;
    }
    if (this.armed && uiLock && nowLocked) { this._unlockForUI = true; try { document.exitPointerLock(); } catch (e) { } }
    if (this._relock && this.armed && !uiLock && !nowLocked) { this._relock = false; this._lockPointer(); }
    if (!this.armed) { this._relock = false; this.freeLook = false; }
    // 指针未锁定（浏览器不支持 / 被拒绝）时：掏枪后移动鼠标即可转视角
    else if (nowLocked) this.freeLook = false;
    else if (!uiLock) this.freeLook = true;
    this.locked = nowLocked; this._setCursor();
    // 掏枪 / 收枪
    if (!inp && !uiLock && In3.hitK('holster')) this.toggleWeapon();
    this.aiming = this.armed && !uiLock && !inp && !!mm.r;
    const dlEdge = mm.dl; mm.dl = false; // 本帧的左键按下沿（只消费一次）
    if (this.fireCd > 0) this.fireCd = Math.max(0, this.fireCd - dt);
    if (this.shootT > 0) this.shootT = Math.max(0, this.shootT - dt);
    this.kick *= Math.exp(-dt * 9);
    if (!uiLock) {
      if (In3.key('camL')) this.camYaw += dt * 2.1; if (In3.key('camR')) this.camYaw -= dt * 2.1;
      // 视角：空手 = 按住鼠标左键拖动旋转；掏枪后 = 自由瞄准（移动鼠标直接转，按住右键瞄准时灵敏度略降）
      if (!inp) {
        if (this.armed) { const k = this.aiming ? 0.72 : 1; this.turn((mm.dx || 0) * k, (mm.dy || 0) * k); }
        else if (mm.l) this.turn(mm.dx || 0, mm.dy || 0);
      }
      if (In3.wheel) { if (!this.aiming) this.camDist = clamp(this.camDist + In3.wheel * 0.6, 1.6, 10); In3.wheel = 0; }
    }
    mm.dx = 0; mm.dy = 0;
    const th = inp ? inp.th : ((In3.key('w') ? 1 : 0) - (In3.key('s') ? 1 : 0)), st = inp ? inp.st : ((In3.key('d') ? 1 : 0) - (In3.key('a') ? 1 : 0));
    const sprint = !!(inp ? inp.boost : In3.key('boost')) && !this.aiming;
    const cy = this.camYaw, fx = Math.sin(cy), fz = Math.cos(cy), rxv = -Math.cos(cy), rzv = Math.sin(cy);
    let mx = fx * th + rxv * st, mz = fz * th + rzv * st; const ml = Math.hypot(mx, mz);
    const spd = this.aiming ? 2.6 : (sprint ? 6.8 : 4.0);
    // 步频倍率：按位移速度 / 动作自然速度缩放骨骼动画，脚步不打滑（慢跑 3.5 m/s、冲刺 4.4 m/s 为动作原始速度）
    this.animRate = sprint ? clamp(spd / 4.4, 0.85, 1.3) : clamp(spd / 3.5, 0.85, 1.3);
    const it = W.interiorAt(p[0], p[2]);
    if (ml > 0.01) { mx /= ml; mz /= ml; }
    this.moving = ml > 0.01; this.speed = this.moving ? spd : 0;
    // 朝向：瞄准时正对镜头方向（左右横移）；掏枪待机也面向镜头；空手行走面向移动方向
    // 掏枪奔跑（未瞄准）时只略微朝镜头修正，否则起步瞬间会原地转身，转身半径太大 → 改为面向移动方向（GTA 里端枪奔跑也是朝移动方向）
    if (this.aiming || (this.armed && !this.moving)) this.yaw += angDiff(this.yaw, this.camYaw) * Math.min(1, dt * 16);
    else if (this.moving) this.yaw += angDiff(this.yaw, Math.atan2(mx, mz)) * Math.min(1, dt * 12);
    const step = spd * dt * (this.moving ? 1 : 0);
    const tryMove = (nx, nz) => {
      const q = [nx, 0, nz]; W.resolve(q, 0.36);
      // 不能走进湖里；室内外过渡：只在门洞处通过（门洞处墙碰撞是关的；室外进室内时室内地板区域没有额外墙）
      const qIt = W.interiorAt(q[0], q[2]);
      if (!qIt && !W.drivable(q[0], q[2]) && !it) return false;
      if (!qIt && W.heightAt(q[0], q[2]) < Water.y + 0.25 && W.inLake(q[0], q[2])) return false;
      // 过渡高度差过大（基础台阶）不允许：室内地板 -> 室外地面 落差 ≤ 0.6m 可跨
      p[0] = q[0]; p[2] = q[2]; return true;
    };
    if (this.moving) {
      const nx = p[0] + mx * step, nz = p[2] + mz * step;
      // 分轴滑动：先整体尝试，再 x / z 单轴
      if (!tryMove(nx, nz)) { if (!tryMove(nx, p[2])) tryMove(p[0], nz); }
    }
    const gy = W.walkHeight(p[0], p[2]);
    p[1] += (gy - p[1]) * Math.min(1, dt * 18);
    // 走路摆动 + 脚步声
    if (this.moving) { this.anim += dt * spd * 2.3; this.stepT -= dt * spd; if (this.stepT <= 0) { this.stepT = 1.9; if (Snd.sfx && GLR.time > 0 && !inp) { try { Snd.sfx('blip'); } catch (e) { } } } }
    else this.anim *= Math.exp(-8 * dt);
    // 开火（掏枪后：左键；连发武器可按住连射，单发武器每次点击一发）
    const autoW = /^(smg|flamer|gatling|rifle|plasma)$/.test(G.hero.wpn);
    const held = !inp && !uiLock && this.armed && (mm.l || In3.key('fire'));
    const edge = !inp && !uiLock && this.armed && (dlEdge || In3.hitK('fire'));
    const wantFire = autoW ? (held || edge) : edge;
    this.firing = !!wantFire;
    if (wantFire && this.fireCd <= 0) this.fire();
    // 骨骼动画状态：空手 待机/慢跑/冲刺；掏枪后 端枪待机(aim)/慢跑/冲刺；瞄准 举枪(aim)；开火 后坐(shoot)
    if (typeof People !== 'undefined' && People.ok()) {
      if (!this.pst) this.pst = People.state('idle', rnd() * 2);
      const ws = this.pst;
      if (this.shootT > 0 && ws.clip === 'shoot') People.advance(ws, 'shoot', dt, 1.3);
      else {
        const want = this.aiming ? 'aim' : (this.moving ? (sprint ? 'sprint' : 'run') : (this.armed ? 'aim' : 'idle'));
        People.advance(ws, want, dt, (want === 'run' || want === 'sprint') ? this.animRate : 1);
      }
    }
    // 互动
    if (!uiLock) this.scan(); else this.cur = null;
    if (!inp && In3.hitK('e') && !uiLock) this.interact();
    if (!inp && In3.hitK('upg') && !uiLock && this.nearTank() < 5.2) this.exit();
    this.updateCam(dt);
  },
  interact() {
    const c = this.cur; if (!c) return;
    if (c.kind === 'tank') return this.exit();
    if (c.kind === 'door') { this.exit(); return Game.useDoor(c.ref); }
    if (c.kind === 'cave') { this.exit(); return CaveEnter ? CaveEnter() : Cave.enter(); }
    if (c.kind === 'gate') { return Game.useGate(); }
    if (c.kind === 'npc') { Snd.sfx('ok'); return runScript(c.ref.talk, c.ref); }
    if (c.kind === 'chest') { Snd.sfx('ok'); return Game.openChest(c.ref); }
    if (c.kind === 'sign') { Snd.sfx('ok'); return runScript(c.ref.talk, c.ref); }
  },
  updateCam(dt) {
    const p = this.pos, W = World, cy = this.camYaw, aim = this.aiming;
    const cp = clamp(this.camPitch + this.kick, this.pitchMin, this.pitchMax);
    const fx = Math.sin(cy), fz = Math.cos(cy), rxv = -Math.cos(cy), rzv = Math.sin(cy);
    const here = W.interiorAt(p[0], p[2]), indoor = !!here;
    // 视线方向（含俯仰，pitch>0 抬头看天 / <0 低头看地）；镜头沿视线反向退到肩后，画面中心即准星指向
    const cq = Math.cos(cp), sn = Math.sin(cp), dx = fx * cq, dy = sn, dz = fz * cq;
    const px = p[0], pz = p[2];
    // 瞄准时：镜头贴近右肩、视野拉近（GTA 式越肩瞄准）；空手 / 端枪：正常越肩
    // 肩宽/距离/俯仰枢轴都做平滑过渡，避免按住右键瞄准的一瞬间镜头瞬移
    this._aimS = damp(this._aimS || 0, aim ? 1 : 0, 12, dt); const ak = this._aimS;
    const sh = (indoor ? 0.32 : 0.55) + (0.74 - (indoor ? 0.32 : 0.55)) * ak, minD = indoor ? 1.05 : 0.9;
    const base = (indoor ? Math.max(this.camDist, 3.0) : this.camDist) * (1 - ak) + clamp(this.camDist * 0.5, 1.5, 2.9) * ak;
    const py = p[1] + 1.52 - 0.08 * ak, wantD = base, pivot = 0.35;
    const tx = px - dx * wantD + rxv * sh, tz = pz - dz * wantD + rzv * sh, ty = py - dy * wantD;
    let hit = false;
    if (here) { const tt = W.interiorAt(tx, tz); if (!tt || tt.b !== here.b) hit = true; else if (ty > here.b.y + here.b.h - 0.25 || ty < here.floorY + 0.3) hit = true; }
    else { const q = [tx, 0, tz]; W.resolve(q, 0.26); if (Math.hypot(q[0] - tx, q[2] - tz) > 0.1) hit = true; else if (ty < W.heightAt(tx, tz) + 0.35) hit = true; }
    const wantD2 = hit ? clamp(wantD - pivot, minD, wantD) : wantD;
    this.camD = wantD2 < this.camD ? wantD2 : this.camD + (wantD2 - this.camD) * Math.min(1, dt * 6);
    let ex = px - dx * this.camD + rxv * sh, ey = py - dy * this.camD, ez = pz - dz * this.camD + rzv * sh;
    if (indoor) { const ceil = here.b.y + here.b.h - 0.3; if (ey > ceil) ey = ceil; ey = Math.max(ey, here.floorY + 0.5); }
    else { const gmin = W.heightAt(ex, ez) + 0.4; if (ey < gmin) ey = gmin; }
    this.cam = [ex, ey, ez]; this.look = [px + dx * 4, py + dy * 4, pz + dz * 4];
    this.fovS = damp(this.fovS || 58, aim ? 44 : 58, 14, dt);
  },
  camGet() { return { eye: this.cam || [this.pos[0], this.pos[1] + 2.4, this.pos[2] + 5], look: this.look || [this.pos[0], this.pos[1] + 1.5, this.pos[2]], fov: this.fovS || 58, near: 0.15, far: 900, shake: (Tank.camShake || 0) * 0.3 }; },
  lightPos() { const p = this.pos, it = World.interiorAt(p[0], p[2]); return it ? [it.b.x, it.b.y + it.b.h - 1.1, it.b.z, 9.5] : [p[0], p[1] + 2.3, p[2], 5.5]; },
  draw() {
    const R = GLR, p = this.pos, M = Foot._m || (Foot._m = new Float32Array(16));
    R.updateSunScreen();
    if (typeof People !== 'undefined' && People.ok()) {
      if (!this.pst) this.pst = People.state('idle', rnd() * 2);
      People.draw(People.LOOKS.wolf, p[0], p[1], p[2], this.yaw, this.pst, {});
      if (this.armed) {
        // 掏枪后绘制步枪：瞄准 / 端枪待机时端在胸前（双手持枪位），奔跑时斜挎在身侧
        if (!this.rifle) this.rifle = ensureMesh('rifle', makeRifle);
        const rk = this.shootT > 0 ? 1 : 0, hold = this.aiming || this.shootT > 0 || !this.moving;
        const baseR = M4.trs(Foot._r0 || (Foot._r0 = new Float32Array(16)), [p[0], p[1], p[2]], this.yaw, 0, 0, 1);
        // 骨骼模型面朝 +z 时右手在 -x 一侧（People 模型左右手与局部 x 反向），枪身挂在右肩前方、瞄准时随双手高度
        M4.trs(Foot._r1 || (Foot._r1 = new Float32Array(16)), hold ? [-0.11, 1.31 - rk * 0.02, 0.44] : [-0.24, 1.02, 0.16], hold ? 0.06 : 0.3, hold ? 0.05 : 0.55, 0, 1);
        const tg = M4.mul(Foot._rg || (Foot._rg = new Float32Array(16)), baseR, Foot._r1);
        R.draw(this.rifle, tg, { noShadow: true });
      }
      return;
    }
    if (!this.mesh) { const raw = makePerson(PERSON_DEF.wolf); this.mesh = raw && raw.parts ? raw : { body: raw, parts: null, dims: null }; }
    // 角色：朝镜头前方瞄准方向转身；行走摆动
    const amp = this.moving ? 0.62 * clamp(this.speed / 4.2, 0.8, 1.4) : 0.03;
    const bob = this.moving ? Math.abs(Math.sin(this.anim)) * 0.03 : Math.sin(GLR.time * 1.8) * 0.006;
    drawPerson(M, this.mesh, p[0], p[1] + bob, p[2], this.yaw, this.anim, amp, {});
  },
  shadows() {
    const p = this.pos;
    if (typeof People !== 'undefined' && People.ok()) { if (this.pst) People.drawShadow(People.LOOKS.wolf, p[0], p[1] + 0.01, p[2], this.yaw, this.pst, {}); return; }
    const M = Foot._m2 || (Foot._m2 = new Float32Array(16)); if (!this.mesh) return; M4.trs(M, [p[0], p[1] + 0.01, p[2]], this.yaw, 0, 0, 1); GLR.drawShadowMesh(this.mesh.body, M); for (const k of ['legL', 'legR', 'armL', 'armR']) GLR.drawShadowMesh(this.mesh.parts[k], M);
  },
  hud() { },
};
