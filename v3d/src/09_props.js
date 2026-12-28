/* =====================================================================
 *  09 布景：城镇、建筑、植被、岩石、可破坏物、NPC 与碰撞
 * ===================================================================== */
MESH.cache = {};
function ensureMesh(key, fn) { if (!MESH.cache[key]) MESH.cache[key] = fn(); return MESH.cache[key]; }
function staticMat(x, y, z, ry, s) { return M4.trs(new Float32Array(16), [x, y, z], ry || 0, 0, 0, s === undefined ? 1 : s); }

/* 通用人物（NPC）网格：o={coat, pants, skin, hair, hat, cape, tall} */
function makePerson(o) {
  o = Object.assign({ coat: '#5a4a3a', pants: '#3a3430', skin: '#e0b088', hair: '#2a1e1a', hat: null, cape: null, tall: 1, scarf: null, broad: 1 }, o);
  const COAT = C(o.coat), PANTS = C(o.pants), SKIN = C(o.skin), HAIR = C(o.hair), DARK = C('#1e1612'), BOOT = C('#2a1c14');
  const b = new MB(), s = o.tall, w = o.broad;
  // 腿 & 靴
  b.box(-0.13 * w, 0.36, 0, 0.2, 0.72, 0.24, PANTS, {}); b.box(0.13 * w, 0.36, 0, 0.2, 0.72, 0.24, PANTS, {});
  b.box(-0.13 * w, 0.08, 0.05, 0.24, 0.16, 0.36, BOOT, {}); b.box(0.13 * w, 0.08, 0.05, 0.24, 0.16, 0.36, BOOT, {});
  // 躯干 / 外套
  b.box(0, 0.98 * s, 0, 0.56 * w, 0.62 * s, 0.36, COAT, { spec: .1, top: mul3(COAT, 0.85) });
  b.box(0, 0.92 * s, -0.17, 0.56 * w, 0.7 * s, 0.1, mul3(COAT, 0.7), {});
  // 腰带
  b.box(0, 0.74 * s, 0, 0.6 * w, 0.09, 0.4, DARK, {});
  // 手臂
  b.box(-0.4 * w, 0.98 * s, 0.03, 0.16, 0.58 * s, 0.2, COAT, {}); b.box(0.4 * w, 0.98 * s, 0.03, 0.16, 0.58 * s, 0.2, COAT, {});
  b.box(-0.4 * w, 0.64 * s, 0.05, 0.14, 0.12, 0.16, SKIN, {}); b.box(0.4 * w, 0.64 * s, 0.05, 0.14, 0.12, 0.16, SKIN, {});
  // 头
  b.box(0, 1.46 * s, 0, 0.34, 0.36, 0.34, SKIN, {});
  b.box(0, 1.66 * s, -0.03, 0.38, 0.14, 0.38, HAIR, {}); b.box(0, 1.58 * s, -0.17, 0.38, 0.34, 0.1, HAIR, {});
  // 眼睛
  b.box(-0.08, 1.48 * s, 0.172, 0.055, 0.045, 0.02, DARK, {}); b.box(0.08, 1.48 * s, 0.172, 0.055, 0.045, 0.02, DARK, {});
  if (o.hat) { const HC = C(o.hat); b.cyl(0, 1.7 * s, 0, 0, 1.8 * s, 0, 0.42, 0.36, 10, HC, {}); b.cyl(0, 1.78 * s, 0, 0, 2.02 * s, 0, 0.24, 0.22, 10, mul3(HC, 1.15), {}); }
  if (o.cape) { const CC = C(o.cape); b.box(0, 0.92 * s, -0.26, 0.66 * w, 1.0 * s, 0.08, CC, {}); }
  if (o.scarf) { b.box(0, 1.3 * s, 0.0, 0.42, 0.12, 0.42, C(o.scarf), {}); }
  return { body: b.build() };
}
Object.defineProperties(MESH, {
  tank: { get() { return this._tank || (this._tank = makeTank()); }, set(v) { this._tank = v; } },
  barrel: { get() { return ensureMesh('barrel', makeBarrel); } }, crate: { get() { return ensureMesh('crate', makeCrate); } }, sign: { get() { return ensureMesh('sign', makeSign); } },
  tree_palm: { get() { return ensureMesh('tree_palm', () => makeTree('palm')); } }, tree_tree: { get() { return ensureMesh('tree_tree', () => makeTree('tree')); } },
  cactus: { get() { return ensureMesh('cactus', () => makeTree('cactus')); } }, dead: { get() { return ensureMesh('dead', () => makeTree('dead')); } }, bush: { get() { return ensureMesh('bush', () => makeTree('bush')); } },
  lamp: { get() { return ensureMesh('lamp', makeLamp); } },
});
const PERSON_DEF = {
  elder: { coat: '#6a5a48', hair: '#c8c0b0', pants: '#4a4038', hat: null, tall: .94 },
  woman: { coat: '#8a4a5a', pants: '#4a3a4a', hair: '#3a2620', tall: .93 },
  drunk: { coat: '#5a6a4a', pants: '#3a3a30', hat: '#7a6a4a', tall: .96 },
  kid: { coat: '#d8a040', pants: '#3a4a6a', hair: '#2a1a14', tall: .68, broad: .8 },
  hunter: { coat: '#6a5a3a', hat: '#7a5a3a', pants: '#3a3028', scarf: '#c03020' },
  man: { coat: '#4a5a6a', pants: '#303038', hat: '#3a3a44' },
  girl: { coat: '#d87090', pants: '#5a4a6a', hair: '#5a3a2a', tall: .7, broad: .8 },
  shopkeep: { coat: '#7a5a3a', pants: '#3a2e28', scarf: '#e8d8a8' },
};
function makeDog() {
  const b = new MB(), F = C('#b89468'), D = C('#6a5036');
  b.box(0, 0.42, 0, 0.34, 0.34, 0.8, F, {}); b.box(0, 0.6, 0.48, 0.32, 0.32, 0.34, F, {}); b.box(0, 0.54, 0.7, 0.18, 0.14, 0.16, D, {}); b.box(0, 0.58, 0.66, 0.06, 0.05, 0.04, C('#181210'), {});
  b.box(-0.12, 0.78, 0.44, 0.1, 0.16, 0.14, D, {}); b.box(0.12, 0.78, 0.44, 0.1, 0.16, 0.14, D, {});
  for (const sx of [-1, 1]) { b.box(sx * 0.12, 0.14, 0.3, 0.1, 0.3, 0.12, F, {}); b.box(sx * 0.12, 0.14, -0.3, 0.12, 0.3, 0.14, D, {}); }
  b.cyl(0, 0.6, -0.38, 0, 0.9, -0.56, 0.06, 0.03, 5, F, {});
  return b.build();
}
function makeTankProp() { return MESH.tank ? { ...MESH.tank } : null; }

