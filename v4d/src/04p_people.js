/* =====================================================================
 *  04p 角色系统：CC0 真实骨骼角色（Quaternius）
 *      - 数据：src/04p_people_data.js（由 tools/pack_people.mjs 从 GLB 打包）
 *      - 渲染：专属「蒙皮 + 平面着色」着色器：顶点按 4 骨骼蒙皮，片元复用主 litFS
 *              （平面法线用屏幕空间导数求得），阴影通道同样蒙皮
 *      - 动画：30fps 采样四元数（int16）+ 胯部位移；8 个人形动作（重定向自 UAL）与柴犬 5 个原版动作
 *  API:
 *      People.ok()                            渲染是否可用（失败时回退到旧程序化模型）
 *      People.state(clip)                     新建播放状态 {clip, t, prev, prevT, fade}
 *      People.advance(st, want, dt, rate)     推进动画；want 改变时自动短暂交叉淡化
 *      People.draw(look, x, y, z, yaw, st, o) 明暗通道绘制（look: People.LOOKS.* 或 model 键；o: {scale, recolor, noShadow}）
 *      People.drawShadow(look, x, y, z, yaw, st, o) 阴影通道
 *      People.boneWorld(key, x, y, z, yaw, st, boneName, o) 取骨骼世界坐标（挂武器用）
 * ===================================================================== */
