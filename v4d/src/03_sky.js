/* =====================================================================
 *  03 天空 / 时间 / 天气：昼夜关键帧插值 + 沙暴、暴雨、雷暴、暴雪、蓝天白云、薄雾、落霞
 * ===================================================================== */
const KF = {
  dawn: { t: 5.4, zen: ['#16285c', 1.2], hor: ['#f08a5c', 1.25], set: ['#ff5a28', 1.3], gnd: ['#2a1a24', 1], sun: ['#ff9850', 1], sunInt: 2.1, aSky: ['#4a4e96', 1], aGnd: ['#4a2a22', 1], ambInt: .62, fog: ['#d87850', 1.05], fogD: .0052, exp: 1.05, bloom: .62, rays: .85, stars: .32, cloud: .55, sat: 1.1, grade: ['#fff4ee', 1], lift: ['#1a0e14', 1], waterDeep: ['#101a3a', 1], waterShallow: ['#3a6a8a', 1], bloomThresh: 1.0 },
  day: { t: 9.0, zen: ['#0c3ea8', 1.3], hor: ['#9cc4f0', 1.12], set: ['#ffe4c0', 1], gnd: ['#6a5a48', 1], sun: ['#fff0d6', 1], sunInt: 3.7, aSky: ['#5c84d2', 1], aGnd: ['#8a6446', 1], ambInt: .60, fog: ['#a6c2e8', 1.0], fogD: .0019, exp: .92, bloom: .42, rays: .32, stars: 0, cloud: .58, sat: 1.07, grade: ['#ffffff', 1], lift: ['#0a0e18', 1], waterDeep: ['#0a1e48', 1], waterShallow: ['#2e8a9a', 1], bloomThresh: 1.1 },
  noon: { t: 12.6, zen: ['#0a3ea8', 1.32], hor: ['#accdf4', 1.1], set: ['#ffffff', 1], gnd: ['#7a684e', 1], sun: ['#fff6e6', 1], sunInt: 4.1, aSky: ['#668cd4', 1], aGnd: ['#94704c', 1], ambInt: .58, fog: ['#a8c4e8', 1.0], fogD: .0017, exp: .90, bloom: .36, rays: .22, stars: 0, cloud: .56, sat: 1.07, grade: ['#ffffff', 1], lift: ['#0a0e18', 1], waterDeep: ['#082458', 1], waterShallow: ['#30a0a8', 1], bloomThresh: 1.15 },
  aft: { t: 15.6, zen: ['#1a469e', 1.22], hor: ['#eeb27e', 1.12], set: ['#ff8a38', 1.12], gnd: ['#5e4632', 1], sun: ['#ffcf92', 1], sunInt: 3.7, aSky: ['#5e80c8', 1], aGnd: ['#8a6044', 1], ambInt: .56, fog: ['#d8b292', 0.95], fogD: .0012, exp: .93, bloom: .58, rays: .72, stars: 0, cloud: .62, sat: 1.06, grade: ['#fff8f0', 1], lift: ['#120c10', 1], waterDeep: ['#10204e', 1], waterShallow: ['#3a8090', 1], bloomThresh: 1.05 },
  sunset: { t: 17.9, zen: ['#24206a', 1.2], hor: ['#f2955e', 1.14], set: ['#ff5a28', 1.16], gnd: ['#3a2830', 1], sun: ['#ff8a4c', 1], sunInt: 3.0, aSky: ['#5e64b4', 1], aGnd: ['#74463a', 1], ambInt: .58, fog: ['#c49a88', 0.95], fogD: .00125, exp: .93, bloom: .66, rays: .88, stars: .18, cloud: .68, sat: 1.06, grade: ['#fff8f4', 1], lift: ['#121626', 1], waterDeep: ['#1e1a48', 1], waterShallow: ['#c06a4a', 1], bloomThresh: 1.0 },
  dusk: { t: 19.0, zen: ['#0e143c', 1.15], hor: ['#7a566e', 1.12], set: ['#c0563a', 1.1], gnd: ['#1a1622', 1], sun: ['#c07a5c', 1], sunInt: .9, aSky: ['#46509a', 1], aGnd: ['#3a303e', 1], ambInt: .66, fog: ['#5c567a', 1], fogD: .0028, exp: 1.1, bloom: .7, rays: .3, stars: .65, cloud: .5, sat: 1.02, grade: ['#f8f4ff', 1], lift: ['#101220', 1], waterDeep: ['#0c1230', 1], waterShallow: ['#4a4678', 1], bloomThresh: 1.0 },
  night: { t: 23.5, zen: ['#03060f', 1.15], hor: ['#0c1c3e', 1.2], set: ['#1e283c', 1], gnd: ['#04060e', 1], sun: ['#9cb4ec', 1], sunInt: .62, aSky: ['#2c3e72', 1], aGnd: ['#1a1c2c', 1], ambInt: .46, fog: ['#0e162c', 1.05], fogD: .0040, exp: 1.36, bloom: .85, rays: .22, stars: 1, cloud: .45, sat: .96, grade: ['#eef2ff', 1], lift: ['#080a18', 1], waterDeep: ['#050a1c', 1], waterShallow: ['#16304a', 1], bloomThresh: 1.0 },
};
const KF_ORDER = ['dawn', 'day', 'noon', 'aft', 'sunset', 'dusk', 'night', 'dawn'];

