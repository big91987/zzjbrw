/* =====================================================================
 *  10 游戏数据与状态：道具 / 装备（多武器 · 稀有度 · 强化等级） / 敌人 / 掉落 / 存档
 * ===================================================================== */
const ITEMS = {
  cap: { n: '回复胶囊', d: '恢复红狼 80 HP。', p: 20, heal: 80 },
  cap2: { n: '强效回复剂', d: '恢复红狼 250 HP。', p: 90, heal: 250 },
  pack: { n: '装甲包', d: '为战车补充 250 片装甲片。', p: 150, sp: 250 },
  kit: { n: '修理工具', d: '修好破损的主炮。', p: 120, fix: 1 },
  smoke: { n: '烟幕弹', d: '脱离战斗用。', p: 60, smoke: 1 },
  alloy: { n: '强化合金', d: '改造武器用的稀有金属。在「装备」界面强化武器时消耗。怪物掉落，杂货店有售。', p: 280, mat: 1 },
};

/* ---------- 稀有度 / 强化 ---------- */
const RAR = [
  { n: '普通', c: '#cfcfcf' },
  { n: '精良', c: '#5fb8ff' },
  { n: '稀有', c: '#d08cff' },
  { n: '传说', c: '#ffb030' },
];
const WLV_MAX = 5;
const wlvMul = lv => 1 + 0.16 * ((lv || 1) - 1);

