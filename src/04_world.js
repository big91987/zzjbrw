/* =====================================================================
 *  04 数据 / 世界生成 / 地图 / 探索场景
 * ===================================================================== */
const ITEMS = {
  cap: { n: '回复胶囊', d: '恢复红狼 80 HP。', p: 20, heal: 80 },
  cap2: { n: '强效回复剂', d: '恢复红狼 250 HP。', p: 90, heal: 250 },
  pack: { n: '装甲包', d: '为战车补充 250 片装甲片。', p: 150, sp: 250 },
  kit: { n: '修理工具', d: '修好破损的主炮。', p: 120, fix: 1 },
  smoke: { n: '烟幕弹', d: '战斗中使用，必定能脱身。', p: 60, smoke: 1 }
};
const WPN = { revolver: { n: '左轮手枪', a: 12, p: 0 }, shotgun: { n: '霰弹枪', a: 28, p: 450 }, rifle: { n: '突击步枪', a: 48, p: 1600 } };
const ARM = { jacket: { n: '皮夹克', a: 8, p: 0 }, vest: { n: '防弹背心', a: 20, p: 380 }, combat: { n: '战斗装甲', a: 38, p: 1500 } };
const GUN = { g88: { n: '88mm炮', a: 95, m: 16, p: 0 }, g105: { n: '105mm加农炮', a: 150, m: 20, p: 1200 }, g125: { n: '125mm滑膛炮', a: 225, m: 24, p: 3800 } };
const MG = { m77: { n: '7.7mm机枪', a: 30, p: 0 }, vulcan: { n: '火神机炮', a: 50, p: 900 }, twin: { n: '双联机炮', a: 78, p: 2600 } };
const SE = { rocket: { n: '红狼火箭', a: 170, m: 4 } };
const UP = { plate: { n: '装甲改造', p: 2000 } };
const DB = { item: ITEMS, wpn: WPN, arm: ARM, gun: GUN, mg: MG, up: UP };

