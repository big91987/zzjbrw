'use strict';
/* =====================================================================
 *  红狼历险记 3D —— 01 数学 / 工具
 * ===================================================================== */
const TAU = Math.PI * 2, DEG = Math.PI / 180;
const clamp = (v, a, b) => v < a ? a : v > b ? b : v;
const lerp = (a, b, t) => a + (b - a) * t;
const sstep = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
const angDiff = (a, b) => { let d = (b - a) % TAU; if (d > Math.PI) d -= TAU; if (d < -Math.PI) d += TAU; return d; };
const damp = (a, b, k, dt) => a + (b - a) * (1 - Math.exp(-k * dt));

/* 可复现随机数 */
function mulberry(a) {
  return function () {
    a |= 0; a = a + 0x6D2B79F5 | 0;
    let t = Math.imul(a ^ a >>> 15, 1 | a);
    t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
    return ((t ^ t >>> 14) >>> 0) / 4294967296;
  };
}
let rnd = Math.random;
const reseed = s => { rnd = mulberry(s); };
const rr = (a, b) => a + rnd() * (b - a);
const rpick = a => a[Math.floor(rnd() * a.length)];
function hash2(x, y) {
  let h = Math.imul(x | 0, 374761393) + Math.imul(y | 0, 668265263) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return (h ^ (h >>> 16)) >>> 0;
}
const hashF = (x, y, s) => hash2(x + (s | 0) * 131, y - (s | 0) * 57) / 4294967296;
function vnoise(x, y, s) {
  const xi = Math.floor(x), yi = Math.floor(y), fx = x - xi, fy = y - yi;
  const sx = fx * fx * (3 - 2 * fx), sy = fy * fy * (3 - 2 * fy);
  const a = hashF(xi, yi, s), b = hashF(xi + 1, yi, s), c = hashF(xi, yi + 1, s), d = hashF(xi + 1, yi + 1, s);
  return a + (b - a) * sx + (c - a) * sy + (a - b - c + d) * sx * sy;
}
/* 2D simplex 噪声（-1..1） */
const PERM = (() => { const r = mulberry(1337), p = []; for (let i = 0; i < 256; i++) p.push(i); for (let i = 255; i > 0; i--) { const k = Math.floor(r() * (i + 1)); const t = p[i]; p[i] = p[k]; p[k] = t; } const q = new Uint8Array(512); for (let i = 0; i < 512; i++) q[i] = p[i & 255]; return q; })();
const GRADX = new Float32Array(16), GRADY = new Float32Array(16);
for (let i = 0; i < 16; i++) { const a = i * TAU / 16; GRADX[i] = Math.cos(a); GRADY[i] = Math.sin(a); }
function simplex(xin, yin) {
  const F2 = 0.366025403784, G2 = 0.211324865405;
  const s = (xin + yin) * F2, i = Math.floor(xin + s), j = Math.floor(yin + s), t = (i + j) * G2;
  const x0 = xin - (i - t), y0 = yin - (j - t);
  const i1 = x0 > y0 ? 1 : 0, j1 = x0 > y0 ? 0 : 1;
  const x1 = x0 - i1 + G2, y1 = y0 - j1 + G2, x2 = x0 - 1 + 2 * G2, y2 = y0 - 1 + 2 * G2;
  const ii = i & 255, jj = j & 255;
  let n0 = 0.5 - x0 * x0 - y0 * y0, n1 = 0.5 - x1 * x1 - y1 * y1, n2 = 0.5 - x2 * x2 - y2 * y2;
  let m0 = 0, m1 = 0, m2 = 0;
  if (n0 > 0) { const g = PERM[(ii + PERM[jj]) & 255] & 15; n0 *= n0; m0 = n0 * n0 * (GRADX[g] * x0 + GRADY[g] * y0); }
  if (n1 > 0) { const g = PERM[(ii + i1 + PERM[(jj + j1) & 255]) & 255] & 15; n1 *= n1; m1 = n1 * n1 * (GRADX[g] * x1 + GRADY[g] * y1); }
  if (n2 > 0) { const g = PERM[(ii + 1 + PERM[(jj + 1) & 255]) & 255] & 15; n2 *= n2; m2 = n2 * n2 * (GRADX[g] * x2 + GRADY[g] * y2); }
  return clamp(70 * (m0 + m1 + m2), -1, 1);
}
function fbm2(x, y, oct, lac, gain) {
  let a = 1, f = 1, sum = 0, n = 0;
  for (let i = 0; i < oct; i++) { sum += a * simplex(x * f + i * 19.7, y * f - i * 7.3); n += a; a *= gain; f *= lac; }
  return sum / n;
}

