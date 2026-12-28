/* =====================================================================
 *  05 战斗：回合制、战车 / 徒步两套指令、赏金首专属 AI、粒子特效
 * ===================================================================== */
let Bt = null;
const SLOTS = { 1: [[96, 130]], 2: [[60, 108], [134, 134]], 3: [[46, 106], [112, 134], [170, 108]], 4: [[38, 106], [92, 134], [144, 104], [196, 132]] };
const PX = 272, PY = 112;

function fxAdd(life, draw) { Bt.fx.push({ t: 0, life, draw }); }
function boom(x, y, n) {
  const ps = [];
  for (let i = 0; i < n; i++) { const a = rnd() * 6.283, s = .4 + rnd() * 2.4; ps.push([Math.cos(a) * s, Math.sin(a) * s - .6, pick(['#fff', '#ffe060', '#ff9030', '#e03818', '#6a6a6a']), 1 + ri(0, 2)]); }
  const R0 = Math.min(24, 6 + n);
  fxAdd(28, t => {
    if (t < 7) { const r = Math.round(R0 * (.4 + t / 9)), c = t < 3 ? '#fff' : t < 5 ? '#ffe060' : '#ff9030'; R.rect(x - r, y - r / 2, r * 2, r, c); R.rect(x - r / 2, y - r, r, r * 2, c); R.rect(x - r * .8, y - r * .8, r * 1.6, r * 1.6, c); }
    for (const p of ps) { const s = Math.max(1, p[3] + 1 - (t >> 3)); R.rect(x + p[0] * t, y + p[1] * t + t * t * .04, s, s, p[2]); }
  });
}
function num(x, y, v, c) { fxAdd(48, t => R.text(String(v), x, y - Math.min(t, 12) * 1.3, c, { align: 'center', size: 13, bold: 1, stroke: '#000', sw: 3, alpha: t > 38 ? (48 - t) / 10 : 1 })); }
function shell(x0, y0, x1, y1, n, c, big) {
  fxAdd(n, t => {
    const k = t / n, x = x0 + (x1 - x0) * k, y = y0 + (y1 - y0) * k - Math.sin(k * 3.14) * (big ? 14 : 5), s = big ? 3 : 2;
    R.rect(x - s, y - s / 2, s * 2 + 1, s + 1, c); R.rect(x1 > x0 ? x - s - 5 : x + s + 1, y, 5, 1, '#fff');
  });
  return wait(n);
}
function muzzle(x, y) { fxAdd(6, t => { const r = 7 - t; R.rect(x - r * 2, y - r / 2, r * 2, r, '#fff'); R.rect(x - r, y - r, r, r * 2, '#ffe060'); }); }
function tracer(x0, y0, x1, y1) { fxAdd(18, t => { for (let j = 0; j < 3; j++) { const k = ((t * 2 + j * 5) % 18) / 18; R.rect(x0 + (x1 - x0) * k, y0 + (y1 - y0) * k, 4, 1, '#ffe060'); } }); }
function rocket(x0, y0, x1, y1, n) {
  const at = k => [x0 + (x1 - x0) * k, y0 + (y1 - y0) * k - Math.sin(k * 3.14) * 42];
  fxAdd(n, t => {
    const k = t / n, [x, y] = at(k); R.rect(x - 2, y - 1, 5, 3, '#f0f0f0'); R.rect(x + 3, y, 3, 1, '#ff9030');
    for (let j = 1; j < 6; j++) { const [xx, yy] = at(Math.max(0, k - j * .05)); R.rect(xx, yy, 2, 2, j < 3 ? '#c8c8c8' : '#8a8a8a'); }
  });
}
function bmsg(t, n) { Bt.msg = t; return wait(n || 36); }

