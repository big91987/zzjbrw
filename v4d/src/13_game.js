/* =====================================================================
 *  13 游戏流程：标题、城镇设施、NPC、Boss 战、HUD、菜单、结局
 * ===================================================================== */
Object.assign(Game, {
  scriptBusy: false, encIds: null, downT: 0,
  /* ---------- 投影 ---------- */
  project(x, y, z) {
    const vp = GLR.cam.vp, px = vp[0] * x + vp[4] * y + vp[8] * z + vp[12], py = vp[1] * x + vp[5] * y + vp[9] * z + vp[13], pw = vp[3] * x + vp[7] * y + vp[11] * z + vp[15];
    if (pw <= 0.1) return { vis: false, x: 0, y: 0, d: 1e9 };
    const vq = UI.vp();
    return { vis: true, x: vq.x0 + (px / pw * 0.5 + 0.5) * vq.w, y: vq.y0 + (1 - (py / pw * 0.5 + 0.5)) * vq.h, d: pw };
  },
  /* ---------- 读档进入 ---------- */
  applyState(s) {
    const keep = s.pos; Object.assign(G, s); ensureOwned();
    Sk.set(G.time || 16.2); Wx._lock = false; Wx.set('clear', 0); Wx.autoCycle(1); Wx.timer = rr(14, 26); Tank.reset(G.pos.x, G.pos.z, G.pos.yaw); Tank.camYawT = 0;
    Fx.timeScale = 1; Fx.targetScale = 1; Fx.fade = 0; Fx.letter = 0; Fx.slowT = 0;
    Combat.stop(); Encounters.reset(); Num.clear();
    Game.mode = 'drive'; World.timeLocked = false;
  },
  /* ---------- 开始新游戏 ---------- */
  async startNew() {
    newGame(); Cave.reset && Cave.reset();
    World.resetState && World.resetState();
    Game.applyState(G);
    GLR.fade = 0; FX_fade(1); await fadeTo(0, 0.8);
    UI.showBanner('拉多镇', '荒野 · 红狼的旅途从这里开始', 3.4);
    if (World.discover) World.discover(true);
    await UI.say('（拉多镇就在眼前。\n　进镇打听一下妮娜的消息吧。\n　W/S 开车，鼠标瞄准，左键开炮。）');
  },
  /* ---------- 遭遇战 ---------- */
  startEncounter(ids) {
    if (Combat.active || Game.mode !== 'drive') return;
    Snd.sfx('enc'); Fx.white(0.5); Fx.slow(0.35, 0.35);
    // 在玩家前方 25~35m 的扇形里摆放敌人
    const p = Tank.pos, fx = Math.sin(Tank.yaw), fz = Math.cos(Tank.yaw), list = [];
    ids.forEach((id, i) => {
      const a = Tank.yaw + rr(-0.7, 0.7) + (i - (ids.length - 1) / 2) * 0.35, d = rr(24, 36);
      let x = p[0] + Math.sin(a) * d, z = p[2] + Math.cos(a) * d;
      if (!World.drivable(x, z)) { x = p[0] + fx * 22 + rr(-6, 6); z = p[2] + fz * 22 + rr(-6, 6); }
      list.push({ id, x, z });
    });
    Combat.start({ list, onWin: () => Game.endEncounter() });
    Tank.camYawT = 0; Snd.bgm('battle');
    UI.showBanner('遭 遇 战', ids.map(i => EN[i].n).join(' · '), 2.2, '#ff8060');
  },
  endEncounter() {
    Snd.bgm('field'); Encounters.meter = rr(140, 240); Encounters.cool = 2.0;
    if (Combat.spec == null) { /* onWin 已被清空 */ }
  },
  /* ---------- 倒地 / 明奇博士 ---------- */
  onPlayerDown() {
    if (Game.mode === 'down') return; Game.mode = 'down'; Game.downT = 0;
    Combat.stop(); Snd.bgm(''); Snd.sfx('die');
    runScript(async () => {
      Fx.white(0.6); Tank.shake(1.0);
      await UI.wait(0.9); await fadeTo(1, 0.9);
      Snd.sfx('alarm'); Fx.white(0.5); await UI.say('……哔——　哔——　哔——');
      Fx.white(0.7); Snd.sfx('boom'); Tank.shake(0.8); await UI.say(['哇哈哈哈！活了活了！电击疗法果然天下第一！', '我是明奇博士。\n你的身体是路过的商队拖来的，战车也顺手修好了。', '下次再死，记得还来找我哟！'], '明奇博士');
      G.hero.hp = G.hero.mhp; const t = G.tank; t.sp = t.msp; t.ammo = GUN[t.gun].m; t.seAmmo = SE[t.se].m; t.brk = false; G.boost = G.boostMax; G.boostEmpty = false; ensureOwned();
      Combat.stop(); G.screenFlash = 0; Num.clear(); Tank.reset(100, 352, Math.PI); Tank.camYawT = 0;
      Game.mode = 'drive'; Encounters.reset(); Snd.bgm('field'); await fadeTo(0, 0.8); UI.showBanner('拉多镇', '红狼又活过来了', 2.6);
    });
  },
  /* ---------- 门 / 设施 ---------- */
  useDoor(d) {
    const k = d.key;
    if (k === 'lado_inn') return runScript(() => Game.inn('旅馆老板', 30));
    if (k === 'bobu_inn') return runScript(() => Game.inn('旅馆老板娘', 60));
    if (k === 'lado_item') return runScript(() => Game.shop(SHOP_LADO.item));
    if (k === 'lado_weapon') return runScript(() => Game.shop(SHOP_LADO.weapon));
    if (k === 'lado_tank') return runScript(() => Game.shop(SHOP_LADO.tank));
    if (k === 'lado_office') return runScript(() => Game.office());
    if (k === 'lado_garage') return runScript(() => Game.ladoGarage());
    if (k === 'bobu_item') return runScript(() => Game.shop(SHOP_BOBU.item));
    if (k === 'bobu_tank') return runScript(() => Game.shop(SHOP_BOBU.tank));
    if (k === 'bobu_bar') return runScript(() => Game.bar());
    if (k === 'bobu_garage') return runScript(() => Game.bobuGarage());
    if (k === 'cave_enter') return runScript(() => Cave.enter());
    return false;
  },
  async shop(def) {
    Snd.sfx('door'); await UI.say(def.greet, def.name);
    const h = G.hero, t = G.tank; let sel = 0;
    const curOf = kind => kind === 'wpn' ? WPN[h.wpn] : kind === 'arm' ? ARM[h.arm] : kind === 'gun' ? GUN[t.gun] : kind === 'mg' ? MG[t.mg] : kind === 'se' ? SE[t.se] : null;
    const curIdOf = kind => kind === 'wpn' ? h.wpn : kind === 'arm' ? h.arm : kind === 'gun' ? t.gun : kind === 'mg' ? t.mg : kind === 'se' ? t.se : null;
    for (; ;) {
      const items = def.list.map(([kind, id]) => {
        const d = DB[kind][id];
        if (kind === 'item') return { t: d.n, r: `${d.p}G　持有 ${G.inv[id] || 0}`, c: '#f4eee2' };
        if (kind === 'up') { const o = !!G.flags['up_' + id]; return { t: d.n, r: o ? '已改造' : d.p + 'G', dis: o }; }
        { const own = haveWeapon(kind, id), eq = curIdOf(kind) === id; return { t: d.n, r: eq ? '装备中' : own ? '已拥有' : d.p + 'G', c: RAR[d.r || 0].c, dis: eq }; }
      });
      const i = await UI.menu({ x: 40, y: 100, w: 520, title: `${def.name}　（所持金 ${G.gold} G）`, items, sel, lh: 42, size: 25 });
      if (i < 0) break; sel = i;
      const [kind, id] = def.list[i], d = DB[kind][id];
      if (kind === 'item') { if (G.gold < d.p) { Snd.sfx('no'); await UI.say('钱不够啊，客人。', def.name); continue; } if ((G.inv[id] || 0) >= 99) { Snd.sfx('no'); continue; } G.gold -= d.p; G.inv[id] = (G.inv[id] || 0) + 1; Snd.sfx('coin'); continue; }
      if (kind === 'up') { if (G.flags['up_' + id]) { Snd.sfx('no'); continue; } if (G.gold < d.p) { Snd.sfx('no'); await UI.say('钱不够啊，客人。', def.name); continue; } if (await UI.ask(`${d.n}，${d.p}G。要买吗？`, ['买下', '算了'], def.name) !== 0) continue; G.gold -= d.p; Snd.sfx('coin'); G.flags['up_' + id] = 1; t.msp += 200; t.sp = t.msp; Snd.sfx('repair'); await UI.say(`装甲改造完成！\n装甲片上限提升到了 ${t.msp}。`, def.name); continue; }
      // 武器类：已拥有则不必再买；未拥有则购买后入库存（自动装备）
      if (haveWeapon(kind, id)) { Snd.sfx('no'); await UI.say(`「${d.n}」你已经有啦。\n想让它更强，就去菜单的「装备」里强化。`, def.name); continue; }
      if (G.gold < d.p) { Snd.sfx('no'); await UI.say('钱不够啊，客人。', def.name); continue; }
      const cur = curOf(kind), lvCur = lvOf(kind, curIdOf(kind)), newLv = 1;
      const tag = d.r ? `【${RAR[d.r].n}】` : '';
      const cmp = `攻击 ${atkOf(kind, id)}` + (cur ? `（现在装备的${cur.n} 攻击 ${atkOf(kind, curIdOf(kind))}）` : '');
      if (await UI.ask(`${tag}${d.n}，${d.p}G。\n${d.d}\n${cmp}`, ['买下', '算了'], def.name) !== 0) continue;
      G.gold -= d.p; Snd.sfx('coin'); G.owned[kind][id] = { lv: 1 };
      const eq = await UI.ask(`买下了「${d.n}」！\n要现在就装备上吗？`, ['装备', '放进仓库'], def.name);
      if (eq === 0) Game.equipWeapon(kind, id);
      await UI.say(`${eq === 0 ? '换上了' : '收进了装备库：'}${d.n}。` + (eq === 0 ? `\n（${d.d}）` : `\n随时可以在菜单「装备」里更换。`), def.name);
    }
  },
  async inn(name, price) {
    Snd.sfx('door');
    if (await UI.ask(`住一晚 ${price}G。要休息吗？`, ['住下', '算了'], name) !== 0) return;
    if (G.gold < price) { Snd.sfx('no'); return UI.say('……没钱的话，可没有床给你睡。', name); }
    G.gold -= price; Snd.bgm(''); await fadeTo(1, 0.7);
    G.hero.hp = G.hero.mhp; G.boost = G.boostMax; G.boostEmpty = false; G.time = 8.0; Sk.set(8.0); Snd.sfx('heal'); await UI.wait(0.6);
    const ok = (G.pos = { x: Tank.pos[0], z: Tank.pos[2], yaw: Tank.yaw }, save()); Snd.bgm('town'); await fadeTo(0, 0.7);
    await UI.say('早上好。昨晚睡得还行吧？\n（体力完全恢复了，战车也整备一新。' + (ok ? '冒险已记录。）' : '）'), name);
    G.tank.sp = G.tank.msp; G.tank.ammo = GUN[G.tank.gun].m; G.tank.seAmmo = SE[G.tank.se].m; G.tank.brk = false;
  },
  async garage(name) {
    const t = G.tank, cost = Math.ceil((t.msp - t.sp) * .15) + (GUN[t.gun].m - t.ammo) * 4 + (SE[t.se].m - t.seAmmo) * 30 + (t.brk ? 80 : 0);
    if (!cost) return UI.say('你的战车状态好得很，没什么可修的。', name);
    if (await UI.ask(`补装甲、补弹药、修主炮，一共 ${cost}G。\n要整备吗？`, ['拜托了', '算了'], name) !== 0) return;
    const pay = Math.min(G.gold, cost); G.gold -= pay;
    t.sp = t.msp; t.ammo = GUN[t.gun].m; t.seAmmo = SE[t.se].m; t.brk = false; Snd.sfx('repair'); await UI.wait(0.4);
    await UI.say(pay < cost ? '钱不够？……算了，猎人没了战车就是个死。\n这次算我的！' : '整备完毕！跟新的一样。', name);
  },
  async ladoGarage() {
    Snd.sfx('door'); const n = '修理店老板', t = G.tank;
    if (!G.flags.crab) {
      if (!G.flags.dadAsk) { G.flags.dadAsk = 1; await UI.say(['我那个不成器的儿子，嚷嚷着要当什么怪物猎人，\n一大早就跑到南边的山洞去了。', '你要是顺路，替我把他拎回来。\n……我可不是担心他！'], n); }
    } else if (!G.flags.dadReward) {
      G.flags.dadReward = 1;
      await UI.say(['……那臭小子回来了，一身的泥。\n听说是你从螃蟹钳子底下把他捞出来的。', '我不会说谢谢。\n不过你这辆战车的装甲——我给你加厚一层。不收钱。'], n);
      Snd.sfx('repair'); await UI.wait(0.4); t.msp += 200; t.sp = t.msp;
      await UI.say(`红狼战车的装甲片上限提升到了 ${t.msp}！`);
    }
    await Game.garage(n);
  },
  async bobuGarage() {
    Snd.sfx('door'); const n = '技师';
    if (!G.flags.ap && !G.flags.techA) { G.flags.techA = 1; await UI.say(['想进东北的那座据点？\n那扇铁门，得用「铁头弹」才打得穿。', '一个月前，有辆运弹车在东南的大沙漠里，\n被沙鲨连车带货一口吞了。……你懂我的意思吧？'], n); }
    else if (G.flags.ap && !G.flags.gate && !G.flags.techB) { G.flags.techB = 1; await UI.say('这、这是铁头弹！？从鲨鱼肚子里掏出来的？\n……把它推进主炮，那扇铁门就是一张纸。', n); }
    await Game.garage(n);
  },
  async payBounty(name) {
    for (const b of BOUNTY) if (G.flags[b.id] && !G.flags['paid_' + b.id]) {
      G.flags['paid_' + b.id] = 1; G.gold += b.g; Snd.sfx('lvup');
      await UI.say(`讨伐「${b.n}」的赏金，${b.g}G！\n拿好了，猎人。`, name);
    }
  },
  async office() {
    Snd.sfx('door'); const n = '办事处职员';
    await Game.payBounty(n);
    while (await UI.ask('这里是猎人办事处。\n赏金首的情报都贴在墙上。', ['看通缉令', '离开'], n) === 0) await Game.wanted();
  },
  async bar() {
    Snd.sfx('door'); const n = '酒吧老板', f = G.flags;
    await Game.payBounty(n);
    for (; ;) {
      const i = await UI.ask('想喝点什么？\n……赏金的事也可以找我，我替办事处代办。', ['打听消息', '来一杯 20G', '离开'], n);
      if (i === 0) {
        if (f.mane) await UI.say('黑鬃也倒了……红狼，你到底是什么人？', n);
        else if (f.ap) await UI.say(['你把沙鲨宰了！？\n……那么，该去敲黑鬃的门了。东北方向，沿着路一直走。', '把战车整备好再去。\n那家伙挨够了打会让引擎过载，炮火比之前更凶。'], n);
        else await UI.say(['系红发带的女人？……半个月前，\n戈麦斯的手下押着她从镇上经过，往东北的据点去了。', '据点的头儿叫「黑鬃」，开一辆漆黑的重战车。\n那扇铁门，没有铁头弹是敲不开的。', '铁头弹嘛……沙鲨的肚子里大概有。\n那畜生在东南的大沙漠里游荡，赏金 6000G。'], n);
      } else if (i === 1) {
        if (G.gold < 20) { Snd.sfx('no'); await UI.say('先把上次的账结了再说。', n); continue; }
        G.gold -= 20; G.hero.hp = Math.min(G.hero.mhp, G.hero.hp + 40); Snd.sfx('heal');
        await UI.say('一杯劣质威士忌下肚，喉咙像着了火。\n（HP 恢复了一点。）');
      } else break;
    }
  },
  /* 通缉令（UI 面板） */
  wanted() {
    return new Promise(res => {
      let i = 0; const n = BOUNTY.length;
      const w = {
        modal: true,
        onKey(k) { if (k === 'left' || k === 'up') { i = (i + n - 1) % n; Snd.sfx('cur'); } else if (k === 'right' || k === 'down') { i = (i + 1) % n; Snd.sfx('cur'); } else if (k === 'a' || k === 'b') { Snd.sfx('cancel'); UI.remove(w); res(); } return true; },
        onClick() { this.onKey('a'); },
        draw(g) {
          const b = BOUNTY[i]; UI.dim(g, .6);
          const x = 330, y = 40, W2 = 620, H2 = 640;
          UI.panelBox(g, x, y, W2, H2, { bg: '#e8d6a2', border: '#7a5a30', r: 6 });
          g.fillStyle = '#d8c48c'; g.fillRect(x + 14, y + 14, W2 - 28, H2 - 28);
          UI.text(g, 'W A N T E D', x + W2 / 2, y + 26, { size: 64, bold: true, align: 'center', col: '#8a1a10', shadow: false });
          g.fillStyle = '#7a1a10'; g.fillRect(x + 80, y + 104, W2 - 160, 3);
          // 剪影头像
          const px = x + W2 / 2 - 150, py = y + 124, pw = 300, ph = 190; g.fillStyle = '#3a2a1c'; g.fillRect(px - 6, py - 6, pw + 12, ph + 12); g.fillStyle = '#c8b078'; g.fillRect(px, py, pw, ph);
          g.save(); g.beginPath(); g.rect(px, py, pw, ph); g.clip();
          // 用简单的几何图形画赏金首剪影
          const cx = px + pw / 2, cy = py + ph / 2;
          if (b.id === 'cannon') { g.fillStyle = '#2a2e36'; g.beginPath(); g.arc(cx - 30, cy + 30, 70, Math.PI, 0); g.fill(); g.fillRect(cx - 100, cy + 30, 140, 50); g.save(); g.translate(cx, cy + 10); g.rotate(-0.35); g.fillRect(-10, -16, 140, 30); g.restore(); g.fillStyle = '#8a2a20'; g.fillRect(cx - 70, cy + 44, 80, 10); }
          else if (b.id === 'shark') { g.fillStyle = '#8a6a46'; g.beginPath(); g.moveTo(cx - 130, cy + 30); g.quadraticCurveTo(cx - 40, cy - 60, cx + 60, cy - 10); g.quadraticCurveTo(cx + 100, cy + 10, cx + 150, cy - 30); g.lineTo(cx + 130, cy + 30); g.lineTo(cx + 20, cy + 40); g.quadraticCurveTo(cx - 60, cy + 70, cx - 130, cy + 30); g.fill(); g.fillStyle = '#d8ccb0'; g.beginPath(); g.moveTo(cx + 40, cy + 16); g.lineTo(cx + 130, cy + 22); g.lineTo(cx + 60, cy + 46); g.fill(); g.fillStyle = '#c83020'; g.beginPath(); g.arc(cx + 40, cy - 6, 7, 0, 7); g.fill(); }
          else { g.fillStyle = '#16161c'; g.fillRect(cx - 150, cy - 20, 300, 90); g.beginPath(); g.arc(cx + 10, cy - 20, 60, Math.PI, 0); g.fill(); g.fillRect(cx - 30, cy - 44, 220, 26); for (let k = 0; k < 8; k++) g.fillRect(cx - 130 + k * 34, cy + 62, 20, 18); g.fillStyle = '#b02018'; g.fillRect(cx - 110, cy + 6, 60, 8); }
          g.restore();
          UI.text(g, b.n, x + W2 / 2, y + 328, { size: 44, bold: true, align: 'center', col: '#2a1a10', shadow: false });
          UI.text(g, `赏金 ${b.g} G` + (!G.flags[b.id] ? '' : G.flags['paid_' + b.id] ? '（已领取）' : '（待领取）'), x + W2 / 2, y + 386, { size: 26, bold: true, align: 'center', col: '#7a1810', shadow: false });
          UI.wrap(g, b.d, W2 - 100, 24).slice(0, 4).forEach((l, k) => UI.text(g, l, x + 52, y + 432 + k * 34, { size: 24, col: '#3a2a1a', shadow: false }));
          if (G.flags[b.id]) { g.save(); g.translate(x + W2 - 150, y + 390); g.rotate(-0.18); g.strokeStyle = '#c81810'; g.lineWidth = 6; g.strokeRect(-70, -30, 140, 56); g.restore(); UI.text(g, '讨伐完成', x + W2 - 150, y + 370, { size: 26, bold: true, align: 'center', col: '#c81810', shadow: false }); }
          UI.text(g, `◀  ${i + 1} / ${n}  ▶`, x + W2 / 2, y + H2 - 52, { size: 22, align: 'center', col: '#7a5a30', shadow: false });
        }
      };
      w.draw = w.draw.bind(w); UI.push(w);
    });
  },
  /* ---------- 主菜单（Tab） ---------- */
  async mainMenu() {
    if (UI.busy()) return; Snd.sfx('ok'); let sel = 0;
    const items = [{ t: '装备', r: ownedCount() + '/' + totalWeapons() }, { t: '状态' }, { t: '道具' }, { t: '赏金首' }, { t: '地图' }, { t: '存档' }, { t: '画面设置', r: (typeof Gfx !== 'undefined' && Gfx.cfg) ? Gfx.presets[Gfx.cfg.preset].name : '' }, { t: '帮助' }, { t: '返回游戏' }];
    for (; ;) {
      const i = await UI.menu({ x: 460, y: 110, w: 360, items, sel, lh: 46, size: 27, dim: true, title: `菜单　所持金 ${G.gold} G` });
      if (i < 0 || i === 8) break; sel = i;
      if (i === 0) await Game.equipScreen();
      else if (i === 1) await Game.statusScreen();
      else if (i === 2) { const id = await itemMenu3D(); if (id) { const r = useItem3D(id); if (!r.ok) Snd.sfx('no'); await UI.say(r.msg); } }
      else if (i === 3) await Game.wanted();
      else if (i === 4) await Game.mapScreen();
      else if (i === 5) { G.pos = { x: Tank.pos[0], z: Tank.pos[2], yaw: Tank.yaw }; G.time = Sk.hour; const ok = save(); Snd.sfx(ok ? 'chest' : 'no'); await UI.say(ok ? '冒险已记录。\n（下次从标题画面的「继续旅程」就能回到这里。）' : '记录失败……（浏览器禁用了本地存储）'); }
      else if (i === 6) await Game.gfxScreen();
      else if (i === 7) await Game.helpScreen();
    }
  },
  statusScreen() {
    return new Promise(res => {
      const h = G.hero, t = G.tank; const row = (g, x, x2, y, k, v, c) => { UI.text(g, k, x, y, { size: 22, col: '#a8a098' }); UI.text(g, String(v), x2, y, { size: 22, align: 'right', col: c || '#fff' }); };
      const w = {
        modal: true, onKey(k) { if (k === 'a' || k === 'b') { Snd.sfx('cancel'); UI.remove(w); res(); } return true; }, onClick() { this.onKey('a'); },
        draw(g) {
          UI.dim(g, .55);
          UI.panelBox(g, 150, 60, 980, 600, { bg: 'rgba(14,11,16,.94)' });
          UI.text(g, '红狼', 200, 90, { size: 34, bold: true, col: '#ff6050' }); UI.text(g, '怪物猎人　Lv ' + h.lv, 280, 98, { size: 24, col: '#d8d8d8' });
          g.fillStyle = 'rgba(255,190,110,.25)'; g.fillRect(190, 140, 430, 2);
          row(g, 200, 420, 156, 'HP', `${h.hp}/${h.mhp}`, h.hp < h.mhp * .3 ? '#ff5040' : '#fff'); row(g, 200, 420, 190, '攻击', heroAtk()); row(g, 200, 420, 224, '武器', `${WPN[h.wpn].n} +${lvOf('wpn', h.wpn) - 1}`);
          row(g, 200, 420, 258, '防御', heroDef()); row(g, 200, 420, 292, '防具', `${ARM[h.arm].n} +${lvOf('arm', h.arm) - 1}`); row(g, 200, 420, 326, '下一级', needExp(h.lv) - h.exp + ' EXP');
          g.fillStyle = 'rgba(255,190,110,.25)'; g.fillRect(200, 372, 300, 2);
          UI.text(g, '道具', 200, 386, { size: 24, bold: true, col: '#ffd680' });
          const inv = Object.keys(G.inv).filter(k => G.inv[k] > 0);
          inv.slice(0, 6).forEach((k, i) => UI.text(g, `${ITEMS[k].n}  ×${G.inv[k]}`, 200, 424 + i * 28, { size: 20, col: '#e0d8c8' }));
          // 右侧战车
          g.fillStyle = 'rgba(255,255,255,.08)'; g.fillRect(660, 150, 2, 420);
          UI.text(g, '红狼战车', 700, 90, { size: 34, bold: true, col: '#ffd040' });
          g.fillStyle = 'rgba(255,190,110,.25)'; g.fillRect(690, 140, 400, 2);
          row(g, 700, 1080, 156, 'SP 装甲片', `${t.sp}/${t.msp}`, t.sp <= 0 ? '#ff5040' : '#fff'); row(g, 700, 1080, 190, '防御', t.def);
          row(g, 700, 1080, 224, '主炮', `${GUN[t.gun].n} +${lvOf('gun', t.gun) - 1}`, t.brk ? '#ff5040' : '#fff'); row(g, 700, 1080, 258, '攻击 / 弹药', t.brk ? '破损' : `${atkOf('gun', t.gun)} / ${t.ammo}`, t.brk ? '#ff5040' : '#fff');
          row(g, 700, 1080, 292, '副炮', `${MG[t.mg].n} +${lvOf('mg', t.mg) - 1}`); row(g, 700, 1080, 326, '攻击', `${atkOf('mg', t.mg)}（无限）`);
          row(g, 700, 1080, 360, 'S-E', `${SE[t.se].n} +${lvOf('se', t.se) - 1}`); row(g, 700, 1080, 394, '攻击 / 弹药', `${atkOf('se', t.se)} / ${t.seAmmo}`);
          row(g, 700, 1080, 430, '所持金', G.gold + ' G', '#ffd040'); row(g, 700, 1080, 460, '装备收集', ownedCount() + ' / ' + totalWeapons()); row(g, 700, 1080, 490, '击破', G.kills); row(g, 700, 1080, 520, '冒险时间', Math.floor(G.playTime / 60) + ' 分');
          UI.text(g, '按 回车 / Z 返回', 640, 620, { size: 20, align: 'center', col: '#a8a098' });
        }
      }; UI.push(w);
    });
  },
  mapScreen() {
    return new Promise(res => {
      const f = G.flags;
      const w = {
        modal: true, onKey(k) { if (k === 'a' || k === 'b') { Snd.sfx('cancel'); UI.remove(w); res(); } return true; }, onClick() { this.onKey('a'); },
        draw(g) {
          UI.dim(g, .55);
          UI.panelBox(g, 140, 50, 1000, 620, { bg: 'rgba(14,11,16,.94)' });
          UI.text(g, '荒野地图', 190, 70, { size: 30, bold: true, col: '#ffd680' });
          MiniMap.draw(g, 190, 120, 700, 481);
          g.strokeStyle = 'rgba(255,200,130,.5)'; g.lineWidth = 2; g.strokeRect(189, 119, 702, 483);
          // 图例
          const lx = 910; UI.text(g, '传说', lx, 120, { size: 24, bold: true, col: '#ffd680' });
          const leg = [['▲', '#ff4030', '红狼'], ['●', '#fff4d0', '城镇 / 地标'], ['●', '#d03028', '匪帮据点'], ['◆', '#ff6040', '赏金首']];
          leg.forEach(([s, c, t], i) => { UI.text(g, s, lx, 164 + i * 36, { size: 22, col: c }); UI.text(g, t, lx + 34, 164 + i * 36, { size: 20, col: '#e0d8c8' }); });
          // 赏金首标记
          for (const b of BOUNTY) { if (f[b.id]) continue; const p = b.id === 'cannon' ? POI.pass : b.id === 'shark' ? POI.shark : POI.fort; const px = 190 + p.x / World.W * 700, py = 120 + p.z / World.H * 481; UI.text(g, '◆', px, py - 32, { size: 22, align: 'center', col: '#ff6040', stroke: '#000', sw: 4 }); }
          // 任务提示
          let hint = '当前目标：去拉多镇打听妮娜的消息。';
          if (f.mane) hint = '黑鬃已被讨伐。去据点的牢房看看吧。';
          else if (f.ap) hint = '铁头弹到手了。去东北的据点，用它轰开那扇铁门。';
          else if (f.cannon && !f.shark) hint = '山口已打通。去东南的大沙漠猎杀沙鲨，取回铁头弹。';
          else if (f.cannon && f.shark) hint = '去波布镇领赏金、整备战车，然后进攻据点。';
          else if (f.crab) hint = '去东边的山口，会一会盘踞在那里的赏金首「巨炮」。';
          UI.wrap(g, hint, 230, 20).slice(0, 6).forEach((l, i) => UI.text(g, l, lx, 330 + i * 30, { size: 20, col: '#ffe2b0' }));
          UI.text(g, '按 回车 / Z 返回', 640, 630, { size: 20, align: 'center', col: '#a8a098' });
        }
      }; UI.push(w);
    });
  },
  /* ---------- 画面设置 ---------- */
  async gfxScreen() {
    if (typeof Gfx === 'undefined') return;
    const names = ['ultra', 'high', 'mid', 'low'];
    const info = () => { const c = Gfx.cfg; return c.adaptive ? (Gfx._auto > 0 ? `自适应 ${Gfx.fps | 0} fps · 档位 ${Gfx._auto}` : `自适应 · ${Gfx.fps | 0} fps`) : `固定画质 · ${Gfx.fps | 0} fps`; };
    for (; ;) {
      const c = Gfx.cfg;
      const items = names.map((k, i) => ({ t: Gfx.presets[k].name + '　' + Gfx.desc(Gfx.presets[k]), r: c.preset === k ? '● 当前' : '', c: c.preset === k ? '#ffd060' : '#f4eee2' }));
      items.push({ t: '自适应画质（帧率不足自动降档）', r: c.adaptive ? '开' : '关', c: c.adaptive ? '#8fe08f' : '#c8bca8' });
      items.push({ t: '后期：景深模糊', r: c.dof > 0.05 ? '开' : '关', c: c.dof > 0.05 ? '#8fe08f' : '#c8bca8' });
      items.push({ t: '后期：运动模糊', r: c.mb > 0.05 ? '开' : '关', c: c.mb > 0.05 ? '#8fe08f' : '#c8bca8' });
      items.push({ t: '后期：镜头光晕 / 体积光', r: c.userRays ? '开' : '关', c: c.userRays ? '#8fe08f' : '#c8bca8' });
      items.push({ t: '后期：屏幕空间反射 SSR', r: c.ssr ? '开' : '关', c: c.ssr ? '#8fe08f' : '#c8bca8' });
      items.push({ t: '后期：环境光遮蔽 SSAO', r: c.ao ? '开' : '关', c: c.ao ? '#8fe08f' : '#c8bca8' });
      items.push({ t: '返回', r: info() });
      const i = await UI.menu({ x: 250, y: 90, w: 780, title: '画面设置　ULTRA 渲染管线', items, sel: names.indexOf(c.preset), lh: 44, size: 23, dim: true });
      if (i < 0 || i === items.length - 1) break;
      if (i < 4) { Gfx.setPreset(names[i]); Gfx.cfg.userRays = true; Gfx.apply(true); Gfx.save(); Snd.sfx('ok'); }
      else if (i === 4) { c.adaptive = !c.adaptive; Gfx._auto = 0; c.adaptive = c.adaptive; Gfx.updateScale(true); Snd.sfx('cur'); Gfx.save(); }
      else if (i === 5) { c.dof = c.dof > 0.05 ? 0 : Gfx.presets[c.preset].dof; Gfx.apply(true); Snd.sfx('cur'); Gfx.save(); }
      else if (i === 6) { c.mb = c.mb > 0.05 ? 0 : Gfx.presets[c.preset].mb; Gfx.apply(true); Snd.sfx('cur'); Gfx.save(); }
      else if (i === 7) { c.userRays = !c.userRays; if (!c.userRays) c.raysMul = 0.001; else c.raysMul = Gfx.presets[c.preset].raysMul; if (!c.userRays) c.flare = 0; else c.flare = Gfx.presets[c.preset].flare; Gfx.apply(true); Snd.sfx('cur'); Gfx.save(); }
      else if (i === 8) { c.ssr = !c.ssr; Gfx.apply(true); Snd.sfx('cur'); Gfx.save(); }
      else if (i === 9) { c.ao = !c.ao; Gfx.apply(true); Snd.sfx('cur'); Gfx.save(); }
    }
  },
  helpScreen() {
    return new Promise(res => {
      const lines = ['W / S　油门 · 刹车倒车　　　A / D　转向　　　按住 Shift + W　推进加速', '鼠标　移动准星瞄准（炮塔跟随）　　左键 / J　主炮', '右键 / K　副炮连射　　空格　S-E 齐射（自动追踪）', 'Shift + W　推进加速（消耗推进槽）　　Q / R　旋转镜头　　1　切换天气', 'E　互动：进门、交谈、开宝箱', 'Tab　菜单：装备 / 状态 / 道具 / 赏金首 / 地图 / 存档', 'P　拍照（保存当前画面 PNG）　　M 静音　　C 扫描线', '', '提示：击败怪物会掉落武器与强化合金；在菜单「装备」里', '可以更换、强化（最高 +4）武器。主炮破损后需要修理工具。'];
      const w = { modal: true, onKey(k) { if (k === 'a' || k === 'b') { Snd.sfx('cancel'); UI.remove(w); res(); } return true; }, onClick() { this.onKey('a'); }, draw(g) { UI.dim(g, .55); UI.panelBox(g, 190, 120, 900, 480, { bg: 'rgba(14,11,16,.94)' }); UI.text(g, '操作规程', 240, 150, { size: 30, bold: true, col: '#ffd680' }); lines.forEach((l, i) => UI.text(g, l, 240, 210 + i * 34, { size: 22, col: i > 7 ? '#d8c8a8' : '#eee6d8' })); UI.text(g, '按 回车 / Z 返回', 640, 550, { size: 20, align: 'center', col: '#a8a098' }); } };
      UI.push(w);
    });
  },
  /* ---------- 宝箱 ---------- */
  async openChest(c) {
    if (c.taken) return;
    c.taken = true; if (c.prop) c.prop.dead = true; Snd.sfx('chest');
    if (c.loot[0] === 'gold') { G.gold += c.loot[1]; await UI.say(`打开了宝箱。\n得到了 ${c.loot[1]} G！`); }
    else { G.inv[c.loot[1]] = (G.inv[c.loot[1]] || 0) + c.loot[2]; await UI.say(`打开了宝箱。\n得到了 ${ITEMS[c.loot[1]].n} ×${c.loot[2]}！`); }
  },
  /* ---------- 据点铁门 ---------- */
  async useGate() {
    const f = G.flags, g = World.fortGate; if (g.open) return;
    if (!f.ap) { await UI.say('戈麦斯匪帮的据点。厚重的铁门紧闭着。'); Snd.sfx('shot'); Tank.shake(0.5); await UI.say('炮弹在门上炸开，却只留下一道焦痕。\n……得找到能打穿这扇门的东西。'); return; }
    if (Game.mode !== 'drive') return;
    Game.mode = 'cine'; Tank.speed = 0;
    await UI.say('红狼把那枚「铁头弹」推进了炮膛。');
    Snd.sfx('charge2'); Tank.shake(0.4); await UI.wait(1.2);
    Snd.sfx('cannon'); Fx.white(0.9); lightFlash(2.5, [1, 0.6, 0.3]); Tank.shake(1.4);
    g.open = true; g.flash = 1; const ci = World.colliders.indexOf(g.collider); if (ci >= 0) World.colliders.splice(ci, 1);
    for (let i = 0; i < 40; i++) { const a = rr(-0.5, 0.5); Part.spawn(g.x + a * 10, g.y + rr(1, 7), g.z + rr(-1, 1), Math.cos(a) * rr(4, 16), rr(3, 12), rr(-8, 8), rr(0.6, 1.4), rr(0.25, 0.6), rpick([[0.4, 0.38, 0.34], [0.25, 0.22, 0.2], [1, 0.7, 0.3]]), { grav: 12, drag: 0.5, streak: 0.03 }); }
    boomFx(g.x, g.y + 4, g.z, 2.2, [1, 0.6, 0.3]); await UI.wait(0.9);
    f.gate = 1; Game.mode = 'drive';
    await UI.say('轰————！！\n铁门被炸出了一个大窟窿！');
    UI.showBanner('匪帮据点', '铁门已破', 2.6, '#ff8060'); Snd.bgm('dungeon');
  },
  /* ---------- 四场 Boss 战 ---------- */
  async bossIntro(name, lines, fight) {
    Snd.bgm(''); Game.mode = 'cine'; Tank.speed = 0;
    const BW = { cannon: ['sand', 1], shark: ['sand', 0.85], mane: ['storm', 1] };
    if (BW[fight.id]) Game.attach(BW[fight.id][0], BW[fight.id][1]);
    for (const l of lines) await UI.say(l[0], l[1]);
    Snd.sfx('alarm'); UI.showBanner('WANTED！', `赏金首「${name}」`, 2.4, '#ff5040'); await UI.wait(1.0);
    Snd.bgm('boss'); Game.mode = 'boss';
    const p = Tank.pos; const cx = fight.x !== undefined ? fight.x : p[0] + Math.sin(Tank.yaw) * 24, cz = fight.z !== undefined ? fight.z : p[2] + Math.cos(Tank.yaw) * 24;
    Combat.start({ list: [{ id: fight.id, x: cx, z: cz, y: fight.y }], onWin: fight.onWin, boss: true });
    if (fight.id === 'cannon' && World.passTurret) { World.passTurret.active = true; }
  },
  /* 巨炮：靠近山口炮台触发 */
  async fightCannon() {
    const pt = World.passTurret; if (!pt || pt.dead || G.flags.cannon) return;
    await Game.bossIntro('巨炮', [
      ['山口正中，一座巨大的炮台缓缓转过了炮口。', null],
      ['……就是你这门炮，把过路的战车都轰成了废铁？', '红狼'],
    ], {
      id: 'cannon', x: pt.x, z: pt.z, onWin: () => { Game.onCannonWin(); },
    });
  },
  onCannonWin() {
    const pt = World.passTurret; if (pt) pt.dead = true;
    G.flags.cannon = 1; Game.attach(null);
    const ci = World.colliders.indexOf(World.passCollider); if (ci >= 0) World.colliders.splice(ci, 1);
    if (World.passBarricade) World.passBarricade.dead = true;
    runScript(async () => {
      Snd.bgm('field'); Game.mode = 'cine'; const p = Tank.pos;
      await UI.wait(0.6); boomFx(pt.x - 2, pt.y - 1, pt.z + 2, 2.6, [1, 0.55, 0.25]); boomFx(pt.x + 3, pt.y - 2, pt.z - 2, 2.2, [1, 0.6, 0.3]); Snd.sfx('cannon'); Tank.shake(1.2); lightFlash(2, [1, 0.6, 0.3]); Fx.white(0.6); await UI.wait(0.9);
      await UI.say(['巨炮化为了一堆冒烟的废铁。\n通往东方的山口打通了！', '（回到猎人办事处就能领取赏金。）']);
      Game.mode = 'drive'; UI.showBanner('山口已打通', '往东 —— 波布镇', 3.2, '#8fd0ff'); void p;
    });
  },
  /* 沙鲨：进入大沙漠中心触发 */
  async fightShark() {
    if (Combat.active || G.flags.shark) return;
    const P = POI.shark;
    await Game.bossIntro('沙鲨', [
      ['沙面上，一片巨大的背鳍划出了长长的波纹……', null],
      ['……肚子里装着铁头弹的畜生，就是你吧。', '红狼'],
    ], { id: 'shark', x: P.x + 26, z: P.z - 18, onWin: () => { G.flags.shark = 1; Game.onSharkWin(); } });
  },
  onSharkWin() {
    Snd.bgm('field'); Game.attach(null);
    runScript(async () => {
      Game.mode = 'cine'; await UI.wait(0.5); Snd.sfx('chest');
      await UI.say(['红狼在沙鲨的肚子里，\n找到了一辆被整个吞下的运弹车。', '得到了「铁头弹」！\n——有了它，据点的铁门就挡不住红狼战车了。']);
      G.flags.ap = 1; Game.mode = 'drive'; UI.showBanner('铁头弹', '已装填进红狼战车', 3.0, '#ffd060'); Encounters.meter = 200;
    });
  },
  /* 黑鬃：进入据点院子触发 */
  async fightMane() {
    if (Combat.active || G.flags.mane) return;
    const p = POI.fort;
    await Game.bossIntro('黑鬃', [
      ['红色的战车……哼。\n你就是那个到处找女人的「红狼」？', '黑鬃'],
      ['妮娜在哪。', '红狼'],
      ['系红发带的那个？戈麦斯老大可中意她了。', '黑鬃'],
      ['想知道的话——\n先从老子的履带底下爬出来再说！！', '黑鬃'],
    ], { id: 'mane', x: p.x + 2, z: p.z - 6, onWin: () => { G.flags.mane = 1; Game.onManeWin(); } });
  },
  onManeWin() {
    Game.attach(null);
    runScript(async () => {
      Snd.bgm(''); Game.mode = 'cine'; Tank.speed = 0; await UI.wait(0.6);
      await UI.say('漆黑的重战车冒着浓烟，瘫在了原地。');
      await UI.say(['咳、咳……晚了一步啊，红狼。', '老大三天前……就带着那女人往东边去了。', '去追吧。\n不过老大的枪……可比老子的炮，快得多……'], '黑鬃');
      Snd.bgm('dungeon'); Game.mode = 'drive'; UI.showBanner('黑鬃 讨伐完成', '去北边的牢房看看', 3.0, '#ffd680');
    });
  },
  /* 牢房 → 结局 */
  async cellScene() {
    if (!G.flags.mane) { await UI.say('铁门反锁着。\n里面似乎有人住过的痕迹……'); return; }
    Snd.bgm('nina'); Game.mode = 'cine'; Tank.speed = 0;
    await UI.say('空荡荡的牢房。\n铁栏杆上，系着一条红色的发带。');
    await UI.say('红狼把发带解下来，攥在了手心里。');
    await UI.say('…………妮娜。', '红狼');
    await UI.say('等着我。', '红狼');
    await Game.ending();
  },
  async ending() {
    await fadeTo(1, 1.4); Snd.bgm(''); Combat.stop();
    await UI.crawl(['戈麦斯向东而去。\n红狼的旅途，还远没有结束。', '他把那条红色的发带\n系在了战车的天线上。', '天快亮了。']);
    Fx.fade = 0; Game.mode = 'ending'; Game.cineT = 0; Sk.set(5.6); Wx._lock = true; Wx.set('clear'); Snd.bgm('title');
    Tank.reset(76, 330.5, Math.PI / 2); Tank.speed = 0; GLR.fade = 0; Fx.letter = 0.08;
    await fadeTo(0, 2.0);
    const got = BOUNTY.filter(b => G.flags[b.id]).length;
    const show = async (lines, dur) => { await new Promise(res => { const w = { modal: true, t: 0, dur: dur || 4.2, onKey(k) { if (k === 'a' || k === 'b') this.t = this.dur; return true; }, draw(g) { const a = clamp(Math.min(this.t / 0.8, (this.dur - this.t) / 0.8), 0, 1); g.globalAlpha = a; lines.forEach((l, i) => UI.text(g, l[0], 640, 300 + i * 48, { size: l[1] || 34, bold: (l[1] || 34) > 30, align: 'center', col: l[2] || '#fff6e8', stroke: 'rgba(20,10,14,.85)', sw: 6 })); g.globalAlpha = 1; }, update(dt) { this.t += dt; if (this.t >= this.dur) { UI.remove(w); res(); } } }; UI.push(w); }); };
    await show([['红色的战车，朝着日出的方向驶去。', 36]]);
    await show([['后来，人们在很多地方', 36], ['都听说过那个男人的名字。', 36]]);
    await show([['而那个在山洞里被他救下的少年——', 34], ['几年之后，也踏上了自己的旅途。', 34], ['不过，那是另一个故事了。', 30, '#ffd890']]);
    await show([['红狼　Lv ' + G.hero.lv, 34, '#ff8070'], [`讨伐赏金首  ${got} / ${BOUNTY.length}　　装备收集  ${ownedCount()} / ${totalWeapons()}`, 34], [`击破敌人  ${G.kills}　　冒险时间  ${Math.floor(G.playTime / 60)} 分`, 34]]);
    await show([['剧本 · 程序 · 3D 渲染 · 像素与模型 · 芯片音乐', 26, '#d8d0c0'], ['全部由代码生成，装在一个 HTML 文件里', 30], ['向 1991 年的《METAL MAX》致敬', 26, '#ffd890']], 6.0);
    await UI.wait(0.4);
    // 终幕标题
    await new Promise(res => { const w = { modal: true, t: 0, onKey(k) { if (k === 'a' || k === 'b') { UI.remove(w); res(); } return true; }, onClick() { this.onKey('a'); }, update(dt) { this.t += dt; }, draw(g) { const a = clamp(this.t / 1.2, 0, 1); g.globalAlpha = a; UI.dim(g, 0.55 * a); UI.text(g, '重装机兵外传', 640, 250, { size: 34, align: 'center', col: '#f0e0c0', stroke: 'rgba(30,14,10,.9)', sw: 6 }); UI.text(g, '红狼历险记', 640, 300, { size: 84, bold: true, align: 'center', col: '#ff5040', stroke: '#fff0c8', sw: 4 }); UI.text(g, '— 完 —', 640, 440, { size: 34, align: 'center', col: '#ffd890' }); g.globalAlpha = 1; } }; UI.push(w); });
    await fadeTo(1, 1.2); Fx.letter = 0; Game.toTitle();
  },
  /* ---------- 标题画面 ---------- */
  toTitle() {
    Game.mode = 'title'; Game.cineT = 0; Combat.stop(); Num.clear(); Fx.fade = 0; Fx.letter = 0.08; World.colliders.length; Sk.set(18.2); Wx._lock = true; Wx.set('clear'); Snd.bgm('title');
    Tank.reset(298, 330.5, -Math.PI / 2); Tank.speed = 0;
    UI.hudDraw = null;
    return runScript(() => Game.titleFlow());
  },
  async titleFlow() {
    await fadeTo(0, 1.2);
    const sv = loadSave();
    const items = sv ? ['继续旅程', '新的旅程', '画面设置'] : ['新的旅程', '画面设置'];
    for (; ;) {
      const i = await new Promise(res => {
        let sel = 0; const w = { modal: true, t: 0, update(dt) { this.t += dt; }, onKey(k) {
          if (k === 'up' || k === 'left') { sel = (sel + items.length - 1) % items.length; Snd.sfx('cur'); }
          if (k === 'down' || k === 'right') { sel = (sel + 1) % items.length; Snd.sfx('cur'); }
          if (k === 'a') { Snd.sfx('ok'); UI.remove(w); res(sel); }
          return true; },
          onClick(e) { const s = UI.sc(), my = (e.clientY - s.oy) / s.k, mx = (e.clientX - s.ox) / s.k; for (let j = 0; j < items.length; j++) { const bx = 120, by = 486 + j * 58; if (mx > bx && mx < bx + 360 && my > by && my < by + 48) { if (sel === j) { Snd.sfx('ok'); UI.remove(w); res(j); } else { sel = j; Snd.sfx('cur'); } return true; } } return false; },
          draw(g) {
            const t = UI.frames / 60;
            // 标题 Logo
            const grd = g.createLinearGradient(0, 90, 0, 200); grd.addColorStop(0, '#ffe08a'); grd.addColorStop(0.45, '#ff7a30'); grd.addColorStop(1, '#c81a14');
            UI.text(g, 'M E T A L   M A X   G A I D E N   3 D', 640, 76, { size: 22, bold: true, align: 'center', col: '#ffd890', stroke: 'rgba(30,10,16,.9)', sw: 5 });
            const wob = Math.sin(t * 0.7) * 2;
            UI.text(g, '红狼历险记', 646 + wob, 158 + wob * 0.5, { size: 132, bold: true, align: 'center', col: 'rgba(24,6,10,.8)', shadow: false });
            UI.text(g, '重装机兵外传', 640, 104, { size: 38, bold: true, align: 'center', col: '#fff4e0', stroke: 'rgba(40,12,12,.9)', sw: 7 });
            g.save(); g.fillStyle = grd; UI.font(g, 132, true); g.textAlign = 'center'; g.textBaseline = 'top'; g.lineWidth = 7; g.strokeStyle = '#fff2d0'; g.lineJoin = 'round'; g.strokeText('红狼历险记', 640, 150); g.fillText('红狼历险记', 640, 150); g.restore();
            // 菜单
            items.forEach((it, j) => { const y = 486 + j * 58, on = j === sel; const x = 120;
              UI.panelBox(g, x, y, 360, 48, { r: 10, bg: on ? 'rgba(120,30,22,.82)' : 'rgba(16,10,14,.66)', border: on ? 'rgba(255,190,110,.9)' : 'rgba(255,190,110,.28)' });
              UI.text(g, it, x + 180, y + 8, { size: 28, bold: on, align: 'center', col: on ? '#ffe6b0' : '#c8bca8' });
            });
            UI.text(g, 'W/S 选择　Z / 回车 确认　鼠标可直接点击', 640, 664, { size: 18, align: 'center', col: '#d0c0a8', stroke: 'rgba(20,10,10,.8)', sw: 4 });
            if (sv) UI.text(g, `存档：Lv ${sv.hero.lv}　${sv.gold} G　赏金首 ${BOUNTY.filter(b => sv.flags && sv.flags[b.id]).length}/${BOUNTY.length}`, 160, 400, { size: 19, align: 'center', col: '#ffe0a0', stroke: 'rgba(20,10,10,.8)', sw: 4 });
          } }; UI.push(w);
      });
      if (items[i] === '画面设置') { await Game.gfxScreen(); continue; }
      if (items[i] === '继续旅程') {
        await fadeTo(1, 0.6);
        const s = loadSave() || sv; Game.applyState(s); Snd.bgm('field'); await fadeTo(0, 0.7); UI.showBanner('继续旅程', '欢迎回来，红狼', 2.6); World.discover(true); return;
      }
      if (sv && await UI.ask('已有的冒险记录会在下次存档时被覆盖。\n要开始新的旅程吗？', ['出发', '返回']) !== 0) continue;
      break;
    }
    await fadeTo(1, 0.6); Snd.bgm('nina'); Fx.letter = 0; await UI.crawl(['大破坏之后的世界。\n文明化为废墟，\n怪物与恶党横行于荒野。', '靠猎杀赏金首为生的亡命之徒，\n被人们称作——怪物猎人。', '其中有一个男人，\n驾驶着一辆鲜红的战车。\n没有人知道他的真名。', '人们只叫他——\n「红狼」。', '他在找一个人。\n一个被恶党戈麦斯掳走的女人。\n\n她的名字是，妮娜。']);
    Snd.bgm('field'); await Game.startNew();
  },
  /* ---------- 每帧驱动 ---------- */
  update(dt, rawDt) {
    if (Game.mode === 'foot' && typeof Foot !== 'undefined' && Foot.active) {
      // 徒步：菜单 / 天气 / 互动全部由 Foot.update 处理；这里只做地标发现与自动日夜
      if (In3.hitK('menu') && !UI.busy() && !Game.scriptBusy) runScript(() => Game.mainMenu());
      G.playTime += dt;
      if (!World.timeLocked) Sk.hour = (Sk.hour + dt * 0.02) % 24;
      World._lmT = (World._lmT || 0) + dt;
      if (World._lmT > 0.2) { World._lmT = 0; World.discover(false); }
      if (World._pendingLm && !UI.busy() && !Combat.active) { const lm = World._pendingLm; World._pendingLm = null; UI.showBanner(lm.n, lm.s, 3.0, '#ffd680'); }
      if (In3.hitK('wx') && !UI.busy() && !Game.scriptBusy && !Combat.active) Game.cycleWeather();
      return;
    }
    if (Game.mode === 'drive') {
      // 下车 / 上车（F）
      if (In3.hitK('tank') && !UI.busy() && !Game.scriptBusy && !Combat.active && typeof Foot !== 'undefined') { if (Foot.enter()) return; }
      // 菜单（Tab）
      if (In3.hitK('menu') && !UI.busy() && !Game.scriptBusy) runScript(() => Game.mainMenu());
      // 互动 / Boss 触发等
      G.steps += Math.abs(Tank.speed) * dt; G.playTime += dt;
      // 自动天气：驾驶时缓慢轮换（菜单/战斗/过场中暂停）
      // （天气自动轮换由 Wx.update 负责，变化时回调 Game.onWeatherChange）
      if (In3.hitK('wx') && !UI.busy() && !Game.scriptBusy && !Combat.active && Game.mode === 'drive') Game.cycleWeather();
      // 自动日夜：每 4 分钟游戏时间 = 1 小时（缓慢）
      if (!World.timeLocked) Sk.hour = (Sk.hour + dt * 0.02) % 24;
      Encounters.update(dt);
      World._lmT = (World._lmT || 0) + dt;
      if (World._lmT > 0.2) { World._lmT = 0; World.discover(false); }
      if (World._pendingLm && !UI.busy() && !Combat.active) { const lm = World._pendingLm; World._pendingLm = null; UI.showBanner(lm.n, lm.s, 3.0, '#ffd680'); }
      if (!UI.busy() && !Game.scriptBusy) Interact.scan(); else Interact.cur = null;
      if (In3.hitK('e')) { const c = Interact.pick(); if (c) { if (c.kind === 'door' && c.ref.key === 'cave_enter') CaveEnter(); else Interact.trigger(); } }
      // 推进槽的消耗/回充由 Tank.update 统一处理（Shift+W 加速）
      if (Tank.boosting && rnd() < dt * 26) { const p2 = Tank.pos, fx2 = Math.sin(Tank.yaw), fz2 = Math.cos(Tank.yaw); Part.spawn(p2[0] - fx2 * 2.2 + rr(-0.5, 0.5), p2[1] + 0.9, p2[2] - fz2 * 2.2 + rr(-0.5, 0.5), -fx2 * rr(3, 7), rr(0.6, 2), -fz2 * rr(3, 7), rr(0.25, 0.5), rr(0.14, 0.26), [0.55, 0.82, 1.0], { grav: -0.3, drag: 1.6, glow: 1, grow: 0.8, a0: 0.6 }); }
      // Boss 触发区
      const p = Tank.pos;
      if (!G.flags.cannon && !Combat.active && World.passTurret && !World.passTurret.dead) { const d = Math.hypot(p[0] - POI.pass.x, p[2] - POI.pass.z); if (d < 62) { Game.fightCannon(); } }
      if (!G.flags.shark && !Combat.active && G.flags.cannon) { const d = Math.hypot(p[0] - POI.shark.x, p[2] - POI.shark.z); if (d < 62) { Game.fightShark(); } }
      if (G.flags.gate && !G.flags.mane && !Combat.active) { const d = Math.hypot(p[0] - POI.fort.x, p[2] - (POI.fort.z + 4)); if (d < 34) { Game.fightMane(); } }
      // 据点 bgm
      if (G.flags.gate) { const inFort = Math.abs(p[0] - POI.fort.x) < 34 && Math.abs(p[2] - POI.fort.z) < 30; if (inFort && Snd.cur !== 'dungeon' && !Combat.active) Snd.bgm('dungeon'); else if (!inFort && Snd.cur === 'dungeon' && !Combat.active) Snd.bgm('field'); }
    } else if (Game.mode === 'title' || Game.mode === 'ending') {
      Game.cineT += dt;
      // 片头/片尾：战车沿路缓缓行驶
      const dir = Game.mode === 'ending' ? -1 : 1, sp = Game.mode === 'ending' ? 8.0 : 5.5;
      Tank.yaw = dir > 0 ? Math.PI / 2 : -Math.PI / 2;
      const p = Tank.pos; p[0] += dir * sp * dt; p[2] = damp(p[2], 330.5, 1.2, dt); p[1] = World.heightAt(p[0], p[2]); Tank.wheels += sp * dt;
      Tank.pitch = Tank.slopePitch = damp(Tank.slopePitch, 0, 3, dt); Tank.roll = Math.sin(Game.cineT * 1.7) * 0.006;
      if (rnd() < dt * 10) Part.spawn(p[0] - dir * 2, p[1] + 0.25, p[2] + rr(-0.9, 0.9), -dir * rr(0.5, 2), rr(0.5, 1.4), rr(-0.6, 0.6), rr(0.7, 1.4), rr(0.25, 0.5), [0.62, 0.46, 0.3], { grav: -0.2, drag: 1.4, grow: 0.6, a0: 0.25 });
      if ((dir > 0 && p[0] > 300) || (dir < 0 && p[0] < 72)) { p[0] = dir > 0 ? 76 : 298; }
    }
  },
  /* ---------- HUD ---------- */
  hud(g, dt) {
    const h = G.hero, t = G.tank;
    const vp = UI.vp(), tallScr = vp.h > 760;
    { const he = document.getElementById('hint'); if (he) { const show = Game.mode === 'drive' || Game.mode === 'boss' || Game.mode === 'foot'; he.style.opacity = show ? '' : 0; he.style.display = tallScr ? 'none' : '';
        const fh = Game.mode === 'foot'; if (he.dataset.mode !== (fh ? 'f' : 'd')) { he.dataset.mode = fh ? 'f' : 'd'; he.innerHTML = fh ? '<span>WASD 行走</span><span>Shift 奔跑</span><span>G 掏枪 / 收枪</span><span>掏枪后：鼠标 转向 · 右键 瞄准 · 左键 开火</span><span>空手：按住左键拖动 转视角</span><span>滚轮 缩放</span><span>Q·R 转向</span><span>E 互动</span><span>F 登车</span><span>Tab 菜单</span><span>1 天气</span><span>M 静音</span><span>C 扫描线</span><span>P 拍照</span>' : '<span>W/S 油门·倒车</span><span>Shift+W 推进加速</span><span>A/D 转向</span><span>鼠标 瞄准</span><span>左键/J 主炮</span><span>右键/K 副炮</span><span>空格 S-E</span><span>E 互动</span><span>F 下车</span><span>Tab 菜单·装备</span><span>Q/R 镜头</span><span>1 切换天气</span><span>M 静音</span><span>C 扫描线</span><span>P 拍照</span>'; } } }
    const compact = UI.stack.length > 0 && UI.stack[UI.stack.length - 1].modal;
    // 左上：状态（贴屏幕真正的左上角）
    const x = vp.x0 + 26, y = vp.y0 + 22, hh = 124;
    UI.panelBox(g, x, y, 300, hh, { r: 10, bg: 'rgba(10,8,12,.62)', border: 'rgba(255,190,120,.28)' });
    UI.text(g, '红狼', x + 16, y + 8, { size: 22, bold: true, col: '#ff6050' }); UI.text(g, 'Lv ' + h.lv, x + 64, y + 12, { size: 17, col: '#c8c0b0' });
    UI.text(g, `HP ${h.hp}/${h.mhp}`, x + 284, y + 10, { size: 17, align: 'right', col: h.hp < h.mhp * .3 ? '#ff6050' : '#f0e8d8' });
    UI.bar(g, x + 16, y + 36, 268, 9, h.hp / h.mhp, h.hp < h.mhp * .3 ? '#ff4030' : '#58d068');
    UI.text(g, `SP ${t.sp}/${t.msp}`, x + 16, y + 50, { size: 16, col: t.sp <= 0 ? '#ff6050' : '#ffd040' });
    UI.text(g, (t.brk ? '主炮破损' : GUN[t.gun].n + (lvOf('gun', t.gun) > 1 ? '+' + (lvOf('gun', t.gun) - 1) : '')) + (t.brk ? '' : ` ${t.ammo}/${GUN[t.gun].m}`), x + 284, y + 50, { size: 16, align: 'right', col: t.brk ? '#ff6050' : '#e0d8c8' });
    UI.bar(g, x + 16, y + 72, 268, 6, t.sp / t.msp, '#ffd040');
    UI.text(g, `S-E ${SE[t.se].n} ${t.seAmmo}/${SE[t.se].m}`, x + 16, y + 82, { size: 14, col: t.seAmmo <= 0 ? '#ff7060' : '#e0b8a0' });
    UI.text(g, `副炮 ${MG[t.mg].n} ∞`, x + 16, y + 101, { size: 13, col: '#a8c0d8' });
    if (G.boostEmpty) { UI.text(g, '推进', x + 204, y + 82, { size: 14, col: '#6a7a88' }); UI.bar(g, x + 238, y + 87, 46, 6, G.boost / G.boostMax, (UI.frames >> 3 & 1) ? '#c85040' : '#803028'); }
    else if (Tank.boosting) { UI.text(g, '推进', x + 204, y + 82, { size: 14, bold: true, col: '#bfe4ff' }); UI.bar(g, x + 238, y + 87, 46, 6, G.boost / G.boostMax, '#9fd8ff'); }
    else { UI.text(g, '推进', x + 204, y + 82, { size: 14, col: '#a8c8e8' }); UI.bar(g, x + 238, y + 87, 46, 6, G.boost / G.boostMax, '#60b0ff'); }
    // 右上：小地图 + 金钱（贴屏幕真正的右上角）
    const mx = vp.x1 - 26 - 172, my = vp.y0 + 22;
    UI.panelBox(g, mx, my, 172, 134, { r: 10, bg: 'rgba(10,8,12,.62)', border: 'rgba(255,190,120,.28)' });
    g.save(); UI.roundRect(g, mx + 8, my + 8, 156, 100, 6); g.clip();
    if (MiniMap.cv) { g.imageSmoothingEnabled = true; g.drawImage(MiniMap.cv, mx + 8, my + 8, 156, 100); MiniMap.draw(g, mx + 8, my + 8, 156, 100); }
    // 地标：已发现 = 金色菱形；未发现 = 暗色小圈
    if (World.landmarks && G.flags && G.flags.seen) { const seen = G.flags.seen;
      for (const lm of World.landmarks) { const lx = mx + 8 + lm.x / World.W * 156, ly = my + 8 + lm.z / World.H * 100; if (lx < mx + 10 || lx > mx + 162 || ly < my + 10 || ly > my + 106) continue;
        const big = lm.id === 'fort' || lm.id === 'pass' || lm.id === 'shark' || lm.id === 'cave';
        if (seen[lm.id]) { g.fillStyle = big ? '#ff6040' : '#ffd860'; g.strokeStyle = 'rgba(0,0,0,.85)'; g.lineWidth = 1.4; g.beginPath(); g.moveTo(lx, ly - 3.6); g.lineTo(lx + 3.6, ly); g.lineTo(lx, ly + 3.6); g.lineTo(lx - 3.6, ly); g.closePath(); g.fill(); g.stroke(); }
        else if (big) { g.strokeStyle = 'rgba(255,220,160,.5)'; g.lineWidth = 1.2; g.beginPath(); g.arc(lx, ly, 2.6, 0, TAU); g.stroke(); }
      } }
    // 玩家箭头（MiniMap.draw 已绘制）
    { const px = mx + 8 + Tank.pos[0] / World.W * 156, py = my + 8 + Tank.pos[2] / World.H * 100; g.fillStyle = 'rgba(255,80,60,.22)'; g.beginPath(); g.arc(px, py, 7 + Math.sin(UI.frames * 0.12) * 1.5, 0, TAU); g.fill(); }
    if (Game.mode === 'foot' && typeof Foot !== 'undefined') { const px = mx + 8 + Foot.pos[0] / World.W * 156, py = my + 8 + Foot.pos[2] / World.H * 100; g.fillStyle = 'rgba(255,224,150,.28)'; g.beginPath(); g.arc(px, py, 7 + Math.sin(UI.frames * 0.12) * 1.5, 0, TAU); g.fill(); }
    g.restore();
    const hhClk = Math.floor(Sk.hour), mmClk = Math.floor((Sk.hour % 1) * 60); const wname = Wx.short[Wx.kind] || '晴';
    UI.text(g, `${G.gold} G`, mx + 10, my + 112, { size: 17, bold: true, col: '#ffd040' }); UI.text(g, `${String(hhClk).padStart(2, '0')}:${String(mmClk).padStart(2, '0')} ${wname}`, mx + 162, my + 113, { size: 15, align: 'right', col: '#d8d0c0' });
    // 顶部罗盘：指向最近的未发现地标（只在自由驾驶且无弹窗时显示）
    if ((Game.mode === 'drive' || Game.mode === 'boss') && World.landmarks && G.flags && G.flags.seen && !UI.busy() && !Combat.active && !(UI.banner && UI.banner.life > 0)) {
      const seen = G.flags.seen; let best = null, bd = 300 * 300, p0 = Tank.pos;
      for (const lm of World.landmarks) { if (seen[lm.id]) continue; const dx = lm.x - p0[0], dz = lm.z - p0[2], d2 = dx * dx + dz * dz; if (d2 < bd) { bd = d2; best = lm; } }
      if (best) {
        const dx = best.x - p0[0], dz = best.z - p0[2], dist = Math.sqrt(bd), camYaw = Tank.camYawS === undefined ? Tank.yaw : Tank.camYawS;
        // 目标相对镜头朝向的偏角（镜头前方 = 0，右为正）
        const fx = Math.sin(camYaw), fz = Math.cos(camYaw), rx = -fz, rz = fx; const f = (dx * fx + dz * fz) / dist, r = (dx * rx + dz * rz) / dist;
        const ang = Math.atan2(r, f), cx = 640, cy = vp.y0 + 34;
        const tw = UI.tw(g, best.n, 17, true), dw = UI.tw(g, Math.round(dist) + 'm', 14), w2 = tw + dw + 66, bx = cx - w2 / 2;
        UI.panelBox(g, bx, cy, w2, 32, { r: 16, bg: 'rgba(10,8,12,.5)', border: 'rgba(255,210,130,.28)' });
        g.save(); g.translate(bx + 19, cy + 16); g.rotate(ang); g.fillStyle = '#ffd060'; g.beginPath(); g.moveTo(0, -8); g.lineTo(6, 6); g.lineTo(0, 3); g.lineTo(-6, 6); g.closePath(); g.fill(); g.restore();
        UI.text(g, best.n, bx + 36, cy + 6, { size: 17, bold: true, col: '#ffe6b0' });
        UI.text(g, Math.round(dist) + 'm', bx + w2 - 12, cy + 8, { size: 14, align: 'right', col: '#c8bca8' });
      }
    }
    // 徒步 / 洞穴 / 城镇内部：交互提示 + 准星 + 小地图（沿用战车 HUD 的框架，简化）
    if (Game.mode === 'foot' && typeof Foot !== 'undefined') {
      const pr = Foot.prompt();
      if (pr && !UI.busy()) { const w = UI.tw(g, pr, 24, true) + 60, bx = 640 - w / 2, by = vp.y1 - 72; UI.panelBox(g, bx, by, w, 46, { r: 23, bg: 'rgba(14,10,12,.82)', border: 'rgba(255,200,120,.6)' }); UI.text(g, pr, 640, by + 8, { size: 24, bold: true, align: 'center', col: '#ffe6b0' }); }
      // 准星：只有掏枪后（G）才显示；空手 / 拖动视角时完全不画。掏枪后镜头中心即准星指向，右键瞄准时收紧
      if (Foot.armed && !UI.busy()) {
        const cx = 640, cy = 360, aiming = Foot.aiming, bloom = clamp(Foot.kick * 220, 0, 12) + (Foot.moving && !aiming ? 3 : 0), gap = (aiming ? 5 : 9) + bloom, ln = aiming ? 5 : 7;
        g.save(); g.lineCap = 'round'; g.strokeStyle = aiming ? 'rgba(255,226,170,.95)' : 'rgba(255,255,255,.82)'; g.lineWidth = aiming ? 2.2 : 2;
        g.beginPath(); g.moveTo(cx - gap - ln, cy); g.lineTo(cx - gap, cy); g.moveTo(cx + gap, cy); g.lineTo(cx + gap + ln, cy); g.moveTo(cx, cy - gap - ln); g.lineTo(cx, cy - gap); g.moveTo(cx, cy + gap); g.lineTo(cx, cy + gap + ln); g.stroke();
        g.fillStyle = aiming ? '#ffe2aa' : 'rgba(255,255,255,.9)'; g.beginPath(); g.arc(cx, cy, aiming ? 1.6 : 1.8, 0, TAU); g.fill();
        if (aiming) { g.strokeStyle = 'rgba(255,226,170,.32)'; g.lineWidth = 1.2; g.beginPath(); g.arc(cx, cy, gap + ln + 6, 0, TAU); g.stroke(); }
        g.restore();
        // 右下角：当前武器
        const ww = WPN[G.hero.wpn], wx0 = vp.x1 - 26 - 210, wy0 = vp.y1 - 22 - 64 - (tallScr ? 0 : 34);
        UI.panelBox(g, wx0, wy0, 210, 64, { r: 10, bg: 'rgba(10,8,12,.58)', border: aiming ? 'rgba(255,220,140,.7)' : 'rgba(255,190,120,.28)' });
        UI.text(g, ww.n + ' +' + (lvOf('wpn', G.hero.wpn) - 1), wx0 + 14, wy0 + 9, { size: 17, bold: true, col: '#ffe6b0' });
        UI.text(g, '攻 ' + atkOf('wpn', G.hero.wpn), wx0 + 196, wy0 + 11, { size: 14, align: 'right', col: '#d8cbb0' });
        UI.text(g, aiming ? '瞄准中 · 左键 开火' : '右键 瞄准 · 左键 开火 · G 收枪', wx0 + 14, wy0 + 36, { size: 13, col: '#b8b0a0' });
      }
      Num.draw((wx, wy, wz) => { const p = Game.project(wx, wy, wz); return { ctx: g, x: p.x, y: p.y, vis: p.vis && p.d < 200 }; });
      return;
    }
    // 互动提示
    const pr = Interact.prompt();
    if (pr && !UI.busy()) { const w = UI.tw(g, pr, 24, true) + 60, bx = 640 - w / 2, by = vp.y1 - 72; UI.panelBox(g, bx, by, w, 46, { r: 23, bg: 'rgba(14,10,12,.82)', border: 'rgba(255,200,120,.6)' }); UI.text(g, pr, 640, by + 8, { size: 24, bold: true, align: 'center', col: '#ffe6b0' }); }
    // 准星
    if ((Game.mode === 'drive' || Game.mode === 'boss') && !UI.busy()) {
      const pj = Game.cam && Game.cam(); let ax, ay;
      if (Weapons.lockTarget) { const lt = Weapons.lockTarget; const p = Game.project(lt.x, lt.y + (lt.height || 0) + (lt.d.static ? lt.d.height * 0.5 : 1.3 * lt.scale), lt.z); if (p.vis) { ax = p.x; ay = p.y; Weapons.lock = p; } else Weapons.lock = null; }
      else Weapons.lock = null;
      const sc0 = UI.sc(); const mdx0 = In3.mouse.px === undefined ? 640 : (In3.mouse.px - sc0.ox) / sc0.k, mdy0 = In3.mouse.py === undefined ? 360 : (In3.mouse.py - sc0.oy) / sc0.k;
      const cx = Weapons.lock ? Weapons.lock.x : mdx0, cy = Weapons.lock ? Weapons.lock.y : mdy0;
      const inBox = (bx2, by2, bw, bh) => cx >= bx2 - 12 && cx <= bx2 + bw + 12 && cy >= by2 - 12 && cy <= by2 + bh + 12;
      Weapons.sx = cx; Weapons.sy = cy;
      if (Weapons.lock) {
        const s = 26 + Math.sin(UI.frames * 0.2) * 2, lt = Weapons.lockTarget; g.strokeStyle = '#ff5040'; g.lineWidth = 2.5; g.beginPath();
        for (const [dx, dy] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) { g.moveTo(cx + dx * s, cy + dy * s * 0.4); g.lineTo(cx + dx * s, cy + dy * s); g.lineTo(cx + dx * s * 0.4, cy + dy * s); }
        g.stroke(); UI.text(g, lt.name + (lt.dead ? '' : `  ${Math.max(0, Math.ceil(lt.hp))}/${lt.maxHp}`), cx, cy - s - 30, { size: 18, bold: true, align: 'center', col: '#ffd0c0', stroke: 'rgba(20,6,6,.9)', sw: 4 });
        Weapons.gunCdMax = GUN[t.gun].cd;
      } else if (!inBox(x, y, 300, hh) && !inBox(mx, my, 172, 134)) {
        g.strokeStyle = 'rgba(255,255,255,.8)'; g.lineWidth = 2; g.beginPath(); g.arc(cx, cy, 12, 0, TAU); g.stroke(); g.beginPath(); g.moveTo(cx - 20, cy); g.lineTo(cx - 8, cy); g.moveTo(cx + 8, cy); g.lineTo(cx + 20, cy); g.moveTo(cx, cy - 20); g.lineTo(cx, cy - 8); g.moveTo(cx, cy + 8); g.lineTo(cx, cy + 20); g.stroke();
        g.fillStyle = 'rgba(255,255,255,.9)'; g.fillRect(cx - 1.5, cy - 1.5, 3, 3);
      }
      // 冷却环（主炮）——准星压在 HUD 上时不画
      const onHud = (Weapons.lock ? true : !(!inBox(x, y, 300, hh) && !inBox(mx, my, 172, 134)));
      if (!onHud && Weapons.gunCd > 0.01) { g.strokeStyle = 'rgba(255,200,90,.8)'; g.lineWidth = 3; g.beginPath(); g.arc(cx, cy, 17, -Math.PI / 2, -Math.PI / 2 + TAU * (1 - Weapons.gunCd / GUN[t.gun].cd)); g.stroke(); }
      // 速度表（右下角）
      const spd = Math.abs(Tank.speed) * 3.6; const sx = vp.x1 - 26 - 150, sy = tallScr ? vp.y0 + 22 + 134 + 12 : vp.y1 - 22 - 54;
      UI.panelBox(g, sx, sy, 150, 54, { r: 10, bg: 'rgba(10,8,12,.55)', border: Tank.boosting ? 'rgba(150,215,255,.65)' : 'rgba(255,190,120,.22)' });
      UI.text(g, String(Math.round(spd)), sx + 14, sy + 8, { size: 28, bold: true, col: Tank.boosting ? '#cfeaff' : '#fff2d0' }); UI.text(g, Tank.boosting ? '推进中' : 'km/h', sx + 92, sy + 20, { size: 14, bold: !!Tank.boosting, col: Tank.boosting ? '#9fd8ff' : '#c8bca8' });
      UI.bar(g, sx + 14, sy + 42, 122, 4, clamp(spd / 115, 0, 1), Tank.boosting ? '#9fd8ff' : Tank.speed < 0 ? '#ff8040' : '#ffd040');
    }
    // Boss 血条
    const bh = UI.bossHp; if (bh && bh.e && !bh.e.dead && bh.e.hp > 0) {
      const e = bh.e, w = 560, bx = 640 - w / 2, by = vp.y0 + 96;
      UI.panelBox(g, bx - 16, by - 34, w + 32, 74, { r: 10, bg: 'rgba(10,6,8,.72)', border: 'rgba(255,90,70,.55)' });
      UI.text(g, e.name + (e.st.closed ? '（硬化）' : e.st.rage ? '（过载）' : e.st.charging ? '（装填中…）' : ''), bx, by - 28, { size: 22, bold: true, col: '#ffd0c0' });
      UI.text(g, `${Math.max(0, Math.ceil(e.hp))} / ${e.maxHp}`, bx + w, by - 26, { size: 17, align: 'right', col: '#ffe0d0' });
      UI.bar(g, bx, by + 4, w, 14, clamp(e.hp / e.maxHp, 0, 1), e.st.rage ? '#ff5020' : '#e03028');
      if (e.hp / e.maxHp < 0.5) { g.fillStyle = '#ffd040'; g.fillRect(bx + w * 0.5 - 1, by + 2, 2, 18); }
    }
    // 飘字 & 前景
    Num.draw((wx, wy, wz) => { const p = Game.project(wx, wy, wz); return { ctx: g, x: p.x, y: p.y, vis: p.vis && p.d < 200 }; });
  },
});
/* HUD 进度条 */
UI.bar = function (g, x, y, w, h, k, col) {
  k = clamp(k, 0, 1); g.fillStyle = 'rgba(0,0,0,.6)'; g.fillRect(x - 1, y - 1, w + 2, h + 2); g.fillStyle = 'rgba(255,255,255,.1)'; g.fillRect(x, y, w, h);
  const gr = g.createLinearGradient(0, y, 0, y + h); gr.addColorStop(0, col); gr.addColorStop(1, 'rgba(0,0,0,.25)'); g.fillStyle = col; g.fillRect(x, y, w * k, h);
  g.fillStyle = 'rgba(255,255,255,.28)'; g.fillRect(x, y, w * k, Math.max(1, h * 0.3));
};
/* 拍照 */
const Photo = { take() { try { GLR.post(); const a = document.createElement('a'); a.download = 'redwolf3d_' + Date.now() + '.png'; a.href = GLR.canvas.toDataURL('image/png'); a.click(); UI.toastMsg('照片已保存', '查看浏览器下载', '#8fd0ff', 1.8); } catch (e) { ERR.push(e); } } };
function FX_fade(v) { Fx.fade = v; }
/* 物品使用（3D 版） */
async function itemMenu3D() {
  const ids = Object.keys(ITEMS).filter(id => (G.inv[id] || 0) > 0);
  if (!ids.length) { await UI.say('没有道具。'); return null; }
  let cur = 0;
  const i = await UI.menu({ x: 340, y: 130, w: 400, title: '道具', sel: 0, lh: 46, size: 26, dim: true, items: ids.map(id => ({ t: ITEMS[id].n, r: '×' + G.inv[id] })), onSel: s => { cur = s; CR.cur = s; } });
  CR.cur = 0; return i < 0 ? null : ids[i];
}
const CR = { cur: 0 };
function useItem3D(id) {
  const it = ITEMS[id], h = G.hero, t = G.tank, noTank = Game.mode === 'cave';
  if (it.heal) { if (h.hp >= h.mhp) return { ok: 0, msg: '红狼的 HP 是满的。' }; h.hp = Math.min(h.mhp, h.hp + it.heal); Snd.sfx('heal'); G.inv[id]--; return { ok: 1, msg: `使用了${it.n}。HP 恢复了！` }; }
  if (it.sp) { if (noTank) return { ok: 0, msg: '战车不在身边。' }; if (t.sp >= t.msp) return { ok: 0, msg: '装甲片是满的。' }; t.sp = Math.min(t.msp, t.sp + it.sp); Snd.sfx('repair'); G.inv[id]--; return { ok: 1, msg: `使用了${it.n}。装甲片补充完毕！` }; }
  if (it.fix) { if (noTank) return { ok: 0, msg: '战车不在身边。' }; if (!t.brk) return { ok: 0, msg: '主炮没有破损。' }; t.brk = false; Snd.sfx('repair'); G.inv[id]--; return { ok: 1, msg: '用修理工具修好了主炮！' }; }
  return { ok: 0, msg: '现在用不上。' };
}

