/* =====================================================================
 *  02 WebGL2 渲染器：HDR 场景缓冲 / 阴影贴图 / 泛光 / 体积光 / 色调映射
 * ===================================================================== */
const GLR = {
  gl: null, W: 0, H: 0, dpr: 1, rw: 0, rh: 0, scale: 1, maxScale: 1, hdr: false,
  frame: 0, time: 0,
  /* 相机与光照状态（由场景每帧写入） */
  cam: { eye: [0, 5, 10], target: [0, 1, 0], fov: 55 * DEG, near: 0.3, far: 600, view: null, proj: null, vp: null, invVp: null, scale: 1 },
  sunDir: [0.4, 0.6, 0.3], sunCol: [1, .9, .8], sunInt: 3.0, ambSky: [.3, .4, .6], ambGnd: [.25, .2, .15], ambInt: .6,
  fogCol: [.8, .6, .5], fogDens: .0035, fogHeight: .0, fogHeightFalloff: 0.0,
  exposure: 1.0, bloom: .55, rays: .5, vignette: .35, saturation: 1.08, contrast: 1.04, grade: [1, 1, 1], lift: [0, 0, 0], grain: .012, ca: .0004, scan: 0, sharpAmt: 0.65,
  wet: 0, groundWet: 0, snowCover: 0, snowCol: [0.9, 0.94, 1.0], skyOvercast: 0, skyStorm: 0, cloudOffX: 0, cloudOffY: 0,
  wxRain: 0, wxDust: 0, wxSnow: 0, wxEmber: 0, wxLightning: 0, wxRainCol: [0.7, 0.8, 0.95], wxDustCol: [0.78, 0.54, 0.28], wxSnowCol: [0.92, 0.95, 1.0],
  shadowExtent: 70, shadowDist: 170, shadowBias: 0.0012, shadowSize: 2048, shadowsOn: true,
  flash: 0, // 全屏白闪
  pl: [new Float32Array([0, -999, 0, 1]), new Float32Array([0, -999, 0, 1]), new Float32Array([0, -999, 0, 1]), new Float32Array([0, -999, 0, 1])], plc: [new Float32Array(3), new Float32Array(3), new Float32Array(3), new Float32Array(3)],
  _progs: {}, _rt: {}, _shadow: null, _curProg: null, _shadowVP: new Float32Array(16), _t: 0,
};

