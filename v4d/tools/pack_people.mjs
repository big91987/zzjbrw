#!/usr/bin/env node
/* =====================================================================
 *  pack_people.mjs —— 把 CC0 角色资源（Quaternius）压成 src/04q_people_data.js
 *  输入：
 *    assets/people/modular_*.glb              Quaternius Modular Men / Women（T-pose 蒙皮人形）
 *    assets/people/animals_pack_ShibaInu.glb  Quaternius Animals Pack（柴犬，带原版动画）
 *    assets/people/anim_men.json / anim_women.json   tools/retarget_ual.mjs 生成的骨骼重定向动画
 *  输出：window.RW_PEOPLE = { models:{...}, anims:{men, women, dog} }
 *    模型：pos=f32×3(m)  jnt=u8×4  wgt=u8×4(归一化)  idx=u16；法线运行时由屏幕空间导数求得（源模型全部为平面着色）
 *    人形动画：每帧 21 根骨骼的四元数 int16 + 胯部平移 f32×3(m)
 *    柴犬动画：glTF 原通道（bone, 'r'|'t', times f32, values）
 *  用法：node tools/pack_people.mjs
 * ===================================================================== */
import fs from 'fs';
import { fileURLToPath } from 'url';
import { loadGLB, accData } from './glbio.mjs';

const dir = fileURLToPath(new URL('../assets/people/', import.meta.url));
const OUT = fileURLToPath(new URL('../src/04p_people_data.js', import.meta.url));

/* 人形统一骨骼（父骨一定排在子骨之前） */
const CORE21 = ['Root', 'Hips', 'Abdomen', 'Torso', 'Chest', 'Neck', 'Head', 'Shoulder.L', 'UpperArm.L', 'LowerArm.L', 'Hand.L', 'Shoulder.R', 'UpperArm.R', 'LowerArm.R', 'Hand.R', 'UpperLeg.L', 'LowerLeg.L', 'Foot.L', 'UpperLeg.R', 'LowerLeg.R', 'Foot.R'];
const CORE_PAR = { Root: null, Hips: 'Root', Abdomen: 'Hips', Torso: 'Abdomen', Chest: 'Torso', Neck: 'Chest', Head: 'Neck', 'Shoulder.L': 'Chest', 'UpperArm.L': 'Shoulder.L', 'LowerArm.L': 'UpperArm.L', 'Hand.L': 'LowerArm.L', 'Shoulder.R': 'Chest', 'UpperArm.R': 'Shoulder.R', 'LowerArm.R': 'UpperArm.R', 'Hand.R': 'LowerArm.R', 'UpperLeg.L': 'Hips', 'LowerLeg.L': 'UpperLeg.L', 'Foot.L': 'LowerLeg.L', 'UpperLeg.R': 'Hips', 'LowerLeg.R': 'UpperLeg.R', 'Foot.R': 'LowerLeg.R' };
const HUMANS = { adv: 'modular_men_Adventurer.glb', punk: 'modular_men_Punk.glb', farmer: 'modular_men_Farmer.glb', worker: 'modular_men_Worker.glb', casual: 'modular_men_Casual2.glb', wcasual: 'modular_women_Casual.glb', wformal: 'modular_women_Formal.glb' };
const DOG = { dog: 'animals_pack_ShibaInu.glb' };
const DOG_CLIPS = { idle: 'Idle', walk: 'Walk', run: 'Gallop', attack: 'Attack', idle2: 'Idle_2' };
const HUMAN_CLIPS = { idle: 'Idle_Loop', walk: 'Walk_Loop', run: 'Jog_Fwd_Loop', sprint: 'Sprint_Loop', talk: 'Idle_Talking_Loop', dance: 'Dance_Loop', aim: 'Pistol_Idle_Loop', shoot: 'Pistol_Shoot' };