const EN = {
  ant: { n: '沙漠巨蚁', hp: 42, atk: 30, def: 8, exp: 10, g: 18, spr: 'ant', msg: ['挥动大颚扑了上来！'] },
  cactus: { n: '火炮仙人掌', hp: 60, atk: 38, def: 14, exp: 14, g: 26, spr: 'cactus', shot: 1, msg: ['射出了刺针炮弹！'] },
  drone: { n: '侦察无人机', hp: 34, atk: 32, def: 6, exp: 13, g: 30, spr: 'drone', shot: 1, fly: 1, eva: .2, msg: ['用机枪扫射！'] },
  biker: { n: '流氓飞车', hp: 95, atk: 54, def: 18, exp: 30, g: 62, spr: 'biker', msg: ['加速撞了过来！', '抡起铁链抽了过来！'] },
  spg: { n: '自走炮', hp: 150, atk: 76, def: 36, exp: 46, g: 95, spr: 'spg', shot: 1, msg: ['的主炮开火了！'] },
  acar: { n: '匪帮装甲车', hp: 170, atk: 86, def: 42, exp: 58, g: 130, spr: 'acar', shot: 1, msg: ['的机炮喷出了火舌！'] },
  rat: { n: '变异鼠', hp: 34, atk: 26, def: 4, exp: 9, g: 14, spr: 'rat', msg: ['扑上来撕咬！'] },
  slime: { n: '酸液软泥', hp: 52, atk: 32, def: 10, exp: 13, g: 22, spr: 'slime', msg: ['喷出了酸液！'] },
  crab: {
    n: '铁甲巨蟹', hp: 360, atk: 44, def: 20, exp: 160, g: 400, spr: 'crab', msg: ['挥下了巨钳！'],
    ai(e) { if (e.turn % 3 === 0) { e.st.def = 36; return { skip: 1, msg: '缩进了硬壳里！' }; } e.st.def = 0; return null; }
  },
  cannon: {
    n: '巨炮', hp: 820, atk: 100, def: 45, exp: 420, g: 0, spr: 'cannon', shot: 1, msg: ['的炮弹呼啸而来！'],
    ai(e) {
      if (e.st.charged) { e.st.charged = 0; return { mult: 2.0, shot: 1, big: 1, msg: '的巨型炮弹轰了过来！！' }; }
      if (e.turn % 3 === 0) { e.st.charged = 1; return { skip: 1, sfx: 'charge', msg: '正在装填巨型炮弹……' }; }
      return null;
    }
  },
  shark: {
    n: '沙鲨', hp: 1250, atk: 105, def: 35, exp: 950, g: 0, spr: 'shark', msg: ['甩动尾鳍抽了过来！'],
    ai(e) {
      if (e.st.hidden) { e.st.hidden = 0; return { mult: 1.7, big: 1, msg: '从沙中跃出，一口咬下！' }; }
      if (e.turn % 3 === 2) { e.st.hidden = 1; return { skip: 1, sfx: 'miss', msg: '潜入了沙中！' }; }
      return null;
    }
  },
  mane: {
    n: '黑鬃', hp: 2000, atk: 120, def: 55, exp: 0, g: 0, spr: 'mane', sc: 2, shot: 1,
    ai(e) {
      if (!e.st.rage && e.hp < e.d.hp / 2) { e.st.rage = 1; e.st.atk = 1.3; return { skip: 1, sfx: 'engine', msg: '的引擎发出咆哮——过载运转！' }; }
      if (!e.st.fix && e.hp < e.d.hp * .3) { e.st.fix = 1; return { heal: 300, msg: '启动了应急修复装置！' }; }
      if (e.turn % 2 === 0) return { mult: .6, hits: 2, shot: 1, msg: '的双联机炮横扫过来！' };
      return { mult: 1.15, shot: 1, big: 1, msg: '的 155mm 主炮开火了！' };
    }
  }
};
const GROUPS = {
  w1: [['ant'], ['ant', 'ant'], ['cactus'], ['ant', 'cactus'], ['drone'], ['drone', 'ant'], ['ant', 'ant', 'ant'], ['cactus', 'cactus']],
  w2: [['biker'], ['biker', 'biker'], ['spg'], ['drone', 'drone', 'biker'], ['spg', 'biker'], ['cactus', 'cactus', 'drone'], ['biker', 'ant', 'ant']],
  w3: [['acar'], ['acar', 'biker'], ['spg', 'spg'], ['acar', 'acar'], ['biker', 'biker', 'biker'], ['acar', 'spg']],
  cave: [['rat'], ['rat', 'rat'], ['slime'], ['rat', 'slime'], ['slime', 'slime'], ['rat', 'rat', 'rat']]
};
const BOUNTY = [
  { id: 'cannon', n: '巨炮', g: 3000, d: '盘踞在东边山口的无人炮台。每隔几轮就会装填一发巨型炮弹。' },
  { id: 'shark', n: '沙鲨', g: 6000, d: '游弋于东南大沙漠的改造生物。潜入沙中时任何炮弹都打不中它。' },
  { id: 'mane', n: '黑鬃', g: 12000, d: '恶党戈麦斯的左右手。驾驶一辆漆黑的重型战车，据守东北的据点。' }
];

/* ---------- 游戏状态 ---------- */
let G = null;
const SAVE_KEY = 'redwolf_gaiden_v1';
function newGame() {
  G = {
    map: 'world', x: 10, y: 33, dir: 'down', gold: 1000, flags: {}, chests: {}, steps: 0, enc: 14, ret: { x: 10, y: 33 },
    hero: { lv: 18, exp: 0, hp: 210, mhp: 210, atk: 30, def: 20, wpn: 'revolver', arm: 'jacket' },
    tank: { sp: 400, msp: 400, def: 30, gun: 'g88', ammo: 16, mg: 'm77', se: 'rocket', seAmmo: 4, brk: false },
    inv: { cap: 5, pack: 1, kit: 1 }
  };
}
function save() { try { localStorage.setItem(SAVE_KEY, JSON.stringify(G)); return true; } catch (e) { return false; } }
function loadSave() { try { const s = localStorage.getItem(SAVE_KEY); return s ? JSON.parse(s) : null; } catch (e) { return null; } }
const needExp = lv => 40 + (lv - 18) * 28;

