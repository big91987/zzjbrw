/* =====================================================================
 *  06 输入 / 粒子 / 玩家战车（驾驶物理 + 相机 + 炮塔瞄准）
 * ===================================================================== */
const $ = id => document.getElementById(id);
const Scr = { cv: null, cx: null, w: 0, h: 0, dpr: 1 };
const Game = { t: 0, dt: 0, paused: false, mode: 'drive', errs: [] };
const In3 = {
  down: {}, hit: {}, mouse: { x: 0, y: 0, l: false, r: false, dl: false, dr: false, drag: 0, moved: 0, dx: 0, dy: 0 },
  key(k) { return !!this.down[k]; }, hitK(k) { return !!this.hit[k]; },
  end() { this.hit = {}; const m = this.mouse; m.dl = false; m.dr = false; m.drag = 0; m.moved = 0; m.dx = 0; m.dy = 0; },
};
const Touch = { active: false, ax: 0, ay: 0 };
const MapK = { KeyW: 'w', ArrowUp: 'w', KeyS: 's', ArrowDown: 's', KeyA: 'a', ArrowLeft: 'a', KeyD: 'd', ArrowRight: 'd', KeyJ: 'fire', KeyK: 'mg', Space: 'se', KeyE: 'e', Tab: 'menu', KeyQ: 'camL', KeyR: 'camR', KeyM: 'mute', KeyC: 'crt', KeyP: 'photo', ShiftLeft: 'boost', ShiftRight: 'boost', Enter: 'confirm', KeyZ: 'confirm', Escape: 'cancel', Backspace: 'cancel', KeyX: 'upg', Digit1: 'wx', KeyF: 'tank', KeyG: 'holster' };

function initInput() {
  addEventListener('keydown', e => {
    Snd.init();
    const k = MapK[e.code];
    if (e.code === 'Tab' || e.code === 'Space' || e.code.startsWith('Arrow')) e.preventDefault();
    if (k) { if (!e.repeat && !In3.down[k]) { In3.down[k] = true; In3.hit[k] = true; } }
    if (Keys3.onKey) Keys3.onKey(e);
  });
  addEventListener('keyup', e => { const k = MapK[e.code]; if (k) In3.down[k] = false; });
  addEventListener('blur', () => { In3.down = {}; In3.mouse.l = In3.mouse.r = false; });
  // 鼠标位移按帧累积（同一帧可能有多条 mousemove）：拖动转视角 / 掏枪后的自由视角都由 Foot 取走并清零
  // 指针锁定时（掏枪后进入 GTA 式自由视角）浏览器把光标钉在中心，此时用 movementX/Y 作为位移
  addEventListener('mousemove', e => {
    GLR.mx = e.clientX; GLR.my = e.clientY; const m = In3.mouse; const locked = !!document.pointerLockElement;
    if (locked) { m.dx += (e.movementX || 0); m.dy += (e.movementY || 0); m.px = e.clientX; m.py = e.clientY; return; }
    if (m.px !== undefined) { m.dx += e.clientX - m.px; m.dy += e.clientY - m.py; }
    m.px = e.clientX; m.py = e.clientY;
  });
  // 指针锁定状态变化（进入 / Esc 解除）：重置位移基准，避免解除瞬间的坐标跳变把镜头甩飞
  document.addEventListener('pointerlockchange', () => { const m = In3.mouse; m.dx = 0; m.dy = 0; m.px = undefined; m.py = undefined; if (!document.pointerLockElement) { m.l = false; m.r = false; } });
  addEventListener('mousedown', e => {
    Snd.init();
    if (UI.busy()) { UI.mousedown(e); return; }
    if (e.button === 0) { In3.mouse.l = true; In3.mouse.dl = true; }
    if (e.button === 2) { In3.mouse.r = true; In3.mouse.dr = true; }
  });
  addEventListener('mouseup', e => { if (e.button === 0) In3.mouse.l = false; if (e.button === 2) In3.mouse.r = false; });
  addEventListener('contextmenu', e => e.preventDefault());
  addEventListener('wheel', e => { In3.wheel = (In3.wheel || 0) + Math.sign(e.deltaY); }, { passive: true });
  const isTouch = ('ontouchstart' in window) || navigator.maxTouchPoints > 0;
  if (isTouch) { document.body.classList.add('touch'); Touch.active = true; }
  const stick = $('stick'), knob = $('knob'); let sid = null, sc = [0, 0];
  stick.addEventListener('pointerdown', e => { sid = e.pointerId; const r = stick.getBoundingClientRect(); sc = [r.left + r.width / 2, r.top + r.height / 2]; try { stick.setPointerCapture(sid); } catch (err) { } Snd.init(); });
  stick.addEventListener('pointermove', e => { if (e.pointerId !== sid) return; let dx = e.clientX - sc[0], dy = e.clientY - sc[1]; const l = Math.hypot(dx, dy), m = 46; if (l > m) { dx *= m / l; dy *= m / l; } Touch.ax = dx / m; Touch.ay = dy / m; knob.style.transform = `translate(${dx}px,${dy}px)`; });
  const endStick = e => { if (e.pointerId !== sid && e.pointerId !== undefined) return; sid = null; Touch.ax = Touch.ay = 0; knob.style.transform = ''; };
  stick.addEventListener('pointerup', endStick); stick.addEventListener('pointercancel', endStick);
  document.querySelectorAll('#pad .btns b').forEach(b => {
    const raw = b.dataset.k, k = raw === 'up' ? 'w' : raw === 'b' ? 'menu' : raw;
    b.addEventListener('pointerdown', e => { e.preventDefault(); Snd.init(); In3.down[k] = true; In3.hit[k] = true; if (raw === 'fire') { In3.mouse.l = true; In3.mouse.dl = true; } if (raw === 'mg') { In3.mouse.r = true; In3.mouse.dr = true; } });
    const up = () => { In3.down[k] = false; if (raw === 'fire') In3.mouse.l = false; if (raw === 'mg') In3.mouse.r = false; };
    for (const ev of ['pointerup', 'pointerleave', 'pointercancel']) b.addEventListener(ev, up);
  });
}
const Keys3 = { onKey: null };