const BattleScene = {
  update() { },
  tick() {
    const b = Bt; if (!b) return;
    if (b.recoil > 0) b.recoil--; if (b.pfl > 0) b.pfl--;
    for (const e of b.en) { if (e.flash > 0) e.flash--; if (e.dead && e.alpha > 0) e.alpha -= 0.06; }
    b.fx = b.fx.filter(f => ++f.t < f.life);
  },
  draw() {
    const b = Bt; if (!b) return;
    R.spr(b.bg, 0, 0); R.rect(0, 156, 320, 84, '#000');
    for (const e of [...b.en].sort((a, c) => a.y - c.y)) {
      if (e.alpha <= 0) continue;
      if (e.st.hidden) { R.rect(e.x - 26, e.y - 5, 52, 3, '#f0d898'); R.rect(e.x - 18, e.y - 2, 36, 2, '#b98d48'); R.spr(SPR.fin[(FR >> 4) & 1], e.x - 16 + Math.round(Math.sin(FR / 20) * 14), e.y - 32, false, 2); continue; }
      const y = e.y - e.h + (e.d.fly ? Math.round(Math.sin(FR / 14 + e.x) * 3) - 12 : (((FR >> 4) + (e.x >> 4)) & 1)), x = e.x - e.w / 2 + e.ox + (e.flash > 0 ? ri(-1, 1) : 0);
      if (!e.dead) R.rect(e.x - e.w / 2 + 4, e.y - 2, e.w - 8, 3, 'rgba(0,0,0,.28)');
      R.spr((e.flash > 0 && (e.flash & 2)) ? e.imw : e.im, x, y, false, e.sc, e.alpha);
    }
    const sh = b.pfl > 0 && (b.pfl & 2);
    if (b.tank) { R.rect(248, 128, 48, 3, 'rgba(0,0,0,.28)'); R.spr(sh ? SPRW.ptank : SPR.ptank, 244 + b.recoil, 96 + ((FR >> 3) & 1 ? 0 : 0)); }
    else { R.rect(266, 129, 30, 3, 'rgba(0,0,0,.28)'); R.spr(sh ? SPRW.wolfS : SPR.wolf.s[0], 264 + (b.recoil >> 1), 98, false, 2); }
    for (const f of b.fx) f.draw(f.t);
    if (b.cursor) { const e = b.cursor; R.text('▼', e.x, e.y - e.h - 16 + ((FR >> 3) & 1) * 2, '#fff', { size: 11, align: 'center', stroke: '#000', sw: 3 }); }
    R.win(8, 158, 102, 80); R.win(112, 158, 200, 80);
    drawBattleStatus();
    if (b.msg) { R.win(8, 4, 304, 26); R.text(b.msg, 160, 10.5, '#fff', { align: 'center' }); }
  }
};
function bar2(x, y, w, v, m, c) { R.rect(x, y, w, 2, '#333'); R.rect(x, y, Math.round(w * clamp(v / m, 0, 1)), 2, c); }
function drawBattleStatus() {
  const h = G.hero, t = G.tank, x = 122, xr = 302, low = h.hp < h.mhp * .3;
  R.text('红狼', x, 165, '#ff6050'); R.text('Lv' + h.lv, x + 30, 167, '#aaa', { size: 9 });
  R.text(`HP ${h.hp}/${h.mhp}`, xr, 165, low ? '#ff5040' : '#fff', { align: 'right' }); bar2(x, 180, 180, h.hp, h.mhp, low ? '#ff5040' : '#60e070');
  if (Bt.tank) {
    R.text('红狼战车', x, 184, '#ffd040'); R.text(`SP ${t.sp}/${t.msp}`, xr, 184, t.sp <= 0 ? '#ff5040' : '#fff', { align: 'right' }); bar2(x, 199, 180, t.sp, t.msp, '#ffd040');
    R.text(GUN[t.gun].n, x, 203, t.brk ? '#ff5040' : '#d8d8d8'); R.text(t.brk ? '破损' : `${t.ammo}/${GUN[t.gun].m}`, xr, 203, t.brk ? '#ff5040' : '#d8d8d8', { align: 'right' });
    R.text(SE[t.se].n, x, 218, '#d8d8d8'); R.text(`${t.seAmmo}/${SE[t.se].m}`, xr, 218, '#d8d8d8', { align: 'right' });
  } else {
    R.text('武器', x, 188, '#aaa'); R.text(WPN[h.wpn].n, xr, 188, '#d8d8d8', { align: 'right' });
    R.text('防具', x, 206, '#aaa'); R.text(ARM[h.arm].n, xr, 206, '#d8d8d8', { align: 'right' });
    if (Bt.guard) R.text('防御中', x, 221, '#80c0ff', { size: 10 });
  }
}