/* ---------- 着色器源码 ---------- */
const SH = {
  litVS: `#version 300 es
layout(location=0) in vec3 aP; layout(location=1) in vec3 aN; layout(location=2) in vec3 aC; layout(location=3) in vec2 aM; layout(location=4) in vec2 aU;
uniform mat4 uModel, uVP, uShadowVP;
out vec3 vW0; out vec3 vN; out vec3 vC; out vec2 vM; out vec2 vU; out vec4 vS;
void main(){
  vec4 w = uModel * vec4(aP, 1.0); vW0 = w.xyz;
  vN = mat3(uModel) * aN; vC = aC; vM = aM; vU = aU; vS = uShadowVP * w;
  gl_Position = uVP * w;
}`,
  litFS: `#version 300 es
precision highp float;
in vec3 vW; in vec3 vN; in vec3 vC; in vec2 vM; in vec2 vU; in vec4 vS;
uniform vec3 uCam, uSunDir, uSunCol, uAmbSky, uAmbGnd, uFogCol, uTint, uSnowCol;
uniform float uSunInt, uAmbInt, uFogDens, uFogH, uFogFall, uAlpha, uFlash, uSpecMul, uEmit, uUseTex, uTime, uWet, uGroundMode, uGroundWet, uSnow;
uniform vec4 uPL0, uPL1, uPL2, uPL3; uniform vec3 uPLC0, uPLC1, uPLC2, uPLC3;
uniform sampler2D uShadow, uTex;
uniform vec2 uShadowTexel; uniform float uShadowOn, uShadowBias, uFogOn;
layout(location=0) out vec4 o; layout(location=1) out vec4 oN;
float shadowF(){
  if (uShadowOn < 0.5) return 1.0;
  vec3 p = vS.xyz / vS.w * 0.5 + 0.5;
  if (p.x < 0.0 || p.x > 1.0 || p.y < 0.0 || p.y > 1.0 || p.z > 1.0) return 1.0;
  float s = 0.0; float bias = uShadowBias * (1.0 + (1.0 - abs(dot(normalize(vN), uSunDir))) * 3.5);
  float z = p.z - bias;
  vec2 st = uShadowTexel * 1.25;
  s += min(min(step(z, texture(uShadow, p.xy + vec2(-st.x, -st.y)).r) + 0.0, 1.0), 1.0);
  s = step(z, texture(uShadow, p.xy).r) * 1.6;
  s += step(z, texture(uShadow, p.xy + vec2(st.x, 0.0)).r); s += step(z, texture(uShadow, p.xy - vec2(st.x, 0.0)).r);
  s += step(z, texture(uShadow, p.xy + vec2(0.0, st.y)).r); s += step(z, texture(uShadow, p.xy - vec2(0.0, st.y)).r);
  s += step(z, texture(uShadow, p.xy + st).r) * 0.6; s += step(z, texture(uShadow, p.xy - st).r) * 0.6;
  s += step(z, texture(uShadow, p.xy + vec2(st.x, -st.y)).r) * 0.6; s += step(z, texture(uShadow, p.xy + vec2(-st.x, st.y)).r) * 0.6;
  return s / 7.6;
}
void main(){
  vec3 N = normalize(vN); vec3 V = normalize(uCam - vW);
  vec3 alb = vC * uTint;
  float texR = 0.5, texB = 0.5;
  if (uUseTex > 0.5) { vec4 t = texture(uTex, vU); alb = mix(alb, alb * t.rgb * 1.06 + t.rgb * 0.02, t.a); texR = t.r; texB = t.b; }
  float isG = step(0.5, uGroundMode);
  float wet = mix(uWet, uGroundWet, isG);
  float snowK = uSnow * isG;
  // 积雪：朝上的面逐渐泛白
  if (snowK > 0.001) {
    float up = clamp(N.y * 0.5 + 0.5, 0.0, 1.0);
    float sn = clamp(uUseTex > 0.5 ? texR : 0.5, 0.0, 1.0);
    float acc = smoothstep(0.42, 0.92, up + (sn - 0.5) * 0.55) * clamp(snowK * 1.5, 0.0, 1.0);
    alb = mix(alb, uSnowCol * (0.80 + sn * 0.38), acc);
  }
  // 淋湿：地面变暗、更反光
  alb *= mix(1.0, 0.68, wet * isG + (1.0 - isG) * wet * 0.35);
  float em = vM.y;
  float spec = vM.x * uSpecMul;
  vec3 L = normalize(uSunDir); float ndl = max(dot(N, L), 0.0);
  float sh = ndl > 0.0 ? shadowF() : 0.0;
  // 半兰伯特补光让暗部不至于死黑
  vec3 sun = uSunCol * uSunInt * (ndl * 0.88 + 0.12 * max(dot(N, L) * 0.5 + 0.5, 0.0)) * sh;
  float hemi = N.y * 0.5 + 0.5;
  vec3 amb = mix(uAmbGnd, uAmbSky, hemi) * uAmbInt * (0.72 + 0.28 * N.y * 0.5 + 0.14);
  vec3 col = alb * (sun + amb);
  // 高光（Blinn-Phong）
  vec3 H = normalize(L + V);
  float nh = max(dot(N, H), 0.0);
  col += uSunCol * uSunInt * sh * spec * pow(nh, 28.0) * 0.5 * step(0.02, ndl);
  col += alb * spec * pow(1.0 - max(dot(N, V), 0.0), 3.0) * 0.25 * (uSunCol * 0.6 + uAmbSky);
  // 湿地 / 积水反光
  if (wet > 0.01) {
    float pud = isG * smoothstep(0.50, 0.64, texB) * uUseTex;
    float wm = clamp(wet * mix(0.5, 1.0, isG), 0.0, 1.0) * (0.35 + 0.65 * pud) + wet * (1.0 - isG) * 0.5;
    col += uSunCol * uSunInt * sh * (pow(nh, 110.0) * 2.2 + pow(nh, 16.0) * 0.28) * wm * step(0.02, ndl);
    col += (uAmbSky * 0.9 + uSunCol * 0.22) * pow(1.0 - max(dot(N, V), 0.0), 4.0) * wm * 0.42 * isG;
  }
  // 点光源（前四盏：车头灯 / 爆炸 / 路灯）
  vec3 pd;
  pd = uPL0.xyz - vW; { float d2 = dot(pd, pd); float a = clamp(1.0 - d2 / (uPL0.w * uPL0.w), 0.0, 1.0); a *= a; float nl = max(dot(N, normalize(pd + vec3(0.0, 0.001, 0.0))), 0.0) * 0.8 + 0.2; col += alb * uPLC0 * a * nl; }
  pd = uPL1.xyz - vW; { float d2 = dot(pd, pd); float a = clamp(1.0 - d2 / (uPL1.w * uPL1.w), 0.0, 1.0); a *= a; float nl = max(dot(N, normalize(pd + vec3(0.0, 0.001, 0.0))), 0.0) * 0.8 + 0.2; col += alb * uPLC1 * a * nl; }
  pd = uPL2.xyz - vW; { float d2 = dot(pd, pd); float a = clamp(1.0 - d2 / (uPL2.w * uPL2.w), 0.0, 1.0); a *= a; float nl = max(dot(N, normalize(pd + vec3(0.0, 0.001, 0.0))), 0.0) * 0.8 + 0.2; col += alb * uPLC2 * a * nl; }
  pd = uPL3.xyz - vW; { float d2 = dot(pd, pd); float a = clamp(1.0 - d2 / (uPL3.w * uPL3.w), 0.0, 1.0); a *= a; float nl = max(dot(N, normalize(pd + vec3(0.0, 0.001, 0.0))), 0.0) * 0.8 + 0.2; col += alb * uPLC3 * a * nl; }
  // 自发光
  col += alb * em * 3.2 + alb * uEmit * 4.0;
  if (em > 1.5) col = alb * uEmit;               // 非受光粒子（雨雪沙尘）：直接使用顶点颜色
  col = mix(col, vec3(1.0, 0.96, 0.88) * 1.35 + alb * 0.8, uFlash);
  // 雾
  if (uFogOn > 0.5) {
    float dist = length(uCam - vW);
    float f = 1.0 - exp(-dist * uFogDens);
    float hf = uFogFall > 0.0 ? exp(-max(vW.y - uFogH, 0.0) * uFogFall) : 1.0;
    f = clamp(f * mix(1.0, 0.35 + hf * 0.9, uFogFall > 0.0 ? 1.0 : 0.0), 0.0, 0.96);
    col = mix(col, uFogCol, f);
  }
  o = vec4(col, uAlpha);
}`,
  shadowVS: `#version 300 es
layout(location=0) in vec3 aP;
uniform mat4 uModel, uVP;
void main(){ gl_Position = uVP * uModel * vec4(aP, 1.0); }`,
  shadowFS: `#version 300 es
precision mediump float;
void main(){}`,
  skyVS: `#version 300 es
out vec2 vNdc;
void main(){ vec2 p = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2); vNdc = p * 2.0 - 1.0; gl_Position = vec4(vNdc, 1.0, 1.0); }`,
  skyFS: `#version 300 es
precision highp float;
in vec2 vNdc;
uniform mat4 uInvVP; uniform vec3 uCam, uSunDir, uSunCol;
uniform vec3 uZenith, uHorizon, uGround, uSunset; uniform float uSunSize, uTime, uCloud, uStars, uMilky, uNight, uSunGlow, uOver, uStorm;
uniform vec2 uRes, uCloudOff;
out vec4 o;
float h21(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float vn(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(h21(i), h21(i + vec2(1, 0)), f.x), mix(h21(i + vec2(0, 1)), h21(i + vec2(1, 1)), f.x), f.y); }
float fbm(vec2 p){ float a = 0.5, s = 0.0; for (int i = 0; i < 5; i++) { s += a * vn(p); p = p * 2.03 + vec2(17.1, 9.2); a *= 0.5; } return s; }
void main(){
  vec4 p = uInvVP * vec4(vNdc, 1.0, 1.0); vec3 dir = normalize(p.xyz / p.w - uCam);
  vec3 L = normalize(uSunDir);
  float h = dir.y;
  float t = clamp(h, 0.0, 1.0);
  vec3 col = mix(uHorizon, uZenith, pow(t, 0.55));
  // 地平线附近被太阳染色的暖带
  float sunAz = max(dot(normalize(vec3(dir.x, 0.0, dir.z) + 1e-5), normalize(vec3(L.x, 0.0, L.z) + 1e-5)), 0.0);
  float band = exp(-abs(h) * 7.0);
  col = mix(col, uSunset, band * pow(sunAz, 3.0) * 0.85);
  col = mix(col, uSunset * 0.85 + uHorizon * 0.2, band * 0.22);
  // 太阳与光晕
  float sd = max(dot(dir, L), 0.0);
  float disk = smoothstep(1.0 - uSunSize, 1.0 - uSunSize * 0.55, sd);
  float glow = pow(sd, 48.0) * 0.55 * uSunGlow + pow(sd, 6.0) * 0.22 * uSunGlow;
  float halo = pow(max(dot(normalize(vec3(dir.x, max(h, 0.0), dir.z) + 1e-5), normalize(vec3(L.x, max(L.y, 0.0), L.z) + 1e-5)), 0.0), 22.0) * 0.5 * uSunGlow;
  col += uSunCol * (disk * 14.0 + glow + halo) * smoothstep(-0.06, 0.03, h);
  // 云
  if (h > 0.0) {
    float hh = h + 0.15;
    vec2 base = dir.xz / hh;
    float cov = 0.0, lit = 0.6;
    // —— 积云层：边缘清晰的团状白云（朝太阳方向二次采样做自阴影） ——
    {
      vec2 uv = base * 0.60 + uCloudOff;
      float n = fbm(uv * 0.52 + 3.1);
      float n2 = fbm(uv * 1.8 - uCloudOff * 0.62 + 11.0);
      float shape = n * 0.70 + n2 * 0.30;
      float th = 0.57 - uCloud * 0.28;
      float d = smoothstep(th, th + 0.13, shape);
      vec2 ss = normalize(vec2(L.x, L.z) + 1e-4) * 0.16;
      float nS = fbm((uv + ss) * 0.52 + 3.1) * 0.70 + fbm((uv + ss) * 1.8 - uCloudOff * 0.62 + 11.0) * 0.30;
      float shade = smoothstep(th - 0.02, th + 0.30, shape - (nS - shape) * 1.5 + 0.09);
      float puff = smoothstep(th + 0.01, th + 0.26, shape);
      lit = mix(0.26, 1.0, shade) * (0.70 + 0.30 * puff);
      cov = d;
    }
    vec3 cShade = mix(uZenith * 0.70 + uHorizon * 0.42, vec3(0.30, 0.36, 0.50) + uHorizon * 0.30, 0.5);
    cShade = mix(cShade, uHorizon * 0.80 + uSunset * 0.18, 0.28);
    vec3 cLit = mix(vec3(1.08), uSunCol, 0.45) * (1.58 + uSunGlow * 0.30);
    vec3 ccol = mix(cShade, cLit, clamp(lit, 0.0, 1.0));
    ccol = mix(ccol, ccol * mix(vec3(0.62, 0.66, 0.74), vec3(1.0), 1.0 - uStorm), uStorm * 0.55);
    // —— 阴云 / 雷暴：整片压低的乌云盖住天空 ——
    if (uOver > 0.01) {
      vec2 uv2 = base * 0.30 + uCloudOff * 1.8;
      float dn = fbm(uv2 * 1.05 + 21.0) * 0.62 + fbm(uv2 * 3.0 - uCloudOff * 0.9 + 5.0) * 0.38;
      float dcov = smoothstep(0.10, 0.66, dn + uOver * 0.46 - 0.10) * clamp(uOver * 1.25, 0.0, 1.0);
      float dl = smoothstep(0.34, 0.74, dn);
      vec3 dcol = mix(uZenith * 0.62 + uHorizon * 0.42, uHorizon * 1.12 + uZenith * 0.62, dl);
      dcol = mix(dcol, uHorizon * 0.85 + uZenith * 0.4, uStorm * 0.42 * (1.0 - dl * 0.6));
      dcol += uSunCol * pow(sd, 6.0) * 0.16 * (1.0 - uStorm * 0.7);
      ccol = mix(ccol, dcol, dcov * 0.95);
      cov = max(cov * (1.0 - dcov * 0.9), dcov);
    }
    // 太阳方向透光（银边）
    ccol += uSunCol * (pow(sd, 12.0) * 0.9 + pow(sd, 3.5) * 0.10) * (1.0 - uStorm * 0.72) * uSunGlow * (0.35 + 0.65 * cov);
    // 靠近地平线：云被大气吞没、融入地平线
    float hfade = smoothstep(0.0, 0.14, h);
    ccol = mix(uHorizon * 1.04, ccol, hfade * 0.5 + 0.5);
    col = mix(col, ccol, clamp(cov * hfade * 0.97, 0.0, 1.0));
    // 星空与银河
    if (uStars > 0.01) {
      vec2 sp = dir.xz / (h + 0.35) * 60.0; vec2 si = floor(sp); float sh = h21(si);
      vec2 sf = fract(sp) - 0.5; float st = smoothstep(0.1, 0.0, length(sf - (vec2(h21(si + 3.1), h21(si + 7.7)) - 0.5) * 0.6)) * step(0.955, sh);
      float tw = 0.6 + 0.4 * sin(uTime * 3.0 + sh * 60.0);
      vec3 mw = vec3(0.35, 0.42, 0.7) * pow(fbm(dir.xz * 2.2 + dir.y * 1.7 + 3.0), 3.0) * uMilky * 1.6;
      col += (vec3(0.9, 0.95, 1.0) * st * tw * 1.6 + mw) * uStars * smoothstep(0.02, 0.35, h) * (1.0 - cov * 0.7);
    }
  }
  // 地面以下：雾气
  if (h < 0.0) col = mix(uHorizon * 0.72 + uGround * 0.28, uGround, clamp(-h * 4.0, 0.0, 1.0));
  o = vec4(col, 1.0);
}`,
  postVS: `#version 300 es
out vec2 vUv;
void main(){ vec2 p = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2); vUv = p; gl_Position = vec4(p * 2.0 - 1.0, 0.0, 1.0); }`,
  /* 泛光：阈值 + 降采样（13 tap） */
  brightFS: `#version 300 es
precision highp float; in vec2 vUv; out vec4 o;
uniform sampler2D uTex; uniform vec2 uTexel; uniform float uThresh, uKnee;
void main(){
  vec3 c = vec3(0.0);
  c += texture(uTex, vUv + uTexel * vec2(-1, -1)).rgb; c += texture(uTex, vUv + uTexel * vec2(1, -1)).rgb;
  c += texture(uTex, vUv + uTexel * vec2(-1, 1)).rgb; c += texture(uTex, vUv + uTexel * vec2(1, 1)).rgb;
  c *= 0.25;
  float br = max(c.r, max(c.g, c.b));
  float soft = clamp(br - uThresh + uKnee, 0.0, 2.0 * uKnee); soft = soft * soft / (4.0 * uKnee + 1e-4);
  float k = max(soft, br - uThresh) / max(br, 1e-4);
  o = vec4(max(c * k, 0.0), 1.0);
}`,
  downFS: `#version 300 es
precision highp float; in vec2 vUv; out vec4 o;
uniform sampler2D uTex; uniform vec2 uTexel;
void main(){
  vec3 c = texture(uTex, vUv).rgb * 4.0;
  c += texture(uTex, vUv + uTexel * vec2(-1, 0)).rgb * 2.0; c += texture(uTex, vUv + uTexel * vec2(1, 0)).rgb * 2.0;
  c += texture(uTex, vUv + uTexel * vec2(0, -1)).rgb * 2.0; c += texture(uTex, vUv + uTexel * vec2(0, 1)).rgb * 2.0;
  c += texture(uTex, vUv + uTexel * vec2(-1, -1)).rgb; c += texture(uTex, vUv + uTexel * vec2(1, -1)).rgb;
  c += texture(uTex, vUv + uTexel * vec2(-1, 1)).rgb; c += texture(uTex, vUv + uTexel * vec2(1, 1)).rgb;
  o = vec4(c / 16.0, 1.0);
}`,
  blurFS: `#version 300 es
precision highp float; in vec2 vUv; out vec4 o;
uniform sampler2D uTex; uniform vec2 uDir;
void main(){
  vec3 c = texture(uTex, vUv).rgb * 0.2270270;
  c += texture(uTex, vUv + uDir * 1.3846153).rgb * 0.3162162; c += texture(uTex, vUv - uDir * 1.3846153).rgb * 0.3162162;
  c += texture(uTex, vUv + uDir * 3.2307692).rgb * 0.0702703; c += texture(uTex, vUv - uDir * 3.2307692).rgb * 0.0702703;
  o = vec4(c, 1.0);
}`,
  /* 体积光遮罩：亮部（天空/太阳）提取 */
  rayMaskFS: `#version 300 es
precision highp float; in vec2 vUv; out vec4 o;
uniform sampler2D uTex; uniform vec2 uTexel; uniform vec2 uSun; uniform float uAspect;
void main(){
  vec3 c = vec3(0.0);
  c += texture(uTex, vUv + uTexel * vec2(-1, -1)).rgb; c += texture(uTex, vUv + uTexel * vec2(1, -1)).rgb;
  c += texture(uTex, vUv + uTexel * vec2(-1, 1)).rgb; c += texture(uTex, vUv + uTexel * vec2(1, 1)).rgb;
  c *= 0.25;
  float br = max(c.r, max(c.g, c.b));
  // 只让真正的高光（受光面 / 云隙 / 太阳本体）进入光柱，普通被照亮的雾霾不参与
  float k = smoothstep(2.6, 6.5, br);
  // 权重收紧在太阳周围的小范围内，避免整屏被径向模糊抹成一片
  vec2 d = (vUv - uSun) * vec2(uAspect, 1.0);
  float w = exp(-dot(d, d) * 10.0);
  o = vec4(c * k * w, 1.0);
}`,
  raysFS: `#version 300 es
precision highp float; in vec2 vUv; out vec4 o;
uniform sampler2D uTex; uniform vec2 uSun;
void main(){
  vec2 d = (uSun - vUv) / 28.0;
  vec2 uv = vUv; vec3 c = vec3(0.0); float w = 1.0, ws = 0.0;
  for (int i = 0; i < 28; i++) { c += texture(uTex, uv).rgb * w; ws += w; w *= 0.988; uv += d; }
  o = vec4(c / ws, 1.0);
}`,
  compositeFS: `#version 300 es
precision highp float; in vec2 vUv; out vec4 o;
uniform sampler2D uScene, uB0, uB1, uB2, uRays;
uniform vec2 uRes; uniform float uTime, uExposure, uBloom, uRaysAmt, uVignette, uSat, uContrast, uGrain, uCA, uScan, uFlash, uFade, uSunVis, uDamage, uLetter, uDesat;
uniform vec3 uGrade, uLift, uSunCol;
uniform float uRain, uDust, uSnow, uEmber, uLightning; uniform vec3 uRainCol, uDustCol, uSnowCol;
vec3 aces(vec3 x){ return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0); }
float luma(vec3 c){ return dot(c, vec3(0.299, 0.587, 0.114)); }
float h21(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float vnz(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(h21(i), h21(i + vec2(1, 0)), f.x), mix(h21(i + vec2(0, 1)), h21(i + vec2(1, 1)), f.x), f.y); }
float fbmz(vec2 p){ float a = 0.5, s = 0.0; for (int i = 0; i < 4; i++) { s += a * vnz(p); p = p * 2.03 + vec2(13.1, 7.7); a *= 0.5; } return s; }
void main(){
  vec2 uv = vUv;
  vec2 cc = uv - 0.5;
  float r2 = dot(cc, cc);
  // 色散（边缘轻微）
  vec2 ca = cc * r2 * uCA;
  vec3 col;
  col.r = texture(uScene, uv - ca).r; col.g = texture(uScene, uv).g; col.b = texture(uScene, uv + ca).b;
  vec3 bl = texture(uB0, uv).rgb * 0.5 + texture(uB1, uv).rgb * 0.32 + texture(uB2, uv).rgb * 0.26;
  col += bl * uBloom;
  col += texture(uRays, uv).rgb * uRaysAmt * uSunVis;
  col *= uExposure;
  // 暗角 + 受击红晕
  float vg = 1.0 - uVignette * smoothstep(0.18, 0.75, r2 * 1.9);
  col *= vg;
  col = mix(col, vec3(0.75, 0.02, 0.0) * (0.35 + luma(col)), uDamage * smoothstep(0.18, 0.6, r2 * 1.6 + 0.12));
  col = aces(col);
  col = pow(col, vec3(1.0 / 2.2));
  // 调色：对比、饱和、分离色调
  col = (col - 0.5) * uContrast + 0.5;
  float l = dot(col, vec3(0.299, 0.587, 0.114));
  col = mix(vec3(l), col, uSat * (1.0 - uDesat));
  col = col * uGrade + uLift * (1.0 - l);
  col += vec3(-0.012, 0.0, 0.02) * (1.0 - l) * 0.9;
  // —— 天气覆盖层（屏幕空间） ——
  // 沙暴：迎面扑来的沙幕 + 贴地飞沙
  if (uDust > 0.01) {
    float aspect = uRes.x / uRes.y;
    vec2 duv = vec2((uv.x - 0.5) * aspect, uv.y);
    float t = uTime;
    // 团状翻滚的沙幕（各向同性噪声，避免横向条纹）
    float n1 = fbmz(duv * vec2(1.6, 1.9) + vec2(t * 0.42, t * 0.05));
    float n2 = fbmz(duv * vec2(3.4, 4.2) + vec2(t * 0.9, -t * 0.10) + 7.0);
    float cloud = smoothstep(0.24, 0.86, n1 * 0.62 + n2 * 0.38 + uDust * 0.16);
    float low = smoothstep(0.25, 1.0, uv.y);                       // 越靠近地面沙尘越浓
    float veil = clamp(uDust * (0.20 + 0.42 * cloud + 0.34 * low), 0.0, 0.84);
    col = mix(col, uDustCol * (0.66 + 0.52 * cloud), veil * 0.78);
    // 极细的飞沙颗粒（高频率、低强度，只增加一点沙砾感）
    vec2 gq = vec2(duv.x * 110.0 + t * 14.0, duv.y * 140.0 + sin(duv.x * 9.0 + t * 2.0) * 0.6);
    float grain = vnz(gq) * vnz(gq * 1.6 + 3.1);
    grain = smoothstep(0.50, 0.86, grain);
    col += uDustCol * grain * uDust * 0.085;
    // 沙暴边缘压暗（风墙包围感）
    col *= 1.0 - uDust * 0.40 * smoothstep(0.07, 0.5, r2 * 1.5);
  }
  // 暴雪：扑面的大片雪花 + 冷白帷幕
  if (uSnow > 0.01) {
    float aspect = uRes.x / uRes.y;
    float t = uTime;
    vec3 sf = vec3(0.0);
    for (int k = 0; k < 2; k++) {
      float scale = k == 0 ? 13.0 : 26.0;
      vec2 q = vec2((uv.x - 0.5) * aspect, uv.y) * scale;
      q += vec2(t * (0.55 + float(k) * 0.65), t * (1.05 + float(k) * 0.75)) * (k == 0 ? 1.0 : 1.25);
      vec2 id = floor(q), f = fract(q) - 0.5;
      float rnd = h21(id + float(k) * 17.0);
      vec2 off = (vec2(h21(id + 3.7), h21(id + 9.1)) - 0.5) * 0.7;
      float sway = sin(t * 1.7 + rnd * 30.0) * 0.16;
      float d = length((f - off) * vec2(1.0, 1.25) - vec2(sway, 0.0));
      float fl = smoothstep(0.20, 0.03, d) * step(0.42, rnd) * (0.55 + 0.45 * sin(t * 2.3 + rnd * 40.0));
      sf += vec3(fl) * (k == 0 ? 0.9 : 0.6);
    }
    col = mix(col, col * 0.86 + uSnowCol * 0.08, clamp(uSnow * 0.20, 0.0, 0.24));
    col += uSnowCol * sf * uSnow * 0.62;
    col = mix(col, vec3(luma(col)), clamp(uSnow * 0.06, 0.0, 0.14));
    col *= 1.0 - uSnow * 0.14 * smoothstep(0.06, 0.5, r2 * 1.5);
  }
  // 暴雨：斜向雨线 + 水汽 + 飞溅水花
  if (uRain > 0.01) {
    float aspect = uRes.x / uRes.y;
    float t = uTime;
    vec2 ruv = vec2((uv.x - 0.5) * aspect + uv.y * 0.16, uv.y);
    vec3 st = vec3(0.0);
    for (int k = 0; k < 2; k++) {
      float sc = k == 0 ? 1.0 : 1.7;
      vec2 q = vec2(ruv.x * 70.0 * sc + 0.37 * sin(ruv.y * 9.0 + float(k)), ruv.y * 2.6 * sc);
      q.y -= t * (9.0 + float(k) * 5.0);
      vec2 id = floor(q); vec2 f = fract(q);
      float rnd = h21(id + float(k) * 31.0);
      float on = step(0.62, rnd);
      float ln = smoothstep(0.0, 0.10, f.y) * smoothstep(0.55, 0.25, f.y) * smoothstep(0.10, 0.0, abs(f.x - 0.5 - (rnd - 0.5) * 0.2));
      st += vec3(ln * on * (0.5 + 0.5 * rnd) * (k == 0 ? 1.0 : 0.55));
    }
    // 近地平线溅起的水雾
    float mist = fbmz(vec2(ruv.x * 5.0 + t * 0.4, uv.y * 16.0 - t * 2.2));
    col = mix(col, uRainCol, clamp(uRain * 0.10 + uRain * 0.20 * mist * smoothstep(0.35, 1.0, uv.y), 0.0, 0.36));
    col += uRainCol * st * uRain * 0.42;
    col *= 1.0 - uRain * 0.30 * smoothstep(0.04, 0.5, r2 * 1.4);
  }
  // 余烬：上升的橙色火星
  if (uEmber > 0.01) {
    float aspect = uRes.x / uRes.y; float t = uTime;
    vec2 q = vec2((uv.x - 0.5) * aspect * 10.0, uv.y * 7.0 + t * 1.1);
    q.x += sin(q.y * 2.3 + t) * 0.5;
    vec2 id = floor(q), f = fract(q) - 0.5;
    float rnd = h21(id); vec2 off = (vec2(h21(id + 2.3), h21(id + 6.1)) - 0.5) * 0.8;
    float d = length(f - off); float fl = smoothstep(0.09, 0.0, d) * step(0.72, rnd) * (0.5 + 0.5 * sin(t * 6.0 + rnd * 50.0));
    col += vec3(1.0, 0.55, 0.18) * fl * uEmber * 0.9;
    col = mix(col, vec3(0.85, 0.42, 0.22), uEmber * 0.06);
  }
  // 闪电：冷白闪烁 + 画面偏蓝
  if (uLightning > 0.001) {
    col = mix(col, col * 1.15 + vec3(0.16, 0.21, 0.34), clamp(uLightning * 0.62, 0.0, 0.62));
  }
  // 胶片颗粒
  float g = h21(uv * uRes + fract(uTime) * 91.7) - 0.5;
  col += g * uGrain;
  col = mix(col, vec3(1.0, 0.97, 0.9), uFlash);
  col *= 1.0 - uFade;
  if (uScan > 0.5) col *= 0.86 + 0.14 * sin(uv.y * uRes.y * 3.14159);
  if (uLetter > 0.0) { if (uv.y < uLetter || uv.y > 1.0 - uLetter) col = vec3(0.0); }
  o = vec4(col, 1.0);
}`,
  /* 粒子 / 公告板：带深度测试的实例化四边形（CPU 打包） */
  partVS: `#version 300 es
layout(location=0) in vec3 aP; layout(location=1) in vec2 aUV; layout(location=2) in vec4 aC;
uniform mat4 uVP;
out vec2 vUV; out vec4 vC;
void main(){ vUV = aUV; vC = aC; gl_Position = uVP * vec4(aP, 1.0); }`,
  partFS: `#version 300 es
precision highp float; in vec2 vUV; in vec4 vC; out vec4 o;
uniform float uAdd, uSoft, uGain;
void main(){
  float a = 1.0;
  if (uSoft > 0.5) { vec2 d = vUV - 0.5; float r = dot(d, d) * 4.0; a = clamp(1.0 - r, 0.0, 1.0); a *= a; }
  if (uAdd > 0.5) o = vec4(vC.rgb * vC.a * a * uGain, vC.a * a);
  else o = vec4(vC.rgb, vC.a * a);
}`,
  /* 天气粒子：近裁剪面裁剪的公告板（雨丝 / 雪片 / 沙粒 / 火花），颜色由顶点给出 */
  wxVS: `#version 300 es
layout(location=0) in vec3 aP; layout(location=1) in vec2 aUV; layout(location=2) in vec4 aC; layout(location=3) in float aShape;
uniform mat4 uVP, uVPt; uniform vec3 uCam;
out vec2 vUV; out vec4 vC; out float vShape;
void main(){
  vUV = aUV; vC = aC; vShape = aShape;
  vec4 w = vec4(aP, 1.0);
  gl_Position = uVP * w;
  if (gl_Position.w < 0.22) {
    vec4 cl = w; cl.z += (0.22 - gl_Position.w) / uVP[3][3];
    gl_Position = uVP * cl;
  } else {
    vec3 dv = uCam - aP;
    if (dot(dv, dv) > 170.0 * 170.0) gl_Position = vec4(3.0, 3.0, 3.0, 1.0);
  }
}`,
  wxFS: `#version 300 es
precision highp float; in vec2 vUV; in vec4 vC; in float vShape; out vec4 o;
void main(){
  vec2 d = vUV - 0.5;
  float a;
  if (vShape < 0.5) {                       // 圆点 / 柔边
    float r = dot(d, d) * 4.0; a = clamp(1.0 - r, 0.0, 1.0); a = a * a * (3.0 - 2.0 * a);
  } else if (vShape < 1.5) {                // 六角雪花：清晰的六出冰晶 + 中心亮点
    float ang = atan(d.y, d.x);
    float r = length(d) * 2.0;
    float star = pow(0.5 + 0.5 * cos(ang * 6.0 + 1.57), 3.0);
    float arms = smoothstep(0.30 + 0.62 * star, 0.0, r + 0.06);
    float core = smoothstep(0.34, 0.05, r);
    a = clamp(arms + core * 0.5, 0.0, 1.0); a = a * a * (3.0 - 2.0 * a);
  } else if (vShape < 2.5) {                // 雨丝：中间亮、两端收尖的细长条
    float cx = 1.0 - abs(d.x) * 2.0;
    a = pow(clamp(cx, 0.0, 1.0), 2.2) * smoothstep(0.5, 0.12, abs(d.y));
  } else {                                  // 能量束 / 闪电：沿长轴的内核 + 外晕
    float across = d.y * 2.0, along = abs(d.x) * 2.0;
    float core = exp(-across * across * 16.0);
    float halo = exp(-across * across * 2.4) * 0.32;
    float ends = smoothstep(1.0, 0.70, along);
    a = clamp((core + halo) * ends * vC.a, 0.0, 1.5);
  }
  o = vec4(vC.rgb, vC.a * a);
}`,
  /* 阴影贴图可视化 / 调试用纯色 */
  solidFS: `#version 300 es
precision highp float; uniform vec4 uColor; out vec4 o; void main(){ o = uColor; }`,
  solidVS: `#version 300 es
uniform mat4 uVP, uModel; layout(location=0) in vec3 aP;
void main(){ gl_Position = uVP * uModel * vec4(aP, 1.0); }`,
  /* 水面 */
  waterVS: `#version 300 es
layout(location=0) in vec3 aP; uniform mat4 uVP, uModel;
out vec3 vW; void main(){ vec4 w = uModel * vec4(aP, 1.0); vW = w.xyz; gl_Position = uVP * w; }`,
  waterFS: `#version 300 es
precision highp float; in vec3 vW; out vec4 o;
uniform vec3 uCam, uSunDir, uSunCol, uDeep, uShallow, uSky, uHorizon;
uniform float uTime, uSunInt, uAmbInt, uFogDens, uFogOn; uniform vec3 uFogCol;
float h21(vec2 p){ p = fract(p * vec2(127.1, 311.7)); p += dot(p, p + 34.5); return fract(p.x * p.y); }
float vn(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(h21(i), h21(i + vec2(1, 0)), f.x), mix(h21(i + vec2(0, 1)), h21(i + vec2(1, 1)), f.x), f.y); }
float wh(vec2 p){ return vn(p * 0.55 + vec2(uTime * 0.22, uTime * 0.13)) * 0.55 + vn(p * 1.31 - vec2(uTime * 0.31, -uTime * 0.17)) * 0.3 + vn(p * 2.9 + vec2(uTime * 0.5, uTime * 0.4)) * 0.15; }
void main(){
  vec2 p = vW.xz; float e = 0.35;
  float h0 = wh(p), hx = wh(p + vec2(e, 0.0)), hz = wh(p + vec2(0.0, e));
  vec3 N = normalize(vec3((h0 - hx) * 1.6, e, (h0 - hz) * 1.6));
  vec3 V = normalize(uCam - vW);
  vec3 L = normalize(uSunDir);
  float fres = pow(1.0 - max(dot(N, V), 0.0), 4.0);
  vec3 R = reflect(-V, N);
  float sky = clamp(R.y * 0.5 + 0.5, 0.0, 1.0);
  vec3 refl = mix(uHorizon, uSky, pow(sky, 0.6));
  float waveH = clamp(h0 * 0.75 + 0.15, 0.0, 1.0);
  float depth = smoothstep(0.15, 0.75, waveH);
  vec3 body = mix(uShallow, uDeep, depth) * (uAmbInt * 0.75 + uSunInt * 0.12 * max(L.y, 0.0));
  vec3 col = mix(body, refl, clamp(fres * 1.15 + 0.06, 0.0, 0.92));
  vec3 H = normalize(L + V);
  col += uSunCol * uSunInt * pow(max(dot(N, H), 0.0), 220.0) * 2.2;
  col += uSunCol * uSunInt * pow(max(dot(N, H), 0.0), 24.0) * 0.12;
  // 岸边白沫：靠亮度噪声的浪线
  float foam = smoothstep(0.72, 0.86, vn(p * 0.8 + vec2(uTime * 0.25, 0.0))) * 0.0;
  col += vec3(foam);
  if (uFogOn > 0.5) { float f = 1.0 - exp(-length(uCam - vW) * uFogDens); col = mix(col, uFogCol, clamp(f, 0.0, 0.96)); }
  o = vec4(col, 1.0);
}`,
};

