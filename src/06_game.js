/* =====================================================================
 *  06 设施 / 菜单 / 剧情脚本 / 标题与结局 / 启动
 * ===================================================================== */
function goldWin() { R.win(212, 8, 100, 40); R.text('所持金', 222, 15, '#9a9a9a', { size: 10 }); R.text(G.gold + ' G', 302, 28, '#ffd040', { align: 'right' }); }

/* ---------- 商店 ---------- */
async function shop(name, greet, list) {
  Snd.sfx('door'); await say(greet, name);
  const h = G.hero, t = G.tank; let sel = 0, cur = 0;
  const curOf = kind => kind === 'wpn' ? WPN[h.wpn] : kind === 'arm' ? ARM[h.arm] : kind === 'gun' ? GUN[t.gun] : kind === 'mg' ? MG[t.mg] : null;
  const owned = (kind, id) => kind === 'up' ? !!G.flags['up_' + id] : kind !== 'item' && curOf(kind) === DB[kind][id];
  const info = k => {
    const [kind, id] = list[k], d = DB[kind][id];
    if (kind === 'item') return `${d.d}（持有 ${G.inv[id] || 0}）`;
    if (kind === 'wpn') return `红狼的武器　攻击 ${WPN[h.wpn].a} → ${d.a}`;
    if (kind === 'arm') return `红狼的防具　防御 ${ARM[h.arm].a} → ${d.a}`;
    if (kind === 'gun') return `主炮　攻击 ${GUN[t.gun].a} → ${d.a}　弹舱 ${d.m} 发`;
    if (kind === 'mg') return `副炮　攻击 ${MG[t.mg].a} → ${d.a}　弹药无限`;
    return `加装装甲板。装甲片上限 ${t.msp} → ${t.msp + 200}`;
  };
  const pn = panel(() => { goldWin(); R.win(8, 204, 304, 30); R.text(info(cur), 18, 212, '#d8d8d8'); });
  for (; ;) {
    const items = list.map(([kind, id]) => { const d = DB[kind][id], o = owned(kind, id); return { t: d.n, r: o ? (kind === 'up' ? '已改造' : '装备中') : d.p + 'G', dis: o }; });
    const i = await menu({ x: 8, y: 8, w: 196, title: name, items, sel, onSel: s => cur = s });
    if (i < 0) break; sel = i;
    const [kind, id] = list[i], d = DB[kind][id], old = curOf(kind);
    if (old && old.a >= d.a) { Snd.sfx('no'); await say('你现在用的家伙比这个还强呢。', name); continue; }
    if (G.gold < d.p) { Snd.sfx('no'); await say('钱不够啊，客人。', name); continue; }
    if (kind === 'item') {
      if ((G.inv[id] || 0) >= 99) { Snd.sfx('no'); continue; }
      G.gold -= d.p; G.inv[id] = (G.inv[id] || 0) + 1; Snd.sfx('coin'); continue;
    }
    if (await ask(`${d.n}，${d.p}G。要买吗？`, ['买下', '算了'], name) !== 0) continue;
    G.gold -= d.p; Snd.sfx('coin');
    if (kind === 'up') { G.flags['up_' + id] = 1; t.msp += 200; t.sp = t.msp; Snd.sfx('repair'); await say(`装甲改造完成！\n装甲片上限提升到了 ${t.msp}。`, name); continue; }
    const back = old.p >> 1; G.gold += back;
    if (kind === 'wpn') h.wpn = id; else if (kind === 'arm') h.arm = id; else if (kind === 'mg') t.mg = id; else { t.gun = id; t.ammo = d.m; t.brk = false; }
    await say(`换上了${d.n}！` + (back ? `\n旧的${old.n}折价 ${back}G 回收了。` : ''), name);
  }
  pn.close();
}
async function inn(name, price) {
  Snd.sfx('door');
  if (await ask(`住一晚 ${price}G。要休息吗？`, ['住下', '算了'], name) !== 0) return;
  if (G.gold < price) { Snd.sfx('no'); return say('……没钱的话，可没有床给你睡。', name); }
  G.gold -= price; Snd.bgm(''); await fadeOut(20);
  G.hero.hp = G.hero.mhp; Snd.sfx('heal'); await wait(70);
  const ok = save(); Snd.bgm(Field.m.bgm); await fadeIn(20);
  await say('早上好。昨晚睡得还行吧？\n（体力完全恢复了。' + (ok ? '冒险已记录。）' : '）'), name);
}
async function garage(name) {
  const t = G.tank, cost = Math.ceil((t.msp - t.sp) * .15) + (GUN[t.gun].m - t.ammo) * 4 + (SE[t.se].m - t.seAmmo) * 30 + (t.brk ? 80 : 0);
  if (!cost) return say('你的战车状态好得很，没什么可修的。', name);
  if (await ask(`补装甲、补弹药、修主炮，一共 ${cost}G。\n要整备吗？`, ['拜托了', '算了'], name) !== 0) return;
  const pay = Math.min(G.gold, cost); G.gold -= pay;
  t.sp = t.msp; t.ammo = GUN[t.gun].m; t.seAmmo = SE[t.se].m; t.brk = false; Snd.sfx('repair'); await wait(40);
  await say(pay < cost ? '钱不够？……算了，猎人没了战车就是个死。\n这次算我的！' : '整备完毕！跟新的一样。', name);
}
async function ladoGarage() {
  Snd.sfx('door'); const n = '修理店老板', t = G.tank;
  if (!G.flags.crab) {
    if (!G.flags.dadAsk) { G.flags.dadAsk = 1; await say(['我那个不成器的儿子，嚷嚷着要当什么怪物猎人，\n一大早就跑到南边的山洞去了。', '你要是顺路，替我把他拎回来。\n……我可不是担心他！'], n); }
  } else if (!G.flags.dadReward) {
    G.flags.dadReward = 1;
    await say(['……那臭小子回来了，一身的泥。\n听说是你从螃蟹钳子底下把他捞出来的。', '我不会说谢谢。\n不过你这辆战车的装甲——我给你加厚一层。不收钱。'], n);
    await fadeOut(12); Snd.sfx('repair'); await wait(50); t.msp += 200; t.sp = t.msp; await fadeIn(12);
    await say(`红狼战车的装甲片上限提升到了 ${t.msp}！`);
  }
  await garage(n);
}
async function bobuGarage() {
  Snd.sfx('door'); const n = '技师';
  if (!G.flags.ap && !G.flags.techA) { G.flags.techA = 1; await say(['想进东北的那座据点？\n那扇铁门，得用「铁头弹」才打得穿。', '一个月前，有辆运弹车在东南的大沙漠里，\n被沙鲨连车带货一口吞了。……你懂我的意思吧？'], n); }
  else if (G.flags.ap && !G.flags.gate && !G.flags.techB) { G.flags.techB = 1; await say('这、这是铁头弹！？从鲨鱼肚子里掏出来的？\n……把它推进主炮，那扇铁门就是一张纸。', n); }
  await garage(n);
}
async function payBounty(name) {
  for (const b of BOUNTY) if (G.flags[b.id] && !G.flags['paid_' + b.id]) {
    G.flags['paid_' + b.id] = 1; G.gold += b.g; Snd.sfx('lvup');
    await say(`讨伐「${b.n}」的赏金，${b.g}G！\n拿好了，猎人。`, name);
  }
}
async function office() {
  Snd.sfx('door'); const n = '办事处职员';
  await payBounty(n);
  while (await ask('这里是猎人办事处。\n赏金首的情报都贴在墙上。', ['看通缉令', '离开'], n) === 0) await wanted();
}
async function bar() {
  Snd.sfx('door'); const n = '酒吧老板', f = G.flags;
  await payBounty(n);
  for (; ;) {
    const i = await ask('想喝点什么？\n……赏金的事也可以找我，我替办事处代办。', ['打听消息', '来一杯 20G', '离开'], n);
    if (i === 0) {
      if (f.mane) await say('黑鬃也倒了……红狼，你到底是什么人？', n);
      else if (f.ap) await say(['你把沙鲨宰了！？\n……那么，该去敲黑鬃的门了。东北方向，沿着路一直走。', '把战车整备好再去。\n那家伙挨够了打会让引擎过载，炮火比之前更凶。'], n);
      else await say(['系红发带的女人？……半个月前，\n戈麦斯的手下押着她从镇上经过，往东北的据点去了。', '据点的头儿叫「黑鬃」，开一辆漆黑的重战车。\n那扇铁门，没有铁头弹是敲不开的。', '铁头弹嘛……沙鲨的肚子里大概有。\n那畜生在东南的大沙漠里游荡，赏金 6000G。'], n);
    } else if (i === 1) {
      if (G.gold < 20) { Snd.sfx('no'); await say('先把上次的账结了再说。', n); continue; }
      G.gold -= 20; G.hero.hp = Math.min(G.hero.mhp, G.hero.hp + 40); Snd.sfx('heal');
      await say('一杯劣质威士忌下肚，喉咙像着了火。\n（HP 恢复了一点。）');
    } else break;
  }
}