function pickTarget() {
  const al = Bt.en.filter(e => !e.dead).sort((a, b) => a.x - b.x);
  if (al.length === 1) return Promise.resolve(al[0]);
  return new Promise(res => {
    let i = 0; Bt.cursor = al[0];
    const done = v => { closeW(w); Bt.cursor = null; res(v); };
    const w = {
      update() {
        if (In.rep('left') || In.rep('up')) { i = (i + al.length - 1) % al.length; Snd.sfx('cur'); }
        if (In.rep('right') || In.rep('down')) { i = (i + 1) % al.length; Snd.sfx('cur'); }
        Bt.cursor = al[i];
        if (In.hit.a) { Snd.sfx('ok'); done(al[i]); } else if (In.hit.b) { Snd.sfx('cancel'); done(null); }
      },
      draw() { R.win(8, 158, 102, 80); R.text('目标', 18, 167, '#ffd040'); wrapText(al[i].name, 82).forEach((l, k) => R.text(l, 18, 185 + k * 15)); }
    };
    ui.push(w);
  });
}
async function itemMenu(inB) {
  const ids = Object.keys(ITEMS).filter(id => (G.inv[id] || 0) > 0);
  if (!ids.length) { if (inB) { await bmsg('没有可用的道具。', 40); Bt.msg = ''; } else await say('没有道具。'); return null; }
  let cur = 0;
  const pn = panel(() => { R.win(8, 204, 304, 30); R.text(ITEMS[ids[cur]].d, 18, 212, '#d8d8d8'); });
  const i = await menu({ x: inB ? 100 : 96, y: inB ? 40 : 8, w: 170, items: ids.map(id => ({ t: ITEMS[id].n, r: '×' + G.inv[id] })), onSel: s => cur = s });
  pn.close(); return i < 0 ? null : ids[i];
}
function useItem(id) {
  const it = ITEMS[id], h = G.hero, t = G.tank, noTank = Bt ? !Bt.tank : G.map === 'cave';
  if (it.heal) { if (h.hp >= h.mhp) return { ok: 0, msg: '红狼的 HP 是满的。' }; h.hp = Math.min(h.mhp, h.hp + it.heal); Snd.sfx('heal'); G.inv[id]--; return { ok: 1, msg: `使用了${it.n}。HP 恢复了！` }; }
  if (it.sp) { if (noTank) return { ok: 0, msg: '战车不在身边。' }; if (t.sp >= t.msp) return { ok: 0, msg: '装甲片是满的。' }; t.sp = Math.min(t.msp, t.sp + it.sp); Snd.sfx('repair'); G.inv[id]--; return { ok: 1, msg: `使用了${it.n}。装甲片补充完毕！` }; }
  if (it.fix) { if (noTank) return { ok: 0, msg: '战车不在身边。' }; if (!t.brk) return { ok: 0, msg: '主炮没有破损。' }; t.brk = false; Snd.sfx('repair'); G.inv[id]--; return { ok: 1, msg: '用修理工具修好了主炮！' }; }
  return { ok: 0, msg: '现在用不上。' };
}