/* =====================================================================
 *  13B 装备系统：武器库 / 更换 / 强化 / 收集
 * ===================================================================== */
Object.assign(Game, {
  /* 换装 */
  equipWeapon(kind, id) {
    ensureOwned(); if (!haveWeapon(kind, id)) return false;
    const h = G.hero, t = G.tank, d = DB[kind][id];
    if (kind === 'wpn') h.wpn = id; else if (kind === 'arm') h.arm = id;
    else if (kind === 'gun') { t.gun = id; t.ammo = d.m; t.brk = false; }
    else if (kind === 'mg') t.mg = id;
    else if (kind === 'se') { t.se = id; t.seAmmo = d.m; }
    return true;
  },
  /* 强化：消耗金钱 + 强化合金，最高 +4 */
  upgradeWeapon(kind, id) {
    ensureOwned(); if (!haveWeapon(kind, id)) return { ok: 0, msg: '还没有这件装备。' };
    const lv = lvOf(kind, id); if (lv >= WLV_MAX) return { ok: 0, msg: '已经强化到极限了。' };
    const c = upCost(kind, id, lv);
    if (G.gold < c.gold) return { ok: 0, msg: `金钱不够（需要 ${c.gold} G）。` };
    if ((G.inv.alloy || 0) < c.alloy) return { ok: 0, msg: `强化合金不够（需要 ${c.alloy} 个）。怪物会掉落，波布镇杂货店也有售。` };
    G.gold -= c.gold; G.inv.alloy -= c.alloy; G.owned[kind][id].lv = lv + 1;
    if (kind === 'gun' && G.tank.gun === id) { G.tank.brk = false; }
    Snd.sfx('lvup');
    return { ok: 1, msg: `强化成功！${DB[kind][id].n} 升到了 +${lv}。` };
  },
  onWeaponDrop(kind, id) {
    const d = DB[kind][id], r = RAR[d.r || 0];
    const better = (() => {
      try {
        const h = G.hero, t = G.tank; const cur = kind === 'wpn' ? WPN[h.wpn] : kind === 'arm' ? ARM[h.arm] : kind === 'gun' ? GUN[t.gun] : kind === 'mg' ? MG[t.mg] : SE[t.se];
        const cid = kind === 'wpn' ? h.wpn : kind === 'arm' ? h.arm : kind === 'gun' ? t.gun : kind === 'mg' ? t.mg : t.se;
        return atkOf(kind, id) > atkOf(kind, cid) && wBase(kind, d) >= wBase(kind, cur);
      } catch (e) { return false; }
    })();
    UI.toastMsg(`获得武器：${d.n}【${r.n}】`, better ? '比现在装备的更强！按 Tab → 装备 更换' : '按 Tab → 装备 查看 / 更换', r.c, 3.0);
  },
  onWeatherChange(k) {
    const tip = k === 'sand' ? '黄沙漫天，能见度下降' : k === 'storm' ? '雷雨交加，小心驾驶' : k === 'rain' ? '暴雨倾盆，路面湿滑' : k === 'snow' ? '下雪了，注意保暖' : k === 'snowstorm' ? '暴风雪来袭！' : k === 'clear' ? '蓝天白云，视野开阔' : k === 'cloudy' ? '云层渐厚' : k === 'mist' ? '起雾了' : k === 'embers' ? '风中飘着余烬' : '';
    UI.toastMsg('天气变化：' + (Wx.names[k] || k), tip, k === 'storm' || k === 'snowstorm' ? '#b8d0ff' : k === 'sand' ? '#ffc070' : '#d8ecff', 2.6);
  },
  /* 区域天气：进入某地或据点 Boss 战时锁定天气；attach(null) 恢复自动轮换 */
  attach(kind, strength) {
    if (kind) { Wx._lock = true; Wx.set(kind, strength === undefined ? 1 : strength); }
    else { Wx._lock = false; if (!Wx.auto) Wx.auto = 1; Wx.timer = rr(14, 26); this.onWeatherChange(Wx.kind); }
  },
  /* 手动切换天气（1 键）：平滑过渡，保留自动轮换 */
  cycleWeather() {
    const order = ['clear', 'cloudy', 'mist', 'sand', 'rain', 'storm', 'snow', 'snowstorm', 'embers'];
    const i = order.indexOf(Wx.kind), k = order[(i + 1) % order.length];
    Wx._lock = false; Wx.set(k, 1); Wx.auto = 1; Wx.timer = rr(40, 70);
    Game.onWeatherChange(k); Snd.sfx('cur');
  },
  /* 装备界面 */
  equipScreen() {
    ensureOwned();
    return new Promise(res => {
      const slots = SLOTS; let si = 0, idx = 0, top = 0, t = 0, msg = '', msgCol = '#ffe0a0', msgT = 0;
      const rows = 8;
      const ownedList = k => Object.keys(DB[k]).filter(id => haveWeapon(k, id)).sort((a, b) => (DB[k][a].r || 0) - (DB[k][b].r || 0) || wBase(k, DB[k][a]) - wBase(k, DB[k][b]));
      const eqId = k => k === 'wpn' ? G.hero.wpn : k === 'arm' ? G.hero.arm : k === 'gun' ? G.tank.gun : k === 'mg' ? G.tank.mg : G.tank.se;
      const say = (m, c) => { msg = m; msgCol = c || '#ffe0a0'; msgT = 2.2; };
      const fix = () => { const L = ownedList(slots[si][0]); idx = clamp(idx, 0, L.length - 1); if (idx < top) top = idx; if (idx >= top + rows) top = idx - rows + 1; };
      const upgrade = () => {
        const [k] = slots[si], L = ownedList(k), id = L[idx]; if (!id) return;
        const r = Game.upgradeWeapon(k, id); if (r.ok) { say(r.msg, '#9fe6ff'); Fx.white(0.25); } else { Snd.sfx('no'); say(r.msg, '#ff9a80'); }
      };
      const doEquip = () => { const [k] = slots[si], L = ownedList(k), id = L[idx]; if (!id) return; if (eqId(k) === id) { Snd.sfx('no'); return; } Snd.sfx('ok'); Game.equipWeapon(k, id); say(`装备了「${DB[k][id].n}」。`, '#a8e0a0'); };
      let clickR = [];
      const w = {
        modal: true, modalType: 'equip',
        update(dt) { this.t += dt; msgT -= dt; },
        onKey(k) {
          if (k === 'up' || k === 'down') { const L = ownedList(slots[si][0]); if (!L.length) return true; idx = (idx + (k === 'up' ? -1 : 1) + L.length) % L.length; fix(); Snd.sfx('cur'); return true; }
          if (k === 'left' || k === 'right') { si = (si + (k === 'left' ? -1 : 1) + slots.length) % slots.length; idx = 0; top = 0; const L = ownedList(slots[si][0]); const ei = L.indexOf(eqId(slots[si][0])); if (ei >= 0) idx = ei; fix(); Snd.sfx('cur'); return true; }
          if (k === 'a' || k === 'confirm') { doEquip(); return true; }
          if (k === 'upg') { upgrade(); return true; }
          if (k === 'b' || k === 'cancel') { Snd.sfx('cancel'); UI.remove(w); res(); return true; }
          return true;
        },
        onClick(e) {
          const s = UI.sc(), mx = (e.clientX - s.ox) / s.k, my = (e.clientY - s.oy) / s.k;
          for (const r of clickR) if (mx >= r.x && mx <= r.x + r.w && my >= r.y && my <= r.y + r.h) { r.fn(); return true; }
          return true;
        },
        draw(g) {
          t += 0.016;
          UI.dim(g, .66);
          UI.panelBox(g, 56, 34, 1168, 652, { bg: 'rgba(13,10,15,.95)', border: 'rgba(255,190,120,.42)' });
          // 标题栏
          UI.text(g, '装 备', 92, 52, { size: 32, bold: true, col: '#ffd680' });
          UI.text(g, `收集 ${ownedCount()} / ${totalWeapons()}`, 190, 62, { size: 20, col: '#c8c0b0' });
          UI.text(g, `所持金 ${G.gold} G`, 650, 62, { size: 20, align: 'right', col: '#ffd040' });
          UI.text(g, `强化合金 ×${G.inv.alloy || 0}`, 880, 62, { size: 20, align: 'right', col: '#9fe6ff' });
          UI.text(g, `图鉴 ${ownedCount()}/${totalWeapons()}`, 1190, 62, { size: 17, align: 'right', col: '#8f887e' });
          g.fillStyle = 'rgba(255,190,110,.25)'; g.fillRect(84, 100, 1112, 2);
          clickR = [];
          // —— 左列：槽位 ——
          const lx = 84, ly = 118, lw = 248;
          slots.forEach(([k, nm], i) => {
            const y = ly + i * 100, on = i === si, id = eqId(k), d = DB[k][id];
            UI.panelBox(g, lx, y, lw, 88, { r: 10, bg: on ? 'rgba(120,44,30,.55)' : 'rgba(30,24,30,.7)', border: on ? 'rgba(255,190,110,.9)' : 'rgba(255,190,120,.18)' });
            UI.text(g, nm, lx + 16, y + 10, { size: 19, bold: on, col: on ? '#ffe2a0' : '#b8b0a0' });
            UI.text(g, `${ownedList(k).length}/${Object.keys(DB[k]).length}`, lx + lw - 14, y + 12, { size: 16, align: 'right', col: '#8f887e' });
            UI.text(g, d.n, lx + 16, y + 36, { size: 20, bold: true, col: RAR[d.r || 0].c });
            UI.text(g, `+${lvOf(k, id) - 1}　攻 ${atkOf(k, id)}`, lx + 16, y + 61, { size: 15, col: '#d8d0c0' });
            if (on) { UI.text(g, '▶', lx - 22 + Math.sin(t * 7) * 2, y + 30, { size: 22, col: '#ffc860' }); }
            clickR.push({ x: lx, y, w: lw, h: 88, fn: () => { si = i; idx = 0; top = 0; const L = ownedList(slots[si][0]); const ei = L.indexOf(eqId(slots[si][0])); if (ei >= 0) idx = ei; fix(); Snd.sfx('cur'); } });
          });
          // —— 中列：武器列表 ——
          const [k] = slots[si], L = ownedList(k), mx = 356, mw = 408;
          UI.text(g, `${slots[si][1]}　（已拥有 ${L.length} / ${Object.keys(DB[k]).length}）`, mx, 118, { size: 19, col: '#c8c0b0' });
          for (let r = 0; r < rows; r++) {
            const ri = top + r; if (ri >= L.length) break;
            const id = L[ri], d = DB[k][id], y = 148 + r * 52, on = ri === idx, eq = eqId(k) === id;
            UI.roundRect(g, mx, y, mw, 46, 8); g.fillStyle = on ? 'rgba(255,170,80,.18)' : 'rgba(255,255,255,.035)'; g.fill();
            if (on) { g.fillStyle = '#ffc860'; g.fillRect(mx, y, 4, 46); }
            UI.text(g, d.n, mx + 34, y + 9, { size: 22, bold: on, col: RAR[d.r || 0].c });
            UI.text(g, '+' + (lvOf(k, id) - 1), mx + mw - 96, y + 12, { size: 17, align: 'right', col: (lvOf(k, id) > 1) ? '#9fe6ff' : '#7a746a' });
            UI.text(g, String(atkOf(k, id)), mx + mw - 18, y + 9, { size: 21, bold: true, align: 'right', col: '#fff2d0' });
            if (eq) { const nw = UI.tw(g, d.n, 22, true); UI.text(g, '装备中', mx + 34 + nw + 12, y + 15, { size: 13, col: '#8fe08f' }); }
            if (on) UI.text(g, '▶', mx + 10 + Math.sin(t * 7) * 2, y + 11, { size: 18, col: '#ffc860' });
            clickR.push({ x: mx, y, w: mw, h: 46, fn: () => { if (idx === ri) doEquip(); else { idx = ri; fix(); Snd.sfx('cur'); } } });
          }
          if (top > 0) UI.text(g, '▲', mx + mw - 18, 145 - 14, { size: 12, col: '#ffc860' });
          if (top + rows < L.length) UI.text(g, '▼', mx + mw - 18, 148 + rows * 52 - 6, { size: 12, col: '#ffc860' });
          // 未拥有的：小字提示
          const locked = Object.keys(DB[k]).filter(id => !haveWeapon(k, id));
          if (locked.length) { UI.wrap(g, '尚未获得：' + locked.map(id => DB[k][id].n).join('、'), mw, 14).slice(0, 3).forEach((l, i) => UI.text(g, l, mx, 150 + rows * 52 + i * 20, { size: 14, col: '#857d72' })); }
          // —— 右列：详情 ——
          const rx = 792, rw = 408, id = L[idx];
          if (id) {
            const d = DB[k][id], lv = lvOf(k, id), rar = RAR[d.r || 0], eq = eqId(k) === id;
            UI.panelBox(g, rx, 112, rw, 452, { r: 12, bg: 'rgba(24,18,24,.85)', border: rar.c + '88' });
            UI.text(g, rar.n, rx + 22, 128, { size: 17, bold: true, col: rar.c });
            UI.text(g, d.n, rx + 22, 152, { size: 32, bold: true, col: rar.c });
            UI.text(g, `强化 +${lv - 1} / +${WLV_MAX - 1}`, rx + 22, 200, { size: 19, col: '#c8c0b0' });
            // 等级菱形
            for (let i = 0; i < WLV_MAX; i++) { const px = rx + 196 + i * 22, py = 209; g.save(); g.translate(px, py); g.rotate(Math.PI / 4); g.fillStyle = i < lv ? '#ffd040' : 'rgba(255,255,255,.14)'; g.fillRect(-6, -6, 12, 12); g.restore(); }
            g.fillStyle = 'rgba(255,190,110,.18)'; g.fillRect(rx + 22, 232, rw - 44, 1.5);
            // 属性
            const base = wBase(k, d), atk = atkOf(k, id);
            let yy = 244; const line = (a, b, c) => { UI.text(g, a, rx + 22, yy, { size: 19, col: '#a8a098' }); UI.text(g, b, rx + rw - 22, yy, { size: 20, bold: true, align: 'right', col: c || '#fff2d0' }); yy += 30; };
            if (k === 'gun') { line('定位', '单发重炮 · 弹药有限', '#ffd680'); line('攻击力', String(atk)); line('弹药', `${d.m} 发`); line('装填时间', d.cd.toFixed(2) + ' 秒'); line('持续 DPS', String(Math.round(atk * (d.kind === 'salvo' ? d.cnt : 1) / d.cd))); if (d.kind === 'salvo') line('齐射', `${d.cnt} 连发 × ${Math.round(d.a * wlvMul(lv))}`); line('爆炸半径', (d.splash || 3).toFixed(1) + ' m'); if (d.kind === 'rail') line('特性', '贯穿一切目标 · 范围爆炸', '#9fd8ff'); }
            else if (k === 'se') { line('定位', '稀缺爆发 · 追踪齐射', '#ff9a70'); line('单发攻击', String(Math.round(d.a * wlvMul(lv)))); line('齐射', `${d.cnt} 发`); line('携带弹药', `${d.m} 发`); line('追踪性能', d.homing >= 6 ? '极强' : d.homing >= 4 ? '强' : '弱'); line('爆炸半径', (d.splash || 3).toFixed(1) + ' m'); }
            else if (k === 'mg') { line('定位', '无限弹药 · 高射速清杂', '#9fd8ff'); line('单发攻击', String(atk)); line('射速', (1 / d.cd).toFixed(1) + ' 发/秒'); line('DPS', String(Math.round(atk / d.cd))); line('弹药', '无限'); if (d.pierce) line('特性', `贯穿 ${d.pierce} 个目标`, '#9fd8ff'); }
            else if (k === 'wpn') { line('单发攻击', String(Math.round(d.a * wlvMul(lv))) + (d.cnt > 1 ? ` ×${d.cnt}` : '')); line('射速', (1 / d.cd).toFixed(1) + ' 发/秒'); line('DPS', String(Math.round(d.a * wlvMul(lv) * (d.cnt || 1) / d.cd))); if (d.pierce) line('特性', `贯穿 ${d.pierce} 个目标`, '#9fd8ff'); if (d.cnt > 1 && d.spread > 0.1) line('特性', '近距离扇形喷射', '#ffb080'); }
            else { line('防御加成', String(atk)); line('红狼防御', String(G.hero.def + atk), '#a8e0a0'); }
            yy += 4; line('稀有度', rar.n, rar.c);
            // 对比
            const curId = eqId(k);
            if (!eq && DB[k][curId]) { const diff = atk - atkOf(k, curId); UI.text(g, `对比当前「${DB[k][curId].n}」`, rx + 22, yy, { size: 16, col: '#a8a098' }); UI.text(g, (diff >= 0 ? '+' : '') + diff, rx + rw - 22, yy - 2, { size: 22, bold: true, align: 'right', col: diff > 0 ? '#7be07b' : diff < 0 ? '#ff7b6b' : '#ccc' }); yy += 28; }
            // 描述
            UI.wrap(g, d.d, rw - 44, 17).slice(0, 3).forEach((l, i) => UI.text(g, l, rx + 22, 500 + i * 22, { size: 17, col: '#d8d0c0' }));
            // 强化消耗 + 按钮
            const lvMax = lv >= WLV_MAX, c = upCost(k, id, lv);
            const canUp = !lvMax && G.gold >= c.gold && (G.inv.alloy || 0) >= c.alloy;
            const by = 590;
            UI.panelBox(g, rx, by, rw, 56, { r: 10, bg: lvMax ? 'rgba(40,40,40,.6)' : canUp ? 'rgba(30,70,110,.62)' : 'rgba(60,30,30,.5)', border: lvMax ? 'rgba(160,160,160,.35)' : canUp ? 'rgba(120,200,255,.85)' : 'rgba(255,120,100,.4)' });
            if (lvMax) UI.text(g, '已强化到极限', rx + rw / 2, by + 15, { size: 21, bold: true, align: 'center', col: '#c8c8c8' });
            else {
              UI.text(g, `强化至 +${lv}`, rx + 18, by + 14, { size: 21, bold: true, col: canUp ? '#cfeeff' : '#ffb0a0' });
              UI.text(g, `${c.gold} G ＋ 合金 ×${c.alloy}`, rx + rw - 18, by + 17, { size: 18, align: 'right', col: canUp ? '#ffe090' : '#ff9a80' });
            }
            clickR.push({ x: rx, y: by, w: rw, h: 56, fn: upgrade });
            void base;
          } else { UI.text(g, '还没有这类装备。', rx + 22, 140, { size: 22, col: '#a8a098' }); }
          // 底部提示
          UI.text(g, 'W/S 选择　　A/D 切换部位　　Z / 回车 装备　　X 强化　　Tab / Esc 返回', 640, 648, { size: 19, align: 'center', col: '#b8b0a0' });
          if (msgT > 0) { g.globalAlpha = clamp(msgT / 0.3, 0, 1); UI.text(g, msg, 640, 622, { size: 21, bold: true, align: 'center', col: msgCol, stroke: 'rgba(10,6,8,.9)', sw: 5 }); g.globalAlpha = 1; }
        }
      };
      UI.push(w);
    });
  },
});
