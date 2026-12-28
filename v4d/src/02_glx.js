/* =====================================================================
 *  02x 渲染增强 A：PBR 光照（GGX + 环境反射）/ 立体云层天空 /
 *      增强粒子公告板（烟团 / 火花 / 冲击波）/ 水面
 *  说明：本文件在 02_gl.js 之后加载、boot() 之前执行，直接覆盖 SH 中的着色器源。
 * ===================================================================== */
(function () {
  const G = GLR;

  /* ---------- 0. 顶点着色器：支持 GPU 实例化（草丛 / 灌木 / 花），普通网格 uInst=0 走原路径 ---------- */
  SH.litVS = `#version 300 es
layout(location=0) in vec3 aP; layout(location=1) in vec3 aN; layout(location=2) in vec3 aC; layout(location=3) in vec2 aM; layout(location=4) in vec2 aU;
layout(location=5) in vec4 iPos; layout(location=6) in vec4 iVar;
uniform mat4 uModel, uVP, uShadowVP; uniform float uInst;
out vec3 vW0; out vec3 vN; out vec3 vC; out vec2 vM; out vec2 vU; out vec4 vS;
void main(){
  vec3 wp = aP, wn = aN; vec3 col = aC;
  if (uInst > 0.5) {
    if (iVar.w < 0.5) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; }   // 已击毁 / 隐藏的实例
    float c = cos(iPos.w), s = sin(iPos.w), sc = iVar.x;
    vec3 p = aP * sc;
    wp = vec3(p.x * c + p.z * s, p.y, -p.x * s + p.z * c) + iPos.xyz;
    wn = vec3(aN.x * c + aN.z * s, aN.y, -aN.x * s + aN.z * c);
    vec3 tc = mix(vec3(0.74, 0.84, 0.68), vec3(1.18, 1.12, 0.88), iVar.y);
    tc = mix(tc, vec3(1.30, 1.10, 0.68), clamp(iVar.z, 0.0, 1.0) * 0.9);
    if (aU.y <= 0.5) col = aC * tc;
    vec4 w = vec4(wp, 1.0);
    vW0 = wp; vN = wn; vC = col; vM = aM; vU = aU; vS = uShadowVP * w;
    gl_Position = uVP * w;
    return;
  }
  vec4 w = uModel * vec4(aP, 1.0);
  vW0 = w.xyz; vN = mat3(uModel) * aN; vC = aC; vM = aM; vU = aU; vS = uShadowVP * w;
  gl_Position = uVP * w;
}`;

  /* ---------- 1. PBR litFS ---------- */
  SH.litFS = `#version 300 es
precision highp float;
in vec3 vW0; in vec3 vN; in vec3 vC; in vec2 vM; in vec2 vU; in vec4 vS;
uniform vec3 uCam, uSunDir, uSunCol, uAmbSky, uAmbGnd, uFogCol, uTint, uSnowCol;
uniform float uSunInt, uAmbInt, uFogDens, uFogH, uFogFall, uAlpha, uFlash, uSpecMul, uEmit, uUseTex, uTime, uWet, uGroundMode, uGroundWet, uSnow;
uniform vec4 uPL0, uPL1, uPL2, uPL3; uniform vec3 uPLC0, uPLC1, uPLC2, uPLC3;
uniform sampler2D uShadow, uTex;
uniform vec2 uShadowTexel; uniform float uShadowOn, uShadowBias, uFogOn;
uniform float uEnvInt, uRimInt, uSunSizePbr;
uniform float uCloudSh; uniform vec2 uCloudOffS;
layout(location=0) out vec4 o; layout(location=1) out vec4 oN;
const float PI = 3.14159265359;
float hash12(vec2 p){ vec3 p3 = fract(vec3(p.xyx) * 0.1031); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.x + p3.y) * p3.z); }
float vnz2(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(hash12(i), hash12(i + vec2(1.0, 0.0)), f.x), mix(hash12(i + vec2(0.0, 1.0)), hash12(i + vec2(1.0, 1.0)), f.x), f.y); }
float shadowF(){
  if (uShadowOn < 0.5) return 1.0;
  vec3 p = vS.xyz / vS.w * 0.5 + 0.5;
  if (p.x < 0.0 || p.x > 1.0 || p.y < 0.0 || p.y > 1.0 || p.z > 1.0) return 1.0;
  float ndl = abs(dot(normalize(vN), uSunDir));
  float bias = uShadowBias * (1.0 + (1.0 - ndl) * 3.2);
  float z = p.z - bias;
  // 3x3 泊松采样 PCF（带旋转抖动，让阴影边缘更柔和）
  float ang = hash12(gl_FragCoord.xy) * 6.2831;
  float ca = cos(ang), sa = sin(ang);
  vec2 st = uShadowTexel * 1.15;
  float s = 0.0;
  for (int i = 0; i < 9; i++) {
    float fi = float(i);
    float a = fi * 2.39996; float r = sqrt(fi + 0.5) / 3.0;
    vec2 off = vec2(cos(a) * ca - sin(a) * sa, sin(a) * ca + cos(a) * sa) * r * st * 1.9;
    s += step(z, texture(uShadow, p.xy + off).r);
  }
  return s / 9.0;
}
float D_GGX(float NoH, float a) { float a2 = a * a; float d = NoH * NoH * (a2 - 1.0) + 1.0; return a2 / (PI * d * d + 1e-6); }
float V_Smith(float NoV, float NoL, float a) { float k = a * 0.5; return 0.25 / ((NoV * (1.0 - k) + k) * (NoL * (1.0 - k) + k) + 1e-5); }
vec3 F_Schlick(vec3 f0, float VoH) { return f0 + (1.0 - f0) * pow(1.0 - VoH, 5.0); }
vec3 envRefl(vec3 R, float rough) {
  // 近似天空反射：地平线到天顶渐变 + 太阳方向亮斑
  float h = clamp(R.y * 0.5 + 0.5, 0.0, 1.0);
  vec3 sky = mix(uAmbGnd * 1.15, uAmbSky * 1.35, pow(h, 0.65));
  float sd = max(dot(R, uSunDir), 0.0);
  sky += uSunCol * (pow(sd, mix(64.0, 6.0, rough)) * mix(2.4, 0.25, rough));
  return sky;
}
vec3 pbrDirect(vec3 N, vec3 V, vec3 L, vec3 lightCol, float rough, float metal, vec3 alb, vec3 f0) {
  float NoL = max(dot(N, L), 0.0); if (NoL <= 0.0) return vec3(0.0);
  float NoV = max(dot(N, V), 0.001);
  vec3 H = normalize(L + V); float NoH = max(dot(N, H), 0.0); float VoH = max(dot(V, H), 0.0);
  float a = max(rough * rough, 0.002);
  vec3 F = F_Schlick(f0, VoH);
  float D = D_GGX(NoH, a), Vs = V_Smith(NoV, NoL, a);
  vec3 spec = F * D * Vs;
  vec3 kd = (1.0 - F) * (1.0 - metal);
  return (kd * alb / PI + spec) * lightCol * NoL;
}
void main(){
  vec3 vW = vW0;
  vec3 N = normalize(vN); vec3 V = normalize(uCam - vW);
  vec3 alb = vC * uTint;
  float texR = 0.5, texB = 0.5, texA = 0.0;
  float isG = step(0.5, uGroundMode);
  // 植被风摆：vU.x < -0.5 的顶点为随风部件（草叶 / 灌木枝 / 芦苇），-vU.x-1 为归一化高度
  if (!(isG > 0.5) && vU.x < -0.5) {
    float wk = clamp(-vU.x - 1.0, 0.0, 1.0); wk *= wk;
    float ph = uTime * 1.9 + vW.x * 0.33 + vW.z * 0.29;
    vec2 sw = vec2(sin(ph) + 0.4 * sin(ph * 2.3 + 1.7), cos(ph * 0.83 + 0.6) + 0.3 * sin(ph * 1.9 + 0.4));
    vW.xz += sw * wk * 0.09;
    alb *= 0.95 + 0.10 * sin(ph * 0.5 + 0.8);
  }
  if (uUseTex > 0.5) {
    if (isG > 0.5) {
      // 地面：512² 细节图（R 反照率 / G 高度 / B 积水 / A 强度）。三层尺度混合 + 近处高度梯度凹凸
      vec2 tuv = vU * 0.14;                       // 每 7.14m 平铺一次
      float camD = length(uCam - vW);
      vec4 t1 = texture(uTex, tuv);
      vec4 t2 = texture(uTex, tuv * 0.23 + vec2(0.37, 0.61));
      vec4 t3 = texture(uTex, tuv * 0.061 + vec2(0.11, 0.83));
      float nearK = clamp(1.0 - (camD - 14.0) / 56.0, 0.0, 1.0);
      float midK = clamp(1.0 - (camD - 55.0) / 150.0, 0.0, 1.0);
      // 世界空间大尺度色斑（打破顶点色的均匀感：干涸裂纹 / 盐碱 / 稀疏枯草）
      float mn1 = vnz2(vU * 0.043 + 3.1), mn2 = vnz2(vU * 0.117 + 17.0), mn3 = vnz2(vU * 0.011 + 5.0);
      float patchA = smoothstep(0.52, 0.74, mn1 * 0.62 + mn2 * 0.38);
      float patchB = smoothstep(0.50, 0.78, mn3 * 0.7 + mn1 * 0.3);
      float farMacro = clamp((camD - 18.0) / 60.0, 0.0, 1.0);
      alb *= 1.0 + (mn1 - 0.5) * 0.22 * farMacro + (mn3 - 0.5) * 0.30;
      alb = mix(alb, alb * vec3(0.62, 0.56, 0.50), patchA * 0.42);                                   // 潮湿干涸的深色土
      alb = mix(alb, alb * vec3(1.16, 1.08, 0.92) + vec3(0.035, 0.03, 0.02), patchB * 0.38);          // 浅色盐碱 / 浮沙
      alb = mix(alb, alb * vec3(0.86, 0.95, 0.72), smoothstep(0.60, 0.82, mn2) * patchA * 0.45);     // 枯草斑
      float d1 = t1.r * 2.0, d2 = t2.r * 2.0, d3 = t3.r * 2.0;
      // 远中近三层：远处只保留低频明暗（由 mip 自然过滤高频），中景中层，近景叠加 t1 细节
      float dFar = mix(0.86, d3, 0.78);
      float dMid = mix(dFar, mix(1.0, d2, 0.8), nearK * 0.9 + 0.1);
      float dMul = mix(dMid, mix(1.0, d1, 0.9), pow(nearK, 1.4));
      float contrast = mix(0.72, 1.0, nearK);
      dMul = 1.0 + (dMul - 1.0) * contrast;
      vec3 dd = vec3(dMul);
      dd = mix(dd, dd * vec3(1.06, 1.0, 0.91), clamp((dMul - 1.0) * 1.2, 0.0, 1.0));   // 亮颗粒偏暖
      dd = mix(dd, dd * vec3(0.97, 0.99, 1.03), clamp((1.0 - dMul) * 1.1, 0.0, 1.0));  // 暗颗粒略冷
      alb *= mix(vec3(1.0), dd, clamp(t1.a * 1.05, 0.0, 1.0));
      // 岩层条带：陡坡与高处山脉上的沉积层明暗带（随高度起伏，远处减弱避免闪烁）
      float steep = 1.0 - normalize(vN).y;
      float rockM = smoothstep(0.09, 0.28, steep);
      if (rockM > 0.001) {
        float band = 0.5 + 0.5 * sin(vW.y * 0.82 + (mn1 - 0.5) * 5.0 + (mn2 - 0.5) * 2.2);
        float band2 = 0.5 + 0.5 * sin(vW.y * 2.15 + mn2 * 3.2 + mn1 * 1.4);
        float bAmp = mix(1.0, 0.4, smoothstep(60.0, 190.0, camD));
        alb *= mix(vec3(1.0), mix(vec3(0.66, 0.62, 0.60), vec3(1.26, 1.19, 1.08), band * 0.7 + band2 * 0.3), rockM * 0.85 * bAmp);
      }
      float bk = nearK * nearK * 9.0;
      if (bk > 0.01) {
        float hC = t1.g;
        float hX = texture(uTex, tuv + vec2(0.0022, 0.0)).g;
        float hY = texture(uTex, tuv + vec2(0.0, 0.0022)).g;
        N = normalize(N + vec3(hC - hX, 0.0, hC - hY) * bk);
      }
      texR = mix(t1.r, d3 * 0.5, 0.4);
      texB = mix(t1.b, t2.b, 0.45);
      texA = t1.a;
    } else {
      vec4 t = texture(uTex, vU); alb = mix(alb, alb * t.rgb * 1.06 + t.rgb * 0.02, t.a);
      texR = t.r; texB = t.b; texA = t.a;
    }
  }
  float wet = mix(uWet, uGroundWet, isG);
  float snowK = uSnow * isG;
  // 材质参数：顶点 spec 0..1 → 粗糙度 / 金属度
  float sp = clamp(vM.x * uSpecMul, 0.0, 1.0);
  float rough = clamp(1.0 - sp * 0.94, 0.06, 0.96);
  float metal = smoothstep(0.52, 0.86, sp);
  float em = vM.y;
  // 积雪
  if (snowK > 0.001) {
    float up = clamp(N.y * 0.5 + 0.5, 0.0, 1.0);
    float sn = clamp(uUseTex > 0.5 ? texR : 0.5, 0.0, 1.0);
    float acc = smoothstep(0.38, 0.95, up + (sn - 0.5) * 0.95 + (texA - 0.5) * 0.5) * clamp(snowK * 1.4, 0.0, 1.0);
    alb = mix(alb, uSnowCol * (0.62 + sn * 0.30), acc);
    rough = mix(rough, 0.72, acc); metal = mix(metal, 0.0, acc);
  }
  // 淋湿：变暗 + 更光滑
  float wetK = wet * isG + (1.0 - isG) * wet * 0.35;
  alb *= mix(1.0, 0.86, wetK);
  rough = mix(rough, 0.34, clamp(wetK * (0.22 + 0.26 * isG), 0.0, 0.55));
  // 地面细节贴图的粗糙度变化
  if (isG > 0.5 && uUseTex > 0.5) rough = clamp(rough + (0.5 - texB) * 0.25, 0.08, 0.98);
  vec3 f0 = mix(vec3(0.04), alb, metal);
  vec3 diffAlb = alb * (1.0 - metal);
  vec3 L = normalize(uSunDir);
  float ndl = max(dot(N, L), 0.0);
  float shRaw = shadowF();
  // 云影：把像素沿太阳方向投影到云层高度，采样低频云量噪声（随云同向漂移）
  if (uCloudSh > 0.001 && shRaw > 0.0) {
    vec2 cuv = (vW.xz + L.xz / max(L.y, 0.25) * (240.0 - vW.y)) * (0.55 / 240.0) + uCloudOffS;
    float cn = vnz2(cuv * 3.1 + 3.1) * 0.62 + vnz2(cuv * 7.3 + 11.3) * 0.38;
    shRaw *= 1.0 - smoothstep(0.52, 0.72, cn) * uCloudSh;
  }
  float sh = ndl > 0.0 ? shRaw : 0.0;
  vec3 sunLight = uSunCol * uSunInt;
  // 直接光（GGX）
  vec3 col = pbrDirect(N, V, L, sunLight, rough, metal, diffAlb, f0) * sh;
  // 半兰伯特补光（保留暖色反弹感，让背光面不死黑）
  float wrap = max(dot(N, L) * 0.5 + 0.5, 0.0);
  col += diffAlb * sunLight * wrap * 0.10 * sh;
  // 植被透光：草叶 / 树冠的薄片在顶光与逆光下更通透（风摆顶点标记 vU.x < -0.5）
  if (!(isG > 0.5) && vU.x < -0.5) {
    float back = pow(max(dot(-V, L), 0.0), 2.0);
    float fw = 0.16 + 0.22 * max(L.y, 0.0) + 0.40 * back;
    col += diffAlb * sunLight * shRaw * fw;
  }
  // 环境光：半球漫反射 + 环境镜面反射
  float hemi = N.y * 0.5 + 0.5;
  vec3 amb = mix(uAmbGnd, uAmbSky, hemi) * uAmbInt;
  col += diffAlb * amb * (0.78 + 0.22 * N.y * 0.5 + 0.1);
  vec3 R = reflect(-V, N);
  float NoV = max(dot(N, V), 0.0);
  float fres = pow(1.0 - NoV, 5.0);
  vec3 Fenv = f0 + (max(vec3(1.0 - rough), f0) - f0) * fres;
  col += envRefl(R, rough) * Fenv * uEnvInt * (1.0 - rough * 0.55) * mix(0.35, 1.0, hemi);
  // 边缘光（逆光轮廓）
  float rim = pow(1.0 - NoV, 3.2) * (0.35 + 0.65 * max(dot(N, L) * 0.5 + 0.5, 0.0));
  col += (uAmbSky * 0.7 + uSunCol * 0.55) * rim * uRimInt * (0.25 + 0.75 * metal + 0.3 * sp);
  // 湿地 / 积水天光反射（地面）
  if (wet > 0.01) {
    float pud = isG * smoothstep(0.50, 0.64, texB) * uUseTex;
    float wm = clamp(wet * mix(0.5, 1.0, isG), 0.0, 1.0) * (0.25 + 0.75 * pud) + wet * (1.0 - isG) * 0.4;
    col += envRefl(R, 0.06) * wm * isG * (0.03 + 0.62 * pud) * fres * 0.85;
    col += sunLight * D_GGX(max(dot(N, normalize(L + V)), 0.0), 0.06) * wm * pud * 0.02 * step(0.02, ndl);
  }
  // 点光源（车头灯 / 爆炸 / 路灯）—— 带 GGX 高光
  vec3 pd;
  #define PLIGHT(pl, pc, mul) pd = pl.xyz - vW; { float d2 = dot(pd, pd); float a = clamp(1.0 - d2 / (pl.w * pl.w), 0.0, 1.0); a *= a; vec3 Ld = normalize(pd + vec3(0.0, 0.001, 0.0)); float nl = max(dot(N, Ld), 0.0) * 0.82 + 0.18; vec3 lc = pc * a * mul; col += diffAlb * lc * nl * 1.15; vec3 Hh = normalize(Ld + V); float nh = max(dot(N, Hh), 0.0); float a2 = max(rough * rough, 0.02); col += lc * D_GGX(nh, a2) * F_Schlick(f0, max(dot(V, Hh), 0.0)) * max(dot(N, Ld), 0.0) * 0.25; }
  PLIGHT(uPL0, uPLC0, 1.0) PLIGHT(uPL1, uPLC1, 1.0) PLIGHT(uPL2, uPLC2, 1.0) PLIGHT(uPL3, uPLC3, 1.0)
  // 自发光
  col += alb * em * 3.4 + alb * uEmit * 4.0;
  if (em > 1.5) col = alb * uEmit;               // 非受光粒子：直接使用顶点颜色
  col = mix(col, vec3(1.0, 0.96, 0.88) * 1.35 + alb * 0.8, uFlash);
  // 大气雾（高度衰减 + 太阳方向内散射）
  if (uFogOn > 0.5) {
    float dist = length(uCam - vW);
    float f = 1.0 - exp(-dist * uFogDens);
    float hf = uFogFall > 0.0 ? exp(-max(vW.y - uFogH, 0.0) * uFogFall) : 1.0;
    f = clamp(f * mix(1.0, 0.35 + hf * 0.9, uFogFall > 0.0 ? 1.0 : 0.0), 0.0, 0.96);
    float sunAmt = pow(max(dot(normalize(vW - uCam), L), 0.0), 6.0) * 0.35 * sh;
    vec3 fc = uFogCol + uSunCol * sunAmt * uSunInt * 0.25;
    col = mix(col, fc, f);
    // 逆光时的雾气前向散射：雾越浓、越朝向太阳越亮（HDR 让泛光/体积光接管）
    float fwd = pow(max(dot(normalize(vW - uCam), L), 0.0), 9.0);
    col += uFogCol * uSunCol * fwd * f * uFogDens * 60.0 * uSunInt * 0.10;
  }
  o = vec4(col, uAlpha);
  oN = vec4(N * 0.5 + 0.5, clamp(1.0 - rough, 0.0, 1.0));
}`;

  /* ---------- 2. 天空：分层积云（大形 + 域扭曲 + 细节侵蚀 + 朝日光方向二次采样自阴影 + 银边） ---------- */
  SH.skyFS = `#version 300 es
precision highp float;
in vec2 vNdc;
uniform mat4 uInvVP; uniform vec3 uCam, uSunDir, uSunCol;
uniform vec3 uZenith, uHorizon, uGround, uSunset; uniform float uSunSize, uTime, uCloud, uStars, uMilky, uNight, uSunGlow, uOver, uStorm;
uniform vec2 uRes, uCloudOff;
out vec4 o;
float h21(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float vn(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(h21(i), h21(i + vec2(1, 0)), f.x), mix(h21(i + vec2(0, 1)), h21(i + vec2(1, 1)), f.x), f.y); }
float fbm(vec2 p){ float a = 0.5, s = 0.0; for (int i = 0; i < 5; i++) { s += a * vn(p); p = p * 2.03 + vec2(17.1, 9.2); a *= 0.5; } return s; }
float fbm3o(vec2 p){ float a = 0.5, s = 0.0; for (int i = 0; i < 3; i++) { s += a * vn(p); p = p * 2.07 + vec2(9.7, 4.3); a *= 0.5; } return s / 0.875; }
// 云层高度场：大形（低频 fbm）+ 域扭曲使其呈团块状花椰菜轮廓
float cloudShape(vec2 uv, out float wx) {
  float w1 = fbm(uv * 0.42 + vec2(4.1, 1.7));
  float w2 = fbm(uv * 0.42 + vec2(-9.3, 6.2));
  wx = w1;
  vec2 q = uv + (vec2(w1, w2) - 0.5) * 0.75;
  // 大形（低频）决定云块分布，中频增加团块感，高频做细碎边缘
  float n = fbm(q * 0.42 + 3.1) * 0.56 + fbm(q * 1.55 - uCloudOff * 0.62 + 11.0) * 0.30 + fbm(q * 4.6 + 2.3) * 0.14;
  return n;
}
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
  float glow = pow(sd, 48.0) * 0.55 * uSunGlow + pow(sd, 6.0) * 0.14 * uSunGlow;
  float halo = pow(max(dot(normalize(vec3(dir.x, max(h, 0.0), dir.z) + 1e-5), normalize(vec3(L.x, max(L.y, 0.0), L.z) + 1e-5)), 0.0), 22.0) * 0.36 * uSunGlow;
  col += uSunCol * (disk * 14.0 + glow + halo) * smoothstep(-0.06, 0.03, h);
  col += uSunCol * pow(sd, 2.2) * 0.055 * uSunGlow * smoothstep(-0.05, 0.15, h);
  // 云
  if (h > 0.0) {
    float cov = 0.0, lit = 0.6;
    vec3 mid = vec3(0.55, 0.60, 0.72) * (0.55 + 0.45 * max(L.y, 0.0)) + uHorizon * 0.22;
    // 两层云：主积云层（近）+ 高层薄卷云（远、淡）
    {
      // 平面投影 + 高度压缩：仰角越低，云层越远、越密（自然的地平线云带）
      float hh = h + 0.16;
      vec2 base = dir.xz / hh * 0.55;
      vec2 uv = base + uCloudOff;
      float wxS; float shape = cloudShape(uv, wxS);
      float th = 0.575 - uCloud * 0.17;
      // 朝太阳方向的二次采样（光线步进 2 步）做自阴影
      vec2 sdir = normalize(vec2(L.x, L.z) + 1e-4);
      float wx2, wx3;
      float s1 = cloudShape(uv + sdir * 0.11, wx2);
      float s2 = cloudShape(uv + sdir * 0.24, wx3);
      float occ = max(s1 - shape, 0.0) * 1.3 + max(s2 - shape, 0.0) * 1.2;
      float shade = clamp(0.66 - occ * 9.0 - max(shape - (th + 0.085), 0.0) * 3.0, 0.0, 1.0);
      // 云顶受光增强
      float top = smoothstep(0.01, 0.09, shape - th);
      float puff = smoothstep(0.0, 0.09, shape - th);
      lit = mix(0.14, 1.0, clamp(shade * 0.80 + top * 0.30 + 0.06, 0.0, 1.0));
      // 边缘：用较细噪声侵蚀云边（只影响边缘带，保持云的厚度感）
      float det = fbm(uv * 2.9 + 5.3);
      float band = smoothstep(th - 0.035, th + 0.03, shape) * (1.0 - smoothstep(th + 0.03, th + 0.085, shape));
      float edgeN = (det - 0.5) * 0.30 * band;
      float d = smoothstep(th, th + 0.028, shape + edgeN);
      float thin = band * 1.0;                              // 云边薄处
      // 逆光银边：薄云边缘在太阳方向发光
      float fwd = pow(sd, 5.0) * 1.2 + 0.22;
      float silver = thin * fwd * uSunGlow;
      // 云体颜色：背光面（蓝紫灰）→ 受光面（暖白）
      vec3 cShade = mix(uZenith * 0.92 + uHorizon * 0.30, vec3(0.26, 0.32, 0.48) + uHorizon * 0.36, 0.45);
      cShade = mix(cShade, uHorizon * 0.80 + uSunset * 0.26, 0.26);
      cShade = max(cShade, vec3(0.16, 0.19, 0.27) + uZenith * 0.35);
      vec3 cLit = mix(vec3(1.06, 1.04, 1.0), uSunCol * 1.06, 0.55) * (1.50 + uSunGlow * 0.42);
      vec3 ccol = mix(cShade, cLit, lit);
      // 云内的暖色透光（太阳附近）
      ccol += uSunCol * pow(sd, 10.0) * 0.85 * uSunGlow * (0.4 + 0.6 * thin) * (1.0 - uStorm * 0.7);
      ccol += uSunCol * silver * 0.62;
      // 底部云较暗（云底）：由仰角 + lit 影响
      ccol *= mix(0.80, 1.0, smoothstep(0.0, 0.22, h));
      ccol = mix(ccol, ccol * mix(vec3(0.58, 0.63, 0.74), vec3(1.0), 1.0 - uStorm), uStorm * 0.6);
      cov = d * (0.82 + 0.18 * puff);
      // 高层薄卷云：长条状拉伸噪声，半透明
      {
        vec2 cuv = uv * vec2(0.42, 1.25) + vec2(3.7, -2.1);
        float cn = fbm(cuv * 0.9 + vec2(wxS * 1.4, 0.0));
        float cir = smoothstep(0.52, 0.86, cn) * smoothstep(0.02, 0.25, h) * 0.42 * (0.35 + 0.65 * uCloud);
        vec3 ccol2 = cLit * 0.92;
        ccol = mix(ccol, ccol2, cir * (1.0 - cov));
        cov = max(cov, cir * 0.75);
      }
      // —— 阴云 / 雷暴：整片压低的乌云 ——
      if (uOver > 0.01) {
        vec2 uv2 = base * 0.62 + uCloudOff * 1.8;
        float dn = fbm(uv2 * 1.05 + 21.0) * 0.62 + fbm(uv2 * 3.0 - uCloudOff * 0.9 + 5.0) * 0.38;
        float dcov = smoothstep(0.10, 0.62, dn + uOver * 0.46 - 0.10) * clamp(uOver * 1.3, 0.0, 1.0);
        float dl = smoothstep(0.34, 0.74, dn);
        float dtl = smoothstep(0.45, 0.80, dn);
        vec3 dcol = mix(uZenith * 0.52 + uHorizon * 0.36, uHorizon * 0.98 + uZenith * 0.55, dl);
        dcol = mix(dcol, uHorizon * 0.75 + uZenith * 0.35, uStorm * 0.45 * (1.0 - dtl * 0.7));
        dcol += uSunCol * pow(sd, 6.0) * 0.14 * (1.0 - uStorm * 0.7);
        ccol = mix(ccol, dcol, dcov * 0.96);
        cov = max(cov * (1.0 - dcov * 0.9), dcov);
        th = min(th + dcov * 0.06, 0.80);
      }
      // 云底融入地平线
      float hfade = smoothstep(0.0, 0.16, h);
      ccol = mix(uHorizon * 1.02, ccol, hfade * 0.45 + 0.55);
      col = mix(col, ccol, clamp(cov * mix(0.35, 0.97, hfade), 0.0, 0.97));
    }
    // 星空与银河
    if (uStars > 0.01) {
      vec2 sp = dir.xz / (h + 0.35) * 60.0; vec2 si = floor(sp); float sh = h21(si);
      vec2 sf = fract(sp) - 0.5; float st = smoothstep(0.1, 0.0, length(sf - (vec2(h21(si + 3.1), h21(si + 7.7)) - 0.5) * 0.6)) * step(0.955, sh);
      float tw = 0.6 + 0.4 * sin(uTime * 3.0 + sh * 60.0);
      vec3 mw = vec3(0.35, 0.42, 0.7) * pow(fbm(dir.xz * 2.2 + dir.y * 1.7 + 3.0), 3.0) * uMilky * 1.6;
      col += (vec3(0.9, 0.95, 1.0) * st * tw * 1.6 + mw) * uStars * smoothstep(0.02, 0.35, h) * (1.0 - cov * 0.7);
    }
  }
  if (h < 0.0) col = mix(uHorizon * 0.72 + uGround * 0.28, uGround, clamp(-h * 4.0, 0.0, 1.0));
  o = vec4(col, 1.0);
}`;

  /* ---------- 3. 水面：多向波叠加法线 + 菲涅尔天空反射 + GGX 太阳高光 + 次表面透光 + 动态泡沫 ---------- */
  SH.waterFS = `#version 300 es
precision highp float; in vec3 vW; out vec4 o;
uniform vec3 uCam, uSunDir, uSunCol, uDeep, uShallow, uSky, uHorizon;
uniform float uTime, uSunInt, uAmbInt, uFogDens, uFogOn; uniform vec3 uFogCol;
float h21(vec2 p){ p = fract(p * vec2(127.1, 311.7)); p += dot(p, p + 34.5); return fract(p.x * p.y); }
float vn(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(h21(i), h21(i + vec2(1, 0)), f.x), mix(h21(i + vec2(0, 1)), h21(i + vec2(1, 1)), f.x), f.y); }
float wh(vec2 p, float t){
  // 4 组不同方向/尺度的行进波（每组合成双波干涉，避免网格感）
  float h = 0.0;
  h += sin(p.x * 0.35 + p.y * 0.12 + t * 1.3) * 0.16 + sin(p.x * 0.22 - p.y * 0.41 + t * 0.9) * 0.12;
  h += vn(p * 0.30 + vec2(t * 0.22, t * 0.11)) * 0.42 + vn(p * 0.62 - vec2(t * 0.31, -t * 0.17)) * 0.28;
  h += vn(p * 1.35 + vec2(t * 0.55, t * 0.36)) * 0.16 + vn(p * 3.1 + vec2(-t * 0.8, t * 0.6)) * 0.09 + vn(p * 6.7 + vec2(t * 1.2, -t * 1.0)) * 0.05;
  return h;
}
void main(){
  vec2 p = vW.xz; float t = uTime;
  float viewD = length(uCam - vW);
  float e = mix(0.06, 0.35, clamp(viewD / 60.0, 0.0, 1.0));   // 远处用更大的差分步长，保持法线稳定
  float h0 = wh(p, t), hx = wh(p + vec2(e, 0.0), t), hz = wh(p + vec2(0.0, e), t);
  vec3 N = normalize(vec3((h0 - hx) / e * 0.55, 0.62, (h0 - hz) / e * 0.55));
  // 高频细波（近处细节）
  float e2 = 0.05;
  vec2 q2 = p * 3.2 + vec2(t * 0.9, -t * 0.7);
  float d0 = vn(q2), dx = vn(q2 + vec2(e2, 0.0)), dz = vn(q2 + vec2(0.0, e2));
  float detailFade = clamp(1.0 - viewD / 38.0, 0.0, 1.0);
  N = normalize(N + vec3((d0 - dx), 0.0, (d0 - dz)) * 2.6 * detailFade);
  vec3 V = normalize(uCam - vW);
  vec3 L = normalize(uSunDir);
  float NoV = max(dot(N, V), 0.0);
  float fres = 0.02 + 0.98 * pow(1.0 - NoV, 5.0);
  vec3 R = reflect(-V, N); R.y = abs(R.y) + 0.02;
  float sky = clamp(R.y * 0.5 + 0.5, 0.0, 1.0);
  vec3 refl = mix(uHorizon, uSky * 1.25, pow(sky, 0.55));
  // 太阳反射（GGX 高光 + 闪烁）
  float waveH = clamp(h0 * 0.62 + 0.12, 0.0, 1.0);
  float depth = smoothstep(0.18, 0.82, waveH);
  vec3 body = mix(uShallow, uDeep, depth) * (uAmbInt * 0.78 + uSunInt * 0.13 * max(L.y, 0.0));
  // 次表面透光（浪尖迎光面偏青绿）
  float sss = pow(max(dot(V, -L + N * 0.45), 0.0), 3.0) * 0.42 + max(dot(N, L) * 0.5 + 0.5, 0.0) * 0.12;
  body += uShallow * sss * uSunInt * max(L.y, 0.0) * (0.4 + 0.6 * (1.0 - depth));
  vec3 col = mix(body, refl, clamp(fres * 1.12 + 0.04, 0.0, 0.95));
  vec3 H = normalize(L + V);
  float nh = max(dot(N, H), 0.0);
  float spec = pow(nh, 420.0) * 7.0 + pow(nh, 90.0) * 0.5 + pow(nh, 18.0) * 0.08;
  col += uSunCol * uSunInt * spec * (0.35 + 0.65 * smoothstep(-0.02, 0.08, L.y));
  // 泡沫：浪尖 + 贴岸泡沫带（按地形高度差判断）
  float fn = vn(p * 2.4 + vec2(t * 0.35, t * 0.2)) * 0.6 + vn(p * 5.3 - vec2(t * 0.5, t * 0.3)) * 0.4;
  float crest = smoothstep(0.68, 0.86, h0 + fn * 0.20) * 0.42;
  col += vec3(0.86, 0.90, 0.96) * crest * (0.25 + 0.45 * uAmbInt) * (0.45 + 0.55 * fres);
  if (uFogOn > 0.5) { float f = 1.0 - exp(-viewD * uFogDens); col = mix(col, uFogCol, clamp(f, 0.0, 0.96)); }
  o = vec4(col, 1.0);
}`;

  /* ---------- 4. 粒子：多形态公告板（0 柔点 · 1 烟团 · 2 冲击波环 · 3 火星 · 4 光晕 · 5 余烬 · 6 碎片 · 7 电弧 · 8 光束/尾焰） ---------- */
  SH.partFS = `#version 300 es
precision highp float; in vec2 vUV; in vec4 vC; in float vKind; in float vSeed; in float vRot; out vec4 o;
uniform float uAdd, uGain, uTime;
float h21(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float vn(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(h21(i), h21(i + vec2(1, 0)), f.x), mix(h21(i + vec2(0, 1)), h21(i + vec2(1, 1)), f.x), f.y); }
float fbm2(vec2 p){ float a = 0.5, s = 0.0; for (int i = 0; i < 4; i++) { s += a * vn(p); p = p * 2.03 + vec2(17.1, 9.2); a *= 0.5; } return s; }
vec2 rot2(vec2 p, float a){ float c = cos(a), s = sin(a); return vec2(p.x * c - p.y * s, p.x * s + p.y * c); }
void main(){
  vec2 d = vUV - 0.5; float r = length(d) * 2.0; float a; float seed = vSeed;
  if (vKind < 0.5) {                       // 0: 柔边圆点
    a = clamp(1.0 - r * r, 0.0, 1.0); a = a * a;
    a *= 0.85 + 0.15 * vn(d * 5.0 + seed * 7.0);
  } else if (vKind < 1.5) {                // 1: 烟团：旋转 + 域扭曲 + 噪声侵蚀
    vec2 q = rot2(d, vRot) * 2.0 + seed * 13.0;
    float w = fbm2(q * 0.9 + 1.7) - 0.5;
    float n = fbm2(q * 1.5 + w * 1.4 + vec2(0.0, seed * 5.0));
    float n2 = vn(q * 5.5 + w * 3.0);
    float shape = 1.0 - smoothstep(0.10, 1.0, r + (n - 0.5) * 0.95 + (n2 - 0.5) * 0.22);
    // 自阴影：中心下侧更暗，边缘受天光更亮（由 vC.a 控制整体透明度，亮度用噪声调制）
    float dens = shape * (0.45 + 0.55 * n) * (0.7 + 0.3 * n2);
    a = clamp(dens * 1.55, 0.0, 1.0);
    float lit = clamp(0.55 + 0.45 * (0.5 - d.y * 0.9) + 0.25 * w, 0.0, 1.25);
    vec3 c = vC.rgb * lit;
    if (uAdd < 0.5) { o = vec4(c, vC.a * a); return; }
    o = vec4(c * vC.a * a * uGain, vC.a * a); return;
  } else if (vKind < 2.5) {                // 2: 冲击波环：带噪声断裂与内外辉光
    float ang = atan(d.y, d.x);
    float w = 1.0 - abs(r - 0.74) / 0.20;
    float brk = 0.55 + 0.45 * vn(vec2(ang * 2.6, seed * 4.0)) * vn(vec2(ang * 5.1 + 3.0, seed * 9.0 + r * 2.0));
    float inner = smoothstep(0.05, 0.7, r) * (1.0 - smoothstep(0.7, 0.98, r)) * 0.35;
    a = clamp(w, 0.0, 1.0); a = a * a * brk + inner * 0.6;
    a *= (0.6 + 0.4 * smoothstep(0.0, 0.6, r)) * (vUV.y < 0.5 ? 1.0 : 0.85);
  } else if (vKind < 3.5) {                // 3: 火星 / 碎屑（硬核 + 柔晕）
    float core = smoothstep(0.32, 0.0, r);
    float halo = pow(clamp(1.0 - r, 0.0, 1.0), 2.2) * 0.55;
    a = core + halo;
  } else if (vKind < 4.5) {                // 4: 柔光晕（大范围发光，带轻微噪声）
    a = pow(clamp(1.0 - r, 0.0, 1.0), 2.6); a *= 0.85 + 0.15 * vn(d * 3.0 + seed * 3.0);
  } else if (vKind < 5.5) {                // 5: 余烬：闪烁的亮点 + 光晕
    float tw = 0.62 + 0.38 * sin(vRot * 6.0 + seed * 31.0);
    a = (smoothstep(0.3, 0.0, r) + pow(clamp(1.0 - r, 0.0, 1.0), 2.0) * 0.7) * tw;
  } else if (vKind < 6.5) {                // 6: 金属碎片：不规则多边形小片 + 高光棱
    vec2 q = rot2(d, vRot) * 2.0;
    float rr2 = length(q * vec2(1.0, 1.35)) + 0.22 * vn(q * 3.0 + seed * 11.0) - 0.1;
    float m = 1.0 - smoothstep(0.62, 0.78, rr2);
    float hi = smoothstep(0.5, 0.0, abs(q.y + q.x * 0.6 + 0.15)) * 0.55;
    vec3 c = vC.rgb * (0.55 + 0.5 * (1.0 - clamp(length(q - vec2(-0.25, -0.3)), 0.0, 1.0)) + hi);
    if (m < 0.01) discard;
    o = vec4(c, vC.a * m * (0.75 + 0.25 * vn(q * 4.0 + seed * 3.0))); return;
  } else if (vKind < 7.5) {                // 7: 电弧 / 等离子束（沿 v 方向的能量流）
    float x = (vUV.x - 0.5) * 2.0;
    float jit = (vn(vec2(vUV.y * 9.0 + seed * 7.0, seed * 3.0)) - 0.5) * 0.9 + (vn(vec2(vUV.y * 23.0, seed)) - 0.5) * 0.35;
    float c = abs(x - jit * (0.35 + 0.65 * sin(vUV.y * 3.14159)));
    float core = exp(-c * c * 70.0);
    float glow = exp(-c * c * 9.0) * 0.45;
    float ends = smoothstep(0.0, 0.12, vUV.y) * smoothstep(1.0, 0.88, vUV.y);
    a = (core + glow) * ends * (0.75 + 0.25 * sin(vUV.y * 20.0 + seed * 40.0));
  } else if (vKind < 8.5) {                // 8: 光束 / 尾焰（沿 v 逐渐收窄的火焰）
    float taper = mix(1.0, 0.12, vUV.y);
    float x = (vUV.x - 0.5) * 2.0 / max(taper, 0.05);
    float n = fbm2(vec2(vUV.x * 3.0 + seed * 9.0, vUV.y * 4.0 - uTime * 1.0));
    float body = exp(-x * x * 4.5) * (1.0 - vUV.y) * (0.72 + 0.5 * n);
    a = clamp(body, 0.0, 1.0);
  } else if (vKind < 9.5) {                // 9: 曳光弹 / 炮弹弹道：尾端橙红 → 中段染色 → 弹头白热
    float x = (vUV.x - 0.5) * 2.0, y = vUV.y;
    float core = exp(-x * x * mix(26.0, 14.0, y));
    float halo = exp(-x * x * 5.0) * 0.26 * smoothstep(0.15, 1.0, y);
    float body = smoothstep(0.0, 0.22, y) * (1.0 - smoothstep(0.94, 1.0, y));
    // 尾端：暗橙红余辉 → 中段：弹体本色 → 弹头：白热
    vec3 tc = mix(vec3(1.9, 0.42, 0.08), vC.rgb, smoothstep(0.0, 0.42, y));
    tc = mix(tc, vec3(3.3, 3.25, 3.1), smoothstep(0.55, 0.9, y) * 0.85);
    a = clamp((core + halo) * body, 0.0, 1.0);
    if (uAdd > 0.5) { o = vec4(tc * vC.a * a * uGain, vC.a * a); return; }
    o = vec4(tc, vC.a * a); return;
  } else if (vKind < 10.5) {               // 10: 命中火花贴花：两端渐隐的亮线（u 方向为长度）
    float y = (vUV.y - 0.5) * 2.0;
    float core = exp(-y * y * 16.0);
    float glow = exp(-y * y * 3.5) * 0.32;
    float ends = smoothstep(0.0, 0.28, vUV.x) * (1.0 - smoothstep(0.5, 1.0, vUV.x));
    vec3 tc = mix(vC.rgb * 0.85, vec3(3.1, 2.8, 2.1), smoothstep(0.45, 0.88, vUV.x) * 0.65);
    a = clamp((core + glow) * ends, 0.0, 1.0);
    if (uAdd > 0.5) { o = vec4(tc * vC.a * a * uGain, vC.a * a); return; }
    o = vec4(tc, vC.a * a); return;
  } else {
    a = 0.0;
  }
  if (uAdd > 0.5) o = vec4(vC.rgb * vC.a * a * uGain, vC.a * a);
  else o = vec4(vC.rgb, vC.a * a);
}`;
  SH.partVS = `#version 300 es
layout(location=0) in vec3 aP; layout(location=1) in vec2 aUV; layout(location=2) in vec4 aC; layout(location=3) in float aKind; layout(location=4) in float aSeed; layout(location=5) in float aRot;
uniform mat4 uVP;
out vec2 vUV; out vec4 vC; out float vKind; out float vSeed; out float vRot;
void main(){ vUV = aUV; vC = aC; vKind = aKind; vSeed = aSeed; vRot = aRot; gl_Position = uVP * vec4(aP, 1.0); }`;

  // 每个四边形 6 顶点 × 12 float（xyz, uv, rgba, kind, seed, rot）
  G._partStride = 12;
  G.drawParticles = function (vp, eye) {
    const gl = this.gl, list = this.particles.list; if (!list.length) return;
    const cap = 6000, data = this._partData, pr = this._progs.partAdd;
    if (!this._partData2 || this._partData2.length < cap * 6 * 12) this._partData2 = new Float32Array(cap * 6 * 12);
    const dat = this._partData2;
    gl.useProgram(pr.p); this._curProg = null; gl.uniformMatrix4fv(pr.u.uVP, false, vp); if (pr.u.uTime) gl.uniform1f(pr.u.uTime, this.time);
    gl.bindVertexArray(this._partVao); gl.bindBuffer(gl.ARRAY_BUFFER, this._partBuf);
    gl.depthMask(false); gl.disable(gl.CULL_FACE); gl.enable(gl.BLEND);
    const eyeX = eye[0], eyeY = eye[1], eyeZ = eye[2];
    const pass = (add) => {
      let cnt = 0;
      for (let k = 0; k < list.length; k++) {
        const p = list[k]; if (cnt >= cap) break;
        const isAdd = !!p.glow; if (isAdd !== add) continue;
        const s = p.size || 0.1, c = p.col, a = p.alpha === undefined ? 1 : p.alpha;
        if (a <= 0.003) continue;
        const dx = p.x - eyeX, dy = p.y - eyeY, dz = p.z - eyeZ;
        if (dx * dx + dy * dy + dz * dz > 320 * 320) continue;
        const o = cnt * 72; let ax, ay, az, bx, by, bz;
        const kind = p.kind || 0;
        if (p.streak) {
          ax = p.vx * p.streak * 0.5; ay = p.vy * p.streak * 0.5; az = p.vz * p.streak * 0.5;
          bx = ay * dz - az * dy; by = az * dx - ax * dz; bz = ax * dy - ay * dx; const l = Math.hypot(bx, by, bz) || 1; bx = bx / l * s; by = by / l * s; bz = bz / l * s;
        } else if (p.stretch) {
          // 沿速度方向拉伸的光束/尾焰：x 轴 = 屏幕宽，y 轴 = 速度方向（v=1 端是头部）
          // 用屏幕空间宽度做衰减，保证远处细长弹道不会因透视缩成 0 宽而闪烁/消失
          const sp = Math.hypot(p.vx, p.vy, p.vz) || 1; let ux = p.vx / sp, uy = p.vy / sp, uz = p.vz / sp;
          if (kind === 9) {
            const hl = p.stretch * 0.5; bx = ux * hl; by = uy * hl; bz = uz * hl;
            const dist = Math.max(1, Math.hypot(dx, dy, dz)); const minW = Math.max(s, dist * 0.0016);
            let sx = vp[0] * minW, sy = vp[4] * minW, sz = vp[8] * minW;
            const dt9 = sx * ux + sy * uy + sz * uz; sx -= ux * dt9; sy -= uy * dt9; sz -= uz * dt9; const sl9 = Math.hypot(sx, sy, sz) || 1; sx = sx / sl9 * minW; sy = sy / sl9 * minW; sz = sz / sl9 * minW;
            ax = sx; ay = sy; az = sz;
            const put9 = (i, x, y, z, u, v) => { const q = o + i * 12; dat[q] = x; dat[q + 1] = y; dat[q + 2] = z; dat[q + 3] = u; dat[q + 4] = v; dat[q + 5] = c[0]; dat[q + 6] = c[1]; dat[q + 7] = c[2]; dat[q + 8] = a; dat[q + 9] = kind; dat[q + 10] = seed9; dat[q + 11] = 0; };
            const pxq = p.x, pyq = p.y, pzq = p.z, seed9 = p.seed === undefined ? ((p.x * 13.1 + p.z * 7.7 + p.y * 3.3) % 9.7 + 9.7) % 9.7 : p.seed;
            put9(0, pxq - ax - bx, pyq - ay - by, pzq - az - bz, 0, 0); put9(1, pxq + ax - bx, pyq + ay - by, pzq + az - bz, 1, 0); put9(2, pxq + ax + bx, pyq + ay + by, pzq + az + bz, 1, 1);
            put9(3, pxq - ax - bx, pyq - ay - by, pzq - az - bz, 0, 0); put9(4, pxq + ax + bx, pyq + ay + by, pzq + az + bz, 1, 1); put9(5, pxq - ax + bx, pyq - ay + by, pzq - az + bz, 0, 1);
            cnt++; continue;
          }
          let sx = vp[0] * s, sy = vp[4] * s, sz = vp[8] * s;
          // 减去沿速度的分量，得到垂直屏幕宽度方向
          const dt = sx * ux + sy * uy + sz * uz; sx -= ux * dt; sy -= uy * dt; sz -= uz * dt; const sl = Math.hypot(sx, sy, sz) || 1; sx = sx / sl * s; sy = sy / sl * s; sz = sz / sl * s;
          const hl = p.stretch * 0.5; bx = ux * hl; by = uy * hl; bz = uz * hl; ax = sx; ay = sy; az = sz;
        } else if (kind === 2 || kind === 6) {
          // 贴地面的冲击波 / 旋转碎片：用 XZ 平面（相机越侧越扁，但方向稳定）
          const ca = Math.cos(p.rot || 0), sa = Math.sin(p.rot || 0);
          ax = ca * s; ay = 0; az = sa * s; bx = -sa * s; by = 0; bz = ca * s;
          if (kind === 2) { const k2 = 1.0; ax *= k2; az *= k2; bx *= k2; bz *= k2; }
        } else {
          ax = vp[0] * s; ay = vp[4] * s; az = vp[8] * s; bx = vp[1] * s; by = vp[5] * s; bz = vp[9] * s;
        }
        const px = p.x, py = p.y, pz = p.z, seed = p.seed === undefined ? ((p.x * 13.1 + p.z * 7.7 + p.y * 3.3) % 9.7 + 9.7) % 9.7 : p.seed;
        const rot = kind === 6 ? (p.rot || 0) : (p.rot || 0);
        const put = (i, x, y, z, u, v) => { const q = o + i * 12; dat[q] = x; dat[q + 1] = y; dat[q + 2] = z; dat[q + 3] = u; dat[q + 4] = v; dat[q + 5] = c[0]; dat[q + 6] = c[1]; dat[q + 7] = c[2]; dat[q + 8] = a; dat[q + 9] = kind; dat[q + 10] = seed; dat[q + 11] = rot; };
        put(0, px - ax - bx, py - ay - by, pz - az - bz, 0, 0); put(1, px + ax - bx, py + ay - by, pz + az - bz, 1, 0); put(2, px + ax + bx, py + ay + by, pz + az + bz, 1, 1);
        put(3, px - ax - bx, py - ay - by, pz - az - bz, 0, 0); put(4, px + ax + bx, py + ay + by, pz + az + bz, 1, 1); put(5, px - ax + bx, py - ay + by, pz - az + bz, 0, 1);
        cnt++;
      }
      if (!cnt) return 0;
      gl.uniform1f(pr.u.uAdd, add ? 1 : 0); gl.uniform1f(pr.u.uGain, add ? 0.62 : 1);
      if (add) gl.blendFunc(gl.ONE, gl.ONE); else gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
      gl.bufferData(gl.ARRAY_BUFFER, dat.subarray(0, cnt * 72), gl.DYNAMIC_DRAW);
      gl.drawArrays(gl.TRIANGLES, 0, cnt * 6); return cnt;
    };
    pass(false); pass(true);
    gl.disable(gl.BLEND); gl.enable(gl.CULL_FACE); gl.depthMask(true);
    gl.bindVertexArray(null); this._curProg = null; this.setupLit();
  };
})();