/* ---------- 地图 ---------- */
const MAPS = {};
let MINI = null;
function mapFromAscii(id, rows, legend, o) {
  const h = rows.length, w = rows[0].length, t = new Uint8Array(w * h), marks = {};
  rows.forEach((r, y) => {
    if (r.length !== w) console.warn('地图行宽不一致', id, y, r.length, w);
    for (let x = 0; x < w; x++) {
      const ch = r[x] || r[0], L = legend[ch];
      if (L === undefined) { console.warn('未知图例', id, ch); continue; }
      if (typeof L === 'number') t[y * w + x] = L; else { t[y * w + x] = L.t; (marks[ch] = marks[ch] || []).push({ x, y }); }
    }
  });
  return MAPS[id] = Object.assign({ id, w, h, t, marks, ev: [] }, o);
}
function addEv(m, at, o) {
  const p = typeof at === 'string' ? m.marks[at][0] : at;
  const e = Object.assign({ x: p.x, y: p.y, hx: p.x, hy: p.y, mv: 0, mdx: 0, mdy: 0, dir: 'down' }, o);
  m.ev.push(e); return e;
}
function vnoise(x, y, s) {
  const xi = Math.floor(x), yi = Math.floor(y), fx = x - xi, fy = y - yi, h = (a, b) => hash2(a + s * 131, b - s * 57) / 4294967296;
  const sx = fx * fx * (3 - 2 * fx), sy = fy * fy * (3 - 2 * fy), a = h(xi, yi), b = h(xi + 1, yi), c = h(xi, yi + 1), d = h(xi + 1, yi + 1);
  return a + (b - a) * sx + (c - a) * sy + (a - b - c + d) * sx * sy;
}
const fbm = (x, y, s) => vnoise(x / 7, y / 7, s) * .6 + vnoise(x / 3.1, y / 3.1, s + 1) * .3 + vnoise(x / 1.5, y / 1.5, s + 2) * .1;

