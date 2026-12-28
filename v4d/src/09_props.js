/* =====================================================================
 *  09 布景：城镇、建筑、植被、岩石、可破坏物、NPC 与碰撞
 * ===================================================================== */
MESH.cache = {};
function ensureMesh(key, fn) { if (!MESH.cache[key]) MESH.cache[key] = fn(); return MESH.cache[key]; }
function staticMat(x, y, z, ry, s) { return M4.trs(new Float32Array(16), [x, y, z], ry || 0, 0, 0, s === undefined ? 1 : s); }

/* 模型懒加载器：MESH.tank / barrel / crate / sign / lamp 等按需构建并缓存 */
Object.defineProperties(MESH, {
  tank: { get() { return this._tank || (this._tank = makeTank()); }, set(v) { this._tank = v; } },
  barrel: { get() { return ensureMesh('barrel', makeBarrel); } }, crate: { get() { return ensureMesh('crate', makeCrate); } }, sign: { get() { return ensureMesh('sign', makeSign); } },
  tree_palm: { get() { return ensureMesh('tree_palm', () => makePalm(0)); } }, tree_tree: { get() { return ensureMesh('tree_tree', () => makeTamarisk(0)); } },
  cactus: { get() { return ensureMesh('cactus', () => makeSaguaro(0)); } }, dead: { get() { return ensureMesh('dead', () => makeDeadTree(0)); } }, bush: { get() { return ensureMesh('bush', () => makeScrub(0)); } },
  lamp: { get() { return ensureMesh('lamp', makeLamp); } },
});

/* =====================================================================
 *  04p 人物建模：真实比例的程序化角色（约 1.75m：头 0.23m ≈ 身高 1/7.6，肩宽 0.44m，腿长 0.86m）
 *  分件：骨盆 / 躯干(+外套、下摆、腰带、领口) / 头(脸、眼、鼻、耳、发、帽、围巾、胡须) /
 *        左臂、右臂(上臂、前臂、手；肘部可弯) / 左腿、右腿(大腿、小腿、靴)
 *  makePerson(o) 返回 { body(静止站姿完整网格), parts:{...}, dims:{ hipY, shY, ... } }
 * ===================================================================== */
