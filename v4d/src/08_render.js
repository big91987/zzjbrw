/* =====================================================================
 *  08 渲染场景：相机合成、天地绘制、天气粒子、战车/道具绘制
 * ===================================================================== */
const Render = {
  mdummy: new Float32Array(16),
  draw(dt) {
    const G = GLR, gl = G.gl, cam = G.cam, t = G.t;
    // --- 相机 ---
    const c = Foot.active && Game.mode === 'foot' ? Foot.camGet() : Scene.cam();
    cam.eye = c.eye; cam.target = c.look; cam.aspect = G.rw / G.rh; cam.fov = 2 * Math.atan(Math.tan(c.fov * DEG / 2) * Math.min(1.25, Math.max(0.5, cam.aspect / (16 / 9)))); /* 窄屏收窄视角，保持水平视野 */ cam.near = c.near || 0.35; cam.far = c.far || 900;
    // 相机震动
    const sh = c.shake || 0; if (sh > 0.001) { cam.eye = [c.eye[0] + (rnd() - .5) * sh, c.eye[1] + (rnd() - .5) * sh, c.eye[2] + (rnd() - .5) * sh]; }
    G.begin();
    // 阴影相机
    const focus = c.shadowFocus || [c.look[0], c.look[1], c.look[2]]; const vpS = G.updateShadow(focus);
    if (Game.mode !== 'cave') G.drawSky();
    // --- 阴影通道 ---
    if (G.shadowsOn) {
      G.beginShadow();
      Scene.shadow(vpS);
      G.endShadow();
    }
    // --- 主通道 ---
    if (Game.mode === 'cave') {
      // 洞内：几乎无环境光，由火把点光照明
      G.sunInt = 0.12; G.ambInt = 0.1; G.ambSky = [0.14, 0.12, 0.16]; G.ambGnd = [0.14, 0.1, 0.12]; G.fogCol = [0.02, 0.018, 0.022]; G.fogDens = 0.03; G.fogHeightFalloff = 0; G.exposure = 1.5; G.bloom = 0.9; G.rays = 0; G.starsAmt = 0; G.saturation = 1.05;
      G.ambInt = 0.16;
    } else if (Game.mode === 'title' || Game.mode === 'ending' || Game.mode === 'cine') {
      // 让标题的火光/余烬氛围更浓
    }
    // 默认点光源占位
    if (Game.mode !== 'cave' && Game.mode !== 'title' && Game.mode !== 'ending') {
      const p = Tank.pos, fx = Math.sin(Tank.yaw + Tank.turretYaw), fz = Math.cos(Tank.yaw + Tank.turretYaw);
      // 车头灯（夜里更明显）；徒步时是红狼随身的提灯光
      const night = clamp(Sk.cur.stars || 0, 0, 1);
      if (Game.mode === 'foot' && typeof Foot !== 'undefined') { const lp = Foot.lightPos(); G.pl[0][0] = lp[0]; G.pl[0][1] = lp[1]; G.pl[0][2] = lp[2]; G.pl[0][3] = lp[3]; const k0 = 1.25 + night * 0.9; G.plc[0][0] = 1.0 * k0; G.plc[0][1] = 0.8 * k0; G.plc[0][2] = 0.56 * k0; }
      else { G.pl[0][0] = p[0] + fx * 4; G.pl[0][1] = p[1] + 1.4; G.pl[0][2] = p[2] + fz * 4; G.pl[0][3] = 16; const k = 0.4 + night * 3.2; G.plc[0][0] = 1.0 * k; G.plc[0][1] = 0.86 * k; G.plc[0][2] = 0.6 * k; }
      // 爆炸闪光：优先放在实际爆炸点（Lights.pos / LightFlashPos），否则退回炮口前方 10m
      if (Lights.flash > 0.02) {
        let lx = p[0] + fx * 10, ly = p[1] + 3, lz = p[2] + fz * 10;
        if (typeof Lights.posT === 'number' && Lights.posT > 0 && Lights.pos && Lights.pos.length === 3) { lx = Lights.pos[0]; ly = Lights.pos[1] + 1.0; lz = Lights.pos[2]; }
        else if (typeof LightFlashPos !== 'undefined' && Game.t - LightFlashPos.t < 0.3) { lx = LightFlashPos.x; ly = LightFlashPos.y + 1.0; lz = LightFlashPos.z; }
        G.pl[1][0] = lx; G.pl[1][1] = ly; G.pl[1][2] = lz; G.pl[1][3] = 26;
        const k2 = Lights.flash * 7, fc = Lights.flashCol || [1, 0.62, 0.3];
        G.plc[1][0] = fc[0] * k2; G.plc[1][1] = fc[1] * k2; G.plc[1][2] = fc[2] * k2;
      } else { G.pl[1][3] = 0.01; G.plc[1][0] = G.plc[1][1] = G.plc[1][2] = 0; }
      // 最近的一盏路灯
      let bl = null, bd = 24 * 24; for (const l of World.lamps) { const dx = l[0] - p[0], dz = l[2] - p[2]; const d = dx * dx + dz * dz; if (d < bd) { bd = d; bl = l; } }
      if (bl) { G.pl[2][0] = bl[0]; G.pl[2][1] = bl[1]; G.pl[2][2] = bl[2]; G.pl[2][3] = 14; const kl = 0.6 + night * 2.6; G.plc[2][0] = 1.0 * kl; G.plc[2][1] = 0.72 * kl; G.plc[2][2] = 0.36 * kl; } else { G.pl[2][3] = 0.01; G.plc[2][0] = G.plc[2][1] = G.plc[2][2] = 0; }
      G.pl[3][3] = 0.01; G.plc[3][0] = G.plc[3][1] = G.plc[3][2] = 0;
    }
    G.setupLit();
    Scene.drawWorld();
    G.updateSunScreen();
    // 粒子
    G.drawParticles(cam.vp, cam.eye);
    if (typeof Combat !== 'undefined' && Game.mode !== 'cave') Combat.drawHitDecals(cam.vp);
    // 天气粒子 / 闪电（非洞内）
    if (Game.mode !== 'cave') { WxFx.drawBolt(cam.vp, cam.eye); WxFx.draw(cam.vp, cam.eye); }
    // 后期
    G.bloom = (G.bloom || 0) + Lights.flash * 0.11; // 爆炸泛光（减弱：炮口小闪光不再把整屏刷白）
    // ULTRA：默认参数（可在标题设置里调）
    if (G.dofAmt === undefined) { G.dofAmt = 0.26; G.mbAmt = 0.18; G.ssrAmt = 0.6; G.aoAmt = 0.7; G.flareAmt = 0.5; G.streakAmt = 0.3; G.sharpAmt = 0.65; }
    // ULTRA：景深焦点 = 相机到战车距离；速度感 = 车速
    if (Game.mode === 'foot') { G.focusDist = Math.hypot(cam.eye[0] - Foot.pos[0], cam.eye[1] - (Foot.pos[1] + 1.2), cam.eye[2] - Foot.pos[2]); G.speedBlur = 0; }
    else if (Game.mode === 'drive' || Game.mode === 'boss') {
      G.focusDist = Math.hypot(cam.eye[0] - Tank.pos[0], cam.eye[1] - (Tank.pos[1] + 1.2), cam.eye[2] - Tank.pos[2]);
      G.speedBlur = clamp((Math.abs(Tank.speed) - 14) / 22, 0, 1) * 0.5;
    } else { G.focusDist = 14; G.speedBlur = 0; }
    G.post(dt);
    Lights.flash = Math.max(0, Lights.flash - dt * 6);
    if (typeof Lights.posT === 'number' && Lights.posT > 0) Lights.posT = Math.max(0, Lights.posT - dt);
    Scene.post();
    UI.hudDraw = Scene.hud || null; UI.draw(dt);
    if (GLR._curProg !== 'lit') { /* next frame resets */ }
  },
};

