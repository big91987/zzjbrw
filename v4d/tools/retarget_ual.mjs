// Retarget Quaternius UAL animations (y-up, UE-style names) onto Quaternius modular character skeleton.
import fs from 'fs';
import { loadGLB, accData, qmul, qconj, qnorm, qrot } from './glbio.mjs';

const U2M = { pelvis: 'Hips', spine_01: 'Abdomen', spine_02: 'Torso', spine_03: 'Chest', neck_01: 'Neck', Head: 'Head',
  clavicle_l: 'Shoulder.L', upperarm_l: 'UpperArm.L', lowerarm_l: 'LowerArm.L', hand_l: 'Hand.L',
  clavicle_r: 'Shoulder.R', upperarm_r: 'UpperArm.R', lowerarm_r: 'LowerArm.R', hand_r: 'Hand.R',
  thigh_l: 'UpperLeg.L', calf_l: 'LowerLeg.L', foot_l: 'Foot.L', thigh_r: 'UpperLeg.R', calf_r: 'LowerLeg.R', foot_r: 'Foot.R' };
const qslerp = (a, b, t) => { let d = a[0]*b[0]+a[1]*b[1]+a[2]*b[2]+a[3]*b[3]; if (d < 0) { b = b.map(v => -v); d = -d; } if (d > 0.9995) return qnorm(a.map((v, i) => v + (b[i] - v) * t)); const th = Math.acos(d), s = Math.sin(th); const w1 = Math.sin((1 - t) * th) / s, w2 = Math.sin(t * th) / s; return a.map((v, i) => v * w1 + b[i] * w2); };
const qAxis = (ax, ang) => { const s = Math.sin(ang / 2); return [ax[0] * s, ax[1] * s, ax[2] * s, Math.cos(ang / 2)]; };