/* ---------- 初始化 ---------- */
GLR.init = function () {
  const cv = document.getElementById('gl');
  const gl = cv.getContext('webgl2', { antialias: false, alpha: false, depth: false, stencil: false, powerPreference: 'high-performance', preserveDrawingBuffer: true });
  if (!gl) return false;
  this.gl = gl; this.canvas = cv;
  this.hdr = !!gl.getExtension('EXT_color_buffer_float');
  gl.getExtension('OES_texture_float_linear');
  const ext = gl.getExtension('EXT_texture_filter_anisotropic');
  this.aniso = ext ? ext.MAX_TEXTURE_MAX_ANISOTROPY_EXT : 0;
  this._progs.lit = this.mkProgRaw(SH.litVS, SH.litFS); this._progs.sky = this.mkProgRaw(SH.skyVS, SH.skyFS);
  this._progs.composite = this.mkProgRaw(SH.postVS, SH.compositeFS);
  this._progs.shadow = this.mkProgRaw(SH.shadowVS, SH.shadowFS);
  this._progs.solid = this.mkProgRaw(SH.solidVS, SH.solidFS);
  this._progs.bright = this.mkProgRaw(SH.postVS, SH.brightFS);
  this._progs.down = this.mkProgRaw(SH.postVS, SH.downFS);
  this._progs.blur = this.mkProgRaw(SH.postVS, SH.blurFS);
  this._progs.raymask = this.mkProgRaw(SH.postVS, SH.rayMaskFS);
  this._progs.rays = this.mkProgRaw(SH.postVS, SH.raysFS);
  this._progs.partAdd = this.mkProgRaw(SH.partVS, SH.partFS);
  this._progs.wx = this.mkProgRaw(SH.wxVS, SH.wxFS);
  this._progs.water = this.mkProgRaw(SH.waterVS, SH.waterFS);
  // 全屏三角形 VAO
  this._emptyVao = gl.createVertexArray();
  this._shadowTex = gl.createTexture(); this._shadowFbo = gl.createFramebuffer();
  gl.bindTexture(gl.TEXTURE_2D, this._shadowTex);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.DEPTH_COMPONENT24, this.shadowSize, this.shadowSize, 0, gl.DEPTH_COMPONENT, gl.UNSIGNED_INT, null);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  gl.bindFramebuffer(gl.FRAMEBUFFER, this._shadowFbo); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, this._shadowTex, 0);
  gl.drawBuffers([gl.NONE]); gl.readBuffer(gl.NONE);
  gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  // 粒子动态缓冲
  this._partVao = gl.createVertexArray(); this._partBuf = gl.createBuffer();
  gl.bindVertexArray(this._partVao); gl.bindBuffer(gl.ARRAY_BUFFER, this._partBuf);
  gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 48, 0);
  gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 2, gl.FLOAT, false, 48, 12);
  gl.enableVertexAttribArray(2); gl.vertexAttribPointer(2, 4, gl.FLOAT, false, 48, 20);
  gl.enableVertexAttribArray(3); gl.vertexAttribPointer(3, 1, gl.FLOAT, false, 48, 36);
  gl.enableVertexAttribArray(4); gl.vertexAttribPointer(4, 1, gl.FLOAT, false, 48, 40);
  gl.enableVertexAttribArray(5); gl.vertexAttribPointer(5, 1, gl.FLOAT, false, 48, 44);
  gl.bindVertexArray(null);
  // 天气粒子（顶点布局 10 float：xyz uv rgba shape）
  this._wxVao = gl.createVertexArray(); this._wxBuf = gl.createBuffer();
  gl.bindVertexArray(this._wxVao); gl.bindBuffer(gl.ARRAY_BUFFER, this._wxBuf);
  gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 40, 0);
  gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 2, gl.FLOAT, false, 40, 12);
  gl.enableVertexAttribArray(2); gl.vertexAttribPointer(2, 4, gl.FLOAT, false, 40, 20);
  gl.enableVertexAttribArray(3); gl.vertexAttribPointer(3, 1, gl.FLOAT, false, 40, 36);
  gl.bindVertexArray(null);
  this._wxData = new Float32Array(14000 * 6 * 10);
  gl.enable(gl.DEPTH_TEST); gl.depthFunc(gl.LEQUAL); gl.enable(gl.CULL_FACE); gl.cullFace(gl.BACK);
  return true;
};
/* 天气粒子绘制：list 元素 {x,y,z,ax,ay,az,bx,by,bz,r,g,b,a,shape}（ax..bz 为公告板半轴向量，a 为 0..1 浓度） */
GLR.drawWeather = function (vp, eye, list) {
  const gl = this.gl; if (!list || !list.length) return 0;
  const data = this._wxData, cap = 14000; let cnt = 0;
  const m2 = vp[3], m6 = vp[7], m10 = vp[11], m14 = vp[15], near = 0.55;
  for (const p of list) {
    if (cnt >= cap) break;
    const x0 = p.x - p.ax - p.bx, y0 = p.y - p.ay - p.by, z0 = p.z - p.az - p.bz;
    const x1 = p.x + p.ax - p.bx, y1 = p.y + p.ay - p.by, z1 = p.z + p.az - p.bz;
    const x2 = p.x + p.ax + p.bx, y2 = p.y + p.ay + p.by, z2 = p.z + p.az + p.bz;
    const x3 = p.x - p.ax + p.bx, y3 = p.y - p.ay + p.by, z3 = p.z - p.az + p.bz;
    // 观察空间 z（负数朝前）：-z < near 的顶点被剔除（快筛：四点全在近裁剪面以内才跳过整片）
    if ((m2 * x0 + m6 * y0 + m10 * z0 + m14) < near && (m2 * x1 + m6 * y1 + m10 * z1 + m14) < near && (m2 * x2 + m6 * y2 + m10 * z2 + m14) < near && (m2 * x3 + m6 * y3 + m10 * z3 + m14) < near) continue;
    const o = cnt * 60, a = p.a, r = p.r, g = p.g, b = p.b, sh = p.shape || 0;
    const put = (k, x, y, z, u, v) => { const q = o + k * 10; data[q] = x; data[q + 1] = y; data[q + 2] = z; data[q + 3] = u; data[q + 4] = v; data[q + 5] = r; data[q + 6] = g; data[q + 7] = b; data[q + 8] = a; data[q + 9] = sh; };
    put(0, x0, y0, z0, 0, 0); put(1, x1, y1, z1, 1, 0); put(2, x2, y2, z2, 1, 1);
    put(3, x0, y0, z0, 0, 0); put(4, x2, y2, z2, 1, 1); put(5, x3, y3, z3, 0, 1);
    cnt++;
  }
  if (!cnt) return 0;
  const pr = this._progs.wx; gl.useProgram(pr.p); this._curProg = null;
  gl.uniformMatrix4fv(pr.u.uVP, false, vp); gl.uniform3fv(pr.u.uCam, eye);
  gl.bindVertexArray(this._wxVao); gl.bindBuffer(gl.ARRAY_BUFFER, this._wxBuf);
  gl.depthMask(false); gl.disable(gl.CULL_FACE); gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
  gl.bufferData(gl.ARRAY_BUFFER, data.subarray(0, cnt * 60), gl.DYNAMIC_DRAW);
  gl.drawArrays(gl.TRIANGLES, 0, cnt * 6);
  gl.disable(gl.BLEND); gl.enable(gl.CULL_FACE); gl.depthMask(true);
  gl.bindVertexArray(null); this._curProg = null; this.setupLit();
  return cnt;
};
GLR.mkProgRaw = function (vs, fs) {
  const gl = this.gl, sh = (t, s) => { const o = gl.createShader(t); gl.shaderSource(o, s); gl.compileShader(o); if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) throw new Error('shader: ' + gl.getShaderInfoLog(o) + '\n' + s.split('\n').slice(0, 4).join('\n')); return o; };
  const p = gl.createProgram(); gl.attachShader(p, sh(gl.VERTEX_SHADER, vs)); gl.attachShader(p, sh(gl.FRAGMENT_SHADER, fs)); gl.linkProgram(p);
  if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error('link: ' + gl.getProgramInfoLog(p));
  const u = {}; const n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS);
  for (let i = 0; i < n; i++) { const info = gl.getActiveUniform(p, i); const nm = info.name.replace('[0]', ''); u[nm] = gl.getUniformLocation(p, nm); }
  return { p, u };
};