/* ---------- 场景（目前只有自由驾驶；后面更多模式挂进来） ---------- */
const Scene = {
  mode: 'drive',
  cam() {
    if (Game.mode === 'cave' && typeof Cave !== 'undefined') return Cave.camGet();
    if (Game.mode === 'foot' && typeof Foot !== 'undefined' && Foot.cam) return Foot.camGet();
    if (Game.mode === 'title' || Game.mode === 'ending' || Game.mode === 'cine') {
      const p = Tank.pos, gy = World.heightAt(p[0], p[2]);
      if (Game.mode === 'cine') { const cy = Tank.camYawS === undefined ? Tank.yaw + Tank.camYawT : Tank.camYawS; return { eye: [p[0] - Math.sin(cy) * Tank.camDist, gy + 5.4, p[2] - Math.cos(cy) * Tank.camDist], look: [p[0] + Math.sin(cy) * 3, gy + 1.8, p[2] + Math.cos(cy) * 3], fov: 50, near: 0.4, far: 950, shake: (Tank.camShake || 0) * 0.35 }; }
      // 标题 / 片尾：侧后方跟拍
      const dir = Game.mode === 'ending' ? -1 : 1; const side = dir;
      return { eye: [p[0] + 10.5 * side + Math.sin(Game.cineT * 0.13) * 1.5, gy + 3.0 + Math.sin(Game.cineT * 0.09) * 0.4, p[2] + 8.0 - 2.4 * 0], look: [p[0] - 4.0 * side, gy + 1.5, p[2] + 0.6], fov: 44, near: 0.4, far: 900, shake: 0 };
    }
    const m = Tank.camPos, l = Tank.camLook, sh = Tank.camShake;
    // 速度感：推进时视角略微拉宽 + 轻微高频抖动
    const spdK = clamp((Math.abs(Tank.speed) - 12) / 20, 0, 1);
    const fov = 54 + spdK * 5.5 + (Tank.boosting ? 3.2 : 0);
    return { eye: m, look: l, fov, near: 0.4, far: 950, shake: sh * 0.35 + (Tank.boosting ? 0.035 : 0) * spdK };
  },
  shadow() {
    const G = GLR, gl = G.gl;
    if (Game.mode === 'cave') return;
    G.drawShadowMesh(World.mesh, IDENT);
    if (MESH.tank && Game.mode !== 'title' && Game.mode !== 'ending') Draw.tankShadow();
    if (Game.mode !== 'title' && Game.mode !== 'ending') { World.shadowProps(); if (typeof Combat !== 'undefined') Combat.drawShadowEnemies(); if (Game.mode === 'foot' && typeof Foot !== 'undefined') Foot.shadows(); }
  },
  drawWorld() {
    const G = GLR;
    if (Game.mode === 'cave') { Cave.draw(); return; }
    // 地形
    G.draw(World.mesh, IDENT, { tex: TEX.groundDetail || TEX.ground, noShadow: true, ground: true });
    // 水面
    G.drawWater(World.waterMesh, IDENT);
    // 道具 / NPC / 地标
    if (Game.mode !== 'title' && Game.mode !== 'ending') World.drawProps();
    if (World.drawDestruct && Game.mode !== 'title' && Game.mode !== 'ending') { const _c = G.cam; World.drawDestruct(_c.vp, _c.eye); }
    // 红狼战车（徒步时停在原地）
    Draw.tank();
    if (Game.mode === 'foot' && typeof Foot !== 'undefined') Foot.draw();
    // 战斗
    if (typeof Combat !== 'undefined') { Combat.drawEnemies(); Combat.drawTelegraphs(); Combat.drawProjectiles(); }
  },
  post() { },
  hud(g, dt) { if (Game.mode === 'cave') Cave.hud(g, dt); else if (typeof Game.hud === 'function') Game.hud(g, dt); },
};
function tick(dt) {
  // 时间缩放（慢动作）
  const rawDt = dt; dt *= Fx.timeScale;
  // 键盘 → UI 事件（菜单优先）
  const uiK = In3.hit.confirm ? 'a' : In3.hit.cancel ? 'b' : null;
  if (UI.stack.length) {
    let k = uiK || (In3.hit.w ? 'up' : In3.hit.s ? 'down' : In3.hit.a ? 'left' : In3.hit.d ? 'right' : null);
    if (!k && In3.hitK('upg')) k = 'upg';
    if (!k && In3.hitK('fire') && !UI.stack[UI.stack.length - 1].noConfirm) k = null;
    if (In3.hitK('menu') && k !== 'b' && UI.stack[UI.stack.length - 1].modalType !== 'say') { /* Tab also cancels plain menus handled via onKey below */ }
    if (k) UI.key(k);
  }
  if (In3.hitK('mute')) Snd.toggle();
  if (In3.hitK('crt')) GLR.scan = GLR.scan ? 0 : 1;
  if (In3.hitK('photo') && !UI.busy()) Photo.take();
  Game.update(dt, rawDt);
  if (Game.mode === 'cave' && typeof Cave !== 'undefined') Cave.update(dt);
  if (Game.mode === 'drive' || Game.mode === 'boss') Tank.update(dt);
  else if (Game.mode === 'foot' && typeof Foot !== 'undefined') Foot.update(dt);
  else if (Game.mode === 'cine' || Game.mode === 'title' || Game.mode === 'ending') { Tank.speed *= Math.exp(-2 * dt); Tank.recoil = Math.max(0, Tank.recoil - 8 * dt); if (Game.mode !== 'title' && Game.mode !== 'ending') Tank.updateCam(dt); }
  World.updateNPCs && World.updateNPCs(dt);
  Combat.update(dt);
  if (typeof Weapons !== 'undefined') Weapons.update(dt);
  if (World.updateThings) World.updateThings(dt);
  Part.update(dt);
  if (typeof WxFx !== 'undefined') WxFx.update(dt);
  if (typeof Num !== 'undefined') Num.update(dt);
  Fx.update(rawDt);
  Sk.update(dt);
  UI.update(dt);
  // 引擎声
  if (Game.mode === 'drive' || Game.mode === 'boss') Snd.engine(Tank.throttle * 0.6 + Tank.engine * 0.4, Math.abs(Tank.speed), true); else Snd.engine(0, 0, false);
  // 洞穴里的目标同步
  if (Game.mode === 'cave' && typeof Cave !== 'undefined') Cave.syncTarget(Cave.height(Cave.P.x, Cave.P.z));
}
function boot() {
  try {
    if (!GLR.init()) { document.getElementById('err').textContent = '需要支持 WebGL2 的浏览器'; return; }
    if (typeof Gfx !== 'undefined') Gfx.init();
    initInput(); UI.init();
    TEX.ground = GLR.texFromCanvas(makeDetailTex('ground')); TEX.groundDetail = World.makeGroundDetail ? World.makeGroundDetail() : TEX.ground;
    World.gen(); World.populate(); World.populateNPCs();
    newGame(); Sk.set(18.1); Tank.reset(298, 330.5, -Math.PI / 2);
    Combat.stop(); MiniMap.build();
  } catch (e) { ERR.push(e); console.error(e); return; }
  Game.toTitle();
  requestAnimationFrame(frame);
}
if (document.readyState === 'loading') window.addEventListener('DOMContentLoaded', boot); else boot();

