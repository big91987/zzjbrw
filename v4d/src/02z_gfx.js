/* =====================================================================
 *  02z 画质设置与自适应性能（ULTRA 渲染管线）
 *      预设：极致 / 高 / 中 / 流畅；可单项覆盖；帧率不足时自动降分辨率
 * ===================================================================== */
const Gfx = {
  key: 'rw3d_ultra_gfx_v1',
  inited: false,
  fps: 60, _ema: 16, _t: 0, _cool: 0, _auto: 0, _slowT: 0, _fastT: 0,
  presets: {
    ultra: { name: '极致 ULTRA', scale: 1.0, shadow: 2048, ao: true, ssr: true, dof: 0.26, mb: 0.18, flare: 0.5, streak: 0.3, bloomMul: 1.0, raysMul: 1.0, particle: 1.0, wx: 1.0, sharp: 0.65, foliage: 1.0 },
    high: { name: '高 HIGH', scale: 0.9, shadow: 2048, ao: true, ssr: true, dof: 0.24, mb: 0.17, flare: 0.48, streak: 0.26, bloomMul: 1.0, raysMul: 0.92, particle: 0.86, wx: 0.85, sharp: 0.7, foliage: 0.8 },
    mid: { name: '中 MEDIUM', scale: 0.8, shadow: 1024, ao: true, ssr: false, dof: 0.2, mb: 0.15, flare: 0.42, streak: 0.18, bloomMul: 0.96, raysMul: 0.76, particle: 0.66, wx: 0.66, sharp: 0.8, foliage: 0.62 },
    low: { name: '流畅 LOW', scale: 0.68, shadow: 0, ao: false, ssr: false, dof: 0, mb: 0, flare: 0.3, streak: 0, bloomMul: 0.86, raysMul: 0.5, particle: 0.46, wx: 0.46, sharp: 0.85, foliage: 0.4 },
  },
  cfg: null,
  init() {
    if (this.inited) return; this.inited = true;
    this.cfg = Object.assign({ preset: 'ultra', adaptive: true, userRays: true }, this.presets.ultra);
    try { const s = localStorage.getItem(this.key); if (s) { const o = JSON.parse(s); if (o && typeof o === 'object') Object.assign(this.cfg, o); } } catch (e) { }
    if (!this.presets[this.cfg.preset]) this.cfg.preset = 'ultra';
    // 版本迁移：旧版默认景深/动态模糊过重（0.55/0.36），统一收敛到新的“清晰优先”默认值
    if (this.cfg._v !== 2) { const p = this.presets[this.cfg.preset]; this.cfg.dof = this.cfg.dof > 0.05 ? p.dof : 0; this.cfg.mb = this.cfg.mb > 0.05 ? p.mb : 0; this.cfg.sharp = p.sharp; this.cfg._v = 2; }
    this.apply();
  },
  save() { try { localStorage.setItem(this.key, JSON.stringify(this.cfg)); } catch (e) { } },
  setPreset(k) { if (!this.presets[k]) return; Object.assign(this.cfg, this.presets[k], { preset: k, _v: 2 }); this._auto = 0; this.apply(); this.save(); },
  /* 重建阴影贴图（切换阴影分辨率时） */
  rebuildShadow() {
    const G = GLR, gl = G.gl; if (!gl) return;
    try {
      if (G._shadowTex) gl.deleteTexture(G._shadowTex); if (G._shadowFbo) gl.deleteFramebuffer(G._shadowFbo);
      G._shadowTex = gl.createTexture(); G._shadowFbo = gl.createFramebuffer();
      gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, G._shadowTex);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.DEPTH_COMPONENT24, G.shadowSize, G.shadowSize, 0, gl.DEPTH_COMPONENT, gl.UNSIGNED_INT, null);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      gl.bindFramebuffer(gl.FRAMEBUFFER, G._shadowFbo); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, G._shadowTex, 0);
      gl.drawBuffers([gl.NONE]); gl.readBuffer(gl.NONE); gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    } catch (e) { G.shadowsOn = false; }
  },
  apply(keepScale) {
    const G = GLR, c = this.cfg; if (!G || !G.gl || !c) return;
    // 先更新分辨率（makeTargets 会把 aoOn/ssrOn 重置为 true），再写开关
    if (!keepScale) this.updateScale(true);
    const ok = G._mrtOk !== false;
    G.dofAmt = c.dof; G.mbAmt = c.mb; G.flareAmt = c.flare; G.streakAmt = c.streak; G.sharpAmt = c.sharp === undefined ? 0.65 : c.sharp;
    G.aoOn = ok && !!c.ao; G.ssrOn = ok && !!c.ssr; G.aoAmt = c.ao ? 0.8 : 0; G.ssrAmt = c.ssr ? 0.6 : 0;
    G.foliageMul = c.foliage === undefined ? 1 : c.foliage;
    G.bloomMul = c.bloomMul === undefined ? 1 : c.bloomMul; G.raysMul = c.raysMul === undefined ? 1 : c.raysMul;
    if (c.shadow > 0) {
      G.shadowsOn = true;
      if (G.shadowSize !== c.shadow) { G.shadowSize = c.shadow; this.rebuildShadow(); }
    } else G.shadowsOn = false;
    this._cool = 2.5;
  },
  updateScale(force) {
    const G = GLR, c = this.cfg; if (!G || !c) return;
    const mul = (c.adaptive && !this._fixed) ? [1, 0.86, 0.74, 0.64][this._auto] : 1;
    const s = clamp(c.scale * mul, 0.4, 1.0);
    G._scaleSet = true;
    if (Math.abs(s - G.scale) < 0.01) return;
    G.setScale(s);
  },
  frame(dt) {
    if (!this.inited || !this.cfg) return;
    // 远景细节 LOD：距离越远，草丛 / 野花 / 小石块的可见比例越低（按实例序号抽取，天然无闪烁）
    const fm = this.cfg.foliage === undefined ? 1 : this.cfg.foliage;
    if (typeof Foliage !== 'undefined' && Foliage.setLod) Foliage.setLod(fm * [1, 0.72, 0.48, 0.3][this._auto || 0], GLR.cam.eye);
    // 自适应：仅在真实 rAF 模式下（测试用固定 dbgSteps 时跳过）
    if (typeof Game === 'undefined' || Game.dbgSteps !== undefined) return;
    const ms = Math.min(60, Math.max(0.5, dt * 1000)); this._ema += (ms - this._ema) * 0.06;
    this.fps = 1000 / Math.max(1, this._ema);
    if (this._cool > 0) { this._cool -= dt; return; }
    if (!this.cfg.adaptive) return;
    if (this._ema > 26) { // < ~38 fps
      this._slowT += dt; this._fastT = 0;
      if (this._slowT > 1.6) {
        this._slowT = 0;
        if (this._auto < 3) { this._auto++; this.updateScale(); this._cool = 2.0; if (typeof UI !== 'undefined' && UI.toastMsg) UI.toastMsg('已自动降低渲染分辨率', '保持流畅 · 可在 菜单→画面设置 调整', '#8fd0ff', 1.8); }
        else if (this.cfg.shadow > 0 && this.cfg.shadow >= 2048) { this.cfg.shadow = 1024; this.apply(); UI.toastMsg && UI.toastMsg('已自动降低阴影质量', '保持流畅', '#8fd0ff', 1.8); }
        else if (this.cfg.ssr) { this.cfg.ssr = false; this.apply(); UI.toastMsg && UI.toastMsg('已自动关闭 SSR 反射', '保持流畅', '#8fd0ff', 1.8); }
        else if (this.cfg.ao) { this.cfg.ao = false; this.apply(); UI.toastMsg && UI.toastMsg('已自动关闭 SSAO', '保持流畅', '#8fd0ff', 1.8); }
      }
    } else if (this._ema < 15 && this._auto > 0) {
      this._fastT += dt; this._slowT = 0;
      if (this._fastT > 5.0) { this._fastT = 0; this._auto--; this.updateScale(); this._cool = 2.0; }
    } else { this._slowT = 0; this._fastT = 0; }
  },
  /* 粒子稀疏化（低画质时跳过一部分发光粒子与烟团；每帧预算，避免闪烁） */
  _budget: 0, _bf: -1,
  sparse(o) {
    const p = this.cfg ? this.cfg.particle : 1;
    if (p >= 0.999) return false;
    if (!(o.glow || o.kind)) return false;
    const f = typeof FRAME !== 'undefined' ? FRAME : 0;
    if (this._bf !== f) { this._bf = f; this._budget = Math.random(); }
    return this._budget > p;
  },
  /* UI 帮助文本 */
  desc(c) { return `渲染缩放 ${Math.round(c.scale * 100)}%　阴影 ${c.shadow > 0 ? c.shadow : '关'}　AO ${c.ao ? '开' : '关'}　SSR ${c.ssr ? '开' : '关'}`; },
};