async function playerCommand(o) {
  const t = G.tank;
  for (; ;) {
    Bt.msg = '';
    const items = Bt.tank
      ? [{ t: '主炮', r: t.brk ? '破损' : String(t.ammo), dis: t.brk || t.ammo <= 0 }, { t: '副炮', r: '∞' }, { t: 'S-E', r: String(t.seAmmo), dis: t.seAmmo <= 0 }, { t: '道具' }, { t: '逃跑' }]
      : [{ t: '攻击' }, { t: '防御' }, { t: '道具' }, { t: '逃跑' }];
    const i = await menu({ x: 8, y: 158, w: 102, h: 80, lh: 13, items, cancel: false, sel: Bt.last || 0 });
    Bt.last = i;
    const k = Bt.tank ? ['gun', 'mg', 'se', 'item', 'run'][i] : ['atk', 'def', 'item', 'run'][i];
    if (k === 'gun' || k === 'atk') { const e = await pickTarget(); if (!e) continue; return { k, e }; }
    if (k === 'item') { const id = await itemMenu(true); if (!id) continue; return { k, id }; }
    if (k === 'run' && o.noRun) { Snd.sfx('no'); await bmsg('这家伙不会放你走的！', 40); continue; }
    return { k };
  }
}
function hit(e, atk, o) {
  const x = e.x, y = e.y - e.h / 2;
  if (e.st.hidden || (!o.sure && e.d.eva && rnd() < e.d.eva)) { num(x, e.y - e.h - 6, 'MISS', '#b0b0b0'); Snd.sfx('miss'); return; }
  let d = Math.max(1, Math.round(atk * (.85 + rnd() * .3) - (e.d.def + (e.st.def || 0)) / 2)); const cr = rnd() < .08; if (cr) d = Math.round(d * 1.6);
  e.hp -= d; e.flash = 12; boom(x, y, o.big ? 16 : 8); num(x, e.y - e.h - 6, (cr ? '会心 ' : '') + d, cr ? '#ff7050' : '#fff');
  Snd.sfx(o.big ? 'boom' : 'hit'); if (o.big) FX.shake = 5;
}
async function reap() {
  for (const e of Bt.en) if (!e.dead && e.hp <= 0) {
    e.hp = 0; const big = e.w > 60;
    if (big) { for (let i = 0; i < 5; i++) { boom(e.x + ri(-e.w / 3, e.w / 3), e.y - e.h / 2 + ri(-e.h / 3, e.h / 3), 16); Snd.sfx('boom'); FX.shake = 8; e.flash = 8; await wait(9); } FX.flash = 5; }
    e.dead = true; Snd.sfx(big ? 'boom' : 'die'); boom(e.x, e.y - e.h / 2, big ? 40 : 18);
    await bmsg(`打倒了${e.name}！`, big ? 70 : 26);
  }
}
async function playerAct(a, o) {
  const t = G.tank, h = G.hero, alive = () => Bt.en.filter(e => !e.dead);
  if (a.k === 'gun') {
    const g = GUN[t.gun]; t.ammo--; await bmsg(`红狼战车的${g.n}开火！`, 14);
    Bt.recoil = 8; Snd.sfx('shot'); muzzle(242, 107); await shell(240, 107, a.e.x, a.e.y - a.e.h / 2, 9, '#fff0a0');
    hit(a.e, g.a, { big: 1 }); await wait(26); await reap();
  } else if (a.k === 'mg') {
    const g = MG[t.mg]; await bmsg(`${g.n}向敌群扫射！`, 10);
    Snd.sfx('mg'); Bt.recoil = 3; for (const e of alive()) tracer(262, 99, e.x, e.y - e.h / 2);
    await wait(16); for (const e of alive()) hit(e, g.a, {}); await wait(26); await reap();
  } else if (a.k === 'se') {
    const s = SE[t.se]; t.seAmmo--; await bmsg(`${s.n}，齐射！！`, 16);
    Snd.sfx('charge'); alive().forEach((e, i) => { rocket(266, 100, e.x, e.y - e.h / 2, 24); rocket(272, 98, e.x + 8, e.y - e.h / 2 - 6, 28); });
    await wait(26); FX.shake = 12; FX.flash = 3; for (const e of alive()) hit(e, s.a, { big: 1, sure: 1 }); await wait(32); await reap();
  } else if (a.k === 'atk') {
    const w = WPN[h.wpn]; await bmsg(`红狼用${w.n}射击！`, 12);
    Bt.recoil = 5; Snd.sfx('gun'); muzzle(264, 110); await shell(262, 110, a.e.x, a.e.y - a.e.h / 2, 5, '#fff');
    hit(a.e, h.atk + w.a, {}); await wait(24); await reap();
  } else if (a.k === 'def') {
    Bt.guard = true; await bmsg('红狼压低身子，摆出防御的架势。', 30);
  } else if (a.k === 'item') {
    if (ITEMS[a.id].smoke) {
      G.inv[a.id]--; Snd.sfx('miss');
      if (o.noRun) await bmsg('烟幕一下子就被吹散了！', 44);
      else { await bmsg('烟幕弹炸开了！红狼趁机脱身。', 50); return 'run'; }
    } else { const r = useItem(a.id); if (!r.ok) Snd.sfx('no'); await bmsg(r.msg, 40); }
  } else if (a.k === 'run') {
    if (rnd() < 0.8) { Snd.sfx('miss'); await bmsg(Bt.tank ? '红狼战车全速脱离了战场！' : '红狼逃走了！', 45); return 'run'; }
    await bmsg('没能甩掉敌人！', 40);
  }
  return Bt.en.every(e => e.dead) ? 'win' : null;
}
async function hurtPlayer(e, mult, big) {
  const t = G.tank, h = G.hero, raw = e.d.atk * (e.st.atk || 1) * mult * (.85 + rnd() * .3);
  Bt.pfl = 10; FX.shake = big ? 14 : 6; Snd.sfx(big ? 'boom' : 'hurt'); boom(PX, PY, big ? 18 : 8);
  if (Bt.tank) {
    const d = Math.max(1, Math.round(raw - t.def / 2));
    if (t.sp > 0) {
      const a = Math.min(t.sp, d); t.sp -= a; num(PX, 84, a, '#ffd040'); await wait(24);
      if (t.sp <= 0) { Snd.sfx('alarm'); await bmsg('装甲片全部剥落了！', 46); }
    } else {
      const hd = Math.max(1, Math.round(d / 3)); h.hp = Math.max(0, h.hp - hd); num(PX, 84, hd, '#ff6050'); await wait(24);
      if (h.hp > 0 && !t.brk && rnd() < .3) { t.brk = true; Snd.sfx('alarm'); await bmsg('主炮被打坏了！', 46); }
    }
  } else {
    let d = Math.max(1, Math.round(raw - (h.def + ARM[h.arm].a) / 2)); if (Bt.guard) d = Math.ceil(d / 2);
    h.hp = Math.max(0, h.hp - d); num(PX, 84, d, '#ff6050'); await wait(24);
  }
}
async function enemyTurn(e) {
  e.turn++; let a = e.d.ai ? e.d.ai(e) : null; if (!a) a = { msg: pick(e.d.msg) };
  if (a.skip) { if (a.sfx) Snd.sfx(a.sfx); await bmsg(e.name + a.msg, 46); return; }
  if (a.heal) { e.hp = Math.min(e.d.hp, e.hp + a.heal); Snd.sfx('repair'); num(e.x, e.y - e.h - 6, '+' + a.heal, '#70ff90'); await bmsg(e.name + a.msg, 50); return; }
  await bmsg(e.name + a.msg, 16);
  for (let k = 0; k < (a.hits || 1); k++) {
    if (a.shot || e.d.shot) { Snd.sfx(a.big ? 'shot' : 'gun'); muzzle(e.x + e.w / 2 + 6, e.y - e.h * .62); await shell(e.x + e.w / 2 - 2, e.y - e.h * .62, PX, PY, a.big ? 11 : 7, a.big ? '#ff5030' : '#ffb060', a.big); }
    else { for (let i = 0; i < 5; i++) { e.ox += 7; await wait(1); } for (let i = 0; i < 5; i++) { e.ox -= 7; await wait(1); } }
    await hurtPlayer(e, a.mult || 1, a.big); if (G.hero.hp <= 0) return;
  }
}
async function gainExp(n) {
  const h = G.hero; h.exp += n;
  while (h.exp >= needExp(h.lv)) {
    h.exp -= needExp(h.lv); h.lv++; h.mhp += 14; h.hp = h.mhp; h.atk += 3; h.def += 2;
    Snd.sfx('lvup'); await say(`红狼升到了 Lv ${h.lv}！\nHP、攻击、防御都提升了。`);
  }
}