/* ---------- 世界布景生成 ---------- */
World.props = [];      // {mesh, x,y,z, ry, s, shadow, kind, ...}
World.things = [];     // 可交互 / 可破坏对象：{kind, pos:[x,y,z], r, ...}
World.lamps = [];
World.npcs = [];
World.doors = [];
World.populated = false;

World.addProp = function (mesh, x, z, ry, s, o) {
  const p = Object.assign({ mesh, x, y: World.heightAt(x, z), z, ry: ry || 0, s: s === undefined ? 1 : s, shadow: true }, o || {});
  this.props.push(p); return p;
};

World.populate = function () {
  if (this.populated) return; this.populated = true;
  reseed(20261112);
  const W = this, H = (x, z) => W.heightAt(x, z);

  /* --- 植被与岩石（随机但避开道路、城镇、水面） --- */
  const busy = (x, z, pad) => {
    pad = pad || 6;
    if (W.roadDist(x, z) < 5 + pad * 0.4) return true;
    for (const p of Object.values(POI)) if (Math.hypot(x - p.x, z - p.z) < p.r * 0.95 + pad) return true;
    if (Math.pow((x - Water.x) / (Water.rx + 8), 2) + Math.pow((z - Water.z) / (Water.rz + 8), 2) < 1) return true;
    return false;
  };
  const inView = (x, z) => x > 14 && z > 14 && x < W.W - 14 && z < W.H - 14;
  // 树（草地/路边）、仙人掌（沙地）、枯树（岩山边）、灌木
  for (let i = 0; i < 2600; i++) {
    const x = rr(10, W.W - 10), z = rr(10, W.H - 10); if (!inView(x, z) || busy(x, z)) continue;
    const t = W.typeAt(x, z), hh = H(x, z), sl = W.slopeAt(x, z);
    if (t === 1 || t === 2) continue;
    const r = rnd();
    if ((t === 5 && r < 0.34) || (t === 3 && r < 0.22)) {
      const kind = rnd() < 0.5 ? 'tree' : 'palm';
      if (kind === 'palm' && t !== 3 && rnd() < 0.7) continue;
      const s = rr(0.85, 1.45);
      W.addProp(ensureMesh('tree_' + kind, () => makeTree(kind)), x, z, rnd() * TAU, s, { shadow: true });
      W.addCollider(x, z, 0.7 * s);
    } else if (t === 6 && r < 0.05) {
      const s = rr(0.8, 1.5); W.addProp(ensureMesh('cactus', () => makeTree('cactus')), x, z, rnd() * TAU, s, { shadow: true }); W.addCollider(x, z, 0.45 * s);
    } else if ((t === 0 || t === 6) && r > 0.988) {
      const s = rr(0.9, 1.8); W.addProp(ensureMesh('dead', () => makeTree('dead')), x, z, rnd() * TAU, s, { shadow: true }); W.addCollider(x, z, 0.4 * s);
    } else if (t === 4 && r > 0.45 && r < 0.62 && sl < 0.5) {
      const s = rr(1.2, 3.6) * (hh > 20 ? 1.6 : 1); W.addProp(ensureMesh('rock' + ((i % 5) + 1), () => makeRock(1, rpick(['#8a6e5a', '#7a6250', '#9a7a5c', '#6e5a52']))), x, z, rnd() * TAU, s, { shadow: true });
    } else if (t === 3 || t === 5 || t === 0) {
      if (r > 0.96) { const s = rr(0.7, 1.3); W.addProp(ensureMesh('bush', () => makeTree('bush')), x, z, rnd() * TAU, s, { shadow: true, low: true }); }
    }
  }
  // 大岩石 / 石柱群：沙漠与岩山点缀
  for (let i = 0; i < 220; i++) {
    const x = rr(20, W.W - 20), z = rr(20, W.H - 20); if (busy(x, z, 10)) continue;
    const t = W.typeAt(x, z); if (t !== 6 && t !== 4 && t !== 0) continue;
    if (W.slopeAt(x, z) > 0.36) continue;
    const s = rr(2.2, 5.5);
    W.addProp(ensureMesh('rock' + ((i % 5) + 1), () => makeRock(1, rpick(['#8a6e5a', '#7a6250', '#9a7a5c', '#6e5a52']))), x, z, rnd() * TAU, s, { shadow: true });
    W.addCollider(x, z, s * 0.95);
  }
  // 遗迹残柱（荒漠里散落的旧时代废墟）
  for (let i = 0; i < 46; i++) {
    const x = rr(40, W.W - 40), z = rr(40, W.H - 40); if (busy(x, z, 12)) continue;
    if (W.typeAt(x, z) !== 0 && W.typeAt(x, z) !== 6) continue;
    if (W.slopeAt(x, z) > 0.2) continue;
    const n = 2 + (i % 3), a0 = rnd() * TAU, R = rr(2.5, 4.5), hh = H(x, z);
    for (let k = 0; k < n; k++) { const a = a0 + k * 1.05, px = x + Math.cos(a) * R, pz = z + Math.sin(a) * R; const hgt = rr(3, 7); W.addProp(ensureMesh('pillar', () => { const b = new MB(); const c = C('#b09a80'), c2 = C('#8a7864'); b.box(0, 0.35, 0, 1.5, 0.7, 1.5, c2, {}); b.box(0, 0.7 + hgt / 2, 0, 1.05, hgt, 1.05, c, { spec: .1, top: c2 }); for (let q = 0; q < 4; q++) b.box(0, 1.2 + q * 1.4, 0, 1.14, 0.14, 1.14, c2, {}); b.box(0, 0.7 + hgt + 0.12, 0, 1.3, 0.24, 1.3, c2, {}); return b.build(); }), px, pz, a, rr(0.8, 1.25), { shadow: true }); W.addCollider(px, pz, 0.8); }
  }

  /* --- 拉多镇 --- */
  this.buildTown('lado', 100, 330, [
    { x: -18, z: -8, ry: 0.5, w: 8, d: 6.5, h: 3.4, wall: '#c2a07a', roofCol: '#9a3a2a', sign: '#f0e0b0', label: '旅馆', key: 'lado_inn' },
    { x: -4, z: -15, ry: 0.1, w: 7.5, d: 6, h: 3.2, wall: '#b89a74', roofCol: '#7a4a30', sign: '#ffd890', label: '道具店', key: 'lado_item' },
    { x: 15, z: -12, ry: -0.35, w: 9, d: 6.5, h: 3.6, wall: '#a89070', roofCol: '#6a5a52', roof: 'flat', sign: '#ffe8b0', label: '猎人办事处', key: 'lado_office' },
    { x: -19, z: 10, ry: 2.5, w: 8, d: 6, h: 3.3, wall: '#c8a888', roofCol: '#8a3a2a', sign: '#f0d0a0', label: '武器店', key: 'lado_weapon' },
    { x: -5, z: 16, ry: Math.PI + 0.12, w: 9, d: 7, h: 3.8, wall: '#9a9aa0', roofCol: '#4a5a6a', roof: 'flat', sign: '#d0e8ff', label: '战车装备', key: 'lado_tank' },
    { x: 15, z: 11, ry: -2.6, w: 8.5, d: 6.5, h: 3.4, wall: '#b09068', roofCol: '#555a60', roof: 'flat', sign: '#ffcf80', label: '修理店', key: 'lado_garage' },
  ], { name: '拉多镇', x: 100, z: 330 });

  /* --- 波布镇 --- */
  this.buildTown('bobu', 420, 240, [
    { x: -18, z: -12, ry: 0.45, w: 8.5, d: 6.5, h: 3.5, wall: '#c8a478', roofCol: '#a84430', sign: '#ffe0a0', label: '旅馆', key: 'bobu_inn' },
    { x: 0, z: -17, ry: 0.05, w: 9, d: 6.5, h: 3.4, wall: '#b89878', roofCol: '#8a4a30', sign: '#ffe0a0', label: '杂货店', key: 'bobu_item' },
    { x: 17, z: -10, ry: -0.4, w: 8.5, d: 6.5, h: 3.8, wall: '#a88868', roofCol: '#5a3a3a', sign: '#ffb060', label: '酒吧', key: 'bobu_bar', lit: true },
    { x: -17, z: 12, ry: 2.6, w: 9.5, d: 7, h: 3.9, wall: '#9a989e', roofCol: '#4a5262', roof: 'flat', sign: '#d0e8ff', label: '战车装备', key: 'bobu_tank' },
    { x: 14, z: 14, ry: -2.55, w: 8.5, d: 6.5, h: 3.4, wall: '#b09068', roofCol: '#555a60', roof: 'flat', sign: '#ffcf80', label: '修理店', key: 'bobu_garage' },
  ], { name: '波布镇', x: 420, z: 240 });

  this.buildCaveMouth();
  this.buildPass();
  this.buildFort();
  this.buildOasis();
  this.buildDuneSharkDen();
  this.buildRoadside();
  this.populatedNPCs = true;
};

