import fs from 'fs';
export function loadGLB(p) {
  const b = fs.readFileSync(p); const jl = b.readUInt32LE(12); const j = JSON.parse(b.slice(20, 20 + jl).toString('utf8')); const binStart = 20 + jl + 8; const bin = b.subarray(binStart, binStart + j.chunks ? b.length : b.length);
  return { j, bin };
}
export function accData(g, idx) {
  const { j, bin } = g; const a = j.accessors[idx]; const bv = j.bufferViews[a.bufferView];
  const comp = { 5120: Int8Array, 5121: Uint8Array, 5122: Int16Array, 5123: Uint16Array, 5125: Uint32Array, 5126: Float32Array }[a.componentType];
  const n = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4, MAT4: 16 }[a.type];
  const off = (bv.byteOffset || 0) + (a.byteOffset || 0);
  const stride = bv.byteStride || 0;
  if (!stride || stride === n * comp.BYTES_PER_ELEMENT) return { data: new comp(bin.buffer, bin.byteOffset + off, a.count * n), n, count: a.count, a };
  const out = new comp(a.count * n); const dv = new DataView(bin.buffer, bin.byteOffset);
  for (let i = 0; i < a.count; i++) for (let k = 0; k < n; k++) { const o = off + i * stride + k * comp.BYTES_PER_ELEMENT; out[i * n + k] = comp === Float32Array ? dv.getFloat32(o, true) : comp === Uint16Array ? dv.getUint16(o, true) : comp === Uint8Array ? dv.getUint8(o) : comp === Int16Array ? dv.getInt16(o, true) : comp === Uint32Array ? dv.getUint32(o, true) : comp === Int8Array ? dv.getInt8(o) : dv.getUint8(o); }
  return { data: out, n, count: a.count, a };
}
export const qmul = (a, b) => [a[3]*b[0]+a[0]*b[3]+a[1]*b[2]-a[2]*b[1], a[3]*b[1]-a[0]*b[2]+a[1]*b[3]+a[2]*b[0], a[3]*b[2]+a[0]*b[1]-a[1]*b[0]+a[2]*b[3], a[3]*b[3]-a[0]*b[0]-a[1]*b[1]-a[2]*b[2]];
export const qconj = a => [-a[0], -a[1], -a[2], a[3]];
export const qrot = (q, v) => { const p = [v[0], v[1], v[2], 0]; const r = qmul(qmul(q, p), qconj(q)); return [r[0], r[1], r[2]]; };
export const qnorm = a => { const l = Math.hypot(...a) || 1; return a.map(v => v / l); };