GLR.resize = function () {
  const cv = this.canvas, dpr = Math.min(window.devicePixelRatio || 1, 2);
  const cw = window.innerWidth, ch = window.innerHeight;
  this.dpr = dpr; this.W = cw; this.H = ch;
  // 内部渲染分辨率 = CSS 尺寸 × dpr × 自适应 scale
  if (!this._scaleSet) { this.scale = (typeof Gfx !== 'undefined' && Gfx.q) ? Gfx.q.scale : 1; this._scaleSet = true; }
  const bufW = Math.max(2, Math.round(cw * dpr * this.scale)), bufH = Math.max(2, Math.round(ch * dpr * this.scale));
  if (cv.width !== bufW || cv.height !== bufH) { cv.width = bufW; cv.height = bufH; }
  cv.style.width = cw + 'px'; cv.style.height = ch + 'px';
  if (this.rw !== bufW || this.rh !== bufH) { this.rw = bufW; this.rh = bufH; this.makeTargets(); }
  const ui = document.getElementById('ui');
  if (ui.width !== Math.round(cw * dpr) || ui.height !== Math.round(ch * dpr)) { ui.width = Math.round(cw * dpr); ui.height = Math.round(ch * dpr); }
  ui.style.width = cw + 'px'; ui.style.height = ch + 'px';
};
GLR.setScale = function (s) {
  s = clamp(s, 0.4, 1.0); if (Math.abs(s - this.scale) < 0.01) return;
  this.scale = s; const cv = this.canvas;
  cv.width = Math.max(2, Math.round(this.W * this.dpr * s)); cv.height = Math.max(2, Math.round(this.H * this.dpr * s));
  this.rw = cv.width; this.rh = cv.height; this.makeTargets();
};
GLR.mkTex = function (w, h, internal, format, type, filter) {
  const gl = this.gl, t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
  gl.texImage2D(gl.TEXTURE_2D, 0, internal, w, h, 0, format, type, null);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, filter || gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, filter || gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  return t;
};
GLR.makeTargets = function () {
  const gl = this.gl, w = this.rw, h = this.rh;
  for (const k in this._rt) { const r = this._rt[k]; if (r.fbo) gl.deleteFramebuffer(r.fbo); if (r.tex) gl.deleteTexture(r.tex); if (r.depth) gl.deleteTexture(r.depth); if (r.rbo) gl.deleteRenderbuffer(r.rbo); }
  this._rt = {};
  const mk = (name, tw, th, opt) => {
    opt = opt || {}; const r = { w: tw, h: th, fbo: gl.createFramebuffer() };
    gl.bindFramebuffer(gl.FRAMEBUFFER, r.fbo);
    const useHdr = opt.hdr !== false && this.hdr;
    r.tex = this.mkTex(tw, th, useHdr ? gl.RGBA16F : gl.RGBA8, gl.RGBA, useHdr ? gl.HALF_FLOAT : gl.UNSIGNED_BYTE);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, r.tex, 0);
    if (opt.depth) {
      r.depth = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, r.depth);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.DEPTH_COMPONENT24, tw, th, 0, gl.DEPTH_COMPONENT, gl.UNSIGNED_INT, null);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, r.depth, 0);
    }
    gl.bindFramebuffer(gl.FRAMEBUFFER, null); this._rt[name] = r; return r;
  };
  mk('scene', w, h, { depth: true });
  const hw = Math.max(2, w >> 1), hh = Math.max(2, h >> 1);
  mk('b0a', hw, hh); mk('b0b', hw, hh);
  mk('b1a', Math.max(2, hw >> 1), Math.max(2, hh >> 1)); mk('b1b', Math.max(2, hw >> 1), Math.max(2, hh >> 1));
  mk('b2a', Math.max(2, hw >> 2), Math.max(2, hh >> 2)); mk('b2b', Math.max(2, hw >> 2), Math.max(2, hh >> 2));
  mk('rayA', Math.max(2, w >> 2), Math.max(2, h >> 2)); mk('rayB', Math.max(2, w >> 2), Math.max(2, h >> 2));
};