/* ---------- 战车绘制 ---------- */
const Draw = {
  // 局部矩阵：平移 (x,y,z) 缩放 s（可选）
  _t: new Float32Array(16), _a: new Float32Array(16), _b: new Float32Array(16), _c: new Float32Array(16),
  loc(o, x, y, z, s) { return M4.trs(o, [x, y, z], 0, 0, 0, s === undefined ? 1 : s); },
  tank(o) {
    o = o || {}; const m = MESH.tank; if (!m) return;
    const t = Tank, base = M4.trs(this._a, t.pos, t.yaw, t.pitch, t.roll);
    const opt = { flash: o.flash, emit: o.emit, alpha: o.alpha, tint: o.tint };
    GLR.draw(m.body, base, opt);
    // 履带：带一点滚动纹理感（上下颠簸）
    GLR.draw(m.track, M4.trs(this._b, [t.pos[0], t.pos[1], t.pos[2]], t.yaw, t.pitch, t.roll), opt);
    // 炮塔：位于车体顶面，随车体俯仰/侧倾，再加自己的偏航
    const tPivot = [0, 1.36, -0.25];
    const yawT = t.yaw + t.turretYaw;
    // 炮塔世界位置 = base × pivot
    const pw = M4.tp(base, tPivot);
    const tur = M4.trs(this._c, pw, yawT, t.pitch, t.roll);
    const tp = M4.trs(this._t, [0, 0, 0], 0, 0, 0, 1); // temp
    GLR.draw(m.turret, tur, opt);
    // 主炮：原点在炮盾，俯仰绕其 x 轴，后坐沿 -z
    const gun = new Float32Array(16); const tg = new Float32Array(16);
    M4.trs(gun, [0, 0.42, 0.52 - t.recoil * 0.16], 0, -t.gunPitch, 0);
    M4.mul(tg, tur, gun);
    GLR.draw(m.gun, tg, opt);
    // 副炮（炮塔两侧机枪）：左右各一挺，交替开火；开火的那一挺有短促后坐
    const mg = new Float32Array(16); const tm = new Float32Array(16);
    const mk = t.mgKick || [0, 0], mkr = mk[0] || 0, mkl = mk[1] || 0;
    M4.trs(mg, [0.52, 0.42, 0.12 - 0.14 * mkr], 0, -t.gunPitch, 0);
    M4.mul(tm, tur, mg);
    GLR.draw(m.mg, tm, opt);
    M4.trs(mg, [-0.52, 0.42, 0.12 - 0.14 * mkl], Math.PI, -t.gunPitch, 0);
    M4.mul(tm, tur, mg);
    GLR.draw(m.mg, tm, opt);
  },
  tankShadow() {
    const G = GLR, m = MESH.tank, t = Tank;
    const base = M4.trs(this._a, t.pos, t.yaw, t.pitch, t.roll);
    G.drawShadowMesh(m.body, base); G.drawShadowMesh(m.track, base);
    const pw = M4.tp(base, [0, 1.36, -0.25]);
    const tur = M4.trs(this._c, pw, t.yaw + t.turretYaw, t.pitch, t.roll);
    G.drawShadowMesh(m.turret, tur);
    const gun = new Float32Array(16); const tg = new Float32Array(16);
    M4.trs(gun, [0, 0.42, 0.52], 0, -t.gunPitch, 0); M4.mul(tg, tur, gun); G.drawShadowMesh(m.gun, tg);
  },
};