const Sk = {
  hour: 17.2, hourTarget: 17.2, hourSpeed: 0, // 静态场景：显式设置；自由驾驶：按小时缓慢流逝
  dir: [0.4, 0.5, 0.3], moon: false, t: 0, windAng: 0.6, windStr: 0.3,
  /* 场景覆盖（洞穴/据点等） */
  override: null,
  /* 当前求值结果 */
  cur: {},
  set(h) { this.hour = h; this.hourTarget = h; },
  blend(k, h) {
    const idx = ['dawn', 'day', 'noon', 'aft', 'sunset', 'dusk', 'night', 'dawn'];
    const ts = idx.map(n => KF[n].t); ts[ts.length - 1] += 24;
    h = ((h % 24) + 24) % 24; if (h < ts[0]) h += 24;
    let i = 0; for (let j = 0; j < ts.length - 1; j++) if (h >= ts[j] && h < ts[j + 1]) { i = j; break; }
    const a = KF[idx[i]], b = KF[idx[i + 1]], ta = ts[i], tb = ts[i + 1];
    const w = sstep(ta, tb, h);
    const mixc = (ca, cb) => mix3(C(ca[0], ca[1]), C(cb[0], cb[1]), w), n = (na, nb) => lerp(na, nb, w);
    k.zen = mixc(a.zen, b.zen); k.hor = mixc(a.hor, b.hor); k.set = mixc(a.set, b.set); k.gnd = mixc(a.gnd, b.gnd);
    k.sun = mixc(a.sun, b.sun); k.sunInt = n(a.sunInt, b.sunInt); k.aSky = mixc(a.aSky, b.aSky); k.aGnd = mixc(a.aGnd, b.aGnd); k.ambInt = n(a.ambInt, b.ambInt);
    k.fog = mixc(a.fog, b.fog); k.fogD = n(a.fogD, b.fogD); k.exp = n(a.exp, b.exp); k.bloom = n(a.bloom, b.bloom); k.rays = n(a.rays, b.rays);
    k.stars = n(a.stars, b.stars); k.cloud = n(a.cloud, b.cloud); k.sat = n(a.sat, b.sat); k.grade = mixc(a.grade, b.grade); k.lift = mixc(a.lift, b.lift);
    k.waterDeep = mixc(a.waterDeep, b.waterDeep); k.waterShallow = mixc(a.waterShallow, b.waterShallow); k.bloomThresh = n(a.bloomThresh, b.bloomThresh);
  },
  /* 太阳 / 月亮方向（单位球面上的方位角与高度角） */
  computeDir(h) {
    let az, el;
    if (h >= 6 && h <= 18) {
      const d = (h - 6) / 12; this.moon = false;
      // 东(+x) → 南(+z) → 西(-x)，正午高悬约 60°
      az = lerp(0.06, Math.PI - 0.06, d);
      el = Math.pow(Math.sin(d * Math.PI), 0.75) * 58 * DEG + 1.5 * DEG;
    } else {
      const nh = h < 6 ? h + 24 : h; const d = (nh - 18) / 12; this.moon = true;
      az = lerp(0.3, Math.PI - 0.3, d); el = Math.pow(Math.sin(d * Math.PI), 0.8) * 50 * DEG + 3 * DEG;
    }
    this.az = az; this.el = el;
    this.dir = [Math.cos(el) * Math.sin(az) * 0.9 + 0.05, Math.sin(el), Math.cos(el) * Math.cos(az) * 0.95];
    V3.norm(this.dir);
  },
  update(dt) {
    this.t += dt;
    if (this.hourSpeed) { let h = this.hour + this.hourSpeed * dt; this.hour = h % 24; }
    const h = ((this.hour % 24) + 24) % 24;
    const k = {}; this.blend(k, h);
    // 太阳方向与低角衰减
    this.computeDir(h); const sd = this.dir;
    let sunInt = k.sunInt;
    if (!this.moon) {
      const el = sd[1];
      sunInt *= sstep(-0.06, 0.22, el) * 0.85 + 0.15;
    }
    // 天气修正
    const W = Wx.cur;
    const fogMul = 1 + W.fog * 52;
    const fogMix = W.fogTint || 0;
    k.fog = mix3(k.fog, W.fogCol, fogMix * 0.92);
    k.fogD = k.fogD * fogMul + W.fog * 0.026;
    k.sunInt = sunInt * (1 - W.dim * 0.72);
    k.ambInt = k.ambInt * (1 - W.dim * 0.22) * (1 + W.over * 0.32);
    k.exp = k.exp * (1 + W.over * 0.30 + W.storm * 0.12);
    k.cloud = clamp(k.cloud * (1 - W.over * 0.9) + W.cloud, 0, 1.2);
    k.hor = mix3(k.hor, k.fog, W.dim * 0.45);
    k.zen = mix3(k.zen, mul3(k.zen, 0.55), W.dim * 0.5);
    k.rays = k.rays * (1 - W.dim * 0.8) * (1 - W.over * 0.85);
    k.sat = k.sat * (1 - W.dim * 0.25);
    // 阴天 / 雷暴：整片天压成灰白或铅灰
    if (W.over > 0.01) {
      const ovc = clamp(W.over, 0, 1), lum = (W.fogCol[0] + W.fogCol[1] + W.fogCol[2]) / 3;
      const grey = mix3(W.fogCol, [lum, lum, lum * 1.04], 0.45);
      k.zen = mix3(k.zen, mul3(grey, 0.42), ovc * 0.95);
      k.hor = mix3(k.hor, mix3(grey, [1, 1, 1], 0.03), ovc * 0.94);
      k.set = mix3(k.set, mul3(grey, 0.9), ovc * 0.9);
      k.gnd = mix3(k.gnd, mul3(grey, 0.35), ovc * 0.8);
      k.aSky = mix3(k.aSky, mix3(grey, [0.75, 0.8, 0.92], 0.35), ovc * 0.85);
      k.aGnd = mix3(k.aGnd, mul3(grey, 0.5), ovc * 0.85);
      k.fog = mix3(k.fog, k.fog, 1);
      k.sunInt *= 1 - W.storm * 0.25;
    }
    // 场景覆盖
    const ov = this.override;
    if (ov) for (const key in ov) { if (key !== 'dir' && key !== 'hour') k[key] = ov[key]; if (key === 'dir') this.dir = ov.dir; }
    // 闪电
    if (W.lightning > 0) { k.flash = W.lightning * 0.20; k.ambInt += W.lightning * 0.34; k.sunInt *= 1 + W.lightning * 0.25; }
    else k.flash = 0;
    this.cur = k;
    const G = GLR;
    G.sunDir = this.dir; G.sunCol = k.sun; G.sunInt = k.sunInt; G.ambSky = k.aSky; G.ambGnd = k.aGnd; G.ambInt = k.ambInt;
    G.fogCol = k.fog; G.fogDens = k.fogD; G.fogHeight = ov && ov.fogHeight !== undefined ? ov.fogHeight : 2.5; G.fogHeightFalloff = ov && ov.fogFall !== undefined ? ov.fogFall : (W.fogLow || 0) * 0.15;
    G.exposure = k.exp * 0.93; G.bloom = k.bloom * 0.82; G.rays = k.rays; G.saturation = k.sat; G.grade = k.grade; G.lift = k.lift;
    G.skyZenith = k.zen; G.skyHorizon = k.hor; G.skySunset = k.set; G.skyGround = k.gnd; G.starsAmt = k.stars * (1 - W.over * 0.95); G.cloudAmt = k.cloud; G.nightAmt = k.stars;
    G.waterDeep = k.waterDeep; G.waterShallow = k.waterShallow; G.sunSize = ov && ov.sunSize !== undefined ? ov.sunSize : (this.moon ? 0.03 : 0.042);
    G.sunGlow = this.moon ? 0.35 : 1; G.vignette = ov && ov.vignette !== undefined ? ov.vignette : 0.36;
    G.bloomThresh = k.bloomThresh; G.cloudShadow = this.moon ? 0 : (0.5 * (1 - W.dim) * sstep(0.03, 0.25, sd[1]));
    G.skyOvercast = W.over; G.skyStorm = W.storm;
    G.wet = W.wet * (1 - W.snowc * 0.2); G.groundWet = W.wet * (1 - W.snowc) * 0.62; G.snowCover = Math.min(0.62, W.snowc * 0.66);
    // 天气后处理 / 粒子参数
    G.wxRain = W.rain; G.wxDust = W.dust; G.wxSnow = W.snow; G.wxEmber = W.ember; G.wxLightning = W.lightning;
    G.wxDustCol = W.dustCol; G.wxRainCol = mix3([0.72, 0.80, 0.94], k.hor, 0.35); G.wxSnowCol = mix3([0.9, 0.94, 1.0], k.hor, 0.2);
    G.damage = Math.max(0, (G.damage || 0) * Math.max(0, 1 - dt * 3.5) - dt * 0.02);
    Wx.update({ dt }); Wx.tick(dt, this);
    // 风：方向缓慢摆动；云随风飘
    this.windAng += dt * (0.25 + W.wind * 0.6) * (W.wind > 0.5 ? 1.4 : 1);
    this.windStr = W.wind;
    const cs = 0.0035 * dt * (1 + W.wind * 5.5);
    GLR.cloudOffX += Math.sin(this.windAng) * cs; GLR.cloudOffY += Math.cos(this.windAng) * cs;
  },
};