/* ---------- 网格构建 ---------- */
class MB {
  constructor() { this.p = []; this.n = []; this.c = []; this.m = []; this.u = []; this.i = []; this.nv = 0; }
  vert(x, y, z, nx, ny, nz, col, spec, emit, u, v) {
    this.p.push(x, y, z); const l = Math.hypot(nx, ny, nz) || 1; this.n.push(nx / l, ny / l, nz / l);
    this.c.push(col[0], col[1], col[2]); this.m.push(spec || 0, emit || 0); this.u.push(u || 0, v || 0); return this.nv++;
  }
  tri(a, b, c) { this.i.push(a, b, c); }
  quad(a, b, c, d) { this.i.push(a, b, c, a, c, d); }
  /* 平面四边形（顶点逆时针朝外） */
  face(p0, p1, p2, p3, col, spec, emit, uvs) {
    const e1 = [p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]], e2 = [p3[0] - p0[0], p3[1] - p0[1], p3[2] - p0[2]];
    const n = V3.cross(e1, e2);
    const u = uvs || [[0, 0], [1, 0], [1, 1], [0, 1]];
    const a = this.vert(p0[0], p0[1], p0[2], n[0], n[1], n[2], col, spec, emit, u[0][0], u[0][1]);
    const b = this.vert(p1[0], p1[1], p1[2], n[0], n[1], n[2], col, spec, emit, u[1][0], u[1][1]);
    const c = this.vert(p2[0], p2[1], p2[2], n[0], n[1], n[2], col, spec, emit, u[2][0], u[2][1]);
    const d = this.vert(p3[0], p3[1], p3[2], n[0], n[1], n[2], col, spec, emit, u[3][0], u[3][1]);
    this.quad(a, b, c, d);
  }
  /* 轴对齐盒子：中心 (cx,cy,cz)，尺寸 (sx,sy,sz)。o: {ry, rx, rz, top, bot, side, spec, emit, px,py,pz (枢轴), taper} */
  box(cx, cy, cz, sx, sy, sz, col, o) {
    o = o || {}; const hx = sx / 2, hy = sy / 2, hz = sz / 2;
    const P = (x, y, z) => [cx + x, cy + y, cz + z];
    const side = o.side || col, top = o.top || col, bot = o.bot || col, sp = o.spec || 0, em = o.emit || 0;
    const tp = o.taper || 0; // 顶部收缩量（金字塔台）
    // 6 个面，朝外（右侧 +x，上 +y，前 +z）
    const tx = tp || 0;
    this.face(P(-hx, -hy, hz), P(hx, -hy, hz), P(hx - tx, hy, hz - tx), P(-hx + tx, hy, hz - tx), side, sp, em);   // +z
    this.face(P(hx, -hy, -hz), P(-hx, -hy, -hz), P(-hx + tx, hy, -hz + tx), P(hx - tx, hy, -hz + tx), side, sp, em); // -z
    this.face(P(hx, -hy, hz), P(hx, -hy, -hz), P(hx - tx, hy, -hz + tx), P(hx - tx, hy, hz - tx), side, sp, em);   // +x
    this.face(P(-hx, -hy, -hz), P(-hx, -hy, hz), P(-hx + tx, hy, hz - tx), P(-hx + tx, hy, -hz + tx), side, sp, em); // -x
    this.face(P(-hx + tx, hy, hz - tx), P(hx - tx, hy, hz - tx), P(hx - tx, hy, -hz + tx), P(-hx + tx, hy, -hz + tx), top, sp, em); // +y
    this.face(P(-hx, -hy, -hz), P(hx, -hy, -hz), P(hx, -hy, hz), P(-hx, -hy, hz), bot, sp, em);                  // -y
    if (o.px || o.py || o.pz) { /* 枢轴旋转：把刚加入的顶点绕枢轴旋转 */ }
    return this;
  }
  /* 绕 Y 轴旋转某范围顶点（从 from 开始），枢轴 (ox,oy,oz) */
  rotY(from, ang, ox, oy, oz) {
    const c = Math.cos(ang), s = Math.sin(ang);
    for (let v = from; v < this.nv; v++) {
      const x = this.p[v * 3] - ox, z = this.p[v * 3 + 2] - oz; this.p[v * 3] = ox + x * c + z * s; this.p[v * 3 + 2] = oz - x * s + z * c;
      const nx = this.n[v * 3], nz = this.n[v * 3 + 2]; this.n[v * 3] = nx * c + nz * s; this.n[v * 3 + 2] = -nx * s + nz * c;
    }
    return this;
  }
  rotX(from, ang, ox, oy, oz) {
    const c = Math.cos(ang), s = Math.sin(ang);
    for (let v = from; v < this.nv; v++) {
      const y = this.p[v * 3 + 1] - oy, z = this.p[v * 3 + 2] - oz; this.p[v * 3 + 1] = oy + y * c - z * s; this.p[v * 3 + 2] = oz + y * s + z * c;
      const ny = this.n[v * 3 + 1], nz = this.n[v * 3 + 2]; this.n[v * 3 + 1] = ny * c - nz * s; this.n[v * 3 + 2] = ny * s + nz * c;
    }
    return this;
  }
  rotZ(from, ang, ox, oy, oz) {
    const c = Math.cos(ang), s = Math.sin(ang);
    for (let v = from; v < this.nv; v++) {
      const x = this.p[v * 3] - ox, y = this.p[v * 3 + 1] - oy; this.p[v * 3] = ox + x * c - y * s; this.p[v * 3 + 1] = oy + x * s + y * c;
      const nx = this.n[v * 3], ny = this.n[v * 3 + 1]; this.n[v * 3] = nx * c - ny * s; this.n[v * 3 + 1] = nx * s + ny * c;
    }
    return this;
  }
  /* 平移某范围顶点 */
  move(from, dx, dy, dz) { for (let v = from; v < this.nv; v++) { this.p[v * 3] += dx; this.p[v * 3 + 1] += dy; this.p[v * 3 + 2] += dz; } return this; }
  scaleFrom(from, s, ox, oy, oz) { for (let v = from; v < this.nv; v++) { this.p[v * 3] = ox + (this.p[v * 3] - ox) * s; this.p[v * 3 + 1] = oy + (this.p[v * 3 + 1] - oy) * s; this.p[v * 3 + 2] = oz + (this.p[v * 3 + 2] - oz) * s; } return this; }
  /* 沿任意轴线的圆柱/圆台（a→b，半径 r1/r2，seg 边） */
  cyl(ax, ay, az, bx, by, bz, r1, r2, seg, col, o) {
    o = o || {}; const sp = o.spec || 0, em = o.emit || 0, colB = o.colB || col, cap = o.cap !== false;
    const d = [bx - ax, by - ay, bz - az], L = Math.hypot(d[0], d[1], d[2]) || 1; const u = [d[0] / L, d[1] / L, d[2] / L];
    const t = Math.abs(u[1]) < 0.9 ? [0, 1, 0] : [1, 0, 0];
    const e1 = V3.norm(V3.cross(t, u)), e2 = V3.cross(u, e1);
    const ring = (x, y, z, r, i) => { const a = i / seg * TAU, c = Math.cos(a), s = Math.sin(a); return [x + (e1[0] * c + e2[0] * s) * r, y + (e1[1] * c + e2[1] * s) * r, z + (e1[2] * c + e2[2] * s) * r]; };
    const base = this.nv;
    for (let i = 0; i <= seg; i++) {
      const p0 = ring(ax, ay, az, r1, i), p1 = ring(bx, by, bz, r2, i);
      const n0 = ring(0, 0, 0, 1, i), nn = [n0[0], n0[1], n0[2]];
      const sh = o.flat ? 0 : (0.82 + 0.18 * Math.sin(i / seg * TAU)); // 轻微明暗变化增加体积感
      let c0 = typeof col === 'string' ? col3(col) : col; let cb = typeof colB === 'string' ? colB : colB;
      this.vert(p0[0], p0[1], p0[2], nn[0], nn[1], nn[2], mul3(c0, sh), sp, em, i / seg, 0);
      this.vert(p1[0], p1[1], p1[2], nn[0], nn[1], nn[2], mul3(cb, sh), sp, em, i / seg, 1);
    }
    for (let i = 0; i < seg; i++) { const a = base + i * 2; this.tri(a, a + 2, a + 1); this.tri(a + 1, a + 2, a + 3); }
    if (cap) {
      const cn = [u[0], u[1], u[2]];
      const cA = this.vert(ax, ay, az, -cn[0], -cn[1], -cn[2], typeof col === 'string' ? col3(col) : col, sp, em), cB = this.vert(bx, by, bz, cn[0], cn[1], cn[2], typeof colB === 'string' ? col3(colB) : colB, sp, em);
      const rA = this.nv, rB = this.nv;
      for (let i = 0; i <= seg; i++) {
        const p0 = ring(ax, ay, az, r1, i), p1 = ring(bx, by, bz, r2, i);
        this.vert(p0[0], p0[1], p0[2], -cn[0], -cn[1], -cn[2], typeof col === 'string' ? col3(col) : col, sp, em);
        this.vert(p1[0], p1[1], p1[2], cn[0], cn[1], cn[2], typeof colB === 'string' ? col3(colB) : colB, sp, em);
      }
      for (let i = 0; i < seg; i++) { this.tri(cA, rA + i * 2 + 2, rA + i * 2); this.tri(cB, rB + i * 2 + 1, rB + i * 2 + 3); }
    }
    return this;
  }
  /* 低多边形球 / 椭球 */
  sph(cx, cy, cz, rx, ry, rz, seg, rings, col, o) {
    o = o || {}; const sp = o.spec || 0, em = o.emit || 0, c2 = o.col2 || col;
    const base = this.nv;
    for (let j = 0; j <= rings; j++) {
      const v = j / rings, phi = v * Math.PI, sy = Math.cos(phi), sr = Math.sin(phi);
      for (let i = 0; i <= seg; i++) {
        const u = i / seg, th = u * TAU; const nx = Math.cos(th) * sr, ny = sy, nz = Math.sin(th) * sr;
        const cc = typeof col === 'string' ? mix3(col3(col), col3(c2), v) : mix3(col, c2, v);
        this.vert(cx + nx * rx, cy + ny * ry, cz + nz * rz, nx / rx, ny / ry, nz / rz, cc, sp, em, u, v);
      }
    }
    for (let j = 0; j < rings; j++) for (let i = 0; i < seg; i++) {
      const a = base + j * (seg + 1) + i, b = a + seg + 1;
      this.tri(a, b, a + 1); this.tri(a + 1, b, b + 1);
    }
    return this;
  }
  build() {
    const gl = this.gl || GLR.gl;
    const data = new Float32Array(this.nv * 13);
    for (let v = 0; v < this.nv; v++) {
      const o = v * 13;
      data[o] = this.p[v * 3]; data[o + 1] = this.p[v * 3 + 1]; data[o + 2] = this.p[v * 3 + 2];
      data[o + 3] = this.n[v * 3]; data[o + 4] = this.n[v * 3 + 1]; data[o + 5] = this.n[v * 3 + 2];
      data[o + 6] = this.c[v * 3]; data[o + 7] = this.c[v * 3 + 1]; data[o + 8] = this.c[v * 3 + 2];
      data[o + 9] = this.m[v * 2]; data[o + 10] = this.m[v * 2 + 1];
      data[o + 11] = this.u[v * 2]; data[o + 12] = this.u[v * 2 + 1];
    }
    const vao = gl.createVertexArray(); gl.bindVertexArray(vao);
    const vb = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, vb); gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW);
    const S = 52;
    gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, S, 0);
    gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 3, gl.FLOAT, false, S, 12);
    gl.enableVertexAttribArray(2); gl.vertexAttribPointer(2, 3, gl.FLOAT, false, S, 24);
    gl.enableVertexAttribArray(3); gl.vertexAttribPointer(3, 2, gl.FLOAT, false, S, 36);
    gl.enableVertexAttribArray(4); gl.vertexAttribPointer(4, 2, gl.FLOAT, false, S, 44);
    const ib = gl.createBuffer(); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ib);
    const idx = this.nv > 65535 ? new Uint32Array(this.i) : new Uint16Array(this.i);
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, idx, gl.STATIC_DRAW);
    gl.bindVertexArray(null);
    const m = { vao, vb, ib, count: this.i.length, verts: this.nv, radius: this.radiusEdge() };
    return m;
  }
  radiusEdge() { let r = 0; for (let v = 0; v < this.nv; v++) { const d = Math.hypot(this.p[v * 3], this.p[v * 3 + 1], this.p[v * 3 + 2]); if (d > r) r = d; } return r; }
  bounds() { let x0 = 1e9, y0 = 1e9, z0 = 1e9, x1 = -1e9, y1 = -1e9, z1 = -1e9; for (let v = 0; v < this.nv; v++) { const x = this.p[v * 3], y = this.p[v * 3 + 1], z = this.p[v * 3 + 2]; if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; if (z < z0) z0 = z; if (z > z1) z1 = z; } return { x0, y0, z0, x1, y1, z1 }; }
}
/* 线性颜色快捷方式（sRGB → 线性），支持亮度倍率 */
const C = (hex, k) => { const c = col3(hex).map(v => Math.pow(v, 2.2)); return k === undefined ? c : mul3(c, k); };
const CL = (r, g, b, k) => { const c = [Math.pow(r, 2.2), Math.pow(g, 2.2), Math.pow(b, 2.2)]; return k === undefined ? c : mul3(c, k); };
const cmul = (c, k) => [c[0] * k, c[1] * k, c[2] * k];
const cmix = (a, b, t) => mix3(a, b, t);
const cadd = (a, b) => add3(a, b);