/* ---------- 粒子池 ---------- */
const Part = {
  list: GLR.particles.list,
  spawn(x, y, z, vx, vy, vz, life, size, col, o) {
    if (this.list.length >= 5600) return null;
    o = o || {};
    if (typeof Gfx !== 'undefined' && Gfx.sparse && Gfx.sparse(o)) return null;
    const p = { x, y, z, vx, vy, vz, life, max: life, size, col, grav: o.grav === undefined ? 9.8 : o.grav, drag: o.drag === undefined ? 0.6 : o.drag, alpha: 1, grow: o.grow || 0, fadeIn: o.fadeIn || 0, streak: o.streak || 0, bounce: o.bounce || 0, glow: o.glow || 0, a0: o.a0 === undefined ? 1 : o.a0 };
    if (o.kind) p.kind = o.kind; if (o.stretch) p.stretch = o.stretch; if (o.spin) p.spin = o.spin; if (o.spinV) p.spinV = o.spinV; if (o.turb) p.turb = o.turb; if (o.size1 !== undefined) p.size1 = o.size1; if (o.ground !== undefined) p.ground = o.ground; if (o.rot !== undefined) p.rot = o.rot; if (o.v0) p.v0 = o.v0; if (o.dir) { p.d0 = o.dir; p.v0 = o.v0 || 1; }
    this.list.push(p); return p;
  },
  update(dt) {
    const L = this.list; let n = 0;
    for (let i = 0; i < L.length; i++) {
      const p = L[i]; p.life -= dt; if (p.life <= 0) continue;
      p.vy -= p.grav * dt; const d = Math.exp(-p.drag * dt); p.vx *= d; p.vy *= d; p.vz *= d;
      p.x += p.vx * dt; p.y += p.vy * dt; p.z += p.vz * dt;
      if (p.bounce && p.ground !== undefined && p.y < p.ground) { p.y = p.ground; p.vy = -p.vy * 0.38; p.vx *= 0.72; p.vz *= 0.72; }
      const k = p.life / p.max; p.alpha = (p.fadeIn ? Math.min(1, (1 - k) / p.fadeIn) : (k < 0.4 ? k / 0.4 : 1)) * p.a0;
      if (p.grow) p.size = Math.max(0.001, p.size + p.grow * dt);
      if (p.spin) p.rot = (p.rot || 0) + p.spin * dt * (p.spinV || 1);
      if (p.turb) { const ph = p.born === undefined ? (p.born = Math.random() * 20) : p.born; p.x += Math.sin(ph + FRAME * 0.11) * p.turb * dt * 6; p.z += Math.cos(ph * 1.7 + FRAME * 0.09) * p.turb * dt * 6; }
      L[n++] = p;
    }
    L.length = n;
  },
  burst(x, y, z, n, spd, col, size, life, o) {
    for (let i = 0; i < n; i++) { const a = rnd() * TAU, e = rnd() * 1.4 - 0.2, s = spd * (0.3 + rnd() * 0.7); this.spawn(x, y, z, Math.cos(a) * Math.cos(e) * s, Math.sin(e) * s + ((o && o.up) || 0), Math.sin(a) * Math.cos(e) * s, (life || 0.6) * (0.5 + rnd() * 0.8), size * (0.6 + rnd() * 0.7), col, o); }
  },
};
/* 灯光闪光（爆炸时短暂照亮场景） */
const Lights = { flash: 0, flashCol: [1, 0.7, 0.3], pos: [0, 0, 0] };
function lightFlash(int, col) { Lights.flash = Math.max(Lights.flash, int); if (col) Lights.flashCol = col; }