const People = {
  ready: false, failed: false, _ok: undefined, skLit: null, skShadow: null, cache: {}, LOOKS: null, MAXB: 48,
  _pal: new Float32Array(48 * 16), _cols: new Float32Array(16 * 3), _m: new Float32Array(16), _qa: new Float32Array(4), _qb: new Float32Array(4), _W: new Float32Array(48 * 16),
  _b64(s, T) { const bin = atob(s), n = bin.length, u = new Uint8Array(n); for (let i = 0; i < n; i++) u[i] = bin.charCodeAt(i); return new T(u.buffer); },
  _lin(h) { const n = parseInt(h, 16); return [Math.pow((n >> 16 & 255) / 255, 2.2), Math.pow((n >> 8 & 255) / 255, 2.2), Math.pow((n & 255) / 255, 2.2)]; },
  ok() {
    if (this._ok !== undefined) return this._ok;
    if (!window.RW_PEOPLE || !GLR.gl) return (this._ok = false);
    try { this._ensureGL(); this._ok = this.ready && !this.failed; } catch (e) { console.error('People init failed', e); this.failed = true; this._ok = false; }
    return this._ok;
  },
  state(clip, t) { return { clip: clip || 'idle', t: t || 0, prev: null, prevT: 0, fade: 0 }; },
  advance(st, want, dt, rate) {
    rate = rate === undefined ? 1 : rate;
    if (want && st.clip !== want) { st.prev = st.clip; st.prevT = st.t; st.fade = 1; st.clip = want; st.t = 0; }
    st.t += dt * rate;
    if (st.fade > 0) { st.prevT += dt * rate; st.fade = Math.max(0, st.fade - dt / 0.16); if (st.fade === 0) st.prev = null; }
    return st;
  },
  /* 解析一份模型（CPU 数据 + GPU 缓冲按需上传） */
  get(key) {
    let m = this.cache[key]; if (m && m.gpu !== undefined) return m;
    const P = window.RW_PEOPLE; if (!P || !P.models[key]) return null;
    if (!m) {
      const d = P.models[key];
      m = this.cache[key] = { key, bones: d.bones, parent: d.parent, nb: d.bones.length, restT: this._b64(d.restT, Float32Array), restR: this._b64(d.restR, Float32Array), ibm: this._b64(d.ibm, Float32Array), pos: this._b64(d.pos, Float32Array), jw: this._b64(d.jw, Uint8Array), idx: this._b64(d.idx, Uint16Array), mats: d.mats, gpu: null, an: {} };
      m.colsBase = new Float32Array(16 * 3); for (let i = 0; i < m.mats.length && i < 16; i++) { m.colsBase[i * 3] = m.mats[i][1]; m.colsBase[i * 3 + 1] = m.mats[i][2]; m.colsBase[i * 3 + 2] = m.mats[i][3]; }
      m.clipSet = key === 'dog' ? P.anims.dog : (key === 'wcasual' || key === 'wformal' ? P.anims.women : P.anims.men);
    }
    if (m.gpu === null && GLR.gl && this.ready) this._upload(m);
    return m;
  },
  _clip(m, name) {
    let c = m.an[name]; if (c) return c;
    const raw = m.clipSet[name] || m.clipSet.idle; if (!raw) return null;
    c = m.an[name] = { dur: raw.dur, fps: raw.fps, nF: raw.nF, loop: raw.loop, tb: raw.tb, rot: this._b64(raw.rot, Int16Array), tr: this._b64(raw.tr, Float32Array), nb: m.nb };
    return c;
  },
  _ensureGL() {
    if (this.ready || this.failed) return;
    const G = GLR, gl = G.gl; if (!gl) return;
    try {
      const skVS = `#version 300 es
layout(location=0) in vec3 aP; layout(location=1) in vec2 aMS; layout(location=6) in uvec4 aJ; layout(location=7) in vec4 aW;
uniform mat4 uModel, uVP, uShadowVP; uniform mat4 uBones[48]; uniform vec3 uMatCol[16];
out vec3 vW0; out vec3 vN; out vec3 vC; out vec2 vM; out vec2 vU; out vec4 vS;
void main(){
  int i0 = int(aJ.x), i1 = int(aJ.y), i2 = int(aJ.z), i3 = int(aJ.w); mat4 B = uBones[i0] * aW.x + uBones[i1] * aW.y + uBones[i2] * aW.z + uBones[i3] * aW.w;
  vec4 w = uModel * (B * vec4(aP, 1.0));
  vW0 = w.xyz; vN = mat3(uModel) * vec3(0.0, 1.0, 0.0); vM = vec2(aMS.y, 0.0); vU = vec2(0.0); vS = uShadowVP * w;
  vC = uMatCol[int(aMS.x + 0.5)];
  gl_Position = uVP * w;
}`;
      const skShadowVS = `#version 300 es
layout(location=0) in vec3 aP; layout(location=6) in uvec4 aJ; layout(location=7) in vec4 aW;
uniform mat4 uModel, uVP; uniform mat4 uBones[48];
void main(){ int i0 = int(aJ.x), i1 = int(aJ.y), i2 = int(aJ.z), i3 = int(aJ.w); mat4 B = uBones[i0] * aW.x + uBones[i1] * aW.y + uBones[i2] * aW.z + uBones[i3] * aW.w; gl_Position = uVP * uModel * (B * vec4(aP, 1.0)); }`;
      // 平面着色：片元法线由世界坐标的屏幕导数求得（源模型全部为平面着色低模）
      let fs = SH.litFS;
      const anchor = 'vec3 N = normalize(vN); vec3 V = normalize(uCam - vW);';
      if (fs.indexOf(anchor) >= 0) fs = fs.replace(anchor, 'vec3 N = normalize(cross(dFdx(vW0), dFdy(vW0))); if (!gl_FrontFacing) N = -N; vec3 V = normalize(uCam - vW);');
      else console.warn('People: litFS anchor not found, flat normals disabled');
      this.skLit = G.mkProgRaw(skVS, fs); this.skShadow = G.mkProgRaw(skShadowVS, SH.shadowFS);
      this.ready = true;
    } catch (e) { console.error('People shader failed', e); this.failed = true; }
  },
  _upload(m) {
    const gl = GLR.gl; if (!gl) return;
    const vao = gl.createVertexArray(); gl.bindVertexArray(vao);
    const vb0 = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, vb0); gl.bufferData(gl.ARRAY_BUFFER, m.pos, gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 20, 0);
    gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 2, gl.FLOAT, false, 20, 12);
    const vb1 = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, vb1); gl.bufferData(gl.ARRAY_BUFFER, m.jw, gl.STATIC_DRAW);
    gl.enableVertexAttribArray(6); gl.vertexAttribIPointer(6, 4, gl.UNSIGNED_BYTE, 8, 0);
    gl.enableVertexAttribArray(7); gl.vertexAttribPointer(7, 4, gl.UNSIGNED_BYTE, true, 8, 4);
    const ib = gl.createBuffer(); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ib); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, m.idx, gl.STATIC_DRAW);
    gl.bindVertexArray(null);
    m.gpu = { vao, vb0, vb1, ib, count: m.idx.length, verts: m.pos.length / 5 };
  },
  /* ---------- 采样与蒙皮 ---------- */
  _sample(clip, f, b, o) {
    const nb = clip.nb, R = clip.rot, i0 = f | 0, k = f - i0, i1 = i0 + 1 < clip.nF ? i0 + 1 : clip.nF - 1;
    const a = (i0 * nb + b) * 4, c = (i1 * nb + b) * 4, K = 1 / 32767;
    let x0 = R[a] * K, y0 = R[a + 1] * K, z0 = R[a + 2] * K, w0 = R[a + 3] * K; let x1 = R[c] * K, y1 = R[c + 1] * K, z1 = R[c + 2] * K, w1 = R[c + 3] * K;
    if (k > 0.001) {
      const d = x0 * x1 + y0 * y1 + z0 * z1 + w0 * w1; if (d < 0) { x1 = -x1; y1 = -y1; z1 = -z1; w1 = -w1; }
      x0 += (x1 - x0) * k; y0 += (y1 - y0) * k; z0 += (z1 - z0) * k; w0 += (w1 - w0) * k;
    }
    const l = 1 / (Math.hypot(x0, y0, z0, w0) || 1);
    o[0] = x0 * l; o[1] = y0 * l; o[2] = z0 * l; o[3] = w0 * l;
  },
  _sampleT(clip, f, o) {
    const T = clip.tr, i0 = f | 0, k = f - i0, i1 = i0 + 1 < clip.nF ? i0 + 1 : clip.nF - 1;
    o[0] = T[i0 * 3] + (T[i1 * 3] - T[i0 * 3]) * k; o[1] = T[i0 * 3 + 1] + (T[i1 * 3 + 1] - T[i0 * 3 + 1]) * k; o[2] = T[i0 * 3 + 2] + (T[i1 * 3 + 2] - T[i0 * 3 + 2]) * k;
  },
  _frameOf(clip, t) { let f = t * clip.fps; if (clip.loop) { const n = clip.nF - 1; f = f % n; if (f < 0) f += n; } else if (f > clip.nF - 1) f = clip.nF - 1; else if (f < 0) f = 0; return f; },
  /* 计算一帧姿态：out = 骨骼调色板（世界 × IBM，nb*16）；this._W = 模型空间骨骼世界矩阵链（列主序） */
  pose(m, clip, t, clipB, tB, blend, out) {
    const nb = m.nb, par = m.parent, restT = m.restT, ibm = m.ibm, W = this._W, QA = this._qa, QB = this._qb, T1 = this._T1 || (this._T1 = new Float32Array(3)), T2 = this._T2 || (this._T2 = new Float32Array(3));
    const fA = this._frameOf(clip, t), fB = (clipB && blend > 0.001) ? this._frameOf(clipB, tB) : -1;
    let hx = 0, hy = 0, hz = 0, hT = 0, hB = 0, hx2 = 0, hy2 = 0, hz2 = 0;
    if (clip.tb >= 0) { this._sampleT(clip, fA, T1); hx = T1[0]; hy = T1[1]; hz = T1[2]; hT = 1; }
    if (fB >= 0 && clipB.tb >= 0 && clipB.tb === clip.tb) { this._sampleT(clipB, fB, T2); hx2 = T2[0]; hy2 = T2[1]; hz2 = T2[2]; hB = 1; }
    for (let b = 0; b < nb; b++) {
      this._sample(clip, fA, b, QA);
      let x = QA[0], y = QA[1], z = QA[2], w = QA[3];
      if (fB >= 0) {
        this._sample(clipB, fB, b, QB); const d = x * QB[0] + y * QB[1] + z * QB[2] + w * QB[3]; const sgn = d < 0 ? -1 : 1;
        x += (QB[0] * sgn - x) * blend; y += (QB[1] * sgn - y) * blend; z += (QB[2] * sgn - z) * blend; w += (QB[3] * sgn - w) * blend;
        const l = 1 / (Math.hypot(x, y, z, w) || 1); x *= l; y *= l; z *= l; w *= l;
      }
      let tx = restT[b * 3], ty = restT[b * 3 + 1], tz = restT[b * 3 + 2];
      if (b === clip.tb && hT && Math.abs(hy) < 5) {
        if (hB && fB >= 0 && blend > 0.001) { tx = hx + (hx2 - hx) * blend; ty = hy + (hy2 - hy) * blend; tz = hz + (hz2 - hz) * blend; } else { tx = hx; ty = hy; tz = hz; }
      }
      const x2 = x + x, y2 = y + y, z2 = z + z, xx = x * x2, xy = x * y2, xz = x * z2, yy = y * y2, yz = y * z2, zz = z * z2, wx = w * x2, wy = w * y2, wz = w * z2;
      const l0 = 1 - (yy + zz), l1 = xy + wz, l2 = xz - wy, l4 = xy - wz, l5 = 1 - (xx + zz), l6 = yz + wx, l8 = xz + wy, l9 = yz - wx, l10 = 1 - (xx + yy);
      const pb = par[b], o = b * 16;
      if (pb < 0) {
        W[o] = l0; W[o + 1] = l1; W[o + 2] = l2; W[o + 3] = 0; W[o + 4] = l4; W[o + 5] = l5; W[o + 6] = l6; W[o + 7] = 0; W[o + 8] = l8; W[o + 9] = l9; W[o + 10] = l10; W[o + 11] = 0; W[o + 12] = tx; W[o + 13] = ty; W[o + 14] = tz; W[o + 15] = 1;
      } else {
        const p = pb * 16, p0 = W[p], p1 = W[p + 1], p2 = W[p + 2], p4 = W[p + 4], p5 = W[p + 5], p6 = W[p + 6], p8 = W[p + 8], p9 = W[p + 9], p10 = W[p + 10], p12 = W[p + 12], p13 = W[p + 13], p14 = W[p + 14];
        W[o] = p0 * l0 + p4 * l1 + p8 * l2; W[o + 1] = p1 * l0 + p5 * l1 + p9 * l2; W[o + 2] = p2 * l0 + p6 * l1 + p10 * l2; W[o + 3] = 0;
        W[o + 4] = p0 * l4 + p4 * l5 + p8 * l6; W[o + 5] = p1 * l4 + p5 * l5 + p9 * l6; W[o + 6] = p2 * l4 + p6 * l5 + p10 * l6; W[o + 7] = 0;
        W[o + 8] = p0 * l8 + p4 * l9 + p8 * l10; W[o + 9] = p1 * l8 + p5 * l9 + p9 * l10; W[o + 10] = p2 * l8 + p6 * l9 + p10 * l10; W[o + 11] = 0;
        W[o + 12] = p0 * tx + p4 * ty + p8 * tz + p12; W[o + 13] = p1 * tx + p5 * ty + p9 * tz + p13; W[o + 14] = p2 * tx + p6 * ty + p10 * tz + p14; W[o + 15] = 1;
      }
    }
    // 调色板 = 世界矩阵 × IBM
    for (let b = 0; b < nb; b++) {
      const o = b * 16; const a0 = W[o], a1 = W[o + 1], a2 = W[o + 2], a4 = W[o + 4], a5 = W[o + 5], a6 = W[o + 6], a8 = W[o + 8], a9 = W[o + 9], a10 = W[o + 10], a12 = W[o + 12], a13 = W[o + 13], a14 = W[o + 14];
      const i = b * 16, b0 = ibm[i], b1 = ibm[i + 1], b2 = ibm[i + 2], b4 = ibm[i + 4], b5 = ibm[i + 5], b6 = ibm[i + 6], b8 = ibm[i + 8], b9 = ibm[i + 9], b10 = ibm[i + 10], b12 = ibm[i + 12], b13 = ibm[i + 13], b14 = ibm[i + 14];
      out[o] = a0 * b0 + a4 * b1 + a8 * b2; out[o + 1] = a1 * b0 + a5 * b1 + a9 * b2; out[o + 2] = a2 * b0 + a6 * b1 + a10 * b2; out[o + 3] = 0;
      out[o + 4] = a0 * b4 + a4 * b5 + a8 * b6; out[o + 5] = a1 * b4 + a5 * b5 + a9 * b6; out[o + 6] = a2 * b4 + a6 * b5 + a10 * b6; out[o + 7] = 0;
      out[o + 8] = a0 * b8 + a4 * b9 + a8 * b10; out[o + 9] = a1 * b8 + a5 * b9 + a9 * b10; out[o + 10] = a2 * b8 + a6 * b9 + a10 * b10; out[o + 11] = 0;
      out[o + 12] = a0 * b12 + a4 * b13 + a8 * b14 + a12; out[o + 13] = a1 * b12 + a5 * b13 + a9 * b14 + a13; out[o + 14] = a2 * b12 + a6 * b13 + a10 * b14 + a14; out[o + 15] = 1;
    }
  },
  _recolor(m, recolor) {
    const cols = this._cols; cols.set(m.colsBase);
    if (recolor) for (const nm in recolor) {
      const h = recolor[nm]; const c = typeof h === 'string' ? this._lin(h) : (h.length === 3 ? h : this._lin(h.hex));
      for (let i = 0; i < m.mats.length && i < 16; i++) if (m.mats[i][0] === nm) { cols[i * 3] = c[0]; cols[i * 3 + 1] = c[1]; cols[i * 3 + 2] = c[2]; }
    }
    return cols;
  },
  _lookOf(look) { return typeof look === 'string' ? (this.LOOKS[look] || this.LOOKS.woman) : look; },
  _bindLit() {
    const G = GLR, gl = G.gl, pr = this.skLit, u = pr.u; gl.useProgram(pr.p); G._curProg = 'people';
    gl.uniformMatrix4fv(u.uVP, false, G.cam.vp); gl.uniformMatrix4fv(u.uShadowVP, false, G._shadowVP);
    gl.uniform3fv(u.uCam, G.cam.eye); gl.uniform3fv(u.uSunDir, V3.norm(G.sunDir)); gl.uniform3fv(u.uSunCol, G.sunCol);
    gl.uniform1f(u.uSunInt, G.sunInt); gl.uniform3fv(u.uAmbSky, G.ambSky); gl.uniform3fv(u.uAmbGnd, G.ambGnd); gl.uniform1f(u.uAmbInt, G.ambInt);
    gl.uniform3fv(u.uFogCol, G.fogCol); gl.uniform1f(u.uFogDens, G.fogDens); gl.uniform1f(u.uFogH, G.fogHeight); gl.uniform1f(u.uFogFall, G.fogHeightFalloff);
    gl.uniform1f(u.uTime, G.time); gl.uniform1f(u.uShadowBias, G.shadowBias);
    gl.uniform1f(u.uFogOn, 1); gl.uniform1f(u.uWet, G.wet || 0); gl.uniform1f(u.uGroundMode, 0); gl.uniform1f(u.uGroundWet, G.groundWet || 0); gl.uniform1f(u.uSnow, 0); gl.uniform3fv(u.uSnowCol, G.snowCol);
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, G._shadowTex); gl.uniform1i(u.uShadow, 0);
    gl.uniform2f(u.uShadowTexel, 1 / G.shadowSize, 1 / G.shadowSize);
    gl.uniform1f(u.uAlpha, 1); gl.uniform1f(u.uFlash, 0); gl.uniform1f(u.uSpecMul, 1); gl.uniform1f(u.uEmit, 0); gl.uniform1f(u.uUseTex, 0);
    gl.uniform3f(u.uTint, 1, 1, 1);
    gl.uniform4fv(u.uPL0, G.pl[0]); gl.uniform4fv(u.uPL1, G.pl[1]); gl.uniform4fv(u.uPL2, G.pl[2]); gl.uniform4fv(u.uPL3, G.pl[3]);
    gl.uniform3fv(u.uPLC0, G.plc[0]); gl.uniform3fv(u.uPLC1, G.plc[1]); gl.uniform3fv(u.uPLC2, G.plc[2]); gl.uniform3fv(u.uPLC3, G.plc[3]);
    gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, null); gl.uniform1i(u.uTex, 1);
    if (u.uEnvInt) gl.uniform1f(u.uEnvInt, G.envInt === undefined ? 1.0 : G.envInt); if (u.uRimInt) gl.uniform1f(u.uRimInt, G.rimInt === undefined ? 0.30 : G.rimInt); if (u.uSunSizePbr) gl.uniform1f(u.uSunSizePbr, G.sunSize || 0.042);
  },
  _poseFor(m, st) {
    const clip = this._clip(m, st.clip) || this._clip(m, 'idle');
    const clipB = (st.prev && st.fade > 0.001) ? this._clip(m, st.prev) : null;
    this.pose(m, clip, st.t, clipB, st.prevT || 0, clipB ? st.fade : 0, this._pal);
    return clip;
  },
  draw(look, x, y, z, yaw, st, o) {
    if (!this.ok()) return; const L = this._lookOf(look), m = this.get(L.model); if (!m || !m.gpu) return;
    const G = GLR, gl = G.gl; o = o || {};
    if (G._curProg !== 'people') this._bindLit();
    const u = this.skLit.u, sc = (o.scale === undefined ? (L.scale === undefined ? 1 : L.scale) : o.scale);
    M4.trs(this._m, [x, y, z], yaw, o.pitch || 0, o.roll || 0, sc);
    gl.uniformMatrix4fv(u.uModel, false, this._m);
    gl.uniform1f(u.uShadowOn, (o.noShadow || !G.shadowsOn) ? 0 : 1);
    this._poseFor(m, st);
    gl.uniformMatrix4fv(u.uBones, false, this._pal.subarray(0, m.nb * 16));
    gl.uniform3fv(u.uMatCol, this._recolor(m, o.recolor || L.recolor || null));
    gl.bindVertexArray(m.gpu.vao); gl.drawElements(gl.TRIANGLES, m.gpu.count, gl.UNSIGNED_SHORT, 0);
  },
  drawShadow(look, x, y, z, yaw, st, o) {
    if (!this.ok()) return; const L = this._lookOf(look), m = this.get(L.model); if (!m || !m.gpu) return;
    const G = GLR, gl = G.gl; o = o || {};
    const pr = this.skShadow, u = pr.u;
    if (G._curProg !== 'peopleShadow') { gl.useProgram(pr.p); gl.uniformMatrix4fv(u.uVP, false, G._shadowVP); G._curProg = 'peopleShadow'; }
    const sc = (o.scale === undefined ? (L.scale === undefined ? 1 : L.scale) : o.scale);
    M4.trs(this._m, [x, y, z], yaw, 0, 0, sc);
    gl.uniformMatrix4fv(u.uModel, false, this._m);
    this._poseFor(m, st);
    gl.uniformMatrix4fv(u.uBones, false, this._pal.subarray(0, m.nb * 16));
    gl.bindVertexArray(m.gpu.vao); gl.drawElements(gl.TRIANGLES, m.gpu.count, gl.UNSIGNED_SHORT, 0);
    // 阴影通道里其它物体用 GLR.drawShadowMesh 时假设 _progs.shadow 已绑定：这里立刻换回
    gl.useProgram(G._progs.shadow.p); gl.uniformMatrix4fv(G._progs.shadow.u.uVP, false, G._shadowVP); G._curProg = null;
  },
  boneWorld(key, x, y, z, yaw, st, bone, o) {
    const L = this._lookOf(key), m = this.get(L.model); if (!m) return null;
    const b = m.bones.indexOf(bone); if (b < 0) return null;
    this._poseFor(m, st);
    const W = this._W, p = b * 16, lx = W[p + 12], ly = W[p + 13], lz = W[p + 14];
    const sc = (o && o.scale !== undefined ? o.scale : (L.scale === undefined ? 1 : L.scale)), cy = Math.cos(yaw), sy = Math.sin(yaw);
    return [x + (lx * cy + lz * sy) * sc, y + ly * sc, z + (-lx * sy + lz * cy) * sc];
  },
};