/* 阴影贴图相机更新：以 focus 为中心、沿太阳方向放置正交相机 */
GLR.updateShadow = function (focus) {
  const sd = V3.norm(this.sunDir), E = this.shadowExtent, D = this.shadowDist;
  // 把焦点量化到阴影纹素，并让阴影相机相对观察点 texel 对齐，避免移动时边缘闪烁
  const up = Math.abs(sd[1]) > 0.98 ? [0, 0, 1] : [0, 1, 0];
  const view = M4.look(null, [sd[0], sd[1], sd[2]], [0, 0, 0], up);   // 让 eye = focus + dir * D 等价于平移
  // 用旋转部分把焦点变换到光源空间再对齐
  const fx = view[0] * focus[0] + view[4] * focus[1] + view[8] * focus[2], fy = view[1] * focus[0] + view[5] * focus[1] + view[9] * focus[2], fz = view[2] * focus[0] + view[6] * focus[1] + view[10] * focus[2];
  const texel = (2 * E) / this.shadowSize;
  const sx = Math.round(fx / texel) * texel, sy = Math.round(fy / texel) * texel;
  view[12] = -sx; view[13] = -sy; view[14] = -(fz - D);
  const proj = M4.new(); proj.fill(0); proj[0] = 1 / E; proj[5] = 1 / E; proj[10] = -1 / D; proj[14] = -1; proj[15] = 1;
  M4.mul(this._shadowVP, proj, view);
  return this._shadowVP;
};
GLR.beginShadow = function () {
  const gl = this.gl; gl.bindFramebuffer(gl.FRAMEBUFFER, this._shadowFbo); gl.viewport(0, 0, this.shadowSize, this.shadowSize);
  gl.clearDepth(1); gl.depthMask(true); gl.clear(gl.DEPTH_BUFFER_BIT); gl.enable(gl.DEPTH_TEST); gl.depthFunc(gl.LEQUAL);
  gl.enable(gl.CULL_FACE); gl.cullFace(gl.FRONT); gl.enable(gl.POLYGON_OFFSET_FILL); gl.polygonOffset(1.5, 3.0);
  const pr = this._progs.shadow; gl.useProgram(pr.p); gl.uniformMatrix4fv(pr.u.uVP, false, this._shadowVP); this._curProg = null;
};
GLR.endShadow = function () {
  const gl = this.gl; gl.disable(gl.POLYGON_OFFSET_FILL); gl.cullFace(gl.BACK); gl.bindFramebuffer(gl.FRAMEBUFFER, this._rt.scene.fbo);
  gl.viewport(0, 0, this.rw, this.rh);
};
GLR.drawShadowMesh = function (mesh, model) {
  const gl = this.gl, pr = this._progs.shadow; gl.uniformMatrix4fv(pr.u.uModel, false, model || IDENT); gl.bindVertexArray(mesh.vao); gl.drawElements(gl.TRIANGLES, mesh.count, mesh.count > 65535 * 3 ? gl.UNSIGNED_INT : gl.UNSIGNED_SHORT, 0);
};
const IDENT = M4.new();