World.addCollider = function (x, z, r) { this.colliders.push({ x, z, r }); };

World.buildTown = function (id, cx, cz, houses, info) {
  const W = this, H = (x, z) => W.heightAt(x, z);
  const town = { id, ...info, doors: [], npcs: [], cx, cz };
  World.towns = World.towns || {}; World.towns[id] = town;
  // 小型的风化围墙 / 路牌
  for (const h of houses) {
    const mesh = ensureMesh('house_' + id + '_' + h.key, () => makeHouse({ w: h.w, d: h.d, h: h.h, wall: h.wall, roofCol: h.roofCol, roof: h.roof || 'gable', floors: 1, sign: true, signCol: h.sign, lit: h.lit !== false, doorX: 0, sideWins: 2 }));
    const y = H(h.x + cx, h.z + cz);
    const s = 0.92;
    const p = W.addProp(mesh, h.x + cx, h.z + cz, h.ry, s, { shadow: true, y });
    // 碰撞盒：用旋转矩形
    W.colliders.push({ x: h.x + cx, z: h.z + cz, hx: (h.w / 2 + 0.35) * s, hz: (h.d / 2 + 0.35) * s, ry: h.ry, box: true });
    // 门的位置：房体本地 (0, d/2+1.8) 旋转后的世界坐标
    const dx = h.x + cx + Math.sin(h.ry) * (h.d / 2 + 2.2) * s, dz = h.z + cz + Math.cos(h.ry) * (h.d / 2 + 2.2) * s;
    // 门前的灯笼
    const lx = h.x + cx + Math.sin(h.ry) * (h.d / 2 + 0.9) * s + Math.cos(h.ry) * 1.6, lz = h.z + cz + Math.cos(h.ry) * (h.d / 2 + 0.9) * s - Math.sin(h.ry) * 1.6;
    W.addProp(ensureMesh('lamp', makeLamp), lx, lz, h.ry, 0.85, { shadow: true, y: H(lx, lz), noCollide: true });
    W.lamps.push([lx, H(lx, lz) + 3.1, lz, 1]);
    const door = { x: dx, z: dz, label: h.label, key: h.key, town: id, ry: h.ry, y: H(dx, dz) };
    town.doors.push(door); W.doors.push(door);
  }
  // 路灯 + 水井 + 杂物
  const slots = [[0, 0], [-8, 3], [9, -4], [-6, -6], [6, 7]];
  for (let i = 0; i < slots.length; i++) {
    let [ox, oz] = slots[i]; const a = h => h;
    const lx = cx + ox * 2.2 + Math.sin(i * 1.7) * 3, lz = cz + oz * 2.2 + Math.cos(i * 2.1) * 3;
    if (W.roadDist(lx, lz) < 4) { ox += 6; }
    const px = cx + ox * 2.2 + Math.sin(i * 1.7) * 3, pz = cz + oz * 2.2 + Math.cos(i * 2.1) * 3;
    const isLamp = i < 3;
    if (isLamp) { W.addProp(ensureMesh('lamp', makeLamp), px, pz, i * 1.3, 1, { shadow: true, y: H(px, pz) }); W.lamps.push([px, H(px, pz) + 3.6, pz, 1]); W.addCollider(px, pz, 0.5); }
    void a;
  }
  // 木桶木箱 + 围栏
  const cratePos = [[-11, 4], [11, 5], [-13, -3], [12, -6]];
  for (const [ox, oz] of cratePos) { const px = cx + ox, pz = cz + oz; if (W.roadDist(px, pz) < 3.5) continue; W.addDestructible(px, pz, rnd() < 0.5 ? 'barrel' : 'crate', rnd() * TAU); }
  const barrelPos = [[-9, 6], [8, -2], [-14, 2], [18, 2]];
  for (const [ox, oz] of barrelPos) { const px = cx + ox, pz = cz + oz; if (W.roadDist(px, pz) < 3.5) continue; W.addDestructible(px, pz, 'barrel', 0); }
};

World.addDestructible = function (x, z, kind, ry, o) {
  o = o || {};
  const mesh = kind === 'barrel' ? ensureMesh('barrel', makeBarrel) : ensureMesh('crate', makeCrate);
  const s = o.s || 1;
  const p = this.addProp(mesh, x, z, ry || 0, s, { shadow: true, kind, destructible: true });
  const col = { x, z, r: (kind === 'barrel' ? 0.62 : 0.78) * s };
  this.colliders.push(col);
  const t = { kind, pos: [x, p.y + 0.6, z], r: (kind === 'barrel' ? 0.65 : 0.85) * s, hp: kind === 'barrel' ? 1 : 2, prop: p, col, dead: false, burn: 0, timer: 0, x, z };
  (this.things = this.things || []).push(t);
  p.thing = t;
  return t;
};