/* ---------- 红狼的武器（徒步） ---------- */
const WPN = {
  revolver: { n: '左轮手枪', a: 12, cd: .34, p: 0, r: 0, d: '红狼的老伙计。六发转轮，永不卡壳。' },
  smg: { n: '蜂鸟冲锋枪', a: 11, cd: .085, p: 700, r: 0, d: '射速极快的小口径冲锋枪。对付成群的小怪很顺手。' },
  shotgun: { n: '霰弹枪', a: 17, cd: .5, p: 450, r: 1, cnt: 6, spread: .07, pm: 1, d: '一次喷出六颗弹丸，近距离威力惊人。' },
  rifle: { n: '突击步枪', a: 48, cd: .16, p: 1600, r: 1, d: '荒野佣兵的标准配置，射速与威力兼顾。' },
  magnum: { n: '马格南', a: 86, cd: .5, p: 2400, r: 2, sfx: 'shot', d: '大口径转轮手枪。单发威力堪比步枪，专破重甲。' },
  flamer: { n: '火焰喷射器', a: 10, cd: .05, p: 2600, r: 2, cnt: 2, spread: .16, spd: 42, life: .3, pm: 1, col: [1, .55, .15], bsize: .11, sfx: 'mg', d: '近距离喷射烈焰，射程很短但持续伤害极高。' },
  sniper: { n: '反器材步枪', a: 185, cd: .95, p: 3000, r: 2, pierce: 3, spd: 160, life: .8, col: [.7, 1, .9], bsize: .08, sfx: 'shot', d: '一枪贯穿一整列敌人。对厚甲目标效果拔群。' },
  gatling: { n: '加特林机炮', a: 30, cd: .055, p: 5200, r: 3, d: '六管旋转机炮改成了手持式。弹幕就是最好的防御。' },
  plasma: { n: '等离子步枪', a: 110, cd: .26, p: 5600, r: 3, pierce: 2, col: [.7, .5, 1], bsize: .09, life: .6, d: '大破坏时代的遗物。蓝色的等离子弹能贯穿两名敌人。' },
  rail_p: { n: '便携电磁炮', a: 320, cd: 1.1, p: 6800, r: 3, pierce: 99, spd: 220, life: .9, col: [.45, .8, 1], bsize: .12, sfx: 'charge2', d: '一线贯穿的电磁加速弹。蓄力稍慢，但没人能挡住它。' },
};
/* ---------- 防具 ---------- */
const ARM = {
  jacket: { n: '皮夹克', a: 8, p: 0, r: 0, d: '挡挡风沙而已。' },
  vest: { n: '防弹背心', a: 20, p: 380, r: 1, d: '凯夫拉内衬，能挡住流弹。' },
  combat: { n: '战斗装甲', a: 38, p: 1500, r: 1, d: '猎人公会配发的制式护甲。' },
  kevlar: { n: '复合装甲服', a: 58, p: 2800, r: 2, d: '陶瓷插板 + 防弹纤维，步兵中的重装。' },
  exo: { n: '动力外骨骼', a: 85, p: 5600, r: 3, d: '旧时代的单兵机甲骨架，刀枪不入。' },
};
/* ---------- 战车 · 主炮（重装机兵体系：单发伤害最高 · 弹仓有限 · 带溅射，打硬目标的主力，DPS 高于同期副炮） ---------- */
const GUN = {
  g88: { n: '88mm炮', role: '主炮', a: 180, m: 16, cd: 1.35, p: 0, r: 0, splash: 3.2, big: .8, col: [1, .82, .45], d: '红狼战车的原装主炮。单发重炮，弹药有限——留给硬骨头。' },
  g100: { n: '100mm线膛炮', a: 240, m: 18, cd: 1.15, p: 1000, r: 1, splash: 3.4, big: .85, col: [1, .82, .45], d: '装填更快的线膛炮，单发威力比原装炮高出一截。' },
  g105: { n: '105mm加农炮', a: 320, m: 18, cd: 1.45, p: 1200, r: 1, splash: 3.8, big: .9, col: [1, .82, .45], d: '拉多镇能买到的最均衡的主炮：单发高、溅射广。' },
  g125: { n: '125mm滑膛炮', a: 460, m: 20, cd: 1.6, p: 3800, r: 2, splash: 4.2, big: 1.0, col: [1, .84, .5], d: '滑膛结构，穿甲弹初速极高，对重甲目标有奇效。' },
  mortar: { n: '多管火箭炮·暴风', a: 210, m: 20, cd: 2.0, p: 3600, r: 2, kind: 'salvo', cnt: 4, spread: .11, spd: 72, splash: 3.0, big: .6, bsize: .22, col: [1, .6, .3], d: '一次齐射四发火箭弹，单发较低但覆盖一整片区域。' },
  howitzer: { n: '150mm重型榴弹炮', a: 760, m: 14, cd: 2.1, p: 0, r: 2, splash: 5.5, big: 1.15, col: [1, .76, .4], d: '从巨炮残骸上拆下来的主炮。一发就能掀翻一个炮位。' },
  g203: { n: '203mm攻城炮', a: 1400, m: 10, cd: 2.6, p: 7800, r: 3, splash: 7.5, big: 1.55, col: [1, .72, .38], d: '舰炮级的怪物。全游戏最高的单发伤害，轰下去连地面都在抖。' },
  rail_t: { n: '电磁轨道炮', a: 1000, m: 16, cd: 1.6, p: 0, r: 3, kind: 'rail', col: [.42, .8, 1.0], d: '黑鬃的遗物。超高速弹丸贯穿弹道上的一切目标。' },
};
/* ---------- 战车 · 副炮（重装机兵体系：无限弹药 · 单发只有主炮的十分之一左右，清杂兵 / 补刀 / 主炮装填时压制的日常武器） ---------- */
const MG = {
  m77: { n: '7.7mm机枪', role: '副炮', a: 12, cd: .27, p: 0, r: 0, col: [1, .85, .4], d: '原装副炮，弹药无限。单发只有主炮的零头，胜在不用装填、不花弹药。' },
  vulcan: { n: '火神机炮', a: 18, cd: .20, p: 900, r: 1, col: [1, .85, .4], d: '多管旋转机炮，射速更快，压制火力。' },
  twin: { n: '双联机炮', a: 26, cd: .17, p: 2600, r: 2, col: [1, .86, .45], d: '双管齐下，弹幕翻倍。单发仍远不及主炮。' },
  heavy: { n: '重机枪·火舌', a: 36, cd: .16, p: 4400, r: 2, col: [1, .7, .35], pierce: 1, d: '大口径穿甲弹，可以打穿第一个敌人继续飞行。' },
  plasma_m: { n: '等离子机炮', a: 50, cd: .16, p: 7200, r: 3, col: [.55, .8, 1.0], pierce: 1, d: '把等离子步枪装上了炮塔。蓝色光束撕碎一切。' },
  sharktooth: { n: '鲨齿机炮', a: 46, cd: .14, p: 0, r: 3, col: [.6, 1, .85], pierce: 2, d: '从沙鲨的颚骨里熔铸而成。弹丸能连续贯穿三个目标。' },
};
/* ---------- 战车 · S-E（重装机兵体系：弹药极少却极贵 · 追踪齐射 · 单轮爆发全游戏最高，打 BOSS 的王牌） ---------- */
const SE = {
  rocket: { n: '红狼火箭', role: 'S-E', a: 170, cnt: 3, m: 4, cd: 2.2, p: 0, r: 0, spd: 34, splash: 3.6, big: 1.0, homing: 5.5, d: '三连装追踪火箭，自动扑向最近的敌人。弹药珍贵，用在刀刃上。' },
  hornet: { n: '黄蜂导弹巢', a: 130, cnt: 6, m: 6, cd: 2.3, p: 0, r: 2, spd: 38, splash: 2.8, big: .8, homing: 7.5, d: '从铁甲巨蟹身上缴获的六联导弹巢。导弹又快又密。' },
  swarm: { n: '蜂群导弹', a: 170, cnt: 5, m: 5, cd: 2.0, p: 3800, r: 2, spd: 36, splash: 3.2, big: .9, homing: 6.0, d: '五发齐射的蜂群导弹，覆盖整片战场。' },
  torpedo: { n: '重型鱼雷', a: 700, cnt: 1, m: 3, cd: 2.6, p: 4600, r: 2, spd: 28, splash: 6.0, big: 1.5, homing: 3.2, col: [1, .45, .25], d: '单发超重型弹头，爆炸范围巨大，转向稍慢。只有三发。' },
  nuke: { n: '战术核弹头', a: 1800, cnt: 1, m: 2, cd: 4.0, p: 9500, r: 3, spd: 24, splash: 11, big: 2.4, homing: 2.4, col: [1, .75, .3], d: '大破坏时代的小型核弹。整个屏幕都会亮一下。只有两发。' },
};
const UP = { plate: { n: '装甲改造', p: 2000 } };
const DB = { item: ITEMS, wpn: WPN, arm: ARM, gun: GUN, mg: MG, se: SE, up: UP };
const SLOTS = [['wpn', '主角武器'], ['arm', '防具'], ['gun', '主炮'], ['mg', '副炮'], ['se', 'S-E']];