/* ---------- 通缉令 ---------- */
function wanted() {
  return new Promise(res => {
    let i = 0; const n = BOUNTY.length;
    const w = {
      update() {
        if (In.rep('left') || In.rep('up')) { i = (i + n - 1) % n; Snd.sfx('cur'); }
        if (In.rep('right') || In.rep('down')) { i = (i + 1) % n; Snd.sfx('cur'); }
        if (In.hit.a || In.hit.b) { Snd.sfx('cancel'); closeW(w); res(); }
      },
      draw() {
        const b = BOUNTY[i], d = EN[b.id], im = SPR[d.spr], sc = im.width * (d.sc || 1) > 116 ? 1 : (d.sc || 1);
        R.rect(0, 0, 320, 240, 'rgba(0,0,0,.62)');
        R.rect(72, 9, 176, 222, '#5a3c20'); R.rect(75, 12, 170, 216, '#ead9a6'); R.rect(79, 16, 162, 1, '#b89a60'); R.rect(79, 223, 162, 1, '#b89a60');
        R.text('WANTED', 160, 17, '#7a1810', { size: 24, bold: 1, align: 'center' });
        R.rect(96, 48, 128, 76, '#3a2a1a'); R.rect(98, 50, 124, 72, '#cdb87e');
        R.spr(im, 160 - im.width * sc / 2, 88 - im.height * sc / 2, false, sc);
        R.text(b.n, 160, 127, '#2a1a10', { size: 16, bold: 1, align: 'center' });
        R.text(`赏金 ${b.g} G` + (!G.flags[b.id] ? '' : G.flags['paid_' + b.id] ? '（已领取）' : '（待领取）'), 160, 148, '#7a1810', { size: 13, bold: 1, align: 'center' });
        wrapText(b.d, 150, 10).forEach((l, k) => R.text(l, 85, 168 + k * 13, '#3a2a1a', { size: 10 }));
        if (G.flags[b.id]) {
          R.rect(132, 100, 56, 20, 'rgba(234,217,166,.85)'); R.rect(132, 100, 56, 2, '#c81810'); R.rect(132, 118, 56, 2, '#c81810'); R.rect(132, 100, 2, 20, '#c81810'); R.rect(186, 100, 2, 20, '#c81810');
          R.text('讨伐完成', 160, 104, '#c81810', { size: 11, bold: 1, align: 'center' });
        }
        R.text(`◀  ${i + 1} / ${n}  ▶`, 160, 211, '#8a6a3a', { size: 8, align: 'center' });
      }
    };
    ui.push(w);
  });
}