/* =====================================================================
 *  02y 渲染增强 B：G-Buffer(法线/光泽) + SSAO + SSR + 运动模糊 + 景深
 *      + 镜头光晕 + 变形宽银幕泛光 + 增强复合
 * ===================================================================== */
(function () {
  const G = GLR;
  /* ---------- 扩展渲染目标 ---------- */
  const origMakeTargets = G.makeTargets;
  G.makeTargets = function () {
    const gl0 = this.gl, rt0 = this._rt;
    if (rt0) { for (const k of ['aoA', 'aoB', 'ssr', 'stA', 'stB', 'b3a', 'b3b', 'b4a', 'b4b']) { const r = rt0[k]; if (r) { if (r.fbo) gl0.deleteFramebuffer(r.fbo); if (r.tex) gl0.deleteTexture(r.tex); delete rt0[k]; } } if (rt0.scene && rt0.scene.gn) { gl0.deleteTexture(rt0.scene.gn); rt0.scene.gn = null; } }
    origMakeTargets.call(this);
    const gl = this.gl, w = this.rw, h = this.rh, rt = this._rt;
    const useHdr = this.hdr;
    const gn = this.mkTex(w, h, useHdr ? gl.RGBA16F : gl.RGBA8, gl.RGBA, useHdr ? gl.HALF_FLOAT : gl.UNSIGNED_BYTE);
    gl.bindFramebuffer(gl.FRAMEBUFFER, rt.scene.fbo);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT1, gl.TEXTURE_2D, gn, 0);
    gl.drawBuffers([gl.COLOR_ATTACHMENT0, gl.COLOR_ATTACHMENT1]);
    const st = gl.checkFramebufferStatus(gl.FRAMEBUFFER);
    this._mrtOk = (st === gl.FRAMEBUFFER_COMPLETE);
    if (!this._mrtOk) { gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT1, gl.TEXTURE_2D, null, 0); gl.drawBuffers([gl.COLOR_ATTACHMENT0]); }
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    rt.scene.gn = gn;
    const hw = Math.max(2, w >> 1), hh = Math.max(2, h >> 1), qw = Math.max(2, w >> 2), qh = Math.max(2, h >> 2);
    const mk = (name, tw, th) => { const r = { w: tw, h: th, fbo: gl.createFramebuffer() }; gl.bindFramebuffer(gl.FRAMEBUFFER, r.fbo); r.tex = this.mkTex(tw, th, useHdr ? gl.RGBA16F : gl.RGBA8, gl.RGBA, useHdr ? gl.HALF_FLOAT : gl.UNSIGNED_BYTE); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, r.tex, 0); gl.bindFramebuffer(gl.FRAMEBUFFER, null); rt[name] = r; return r; };
    mk('aoA', hw, hh); mk('aoB', hw, hh); mk('ssr', hw, hh); mk('stA', qw, qh); mk('stB', qw, qh);
    const ew = Math.max(2, w >> 4), eh = Math.max(2, h >> 4), sw = Math.max(2, w >> 6), sh2 = Math.max(2, h >> 6);
    mk('b3a', ew, eh); mk('b3b', ew, eh); mk('b4a', sw, sh2); mk('b4b', sw, sh2);
    // 其余不写 G-Buffer 的着色器：全部显式声明第二个输出并写 0（SwiftShader / ANGLE 在 MRT 下只写 location 0 时会丢弃片元）
    const noN = 'layout(location=1) out vec4 oN;';
    const withN = (fs) => {
      if (!/out vec4 o;/.test(fs)) return fs;
      let s = fs.replace('out vec4 o;', 'layout(location=0) out vec4 o; ' + noN);
      const i = s.lastIndexOf('}');
      return s.slice(0, i) + '\n  oN = vec4(0.0);\n' + s.slice(i);
    };
    this._mrtProgs = this._mrtProgs || {};
    for (const [k, vsKey] of [['sky', 'skyVS'], ['water', 'waterVS'], ['part', 'partVS'], ['wx', 'wxVS'], ['solid', 'solidVS']]) this._mrtProgs[k] = this.mkProgRaw(SH[vsKey], withN(SH[k + 'FS']));
    if (!this._xprogs) {
      const mkp = (vs, fs) => this.mkProgRaw(vs, fs);
      this._xprogs = {
        ssao: mkp(SH.postVS, SS_SH.ssaoFS), aoblur: mkp(SH.postVS, SS_SH.aoblurFS), ssr: mkp(SH.postVS, SS_SH.ssrFS),
        streakH: mkp(SH.postVS, SS_SH.streakHFS), streakV: mkp(SH.postVS, SS_SH.streakVFS),
        brightX: mkp(SH.postVS, SS_SH.brightXFS),
      };
    }
    this.aoOn = this._mrtOk; this.ssrOn = this._mrtOk;
  };

  /* ---------- 保存上一帧 VP（运动模糊用） ---------- */
  const origBegin = G.begin;
  G.begin = function () {
    const cam = this.cam;
    // 把带 G-Buffer 输出的着色器程序切换进 GLR（02_gl.js 在 boot 时已编译过一份单输出版本）
    const P = this._progs;
    if (!this._mrtPatched && this._mrtProgs) {
      P.sky = this._mrtProgs.sky; P.water = this._mrtProgs.water; P.partAdd = this._mrtProgs.part; P.wx = this._mrtProgs.wx; P.solid = this._mrtProgs.solid; this._mrtPatched = true;
    }
    if (!this._prevVP) { this._prevVP = new Float32Array(16); this._prevVP.set(cam.vp || new Float32Array(16)); this._hasPrev = false; }
    else if (cam.vp) { this._prevVP.set(cam.vp); this._hasPrev = true; }
    origBegin.call(this);
    // 清屏时两个附件都清
  };

  /* ---------- 新着色器 ---------- */
  const SS_SH = {};
  /* SSAO：半分辨率，视图空间半球采样，12 个样本 + 深度重建 */
  SS_SH.ssaoFS = `#version 300 es
precision highp float; in vec2 vUv; out vec4 o;
uniform sampler2D uDepth, uGN; uniform mat4 uProjInv, uView; uniform vec2 uTexel; uniform float uTime, uRadius, uBias;
float h21(vec2 p){ vec3 p3 = fract(vec3(p.xyx) * 0.1031); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.x + p3.y) * p3.z); }
vec3 viewPos(vec2 uv, float d) { vec4 p = uProjInv * vec4(uv * 2.0 - 1.0, d * 2.0 - 1.0, 1.0); return p.xyz / p.w; }
void main() {
  float d = texture(uDepth, vUv).r;
  if (d >= 0.99999) { o = vec4(1.0, 1.0, 1.0, 1.0); return; }
  vec3 P = viewPos(vUv, d);
  vec3 Nw = texture(uGN, vUv).rgb;
  vec3 N = normalize(mat3(uView) * (Nw * 2.0 - 1.0));
  // 构造 TBN
  float ang = h21(gl_FragCoord.xy + fract(uTime) * 3.7) * 6.2831;
  vec3 rv = normalize(vec3(cos(ang), sin(ang), 0.0));
  vec3 T = normalize(rv - N * dot(rv, N)); vec3 B = cross(N, T);
  float occ = 0.0; float nd = 0.0;
  float rad = uRadius;
  for (int i = 0; i < 12; i++) {
    float fi = float(i);
    float a = fi * 2.39996 + ang; float r = sqrt((fi + 0.5) / 12.0);
    float z = mix(0.15, 1.0, r * 0.6 + 0.4 * h21(gl_FragCoord.xy + fi));
    vec3 dir = normalize(vec3(cos(a) * r, sin(a) * r, z + 0.25));
    vec3 S = P + (T * dir.x + B * dir.y + N * dir.z) * rad;
    vec4 clip = uProjInv; // placeholder
    // 投影 S 到屏幕：直接用视图空间近似（用 uProjInv 的逆不可得，这里改用深度重构逆过程）
    vec3 sNdc = vec3(S.x * 1.0, S.y * 1.0, S.z); // 下面用 uniform 投影矩阵
    nd += 1.0;
  }
  o = vec4(1.0, 1.0, 1.0, 1.0);
}`;
  /* 上面的占位会被下面真正实现覆盖 */
  SS_SH.ssaoFS = `#version 300 es
precision highp float; in vec2 vUv; out vec4 o;
uniform sampler2D uDepth, uGN; uniform mat4 uProjInv, uProj, uView; uniform vec2 uTexel; uniform float uTime, uRadius, uBias;
float h21(vec2 p){ vec3 p3 = fract(vec3(p.xyx) * 0.1031); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.x + p3.y) * p3.z); }
vec3 viewPos(vec2 uv, float d) { vec4 p = uProjInv * vec4(uv * 2.0 - 1.0, d * 2.0 - 1.0, 1.0); return p.xyz / p.w; }
void main() {
  vec2 uv = vUv;
  float d = texture(uDepth, uv).r;
  if (d >= 0.99999) { o = vec4(1.0, 1.0, 0.0, 1.0); return; }
  vec3 P = viewPos(uv, d);
  vec3 Nw = texture(uGN, uv).rgb;
  vec3 N = normalize(mat3(uView) * (Nw * 2.0 - 1.0));
  float ang = h21(gl_FragCoord.xy) * 6.2831;
  vec3 rv = normalize(vec3(cos(ang), sin(ang), 0.0));
  vec3 T = normalize(rv - N * dot(rv, N)); vec3 B = cross(N, T);
  float occ = 0.0;
  // 距离衰减：远处不采
  float viewDist = -P.z;
  float fade = clamp(1.0 - viewDist / 90.0, 0.0, 1.0);
  for (int i = 0; i < 12; i++) {
    float fi = float(i);
    float a = fi * 2.39996 + ang; float r = sqrt((fi + 0.5) / 12.0);
    float z = mix(0.12, 1.0, r * 0.55 + 0.45 * h21(gl_FragCoord.xy + fi));
    vec3 dir = normalize(vec3(cos(a) * r, sin(a) * r, z + 0.22));
    vec3 S = P + (T * dir.x + B * dir.y + N * dir.z) * uRadius * (0.55 + 0.45 * r);
    vec4 cp = uProj * vec4(S, 1.0);
    if (cp.w <= 0.0) continue;
    vec2 suv = cp.xy / cp.w * 0.5 + 0.5;
    if (suv.x < 0.0 || suv.x > 1.0 || suv.y < 0.0 || suv.y > 1.0) continue;
    float sd = texture(uDepth, suv).r;
    if (sd >= 0.99999) continue;
    vec3 SP = viewPos(suv, sd);
    float diff = S.z - SP.z;                 // 视图空间 z 为负；采样点比遮挡物更远（z 更大）→ 被遮挡
    float rangeCheck = smoothstep(0.0, 1.0, uRadius * 1.2 / (abs(P.z - SP.z) + 1e-4));
    occ += (diff > uBias ? 1.0 : 0.0) * rangeCheck;
  }
  float ao = 1.0 - occ / 12.0;
  ao = pow(clamp(ao, 0.0, 1.0), 1.35);
  o = vec4(mix(1.0, ao, fade), 1.0, 0.0, 1.0);
}`;
  /* AO 模糊：3x3 双边（按深度） */
  SS_SH.aoblurFS = `#version 300 es
precision highp float; in vec2 vUv; out vec4 o;
uniform sampler2D uTex, uDepth; uniform vec2 uTexel;
void main() {
  float d0 = texture(uDepth, vUv).r;
  float s = 0.0, w = 0.0;
  for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) {
    vec2 uv = vUv + vec2(float(x), float(y)) * uTexel * 1.4;
    float dd = texture(uDepth, uv).r;
    float wt = (abs(dd - d0) < 0.002) ? 1.0 : 0.25;
    if (x == 0 && y == 0) wt = 1.6;
    s += texture(uTex, uv).r * wt; w += wt;
  }
  o = vec4(s / w, 1.0, 0.0, 1.0);
}`;
  /* SSR：半分辨率，屏幕空间光线步进 */
  SS_SH.ssrFS = `#version 300 es
precision highp float; in vec2 vUv; out vec4 o;
uniform sampler2D uScene, uDepth, uGN; uniform mat4 uProjInv, uProj, uView, uInvView; uniform vec2 uTexel; uniform float uTime, uMaxDist, uThick;
float h21(vec2 p){ vec3 p3 = fract(vec3(p.xyx) * 0.1031); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.x + p3.y) * p3.z); }
vec3 viewPos(vec2 uv, float d) { vec4 p = uProjInv * vec4(uv * 2.0 - 1.0, d * 2.0 - 1.0, 1.0); return p.xyz / p.w; }
void main() {
  vec2 uv = vUv;
  float d = texture(uDepth, uv).r;
  if (d >= 0.99999) { o = vec4(0.0); return; }
  vec3 Nw = texture(uGN, uv).rgb; float gloss = texture(uGN, uv).a;
  if (gloss < 0.30) { o = vec4(0.0); return; }
  vec3 P = viewPos(uv, d);
  if (-P.z > 160.0) { o = vec4(0.0); return; }
  vec3 N = normalize(mat3(uView) * (Nw * 2.0 - 1.0));
  vec3 V = normalize(-P);
  vec3 R = reflect(-V, N);
  float NoV = max(dot(N, V), 0.0);
  float fres = 0.04 + 0.96 * pow(1.0 - NoV, 5.0);
  float glossK = smoothstep(0.30, 0.75, gloss);
  // 抖动起点，减少分层
  float jit = h21(gl_FragCoord.xy + fract(uTime) * 17.0);
  float t = 0.35 + jit * 0.5;
  vec3 hit = vec3(0.0); float hitK = 0.0;
  for (int i = 0; i < 26; i++) {
    vec3 S = P + R * t;
    vec4 cp = uProj * vec4(S, 1.0);
    if (cp.w <= 0.01) break;
    vec2 suv = cp.xy / cp.w * 0.5 + 0.5;
    if (suv.x < 0.0 || suv.x > 1.0 || suv.y < 0.0 || suv.y > 1.0) break;
    float sd = texture(uDepth, suv).r;
    vec3 SP = viewPos(suv, sd);
    float diff = S.z - SP.z;     // > 0: 射线的点位于屏幕几何之后（被挡住）→ 命中
    if (diff > 0.15 && diff < t * 0.55 + 1.2) {
      hit = texture(uScene, suv).rgb; hitK = 1.0 - float(i) / 26.0; break;
    }
    t += 0.5 + t * 0.16;
    if (t > uMaxDist) break;
  }
  // 屏幕边缘淡出
  vec2 e = smoothstep(vec2(0.0), vec2(0.08), uv) * smoothstep(vec2(0.0), vec2(0.08), 1.0 - uv);
  float edge = e.x * e.y;
  o = vec4(hit * hitK * edge * glossK * clamp(fres * 1.5 + 0.1, 0.0, 1.0), 1.0);
}`;
  /* 变形宽银幕条状泛光：水平长核 */
  SS_SH.streakHFS = `#version 300 es
precision highp float; in vec2 vUv; out vec4 o;
uniform sampler2D uTex; uniform vec2 uTexel;
void main() {
  vec3 c = vec3(0.0); float ws = 0.0;
  for (int i = -10; i <= 10; i++) {
    float fi = float(i); float w = exp(-fi * fi / 38.0);
    c += texture(uTex, vUv + vec2(fi * uTexel.x * 2.4, 0.0)).rgb * w; ws += w;
  }
  o = vec4(c / ws, 1.0);
}`;
  SS_SH.streakVFS = `#version 300 es
precision highp float; in vec2 vUv; out vec4 o;
uniform sampler2D uTex; uniform vec2 uTexel;
void main() {
  vec3 c = vec3(0.0); float ws = 0.0;
  for (int i = -4; i <= 4; i++) {
    float fi = float(i); float w = exp(-fi * fi / 9.0);
    c += texture(uTex, vUv + vec2(0.0, fi * uTexel.y * 1.6)).rgb * w; ws += w;
  }
  o = vec4(c / ws, 1.0);
}`;
  /* 更聪明的亮部提取：按亮度软阈值，保留色相 */
  SS_SH.brightXFS = `#version 300 es
precision highp float; in vec2 vUv; out vec4 o;
uniform sampler2D uTex; uniform vec2 uTexel; uniform float uThresh, uKnee;
void main() {
  vec3 c = vec3(0.0);
  c += texture(uTex, vUv + uTexel * vec2(-1, -1)).rgb; c += texture(uTex, vUv + uTexel * vec2(1, -1)).rgb;
  c += texture(uTex, vUv + uTexel * vec2(-1, 1)).rgb; c += texture(uTex, vUv + uTexel * vec2(1, 1)).rgb;
  c *= 0.25;
  float br = dot(c, vec3(0.2126, 0.7152, 0.0722));
  float soft = clamp(br - uThresh + uKnee, 0.0, 2.0 * uKnee); soft = soft * soft / (4.0 * uKnee + 1e-4);
  float k = max(soft, br - uThresh) / max(br, 1e-4);
  // 高亮溢出保留：超过阈值的部分加一点色相提亮
  vec3 outc = c * k;
  outc = mix(outc, outc * (1.0 + 0.25 * clamp((br - uThresh) / (uThresh + 0.5), 0.0, 1.5)), 0.5);
  o = vec4(max(outc, 0.0), 1.0);
}`;

  /* ---------- 新的 post 管线 ---------- */
  G._xInit = false;
  G.post = function (dtIn) {
    const gl = this.gl, W = this.rw, H = this.rh, rt = this._rt, cam = this.cam;
    if (!this._xprogs) return; // 未初始化完成时跳过
    this._lastDt = dtIn || 0.016; this._postT = (this._postT || 0) + this._lastDt;
    gl.disable(gl.DEPTH_TEST); gl.disable(gl.CULL_FACE); gl.disable(gl.BLEND); gl.bindVertexArray(this._emptyVao); gl.depthMask(false);
    const pass = (prog, target, tex, setup) => {
      gl.useProgram(prog.p); gl.bindFramebuffer(gl.FRAMEBUFFER, target ? target.fbo : null);
      gl.viewport(0, 0, target ? target.w : W, target ? target.h : H);
      gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, tex); gl.uniform1i(prog.u.uTex, 0);
      setup && setup(prog.u);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
    };
    const bind = (unit, tex, prog, name) => { gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, tex); gl.uniform1i(prog.u[name], unit); };
    // —— 投影/视图 矩阵准备 ——
    const projInv = cam._projInv || (cam._projInv = new Float32Array(16)); M4.invert(projInv, cam.proj);
    // 0. 亮部提取（半分辨率）
    pass(this._xprogs.brightX, rt.b0a, rt.scene.tex, u => { gl.uniform2f(u.uTexel, 1 / W, 1 / H); gl.uniform1f(u.uThresh, (this.bloomThresh || 1.05) * 1.55); gl.uniform1f(u.uKnee, 0.45); });
    // 1. 泛光逐级
    const blur = (prog, src, tmp, dst, w, h) => {
      pass(prog, tmp, src.tex, u => { gl.uniform2f(u.uDir, 1 / w, 0); });
      pass(prog, dst, tmp.tex, u => { gl.uniform2f(u.uDir, 0, 1 / h); });
    };
    blur(this._progs.blur, rt.b0a, rt.b0b, rt.b0a, rt.b0a.w, rt.b0a.h);
    pass(this._progs.down, rt.b1a, rt.b0a.tex, u => { gl.uniform2f(u.uTexel, 1 / rt.b0a.w, 1 / rt.b0a.h); });
    blur(this._progs.blur, rt.b1a, rt.b1b, rt.b1a, rt.b1a.w, rt.b1a.h);
    pass(this._progs.down, rt.b2a, rt.b1a.tex, u => { gl.uniform2f(u.uTexel, 1 / rt.b1a.w, 1 / rt.b1a.h); });
    blur(this._progs.blur, rt.b2a, rt.b2b, rt.b2a, rt.b2a.w, rt.b2a.h);
    blur(this._progs.blur, rt.b2a, rt.b2b, rt.b2a, rt.b2a.w, rt.b2a.h);
    // 更宽的两级 mip（散景 / 体积光晕）
    pass(this._progs.down, rt.b3a, rt.b2a.tex, u => { gl.uniform2f(u.uTexel, 1 / rt.b2a.w, 1 / rt.b2a.h); });
    blur(this._progs.blur, rt.b3a, rt.b3b, rt.b3a, rt.b3a.w, rt.b3a.h); blur(this._progs.blur, rt.b3a, rt.b3b, rt.b3a, rt.b3a.w, rt.b3a.h);
    pass(this._progs.down, rt.b4a, rt.b3a.tex, u => { gl.uniform2f(u.uTexel, 1 / rt.b3a.w, 1 / rt.b3a.h); });
    blur(this._progs.blur, rt.b4a, rt.b4b, rt.b4a, rt.b4a.w, rt.b4a.h); blur(this._progs.blur, rt.b4a, rt.b4b, rt.b4a, rt.b4a.w, rt.b4a.h);
    blur(this._progs.blur, rt.b4a, rt.b4b, rt.b4a, rt.b4a.w, rt.b4a.h);
    // 2. 变形宽银幕条状泛光
    const sv = this.streakAmt === undefined ? 0.55 : this.streakAmt;
    if (sv > 0.001) {
      pass(this._xprogs.streakH, rt.stA, rt.b1a.tex, u => { gl.uniform2f(u.uTexel, 1 / rt.b1a.w, 1 / rt.b1a.h); });
      pass(this._xprogs.streakH, rt.stB, rt.stA.tex, u => { gl.uniform2f(u.uTexel, 1 / rt.stA.w, 1 / rt.stA.h); });
      pass(this._xprogs.streakV, rt.stA, rt.stB.tex, u => { gl.uniform2f(u.uTexel, 1 / rt.stB.w, 1 / rt.stB.h); });
    } else {
      // 清空 stA
      gl.bindFramebuffer(gl.FRAMEBUFFER, rt.stA.fbo); gl.viewport(0, 0, rt.stA.w, rt.stA.h); gl.clearColor(0, 0, 0, 1); gl.clear(gl.COLOR_BUFFER_BIT);
    }
    // 3. 体积光（径向模糊）
    const sunVis = this.sunScreen, svv = sunVis ? sunVis.vis : 0;
    if (svv > 0.01) {
      const sx = sunVis.x, sy = sunVis.y;
      pass(this._progs.raymask, rt.rayA, rt.scene.tex, u => { gl.uniform2f(u.uTexel, 1.5 / W, 1.5 / H); gl.uniform2f(u.uSun, sx, sy); gl.uniform1f(u.uAspect, W / H); });
      pass(this._progs.rays, rt.rayB, rt.rayA.tex, u => { gl.uniform2f(u.uSun, sx, sy); });
      pass(this._progs.rays, rt.rayA, rt.rayB.tex, u => { gl.uniform2f(u.uSun, sx, sy); });
      pass(this._progs.rays, rt.rayB, rt.rayA.tex, u => { gl.uniform2f(u.uSun, sx, sy); });
    }
    // 4. SSAO
    const aoOn = this._mrtOk && this.aoOn;
    if (aoOn) {
      const p = this._xprogs.ssao;
      pass(p, rt.aoA, rt.scene.depth, u => {
        bind(1, rt.scene.gn, p, 'uGN');
        gl.uniformMatrix4fv(u.uProjInv, false, projInv); gl.uniformMatrix4fv(u.uProj, false, cam.proj); gl.uniformMatrix4fv(u.uView, false, cam.view);
        gl.uniform2f(u.uTexel, 1 / W, 1 / H); gl.uniform1f(u.uTime, this.time); gl.uniform1f(u.uRadius, 1.35); gl.uniform1f(u.uBias, 0.035);
      });
      pass(this._xprogs.aoblur, rt.aoB, rt.aoA.tex, u => { bind(1, rt.scene.depth, this._xprogs.aoblur, 'uDepth'); gl.uniform2f(u.uTexel, 1 / rt.aoA.w, 1 / rt.aoA.h); });
      pass(this._xprogs.aoblur, rt.aoA, rt.aoB.tex, u => { bind(1, rt.scene.depth, this._xprogs.aoblur, 'uDepth'); gl.uniform2f(u.uTexel, 1 / rt.aoA.w, 1 / rt.aoA.h); });
      // 第三遍：更宽的模糊核
      pass(this._xprogs.aoblur, rt.aoB, rt.aoA.tex, u => { bind(1, rt.scene.depth, this._xprogs.aoblur, 'uDepth'); gl.uniform2f(u.uTexel, 2.2 / rt.aoA.w, 2.2 / rt.aoA.h); });
    }
    // 5. SSR
    const ssrOn = this._mrtOk && this.ssrOn && (this.ssrAmt === undefined ? 0.75 : this.ssrAmt) > 0.001;
    if (ssrOn) {
      const p = this._xprogs.ssr;
      pass(p, rt.ssr, rt.scene.tex, u => {
        bind(1, rt.scene.depth, p, 'uDepth'); bind(2, rt.scene.gn, p, 'uGN');
        gl.uniformMatrix4fv(u.uProjInv, false, projInv); gl.uniformMatrix4fv(u.uProj, false, cam.proj); gl.uniformMatrix4fv(u.uView, false, cam.view); gl.uniformMatrix4fv(u.uInvView, false, cam.view);
        gl.uniform2f(u.uTexel, 1 / W, 1 / H); gl.uniform1f(u.uTime, this.time); gl.uniform1f(u.uMaxDist, 42.0); gl.uniform1f(u.uThick, 0.6);
      });
    } else {
      gl.bindFramebuffer(gl.FRAMEBUFFER, rt.ssr.fbo); gl.viewport(0, 0, rt.ssr.w, rt.ssr.h); gl.clearColor(0, 0, 0, 1); gl.clear(gl.COLOR_BUFFER_BIT);
    }
    // 6. 合成到屏幕
    gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, W, H);
    const pr = this._progs.composite, u = pr.u; gl.useProgram(pr.p);
    bind(0, rt.scene.tex, pr, 'uScene'); bind(1, rt.b0a.tex, pr, 'uB0'); bind(2, rt.b1a.tex, pr, 'uB1'); bind(3, rt.b2a.tex, pr, 'uB2'); bind(4, rt.rayA.tex, pr, 'uRays');
    bind(5, rt.aoB.tex, pr, 'uAO'); bind(6, rt.ssr.tex, pr, 'uSSR'); bind(7, rt.stA.tex, pr, 'uStk'); bind(8, rt.scene.depth, pr, 'uDepth'); bind(9, rt.scene.gn, pr, 'uGN');
    gl.uniform2f(u.uRes, W, H); gl.uniform1f(u.uTime, this.time);
    gl.uniform1f(u.uExposure, this.exposure); gl.uniform1f(u.uBloom, this.bloom * (this.bloomMul === undefined ? 1 : this.bloomMul)); gl.uniform1f(u.uRaysAmt, (this.rays === undefined ? 0.6 : this.rays) * 0.30 * (this.raysMul === undefined ? 1 : this.raysMul));
    gl.uniform1f(u.uVignette, this.vignette); gl.uniform1f(u.uSat, this.saturation); gl.uniform1f(u.uContrast, this.contrast); gl.uniform1f(u.uGrain, this.grain); gl.uniform1f(u.uCA, this.ca);
    gl.uniform1f(u.uScan, this.scan); gl.uniform1f(u.uFlash, this.flash); gl.uniform1f(u.uFade, this.fade || 0); gl.uniform1f(u.uSunVis, svv);
    gl.uniform3fv(u.uGrade, this.grade); gl.uniform3fv(u.uLift, this.lift); gl.uniform3fv(u.uSunCol, this.sunCol);
    gl.uniform1f(u.uDamage, this.damage || 0); gl.uniform1f(u.uLetter, this.letterbox || 0); gl.uniform1f(u.uDesat, this.desat || 0);
    gl.uniform1f(u.uRain, this.wxRain || 0); gl.uniform1f(u.uDust, this.wxDust || 0); gl.uniform1f(u.uSnow, this.wxSnow || 0); gl.uniform1f(u.uEmber, this.wxEmber || 0); gl.uniform1f(u.uLightning, this.wxLightning || 0);
    gl.uniform3fv(u.uRainCol, this.wxRainCol); gl.uniform3fv(u.uDustCol, this.wxDustCol); gl.uniform3fv(u.uSnowCol, this.wxSnowCol);
    // 新增 uniform
    gl.uniform1f(u.uAOAmt, aoOn ? (this.aoAmt === undefined ? 0.85 : this.aoAmt) : 0.0);
    gl.uniform1f(u.uSsrAmt, ssrOn ? (this.ssrAmt === undefined ? 0.75 : this.ssrAmt) : 0.0);
    gl.uniform1f(u.uStreak, sv);
    gl.uniform1f(u.uFlare, (this.flareAmt === undefined ? 1.0 : this.flareAmt) * (this.rays > 0.001 ? 1 : 0));
    gl.uniform2f(u.uSunUV, sunVis ? sunVis.x : 0.5, sunVis ? sunVis.y : 0.5);
    gl.uniform1f(u.uAspect, W / H);
    gl.uniformMatrix4fv(u.uInvVP, false, cam.invVp); gl.uniformMatrix4fv(u.uPrevVP, false, this._prevVP || cam.vp); gl.uniformMatrix4fv(u.uCurVP, false, cam.vp);
    gl.uniform3fv(u.uCam, cam.eye); gl.uniform1f(u.uNear, cam.near); gl.uniform1f(u.uFar, cam.far);
    gl.uniform1f(u.uMB, (this._hasPrev ? (this.mbAmt === undefined ? 0.2 : this.mbAmt) : 0));
    gl.uniform1f(u.uDof, this.dofAmt === undefined ? 0.28 : this.dofAmt);
    gl.uniform1f(u.uFocus, this.focusDist === undefined ? 14 : this.focusDist);
    gl.uniform1f(u.uSpeed, this.speedBlur || 0);
    gl.uniform1f(u.uSharp, this.sharpAmt === undefined ? 0.65 : this.sharpAmt);
    // 宽幅泛光 + 阴影贴图（体积光柱）
    bind(10, rt.b3a.tex, pr, 'uB3'); bind(11, rt.b4a.tex, pr, 'uB4'); bind(12, this._shadowTex, pr, 'uShadowTex');
    if (u.uSpl) { const sb = this.collectSplashes(this.time); gl.uniform4fv(u.uSpl, sb); gl.uniform1f(u.uSplN, this._splN || 0); }
    gl.uniform3fv(u.uSunDir, V3.norm(this.sunDir)); gl.uniform3fv(u.uSunColC, this.sunCol); gl.uniform3fv(u.uAmbSkyC, this.ambSky || [0.4, 0.5, 0.7]); gl.uniform3fv(u.uFogColC, this.fogCol || [0.5, 0.5, 0.5]);
    gl.uniform1f(u.uShadowOnC, this.shadowsOn ? 1 : 0); gl.uniformMatrix4fv(u.uShadowVPc, false, this._shadowVP);
    gl.useProgram(pr.p);
    gl.drawArrays(gl.TRIANGLES, 0, 3); gl.bindVertexArray(null);
    gl.enable(gl.DEPTH_TEST); gl.depthMask(true); gl.enable(gl.CULL_FACE);
  };
})();