async function battle(ids, o) {
  o = o || {};
  const m = Field.m, prev = scene, cnt = {}, seen = {}; ids.forEach(i => cnt[i] = (cnt[i] || 0) + 1);
  const en = ids.map((id, i) => {
    const d = EN[id], im = SPR[d.spr], sc = d.sc || 1, [x, y] = SLOTS[ids.length][i]; seen[id] = (seen[id] || 0) + 1;
    return { d, id, name: d.n + (cnt[id] > 1 ? 'ABCD'[seen[id] - 1] : ''), hp: d.hp, x, y, w: im.width * sc, h: im.height * sc, im, imw: SPRW[d.spr], sc, flash: 0, ox: 0, alpha: 1, dead: false, turn: 0, st: {} };
  });
  Snd.bgm(''); Snd.sfx('enc'); FX.flash = 5;
  let wt = 0;
  const wp = panel(() => { for (let i = 0; i < 15; i++) { const w = clamp((wt - i * .8) * 30, 0, 320); R.rect(i & 1 ? 0 : 320 - w, i * 16, w, 16, '#000'); } });
  for (; wt < 26; wt++) await wait(1);
  Bt = { en, tank: !!m.tank, bg: BG[m.bgk || 'day'], msg: '', fx: [], recoil: 0, pfl: 0, guard: false, cursor: null, last: 0 };
  scene = BattleScene; FX.fade = 1; wp.close(); Snd.bgm(o.boss ? 'boss' : 'battle'); await fadeIn(10);
  await bmsg(en.length > 1 ? '怪物们出现了！' : `${en[0].name}出现了！`, o.boss ? 70 : 40);
  let res = null;
  while (!res) {
    const act = await playerCommand(o);
    Bt.guard = false;
    res = await playerAct(act, o);
    if (res) break;
    for (const e of en) { if (e.dead) continue; await enemyTurn(e); if (G.hero.hp <= 0) { res = 'lose'; break; } }
  }
  Bt.msg = '';
  if (res === 'win') {
    const exp = ids.reduce((s, i) => s + EN[i].exp, 0), gold = ids.reduce((s, i) => s + EN[i].g, 0);
    Snd.bgm('win'); await wait(30);
    if (exp || gold) { G.gold += gold; await say(`战斗胜利！\n获得了 ${exp} 点经验值和 ${gold} G。`); await gainExp(exp); }
    else await say('战斗胜利！');
    await fadeOut(10);
  } else if (res === 'lose') {
    Snd.bgm(''); Snd.sfx('die'); await bmsg('红狼倒下了……', 110); await fadeOut(40);
  } else await fadeOut(10);
  if (res === 'win' && o.onWin) o.onWin();
  scene = prev; Bt = null;
  if (res !== 'lose') { Snd.bgm(m.bgm); await fadeIn(10); }
  return res;
}
async function randomBattle(zone) { if (await battle(pick(GROUPS[zone])) === 'lose') await revive(); }