const qmul = (a, b) => [a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1], a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0], a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3], a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2]];
const qnorm = a => { const l = Math.hypot(a[0], a[1], a[2], a[3]) || 1; return [a[0] / l, a[1] / l, a[2] / l, a[3] / l]; };
const qrot = (q, v) => { const p = [v[0], v[1], v[2], 0]; const r = qmul(qmul(q, p), [-q[0], -q[1], -q[2], q[3]]); return [r[0], r[1], r[2]]; };
const specOf = name => {
  if (/^Eye/i.test(name) || /Eye_/.test(name)) return 0.5;
  if (/Gold|Earrings|^Metal|Metal_Dark|Visor|Blade/.test(name)) return 0.78;
  if (/Hair|Moustache|Eyebrows/.test(name)) return 0.3;
  if (/Skin/.test(name)) return 0.24;
  if (/Black|Nose/.test(name)) return 0.34;
  if (/Main|Main_Light/.test(name)) return 0.14;      // 柴犬毛色
  return 0.15;
};

/* 4x4（列主序）小工具：打包时用 glTF 原始节点层级算出绑定姿态的关节世界矩阵 */
function matFromTRS(t, r, sc) { const [x, y, z, w] = r; const x2 = x + x, y2 = y + y, z2 = z + z; const xx = x * x2, xy = x * y2, xz = x * z2, yy = y * y2, yz = y * z2, zz = z * z2, wx = w * x2, wy = w * y2, wz = w * z2; return [(1 - (yy + zz)) * sc[0], (xy + wz) * sc[0], (xz - wy) * sc[0], 0, (xy - wz) * sc[1], (1 - (xx + zz)) * sc[1], (yz + wx) * sc[1], 0, (xz + wy) * sc[2], (yz - wx) * sc[2], (1 - (xx + yy)) * sc[2], 0, t[0], t[1], t[2], 1]; }
function mmul(a, b) { const o = new Array(16).fill(0); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) { let s = 0; for (let k = 0; k < 4; k++) s += a[k * 4 + r] * b[c * 4 + k]; o[c * 4 + r] = s; } return o; }
function mpt(m, p) { return [m[0] * p[0] + m[4] * p[1] + m[8] * p[2] + m[12], m[1] * p[0] + m[5] * p[1] + m[9] * p[2] + m[13], m[2] * p[0] + m[6] * p[1] + m[10] * p[2] + m[14]]; }
function mquat(m) { // 旋转矩阵（可能带统一缩放）→ 单位四元数
  let [m00, m10, m20, , m01, m11, m21, , m02, m12, m22] = m; const sx = Math.hypot(m00, m10, m20) || 1, sy = Math.hypot(m01, m11, m21) || 1, sz = Math.hypot(m02, m12, m22) || 1; const s = (sx + sy + sz) / 3 || 1; m00 /= s; m10 /= s; m20 /= s; m01 /= s; m11 /= s; m21 /= s; m02 /= s; m12 /= s; m22 /= s;
  const tr = m00 + m11 + m22; let x, y, z, w;
  if (tr > 0) { const S = Math.sqrt(tr + 1) * 2; w = 0.25 * S; x = (m21 - m12) / S; y = (m02 - m20) / S; z = (m10 - m01) / S; }
  else if (m00 > m11 && m00 > m22) { const S = Math.sqrt(1 + m00 - m11 - m22) * 2; w = (m21 - m12) / S; x = 0.25 * S; y = (m01 + m10) / S; z = (m02 + m20) / S; }
  else if (m11 > m22) { const S = Math.sqrt(1 + m11 - m00 - m22) * 2; w = (m02 - m20) / S; x = (m01 + m10) / S; y = 0.25 * S; z = (m12 + m21) / S; }
  else { const S = Math.sqrt(1 + m22 - m00 - m11) * 2; w = (m10 - m01) / S; x = (m02 + m20) / S; y = (m12 + m21) / S; z = 0.25 * S; }
  const q = qnorm([x, y, z, w]); return q[3] < 0 ? q.map(v => -v) : q;
}
function invRigid(m) { // 仅旋转+平移的逆（列主序）
  const R = [m[0], m[1], m[2], m[4], m[5], m[6], m[8], m[9], m[10]]; const sx = Math.hypot(R[0], R[1], R[2]) || 1, sy = Math.hypot(R[3], R[4], R[5]) || 1, sz = Math.hypot(R[6], R[7], R[8]) || 1; const s = (sx + sy + sz) / 3 || 1; const r = R.map(v => v / s); // 正交化后转置
  const t = [m[12], m[13], m[14]]; const it = [-(r[0] * t[0] + r[1] * t[1] + r[2] * t[2]), -(r[3] * t[0] + r[4] * t[1] + r[5] * t[2]), -(r[6] * t[0] + r[7] * t[1] + r[8] * t[2])];
  return [r[0], r[3], r[6], 0, r[1], r[4], r[7], 0, r[2], r[5], r[8], 0, it[0], it[1], it[2], 1];
}
/* 绑定姿态下 world * IBM 应≈ 单位阵（打包自检） */
function fkCheck(bones, parent, restT, restR, ibm) {
  const n = bones.length; let maxErr = 0; const W = [];
  for (let b = 0; b < n; b++) {
    const r = restR.slice(b * 4, b * 4 + 4), t = restT.slice(b * 3, b * 3 + 3); const L = matFromTRS(t, r, [1, 1, 1]);
    if (parent[b] < 0) W[b] = L; else W[b] = mmul(W[parent[b]], L);
    const I = ibm.slice(b * 16, b * 16 + 16), M = mmul(W[b], I);
    for (let k = 0; k < 16; k++) maxErr = Math.max(maxErr, Math.abs(M[k] - (k % 5 === 0 ? 1 : 0)));
  }
  return maxErr;
}