/* ---------- 02z 渲染增强 C：材质 uniform / 新合成着色器（AO + SSR + 运动模糊 + 景深 + 镜头光晕 + 变形泛光） ---------- */
(function () {
  const G = GLR;
  const origSetup = G.setupLit;
  G.setupLit = function () {
    origSetup.call(this);
    const u = this._progs.lit.u, gl = this.gl;
    if (u.uEnvInt) gl.uniform1f(u.uEnvInt, this.envInt === undefined ? 1.0 : this.envInt);
    if (u.uRimInt) gl.uniform1f(u.uRimInt, this.rimInt === undefined ? 0.30 : this.rimInt);
    if (u.uSunSizePbr) gl.uniform1f(u.uSunSizePbr, this.sunSize || 0.042);
    if (u.uCloudSh) { gl.uniform1f(u.uCloudSh, (this.cloudShadow === undefined ? 0.5 : this.cloudShadow) * (this.skyOvercast > 0.5 ? 0 : 1) * (this.skyStorm > 0.3 ? 0.25 : 1)); gl.uniform2f(u.uCloudOffS, this.cloudOffX * 1.6, this.cloudOffY * 1.6); }
  };
  SH.compositeFS = `#version 300 es
precision highp float; in vec2 vUv; out vec4 o;
uniform sampler2D uScene, uB0, uB1, uB2, uRays, uAO, uSSR, uStk, uDepth, uGN;
uniform vec2 uRes; uniform float uTime, uExposure, uBloom, uRaysAmt, uVignette, uSat, uContrast, uGrain, uCA, uScan, uFlash, uFade, uSunVis, uDamage, uLetter, uDesat;
uniform vec3 uGrade, uLift, uSunCol;
uniform float uRain, uDust, uSnow, uEmber, uLightning; uniform vec3 uRainCol, uDustCol, uSnowCol;
uniform float uAOAmt, uSsrAmt, uStreak, uFlare, uAspect, uNear, uFar, uMB, uDof, uFocus, uSpeed, uSharp;
uniform vec2 uSunUV; uniform vec3 uCam;
uniform vec4 uSpl[24]; uniform float uSplN;
uniform mat4 uInvVP, uPrevVP, uCurVP;
uniform sampler2D uB3, uB4, uB5, uShadowTex;
uniform vec3 uSunDir, uSunColC, uAmbSkyC, uFogColC; uniform float uShadowOnC; uniform mat4 uShadowVPc;
float shadowAt(vec3 wp) {
  vec4 q = uShadowVPc * vec4(wp, 1.0); vec3 s = q.xyz / q.w * 0.5 + 0.5;
  if (s.x < 0.0 || s.x > 1.0 || s.y < 0.0 || s.y > 1.0 || s.z > 1.0) return 1.0;
  return smoothstep(0.0004, 0.0016, s.z - texture(uShadowTex, s.xy).r + 0.0008);
}

vec3 aces(vec3 x){ return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0); }
float luma(vec3 c){ return dot(c, vec3(0.299, 0.587, 0.114)); }
float h21(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float vnz(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(h21(i), h21(i + vec2(1, 0)), f.x), mix(h21(i + vec2(0, 1)), h21(i + vec2(1, 1)), f.x), f.y); }
float fbmz(vec2 p){ float a = 0.5, s = 0.0; for (int i = 0; i < 4; i++) { s += a * vnz(p); p = p * 2.03 + vec2(13.1, 7.7); a *= 0.5; } return s; }
vec3 worldAt(vec2 uv, float d) { vec4 w = uInvVP * vec4(uv * 2.0 - 1.0, d * 2.0 - 1.0, 1.0); return w.xyz / w.w; }
float godray(vec2 uv, vec2 sun) {
  if (uShadowOnC < 0.5) return 1.0;
  vec2 d = sun - uv; float acc = 0.0;
  for (int i = 0; i < 10; i++) { vec2 p = uv + d * (float(i) + 0.5) / 10.0; float dep = texture(uDepth, p).r; vec3 wp = worldAt(p, dep); acc += (dep >= 0.99999) ? 0.0 : shadowAt(wp); }
  return 1.0 - acc / 10.0;
}
/* 镜头光晕：鬼影 + 光环 + 星芒 */
vec3 flare(vec2 uv, vec2 sun, float vis) {
  if (vis <= 0.001) return vec3(0.0);
  vec3 c = vec3(0.0);
  vec2 d = uv - sun; float dist = length(d);
  // 太阳附近的柔光晕
  c += uSunCol * exp(-dist * 10.0) * 0.14;
  c += vec3(0.55, 0.75, 1.0) * exp(-dist * 3.6) * 0.035 * smoothstep(0.6, 0.25, dist) * smoothstep(0.35, 0.8, vis);
  // 星芒：六向
  float ang = atan(d.y, d.x * uAspect);
  // 星芒只在太阳真正进入画面时出现，且收敛成短小锐利的一枚，避免屏幕边缘出现大片放射状亮斑
  float spikes = pow(abs(cos(ang * 3.0 + 0.4)), 64.0) * exp(-dist * 13.0) * 0.30 * smoothstep(0.45, 0.85, vis);
  c += uSunCol * spikes;
  // 光环（色散环）
  float ring = exp(-abs(dist - 0.36) * 34.0) * 0.10;
  c += vec3(1.0, 0.72, 0.42) * ring * (0.6 + 0.4 * sin(ang * 5.0));
  // 鬼影：沿中心-太阳连线分布
  vec2 ctr = vec2(0.5);
  for (int i = 0; i < 5; i++) {
    float fi = float(i);
    float k = 0.35 + fi * 0.34 + 0.1 * sin(fi * 2.1);
    vec2 gp = ctr + (ctr - sun) * k * 1.6;
    float r = 0.022 + 0.03 * fract(fi * 0.618 + 0.2);
    float dd = length((uv - gp) * vec2(uAspect, 1.0));
    float disc = smoothstep(r, r * 0.55, dd);
    float rim = smoothstep(r, r * 0.86, dd) * smoothstep(r * 0.62, r * 0.86, dd);
    vec3 gc = mix(vec3(0.5, 0.8, 1.0), vec3(1.0, 0.65, 0.35), fract(fi * 0.37 + 0.1));
    c += gc * (disc * 0.045 + rim * 0.06) * (0.5 + 0.5 * fract(fi * 0.71));
  }
  return c * vis * smoothstep(1.25, 0.35, length((sun - 0.5) * vec2(uAspect, 1.0)) - 0.35);
}
void main(){
  vec2 uv = vUv;
  vec2 cc = uv - 0.5;
  float r2 = dot(cc, cc);
  float aspect = uRes.x / uRes.y;
  float depth = texture(uDepth, uv).r;
  bool isSky = depth >= 0.99999;
  vec3 wp = isSky ? vec3(0.0) : worldAt(uv, depth);
  float viewDist = isSky ? 1e4 : length(wp - uCam);
  // —— 速度向量（重投影上一帧）——
  vec2 vel = vec2(0.0);
  if (!isSky && uMB > 0.001) {
    vec4 pc = uPrevVP * vec4(wp, 1.0);
    if (pc.w > 0.0) { vec2 puv = pc.xy / pc.w * 0.5 + 0.5; vel = (uv - puv) * uMB * 3.2; float vl = length(vel); if (vl > 0.016) vel *= 0.016 / vl; }
  }
  vec2 ccv = (uv - 0.5) * vec2(aspect, 1.0); float r2v = dot(ccv, ccv);
  vec2 ca = (uv - 0.5) * r2 * uCA;
  // —— 世界空间反射（战车漆面 / 金属 / 湿地面） ——
  vec3 reflC = vec3(0.0); float reflK = 0.0;
  if (!isSky) {
    vec4 gn = texture(uGN, uv);
    float gloss = gn.a;
    if (gloss > 0.28 && viewDist < 70.0) {
      vec3 Nw = normalize(gn.rgb * 2.0 - 1.0);
      vec3 Vw = normalize(uCam - wp);
      vec3 Rw = reflect(-Vw, Nw);
      float NoVr = max(dot(Nw, Vw), 0.0);
      float rough = clamp(1.0 - gloss, 0.04, 1.0);
      float fres = pow(1.0 - NoVr, 5.0);
      vec3 F = vec3(0.04) + (max(vec3(1.0 - rough), vec3(0.04)) - 0.04) * fres;
      // 天空/环境反射：地平线到天顶渐变 + 太阳亮斑
      float e = clamp(Rw.y * 0.5 + 0.5, 0.0, 1.0);
      vec3 env = mix(vec3(0.16, 0.13, 0.11) + uFogColC * 0.25, uAmbSkyC * 1.45, pow(e, 0.65));
      env = mix(env, uFogColC * 1.05, clamp(1.0 - abs(Rw.y) * 2.4, 0.0, 1.0) * 0.75);
      float sd2 = max(dot(Rw, normalize(uSunDir)), 0.0);
      env += uSunColC * (pow(sd2, mix(72.0, 8.0, rough)) * mix(2.6, 0.35, rough));
      env *= 1.0 - smoothstep(0.3, 0.9, rough) * 0.45;
      reflC = env * F * (0.55 + 1.6 * gloss * gloss); reflK = 1.0;
    }
  }
  // —— 景深模糊半径（远景 & 近景）：默认很浅，只让极近/极远轻微失焦，保持画面整体清晰 ——
  float coc = 0.0;
  if (!isSky) {
    float fk = abs(1.0 / max(viewDist, 0.5) - 1.0 / uFocus);
    float cf = smoothstep(0.035, 0.14, fk);
    coc = cf * uDof * 0.0040 * smoothstep(1.2, 4.5, viewDist);
  }
  // motion blur stronger toward edges (center stays crisp)
  vel *= 0.22 + 0.78 * smoothstep(0.10, 0.50, r2);
  // 叠加运动模糊 + 景深：沿 vel 做 7 抽头，另加 4 抽头圆环景深
  vec3 col;
  if (dot(vel, vel) > 1e-7 || coc > 0.0008) {
    col = vec3(0.0); float ws = 0.0;
    for (int i = 0; i < 7; i++) {
      float t = float(i) / 6.0 - 0.5;
      vec2 p = uv + vel * t;
      vec3 s; s.r = texture(uScene, p - ca).r; s.g = texture(uScene, p).g; s.b = texture(uScene, p + ca).b;
      float w = 1.0 - abs(t) * 0.7; col += s * w; ws += w;
    }
    col /= ws;
    if (coc > 0.0008) {
      vec3 acc = col; float wa = 1.0; vec3 outC = vec3(0.0); float ow = 0.0;
      for (int i = 0; i < 8; i++) {
        float a = float(i) * 0.7854 + 0.39; vec2 off = vec2(cos(a), sin(a)) * coc;
        vec3 s1 = texture(uScene, uv + off).rgb; vec3 s2 = texture(uScene, uv + off * 0.55).rgb;
        acc += (s1 + s2) * 0.5; wa += 1.0;
        // 散景高光：离焦区域里过亮的点扩散成光斑
        float l1 = dot(s1, vec3(0.3, 0.6, 0.1));
        if (l1 > 1.05) { outC += s1 * (l1 - 1.05); ow += 1.0; }
        float l2 = dot(s2, vec3(0.3, 0.6, 0.1));
        if (l2 > 1.05) { outC += s2 * (l2 - 1.05); }
      }
      col = acc / wa + outC * (0.9 / 8.0) * smoothstep(0.0008, 0.004, coc);
    }
  } else {
    col.r = texture(uScene, uv - ca).r; col.g = texture(uScene, uv).g; col.b = texture(uScene, uv + ca).b;
  }
  // —— 世界空间反射（叠加到 HDR 场景） ——
  if (reflK > 0.001) col += reflC * 0.9;
  // —— SSAO（对场景色做遮蔽）+ SSR ——
  if (uAOAmt > 0.001) { float ao = texture(uAO, uv).r; col *= mix(1.0, ao, uAOAmt); }
  if (uSsrAmt > 0.001) { vec3 sr = texture(uSSR, uv).rgb; col += sr * uSsrAmt; }
  // —— 泛光：5 级 mip 金字塔 + 可选宽幅（散景）+ 变形宽银幕条状泛光 ——
  vec3 bl = texture(uB0, uv).rgb * 0.50 + texture(uB1, uv).rgb * 0.30 + texture(uB2, uv).rgb * 0.14 + texture(uB3, uv).rgb * 0.06 + texture(uB4, uv).rgb * 0.03;
  col += bl * uBloom * 0.62;
  if (uStreak > 0.001) col += texture(uStk, uv).rgb * uStreak * 0.42;
  // —— 体积光（屏幕空间径向模糊 + 阴影贴图采样的体积光柱） ——
  col += texture(uRays, uv).rgb * uRaysAmt * uSunVis * 0.85;
  if (uSunVis > 0.01) {
    float gr = godray(uv, uSunUV);
    float gdist = length((uv - uSunUV) * vec2(uAspect, 1.0));
    float gmask = exp(-gdist * 1.6) * smoothstep(1.6, 0.3, gdist);
    // 能量守恒：画面已经越亮的地方，光柱叠加越少（只染暗部，不把整屏抬成牛奶色）
    float head = 1.0 - smoothstep(0.25, 0.95, luma(col));
    col += uSunColC * gr * gmask * uRaysAmt * 0.95 * smoothstep(0.02, 0.3, uSunVis) * head;
  }
  // —— 镜头光晕 ——
  col += flare(uv, uSunUV, uSunVis * uFlare) * (0.5 + 0.5 * uSunVis) * max(uSunVis, 0.0);
  col *= uExposure;
  // 暗角 + 受击红晕 + 速度感边缘拉伸暗角
  float vg = 1.0 - uVignette * smoothstep(0.18, 0.75, r2 * 1.9);
  col *= vg;
  col = mix(col, vec3(0.75, 0.02, 0.0) * (0.35 + luma(col)), uDamage * smoothstep(0.18, 0.6, r2 * 1.6 + 0.12));
  // 过曝/受击时的高光溢出：HDR 提亮
  col = aces(col);
  col = pow(col, vec3(1.0 / 2.2));
  // 调色：对比、饱和、分离色调
  col = (col - 0.5) * uContrast + 0.5;
  float l = dot(col, vec3(0.299, 0.587, 0.114));
  col = mix(vec3(l), col, uSat * (1.0 - uDesat));
  col = col * uGrade + uLift * (1.0 - l);
  col += vec3(-0.016, -0.004, 0.026) * (1.0 - l) * 0.95;
  col += vec3(0.014, 0.006, -0.012) * l * 0.55;
  if (uSpeed > 0.001) { float sp = smoothstep(0.50, 1.05, r2v * 1.6); col = mix(col, vec3(l) * 0.78 + col * 0.55, sp * uSpeed * 0.85); col *= 1.0 - sp * uSpeed * 0.20; }
  // —— 天气覆盖层（屏幕空间） ——
  if (uDust > 0.01) {
    float t = uTime;
    vec2 duv = vec2((uv.x - 0.5) * aspect, uv.y);
    float n1 = fbmz(duv * vec2(1.6, 1.9) + vec2(t * 0.42, t * 0.05));
    float n2 = fbmz(duv * vec2(3.4, 4.2) + vec2(t * 0.9, -t * 0.10) + 7.0);
    float cloud = smoothstep(0.30, 0.90, n1 * 0.62 + n2 * 0.38 + uDust * 0.10);
    float low = smoothstep(0.42, 1.05, uv.y);
    // 沙幕只压住地面 / 下半屏，上方远景保持可辨
    float veil = clamp(uDust * (0.05 + 0.30 * cloud * (0.35 + 0.65 * low) + 0.36 * low * low), 0.0, 0.62);
    col = mix(col, uDustCol * (0.74 + 0.42 * cloud), veil * 0.70);
    // 贴地急掠的沙流条纹（朝相机方向横向拉丝）
    vec2 fq = vec2(duv.x * 3.2 + t * 1.1, duv.y * 34.0 + n1 * 3.0 + t * 2.6);
    float flow = smoothstep(0.56, 0.86, vnz(fq) * 0.6 + vnz(fq * vec2(2.3, 1.7) + 4.0) * 0.4);
    col = mix(col, uDustCol * 1.12, flow * uDust * 0.26 * smoothstep(0.30, 0.95, uv.y));
    vec2 gq = vec2(duv.x * 150.0 + t * 22.0, duv.y * 190.0 + sin(duv.x * 9.0 + t * 2.0) * 0.5);
    float grain = vnz(gq) * vnz(gq * 1.9 + 3.1);
    grain = smoothstep(0.62, 0.92, grain);
    col += uDustCol * grain * uDust * 0.14 * smoothstep(0.25, 0.9, uv.y);
    col *= 1.0 - uDust * 0.34 * smoothstep(0.09, 0.5, r2 * 1.5);
  }
  if (uSnow > 0.01) {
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
      vec2 lp = (f - off) * vec2(1.0, 1.25) - vec2(sway, 0.0);
      float d = length(lp); float ang = atan(lp.y, lp.x);
      float star = pow(0.5 + 0.5 * cos(ang * 6.0 + rnd * 3.0 * float(k)), 3.0);
      float arm = smoothstep(0.16 + 0.04 * float(k) + 0.035 * star, 0.0, d) * (0.35 + 0.65 * star);
      float core = smoothstep(0.045, 0.0, d);
      float fl = clamp(arm + core * 0.6, 0.0, 1.0) * step(0.50, rnd) * (0.62 + 0.38 * sin(t * 2.3 + rnd * 40.0));
      sf += vec3(fl) * (k == 0 ? 0.70 : 0.42);
    }
    col = mix(col, col * 0.92 + uSnowCol * 0.05, clamp(uSnow * 0.12, 0.0, 0.15));
    col += uSnowCol * sf * uSnow * 0.40;
    col = mix(col, vec3(luma(col)), clamp(uSnow * 0.04, 0.0, 0.09));
    col *= 1.0 - uSnow * 0.12 * smoothstep(0.06, 0.5, r2 * 1.5);
  }
  if (uRain > 0.01) {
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
      float ln = smoothstep(0.0, 0.06, f.y) * smoothstep(0.42, 0.20, f.y) * smoothstep(0.055, 0.012, abs(f.x - 0.5 - (rnd - 0.5) * 0.2));
      st += vec3(ln * on * (0.55 + 0.45 * rnd) * (k == 0 ? 1.0 : 0.5));
    }
    float mist = fbmz(vec2(ruv.x * 5.0 + t * 0.4, uv.y * 16.0 - t * 2.2));
    col = mix(col, uRainCol, clamp(uRain * 0.045 + uRain * 0.12 * mist * smoothstep(0.45, 1.0, uv.y), 0.0, 0.24));
    col += uRainCol * st * uRain * 0.50;
    col *= 1.0 - uRain * 0.26 * smoothstep(0.06, 0.5, r2 * 1.4);
  }
  if (uEmber > 0.01) {
    float t = uTime;
    vec2 q = vec2((uv.x - 0.5) * aspect * 10.0, uv.y * 7.0 + t * 1.1);
    q.x += sin(q.y * 2.3 + t) * 0.5;
    vec2 id = floor(q), f = fract(q) - 0.5;
    float rnd = h21(id); vec2 off = (vec2(h21(id + 2.3), h21(id + 6.1)) - 0.5) * 0.8;
    float d = length(f - off); float fl = smoothstep(0.09, 0.0, d) * step(0.72, rnd) * (0.5 + 0.5 * sin(t * 6.0 + rnd * 50.0));
    col += vec3(1.0, 0.55, 0.18) * fl * uEmber * 0.9;
    col = mix(col, vec3(0.85, 0.42, 0.22), uEmber * 0.06);
  }
  // —— 近景雨滴落地水花（屏幕空间扩散水环 + 溅点） ——
  if (uSplN > 0.5) {
    for (int i = 0; i < 24; i++) {
      if (float(i) >= uSplN) break;
      vec4 sp = uSpl[i];
      float age = sp.z;
      vec2 q = (uv - sp.xy) * vec2(uAspect, 1.0);
      float d = length(q);
      float rad = 0.004 + age * 0.040;
      float ring = smoothstep(rad, rad * 0.70, d) * smoothstep(rad * 0.42, rad * 0.76, d);
      float dotc = smoothstep(0.012 * (1.0 - age), 0.0, d) * (1.0 - smoothstep(0.0, 0.30, age));
      float al = (ring * 0.6 + dotc * 0.85) * (1.0 - age) * (1.0 - age) * sp.w;
      col += vec3(0.80, 0.88, 1.0) * al * (0.5 + 0.5 * uRain) * 0.85;
    }
  }
  // —— 锐化：反锐化遮罩（1px 十字邻域，邻域先走同样的曝光+色调映射再比较），只增强真实细节 ——
  if (uSharp > 0.001) {
    vec2 px = 1.0 / uRes;
    vec3 c0 = col;
    vec3 n1 = pow(aces(texture(uScene, uv + vec2(px.x, 0.0)).rgb * uExposure), vec3(1.0 / 2.2));
    vec3 n2 = pow(aces(texture(uScene, uv - vec2(px.x, 0.0)).rgb * uExposure), vec3(1.0 / 2.2));
    vec3 n3 = pow(aces(texture(uScene, uv + vec2(0.0, px.y)).rgb * uExposure), vec3(1.0 / 2.2));
    vec3 n4 = pow(aces(texture(uScene, uv - vec2(0.0, px.y)).rgb * uExposure), vec3(1.0 / 2.2));
    n1 = (n1 - 0.5) * uContrast + 0.5; n2 = (n2 - 0.5) * uContrast + 0.5; n3 = (n3 - 0.5) * uContrast + 0.5; n4 = (n4 - 0.5) * uContrast + 0.5;
    vec3 blur = (n1 + n2 + n3 + n4) * 0.25;
    float l0 = luma(col), lBlur = luma(blur);
    float edge = clamp(1.0 - abs(l0 - lBlur) * 1.6, 0.0, 1.0);
    vec3 hp = (col - blur) * (0.45 + 0.55 * edge);
    float hl = luma(hp);
    hp *= 1.0 / (1.0 + abs(hl) * 2.2);         // 软限幅，防止白边
    col = clamp(c0 + hp * uSharp, 0.0, 1.0);
  }
  if (uLightning > 0.001) {
    col = mix(col, col * 1.12 + vec3(0.10, 0.13, 0.22), clamp(uLightning * 0.36, 0.0, 0.36));
  }
  // 胶片颗粒（更细更克制）
  float g = h21(uv * uRes + fract(uTime) * 91.7) - 0.5;
  col += g * uGrain;
  col = mix(col, vec3(1.0, 0.97, 0.9), uFlash);
  col *= 1.0 - uFade;
  if (uScan > 0.5) col *= 0.86 + 0.14 * sin(uv.y * uRes.y * 3.14159);
  if (uLetter > 0.0) { if (uv.y < uLetter || uv.y > 1.0 - uLetter) col = vec3(0.0); }
  o = vec4(col, 1.0);
}`;
})();