/* ---------- 南洞入口 ---------- */
World.buildCaveMouth = function () {
  const W = this, P = POI.cave, x = P.x, z = P.z, y = this.heightAt(x, z);
  // 一座岩石拱门：左右两根粗岩柱 + 横梁
  const arch = ensureMesh('cavemouth', () => {
    const b = new MB(), c = C('#6a5648'), c2 = C('#4a3c36'), c3 = C('#8a725e');
    const mk = (X, Y, Z, s, col, col2) => { const r = new MB(); reseed((X * 13 + Z * 7 + s * 100) | 0 || 1); const seg = 8, rings = 6, pts = []; for (let j = 0; j <= rings; j++) { const v = j / rings, phi = v * Math.PI; for (let i = 0; i <= seg; i++) { const th = i / seg * TAU; const n = 0.78 + rnd() * 0.44; pts.push([Math.cos(th) * Math.sin(phi) * n * s, Math.cos(phi) * n * s, Math.sin(th) * Math.sin(phi) * n * s]); } } for (let j = 0; j < rings; j++) for (let i = 0; i < seg; i++) { const a = pts[j * (seg + 1) + i], bb = pts[(j + 1) * (seg + 1) + i], cc = pts[(j + 1) * (seg + 1) + i + 1], dd = pts[j * (seg + 1) + i + 1]; const near = (a[0] + bb[0] + cc[0] + dd[0]) / 4; const nc = [a[0] / s, a[1] / s, a[2] / s]; const nn = Math.hypot(nc[0], nc[1], nc[2]) || 1; col && 0; const e1 = [bb[0] - a[0], bb[1] - a[1], bb[2] - a[2]], e2 = [dd[0] - a[0], dd[1] - a[1], dd[2] - a[2]]; const fn = V3.cross(e1, e2); const sh = 0.6 + 0.4 * clamp(((a[1] + bb[1]) / 2) / s * 0.5 + 0.5, 0, 1); const bc = near > s * 0.2 ? col2 : col; void nc; void nn; const v0 = b.vert(X + a[0], Y + a[1], Z + a[2], fn[0], fn[1], fn[2], mul3(bc, 0.75 + 0.3 * ((j % 2) ? 1 : 0.8)), .06, 0), v1 = b.vert(X + bb[0], Y + bb[1], Z + bb[2], fn[0], fn[1], fn[2], bc, .06, 0), v2 = b.vert(X + cc[0], Y + cc[1], Z + cc[2], fn[0], fn[1], fn[2], bc, .06, 0), v3 = b.vert(X + dd[0], Y + dd[1], Z + dd[2], fn[0], fn[1], fn[2], bc, .06, 0); b.quad(v0, v1, v2, v3); } }; mk(-8.5, 8.5, 0, 7.5, c, c3); mk(8.5, 8.5, 0, 8, c2, c); mk(0, 15.5, 0, 9.5, c, c3); mk(-14, 5.5, 2, 5, c2, c); mk(14, 5, 2, 5.5, c, c2); return b.build(); });
  W.addProp(arch, x, z, 0.3, 1.15, { shadow: true, y: y - 0.5 });
  // 洞口后方的黑色"入口"
  const portal = ensureMesh('caveportal', () => { const b = new MB(); const d = C('#050508'); b.face([-5.2, 0, 0], [5.2, 0, 0], [5.2, 9.5, 0], [-5.2, 9.5, 0], d, 0, 0); b.face([5.2, 0, 0], [-5.2, 0, 0], [-5.2, 9.5, 0], [5.2, 9.5, 0], d, 0, 0); return b.build(); });
  W.addProp(portal, x - Math.sin(0.3) * 2.2, z - Math.cos(0.3) * 2.2, 0.3, 1.15, { shadow: false, y: y - 0.5, emit: 0 });
  W.colliders.push({ x: x - 9.5, z: z + 3, r: 8 }, { x: x + 9.5, z: z - 3, r: 8 }, { x: x + 1, z: z - 9, r: 8.5 });
  World.caveDoor = { x: x + Math.sin(0.3) * 5.5 + 1, z: z + Math.cos(0.3) * 5.5, label: '拉多南洞', key: 'cave_enter' };
  // 路牌
  W.addProp(ensureMesh('sign', makeSign), x + 13, z + 16, 0.4, 1, { shadow: true, y: this.heightAt(x + 13, z + 16) });
  W.addProp(ensureMesh('sign', makeSign), x - 12, z + 12, -0.3, 1, { shadow: true, y: this.heightAt(x - 12, z + 12) });
};

/* ---------- 山口：巨炮 ---------- */
World.buildPass = function () {
  const W = this, P = POI.pass, x = P.x, z = P.z, y = this.heightAt(x, z);
  // 两侧的岩石路障（物理挡住路，必须打掉巨炮才打开）
  const barMesh = ensureMesh('passwall', () => { const b = new MB(), c = C('#6e5a4c'), c2 = C('#54443a'); for (let i = 0; i < 7; i++) { const s = 3.2 + (i % 3) * 1.3; b.box(-21 + i * 7 + (i % 2) * 1.5, s * 0.5, (i % 3 - 1) * 1.6, 6.5, s * 1.6, 5 + (i % 2) * 2, i % 2 ? c : c2, { spec: .05, taper: 1.2, top: mul3(c, 1.1) }); } return b.build(); });
  W.passBarricade = W.addProp(barMesh, x, z + 2, 0.05, 1, { shadow: true, y: y - 0.2 });
  W.passCollider = { x: x, z: z, hx: 5.5, hz: 26, ry: 0.05, box: true };
  W.colliders.push(W.passCollider);
  // 巨炮炮台：基座 + 可旋转炮塔 + 长炮管
  const base = ensureMesh('cannonBase', () => { const b = new MB(), d = C('#55585e'), d2 = C('#3a3c42'), r = C('#7a2a22'); b.box(0, 0.9, 0, 7, 1.8, 7, d2, { spec: .3 }); b.cyl(0, 1.8, 0, 0, 3.0, 0, 3.0, 2.5, 14, d, { spec: .4 }); b.cyl(0, 3.0, 0, 0, 3.4, 0, 2.5, 2.2, 14, r, { spec: .45 }); for (let i = 0; i < 6; i++) { const a = i / 6 * TAU; b.box(Math.cos(a) * 2.9, 2.3, Math.sin(a) * 2.9, 0.5, 1.6, 0.5, d2, { spec: .3 }); } return b.build(); });
  const tur = ensureMesh('cannonTurret', () => { const b = new MB(), d = C('#4a4e56'), d2 = C('#2e3038'), r = C('#8a2a20'); b.box(0, 0.7, -0.4, 4.2, 2.0, 3.6, d, { spec: .4, top: mul3(d, 1.3), taper: .5 }); b.box(0, 0.8, 1.5, 3.2, 1.5, 1.2, r, { spec: .4 }); b.box(-1.5, 1.85, -0.4, 0.5, 0.5, 1.2, d2, {}); b.box(1.5, 1.85, -0.4, 0.5, 0.5, 1.2, d2, {}); b.box(0, 2.3, -0.8, 1.2, 0.5, 1.4, d2, { spec: .3 }); return b.build(); });
  const gun = ensureMesh('cannonGun', () => { const b = new MB(), d = C('#3a3e46'), d2 = C('#565c68'); b.cyl(0, 0, 0, 0, 0, 4.2, 0.62, 0.5, 12, d, { spec: .6 }); b.cyl(0, 0, 4.2, 0, 0, 4.7, 0.7, 0.66, 12, d2, { spec: .6 }); b.cyl(0, 0, 4.7, 0, 0, 6.4, 0.52, 0.46, 12, d, { spec: .6 }); b.cyl(0, 0, 6.0, 0, 0, 6.3, 0.62, 0.62, 12, d2, { spec: .7 }); b.cyl(0, 0, 6.4, 0, 0, 6.9, 0.7, 0.74, 12, d2, { spec: .7 }); return b.build(); });
  W.passTurret = { x, z, y: y + 3.2, base, tur, gun, yaw: 0.0, pitch: 0.05, hp: 1, maxHp: 1, dead: false, charge: 0, fireCd: 2, active: false, flash: 0 };
  W.addProp(ensureMesh('sign', makeSign), x - 9, z + 22, 0.2, 1.1, { shadow: true, y: this.heightAt(x - 9, z + 22) });
  W.addProp(ensureMesh('crate', makeCrate), x + 8, z + 14, 0.4, 1.1, { shadow: true, y: this.heightAt(x + 8, z + 14) });
  W.addCollider(x + 8, z + 14, 0.9);
};