/* ---------- 天气 ---------- */
const Wx = {
  kind: 'clear', str: 0, target: 0, auto: 0, timer: 6, lightning: 0, lightningCd: 2, thunderPending: 0,
  bolt: null, strikeT: 0, strikes: 0,
  cur: { fog: 0, fogCol: C('#b08a68'), dim: 0, cloud: 0, wind: 0.2, rain: 0, dust: 0, snow: 0, ember: 0, over: 0, storm: 0, wet: 0, snowc: 0, fogLow: 0, fogTint: 0, lightning: 0, dustCol: [0.78, 0.54, 0.26] },
  presets: {
    clear: { fog: 0, dim: 0, cloud: 0.22, wind: 0.15, rain: 0, dust: 0, snow: 0, over: 0, storm: 0, wet: 0, snowc: 0, fogTint: 0, fogCol: '#c8b090' },
    cloudy: { fog: 0.004, dim: 0.26, cloud: 0.46, wind: 0.3, rain: 0, dust: 0, snow: 0, over: 0, storm: 0, wet: 0, snowc: 0, fogTint: 0.5, fogCol: '#a8a8b0' },
    mist: { fog: 0.016, dim: 0.22, cloud: 0.16, wind: 0.05, rain: 0, dust: 0, snow: 0, over: 0.14, storm: 0, wet: 0.15, snowc: 0, fogTint: 0.62, fogCol: '#d6d4d0', fogLow: 1 },
    sand: { fog: 0.030, dim: 0.38, cloud: 0.1, wind: 1.0, rain: 0, dust: 1, snow: 0, over: 0.1, storm: 0, wet: 0, snowc: 0, fogTint: 0.86, fogCol: '#c08a4e', dustCol: [0.80, 0.56, 0.28] },
    storm: { fog: 0.034, dim: 0.80, cloud: 0.5, wind: 1.0, rain: 1, dust: 0.12, snow: 0, over: 0.98, storm: 1, wet: 1, snowc: 0, fogTint: 0.9, fogCol: '#52607a', dustCol: [0.5, 0.5, 0.52] },
    rain: { fog: 0.019, dim: 0.52, cloud: 0.4, wind: 0.5, rain: 0.7, dust: 0, snow: 0, over: 0.9, storm: 0.12, wet: 1, snowc: 0, fogTint: 0.86, fogCol: '#607086', dustCol: [0.55, 0.56, 0.6] },
    snow: { fog: 0.020, dim: 0.36, cloud: 0.4, wind: 0.35, rain: 0, dust: 0, snow: 0.72, over: 0.62, storm: 0, wet: 0, snowc: 0.55, fogTint: 0.80, fogCol: '#c8d2e0', dustCol: [0.85, 0.88, 0.94] },
    snowstorm: { fog: 0.036, dim: 0.5, cloud: 0.45, wind: 1.0, rain: 0, dust: 0, snow: 1, over: 0.85, storm: 0.08, wet: 0, snowc: 1, fogTint: 0.9, fogCol: '#a0b2ca', dustCol: [0.85, 0.88, 0.94] },
    embers: { fog: 0.012, dim: 0.15, cloud: 0.25, wind: 0.35, rain: 0, dust: 0, snow: 0, ember: 1, over: 0.1, storm: 0, wet: 0, snowc: 0, fogTint: 0.8, fogCol: '#a05838', dustCol: [0.6, 0.42, 0.3] },
  },
  names: { clear: '晴 · 蓝天白云', cloudy: '多云', mist: '薄雾', sand: '沙暴', storm: '雷暴', rain: '暴雨', snow: '降雪', snowstorm: '暴雪', embers: '余烬' },
  short: { clear: '晴', cloudy: '多云', mist: '薄雾', sand: '沙暴', storm: '雷暴', rain: '暴雨', snow: '降雪', snowstorm: '暴雪', embers: '余烬' },
  /* 设置天气：force=true 时立即切换（手动/演出），否则平滑过渡 */
  set(kind, strength, force) {
    if (!this.presets[kind]) kind = 'clear';
    if (force === undefined && this._lock !== undefined) force = this._lock;
    this.kind = kind; this.str = force ? (strength === undefined ? 1 : strength) : this.str; this.target = strength === undefined ? 1 : strength;
    this.auto = 0; if (kind === 'storm') this.lightningCd = force ? 0.5 : 1.4;
    if (force) { const p = this.presets[kind], c = this.cur, s = this.target; this.str = s; for (const k of ['fog', 'dim', 'cloud', 'wind', 'rain', 'dust', 'snow', 'over', 'storm', 'wet', 'snowc', 'ember', 'fogLow', 'fogTint']) c[k] = (p[k] === undefined ? (k === 'wind' ? 0.15 : 0) : p[k]) * (k === 'wind' && p.wind === undefined ? 1 : s); const tc = C(p.fogCol || '#c8b090'); c.fogCol = tc; const dc = p.dustCol || [0.78, 0.54, 0.26]; c.dustCol = dc.slice(); }
  },
  /* 自动轮换（自由驾驶时） */
  autoCycle(s) { this.auto = s; this.timer = rr(18, 40); },
  update(world) {
    const dt = world.dt;
    if (this.auto && !this._lock) {
      this.timer -= dt;
      if (this.timer <= 0) {
        // 偏好：白天多蓝天白云/沙暴/雷暴，夜里偶尔暴雪
        const opts = ['clear', 'clear', 'clear', 'cloudy', 'cloudy', 'mist', 'sand', 'sand', 'storm', 'rain', 'rain', 'snow'];
        let k = rpick(opts); if (this.kind === 'storm' || this.kind === 'rain' || this.kind === 'snowstorm') k = rpick(['clear', 'cloudy', 'cloudy', 'mist', 'snow']);
        const au = this.auto; this.set(k, rr(0.65, 1)); this.auto = au; this.timer = rr(26, 52);
        if (typeof Game !== 'undefined' && Game.onWeatherChange) Game.onWeatherChange(k);
      }
    }
    const p = this.presets[this.kind], c = this.cur, s = (this.str = damp(this.str, this.target, 0.6, dt));
    const d = (k, rate, def) => { c[k] = damp(c[k] || 0, (p[k] === undefined ? (def || 0) : p[k]) * s, rate, dt); };
    d('fogTint', 1.1); d('fog', 0.9); d('dim', 0.9); d('cloud', 0.8); d('rain', 1.6); d('dust', 1.6); d('snow', 1.6); d('over', 1.3); d('storm', 1.2); d('wet', 1.1); d('snowc', 0.45); d('ember', 1.4); d('fogLow', 0.8);
    c.wind = damp(c.wind, (p.wind === undefined ? 0.15 : p.wind) * s, 0.8, dt);
    c.fogCol = mix3(c.fogCol, C(p.fogCol || '#c8b090'), 1 - Math.exp(-0.9 * dt));
    const dc = p.dustCol || [0.78, 0.54, 0.26]; c.dustCol = mix3(c.dustCol || dc, dc, 1 - Math.exp(-1.0 * dt));
  },
  /* 闪电落点：在相机前方天空随机劈下一道 */
  strike() {
    this.lightningCd = rr(2.0, 6.5) * (1.45 - this.str * 0.6);
    this.thunderPending = rr(0.25, 1.2); this.strikes++;
    try {
      const cam = GLR.cam, eye = cam.eye || [0, 6, 0], tgt = cam.target || [0, 0, 10];
      let ax = tgt[0] - eye[0], az = tgt[2] - eye[2]; const al = Math.hypot(ax, az) || 1; ax /= al; az /= al;
      const ang = Math.atan2(ax, az) + rr(-0.95, 0.95), R = rr(110, 185);
      const bx = eye[0] + Math.sin(ang) * R, bz = eye[2] + Math.cos(ang) * R;
      const topY = eye[1] + rr(95, 140);
      const botY = (typeof World !== 'undefined' && World.heightAt) ? World.heightAt(bx, bz) : 0;
      const N = 13, pts = []; let x = bx + rr(-18, 18), z = bz + rr(-18, 18);
      for (let i = 0; i <= N; i++) { const y = lerp(topY, botY, i / N); pts.push([x, y, z]); x += rr(-8, 8); z += rr(-8, 8); if (i === N - 1) { } }
      pts[N] = [x, botY, z];
      const branches = [];
      for (let b = 0; b < 4; b++) { const i0 = 2 + Math.floor(rnd() * (N - 5)); const bp = [pts[i0].slice()]; let bx2 = pts[i0][0], by2 = pts[i0][1], bz2 = pts[i0][2]; const dir = rnd() < 0.5 ? -1 : 1; const bl = 5 + Math.floor(rnd() * 4); for (let k = 0; k < bl; k++) { bx2 += rr(-10, 10) + dir * 5; bz2 += rr(-10, 10); by2 -= rr(5, 11); bp.push([bx2, by2, bz2]); } branches.push(bp); }
      this.bolt = { pts, branches, age: 0 };
    } catch (e) { this.bolt = null; }
  },
  tick(dt, sk) {
    this.strikeT += dt;
    // 闪电：雷暴时随机
    if (this.bolt) {
      const b = this.bolt; b.age += dt; const a = b.age;
      let I = 0; if (a < 0.07) I = 1; else if (a < 0.13) I = 0.22; else if (a < 0.24) I = 0.88; else I = Math.max(0, 0.88 * Math.exp(-(a - 0.24) * 8));
      if (a > 0.75) this.bolt = null; this.lightning = I;
    } else this.lightning = 0;
    this.cur.lightning = this.lightning;
    if (this.thunderPending > 0) { this.thunderPending -= dt; if (this.thunderPending <= 0) { Snd.sfx('thunder'); } }
    if (this.kind === 'storm' || this.cur.storm > 0.55) {
      this.lightningCd -= dt;
      if (this.lightningCd <= 0 && this.str > 0.35 && !this.bolt) this.strike();
    }
  },
};