function makePerson(o) {
  o = Object.assign({ coat: '#5a4a3a', pants: '#3a3430', skin: '#e0b088', hair: '#2a1e1a', hat: null, hatCol: '#5a4632', hatBand: '#2a1f18', cape: null, coatLen: 0.34, scarf: null, tall: 1, broad: 1, bulk: 1, beard: null, longHair: false, sleeves: null, boots: '#2a1c14', belt: '#241a14' }, o);
  const COAT = C(o.coat), COAT_D = mul3(COAT, 0.74), COAT_L = mul3(COAT, 1.16), PANTS = C(o.pants), PANTS_D = mul3(PANTS, 0.72), SKIN = C(o.skin), SKIN_D = mul3(SKIN, 0.82), HAIR = C(o.hair), HAIR_L = mul3(HAIR, 1.3), DARK = C('#1a1210'), BOOT = C(o.boots), BOOT_L = mul3(BOOT, 1.35), BELT = C(o.belt), BUCKLE = C('#c8a050'), SLEEVE = o.sleeves ? C(o.sleeves) : COAT, LIP = mul3(SKIN, 0.62);
  const s = o.tall, w = o.broad, bk = o.bulk || 1;
  const m = new MB();
  // 关节位置（站姿，单位 m）
  const hipY = 0.90 * s, kneeY = 0.49 * s, ankleY = 0.09 * s, waistY = 1.04 * s, chestY = 1.27 * s, shY = 1.43 * s, neckY = 1.49 * s, headY = 1.615 * s, headR = 0.102 * s;
  const hipX = 0.095 * w, shX = 0.205 * w;
  const cyl2 = (x0, y0, z0, x1, y1, z1, r0, r1, col, col2, spec) => m.cyl(x0, y0, z0, x1, y1, z1, r0, r1, 10, col, { colB: col2 || col, spec: spec === undefined ? 0.08 : spec, flat: 0 });
  /* ---------- 腿（左 / 右） ---------- */
  for (const sgn of [-1, 1]) {
    const hx = sgn * hipX, fx = sgn * (hipX + 0.012 * w);
    // 大腿（裤子）
    cyl2(hx, hipY, 0, fx, kneeY, 0.005, 0.088 * bk, 0.068 * bk, PANTS, PANTS_D);
    m.sph(fx, kneeY, 0.006, 0.07 * bk, 0.07, 0.072 * bk, 8, 5, PANTS_D, { col2: PANTS });
    // 小腿
    cyl2(fx, kneeY, 0.005, fx, ankleY + 0.06, 0, 0.064 * bk, 0.052 * bk, PANTS, PANTS_D);
    // 靴筒 + 靴面 + 靴头 + 鞋底 + 靴带
    cyl2(fx, ankleY + 0.17, 0.0, fx, 0.0, 0.0, 0.062 * bk, 0.068 * bk, BOOT, BOOT_L, 0.25);
    m.cyl(fx, ankleY + 0.17, 0, fx, ankleY + 0.19, 0, 0.072 * bk, 0.07 * bk, 10, mul3(BOOT, 0.7), { spec: 0.2 });
    m.sph(fx, 0.06, 0.075, 0.062 * bk, 0.05, 0.13, 9, 5, BOOT, { col2: BOOT_L, spec: 0.3 });
    m.box(fx, 0.016, 0.06, 0.13 * bk, 0.032, 0.27, C('#141110'), { spec: 0.25 });
    m.box(fx, ankleY + 0.1, 0.055 * 1, 0.105 * bk, 0.02, 0.02, mul3(BOOT, 0.55), {});
  }
  /* ---------- 骨盆 / 腰带 ---------- */
  m.sph(0, hipY + 0.02, 0, 0.175 * w, 0.115, 0.125 * bk, 12, 6, PANTS, { col2: PANTS_D, spec: 0.06 });
  // 腰带 + 带扣
  m.cyl(0, waistY - 0.035, 0, 0, waistY + 0.02, 0, 0.186 * w, 0.182 * w, 14, BELT, { spec: 0.3, flat: 1 });
  m.box(0, waistY - 0.008, 0.175 * bk, 0.07, 0.058, 0.03, BUCKLE, { spec: 0.85 });
  m.box(0, waistY - 0.008, 0.19 * bk, 0.034, 0.028, 0.02, mul3(BUCKLE, 0.45), { spec: 0.6 });
  // 腰包（侧挂）
  m.box(-0.2 * w, waistY - 0.07, 0.03, 0.07, 0.1, 0.11, C('#4a3424'), { spec: 0.15 });
  /* ---------- 躯干（外套） ---------- */
  // 腰 → 胸
  m.sph(0, waistY, 0, 0.185 * w, 0.12, 0.13 * bk, 12, 6, COAT, { col2: COAT_D, spec: 0.1 });
  m.sph(0, chestY, 0.005, 0.235 * w * (0.92 + 0.08 * bk), 0.185, 0.155 * bk, 14, 7, COAT, { col2: COAT_D, spec: 0.12 });
  // 肩
  m.sph(0, shY - 0.055, 0, shX + 0.05 * bk, 0.058, 0.105 * bk, 12, 5, COAT_L, { col2: COAT, spec: 0.12 });
  // 胸襟开口（内衬 + 翻领）
  m.box(0, chestY + 0.03, 0.148 * bk, 0.085, 0.3, 0.03, mul3(COAT, 0.6), { spec: 0.05 });
  for (const sgn of [-1, 1]) { const f0 = m.nv; m.box(sgn * 0.07, chestY + 0.08, 0.152 * bk, 0.085, 0.3, 0.035, COAT_L, { spec: 0.12 }); m.rotZ(f0, sgn * 0.24, sgn * 0.07, chestY + 0.08, 0.152 * bk); }
  // 纽扣
  for (let i = 0; i < 3; i++) m.cyl(0.012, chestY - 0.07 - i * 0.085, 0.166 * bk, 0.012, chestY - 0.07 - i * 0.085, 0.176 * bk, 0.014, 0.014, 8, BUCKLE, { spec: 0.8 });
  // 外套下摆（盖住胯部，前开衩）
  const cl = o.coatLen;
  if (cl > 0.02) {
    m.cyl(0, waistY - 0.02, 0, 0, waistY - 0.02 - cl, 0, 0.19 * w, 0.225 * w * (0.9 + 0.1 * bk), 14, COAT, { colB: COAT_D, spec: 0.1, flat: 0 });
    for (const sgn of [-1, 1]) { const f0 = m.nv; m.box(sgn * 0.11 * w, waistY - 0.02 - cl * 0.55, 0.165 * bk, 0.15 * w, cl * 0.86, 0.03, COAT_L, { spec: 0.1 }); m.rotY(f0, sgn * 0.5, 0, 0, 0); }
  }
  // 斜挎带（从左肩到右腰）+ 小弹药包
  { const f0 = m.nv; m.box(0, chestY + 0.02, 0.168 * bk, 0.04, 0.56, 0.02, C('#3a2a1c'), { spec: 0.2 }); m.rotZ(f0, 0.62, 0, chestY + 0.02, 0.168 * bk); }
  // 披风 / 斗篷（背面）
  if (o.cape) { const CC = C(o.cape); const f0 = m.nv; m.box(0, chestY - 0.1, -0.135 * bk, 0.4 * w, 0.86, 0.045, CC, { spec: 0.1 }); m.rotX(f0, -0.13, 0, shY, -0.135 * bk); for (const sgn of [-1, 1]) m.box(sgn * 0.2 * w, shY - 0.02, -0.02, 0.07, 0.06, 0.26, CC, {}); }
  /* ---------- 脖子 / 围巾 / 领子 ---------- */
  cyl2(0, shY, 0, 0, neckY + 0.035, 0, 0.062 * w, 0.054 * w, SKIN_D, SKIN, 0.05);
  // 立领
  m.cyl(0, shY + 0.0, 0, 0, shY + 0.075, 0, 0.105 * w, 0.092 * w, COAT_L, { colB: COAT, spec: 0.1 });
  if (o.scarf) { const SC = C(o.scarf); m.cyl(0, shY + 0.035, 0, 0, shY + 0.095, 0, 0.1 * w, 0.094 * w, SC, { colB: mul3(SC, 0.8), spec: 0.05 }); m.box(0.07, chestY + 0.08, 0.16 * bk, 0.07, 0.28, 0.035, SC, { spec: 0.05 }); m.box(0.07, chestY - 0.05, 0.175 * bk, 0.07, 0.05, 0.04, mul3(SC, 0.7), {}); }
  /* ---------- 头 ---------- */
  // 颅 + 下颌 + 脸
  m.sph(0, headY + 0.012, 0.0, headR * 0.98, headR * 1.1, headR * 1.04, 14, 9, SKIN, { col2: SKIN_D, spec: 0.06 });
  m.sph(0, headY - 0.045, 0.012, headR * 0.82, headR * 0.78, headR * 0.86, 12, 7, SKIN, { col2: SKIN_D, spec: 0.06 });
  // 鼻子 / 嘴 / 眉毛
  m.box(0, headY - 0.012, headR + 0.012, 0.028, 0.05, 0.045, mul3(SKIN, 0.9), { spec: 0.06 });
  m.box(0, headY - 0.062, headR * 0.9 + 0.006, 0.056, 0.012, 0.02, LIP, { spec: 0.1 });
  // 眼睛（眼白 + 瞳孔）+ 眉毛
  for (const sgn of [-1, 1]) {
    m.sph(sgn * 0.038 * s, headY + 0.012, headR * 0.9, 0.019, 0.014, 0.012, 8, 4, C('#f2ece2'), { spec: 0.4 });
    m.box(sgn * 0.038 * s, headY + 0.012, headR * 0.9 + 0.012, 0.016, 0.016, 0.008, DARK, { spec: 0.4 });
    m.box(sgn * 0.04 * s, headY + 0.042, headR * 0.9 + 0.004, 0.05, 0.012, 0.018, HAIR, {});
    // 耳朵
    m.sph(sgn * (headR * 0.98), headY - 0.005, -0.005, 0.018, 0.034, 0.022, 7, 4, mul3(SKIN, 0.88), { spec: 0.06 });
  }
  // 胡须
  if (o.beard) { const BC = C(o.beard); m.sph(0, headY - 0.07, headR * 0.45, headR * 0.74, headR * 0.55, headR * 0.62, 10, 5, BC, { col2: mul3(BC, 0.75), spec: 0.08 }); m.box(0, headY - 0.035, headR * 0.9 + 0.008, 0.085, 0.022, 0.03, BC, {}); }
  // 头发：后脑发盖 + 两侧鬓角 + 刘海
  m.sph(0, headY + 0.042, -0.018, headR * 1.04, headR * 0.98, headR * 1.03, 14, 7, HAIR, { col2: mul3(HAIR, 0.7), spec: 0.14 });
  m.box(0, headY + 0.008, -headR * 0.72, headR * 1.86, headR * 1.3, headR * 0.62, HAIR, { spec: 0.14 });
  for (const sgn of [-1, 1]) m.box(sgn * headR * 0.9, headY - 0.01, -0.012, 0.03, headR * 1.05, headR * 1.1, HAIR, { spec: 0.14 });
  m.box(0.0, headY + 0.088, headR * 0.45, headR * 1.5, 0.04, 0.07, HAIR_L, { spec: 0.14 });
  if (o.longHair) { m.cyl(0, headY - 0.03, -headR * 0.7, 0, shY - 0.12, -0.125, headR * 0.86, headR * 0.62, 10, HAIR, { colB: mul3(HAIR, 0.72), spec: 0.14 }); }
  // 帽子
  if (o.hat === 'cap') { const HC = C(o.hatCol), HB = C(o.hatBand); m.cyl(0, headY + 0.055, 0, 0, headY + 0.075, 0, headR * 1.1, headR * 1.12, 12, HB, { spec: 0.15 }); m.sph(0, headY + 0.085, -0.005, headR * 1.1, headR * 0.62, headR * 1.12, 12, 5, HC, { col2: mul3(HC, 0.82), spec: 0.12 }); m.box(0, headY + 0.062, headR * 1.0, headR * 1.3, 0.016, headR * 0.9, HC, { spec: 0.12 }); }
  else if (o.hat === 'hat' || o.hat === 'cowboy') { const HC = C(o.hatCol), HB = C(o.hatBand); m.cyl(0, headY + 0.07, -0.005, 0, headY + 0.09, -0.005, headR * 2.05, headR * 2.1, 16, HC, { colB: mul3(HC, 0.8), spec: 0.1, flat: 1 }); m.cyl(0, headY + 0.09, -0.005, 0, headY + 0.185, -0.005, headR * 1.02, headR * 0.86, 12, HC, { colB: HB, spec: 0.1 }); m.cyl(0, headY + 0.09, -0.005, 0, headY + 0.112, -0.005, headR * 1.06, headR * 1.04, 12, HB, { spec: 0.2, flat: 1 }); }
  else if (o.hat === 'helmet') { const HC = C(o.hatCol || '#5a6068'); m.sph(0, headY + 0.03, 0, headR * 1.16, headR * 1.08, headR * 1.18, 14, 6, HC, { col2: mul3(HC, 0.72), spec: 0.5 }); m.cyl(0, headY + 0.02, 0, 0, headY + 0.05, 0, headR * 1.2, headR * 1.2, 14, mul3(HC, 0.8), { spec: 0.45, flat: 1 }); }
  else if (o.hat === 'bandana') { const HC = C(o.hatCol || '#b03020'); m.cyl(0, headY + 0.05, 0, 0, headY + 0.095, 0, headR * 1.08, headR * 1.02, 12, HC, { colB: mul3(HC, 0.8), spec: 0.1 }); m.sph(0, headY + 0.09, -0.02, headR * 0.98, headR * 0.62, headR * 0.98, 12, 5, HC, { col2: mul3(HC, 0.8), spec: 0.1 }); m.box(0.02, headY + 0.06, -headR * 1.15, 0.05, 0.11, 0.04, HC, { spec: 0.1 }); }
  /* ---------- 手臂（左 / 右）：上臂 → 肘 → 前臂 → 手 ---------- */
  for (const sgn of [-1, 1]) {
    const sx = sgn * shX;
    m.sph(sx - sgn * 0.012, shY - 0.035, 0, 0.075 * bk, 0.072, 0.082 * bk, 10, 5, SLEEVE, { col2: mul3(SLEEVE, 0.8), spec: 0.1 });
    // 上臂（略外张，自然下垂）
    const ex = sx + sgn * 0.035, ey = 1.155 * s, ez = 0.01;
    cyl2(sx, shY - 0.03, 0, ex, ey, ez, 0.064 * bk, 0.056 * bk, SLEEVE, mul3(SLEEVE, 0.82), 0.1);
    m.sph(ex, ey, ez, 0.058 * bk, 0.06, 0.06 * bk, 8, 5, mul3(SLEEVE, 0.8), {});
    // 前臂（袖子卷起或用外套色）
    const wx = ex + sgn * 0.012, wy = 0.9 * s, wz = 0.065;
    cyl2(ex, ey, ez, wx, wy, wz, 0.054 * bk, 0.046 * bk, SLEEVE, mul3(SLEEVE, 0.8), 0.1);
    // 袖口
    m.cyl(wx, wy + 0.025, wz, wx, wy - 0.02, wz, 0.052 * bk, 0.05 * bk, 10, mul3(SLEEVE, 0.68), { spec: 0.1, colB: mul3(SLEEVE, 0.8) });
    // 手（掌 + 拇指）
    m.sph(wx, wy - 0.055, wz + 0.005, 0.042 * bk, 0.062, 0.05 * bk, 8, 5, SKIN, { col2: SKIN_D, spec: 0.08 });
    m.sph(wx - sgn * 0.036, wy - 0.04, wz + 0.028, 0.018, 0.032, 0.02, 6, 4, SKIN, { spec: 0.08 });
  }
  const mesh = m.build();
  // 以“踝关节”为枢轴的部件（走路时绕 x 旋转）：每条腿 = 从髋以下整条；手臂 = 从肩以下整条（绕肩）
  const partMesh = (fn) => { const mb = new MB(); fn(mb); return mb.build(); };
  const parts = {
    legL: partMesh(mb => { const sgn = -1, hx = sgn * hipX, fx = sgn * (hipX + 0.012 * w); mb.cyl(hx, 0, 0, hx, -hipY, 0, 0.092 * bk, 0.07 * bk, 10, PANTS, { colB: PANTS_D }); mb.cyl(fx, 0, 0.005, fx * 1.05, -(hipY - kneeY), 0.005, 0.068 * bk, 0.06 * bk, 10, PANTS_D, { colB: PANTS }); mb.cyl(fx * 1.05, -(hipY - kneeY - 0.03), 0, fx * 1.1, -hipY + 0.05, 0, 0.064 * bk, 0.056 * bk, 10, PANTS, { colB: PANTS_D }); mb.cyl(fx * 1.1, -(hipY - 0.07), 0, fx * 1.1, -hipY - 0.02, 0, 0.064 * bk, 0.07 * bk, 10, BOOT, { colB: BOOT_L, spec: 0.25 }); mb.sph(fx * 1.1, -hipY + 0.05, 0.08, 0.062 * bk, 0.05, 0.13, 9, 5, BOOT, { col2: BOOT_L, spec: 0.3 }); mb.box(fx * 1.1, -hipY + 0.01, 0.06, 0.13 * bk, 0.032, 0.27, C('#141110'), { spec: 0.25 }); }),
    legR: partMesh(mb => { const sgn = 1, hx = sgn * hipX, fx = sgn * (hipX + 0.012 * w); mb.cyl(hx, 0, 0, hx, -hipY, 0, 0.092 * bk, 0.07 * bk, 10, PANTS, { colB: PANTS_D }); mb.cyl(fx, 0, 0.005, fx * 1.05, -(hipY - kneeY), 0.005, 0.068 * bk, 0.06 * bk, 10, PANTS_D, { colB: PANTS }); mb.cyl(fx * 1.05, -(hipY - kneeY - 0.03), 0, fx * 1.1, -hipY + 0.05, 0, 0.064 * bk, 0.056 * bk, 10, PANTS, { colB: PANTS_D }); mb.cyl(fx * 1.1, -(hipY - 0.07), 0, fx * 1.1, -hipY - 0.02, 0, 0.064 * bk, 0.07 * bk, 10, BOOT, { colB: BOOT_L, spec: 0.25 }); mb.sph(fx * 1.1, -hipY + 0.05, 0.08, 0.062 * bk, 0.05, 0.13, 9, 5, BOOT, { col2: BOOT_L, spec: 0.3 }); mb.box(fx * 1.1, -hipY + 0.01, 0.06, 0.13 * bk, 0.032, 0.27, C('#141110'), { spec: 0.25 }); }),
    armL: partMesh(mb => { const sgn = -1, sx = sgn * shX, ex = sx + sgn * 0.035, ey = 1.155 * s - shY, ez = 0.01, wx = ex + sgn * 0.012, wy = 0.9 * s - shY, wz = 0.065; mb.cyl(sx, 0.03, 0, ex, ey, ez, 0.066 * bk, 0.056 * bk, 10, SLEEVE, { colB: mul3(SLEEVE, 0.82) }); mb.sph(ex, ey, ez, 0.058 * bk, 0.06, 0.06 * bk, 8, 5, mul3(SLEEVE, 0.8), {}); mb.cyl(ex, ey, ez, wx, wy, wz, 0.054 * bk, 0.046 * bk, 10, SLEEVE, { colB: mul3(SLEEVE, 0.8) }); mb.cyl(wx, wy + 0.025, wz, wx, wy - 0.02, wz, 0.052 * bk, 0.05 * bk, 10, mul3(SLEEVE, 0.68), { colB: mul3(SLEEVE, 0.8) }); mb.sph(wx, wy - 0.055, wz + 0.005, 0.042 * bk, 0.062, 0.05 * bk, 8, 5, SKIN, { col2: SKIN_D }); mb.sph(wx - sgn * 0.036, wy - 0.04, wz + 0.028, 0.018, 0.032, 0.02, 6, 4, SKIN, {}); }),
    armR: partMesh(mb => { const sgn = 1, sx = sgn * shX, ex = sx + sgn * 0.035, ey = 1.155 * s - shY, ez = 0.01, wx = ex + sgn * 0.012, wy = 0.9 * s - shY, wz = 0.065; mb.cyl(sx, 0.03, 0, ex, ey, ez, 0.066 * bk, 0.056 * bk, 10, SLEEVE, { colB: mul3(SLEEVE, 0.82) }); mb.sph(ex, ey, ez, 0.058 * bk, 0.06, 0.06 * bk, 8, 5, mul3(SLEEVE, 0.8), {}); mb.cyl(ex, ey, ez, wx, wy, wz, 0.054 * bk, 0.046 * bk, 10, SLEEVE, { colB: mul3(SLEEVE, 0.8) }); mb.cyl(wx, wy + 0.025, wz, wx, wy - 0.02, wz, 0.052 * bk, 0.05 * bk, 10, mul3(SLEEVE, 0.68), { colB: mul3(SLEEVE, 0.8) }); mb.sph(wx, wy - 0.055, wz + 0.005, 0.042 * bk, 0.062, 0.05 * bk, 8, 5, SKIN, { col2: SKIN_D }); mb.sph(wx + sgn * 0.036, wy - 0.04, wz + 0.028, 0.018, 0.032, 0.02, 6, 4, SKIN, {}); }),
  };
  return { body: mesh, parts, dims: { hipY, kneeY, shY, shX, height: headY + headR * 1.3, legLen: hipY, hipX } };
}
/* 按行走相位画一个角色（静态 body + 摆动的手臂/腿部件）。x,y,z 为脚底位置。 */
function drawPerson(M, mesh, x, y, z, yaw, phase, amp, opts) {
  const G = GLR, T = Draw._pt || (Draw._pt = new Float32Array(16)), TL = Draw._ptl || (Draw._ptl = new Float32Array(16));
  const base = M4.trs(M, [x, y, z], yaw, 0, 0, 1);
  if (!mesh.parts || !mesh.parts.legL) { G.draw(mesh.body || mesh, base, opts || {}); return; }
  G.draw(mesh.body, base, opts || {});
  const sw = Math.sin(phase) * amp, dim = mesh.dims;
  const piv = (p, px, py, pz, rx) => { M4.trs(T, [px, py, pz], 0, rx, 0); M4.mul(TL, base, T); G.draw(p, TL, opts || {}); };
  piv(mesh.parts.legL, -dim.hipX * 1.1, dim.hipY, 0, sw); piv(mesh.parts.legR, dim.hipX * 1.1, dim.hipY, 0, -sw);
  piv(mesh.parts.armL, -dim.shX, dim.shY - 0.03, 0, -sw * 0.8); piv(mesh.parts.armR, dim.shX, dim.shY - 0.03, 0, sw * 0.8);
}
const PERSON_DEF = {
  elder: { coat: '#6a5a48', hair: '#c8c0b0', pants: '#4a4038', hat: null, tall: .94, beard: '#d0c8b8', coatLen: 0.42, bulk: 1.02 },
  woman: { coat: '#8a4a5a', pants: '#4a3a4a', hair: '#3a2620', tall: .93, longHair: true, coatLen: 0.36, broad: .9, bulk: .9 },
  drunk: { coat: '#5a6a4a', pants: '#3a3a30', hat: 'hat', hatCol: '#7a6a4a', hatBand: '#3a2a20', tall: .96, coatLen: 0.3 },
  kid: { coat: '#d8a040', pants: '#3a4a6a', hair: '#2a1a14', tall: .68, broad: .82, bulk: .86, coatLen: 0.26 },
  hunter: { coat: '#6a5a3a', hat: 'cowboy', hatCol: '#7a5a3a', hatBand: '#3a2a1a', pants: '#3a3028', scarf: '#c03020', coatLen: 0.28, beard: '#4a3a2a' },
  man: { coat: '#4a5a6a', pants: '#303038', hat: 'cap', hatCol: '#3a3a44', hatBand: '#22242a', coatLen: 0.3 },
  girl: { coat: '#d87090', pants: '#5a4a6a', hair: '#5a3a2a', tall: .7, broad: .82, bulk: .86, longHair: true, coatLen: 0.3 },
  shopkeep: { coat: '#7a5a3a', pants: '#3a2e28', scarf: '#e8d8a8', coatLen: 0.3, bulk: 1.04 },
  /* 红狼（徒步形态）：红夹克、红发带、深色皮裤 */
  wolf: { coat: '#c8201a', sleeves: '#b01a14', pants: '#2e3038', hair: '#a02820', skin: '#e8b890', scarf: null, hat: 'bandana', hatCol: '#e83020', boots: '#2a1e1a', belt: '#3a2418', bulk: 1.04, coatLen: 0.3, cape: null },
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
  const E = (key, fn) => ensureMesh(key, fn);

  /* --- 通用判断：避让道路、城镇、水面 --- */
  const busy = (x, z, pad) => {
    pad = pad || 6;
    if (W.roadDist(x, z) < 5 + pad * 0.4) return true;
    for (const p of Object.values(POI)) if (Math.hypot(x - p.x, z - p.z) < p.r * 0.95 + pad) return true;
    if (Math.pow((x - Water.x) / (Water.rx + 8), 2) + Math.pow((z - Water.z) / (Water.rz + 8), 2) < 1) return true;
    return false;
  };
  const inView = (x, z) => x > 14 && z > 14 && x < W.W - 14 && z < W.H - 14;
  const inWater = (x, z) => Math.pow((x - Water.x) / (Water.rx + 4), 2) + Math.pow((z - Water.z) / (Water.rz + 4), 2) < 1;
  const regD = (o) => W.addBreakable(Object.assign({ y: H(o.x, o.z) - 0.2 }, o));

  /* 沿道路折线取点：t∈[0,1] 为沿线比例，off 为右侧法向偏移（米） */
  const roadPt = (ri, t, off) => {
    const r = ROADS[ri]; let total = 0; const segs = [];
    for (let i = 0; i < r.length - 1; i++) { const L = Math.hypot(r[i + 1][0] - r[i][0], r[i + 1][1] - r[i][1]); segs.push(L); total += L; }
    let d = clamp(t, 0, 1) * total, k = 0; while (k < segs.length - 1 && d > segs[k]) { d -= segs[k]; k++; }
    const a = r[k], b = r[k + 1], L = segs[k] || 1, ux = (b[0] - a[0]) / L, uz = (b[1] - a[1]) / L;
    return { x: a[0] + ux * d + uz * off, z: a[1] + uz * d - ux * off, ang: Math.atan2(ux, uz) };
  };
  W.roadPt = roadPt;

  /* 地标点位表（先声明，供散布阶段避让） */
  const WRECK_ROAD = [[0, 0.55, -5.2, 0], [1, 0.42, 5.4, 1], [2, 0.3, -5.6, 2], [3, 0.5, 5.6, 0], [4, 0.6, 5.2, 3], [1, 0.2, -5.0, 2], [2, 0.6, 5.2, 1], [4, 0.35, -5.4, 0]];
  const WRECK_FREE = [[205, 305, 0, 0.7], [368, 318, 2, 2.1], [470, 118, 1, -0.5], [258, 250, 0, 1.9], [530, 250, 1, 0.3]];
  const WRECK_TANK = [[252, 233, 0.6], [465, 190, 2.4]];
  const BILLBOARDS = [[0, 0.72, -7.2, 0], [1, 0.62, 6.8, 0], [2, 0.7, -7.0, 2], [3, 0.55, 7.0, 1]];
  const ROAD_SIGNS = [[0, 0.12, -5.2, 1], [1, 0.08, 5.2, 0], [1, 0.88, -5.4, 0], [2, 0.5, 5.2, 1], [3, 0.18, -5.4, 1], [4, 0.25, 5.4, 0], [4, 0.78, -5.2, 0]];
  const BARRIERS = [[1, 0.34, 3.0, 0, 0.15], [1, 0.34, 3.2, 0, -0.1], [1, 0.36, 4.6, 2, 0.4], [1, 0.9, 3.1, 1, 0.1], [2, 0.12, 3.4, 0, -0.2], [3, 0.3, -3.6, 0, 0.05], [3, 0.32, -3.7, 3, 0.5], [4, 0.5, 3.6, 1, -0.3], [0, 0.85, 3.4, 0, 0.1]];
  const RUINS = [[168, 344, 0.4, 3], [232, 288, 1.2, 3], [372, 232, 0.2, 2], [470, 200, 2.0, 3], [452, 300, 0.8, 2], [300, 262, 1.5, 2], [142, 258, 0.9, 2], [392, 342, 2.4, 2]];
  const CAMPS = [[186, 300, 0.7, 0], [356, 262, 1.9, 1], [492, 236, 0.2, 2], [262, 326, 1.2, 0], [540, 168, 2.4, 1], [60, 280, 0.4, 2], [330, 372, 2.1, 0]];
  const TOWERS = [[392, 249, 0.5], [136, 306, -0.3]];
  // 地标避让：巨石 / 乔木不得压在这些点位附近
  const keep = (x, z) => {
    for (const [cx, cz] of CAMPS) if (Math.hypot(x - cx, z - cz) < 10) return true;
    for (const [cx, cz] of RUINS) if (Math.hypot(x - cx, z - cz) < 10.5) return true;
    for (const [cx, cz] of WRECK_FREE) if (Math.hypot(x - cx, z - cz) < 7) return true;
    for (const [cx, cz] of WRECK_TANK) if (Math.hypot(x - cx, z - cz) < 7) return true;
    for (const [cx, cz] of TOWERS) if (Math.hypot(x - cx, z - cz) < 9) return true;
    for (const [ri, t, off] of [...WRECK_ROAD.map(a => [a[0], a[1], a[2]]), ...BILLBOARDS.map(a => [a[0], a[1], a[2]])]) { const pt = roadPt(ri, t, off); if (Math.hypot(x - pt.x, z - pt.z) < 8) return true; }
    return false;
  };

  /* ============ 1) 植被：按地貌分区散布 ============ */
  const BOULDER_COLS = ['#8a7260', '#7c6454', '#9a7e66', '#6e5c54', '#a08468'];
  // 1a. 灌木 / 草丛 / 枯树 / 巨柱仙人掌（低矮植被，密集尝试）
  for (let i = 0; i < 11000; i++) {
    const x = rr(10, W.W - 10), z = rr(10, W.H - 10); if (!inView(x, z) || busy(x, z, 2)) continue;
    const t = W.typeAt(x, z); if (t === 1 || t === 2) continue;
    const r = rnd(), sl = W.slopeAt(x, z); if (sl > 0.4) continue;
    if (t === 5 || t === 3) {
      if (r < 0.06) { // 草丛（稀疏的干草丛；茂密草甸由 04z Foliage 实例化系统负责）
        const v = Math.floor(rnd() * 4), s = rr(0.8, 1.55);
        W.addProp(E('tuft' + v, () => makeGrassTuft(v)), x, z, rnd() * TAU, s, { low: true, shadow: false, cull: 50 });
      } else if (r < 0.20) { // 枯灌丛 / 干叶灌丛
        const v = Math.floor(rnd() * 4), s = rr(0.75, 1.5);
        W.addProp(E('scrub' + v, () => makeScrub(v)), x, z, rnd() * TAU, s, { low: true, shadow: false, cull: 105 });
      }
    } else if (t === 0 || t === 6) {
      if (r < 0.10) { const v = 2 + Math.floor(rnd() * 2), s = rr(0.7, 1.3); W.addProp(E('tuft' + v, () => makeGrassTuft(v)), x, z, rnd() * TAU, s, { low: true, shadow: false, cull: 40 }); }
      else if (r < 0.15) { const v = Math.floor(rnd() * 4), s = rr(0.8, 1.6); W.addProp(E('scrub' + v, () => makeScrub(v)), x, z, rnd() * TAU, s, { low: true, shadow: false, cull: 110 }); }
      else if (r < 0.157 && sl < 0.22) { // 巨人柱仙人掌
        const v = Math.floor(rnd() * 3), s = rr(0.85, 1.45);
        W.addProp(E('saguaro' + v, () => makeSaguaro(v)), x, z, rnd() * TAU, s, { shadow: true, cull: 190 });
        W.addCollider(x, z, 0.42 * s); regD({ kind: 'plant', pieces: 'tree', x, z, r: 0.5 * s, hy: 3.6 * s, hp: 16, col: [0.25, 0.42, 0.2], colObj: W.colliders[W.colliders.length - 1], prop: W.props[W.props.length - 1] });
      } else if (r < 0.162) { // 枯树
        const v = Math.floor(rnd() * 3), s = rr(0.85, 1.55);
        W.addProp(E('dead' + v, () => makeDeadTree(v)), x, z, rnd() * TAU, s, { shadow: true, cull: 190 });
        W.addCollider(x, z, 0.34 * s); regD({ kind: 'plant', pieces: 'tree', x, z, r: 0.42 * s, hy: 3.6 * s, hp: 14, col: [0.32, 0.24, 0.17], colObj: W.colliders[W.colliders.length - 1], prop: W.props[W.props.length - 1] });
      }
    } else if (t === 4) {
      if (r < 0.10) { const v = Math.floor(rnd() * 3), s = rr(0.6, 1.2); W.addProp(E('scrub' + v, () => makeScrub(v)), x, z, rnd() * TAU, s, { low: true, shadow: false, cull: 95 }); }
      else if (r < 0.135 && sl < 0.34) { const v = 1 + Math.floor(rnd() * 2), s = rr(0.8, 1.5); W.addProp(E('dead' + v, () => makeDeadTree(v)), x, z, rnd() * TAU, s, { shadow: true, cull: 190 }); W.addCollider(x, z, 0.3 * s); regD({ kind: 'plant', pieces: 'tree', x, z, r: 0.42 * s, hy: 3.2 * s, hp: 12, col: [0.3, 0.25, 0.2], colObj: W.colliders[W.colliders.length - 1], prop: W.props[W.props.length - 1] }); }
    }
  }
  // 1b. 乔木：柽柳（草地/岩坡脚下）、绿洲棕榈
  for (let i = 0; i < 5200; i++) {
    const x = rr(10, W.W - 10), z = rr(10, W.H - 10); if (!inView(x, z) || busy(x, z, 3)) continue;
    const t = W.typeAt(x, z), sl = W.slopeAt(x, z); if (sl > 0.3) continue;
    const r = rnd();
    if (keep(x, z)) continue;
    if (t === 5 && r < 0.03) {
      const v = Math.floor(rnd() * 3), s = rr(0.85, 1.5);
      W.addProp(E('tamarisk' + v, () => makeTamarisk(v)), x, z, rnd() * TAU, s, { shadow: true, cull: 230 });
      W.addCollider(x, z, 0.42 * s); regD({ kind: 'plant', pieces: 'tree', x, z, r: 0.5 * s, hy: 4.4 * s, hp: 24, col: [0.36, 0.42, 0.22], colObj: W.colliders[W.colliders.length - 1], prop: W.props[W.props.length - 1] });
    } else if (t === 3 && r < 0.22) {
      const v = Math.floor(rnd() * 3), s = rr(0.85, 1.3);
      W.addProp(E('palm' + v, () => makePalm(v)), x, z, rnd() * TAU, s, { shadow: true, cull: 210 });
      W.addCollider(x, z, 0.4 * s); regD({ kind: 'plant', pieces: 'tree', x, z, r: 0.5 * s, hy: 5.2 * s, hp: 20, col: [0.42, 0.36, 0.2], colObj: W.colliders[W.colliders.length - 1], prop: W.props[W.props.length - 1] });
    } else if (t === 5 && r < 0.11) { // 草地里的孤石
      const v = Math.floor(rnd() * 5), s = rr(0.5, 1.3);
      W.addProp(E('boulder' + v + '_' + (i % 3), () => makeBoulder((i % 7) + 1, BOULDER_COLS[v], (i % 3) === 0)), x, z, rnd() * TAU, s, { shadow: true, cull: 190 });
    }
  }

  /* ============ 1c) 实例化地被与针叶林（04z Foliage）：草甸 / 野花 / 灌木 / 松树 / 碎石 / 芦苇 ============ */
  if (typeof Foliage !== 'undefined' && typeof makePine === 'function') {
    const FO = Foliage; FO.reset();
    const M_PINE = [0, 1, 2].map(v => E('pine' + v, () => makePine(v)));
    const M_LUSH = [0, 1, 2, 3, 4].map(v => E('glyph' + v, () => makeGrassLush(v)));
    const M_FLOW = [0, 1, 2, 3].map(v => E('wflow' + v, () => makeWildflower(v)));
    const M_BUSH = [0, 1, 2, 3].map(v => E('bush' + v, () => makeBush(v)));
    const M_PEB = [0, 1, 2, 3].map(v => E('pebbles' + v, () => makePebbles(v + 1)));
    const M_REED = [0, 1, 2].map(v => E('reeds' + v, () => makeReeds(v)));
    const hashF2 = (ix, iz, s2) => { const h = hash2(ix * 73 + iz * 151 + s2 * 17, iz * 37 - ix * 91 + s2 * 5); return (h & 0xffff) / 65536; };
    const townNear = (x, z) => { for (const id of ['lado', 'bobu']) { const p = POI[id]; if (Math.hypot(x - p.x, z - p.z) < p.r * 0.86) return true; } return false; };
    const poiNear = (x, z, k) => { for (const id in POI) { const p = POI[id]; if (id !== 'shark' && Math.hypot(x - p.x, z - p.z) < p.r * k) return true; } return false; };
    const inWater = (x, z) => Math.pow((x - Water.x) / (Water.rx + 3.5), 2) + Math.pow((z - Water.z) / (Water.rz + 3.5), 2) < 1;
    const gn0 = (x, z) => fbm2(x / 64 + 3, z / 64 + 9, 2, 2, .5);
    W.foliageRefs = { pines: [] };
    // (i) 网格化采样：每 3.4 m 一个采样点
    const S = 3.4;
    for (let gz = 8; gz < W.H - 8; gz += S) for (let gx = 8; gx < W.W - 8; gx += S) {
      const ix = Math.round(gx * 10), iz = Math.round(gz * 10);
      const x = gx + (hashF2(ix, iz, 1) - 0.5) * S, z = gz + (hashF2(ix, iz, 2) - 0.5) * S;
      const t = W.typeAt(x, z);
      if (t === 1 || t === 2) continue;
      const rd = W.roadDist(x, z), hh = H(x, z);
      if (rd < 5.2) continue;
      const sl = W.slopeAt(x, z);
      if (t === 5 || t === 3) {
        if (sl > 0.34 || hh > 10.5) continue;
        if (townNear(x, z)) continue;
        const gn = fbm2(x / 64 + 3, z / 64 + 9, 2, 2, .5);
        const g = sstep(0.06, 0.22, gn);
        const patch = sstep(0.34, 0.62, fbm2(x / 10.5 + 7.7, z / 10.5 - 3.3, 2, 2, .5) * 0.5 + 0.5);
        const nearLake = Math.pow((x - Water.x) / (Water.rx * 1.55), 2) + Math.pow((z - Water.z) / (Water.rz * 1.65), 2) < 1;
        // —— 草丛 ——
        let nG = (1.6 + 2.6 * g * patch + (nearLake ? 1.8 : 0)) * (rd < 7 ? 0.6 : 1);
        const lushSel = fbm2(x / 14 + 1.7, z / 14 - 4.2, 2, 2, .5) * 0.5 + 0.5;
        for (let k = 0; k < nG; k++) {
          const h1 = hashF2(ix + k * 13, iz - k * 7, 3), h2 = hashF2(ix - k * 5, iz + k * 11, 4), h3 = hashF2(ix + k * 3, iz + k * 17, 5);
          const px = x + (h1 - 0.5) * S, pz = z + (h2 - 0.5) * S;
          const grassTint = fbm2(px / 11 + 2.2, pz / 11 - 7.1, 2, 2, .5) * 0.5 + 0.5;
          const lush = grassTint * 0.65 + lushSel * 0.35 + (nearLake ? 0.2 : 0);
          const mv = lush > 0.46 ? Math.floor(h3 * 5) : (h3 < 0.55 ? Math.floor(h3 * 40) % 5 : Math.floor(h3 * 40) % 2);
          FO.add('grass', M_LUSH[mv], px, H(px, pz) - 0.04, pz, h1 * TAU, 0.72 + h2 * 0.6, h3, clamp((0.5 - lush) * 2.4, 0, 1), 0);
        }
        // —— 野花（成片出现，与草丛混生） ——
        const fl = fbm2(x / 16 + 21.3, z / 16 - 9.8, 2, 2, .5) * 0.5 + 0.5;
        if (fl > 0.56 && rd > 6.5) {
          const nF = Math.floor((fl - 0.56) * 18 * patch + 0.6);
          const fv = Math.floor(hashF2(ix, iz, 6) * 4);
          for (let k = 0; k < nF; k++) {
            const h1 = hashF2(ix + k * 19, iz + k * 3, 7), h2 = hashF2(ix - k * 9, iz + k * 23, 8);
            const px = x + (h1 - 0.5) * S, pz = z + (h2 - 0.5) * S;
            FO.add('flower', M_FLOW[(fv + (k % 3 === 0 ? 1 : 0)) % 4], px, H(px, pz) - 0.02, pz, h1 * TAU, 0.85 + h2 * 0.7, h1, 0, 0);
          }
        }
        // —— 灌木 ——
        const bu = fbm2(x / 22 - 13.1, z / 22 + 5.9, 2, 2, .5) * 0.5 + 0.5;
        if (bu > 0.58 && rd > 8 && hashF2(ix, iz, 9) < (bu - 0.5) * 1.5) {
          if (!poiNear(x, z, 0.55) && !keep(x, z)) {
            const v = Math.floor(hashF2(ix, iz, 10) * 4), s = 0.75 + hashF2(ix, iz, 11) * 0.75;
            FO.add('bush', M_BUSH[v], x, hh - 0.04, z, hashF2(ix, iz, 12) * TAU, s, hashF2(ix, iz, 13), hashF2(ix, iz, 14) * 0.4, 1);
          }
        }
      } else {
        // 沙地 / 沙丘 / 山麓：稀疏碎石 + 极少量耐旱草丛
        if (sl > 0.42 || hh > 15) continue;
        if (!inWater(x, z) && !townNear(x, z) && hashF2(ix, iz, 21) < (t === 6 ? 0.05 : 0.10) && !poiNear(x, z, 0.5)) {
          // 用类型判断决定小石堆（避开水面与城镇）
          const v = Math.floor(hashF2(ix, iz, 22) * 4), s = 0.7 + hashF2(ix, iz, 23) * 1.1;
          FO.add('stone', M_PEB[v], x, hh - 0.03, z, hashF2(ix, iz, 24) * TAU, s, hashF2(ix, iz, 25), 0, 0);
        }
        if (t === 0 && hashF2(ix, iz, 26) < 0.055 && gn0(x, z) > 0.02 && !townNear(x, z)) {
          const h1 = hashF2(ix, iz, 27), h2 = hashF2(ix, iz, 28);
          FO.add('grass', M_LUSH[h1 < 0.5 ? 2 : 4], x, hh - 0.03, z, h1 * TAU, 0.7 + h2 * 0.5, h2, 0.8, 0);
        }
        // —— 针叶林：林地遮罩（大尺度起伏 + 斑块），越往山麓越密 ——
        if (t !== 6) {
          const fo = fbm2(x / 52 + 7.3, z / 52 - 11.7, 2, 2, .5) + fbm2(x / 17 - 3.1, z / 17 + 6.4, 2, 2, .5) * 0.42;
          const foTh = 0.205 - (t === 4 ? 0.03 : 0);
          const lakeD = Math.pow((x - Water.x) / (Water.rx * 1.55), 2) + Math.pow((z - Water.z) / (Water.rz * 1.65), 2);
          if (fo > foTh && sl < 0.42 && hh < 26 && lakeD > 1 && !poiNear(x, z, 1.0) && !keep(x, z) && !inWater(x, z)) {
            const pr = Math.min(0.92, 0.28 + (fo - foTh) * 1.9) * (t === 4 ? 0.55 : 1);
            const hs = hashF2(ix, iz, 31);
            if (hs < pr) {
              const px = x + (hashF2(ix, iz, 32) - 0.5) * S, pz = z + (hashF2(ix, iz, 33) - 0.5) * S;
              // 与已放置的树保持最小间距（防止重叠成团）
              let ok = true; for (const q of W.foliageRefs.pines) { const dx = q.x - px, dz = q.z - pz; if (dx * dx + dz * dz < 6.0) { ok = false; break; } }
              if (ok) {
                const v = Math.floor(hashF2(ix, iz, 34) * 3), s = 0.72 + hashF2(ix, iz, 35) * 0.62;
                const y = H(px, pz) - 0.12;
                const hd = FO.add('pine', M_PINE[v], px, y, pz, hashF2(ix, iz, 36) * TAU, s, hashF2(ix, iz, 37), hashF2(ix, iz, 38) * 0.35, 1);
                const col = { x: px, z: pz, r: 0.42 * s };
                W.colliders.push(col);
                regD({ kind: 'plant', pieces: 'tree', x: px, z: pz, r: 0.55 * s, hy: 9.5 * s, hp: 34, col: [0.2, 0.3, 0.16], colObj: col, onBreak: () => FO.destroy(hd) });
                W.foliageRefs.pines.push({ x: px, z: pz, h: hd });
              }
            }
          }
        }
      }
    }
    // (ii) 湖畔芦苇带（实例化，密度更高）
    for (let i = 0; i < 1500; i++) {
      const a = hashF2(i, 3, 41) * TAU, R = 0.9 + hashF2(i, 7, 42) * 0.3;
      const x = Water.x + Math.cos(a) * Water.rx * 1.2 * R, z = Water.z + Math.sin(a) * Water.rz * 1.3 * R;
      const hh = H(x, z); if (hh < Water.y - 0.42 || hh > Water.y + 0.5) continue;
      if (W.roadDist(x, z) < 5) continue;
      const v = Math.floor(hashF2(i, 9, 43) * 3);
      FO.add('reed', M_REED[v], x, hh - 0.05, z, hashF2(i, 11, 44) * TAU, 0.9 + hashF2(i, 13, 45) * 0.7, hashF2(i, 15, 46), hashF2(i, 17, 47) * 0.5, 0);
    }
    FO.build();
  }

  /* ============ 2) 岩石：风蚀巨石 + 台地岩（平滑法线） ============ */
  for (let i = 0; i < 520; i++) {
    const x = rr(20, W.W - 20), z = rr(20, W.H - 20); if (busy(x, z, 9)) continue;
    const t = W.typeAt(x, z); if (t !== 6 && t !== 4 && t !== 0) continue;
    if (W.slopeAt(x, z) > 0.4) continue;
    if (keep(x, z)) continue;
    const big = rnd() < 0.28;
    const s = big ? rr(2.2, 4.4) : rr(0.9, 2.2), fi = Math.floor(rnd() * 5), pad = big ? 2.5 : 1.2;
    if (i > 190 && !big) continue;
    W.addProp(E('boulder' + pad + '_' + fi, () => makeBoulder(pad * 10 + fi + 1, BOULDER_COLS[fi], big || pad === 3)), x, z, rnd() * TAU, s, { shadow: true, cull: 230, y: H(x, z) - s * 0.12 });
    if (s > 1.3) { W.addCollider(x, z, s * 0.82); regD({ kind: 'rock', pieces: 'rubble', x, z, r: s * 0.9, hy: s * 1.15, hp: 26 + s * 30, col: [0.48, 0.4, 0.34], colObj: W.colliders[W.colliders.length - 1], prop: W.props[W.props.length - 1] }); }
  }

  /* ============ 3) 遗迹残柱群（旧时代废墟） ============ */
  for (let i = 0; i < 54; i++) {
    const x = rr(40, W.W - 40), z = rr(40, W.H - 40); if (busy(x, z, 12)) continue;
    const tt = W.typeAt(x, z); if (tt !== 0 && tt !== 6 && tt !== 5) continue;
    if (W.slopeAt(x, z) > 0.22) continue;
    const n = 2 + (i % 3), a0 = rnd() * TAU, R = rr(2.5, 4.5);
    for (let k = 0; k < n; k++) {
      const a = a0 + k * 1.05, px = x + Math.cos(a) * R, pz = z + Math.sin(a) * R, hgt = rr(3, 7);
      W.addProp(E('pillar', () => { const b = new MB(); const c = C('#b09a80'), c2 = C('#8a7864'), c3 = C('#6e6254'); b.box(0, 0.35, 0, 1.5, 0.7, 1.5, c2, { spec: .06 }); b.box(0, 0.7 + 0.3, 0, 1.32, 0.6, 1.32, c, { spec: .06 }); for (let q = 0; q < 4; q++) b.box(0, 1.3 + q * 0.16, 0, 1.26 - q * 0.02, 0.12, 1.26 - q * 0.02, c2, { spec: .05 }); const f0 = b.nv; b.cyl(0, 1.86, 0, 0, 0.7 + hgt, 0, 0.5, 0.44, 10, c, { spec: .06, flat: 1 }); for (let v = f0; v < b.nv; v++) { const ang = Math.atan2(b.p[v * 3 + 2], b.p[v * 3]); const k2 = 0.86 + 0.14 * Math.sin(ang * 10 + b.p[v * 3 + 1]); b.c[v * 3] *= k2; b.c[v * 3 + 1] *= k2; b.c[v * 3 + 2] *= k2; } b.box(0, 0.7 + hgt + 0.14, 0, 1.34, 0.24, 1.34, c2, { spec: .05 }); b.box(0.1, 0.7 + hgt + 0.32, 0.05, 0.9, 0.12, 0.86, c3, { spec: .04 }); return b.build(); }), px, pz, a + (rnd() - 0.5) * 0.3, rr(0.8, 1.25), { shadow: true, y: H(px, pz) - 0.1, cull: 230 });
      W.addCollider(px, pz, 0.82); regD({ kind: 'pillar', pieces: 'rubble', x: px, z: pz, r: 0.9, hy: hgt + 2, hp: 34, col: [0.55, 0.48, 0.4], colObj: W.colliders[W.colliders.length - 1], prop: W.props[W.props.length - 1] });
    }
  }

  /* ============ 4) 高压线杆 + 垂落电缆（沿路） ============ */
  W.poles = [];
  const LIFT = ['wire0', 'wire1', 'wire2', 'wire3', 'wire4', 'wire5', 'wire6', 'wire7'];
  for (let ri = 0; ri < ROADS.length; ri++) {
    const len = (() => { let L = 0; const r = ROADS[ri]; for (let i = 0; i < r.length - 1; i++) L += Math.hypot(r[i + 1][0] - r[i][0], r[i + 1][1] - r[i][1]); return L; })();
    const step = 27, n = Math.floor(len / step); let prev = null, side = 1, wi = 0;
    for (let k = 0; k <= n; k++) {
      const t = (k * step + 7) / len; if (t > 0.97) break;
      side = (k % 2 === 0) ? 1 : -1;
      const pt = roadPt(ri, t, 6.0 * side); const x = pt.x, z = pt.z;
      if (busy(x, z, 1) || W.typeAt(x, z) === 1 || W.typeAt(x, z) === 2 || W.slopeAt(x, z) > 0.3) { prev = null; continue; }
      const v = rnd() < 0.12 ? 1 : (rnd() < 0.2 ? 2 : 0);
      W.addProp(E('pole' + v, () => makePowerPole(v)), x, z, pt.ang + Math.PI / 2 + (rnd() - 0.5) * 0.2, 1, { shadow: true, cull: 230 });
      W.addCollider(x, z, 0.3); regD({ kind: 'pole', pieces: 'tree', x, z, r: 0.42, hy: 7, hp: 9, col: [0.32, 0.3, 0.28], colObj: W.colliders[W.colliders.length - 1], prop: W.props[W.props.length - 1] });
      const top = [x, H(x, z) + (v === 1 ? 4.3 : 7.9), z];
      if (prev && prev.v !== 1 && v !== 1) {
        // 下垂电缆：3 根（上层 3 线 + 下层中 1 线）
        const key = LIFT[wi % LIFT.length]; wi++;
        const a = prev.top, b = top, mx = (a[0] + b[0]) / 2, mz = (a[2] + b[2]) / 2;
        const span = Math.hypot(b[0] - a[0], b[2] - a[2]); const sag = Math.min(1.6, span * 0.045);
        const wireMesh = E('wire' + (ri * 37 + k), () => {
          const bm = new MB(), WC = C('#151518');
          const cable = (ox, oy, ox2, oy2, rad) => {
            const N = 6; let p0 = null;
            for (let s = 0; s <= N; s++) { const u = s / N, d = Math.sin(u * Math.PI) * sag; const px = lerp(a[0] + ox, b[0] + ox2, u) - mx, py = lerp(a[1] + oy, b[1] + oy2, u) - d, pz = lerp(a[2] + ox, b[2] + ox2, u) - mz; const p = [px, py, pz]; if (p0) bm.cyl(p0[0], p0[1], p0[2], p[0], p[1], p[2], rad, rad, 4, WC, { spec: 0.35, cap: false }); p0 = p; }
          };
          cable(-1.0, 0.32, -1.0, 0.32, 0.022); cable(0, 0.32, 0, 0.32, 0.022); cable(1.0, 0.32, 1.0, 0.32, 0.022); cable(0, -0.68, 0, -0.68, 0.02);
          return bm.build();
        });
        W.addProp(wireMesh, mx, mz, 0, 1, { y: 0, shadow: false, cull: 230, low: true });
      }
      prev = { top, v, x, z };
    }
  }

  /* ============ 5) 报废车辆 / 坦克残骸（沿路与荒漠） ============ */
  const wreckSpots = WRECK_ROAD;
  for (const [ri, t, off, v] of wreckSpots) {
    const pt = roadPt(ri, t, off), x = pt.x, z = pt.z;
    if (inWater(x, z) || W.slopeAt(x, z) > 0.3) continue;
    W.addProp(E('wreckcar' + v, () => makeWreckCar(v)), x, z, pt.ang + (v === 2 ? 1.1 : Math.PI + (rnd() - 0.5) * 0.6), 1, { shadow: true, cull: 230, y: H(x, z) - 0.08 });
    W.colliders.push({ x, z, hx: 1.1, hz: 2.4, ry: pt.ang, box: true, ht: 2.4, base: W.heightAt(x, z) - 0.6 }); regD({ kind: 'wreck', pieces: 'rubble', x, z, r: 2.3, hy: 2.2, hp: 22, col: [0.42, 0.36, 0.32], colObj: W.colliders[W.colliders.length - 1], prop: W.props[W.props.length - 1] });
  }
  // 荒漠中半埋的轿车（远离道路）
  for (const [x, z, v, ry] of WRECK_FREE) {
    if (busy(x, z, 4) || inWater(x, z) || W.slopeAt(x, z) > 0.3) continue;
    W.addProp(E('wreckcar' + v, () => makeWreckCar(v)), x, z, ry, 1, { shadow: true, cull: 230, y: H(x, z) - 0.1 });
    W.colliders.push({ x, z, hx: 1.1, hz: 2.4, ry, box: true, ht: 2.4, base: W.heightAt(x, z) - 0.6 }); regD({ kind: 'wreck', pieces: 'rubble', x, z, r: 2.3, hy: 2.2, hp: 22, col: [0.42, 0.36, 0.32], colObj: W.colliders[W.colliders.length - 1], prop: W.props[W.props.length - 1] });
  }
  // 战车残骸（路边的旧战场）
  for (const [x, z, ry] of WRECK_TANK) {
    if (busy(x, z, 2) || W.slopeAt(x, z) > 0.3) continue;
    W.addProp(E('wrecktank', makeWreckTank), x, z, ry, 1, { shadow: true, cull: 230, y: H(x, z) - 0.08 });
    W.colliders.push({ x, z, hx: 1.35, hz: 2.2, ry, box: true, ht: 3.0, base: W.heightAt(x, z) - 0.3 }); regD({ kind: 'wreck', pieces: 'rubble', x, z, r: 2.4, hy: 2.8, hp: 46, col: [0.3, 0.3, 0.28], colObj: W.colliders[W.colliders.length - 1], prop: W.props[W.props.length - 1] });
  }

  /* ============ 6) 广告牌 / 路牌 / 隔离墩 / 拒马 ============ */
  {
    const bbs = BILLBOARDS;
    for (const [ri, t, off, v] of bbs) {
      const pt = roadPt(ri, t, off), x = pt.x, z = pt.z; if (inWater(x, z)) continue;
      W.addProp(E('billboard' + v, () => makeBillboard(v)), x, z, pt.ang + Math.PI + (v === 1 ? 0.9 : (rnd() - 0.5) * 0.3), 1, { shadow: true, cull: 260, y: H(x, z) - 0.05 });
      W.colliders.push({ x, z, hx: 2.8, hz: 0.5, ry: pt.ang, box: true, ht: 9, base: W.heightAt(x, z) }); regD({ kind: 'sign', pieces: 'rubble', x, z, r: 1.6, hy: 6, hp: 14, col: [0.4, 0.36, 0.3], colObj: W.colliders[W.colliders.length - 1], prop: W.props[W.props.length - 1] });
    }
    // 公路指示牌
    const rs = ROAD_SIGNS;
    for (const [ri, t, off, v] of rs) {
      const pt = roadPt(ri, t, off), x = pt.x, z = pt.z; if (inWater(x, z)) continue;
      W.addProp(E('roadsign' + v, () => makeRoadSign(v)), x, z, pt.ang + (off < 0 ? 0.15 : -0.1), 1, { shadow: true, cull: 200, y: H(x, z) });

    }
    // 隔离墩 / 拒马：路口检查站与山口前哨
    const barSpots = BARRIERS;
    for (const [ri, t, off, v, ry] of barSpots) {
      const pt = roadPt(ri, t, off), x = pt.x, z = pt.z; if (inWater(x, z)) continue;
      W.addProp(E('barrier' + v, () => makeBarrier(v)), x, z, pt.ang + ry, 1, { shadow: true, cull: 200, y: H(x, z) - 0.04 });
      if (v !== 3) { W.colliders.push({ x, z, hx: 0.5, hz: 1.3, ry: pt.ang + ry, box: true, ht: 1.3, base: W.heightAt(x, z) - 0.2 }); regD({ kind: 'barrier', pieces: 'rubble', x, z, r: 1.2, hy: 1.3, hp: 18, col: [0.55, 0.52, 0.48], colObj: W.colliders[W.colliders.length - 1], prop: W.props[W.props.length - 1] }); } else { W.addCollider(x, z, 0.9); regD({ kind: 'barrier', pieces: 'rubble', x, z, r: 1.0, hy: 1.2, hp: 16, col: [0.5, 0.46, 0.4], colObj: W.colliders[W.colliders.length - 1], prop: W.props[W.props.length - 1] }); }
    }
  }

  /* ============ 7) 断壁残垣（废墟建筑群，带碰撞） ============ */
  W.fires = [];
  {
    const clusters = RUINS;
    for (const [cx, cz, a0, n] of clusters) {
      let ok = 0;
      for (let k = 0; k < n; k++) {
        const a = a0 + k * (Math.PI / 2) + (k % 2 ? 0.25 : -0.15), d = 3.3 + (k % 2) * 0.4;
        const x = cx + Math.cos(a) * d, z = cz + Math.sin(a) * d;
        if (busy(x, z, 3) || inWater(x, z) || W.slopeAt(x, z) > 0.24) continue;
        const v = (k + (cx | 0)) % 3, ry = a + Math.PI / 2;
        W.addProp(E('ruinwall' + v, () => makeRuinWall(v)), x, z, ry, 1, { shadow: true, cull: 230, y: H(x, z) - 0.05 });
        W.colliders.push({ x, z, hx: 3.3, hz: 0.5, ry, box: true, ht: 7.5, base: W.heightAt(x, z) - 0.3 }); regD({ kind: 'ruin', pieces: 'rubble', x, z, r: 2.8, hy: 5.2, hp: 30, col: [0.45, 0.4, 0.34], colObj: W.colliders[W.colliders.length - 1], prop: W.props[W.props.length - 1] }); ok++;
        // 墙脚碎石
        if (k % 2 === 0) W.addProp(E('junk' + (k % 3), () => makeJunkPile(k % 3)), x + Math.cos(a) * 1.6, z + Math.sin(a) * 1.6, rnd() * TAU, rr(0.7, 1.0), { shadow: true, cull: 150, y: H(x, z) - 0.05 });
      }
      if (ok >= 2) { // 废墟中央的焚火
        W.addFire(cx, cz);
      }
    }
  }

  /* ============ 8) 拾荒者营地（帐篷 + 焚烧桶 + 废料堆） ============ */
  {
    const camps = CAMPS;
    for (const [x, z, ry, v] of camps) {
      if (busy(x, z, 6) || inWater(x, z)) continue;
      W.addProp(E('tent' + v, () => makeTent(v)), x, z, ry, 1, { shadow: true, cull: 200, y: H(x, z) - 0.05 });
      W.colliders.push({ x, z, hx: 1.5, hz: 1.7, ry, box: true, ht: 2.2, base: W.heightAt(x, z) - 0.2 }); regD({ kind: 'tent', pieces: 'rubble', x, z, r: 2.0, hy: 2.1, hp: 16, col: [0.5, 0.44, 0.3], colObj: W.colliders[W.colliders.length - 1], prop: W.props[W.props.length - 1] });
      const fx = x + Math.sin(ry + 1.9) * 3.0, fz = z + Math.cos(ry + 1.9) * 3.0;
      W.addFire(fx, fz, true);
      W.addProp(E('junk' + v, () => makeJunkPile(v)), x + Math.sin(ry - 1.4) * 2.8, z + Math.cos(ry - 1.4) * 2.8, ry + 1, 0.9, { shadow: true, cull: 150, y: H(x, z) - 0.05 });
      W.addDestructible(x + Math.sin(ry) * 3.4 + 1.2, z + Math.cos(ry) * 3.4, 'barrel', rnd() * TAU);
      W.addDestructible(x + Math.sin(ry) * 3.4 - 0.6, z + Math.cos(ry) * 3.4 + 0.8, 'crate', rnd() * TAU);
    }
  }

  /* ============ 9) 地标：水塔 ============ */
  {
    const wt = TOWERS;
    for (const [x, z, ry] of wt) {
      if (busy(x, z, 2) || inWater(x, z) || W.slopeAt(x, z) > 0.3) { // 往旁边挪
        let placed = false; for (let k = 0; k < 8 && !placed; k++) { const a = k * 0.8, px = x + Math.cos(a) * 8, pz = z + Math.sin(a) * 8; if (!busy(px, pz, 2) && !inWater(px, pz) && W.slopeAt(px, pz) < 0.3) { W.addProp(E('watertower', makeWaterTower), px, pz, ry, 1, { shadow: true, cull: 260, y: H(px, pz) }); W.addCollider(px, pz, 3.0); W.colliders[W.colliders.length - 1].noCam = true; placed = true; } }
      } else { W.addProp(E('watertower', makeWaterTower), x, z, ry, 1, { shadow: true, cull: 260, y: H(x, z) }); W.addCollider(x, z, 3.0); W.colliders[W.colliders.length - 1].noCam = true; }
    }
  }

  /* --- 拉多镇 --- */
  /* --- 拉多镇 --- */
  this.buildTown('lado', 100, 330, [
    { x: -18, z: -8, ry: 0.5, w: 8, d: 6.5, h: 2.95, wall: '#c2a07a', roofCol: '#9a3a2a', sign: '#f0e0b0', label: '旅馆', key: 'lado_inn', noBack: true },
    { x: -4, z: -15, ry: 0.1, w: 7.5, d: 6, h: 2.85, wall: '#b89a74', roofCol: '#7a4a30', sign: '#ffd890', label: '道具店', key: 'lado_item' },
    { x: 15, z: -12, ry: -0.35, w: 9, d: 6.5, h: 3.0, wall: '#a89070', roofCol: '#6a5a52', roof: 'flat', sign: '#ffe8b0', label: '猎人办事处', key: 'lado_office' },
    { x: -19, z: 10, ry: 2.5, w: 8, d: 6, h: 2.9, wall: '#c8a888', roofCol: '#8a3a2a', sign: '#f0d0a0', label: '武器店', key: 'lado_weapon' },
    { x: -5, z: 16, ry: Math.PI + 0.12, w: 9, d: 7, h: 3.05, wall: '#9a9aa0', roofCol: '#4a5a6a', roof: 'flat', sign: '#d0e8ff', label: '战车装备', key: 'lado_tank' },
    { x: 15, z: 11, ry: -2.6, w: 8.5, d: 6.5, h: 2.95, wall: '#b09068', roofCol: '#555a60', roof: 'flat', sign: '#ffcf80', label: '修理店', key: 'lado_garage' },
  ], { name: '拉多镇', x: 100, z: 330 });

  /* --- 波布镇 --- */
  this.buildTown('bobu', 420, 240, [
    { x: -18, z: -12, ry: 0.45, w: 8.5, d: 6.5, h: 2.95, wall: '#c8a478', roofCol: '#a84430', sign: '#ffe0a0', label: '旅馆', key: 'bobu_inn', noBack: true },
    { x: 0, z: -17, ry: 0.05, w: 9, d: 6.5, h: 2.9, wall: '#b89878', roofCol: '#8a4a30', sign: '#ffe0a0', label: '杂货店', key: 'bobu_item' },
    { x: 17, z: -10, ry: -0.4, w: 8.5, d: 6.5, h: 3.05, wall: '#a88868', roofCol: '#5a3a3a', sign: '#ffb060', label: '酒吧', key: 'bobu_bar', lit: true },
    { x: -17, z: 12, ry: 2.6, w: 9.5, d: 7, h: 3.1, wall: '#9a989e', roofCol: '#4a5262', roof: 'flat', sign: '#d0e8ff', label: '战车装备', key: 'bobu_tank' },
    { x: 14, z: 14, ry: -2.55, w: 8.5, d: 6.5, h: 2.95, wall: '#b09068', roofCol: '#555a60', roof: 'flat', sign: '#ffcf80', label: '修理店', key: 'bobu_garage' },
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
/* 焚烧桶（带火光：updateThings 里生成火焰与烟粒子） */
World.addFire = function (x, z, barrel) {
  const m = ensureMesh('firebarrel', makeFireBarrel);
  const p = this.addProp(m, x, z, rnd() * TAU, 1, { shadow: true, cull: 180, y: World.heightAt(x, z) - 0.03 });
  this.addCollider(x, z, 0.4);
  (this.fires = this.fires || []).push({ x, y: p.y, z });
  return p;
};

World.buildTown = function (id, cx, cz, houses, info) {
  const W = this, H = (x, z) => W.heightAt(x, z);
  const town = { id, ...info, doors: [], npcs: [], cx, cz };
  World.towns = World.towns || {}; World.towns[id] = town;
  World.buildings = World.buildings || [];
  const S = 1.0;                                    // 房屋网格按 1:1 真实米制建模（1 门 = 1.2×2.05 m，檐口 3.0~3.4 m，对照 1.75 m 的成年人）
  const BASE = 0.36;                                // 室内地板 / 石基高度（与 makeHouse 的 base 默认值一致）
  // 小型的风化围墙 / 路牌
  for (const h of houses) {
    const mesh = ensureMesh('house_' + id + '_' + h.key, () => makeHouse({ key: h.key, w: h.w, d: h.d, h: h.h, base: BASE, wall: h.wall, roofCol: h.roofCol, roof: h.roof || 'gable', floors: 1, sign: true, signCol: h.sign, lit: h.lit !== false, doorX: 0, sideWins: 2, noBack: !!h.noBack }));
    const bx = h.x + cx, bz = h.z + cz, y = H(bx, bz), s = S;
    const p = W.addProp(mesh, bx, bz, h.ry, s, { shadow: true, y, cull: 320 });
    const hw = h.w * s / 2, hd = h.d * s / 2, wallT = 0.3;
    // 建筑记录：可进入（玩家 / 步行）与可破坏（炮击 / 冲撞）
    const b = { id: id + '_' + h.key, key: h.key, town: id, label: h.label, x: bx, z: bz, ry: h.ry, s, w: h.w * s, d: h.d * s, h: BASE + h.h * s, y, prop: p, mesh, inW: s * (h.w - 0.65), inD: s * (h.d - 0.65), floorY: y + BASE, hp: 150, maxHp: 150, ruined: false, enter: true, wallT, cols: [], wall: h.wall, roofCol: h.roofCol, wallC: C(h.wall), roofC: C(h.roofCol) };
    b.rad2 = (Math.hypot(b.w, b.d) / 2 + 1.2) * (Math.hypot(b.w, b.d) / 2 + 1.2);
    const addCol = (dx, dz, ly, lry, hx, hz, o) => { const c = Math.cos(h.ry), sn = Math.sin(h.ry); const col = Object.assign({ x: bx + dx * c + dz * sn, z: bz - dx * sn + dz * c, hx, hz, ry: h.ry + lry, box: true, dy: ly, owner: b }, o || {}); b.cols.push(col); W.colliders.push(col); return col; };
    // 四面墙的碰撞（比模型薄，厚度 0.3）
    const hh = BASE + h.h * s + 0.1;
    addCol(0, -(hd - wallT / 2), hh / 2, Math.PI / 2, wallT / 2, hw, { ht: hh, base: y });              // 后墙
    addCol(-(hw - wallT / 2), 0, hh / 2, 0, wallT / 2, hd, { ht: hh, base: y });                        // 左墙
    addCol(hw - wallT / 2, 0, hh / 2, 0, wallT / 2, hd, { ht: hh, base: y });                          // 右墙
    const doorHalf = 0.66;                                                                             // 门洞净宽 1.32 m（与门框内侧对齐）
    const segW = hw - doorHalf;
    addCol(-(doorHalf + segW / 2), hd - wallT / 2, hh / 2, Math.PI / 2, wallT / 2, segW / 2, { ht: hh, base: y }); // 前墙左段（hz 为半长）
    addCol(doorHalf + segW / 2, hd - wallT / 2, hh / 2, Math.PI / 2, wallT / 2, segW / 2, { ht: hh, base: y });  // 前墙右段
    b.doorCol = addCol(0, hd - wallT / 2, 1.1, Math.PI / 2, 0.3, doorHalf + 0.12, { ht: BASE + 2.05, base: y, open: true }); // 门洞：步行可过，坦克不可进
    // 门的位置：房体本地 (0, d/2+2.2) 旋转后的世界坐标
    const dx = bx + Math.sin(h.ry) * (h.d / 2 + 2.2) * s, dz = bz + Math.cos(h.ry) * (h.d / 2 + 2.2) * s;
    // 门前的灯笼
    const lx = bx + Math.sin(h.ry) * (h.d / 2 + 0.9) * s + Math.cos(h.ry) * 1.9 * s, lz = bz + Math.cos(h.ry) * (h.d / 2 + 0.9) * s - Math.sin(h.ry) * 1.9 * s;
    W.addProp(ensureMesh('lamp', makeLamp), lx, lz, h.ry, 0.85, { shadow: true, y: H(lx, lz), noCollide: true });
    W.lamps.push([lx, H(lx, lz) + 3.1, lz, 1]);
    const door = { x: dx, z: dz, label: h.label, key: h.key, town: id, ry: h.ry, y: H(dx, dz), bld: b };
    b.door = door;
    town.doors.push(door); W.doors.push(door);
    World.buildings.push(b);
  }
  // 路灯 + 水井 + 杂物
  const slots = [[0, 0], [-8, 3], [9, -4], [-6, -6], [6, 7]];
  for (let i = 0; i < slots.length; i++) {
    let [ox, oz] = slots[i]; const a = h => h;
    const lx = cx + ox * 2.2 + Math.sin(i * 1.7) * 3, lz = cz + oz * 2.2 + Math.cos(i * 2.1) * 3;
    if (W.roadDist(lx, lz) < 4) { ox += 6; }
    const px = cx + ox * 2.2 + Math.sin(i * 1.7) * 3, pz = cz + oz * 2.2 + Math.cos(i * 2.1) * 3;
    const isLamp = i < 3;
    if (isLamp) { W.addProp(ensureMesh('lamp', makeLamp), px, pz, i * 1.3, 1, { shadow: true, y: H(px, pz) }); W.lamps.push([px, H(px, pz) + 3.6, pz, 1]); W.addCollider(px, pz, 0.32); }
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
  const col = { x, z, r: (kind === 'barrel' ? 0.36 : 0.6) * s };
  this.colliders.push(col);
  const t = { kind, pos: [x, p.y + 0.45, z], r: (kind === 'barrel' ? 0.38 : 0.64) * s, hp: kind === 'barrel' ? 1 : 2, prop: p, col, dead: false, burn: 0, timer: 0, x, z };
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
  W.passCollider = { x: x, z: z, hx: 5.5, hz: 26, ry: 0.05, box: true, ht: 12, base: y - 1 };
  W.colliders.push(W.passCollider);
  // 巨炮炮台：基座 + 可旋转炮塔 + 长炮管
  // 巨炮（真实比例：三层楼高 ≈ 11m）—— 基座碉堡 5.8m + 炮塔 3.8m + 炮管前伸 10.5m
  const base = ensureMesh('cannonBase', () => { const b = new MB(), d = C('#55585e'), d2 = C('#3a3c42'), d3 = C('#6a6e78'), r = C('#7a2a22'); b.box(0, 1.7, 0, 9.6, 3.4, 9.6, d2, { spec: .3, top: d }); b.box(0, 0.55, 0, 10.8, 1.1, 10.8, C('#33353b'), { spec: .2 }); b.cyl(0, 3.4, 0, 0, 5.1, 0, 4.3, 3.7, 16, d, { spec: .4, colB: d2 }); b.cyl(0, 5.1, 0, 0, 5.8, 0, 3.8, 3.4, 16, r, { spec: .45 }); b.cyl(0, 5.8, 0, 0, 6.1, 0, 3.2, 3.0, 16, d3, { spec: .5 }); for (let i = 0; i < 10; i++) { const a = i / 10 * TAU; b.box(Math.cos(a) * 4.15, 4.1, Math.sin(a) * 4.15, 0.7, 2.4, 0.7, d2, { spec: .3 }); } for (let i = 0; i < 8; i++) { const a = (i + 0.5) / 8 * TAU; b.box(Math.cos(a) * 4.9, 2.1, Math.sin(a) * 4.9, 1.2, 0.5, 1.2, d3, { spec: .3 }); } return b.build(); });
  const tur = ensureMesh('cannonTurret', () => { const b = new MB(), d = C('#4a4e56'), d2 = C('#2e3038'), d3 = C('#5c626e'), r = C('#8a2a20'); b.box(0, 1.5, -0.6, 6.6, 3.4, 5.8, d, { spec: .4, top: mul3(d, 1.3), taper: .5 }); b.box(0, 1.7, 2.3, 5.2, 2.6, 1.8, r, { spec: .4, top: mul3(r, 1.25) }); b.box(-2.3, 3.35, -0.7, 0.9, 0.7, 2.0, d2, {}); b.box(2.3, 3.35, -0.7, 0.9, 0.7, 2.0, d2, {}); b.cyl(-1.0, 3.3, -1.0, -1.0, 3.85, -1.0, 0.8, 0.72, 12, d3, { spec: .4 }); b.box(1.0, 3.6, -1.1, 1.5, 0.75, 1.8, d2, { spec: .3 }); b.cyl(1.6, 3.8, -1.4, 1.6, 7.6, -1.6, 0.07, 0.04, 6, d3, { spec: .6 }); for (const sx of [-1, 1]) b.box(sx * 3.35, 1.8, -0.5, 0.3, 2.2, 4.0, d2, { spec: .35 }); b.box(0, 0.5, 2.9, 7.2, 0.8, 0.8, d2, { spec: .4 }); return b.build(); });
  const gun = ensureMesh('cannonGun', () => { const b = new MB(), d = C('#3a3e46'), d2 = C('#565c68'); b.cyl(0, 0, 0, 0, 0, 6.6, 0.95, 0.8, 14, d, { spec: .6 }); b.cyl(0, 0, 6.6, 0, 0, 7.4, 1.1, 1.0, 14, d2, { spec: .6 }); b.cyl(0, 0, 7.4, 0, 0, 9.4, 0.82, 0.74, 14, d, { spec: .6 }); b.cyl(0, 0, 8.3, 0, 0, 9.0, 1.05, 1.05, 14, d2, { spec: .7 }); b.cyl(0, 0, 9.4, 0, 0, 10.5, 1.15, 1.3, 14, d2, { spec: .7 }); b.cyl(0, 0, 10.5, 0, 0, 10.9, 0.86, 0.86, 14, C('#15161a'), {}); return b.build(); });
  W.passTurret = { x, z, y: y + 5.8, by: y, base, tur, gun, turOff: [0, 1.90, 3.2], gunLen: 9.6, pitch: 0.03, hp: 1, maxHp: 1, dead: false, charge: 0, fireCd: 2, active: false, flash: 0, yaw: 0 };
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
  const put = (px, pz, ry, L) => { const gy = W.heightAt(px, pz); W.addProp(segMesh(L), px, pz, ry, 1, { shadow: true, y: gy + 0.0 }); W.colliders.push({ x: px, z: pz, hx: wallT / 2 + 0.4, hz: L / 2, ry, box: true, ht: wallH + 1.5, base: W.heightAt(px, pz) - 0.5 }); };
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
  const barrack = ensureMesh('barrack', () => makeHouse({ w: 11, d: 7, h: 3.1, wall: '#5a6068', roofCol: '#3a3e46', roof: 'flat', floors: 1, lit: true, door: true, sideWins: 3, doorCol: '#33383e' }));
  const br = [[-16, -12, 0.15], [4, -15, -0.1], [17, 12, -1.45]];
  for (const [ox, oz, ry] of br) { const px = x + ox, pz = z + oz; W.addProp(barrack, px, pz, ry, 1, { shadow: true, y: W.heightAt(px, pz) + 0.5 }); W.colliders.push({ x: px, z: pz, hx: 6, hz: 4.2, ry, box: true, ht: 7, base: W.heightAt(px, pz) - 0.2 }); }
  // 武器箱 / 油桶
  for (const [ox, oz] of [[-10, 2], [-8, 4], [10, -2], [12, 0], [-20, 8], [20, -6]]) W.addDestructible(x + ox, z + oz, rnd() < 0.55 ? 'barrel' : 'crate', rnd() * TAU);
  // 牢房：北侧的一间小铁屋，门朝向 +z（朝院子）
  const cell = ensureMesh('cellblock', () => { const mm = new MB(), c = C('#4a4e58'), c2 = C('#2e323a'), c3 = C('#6a707c'); mm.box(0, 3, 0, 9, 6, 7, c, { spec: .3, top: c3 }); mm.box(0, 6.3, 0, 9.6, 0.6, 7.6, c2, {}); mm.box(0, 1.8, 3.56, 2.6, 3.6, 0.3, c2, { spec: .3 }); for (let i = -2; i <= 2; i++) mm.box(i * 0.5, 1.8, 3.75, 0.14, 3.5, 0.14, c3, { spec: .6 }); mm.box(0, 2.1, 3.8, 2.4, 0.14, 0.14, c3, { spec: .6 }); mm.box(-2.8, 4.2, 3.56, 1.3, 1.1, 0.1, C('#ffd890'), { emit: .8 }); mm.box(2.8, 4.2, 3.56, 1.3, 1.1, 0.1, C('#ffd890'), { emit: .8 }); return mm.build(); });
  W.fortCell = { x: x - 1, z: z - 15, y: W.heightAt(x - 1, z - 15) + 0.5 };
  W.addProp(cell, W.fortCell.x, W.fortCell.z, 0, 1, { shadow: true, y: W.fortCell.y });
  W.colliders.push({ x: W.fortCell.x, z: W.fortCell.z, hx: 5.0, hz: 4.0, ry: 0, box: true, ht: 6, base: W.heightAt(W.fortCell.x, W.fortCell.z) - 0.2 });
  // 路灯
  for (const [ox, oz] of [[-8, 20], [8, 20], [-24, 0], [24, 0], [0, -4]]) { const px = x + ox, pz = z + oz; W.addProp(ensureMesh('lamp', makeLamp), px, pz, 0, 1.1, { shadow: true, y: W.heightAt(px, pz) + 0.4 }); W.lamps.push([px, W.heightAt(px, pz) + 4.2, pz, 1]); }
  // 南墙外侧的门牌
};

/* ---------- 绿洲 ---------- */
World.buildOasis = function () {
  const W = this, cx = Water.x, cz = Water.z;
  // 水边芦苇丛 + 岸边草丛
  for (let i = 0; i < 40; i++) {
    const a = rnd() * TAU, R = rr(0.9, 1.08), x = cx + Math.cos(a) * Water.rx * 1.2 * R, z = cz + Math.sin(a) * Water.rz * 1.3 * R;
    const hh = W.heightAt(x, z); if (hh < Water.y - 0.35 || hh > Water.y + 0.55) continue;
    W.addProp(ensureMesh('reeds' + (i % 3), () => makeReeds(i % 3)), x, z, rnd() * TAU, rr(0.85, 1.35), { shadow: false, low: true, cull: 120 });
  }
  for (let i = 0; i < 26; i++) {
    const a = rnd() * TAU, R = rr(1.0, 1.35), x = cx + Math.cos(a) * Water.rx * 1.1 * R, z = cz + Math.sin(a) * Water.rz * 1.25 * R;
    const hh = W.heightAt(x, z); if (hh < Water.y + 0.25 || hh > Water.y + 4) continue;
    const v = i % 4; W.addProp(ensureMesh('tuft' + v, () => makeGrassTuft(v)), x, z, rnd() * TAU, rr(1.0, 1.7), { shadow: false, low: true, cull: 70 });
  }
  for (let i = 0; i < 26; i++) {
    const a = i / 26 * TAU + rr(-0.15, 0.15), R = rr(1.06, 1.5), x = cx + Math.cos(a) * Water.rx * 1.2 * R / 1.2, z = cz + Math.sin(a) * Water.rz * 1.25 * R;
    const hh = W.heightAt(x, z); if (hh < Water.y + 0.3 || hh > Water.y + 4) continue;
    if (W.roadDist(x, z) < 6) continue;
    if (i % 3 !== 0) { const v = i % 3, s = rr(1.05, 1.6); W.addProp(ensureMesh('palm' + v, () => makePalm(v)), x, z, rnd() * TAU, s, { shadow: true, cull: 260 }); W.addCollider(x, z, 0.45 * s); }
    else W.addProp(ensureMesh('boulder2_' + (i % 5), () => makeBoulder(i + 3, '#9a7a5c', false)), x, z, rnd() * TAU, rr(0.6, 1.4), { shadow: true });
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
  for (let i = 0; i < 14; i++) { const a = rnd() * TAU, R = rr(30, 62), x = P.x + Math.cos(a) * R, z = P.z + Math.sin(a) * R * 0.8; if (Math.abs(W.heightAt(x, z) - P.h) > 6) continue; W.addProp(ensureMesh('boulder1_' + (i % 5), () => makeBoulder(30 + i, rpick(['#c8925a', '#b8804e', '#b8875a']), i % 3 === 0)), x, z, rnd() * TAU, rr(1, 2.6), { shadow: true, cull: 230 }); }
};

/* ---------- 路标与海报 ---------- */
World.buildRoadside = function () {
  const W = this;
  const spots = [[120, 345, 0.4], [180, 322, 0.9], [270, 215, 0.5], [350, 216, -0.4], [455, 222, 0.7], [500, 180, 0.5], [540, 118, 0.4], [450, 272, -0.6]];
  for (const [x, z, ry] of spots) { if (W.roadDist(x, z) < 5) continue; const y = W.heightAt(x, z); W.addProp(ensureMesh('sign', makeSign), x, z, ry, 1, { shadow: true, y }); }
  // 一盏废弃的路灯在这条旧路上
  for (const [x, z] of [[90, 316], [230, 236], [338, 194], [432, 254]]) { if (W.roadDist(x, z) < 5.5) continue; W.addProp(ensureMesh('lamp', makeLamp), x, z, 0.6, 1, { shadow: true, y: W.heightAt(x, z) }); W.lamps.push([x, W.heightAt(x, z) + 3.6, z, 1]); }
};

/* ---------- NPC（简单游走） ---------- */
World.addNPC = function (o) {
  // o:{x,z,ry,kind:'hunter'|...,name,talk:async()=>{},wander}
  // 优先使用 CC0 骨骼角色（People，见 04p_people.js）；资源不可用时回退到旧程序化人物
  const y = this.heightAt(o.x, o.z);
  if (!o.mesh && typeof People !== 'undefined' && People.ok()) {
    const n = { x: o.x, y, z: o.z, hx: o.x, hz: o.z, ry: o.ry || 0, ryT: o.ry || 0, kind: o.kind, name: o.name, talk: o.talk, wander: o.wander || 0, walk: 0, speed: o.speed || 1.4, label: o.label || o.name, node: o.node, bob: rnd() * 9, r: 0.5, pl: People.look(o.kind), st: People.state('idle', rnd() * 2) };
    (this.npcs = this.npcs || []).push(n); return n;
  }
  // makePerson() 返回 { body: GPU网格 }，这里必须取到 GPU 网格本体，否则 GLR.draw 拿到的是空对象，NPC 会变成看不见的“幽灵”
  const raw = o.mesh || ensureMesh('person_' + o.kind, () => makePerson(PERSON_DEF[o.kind] || {}));
  const m = raw && raw.body ? raw.body : raw;
  const rig = raw && raw.parts ? raw : null;
  const n = { x: o.x, y, z: o.z, hx: o.x, hz: o.z, ry: o.ry || 0, ryT: o.ry || 0, mesh: o.meshKey || (m.obj || (m.obj = { body: m })), body: m, rig, kind: o.kind, name: o.name, talk: o.talk, wander: o.wander || 0, walk: 0, speed: o.speed || 1.4, label: o.label || o.name, node: o.node, bob: rnd() * 9, r: 0.5 };
  (this.npcs = this.npcs || []).push(n); return n;
};
World.addDog = function (o) {
  const y = this.heightAt(o.x, o.z);
  if (typeof People !== 'undefined' && People.ok()) {
    const n = { x: o.x, y, z: o.z, hx: o.x, hz: o.z, ry: rnd() * TAU, ryT: 0, kind: 'dog', name: '狗', talk: o.talk, wander: o.wander || 1, walk: 0, speed: 1.5, label: '', node: o.node, r: 0.5, bob: 0, pl: People.look('dog'), st: People.state('idle', rnd() * 2) };
    n.ryT = n.ry; this.npcs.push(n); return n;
  }
  const m = ensureMesh('dog', makeDog);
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
    if (n.pl && n.st) {
      // 动画状态机：行走 ↔ 待机；对话时转身面向玩家并做说话动作
      const walking = n.walk > 0 && n.tx !== undefined && Math.hypot(n.tx - n.x, n.tz - n.z) > 0.2;
      let want = walking ? 'walk' : 'idle';
      if (!walking && n.kind !== 'dog' && UI.busy() && dt) {
        const pp = (typeof Foot !== 'undefined' && Foot.active) ? Foot.pos : Tank.pos;
        const ddx = pp[0] - n.x, ddz = pp[2] - n.z;
        if (ddx * ddx + ddz * ddz < 8 * 8) { n.ryT = Math.atan2(ddx, ddz); want = n.kind === 'drunk' ? 'dance' : 'talk'; }
      }
      if (n.kind === 'dog') {
        People.advance(n.st, want === 'walk' ? 'walk' : 'idle', dt, want === 'walk' ? 1.25 : 1);
      } else People.advance(n.st, want, dt, walking ? clamp(n.speed / 1.5, 0.7, 1.6) : 1);
    }
  }
};
World.drawNPCs = function (opts) {
  const t = FRAME / 60;
  for (const n of (this.npcs || [])) {
    if (n.hidden) continue;
    const dx = n.x - GLR.cam.eye[0], dz = n.z - GLR.cam.eye[2]; if (dx * dx + dz * dz > 150 * 150) continue;
    if (n.pl && n.st && typeof People !== 'undefined' && People.ok()) { People.draw(n.pl, n.x, n.y, n.z, n.ry, n.st, opts || {}); continue; }
    if (n.kind === 'dog') { const bob = Math.abs(n.walk > 0 ? Math.sin(t * 14 + n.bob) * 0.05 : 0); const M = M4.trs(MAT1, [n.x, n.y + bob, n.z], n.ry, 0, 0, 1); GLR.draw(n.body, M, opts || {}); continue; }
    const walking = n.walk > 0;
    if (walking) { n.anim = (n.anim || 0) + (opts && opts.dt || 1 / 60) * (n.speed || 1.4) * 5.2; }
    else n.anim = (n.anim || 0) * 0.85;
    const amp = walking ? 0.5 : 0.0, bob = walking ? Math.abs(Math.sin(n.anim)) * 0.035 : Math.sin(t * 1.8 + n.bob) * 0.008;
    if (n.rig) drawPerson(MAT1, n.rig, n.x, n.y + bob, n.z, n.ry, n.anim || 0, amp, opts || {});
    else { const M = M4.trs(MAT1, [n.x, n.y + bob, n.z], n.ry, 0, 0, 1); GLR.draw(n.body, M, opts || {}); }
  }
};
const MAT1 = new Float32Array(16), MAT2 = new Float32Array(16), MAT3 = new Float32Array(16);

/* ---------- 绘制全部道具 ---------- */
World.drawProps = function () {
  const eye = GLR.cam.eye, t = GLR.time;
  // 远处裁剪 230m
  for (const p of this.props) {
    if (p.dead) continue;
    const lim = p.cull || 230, dx = p.x - eye[0], dz = p.z - eye[2]; if (dx * dx + dz * dz > lim * lim) continue;
    const M = p.m || (p.m = new Float32Array(16));
    M4.trs(M, [p.x, p.y, p.z], p.ry, 0, 0, p.s);
    const o = p.opt;
    GLR.draw(p.mesh, M, o);
  }
  // 实例化地被 / 针叶林
  if (typeof Foliage !== 'undefined' && Foliage.built) Foliage.draw(eye);
  // NPC
  this.drawNPCs();
  // 巨炮
  const pt = this.passTurret;
  if (pt && !pt.dead) {
    const mb = STATIC_M; M4.trs(mb, [pt.x, pt.by, pt.z], pt.yaw, 0, 0, 1); GLR.draw(pt.base, mb, {});
    M4.trs(mb, [pt.x, pt.y, pt.z], pt.yaw, 0, 0, 1); GLR.draw(pt.tur, mb, { flash: pt.flash > 0 ? (pt.flash * 0.35) : 0 });
    const go = pt.turOff || [0, 0.7, 1.9];
    M4.trs(mb, [pt.x + Math.sin(pt.yaw) * go[2], pt.y + go[1] * Math.cos(pt.pitch), pt.z + Math.cos(pt.yaw) * go[2]], pt.yaw, -pt.pitch, 0, 1);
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
    const lim = Math.min(95, p.cull || 230), dx = p.x - eye[0], dz = p.z - eye[2]; if (dx * dx + dz * dz > lim * lim) continue;
    if (p.low) continue;
    const M = p.m || (p.m = new Float32Array(16)); M4.trs(M, [p.x, p.y, p.z], p.ry, 0, 0, p.s);
    GLR.drawShadowMesh(p.mesh, M);
  }
  if (typeof Foliage !== 'undefined' && Foliage.built) { Foliage.shadow(eye); }
  for (const n of (this.npcs || [])) { if (n.hidden) continue; const dx = n.x - eye[0], dz = n.z - eye[2]; if (dx * dx + dz * dz > R2) continue; if (n.pl && n.st && typeof People !== 'undefined' && People.ok()) { People.drawShadow(n.pl, n.x, n.y, n.z, n.ry, n.st, {}); continue; } M4.trs(MAT1, [n.x, n.y, n.z], n.ry, 0, 0, 1); GLR.drawShadowMesh(n.body, MAT1); }
  const pt = this.passTurret; if (pt && !pt.dead) { M4.trs(MAT1, [pt.x, pt.by, pt.z], pt.yaw, 0, 0, 1); GLR.drawShadowMesh(pt.base, MAT1); M4.trs(MAT1, [pt.x, pt.y, pt.z], pt.yaw, 0, 0, 1); GLR.drawShadowMesh(pt.tur, MAT1); }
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
/* ---------- 地标发现系统（开放世界探索感）：小地图图标 + 首次抵达横幅 + 顶部罗盘指引 ---------- */
World.landmarks = [
  { id: 'lado', x: 100, z: 330, r: 38, n: '拉多镇', s: '荒野 · 红狼的旅途从这里开始' },
  { id: 'ruins1', x: 168, z: 344, r: 22, n: '旧世界遗址', s: '断壁残垣 —— 大破坏之前的建筑' },
  { id: 'camp1', x: 186, z: 300, r: 17, n: '拾荒者营地', s: '篝火尚温，拾荒人不知去向' },
  { id: 'tower1', x: 136, z: 306, r: 15, n: '废弃水塔', s: '锈蚀的钢架，还挂着褪色的警示牌' },
  { id: 'cave', x: 220, z: 380, r: 26, n: '拉多南洞', s: '传闻洞窟深处盘踞着巨大的怪物' },
  { id: 'oasis', x: 200, z: 150, r: 36, n: '小绿洲', s: '荒漠中罕见的淡水湖' },
  { id: 'pass', x: 305, z: 200, r: 26, n: '山口 · 巨炮', s: '通向东方的唯一隘口' },
  { id: 'bobu', x: 420, z: 240, r: 36, n: '波布镇', s: '东部的集镇' },
  { id: 'ruins2', x: 470, z: 200, r: 24, n: '格纳库旧址', s: '旧时代的战车仓库废墟' },
  { id: 'tower2', x: 392, z: 249, r: 15, n: '波布水塔', s: '还能望见塔顶的航标灯' },
  { id: 'fort', x: 560, z: 86, r: 36, n: '匪帮据点', s: '戈麦斯一伙的老巢' },
  { id: 'dunes', x: 452, z: 300, r: 22, n: '沙海残骸', s: '半埋在沙里的旧时代车队' },
  { id: 'shark', x: 500, z: 342, r: 50, n: '大沙漠', s: '沙丘之下藏着沙鲨' },
];
World.discover = function (silent) {
  if (typeof Game === 'undefined' || !Tank.pos || !G.flags) return;
  const seen = (G.flags.seen = G.flags.seen || {});
  const p = (typeof Foot !== 'undefined' && Game.mode === 'foot' && Foot.active) ? Foot.pos : Tank.pos; let cur = null;
  for (const lm of this.landmarks) { const d = Math.hypot(p[0] - lm.x, p[2] - lm.z); lm.dist = d; if (d < lm.r) cur = lm; if (!silent && !seen[lm.id] && d < lm.r) { seen[lm.id] = 1; if (!UI.busy() && !Combat.active) { UI.showBanner(lm.n, lm.s, 3.0, '#ffd680'); Snd.sfx('ok'); this._lastLm = lm.id; } else this._pendingLm = lm; } }
  this.curLm = cur;
};
World.resetState = function () {
  // 新游戏：恢复被摧毁的物体 / 宝箱 / NPC 隐藏
  this.chests.forEach(c => { c.taken = false; });
  this._reset = true; Sk.override = null; this._lastLm = null; this._pendingLm = null;
  if (typeof Cave !== 'undefined') { Cave.active = false; Cave.bossStarted = false; }
};