/* ---------- 匪帮据点 ---------- */
World.buildFort = function () {
  const W = this, P = POI.fort, x = P.x, z = P.z, y = P.h;
  // 围墙：矩形 60 × 50（x ±30, z ±25），正面（南，+z）有大门
  const wallH = 7.5, wallT = 2.4, hx = 30, hz = 25;
  const wall = ensureMesh('fortwall', () => { const b = new MB(), c = C('#5a5f6a'), c2 = C('#3e424c'), c3 = C('#6e7480'); const seg = (x0, z0, x1, z1) => { const L = Math.hypot(x1 - x0, z1 - z0), ry = Math.atan2(x1 - x0, z1 - z0); const mm = new MB(); mm.box(0, wallH / 2, 0, wallT, wallH, L, c, { spec: .25, top: c3 }); for (let i = 0; i <= Math.floor(L / 4); i++) { const zz = -L / 2 + i * 4; mm.box(-wallT / 2, wallH + 0.5, zz, 0.7, 1.0, 2.2, c2, { spec: .2 }); } mm.box(0, 0.5, 0, wallT + 0.8, 1.0, L, c2, { spec: .15 }); const v0 = b.nv; b.p.push(...mm.p); b.n.push(...mm.n); b.c.push(...mm.c); b.m.push(...mm.m); b.u.push(...mm.u); for (let v = v0; v < mm.nv; v++) { const px = mm.p[v * 3], pz = mm.p[v * 3 + 2]; const wx = px * Math.cos(ry) + pz * Math.sin(ry), wz = -px * Math.sin(ry) + pz * Math.cos(ry); b.p[v * 3] = (x0 + x1) / 2 + wx; b.p[v * 3 + 2] = (z0 + z1) / 2 + wz; const nx = mm.n[v * 3], nz = mm.n[v * 3 + 2]; b.n[v * 3] = nx * Math.cos(ry) + nz * Math.sin(ry); b.n[v * 3 + 2] = -nx * Math.sin(ry) + nz * Math.cos(ry); } for (const ii of mm.i) b.i.push(ii + v0); b.nv += mm.nv; }; void seg; return b.build(); });
  void wall; void y;
  // 用简单的 prop 拼接四面墙（每段是一个 box mesh）
  const segMesh = (L) => ensureMesh('fortseg' + Math.round(L), () => { const mm = new MB(), c = C('#5a5f6a'), c2 = C('#3e424c'), c3 = C('#6e7480'); mm.box(0, wallH / 2, 0, wallT, wallH, L, c, { spec: .25, top: c3 }); for (let i = 0; i <= Math.floor(L / 4); i++) { const zz = -L / 2 + i * 4 + 2; mm.box(-wallT / 2, wallH + 0.5, zz, 0.7, 1.0, 2.2, c2, { spec: .2 }); } mm.box(0, 0.5, 0, wallT + 0.8, 1.0, L, c2, { spec: .15 }); return mm.build(); });
  const put = (px, pz, ry, L) => { const gy = W.heightAt(px, pz); W.addProp(segMesh(L), px, pz, ry, 1, { shadow: true, y: gy + 0.0 }); W.colliders.push({ x: px, z: pz, hx: wallT / 2 + 0.4, hz: L / 2, ry, box: true }); };
  // 北墙 / 西墙 / 东墙
  put(x, z - hz, Math.PI / 2, hx * 2 + wallT); put(x - hx, z, 0, hz * 2); put(x + hx, z, 0, hz * 2);
  // 南墙：中间留 12m 的门口
  const gw = 6.5; put(x - (hx + gw) / 2, z + hz, Math.PI / 2, hx - gw); put(x + (hx + gw) / 2, z + hz, Math.PI / 2, hx - gw);
  // 角楼
  const tower = ensureMesh('forttower', () => { const mm = new MB(), c = C('#4e5460'), c2 = C('#343842'), c3 = C('#6a707c'); mm.box(0, 5.5, 0, 7, 11, 7, c, { spec: .25, top: c3 }); mm.box(0, 11.4, 0, 8.2, 0.8, 8.2, c3, {}); for (const sx of [-1, 1]) for (const sz of [-1, 1]) mm.box(sx * 3.6, 12.2, sz * 3.6, 1.4, 1.2, 1.4, c2, {}); mm.box(0, 8.2, 3.55, 1.0, 2.4, 0.3, C('#141820'), { emit: 0 }); return mm.build(); });
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) { const px = x + sx * hx, pz = z + sz * hz; W.addProp(tower, px, pz, 0, 1, { shadow: true, y: W.heightAt(px, pz) - 1.5 }); W.colliders.push({ x: px, z: pz, r: 5.2 }); }
  // 大门（铁门，可被铁头弹轰开）
  W.fortGate = { x: x, z: z + hz, y: W.heightAt(x, z + hz), w: gw * 2 + wallT, h: 8.0, open: false, hp: 1 };
  const gateMesh = ensureMesh('fortgate', () => { const mm = new MB(), c = C('#6a5a3c'), c2 = C('#3a3428'), c3 = C('#8a7a5a'); mm.box(0, 4.0, 0, 13.4, 8.0, 1.4, c, { spec: .5, top: c3 }); for (let i = -3; i <= 3; i++) mm.box(i * 1.9, 4.0, 0, 0.3, 8.0, 1.6, c2, { spec: .4 }); for (let i = 0; i < 3; i++) mm.box(0, 1.4 + i * 2.5, 0, 13.5, 0.35, 1.6, c2, { spec: .4 }); for (let i = -2; i <= 2; i++) mm.box(i * 2.7, 8.4, 0, 1.4, 1.2, 1.5, c2, {}); mm.box(0, 4.2, 0.75, 3.4, 3.4, 0.2, C('#8a2a20'), { spec: .3 }); return mm.build(); });
  W.fortGate.prop = W.addProp(gateMesh, x, z + hz, 0, 1, { shadow: true, y: W.fortGate.y - 0.3 });
  { const gp = W.fortGate.prop; const gi = W.props.indexOf(gp); if (gi >= 0) W.props.splice(gi, 1); } // 由 drawProps 单独绘制（带受击闪光）
  W.fortGate.collider = { x, z: z + hz, hx: 0.9, hz: 7.2, ry: Math.PI / 2, box: true };
  W.colliders.push(W.fortGate.collider);
  // 据点内部：地面金属板平台、营房、牢房
  const yard = ensureMesh('fortyard', () => { const mm = new MB(), c = C('#6a6a66'), c2 = C('#55554f'); mm.box(0, 0.25, 0, 58, 0.5, 48, c2, { spec: .45 }); for (let i = -4; i <= 4; i++) mm.box(i * 6.4, 0.52, 0, 0.16, 0.04, 47, c, { spec: .55 }); for (let j = -3; j <= 3; j++) mm.box(0, 0.52, j * 6.6, 57, 0.04, 0.16, c, { spec: .55 }); return mm.build(); });
  W.addProp(yard, x, z, 0, 1, { shadow: false, y: W.heightAt(x, z) + 0.05 });
  // 营房（三座）与围墙灯
  const barrack = ensureMesh('barrack', () => makeHouse({ w: 11, d: 7, h: 3.6, wall: '#5a6068', roofCol: '#3a3e46', roof: 'flat', floors: 1, lit: true, door: true, sideWins: 3, doorCol: '#33383e' }));
  const br = [[-16, -12, 0.15], [4, -15, -0.1], [17, 12, -1.45]];
  for (const [ox, oz, ry] of br) { const px = x + ox, pz = z + oz; W.addProp(barrack, px, pz, ry, 1, { shadow: true, y: W.heightAt(px, pz) + 0.5 }); W.colliders.push({ x: px, z: pz, hx: 6, hz: 4.2, ry, box: true }); }
  // 武器箱 / 油桶
  for (const [ox, oz] of [[-10, 2], [-8, 4], [10, -2], [12, 0], [-20, 8], [20, -6]]) W.addDestructible(x + ox, z + oz, rnd() < 0.55 ? 'barrel' : 'crate', rnd() * TAU);
  // 牢房：北侧的一间小铁屋，门朝向 +z（朝院子）
  const cell = ensureMesh('cellblock', () => { const mm = new MB(), c = C('#4a4e58'), c2 = C('#2e323a'), c3 = C('#6a707c'); mm.box(0, 3, 0, 9, 6, 7, c, { spec: .3, top: c3 }); mm.box(0, 6.3, 0, 9.6, 0.6, 7.6, c2, {}); mm.box(0, 1.8, 3.56, 2.6, 3.6, 0.3, c2, { spec: .3 }); for (let i = -2; i <= 2; i++) mm.box(i * 0.5, 1.8, 3.75, 0.14, 3.5, 0.14, c3, { spec: .6 }); mm.box(0, 2.1, 3.8, 2.4, 0.14, 0.14, c3, { spec: .6 }); mm.box(-2.8, 4.2, 3.56, 1.3, 1.1, 0.1, C('#ffd890'), { emit: .8 }); mm.box(2.8, 4.2, 3.56, 1.3, 1.1, 0.1, C('#ffd890'), { emit: .8 }); return mm.build(); });
  W.fortCell = { x: x - 1, z: z - 15, y: W.heightAt(x - 1, z - 15) + 0.5 };
  W.addProp(cell, W.fortCell.x, W.fortCell.z, 0, 1, { shadow: true, y: W.fortCell.y });
  W.colliders.push({ x: W.fortCell.x, z: W.fortCell.z, hx: 5.0, hz: 4.0, ry: 0, box: true });
  // 路灯
  for (const [ox, oz] of [[-8, 20], [8, 20], [-24, 0], [24, 0], [0, -4]]) { const px = x + ox, pz = z + oz; W.addProp(ensureMesh('lamp', makeLamp), px, pz, 0, 1.1, { shadow: true, y: W.heightAt(px, pz) + 0.4 }); W.lamps.push([px, W.heightAt(px, pz) + 4.2, pz, 1]); }
  // 南墙外侧的门牌
};