/* ---------- 模型：烘焙绑定姿态（世界米制）→ 精简骨架 + 静态 IBM ---------- */
const CM = 100; // glTF 局部单位 → 米（骨架外层节点 scale=100）
function packModel(file, human) {
  const g = loadGLB(dir + file); const { j } = g; const bin = g.bin;
  const skin = j.skins[0]; const skinNames = skin.joints.map(i => j.nodes[i].name);
  const parentNode = {}; j.nodes.forEach((n, i) => (n.children || []).forEach(c => parentNode[c] = i));
  // glTF 世界矩阵
  const nodeW = {}; const getW = i => nodeW[i] || (nodeW[i] = parentNode[i] === undefined ? matFromTRS(j.nodes[i].translation || [0, 0, 0], j.nodes[i].rotation || [0, 0, 0, 1], j.nodes[i].scale || [1, 1, 1]) : mmul(getW(parentNode[i]), matFromTRS(j.nodes[i].translation || [0, 0, 0], j.nodes[i].rotation || [0, 0, 0, 1], j.nodes[i].scale || [1, 1, 1])));
  const ibmRaw = accData(g, skin.inverseBindMatrices);
  // 原 skin 的「世界 × IBM」蒙皮矩阵（位置烘焙用）
  const skinM = skin.joints.map((ni, k) => mmul(getW(ni), Array.from(ibmRaw.data.slice(k * 16, k * 16 + 16))));
  let bones, parent, nodeOfBone, remapJ;
  if (human) {
    bones = CORE21.slice();
    nodeOfBone = bones.map(bn => j.nodes.findIndex(n => n.name === bn));
    // 父骨以 GLB 实际层级为准（女性模型的 UpperLeg.L/R 挂在 Root 下而不是 Hips 下；CORE_PAR 是通用标准骨架的约定）
    parent = nodeOfBone.map(ni => { let p = parentNode[ni]; while (p !== undefined && !CORE21.includes(j.nodes[p].name)) p = parentNode[p]; if (p === undefined) return -1; const idx = CORE21.indexOf(j.nodes[p].name); if (idx >= bones.indexOf(j.nodes[ni].name)) { console.warn('  !! parent order', j.nodes[ni].name, '->', j.nodes[p].name); } return idx; });
    for (const [b, nm] of bones.entries()) { const std = CORE_PAR[nm] === null ? -1 : bones.indexOf(CORE_PAR[nm]); if (std !== parent[b]) console.log('  note: ' + file + ' ' + nm + ' parent is ' + (parent[b] < 0 ? 'none' : bones[parent[b]]) + ' (CORE_PAR says ' + (std < 0 ? 'none' : bones[std]) + ')'); }
    remapJ = skin.joints.map(ni => {
      const nm = j.nodes[ni].name; if (CORE21.includes(nm)) return CORE21.indexOf(nm);
      let p = parentNode[ni]; while (p !== undefined) { const pn = j.nodes[p].name; if (CORE21.includes(pn)) return CORE21.indexOf(pn); p = parentNode[p]; }
      return 0;
    });
  } else {
    bones = skinNames.slice(); nodeOfBone = skin.joints.slice();
    parent = skin.joints.map(ni => { let p = parentNode[ni]; while (p !== undefined && !skin.joints.includes(p)) p = parentNode[p]; return p === undefined ? -1 : skin.joints.indexOf(p); });
    remapJ = skin.joints.map((_, k) => k);
  }
  const nB = bones.length;
  // 骨架外层（CharacterArmature / AnimalArmature 等）的旋转，折进根骨
  const armChain = []; { let p = parentNode[nodeOfBone[0]]; while (p !== undefined) { armChain.unshift(p); p = parentNode[p]; } }
  let armR = [0, 0, 0, 1]; for (const a of armChain) armR = qnorm(qmul(armR, j.nodes[a].rotation || [0, 0, 0, 1]));
  // 局部 rest（厘米）：根骨 = armR × 自身局部；其余 = glTF 节点局部
  const restT = new Float32Array(nB * 3), restR = new Float32Array(nB * 4), ibm = new Float32Array(nB * 16);
  const fk = new Array(nB);
  for (let b = 0; b < nB; b++) {
    const n = j.nodes[nodeOfBone[b]]; const t = n.translation || [0, 0, 0]; let r = qnorm(n.rotation || [0, 0, 0, 1]);
    if (b === 0 || parent[b] < 0) { const t2 = qrot(armR, t); restT[b * 3] = t2[0] * CM; restT[b * 3 + 1] = t2[1] * CM; restT[b * 3 + 2] = t2[2] * CM; r = qnorm(qmul(armR, r)); }
    else { restT[b * 3] = t[0] * CM; restT[b * 3 + 1] = t[1] * CM; restT[b * 3 + 2] = t[2] * CM; }
    restR.set(r, b * 4);
    const L = matFromTRS([restT[b * 3], restT[b * 3 + 1], restT[b * 3 + 2]], r, [1, 1, 1]);
    fk[b] = parent[b] < 0 ? L : mmul(fk[parent[b]], L);
    ibm.set(invRigid(fk[b]), b * 16);
  }
  // 女性 GLB 的 UpperLeg 挂在 Root 下：统一改挂到 Hips（与男性骨架、重定向动画一致），
  // 用新层级重新表达局部 rest；世界绑定姿态不变 → IBM 不变（下面的 fkCheck 会校验）
  if (human) {
    const hips = CORE21.indexOf('Hips');
    for (const nm of ['UpperLeg.L', 'UpperLeg.R']) {
      const b = CORE21.indexOf(nm); if (b < 0 || parent[b] === hips) continue;
      const Lp = mmul(invRigid(fk[hips]), fk[b]); const r = mquat(Lp);
      parent[b] = hips; restT[b * 3] = Lp[12]; restT[b * 3 + 1] = Lp[13]; restT[b * 3 + 2] = Lp[14]; restR.set(r, b * 4);
    }
  }
  // 顶点流：烘焙后按（位置 + 蒙皮权重）焊接（源模型是平面着色，法线在着色器里用屏幕导数求）
  // 顶点 float 布局：x,y,z(米), slot(材质槽), spec；字节布局 jw：j0..j3, w0..w3
  const pos = [], jw = [], idx = [], prims = [], mats = [];
  for (let ni = 0; ni < j.nodes.length; ni++) {
    const n = j.nodes[ni]; if (n.mesh === undefined || /Backpack/i.test(n.name || '')) continue;
    for (const p of j.meshes[n.mesh].primitives) {
      const mat = j.materials[p.material]; const bc = mat.pbrMetallicRoughness.baseColorFactor || [0.8, 0.8, 0.8, 1];
      const slot = mats.length; mats.push([mat.name, +bc[0].toFixed(4), +bc[1].toFixed(4), +bc[2].toFixed(4), specOf(mat.name)]);
      const P = accData(g, p.attributes.POSITION), J = accData(g, p.attributes.JOINTS_0), W = accData(g, p.attributes.WEIGHTS_0), I = accData(g, p.indices);
      const map = new Map(); const remap = new Int32Array(P.count);
      for (let v = 0; v < P.count; v++) {
        const acc = new Map(); let pwx = 0, pwy = 0, pwz = 0, wsum = 0;
        for (let k = 0; k < 4; k++) { const w = W.data[v * 4 + k]; if (w <= 1e-5) continue; const sj = J.data[v * 4 + k]; const cj = remapJ[sj]; acc.set(cj, (acc.get(cj) || 0) + w); const pw = mpt(skinM[sj], [P.data[v * 3], P.data[v * 3 + 1], P.data[v * 3 + 2]]); pwx += pw[0] * w; pwy += pw[1] * w; pwz += pw[2] * w; wsum += w; }
        pwx /= wsum || 1; pwy /= wsum || 1; pwz /= wsum || 1;
        let top = [...acc.entries()].sort((a, b) => b[1] - a[1]).slice(0, 4); const sum = top.reduce((a, b) => a + b[1], 0) || 1;
        top = top.map(e => [e[0], e[1] / sum]).sort((a, b) => a[0] - b[0]);
        const w8 = top.map(e => Math.round(e[1] * 255)); w8[0] += 255 - w8.reduce((a, b) => a + b, 0);
        const jj = [0, 1, 2, 3].map(k => top[k] ? top[k][0] : 0), ww = [0, 1, 2, 3].map(k => w8[k] || 0);
        const px = [Math.round(pwx * 10000), Math.round(pwy * 10000), Math.round(pwz * 10000)];
        const key = jj.join(',') + '|' + ww.join(',') + '|' + px.join(',');
        let id = map.get(key);
        if (id === undefined) { id = pos.length / 5; map.set(key, id); pos.push(pwx, pwy, pwz, slot, mats[slot][4]); jw.push(jj[0], jj[1], jj[2], jj[3], ww[0], ww[1], ww[2], ww[3]); }
        remap[v] = id;
      }
      const i0 = idx.length;
      for (let t = 0; t < I.count; t += 3) { const a = remap[I.data[t]], b = remap[I.data[t + 1]], c = remap[I.data[t + 2]]; if (a === b || b === c || a === c) continue; idx.push(a, b, c); }
      if (idx.length > i0) prims.push([slot, i0, idx.length - i0]);
    }
  }
  const err = fkCheck(bones, parent, restT, restR, ibm);
  let bb = [1e9, 1e9, 1e9, -1e9, -1e9, -1e9]; for (let i = 0; i < pos.length; i += 5) for (let k = 0; k < 3; k++) { bb[k] = Math.min(bb[k], pos[i + k]); bb[k + 3] = Math.max(bb[k + 3], pos[i + k]); }
  console.log('  ' + file.padEnd(32), 'bones', nB, 'verts', pos.length / 5, 'tris', idx.length / 3, 'mats', mats.length, 'bindErr', err.toFixed(4), 'bounds', bb.map(v => +v.toFixed(2)).join(' '));
  if (err > 0.05) console.warn('  !! bind check failed for', file);
  return { bones, parent, restT: Array.from(restT), restR: Array.from(restR), ibm: Array.from(ibm), pos, jw, idx, prims, mats, armR };
}

