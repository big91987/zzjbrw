/* =====================================================================
 *  04z 实例化植被 / 地被系统（GPU instancing）
 *      - 草丛、野花、灌木、针叶松林、碎石、芦苇：同一网格绘制成千上万个实例
 *      - 按 56–128 m 分块组织实例缓冲，逐帧按距离剔除 + 远处稀疏（LOD）
 *      - 走与普通网格相同的 PBR 光照 / 阴影 / 风摆管线（litVS 的 uInst=1 分支）
 * ===================================================================== */
const Foliage = {
  kinds: {
    grass: { cull: 76, cell: 56, drop: 1, shadow: 0 },
    flower: { cull: 58, cell: 56, drop: 1, shadow: 0 },
    stone: { cull: 64, cell: 56, drop: 1, shadow: 0 },
    reed: { cull: 135, cell: 64, drop: 1, shadow: 0 },
    bush: { cull: 170, cell: 88, drop: 0, shadow: 1 },
    pine: { cull: 290, cell: 128, drop: 0, shadow: 1 },
  },
  _buckets: new Map(), chunks: [], lodMul: 1, built: false, _sp: null, stats: null,
  _shVS: `#version 300 es
layout(location=0) in vec3 aP; layout(location=5) in vec4 iPos; layout(location=6) in vec4 iVar;
uniform mat4 uVP;
void main(){
  if (iVar.w < 0.5) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; }
  float c = cos(iPos.w), s = sin(iPos.w), sc = iVar.x; vec3 p = aP * sc;
  vec3 w = vec3(p.x * c + p.z * s, p.y, -p.x * s + p.z * c) + iPos.xyz;
  gl_Position = uVP * vec4(w, 1.0);
}`,
  reset() { for (const b of this._buckets.values()) { if (b.buf) GLR.gl.deleteBuffer(b.buf); } this._buckets.clear(); for (const c of this.chunks) { if (c.vao && GLR.gl) GLR.gl.deleteVertexArray(c.vao); } this.chunks = []; this.built = false; this.stats = null; },
  /* 添加一个实例：kind 类别，mesh 网格，x/y/z 世界坐标，yaw 朝向，s 缩放，cvar 颜色随机 0..1，dry 枯黄程度 0..1，shadow 是否投影 0/1 */
  add(kind, mesh, x, y, z, yaw, s, cvar, dry, shadow) {
    const K = this.kinds[kind]; if (!K || !mesh || !mesh.vao) return;
    const cs = K.cell, cx = Math.floor(x / cs), cz = Math.floor(z / cs);
    const key = kind + '|' + (mesh._fid || (mesh._fid = (Foliage._meshN = (Foliage._meshN || 0) + 1))) + '|' + cx + '|' + cz;
    let b = this._buckets.get(key);
    if (!b) { b = { kind, mesh, cx, cz, n: 0, data: [] }; this._buckets.set(key, b); }
    b.data.push(x, y, z, yaw || 0, s === undefined ? 1 : s, cvar === undefined ? 0.5 : cvar, dry || 0, 1);   // iVar.w = 可见标记（1 可见 / 0 已击毁隐藏）
    const h = { b, i: b.n, hidden: false, pos: [x, y, z, s === undefined ? 1 : s] }; b.n++;
    return h;
  },
  /* 击毁一个实例（松树 / 灌木被炮火打断）：隐藏实例并喷出木屑 + 叶尘 */
  destroy(h) {
    if (!h || h.hidden) return; this.hide(h);
    const p = h.pos || [0, 0, 0, 1], x = p[0], y = p[1], z = p[2], sc = p[3];
    try {
      const col = [0.34, 0.28, 0.2];
      if (typeof Part !== 'undefined' && Part.spawn) for (let i = 0; i < 26; i++) Part.spawn(x + rr(-0.5, 0.5) * sc, y + rr(1.2, 7.5) * sc, z + rr(-0.5, 0.5) * sc, rr(-6, 6), rr(2, 9), rr(-6, 6), rr(0.6, 1.5), rr(0.08, 0.2), [col[0] * rr(0.7, 1.15), col[1] * rr(0.7, 1.15), col[2] * rr(0.7, 1.15)], { kind: 6, grav: 15, drag: 0.6 });
      if (typeof FxB !== 'undefined' && FxB.puff) for (let i = 0; i < 9; i++) FxB.puff(x + rr(-1, 1) * sc, y + rr(1.5, 6.5) * sc, z + rr(-1, 1) * sc, rr(-2.5, 2.5), rr(1, 3), rr(-2.5, 2.5), rr(1.0, 1.8), rr(0.7, 1.2), [0.42, 0.5, 0.32], { a0: 0.4, grav: -0.3, grow: 1.0 });
      if (typeof Snd !== 'undefined' && Snd.sfx) Snd.sfx('crash');
    } catch (e) { }
  },
  /* 隐藏单个实例（松树被击毁时调用）：把实例的阴影/可见标记清零 */
  hide(h) { if (!h || h.hidden || !h.b || !h.b.buf) return; h.hidden = true; const gl = GLR.gl; gl.bindBuffer(gl.ARRAY_BUFFER, h.b.buf); gl.bufferSubData(gl.ARRAY_BUFFER, (h.i * 8 + 7) * 4, new Float32Array([0])); },
  _mkVao(mesh, buf) {
    const gl = GLR.gl, vao = gl.createVertexArray(); gl.bindVertexArray(vao);
    gl.bindBuffer(gl.ARRAY_BUFFER, mesh.vb);
    const S = 52;
    gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, S, 0);
    gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 3, gl.FLOAT, false, S, 12);
    gl.enableVertexAttribArray(2); gl.vertexAttribPointer(2, 3, gl.FLOAT, false, S, 24);
    gl.enableVertexAttribArray(3); gl.vertexAttribPointer(3, 2, gl.FLOAT, false, S, 36);
    gl.enableVertexAttribArray(4); gl.vertexAttribPointer(4, 2, gl.FLOAT, false, S, 44);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, mesh.ib);
    gl.bindBuffer(gl.ARRAY_BUFFER, buf);
    gl.enableVertexAttribArray(5); gl.vertexAttribPointer(5, 4, gl.FLOAT, false, 32, 0); gl.vertexAttribDivisor(5, 1);
    gl.enableVertexAttribArray(6); gl.vertexAttribPointer(6, 4, gl.FLOAT, false, 32, 16); gl.vertexAttribDivisor(6, 1);
    gl.bindVertexArray(null);
    return vao;
  },
  /* 上传所有实例到 GPU，并按分块生成 VAO */
  build() {
    const gl = GLR.gl; if (!gl) return; this.chunks = []; this.stats = {};
    for (const b of this._buckets.values()) {
      const K = this.kinds[b.kind]; b.buf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b.buf);
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(b.data), gl.STATIC_DRAW); b.data = null;
      const chunk = { kind: b.kind, mesh: b.mesh, buf: b.buf, vao: this._mkVao(b.mesh, b.buf), count: b.n, cull: K.cull, drop: K.drop, shadow: K.shadow, cx: (b.cx + 0.5) * K.cell, cz: (b.cz + 0.5) * K.cell, cs: K.cell, size: b.mesh.count > 65535 * 3 ? gl.UNSIGNED_INT : gl.UNSIGNED_SHORT };
      this.chunks.push(chunk); this.stats[b.kind] = (this.stats[b.kind] || 0) + b.n;
    }
    this.built = true; this._buckets.clear();
  },
  setLod(mul, eye) { this.lodMul = mul === undefined ? 1 : clamp(mul, 0.05, 1); },
  /* 绘制全部可见实例（受光 / 投射 / 接收阴影） */
  draw(eye) {
    if (!this.built || !this.chunks.length) return;
    const G = GLR, gl = G.gl; if (G._curProg !== 'lit') G.setupLit();
    const pr = G._progs.lit, u = pr.u;
    gl.uniform1f(u.uInst, 1); gl.uniform1f(u.uUseTex, 0); gl.uniform1f(u.uGroundMode, 0); gl.uniform1f(u.uSnow, 0); gl.uniform1f(u.uEmit, 0); gl.uniform1f(u.uFlash, 0); gl.uniform1f(u.uAlpha, 1); gl.uniform1f(u.uSpecMul, 1); gl.uniform3f(u.uTint, 1, 1, 1);
    let lastBuf = null, draws = 0;
    for (const c of this.chunks) {
      const dx = c.cx - eye[0], dz = c.cz - eye[2], d = Math.max(0, Math.hypot(dx, dz) - c.cs * 0.42);
      if (d > c.cull) continue;
      let frac = 1;
      if (c.drop) { frac = clamp((c.cull - d) / (c.cull * 0.42), 0.18, 1) * this.lodMul; if (frac > 0.99) frac = 1; }
      let n = frac >= 1 ? c.count : Math.max(1, Math.round(c.count * frac));
      if (n > c.count) n = c.count;
      if (c.lastN !== n) { c.lastN = n; }
      const sh = (G.shadowsOn && c.shadow) ? 1 : 0;
      if (c.lastSh !== sh) { c.lastSh = sh; }
      gl.uniform1f(u.uShadowOn, G.shadowsOn ? 1 : 0);
      gl.bindVertexArray(c.vao);
      gl.drawElementsInstanced(gl.TRIANGLES, c.mesh.count, c.size, 0, n); draws++;
    }
    gl.uniform1f(u.uInst, 0); gl.bindVertexArray(null); this._draws = draws;
  },
  /* 阴影通道：给松树 / 灌木投下真实阴影（只画阴影范围内的块） */
  shadow(eye) {
    if (!this.built || !this.chunks.length) return;
    const G = GLR, gl = G.gl, sh = G.shadowExtent + 22, sh2 = sh * sh;
    let any = false;
    for (const c of this.chunks) {
      if (!c.shadow) continue;
      const dx = c.cx - eye[0], dz = c.cz - eye[2]; if (dx * dx + dz * dz > (sh + c.cs * 0.6) * (sh + c.cs * 0.6)) continue;
      if (!any) { if (!this._sp) this._sp = G.mkProgRaw(this._shVS, SH.shadowFS); gl.useProgram(this._sp.p); gl.uniformMatrix4fv(this._sp.u.uVP, false, G._shadowVP); any = true; }
      gl.bindVertexArray(c.vao); gl.drawElementsInstanced(gl.TRIANGLES, c.mesh.count, c.size, 0, c.count);
    }
    if (any) { gl.useProgram(G._progs.shadow.p); gl.uniformMatrix4fv(G._progs.shadow.u.uVP, false, G._shadowVP); G._curProg = null; gl.bindVertexArray(null); }
  },
};