/* ---------- 绿洲 ---------- */
World.buildOasis = function () {
  const W = this, cx = Water.x, cz = Water.z;
  for (let i = 0; i < 26; i++) {
    const a = i / 26 * TAU + rr(-0.15, 0.15), R = rr(1.06, 1.5), x = cx + Math.cos(a) * Water.rx * 1.2 * R / 1.2, z = cz + Math.sin(a) * Water.rz * 1.25 * R;
    const hh = W.heightAt(x, z); if (hh < Water.y + 0.3 || hh > Water.y + 4) continue;
    if (W.roadDist(x, z) < 6) continue;
    if (i % 3 !== 0) { const s = rr(1.1, 1.7); W.addProp(ensureMesh('tree_palm', () => makeTree('palm')), x, z, rnd() * TAU, s, { shadow: true }); W.addCollider(x, z, 0.5 * s); }
    else W.addProp(ensureMesh('rock' + ((i % 5) + 1), () => makeRock(1, '#9a7a5c')), x, z, rnd() * TAU, rr(0.6, 1.5), { shadow: true });
  }
};

/* ---------- 大沙漠 ---------- */
World.buildDuneSharkDen = function () {
  const W = this, P = POI.shark;
  // 巨大的兽骨（沙鲨曾经吞下的猎物残骸）
  const bone = ensureMesh('bones', () => { const b = new MB(), c = C('#e8dcc0'), c2 = C('#b8aa90'); for (let i = 0; i < 9; i++) { const a = -0.9 + i * 0.22; b.cyl(Math.cos(a) * 6, 0.4, Math.sin(a) * 3 - 3, Math.cos(a) * 11, 3.6 + Math.sin(i * 0.6) * 1.2, Math.sin(a) * 4 - 2, 0.22, 0.12, 6, c, { spec: .2 }); } b.sph(0, 0.6, 5, 1.8, 1.3, 1.6, 8, 5, c2, {}); b.box(-7, 1.8, 8, 0.5, 4.2, 0.5, c, {}); b.box(7, 1.6, 8, 0.5, 3.8, 0.5, c, {}); return b.build(); });
  W.addProp(bone, P.x - 22, P.z + 20, 0.6, 1.3, { shadow: true });
  W.addProp(ensureMesh('sign', makeSign), P.x - 38, P.z + 42, 0.5, 1.1, { shadow: true });
  // 几块风蚀石
  for (let i = 0; i < 14; i++) { const a = rnd() * TAU, R = rr(30, 62), x = P.x + Math.cos(a) * R, z = P.z + Math.sin(a) * R * 0.8; if (Math.abs(W.heightAt(x, z) - P.h) > 6) continue; W.addProp(ensureMesh('rock' + ((i % 5) + 1), () => makeRock(1, rpick(['#c8925a', '#b8804e']))), x, z, rnd() * TAU, rr(1, 2.6), { shadow: true }); }
};