GLR.setupLit = function () {
  const gl = this.gl, pr = this._progs.lit, u = pr.u; this._curProg = 'lit'; gl.useProgram(pr.p);
  gl.uniformMatrix4fv(u.uVP, false, this.cam.vp); gl.uniformMatrix4fv(u.uShadowVP, false, this._shadowVP);
  gl.uniform3fv(u.uCam, this.cam.eye); gl.uniform3fv(u.uSunDir, V3.norm(this.sunDir)); gl.uniform3fv(u.uSunCol, this.sunCol);
  gl.uniform1f(u.uSunInt, this.sunInt); gl.uniform3fv(u.uAmbSky, this.ambSky); gl.uniform3fv(u.uAmbGnd, this.ambGnd); gl.uniform1f(u.uAmbInt, this.ambInt);
  gl.uniform3fv(u.uFogCol, this.fogCol); gl.uniform1f(u.uFogDens, this.fogDens); gl.uniform1f(u.uFogH, this.fogHeight); gl.uniform1f(u.uFogFall, this.fogHeightFalloff);
  gl.uniform1f(u.uTime, this.time); gl.uniform1f(u.uShadowOn, this.shadowsOn ? 1 : 0); gl.uniform1f(u.uShadowBias, this.shadowBias);
  gl.uniform1f(u.uFogOn, 1); gl.uniform1f(u.uWet, this.wet || 0); gl.uniform1f(u.uGroundMode, 0); gl.uniform1f(u.uGroundWet, this.groundWet || 0); gl.uniform1f(u.uSnow, 0); gl.uniform3fv(u.uSnowCol, this.snowCol);
  gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this._shadowTex); gl.uniform1i(u.uShadow, 0);
  gl.uniform2f(u.uShadowTexel, 1 / this.shadowSize, 1 / this.shadowSize);
  gl.uniform1f(u.uAlpha, 1); gl.uniform1f(u.uFlash, 0); gl.uniform1f(u.uSpecMul, 1); gl.uniform1f(u.uEmit, 0); gl.uniform1f(u.uUseTex, 0);
  gl.uniform3f(u.uTint, 1, 1, 1);
  gl.uniform4fv(u.uPL0, this.pl[0]); gl.uniform4fv(u.uPL1, this.pl[1]); gl.uniform4fv(u.uPL2, this.pl[2]); gl.uniform4fv(u.uPL3, this.pl[3]);
  gl.uniform3fv(u.uPLC0, this.plc[0]); gl.uniform3fv(u.uPLC1, this.plc[1]); gl.uniform3fv(u.uPLC2, this.plc[2]); gl.uniform3fv(u.uPLC3, this.plc[3]);
  gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, null); gl.uniform1i(u.uTex, 1);
};
/* 绘制一个网格（lit 管线） */
GLR.draw = function (mesh, model, o) {
  const gl = this.gl; if (this._curProg !== 'lit') this.setupLit(); const u = this._progs.lit.u;
  o = o || {};
  gl.uniform1f(u.uFlash, o.flash || 0); gl.uniform1f(u.uAlpha, o.alpha === undefined ? 1 : o.alpha);
  gl.uniform3fv(u.uTint, o.tint || WHITE3); gl.uniform1f(u.uEmit, o.unlit ? (o.k === undefined ? 1 : o.k) : (o.emit || 0)); gl.uniform1f(u.uSpecMul, o.specMul === undefined ? 1 : o.specMul);
  gl.uniform1f(u.uGroundMode, o.ground ? 1 : 0); gl.uniform1f(u.uSnow, o.ground ? (this.snowCover || 0) : 0);
  if (o.unlit) gl.uniform1f(u.uFlash, 0);
  gl.uniform1f(u.uShadowOn, (o.noShadow || !this.shadowsOn) ? 0 : 1);
  if (o.tex) { gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, o.tex); gl.uniform1i(u.uTex, 1); gl.uniform1f(u.uUseTex, 1); }
  else gl.uniform1f(u.uUseTex, 0);
  gl.uniformMatrix4fv(u.uModel, false, model || IDENT);
  gl.bindVertexArray(mesh.vao);
  if (mesh.count > 65535 * 3) gl.drawElements(gl.TRIANGLES, mesh.count, gl.UNSIGNED_INT, 0); else gl.drawElements(gl.TRIANGLES, mesh.count, gl.UNSIGNED_SHORT, 0);
};
const WHITE3 = new Float32Array([1, 1, 1]);
/* ---------- 粒子（CPU 打包四边形，按相机朝向的球体公告板） ---------- */
GLR.particles = { list: [], max: 6000 };
GLR._partData = new Float32Array(6000 * 6 * 10);
GLR.drawParticles = function (vp, eye) {
  const gl = this.gl, list = this.particles.list; if (!list.length) return;
  const data = this._partData; let nAdd = 0, nAlpha = 0;
  const pr = this._progs.partAdd; gl.useProgram(pr.p); this._curProg = null;
  gl.uniformMatrix4fv(pr.u.uVP, false, vp);
  gl.bindVertexArray(this._partVao); gl.bindBuffer(gl.ARRAY_BUFFER, this._partBuf);
  gl.depthMask(false); gl.disable(gl.CULL_FACE); gl.enable(gl.BLEND);
  const pass = (add) => {
    let cnt = 0;
    for (const p of list) {
      if (cnt >= this.particles.max) break;
      const isAdd = !!p.glow; if (isAdd !== add) continue;
      const s = p.size || 0.1, c = p.col, a = p.alpha === undefined ? 1 : p.alpha;
      if (a <= 0.003) continue;
      const o = cnt * 6 * 9; let ax, ay, az, bx, by, bz;
      if (p.streak) {
        ax = p.vx * p.streak * 0.5; ay = p.vy * p.streak * 0.5; az = p.vz * p.streak * 0.5;
        const lx = eye[0] - p.x, ly = eye[1] - p.y, lz = eye[2] - p.z;
        bx = ay * lz - az * ly; by = az * lx - ax * lz; bz = ax * ly - ay * lx; const l = Math.hypot(bx, by, bz) || 1; bx = bx / l * s; by = by / l * s; bz = bz / l * s;
      } else { ax = vp[0] * s; ay = vp[4] * s; az = vp[8] * s; bx = vp[1] * s; by = vp[5] * s; bz = vp[9] * s; }
      const px = p.x, py = p.y, pz = p.z;
      const put = (k, x, y, z, u, v) => { const q = o + k * 9; data[q] = x; data[q + 1] = y; data[q + 2] = z; data[q + 3] = u; data[q + 4] = v; data[q + 5] = c[0]; data[q + 6] = c[1]; data[q + 7] = c[2]; data[q + 8] = a; };
      put(0, px - ax - bx, py - ay - by, pz - az - bz, 0, 0.15); put(1, px + ax - bx, py + ay - by, pz + az - bz, 1, 0.15); put(2, px + ax + bx, py + ay + by, pz + az + bz, 1, 0.85);
      put(3, px - ax - bx, py - ay - by, pz - az - bz, 0, 0.15); put(4, px + ax + bx, py + ay + by, pz + az + bz, 1, 0.85); put(5, px - ax + bx, py - ay + by, pz - az + bz, 0, 0.85);
      cnt++;
    }
    if (!cnt) return 0;
    gl.uniform1f(pr.u.uAdd, add ? 1 : 0); gl.uniform1f(pr.u.uSoft, 1); gl.uniform1f(pr.u.uGain, add ? 0.62 : 1);
    if (add) gl.blendFunc(gl.ONE, gl.ONE); else gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
    gl.bufferData(gl.ARRAY_BUFFER, data.subarray(0, cnt * 6 * 9), gl.DYNAMIC_DRAW);
    gl.drawArrays(gl.TRIANGLES, 0, cnt * 6); return cnt;
  };
  nAlpha = pass(false); nAdd = pass(true);
  gl.disable(gl.BLEND); gl.enable(gl.CULL_FACE); gl.depthMask(true);
  gl.bindVertexArray(null); this._curProg = null; this.setupLit();
};
/* ---------- 水面绘制 ---------- */
GLR.drawWater = function (mesh, model) {
  const gl = this.gl, pr = this._progs.water, u = pr.u; this._curProg = null; gl.useProgram(pr.p);
  gl.uniformMatrix4fv(u.uVP, false, this.cam.vp); gl.uniformMatrix4fv(u.uModel, false, model || IDENT);
  gl.uniform3fv(u.uCam, this.cam.eye); gl.uniform3fv(u.uSunDir, V3.norm(this.sunDir)); gl.uniform3fv(u.uSunCol, this.sunCol);
  gl.uniform1f(u.uSunInt, this.sunInt); gl.uniform1f(u.uAmbInt, this.ambInt); gl.uniform1f(u.uTime, this.time);
  gl.uniform3fv(u.uDeep, this.waterDeep || [0.01, 0.06, 0.1]); gl.uniform3fv(u.uShallow, this.waterShallow || [0.04, 0.32, 0.36]);
  gl.uniform3fv(u.uSky, this.skyZenith || [0.2, 0.4, 0.7]); gl.uniform3fv(u.uHorizon, this.skyHorizon || [0.8, 0.6, 0.5]);
  gl.uniform3fv(u.uFogCol, this.fogCol); gl.uniform1f(u.uFogDens, this.fogDens); gl.uniform1f(u.uFogOn, 1);
  gl.bindVertexArray(mesh.vao); gl.drawElements(gl.TRIANGLES, mesh.count, gl.UNSIGNED_SHORT, 0); gl.bindVertexArray(null);
};