export function buildRest(j) {
  const parent = {}; j.nodes.forEach((n, i) => (n.children || []).forEach(c => parent[c] = i));
  const byName = {}; j.nodes.forEach((n, i) => byName[n.name] = i);
  return { parent, byName };
}
function makeFK(j) {
  const { parent, byName } = buildRest(j);
  const restLocal = j.nodes.map(n => ({ t: n.translation || [0, 0, 0], r: qnorm(n.rotation || [0, 0, 0, 1]), s: n.scale || [1, 1, 1] }));
  return { parent, byName, restLocal };
}
function fkWorld(fk, locals) {
  // returns world pos & rot per node
  const { parent } = fk; const memo = {};
  const W = i => { if (memo[i]) return memo[i]; const n = fk.restLocal[i], L = locals[i] || n; let p = { t: [0, 0, 0], r: [0, 0, 0, 1], s: [1, 1, 1] }; if (parent[i] !== undefined) p = W(parent[i]); const rt = qrot(p.r, [L.t[0] * p.s[0], L.t[1] * p.s[1], L.t[2] * p.s[2]]); const o = { t: [p.t[0] + rt[0], p.t[1] + rt[1], p.t[2] + rt[2]], r: qnorm(qmul(p.r, L.r)), s: [p.s[0] * L.s[0], p.s[1] * L.s[1], p.s[2] * L.s[2]] }; memo[i] = o; return o; };
  return W;
}
export function retarget(ualPath, charPath, clipNames, opt = {}) {
  const gu = loadGLB(ualPath), gc = loadGLB(charPath);
  const ju = gu.j, jc = gc.j; const fu = makeFK(ju), fc = makeFK(jc);
  const uRest = fkWorld(fu, {}), cRest = fkWorld(fc, {});
  const out = {};
  // rest world for mapped modular bones (rotation only)
  const mRestW = {}; for (const u in U2M) { const mi = fc.byName[U2M[u]]; mRestW[U2M[u]] = cRest(mi).r; }
  // unified skeleton order for modular: parents chain in modular for mapped bones
  const mParent = {}; for (const u in U2M) { const mi = fc.byName[U2M[u]]; let p = fc.parent[mi]; while (p !== undefined && !Object.values(U2M).includes(jc.nodes[p].name)) p = fc.parent[p]; mParent[U2M[u]] = p === undefined ? null : jc.nodes[p].name; }
  // 女性模块化骨架的 UpperLeg 挂在 Root 下（男性挂在 Hips 下）：统一按「Hips → UpperLeg」重定向，胯部位移才能带动双腿
  for (const k of ['UpperLeg.L', 'UpperLeg.R']) if (mParent[k] !== 'Hips') mParent[k] = 'Hips';
  const hipsIdx = fc.byName['Hips']; const cRoot = cRest(hipsIdx); // rest world pos of Hips
  const rootIdx = fc.byName['Root']; const rootW = cRest(rootIdx);
  // scale factor for translation: modular legs / ual legs
  const kLeg = (cRest(fc.byName['Hips']).t[1] - 0.05) / (uRest(fu.byName['pelvis']).t[1] - 0.05);
  const uPelvisIdx = fu.byName['pelvis'];
  const FPS = opt.fps || 30;
  for (const cn of clipNames) {
    const anim = ju.animations.find(a => a.name === cn); if (!anim) { console.warn('missing clip', cn); continue; }
    // collect channels: node -> path -> {times, values}
    const ch = {};
    let tmax = 0;
    for (const c of anim.channels) { const nm = ju.nodes[c.target.node].name; if (!(nm in U2M) && nm !== 'root') continue; const s = anim.samplers[c.sampler]; const inp = accData(gu, s.input), outp = accData(gu, s.output); ch[nm] = ch[nm] || {}; ch[nm][c.target.path] = { t: inp.data, v: outp.data, n: outp.n, interp: s.interpolation || 'LINEAR' }; tmax = Math.max(tmax, inp.data[inp.data.length - 1]); }
    const dur = tmax; const nF = Math.round(dur * FPS) + 1;
    const sampler = (c, time) => { const tt = c.t, n = tt.length; if (time <= tt[0]) return Array.from(c.v.slice(0, c.n)); if (time >= tt[n - 1]) return Array.from(c.v.slice((n - 1) * c.n, n * c.n)); let lo = 0, hi = n - 1; while (hi - lo > 1) { const mid = (lo + hi) >> 1; if (tt[mid] <= time) lo = mid; else hi = mid; } const t = (time - tt[lo]) / ((tt[hi] - tt[lo]) || 1); const a = Array.from(c.v.slice(lo * c.n, lo * c.n + c.n)), b = Array.from(c.v.slice(hi * c.n, hi * c.n + c.n)); if (c.n === 4) return qslerp(a, b, t); return a.map((v, i) => v + (b[i] - v) * t); };
    const bones = {}; for (const u in U2M) { const m = U2M[u]; bones[m] = []; if (m === 'Hips') bones.hipsT = []; }
    const uRestRot = {}, uRestPos = {}; for (const u in U2M) { uRestRot[u] = uRest(fu.byName[u]).r; uRestPos[u] = uRest(fu.byName[u]).t; }
    for (let f = 0; f < nF; f++) {
      const time = Math.min(dur, f / FPS);
      // UAL animated locals
      const localsU = {}; const idxU = {};
      for (const nm in ch) { const node = fu.byName[nm]; if (node === undefined) continue; const r = ch[nm].rotation ? sampler(ch[nm].rotation, time) : null; const tt = ch[nm].translation ? sampler(ch[nm].translation, time) : null; const base = fu.restLocal[node]; localsU[nm] = { t: tt || base.t, r: r ? qnorm(r) : base.r, s: base.s }; idxU[nm] = node; }
      // also need root chain: root rest
      const wU = fkWorld(fu, Object.fromEntries(Object.entries(localsU).map(([nm, l]) => [fu.byName[nm], l])));
      // world delta per UAL bone
      const D = {}; for (const u in U2M) { const wi = uRestRot[u]; D[U2M[u]] = qnorm(qmul(wU(fu.byName[u]).r, qconj(wi))); }
      // modular new world rotations
      const wNew = {}; for (const m in mRestW) { const p = mParent[m]; wNew[m] = qnorm(qmul(D[m], mRestW[m])); }
      // local rotations: local = conj(worldOfParent) * wNew ; parent = nearest mapped ancestor (Root's world rot is identity)
      for (const m in mRestW) { const p = mParent[m]; const pw = p ? wNew[p] : rootW.r; bones[m].push(qnorm(qmul(qconj(pw), wNew[m]))); }
      // hips translation
      const pel = wU(uPelvisIdx).t; const d = [pel[0] - uRestPos['pelvis'][0], pel[1] - uRestPos['pelvis'][1], pel[2] - uRestPos['pelvis'][2]];
      const nw = [cRoot.t[0] + d[0] * kLeg, cRoot.t[1] + d[1] * kLeg, cRoot.t[2] + d[2] * kLeg];
      const dr = qrot(qconj(rootW.r), [nw[0] - rootW.t[0], nw[1] - rootW.t[1], nw[2] - rootW.t[2]]);
      bones.hipsT.push([dr[0] / rootW.s[0], dr[1] / rootW.s[1], dr[2] / rootW.s[2]]);
    }
    out[cn] = { dur, fps: FPS, nF, bones, parent: mParent, restLocal: Object.fromEntries(Object.keys(mRestW).map(m => [m, (fc.restLocal[fc.byName[m]].r)])), restHips: fc.restLocal[hipsIdx].t };
  }
  return out;
}
import { fileURLToPath } from 'url';
if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) {
  const base = new URL('../assets/people/', import.meta.url).pathname;
  const clips = ['Idle_Loop', 'Walk_Loop', 'Jog_Fwd_Loop', 'Sprint_Loop', 'Idle_Talking_Loop', 'Dance_Loop', 'Pistol_Idle_Loop', 'Pistol_Shoot'];
  const men = retarget(base + 'UAL1_Standard.glb', base + 'modular_men_Adventurer.glb', clips);
  fs.writeFileSync(base + 'anim_men.json', JSON.stringify(men));
  const women = retarget(base + 'UAL1_Standard.glb', base + 'modular_women_Casual.glb', clips);
  fs.writeFileSync(base + 'anim_women.json', JSON.stringify(women));
  console.log('retargeted clips:', clips.join(', '), '-> anim_men.json / anim_women.json');
}