/* ---------- 统一动画格式：{dur, fps, nF, loop, tb(平移骨索引), rot:int16[nF*nb*4], tr:f32[nF*3]} ---------- */
function packHumanAnims(jsonFile, nb, parent) {
  const rt = JSON.parse(fs.readFileSync(dir + jsonFile, 'utf8')); const out = {};
  for (const [key, cn] of Object.entries(HUMAN_CLIPS)) {
    const c = rt[cn]; if (!c) { console.warn('missing clip', cn); continue; }
    const nF = c.nF, loop = !/Pistol_Shoot/.test(cn) ? 1 : 0;
    const rot = new Int16Array(nF * nb * 4); const tr = new Float32Array(nF * 3);
    for (let b = 0; b < nb; b++) {
      const q = c.bones[CORE21[b]];
      for (let f = 0; f < nF; f++) {
        const s = (f * nb + b) * 4;
        if (!q || !Array.isArray(q[0])) { rot[s + 3] = 32767; continue; }
        for (let k = 0; k < 4; k++) rot[s + k] = Math.max(-32767, Math.min(32767, Math.round(q[f][k] * 32767)));
      }
    }
    for (let f = 0; f < nF; f++) for (let k = 0; k < 3; k++) tr[f * 3 + k] = c.bones.hipsT[f][k] * CM;
    out[key] = { dur: +c.dur.toFixed(4), fps: c.fps, nF, loop, tb: 1, rot, tr, parent: parent || CORE21.map(b => CORE_PAR[b] === null ? -1 : CORE21.indexOf(CORE_PAR[b])) };
  }
  return out;
}
const qslerp = (a, b, t) => { let d = a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3]; let bb = b; if (d < 0) { d = -d; bb = b.map(v => -v); } if (d > 0.9995) return qnorm([a[0] + (bb[0] - a[0]) * t, a[1] + (bb[1] - a[1]) * t, a[2] + (bb[2] - a[2]) * t, a[3] + (bb[3] - a[3]) * t]); const th = Math.acos(Math.min(1, d)), sn = Math.sin(th), w1 = Math.sin((1 - t) * th) / sn, w2 = Math.sin(t * th) / sn; return [a[0] * w1 + bb[0] * w2, a[1] * w1 + bb[1] * w2, a[2] * w1 + bb[2] * w2, a[3] * w1 + bb[3] * w2]; };
let armRdog = [0, 0, 0, 1];
/* ---------- 柴犬：原版 glTF 动画通道 → 30fps 烘焙成统一格式 ---------- */
function packDogAnims(file, restR, restT) {
  const g = loadGLB(dir + file); const { j } = g; const skin = j.skins[0]; const nb = skin.joints.length; const out = {}; const fps = 30;
  for (const key in DOG_CLIPS) {
    const cn = DOG_CLIPS[key]; const a = j.animations.find(x => x.name === cn || x.name.endsWith('|' + cn)); if (!a) { console.warn('dog clip missing', cn); continue; }
    const rot = {}, trn = {}; let dur = 0;
    for (const c of a.channels) {
      const bi = skin.joints.indexOf(c.target.node); if (bi < 0) continue; const path = c.target.path; if (path !== 'rotation' && path !== 'translation') continue;
      const s = a.samplers[c.sampler]; const tin = accData(g, s.input), vout = accData(g, s.output); const n = tin.count; dur = Math.max(dur, tin.data[n - 1]);
      const times = Array.from(tin.data); const vals = [];
      for (let i = 0; i < n; i++) { if (path === 'rotation') vals.push(qnorm([vout.data[i * 4], vout.data[i * 4 + 1], vout.data[i * 4 + 2], vout.data[i * 4 + 3]])); else vals.push([vout.data[i * 3], vout.data[i * 3 + 1], vout.data[i * 3 + 2]]); }
      if (path === 'rotation') rot[bi] = { times, vals }; else if (bi === 0) trn[0] = { times, vals };
    }
    const nF = Math.round(dur * fps) + 1; const R = new Int16Array(nF * nb * 4), T = new Float32Array(nF * 3);
    const smp = (ch, t) => { const tt = ch.times; if (t <= tt[0]) return ch.vals[0]; if (t >= tt[tt.length - 1]) return ch.vals[ch.vals.length - 1]; let lo = 0, hi = tt.length - 1; while (hi - lo > 1) { const m = (lo + hi) >> 1; if (tt[m] <= t) lo = m; else hi = m; } const k = (t - tt[lo]) / ((tt[hi] - tt[lo]) || 1); if (ch.vals[0].length === 4) return qslerp(ch.vals[lo], ch.vals[hi], k); return ch.vals[lo].map((v, i) => v + (ch.vals[hi][i] - v) * k); };
    for (let f = 0; f < nF; f++) {
      const t = Math.min(dur, f / fps);
      for (let b = 0; b < nb; b++) {
        let q = rot[b] ? smp(rot[b], t) : [restR[b * 4], restR[b * 4 + 1], restR[b * 4 + 2], restR[b * 4 + 3]];
        if (b === 0 && rot[0]) q = qnorm(qmul(armRdog, q));
        for (let k = 0; k < 4; k++) R[(f * nb + b) * 4 + k] = Math.max(-32767, Math.min(32767, Math.round(q[k] * 32767)));
      }
      const p = trn[0] ? smp(trn[0], t) : [0, 0, 0]; const pw = qrot(armRdog, p); T[f * 3] = pw[0] * CM; T[f * 3 + 1] = pw[1] * CM; T[f * 3 + 2] = pw[2] * CM;
      void restT;
    }
    out[key] = { dur: +dur.toFixed(4), fps, nF, loop: 1, tb: 0, rot: R, tr: T };
  }
  return out;
}