/* ---------- 主菜单 ---------- */
function statusScreen() {
  const h = G.hero, t = G.tank;
  const row = (x, x2, y, k, v, c) => { R.text(k, x, y, '#9a9a9a'); R.text(String(v), x2, y, c || '#fff', { align: 'right' }); };
  const pn = panel(() => {
    R.win(8, 8, 304, 224);
    R.rect(20, 22, 52, 52, '#2a2228'); R.spr(SPR.wolf.d[(FR >> 5) & 1], 22, 24, false, 3);
    R.text('红狼', 84, 20, '#ff6050', { size: 14, bold: 1 }); R.text('怪物猎人　Lv ' + h.lv, 122, 23, '#d8d8d8', { size: 10 });
    row(84, 190, 42, 'HP', `${h.hp}/${h.mhp}`, h.hp < h.mhp * .3 ? '#ff5040' : '#fff'); row(204, 298, 42, '攻击', h.atk + WPN[h.wpn].a);
    row(84, 190, 60, '武器', WPN[h.wpn].n); row(204, 298, 60, '防御', h.def + ARM[h.arm].a);
    row(84, 190, 78, '防具', ARM[h.arm].n); row(204, 298, 78, '下一级', needExp(h.lv) - h.exp);
    R.rect(18, 102, 284, 1, '#555');
    R.spr(SPR.ptank, 18, 126);
    R.text('红狼战车', 84, 110, '#ffd040', { size: 14, bold: 1 });
    row(84, 190, 132, 'SP', `${t.sp}/${t.msp}`, t.sp <= 0 ? '#ff5040' : '#fff'); row(204, 298, 132, '防御', t.def);
    row(84, 190, 150, '主炮', GUN[t.gun].n, t.brk ? '#ff5040' : '#fff'); row(204, 298, 150, '攻' + GUN[t.gun].a, t.brk ? '破损' : `${t.ammo}/${GUN[t.gun].m}`, t.brk ? '#ff5040' : '#fff');
    row(84, 190, 168, '副炮', MG[t.mg].n); row(204, 298, 168, '攻' + MG[t.mg].a, '∞');
    row(84, 190, 186, 'S-E', SE[t.se].n); row(204, 298, 186, '攻' + SE[t.se].a, `${t.seAmmo}/${SE[t.se].m}`);
    R.rect(18, 204, 284, 1, '#555');
    row(18, 130, 210, '所持金', G.gold + ' G', '#ffd040'); row(204, 298, 210, '步数', G.steps);
  });
  return waitKey().then(() => pn.close());
}
function mapScreen() {
  const ox = 32, oy = 34, f = G.flags, p = G.map === 'world' ? G : G.ret;
  const lab = (s, x, y, c) => R.text(s, ox + x * 4 + 2, oy + y * 4 - 13, c || '#fff', { size: 9, align: 'center', stroke: '#000', sw: 2.5 });
  const pn = panel(() => {
    R.win(8, 8, 304, 224); R.text('荒野地图', 20, 16, '#ffd040');
    R.rect(ox - 1, oy - 1, 258, 178, '#fff'); R.spr(MINI, ox, oy, false, 4);
    for (const [x, y] of [[10, 32], [42, 24]]) R.rect(ox + x * 4 - 1, oy + y * 4 - 1, 6, 6, '#fff');
    R.rect(ox + 22 * 4, oy + 38 * 4, 4, 4, '#201018'); R.rect(ox + 56 * 4 - 1, oy + 8 * 4 - 1, 6, 6, '#7a2020');
    lab('拉多', 10, 32); lab('南洞', 22, 38); lab('波布', 42, 24); lab('据点', 56, 8, '#ff9080');
    if ((FR >> 4) & 1) {
      if (!f.cannon) R.text('◆', ox + 30 * 4 + 2, oy + 20 * 4 - 4, '#ff3020', { size: 9, align: 'center', stroke: '#000', sw: 2 });
      if (!f.shark) R.text('◆', ox + 50 * 4 + 2, oy + 34 * 4 - 4, '#ff3020', { size: 9, align: 'center', stroke: '#000', sw: 2 });
    }
    if ((FR >> 3) & 1) { R.rect(ox + p.x * 4 - 2, oy + p.y * 4 - 2, 8, 8, '#000'); R.rect(ox + p.x * 4 - 1, oy + p.y * 4 - 1, 6, 6, '#ff4030'); }
    R.text('■ 红狼战车', 150, 216, '#ff6050', { size: 9 }); R.text('◆ 赏金首', 230, 216, '#ff3020', { size: 9 });
  });
  return waitKey().then(() => pn.close());
}
async function mainMenu() {
  Snd.sfx('ok'); let sel = 0;
  const pn = panel(goldWin);
  for (; ;) {
    const i = await menu({ x: 8, y: 8, w: 92, items: ['状态', '道具', '赏金首', '地图', '存档'], sel });
    if (i < 0) break; sel = i;
    if (i === 0) await statusScreen();
    else if (i === 1) { const id = await itemMenu(false); if (id) { const r = useItem(id); if (!r.ok) Snd.sfx('no'); await say(r.msg); } }
    else if (i === 2) await wanted();
    else if (i === 3) await mapScreen();
    else { const ok = save(); Snd.sfx(ok ? 'chest' : 'no'); await say(ok ? '冒险已记录。' : '记录失败……（浏览器禁用了本地存储）'); }
  }
  pn.close();
}

