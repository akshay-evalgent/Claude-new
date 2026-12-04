/* Mountain Lake: a walkable anime background.
   three.js r160 (global THREE), no build step. Everything is procedural: no external assets. */
(async function () {
'use strict';

THREE.ColorManagement.enabled = false;
const $ = (s) => document.querySelector(s);
const loadEl = $('#load');
const stage = async (msg) => { if (loadEl) loadEl.textContent = msg; await new Promise((r) => setTimeout(r, 16)); };

/* ------------------------------------------------------------------ math + noise */
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const mix = (a, b, t) => a + (b - a) * t;
const sstep = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
function rng(seed) { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
function hashI(ix, iz) { let h = Math.imul(ix, 374761393) + Math.imul(iz, 668265263); h = Math.imul(h ^ (h >>> 13), 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; }
function vnoise(x, z) {
  const ix = Math.floor(x), iz = Math.floor(z), fx = x - ix, fz = z - iz;
  const ux = fx * fx * (3 - 2 * fx), uz = fz * fz * (3 - 2 * fz);
  const a = hashI(ix, iz), b = hashI(ix + 1, iz), c = hashI(ix, iz + 1), d = hashI(ix + 1, iz + 1);
  return a + (b - a) * ux + (c - a) * uz + (a - b - c + d) * ux * uz;
}
function fbm(x, z, oct) { let a = 0.5, s = 0, n = 0; for (let i = 0; i < oct; i++) { s += a * vnoise(x, z); n += a; a *= 0.5; x = x * 2.03 + 17.1; z = z * 2.03 + 9.3; } return s / n; }
function ridged(x, z, oct) { let a = 0.5, s = 0, n = 0; for (let i = 0; i < oct; i++) { const v = 1 - Math.abs(vnoise(x, z) * 2 - 1); s += a * v * v; n += a; a *= 0.5; x = x * 2.1 + 5.3; z = z * 2.1 + 13.7; } return s / n; }
function smin(a, b, k) { const h = Math.max(k - Math.abs(a - b), 0) / k; return Math.min(a, b) - h * h * k * 0.25; }
function sdCap(x, z, ax, az, bx, bz, ra, rb) { const dx = bx - ax, dz = bz - az; const t = clamp(((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz), 0, 1); return Math.hypot(x - ax - dx * t, z - az - dz * t) - mix(ra, rb, t); }
function distPoly(P, x, z) { let b = 1e9; for (let i = 0; i < P.length - 1; i++) { const ax = P[i][0], az = P[i][1], dx = P[i + 1][0] - ax, dz = P[i + 1][1] - az; const t = clamp(((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz), 0, 1); const d = Math.hypot(x - ax - dx * t, z - az - dz * t); if (d < b) b = d; } return b; }

/* ------------------------------------------------------------------ world shape
   Camera spawns at the origin looking down -Z, like the reference photo:
   pond in front, terraced hill to the left, the pale peak ahead-right. */
function lakeSDF(x, z) {
  let d = Math.hypot(x - 8, z + 34) - 27;
  d = smin(d, Math.hypot(x + 24, z + 19) - 13, 9);
  d = smin(d, Math.hypot(x - 44, z + 24) - 19, 9);
  d = smin(d, sdCap(x, z, 22, -54, -12, -90, 10, 7), 8);
  d = smin(d, sdCap(x, z, -12, -90, 18, -124, 7, 6), 6);
  d = smin(d, sdCap(x, z, 18, -124, 72, -144, 6, 5), 6);
  d = smin(d, sdCap(x, z, 72, -144, 150, -152, 5, 2.5), 6);
  d += (fbm(x * 0.07 + 11, z * 0.07 + 3, 2) - 0.5) * 8;
  d = Math.max(d, 2.6 - Math.hypot(x - 5, z + 15));      // tuft islands
  d = Math.max(d, 1.7 - Math.hypot(x - 17, z + 27));
  d = Math.max(d, 1.3 - Math.hypot(x + 9, z + 24));
  d = Math.max(d, 2.0 - Math.hypot(x - 33, z + 40));
  return d;
}
const HILL = [[-330, -40], [-230, -130], [-150, -215], [-105, -310]];
const MR = [[-200, -500, 36], [-150, -498, 96], [-118, -502, 72], [-84, -506, 132], [-50, -510, 106], [-8, -516, 172],
  [44, -522, 246], [82, -527, 226], [122, -532, 172], [172, -538, 150], [244, -548, 96], [334, -560, 48], [440, -572, 6]];
const MRxz = MR.map((p) => [p[0], p[1]]);

function rockH(x, z) {            // the peak itself, above its apron
  if (z > -300 || z < -760 || x < -330 || x > 540) return 0;
  const wx = x + 36 * (fbm(x / 70 + 13, z / 70 + 2, 3) - 0.5), wz = z + 36 * (fbm(x / 70 + 4, z / 70 + 17, 3) - 0.5);
  let best = 1e9, hh = 0, al = 0, acc = 0;
  for (let i = 0; i < MR.length - 1; i++) {
    const a = MR[i], b = MR[i + 1], dx = b[0] - a[0], dz = b[1] - a[1], len = Math.hypot(dx, dz);
    const t = clamp(((wx - a[0]) * dx + (wz - a[1]) * dz) / (len * len), 0, 1);
    const d = Math.hypot(wx - a[0] - dx * t, wz - a[1] - dz * t);
    if (d < best) { best = d; hh = mix(a[2], b[2], t); al = acc + t * len; }
    acc += len;
  }
  const top = hh * (0.80 + 0.32 * ridged(al / 52 + 3.1, 0.5, 3));
  const w = 42 + top * 0.52;
  const t = 1 - best / w;
  if (t <= 0) return 0;
  let h = top * (0.62 * sstep(0, 0.46, t) + 0.38 * Math.pow(t, 1.5));
  h *= 0.86 + 0.28 * fbm(x / 26 + 9, z / 26 + 5, 3);
  const st = 15, k = h / st, fl = Math.floor(k);
  h = mix(h, (fl + sstep(0.3, 0.62, k - fl)) * st, 0.6);   // dolomite ledges
  return h;
}

const S = { h: 0, sdf: 99, hill: 0, apron: 0, far: 0, rise: 0 };
function sample(x, z) {            // walkable terrain (without the peak's rock)
  const r = Math.hypot(x, z);
  const sdf = r < 270 ? lakeSDF(x, z) : 99;
  let h = 0.9 + 1.6 * fbm(x / 110 + 5.2, z / 110 + 9.1, 3) + 0.3 * vnoise(x / 9, z / 9);
  h += 5 * sstep(70, 330, r) * fbm(x / 160 + 1, z / 160 + 4, 2);

  let hill = 0;
  const dH = distPoly(HILL, x, z);
  if (dH < 250) {
    hill = sstep(200, 10, dH + 44 * (fbm(x / 80 + 3, z / 80 + 1, 3) - 0.5));
    hill = 62 * Math.pow(hill, 1.25);
    if (hill > 0.5) {
      const wob = 3 * (fbm(x / 30 + 3, z / 30 + 8, 2) - 0.5), k = (hill + wob) / 4.8, fl = Math.floor(k);
      hill = mix(hill, (fl + sstep(0.72, 0.94, k - fl)) * 4.8 - wob, 0.8 * sstep(2, 10, hill));
    }
  }
  const rise = 20 * sstep(70, 320, x) * (0.4 + fbm(x / 120 + 8, z / 120 + 3, 3));
  const back = 26 * sstep(50, 330, z) * fbm(x / 140 + 7, z / 140 + 2, 3);
  const dM = distPoly(MRxz, x, z);
  const apron = 56 * sstep(380, 40, dM);
  const ang = Math.abs(Math.atan2(x, -z) - 0.1);
  const nf = 0.28 + 0.72 * sstep(0.55, 1.25, ang);       // keep the horizon low behind the peak
  const mid = 46 * sstep(300, 540, r) * fbm(x / 200 + 9, z / 200 + 4, 3) * nf;
  let far = 0;
  if (r > 600) far = sstep(600, 1050, r) * (60 + 340 * ridged(x / 520 + 3, z / 520 + 8, 4)) * nf;
  h += hill + rise + back + apron + mid + far;

  if (sdf < 7) h = sdf > 0 ? mix(sdf * 0.12, h, sstep(0, 7, sdf)) : Math.max(-1.8, sdf * 0.16);
  S.h = h; S.sdf = sdf; S.hill = hill; S.apron = apron; S.far = far + mid; S.rise = rise + back;
  return h;
}

/* ------------------------------------------------------------------ terrain grid (dense where you walk, coarse far away) */
const S0 = 1.75, N0 = 190, NOUT = 50, HALF = S0 * N0, RMAX = 1500;
const CQ = (RMAX - HALF - NOUT * S0) / (NOUT * NOUT);
const NC = N0 + NOUT, NG = 2 * NC + 1;
const gc = new Float32Array(NG);
for (let i = 0; i < NG; i++) { const k = i - NC, a = Math.abs(k); gc[i] = Math.sign(k) * (a <= N0 ? a * S0 : HALF + (a - N0) * S0 + CQ * (a - N0) * (a - N0)); }
const gh = new Float32Array(NG * NG);
const gridIndex = (v) => { const a = Math.abs(v); const k = a <= HALF ? a / S0 : N0 + (-S0 + Math.sqrt(S0 * S0 + 4 * CQ * (a - HALF))) / (2 * CQ); return clamp(NC + Math.sign(v) * k, 0, NG - 1.001); };
function meshHeight(x, z) {
  const fx = gridIndex(x), fz = gridIndex(z), ix = Math.floor(fx), iz = Math.floor(fz), tx = fx - ix, tz = fz - iz, o = iz * NG + ix;
  return mix(mix(gh[o], gh[o + 1], tx), mix(gh[o + NG], gh[o + NG + 1], tx), tz);
}

await stage('Sketching the valley…');
const tPos = new Float32Array(NG * NG * 3), tNor = new Float32Array(NG * NG * 3), tMat = new Float32Array(NG * NG * 4), tLake = new Float32Array(NG * NG);
for (let iz = 0; iz < NG; iz++) for (let ix = 0; ix < NG; ix++) {
  const o = iz * NG + ix, x = gc[ix], z = gc[iz];
  const h = sample(x, z);
  gh[o] = h; tPos[o * 3] = x; tPos[o * 3 + 1] = h; tPos[o * 3 + 2] = z;
  tMat[o * 4] = clamp(S.hill / 30, 0, 1); tMat[o * 4 + 1] = clamp((S.apron - 14) / 40, 0, 1); tMat[o * 4 + 2] = clamp(S.far / 40, 0, 1); tMat[o * 4 + 3] = 1;
  tLake[o] = clamp(S.sdf, -20, 40);
}
for (let iz = 0; iz < NG; iz++) for (let ix = 0; ix < NG; ix++) {
  const o = iz * NG + ix, x0 = Math.max(ix - 1, 0), x1 = Math.min(ix + 1, NG - 1), z0 = Math.max(iz - 1, 0), z1 = Math.min(iz + 1, NG - 1);
  const nx = -(gh[iz * NG + x1] - gh[iz * NG + x0]) / (gc[x1] - gc[x0]), nz = -(gh[z1 * NG + ix] - gh[z0 * NG + ix]) / (gc[z1] - gc[z0]);
  const l = 1 / Math.hypot(nx, 1, nz); tNor[o * 3] = nx * l; tNor[o * 3 + 1] = l; tNor[o * 3 + 2] = nz * l;
}
const tIdx = new Uint32Array((NG - 1) * (NG - 1) * 6);
for (let iz = 0, k = 0; iz < NG - 1; iz++) for (let ix = 0; ix < NG - 1; ix++) { const a = iz * NG + ix, b = a + 1, c = a + NG, d = c + 1; tIdx[k++] = a; tIdx[k++] = c; tIdx[k++] = b; tIdx[k++] = b; tIdx[k++] = c; tIdx[k++] = d; }

/* near-field data texture: one texel per dense-grid vertex → grass and water sit exactly on the mesh */
const DW = 2 * N0 + 1;
const dataArr = new Float32Array(DW * DW * 4);
for (let j = 0; j < DW; j++) for (let i = 0; i < DW; i++) {
  const o = (j + NOUT) * NG + (i + NOUT), q = (j * DW + i) * 4, sdf = tLake[o], slope = 1 - tNor[o * 3 + 1];
  dataArr[q] = gh[o];
  dataArr[q + 1] = (1 - sstep(0.07, 0.13, slope)) * sstep(-1.5, -0.6, sdf);
  dataArr[q + 2] = sdf > 0 ? 1 - sstep(0.5, 9, sdf) : sstep(-1.6, -0.2, sdf);
  dataArr[q + 3] = sdf;
}

/* coarse height map with the peak, used to bake long cast shadows */
await stage('Raising the peak…');
const FM = 384, fmap = new Float32Array(FM * FM);
for (let j = 0; j < FM; j++) for (let i = 0; i < FM; i++) { const x = (i / (FM - 1) * 2 - 1) * RMAX, z = (j / (FM - 1) * 2 - 1) * RMAX; fmap[j * FM + i] = sample(x, z) + rockH(x, z); }
function farH(x, z) {
  const fx = clamp((x / RMAX * 0.5 + 0.5) * (FM - 1), 0, FM - 1.001), fz = clamp((z / RMAX * 0.5 + 0.5) * (FM - 1), 0, FM - 1.001);
  const ix = Math.floor(fx), iz = Math.floor(fz), tx = fx - ix, tz = fz - iz, o = iz * FM + ix;
  return mix(mix(fmap[o], fmap[o + 1], tx), mix(fmap[o + FM], fmap[o + FM + 1], tx), tz);
}
const sun = new THREE.Vector3(-0.55, 0.66, 0.42).normalize();
function castShadow(x, y, z) {
  let res = 1, t = 7; y += 1.2;
  for (let i = 0; i < 38; i++) {
    const py = y + sun.y * t; if (py > 470) break;
    const d = py - farH(x + sun.x * t, z + sun.z * t) + 1.0;
    if (d < 0) return 0;
    res = Math.min(res, 9 * d / t); t *= 1.16;
  }
  return clamp(res, 0, 1);
}

/* the peak: its own finer mesh rising out of the apron */
const MX0 = -310, MX1 = 520, MZ0 = -740, MZ1 = -318, MS = 3.2;
const MNX = Math.floor((MX1 - MX0) / MS) + 1, MNZ = Math.floor((MZ1 - MZ0) / MS) + 1;
const mPos = new Float32Array(MNX * MNZ * 3), mNor = new Float32Array(MNX * MNZ * 3), mAtt = new Float32Array(MNX * MNZ * 2), mH = new Float32Array(MNX * MNZ);
for (let j = 0; j < MNZ; j++) for (let i = 0; i < MNX; i++) {
  const o = j * MNX + i, x = MX0 + i * MS, z = MZ0 + j * MS, rk = rockH(x, z), y = sample(x, z) + rk - 3 * (1 - sstep(0, 4, rk));
  mH[o] = y; mPos[o * 3] = x; mPos[o * 3 + 1] = y; mPos[o * 3 + 2] = z; mAtt[o * 2] = rk; mAtt[o * 2 + 1] = 1;
}
for (let j = 0; j < MNZ; j++) for (let i = 0; i < MNX; i++) {
  const o = j * MNX + i, i0 = Math.max(i - 2, 0), i1 = Math.min(i + 2, MNX - 1), j0 = Math.max(j - 2, 0), j1 = Math.min(j + 2, MNZ - 1);
  const nx = -(mH[j * MNX + i1] - mH[j * MNX + i0]) / ((i1 - i0) * MS), nz = -(mH[j1 * MNX + i] - mH[j0 * MNX + i]) / ((j1 - j0) * MS);
  const l = 1 / Math.hypot(nx, 1, nz); mNor[o * 3] = nx * l; mNor[o * 3 + 1] = l; mNor[o * 3 + 2] = nz * l;
}
const mIdxArr = [];
for (let j = 0; j < MNZ - 1; j++) for (let i = 0; i < MNX - 1; i++) {
  const a = j * MNX + i, b = a + 1, c = a + MNX, d = c + 1;
  if (mAtt[a * 2] + mAtt[b * 2] + mAtt[c * 2] + mAtt[d * 2] <= 0) continue;
  mIdxArr.push(a, c, b, b, c, d);
}

/* ------------------------------------------------------------------ renderer + shared uniforms */
const canvas = $('#c');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance' });
renderer.outputColorSpace = THREE.LinearSRGBColorSpace;
let pixelRatio = Math.min(window.devicePixelRatio || 1, 1.5);
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(58, 1, 0.3, 7000);
camera.rotation.order = 'YXZ';
const mirrorCam = new THREE.PerspectiveCamera(58, 1, 0.3, 7000);

const dataTex = new THREE.DataTexture(dataArr, DW, DW, THREE.RGBAFormat, THREE.FloatType);
dataTex.minFilter = dataTex.magFilter = THREE.NearestFilter; dataTex.needsUpdate = true;
const shadeArr = new Uint8Array(DW * DW).fill(255);
const shadeTex = new THREE.DataTexture(shadeArr, DW, DW, THREE.RedFormat, THREE.UnsignedByteType);
shadeTex.unpackAlignment = 1; shadeTex.minFilter = shadeTex.magFilter = THREE.LinearFilter; shadeTex.needsUpdate = true;
const shCanvas = document.createElement('canvas'); shCanvas.width = shCanvas.height = 1024;
const shCtx = shCanvas.getContext('2d');
const treeShTex = new THREE.CanvasTexture(shCanvas); treeShTex.flipY = false; treeShTex.minFilter = treeShTex.magFilter = THREE.LinearFilter; treeShTex.generateMipmaps = false;

const v3 = (a) => new THREE.Vector3(a[0], a[1], a[2]);
// sun shadow maps, one framed on each character: they shade the characters themselves and the ground under them
const SHN = 1024, SHB = 1.35, SHD = 14;
const SHBS = [SHB, SHB, 1.95, 0.8];                    // hero, rival, horse, dog
const shadowRT = [0, 1, 2, 3].map(() => new THREE.WebGLRenderTarget(SHN, SHN, { depthTexture: new THREE.DepthTexture(SHN, SHN), depthBuffer: true }));
const U = {
  uTime: { value: 0 }, uClip: { value: 0 }, uFogD: { value: 0.00065 }, uNight: { value: 0 },
  uSunDir: { value: sun }, uSunCol: { value: v3([1.1, 1.05, 0.94]) }, uShCol: { value: v3([0.5, 0.58, 0.86]) }, uFogCol: { value: v3([0.66, 0.8, 0.95]) },
  uSkyZ: { value: v3([0.13, 0.36, 0.8]) }, uSkyH: { value: v3([0.62, 0.83, 0.97]) },
  uCloudLit: { value: v3([1, 1, 1]) }, uCloudMid: { value: v3([0.86, 0.9, 0.97]) }, uCloudSh: { value: v3([0.58, 0.66, 0.84]) },
  uData: { value: dataTex }, uShade: { value: shadeTex }, uTreeSh: { value: treeShTex },
  uS0: { value: S0 }, uN0: { value: N0 }, uHalf: { value: HALF },
  uChar: { value: new THREE.Vector4(0, 0, 0, 0) },      // hero x, z, ground height, height above ground
  // effects: their clock, two energy lights (xyz + intensity, rgb + range) and twelve lake ripples (x, z, birth, amplitude)
  uFxT: { value: 0 },
  uFxL: { value: [new THREE.Vector4(), new THREE.Vector4()] }, uFxC: { value: [new THREE.Vector4(0, 0, 0, 1), new THREE.Vector4(0, 0, 0, 1)] },
  uRip: { value: Array.from({ length: 12 }, () => new THREE.Vector4()) },
  // characters: realistic (1) or anime (0) look, and their shadow maps
  uCharReal: { value: 1 }, uShOn: { value: 0 },
  uShT0: { value: shadowRT[0].depthTexture }, uShT1: { value: shadowRT[1].depthTexture }, uShM0: { value: new THREE.Matrix4() }, uShM1: { value: new THREE.Matrix4() },
  uShT2: { value: shadowRT[2].depthTexture }, uShT3: { value: shadowRT[3].depthTexture }, uShM2: { value: new THREE.Matrix4() }, uShM3: { value: new THREE.Matrix4() },
};

const COMMON = /* glsl */`
precision highp float;
precision highp sampler2D;
uniform float uTime, uClip, uFogD, uNight, uS0, uN0, uHalf, uFxT;
uniform vec3 uSunDir, uSunCol, uShCol, uFogCol;
uniform vec4 uChar, uFxL[2], uFxC[2];
uniform sampler2D uData, uShade, uTreeSh, uShT0, uShT1, uShT2, uShT3;
uniform mat4 uShM0, uShM1, uShM2, uShM3; uniform float uShOn;
float hash21(vec2 p){ p = fract(p*vec2(123.34, 456.21)); p += dot(p, p+45.32); return fract(p.x*p.y); }
float vnoise(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f);
  return mix(mix(hash21(i),hash21(i+vec2(1.,0.)),f.x), mix(hash21(i+vec2(0.,1.)),hash21(i+vec2(1.,1.)),f.x), f.y); }
float fbm(vec2 p){ float a=.5,s=0.; for(int i=0;i<4;i++){ s+=a*vnoise(p); p=p*2.03+vec2(17.1,9.3); a*=.5; } return s/0.9375; }
float billow(vec2 p){ float a=.5,s=0.; for(int i=0;i<4;i++){ s+=a*abs(vnoise(p)*2.-1.); p=p*2.07+vec2(31.7,11.9); a*=.5; } return s/0.9375; }
vec4 dataAt(vec2 xz){
  vec2 f = clamp(xz/uS0 + uN0, 0.0, 2.0*uN0 - 0.001); ivec2 i = ivec2(floor(f)); vec2 t = f - vec2(i);
  vec4 a = texelFetch(uData, i, 0), b = texelFetch(uData, i+ivec2(1,0), 0), c = texelFetch(uData, i+ivec2(0,1), 0), d = texelFetch(uData, i+ivec2(1,1), 0);
  return mix(mix(a,b,t.x), mix(c,d,t.x), t.y);
}
float cloudShadow(vec2 p){ return 1.0 - 0.42*smoothstep(0.52, 0.6, fbm(p*0.0032 + uTime*vec2(0.006,0.002))); }
float treeShadow(vec2 p){
  float inside = step(abs(p.x), uHalf)*step(abs(p.y), uHalf);
  return mix(1.0, smoothstep(0.42, 0.58, texture2D(uTreeSh, p/(2.0*uHalf)+0.5).r), inside);
}
// percentage-closer soft shadows: the farther the receiver from the caster, the softer the edge
float shadowOne(sampler2D t, mat4 m, vec3 wp, float hb){
  vec3 p = (m*vec4(wp, 1.0)).xyz;
  if (p.x < 0.003 || p.y < 0.003 || p.x > 0.997 || p.y > 0.997) return 1.0;
  float z = min(p.z, 1.0) - 0.0011, rot = hash21(wp.xz*731.0 + wp.y*53.0)*6.2832, bs = 0.0, bn = 0.0;
  for (int i = 0; i < 6; i++) {
    float fi = float(i) + 0.5, a = fi*2.39996 + rot; vec2 o = vec2(cos(a), sin(a))*sqrt(fi/6.0)*(7.0/${SHN.toFixed(1)});
    float d = texture2D(t, p.xy + o).r; if (d < z && d < 0.9999) { bs += d; bn += 1.0; }
  }
  if (bn < 0.5) return 1.0;
  float pen = clamp((z - bs/bn)*${SHD.toFixed(1)}*0.022/(2.0*hb/${SHN.toFixed(1)}), 1.3, 9.0);
  float lit = 0.0;
  for (int i = 0; i < 12; i++) {
    float fi = float(i) + 0.5, a = fi*2.39996 + rot; vec2 o = vec2(cos(a), sin(a))*sqrt(fi/12.0)*pen/${SHN.toFixed(1)};
    float d = texture2D(t, p.xy + o).r; lit += (d >= z || d >= 0.9999) ? 1.0 : 0.0;
  }
  return lit/12.0;
}
float charShadowMap(vec3 wp){
  if (uShOn < 0.5) return 1.0;
  return min(min(shadowOne(uShT0, uShM0, wp, ${SHB.toFixed(2)}), shadowOne(uShT1, uShM1, wp, ${SHB.toFixed(2)})), min(shadowOne(uShT2, uShM2, wp, 1.95), shadowOne(uShT3, uShM3, wp, 0.8)));
}
float bakedShade(vec2 p){
  float inside = step(abs(p.x), uHalf)*step(abs(p.y), uHalf);
  return mix(1.0, smoothstep(0.35, 0.6, texture2D(uShade, (p/uS0 + uN0 + 0.5)/(2.0*uN0+1.0)).r), inside);
}
vec3 lightMix(vec3 alb, float lit){ return alb*mix(uShCol, uSunCol, lit); }
vec3 fxLight(vec3 c, vec3 wp){                       // energy from techniques spills onto everything nearby
  vec3 add = vec3(0.0);
  for (int i = 0; i < 2; i++) {
    if (uFxL[i].w <= 0.0) continue;
    float d = distance(wp, uFxL[i].xyz)/uFxC[i].w;
    add += uFxC[i].rgb*uFxL[i].w/(1.0 + d*d*4.0)*(1.0 - smoothstep(1.5, 3.0, d));
  }
  add = add/(1.0 + add*0.6);                         // soft cap so a hand-held orb tints a face rather than bleaching it
  return c + c*add*0.6 + add*0.04;
}
vec3 applyFog(vec3 c, vec3 wp){ c = fxLight(c, wp); float d = distance(wp, cameraPosition); float f = 1.0 - exp(-pow(d*uFogD, 1.25)); return mix(c, uFogCol, f*0.94); }
vec3 grassAlbedo(vec2 p, float marsh){
  float n1 = fbm(p*0.03 + 2.7);
  float n2 = vnoise(p*vec2(0.55, 0.16) + n1*4.0);
  vec3 g = mix(vec3(0.30,0.60,0.25), vec3(0.58,0.78,0.27), smoothstep(0.32, 0.68, n1));
  g = mix(g, vec3(0.74,0.80,0.36), smoothstep(0.62, 0.74, fbm(p*0.011 + 9.0))*0.55);
  g = mix(g, g*vec3(0.80,0.92,0.92), step(0.62, n2)*0.5);
  return mix(g, vec3(0.56,0.80,0.26), marsh*0.65);
}
`;

/* ------------------------------------------------------------------ sky */
const sky = new THREE.Mesh(new THREE.SphereGeometry(5000, 48, 24), new THREE.ShaderMaterial({
  side: THREE.BackSide, depthWrite: false, depthTest: false,
  uniforms: { ...U },
  vertexShader: `varying vec3 vDir; void main(){ vDir = position; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.0); }`,
  fragmentShader: COMMON + /* glsl */`
uniform vec3 uSkyZ, uSkyH, uCloudLit, uCloudMid, uCloudSh;
varying vec3 vDir;
float hash31(vec3 p){ p = fract(p*vec3(0.1031,0.1030,0.0973)); p += dot(p, p.yzx+33.33); return fract((p.x+p.y)*p.z); }
float vn3(vec3 p){ vec3 i=floor(p), f=fract(p); f=f*f*(3.-2.*f);
  return mix(mix(mix(hash31(i),hash31(i+vec3(1,0,0)),f.x), mix(hash31(i+vec3(0,1,0)),hash31(i+vec3(1,1,0)),f.x), f.y),
             mix(mix(hash31(i+vec3(0,0,1)),hash31(i+vec3(1,0,1)),f.x), mix(hash31(i+vec3(0,1,1)),hash31(i+vec3(1,1,1)),f.x), f.y), f.z); }
float tower(vec3 d){ vec3 q = vec3(d.x*4.2, d.y*6.5, d.z*4.2) + vec3(uTime*0.004, 0., 0.);
  return 0.55*vn3(q) + 0.27*abs(vn3(q*2.3+7.1)*2.-1.) + 0.13*abs(vn3(q*5.1+3.3)*2.-1.) + 0.05*vn3(q*11.0); }
float towerD(vec3 d, float topE){ return tower(d) - mix(0.36, 0.74, clamp((d.y - 0.015)/(topE - 0.015), 0., 1.)); }
float sheet(vec2 uv){ return fbm(uv) + 0.2*billow(uv*3.1) - 0.1; }
vec3 cel(float x, float lo, float hi){ vec3 c = mix(uCloudSh, uCloudMid, smoothstep(lo, lo + 0.008, x)); return mix(c, uCloudLit, smoothstep(hi, hi + 0.008, x)); }
void main(){
  vec3 d = normalize(vDir); float el = d.y;
  vec3 col = mix(uSkyH, uSkyZ, pow(clamp(el, 0., 1.), 0.52));
  col = mix(col, mix(uSkyH, vec3(1.0), 0.35), (1.0 - smoothstep(0.0, 0.09, el))*0.7);
  vec3 sh = normalize(vec3(uSunDir.x, 0.0, uSunDir.z)); float toSun = max(dot(normalize(vec3(d.x, 0.0, d.z)), sh), 0.0);
  col += uSunCol*vec3(0.30,0.16,0.06)*pow(toSun, 3.0)*(1.0 - smoothstep(0.0, 0.5, el))*(1.0 - uNight);
  // stars
  vec3 sg = d*170.0, sc = floor(sg); float st = step(0.994, hash31(sc))*smoothstep(0.30, 0.08, length(fract(sg) - 0.5)); float tw = 0.6 + 0.4*sin(uTime*2.0 + hash31(sc+3.0)*40.0);
  col += uNight*st*tw*smoothstep(0.02, 0.2, el)*vec3(0.9,0.95,1.0);
  // sun / moon
  float sd = dot(d, uSunDir);
  float disc = smoothstep(0.9993, 0.9996, sd);
  col += mix(vec3(1.0,0.95,0.8), vec3(0.85,0.9,1.0), uNight)*(disc*1.2 + pow(max(sd,0.0), 180.0)*0.5 + pow(max(sd,0.0), 14.0)*0.16);
  // towering cumulus along the horizon
  float topE = 0.13 + 0.34*vn3(vec3(d.x*1.8, 0.0, d.z*1.8) + 4.7);
  float dn = towerD(d, topE);
  float tm = smoothstep(0.0, 0.012, dn)*smoothstep(0.012, 0.03, el);
  float xl = dn - towerD(normalize(d + vec3(uSunDir.x*0.04, 0.032, uSunDir.z*0.04)), topE) - 0.012*(1.0 - clamp((el - 0.015)/(topE - 0.015), 0., 1.));
  vec3 tc = cel(xl, -0.014, 0.012);
  tc = mix(tc, mix(uSkyH, uCloudLit, 0.55), (1.0 - smoothstep(0.0, 0.16, el))*0.6);
  col = mix(col, tc, tm*0.97);
  // drifting cumulus overhead, flat-based, seen from below
  vec2 uv = d.xz/(max(el, 0.0) + 0.11)*0.5 + uTime*vec2(0.0045, 0.0016);
  float dc = sheet(uv);
  float cm = smoothstep(0.525, 0.54, dc)*smoothstep(0.04, 0.16, el);
  vec2 so = normalize(uSunDir.xz + 1e-4)*0.06;
  vec3 cc = cel(dc - sheet(uv + so) - max(dc - 0.62, 0.0)*0.5, -0.05, -0.012);
  cc = mix(cc, mix(uSkyH, uCloudLit, 0.6), (1.0 - smoothstep(0.03, 0.3, el))*0.5);
  col = mix(col, cc, cm*0.96);
  if (el < 0.0) col = mix(col, uFogCol, smoothstep(0.0, -0.05, el));
  gl_FragColor = vec4(col, 0.0);
}`,
}));
sky.frustumCulled = false; sky.renderOrder = -10;
scene.add(sky);

/* ------------------------------------------------------------------ terrain + peak materials */
const WORLD_VS = /* glsl */`
attribute vec4 aMat; attribute float aLake;
varying vec3 vWp; varying vec3 vN; varying vec4 vMat; varying float vLake;
void main(){ vWp = position; vN = normal; vMat = aMat; vLake = aLake; gl_Position = projectionMatrix*viewMatrix*vec4(position,1.0); }`;

const terrainGeo = new THREE.BufferGeometry();
terrainGeo.setAttribute('position', new THREE.BufferAttribute(tPos, 3));
terrainGeo.setAttribute('normal', new THREE.BufferAttribute(tNor, 3));
terrainGeo.setAttribute('aMat', new THREE.BufferAttribute(tMat, 4));
terrainGeo.setAttribute('aLake', new THREE.BufferAttribute(tLake, 1));
terrainGeo.setIndex(new THREE.BufferAttribute(tIdx, 1));
terrainGeo.computeBoundingSphere();
const terrain = new THREE.Mesh(terrainGeo, new THREE.ShaderMaterial({
  uniforms: { ...U }, vertexShader: WORLD_VS,
  fragmentShader: COMMON + /* glsl */`
varying vec3 vWp; varying vec3 vN; varying vec4 vMat; varying float vLake;
void main(){
  if (uClip > 0.5 && vWp.y < -0.02) discard;
  vec3 n = normalize(vN); vec2 p = vWp.xz;
  float nz = fbm(p*0.07), slope = 1.0 - n.y;
  float marsh = (1.0 - smoothstep(0.5, 9.0, vLake))*step(0.0, vLake);
  vec3 alb = grassAlbedo(p, marsh);
  float forest = vMat.z*smoothstep(0.34, 0.5, fbm(p*0.009 + 4.0))*(1.0 - smoothstep(150.0, 230.0, vWp.y + 60.0*(nz-0.5)));
  alb = mix(alb, mix(vec3(0.09,0.29,0.27), vec3(0.17,0.42,0.27), step(0.5, vnoise(p*0.045))), forest);
  float scree = smoothstep(0.55, 0.8, vMat.y + (nz-0.5)*0.55);
  alb = mix(alb, mix(vec3(0.86,0.82,0.76), vec3(0.75,0.72,0.73), step(0.55, vnoise(p*vec2(0.22,0.05)))), scree);
  float steep = smoothstep(0.2, 0.28, slope + (nz-0.5)*0.10);
  alb *= mix(vec3(1.0), vec3(0.80,0.90,0.86), steep);
  float rk = steep*(1.0 - forest)*smoothstep(0.36, 0.5, vnoise(p*0.06 + 5.0) + (nz-0.5)*0.4)*smoothstep(3.0, 10.0, vLake);
  rk = max(rk, vMat.x*smoothstep(0.86, 0.89, vnoise(p*0.21) + nz*0.2));
  float strata = fract(vWp.y*0.7 + nz*2.0);
  vec3 rock = mix(vec3(0.94,0.91,0.84), vec3(0.79,0.77,0.78), step(0.5, vnoise(p*0.4 + vWp.y)));
  rock *= 1.0 - 0.2*(1.0 - smoothstep(0.0, 0.12, strata));
  alb = mix(alb, rock, rk);
  float alp = vMat.z*smoothstep(170.0, 250.0, vWp.y + 90.0*(nz-0.5));
  alb = mix(alb, mix(vec3(0.84,0.78,0.76), vec3(0.72,0.69,0.74), step(0.5, vnoise(p*0.02 + vWp.y*0.03))), alp);
  alb = mix(alb, vec3(0.34,0.40,0.20), (1.0 - smoothstep(0.0, 0.55, vLake))*0.75);
  if (vLake < 0.0) alb = mix(vec3(0.52,0.52,0.34), vec3(0.20,0.33,0.31), smoothstep(0.0, -6.0, vLake));
  float ndl = dot(n, uSunDir);
  float lit = smoothstep(0.0, 0.10, ndl - 0.10 + (nz-0.5)*0.12);
  alb *= mix(vec3(0.88,0.89,0.96), vec3(1.0), smoothstep(0.42, 0.5, ndl + (nz-0.5)*0.1));
  lit *= smoothstep(0.35, 0.6, vMat.w)*treeShadow(p)*charShadowMap(vWp)*cloudShadow(p);
  gl_FragColor = vec4(applyFog(lightMix(alb, lit), vWp), 1.0);
}`,
}));
scene.add(terrain);

const peakGeo = new THREE.BufferGeometry();
peakGeo.setAttribute('position', new THREE.BufferAttribute(mPos, 3));
peakGeo.setAttribute('normal', new THREE.BufferAttribute(mNor, 3));
peakGeo.setAttribute('aRock', new THREE.BufferAttribute(mAtt, 2));
peakGeo.setIndex(mIdxArr);
peakGeo.computeBoundingSphere();
const peak = new THREE.Mesh(peakGeo, new THREE.ShaderMaterial({
  uniforms: { ...U },
  vertexShader: `attribute vec2 aRock; varying vec3 vWp; varying vec3 vN; varying vec2 vRock;
void main(){ vWp = position; vN = normal; vRock = aRock; gl_Position = projectionMatrix*viewMatrix*vec4(position,1.0); }`,
  fragmentShader: COMMON + /* glsl */`
varying vec3 vWp; varying vec3 vN; varying vec2 vRock;
void main(){
  if (uClip > 0.5 && vWp.y < -0.02) discard;
  vec3 n = normalize(vN); vec2 p = vWp.xz; float y = vWp.y;
  float big = fbm(p*0.012 + 3.0);
  float strata = (y + 26.0*big + 5.0*vnoise(p*0.05))/12.0;
  float sf = fract(strata), band = hash21(vec2(floor(strata), 7.0));
  float crack = (1.0 - smoothstep(0.0, 0.06, sf))*step(0.45, vnoise(vec2(p.x*0.06 + p.y*0.04, floor(strata)*3.7)));
  float gully = smoothstep(0.58, 0.66, vnoise(vec2(p.x*0.085 + p.y*0.03, y*0.010) + big*2.0));
  vec2 q = vec2((p.x + p.y*0.35)/13.0 + 2.5*vnoise(vec2(y*0.02, p.x*0.01)) + 1.1*vnoise(vec2(y*0.07, p.x*0.06) + 2.0), y/34.0 + 1.8*vnoise(p*0.03) + 1.0*vnoise(vec2(p.x*0.10, y*0.06) + 3.0));
  vec2 cell = floor(q); vec3 facet = vec3(hash21(cell) - 0.5, 0.0, hash21(cell + 31.0) - 0.5);
  n = normalize(n + facet*0.85);
  float ndl = dot(n, uSunDir);
  float lit = smoothstep(0.0, 0.06, ndl - 0.03);
  vec3 alb = mix(vec3(0.99,0.89,0.74), vec3(0.97,0.79,0.68), smoothstep(0.35, 0.65, band));
  alb = mix(alb, vec3(0.99,0.93,0.82), smoothstep(0.62, 0.66, ndl)*0.7);
  alb = mix(alb, vec3(0.84,0.68,0.64), gully*0.6);
  alb *= 1.0 - crack*0.2;
  alb *= mix(vec3(0.84,0.80,0.90), vec3(1.0), smoothstep(0.26, 0.32, ndl + (big-0.5)*0.25));
  float slope = 1.0 - n.y;
  float scree = (1.0 - smoothstep(0.14, 0.30, slope + (big-0.5)*0.12))*(1.0 - smoothstep(34.0, 120.0, vRock.x));
  alb = mix(alb, mix(vec3(0.88,0.84,0.78), vec3(0.77,0.74,0.74), step(0.5, vnoise(p*vec2(0.28,0.05)))), scree);
  float gr = scree*(1.0 - smoothstep(3.0, 22.0, vRock.x + 22.0*(big-0.5)));
  alb = mix(alb, grassAlbedo(p, 0.0)*0.9, gr);
  lit *= smoothstep(0.3, 0.6, vRock.y)*cloudShadow(p);
  gl_FragColor = vec4(applyFog(lightMix(alb, lit), vWp), 1.0);
}`,
}));
scene.add(peak);

/* ------------------------------------------------------------------ pines */
await stage('Planting pines…');
function buildTree(tiers, SEG, height, radius, seed) {
  const R = rng(seed), pos = [], nor = [], col = [], idx = [];
  const push = (x, y, z, nx, ny, nz, ao, hn, kind) => { pos.push(x, y, z); nor.push(nx, ny, nz); col.push(ao, hn, kind); return pos.length / 3 - 1; };
  const th = height * 0.24, tr = radius * 0.11;
  for (let s = 0; s < 5; s++) { const a = s / 5 * Math.PI * 2, c = Math.cos(a), sn = Math.sin(a); push(c * tr, -0.6, sn * tr, c, 0, sn, 0.5, 0, 0); push(c * tr * 0.6, th, sn * tr * 0.6, c, 0, sn, 0.5, th / height, 0); }
  for (let s = 0; s < 5; s++) { const a = s * 2, b = ((s + 1) % 5) * 2; idx.push(a, a + 1, b, b, a + 1, b + 1); }
  for (let t = 0; t < tiers; t++) {
    const f = tiers > 1 ? t / (tiers - 1) : 1;
    const y0 = height * (0.20 + 0.55 * f), r = radius * (1 - 0.74 * f), yTop = t === tiers - 1 ? height : Math.min(height, y0 + height * (0.40 - 0.10 * f));
    const n = SEG * 2, base = pos.length / 3;
    for (let s = 0; s < n; s++) {
      const a = (s / n) * Math.PI * 2 + t * 0.7, c = Math.cos(a), sn = Math.sin(a), odd = s % 2;
      const rr = r * (odd ? 1.0 : 0.72) * (0.86 + 0.28 * R()), yy = y0 - (odd ? height * 0.045 : 0) + (R() - 0.5) * height * 0.02;
      push(c * rr, yy, sn * rr, c * 0.8, 0.6, sn * 0.8, 1.0, yy / height, 1);
      push(c * r * 0.06, yTop, sn * r * 0.06, c * 0.8, 0.6, sn * 0.8, 0.12, yTop / height, 1);
    }
    for (let s = 0; s < n; s++) { const a = base + s * 2, b = base + ((s + 1) % n) * 2; idx.push(a, b, a + 1, b, b + 1, a + 1); }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
  g.setAttribute('aCol', new THREE.Float32BufferAttribute(col, 3));
  g.setIndex(idx);
  return g;
}
const treeMat = new THREE.ShaderMaterial({
  uniforms: { ...U }, side: THREE.DoubleSide,
  vertexShader: COMMON + /* glsl */`
attribute vec3 aCol; attribute vec4 aInst;
varying vec3 vWp; varying vec3 vN; varying vec3 vCol; varying vec4 vInst;
void main(){
  vec4 wp = instanceMatrix*vec4(position, 1.0);
  float sw = aCol.y*aCol.y;
  wp.x += sin(uTime*1.1 + aInst.z*6.283 + wp.z*0.05)*0.22*sw;
  wp.z += cos(uTime*0.9 + aInst.z*4.1)*0.12*sw;
  vWp = wp.xyz; vN = normalize(mat3(instanceMatrix)*normal); vCol = aCol; vInst = aInst;
  gl_Position = projectionMatrix*viewMatrix*wp;
}`,
  fragmentShader: COMMON + /* glsl */`
varying vec3 vWp; varying vec3 vN; varying vec3 vCol; varying vec4 vInst;
void main(){
  if (uClip > 0.5 && vWp.y < -0.02) discard;
  vec3 n = normalize(vN); if (!gl_FrontFacing) n = -n;
  float ndl = dot(n, uSunDir);
  float l = ndl*0.55 + vCol.x*0.75 - 0.22 + (vnoise(vWp.xz*1.4 + vWp.y*0.8) - 0.5)*0.2;
  float t1 = smoothstep(0.12, 0.17, l), t2 = smoothstep(0.66, 0.71, l);
  vec3 deep = mix(vec3(0.06,0.22,0.24), vec3(0.10,0.27,0.20), vInst.x);
  vec3 mid = mix(vec3(0.13,0.40,0.25), vec3(0.24,0.50,0.22), vInst.x);
  vec3 light = mix(vec3(0.36,0.62,0.27), vec3(0.58,0.74,0.26), vInst.x);
  vec3 alb = mix(deep, mid, t1); alb = mix(alb, light, t2);
  if (vCol.z < 0.5) alb = mix(vec3(0.24,0.16,0.16), vec3(0.47,0.33,0.24), step(0.0, ndl));
  float lit = vInst.y*cloudShadow(vWp.xz)*(0.4 + 0.6*t1);
  gl_FragColor = vec4(applyFog(lightMix(alb, lit), vWp), 1.0);
}`,
});

const R1 = rng(20261203);
const nearTrees = [], farTrees = [];
function tryTree(x, z, list) {
  sample(x, z);
  if (S.sdf < 5) return;
  if (z < -360 && rockH(x, z) > 2) return;
  const r = Math.hypot(x, z);
  let d = sstep(0.5, 0.62, fbm(x / 130 + 31, z / 130 + 17, 3)) * 0.9;
  d = Math.max(d, sstep(20, 38, S.hill) * 0.85, sstep(1, 12, S.hill) * 0.07);
  d = Math.max(d, sstep(7, 20, S.apron) * 0.9);
  d = Math.max(d, sstep(5, 12, S.rise) * 0.75);
  if (r > 330) d = Math.max(d, 0.5);
  d *= mix(0.03, 1, sstep(26, 105, S.sdf));
  if (R1() > d) return;
  const larch = R1() < 0.28 ? 0.6 + 0.4 * R1() : R1() * 0.25;
  list.push({ x, z, y: meshHeight(x, z) - 0.25, s: 0.75 + 0.75 * R1() * R1() + 0.2 * R1(), w: 0.85 + 0.4 * R1(), rot: R1() * 6.283, tint: larch, ph: R1() });
}
for (let i = 0; i < 5200; i++) { const r = 345 * Math.sqrt(R1()), a = R1() * 6.283; tryTree(Math.cos(a) * r, Math.sin(a) * r, nearTrees); }
for (let i = 0; i < 6500; i++) { const r = Math.sqrt(mix(345 * 345, 880 * 880, R1())), a = R1() * 6.283; tryTree(Math.cos(a) * r, Math.sin(a) * r, farTrees); }
const TREE_H = 11, TREE_R = 2.9;
function instTrees(list, geo) {
  const m = new THREE.InstancedMesh(geo, treeMat, list.length), M = new THREE.Matrix4(), q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0), inst = new Float32Array(list.length * 4);
  list.forEach((t, i) => {
    q.setFromAxisAngle(up, t.rot); M.compose(new THREE.Vector3(t.x, t.y, t.z), q, new THREE.Vector3(t.s * t.w, t.s, t.s * t.w)); m.setMatrixAt(i, M);
    inst[i * 4] = t.tint; inst[i * 4 + 1] = 1; inst[i * 4 + 2] = t.ph;
  });
  geo.setAttribute('aInst', new THREE.InstancedBufferAttribute(inst, 4));
  scene.add(m); return m;
}
const nearMesh = instTrees(nearTrees, buildTree(5, 7, TREE_H, TREE_R, 7));
const farMesh = instTrees(farTrees, buildTree(3, 5, TREE_H, TREE_R, 11));

/* ------------------------------------------------------------------ limestone boulders */
const rocks = [];
{
  const g = new THREE.IcosahedronGeometry(1, 1), p = g.attributes.position;
  for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i), z = p.getZ(i), k = 0.72 + 0.5 * vnoise(x * 1.7 + 4 + y, z * 1.7 + y * 1.3); p.setXYZ(i, x * k, Math.max(y * k * 0.7, -0.35), z * k); }
  const R2 = rng(77);
  for (let i = 0; i < 2600 && rocks.length < 300; i++) {
    const r = 330 * Math.sqrt(R2()), a = R2() * 6.283, x = Math.cos(a) * r, z = Math.sin(a) * r; sample(x, z);
    const d = Math.max(sstep(2, 20, S.hill) * 0.55, sstep(10, 30, S.apron) * 0.3, 0.035, S.sdf > 0.5 && S.sdf < 5 ? 0.12 : 0);
    if (S.sdf < 0.5 || R2() > d) continue;
    rocks.push({ x, z, y: meshHeight(x, z), s: 0.5 + 2.2 * R2() * R2(), rot: R2() * 6.283 });
  }
  const m = new THREE.InstancedMesh(g, new THREE.ShaderMaterial({
    uniforms: { ...U },
    vertexShader: `varying vec3 vWp; void main(){ vec4 wp = instanceMatrix*vec4(position,1.0); vWp = wp.xyz; gl_Position = projectionMatrix*viewMatrix*wp; }`,
    fragmentShader: COMMON + /* glsl */`
varying vec3 vWp;
void main(){
  if (uClip > 0.5 && vWp.y < -0.02) discard;
  vec3 n = normalize(cross(dFdx(vWp), dFdy(vWp)));
  float ndl = dot(n, uSunDir);
  vec3 alb = mix(vec3(0.74,0.72,0.74), vec3(0.95,0.92,0.85), smoothstep(0.35, 0.4, ndl));
  alb = mix(alb, grassAlbedo(vWp.xz, 0.0)*0.85, smoothstep(0.8, 0.86, n.y)*step(0.45, vnoise(vWp.xz*0.9)));
  float lit = smoothstep(0.0, 0.06, ndl - 0.05)*bakedShade(vWp.xz)*cloudShadow(vWp.xz);
  gl_FragColor = vec4(applyFog(lightMix(alb, lit), vWp), 1.0);
}`,
  }), rocks.length);
  const M = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler();
  rocks.forEach((r, i) => { e.set((R2() - 0.5) * 0.5, r.rot, (R2() - 0.5) * 0.5); q.setFromEuler(e); M.compose(new THREE.Vector3(r.x, r.y, r.z), q, new THREE.Vector3(r.s * (0.8 + 0.6 * R2()), r.s * (0.6 + 0.5 * R2()), r.s)); m.setMatrixAt(i, M); });
  scene.add(m);
}

/* trunks and big boulders push the walker aside */
const COLL = new Map(), CS = 8;
const addColl = (x, z, r) => { const k = Math.floor(x / CS) + ',' + Math.floor(z / CS); if (!COLL.has(k)) COLL.set(k, []); COLL.get(k).push(x, z, r); };
nearTrees.forEach((t) => addColl(t.x, t.z, 0.55 * TREE_R * t.s * t.w));
rocks.forEach((r) => { if (r.s > 0.9) addColl(r.x, r.z, r.s * 0.85); });

/* ------------------------------------------------------------------ grass (a tile of clumps that wraps around the camera) */
await stage('Brushing in the grass…');
const TILE = 72, uCam = { value: new THREE.Vector2() };
const GRASS_VS_HEAD = /* glsl */`
uniform vec2 uCam;
vec2 wrapXZ(vec2 o){ vec2 c = uCam - ${(TILE / 2).toFixed(1)}; return c + mod(o - c, ${TILE.toFixed(1)}); }
float edgeFade(vec2 w){ return 1.0 - smoothstep(${(TILE * 0.34).toFixed(1)}, ${(TILE * 0.48).toFixed(1)}, distance(w, uCam)); }
`;
{
  const pos = [], at = [], idx = [];
  for (let b = 0; b < 3; b++) {
    const ang = b * 2.1 + 0.4, lx = Math.cos(ang), lz = Math.sin(ang), px = -lz, pz = lx, ox = lx * 0.07, oz = lz * 0.07, base = pos.length / 3;
    const v = (side, t, w) => { const lean = t * t * 0.3; pos.push(ox + px * w * side + lx * lean, t, oz + pz * w * side + lz * lean); at.push(t); };
    v(-1, 0, 0.055); v(1, 0, 0.055); v(-1, 0.5, 0.045); v(1, 0.5, 0.045); v(0, 1, 0);
    idx.push(base, base + 1, base + 2, base + 1, base + 3, base + 2, base + 2, base + 3, base + 4);
  }
  const g = new THREE.InstancedBufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('aT', new THREE.Float32BufferAttribute(at, 1));
  g.setIndex(idx);
  const N = 46000, off = new Float32Array(N * 4), R3 = rng(5);
  for (let i = 0; i < N; i++) { off[i * 4] = R3() * TILE; off[i * 4 + 1] = R3() * TILE; off[i * 4 + 2] = R3(); off[i * 4 + 3] = R3(); }
  g.setAttribute('aOff', new THREE.InstancedBufferAttribute(off, 4));
  g.instanceCount = N;
  var grass = new THREE.Mesh(g, new THREE.ShaderMaterial({
    uniforms: { ...U, uCam }, side: THREE.DoubleSide,
    vertexShader: COMMON + GRASS_VS_HEAD + /* glsl */`
attribute vec4 aOff; attribute float aT;
varying vec2 vRoot; varying float vT; varying float vMarsh; varying vec3 vWp; varying float vRnd;
void main(){
  vec2 w = wrapXZ(aOff.xy);
  vec4 dat = dataAt(w);
  float marsh = dat.b*smoothstep(0.25, 0.6, vnoise(w*0.35) + dat.b*0.5);
  float hgt = (0.20 + 0.24*aOff.z)*(1.0 + 1.4*marsh*(0.3 + aOff.w))*edgeFade(w)*smoothstep(0.7, 2.2, distance(w, uCam))*smoothstep(0.35, 0.6, dat.g);
  float a = aOff.w*6.283, c = cos(a), s = sin(a);
  vec3 lp = position; lp.xz = mat2(c, -s, s, c)*lp.xz*(0.62 + marsh*0.45); lp.y *= hgt;
  float gust = vnoise(w*0.05 + uTime*vec2(0.42, 0.22));
  float sw = (sin(uTime*2.3 + w.x*0.45 + w.y*0.3 + aOff.z*6.0)*0.07 + (gust - 0.42)*0.5)*aT*aT*hgt;
  vec2 away = w - uChar.xy; float push = (1.0 - smoothstep(0.15, 0.85, length(away)))*(1.0 - smoothstep(0.2, 0.8, uChar.w))*aT;
  lp.xz += normalize(away + 1e-4)*push*0.28; lp.y *= 1.0 - 0.45*push;
  vWp = vec3(w.x + lp.x + sw, dat.r + lp.y - 0.04, w.y + lp.z + sw*0.45);
  vRoot = w; vT = aT; vMarsh = dat.b; vRnd = aOff.z;
  gl_Position = projectionMatrix*viewMatrix*vec4(vWp, 1.0);
}`,
    fragmentShader: COMMON + /* glsl */`
varying vec2 vRoot; varying float vT; varying float vMarsh; varying vec3 vWp; varying float vRnd;
void main(){
  float marsh = (1.0 - smoothstep(0.0, 1.0, 1.0 - vMarsh));
  vec3 base = grassAlbedo(vRoot, marsh);
  vec3 tip = base*1.08 + vec3(0.04, 0.06, 0.0) + step(0.88, vRnd)*vec3(0.07,0.08,0.02);
  vec3 alb = mix(base*0.86, tip, smoothstep(0.1, 0.95, vT));
  float lit = smoothstep(0.0, 0.10, uSunDir.y - 0.10)*bakedShade(vRoot)*treeShadow(vRoot)*charShadowMap(vWp)*cloudShadow(vRoot);
  gl_FragColor = vec4(applyFog(lightMix(alb, lit), vWp), 0.0);
}`,
  }));
  grass.frustumCulled = false; scene.add(grass);

  /* wildflowers + drifting seeds / fireflies share the same wrap trick */
  const FN = 2600, fo = new Float32Array(FN * 4), fp = new Float32Array(FN * 3);
  for (let i = 0; i < FN; i++) { fo[i * 4] = R3() * TILE; fo[i * 4 + 1] = R3() * TILE; fo[i * 4 + 2] = R3(); fo[i * 4 + 3] = R3(); }
  const fg = new THREE.BufferGeometry();
  fg.setAttribute('position', new THREE.BufferAttribute(fp, 3)); fg.setAttribute('aOff', new THREE.BufferAttribute(fo, 4));
  var flowers = new THREE.Points(fg, new THREE.ShaderMaterial({
    uniforms: { ...U, uCam, uScale: { value: 600 } },
    vertexShader: COMMON + GRASS_VS_HEAD + /* glsl */`
attribute vec4 aOff; uniform float uScale; varying vec3 vC; varying vec3 vWp; varying vec2 vRoot;
void main(){
  vec2 w = wrapXZ(aOff.xy); vec4 dat = dataAt(w);
  float patch_ = smoothstep(0.5, 0.62, vnoise(w*0.06 + 3.0));
  float ok = edgeFade(w)*smoothstep(0.5, 0.7, dat.g)*(1.0 - smoothstep(0.1, 0.4, dat.b))*patch_;
  float sw = sin(uTime*2.3 + w.x*0.45 + w.y*0.3)*0.04;
  vWp = vec3(w.x + sw, dat.r + 0.32 + 0.25*aOff.z, w.y); vRoot = w;
  vC = aOff.w < 0.45 ? vec3(1.0,0.98,0.92) : aOff.w < 0.75 ? vec3(1.0,0.86,0.28) : aOff.w < 0.9 ? vec3(0.98,0.62,0.78) : vec3(0.70,0.62,0.98);
  vec4 mv = viewMatrix*vec4(vWp, 1.0);
  gl_Position = projectionMatrix*mv; gl_PointSize = ok*uScale*(0.10 + 0.08*aOff.z)/max(-mv.z, 0.5);
}`,
    fragmentShader: COMMON + /* glsl */`
varying vec3 vC; varying vec3 vWp; varying vec2 vRoot;
void main(){
  vec2 q = gl_PointCoord - 0.5; float r = length(q);
  float pet = 0.34 + 0.14*cos(atan(q.y, q.x)*5.0);
  if (r > pet) discard;
  vec3 alb = mix(vec3(1.0,0.8,0.2), vC, smoothstep(0.08, 0.12, r));
  float lit = smoothstep(0.0, 0.10, uSunDir.y - 0.10)*bakedShade(vRoot)*treeShadow(vRoot)*charShadowMap(vWp)*cloudShadow(vRoot);
  gl_FragColor = vec4(applyFog(lightMix(alb, lit), vWp), 0.0);
}`,
  }));
  flowers.frustumCulled = false; scene.add(flowers);

  const MN = 420, mo = new Float32Array(MN * 4);
  for (let i = 0; i < MN; i++) { mo[i * 4] = R3() * TILE; mo[i * 4 + 1] = R3() * TILE; mo[i * 4 + 2] = R3(); mo[i * 4 + 3] = R3(); }
  const mg = new THREE.BufferGeometry();
  mg.setAttribute('position', new THREE.BufferAttribute(new Float32Array(MN * 3), 3)); mg.setAttribute('aOff', new THREE.BufferAttribute(mo, 4));
  var motes = new THREE.Points(mg, new THREE.ShaderMaterial({
    uniforms: { ...U, uCam, uScale: { value: 600 } }, transparent: true, depthWrite: false,
    vertexShader: COMMON + GRASS_VS_HEAD + /* glsl */`
attribute vec4 aOff; uniform float uScale; varying float vA; varying float vPh;
void main(){
  float t = uTime*(0.5 + 0.5*aOff.w);
  vec2 w = wrapXZ(aOff.xy + vec2(t*mix(1.3, 0.15, uNight), t*mix(0.5, 0.1, uNight)) + 1.5*vec2(sin(t*0.7 + aOff.z*9.0), cos(t*0.6 + aOff.w*7.0)));
  vec4 dat = dataAt(w);
  float y = max(dat.r, 0.0) + 0.4 + 5.0*aOff.z*mix(1.0, 0.45, uNight) + 0.5*sin(t*0.9 + aOff.w*20.0);
  vec4 mv = viewMatrix*vec4(w.x, y, w.y, 1.0);
  vA = edgeFade(w); vPh = 0.5 + 0.5*sin(uTime*2.5 + aOff.z*40.0);
  gl_Position = projectionMatrix*mv; gl_PointSize = uScale*mix(0.045, 0.16, uNight)/max(-mv.z, 0.5);
}`,
    fragmentShader: /* glsl */`
uniform float uNight; varying float vA; varying float vPh;
void main(){
  float r = length(gl_PointCoord - 0.5); if (r > 0.5) discard;
  vec3 day = vec3(1.0, 1.0, 0.94), night = vec3(0.86, 1.0, 0.45);
  float a = mix(smoothstep(0.5, 0.3, r)*0.85, smoothstep(0.5, 0.0, r)*vPh*1.6, uNight);
  gl_FragColor = vec4(mix(day, night*1.5, uNight), a*vA);
}`,
  }));
  motes.frustumCulled = false; motes.renderOrder = 5; scene.add(motes);
}

/* ------------------------------------------------------------------ water with a planar reflection */
const reflRT = new THREE.WebGLRenderTarget(4, 4, { minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter });
const uReflMat = { value: new THREE.Matrix4() };
const water = new THREE.Mesh(new THREE.PlaneGeometry(2 * HALF, 2 * HALF).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({
  uniforms: { ...U, uRefl: { value: reflRT.texture }, uReflMat },
  vertexShader: `varying vec3 vWp; void main(){ vWp = position; gl_Position = projectionMatrix*viewMatrix*vec4(position,1.0); }`,
  fragmentShader: COMMON + /* glsl */`
uniform sampler2D uRefl; uniform mat4 uReflMat; uniform vec4 uRip[12]; varying vec3 vWp;
void main(){
  vec2 p = vWp.xz; vec4 dat = dataAt(p);
  float depth = -dat.r; if (depth < -0.3) discard;
  vec3 V = normalize(cameraPosition - vWp); float dist = distance(cameraPosition, vWp);
  vec2 dn = vec2(vnoise(p*0.55 + vec2(uTime*0.25, uTime*0.11)), vnoise(p*0.55 + vec2(7.3 - uTime*0.19, 3.1 + uTime*0.14))) - 0.5;
  dn += 0.5*(vec2(vnoise(p*1.9 + uTime*0.4), vnoise(p*1.9 + 5.0 - uTime*0.35)) - 0.5);
  // ring waves from footsteps and impacts: a travelling wave packet that bends the reflection, with a cel foam crest
  float crest = 0.0;
  for (int i = 0; i < 12; i++) {
    vec4 r = uRip[i]; float age = uFxT - r.z;
    if (r.w <= 0.0 || age < 0.0) continue;
    vec2 dv = p - r.xy; float d = length(dv), x = d - age*2.6 - 0.15;
    float env = exp(-x*x*1.6)*exp(-age*0.9)*r.w, w = sin(x*7.0)*env;
    dn += dv/(d + 1e-3)*w*0.45;
    crest = max(crest, smoothstep(0.32, 0.4, w + (vnoise(p*3.0 + r.z)*0.2 - 0.1)));
  }
  vec4 rc = uReflMat*vec4(vWp, 1.0);
  vec2 ruv = clamp(rc.xy/rc.w + dn*vec2(0.012, 0.030)/(1.0 + dist*0.012), 0.002, 0.998);
  vec3 refl = texture2D(uRefl, ruv).rgb;
  float fres = mix(0.42, 1.0, pow(1.0 - max(V.y, 0.0), 2.4));
  vec3 body = mix(vec3(0.50,0.74,0.60), vec3(0.09,0.34,0.50), smoothstep(0.0, 1.3, depth));
  float csh = charShadowMap(vWp);
  body = lightMix(body, (0.55 + 0.45*cloudShadow(p))*mix(0.55, 1.0, csh));
  vec3 col = mix(body, refl*vec3(0.93,0.97,1.0) + vec3(0.0,0.012,0.03), fres);
  // painted ripple strokes and sun glints
  float rip = vnoise(vec2(p.x*0.35 + uTime*0.05, p.y*1.3 - uTime*0.12) + dn*0.8);
  col += vec3(0.10,0.12,0.13)*smoothstep(0.74, 0.78, rip)*(0.35 + 0.65*fres)*(1.0 - uNight*0.6);
  col -= vec3(0.05,0.04,0.02)*smoothstep(0.24, 0.20, rip);
  vec3 H = normalize(uSunDir + V); float sp = pow(max(H.y + dn.x*0.05, 0.0), 220.0);
  col += uSunCol*step(0.75, vnoise(p*3.0 + uTime*1.2))*smoothstep(0.35, 0.6, sp)*0.9*csh;
  col *= mix(0.8, 1.0, csh);
  // soft shoreline lap
  col = mix(col, mix(uShCol, uSunCol, 0.85)*vec3(0.92, 0.97, 1.0), crest*0.8);
  float lap = smoothstep(0.16, 0.0, depth - 0.05 - 0.05*sin(uTime*1.3 + (dn.x + dn.y)*9.0));
  col = mix(col, mix(uSunCol, vec3(1.0), 0.5)*mix(uShCol, vec3(1.0), 0.75), lap*0.75);
  gl_FragColor = vec4(applyFog(col, vWp), 0.0);
}`,
}));
scene.add(water);

/* ------------------------------------------------------------------ post: bloom, ink lines, paper */
// HDR where the GPU allows it, so energy cores can go far past white and bloom like light
const HDR = renderer.capabilities.isWebGL2 && !!renderer.extensions.get('EXT_color_buffer_float');
const RT = { minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, type: HDR ? THREE.HalfFloatType : THREE.UnsignedByteType };
const depthTex = new THREE.DepthTexture(4, 4);
const sceneRT = new THREE.WebGLRenderTarget(4, 4, { ...RT, samples: 4, depthTexture: depthTex });
const bloomA = new THREE.WebGLRenderTarget(4, 4, RT), bloomB = new THREE.WebGLRenderTarget(4, 4, RT);
const bloomC = new THREE.WebGLRenderTarget(4, 4, RT), bloomD = new THREE.WebGLRenderTarget(4, 4, RT);
const fsScene = new THREE.Scene(), fsCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
const fsMesh = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)); fsMesh.frustumCulled = false; fsScene.add(fsMesh);
const FS_VS = `varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }`;
const brightMat = new THREE.ShaderMaterial({ uniforms: { t: { value: null }, uK: { value: HDR ? new THREE.Vector2(0.82, 1.5) : new THREE.Vector2(0.72, 1.0) } }, vertexShader: FS_VS, depthTest: false,
  fragmentShader: `uniform sampler2D t; uniform vec2 uK; varying vec2 vUv; void main(){ vec3 c = min(texture2D(t, vUv).rgb, vec3(6.0)); float l = dot(c, vec3(0.3,0.59,0.11)); gl_FragColor = vec4(c*smoothstep(uK.x, uK.y, l), 1.0); }` });
const blurMat = new THREE.ShaderMaterial({ uniforms: { t: { value: null }, d: { value: new THREE.Vector2() } }, vertexShader: FS_VS, depthTest: false,
  fragmentShader: `uniform sampler2D t; uniform vec2 d; varying vec2 vUv; void main(){ vec3 c = texture2D(t, vUv).rgb*0.227;
  c += (texture2D(t, vUv + d*1.38).rgb + texture2D(t, vUv - d*1.38).rgb)*0.316; c += (texture2D(t, vUv + d*3.23).rgb + texture2D(t, vUv - d*3.23).rgb)*0.070; gl_FragColor = vec4(c, 1.0); }` });
/* The compositor: everything an anime studio does in After Effects after the cels are painted.
   ink lines → depth of field → bloom (two levels) + god rays → highlight roll-off + grade →
   impact frames → speed lines → screen shockwaves → flash → paper grain, vignette, letterbox. */
const finalMat = new THREE.ShaderMaterial({
  uniforms: {
    tColor: { value: null }, tDepth: { value: depthTex }, tBloom: { value: null }, tBloom2: { value: null },
    uPx: { value: new THREE.Vector2() }, uNear: { value: 0.3 }, uFar: { value: 7000 }, uLines: { value: 1 }, uThick: { value: 1 }, uNight: U.uNight,
    uAspect: { value: 1 }, uTime: { value: 0 },
    uImpact: { value: 0 }, uImpactMode: { value: 0 }, uImpactDepth: { value: 10 },
    uSpeed: { value: 0 }, uSpeedMode: { value: 0 }, uSpeedDir: { value: new THREE.Vector2(1, 0) }, uFocus: { value: new THREE.Vector2(0.5, 0.5) },
    uZoom: { value: 0 }, uCA: { value: 0 }, uLetter: { value: 0 }, uFlash: { value: new THREE.Vector4(1, 1, 1, 0) },
    uShock: { value: [new THREE.Vector4(), new THREE.Vector4(), new THREE.Vector4()] },
    uDof: { value: new THREE.Vector3(1, 1, 0) }, uRays: { value: new THREE.Vector3(0.5, 0.5, 0) }, uRayCol: { value: new THREE.Vector3(1, 1, 1) },
    uGrade: { value: new THREE.Vector4(1, 1, 0, 0) },
  },
  vertexShader: FS_VS, depthTest: false,
  fragmentShader: /* glsl */`
precision highp float; precision highp sampler2D;
uniform sampler2D tColor, tDepth, tBloom, tBloom2;
uniform vec2 uPx, uSpeedDir, uFocus;
uniform float uNear, uFar, uLines, uThick, uNight, uAspect, uTime, uImpact, uImpactMode, uImpactDepth, uSpeed, uSpeedMode, uZoom, uCA, uLetter;
uniform vec4 uFlash, uShock[3], uGrade;
uniform vec3 uDof, uRays, uRayCol;
varying vec2 vUv;
float lin(float d){ return uNear*uFar/(uFar - d*(uFar - uNear)); }
float h21(vec2 p){ p = fract(p*vec2(123.34, 456.21)); p += dot(p, p+45.32); return fract(p.x*p.y); }
float maxc(vec3 c){ return max(c.r, max(c.g, c.b)); }
void main(){
  // ---- lens: zoom punch toward the focus point, then screen-space shockwaves bend the image
  vec2 uv = uFocus + (vUv - uFocus)*(1.0 - uZoom);
  float ringGlow = 0.0;
  for (int i = 0; i < 3; i++) {
    vec4 s = uShock[i]; if (s.w <= 0.0) continue;
    vec2 d = uv - s.xy; d.x *= uAspect; float r = length(d), x = r - s.z;
    float band = exp(-x*x/0.0012)*s.w;
    uv -= (d/(r + 1e-4))/vec2(uAspect, 1.0)*band*0.028*sign(x + 1e-4);
    ringGlow += band;
  }
  // ---- colour, with chromatic aberration growing toward the frame edge
  vec4 c = texture2D(tColor, uv);
  if (uCA > 0.0) { vec2 o = (uv - 0.5)*uCA*2.0; c.r = texture2D(tColor, uv + o).r; c.b = texture2D(tColor, uv - o).b; }
  float zc = lin(texture2D(tDepth, uv).x);
  // ---- depth of field (golden-angle disc gather) for close-ups
  float coc = 0.0;
  if (uDof.z > 0.0) {
    coc = clamp((abs(zc - uDof.x) - uDof.y*0.5)/(uDof.y*2.0 + 1e-3), 0.0, 1.0);
    if (coc > 0.02) {
      vec3 acc = c.rgb; float wsum = 1.0;
      for (int i = 1; i < 24; i++) {
        float fi = float(i), r = sqrt(fi/24.0)*coc*uDof.z, a = fi*2.39996;
        vec2 suv = uv + vec2(cos(a), sin(a))*r*uPx;
        float zs = lin(texture2D(tDepth, suv).x);
        float w = clamp((abs(zs - uDof.x) - uDof.y*0.5)/(uDof.y*2.0 + 1e-3), 0.0, 1.0) + 0.05;   // sharp neighbours don't bleed into blur
        acc += texture2D(tColor, suv).rgb*w; wsum += w;
      }
      c.rgb = acc/wsum;
    }
  }
  // ---- ink lines from depth discontinuities (terrain only; characters carry their own hull outline)
  vec2 o = uPx*uThick;
  vec2 u1 = uv + vec2(o.x, 0.0), u2 = uv - vec2(o.x, 0.0), u3 = uv + vec2(0.0, o.y), u4 = uv - vec2(0.0, o.y);
  float dc = texture2D(tDepth, uv).x, d1 = texture2D(tDepth, u1).x, d2 = texture2D(tDepth, u2).x, d3 = texture2D(tDepth, u3).x, d4 = texture2D(tDepth, u4).x;
  float lap = abs(d1 + d2 - 2.0*dc) + abs(d3 + d4 - 2.0*dc);
  float dm = dc, am = c.a;
  if (d1 < dm) { dm = d1; am = texture2D(tColor, u1).a; }
  if (d2 < dm) { dm = d2; am = texture2D(tColor, u2).a; }
  if (d3 < dm) { dm = d3; am = texture2D(tColor, u3).a; }
  if (d4 < dm) { dm = d4; am = texture2D(tColor, u4).a; }
  float z = lin(dm);
  float e = smoothstep(0.07, 0.2, lap*z/uNear)*smoothstep(0.8, 0.97, am);
  e *= mix(0.85, 0.45, smoothstep(120.0, 900.0, z))*uLines*(1.0 - coc);
  vec3 col = c.rgb;
  col = mix(col, col*0.30 + vec3(0.02, 0.03, 0.09), e);
  // ---- light: two bloom levels, god rays, then a soft shoulder so energy burns to white instead of clipping
  vec3 bl = texture2D(tBloom, uv).rgb*0.5 + texture2D(tBloom2, uv).rgb*0.35;
  if (uRays.z > 0.0) {
    vec2 dl = (uRays.xy - uv)/32.0, su = uv; vec3 ra = vec3(0.0); float dec = 1.0;
    for (int i = 0; i < 32; i++) { su += dl; ra += texture2D(tBloom2, su).rgb*dec; dec *= 0.94; }
    bl += ra/32.0*uRayCol*uRays.z*1.4;
  }
  col += bl*max(1.0 - 0.45*col, 0.3);
  col += vec3(0.8, 0.9, 1.0)*ringGlow*0.12;
  col = mix(col, vec3(maxc(col)), smoothstep(2.0, 6.0, maxc(col))*0.5);
  vec3 over = max(col - 0.9, 0.0); col = min(col, 0.9) + over/(1.0 + over/0.12);
  float l = dot(col, vec3(0.3, 0.59, 0.11));
  col = mix(vec3(l), col, 1.10*uGrade.x);
  col = (col - 0.5)*uGrade.y + 0.5;
  col = clamp(col, 0.0, 1.0);
  col = col*col*(3.0 - 2.0*col)*0.25 + col*0.75;
  vec3 ink = vec3(0.04, 0.035, 0.08), paperC = vec3(0.98, 0.95, 0.88);
  // ---- impact frames: two-tone stills that flash for a frame or two at the moment of contact
  vec3 lineCol = vec3(1.0);
  if (uImpact > 0.5) {
    float ch = (1.0 - smoothstep(0.1, 0.16, abs(c.a - 0.5))) + (1.0 - smoothstep(0.015, 0.03, abs(c.a - 0.95)));
    ch = clamp(ch, 0.0, 1.0)*(1.0 - smoothstep(uImpactDepth, uImpactDepth*1.6, zc));
    float hot = smoothstep(2.2, 4.5, maxc(c.rgb));                // only true energy cores burn through
    float lum = dot(col, vec3(0.3, 0.59, 0.11));
    if (uImpactMode < 0.5) { col = mix(paperC, ink, max(ch, e)); col = mix(col, paperC, hot); lineCol = ink; }
    else if (uImpactMode < 1.5) { col = vec3(smoothstep(0.62, 0.38, lum)); col = mix(col, vec3(1.0), ch); col = mix(col, ink, hot); lineCol = vec3(1.0); }
    else { col = mix(vec3(0.78, 0.04, 0.07), vec3(1.0, 0.72, 0.55), smoothstep(0.6, 0.9, lum)*0.8); col = mix(col, ink, max(ch, e)); col = mix(col, vec3(1.0, 0.97, 0.9), hot); lineCol = ink; }
  }
  // ---- speed lines: radial concentration lines or parallel streaks, redrawn on twos
  if (uSpeed > 0.0) {
    float fr = floor(uTime*12.0);
    vec2 d = vUv - uFocus; d.x *= uAspect;
    float m = 0.0;
    if (uSpeedMode < 0.5) {
      float r = length(d), a = atan(d.y, d.x)/6.2832 + 0.5, cells = 150.0;
      float id = floor(a*cells), n = h21(vec2(id, fr)), f = abs(fract(a*cells) - 0.5);
      float r0 = mix(0.85, 0.2, uSpeed) + n*0.25;
      m = step(1.0 - 0.45*uSpeed, n)*(1.0 - smoothstep(0.08, 0.2 + 0.25*n, f))*smoothstep(r0, r0 + 0.25, r);
    } else {
      vec2 dir = normalize(uSpeedDir*vec2(uAspect, 1.0)), nrm = vec2(-dir.y, dir.x);
      float ac = dot(d, nrm), al = dot(d, dir), id = floor(ac*110.0), n = h21(vec2(id, fr));
      float seg = fract(al*0.9 + n*7.31 + fr*0.137);
      m = step(1.0 - 0.32*uSpeed, n)*(1.0 - smoothstep(0.1, 0.32, abs(fract(ac*110.0) - 0.5)))*smoothstep(0.0, 0.15, seg)*(1.0 - smoothstep(0.35, 0.6, seg));
      m *= smoothstep(0.05, 0.25, abs(ac));
    }
    col = mix(col, lineCol, m*0.85);
  }
  // ---- flash frames
  col = mix(col, uFlash.rgb, clamp(uFlash.w, 0.0, 1.0));
  // ---- paper grain + vignette
  vec2 px = vUv/uPx;
  float paper = h21(floor(px*0.75)) - 0.5 + 0.6*(h21(floor(px*0.21) + 9.0) - 0.5);
  col *= 1.0 + paper*0.035;
  vec2 q = vUv - 0.5; col *= 1.0 - 0.34*pow(length(q)*1.22, 3.0);
  // ---- cinema letterbox (2.39:1)
  float bar = min(max(0.0, (1.0 - uAspect/2.39)*0.5), 0.12)*uLetter;
  col = mix(col, vec3(0.0), step(vUv.y, bar) + step(1.0 - bar, vUv.y));
  gl_FragColor = vec4(col, 1.0);
}`,
});
function pass(mat, target) { fsMesh.material = mat; renderer.setRenderTarget(target); renderer.render(fsScene, fsCam); }

function resize() {
  const w = Math.max(canvas.clientWidth, 2), h = Math.max(canvas.clientHeight, 2);
  renderer.setPixelRatio(pixelRatio); renderer.setSize(w, h, false);
  const W = Math.floor(w * pixelRatio), H = Math.floor(h * pixelRatio);
  sceneRT.setSize(W, H); reflRT.setSize(W >> 1, H >> 1); bloomA.setSize(W >> 2, H >> 2); bloomB.setSize(W >> 2, H >> 2); bloomC.setSize(W >> 3, H >> 3); bloomD.setSize(W >> 3, H >> 3);
  finalMat.uniforms.uAspect.value = w / h;
  camera.aspect = mirrorCam.aspect = w / h; camera.fov = mirrorCam.fov = w < h ? 74 : 58;
  camera.updateProjectionMatrix(); mirrorCam.updateProjectionMatrix();
  finalMat.uniforms.uPx.value.set(1 / W, 1 / H); finalMat.uniforms.uThick.value = Math.max(1, pixelRatio * 0.9);
  flowers.material.uniforms.uScale.value = motes.material.uniforms.uScale.value = H / (2 * Math.tan(camera.fov * Math.PI / 360));
}
window.addEventListener('resize', resize);

/* ------------------------------------------------------------------ light moods (re-bakes the long shadows) */
const MOODS = {
  day:   { sun: [-0.55, 0.66, 0.42], sunCol: [1.10, 1.05, 0.94], sh: [0.50, 0.58, 0.86], skyZ: [0.13, 0.36, 0.80], skyH: [0.62, 0.83, 0.97], fog: [0.66, 0.80, 0.95], fogD: 0.00065, cl: [1, 1, 1], cm: [0.86, 0.90, 0.97], cs: [0.58, 0.66, 0.84], night: 0 },
  dusk:  { sun: [-0.74, 0.25, 0.52], sunCol: [1.32, 0.92, 0.62], sh: [0.47, 0.40, 0.70], skyZ: [0.20, 0.25, 0.62], skyH: [1.00, 0.68, 0.48], fog: [0.92, 0.66, 0.62], fogD: 0.00085, cl: [1.0, 0.84, 0.66], cm: [0.95, 0.62, 0.58], cs: [0.52, 0.40, 0.66], night: 0 },
  night: { sun: [0.42, 0.58, 0.40], sunCol: [0.27, 0.40, 0.70], sh: [0.07, 0.11, 0.27], skyZ: [0.02, 0.04, 0.15], skyH: [0.10, 0.19, 0.40], fog: [0.08, 0.13, 0.29], fogD: 0.00085, cl: [0.50, 0.58, 0.82], cm: [0.24, 0.30, 0.54], cs: [0.10, 0.13, 0.29], night: 1 },
};
let mood = 'day';
// the fight dims sun and sky while power gathers; grade scales copies of the mood's colors
function applyGrade({ sun: ks = 1, sky: kk = 1, sat = 1, contrast = 1 } = {}) {
  const m = MOODS[mood], sc = (u, a, k) => u.value.set(a[0] * k, a[1] * k, a[2] * k);
  sc(U.uSunCol, m.sunCol, ks); sc(U.uShCol, m.sh, mix(1, ks, 0.5)); sc(U.uSkyZ, m.skyZ, kk); sc(U.uSkyH, m.skyH, kk); sc(U.uFogCol, m.fog, kk);
  sc(U.uCloudLit, m.cl, kk); sc(U.uCloudMid, m.cm, kk); sc(U.uCloudSh, m.cs, kk);
  finalMat.uniforms.uGrade.value.set(sat, contrast, 0, 0);
}
function setMood(name) {
  const m = MOODS[name]; if (!m) return; mood = name;
  sun.set(m.sun[0], m.sun[1], m.sun[2]).normalize();
  U.uSunCol.value.fromArray(m.sunCol); U.uShCol.value.fromArray(m.sh); U.uSkyZ.value.fromArray(m.skyZ); U.uSkyH.value.fromArray(m.skyH); U.uFogCol.value.fromArray(m.fog);
  U.uCloudLit.value.fromArray(m.cl); U.uCloudMid.value.fromArray(m.cm); U.uCloudSh.value.fromArray(m.cs); U.uFogD.value = m.fogD; U.uNight.value = m.night;
  for (let o = 0; o < NG * NG; o++) tMat[o * 4 + 3] = castShadow(tPos[o * 3], tPos[o * 3 + 1], tPos[o * 3 + 2]);
  terrainGeo.attributes.aMat.needsUpdate = true;
  for (let j = 0; j < DW; j++) for (let i = 0; i < DW; i++) shadeArr[j * DW + i] = 255 * tMat[((j + NOUT) * NG + i + NOUT) * 4 + 3];
  shadeTex.needsUpdate = true;
  for (let o = 0; o < MNX * MNZ; o++) if (mAtt[o * 2] > 0) mAtt[o * 2 + 1] = castShadow(mPos[o * 3], mPos[o * 3 + 1] + 2, mPos[o * 3 + 2]);
  peakGeo.attributes.aRock.needsUpdate = true;
  for (const [list, mesh] of [[nearTrees, nearMesh], [farTrees, farMesh]]) {
    const a = mesh.geometry.attributes.aInst;
    list.forEach((t, i) => { a.array[i * 4 + 1] = sstep(0.3, 0.6, castShadow(t.x, t.y + TREE_H * t.s * 0.6, t.z)); });
    a.needsUpdate = true;
  }
  // tree + boulder shadows painted top-down, thresholded in the shaders for a crisp cel edge
  const C = shCanvas.width, k = C / (2 * HALF), hx = Math.hypot(sun.x, sun.z), sx = -sun.x / hx, sz = -sun.z / hx, stretch = Math.min(hx / sun.y, 5.5);
  shCtx.fillStyle = '#fff'; shCtx.fillRect(0, 0, C, C); shCtx.fillStyle = '#000';
  const P = (x, z) => [(x + HALF) * k, (z + HALF) * k];
  for (const t of nearTrees) {
    const H = TREE_H * t.s, Rr = TREE_R * t.s * t.w, len = H * stretch, [bx, bz] = P(t.x, t.z);
    shCtx.beginPath(); shCtx.arc(bx, bz, Rr * 0.75 * k, 0, 6.283); shCtx.fill();
    for (let i = 0; i < 4; i++) {
      const f0 = 0.1 + i * 0.2, w = Rr * (1 - i * 0.2), c0 = P(t.x + sx * len * f0, t.z + sz * len * f0), c1 = P(t.x + sx * len * (f0 + 0.42), t.z + sz * len * (f0 + 0.42));
      shCtx.beginPath(); shCtx.moveTo(c0[0] - sz * w * k, c0[1] + sx * w * k); shCtx.lineTo(c1[0], c1[1]); shCtx.lineTo(c0[0] + sz * w * k, c0[1] - sx * w * k); shCtx.closePath(); shCtx.fill();
    }
  }
  for (const r of rocks) { const [bx, bz] = P(r.x + sx * r.s * 0.5 * stretch * 0.5, r.z + sz * r.s * 0.5 * stretch * 0.5); shCtx.beginPath(); shCtx.ellipse(bx, bz, r.s * (0.8 + 0.3 * stretch) * k, r.s * 0.8 * k, Math.atan2(sz, sx), 0, 6.283); shCtx.fill(); }
  treeShTex.needsUpdate = true;
}

/* ------------------------------------------------------------------ hero + controls */
let grassHidden = false;
let fightOn = false, fightT = 0, playing = false, soundOn = true, lastInfo = null, calloutKey = '';
const reduceMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
const hero = { x: 0, z: -6.5, y: 0, vx: 0, vz: 0, vy: 0, facing: Math.PI, speed: 0, phase: 0, air: 0, onGround: true };
hero.y = meshHeight(hero.x, hero.z);
const rig = window.buildHero({ U, COMMON, scene, groundAt: meshHeight });
// the rival waits out on the lake, standing on the water, arms crossed
const rivalRig = window.buildHero({ U, COMMON, scene, groundAt: meshHeight, style: 'rival' });
const RIVAL_HOME = { x: 8 + 0.588 * 13, z: -35 - 0.809 * 13, facing: Math.atan2(-0.588, 0.809) };
const rival = { x: RIVAL_HOME.x, y: 0, z: RIVAL_HOME.z, facing: RIVAL_HOME.facing, speed: 0, phase: 0, air: 0, act: { a: 'cross' }, wind: 0.2 };
let rivalRipple = 0;
// a chestnut horse and a red retriever roam the meadow; C switches who you play
function treePush(x, z, rad) {
  const gx = Math.floor(x / CS), gz = Math.floor(z / CS);
  for (let i = gx - 1; i <= gx + 1; i++) for (let j = gz - 1; j <= gz + 1; j++) {
    const c = COLL.get(i + ',' + j); if (!c) continue;
    for (let q = 0; q < c.length; q += 3) { const d = Math.hypot(x - c[q], z - c[q + 1]), r = c[q + 2] + rad - 0.3; if (d < r && d > 1e-4) { x = c[q] + (x - c[q]) / d * r; z = c[q + 1] + (z - c[q + 1]) / d * r; } }
  }
  return [x, z];
}
function walkableAt(x, z) {
  const h = meshHeight(x, z); if (h < 0.1 || Math.hypot(x, z) > 300) return false;
  return Math.abs(meshHeight(x + 1, z) - h) + Math.abs(meshHeight(x, z + 1) - h) < 0.75;
}
const animals = window.buildAnimals({ U, COMMON, scene, groundAt: meshHeight, walkable: walkableAt, pushOut: treePush });
const PLAYABLE = ['hero', 'horse', 'dog'], PLAY_NAMES = { hero: 'Shinobi', horse: 'Horse', dog: 'Dog' };
let control = 'hero';
(function spawnAnimals() {             // somewhere open and dry, in front of the opening camera
  const want = [[-3.5, -13.5], [-6, -11], [4, -13], [-8, -6], [6, -4], [-4, 2]];
  let at = want.find(([x, z]) => walkableAt(x, z) && walkableAt(x + 2, z) && walkableAt(x - 2, z)) || [-4, 2];
  animals.place('horse', at[0], at[1], 1.2); animals.place('dog', at[0] + 1.4, at[1] + 1.2, 0.6); animals.setHome(at[0], at[1] - 4, 38);
})();
function rivalIdle(dt, time) {
  const dx = hero.x - rival.x, dz = hero.z - rival.z, near = Math.hypot(dx, dz) < 30;
  let da = (near ? Math.atan2(dx, dz) : RIVAL_HOME.facing) - rival.facing; da = Math.atan2(Math.sin(da), Math.cos(da));
  if (!rival.homeLock) rival.facing += da * Math.min(1, dt * 2);
  rival.look = rival.lookLock || (near ? { x: hero.x, y: hero.y + 1.55, z: hero.z } : null);   // he watches you come
  rival.expr = rival.exprLock || (near && Math.hypot(dx, dz) < 9 ? 'smirk' : 'calm');
  rivalRig.update(rival, dt, time);
  if (time - rivalRipple > 1.7) { rivalRipple = time; fxs.ripple(time, rival.x, rival.z, 0.5); }
  fxs.prune(time);
}
const fxs = window.createFX({ U, COMMON, scene });
const sfx = window.createSFX();
const cam = { yaw: -0.13, pitch: -0.2, dist: 3.9, tx: hero.x, ty: hero.y, tz: hero.z, first: false, free: null, bob: 0 };
const keys = new Set();
let entered = false, dragging = false, lastX = 0, lastY = 0, wantJump = false;
const look = (dx, dy, k) => { cam.yaw -= dx * k; cam.pitch = clamp(cam.pitch - dy * k, -1.2, cam.first ? 1.3 : 0.55); };
function setControl(who) {
  control = PLAYABLE.includes(who) ? who : 'hero';
  cam.dist = control === 'horse' ? 6.2 : control === 'dog' ? 2.8 : 3.9;
  rig.setVisible(!(cam.first && control === 'hero'));
  const b = $('#play'); if (b) { b.textContent = PLAY_NAMES[control]; b.setAttribute('aria-label', 'Playing as ' + PLAY_NAMES[control] + '. Press to switch'); }
}
const setView = (first) => { cam.first = first; cam.pitch = clamp(cam.pitch, -1.2, first ? 1.3 : 0.55); rig.setVisible(!(first && control === 'hero')); const b = $('#view'); if (b) b.setAttribute('aria-pressed', first ? 'true' : 'false'); };
window.addEventListener('keydown', (e) => {
  if (e.target.tagName === 'BUTTON' && (e.code === 'Space' || e.code === 'Enter')) return;
  if (e.code === 'Space' && !e.repeat) wantJump = true;
  keys.add(e.code); if (['ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'Space'].includes(e.code)) e.preventDefault();
  if (e.code === 'KeyH') document.body.classList.toggle('clean'); if (e.code === 'KeyV' && !e.repeat) setView(!cam.first);
  if (e.code === 'KeyC' && !e.repeat && !fightOn) setControl(PLAYABLE[(PLAYABLE.indexOf(control) + 1) % PLAYABLE.length]);
  if (fightOn) {
    if (e.code === 'Space' && !e.repeat) { wantJump = false; playing ? pause() : play(); }
    if (e.code === 'Escape') exitFight();
    if (e.code === 'ArrowRight' || e.code === 'ArrowLeft') { pause(); seek(fightT + (e.code === 'ArrowRight' ? 1 : -1) / 24); }
  } else if (e.code === 'KeyF' && !e.repeat) enterFight();
});
window.addEventListener('keyup', (e) => keys.delete(e.code));
window.addEventListener('blur', () => keys.clear());
canvas.addEventListener('mousedown', (e) => { if (!entered) return; dragging = true; lastX = e.clientX; lastY = e.clientY; document.body.classList.add('drag'); });
window.addEventListener('mouseup', () => { dragging = false; document.body.classList.remove('drag'); });
window.addEventListener('mousemove', (e) => { if (!dragging) return; look(e.clientX - lastX, e.clientY - lastY, 0.0042); lastX = e.clientX; lastY = e.clientY; });
canvas.addEventListener('wheel', (e) => { if (!entered) return; cam.dist = clamp(cam.dist * (e.deltaY > 0 ? 1.1 : 0.9), 2.2, 11); e.preventDefault(); }, { passive: false });
const touch = { move: null, look: null, mx: 0, mz: 0 };
canvas.addEventListener('touchstart', (e) => { if (!entered) return; for (const t of e.changedTouches) { if (t.clientX < window.innerWidth * 0.45 && !touch.move) touch.move = { id: t.identifier, x: t.clientX, y: t.clientY }; else if (!touch.look) touch.look = { id: t.identifier, x: t.clientX, y: t.clientY }; } e.preventDefault(); }, { passive: false });
canvas.addEventListener('touchmove', (e) => {
  for (const t of e.changedTouches) {
    if (touch.move && t.identifier === touch.move.id) { touch.mx = clamp((t.clientX - touch.move.x) / 55, -1.7, 1.7); touch.mz = clamp((t.clientY - touch.move.y) / 55, -1.7, 1.7); }
    if (touch.look && t.identifier === touch.look.id) { look(t.clientX - touch.look.x, t.clientY - touch.look.y, 0.005); touch.look.x = t.clientX; touch.look.y = t.clientY; }
  } e.preventDefault();
}, { passive: false });
const touchEnd = (e) => { for (const t of e.changedTouches) { if (touch.move && t.identifier === touch.move.id) { touch.move = null; touch.mx = touch.mz = 0; } if (touch.look && t.identifier === touch.look.id) touch.look = null; } };
canvas.addEventListener('touchend', touchEnd); canvas.addEventListener('touchcancel', touchEnd);

const WALK = 3.2, RUN = 8.6;
function step(dt, time) {
  if (!entered && !reduceMotion && !cam.free) cam.yaw = -0.13 + 0.16 * Math.sin(time * 0.13);
  let f = 0, s = 0;
  if (entered) {
    if (keys.has('KeyW') || keys.has('ArrowUp')) f += 1; if (keys.has('KeyS') || keys.has('ArrowDown')) f -= 1;
    if (keys.has('KeyD')) s += 1; if (keys.has('KeyA')) s -= 1;
    if (keys.has('ArrowLeft') || keys.has('KeyQ')) cam.yaw += dt * 1.7; if (keys.has('ArrowRight') || keys.has('KeyE')) cam.yaw -= dt * 1.7;
    f -= touch.mz; s += touch.mx;
  }
  const len = Math.hypot(f, s), sprint = keys.has('ShiftLeft') || keys.has('ShiftRight') || Math.hypot(touch.mx, touch.mz) > 1.35;
  if (len > 1) { f /= len; s /= len; }
  const syA = Math.sin(cam.yaw), cyA = Math.cos(cam.yaw);
  const animalInput = { dx: -syA * f + cyA * s, dz: -cyA * f - syA * s, sprint };
  if (control !== 'hero') { f = 0; s = 0; wantJump = false; }      // the shinobi waits while you play an animal
  const wading = hero.y < -0.05;
  const sp = (sprint ? RUN : WALK) * (wading ? 0.6 : 1);
  const sy = Math.sin(cam.yaw), cy = Math.cos(cam.yaw), k = Math.min(1, dt * (hero.onGround ? 10 : 3));
  hero.vx += ((-sy * f + cy * s) * sp - hero.vx) * k; hero.vz += ((-cy * f - sy * s) * sp - hero.vz) * k;
  let nx = hero.x + hero.vx * dt, nz = hero.z + hero.vz * dt;
  const gx = Math.floor(nx / CS), gz = Math.floor(nz / CS);
  for (let i = gx - 1; i <= gx + 1; i++) for (let j = gz - 1; j <= gz + 1; j++) {
    const c = COLL.get(i + ',' + j); if (!c) continue;
    for (let q = 0; q < c.length; q += 3) { const d = Math.hypot(nx - c[q], nz - c[q + 1]); if (d < c[q + 2] && d > 1e-4) { nx = c[q] + (nx - c[q]) / d * c[q + 2]; nz = c[q + 1] + (nz - c[q + 1]) / d * c[q + 2]; } }
  }
  const r = Math.hypot(nx, nz); if (r > 322) { nx *= 322 / r; nz *= 322 / r; }
  for (const a of animals.list) if (a.visible) {                  // walk around the animals, not through them
    const dx = nx - a.x, dz = nz - a.z, d = Math.hypot(dx, dz), m = a.sp.rad + 0.3;
    if (d < m && d > 1e-4) { nx = a.x + dx / d * m; nz = a.z + dz / d * m; }
  }
  hero.x = nx; hero.z = nz;
  hero.speed = Math.hypot(hero.vx, hero.vz);
  if (hero.speed > 0.3) { let da = Math.atan2(hero.vx, hero.vz) - hero.facing; da = Math.atan2(Math.sin(da), Math.cos(da)); hero.facing += da * Math.min(1, dt * 12); }
  hero.phase += dt * 2 * Math.PI * hero.speed / mix(1.75, 3.3, sstep(4.4, 7.6, hero.speed));
  // jump + ground
  const ground = Math.max(meshHeight(nx, nz), -0.75);
  if (wantJump && hero.onGround && entered) { hero.vy = 5.6; hero.onGround = false; }
  wantJump = false;
  if (hero.onGround) hero.y += (ground - hero.y) * Math.min(1, dt * 14);
  else { hero.vy -= 15 * dt; hero.y += hero.vy * dt; if (hero.y <= ground && hero.vy < 0) { hero.y = ground; hero.vy = 0; hero.onGround = true; } }
  hero.air += ((hero.onGround ? 0 : 1) - hero.air) * Math.min(1, dt * 14);
  const toRival = Math.hypot(rival.x - hero.x, rival.z - hero.z);
  hero.expr = hero.exprLock || (hero.speed > 5 ? 'focus' : toRival < 12 ? 'fierce' : 'calm');
  hero.look = hero.lookLock || (toRival < 20 ? { x: rival.x, y: rival.y + 1.6, z: rival.z } : null);
  rig.update(hero, dt, time);
  animals.update(dt, time, { control: control === 'hero' ? null : control, input: animalInput, hero, heroActive: control === 'hero' && entered });
  const kc = Math.min(1, dt * 9), T = control === 'hero' ? hero : animals.get(control);
  const lift = control === 'horse' ? 0.55 : control === 'dog' ? -0.75 : 0;
  cam.tx += (T.x - cam.tx) * kc; cam.tz += (T.z - cam.tz) * kc; cam.ty += (T.y + lift - cam.ty) * Math.min(1, dt * 6);
  const spd = control === 'hero' ? hero.speed : T.v;
  if (spd > 0.4 && (control !== 'hero' || hero.onGround) && !reduceMotion) cam.bob += dt * spd * 1.6;
}
function placeCamera() {
  const ground = Math.max(meshHeight(hero.x, hero.z), -0.75);
  U.uChar.value.set(hero.x, hero.z, ground, Math.max(hero.y - ground, 0));
  if (cam.free) { camera.position.set(cam.free.x, cam.free.y, cam.free.z); camera.rotation.set(cam.free.pitch, cam.free.yaw, 0); return; }
  if (cam.first) {
    if (control !== 'hero') { animals.eye(control, camera.position); camera.position.y += Math.sin(cam.bob) * 0.02; }
    else camera.position.set(hero.x, hero.y + 1.5 + Math.sin(cam.bob) * 0.03, hero.z);
    camera.rotation.set(cam.pitch, cam.yaw, 0); return;
  }
  const cp = Math.cos(cam.pitch), fx = -Math.sin(cam.yaw) * cp, fy = Math.sin(cam.pitch), fz = -Math.cos(cam.yaw) * cp;
  const ty = cam.ty + 1.2, cx = cam.tx - fx * cam.dist, cz = cam.tz - fz * cam.dist;
  const cy = Math.max(ty - fy * cam.dist, Math.max(meshHeight(cx, cz), 0) + 0.35);
  camera.position.set(cx, cy, cz); camera.lookAt(cam.tx, ty + 0.3, cam.tz);
}

/* ------------------------------------------------------------------ frame */
const fwd = new THREE.Vector3(), upv = new THREE.Vector3(), tgt = new THREE.Vector3();
const bias = new THREE.Matrix4().set(0.5, 0, 0, 0.5, 0, 0.5, 0, 0.5, 0, 0, 0.5, 0.5, 0, 0, 0, 1);
const shCam = new THREE.OrthographicCamera(-SHB, SHB, SHB, -SHB, 0.05, SHD), shDepth = new THREE.MeshBasicMaterial({ colorWrite: false, side: THREE.DoubleSide }), shC = new THREE.Vector3();
shCam.layers.set(1);
const ZERO4 = new THREE.Matrix4().set(0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1);
function renderCharShadows() {
  U.uShOn.value = 1;                                     // by moonlight too
  const casters = [(v) => { rig.chestPos(v); v.y -= 0.25; }, (v) => { rivalRig.chestPos(v); v.y -= 0.25; }, (v) => animals.center('horse', v), (v) => animals.center('dog', v)];
  casters.forEach((at, i) => {
    const key = 'uShM' + i;
    if (i >= 2 && (!animals.visible() || fightOn)) { U[key].value.copy(ZERO4); return; }
    at(shC); const hb = SHBS[i];
    shCam.left = -hb; shCam.right = hb; shCam.top = hb; shCam.bottom = -hb; shCam.updateProjectionMatrix();
    shCam.position.copy(shC).addScaledVector(U.uSunDir.value, SHD * 0.5); shCam.up.set(0, 1, 0); shCam.lookAt(shC); shCam.updateMatrixWorld();
    scene.overrideMaterial = shDepth; renderer.setRenderTarget(shadowRT[i]); renderer.clear(); renderer.render(scene, shCam); scene.overrideMaterial = null;
    U[key].value.copy(bias).multiply(shCam.projectionMatrix).multiply(shCam.matrixWorldInverse);
  });
}
function renderFrame(time) {
  if (fightOn) {
    const info = fight.evaluate(fightT);
    fitFov(); lastInfo = info;
    U.uTime.value = 40 + info.s; U.uFxT.value = info.s; finalMat.uniforms.uTime.value = fightT;
    fxs.update(info.s, camera);
  } else {
    U.uTime.value = time; U.uFxT.value = time;
    placeCamera();
    camera.updateMatrixWorld();
    fxs.update(time, camera);
  }
  camera.updateMatrixWorld();
  uCam.value.set(camera.position.x, camera.position.z);
  // mirrored camera for the lake
  fwd.set(0, 0, -1).applyQuaternion(camera.quaternion); upv.set(0, 1, 0).applyQuaternion(camera.quaternion);
  mirrorCam.position.set(camera.position.x, -camera.position.y, camera.position.z);
  mirrorCam.up.set(upv.x, -upv.y, upv.z);
  mirrorCam.lookAt(tgt.set(camera.position.x + fwd.x, -camera.position.y - fwd.y, camera.position.z + fwd.z));
  mirrorCam.updateMatrixWorld(); mirrorCam.matrixWorldInverse.copy(mirrorCam.matrixWorld).invert();
  uReflMat.value.copy(bias).multiply(mirrorCam.projectionMatrix).multiply(mirrorCam.matrixWorldInverse);
  renderCharShadows();
  U.uClip.value = 1; water.visible = grass.visible = flowers.visible = motes.visible = false; sky.position.copy(mirrorCam.position);
  renderer.setRenderTarget(reflRT); renderer.render(scene, mirrorCam);
  U.uClip.value = 0; water.visible = motes.visible = true; grass.visible = flowers.visible = !grassHidden; sky.position.copy(camera.position);
  renderer.setRenderTarget(sceneRT); renderer.render(scene, camera);
  brightMat.uniforms.t.value = sceneRT.texture; pass(brightMat, bloomA);
  blurMat.uniforms.t.value = bloomA.texture; blurMat.uniforms.d.value.set(1 / bloomA.width, 0); pass(blurMat, bloomB);
  blurMat.uniforms.t.value = bloomB.texture; blurMat.uniforms.d.value.set(0, 1 / bloomA.height); pass(blurMat, bloomA);
  blurMat.uniforms.t.value = bloomA.texture; blurMat.uniforms.d.value.set(2 / bloomA.width, 0); pass(blurMat, bloomB);
  blurMat.uniforms.t.value = bloomB.texture; blurMat.uniforms.d.value.set(0, 2 / bloomA.height); pass(blurMat, bloomA);
  // a wider, softer second level for the halo around big energy
  blurMat.uniforms.t.value = bloomA.texture; blurMat.uniforms.d.value.set(1 / bloomC.width, 0); pass(blurMat, bloomD);
  blurMat.uniforms.t.value = bloomD.texture; blurMat.uniforms.d.value.set(0, 1 / bloomC.height); pass(blurMat, bloomC);
  blurMat.uniforms.t.value = bloomC.texture; blurMat.uniforms.d.value.set(2.5 / bloomC.width, 0); pass(blurMat, bloomD);
  blurMat.uniforms.t.value = bloomD.texture; blurMat.uniforms.d.value.set(0, 2.5 / bloomC.height); pass(blurMat, bloomC);
  finalMat.uniforms.tColor.value = sceneRT.texture; finalMat.uniforms.tBloom.value = bloomA.texture; finalMat.uniforms.tBloom2.value = bloomC.texture; pass(finalMat, null);
}

await stage('Casting light…');
setMood('day');
resize();
rig.reset(hero);
rivalRig.reset(rival);

/* ------------------------------------------------------------------ the duel: a directed fight sequence on the lake */
const fh = {}, fr = {};
const callEl = $('#callout');
function showCallout(c) {
  if (!callEl) return;
  if (!c) { callEl.style.opacity = '0'; calloutKey = ''; return; }
  const key = c.jp + c.kind;
  if (key !== calloutKey) { calloutKey = key; callEl.className = 'callout ' + c.kind; callEl.querySelector('.jp').textContent = c.jp; callEl.querySelector('.en').textContent = c.en; }
  const soft = c.kind === 'title' || c.kind === 'end', inT = soft ? 0.5 : 0.07, outT = soft ? 0.5 : 0.18;
  const a = Math.min(1, c.age / inT, c.left / outT);
  const punch = soft ? 1 + 0.04 * (1 - Math.min(1, c.age / 2.5)) : 1 + 0.55 * Math.exp(-c.age * 16) - 0.04 * Math.min(1, c.age);
  callEl.style.opacity = String(Math.max(0, a));
  callEl.style.transform = `translate(-50%, -50%) scale(${punch.toFixed(4)})`;
}
const fight = window.createFight({ fx: fxs, heroRig: rig, rivalRig, camera, post: finalMat.uniforms, U, groundAt: meshHeight, hero: fh, rival: fr, grade: applyGrade, callout: showCallout });
function fitFov() {             // shots are framed for 16:9; narrower screens widen the lens to keep the action in frame
  if (camera.aspect >= 1.7) return;
  const h = 2 * Math.atan(Math.tan(camera.fov * Math.PI / 360) * 16 / 9);
  camera.fov = Math.min(100, 2 * Math.atan(Math.tan(h / 2) / camera.aspect) * 180 / Math.PI); camera.updateProjectionMatrix();
}
function resetPost() {
  const u = finalMat.uniforms;
  u.uImpact.value = 0; u.uSpeed.value = 0; u.uFlash.value.w = 0; u.uCA.value = 0; u.uZoom.value = 0; u.uLetter.value = 0; u.uDof.value.z = 0; u.uRays.value.z = 0;
  u.uShock.value.forEach((v) => { v.w = 0; });
  applyGrade(); showCallout(null);
}
const fmt = (t) => `${Math.floor(t / 60)}:${(t % 60).toFixed(1).padStart(4, '0')}`;
function syncBar() {
  const sc = $('#fight-scrub'), tm = $('#fight-time'), pb = $('#fight-play');
  if (sc && document.activeElement !== sc) sc.value = String(fightT);
  if (tm) tm.textContent = `${fmt(fightT)} / ${fmt(fight.DURATION)}`;
  if (pb) { pb.textContent = playing ? 'Pause' : (fightT >= fight.DURATION - 0.01 ? 'Replay' : 'Play'); pb.setAttribute('aria-label', pb.textContent + ' fight'); }
}
function play() {
  if (fightT >= fight.DURATION - 0.01) fightT = 0;
  playing = true; if (soundOn) sfx.play(fight.sfx, fightT); syncBar();
}
function pause() { playing = false; sfx.stop(); syncBar(); }
function seek(t) { fightT = clamp(t, 0, fight.DURATION); if (playing && soundOn) sfx.play(fight.sfx, fightT); syncBar(); }
function enterFight({ autoplay = true } = {}) {
  if (fightOn) return;
  fight.build(); fightOn = true; fightT = 0; playing = false; animals.setVisible(false);
  document.body.classList.add('fight', 'entered'); entered = true; $('#fight').setAttribute('aria-pressed', 'true');
  const sc = $('#fight-scrub'); if (sc) sc.max = String(fight.DURATION);
  if (autoplay) play(); syncBar();
}
function exitFight() {
  if (!fightOn) return;
  pause(); fightOn = false; fxs.clear(); resetPost(); animals.setVisible(true);
  document.body.classList.remove('fight'); $('#fight').setAttribute('aria-pressed', 'false');
  rig.setVisible(!cam.first); rivalRig.setVisible(true); rig.reset(hero, clock);
  Object.assign(rival, { x: RIVAL_HOME.x, y: 0, z: RIVAL_HOME.z, facing: RIVAL_HOME.facing }); rivalRig.reset(rival, clock);
  resize();
}

let last = performance.now(), clock = 0, slow = 0, frozen = false;
function loop(now) {
  requestAnimationFrame(loop);
  if (frozen) return;
  const dt = Math.min((now - last) / 1000, 0.1); last = now; clock += dt;
  if (fightOn) {
    if (playing) { fightT += dt; if (fightT >= fight.DURATION) { fightT = fight.DURATION; pause(); } }
    renderFrame(clock); syncBar();
  } else { step(dt, clock); rivalIdle(dt, clock); renderFrame(clock); }
  // quietly drop resolution if the device can't keep up
  slow = dt > 0.04 ? slow + dt : Math.max(0, slow - dt * 0.5);
  if (slow > 2.5 && pixelRatio > 0.7) { pixelRatio = Math.max(0.7, pixelRatio - 0.25); slow = 0; resize(); }
}
requestAnimationFrame(loop);
document.body.classList.add('ready');

/* ------------------------------------------------------------------ UI */
const enter = () => { entered = true; document.body.classList.add('entered'); canvas.focus(); };
$('#enter').addEventListener('click', enter);
document.querySelectorAll('[data-mood]').forEach((b) => b.addEventListener('click', () => {
  document.querySelectorAll('[data-mood]').forEach((o) => o.setAttribute('aria-pressed', o === b ? 'true' : 'false'));
  document.body.classList.add('flash');
  setTimeout(() => { setMood(b.dataset.mood); document.body.classList.remove('flash'); }, 170);
}));
$('#view').addEventListener('click', () => setView(!cam.first));
$('#play').addEventListener('click', () => setControl(PLAYABLE[(PLAYABLE.indexOf(control) + 1) % PLAYABLE.length]));
$('#jump').addEventListener('click', () => { wantJump = true; });
$('#fight').addEventListener('click', () => (fightOn ? exitFight() : enterFight()));
$('#watch').addEventListener('click', () => enterFight());
$('#fight-play').addEventListener('click', () => (playing ? pause() : play()));
$('#fight-exit').addEventListener('click', exitFight);
$('#fight-scrub').addEventListener('input', (e) => { if (playing) pause(); seek(parseFloat(e.target.value)); });
$('#fight-sound').addEventListener('click', (e) => { soundOn = !soundOn; e.currentTarget.setAttribute('aria-pressed', soundOn ? 'true' : 'false'); if (!soundOn) sfx.stop(); else if (playing) sfx.play(fight.sfx, fightT); });
const setLook = (look) => { const real = look !== 'anime'; U.uCharReal.value = real ? 1 : 0; const b = $('#look'); if (b) { b.setAttribute('aria-pressed', real ? 'true' : 'false'); b.textContent = real ? 'Realistic' : 'Anime'; } };
$('#look').addEventListener('click', () => setLook(U.uCharReal.value > 0.5 ? 'anime' : 'real'));
$('#lines').addEventListener('click', (e) => { const on = e.currentTarget.getAttribute('aria-pressed') !== 'true'; e.currentTarget.setAttribute('aria-pressed', on ? 'true' : 'false'); finalMat.uniforms.uLines.value = on ? 1 : 0; });

/* frame-exact hooks so a renderer (Remotion, Playwright) can drive shots from this world */
window.animeWorld = {
  setMood, moods: Object.keys(MOODS), setLook,
  freeze(v = true) { frozen = v; last = performance.now(); },
  // free camera for shots; setCamera(null) hands it back to the follow camera
  setCamera(c) { if (!c) { cam.free = null; return; } const { x = camera.position.x, z = camera.position.z, yaw = cam.yaw, pitch = cam.pitch, height } = c; cam.free = { x, z, yaw, pitch, y: height === undefined ? Math.max(meshHeight(x, z), -0.75) + 1.7 : height }; if (c.fov) { camera.fov = c.fov; camera.updateProjectionMatrix(); } },
  followCamera({ yaw = cam.yaw, pitch = cam.pitch, dist = cam.dist } = {}) { cam.free = null; cam.yaw = yaw; cam.pitch = pitch; cam.dist = dist; },
  // pose the hero exactly: speed picks idle / jog / sprint, phase is the stride angle, air 0..1 is the jump tuck
  setHero({ x = hero.x, z = hero.z, facing = hero.facing, speed = 0, phase = 0, air = 0, lift = 0, act = null, expr = null, look = null } = {}) {
    Object.assign(hero, { x, z, facing, speed, phase, air, vx: 0, vz: 0, vy: 0, onGround: true, act, exprLock: expr, lookLock: look }); hero.y = Math.max(meshHeight(x, z), -0.75) + lift;
    cam.tx = x; cam.ty = hero.y - lift; cam.tz = z; rig.reset(hero, clock);
  },
  // pose the rival the same way (he stands on the water); act / expr / look as in the rig
  setRival({ x = rival.x, z = rival.z, facing = rival.facing, act = { a: 'cross' }, expr = null, look = null } = {}) {
    Object.assign(rival, { x, z, facing, act, exprLock: expr, lookLock: look, homeLock: true }); rival.y = Math.max(meshHeight(x, z), 0); rivalRig.reset(rival, clock);
  },
  setView, setControl,
  showGrass(on = true) { grass.visible = flowers.visible = on; grassHidden = !on; },
  // pose an animal exactly: { x, z, facing, speed, phase, graze, sit, rear, look:{x,y,z}, snap }; null hands it back to its own mind
  setAnimal(name, pose) { animals.lock(name, pose ? { snap: true, ...pose } : null); },
  animals,
  render(time = clock, dt = 1 / 30) {
    if (frozen && !fightOn) { if (hero.exprLock) hero.expr = hero.exprLock; if (hero.lookLock) hero.look = hero.lookLock; rig.update(hero, dt, time); rivalIdle(dt, time); animals.update(dt, time, { control: null, input: { dx: 0, dz: 0 }, hero, heroActive: false }); }
    renderFrame(time);
  },
  heightAt: meshHeight,
  // the duel, frame-exact: enter({ autoplay: false }), then renderAt(t) for t in 0..duration
  fight: {
    get duration() { return fight.DURATION; }, shots: fight.shots, events: () => fight.sfx,
    enter: enterFight, exit: exitFight, play, pause, seek,
    renderAt(t) { fightT = clamp(t, 0, fight.DURATION); renderFrame(clock); return lastInfo; },
    renderWav: () => sfx.renderWav(fight.sfx, fight.DURATION),
  },
};
})().catch((err) => { const el = document.querySelector('#load'); if (el) el.textContent = 'This scene needs WebGL 2. ' + err.message; console.error(err); });