/* ---------- vec3 ---------- */
const V3 = {
  a: (x, y, z) => [x || 0, y || 0, z || 0],
  set: (o, x, y, z) => { o[0] = x; o[1] = y; o[2] = z; return o; },
  copy: (a) => [a[0], a[1], a[2]],
  add: (a, b, o) => { o = o || []; o[0] = a[0] + b[0]; o[1] = a[1] + b[1]; o[2] = a[2] + b[2]; return o; },
  sub: (a, b, o) => { o = o || []; o[0] = a[0] - b[0]; o[1] = a[1] - b[1]; o[2] = a[2] - b[2]; return o; },
  scale: (a, s, o) => { o = o || []; o[0] = a[0] * s; o[1] = a[1] * s; o[2] = a[2] * s; return o; },
  madd: (a, b, s, o) => { o = o || []; o[0] = a[0] + b[0] * s; o[1] = a[1] + b[1] * s; o[2] = a[2] + b[2] * s; return o; },
  dot: (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2],
  cross: (a, b, o) => { o = o || []; const x = a[1] * b[2] - a[2] * b[1], y = a[2] * b[0] - a[0] * b[2], z = a[0] * b[1] - a[1] * b[0]; o[0] = x; o[1] = y; o[2] = z; return o; },
  len: a => Math.hypot(a[0], a[1], a[2]),
  dist: (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]),
  dist2: (a, b) => { const x = a[0] - b[0], y = a[1] - b[1], z = a[2] - b[2]; return x * x + y * y + z * z; },
  norm: (a, o) => { o = o || a; const l = Math.hypot(a[0], a[1], a[2]) || 1; o[0] = a[0] / l; o[1] = a[1] / l; o[2] = a[2] / l; return o; },
  lerp: (a, b, t, o) => { o = o || []; o[0] = a[0] + (b[0] - a[0]) * t; o[1] = a[1] + (b[1] - a[1]) * t; o[2] = a[2] + (b[2] - a[2]) * t; return o; },
  rotY: (a, ang, o) => { o = o || []; const c = Math.cos(ang), s = Math.sin(ang); o[0] = a[0] * c + a[2] * s; o[1] = a[1]; o[2] = -a[0] * s + a[2] * c; return o; },
};