/* 武器库 / 等级辅助 */
function lvOf(kind, id) { const o = G.owned && G.owned[kind] && G.owned[kind][id]; return (o && o.lv) || 1; }
function haveWeapon(kind, id) { return !!(G.owned && G.owned[kind] && G.owned[kind][id]); }
function wBase(kind, d) { if (kind === 'gun') return d.kind === 'salvo' ? d.a * (d.cnt || 1) : d.a; if (kind === 'wpn' || kind === 'se') return d.a * (d.cnt || 1); return d.a; }
function atkOf(kind, id) { return Math.round(wBase(kind, DB[kind][id]) * wlvMul(lvOf(kind, id))); }
function upCost(kind, id, lv) { const d = DB[kind][id]; return { gold: Math.round(Math.max(d.p || 0, 900) * (0.36 + 0.17 * lv)), alloy: lv }; }
function totalWeapons() { let n = 0; for (const k of ['wpn', 'arm', 'gun', 'mg', 'se']) n += Object.keys(DB[k]).length; return n; }
function ownedCount() { let n = 0; for (const k of ['wpn', 'arm', 'gun', 'mg', 'se']) if (G.owned && G.owned[k]) n += Object.keys(G.owned[k]).length; return n; }
function ensureOwned() {
  if (!G.owned) G.owned = { wpn: {}, arm: {}, gun: {}, mg: {}, se: {} };
  for (const k of ['wpn', 'arm', 'gun', 'mg', 'se']) if (!G.owned[k]) G.owned[k] = {};
  if (G.hero) { if (WPN[G.hero.wpn]) G.owned.wpn[G.hero.wpn] = G.owned.wpn[G.hero.wpn] || { lv: 1 }; if (ARM[G.hero.arm]) G.owned.arm[G.hero.arm] = G.owned.arm[G.hero.arm] || { lv: 1 }; }
  if (G.tank) { if (GUN[G.tank.gun]) G.owned.gun[G.tank.gun] = G.owned.gun[G.tank.gun] || { lv: 1 }; if (MG[G.tank.mg]) G.owned.mg[G.tank.mg] = G.owned.mg[G.tank.mg] || { lv: 1 }; if (SE[G.tank.se]) G.owned.se[G.tank.se] = G.owned.se[G.tank.se] || { lv: 1 }; }
  if (!G.inv) G.inv = {}; G.inv.alloy = G.inv.alloy || 0;
}