/* 大地图：噪声生成地形，再用“铺路”保证所有关键地点连通 */
function buildWorld() {
  const w = 64, h = 44, t = new Uint8Array(w * h), S = 3;
  const set = (x, y, v) => { if (x > 0 && y > 0 && x < w - 1 && y < h - 1) t[y * w + x] = v; };
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    let v = T.SAND; const n = fbm(x, y, S), m = fbm(x + 90, y + 40, S + 5), hh = hash2(x, y) % 100;
    if (x < 1 || y < 1 || x >= w - 1 || y >= h - 1 || n > 0.6) v = T.ROCK;
    else if (n < 0.37) v = T.WATER;
    else if (m > 0.56) v = hh < 9 ? T.TREE : T.GRASS;
    else if (m < 0.43) v = T.DUNE;
    else if (hh < 2) v = T.RUIN;
    if (x >= 29 && x <= 31) v = T.ROCK;                 // 把大陆一分为二的山脉
    t[y * w + x] = v;
  }
  const clear = (cx0, cy0, r, tile) => { for (let y = cy0 - r; y <= cy0 + r; y++) for (let x = cx0 - r; x <= cx0 + r; x++) if (tile !== undefined || SOLID[t[y * w + x]]) set(x, y, tile === undefined ? T.SAND : tile); };
  const road = (x0, y0, x1, y1, tile) => {
    let x = x0, y = y0, i = 0; set(x, y, tile);
    while (x !== x1 || y !== y1) {
      const dx = x1 - x, dy = y1 - y;
      if (dx && (!dy || hash2(x * 3 + i, y * 5 + i) % (Math.abs(dx) + Math.abs(dy)) < Math.abs(dx))) x += Math.sign(dx); else y += Math.sign(dy);
      set(x, y, tile); i++;
    }
  };
  for (const [x, y] of [[10, 32], [22, 38], [42, 24], [56, 8]]) clear(x, y, 1);
  clear(50, 34, 2, T.DUNE);
  road(10, 33, 22, 37, T.ROAD); road(10, 33, 28, 20, T.ROAD);
  for (let x = 28; x <= 32; x++) set(x, 20, T.ROAD);
  road(32, 20, 42, 25, T.ROAD); road(42, 25, 56, 9, T.ROAD); road(42, 25, 50, 32, T.DUNE);
  set(10, 32, T.TOWN); set(22, 38, T.CAVE); set(42, 24, T.TOWN); set(56, 8, T.FORT);
  const m = MAPS.world = {
    id: 'world', name: '荒野', w, h, t, marks: {}, ev: [], bgm: 'field', tank: true, bgk: 'day', out: T.ROCK,
    enc: { a: 11, b: 24, zone: (x, y) => x < 30 ? 'w1' : (x > 47 && y < 17) ? 'w3' : 'w2' }
  };
  MINI = mk(w, h, g => { for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) P.r(g, x, y, 1, 1, MINI_COL[t[y * w + x]]); });
  addEv(m, { x: 10, y: 32 }, { solid: true, bump: () => goMap('lado') });
  addEv(m, { x: 22, y: 38 }, { solid: true, bump: () => goMap('cave') });
  addEv(m, { x: 42, y: 24 }, { solid: true, bump: () => goMap('bobu') });
  addEv(m, { x: 56, y: 8 }, { solid: true, bump: fortGate });
  addEv(m, { x: 30, y: 20 }, { spr: 'cannonW', solid: true, show: () => !G.flags.cannon, bump: fightCannon });
  addEv(m, { x: 50, y: 34 }, { spr: 'fin', solid: true, show: () => !G.flags.shark, bump: fightShark });
}