/* ---------- 角色外观表：NPC 种类 → 模型 / 配色（sRGB 十六进制）/ 比例 ---------- */
People.LOOKS = {
  /* 红狼（徒步形态）：红色马甲 + 深色牛仔裤（Punk） */
  wolf: { model: 'punk', scale: 0.94, recolor: { White: 'dc2a20', LightBlue: '1c1f29', Hair: '7c2a1e' } },
  woman: { model: 'wcasual', scale: 0.95, recolor: { White: 'b4526a' } },
  elder: { model: 'adv', scale: 0.93, recolor: { Hair: 'c6c0b4', Eyebrows: 'b0a89c', Green: '8a7460', LightGreen: '6e5c4a', Brown: '5a4e44', Brown2: '4a4038' } },
  drunk: { model: 'worker', scale: 0.96, recolor: { Worker_Yellow: '9a8f5a', Worker_Vest: '5c6c40' } },
  kid: { model: 'casual', scale: 0.68, recolor: { LightBrown: 'dc8232' } },
  hunter: { model: 'farmer', scale: 0.99 },
  man: { model: 'casual', scale: 1.0, recolor: { LightBrown: '3e62a0' } },
  girl: { model: 'wformal', scale: 0.62, recolor: { LimeGreen: 'e07292' } },
  shopkeep: { model: 'worker', scale: 0.97 },
  dog: { model: 'dog', scale: 0.185 },
};
People.looks = People.LOOKS;
People.look = function (kind) { return this.LOOKS[kind] || this.LOOKS.woman; };