/* ---------- 剧情脚本 ---------- */
async function revive() {
  const h = G.hero, t = G.tank;
  scene = Blank; FX.fade = 0; await wait(50);
  Snd.sfx('alarm'); await say('……哔——　哔——　哔——');
  FX.flash = 8; FX.shake = 10; Snd.sfx('boom'); await wait(30);
  await say(['哇哈哈哈！活了活了！电击疗法果然天下第一！', '我是明奇博士。\n你的尸体……不，你的身体是路过的商队拖来的。', '战车也顺手帮你拖回来修好了。\n下次再死，记得还来找我哟！'], '明奇博士');
  h.hp = h.mhp; t.sp = t.msp; t.ammo = GUN[t.gun].m; t.seAmmo = SE[t.se].m; t.brk = false;
  G.ret = { x: 10, y: 33 }; const s = MAPS.lado.marks.S[0];
  FX.fade = 1; scene = Field; Field.enter('lado', s.x, s.y, 'up'); await fadeIn(20);
}
async function caveBoss() {
  Snd.bgm('');
  await say('呜哇啊啊！别、别过来！', '少年');
  await say('一只披着铁甲的巨蟹，正把一个少年逼向墙角。');
  await say('……趴下，小鬼。', '红狼');
  const r = await battle(['crab'], { boss: 1, noRun: 1, onWin() { G.flags.crab = 1; } });
  if (r === 'lose') return revive();
  await say('好、好厉害……！\n大叔，你就是怪物猎人吗？', '少年');
  await say('回家去。这儿不是小鬼该来的地方。', '红狼');
  await say(['……我才不是小鬼！\n总有一天，我也会有一辆自己的战车！', '到那时候，我一定比大叔你还厉害！'], '少年');
  await fadeOut(10); G.flags.kidHome = 1; Snd.sfx('door'); await wait(20); await fadeIn(10);
  await say('少年一溜烟跑出了山洞。\n…………倒是有几分骨气。');
}
async function bountyFight(id, intro, after) {
  const b = BOUNTY.find(x => x.id === id);
  await say(intro);
  Snd.sfx('alarm'); await say(`ＷＡＮＴＥＤ！\n赏金首「${b.n}」　赏金 ${b.g} G`);
  if (await ask('要开战吗？', ['开战', '再等等']) !== 0) return false;
  const r = await battle([id], { boss: 1, onWin() { G.flags[id] = 1; } });
  if (r === 'lose') { await revive(); return false; }
  if (r !== 'win') return false;
  await say(after); return true;
}
function fightCannon() {
  return bountyFight('cannon', '山口正中，一座巨大的炮台缓缓转过了炮口。',
    ['巨炮化为了一堆冒烟的废铁。\n通往东方的山口打通了！', '（回到猎人办事处就能领取赏金。）']);
}
async function fightShark() {
  if (!await bountyFight('shark', '沙面上，一片巨大的背鳍划出了长长的波纹……', '沙鲨庞大的身躯翻倒在沙丘上，不动了。')) return;
  G.flags.ap = 1; Snd.sfx('chest');
  await say(['红狼在沙鲨的肚子里，\n找到了一辆被整个吞下的运弹车。', '得到了「铁头弹」！\n——有了它，据点的铁门就挡不住红狼战车了。']);
}
async function fortGate() {
  const f = G.flags;
  if (!f.gate) {
    if (!f.ap) {
      await say('戈麦斯匪帮的据点。厚重的铁门紧闭着。');
      Snd.sfx('shot'); FX.shake = 8; await wait(30);
      return say('炮弹在门上炸开，却只留下一道焦痕。\n……得找到能打穿这扇门的东西。');
    }
    await say('红狼把那枚「铁头弹」推进了炮膛。');
    Snd.sfx('charge'); await wait(36); Snd.sfx('shot'); FX.flash = 6; await wait(8); Snd.sfx('boom'); FX.shake = 30; FX.flash = 10; await wait(50);
    f.gate = 1; await say('轰————！！\n铁门被炸出了一个大窟窿！');
  }
  return goMap('fort');
}
async function fortBoss() {
  Snd.bgm('');
  await say('红色的战车……哼。\n你就是那个到处找女人的「红狼」？', '黑鬃');
  await say('妮娜在哪。', '红狼');
  await say(['系红发带的那个？戈麦斯老大可中意她了。', '想知道的话——\n先从老子的履带底下爬出来再说！！'], '黑鬃');
  const r = await battle(['mane'], { boss: 1, noRun: 1, onWin() { G.flags.mane = 1; } });
  if (r === 'lose') return revive();
  Snd.bgm('');
  await say('漆黑的重战车冒着浓烟，瘫在了原地。');
  await say(['咳、咳……晚了一步啊，红狼。', '老大三天前……就带着那女人往东边去了。', '去追吧。\n不过老大的枪……可比老子的炮，快得多……'], '黑鬃');
  Snd.bgm(Field.m.bgm);
}
async function cellScene() {
  Snd.bgm('nina');
  await say('空荡荡的牢房。\n铁栏杆上，系着一条红色的发带。');
  await say('红狼把发带解下来，攥在了手心里。');
  await say('…………妮娜。', '红狼');
  await say('等着我。', '红狼');
  await ending();
}
async function ending() {
  await fadeOut(50); scene = Blank; FX.fade = 0; await wait(30);
  await crawl(['戈麦斯向东而去。\n红狼的旅途，还远没有结束。', '他把那条红色的发带\n系在了战车的天线上。', '天快亮了。']);
  Drive.set('dawn', -1, false); scene = Drive; FX.fade = 1; Snd.bgm('title'); await fadeIn(70);
  const cr = { s: [], a: 0 }, pn = panel(() => cr.s.forEach((l, i) => R.text(l[0], 160, 22 + i * 22 - (l[1] > 14 ? 4 : 0), l[2] || '#fff', { size: l[1], bold: l[1] > 14, align: 'center', stroke: '#1a1020', sw: 3, alpha: cr.a })));
  const show = async (s, n) => { cr.s = s; for (let i = 0; i <= 20; i++) { cr.a = i / 20; await wait(1); } await wait(n || 170); for (let i = 20; i >= 0; i--) { cr.a = i / 20; await wait(1); } await wait(20); };
  const got = BOUNTY.filter(b => G.flags[b.id]).length;
  await show([['红色的战车，朝着日出的方向驶去。', 12]]);
  await show([['后来，人们在很多地方', 12], ['都听说过那个男人的名字。', 12]]);
  await show([['而那个在山洞里被他救下的少年——', 12], ['几年之后，也踏上了自己的旅途。', 12], ['不过，那是另一个故事了。', 12, '#ffd890']], 230);
  await show([['红狼　Lv ' + G.hero.lv, 12, '#ff8070'], [`讨伐赏金首  ${got} / ${BOUNTY.length}`, 12], [`旅途  ${G.steps} 步`, 12]]);
  await show([['剧本 · 程序 · 像素美术 · 芯片音乐', 10, '#d8d0c0'], ['全部由代码生成，装在一个 HTML 文件里', 12], ['向 1991 年的《METAL MAX》致敬', 10, '#ffd890']], 230);
  cr.s = [['重装机兵外传', 12], ['红狼历险记', 26, '#ff5040'], ['', 12], ['— 完 —', 12, '#ffd890']]; for (let i = 0; i <= 30; i++) { cr.a = i / 30; await wait(1); }
  await wait(60); await waitKey(); await fadeOut(50); pn.close(); toTitle();
}