/* 敌人（实时战斗数值：hp / 伤害 / 移动速度 / 半径 / 体型缩放 / 掉落表 drops:[类型, id, 概率]） */
const EN = {
  ant: { n: '沙漠巨蚁', hp: 42, atk: 14, def: 8, exp: 10, g: 18, spd: 7.5, r: 1.1, scale: 1.15, ai: 'melee', drops: [['wpn', 'smg', 0.10]] },
  cactus: { n: '火炮仙人掌', hp: 60, atk: 16, def: 14, exp: 14, g: 26, spd: 3.2, r: 1.1, scale: 1.1, ai: 'turret', shotCd: 2.6, drops: [['wpn', 'shotgun', 0.10], ['arm', 'vest', 0.06]] },
  drone: { n: '侦察无人机', hp: 34, atk: 14, def: 6, exp: 13, g: 30, spd: 9.5, r: 0.9, scale: 1.2, ai: 'flyer', shotCd: 2.0, fly: 5.5, drops: [['mg', 'vulcan', 0.10], ['wpn', 'smg', 0.06]] },
  biker: { n: '流氓飞车', hp: 95, atk: 22, def: 18, exp: 30, g: 62, spd: 12.5, r: 1.1, scale: 1.15, ai: 'ram', drops: [['wpn', 'magnum', 0.14], ['wpn', 'flamer', 0.07]] },
  spg: { n: '自走炮', hp: 240, atk: 30, def: 36, exp: 46, g: 95, spd: 5.0, r: 1.9, scale: 1.3, ai: 'turret', shotCd: 3.2, drops: [['gun', 'g105', 0.12], ['gun', 'mortar', 0.07], ['se', 'swarm', 0.07]] },
  acar: { n: '匪帮装甲车', hp: 320, atk: 34, def: 42, exp: 58, g: 130, spd: 8.5, r: 1.9, scale: 1.3, ai: 'turret', shotCd: 2.4, drops: [['gun', 'g125', 0.12], ['arm', 'combat', 0.10], ['mg', 'heavy', 0.08], ['mg', 'twin', 0.06]] },
  rat: { n: '变异鼠', hp: 34, atk: 12, def: 4, exp: 9, g: 14, spd: 9, r: 0.75, scale: 1.1, ai: 'melee', drops: [['arm', 'vest', 0.08], ['wpn', 'rifle', 0.06]] },
  slime: { n: '酸液软泥', hp: 52, atk: 15, def: 10, exp: 13, g: 22, spd: 4.2, r: 1.0, scale: 1.1, ai: 'lob', shotCd: 2.6, drops: [['se', 'torpedo', 0.08], ['wpn', 'sniper', 0.07], ['arm', 'kevlar', 0.05]] },
  /* ---- 赏金首（必掉专属武器） ---- */
  crab: { n: '铁甲巨蟹', hp: 360, atk: 24, def: 20, exp: 160, g: 400, spd: 4.6, r: 3.2, scale: 3.0, boss: true, ai: 'crab', drops: [['se', 'hornet', 1]] },
  cannon: { n: '巨炮', hp: 1700, atk: 15, def: 45, exp: 420, g: 0, spd: 0, r: 5.6, scale: 1, boss: true, ai: 'cannon', static: true, height: 13, drops: [['gun', 'howitzer', 1]] },
  shark: { n: '沙鲨', hp: 3000, atk: 40, def: 35, exp: 950, g: 0, spd: 13, r: 3.4, scale: 3.4, boss: true, ai: 'shark', drops: [['mg', 'sharktooth', 1]] },
  mane: { n: '黑鬃', hp: 4600, atk: 44, def: 55, exp: 0, g: 0, spd: 12.5, r: 2.4, scale: 2.0, boss: true, ai: 'mane', drops: [['gun', 'rail_t', 1]] },
};
const GROUPS = {
  w1: [['ant'], ['ant', 'ant'], ['cactus'], ['ant', 'cactus'], ['drone'], ['drone', 'ant'], ['ant', 'ant', 'ant'], ['cactus', 'cactus']],
  w2: [['biker'], ['biker', 'biker'], ['spg'], ['drone', 'drone', 'biker'], ['spg', 'biker'], ['cactus', 'cactus', 'drone'], ['biker', 'ant', 'ant']],
  w3: [['acar'], ['acar', 'biker'], ['spg', 'spg'], ['acar', 'acar'], ['biker', 'biker', 'biker'], ['acar', 'spg']],
  cave: [['rat'], ['rat', 'rat'], ['slime'], ['rat', 'slime'], ['slime', 'slime'], ['rat', 'rat', 'rat']],
};
const BOUNTY = [
  { id: 'cannon', n: '巨炮', g: 3000, d: '盘踞在东边山口的无人炮台。每隔一阵就会装填一发巨型炮弹。' },
  { id: 'shark', n: '沙鲨', g: 6000, d: '游弋于东南大沙漠的改造生物。潜入沙中时打不中它。' },
  { id: 'mane', n: '黑鬃', g: 12000, d: '恶党戈麦斯的左右手。驾驶一辆漆黑的重型战车，据守东北的据点。' },
];
const SHOP_LADO = {
  item: { name: '道具店', greet: '要出远门吗？备足了再走。', list: [['item', 'cap'], ['item', 'cap2'], ['item', 'pack'], ['item', 'kit'], ['item', 'smoke']] },
  weapon: { name: '武器店', greet: '荒野上，能信的只有枪。', list: [['wpn', 'shotgun'], ['wpn', 'smg'], ['arm', 'vest']] },
  tank: { name: '战车装备店', greet: '好漂亮的红色战车……要换点硬家伙吗？', list: [['gun', 'g100'], ['gun', 'g105'], ['mg', 'vulcan']] },
};
const SHOP_BOBU = {
  item: { name: '杂货店', greet: '从胶囊到步枪，应有尽有。', list: [['item', 'cap'], ['item', 'cap2'], ['item', 'pack'], ['item', 'kit'], ['item', 'smoke'], ['item', 'alloy'], ['wpn', 'rifle'], ['arm', 'combat']] },
  weapon: { name: '武器店', greet: '看你的眼神就知道，是冲着硬货来的。', list: [['wpn', 'magnum'], ['wpn', 'flamer'], ['wpn', 'sniper'], ['wpn', 'gatling'], ['wpn', 'plasma'], ['wpn', 'rail_p'], ['arm', 'kevlar'], ['arm', 'exo']] },
  tank: { name: '战车装备店', greet: '这一带的匪帮可不好惹。舍得花钱才能活命。', list: [['gun', 'g125'], ['gun', 'mortar'], ['gun', 'g203'], ['mg', 'twin'], ['mg', 'heavy'], ['mg', 'plasma_m'], ['se', 'swarm'], ['se', 'torpedo'], ['se', 'nuke'], ['up', 'plate']] },
};