const b64 = a => Buffer.from(a.buffer, a.byteOffset, a.byteLength).toString('base64');
function encModel(m) {
  return '{bones:' + JSON.stringify(m.bones) + ',parent:' + JSON.stringify(m.parent) + ',restT:"' + b64(new Float32Array(m.restT)) + '",restR:"' + b64(new Float32Array(m.restR)) + '",ibm:"' + b64(new Float32Array(m.ibm)) + '",pos:"' + b64(new Float32Array(m.pos)) + '",jw:"' + b64(new Uint8Array(m.jw)) + '",idx:"' + b64(new Uint16Array(m.idx)) + '",mats:' + JSON.stringify(m.mats) + ',prims:' + JSON.stringify(m.prims) + '}';
}
function encAnims(an) {
  const parts = [];
  for (const k in an) { const c = an[k]; parts.push(JSON.stringify(k) + ':{dur:' + c.dur + ',fps:' + c.fps + ',nF:' + c.nF + ',loop:' + c.loop + ',tb:' + c.tb + ',par:' + JSON.stringify(c.parent || null) + ',rot:"' + b64(c.rot) + '",tr:"' + b64(c.tr) + '"}'); }
  return '{' + parts.join(',') + '}';
}

const models = {};
for (const name in HUMANS) models[name] = packModel(HUMANS[name], true);
let dogModel = null;
for (const name in DOG) { const m = packModel(DOG[name], false); models[name] = m; dogModel = m; armRdog = m.armR; }
const NB_HUMAN = CORE21.length;
const anims = { men: packHumanAnims('anim_men.json', NB_HUMAN, models.adv.parent), women: packHumanAnims('anim_women.json', NB_HUMAN, models.wcasual.parent), dog: packDogAnims(DOG.dog, dogModel.restR, dogModel.restT) };

const js = '/* 自动生成，请勿手改：node tools/pack_people.mjs\n * 3D 角色与动作资源：Quaternius（CC0 1.0）— Modular Men / Modular Women / Animals Pack / Universal Animation Library\n * 骨骼重定向工具见 tools/retarget_ual.mjs */\nwindow.RW_PEOPLE={"models":{' + Object.keys(models).map(k => k + ':' + encModel(models[k])).join(',') + '},"anims":{men:' + encAnims(anims.men) + ',women:' + encAnims(anims.women) + ',dog:' + encAnims(anims.dog) + '}};\n';
fs.writeFileSync(OUT, js);
console.log('anims: men', Object.keys(anims.men).join(','), '| women', Object.keys(anims.women).length, '| dog', Object.keys(anims.dog).join(','));
console.log('wrote', OUT, fs.statSync(OUT).size, 'bytes');