/* ---------- 标题 / 结局：行驶中的红狼战车 ---------- */
const Drive = {
  k: 'dusk', dir: 1, logo: true, st: [], dust: [], tx: 28,
  set(k, dir, logo) {
    this.k = k; this.dir = dir; this.logo = logo; this.tx = logo ? 28 : 104; this.st = []; this.dust = [];
    const p = BGP[k];
    for (let i = 0; i < 90; i++) { const d = Math.pow(rnd(), 1.7), y = 100 + Math.floor(d * 138); this.st.push({ x: rnd() * 420, y, w: 3 + d * 30 + rnd() * 8, c: rnd() < .5 ? p.ga : p.gb, v: .2 + d * 4 }); }
  },
  update() { },
  tick() {
    const back = this.dir > 0 ? this.tx + 8 : this.tx + 104;
    if (FR % 2 === 0) this.dust.push({ x: back + ri(-4, 4), y: 196 + ri(-2, 3), vx: -this.dir * (1.2 + rnd() * 1.6), vy: -.15 - rnd() * .5, t: 0, s: 2 + ri(0, 3) });
    for (const d of this.dust) { d.x += d.vx; d.y += d.vy; d.t++; }
    this.dust = this.dust.filter(d => d.t < 34);
  },
  draw() {
    const p = BGP[this.k], dir = this.dir, x = this.tx, y = 132 + ((FR >> 3) & 1);
    R.rect(0, 0, 320, 30, p.sky[0]); R.spr(BG[this.k], 0, 24); R.rect(0, 98, 320, 142, p.gr);
    for (const s of this.st) R.rect(((s.x - dir * FR * s.v) % 420 + 420) % 420 - 50, s.y, s.w, s.y > 180 ? 2 : 1, s.c);
    for (const d of this.dust) { const s = d.s + (d.t >> 3); R.rect(d.x - s / 2, d.y - s / 2, s, s, d.t < 12 ? p.gb : p.ga); }
    R.rect(x + 8, 197, 98, 4, 'rgba(0,0,0,.3)');
    R.spr(SPR.ptank, x, y, dir > 0, 2);
    if (!this.logo) { const ax = x + 88, ay = y + 3; for (let i = 0; i < 7; i++) R.rect(ax + i * 2, ay + Math.round(Math.sin(FR / 5 - i * .9) * (i * .35)), 2, 2, i < 6 ? '#e83020' : '#ff7060'); }
    if (this.logo) {
      R.text('M E T A L   M A X   G A I D E N', 160, 18, '#f8d078', { size: 9, bold: 1, align: 'center', stroke: '#1a0a14', sw: 3 });
      R.text('红狼历险记', 162, 36, '#1a0a14', { size: 36, bold: 1, align: 'center', stroke: '#1a0a14', sw: 7 });
      R.text('红狼历险记', 160, 34, '#f03424', { size: 36, bold: 1, align: 'center', stroke: '#fff0c8', sw: 2 });
      R.text('重 装 机 兵 外 传', 160, 80, '#fff', { size: 11, bold: 1, align: 'center', stroke: '#1a0a14', sw: 3 });
      R.text('FAN WORK　向 1991 年的 METAL MAX 致敬', 160, 228, '#3a1c20', { size: 8, align: 'center' });
    }
  }
};
function toTitle() { Drive.set('dusk', 1, true); scene = Drive; FX.fade = 1; Snd.bgm('title'); run(titleFlow); }
async function titleFlow() {
  await fadeIn(30);
  const sv = loadSave(), items = sv ? ['继续旅程', '新的旅程'] : ['新的旅程'];
  for (; ;) {
    const i = await menu({ x: 198, y: 150, w: 108, items, cancel: false });
    if (items[i] === '继续旅程') {
      await fadeOut(20); G = sv; scene = Field; Field.enter(G.map, G.x, G.y, G.dir); await fadeIn(20); return;
    }
    if (sv && await ask('已有的冒险记录会在下次存档时被覆盖。\n要开始新的旅程吗？', ['出发', '返回']) !== 0) continue;
    break;
  }
  await fadeOut(30); scene = Blank; FX.fade = 0; Snd.bgm('nina');
  await crawl(['大破坏之后的世界。\n文明化为废墟，\n怪物与恶党横行于荒野。', '靠猎杀赏金首为生的亡命之徒，\n被人们称作——怪物猎人。', '其中有一个男人，\n驾驶着一辆鲜红的战车。\n没有人知道他的真名。', '人们只叫他——\n「红狼」。', '他在找一个人。\n一个被恶党戈麦斯掳走的女人。\n\n她的名字是，妮娜。']);
  newGame(); FX.fade = 1; scene = Field; Field.enter('world', G.x, G.y, 'down'); await fadeIn(30);
  await say('（拉多镇就在眼前。\n　先进镇打听一下妮娜的消息吧。）');
}

/* ---------- 启动 ---------- */
window.RW = { get G() { return G; }, get scene() { return scene; }, get Bt() { return Bt; }, In, Field, MAPS, EN, ui, run, battle, goMap, save, step, render, toTitle };
fit(); buildArt(); buildMaps(); toTitle(); requestAnimationFrame(loop);
