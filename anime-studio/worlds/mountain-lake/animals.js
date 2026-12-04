/* Animals: a chestnut horse and a red retriever that roam the valley together, or that you can play.

   Each animal is one skinned body, skinned on the CPU so the shadow, reflection and depth passes need nothing
   special. Bodies are lofted from anatomical cross-sections and sculpted with muscle bumps. The horse wears a
   bridle and has a strand mane and tail; the dog's coat is shell fur. Movement is a procedural quadruped gait:
   walk, trot, canter and gallop, each with its own footfall order, blended by speed. Feet stay planted while
   they carry weight and every leg is solved with IK. Tails are spring chains; heads look at what interests them. */
(function () {
'use strict';
const TAU = Math.PI * 2;
const mix = (a, b, t) => a + (b - a) * t;
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const sstep = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
const wrapA = (a) => Math.atan2(Math.sin(a), Math.cos(a));
const fract = (x) => x - Math.floor(x);
function rng(seed) { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }

window.buildAnimals = function ({ U, COMMON, scene, groundAt, walkable, pushOut }) {
  const V3 = THREE.Vector3, M4 = THREE.Matrix4, UP = new V3(0, 1, 0);
  const gAt = (x, z) => Math.max(groundAt(x, z), -0.6);

  /* ---------------------------------------------------------------- shading */
  const VS = COMMON + /* glsl */`
uniform vec2 uRig; uniform float uLayer, uCharReal;
attribute vec3 aCol, aFlow, aBind; attribute vec4 aMat;
varying vec3 vWp, vN, vCol, vFlow, vBind; varying vec4 vMat; varying float vEnv;
void main(){
  vec3 p = position, n = normal;
#ifdef SHELL
  float L = aMat.z*uLayer;                                          // fur leans along its growth and sags a little
  p += n*L + normalize(aFlow*0.85 + vec3(0.0, -0.4, 0.0))*L*uLayer*0.9;
#endif
#ifdef INK
  if (uCharReal > 0.5) { gl_Position = vec4(0.0, 0.0, 2.0, 1.0); return; }
  p += n*min(0.005 + 0.0021*distance(p, cameraPosition), 0.05);
#endif
  vWp = p; vN = n; vCol = aCol; vFlow = aFlow; vBind = aBind; vMat = aMat;
  vEnv = bakedShade(uRig)*treeShadow(uRig)*cloudShadow(uRig);
  gl_Position = projectionMatrix*viewMatrix*vec4(p, 1.0);
}`;
  const FS = COMMON + /* glsl */`
uniform float uLayer, uCharReal, uFurD; uniform vec3 uSkyZ, uSkyH;
varying vec3 vWp, vN, vCol, vFlow, vBind; varying vec4 vMat; varying float vEnv;
const float PI = 3.14159265;
float hash3(vec3 p){ return fract(sin(dot(p, vec3(127.1, 311.7, 74.7)))*43758.5453); }
float aa(vec2 c){ vec2 w = fwidth(c); return 1.0 - smoothstep(0.3, 0.8, max(w.x, w.y)); }
vec3 bumpN(vec3 N, float h){
  vec3 dpx = dFdx(vWp), dpy = dFdy(vWp); float hx = dFdx(h), hy = dFdy(h);
  vec3 r1 = cross(dpy, N), r2 = cross(N, dpx); float det = dot(dpx, r1);
  if (abs(det) < 1e-16) return N;
  return normalize(abs(det)*N - sign(det)*(hx*r1 + hy*r2));
}
vec3 skyAmb(vec3 n){
  vec3 up = mix(mix(uSkyH, uSkyZ, 0.25), uSunCol*0.8, 0.35);
  vec3 gnd = vec3(0.42, 0.44, 0.36)*mix(uShCol, uSunCol, 0.6);
  return mix(gnd, up, smoothstep(-0.7, 0.8, n.y));
}
vec3 envSpec(vec3 r, float rough){
  vec3 sky = mix(uSkyH, uSkyZ, smoothstep(0.0, 0.7, r.y));
  vec3 gnd = vec3(0.18, 0.25, 0.25)*mix(uShCol, uSunCol, 0.5);
  return mix(mix(gnd, sky, smoothstep(-0.12, 0.05, r.y)), skyAmb(r), rough*0.7);
}
vec3 shadePBR(vec3 alb, vec3 N, vec3 V, float rough, float metal, float spec, float wrap, vec3 sss, float sheen, float ao, float sh){
  vec3 L = uSunDir, H = normalize(L + V);
  float nl = dot(N, L), nv = clamp(dot(N, V), 1e-3, 1.0), nh = max(dot(N, H), 0.0), vh = max(dot(V, H), 0.0);
  float lam = max(nl, 0.0), wr = max((nl + wrap)/(1.0 + wrap), 0.0);
  vec3 dif = mix(vec3(lam), vec3(wr)*vec3(1.0, 0.9, 0.85), sss);
  float a = max(rough*rough, 0.003), a2 = a*a, dd = nh*nh*(a2 - 1.0) + 1.0;
  float D = a2/(PI*dd*dd), k = a*0.5, Vis = 0.25/((lam*(1.0 - k) + k)*(nv*(1.0 - k) + k));
  vec3 f0 = mix(vec3(0.04*spec), alb, metal);
  vec3 F = f0 + (1.0 - f0)*pow(1.0 - vh, 5.0);
  vec3 sun = uSunCol*sh*0.92;
  vec3 amb = skyAmb(N)*0.8*ao;
  vec3 fill = uSunCol*0.13*max(dot(N, V), 0.0)*ao;
  vec3 col = alb*(1.0 - metal)*(dif*sun + amb + fill);
  col += D*Vis*F*lam*sun*PI*min(sh*1.5, 1.0);
  vec3 Fe = f0 + (max(vec3(1.0 - rough), f0) - f0)*pow(1.0 - nv, 5.0);
  col += envSpec(reflect(-V, N), rough)*Fe*ao*0.85;
  col += sheen*alb*pow(1.0 - nv, 3.0)*(skyAmb(N)*0.5 + sun*lam*0.6);
  return col;
}
// Kajiya-Kay: hair lights up across its length, with a white primary and a coloured secondary highlight
vec3 kk(vec3 alb, vec3 T, vec3 N, vec3 V, float sh, float s1, float s2, float shift){
  vec3 H = normalize(uSunDir + V);
  vec3 T1 = normalize(T + N*(0.1 + shift)), T2 = normalize(T + N*(-0.15 + shift));
  float t1 = dot(T1, H), t2 = dot(T2, H);
  float a = pow(sqrt(max(1.0 - t1*t1, 0.0)), s1), b = pow(sqrt(max(1.0 - t2*t2, 0.0)), s2);
  return (a*vec3(0.2) + b*alb*0.5)*uSunCol*sh*smoothstep(-0.2, 0.3, dot(N, uSunDir));
}
void main(){
  if (uClip > 0.5 && vWp.y < -0.02) discard;
  vec3 N = normalize(vN); if (!gl_FrontFacing) N = -N;
  vec3 V = normalize(cameraPosition - vWp);
  vec3 alb = vCol, sss = vec3(0.0);
  float kind = vMat.w, rough = vMat.x, sheen = vMat.y, metal = 0.0, spec = 1.0, wrap = 0.2, ao = 1.0, h = 0.0, aniso = 0.0;
  vec3 T = vFlow - N*dot(vFlow, N); T = dot(T, T) > 1e-8 ? normalize(T) : vec3(0.0, -1.0, 0.0);
#if defined(HAIR)
  float tt = vMat.x, sd = fract(sin(vMat.y*91.7)*43758.5);
  alb *= mix(0.6, 1.08, pow(tt, 0.4))*(0.84 + 0.32*sd);
  N = normalize(mix(N, normalize(vWp - cameraPosition)*-1.0, 0.0));
  ao = mix(0.5, 1.0, smoothstep(0.0, 0.5, tt));
#elif defined(SHELL)
  {                                                                  // shell fur: strands are discs that thin out toward the tips
    vec3 q = mat3(0.8, -0.36, 0.48, 0.48, 0.8, -0.36, -0.36, 0.48, 0.8)*vBind*uFurD;
    vec3 c = floor(q), fq = fract(q) - 0.5;
    float rnd = hash3(c), rad = length(fq);
    if (rnd < uLayer*0.8 + 0.08 || rad > 0.62 - uLayer*0.38) discard;
    ao = mix(0.5, 1.0, uLayer); alb *= mix(0.86, 1.1, uLayer)*(0.92 + 0.16*hash3(c + 7.0)); aniso = 1.0; rough = 0.62; sheen = 0.2;
  }
#else
  if (kind < 0.5) {                                                  // coat: colour drift and a fine grain of hair
    float n1 = vnoise(vBind.xy*31.0 + vBind.z*23.0), n2 = vnoise(vBind.zy*7.0 + 3.0);
    alb *= 0.92 + 0.1*n1 + 0.08*(n2 - 0.5);
    vec2 g = vec2(dot(vBind, vec3(0.9, 0.3, 0.3))*900.0, dot(vBind, vec3(0.2, 0.4, 0.9))*120.0);
    h = (vnoise(g) - 0.5)*0.00005*aa(g);
    aniso = 1.0; wrap = 0.3; sss = vec3(0.25, 0.12, 0.08);
  } else if (kind < 1.5) {                                           // hoof horn or claw: growth lines and a waxy shine
    float l = vnoise(vec2(atan(vBind.x, vBind.z + 0.001)*60.0, vBind.y*12.0));
    alb *= 0.8 + 0.3*l; h = l*0.0002; rough = 0.35 + 0.2*l; spec = 0.9;
  } else if (kind < 2.5) {                                           // nose leather: wet and pebbled
    vec2 c = vBind.xy*900.0 + vBind.z*700.0; float cl = vnoise(c);
    h = cl*0.0003*aa(c); rough = 0.16 + 0.2*cl; spec = 1.1; alb *= 0.85 + 0.25*cl;
  } else if (kind < 3.5) {                                           // mouth and nostril interior
    wrap = 0.5; sss = vec3(1.0, 0.4, 0.3); rough = 0.3; ao = 0.6;
  } else if (kind < 4.5) {                                           // leather tack
    vec2 c = vBind.xy*1400.0 + vBind.z*1100.0;
    h = vnoise(c)*0.00008*aa(c); float w = vnoise(vBind.xy*60.0 + vBind.z*40.0);
    alb *= 0.8 + 0.4*w; rough = mix(0.3, 0.55, w); spec = 0.9; sheen = 0.1;
  } else if (kind < 5.5) {                                           // steel
    metal = 1.0; rough = 0.22 + 0.15*vnoise(vBind.xy*300.0);
  } else if (kind < 6.5) {                                           // eye: a wet dome
    rough = 0.04; spec = 2.0; wrap = 0.3; sss = vec3(0.3, 0.15, 0.1);
  } else {                                                           // fine-haired skin (muzzle, ear lining)
    wrap = 0.45; sss = vec3(0.9, 0.45, 0.35); spec = 0.7;
    h = (vnoise(vBind.xy*500.0 + vBind.z*430.0) - 0.5)*0.00012;
  }
#endif
  if (h != 0.0) N = bumpN(N, h);
  float sh = charShadowMap(vWp + N*0.03 + uSunDir*0.02)*vEnv;
  vec3 col;
  if (uCharReal < 0.5) {                                             // anime: two flat bands and a rim, like the people
    float ndl = dot(N, uSunDir);
    float lit = smoothstep(-0.02, 0.03, ndl + 0.14)*vEnv*smoothstep(0.3, 0.6, sh);
    col = mix(pow(alb, vec3(1.6))*mix(uSunCol*0.9, uShCol*1.3, 0.5), alb*uSunCol, lit);
    col += alb*uSunCol*smoothstep(0.62, 0.68, 1.0 - max(dot(N, V), 0.0))*smoothstep(0.0, 0.25, ndl)*vEnv*0.22;
    col = mix(col, alb*vec3(0.34, 0.40, 0.62), uNight*0.35);
  } else {
#if defined(HAIR)
    float sdd = fract(sin(vMat.y*91.7)*43758.5);
    vec3 sun = uSunCol*mix(1.0, sh, 0.8)*0.92;
    float nl = dot(N, uSunDir);
    col = alb*(clamp(nl*0.5 + 0.5, 0.0, 1.0)*sun + (skyAmb(N)*0.8 + uSunCol*0.13*max(dot(N, V), 0.0))*ao);
    col += kk(alb, normalize(vFlow), N, V, mix(1.0, sh, 0.8), 140.0, 28.0, (sdd - 0.5)*0.16)*ao*1.4;
#else
    col = shadePBR(alb, N, V, rough, metal, spec, wrap, sss, sheen, ao, sh);
    if (aniso > 0.5) col += kk(alb, T, N, V, sh, 70.0, 18.0, 0.0)*ao*0.9;   // the satin sheen of a groomed coat
#endif
    if (kind > 5.5 && kind < 6.5) { vec3 R = reflect(-V, N); col += uSunCol*pow(max(dot(R, uSunDir), 0.0), 700.0)*2.5*sh + mix(uSkyH, uSkyZ, 0.4)*smoothstep(0.5, 0.9, R.y)*0.2; }
    col += alb*vec3(0.04, 0.05, 0.09)*uNight;
  }
#ifdef INK
  col = vec3(0.07, 0.06, 0.15)*mix(vec3(1.0), uShCol*1.6, 0.5);
#endif
  gl_FragColor = vec4(applyFog(col, vWp), 0.5);
}`;
  function makeMat(rigU, defines = {}, extra = {}) {
    const m = new THREE.ShaderMaterial({ uniforms: { ...U, uRig: rigU, uLayer: { value: 0 }, uFurD: { value: 520 }, ...extra }, vertexShader: VS, fragmentShader: FS, defines });
    m.extensions = { derivatives: true };
    return m;
  }

  /* ---------------------------------------------------------------- geometry: a builder with bone weights */
  class Bld {
    constructor() { this.P = []; this.N = []; this.C = []; this.M = []; this.F = []; this.I = []; this.W = []; this.idx = []; this.n = 0; }
    v(p, n, c, m, f, w) {
      this.P.push(p.x, p.y, p.z); this.N.push(n.x, n.y, n.z); this.C.push(c[0], c[1], c[2]); this.M.push(m[0], m[1], m[2], m[3]); this.F.push(f.x, f.y, f.z);
      for (let j = 0; j < 4; j++) { this.I.push(w[j] ? w[j][0] : 0); this.W.push(w[j] ? w[j][1] : 0); }
      return this.n++;
    }
    t(a, b, c) { this.idx.push(a, b, c); }
  }
  const _a = new V3(), _b = new V3(), _c = new V3(), _d = new V3(), _e = new V3();
  function distSeg(p, a, b) { _a.subVectors(b, a); const l2 = _a.lengthSq(); const t = l2 > 0 ? clamp(_b.subVectors(p, a).dot(_a) / l2, 0, 1) : 0; return _c.copy(a).addScaledVector(_a, t).distanceTo(p); }
  function catmull(p0, p1, p2, p3, t) { const t2 = t * t, t3 = t2 * t; return 0.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3); }

  /* ---------------------------------------------------------------- species */
  // gaits: centre speed, footfall phase per leg [LF, RF, LH, RH], duty factor, stride rate, swing lift [front, hind],
  // fetlock fold, front cannon fold, hind cannon tilt, hind fetlock fold, body bob and bobs per stride, pitch rock, head nod, spine flex
  const G = (v, off, duty, f, lift, flexF, foldF, tiltH, flexH, bob, bobN, rock, nod, flex) => ({ v, off, duty, f, lift, flexF, foldF, tiltH, flexH, bob, bobN, rock, nod, flex });
  const HORSE = {
    name: 'horse', reach: 1.45, vWalk: 1.7, vTrot: 3.8, vRun: 12.5, turn: [2.2, 0.8], rad: 0.75,
    spine: [[0, 1.46, -0.74], [0, 1.49, -0.32], [0, 1.47, 0.08], [0, 1.52, 0.46]], anchor: [0, 1.22, -0.55],
    tail: { root: [0, 1.48, -0.9], segs: [0.13, 0.12, 0.12, 0.14, 0.14, 0.14, 0.13], rest: [[0, -0.3, -1], [0, -0.75, -0.65], [0, -0.92, -0.38], [0, -0.98, -0.18], [0, -1, -0.1], [0, -1, -0.06], [0, -1, -0.04]], stiff: [0.55, 0.45, 0.35, 0.16, 0.1, 0.08, 0.06], up: [0, 0.05, -1] },
    neck: { base: [0, 1.34, 0.6], l1: 0.42, l2: 0.36, e1: 0.68, e2: 0.86, lh: 0.58, eh: -1.08, graze: [-1.0, -1.15, -1.38] },
    front: { att: [0.11, 1.45, 0.38], S: [0.15, 1.14, 0.64], L: [0.3, 0.44, 0.3], foot: [0.14, 0.5], past: [0, 0.19, -0.12], canA: 0 },
    hind: { S: [0.14, 1.22, -0.55], L: [0.38, 0.44, 0.36], foot: [0.14, -0.7], past: [0, 0.19, -0.12], canA: 0.1 },
    gaits: [
      G(1.6, [0.25, 0.75, 0, 0.5], 0.64, 0.9, [0.09, 0.07], 1.0, 0.55, 0.35, 0.8, 0.012, 2, 0, 0.07, 0),
      G(3.8, [0.25, 0.75, 0.75, 0.25], 0.42, 1.4, [0.2, 0.15], 1.9, 1.25, 0.6, 1.3, 0.035, 2, 0.01, 0.02, 0),
      G(7, [0.05, 0.3, 0.75, 0.05], 0.36, 1.75, [0.24, 0.17], 2.0, 1.35, 0.7, 1.4, 0.05, 1, 0.07, 0.1, 0.015),
      G(13, [0.2, 0.32, 0.75, 0.87], 0.27, 2.4, [0.3, 0.21], 2.1, 1.45, 0.85, 1.5, 0.06, 1, 0.08, 0.13, 0.025)],
  };
  const DOG = {
    name: 'dog', reach: 0.6, vWalk: 1.2, vTrot: 2.8, vRun: 10.5, turn: [4.5, 2.0], rad: 0.32,
    spine: [[0, 0.43, -0.29], [0, 0.45, -0.1], [0, 0.455, 0.08], [0, 0.475, 0.21]], anchor: [0, 0.4, -0.24],
    tail: { root: [0, 0.44, -0.32], segs: [0.06, 0.06, 0.06, 0.06, 0.06, 0.05], rest: [[0, -0.35, -1], [0, -0.65, -0.75], [0, -0.8, -0.6], [0, -0.8, -0.55], [0, -0.7, -0.65], [0, -0.55, -0.8]], stiff: [0.6, 0.5, 0.45, 0.4, 0.35, 0.3], up: [0, 0.75, -0.65] },
    neck: { base: [0, 0.42, 0.24], l1: 0.1, l2: 0.085, e1: 0.95, e2: 1.1, lh: 0.19, eh: -0.12, graze: [-0.2, -0.5, -1.2] },
    front: { att: [0.05, 0.45, 0.15], S: [0.07, 0.37, 0.24], L: [0.13, 0.17, 0.065], foot: [0.06, 0.25], past: [0, 0.022, -0.03], canA: 0.25 },
    hind: { S: [0.06, 0.4, -0.24], L: [0.15, 0.16, 0.115], foot: [0.06, -0.27], past: [0, 0.022, -0.03], canA: 0.15 },
    gaits: [
      G(1.0, [0.25, 0.75, 0, 0.5], 0.62, 1.5, [0.04, 0.035], 1.0, 0.5, 0.4, 0.7, 0.005, 2, 0, 0.05, 0),
      G(2.6, [0.25, 0.75, 0.75, 0.25], 0.42, 2.5, [0.07, 0.06], 1.5, 1.0, 0.6, 1.0, 0.012, 2, 0.02, 0.02, 0.01),
      G(4.8, [0.05, 0.3, 0.75, 0.05], 0.34, 2.8, [0.08, 0.07], 1.6, 1.15, 0.7, 1.1, 0.016, 1, 0.07, 0.07, 0.03),
      G(8.5, [0.3, 0.2, 0.75, 0.85], 0.26, 3.4, [0.1, 0.09], 1.8, 1.3, 0.8, 1.3, 0.02, 1, 0.12, 0.1, 0.06)],
  };
  const LEGS = [{ k: 'LF', front: true, sd: -1 }, { k: 'RF', front: true, sd: 1 }, { k: 'LH', front: false, sd: -1 }, { k: 'RH', front: false, sd: 1 }];
  const v3 = (a) => new V3(a[0], a[1], a[2]);

  /* ---------------------------------------------------------------- one animal: skeleton, pose solver, skinning */
  function makeAnimal(sp) {
    const bones = [], B = {};
    const addB = (n) => { B[n] = bones.length; bones.push({ n, bind: new M4(), inv: new M4(), cur: new M4(), S: new M4(), a: new V3(), b: new V3() }); };
    ['pelvis', 'loin', 'chest', 'neck1', 'neck2', 'head', 'earL', 'earR', 'jaw'].forEach(addB);
    sp.tail.segs.forEach((_, i) => addB('tail' + i));
    LEGS.forEach((L) => (L.front ? ['scap', 'hum', 'rad', 'can', 'pas'] : ['fem', 'tib', 'can', 'pas']).forEach((n) => addB(L.k + n)));
    const A = {
      sp, bones, B, x: 0, z: 0, h: 0, v: 0, w: 0, phase: 0, pitch: 0, roll: 0, rearY: sp.anchor[1], flex: 0,
      ne: [sp.neck.e1, sp.neck.e2, sp.neck.eh], yaw: 0, graze: 0, sit: 0, rear: 0, alert: 0, look: null, lookW: 0,
      ear: [[0, 0], [0, 0]], jaw: 0, wag: 0, tailUp: 0, earFlick: [0, 0], blink: 0,
      legs: LEGS.map(() => ({ H: new V3(), flexP: 0, canA: 0, dzS: 0, reach: 0, target: null })),
      tailP: sp.tail.segs.map(() => new V3()).concat([new V3()]), tailQ: sp.tail.segs.map(() => new V3()).concat([new V3()]), tailInit: false,
      gait: null, parts: [], rel: {}, ai: { state: 'idle', t: 5 + Math.random() * 5 }, ctrl: false, lock: null, visible: true, seed: sp.name === 'horse' ? 3 : 7,
    };
    const f = new V3(), r = new V3(), ex = new V3(), ey = new V3(), ez = new V3(), R = new V3(), tmp = new V3(), tmp2 = new V3();
    A.frame = { f, r, ex, ey, ez, R };
    const [, ay, az] = sp.anchor;
    function setFrame(m, a, b, side) {
      _d.subVectors(b, a).normalize(); _e.copy(side).addScaledVector(_d, -side.dot(_d));
      if (_e.lengthSq() < 1e-8) _e.set(1, 0, 0); _e.normalize();
      tmp2.crossVectors(_e, _d); m.makeBasis(_e, _d, tmp2).setPosition(a);
    }
    function setBone(name, a, b, side, bind) { const bn = bones[B[name]]; bn.a.copy(a); bn.b.copy(b); setFrame(bind ? bn.bind : bn.cur, a, b, side); }
    // a point fixed to a bone, given in bind space
    function att(out, name, p, bind) { out.set(p[0], p[1], p[2]); if (!bind) { const bn = bones[B[name]]; out.applyMatrix4(bn.S.multiplyMatrices(bn.cur, bn.inv)); } return out; }
    function bodyPt(out, x, y, z) { return out.copy(R).addScaledVector(ex, x).addScaledVector(ey, y - ay).addScaledVector(ez, z - az); }
    const dirE = (out, e, yaw) => { out.copy(f).multiplyScalar(Math.cos(yaw)).addScaledVector(r, Math.sin(yaw)).multiplyScalar(Math.cos(e)).addScaledVector(UP, Math.sin(e)); return out; };
    const sideY = (out, yaw) => out.copy(r).multiplyScalar(Math.cos(yaw)).addScaledVector(f, -Math.sin(yaw));
    const rotYZ = (y, z, a) => [y * Math.cos(a) + z * Math.sin(a), z * Math.cos(a) - y * Math.sin(a)];
    const J = { sp: [0, 1, 2, 3].map(() => new V3()), N: [new V3(), new V3(), new V3(), new V3()], leg: LEGS.map(() => ({ top: new V3(), S: new V3(), E: new V3(), K: new V3(), F: new V3(), H: new V3() })) };
    A.J = J;
    const sN = new V3(), pole = new V3(), u = new V3(), w = new V3();
    function ik(S, K, l1, l2, pl, outE) {                  // two-bone IK: returns how far the target had to move to be reachable
      u.subVectors(K, S); let d = u.length(); u.divideScalar(Math.max(d, 1e-6));
      const dc = clamp(d, Math.abs(l1 - l2) + 1e-3, l1 + l2 - 1e-4);
      const ca = clamp((l1 * l1 + dc * dc - l2 * l2) / (2 * l1 * dc), -1, 1), sa = Math.sqrt(1 - ca * ca);
      w.copy(pl).addScaledVector(u, -pl.dot(u)); if (w.lengthSq() < 1e-8) w.set(0, 0, 1); w.normalize();
      outE.copy(S).addScaledVector(u, l1 * ca).addScaledVector(w, l1 * sa);
      return dc - d;
    }
    function solve(bind) {
      f.set(Math.sin(A.h), 0, Math.cos(A.h)); r.set(Math.cos(A.h), 0, -Math.sin(A.h));
      const th = A.pitch, ro = A.roll;
      ez.copy(f).multiplyScalar(Math.cos(th)).addScaledVector(UP, Math.sin(th));
      ey.copy(UP).multiplyScalar(Math.cos(th)).addScaledVector(f, -Math.sin(th));
      ex.copy(r).multiplyScalar(Math.cos(ro)).addScaledVector(ey, Math.sin(ro));
      ey.multiplyScalar(Math.cos(ro)).addScaledVector(r, -Math.sin(ro));
      R.set(A.x + f.x * az, A.rearY, A.z + f.z * az);
      // spine: the pelvis tucks forward and the back arches when the stride gathers
      const fl = A.flex, s = sp.spine;
      bodyPt(J.sp[0], s[0][0], s[0][1] + Math.max(-fl, 0) * 0.35, s[0][2] - fl);
      bodyPt(J.sp[1], s[1][0], s[1][1] - fl * 0.5, s[1][2] - fl * 0.45);
      bodyPt(J.sp[2], s[2][0], s[2][1] - fl * 0.2, s[2][2]);
      bodyPt(J.sp[3], s[3][0], s[3][1], s[3][2]);
      setBone('pelvis', J.sp[0], J.sp[1], ex, bind); setBone('loin', J.sp[1], J.sp[2], ex, bind); setBone('chest', J.sp[2], J.sp[3], ex, bind);
      if (!bind) for (const n of ['pelvis', 'loin', 'chest']) { const bn = bones[B[n]]; bn.S.multiplyMatrices(bn.cur, bn.inv); }
      // neck and head
      const nk = sp.neck, yaw = A.yaw;
      att(J.N[0], 'chest', nk.base, bind);
      J.N[1].copy(J.N[0]).add(dirE(tmp, A.ne[0] + th * 0.7, yaw * 0.35).multiplyScalar(nk.l1));
      J.N[2].copy(J.N[1]).add(dirE(tmp, A.ne[1] + th * 0.7, yaw * 0.75).multiplyScalar(nk.l2));
      J.N[3].copy(J.N[2]).add(dirE(tmp, A.ne[2] + th * 0.5, yaw).multiplyScalar(nk.lh));
      setBone('neck1', J.N[0], J.N[1], sideY(sN, yaw * 0.35), bind);
      setBone('neck2', J.N[1], J.N[2], sideY(sN, yaw * 0.75), bind);
      setBone('head', J.N[2], J.N[3], sideY(sN, yaw), bind);
      const hb = bones[B.head];
      if (bind) { A.bindEars(); }
      else {
        for (const [n, i] of [['earL', 0], ['earR', 1]]) {
          const e = A.ear[i]; const rot = new M4().makeRotationFromEuler(new THREE.Euler(e[0], e[1], 0, 'XYZ'));
          bones[B[n]].cur.multiplyMatrices(hb.cur, A.rel[n]).multiply(rot);
        }
        bones[B.jaw].cur.multiplyMatrices(hb.cur, A.rel.jaw).multiply(new M4().makeRotationX(A.jaw));
      }
      // tail
      const tr = sp.tail;
      if (bind) {
        att(A.tailP[0], 'pelvis', tr.root, true);
        for (let i = 0; i < tr.segs.length; i++) { tmp.set(...tr.rest[i]).normalize(); A.tailP[i + 1].copy(A.tailP[i]).addScaledVector(tmp, tr.segs[i]); }
      }
      for (let i = 0; i < tr.segs.length; i++) setBone('tail' + i, A.tailP[i], A.tailP[i + 1], ex, bind);
      // legs
      LEGS.forEach((L, i) => {
        const d = L.front ? sp.front : sp.hind, sd = L.sd, lg = A.legs[i], j = J.leg[i], pre = L.k;
        if (L.front) {
          att(j.top, 'chest', [sd * d.att[0], d.att[1], d.att[2]], bind);
          att(j.S, 'chest', [sd * d.S[0], d.S[1], d.S[2] + lg.dzS], bind);
        } else att(j.S, 'pelvis', [sd * d.S[0], d.S[1], d.S[2] + lg.dzS], bind);
        j.H.copy(lg.H);
        const [py, pz] = rotYZ(d.past[1], d.past[2], -lg.flexP);
        j.F.copy(j.H).addScaledVector(UP, py).addScaledVector(f, pz);
        const [cy, cz] = rotYZ(1, 0, lg.canA);
        j.K.copy(j.F).addScaledVector(UP, cy * d.L[2]).addScaledVector(f, cz * d.L[2]);
        if (lg.reach > 0) {                                        // reaching up (a dog on its hind legs): the lower leg lines up toward the shoulder
          tmp.subVectors(j.S, j.H).normalize();
          const pl = Math.hypot(d.past[1], d.past[2]);
          tmp2.copy(j.H).addScaledVector(tmp, pl); j.F.lerp(tmp2, lg.reach);
          tmp2.copy(j.F).addScaledVector(tmp, d.L[2]); j.K.lerp(tmp2, lg.reach);
        }
        pole.copy(ez).multiplyScalar(L.front ? -1 : 1).addScaledVector(ex, sd * 0.12);
        const miss = ik(j.S, j.K, d.L[0], d.L[1], pole, j.E);
        if (miss < -1e-4) { tmp.subVectors(j.K, j.S).normalize().multiplyScalar(miss); j.K.add(tmp); j.F.add(tmp); j.H.add(tmp); }
        if (L.front) setBone(pre + 'scap', j.top, j.S, ex, bind);
        setBone(pre + (L.front ? 'hum' : 'fem'), j.S, j.E, ex, bind);
        setBone(pre + (L.front ? 'rad' : 'tib'), j.E, j.K, ex, bind);
        setBone(pre + 'can', j.K, j.F, ex, bind);
        setBone(pre + 'pas', j.F, j.H, ex, bind);
      });
    }
    A.solve = solve;
    A.bodyPt = bodyPt;
    // bind pose: standing square on flat ground at the origin
    LEGS.forEach((L, i) => { const d = L.front ? sp.front : sp.hind; A.legs[i].H.set(L.sd * d.foot[0], 0, d.foot[1]); A.legs[i].canA = d.canA; });
    A.bindEars = () => {};
    return A;
  }
  function finishBind(A) {
    for (const bn of A.bones) { bn.cur.copy(bn.bind); bn.inv.copy(bn.bind).invert(); bn.S.identity(); bn.ba = bn.a.clone(); bn.bb = bn.b.clone(); }
    const hb = A.bones[A.B.head];
    for (const n of ['earL', 'earR', 'jaw']) A.rel[n] = new M4().copy(hb.inv).multiply(A.bones[A.B[n]].bind);
  }
  function weightsFor(A, p, allowed) {
    const res = [];
    for (const [name, k] of allowed) { const bn = A.bones[A.B[name]]; const d = distSeg(p, bn.ba, bn.bb); res.push([A.B[name], k / Math.pow(d * d + 4e-4, 3)]); }
    res.sort((x, y) => y[1] - x[1]); const top = res.slice(0, 4); const s = top.reduce((q, x) => q + x[1], 0);
    return top.map(([i, x]) => [i, x / s]);
  }

  /* ---------------------------------------------------------------- tubes, straps and strands */
  function tube(b, A, ctrl, o) {
    const per = o.per || 6, seg = o.seg || 24, side = o.side || new V3(1, 0, 0), rings = [];
    const n = ctrl.length, Rn = (n - 1) * per;
    const at = (i) => ctrl[clamp(i, 0, n - 1)];
    for (let i = 0; i <= Rn; i++) {
      const uu = i / per, k = Math.min(Math.floor(uu), n - 2), t = uu - k;
      const c0 = at(k - 1), c1 = at(k), c2 = at(k + 1), c3 = at(k + 2);
      const cr = (key) => catmull(c0[key] ?? 0, c1[key] ?? 0, c2[key] ?? 0, c3[key] ?? 0, t);
      const p = new V3(catmull(c0.p.x, c1.p.x, c2.p.x, c3.p.x, t), catmull(c0.p.y, c1.p.y, c2.p.y, c3.p.y, t), catmull(c0.p.z, c1.p.z, c2.p.z, c3.p.z, t));
      rings.push({ c: p, rx: Math.max(cr('rx'), 0.0005), ru: Math.max(cr('ru'), 0.0005), rd: Math.max(cr('rd'), 0.0005), oy: cr('oy'), t: i / Rn });
    }
    let lastX = side.clone();
    rings.forEach((rg, i) => {
      const T = new V3().subVectors(rings[Math.min(i + 1, Rn)].c, rings[Math.max(i - 1, 0)].c).normalize();
      const X = side.clone().addScaledVector(T, -side.dot(T)); if (X.lengthSq() < 1e-6) X.copy(lastX); X.normalize(); lastX = X;
      rg.T = T; rg.X = X; rg.Y = new V3().crossVectors(T, X);
    });
    const start = b.n, P = new V3(), Nn = new V3();
    for (const rg of rings) {
      for (let k = 0; k < seg; k++) {
        const a = k / seg * TAU, ca = Math.cos(a), sa = Math.sin(a), ry = sa >= 0 ? rg.ru : rg.rd;
        P.copy(rg.c).addScaledVector(rg.X, ca * rg.rx).addScaledVector(rg.Y, sa * ry + rg.oy);
        Nn.copy(rg.X).multiplyScalar(ca / rg.rx).addScaledVector(rg.Y, sa / ry).normalize();
        if (o.sculpt) P.addScaledVector(Nn, o.sculpt(P, Nn, rg.t, a));
        if (o.floor !== undefined && P.y < o.floor) P.y = o.floor;
        const fl = o.flow ? o.flow(P, Nn, rg.t, a, rg.T) : rg.T.clone().negate();
        b.v(P, Nn, o.col(P, rg.t, a, Nn), o.mat(P, rg.t, a), fl, typeof o.wt === 'function' ? o.wt(P, rg.t) : weightsFor(A, P, o.wt));
      }
    }
    for (let i = 0; i < Rn; i++) for (let k = 0; k < seg; k++) {
      const a = start + i * seg + k, bb = start + i * seg + (k + 1) % seg;
      b.t(a, bb, a + seg); b.t(bb, bb + seg, a + seg);
    }
    const cap = (rg, base, dir, end) => {
      P.copy(rg.c).addScaledVector(rg.T, dir * Math.min(rg.rx, rg.ru, rg.rd) * (o.dome ?? 0.5)).addScaledVector(rg.Y, rg.oy);
      if (o.floor !== undefined && P.y < o.floor) P.y = o.floor;
      const ci = b.v(P, rg.T.clone().multiplyScalar(dir), o.col(P, end ? 1 : 0, 0, rg.T), o.mat(P, end ? 1 : 0, 0), rg.T.clone().negate(), typeof o.wt === 'function' ? o.wt(P, end ? 1 : 0) : weightsFor(A, P, o.wt));
      for (let k = 0; k < seg; k++) { const k1 = (k + 1) % seg; if (end) b.t(ci, base + k, base + k1); else b.t(ci, base + k1, base + k); }
    };
    if (o.cap0 !== false) cap(rings[0], start, -1, false);
    if (o.cap1 !== false) cap(rings[Rn], start + Rn * seg, 1, true);
    return rings;
  }
  // a surface point of a lofted tube, by its length fraction and angle around it
  function surf(rings, t, a, off = 0) {
    const fi = clamp(t, 0, 1) * (rings.length - 1), i = Math.min(Math.floor(fi), rings.length - 2), k = fi - i, r0 = rings[i], r1 = rings[i + 1];
    const c = r0.c.clone().lerp(r1.c, k), X = r0.X.clone().lerp(r1.X, k).normalize(), Y = r0.Y.clone().lerp(r1.Y, k).normalize();
    const rx = mix(r0.rx, r1.rx, k) + off, ry = (Math.sin(a) >= 0 ? mix(r0.ru, r1.ru, k) : mix(r0.rd, r1.rd, k)) + off, oy = mix(r0.oy, r1.oy, k);
    const p = c.addScaledVector(X, Math.cos(a) * rx).addScaledVector(Y, Math.sin(a) * ry + oy);
    const n = X.clone().multiplyScalar(Math.cos(a) / rx).addScaledVector(Y, Math.sin(a) / ry).normalize();
    return { p, n, T: r0.T.clone().lerp(r1.T, k).normalize() };
  }
  // push a point out of a lofted tube (used to lay hair on a surface)
  function outside(rings, p, pad) {
    let best = null, bd = 1e9;
    for (const rg of rings) { const d = _a.subVectors(p, rg.c).dot(rg.T); const q = _b.copy(p).addScaledVector(rg.T, -d).distanceTo(rg.c) * 0.3 + Math.abs(d); if (q < bd) { bd = q; best = rg; } }
    _a.subVectors(p, best.c); const along = _a.dot(best.T), dx = _a.dot(best.X), dy = _a.dot(best.Y) - best.oy;
    const ry = dy >= 0 ? best.ru : best.rd, k = Math.hypot(dx / (best.rx + pad), dy / (ry + pad));
    if (k < 1) p.copy(best.c).addScaledVector(best.T, along).addScaledVector(best.X, dx / k).addScaledVector(best.Y, dy / k + best.oy);
    return p;
  }
  // a flat strap swept along points that lie on a surface (pts with outward normals)
  function strap(b, A, pts, nrm, wd, th, closed, col, mat, wt) {
    const start = b.n, m = pts.length, Q = new V3(), D = new V3(), Bn = new V3(), NN = new V3();
    const corners = [[1, 1], [-1, 1], [-1, -1], [1, -1]];
    for (let i = 0; i < m; i++) {
      const pn = pts[closed ? (i + 1) % m : Math.min(i + 1, m - 1)], pp = pts[closed ? (i - 1 + m) % m : Math.max(i - 1, 0)];
      D.subVectors(pn, pp).normalize(); Bn.crossVectors(nrm[i], D).normalize();
      for (const [cn, cb] of corners) {
        Q.copy(pts[i]).addScaledVector(nrm[i], (cn > 0 ? th : 0)).addScaledVector(Bn, cb * wd * 0.5);
        NN.copy(nrm[i]).multiplyScalar(cn > 0 ? 1 : -1).addScaledVector(Bn, cb * 0.6).normalize();
        b.v(Q, NN, col, mat, D, wt);
      }
    }
    const segs = closed ? m : m - 1;
    for (let i = 0; i < segs; i++) for (let k = 0; k < 4; k++) {
      const a = start + i * 4 + k, bb = start + i * 4 + (k + 1) % 4, i2 = start + ((i + 1) % m) * 4;
      const c = i2 + k, d = i2 + (k + 1) % 4;
      b.t(a, c, bb); b.t(bb, c, d);
    }
  }
  // hair strands: four-sided tapered tubes with their own normals and tangents
  function strands(b, list) {
    const SID = 4, side = new V3(), up = new V3(), Tn = new V3(), P = new V3(), Nn = new V3();
    for (const s of list) {
      const pts = s.pts, m = pts.length, base = b.n;
      for (let i = 0; i < m; i++) {
        const t = i / (m - 1);
        Tn.subVectors(pts[Math.min(i + 1, m - 1)], pts[Math.max(i - 1, 0)]).normalize();
        side.crossVectors(Tn, s.out || UP); if (side.lengthSq() < 1e-6) side.set(1, 0, 0); side.normalize(); up.crossVectors(side, Tn).normalize();
        const wd = s.w * Math.pow(1 - t * 0.92, 0.7);
        const wt = s.wt(pts[i], t);
        for (let k = 0; k < SID; k++) {
          const a = k / SID * TAU + 0.785, ca = Math.cos(a), sa = Math.sin(a);
          P.copy(pts[i]).addScaledVector(side, ca * wd).addScaledVector(up, sa * wd * 0.45);
          Nn.copy(side).multiplyScalar(ca * 0.45).addScaledVector(up, sa).normalize();
          b.v(P, Nn, s.col, [t, s.seed, 0, 9], Tn, wt);
        }
      }
      for (let i = 0; i < m - 1; i++) for (let k = 0; k < SID; k++) {
        const a = base + i * SID + k, bb = base + i * SID + (k + 1) % SID;
        b.t(a, a + SID, bb); b.t(bb, a + SID, bb + SID);
      }
    }
  }
  // turn a builder into a skinned mesh part
  function part(A, b, material, { autoN = true, layer1 = true, order = 0 } = {}) {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(b.P, 3));
    g.setAttribute('normal', new THREE.Float32BufferAttribute(b.N, 3));
    g.setIndex(b.idx);
    if (autoN) g.computeVertexNormals();
    const bp = new Float32Array(b.P), bn = new Float32Array(g.attributes.normal.array), bf = new Float32Array(b.F);
    g.setAttribute('aCol', new THREE.Float32BufferAttribute(b.C, 3));
    g.setAttribute('aMat', new THREE.Float32BufferAttribute(b.M, 4));
    g.setAttribute('aFlow', new THREE.Float32BufferAttribute(b.F, 3));
    g.setAttribute('aBind', new THREE.Float32BufferAttribute(b.P, 3));
    for (const k of ['position', 'normal', 'aFlow']) g.attributes[k].setUsage(THREE.DynamicDrawUsage);
    g.boundingSphere = new THREE.Sphere(new V3(), 3);
    const mesh = new THREE.Mesh(g, material); mesh.frustumCulled = true; mesh.renderOrder = order; mesh.matrixAutoUpdate = false;
    if (layer1) mesh.layers.enable(1);
    scene.add(mesh);
    const P = { mesh, g, bp, bn, bf, bi: new Uint8Array(b.I), bw: new Float32Array(b.W), n: b.n, extra: [] };
    A.parts.push(P);
    return P;
  }
  function addShells(A, P, rigU, n) {
    for (let i = 1; i <= n; i++) {
      const m = makeMat(rigU, { SHELL: 1 }); m.uniforms.uLayer.value = i / n;
      const s = new THREE.Mesh(P.g, m); s.frustumCulled = true; s.renderOrder = 1 + i; s.matrixAutoUpdate = false; scene.add(s); P.extra.push(s); P.shells = (P.shells || []).concat([s]);
    }
  }
  function addInk(A, P, rigU) { const m = makeMat(rigU, { INK: 1 }); m.side = THREE.BackSide; const s = new THREE.Mesh(P.g, m); s.frustumCulled = true; s.matrixAutoUpdate = false; scene.add(s); P.extra.push(s); }
  const SKM = new Float32Array(64 * 16);
  function skinAll(A) {
    const nb = A.bones.length;
    for (let i = 0; i < nb; i++) { const bn = A.bones[i]; bn.S.multiplyMatrices(bn.cur, bn.inv); SKM.set(bn.S.elements, i * 16); }
    const S = SKM;
    for (const P of A.parts) {
      const { bp, bn, bf, bi, bw, n } = P, pos = P.g.attributes.position.array, nor = P.g.attributes.normal.array, flo = P.g.attributes.aFlow.array;
      for (let v = 0; v < n; v++) {
        const v3i = v * 3, v4 = v * 4, x = bp[v3i], y = bp[v3i + 1], z = bp[v3i + 2], nx = bn[v3i], ny = bn[v3i + 1], nz = bn[v3i + 2], fx = bf[v3i], fy = bf[v3i + 1], fz = bf[v3i + 2];
        let px = 0, py = 0, pz = 0, qx = 0, qy = 0, qz = 0, tx = 0, ty = 0, tz = 0;
        for (let j = 0; j < 4; j++) {
          const wgt = bw[v4 + j]; if (wgt === 0) continue;
          const o = bi[v4 + j] * 16;
          px += wgt * (S[o] * x + S[o + 4] * y + S[o + 8] * z + S[o + 12]); py += wgt * (S[o + 1] * x + S[o + 5] * y + S[o + 9] * z + S[o + 13]); pz += wgt * (S[o + 2] * x + S[o + 6] * y + S[o + 10] * z + S[o + 14]);
          qx += wgt * (S[o] * nx + S[o + 4] * ny + S[o + 8] * nz); qy += wgt * (S[o + 1] * nx + S[o + 5] * ny + S[o + 9] * nz); qz += wgt * (S[o + 2] * nx + S[o + 6] * ny + S[o + 10] * nz);
          tx += wgt * (S[o] * fx + S[o + 4] * fy + S[o + 8] * fz); ty += wgt * (S[o + 1] * fx + S[o + 5] * fy + S[o + 9] * fz); tz += wgt * (S[o + 2] * fx + S[o + 6] * fy + S[o + 10] * fz);
        }
        const ql = 1 / (Math.hypot(qx, qy, qz) || 1);
        pos[v3i] = px; pos[v3i + 1] = py; pos[v3i + 2] = pz; nor[v3i] = qx * ql; nor[v3i + 1] = qy * ql; nor[v3i + 2] = qz * ql; flo[v3i] = tx; flo[v3i + 1] = ty; flo[v3i + 2] = tz;
      }
      P.g.attributes.position.needsUpdate = true; P.g.attributes.normal.needsUpdate = true; P.g.attributes.aFlow.needsUpdate = true;
      P.g.boundingSphere.center.set(A.x, A.rearY, A.z); P.g.boundingSphere.radius = A.sp.name === 'horse' ? 2.6 : 1.1;
    }
  }

  /* ---------------------------------------------------------------- the horse */
  function buildHorse() {
    const A = makeAnimal(HORSE), sp = HORSE, rigU = { value: new THREE.Vector2() };
    A.rigU = rigU;
    let earBind = null;
    A.bindEars = () => {
      const N2 = A.J.N[2];
      for (const [n, sd] of [['earL', -1], ['earR', 1]]) {
        const a = N2.clone().add(new V3(sd * 0.052, 0.035, 0.035)), b = a.clone().add(new V3(sd * 0.03, 0.15, 0.03));
        A.bones[A.B[n]].a.copy(a); A.bones[A.B[n]].b.copy(b);
        const m = A.bones[A.B[n]].bind; _d.subVectors(b, a).normalize(); _e.set(1, 0, 0).addScaledVector(_d, -_d.x).normalize(); m.makeBasis(_e, _d, new V3().crossVectors(_e, _d)).setPosition(a);
      }
      const jb = A.bones[A.B.jaw]; jb.a.copy(N2); jb.b.copy(A.J.N[3]); jb.bind.copy(A.bones[A.B.head].bind);
      earBind = true;
    };
    A.solve(true); finishBind(A);
    const J = A.J;
    // palette
    const CH = [0.5, 0.215, 0.085], WHITE = [0.9, 0.88, 0.84], HOOF = [0.13, 0.12, 0.12], MANE = [0.56, 0.25, 0.1];
    const coat = (p, extra = 0) => { const d = 0.9 + 0.12 * sstep(1.7, 1.0, p.y) + extra; return [CH[0] * d, CH[1] * d, CH[2] * d]; };
    const COAT = [0.48, 0.3, 0, 0], SKIN = [0.42, 0.2, 0, 7];
    const sculptBody = (P) => {
      let d = 0; const ax = Math.abs(P.x);
      const g = (cx, cy, cz, sx, sy, sz, amt) => { const dx = (ax - cx) / sx, dy = (P.y - cy) / sy, dz = (P.z - cz) / sz; d += amt * Math.exp(-(dx * dx + dy * dy + dz * dz)); };
      g(0.24, 1.15, 0.5, 0.1, 0.16, 0.12, 0.022);    // shoulder muscle
      g(0.2, 1.17, 0.66, 0.08, 0.08, 0.06, 0.016);   // point of shoulder
      g(0.23, 1.42, -0.62, 0.12, 0.16, 0.16, 0.02);  // hindquarter
      g(0.24, 1.15, -0.8, 0.08, 0.2, 0.03, -0.012);  // the groove behind the thigh
      g(0.27, 1.34, -0.28, 0.06, 0.08, 0.1, -0.018); // flank hollow
      g(0.0, 1.62, 0.36, 0.06, 0.05, 0.14, 0.015);   // withers
      for (let i = 0; i < 5; i++) g(0.28, 1.08, -0.12 + i * 0.075, 0.06, 0.12, 0.018, 0.0035);   // a hint of ribs
      return d;
    };
    // body
    const BODY = [[-0.95, 1.30, 0.05, 0.05, 0.05], [-0.91, 1.31, 0.15, 0.15, 0.2], [-0.8, 1.3, 0.235, 0.245, 0.32], [-0.6, 1.29, 0.265, 0.28, 0.33], [-0.36, 1.29, 0.265, 0.245, 0.3],
      [-0.1, 1.27, 0.29, 0.26, 0.36], [0.16, 1.28, 0.29, 0.28, 0.36], [0.4, 1.3, 0.26, 0.32, 0.33], [0.58, 1.26, 0.235, 0.24, 0.3], [0.7, 1.22, 0.19, 0.17, 0.22], [0.77, 1.21, 0.08, 0.07, 0.09]];
    const bb = new Bld();
    const bodyW = [['pelvis', 1], ['loin', 1], ['chest', 1], ['neck1', 0.3], ['tail0', 0.15], ['LFscap', 0.3], ['RFscap', 0.3], ['LFhum', 0.08], ['RFhum', 0.08], ['LHfem', 0.1], ['RHfem', 0.1]];
    const hairFlow = (P, N, T) => { const fl = T.clone().negate().multiplyScalar(0.7).add(new V3(0, -0.7, 0)); return fl.addScaledVector(N, -fl.dot(N)).normalize(); };
    tube(bb, A, BODY.map(([z, cy, rx, ru, rd]) => ({ p: new V3(0, cy, z), rx, ru, rd })), { per: 6, seg: 40, wt: bodyW, col: (P) => coat(P, -0.04 * sstep(1.0, 0.92, P.y) * 0 ), mat: () => COAT, sculpt: sculptBody, flow: (P, N, t, a, T) => hairFlow(P, N, T) });
    // neck
    const N = J.N, nk = (u) => { const i = Math.floor(clamp(u, 0, 1.999)), k = u - i; return N[clamp(i, 0, 2)].clone().lerp(N[clamp(i + 1, 0, 3)], k); };
    const nkp = (u) => u < 0 ? N[0].clone().addScaledVector(new V3().subVectors(N[1], N[0]).normalize(), u * sp.neck.l1) : nk(u);
    const NECK = [[-0.3, 0.19, 0.2, 0.25], [0, 0.155, 0.18, 0.2], [0.6, 0.125, 0.15, 0.14], [1.0, 0.11, 0.13, 0.115], [1.5, 0.095, 0.11, 0.095], [1.9, 0.082, 0.09, 0.085], [2.12, 0.07, 0.065, 0.075]];
    const neckRings = tube(bb, A, NECK.map(([u2, rx, ru, rd]) => ({ p: nkp(u2), rx, ru, rd })), { per: 5, seg: 32, cap0: false, wt: [['chest', 1], ['neck1', 1], ['neck2', 1], ['head', 0.6]], col: (P) => coat(P),
      mat: () => COAT, flow: (P, Nn, t, a, T) => hairFlow(P, Nn, T.clone().negate()),
      sculpt: (P, Nn, t, a) => { const s = Math.sin(a); return 0.012 * Math.exp(-Math.pow((s - 1) / 0.25, 2)) * sstep(0.1, 0.4, t) * sstep(0.95, 0.7, t) - 0.008 * Math.exp(-Math.pow((s + 0.7) / 0.25, 2)) * sstep(0.2, 0.5, t); } });
    // head: blaze, muzzle, nostrils
    const hdir = new V3().subVectors(N[3], N[2]), hl = hdir.length(); hdir.normalize();
    const hp = (t) => N[2].clone().addScaledVector(hdir, t * hl);
    const HEADS = [[0.0, 0.05, 0.04, 0.05], [0.07, 0.085, 0.07, 0.09], [0.18, 0.105, 0.085, 0.14], [0.3, 0.105, 0.085, 0.165], [0.42, 0.085, 0.08, 0.125], [0.56, 0.07, 0.075, 0.085], [0.72, 0.066, 0.075, 0.072], [0.86, 0.072, 0.08, 0.075], [0.95, 0.07, 0.068, 0.07], [1.0, 0.05, 0.04, 0.05]];
    const blazeW = (t) => t < 0.1 ? 0 : mix(0.22, 0.62, sstep(0.15, 0.9, t)) * sstep(0.1, 0.16, t);
    const headCol = (P, t, a) => {
      const da = Math.abs(wrapA(a - Math.PI / 2));
      const wb = blazeW(t), white = 1 - sstep(wb - 0.06, wb + 0.04, da + 0.05 * Math.sin(t * 40));
      let c = coat(P, -0.03);
      c = c.map((x, i) => mix(x, WHITE[i], white));
      if (t > 0.85) {                                             // muzzle skin: pink-grey inside the blaze, dark outside
        const mz = sstep(0.85, 0.93, t), pink = [0.6, 0.48, 0.45], dark = [0.2, 0.15, 0.13];
        const sk = white > 0.5 || da < 0.9 ? pink : dark;
        c = c.map((x, i) => mix(x, sk[i] * (0.85 + 0.2 * Math.sin(a * 17 + t * 60)), mz));
      }
      const ang = Math.abs(wrapA(a)) < Math.PI / 2 ? wrapA(a) : wrapA(Math.PI - a);   // nostrils: dark slits on the front-sides
      const nos = Math.exp(-Math.pow((t - 0.915) / 0.022, 2) - Math.pow((Math.abs(ang) - 0.85) / 0.22, 2));
      c = c.map((x, i) => mix(x, [0.05, 0.03, 0.03][i], sstep(0.35, 0.7, nos)));
      const lips = Math.exp(-Math.pow((t - 0.965) / 0.01, 2)) * sstep(-0.2, -0.8, Math.sin(a));
      c = c.map((x, i) => mix(x, 0.06, lips * 0.8));
      return c;
    };
    const headRings = tube(bb, A, HEADS.map(([t, rx, ru, rd]) => ({ p: hp(t), rx, ru, rd })), { per: 5, seg: 36, wt: [['neck2', 0.25], ['head', 1]], col: headCol,
      mat: (P, t) => t > 0.86 ? SKIN : COAT, flow: (P, Nn, t, a, T) => T.clone(),
      sculpt: (P, Nn, t, a) => {
        const s = Math.sin(a), c = Math.abs(Math.cos(a));
        let d = 0.014 * Math.exp(-Math.pow((t - 0.32) / 0.09, 2) - Math.pow((s + 0.55) / 0.35, 2)) * c;   // round cheek
        d += 0.008 * Math.exp(-Math.pow((t - 0.16) / 0.035, 2) - Math.pow((s - 0.35) / 0.25, 2)) * c;     // brow ridge over the eye
        d -= 0.008 * Math.exp(-Math.pow((t - 0.1) / 0.04, 2) - Math.pow((s - 0.55) / 0.25, 2)) * c;       // hollow above the eye
        d += 0.01 * Math.exp(-Math.pow((t - 0.915) / 0.03, 2) - Math.pow((Math.abs(Math.cos(a)) - 0.65) / 0.25, 2)) * sstep(-0.1, 0.4, s);   // nostril flare
        return d;
      } });
    // ears
    for (const [n, sd] of [['earL', -1], ['earR', 1]]) {
      const bn = A.bones[A.B[n]], a = bn.ba, b2 = bn.bb;
      const EAR = [[0, 0.03, 0.022, 0.026], [0.25, 0.034, 0.026, 0.024], [0.6, 0.026, 0.02, 0.016], [0.9, 0.01, 0.008, 0.006], [1, 0.002, 0.002, 0.002]];
      tube(bb, A, EAR.map(([t, rx, ru, rd]) => ({ p: a.clone().lerp(b2, t), rx, ru, rd })), { per: 4, seg: 14, side: new V3(1, 0, 0), wt: (P, t) => t < 0.12 ? [[A.B[n], 0.6], [A.B.head, 0.4]] : [[A.B[n], 1]],
        col: (P, t, aa) => Math.sin(aa) < -0.2 && t > 0.1 && t < 0.9 ? [0.22, 0.14, 0.12] : coat(P, -0.06 * t), mat: (P, t, aa) => Math.sin(aa) < -0.2 ? SKIN : COAT,
        sculpt: (P, Nn, t, aa) => Math.sin(aa) < -0.3 ? -0.012 * Math.sin(Math.PI * t) * sstep(-0.3, -0.8, Math.sin(aa)) : 0 });
    }
    // legs with socks; hooves
    const FRONT = [['hum', 0, 0.07, 0.085, 0.085], ['hum', 0.55, 0.072, 0.082, 0.085], ['rad', 0, 0.072, 0.07, 0.088], ['rad', 0.22, 0.066, 0.062, 0.068], ['rad', 0.6, 0.05, 0.045, 0.05], ['rad', 0.93, 0.047, 0.042, 0.042],
      ['can', 0.06, 0.048, 0.045, 0.04], ['can', 0.3, 0.032, 0.028, 0.04], ['can', 0.85, 0.033, 0.03, 0.042], ['pas', 0, 0.042, 0.036, 0.05], ['pas', 0.35, 0.034, 0.032, 0.036], ['pas', 0.62, 0.042, 0.042, 0.042]];
    const HIND = [['fem', 0, 0.07, 0.08, 0.09], ['fem', 0.45, 0.095, 0.11, 0.15], ['fem', 0.8, 0.1, 0.11, 0.17], ['tib', 0, 0.095, 0.1, 0.17], ['tib', 0.3, 0.08, 0.075, 0.13], ['tib', 0.62, 0.058, 0.05, 0.08], ['tib', 0.95, 0.045, 0.045, 0.062],
      ['can', 0.06, 0.045, 0.045, 0.055], ['can', 0.3, 0.032, 0.03, 0.04], ['can', 0.85, 0.033, 0.03, 0.042], ['pas', 0, 0.042, 0.036, 0.05], ['pas', 0.35, 0.034, 0.032, 0.036], ['pas', 0.62, 0.042, 0.042, 0.042]];
    const sockH = [0, 0.3, 0.44, 0.42];                          // left fore plain, right fore a sock, both hinds stockings
    LEGS.forEach((L, i) => {
      const jl = { hum: ['S', 'E'], fem: ['S', 'E'], rad: ['E', 'K'], tib: ['E', 'K'], can: ['K', 'F'], pas: ['F', 'H'] }, jj = J.leg[i];
      const secs = (L.front ? FRONT : HIND).map(([bn, t, rx, rf, rbk]) => ({ p: jj[jl[bn][0]].clone().lerp(jj[jl[bn][1]], t), rx, ru: rf, rd: rbk }));
      const names = (L.front ? ['scap', 'hum', 'rad', 'can', 'pas'] : ['fem', 'tib', 'can', 'pas']).map((n) => [L.k + n, 1]);
      const wt = names.concat([[L.front ? 'chest' : 'pelvis', 0.25]]);
      tube(bb, A, secs, { per: 5, seg: 22, cap0: false, cap1: false, side: new V3(1, 0, 0), wt,
        col: (P, t, a) => { const edge = sockH[i] + 0.025 * Math.sin(a * 3 + i); const wv = sockH[i] > 0 ? 1 - sstep(edge - 0.02, edge + 0.02, P.y) : 0; const c = coat(P, -0.06 * sstep(0.7, 0.2, P.y)); return c.map((x, k) => mix(x, WHITE[k], wv)); },
        mat: () => COAT, flow: () => new V3(0, -1, 0),
        sculpt: (P, Nn, t, a) => (L.front ? 0.008 * Math.exp(-Math.pow((P.y - 0.53) / 0.03, 2)) : 0.01 * Math.exp(-Math.pow((P.y - 0.57) / 0.04, 2)) * sstep(0.0, -0.6, Math.sin(a))) + 0.006 * Math.exp(-Math.pow((P.y - 0.2) / 0.03, 2)) });
      // hoof: a flared horn cone with a flat sole
      const top = jj.F.clone().lerp(jj.H, 0.6), gnd = jj.H.clone(); gnd.y = 0; gnd.addScaledVector(new V3(0, 0, 1), 0.012);
      tube(bb, A, [{ p: top.clone().lerp(jj.F, 0.12), rx: 0.04, ru: 0.04, rd: 0.04 }, { p: top, rx: 0.046, ru: 0.047, rd: 0.045 }, { p: top.clone().lerp(gnd, 0.55), rx: 0.054, ru: 0.06, rd: 0.05 }, { p: gnd.clone().add(new V3(0, 0.004, 0)), rx: 0.06, ru: 0.068, rd: 0.052 }, { p: gnd.clone().add(new V3(0, -0.01, 0)), rx: 0.058, ru: 0.065, rd: 0.05 }],
        { per: 3, seg: 22, cap0: false, side: new V3(1, 0, 0), floor: 0, dome: 0.01, wt: [[L.k + 'pas', 1]], col: () => HOOF, mat: () => [0.4, 0, 0, 1], flow: () => new V3(0, -1, 0) });
    });
    // eyes (dark, with a pale ring of sclera only at the very edge) and the bridle
    const eb = new Bld();
    for (const sd of [-1, 1]) {
      const a = sd < 0 ? Math.PI - 0.5 : 0.5, s = surf(headRings, 0.19, a, -0.012), c = s.p, out = s.n.clone();
      const g = new THREE.SphereGeometry(0.023, 24, 16), pa = g.attributes.position, na = g.attributes.normal;
      const q = new THREE.Quaternion().setFromUnitVectors(new V3(0, 0, 1), out);
      const base = eb.n;
      for (let k = 0; k < pa.count; k++) {
        const lp = new V3(pa.getX(k), pa.getY(k), pa.getZ(k)), nn = new V3(na.getX(k), na.getY(k), na.getZ(k));
        const ang = Math.acos(clamp(nn.z, -1, 1));
        const col = ang < 0.75 ? (ang < 0.32 && Math.abs(nn.y) < 0.12 ? [0.01, 0.01, 0.012] : [0.1, 0.055, 0.03]) : ang < 0.9 ? [0.55, 0.45, 0.4] : [0.15, 0.08, 0.06];
        lp.applyQuaternion(q).add(c); nn.applyQuaternion(q);
        eb.v(lp, nn, col, [0.05, 0, 0, 6], UP, [[A.B.head, 1]]);
      }
      const ix = g.index.array; for (let k = 0; k < ix.length; k += 3) eb.t(base + ix[k], base + ix[k + 1], base + ix[k + 2]);
    }
    const LEATHER = [0.035, 0.028, 0.025], STEEL = [0.72, 0.72, 0.7], LM = [0.4, 0.1, 0, 4], SM = [0.25, 0, 0, 5];
    const tb = new Bld(), headW = [[A.B.head, 1]];
    const ringAt = (t, off) => { const pts = [], nrm = []; for (let k = 0; k < 40; k++) { const s = surf(headRings, t, k / 40 * TAU, off); pts.push(s.p); nrm.push(s.n); } return [pts, nrm]; };
    { const [p1, n1] = ringAt(0.6, 0.006); strap(tb, A, p1, n1, 0.028, 0.006, true, LEATHER, LM, headW); }       // noseband
    { const [p1, n1] = ringAt(0.085, 0.006); strap(tb, A, p1, n1, 0.022, 0.006, true, LEATHER, LM, headW); }     // crownpiece and browband
    for (const sd of [-1, 1]) {                                                                                 // cheek pieces down to the bit
      const pts = [], nrm = [];
      for (let k = 0; k <= 14; k++) { const t = mix(0.085, 0.93, k / 14), a = (sd < 0 ? Math.PI : 0) + sd * mix(-0.15, -0.55, k / 14); const s = surf(headRings, t, a, 0.007); pts.push(s.p); nrm.push(s.n); }
      strap(tb, A, pts, nrm, 0.02, 0.005, false, LEATHER, LM, headW);
      const bit = surf(headRings, 0.94, (sd < 0 ? Math.PI : 0) + sd * -0.6, 0.012);                                  // bit ring
      const tor = new THREE.TorusGeometry(0.03, 0.0042, 8, 24), q = new THREE.Quaternion().setFromUnitVectors(new V3(0, 0, 1), bit.n);
      const pa = tor.attributes.position, na = tor.attributes.normal, base = tb.n;
      for (let k = 0; k < pa.count; k++) { const lp = new V3(pa.getX(k), pa.getY(k), pa.getZ(k)).applyQuaternion(q).add(bit.p); tb.v(lp, new V3(na.getX(k), na.getY(k), na.getZ(k)).applyQuaternion(q), STEEL, SM, UP, headW); }
      const ix = tor.index.array; for (let k = 0; k < ix.length; k += 3) tb.t(base + ix[k], base + ix[k + 1], base + ix[k + 2]);
    }
    { const pts = [], nrm = []; for (let k = 0; k <= 16; k++) { const a = mix(-0.25, -Math.PI + 0.25, k / 16); const s = surf(headRings, 0.14 + 0.06 * Math.sin(Math.PI * k / 16), a, 0.02 + 0.03 * Math.sin(Math.PI * k / 16)); pts.push(s.p); nrm.push(s.n); } strap(tb, A, pts, nrm, 0.016, 0.005, false, LEATHER, LM, headW); }   // throatlatch
    // mane, forelock and tail
    const hb = new Bld(), R = rng(31), list = [];
    const nW = (P) => weightsFor(A, P, [['neck1', 1], ['neck2', 1], ['head', 0.5], ['chest', 0.5]]);
    for (let i = 0; i < 340; i++) {
      const u = R(), t = mix(0.93, 0.32, u), sd = R() < 0.72 ? 1 : -1;  // along the crest from the poll to the withers; most of it falls to the right
      const s = surf(neckRings, t, Math.PI / 2 - sd * R() * 0.25, 0.0);
      const len = (0.15 + 0.12 * Math.sin(Math.PI * u)) * (0.75 + 0.45 * R()), pts = [], p = s.p.clone(), d = s.n.clone().multiplyScalar(0.6).add(new V3(sd * 0.6, 0.05, 0)).normalize();
      for (let k = 0; k < 7; k++) {
        pts.push(p.clone()); d.add(new V3(0, -0.45, 0)).normalize();
        p.addScaledVector(d, len / 6);
        outside(neckRings, p, 0.012);                               // the hair lies on the neck, never inside it
      }
      const wv = nW(pts[0]);
      list.push({ pts, w: 0.006 + 0.004 * R(), col: MANE.map((x) => x * (0.85 + 0.3 * R())), seed: R(), out: s.n, wt: () => wv });
    }
    for (let i = 0; i < 40; i++) {                                // forelock between the ears, down the forehead
      const s = surf(headRings, 0.05 + 0.04 * R(), Math.PI / 2 + (R() - 0.5) * 0.9, 0.004), pts = [], p = s.p.clone();
      const len = 0.12 + 0.08 * R(), d = hdir.clone().addScaledVector(s.n, 0.15).normalize();
      for (let k = 0; k < 6; k++) { pts.push(p.clone()); p.addScaledVector(d, len / 5); const sn = surf(headRings, clamp(0.05 + (k + 1) * len / 5 / hl, 0, 1), Math.PI / 2 + (s.p.x - J.N[2].x) * 3, 0.006); p.lerp(sn.p, 0.6); }
      list.push({ pts, w: 0.005 + 0.003 * R(), col: MANE.map((x) => x * (0.85 + 0.3 * R())), seed: R(), out: s.n, wt: () => [[A.B.head, 1]] });
    }
    const TP = A.tailP;
    const tailAt = (sLen) => { let acc = 0; for (let i = 0; i < sp.tail.segs.length; i++) { const l = sp.tail.segs[i]; if (sLen <= acc + l || i === sp.tail.segs.length - 1) return TP[i].clone().lerp(TP[i + 1], clamp((sLen - acc) / l, 0, 1.2)); acc += l; } return TP[TP.length - 1].clone(); };
    const tailW = (P) => weightsFor(A, P, sp.tail.segs.map((_, i) => ['tail' + i, 1]));
    for (let i = 0; i < 300; i++) {
      const s0 = R() * 0.34, ang = R() * TAU, len = (0.62 + 0.3 * R()) * (1 - s0 * 0.4), pts = [];
      for (let k = 0; k < 9; k++) {
        const sl = s0 + len * k / 8, c = tailAt(sl), spread = 0.03 + 0.06 * (k / 8) + 0.02 * R();
        pts.push(c.add(new V3(Math.cos(ang) * spread, 0, Math.sin(ang) * spread * 0.7)));
      }
      list.push({ pts, w: 0.007 + 0.004 * R(), col: MANE.map((x) => x * (0.75 + 0.35 * R())), seed: R(), out: new V3(Math.cos(ang), 0, Math.sin(ang)), wt: (P) => tailW(P) });
    }
    strands(hb, list);
    const coatMat = makeMat(rigU), eyeMat = makeMat(rigU), tackMat = makeMat(rigU), hairMat = makeMat(rigU, { HAIR: 1 });
    hairMat.side = THREE.DoubleSide;
    const body = part(A, bb, coatMat); addInk(A, body, rigU);
    part(A, eb, eyeMat); part(A, tb, tackMat); part(A, hb, hairMat, { autoN: false });
    return A;
  }

  /* ---------------------------------------------------------------- the dog */
  function buildDog() {
    const A = makeAnimal(DOG), sp = DOG, rigU = { value: new THREE.Vector2() };
    A.rigU = rigU;
    A.bindEars = () => {
      const N2 = A.J.N[2], N3 = A.J.N[3], hd = new V3().subVectors(N3, N2).normalize();
      for (const [n, sd] of [['earL', -1], ['earR', 1]]) {
        const a = N2.clone().addScaledVector(hd, 0.045).add(new V3(sd * 0.042, 0.03, 0)), b = a.clone().add(new V3(sd * 0.026, -0.056, 0.01));
        const bn = A.bones[A.B[n]]; bn.a.copy(a); bn.b.copy(b);
        _d.subVectors(b, a).normalize(); _e.set(0, 0, 1).addScaledVector(_d, -_d.z).normalize(); bn.bind.makeBasis(_e, _d, new V3().crossVectors(_e, _d)).setPosition(a);
      }
      const jb = A.bones[A.B.jaw], hinge = N2.clone().addScaledVector(hd, 0.07).add(new V3(0, -0.035, 0)), chin = N2.clone().addScaledVector(hd, 0.215).add(new V3(0, -0.04, 0));
      jb.a.copy(hinge); jb.b.copy(chin); _d.subVectors(chin, hinge).normalize(); _e.set(1, 0, 0); jb.bind.makeBasis(_e, _d, new V3().crossVectors(_e, _d)).setPosition(hinge);
    };
    A.solve(true); finishBind(A);
    const J = A.J;
    const RED = [0.72, 0.34, 0.12], LIGHT = [0.84, 0.52, 0.27], WHITE = [0.92, 0.9, 0.86];
    const coat = (P, k = 0) => RED.map((x, i) => x * (0.92 + 0.1 * Math.sin(P.x * 40 + P.z * 23) * 0.3 + k));
    const M = (fur, kind = 0, rough = 0.55) => [rough, 0.25, fur, kind];
    const bb = new Bld();
    const flowBack = (P, N, T) => { const fl = T.clone().negate().multiplyScalar(0.8).add(new V3(0, -0.6, 0)); return fl.addScaledVector(N, -fl.dot(N)).normalize(); };
    // body: white blaze on the chest, lighter belly
    const BODY = [[-0.345, 0.415, 0.035, 0.03, 0.035], [-0.32, 0.418, 0.085, 0.07, 0.09], [-0.25, 0.41, 0.105, 0.08, 0.115], [-0.13, 0.42, 0.1, 0.07, 0.1], [0.0, 0.415, 0.12, 0.08, 0.14],
      [0.12, 0.405, 0.13, 0.1, 0.165], [0.22, 0.4, 0.12, 0.1, 0.155], [0.29, 0.385, 0.095, 0.088, 0.12], [0.325, 0.38, 0.045, 0.04, 0.05]];
    const bodyW = [['pelvis', 1], ['loin', 1], ['chest', 1], ['neck1', 0.3], ['tail0', 0.15], ['LFscap', 0.3], ['RFscap', 0.3], ['LFhum', 0.12], ['RFhum', 0.12], ['LHfem', 0.15], ['RHfem', 0.15]];
    const bodyCol = (P, t, a) => {
      const belly = sstep(-0.3, -0.8, Math.sin(a)), chest = sstep(0.19, 0.27, P.z) * sstep(0.42, 0.36, P.y) * (1 - sstep(0.03, 0.07, Math.abs(P.x) - (0.42 - P.y) * 0.3));
      return coat(P).map((x, i) => mix(mix(x, LIGHT[i], belly * 0.6), WHITE[i], chest));
    };
    tube(bb, A, BODY.map(([z, cy, rx, ru, rd]) => ({ p: new V3(0, cy, z), rx, ru, rd })), { per: 6, seg: 36, wt: bodyW, col: bodyCol,
      mat: (P, t, a) => M(mix(0.018, 0.034, sstep(-0.2, -0.9, Math.sin(a))) + 0.01 * sstep(0.15, 0.3, P.z)), flow: (P, N, t, a, T) => flowBack(P, N, T) });
    // neck with a ruff, white down the throat
    const N = J.N, nkp = (u) => u < 0 ? N[0].clone().addScaledVector(new V3().subVectors(N[1], N[0]).normalize(), u * sp.neck.l1) : N[Math.floor(clamp(u, 0, 1.999))].clone().lerp(N[Math.floor(clamp(u, 0, 1.999)) + 1], u - Math.floor(clamp(u, 0, 1.999)));
    const NECK = [[-0.35, 0.09, 0.085, 0.11], [0, 0.077, 0.072, 0.088], [1, 0.062, 0.057, 0.066], [1.8, 0.052, 0.047, 0.055], [2.2, 0.042, 0.036, 0.04]];
    const neckRings = tube(bb, A, NECK.map(([uu, rx, ru, rd]) => ({ p: nkp(uu), rx, ru, rd })), { per: 4, seg: 28, cap0: false, wt: [['chest', 1], ['neck1', 1], ['neck2', 1], ['head', 0.5]],
      col: (P, t, a) => { const th = sstep(-0.55, -0.9, Math.sin(a)) * sstep(0.05, 0.25, t) * sstep(1.0, 0.75, t); return coat(P).map((x, i) => mix(x, WHITE[i], th)); },
      mat: (P, t) => M(mix(0.038, 0.016, t)), flow: (P, Nn, t, a, T) => flowBack(P, Nn, T.clone().negate()) });
    // head: skull, stop, muzzle; nose leather
    const hdir = new V3().subVectors(N[3], N[2]), hl = hdir.length(); hdir.normalize();
    const hp = (t) => N[2].clone().addScaledVector(hdir, t * hl);
    const HEAD = [[0, 0.04, 0.032, 0.032, 0], [0.06, 0.056, 0.048, 0.047, 0], [0.2, 0.066, 0.054, 0.05, 0.004], [0.36, 0.06, 0.048, 0.046, 0], [0.5, 0.042, 0.032, 0.038, -0.01], [0.64, 0.035, 0.028, 0.032, -0.012], [0.8, 0.032, 0.026, 0.027, -0.013], [0.93, 0.028, 0.023, 0.02, -0.013], [1, 0.014, 0.013, 0.011, -0.013]];
    const headRings = tube(bb, A, HEAD.map(([t, rx, ru, rd, oy]) => ({ p: hp(t), rx, ru, rd, oy })), { per: 5, seg: 30, wt: [['neck2', 0.2], ['head', 1]],
      col: (P, t, a) => { let c = coat(P, -0.04); if (t > 0.5 && Math.sin(a) < -0.2) c = c.map((x, i) => mix(x, LIGHT[i], 0.4)); const lip = sstep(0.55, 0.7, t) * Math.exp(-Math.pow((Math.sin(a) + 0.75) / 0.12, 2)); return c.map((x) => mix(x, 0.07, lip)); },
      mat: (P, t, a) => t > 0.5 && Math.sin(a) < -0.6 ? [0.35, 0, 0, 3] : M(mix(0.012, 0.004, sstep(0.4, 0.7, t))), flow: (P, Nn, t, a, T) => T.clone().negate() });
    { const s = surf(headRings, 0.985, Math.PI / 2, -0.004); const c = s.p;                                                       // nose
      tube(bb, A, [{ p: c.clone().addScaledVector(hdir, -0.012), rx: 0.016, ru: 0.012, rd: 0.012 }, { p: c, rx: 0.019, ru: 0.014, rd: 0.013 }, { p: c.clone().addScaledVector(hdir, 0.01), rx: 0.013, ru: 0.01, rd: 0.009 }],
        { per: 3, seg: 18, dome: 0.8, wt: [['head', 1]], col: (P, t, a) => Math.abs(Math.cos(a)) > 0.5 && t > 0.6 ? [0.05, 0.03, 0.03] : [0.32, 0.18, 0.16], mat: () => [0.2, 0, 0, 2] }); }
    // lower jaw with a tongue
    const jb = A.bones[A.B.jaw];
    tube(bb, A, [{ p: jb.ba.clone(), rx: 0.03, ru: 0.012, rd: 0.018 }, { p: jb.ba.clone().lerp(jb.bb, 0.5), rx: 0.026, ru: 0.01, rd: 0.016 }, { p: jb.bb.clone(), rx: 0.016, ru: 0.008, rd: 0.012 }],
      { per: 5, seg: 20, wt: [['jaw', 1]], col: (P, t, a) => Math.sin(a) > 0.6 ? [0.62, 0.24, 0.26] : coat(P, -0.02).map((x, i) => mix(x, LIGHT[i], 0.4)), mat: (P, t, a) => Math.sin(a) > 0.6 ? [0.3, 0, 0, 3] : M(0.006) });
    // eyes: amber iris, round pupil
    const eb = new Bld();
    for (const sd of [-1, 1]) {
      const a = sd < 0 ? Math.PI - 0.62 : 0.62, s = surf(headRings, 0.36, a, -0.005);
      const g = new THREE.SphereGeometry(0.0095, 20, 14), pa = g.attributes.position, na = g.attributes.normal, q = new THREE.Quaternion().setFromUnitVectors(new V3(0, 0, 1), s.n.clone().lerp(hdir, 0.25).normalize()), base = eb.n;
      for (let k = 0; k < pa.count; k++) {
        const nn = new V3(na.getX(k), na.getY(k), na.getZ(k)), ang = Math.acos(clamp(nn.z, -1, 1));
        const col = ang < 0.3 ? [0.01, 0.008, 0.008] : ang < 0.72 ? [0.48, 0.24, 0.07].map((x) => x * (0.7 + 0.5 * (ang - 0.3) / 0.42)) : ang < 0.82 ? [0.05, 0.03, 0.02] : [0.4, 0.3, 0.27];
        eb.v(new V3(pa.getX(k), pa.getY(k), pa.getZ(k)).applyQuaternion(q).add(s.p), nn.applyQuaternion(q), col, [0.05, 0, 0, 6], UP, [[A.B.head, 1]]);
      }
      const ix = g.index.array; for (let k = 0; k < ix.length; k += 3) eb.t(base + ix[k], base + ix[k + 1], base + ix[k + 2]);
    }
    // drop ears
    for (const [n] of [['earL'], ['earR']]) {
      const bn = A.bones[A.B[n]];
      tube(bb, A, [[0, 0.02], [0.3, 0.027], [0.7, 0.02], [1, 0.004]].map(([t, wd]) => ({ p: bn.ba.clone().lerp(bn.bb, t), rx: wd, ru: 0.005, rd: 0.004 })), { per: 4, seg: 14, side: new V3(0, 0, 1),
        wt: (P, t) => t < 0.15 ? [[A.B[n], 0.5], [A.B.head, 0.5]] : [[A.B[n], 1]], col: (P) => coat(P, -0.08), mat: () => M(0.012), flow: (P, Nn, t, a, T) => T.clone() });
    }
    // legs with white paws
    const FRONT = [['hum', 0, 0.042, 0.045, 0.045], ['hum', 0.6, 0.036, 0.04, 0.04], ['rad', 0, 0.03, 0.03, 0.036], ['rad', 0.3, 0.022, 0.02, 0.026], ['rad', 0.9, 0.017, 0.016, 0.018], ['can', 0.1, 0.018, 0.016, 0.018], ['can', 0.9, 0.017, 0.016, 0.017]];
    const HIND = [['fem', 0, 0.05, 0.055, 0.055], ['fem', 0.5, 0.045, 0.05, 0.055], ['tib', 0, 0.036, 0.038, 0.045], ['tib', 0.4, 0.026, 0.022, 0.034], ['tib', 0.95, 0.016, 0.016, 0.02], ['can', 0.1, 0.016, 0.016, 0.02], ['can', 0.9, 0.016, 0.016, 0.017]];
    LEGS.forEach((L, i) => {
      const jl = { hum: ['S', 'E'], fem: ['S', 'E'], rad: ['E', 'K'], tib: ['E', 'K'], can: ['K', 'F'] }, jj = J.leg[i];
      const secs = (L.front ? FRONT : HIND).map(([bn, t, rx, rf, rbk]) => ({ p: jj[jl[bn][0]].clone().lerp(jj[jl[bn][1]], t), rx, ru: rf, rd: rbk }));
      const names = (L.front ? ['scap', 'hum', 'rad', 'can', 'pas'] : ['fem', 'tib', 'can', 'pas']).map((n) => [L.k + n, 1]);
      const sock = L.front ? 0.075 : 0.05;
      const legCol = (P, t, a) => coat(P, -0.03).map((x, k) => mix(mix(x, LIGHT[k], 0.3 * sstep(0.25, 0.1, P.y)), WHITE[k], sstep(sock + 0.01, sock - 0.01, P.y)));
      tube(bb, A, secs, { per: 4, seg: 18, cap0: false, side: new V3(1, 0, 0), wt: names.concat([[L.front ? 'chest' : 'pelvis', 0.25]]), col: legCol,
        mat: (P, t, a) => M(mix(0.008, 0.035, sstep(0.12, 0.3, P.y) * sstep(0.2, -0.7, Math.sin(a))) + 0.006), flow: () => new V3(0, -1, 0.15) });
      // paw: a padded oval with a flat sole
      const H = jj.H, fwd = new V3(0, 0, 1);
      tube(bb, A, [{ p: H.clone().addScaledVector(fwd, -0.03).setY(0.022), rx: 0.017, ru: 0.016, rd: 0.012 }, { p: H.clone().addScaledVector(fwd, -0.005).setY(0.018), rx: 0.024, ru: 0.017, rd: 0.016 }, { p: H.clone().addScaledVector(fwd, 0.022).setY(0.014), rx: 0.022, ru: 0.013, rd: 0.012 }],
        { per: 4, seg: 18, side: new V3(1, 0, 0), floor: 0.0, dome: 0.9, wt: [[L.k + 'pas', 1], [L.k + 'can', 0.08]], col: (P) => P.y < 0.004 ? [0.12, 0.08, 0.07] : WHITE, mat: (P) => P.y < 0.004 ? [0.6, 0, 0, 2] : M(0.008), flow: () => fwd.clone() });
    });
    // tail: fluffy, white tip
    const TP = A.tailP, tl = sp.tail.segs.length;
    const tailCtrl = [];
    for (let i = 0; i <= tl; i++) { const r0 = mix(0.026, 0.014, i / tl) * (i === tl ? 0.5 : 1); tailCtrl.push({ p: TP[i].clone(), rx: r0, ru: r0, rd: r0 }); }
    tube(bb, A, tailCtrl, { per: 3, seg: 14, wt: sp.tail.segs.map((_, i) => ['tail' + i, 1]).concat([['pelvis', 0.3]]),
      col: (P, t) => coat(P).map((x, i) => mix(x, WHITE[i], sstep(0.82, 0.9, t))), mat: (P, t) => M(mix(0.045, 0.06, Math.sin(Math.PI * Math.min(t * 1.4, 1)))), flow: (P, Nn, t, a, T) => T.clone().multiplyScalar(0.7).addScaledVector(Nn, 0.3) });
    // collar
    const tb = new Bld(), nWt = [[A.B.neck1, 0.5], [A.B.neck2, 0.5]];
    { const pts = [], nrm = []; for (let k = 0; k < 36; k++) { const s = surf(neckRings, 0.5, k / 36 * TAU, 0.008); pts.push(s.p); nrm.push(s.n); } strap(tb, A, pts, nrm, 0.016, 0.005, true, [0.16, 0.08, 0.05], [0.4, 0.1, 0, 4], nWt); }
    const coatMat = makeMat(rigU), eyeMat = makeMat(rigU), tackMat = makeMat(rigU);
    const body = part(A, bb, coatMat); addShells(A, body, rigU, 14); addInk(A, body, rigU);
    part(A, eb, eyeMat); part(A, tb, tackMat);
    return A;
  }

  /* ---------------------------------------------------------------- motion */
  function gaitBlend(sp, v) {
    const gs = sp.gaits; let i = 0;
    while (i < gs.length - 1 && v > gs[i + 1].v) i++;
    const a = gs[i], b = gs[Math.min(i + 1, gs.length - 1)], k = a === b ? 0 : clamp((v - a.v) / (b.v - a.v), 0, 1);
    const out = {};
    for (const key of ['duty', 'f', 'flexF', 'foldF', 'tiltH', 'flexH', 'nod', 'flex']) out[key] = mix(a[key], b[key], k);
    out.lift = [mix(a.lift[0], b.lift[0], k), mix(a.lift[1], b.lift[1], k)];
    out.off = a.off.map((o, j) => { const d = wrapA((b.off[j] - o) * TAU) / TAU; return o + d * k; });
    out.wa = 1 - k; out.a = a; out.b = b;
    if (v < gs[0].v) out.f = gs[0].f * (0.55 + 0.45 * v / gs[0].v);
    return out;
  }
  function stepAnimal(A, dt, time) {
    const sp = A.sp, Lk = A.lock;
    // body gait
    const gb = gaitBlend(sp, A.v); A.gait = gb;
    let f = gb.f, L = A.v * gb.duty / f;
    if (L > sp.reach) { f = A.v * gb.duty / sp.reach; L = sp.reach; }
    if (Lk && Lk.phase !== undefined) A.phase = Lk.phase; else A.phase += f * dt;
    const mv = sstep(0.03, 0.4, A.v), ph = A.phase;
    // bob, rock and spine flex from the two gaits being blended
    const bobOf = (g) => g.bobN === 2 ? -g.bob * Math.cos(TAU * 2 * (ph + 0.12)) : g.bob * Math.sin(TAU * (ph + 0.15));
    const bob = (bobOf(gb.a) * gb.wa + bobOf(gb.b) * (1 - gb.wa)) * mv;
    const rock = (gb.a.rock * gb.wa + gb.b.rock * (1 - gb.wa)) * Math.sin(TAU * (ph + 0.4)) * mv;
    A.flex = gb.flex * Math.cos(TAU * (ph - 0.1)) * mv * (1 - A.sit) * (1 - A.rear);
    const nod = gb.nod * Math.sin(TAU * (gb.a.bobN === 2 ? 2 : 1) * ph + 1) * mv;
    // feet
    const fr = A.frame; fr.f.set(Math.sin(A.h), 0, Math.cos(A.h)); fr.r.set(Math.cos(A.h), 0, -Math.sin(A.h));
    let gF = 0, gR = 0;
    LEGS.forEach((Lg, i) => {
      const d = Lg.front ? sp.front : sp.hind, lg = A.legs[i];
      const p = fract(ph + gb.off[i]);
      let zo = 0, lift = 0, flex = 0, can = d.canA;
      const liftA = gb.lift[Lg.front ? 0 : 1] * mv;
      if (p < gb.duty) { const s = p / gb.duty; zo = L * (0.5 - s); can = d.canA + (Lg.front ? 0.12 : 0.1) * (s - 0.5) * 2 * mv; }
      else {
        const s = (p - gb.duty) / (1 - gb.duty), e = 0.5 - 0.5 * Math.cos(Math.PI * s), arc = Math.sin(Math.PI * Math.pow(s, 0.75));
        zo = L * (-0.5 + e); lift = liftA * arc;
        flex = (Lg.front ? gb.flexF : gb.flexH) * arc * mv;
        can = Lg.front ? d.canA - gb.foldF * arc * mv : d.canA + gb.tiltH * arc * mv;
      }
      // sitting tucks the hind feet forward and lays the hocks down; rearing keeps the hind feet planted under the hips
      let fz = d.foot[1] + zo;
      if (!Lg.front) { fz += A.sit * 0.09 + A.rear * 0.07; can = mix(can, 1.45, A.sit); flex *= 1 - A.sit; }
      const wx = A.x + fr.r.x * Lg.sd * d.foot[0] + fr.f.x * fz, wz = A.z + fr.r.z * Lg.sd * d.foot[0] + fr.f.z * fz;
      const g = gAt(wx, wz);
      lg.H.set(wx, g + lift, wz); lg.flexP = flex; lg.canA = can; lg.reach = 0;
      lg.dzS = Lg.front ? 0.04 * Math.sin(TAU * (p - gb.duty * 0.5)) * mv * (sp.name === 'dog' ? 0.5 : 1) : 0;
      const gn = gAt(A.x + fr.r.x * Lg.sd * d.foot[0] + fr.f.x * d.foot[1], A.z + fr.r.z * Lg.sd * d.foot[0] + fr.f.z * d.foot[1]);
      if (Lg.front) gF += gn * 0.5; else gR += gn * 0.5;
    });
    // rearing: the front paws go to their targets (on the horse's foreleg)
    if (A.rear > 0.01 && A.pawT) for (const i of [0, 1]) { const lg = A.legs[i]; lg.H.lerp(A.pawT[i], A.rear); lg.reach = A.rear; lg.flexP *= 1 - A.rear; }
    const wb = sp.front.foot[1] - sp.hind.foot[1];
    const [, ay] = sp.anchor;
    const sitH = sp.name === 'dog' ? 0.14 : ay, rearH = sp.name === 'dog' ? 0.33 : ay;
    A.pitch = Math.atan2(gF - gR, wb) + rock + A.sit * 0.62 + A.rear * 1.12;
    A.rearY = gR + ay + bob - A.sit * (ay - sitH) - A.rear * (ay - rearH) - sstep(6, 12, A.v) * ay * 0.02;
    // lean into turns
    A.roll += (clamp(-A.w * A.v * 0.035, -0.14, 0.14) - A.roll) * Math.min(1, dt * 5);
    // neck: graze, alert, gallop stretch, nod, and turning the head toward what it looks at
    const nk = sp.neck, run = sstep(4.5, 9, A.v);
    let e1 = mix(nk.e1, nk.graze[0], A.graze) + A.alert * 0.15 - run * 0.28 + nod * 0.6;
    let e2 = mix(nk.e2, nk.graze[1], A.graze) + A.alert * 0.1 - run * 0.3 + nod;
    let eh = mix(nk.eh, nk.graze[2], A.graze) + run * 0.22 - nod * 0.5 + (sp.name === 'dog' ? A.sit * 0.3 : 0);
    let yawT = 0;
    if (A.look && A.lookW > 0.01) {
      const dx = A.look.x - A.x, dz = A.look.z - A.z;
      yawT = clamp(wrapA(Math.atan2(dx, dz) - A.h), -1.1, 1.1) * A.lookW;
      const N2 = A.J.N[2], el = Math.atan2(A.look.y - N2.y, Math.max(Math.hypot(A.look.x - N2.x, A.look.z - N2.z), 0.2));
      eh = mix(eh, clamp(el + (sp.name === 'horse' ? -0.35 : 0), -1.45, 0.6), A.lookW * 0.8);
      if (el < -0.3) { e1 = mix(e1, e1 - 0.45, A.lookW * sstep(-0.3, -0.9, el)); e2 = mix(e2, e2 - 0.6, A.lookW * sstep(-0.3, -0.9, el)); }
      if (el > 0.25) { e1 += 0.2 * A.lookW; e2 += 0.15 * A.lookW; }
    }
    if (A.graze > 0.5) yawT += Math.sin(time * 0.35 + A.seed) * 0.35 * A.graze;
    const kk = Math.min(1, dt * 4);
    A.ne[0] += (e1 - A.ne[0]) * kk; A.ne[1] += (e2 - A.ne[1]) * kk; A.ne[2] += (eh - A.ne[2]) * kk; A.yaw += (yawT - A.yaw) * Math.min(1, dt * 3);
    if (Lk) { if (Lk.snap) { A.ne = [e1, e2, eh]; A.yaw = yawT; } }
    // ears
    for (let i = 0; i < 2; i++) {
      if (Math.random() < dt * 0.25) A.earFlick[i] = 1;
      A.earFlick[i] = Math.max(0, A.earFlick[i] - dt * 3);
      const fl = Math.sin(A.earFlick[i] * Math.PI) * 0.6 * (i ? 1 : -1);
      if (sp.name === 'horse') {
        const fwd = A.look && A.lookW > 0.3 ? 0.3 : 0, back = run * 0.5;
        A.ear[i][0] += ((fwd - back + Math.sin(time * 0.6 + i * 2) * 0.12 * A.graze) - A.ear[i][0]) * Math.min(1, dt * 6);
        A.ear[i][1] += ((i ? -1 : 1) * (0.15 + fl * 0.5) - A.ear[i][1]) * Math.min(1, dt * 6);
      } else {
        A.ear[i][0] = 0.25 * bob / 0.02 * mv * 0.4 + Math.sin(time * 9 + i) * 0.04 * run - A.alert * 0.2;
        A.ear[i][1] = (i ? 1 : -1) * (fl * 0.25 - run * 0.3);
      }
    }
    // dog: panting jaw and tail wag
    if (sp.name === 'dog') {
      A.pant = clamp((A.pant || 0) + dt * (A.v > 4 ? 0.25 : -0.05), 0, 1);
      A.jaw = (0.08 + 0.12 * (0.5 + 0.5 * Math.sin(time * 18))) * A.pant + 0.02;
    }
    // tail chain
    tailStep(A, dt, time);
  }
  function tailStep(A, dt, time) {
    const sp = A.sp, tr = sp.tail, P = A.tailP, Q = A.tailQ, n = tr.segs.length, fr = A.frame;
    A.solve(false);                                                        // body first: the tail hangs from the pelvis
    const root = new V3(...tr.root).applyMatrix4(A.bones[A.B.pelvis].S);
    if (!A.tailInit || (A.lock && A.lock.snap)) { P[0].copy(root); for (let i = 0; i < n; i++) { const d = new V3(...tr.rest[i]).normalize(); const wd = fr.ex.clone().multiplyScalar(d.x).addScaledVector(fr.ey, d.y).addScaledVector(fr.ez, d.z); P[i + 1].copy(P[i]).addScaledVector(wd, tr.segs[i]); } for (let i = 0; i <= n; i++) Q[i].copy(P[i]); A.tailInit = true; }
    const up = sstep(4, 9, A.v) * 0.8 + A.tailUp, wag = A.wag, steps = Math.max(1, Math.ceil(dt / (1 / 120))), h = dt / steps;
    const rest = new V3(), tmp = new V3(), lift = new V3(...tr.up).normalize();
    for (let s = 0; s < steps; s++) {
      P[0].copy(root); Q[0].copy(root);
      for (let i = 1; i <= n; i++) { tmp.subVectors(P[i], Q[i]).multiplyScalar(0.94); Q[i].copy(P[i]); P[i].add(tmp); P[i].y -= 2.5 * h * h; }
      for (let it = 0; it < 3; it++) for (let i = 1; i <= n; i++) {
        const d0 = new V3(...tr.rest[i - 1]).normalize().lerp(lift, clamp(up, 0, 1)).normalize();
        const sw = (A.sp.name === 'dog' ? Math.sin(time * 15) * 0.9 * wag : Math.sin(time * 2.1) * 0.25 * (A.swish || 0)) * (0.4 + i / n);
        rest.copy(fr.ex).multiplyScalar(d0.x + sw).addScaledVector(fr.ey, d0.y).addScaledVector(fr.ez, d0.z).normalize();
        tmp.copy(P[i - 1]).addScaledVector(rest, tr.segs[i - 1]);
        P[i].lerp(tmp, tr.stiff[i - 1]);
        tmp.subVectors(P[i], P[i - 1]); const l = tmp.length() || 1; P[i].copy(P[i - 1]).addScaledVector(tmp, tr.segs[i - 1] / l);
        // stay behind the hindquarters and above the ground
        tmp.subVectors(P[i], fr.R); const zl = tmp.dot(fr.ez), lim = A.sp.name === 'horse' ? -0.42 : -0.1;
        if (zl > lim && tmp.dot(fr.ey) > -A.sp.anchor[1] * 0.85) P[i].addScaledVector(fr.ez, lim - zl);
        const g = gAt(P[i].x, P[i].z) + 0.02; if (P[i].y < g) P[i].y = g;
      }
    }
    for (let i = 0; i < n; i++) { const bn = A.bones[A.B['tail' + i]]; _d.subVectors(P[i + 1], P[i]).normalize(); _e.copy(fr.ex).addScaledVector(_d, -fr.ex.dot(_d)).normalize(); bn.cur.makeBasis(_e, _d, new V3().crossVectors(_e, _d)).setPosition(P[i]); }
  }

  /* ---------------------------------------------------------------- steering and behaviour */
  function steer(A, dt, wantV, wantH) {
    const sp = A.sp, accel = sp.name === 'horse' ? 3.2 : 6, decel = sp.name === 'horse' ? 4.5 : 9;
    A.v = Math.max(0, A.v + clamp(wantV - A.v, -decel * dt, accel * dt));
    if (wantH !== null) {
      const ωmax = mix(sp.turn[0], sp.turn[1], clamp(A.v / sp.vRun, 0, 1));
      const dh = wrapA(wantH - A.h), ω = clamp(dh * 3.5, -ωmax, ωmax);
      A.w += (ω - A.w) * Math.min(1, dt * 8);
    } else A.w += (0 - A.w) * Math.min(1, dt * 8);
    A.h = wrapA(A.h + A.w * dt);
    let nx = A.x + Math.sin(A.h) * A.v * dt, nz = A.z + Math.cos(A.h) * A.v * dt;
    if (!walkable(nx, nz)) { A.v *= 0.5; A.blocked = (A.blocked || 0) + dt; return; }
    A.blocked = 0;
    [nx, nz] = pushOut(nx, nz, sp.rad);
    A.x = nx; A.z = nz;
  }
  const horse = buildHorse(), dog = buildDog();
  const ALL = [horse, dog];
  function place(A, x, z, h) { A.x = x; A.z = z; A.h = h; A.v = 0; A.tailInit = false; }
  function pickTarget(A, home, dmin, dmax) {
    for (let k = 0; k < 16; k++) {
      const a = Math.random() * TAU, d = mix(dmin, dmax, Math.random());
      let tx = A.x + Math.sin(a) * d, tz = A.z + Math.cos(a) * d;
      if (Math.hypot(tx - home.x, tz - home.z) > home.r) { tx = mix(tx, home.x, 0.6); tz = mix(tz, home.z, 0.6); }
      let ok = true; const L = Math.hypot(tx - A.x, tz - A.z);
      for (let s = 2; s < L; s += 2) { const q = s / L; if (!walkable(mix(A.x, tx, q), mix(A.z, tz, q))) { ok = false; break; } }
      if (ok && walkable(tx, tz)) return { x: tx, z: tz };
    }
    return { x: home.x, z: home.z };
  }
  const toward = (A, tx, tz) => Math.atan2(tx - A.x, tz - A.z);
  const HOME = { x: 0, z: 0, r: 40 };
  function horseAI(A, dt, time, ctx) {
    const ai = A.ai; ai.t -= dt;
    let wantV = 0, wantH = null, graze = 0, alert = 0;
    const hero = ctx.hero, dHero = Math.hypot(hero.x - A.x, hero.z - A.z);
    if (ai.state === 'idle' || ai.state === 'graze') {
      graze = 1; ai.state = 'graze';
      if (ai.step > 0) { ai.step -= dt; wantV = 0.7; wantH = A.h + 0.3 * Math.sin(time * 0.3); }
      else if (Math.random() < dt * 0.06) ai.step = 1.5 + Math.random();
      if (ai.t < 0) { const r = Math.random(); ai.state = r < 0.82 ? 'wander' : 'run'; ai.speed = ai.state === 'run' ? (Math.random() < 0.5 ? 7.5 : 12) : (r < 0.55 ? 1.6 : 3.8); ai.tgt = pickTarget(A, HOME, ai.state === 'run' ? 25 : 8, ai.state === 'run' ? 45 : 22); }
    } else if (ai.state === 'wander' || ai.state === 'run') {
      const dx = ai.tgt.x - A.x, dz = ai.tgt.z - A.z, d = Math.hypot(dx, dz);
      wantH = Math.atan2(dx, dz); wantV = Math.min(ai.speed, Math.sqrt(2 * 3 * Math.max(d - 1, 0)) + 0.5);
      if (d < 1.5 || A.blocked > 0.6) { ai.state = 'graze'; ai.t = 7 + Math.random() * 10; A.blocked = 0; }
    }
    if (ai.greet) { wantV = 0; wantH = null; graze = 0; }
    // someone walks up: lift the head and watch them
    if (dHero < 7 && ctx.heroActive) { alert = 1; if (ai.state === 'graze') graze = 0; }
    A.alert += (alert - A.alert) * Math.min(1, dt * 2);
    A.graze += (graze * (1 - A.alert) - A.graze) * Math.min(1, dt * 1.2);
    A.look = ai.greet ? ai.greet.head : dHero < 9 && ctx.heroActive ? { x: hero.x, y: hero.y + 1.55, z: hero.z } : null;
    A.lookW += ((A.look ? 1 : 0) - A.lookW) * Math.min(1, dt * 2.5);
    A.swish = A.graze > 0.5 ? 1 : 0.3;
    steer(A, dt, wantV, wantH);
  }
  function dogAI(A, dt, time, ctx) {
    const ai = A.ai, H = horse, hero = ctx.hero; ai.t -= dt; ai.cool = (ai.cool || 0) - dt;
    let wantV = 0, wantH = null, sit = 0, rear = 0, look = null, wag = 0.25, tailUp = 0.2, alert = 0;
    const hf = new V3(Math.sin(H.h), 0, Math.cos(H.h)), hr = new V3(Math.cos(H.h), 0, -Math.sin(H.h));
    const hl = (x, z) => ({ x: H.x + hr.x * x + hf.x * z, z: H.z + hr.z * x + hf.z * z });
    const dHero = Math.hypot(hero.x - A.x, hero.z - A.z);
    if (ctx.heroActive && dHero < 10 && ai.cool < 0 && ai.state !== 'hero' && ai.state !== 'greet') { ai.state = 'hero'; ai.t = 7; }
    const go = (tx, tz, stop, vmax) => { const dx = tx - A.x, dz = tz - A.z, d = Math.hypot(dx, dz); if (d > stop) { wantH = Math.atan2(dx, dz); wantV = Math.min(vmax, (d - stop) * 1.8 + 0.6); } return d; };
    if (ai.state === 'idle' || ai.state === 'follow') {
      ai.state = 'follow';
      const side = H.v > 3 ? 1.6 : 1.3, t = hl(-side, H.v > 3 ? 0.4 : -0.6);
      const d = go(t.x, t.z, 0.6, Math.max(H.v * 1.15, 2.5) + (Math.hypot(t.x - A.x, t.z - A.z) > 8 ? 6 : 0));
      if (d < 0.8 && A.v < 0.3 && H.v < 0.3) { ai.idle = (ai.idle || 0) + dt; if (ai.idle > 2) { const r = Math.random(); ai.idle = 0; ai.state = r < 0.45 ? 'sit' : r < 0.75 ? 'greet' : 'zoom'; ai.t = ai.state === 'sit' ? 6 + Math.random() * 6 : ai.state === 'zoom' ? 6 + Math.random() * 4 : 12; ai.a = Math.atan2(A.x - H.x, A.z - H.z); } } else ai.idle = 0;
      look = H.graze > 0.5 ? null : { x: H.J.N[3].x, y: H.J.N[3].y, z: H.J.N[3].z };
      wag = 0.35; tailUp = H.v > 3 ? 0.4 : 0.15;
    } else if (ai.state === 'sit') {
      sit = 1; look = { x: H.J.N[2].x, y: H.J.N[2].y, z: H.J.N[2].z }; wag = 0.15;
      if (ai.t < 0 || H.v > 0.6) ai.state = 'follow';
    } else if (ai.state === 'zoom') {                                   // a burst of joy: wide laps around the horse
      ai.a += dt * 8.5 / 7; const t = { x: H.x + Math.sin(ai.a) * 7, z: H.z + Math.cos(ai.a) * 7 };
      wantH = Math.atan2(t.x - A.x, t.z - A.z); wantV = 8.5; tailUp = 0.7; wag = 0.1;
      if (ai.t < 0) ai.state = 'follow';
    } else if (ai.state === 'greet') {                                  // stand up against the horse's foreleg, as in the photo
      const spot = hl(0.42, 0.78), d = go(spot.x, spot.z, 0.08, 2.2);
      const headP = H.J.N[3];
      if (d < 0.25) { wantV = 0; wantH = toward(A, headP.x, headP.z); if (Math.abs(wrapA(wantH - A.h)) < 0.35) { rear = 1; H.ai.greet = { head: { x: A.J.N[3].x, y: A.J.N[3].y, z: A.J.N[3].z } }; } }
      look = { x: headP.x, y: headP.y, z: headP.z }; wag = 0.6; tailUp = 0.5;
      if (ai.t < 0 || H.v > 0.6) { ai.state = 'follow'; H.ai.greet = null; }
    } else if (ai.state === 'hero') {
      const f = new V3(hero.x - A.x, 0, hero.z - A.z); const d = f.length();
      go(hero.x, hero.z, 1.1, 8); look = { x: hero.x, y: hero.y + 1.5, z: hero.z }; wag = 1; tailUp = 0.6; alert = 1;
      if (d < 1.4 && A.v < 0.5) { wantH = toward(A, hero.x, hero.z); sit = 1; }
      if (ai.t < 0 || dHero > 16) { ai.state = 'follow'; ai.cool = 25; }
    }
    if (ai.state !== 'greet' && H.ai.greet) H.ai.greet = null;
    A.pawT = [hl(0.22, 0.6), hl(0.3, 0.66)].map((p, i) => new V3(p.x, gAt(p.x, p.z) + (i ? 0.86 : 0.8), p.z));
    A.sit += (sit - A.sit) * Math.min(1, dt * 3); A.rear += (rear - A.rear) * Math.min(1, dt * 2.5);
    A.alert += (alert - A.alert) * Math.min(1, dt * 3);
    A.look = look; A.lookW += ((look ? 1 : 0) - A.lookW) * Math.min(1, dt * 3);
    A.wag += (wag - A.wag) * Math.min(1, dt * 3); A.tailUp += (tailUp - A.tailUp) * Math.min(1, dt * 3);
    steer(A, dt, A.sit > 0.3 || A.rear > 0.3 ? Math.min(wantV, 0.3) : wantV, wantH);
  }
  function playerDrive(A, dt, inp) {
    const sp = A.sp, mag = Math.min(1, Math.hypot(inp.dx, inp.dz));
    const wantV = mag < 0.05 ? 0 : mag * (inp.sprint ? sp.vRun : sp.vTrot);
    const wantH = mag < 0.05 ? null : Math.atan2(inp.dx, inp.dz);
    A.graze += (0 - A.graze) * Math.min(1, dt * 2); A.sit += (0 - A.sit) * Math.min(1, dt * 4); A.rear += (0 - A.rear) * Math.min(1, dt * 4);
    A.alert += (0.4 - A.alert) * Math.min(1, dt * 2); A.look = null; A.lookW += (0 - A.lookW) * Math.min(1, dt * 3);
    if (sp.name === 'dog') { A.wag += (0.5 - A.wag) * dt * 2; A.tailUp += ((A.v > 3 ? 0.6 : 0.3) - A.tailUp) * dt * 2; } else A.swish = 0.2;
    // turning from a standstill: walk while turning rather than spinning in place
    let v = wantV; if (wantH !== null && Math.abs(wrapA(wantH - A.h)) > 1.2) v = Math.max(Math.min(v, 1.2), 0.9);
    steer(A, dt, v, wantH);
  }

  function setVisible(A, on) { A.visible = on; for (const P of A.parts) { P.mesh.visible = on; for (const e of P.extra) e.visible = on; } }
  function update(dt, time, ctx) {
    for (const A of ALL) {
      if (!A.visible) continue;
      if (A.lock) {                                                         // posed exactly (renders and tests)
        const L = A.lock; A.x = L.x ?? A.x; A.z = L.z ?? A.z; A.h = L.facing ?? A.h; A.v = L.speed || 0; A.w = 0;
        A.graze = L.graze || 0; A.sit = L.sit || 0; A.rear = L.rear || 0; A.alert = L.alert || 0; A.wag = L.wag ?? 0.3; A.tailUp = L.tailUp || 0;
        A.look = L.look || null; A.lookW = L.look ? 1 : 0;
        if (A === dog && L.rear) A.pawT = L.pawT || [0.22, 0.3].map((x, i) => { const hf = new V3(Math.sin(horse.h), 0, Math.cos(horse.h)), hr = new V3(Math.cos(horse.h), 0, -Math.sin(horse.h)); const p = new V3(horse.x, 0, horse.z).addScaledVector(hr, x).addScaledVector(hf, 0.6 + i * 0.06); p.y = gAt(p.x, p.z) + 0.8 + i * 0.06; return p; });
      } else if (ctx.control === A.sp.name) playerDrive(A, dt, ctx.input);
      else if (A === horse) horseAI(A, dt, time, ctx);
      else dogAI(A, dt, time, ctx);
      // keep clear of the shinobi and of each other
      const other = A === horse ? dog : horse;
      if (!A.lock && !(A === dog && dog.ai.state === 'greet')) {
        for (const o of [{ x: ctx.hero.x, z: ctx.hero.z, r: 0.35 }, { x: other.x, z: other.z, r: other.sp.rad }]) {
          const dx = A.x - o.x, dz = A.z - o.z, d = Math.hypot(dx, dz), m = A.sp.rad + o.r;
          if (d < m && d > 1e-4 && walkable(o.x + dx / d * m, o.z + dz / d * m)) { A.x = o.x + dx / d * m; A.z = o.z + dz / d * m; }
        }
      }
      A.rigU.value.set(A.x, A.z);
      stepAnimal(A, dt, time);
    }
    for (const A of ALL) if (A.visible) { A.solve(false); tailFix(A); skinAll(A); const real = U.uCharReal.value > 0.5; for (const P of A.parts) if (P.shells) for (const s of P.shells) s.visible = real; }
  }
  // the tail bones were set by the chain; solve() rebuilt them from the stored points, so nothing else to do
  function tailFix() {}
  // initial bind skin so a frozen first frame is valid
  for (const A of ALL) { place(A, 0, 0, 0); }
  return {
    horse, dog, list: ALL,
    place(name, x, z, h) { const A = name === 'horse' ? horse : dog; place(A, x, z, h); A.y = gAt(x, z); },
    setHome(x, z, r = 40) { HOME.x = x; HOME.z = z; HOME.r = r; },
    update, setVisible(on) { ALL.forEach((A) => setVisible(A, on)); },
    get(name) { const A = name === 'horse' ? horse : dog; return { x: A.x, y: gAt(A.x, A.z), z: A.z, h: A.h, v: A.v }; },
    lock(name, L) { const A = name === 'horse' ? horse : dog; A.lock = L; if (L) A.tailInit = false; },
    // where a shadow camera should look, and the head (first-person view)
    center(name, out) { const A = name === 'horse' ? horse : dog; return out.set(A.x, A.rearY - A.sp.anchor[1] * 0.35, A.z).addScaledVector(A.frame.f, A.sp.name === 'horse' ? 0.05 : 0.02); },
    eye(name, out) { const A = name === 'horse' ? horse : dog; const j = A.J.N; return out.copy(j[2]).lerp(j[3], 0.3).addScaledVector(UP, A.sp.name === 'horse' ? 0.12 : 0.05); },
    visible: () => horse.visible,
  };
};
})();