/* ---------- 路标与海报 ---------- */
World.buildRoadside = function () {
  const W = this;
  const spots = [[120, 345, 0.4], [180, 322, 0.9], [270, 215, 0.5], [350, 216, -0.4], [455, 222, 0.7], [500, 180, 0.5], [540, 118, 0.4], [450, 272, -0.6]];
  for (const [x, z, ry] of spots) { if (W.roadDist(x, z) < 5) continue; const y = W.heightAt(x, z); W.addProp(ensureMesh('sign', makeSign), x, z, ry, 1, { shadow: true, y }); W.addCollider(x, z, 0.6); }
  // 一盏废弃的路灯在这条旧路上
  for (const [x, z] of [[90, 316], [230, 236], [338, 194], [432, 254]]) { if (W.roadDist(x, z) < 5.5) continue; W.addProp(ensureMesh('lamp', makeLamp), x, z, 0.6, 1, { shadow: true, y: W.heightAt(x, z) }); W.lamps.push([x, W.heightAt(x, z) + 3.6, z, 1]); }
};

/* ---------- NPC（简单游走） ---------- */
World.addNPC = function (o) {
  // o:{x,z,ry,kind:'hunter'|...,name,talk:async()=>{},wander}
  const m = o.mesh || ensureMesh('person_' + o.kind, () => makePerson(PERSON_DEF[o.kind] || {}));
  const y = this.heightAt(o.x, o.z);
  const n = { x: o.x, y, z: o.z, hx: o.x, hz: o.z, ry: o.ry || 0, ryT: o.ry || 0, mesh: o.meshKey || (m.obj || (m.obj = { body: m })), body: m, kind: o.kind, name: o.name, talk: o.talk, wander: o.wander || 0, walk: 0, speed: o.speed || 1.4, label: o.label || o.name, node: o.node, bob: rnd() * 9, r: 0.5 };
  (this.npcs = this.npcs || []).push(n); return n;
};
World.addDog = function (o) {
  const m = ensureMesh('dog', makeDog); const y = this.heightAt(o.x, o.z);
  const n = { x: o.x, y, z: o.z, hx: o.x, hz: o.z, ry: 0, ryT: 0, body: m, kind: 'dog', name: '狗', talk: o.talk, wander: o.wander || 1, walk: 0, speed: 2.2, label: '', node: o.node, r: 0.5, bob: 0 };
  this.npcs.push(n); return n;
};
World.updateNPCs = function (dt, t) {
  for (const n of (this.npcs || [])) {
    if (n.hidden) continue;
    if (n.wander && !UI.busy() && Game.mode !== 'cave') {
      n.walk -= dt;
      if (n.walk <= 0 && rnd() < dt * 0.35) {
        const a = rnd() * TAU, R = n.wander === true ? 3 : n.wander, tx = n.hx + Math.cos(a) * R, tz = n.hz + Math.sin(a) * R;
        if (Math.hypot(tx - Tank.pos[0], tz - Tank.pos[2]) > 6 && this.drivable(tx, tz)) { n.ryT = Math.atan2(tx - n.x, tz - n.z); n.tx = tx; n.tz = tz; n.walk = 1 + rnd() * 2.2; }
      }
      if (n.walk > 0 && n.tx !== undefined) {
        const dx = n.tx - n.x, dz = n.tz - n.z, d = Math.hypot(dx, dz);
        if (d > 0.2) { n.x += dx / d * n.speed * dt; n.z += dz / d * n.speed * dt; } else { n.walk = 0; }
      }
    }
    if (n.ry !== n.ryT) n.ry += angDiff(n.ry, n.ryT) * Math.min(1, dt * 6);
    n.y = this.heightAt(n.x, n.z);
  }
};
World.drawNPCs = function (opts) {
  const t = FRAME / 60;
  for (const n of (this.npcs || [])) {
    if (n.hidden) continue;
    const dx = n.x - GLR.cam.eye[0], dz = n.z - GLR.cam.eye[2]; if (dx * dx + dz * dz > 150 * 150) continue;
    const bob = Math.abs(n.walk > 0 ? Math.sin(t * 11 + n.bob) * 0.08 : Math.sin(t * 1.8 + n.bob) * 0.015);
    const M = M4.trs(MAT1, [n.x, n.y + bob, n.z], n.ry, 0, 0, n.kind === 'dog' ? 1 : 1);
    GLR.draw(n.body, M, opts || {});
  }
};
const MAT1 = new Float32Array(16), MAT2 = new Float32Array(16), MAT3 = new Float32Array(16);