/* ---------- 玩家战车 ---------- */
const Tank = {
  pos: [100, 0, 352], yaw: 0, speed: 0, pitch: 0, roll: 0, slopePitch: 0, slopeRoll: 0, turretYaw: 0, gunPitch: 0.02, recoil: 0, engine: 0, wheels: 0, bump: 0,
  camYawT: 0, camDist: 12.0, camH: 5.5, camPos: [0, 0, 0], camLook: [0, 0, 0], camShake: 0, aim: [0, 0, 0], aimDist: 20, fp: false,
  throttle: 0, steerIn: 0, roll: 0,
  enterFree: false, active: true,
  reset(x, z, yaw) { this.pos = [x, World.heightAt(x, z), z]; this.yaw = yaw || 0; this.speed = 0; this.camYawT = 0; this.camYawS = this.yaw; this.recoil = 0; this.turretYaw = 0; this.pitch = 0; this.roll = 0; },
  fwd() { return [Math.sin(this.yaw), 0, Math.cos(this.yaw)]; },
  right() { return [-Math.cos(this.yaw), 0, Math.sin(this.yaw)]; },
  update(dt, inp) {
    const W = World, p = this.pos; inp = inp || {};
    const lock = !inp.th && UI.busy();
    const th = inp.th !== undefined ? inp.th : (lock ? 0 : (In3.key('w') ? 1 : 0) - (In3.key('s') ? 1 : 0));
    const st = inp.st !== undefined ? inp.st : (lock ? 0 : (In3.key('d') ? 1 : 0) - (In3.key('a') ? 1 : 0));
    const wantBoost = inp.boost !== undefined ? inp.boost : (!lock && In3.key('boost') && In3.key('w') && th > 0);
    if (G && G.boost <= 0.01) G.boostEmpty = true;
    const boosting = !!wantBoost && G && G.boost > 0 && !G.boostEmpty;
    this.boosting = !!boosting;
    if (G) {
      if (boosting) { G.boost = Math.max(0, G.boost - dt * 30); if (G.boost <= 0) { G.boost = 0; G.boostEmpty = true; G.boostT = 0; } }
      else { G.boost = Math.min(G.boostMax, G.boost + dt * 9); if (G.boostEmpty && G.boost >= G.boostMax * 0.35) G.boostEmpty = false; }
    }
    this.throttle = th; this.steerIn = st;
    const maxF = boosting ? 32 : 20, maxR = -9.5, acc = boosting ? 30 : 12.5, brake = 26;
    if (th > 0) this.speed += acc * Math.min(1, th) * dt * (this.speed < 0 ? 2.4 : 1);
    else if (th < 0) this.speed -= (this.speed > 0 ? brake : acc * 0.8) * Math.min(1, -th) * dt;
    else this.speed *= Math.exp(-1.5 * dt);
    if (Math.abs(this.speed) < 0.04) this.speed = 0;
    const ty = W.typeAt(p[0], p[2]);
    this.onRoad = ty === 2;
    const speedMul = ty === 2 ? 1.1 : ty === 6 ? 0.9 : ty === 3 ? 0.8 : 1;
    // 爬坡只减速：坡越陡越慢（最多慢 38%），不会把人堵死
    const slHere = W.slopeAt(p[0], p[2]);
    const slopeMul = slHere > 0.3 ? 1 - clamp((slHere - 0.3) * 1.25, 0, 0.38) : 1;
    this.speed = clamp(this.speed, maxR, maxF * speedMul * slopeMul);
    const spdAbs = Math.abs(this.speed);
    const turn = clamp(spdAbs / 7, 0.55, 1) * 2.0 * (this.speed < -0.3 ? -1 : 1) * (1 + (boosting ? 0.12 : 0));
    this.yaw -= clamp(st, -1, 1) * turn * dt;
    const fx = Math.sin(this.yaw), fz = Math.cos(this.yaw);
    const R = 1.6, np = [p[0] + fx * this.speed * dt, 0, p[2] + fz * this.speed * dt];
    const ox = np[0], oz = np[2];
    W.resolve(np, R);
    if (!W.drivable(np[0], np[2])) {
      // 被湖岸 / 悬崖挡住：沿等高线（坡度梯度的切线）滑过去，而不是一头撞死
      let slid = false;
      const gx = W.heightAt(np[0] - 1.5, np[2]) - W.heightAt(np[0] + 1.5, np[2]), gz = W.heightAt(np[0], np[2] - 1.5) - W.heightAt(np[0], np[2] + 1.5);
      const gl = Math.hypot(gx, gz);
      const dx0 = np[0] - p[0], dz0 = np[2] - p[2];
      if (gl > 1e-4) {
        const nx = gx / gl, nz = gz / gl;                 // 梯度方向（上坡）
        const dot = dx0 * nx + dz0 * nz;
        if (dot < 0) {                                    // 正在往墙上撞：去掉法向分量
          let tx = dx0 - nx * dot, tz = dz0 - nz * dot; const tl = Math.hypot(tx, tz);
          if (tl > 1e-5) {
            const spend = (Math.hypot(dx0, dz0) - Math.hypot(tx, tz));
            const q = [p[0] + tx, 0, p[2] + tz]; W.resolve(q, R);
            if (W.drivable(q[0], q[2])) { np[0] = q[0]; np[2] = q[2]; this.speed *= clamp(1 - spend / (Math.hypot(dx0, dz0) + 1e-5) * 0.5, 0.55, 1); slid = true; }
          }
        }
      }
      if (!slid) {
        const p1 = [p[0], 0, np[2]], p2 = [np[0], 0, p[2]]; W.resolve(p1, R); W.resolve(p2, R);
        const d1 = Math.hypot(p1[0] - p[0], p1[2] - p[2]), d2 = Math.hypot(p2[0] - p[0], p2[2] - p[2]);
        if (W.drivable(p1[0], p1[2]) && (!W.drivable(p2[0], p2[2]) || d1 >= d2)) { np[0] = p1[0]; np[2] = p1[2]; this.speed *= 0.86; slid = true; }
        else if (W.drivable(p2[0], p2[2])) { np[0] = p2[0]; np[2] = p2[2]; this.speed *= 0.86; slid = true; }
      }
      if (!slid) { np[0] = p[0]; np[2] = p[2]; this.speed *= -0.15; }
    }
    const wanted = Math.abs(this.speed * dt), moved = Math.hypot(np[0] - p[0], np[2] - p[2]);
    const hitWall = wanted > 0.02 && moved < wanted * 0.5;
    // 蹭墙不再一脚刹死：按实际前进比例减速，正面硬顶才稍微弹一下
    const ramSpd = Math.abs(this.speed);
    if (hitWall) { const k = clamp(moved / (wanted + 1e-6), 0, 1); this.speed *= k < 0.08 ? 0.55 : 0.78 + k * 0.2; if (this.onBump) this.onBump(ox - np[0], oz - np[2], wanted); if (World.tankRam && Game.mode === 'drive') World.tankRam(ramSpd, p[0], p[2], fx, fz); }
    p[0] = np[0]; p[2] = np[2];
    // 采样四角高度 → 贴地姿态
    const L = 1.9, Wd = 1.2, rx = Math.cos(this.yaw), rz = -Math.sin(this.yaw);
    const hF = W.heightAt(p[0] + fx * L, p[2] + fz * L), hB = W.heightAt(p[0] - fx * L, p[2] - fz * L), hR = W.heightAt(p[0] + rx * Wd, p[2] + rz * Wd), hL = W.heightAt(p[0] - rx * Wd, p[2] - rz * Wd);
    const gy = (hF + hB + hR + hL) / 4;
    const targetP = -Math.atan2(hF - hB, 2 * L), targetR = Math.atan2(hR - hL, 2 * Wd);
    this.slopePitch = damp(this.slopePitch, targetP, 11, dt); this.slopeRoll = damp(this.slopeRoll, targetR, 11, dt);
    this.bump += dt * (2 + spdAbs * 0.85);
    const k = clamp(spdAbs / 16, 0, 1);
    this.pitch = clamp(this.slopePitch, -0.6, 0.6) + Math.sin(this.bump * 2.1) * 0.011 * k;
    this.roll = clamp(this.slopeRoll, -0.5, 0.5) + Math.sin(this.bump * 2.6) * 0.012 * k * clamp(st, -1, 1) + Math.sin(this.bump * 1.3) * 0.006 * k;
    p[1] = damp(p[1], gy, 16, dt);
    this.wheels += this.speed * dt * 0.9;
    this.recoil = Math.max(0, this.recoil - dt * 14);
    if (this.mgKick) { this.mgKick[0] = Math.max(0, this.mgKick[0] - dt * 16); this.mgKick[1] = Math.max(0, this.mgKick[1] - dt * 16); }
    this.engine = damp(this.engine, Math.abs(th) + (spdAbs / maxF) * 0.5, 3, dt);
    // 排烟
    if (FRAME % 3 === 0 && rnd() < 0.45 + this.engine * 0.45) {
      const ex = p[0] - fx * 2.05, ez = p[2] - fz * 2.05, sx = rnd() < 0.5 ? -0.62 : 0.62;
      Part.spawn(ex + rx * sx, p[1] + 1.75, ez + rz * sx, -fx * 1.2 + rr(-0.3, 0.3), 1.3 + this.engine * 1.3, -fz * 1.2 + rr(-0.3, 0.3), 0.9 + this.engine * 0.5, 0.22 + this.engine * 0.16, [0.14, 0.13, 0.13], { grav: -0.5, drag: 1.2, grow: 0.95, a0: 0.3 + this.engine * 0.12, fadeIn: 0.08 });
    }
    // 扬尘
    if (spdAbs > 4 && FRAME % 2 === 0) {
      const bx = p[0] - fx * 1.9, bz = p[2] - fz * 1.9, side = rnd() < 0.5 ? -0.95 : 0.95;
      const gcol = this.onRoad ? [0.42, 0.34, 0.26] : ty === 3 ? [0.3, 0.32, 0.16] : [0.62, 0.46, 0.28];
      Part.spawn(bx + rx * side, p[1] + 0.25, bz + rz * side, -fx * (1 + rnd() * 2) + rr(-0.6, 0.6), 0.7 + rnd() * 1.0, -fz * (1 + rnd() * 2) + rr(-0.6, 0.6), rr(0.7, 1.5), 0.3 + rnd() * 0.35, gcol, { grav: -0.25, drag: 1.4, grow: 0.85, a0: 0.24 + clamp(spdAbs / 70, 0, 0.22), fadeIn: 0.1 });
    }
    this.updateAim(dt, inp);
    this.updateCam(dt);
  },
  /* 任意输入下保持同一套物理：给自动测试脚本用 */
  stepWith(dt, inp) { const a = this.active; this.active = false; const sx = this.speed; this.update(dt, inp); this.speed = sx; this.active = a; },
  camYaw() { return this.yaw + this.camYawT; },
  updateAim(dt, inp) {
    const p = this.pos, cam = GLR.cam, m = In3.mouse;
    const ex = cam.eye[0], ey = cam.eye[1], ez = cam.eye[2];
    let dirx, diry, dirz;
    if (inp && inp.aimAt) { dirx = inp.aimAt[0] - ex; diry = inp.aimAt[1] - ey; dirz = inp.aimAt[2] - ez; }
    else {
      const f = V3.norm([cam.target[0] - ex, cam.target[1] - ey, cam.target[2] - ez]);
      const r = V3.norm(V3.cross(f, [0, 1, 0])), u = V3.cross(r, f);
      const mx = m.px === undefined ? GLR.W / 2 : m.px, my = m.py === undefined ? GLR.H * 0.42 : m.py; const t = Math.tan(cam.fov / 2), ndcX = (mx / Math.max(1, GLR.W)) * 2 - 1, ndcY = -((my / Math.max(1, GLR.H)) * 2 - 1);
      dirx = f[0] + r[0] * ndcX * t * cam.aspect + u[0] * ndcY * t; diry = f[1] + r[1] * ndcX * t * cam.aspect + u[1] * ndcY * t; dirz = f[2] + r[2] * ndcX * t * cam.aspect + u[2] * ndcY * t;
    }
    const dl = Math.hypot(dirx, diry, dirz) || 1; dirx /= dl; diry /= dl; dirz /= dl;
    // 与水平瞄准面求交；太近/太远则按 70m 截断
    const planeY = p[1] + 1.1; let tHit = diry < -0.002 ? (planeY - ey) / diry : 70;
    if (tHit < 4 || tHit > 150) tHit = clamp(tHit, 4, 150);
    const ax = ex + dirx * tHit, az = ez + dirz * tHit; this.aim = [ax, planeY, az];
    let want = Math.atan2(ax - p[0], az - p[2]) - this.yaw; want = angDiff(0, want);
    const k = Math.min(1, dt * 10);
    this.turretYaw += angDiff(this.turretYaw, want) * k;
    const dist = Math.max(4, Math.hypot(ax - p[0], az - p[2])); this.aimDist = dist;
    const wantP = clamp(Math.atan2(planeY - (p[1] + 1.55), dist), -0.1, 0.22);
    this.gunPitch += (wantP - this.gunPitch) * Math.min(1, dt * 8);
  },
  updateCam(dt) {
    const p = this.pos, W = World, c = this.camPos;
    if (!UI.busy() && (Game.mode === 'drive' || Game.mode === 'boss')) { if (In3.key('camL')) this.camYawT += dt * 2.0; if (In3.key('camR')) this.camYawT -= dt * 2.0; }
    if (this.camYawT !== 0 && Math.abs(this.speed) > 6 && !In3.key('camL') && !In3.key('camR')) this.camYawT = damp(this.camYawT, 0, 0.9, dt);
    this.camYawT = clamp(this.camYawT, -Math.PI, Math.PI);
    // 镜头朝向平滑跟随车体：急转弯时镜头略微拖后，不会把整个世界甩得发晕
    if (this.camYawS === undefined) this.camYawS = this.yaw;
    this.camYawS += angDiff(this.camYawS, this.yaw + this.camYawT) * (1 - Math.exp(-6.5 * dt));
    const cy = this.camYawS, cd = this.camDist, ch = this.camH;
    const tx = p[0], ty = p[1] + 2.0, tz = p[2];
    let ex = tx - Math.sin(cy) * cd, ez = tz - Math.cos(cy) * cd, ey = ty + ch - 1.5;
    // 相机不钻地：沿地形抬升
    const g1 = W.heightAt(ex, ez) + 1.3, g2 = W.heightAt((ex + tx) / 2, (ez + tz) / 2) + 1.3;
    if (ey < g1) ey = g1; if (ey < g2) ey = g2; if (ey < Water.y + 0.9) ey = Water.y + 0.9;
    // 相机不穿墙：从车体向镜头方向逐步外推，遇到建筑 / 残垣 / 巨石 / 残骸等大型碰撞体就把镜头拉近
    let best = 1;
    { const y0 = ty + 1.2, y1 = ey; let hit = 0;
      for (let k = 0.18; k <= 1.0001; k += 0.045) { const px = lerp(tx, ex, k), pz = lerp(tz, ez, k), py = lerp(y0, y1, k); if (W.camBlocked(px, pz, py)) { hit = k; break; } best = k; }
      if (hit > 0) { best = Math.max(0.16, Math.min(best, hit - 0.055)); ex = lerp(tx, ex, best); ez = lerp(tz, ez, best); ey = lerp(y0, y1, best) + 0.35; const gb = W.heightAt(ex, ez) + 1.2; if (ey < gb) ey = gb; } }
    this._camK = best;
    this.camPos[0] = ex; this.camPos[1] = ey; this.camPos[2] = ez;
    this.camLook[0] = tx + Math.sin(cy) * 3.4; this.camLook[1] = ty + 0.45; this.camLook[2] = tz + Math.cos(cy) * 3.4;
    if (this.camShake > 0) this.camShake = Math.max(0, this.camShake - dt * 3.2 * (0.5 + this.camShake));
  },
  shake(a) { this.camShake = Math.min(1.6, Math.max(this.camShake, a)); },
  /* 炮口世界坐标 */
  muzzle() {
    const p = this.pos, ty = this.yaw + this.turretYaw, gp = this.gunPitch;
    const cy = Math.cos(this.yaw), sy = Math.sin(this.yaw), cp = Math.cos(this.pitch), sp = Math.sin(this.pitch);
    // 车体本地：炮塔枢轴 (0,1.36,-0.25)
    // 世界：枢轴位置 = body 矩阵 × (0,1.36,-0.25)
    const bx = p[0] + sy * (-0.25) * cp + sy * 1.36 * sp * 0 + 0, by = p[1] + 1.36 * cp + 0.25 * sp, bz = p[2] + cy * (-0.25) * cp - 0;
    void bx; void cy; void sy; void cp; void sp;
    const px = p[0] + Math.sin(ty) * 1.55, pz = p[2] + Math.cos(ty) * 1.55, py = p[1] + 1.36 + 0.42 + Math.sin(gp) * 2.1;
    const dx = Math.sin(ty) * Math.cos(gp), dy = Math.sin(gp), dz = Math.cos(ty) * Math.cos(gp);
    return { x: px + dx * 1.98, y: py + dy * 1.98, z: pz + dz * 1.98, dx, dy, dz, px, py, pz };
  },
  /* 副炮（炮塔两侧机枪）的枪口世界坐标：与 08_render 里的挂载矩阵一致，side=+1 右 / -1 左 */
  mgMuzzle(side) {
    const s = side < 0 ? -1 : 1;
    const b = M4.trs(this._mm0 || (this._mm0 = new Float32Array(16)), this.pos, this.yaw, this.pitch, this.roll);
    const pw = M4.tp(b, [0, 1.36, -0.25]);
    const tur = M4.trs(this._mm1 || (this._mm1 = new Float32Array(16)), pw, this.yaw + this.turretYaw, this.pitch, this.roll);
    const mg = M4.trs(this._mm2 || (this._mm2 = new Float32Array(16)), [s * 0.52, 0.42, 0.12], s < 0 ? Math.PI : 0, -this.gunPitch, 0);
    M4.mul(mg, tur, mg);
    const o = M4.tp(mg, [0, 0, 0]), tip = M4.tp(mg, [0, 0, 1.06]);
    let dx = tip[0] - o[0], dy = tip[1] - o[1], dz = tip[2] - o[2]; const l = Math.hypot(dx, dy, dz) || 1;
    return { x: tip[0], y: tip[1], z: tip[2], dx: dx / l, dy: dy / l, dz: dz / l, px: o[0], py: o[1], pz: o[2] };
  },
};