/* ---------- mat4（列主序 Float32Array） ---------- */
const M4 = {
  new: () => { const m = new Float32Array(16); m[0] = m[5] = m[10] = m[15] = 1; return m; },
  ident(o) { o = o || new Float32Array(16); o.fill(0); o[0] = o[5] = o[10] = o[15] = 1; return o; },
  persp(o, fovy, asp, near, far) {
    o = o || new Float32Array(16); const f = 1 / Math.tan(fovy / 2); o.fill(0);
    o[0] = f / asp; o[5] = f; o[10] = (far + near) / (near - far); o[11] = -1; o[14] = 2 * far * near / (near - far); return o;
  },
  look(o, e, c, up) {
    o = o || new Float32Array(16);
    let zx = e[0] - c[0], zy = e[1] - c[1], zz = e[2] - c[2]; let l = Math.hypot(zx, zy, zz) || 1; zx /= l; zy /= l; zz /= l;
    let xx = up[1] * zz - up[2] * zy, xy = up[2] * zx - up[0] * zz, xz = up[0] * zy - up[1] * zx; l = Math.hypot(xx, xy, xz) || 1; xx /= l; xy /= l; xz /= l;
    const yx = zy * xz - zz * xy, yy = zz * xx - zx * xz, yz = zx * xy - zy * xx;
    o[0] = xx; o[1] = yx; o[2] = zx; o[3] = 0; o[4] = xy; o[5] = yy; o[6] = zy; o[7] = 0; o[8] = xz; o[9] = yz; o[10] = zz; o[11] = 0;
    o[12] = -(xx * e[0] + xy * e[1] + xz * e[2]); o[13] = -(yx * e[0] + yy * e[1] + yz * e[2]); o[14] = -(zx * e[0] + zy * e[1] + zz * e[2]); o[15] = 1; return o;
  },
  mul(o, a, b) {
    o = o || new Float32Array(16); const r = new Float32Array(16);
    for (let c = 0; c < 4; c++) for (let rr = 0; rr < 4; rr++) { let s = 0; for (let k = 0; k < 4; k++) s += a[k * 4 + rr] * b[c * 4 + k]; r[c * 4 + rr] = s; }
    o.set(r); return o;
  },
  invert(o, a) {
    o = o || new Float32Array(16);
    const a00 = a[0], a01 = a[1], a02 = a[2], a03 = a[3], a10 = a[4], a11 = a[5], a12 = a[6], a13 = a[7],
      a20 = a[8], a21 = a[9], a22 = a[10], a23 = a[11], a30 = a[12], a31 = a[13], a32 = a[14], a33 = a[15];
    const b00 = a00 * a11 - a01 * a10, b01 = a00 * a12 - a02 * a10, b02 = a00 * a13 - a03 * a10, b03 = a01 * a12 - a02 * a11,
      b04 = a01 * a13 - a03 * a11, b05 = a02 * a13 - a03 * a12, b06 = a20 * a31 - a21 * a30, b07 = a20 * a32 - a22 * a30,
      b08 = a20 * a33 - a23 * a30, b09 = a21 * a32 - a22 * a31, b10 = a21 * a33 - a23 * a31, b11 = a22 * a33 - a23 * a32;
    let det = b00 * b11 - b01 * b10 + b02 * b09 + b03 * b08 - b04 * b07 + b05 * b06; if (!det) return o; det = 1 / det;
    o[0] = (a11 * b11 - a12 * b10 + a13 * b09) * det; o[1] = (a02 * b10 - a01 * b11 - a03 * b09) * det; o[2] = (a31 * b05 - a32 * b04 + a33 * b03) * det; o[3] = (a22 * b04 - a21 * b05 - a23 * b03) * det;
    o[4] = (a12 * b08 - a10 * b11 - a13 * b07) * det; o[5] = (a00 * b11 - a02 * b08 + a03 * b07) * det; o[6] = (a32 * b02 - a30 * b05 - a33 * b01) * det; o[7] = (a20 * b05 - a22 * b02 + a23 * b01) * det;
    o[8] = (a10 * b10 - a11 * b08 + a13 * b06) * det; o[9] = (a01 * b08 - a00 * b10 - a03 * b06) * det; o[10] = (a30 * b04 - a31 * b02 + a33 * b00) * det; o[11] = (a21 * b02 - a20 * b04 - a23 * b00) * det;
    o[12] = (a11 * b07 - a10 * b09 - a12 * b06) * det; o[13] = (a00 * b09 - a01 * b07 + a02 * b06) * det; o[14] = (a31 * b01 - a30 * b03 - a32 * b00) * det; o[15] = (a20 * b03 - a21 * b01 + a22 * b00) * det;
    return o;
  },
  /* 变换点（带 w 除法） */
  tp(m, p, o) {
    o = o || []; const x = p[0], y = p[1], z = p[2], w = m[3] * x + m[7] * y + m[11] * z + m[15];
    o[0] = (m[0] * x + m[4] * y + m[8] * z + m[12]) / w; o[1] = (m[1] * x + m[5] * y + m[9] * z + m[13]) / w; o[2] = (m[2] * x + m[6] * y + m[10] * z + m[14]) / w; return o;
  },
  /* 把局部空间（y 向上，朝向 +z）的物体放到世界：先偏航 yaw（绕 y），再俯仰 pitch（绕 x），再翻滚 roll（绕 z），再缩放，再平移 */
  trs(o, t, yaw, pitch, roll, s, s2, s3) {
    o = o || new Float32Array(16);
    const cy = Math.cos(yaw), sy = Math.sin(yaw), cp = Math.cos(pitch), sp = Math.sin(pitch), cr = Math.cos(roll), sr = Math.sin(roll);
    const sx = s === undefined ? 1 : s, syy = s2 === undefined ? sx : s2, sz = s3 === undefined ? sx : s3;
    // R = Ry(yaw) * Rx(pitch) * Rz(roll)
    const r00 = cy * cr + sy * sp * sr, r01 = -cy * sr + sy * sp * cr, r02 = sy * cp;
    const r10 = cp * sr, r11 = cp * cr, r12 = -sp;
    const r20 = -sy * cr + cy * sp * sr, r21 = sy * sr + cy * sp * cr, r22 = cy * cp;
    o[0] = r00 * sx; o[1] = r10 * sx; o[2] = r20 * sx; o[3] = 0;
    o[4] = r01 * syy; o[5] = r11 * syy; o[6] = r21 * syy; o[7] = 0;
    o[8] = r02 * sz; o[9] = r12 * sz; o[10] = r22 * sz; o[11] = 0;
    o[12] = t[0]; o[13] = t[1]; o[14] = t[2]; o[15] = 1; return o;
  }
};

/* 颜色 */
const col3 = (h) => { const n = parseInt(h.slice(1), 16); return [(n >> 16 & 255) / 255, (n >> 8 & 255) / 255, (n & 255) / 255]; };
const mix3 = (a, b, t) => [lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t)];
const mul3 = (a, s) => [a[0] * s, a[1] * s, a[2] * s];
const add3 = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
const lum = c => c[0] * .299 + c[1] * .587 + c[2] * .114;

function wpick(a) { let s = 0; for (const w of a) s += w; let r = rnd() * s; for (let i = 0; i < a.length; i++) { r -= a[i]; if (r <= 0) return i; } return a.length - 1; }