function buildMaps() {
  buildWorld();
  const mark = t => ({ t });
  const TL = { f: T.FENCE, '.': T.DIRT, ',': T.PAVE, '^': T.ROOF, '#': T.WALL, t: T.DTREE, b: T.BARREL, x: mark(T.PAVE), S: mark(T.PAVE) };
  for (const c of 'PABCEK') TL[c] = mark(T.DIRT);
  for (const c of '123456') TL[c] = mark(T.DOOR);
  const door = (m, k, label, fn) => addEv(m, k, { solid: true, label, bump: fn });
  const exits = m => m.marks.x.forEach(p => addEv(m, p, { step: leaveToWorld }));
  const parked = m => addEv(m, 'P', { spr: 'tank', solid: true, talk: () => say('红狼战车。\n引擎盖还是热的。') });

  /* ===== 拉多镇 ===== */
  let m = mapFromAscii('lado', [
    'ffffffffffffffffffffffff',
    'f......................f',
    'f.^^^^...^^^^...^^^^^..f',
    'f.^^^^...^^^^...^^^^^..f',
    'f.#1##...#2##...##3##..f',
    'f......A...............f',
    'f,,,,,,,,,,,,,,,,,,,,,,f',
    'f....t..,......B....b..f',
    'f.^^^^..,.^^^^..^^^^^..f',
    'f.^^^^..,.^^^^..^^^^^..f',
    'f.#4##..,.#5##..##6##..f',
    'f.......,.....C.....K..f',
    'f..b....,..........E...f',
    'f.......,..t...........f',
    'f.....P.,..............f',
    'f.......S..............f',
    'fffffff.,.ffffffffffffff',
    'fffffffxxxffffffffffffff'
  ], TL, { name: '拉多镇', bgm: 'town', out: T.SAND });
  exits(m); parked(m);
  door(m, '1', '旅馆', () => inn('旅馆老板', 30));
  door(m, '2', '道具', () => shop('道具店', '要出远门吗？备足了再走。', [['item', 'cap'], ['item', 'cap2'], ['item', 'pack'], ['item', 'kit'], ['item', 'smoke']]));
  door(m, '3', '猎人办事处', office);
  door(m, '4', '武器', () => shop('武器店', '荒野上，能信的只有枪。', [['wpn', 'shotgun'], ['arm', 'vest']]));
  door(m, '5', '战车装备', () => shop('战车装备店', '好漂亮的红色战车……要换点硬家伙吗？', [['gun', 'g105'], ['mg', 'vulcan']]));
  door(m, '6', '修理', ladoGarage);
  addEv(m, 'A', {
    spr: 'woman', solid: true, wander: 1, talk: async () => {
      await say('半个月前，一伙开着改装车的恶棍从镇外经过。\n车上绑着一个系着红色发带的姑娘……', '镇上的女人');
      await say('他们往东边的山口去了。可怜的孩子。', '镇上的女人');
      if (!G.flags.heard) { G.flags.heard = 1; await say('…………妮娜。', '红狼'); }
    }
  });
  addEv(m, 'B', { spr: 'old', solid: true, talk: () => say(['大破坏那天，天空烧了七天七夜。', '听说那是一台叫「诺亚」的电脑干的好事……\n你信吗，年轻人？'], '老人') });
  addEv(m, 'C', {
    spr: 'drunk', solid: true, wander: 1,
    talk: () => say(G.flags.cannon ? '巨炮被干掉了！？嗝……我一定是喝多了。' : ['东边的山口？别想了！\n那儿趴着一门「巨炮」，过路的战车全被轰成了废铁。', '赏金 3000G 呢……嗝。\n它每开几炮就要装填一发大的，挨上一发可就完了。'], '醉汉')
  });
  addEv(m, 'E', { spr: 'dog', solid: true, wander: 1, talk: async () => { Snd.sfx('blip'); await say('汪！汪汪！'); } });
  addEv(m, 'K', {
    spr: 'kid', solid: true, show: () => G.flags.crab,
    talk: () => say(['红狼大叔！我决定了，总有一天我也要成为怪物猎人！', '老爸说要和我断绝父子关系……\n哼，管他呢！'], '少年')
  });

  /* ===== 波布镇 ===== */
  m = mapFromAscii('bobu', [
    'ffffffffffffffffffffffff',
    'f......................f',
    'f..^^^^^....^^^^..^^^^.f',
    'f..^^^^^....^^^^..^^^^.f',
    'f..##1##....#2##..#3##.f',
    'f.........A............f',
    'f,,,,,,,,,,,,,,,,,,,,,,f',
    'f...b......,.....B.....f',
    'f.^^^^.....,..^^^^^....f',
    'f.^^^^.....,..^^^^^....f',
    'f.#4##.....,..##5##....f',
    'f......C...,...........f',
    'f..........,......t....f',
    'f...t......,...E.......f',
    'f........P.,...........f',
    'f..........S...........f',
    'ffffffffff.,.fffffffffff',
    'ffffffffffxxxfffffffffff'
  ], TL, { name: '波布镇', bgm: 'town', out: T.SAND });
  exits(m); parked(m);
  door(m, '1', '旅馆', () => inn('旅馆老板娘', 60));
  door(m, '2', '杂货', () => shop('杂货店', '从胶囊到步枪，应有尽有。', [['item', 'cap'], ['item', 'cap2'], ['item', 'pack'], ['item', 'kit'], ['item', 'smoke'], ['wpn', 'rifle'], ['arm', 'combat']]));
  door(m, '3', '酒吧', bar);
  door(m, '4', '战车装备', () => shop('战车装备店', '这一带的匪帮可不好惹。舍得花钱才能活命。', [['gun', 'g125'], ['mg', 'twin'], ['up', 'plate']]));
  door(m, '5', '修理', bobuGarage);
  addEv(m, 'A', { spr: 'hunter', solid: true, talk: () => say(['沙鲨那畜生会潜进沙子里。\n那时候开炮纯属浪费弹药。', '等它浮上来咬你的那一下——再狠狠地还回去。'], '老猎人') });
  addEv(m, 'B', { spr: 'girl', solid: true, wander: 1, talk: () => say('大叔的战车好红呀！\n像夕阳一样！', '小女孩') });
  addEv(m, 'C', { spr: 'man', solid: true, wander: 1, talk: () => say(['东北方向那座据点，是戈麦斯一伙的老巢。', '铁门厚得吓人，普通炮弹连个坑都打不出来。'], '镇民') });
  addEv(m, 'E', { spr: 'woman', solid: true, talk: () => say('战车的装甲片掉光了以后，炮弹可就直接招呼到人身上了。\n记得多带几个装甲包。', '镇上的女人') });

  /* ===== 拉多南洞（徒步） ===== */
  const CL = { '#': T.CWALL, '.': T.FLOOR, x: mark(T.EXIT), S: mark(T.FLOOR), c: mark(T.FLOOR), B: mark(T.FLOOR), k: mark(T.FLOOR), e: mark(T.FLOOR) };
  m = mapFromAscii('cave', [
    '########################',
    '#....#########.........#',
    '#.##.#########.#c#####.#',
    '#.##...........#######.#',
    '#.####.###############.#',
    '#.####.####......#####.#',
    '#c####.####..B.k.#####.#',
    '######.####......#####.#',
    '######.#######e#######.#',
    '#......#######.#######.#',
    '#.############.........#',
    '#.############.#########',
    '#.....########.#########',
    '#####.########.....c####',
    '#####.##################',
    '#####..........#########',
    '##############.#########',
    '############.....#######',
    '############..S..#######',
    '##############x#########'
  ], CL, { name: '拉多南洞', bgm: 'dungeon', out: T.CWALL, bgk: 'cave', enc: { a: 9, b: 18, zone: () => 'cave' } });
  exits(m);
  [['item', 'cap', 3], ['gold', 600], ['item', 'pack', 2]].forEach((c, i) => chest(m, m.marks.c[i], 'cave' + i, c));
  addEv(m, 'B', { spr: 'crabW', solid: true, show: () => !G.flags.crab });
  addEv(m, 'k', { spr: 'kid', solid: true, dir: 'left', show: () => !G.flags.kidHome });
  addEv(m, 'e', { show: () => !G.flags.crab, step: caveBoss });

  /* ===== 戈麦斯匪帮据点（战车可入） ===== */
  const FL = { '#': T.MWALL, '.': T.METAL, o: T.CRATE, x: mark(T.MEXIT), S: mark(T.METAL), c: mark(T.METAL), B: mark(T.METAL), N: mark(T.METAL), e: mark(T.METAL) };
  m = mapFromAscii('fort', [
    '########################',
    '#######....N....########',
    '#######.........########',
    '#######....B....########',
    '#######....e....########',
    '###########.############',
    '#c.....o.......o......c#',
    '#......................#',
    '#..####..######..####..#',
    '#..####..######..####..#',
    '#......................#',
    '#.oo......oo......oo...#',
    '#......................#',
    '####.####......####.####',
    '#......................#',
    '#.o........S.........o.#',
    '###########.############',
    '###########x############'
  ], FL, { name: '匪帮据点', bgm: 'dungeon', out: T.MWALL, bgk: 'fort', tank: true, enc: { a: 10, b: 18, zone: () => 'w3' } });
  exits(m);
  chest(m, m.marks.c[0], 'fort0', ['item', 'cap2', 3]); chest(m, m.marks.c[1], 'fort1', ['gold', 2000]);
  addEv(m, 'B', { spr: 'maneW', solid: true, show: () => !G.flags.mane });
  addEv(m, 'e', { show: () => !G.flags.mane, step: fortBoss });
  addEv(m, 'N', { spr: 'cell', solid: true, talk: cellScene });
}
function chest(m, p, id, c) {
  addEv(m, p, {
    solid: true, chest: id, talk: async () => {
      if (G.chests[id]) return say('箱子是空的。');
      G.chests[id] = 1; Snd.sfx('chest');
      if (c[0] === 'gold') { G.gold += c[1]; await say(`打开了箱子。\n得到了 ${c[1]} G！`); }
      else { G.inv[c[1]] = (G.inv[c[1]] || 0) + c[2]; await say(`打开了箱子。\n得到了 ${ITEMS[c[1]].n} ×${c[2]}！`); }
    }
  });
}
async function goMap(id) {
  Snd.sfx('door'); G.ret = { x: G.x, y: G.y };
  await fadeOut(10); const s = MAPS[id].marks.S[0]; Field.enter(id, s.x, s.y, 'up'); await fadeIn(10);
}
async function leaveToWorld() { Snd.sfx('door'); await fadeOut(10); Field.enter('world', G.ret.x, G.ret.y, 'down'); await fadeIn(10); }