/* 主循环 + 最小状态模块（后续模块会扩展） */
let FRAME = 0, LAST = 0;
const ERR = { list: [], push(e) {
  // 只保留简短的一行信息：完整堆栈在单文件 HTML 里会把源码整段吐到屏幕上
  const full = String(e && e.stack || e); const raw = (e && e.message) ? ((e.name || 'Error') + ': ' + e.message) : full.split('\n')[0];
  const line = raw.length > 240 ? raw.slice(0, 240) + '…' : raw;
  this.list.push(line); if (this.list.length > 20) this.list.shift();
  const el = document.getElementById('err'); if (el) { el.textContent = this.list.slice(-3).join('\n'); el.style.opacity = '1'; clearTimeout(this._t); this._t = setTimeout(() => { el.style.opacity = '0'; }, 6000); }
} };
function frame(t) {
  requestAnimationFrame(frame);
  try {
    const dt = Game.dbgDt || Math.min(0.05, Math.max(0.001, (t - LAST) / 1000 || 0.016)); LAST = t;
    GLR.time += dt; Game.t += dt; FRAME++;
    GLR.resize();
    const ns = Game.dbgSteps || 1; for (let i = 0; i < ns; i++) { tick(dt); In3.end(); }
    Render.draw(dt);
    if (typeof Gfx !== 'undefined' && Gfx.frame) Gfx.frame(dt);
  } catch (e) { ERR.push(e); if (ERR.list.length < 5) console.error(e); }
}