/* ---------- 存档 / 状态 ---------- */
const SAVE_KEY = 'redwolf_gaiden_3d_v1';
const G = {};           // 全局游戏状态（newGame 填充）
function newGame() {
  Object.assign(G, {
    gold: 1000, flags: {}, chests: {}, steps: 0, kills: 0, boost: 100, boostMax: 100, boostEmpty: false, boostT: 0,
    hero: { lv: 18, exp: 0, hp: 210, mhp: 210, atk: 30, def: 20, wpn: 'revolver', arm: 'jacket' },
    tank: { sp: 400, msp: 400, def: 30, gun: 'g88', ammo: 16, mg: 'm77', se: 'rocket', seAmmo: 4, brk: false },
    owned: { wpn: { revolver: { lv: 1 } }, arm: { jacket: { lv: 1 } }, gun: { g88: { lv: 1 } }, mg: { m77: { lv: 1 } }, se: { rocket: { lv: 1 } } },
    inv: { cap: 5, pack: 1, kit: 1, alloy: 2 },
    pos: { x: 100, z: 352, yaw: Math.PI }, time: 16.6, playTime: 0,
  });
  Fx.reset();
}
function save() { try { localStorage.setItem(SAVE_KEY, JSON.stringify(G)); return true; } catch (e) { return false; } }
function loadSave() { try { const s = localStorage.getItem(SAVE_KEY); if (!s) return null; const o = JSON.parse(s); if (!o || !o.hero || !o.tank) return null; return o; } catch (e) { return null; } }
const needExp = lv => 40 + (lv - 18) * 28;