/* ---------- 探索场景 ---------- */
const DIRS = { up: [0, -1], down: [0, 1], left: [-1, 0], right: [1, 0] };
const OPP = { up: 'down', down: 'up', left: 'right', right: 'left' };
function drawSet(set, dir, fr, x, y) {
  if (set.d) { const k = dir === 'up' ? 'u' : dir === 'down' ? 'd' : 's'; R.spr(set[k][fr & 1], x, y, dir === 'right'); }
  else if (Array.isArray(set)) R.spr(set[(FR >> 4) % set.length], x, y);
  else R.spr(set, x, y);
}
const Field = {
  m: null, mv: 0, mdx: 0, mdy: 0, banner: 0,
  enter(id, x, y, dir) {
    const m = MAPS[id]; this.m = m; G.map = id; G.x = x; G.y = y; if (dir) G.dir = dir;
    this.mv = 0; this.banner = 140; if (m.enc) G.enc = ri(m.enc.a, m.enc.b);
    for (const e of m.ev) { e.x = e.hx; e.y = e.hy; e.mv = 0; }
    Snd.bgm(m.bgm);
  },
  vis(e) { return !e.show || !!e.show(); },
  evAt(x, y) { for (const e of this.m.ev) if (e.x === x && e.y === y && this.vis(e)) return e; return null; },
  solid(x, y) {
    const m = this.m; if (x < 0 || y < 0 || x >= m.w || y >= m.h) return true;
    if (SOLID[m.t[y * m.w + x]]) return true;
    const e = this.evAt(x, y); return !!(e && e.solid);
  },
  update() {
    if (this.mv > 0) return;
    if (In.hit.b) { run(mainMenu); return; }
    if (In.hit.a) {
      const [dx, dy] = DIRS[G.dir], e = this.evAt(G.x + dx, G.y + dy);
      if (e && (e.talk || e.bump)) { if (e.spr && SPR[e.spr].d && e.spr !== 'tank') e.dir = OPP[G.dir]; run(() => (e.talk || e.bump)(e)); }
      return;
    }
    for (const d of ['up', 'down', 'left', 'right']) if (In.down[d]) {
      G.dir = d; const [dx, dy] = DIRS[d], tx = G.x + dx, ty = G.y + dy, e = this.evAt(tx, ty);
      if (e && e.bump) { if (In.hit[d] || !this.justBumped) { this.justBumped = true; run(() => e.bump(e)); } return; }
      this.justBumped = false;
      if (!this.solid(tx, ty)) { G.x = tx; G.y = ty; this.mv = 8; this.mdx = dx; this.mdy = dy; }
      return;
    }
    this.justBumped = false;
  },
  arrive() {
    G.steps++; const m = this.m, e = this.evAt(G.x, G.y);
    if (e && e.step) { run(() => e.step(e)); return; }
    if (m.enc) {
      G.enc -= m.t[G.y * m.w + G.x] === T.ROAD ? 0.4 : 1;
      if (G.enc <= 0) { G.enc = ri(m.enc.a, m.enc.b); const z = m.enc.zone(G.x, G.y); if (z) run(() => randomBattle(z)); }
    }
  },
  tick() {
    if (this.mv > 0 && --this.mv === 0) this.arrive();
    if (this.banner > 0) this.banner--;
    const m = this.m; if (!m) return;
    for (const e of m.ev) {
      if (e.mv > 0) { e.mv--; continue; }
      if (!e.wander || busy || ui.length || rnd() > 0.012 || !this.vis(e)) continue;
      const d = pick(['up', 'down', 'left', 'right']), [dx, dy] = DIRS[d], tx = e.x + dx, ty = e.y + dy;
      if (Math.abs(tx - e.hx) > 2 || Math.abs(ty - e.hy) > 2 || m.t[ty * m.w + tx] !== T.DIRT || this.evAt(tx, ty) || (tx === G.x && ty === G.y)) continue;
      e.dir = d; e.x = tx; e.y = ty; e.mv = 16; e.mdx = dx; e.mdy = dy;
    }
  },
  draw() {
    const m = this.m, px = G.x * 16 - this.mdx * this.mv * 2, py = G.y * 16 - this.mdy * this.mv * 2;
    let cx0 = clamp(px - 152, 0, m.w * 16 - 320), cy0 = clamp(py - 112, 0, m.h * 16 - 240);
    const x0 = Math.floor(cx0 / 16), y0 = Math.floor(cy0 / 16);
    for (let ty = y0; ty <= y0 + 15; ty++) for (let tx = x0; tx <= x0 + 20; tx++) {
      const id = (tx < 0 || ty < 0 || tx >= m.w || ty >= m.h) ? m.out : m.t[ty * m.w + tx];
      let im = TILE[id]; if (Array.isArray(im)) im = im[(FR >> 5) % im.length];
      R.spr(im, tx * 16 - cx0, ty * 16 - cy0);
    }
    const list = [];
    for (const e of m.ev) {
      if (!this.vis(e)) continue;
      const key = e.chest ? (G.chests[e.chest] ? 'chestO' : 'chest') : e.spr; if (!key) continue;
      list.push({ y: e.y * 16 - e.mdy * e.mv, x: e.x * 16 - e.mdx * e.mv, set: SPR[key], dir: e.dir, fr: e.mv > 0 ? (e.mv >> 3) : 0 });
    }
    list.push({ y: py, x: px, set: m.tank ? SPR.tank : SPR.wolf, dir: G.dir, fr: this.mv > 0 ? (this.mv >> 2) & 1 : 0, me: 1 });
    list.sort((a, b) => a.y - b.y || (a.me ? 1 : -1));
    for (const o of list) drawSet(o.set, o.dir, o.fr, o.x - cx0, o.y - cy0 - (o.set === SPR.tank || o.set === SPR.maneW || !o.set.d ? 0 : 3));
    for (const e of m.ev) if (e.label) {
      const w = R.tw(e.label, 8) + 6, x = e.x * 16 + 8 - cx0, y = e.y * 16 - 13 - cy0;
      R.rect(x - w / 2 - 1, y - 1, w + 2, 12, '#1a1008'); R.rect(x - w / 2, y, w, 10, '#5a3a20'); R.text(e.label, x, y + 0.5, '#ffe8a0', { size: 8, align: 'center' });
    }
    if (this.banner > 0 && !ui.length) {
      const w = R.tw(m.name) + 28, a = Math.min(1, this.banner / 20);
      if (a >= 1 || (FR & 1)) { R.win(160 - w / 2, 8, w, 24); R.text(m.name, 160, 13.5, '#fff', { align: 'center' }); }
    }
  }
};