/* ---------- 每帧渲染开始 / 结束 ---------- */
GLR.begin = function () {
  const gl = this.gl; this.frame++;
  const cam = this.cam;
  M4.persp(cam.proj || (cam.proj = new Float32Array(16)), cam.fov, this.rw / this.rh, cam.near, cam.far);
  M4.look(cam.view || (cam.view = new Float32Array(16)), cam.eye, cam.target, cam.up || [0, 1, 0]);
  M4.mul(cam.vp || (cam.vp = new Float32Array(16)), cam.proj, cam.view);
  M4.invert(cam.invVp || (cam.invVp = new Float32Array(16)), cam.vp);
  const rt = this._rt.scene;
  gl.bindFramebuffer(gl.FRAMEBUFFER, rt.fbo); gl.viewport(0, 0, this.rw, this.rh);
  gl.disable(gl.BLEND); gl.depthMask(true); gl.clearColor(0, 0, 0, 1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
  this._curProg = null;
};
GLR.drawSky = function () {
  const gl = this.gl, pr = this._progs.sky, u = pr.u; this._curProg = null;
  gl.depthMask(false); gl.disable(gl.DEPTH_TEST); gl.disable(gl.CULL_FACE);
  gl.useProgram(pr.p); gl.uniformMatrix4fv(u.uInvVP, false, this.cam.invVp); gl.uniform3fv(u.uCam, this.cam.eye);
  gl.uniform3fv(u.uSunDir, V3.norm(this.sunDir)); gl.uniform3fv(u.uSunCol, this.sunCol);
  gl.uniform3fv(u.uZenith, this.skyZenith || [.12, .25, .55]); gl.uniform3fv(u.uHorizon, this.skyHorizon || [.9, .55, .35]); gl.uniform3fv(u.uGround, this.skyGround || [.3, .22, .18]);
  gl.uniform3fv(u.uSunset, this.skySunset || [1.0, .45, .2]);
  gl.uniform1f(u.uSunSize, this.sunSize === undefined ? 0.045 : this.sunSize); gl.uniform1f(u.uTime, this.time);
  gl.uniform1f(u.uCloud, this.cloudAmt === undefined ? 0.5 : this.cloudAmt); gl.uniform1f(u.uStars, this.starsAmt || 0); gl.uniform1f(u.uMilky, this.milkyAmt || 0);
  gl.uniform1f(u.uNight, this.nightAmt || 0); gl.uniform1f(u.uSunGlow, this.sunGlow === undefined ? 1 : this.sunGlow);
  gl.uniform1f(u.uOver, this.skyOvercast || 0); gl.uniform1f(u.uStorm, this.skyStorm || 0); gl.uniform2f(u.uCloudOff, this.cloudOffX || 0, this.cloudOffY || 0);
  gl.uniform2f(u.uRes, this.rw, this.rh);
  gl.bindVertexArray(this._emptyVao); gl.drawArrays(gl.TRIANGLES, 0, 3); gl.bindVertexArray(null);
  gl.enable(gl.DEPTH_TEST); gl.depthMask(true); gl.enable(gl.CULL_FACE);
};

/* 后期处理：泛光 → 体积光 → 合成到画布 */
GLR.post = function () {
  const gl = this.gl, W = this.rw, H = this.rh, rt = this._rt;
  gl.disable(gl.DEPTH_TEST); gl.disable(gl.CULL_FACE); gl.disable(gl.BLEND); gl.bindVertexArray(this._emptyVao); gl.depthMask(false);
  const pass = (prog, target, tex, setup) => {
    gl.useProgram(prog.p); gl.bindFramebuffer(gl.FRAMEBUFFER, target ? target.fbo : null);
    gl.viewport(0, 0, target ? target.w : W, target ? target.h : H);
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, tex); gl.uniform1i(prog.u.uTex, 0);
    setup && setup(prog.u);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  };
  // 1. 亮部提取 + 下采样到 1/2
  pass(this._progs.bright, rt.b0a, rt.scene.tex, u => { gl.uniform2f(u.uTexel, 1 / W, 1 / H); gl.uniform1f(u.uThresh, 1.05); gl.uniform1f(u.uKnee, 0.6); });
  // 2. 逐级模糊
  const blur = (src, tmp, dst, w, h) => {
    pass(this._progs.blur, tmp, src.tex, u => { gl.uniform2f(u.uDir, 1 / w, 0); });
    pass(this._progs.blur, dst, tmp.tex, u => { gl.uniform2f(u.uDir, 0, 1 / h); });
  };
  blur(rt.b0a, rt.b0b, rt.b0a, rt.b0a.w, rt.b0a.h);
  pass(this._progs.down, rt.b1a, rt.b0a.tex, u => { gl.uniform2f(u.uTexel, 1 / rt.b0a.w, 1 / rt.b0a.h); });
  blur(rt.b1a, rt.b1b, rt.b1a, rt.b1a.w, rt.b1a.h);
  pass(this._progs.down, rt.b2a, rt.b1a.tex, u => { gl.uniform2f(u.uTexel, 1 / rt.b1a.w, 1 / rt.b1a.h); });
  blur(rt.b2a, rt.b2b, rt.b2a, rt.b2a.w, rt.b2a.h);
  blur(rt.b2a, rt.b2b, rt.b2a, rt.b2a.w, rt.b2a.h);
  // 3. 体积光
  const sunVis = this.sunScreen, sv = sunVis ? sunVis.vis : 0;
  if (sv > 0.01) {
    const sx = sunVis.x, sy = sunVis.y;
    pass(this._progs.raymask, rt.rayA, rt.scene.tex, u => { gl.uniform2f(u.uTexel, 1.5 / W, 1.5 / H); gl.uniform2f(u.uSun, sx, sy); gl.uniform1f(u.uAspect, W / H); });
    pass(this._progs.rays, rt.rayB, rt.rayA.tex, u => { gl.uniform2f(u.uSun, sx, sy); });
    pass(this._progs.rays, rt.rayA, rt.rayB.tex, u => { gl.uniform2f(u.uSun, sx, sy); });
  }
  gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, W, H);
  const pr = this._progs.composite, u = pr.u; gl.useProgram(pr.p);
  gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, rt.scene.tex); gl.uniform1i(u.uScene, 0);
  gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, rt.b0a.tex); gl.uniform1i(u.uB0, 1);
  gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, rt.b1a.tex); gl.uniform1i(u.uB1, 2);
  gl.activeTexture(gl.TEXTURE3); gl.bindTexture(gl.TEXTURE_2D, rt.b2a.tex); gl.uniform1i(u.uB2, 3);
  gl.activeTexture(gl.TEXTURE4); gl.bindTexture(gl.TEXTURE_2D, rt.rayA.tex); gl.uniform1i(u.uRays, 4);
  gl.uniform2f(u.uRes, W, H); gl.uniform1f(u.uTime, this.time);
  gl.uniform1f(u.uExposure, this.exposure); gl.uniform1f(u.uBloom, this.bloom); gl.uniform1f(u.uRaysAmt, this.rays * sv);
  gl.uniform1f(u.uVignette, this.vignette); gl.uniform1f(u.uSat, this.saturation); gl.uniform1f(u.uContrast, this.contrast); gl.uniform1f(u.uGrain, this.grain); gl.uniform1f(u.uCA, this.ca);
  gl.uniform1f(u.uScan, this.scan); gl.uniform1f(u.uFlash, this.flash); gl.uniform1f(u.uFade, this.fade || 0); gl.uniform1f(u.uSunVis, sv);
  gl.uniform3fv(u.uGrade, this.grade); gl.uniform3fv(u.uLift, this.lift); gl.uniform3fv(u.uSunCol, this.sunCol);
  gl.uniform1f(u.uDamage, this.damage || 0); gl.uniform1f(u.uLetter, this.letterbox || 0); gl.uniform1f(u.uDesat, this.desat || 0);
  gl.uniform1f(u.uRain, this.wxRain || 0); gl.uniform1f(u.uDust, this.wxDust || 0); gl.uniform1f(u.uSnow, this.wxSnow || 0); gl.uniform1f(u.uEmber, this.wxEmber || 0); gl.uniform1f(u.uLightning, this.wxLightning || 0);
  gl.uniform3fv(u.uRainCol, this.wxRainCol); gl.uniform3fv(u.uDustCol, this.wxDustCol); gl.uniform3fv(u.uSnowCol, this.wxSnowCol);
  gl.useProgram(pr.p);
  gl.drawArrays(gl.TRIANGLES, 0, 3); gl.bindVertexArray(null);
  gl.enable(gl.DEPTH_TEST); gl.depthMask(true); gl.enable(gl.CULL_FACE);
};

/* 近景雨滴落地水花：记录屏幕空间位置/时间，合成阶段画成扩散水环 + 溅点 */
GLR._splashes = [];
GLR.tickSplash = function (x, y, z, t) {
  const c = this.cam, vp = c.vp; if (!vp) return;
  const m = vp, w = m[3] * x + m[7] * y + m[11] * z + m[15]; if (w <= 0.05) return;
  const u = (m[0] * x + m[4] * y + m[8] * z + m[12]) / w * 0.5 + 0.5, v = (m[1] * x + m[5] * y + m[9] * z + m[13]) / w * 0.5 + 0.5;
  if (u < -0.05 || u > 1.05 || v < -0.05 || v > 1.05) return;
  const L = this._splashes; if (L.length >= 24) L.shift();
  L.push([u, v, t, 0.55 + Math.random() * 0.45]);
};
GLR.collectSplashes = function (t) {
  const out = this._splBuf || (this._splBuf = new Float32Array(24 * 4)); let n = 0;
  const L = this._splashes; let w = 0;
  for (let i = 0; i < L.length; i++) { const a = t - L[i][2]; if (a < 0.42) { L[w++] = L[i]; const o = n * 4; out[o] = L[i][0]; out[o + 1] = L[i][1]; out[o + 2] = clamp(a / 0.42, 0, 1); out[o + 3] = L[i][3]; n++; } }
  L.length = w; this._splN = n; return out;
};
/* 把世界坐标投影到屏幕 uv（0..1，y 向上），并判断太阳是否可见 */
GLR.updateSunScreen = function () {
  const c = this.cam, sd = V3.norm(this.sunDir);
  const far = [c.eye[0] + sd[0] * 400, c.eye[1] + sd[1] * 400, c.eye[2] + sd[2] * 400];
  const o = M4.tp(c.vp, far);
  const sx = o[0] * 0.5 + 0.5, sy = o[1] * 0.5 + 0.5;
  let vis = 0;
  if (sd[1] > 0.0) {
    const dx = sx - 0.5, dy = sy - 0.5; const m = Math.max(Math.abs(dx), Math.abs(dy));
    vis = clamp(1.05 - m * 1.3, 0, 1) * sstep(-0.02, 0.08, sd[1]);
  }
  this.sunScreen = { x: sx, y: sy, vis };
  return this.sunScreen;
};

/* 纹理工具：从 2D canvas 创建纹理 */
GLR.texFromCanvas = function (cv, opt) {
  opt = opt || {}; const gl = this.gl, t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
  gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, !!opt.flip);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, cv);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, opt.wrap || gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, opt.wrap || gl.CLAMP_TO_EDGE);
  gl.generateMipmap(gl.TEXTURE_2D);
  if (this.aniso && opt.aniso) gl.texParameterf(gl.TEXTURE_2D, this.aniso, Math.min(8, opt.aniso));
  return t;
};