/* 派生：战车的当前实际战力（考虑主炮是否破损、弹药、装甲片、武器等级） */
const heroAtk = () => G.hero.atk + atkOf('wpn', G.hero.wpn);
const heroDef = () => G.hero.def + atkOf('arm', G.hero.arm);

/* ---------- 小地图预渲染 ---------- */
const MiniMap = {
  cv: null, size: 4,
  build() {
    const nx = World.nx, nz = World.nz, sc = 2;
    this.cv = mkCanvas(nx * sc, nz * sc, (g) => {
      const im = g.createImageData(nx * sc, nz * sc), d = im.data, col = [0, 0, 0];
      for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) {
        const x = i * World.cell, z = j * World.cell;
        World.groundColorAt(x, z, World.h[j * nx + i], 0.1, World.road[j * nx + i], col);
        // 色调映射成较亮的俯视图
        let r = Math.pow(Math.min(1, col[0] * 1.5), 1 / 2.2), gg = Math.pow(Math.min(1, col[1] * 1.5), 1 / 2.2), b = Math.pow(Math.min(1, col[2] * 1.5), 1 / 2.2);
        const hh = World.h[j * nx + i];
        if (hh < Water.y) { r = .25; gg = .5; b = .72; }
        const k = 200 + (hh - 3) * 4; if (hh > 8) { r *= .8; gg *= .8; b *= .8; }
        for (let a = 0; a < sc; a++) for (let b2 = 0; b2 < sc; b2++) { const o = ((j * sc + a) * nx * sc + i * sc + b2) * 4; d[o] = clamp(r * 235, 0, 255); d[o + 1] = clamp(gg * 235, 0, 255); d[o + 2] = clamp(b * 235, 0, 255); d[o + 3] = 255; }
      }
      g.putImageData(im, 0, 0);
    });
  },
  draw(g, x, y, w, h) {
    if (!this.cv) this.build();
    g.save(); g.imageSmoothingEnabled = true;
    g.drawImage(this.cv, x, y, w, h);
    // 道路高亮
    const sx = w / World.W, sz = h / World.H;
    g.strokeStyle = 'rgba(255,236,190,.55)'; g.lineWidth = 2.2; g.lineJoin = 'round'; g.lineCap = 'round';
    for (const r of ROADS) { g.beginPath(); r.forEach(([rx, rz], i) => i ? g.lineTo(x + rx * sx, y + rz * sz) : g.moveTo(x + rx * sx, y + rz * sz)); g.stroke(); }
    // 地点
    const poi = [['lado', '拉多镇'], ['cave', '南洞'], ['bobu', '波布镇'], ['fort', '据点'], ['pass', '山口'], ['shark', '大沙漠']];
    for (const [k, name] of poi) {
      const p = POI[k], px = x + p.x * sx, py = y + p.z * sz; if (px < x - 4 || px > x + w + 4 || py < y - 4 || py > y + h + 4) continue;
      g.fillStyle = k === 'fort' ? '#d03028' : '#fff4d0'; g.beginPath(); g.arc(px, py, 4, 0, TAU); g.fill();
      g.strokeStyle = 'rgba(0,0,0,.8)'; g.lineWidth = 1.5; g.stroke();
      if (typeof Game !== 'undefined' && Game.mode && G && G.flags && G.flags.seen && !G.flags.seen[k] && k !== 'lado') continue;
      UI.font(g, 15, true); g.textAlign = 'center'; g.textBaseline = 'top'; g.fillStyle = 'rgba(0,0,0,.8)'; g.fillText(name, px + 1.5, py + 8); g.fillStyle = '#fff0d0'; g.fillText(name, px, py + 6.5);
    }
    // 玩家位置：地图北朝上（画布 +x = 世界 +x，画布 +y = 世界 +z）；世界朝向 yaw 的前进向量是 (sin yaw, cos yaw)，
    // 箭头默认指向上方（画布 -y），顺时针旋转 θ 后指向 (sin θ, -cos θ)，故 θ = π - yaw
    const arrow = (wx, wz, yaw, col, sc) => {
      const px = x + wx * sx, py = y + wz * sz; sc = sc || 1;
      g.save(); g.translate(px, py); g.rotate(Math.PI - yaw); g.scale(sc, sc);
      g.fillStyle = col; g.strokeStyle = '#fff'; g.lineWidth = 2; g.beginPath(); g.moveTo(0, -9); g.lineTo(6, 7); g.lineTo(0, 3); g.lineTo(-6, 7); g.closePath(); g.fill(); g.stroke(); g.restore();
    };
    const onFoot = (typeof Game !== 'undefined' && Game.mode === 'foot' && typeof Foot !== 'undefined' && Foot.active && Foot.pos);
    if (Tank && Tank.pos) arrow(Tank.pos[0], Tank.pos[2], Tank.yaw, onFoot ? '#b03028' : '#ff4030', onFoot ? 0.78 : 1);
    if (onFoot) arrow(Foot.pos[0], Foot.pos[2], Foot.yaw === undefined ? Foot.camYaw : Foot.yaw, '#ffd040', 0.85);
    g.restore();
  }
};