/* ---------- 绘制全部道具 ---------- */
World.drawProps = function () {
  const eye = GLR.cam.eye, t = GLR.time;
  // 远处裁剪 230m
  for (const p of this.props) {
    if (p.dead) continue;
    const dx = p.x - eye[0], dz = p.z - eye[2]; if (dx * dx + dz * dz > 230 * 230) continue;
    const M = p.m || (p.m = new Float32Array(16));
    M4.trs(M, [p.x, p.y, p.z], p.ry, 0, 0, p.s);
    const o = p.opt;
    GLR.draw(p.mesh, M, o);
  }
  // NPC
  this.drawNPCs();
  // 巨炮
  const pt = this.passTurret;
  if (pt && !pt.dead) {
    const mb = STATIC_M; M4.trs(mb, [pt.x, pt.y - 3.2, pt.z], pt.yaw, 0, 0, 1); GLR.draw(pt.base, mb, {});
    M4.trs(mb, [pt.x, pt.y, pt.z], pt.yaw, 0, 0, 1); GLR.draw(pt.tur, mb, { flash: pt.flash > 0 ? (pt.flash * 0.4) : 0 });
    M4.trs(mb, [pt.x + Math.sin(pt.yaw) * 1.9, pt.y + 0.7 * Math.cos(pt.pitch) + 0.0, pt.z + Math.cos(pt.yaw) * 1.9], pt.yaw, -pt.pitch, 0, 1);
    GLR.draw(pt.gun, mb, {});
  }
  // 据点大门
  const fg = this.fortGate;
  if (fg && !fg.open) { const M = fg.prop.m || (fg.prop.m = new Float32Array(16)); M4.trs(M, [fg.x, fg.y - 0.3, fg.z], 0, 0, 0, 1); GLR.draw(fg.prop.mesh, M, { flash: fg.flash || 0 }); fg.flash = Math.max(0, (fg.flash || 0) - 0.05); }
};
const STATIC_M = new Float32Array(16);
World.shadowProps = function (vpS) {
  // 只给 90m 内的较大道具投阴影
  const eye = GLR.cam.eye, R2 = 95 * 95;
  for (const p of this.props) {
    if (p.dead || p.shadow === false) continue;
    const dx = p.x - eye[0], dz = p.z - eye[2]; if (dx * dx + dz * dz > R2) continue;
    if (p.low) continue;
    const M = p.m || (p.m = new Float32Array(16)); M4.trs(M, [p.x, p.y, p.z], p.ry, 0, 0, p.s);
    GLR.drawShadowMesh(p.mesh, M);
  }
  for (const n of (this.npcs || [])) { if (n.hidden) continue; const dx = n.x - eye[0], dz = n.z - eye[2]; if (dx * dx + dz * dz > R2) continue; M4.trs(MAT1, [n.x, n.y, n.z], n.ry, 0, 0, 1); GLR.drawShadowMesh(n.body, MAT1); }
  const pt = this.passTurret; if (pt && !pt.dead) { M4.trs(MAT1, [pt.x, pt.y - 3.2, pt.z], pt.yaw, 0, 0, 1); GLR.drawShadowMesh(pt.base, MAT1); M4.trs(MAT1, [pt.x, pt.y, pt.z], pt.yaw, 0, 0, 1); GLR.drawShadowMesh(pt.tur, MAT1); }
  const fg = this.fortGate; if (fg && !fg.open) { M4.trs(MAT1, [fg.x, fg.y - 0.3, fg.z], 0, 0, 0, 1); GLR.drawShadowMesh(fg.prop.mesh, MAT1); }
};

/* ---------- 城镇 NPC / 路牌 / 宝箱 ---------- */
World.populateNPCs = function () {
  const W = this, say = (t, n) => UI.say(t, n);
  const add = (kind, x, z, name, ry, talk, o) => W.addNPC(Object.assign({ kind, x, z, name, ry: ry || 0, talk, ...(o || {}) }, o && o.node !== undefined ? {} : {}));
  W.townNPCs = [
    /* 拉多镇 */
    add('woman', 95, 327, '镇上的女人', 0.8, async () => { await say('半个月前，一伙开着改装车的恶棍从镇外经过。\n车上绑着一个系着红色发带的姑娘……', '镇上的女人'); await say('他们往东边的山口去了。可怜的孩子。', '镇上的女人'); if (!G.flags.heard) { G.flags.heard = 1; await say('…………妮娜。', '红狼'); } }),
    add('elder', 106, 323, '老人', -0.6, () => say(['大破坏那天，天空烧了七天七夜。', '听说那是一台叫「诺亚」的电脑干的好事……\n你信吗，年轻人？'], '老人')),
    add('drunk', 111, 335, '醉汉', -1.2, () => say(G.flags.cannon ? '巨炮被干掉了！？嗝……我一定是喝多了。' : ['东边的山口？别想了！\n那儿趴着一门「巨炮」，过路的战车全被轰成了废铁。', '赏金 3000G 呢……嗝。\n它每开几炮就要装填一发大的，挨上一发可就完了。'], '醉汉'), { wander: 2.5 }),
    W.addDog({ x: 91, z: 334, wander: 2, talk: async () => { Snd.sfx('blip'); await say('汪！汪汪！'); } }),
    add('kid', 104, 341, '少年', Math.PI, () => say(['红狼大叔！我决定了，总有一天我也要成为怪物猎人！', '老爸说要和我断绝父子关系……\n哼，管他呢！'], '少年'), { node: 'kidTown' }),
    /* 波布镇 */
    add('hunter', 414, 236, '老猎人', 1.5, () => say(['沙鲨那畜生会潜进沙子里。\n那时候开炮纯属浪费弹药。', '等它浮上来咬你的那一下——再狠狠地还回去。'], '老猎人')),
    add('girl', 427, 245, '小女孩', -1.0, () => say('大叔的战车好红呀！\n像夕阳一样！', '小女孩'), { wander: 2.2 }),
    add('man', 425, 229, '镇民', 0.3, () => say(['东北方向那座据点，是戈麦斯一伙的老巢。', '铁门厚得吓人，普通炮弹连个坑都打不出来。'], '镇民')),
    add('woman', 410, 246, '镇上的女人', 1.9, () => say('战车的装甲片掉光了以后，炮弹可就直接招呼到人身上了。\n记得多带几个装甲包。', '镇上的女人')),
  ];
  /* 路牌 */
  W.signs = [
    { x: 100 + 6, z: 352 - 12, talk: () => say('路牌：「拉多镇」\n南边是拉多南洞。东边是山口。') },
    { x: POI.pass.x - 4, z: POI.pass.z + 26, talk: () => say('路牌：「东——山口」\n下面有一行小字：过路战车请勿停留。') },
    { x: POI.bobu.x - 16, z: POI.bobu.z + 24, talk: () => say('路牌：「波布镇」\n东北通往匪帮据点，东南是大沙漠。') },
    { x: POI.fort.x - 16, z: POI.fort.z + 46, talk: () => say('路牌：「戈麦斯匪帮据点」\n擅入者格杀勿论。') },
    { x: POI.shark.x - 30, z: POI.shark.z + 44, talk: () => say('歪歪斜斜的木牌：\n「沙（鲨）出没　注意」') },
  ];
  W.signs.forEach(s => { s.y = W.heightAt(s.x, s.z); });
  /* 宝箱 */
  W.chests = [
    { x: 100 + 12, z: 352 - 0, yaw: 0.4, loot: ['item', 'cap', 3] },
  ];
  W.chests.forEach(c => { c.y = W.heightAt(c.x, c.z); c.prop = null; });
};
World.resetState = function () {
  // 新游戏：恢复被摧毁的物体 / 宝箱 / NPC 隐藏
  this.chests.forEach(c => { c.taken = false; });
  this._reset = true; Sk.override = null;
  if (typeof Cave !== 'undefined') { Cave.active = false; Cave.bossStarted = false; }
};