/* ---------- 效果/演出状态（时间缩放、淡入淡出、屏幕闪白、镜头震动） ---------- */
const Fx = {
  timeScale: 1, targetScale: 1, fade: 0, fadeT: 0, fadeDur: 0, flash: 0, flashCol: [1, 1, 1], letter: 0, desat: 0, slowT: 0, hitStop: 0,
  reset() { this.timeScale = 1; this.targetScale = 1; this.fade = 0; this.flash = 0; this.letter = 0; this.slowT = 0; this.hitStop = 0; },
  white(a) { this.flash = Math.max(this.flash, a); },
  update(dt) {
    if (this.slowT > 0) { this.slowT -= dt; if (this.slowT <= 0) this.targetScale = 1; }
    this.timeScale = damp(this.timeScale, this.targetScale, 6, dt);
    if (this.fadeDur > 0) { this.fadeT += dt; this.fade = clamp(this.fadeT / this.fadeDur, 0, 1); if (this.fadeT >= this.fadeDur) this.fadeDur = 0; }
    if (this.flash > 0) this.flash = Math.max(0, this.flash - dt * 3.2);
    GLR.flash = this.flash * 0.8; GLR.fade = this.fade; GLR.letterbox = this.letter; GLR.desat = this.desat;
  },
  slow(scale, sec) { this.timeScale = scale; this.targetScale = scale; this.slowT = sec; },
};
/* 淡出淡入（异步） */
function fadeTo(v, dur) { return new Promise(res => { Fx.fadeT = 0; Fx.fadeDur = dur || 0.5; const from = Fx.fade, to = v; const tick = () => { Fx.fade = lerp(from, to, clamp(Fx.fadeT / Fx.fadeDur, 0, 1)); }; const w = { update(dt) { Fx.fadeT += dt; tick(); if (Fx.fadeT >= Fx.fadeDur) { Fx.fade = to; Fx.fadeDur = 0; UI.remove(w); res(); } } }; UI.push(w); }); }
