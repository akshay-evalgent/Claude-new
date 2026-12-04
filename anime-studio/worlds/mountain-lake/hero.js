/* Shinobi rigs: two original characters built entirely in code and animated procedurally.

   Bodies are lofted from measured cross-sections at life size and realistic proportions (about seven and
   a half heads tall): a sculpted head with skull, brow ridge, nose, lips, chin and jaw; eyeballs with iris,
   pupil and cornea under moving eyelids and lashes; strand-clump hair; articulated fingers; layered
   costumes with folds, belts, pouches, straps and engraved metal.

   Two looks share the same geometry (U.uCharReal):
     realistic  physically based light: GGX specular with a sky reflection, wrapped subsurface skin,
                woven cloth with sheen, leather grain, brushed metal, Kajiya-Kay hair, wet eyes, and
                self and cast shadows from the world's sun shadow maps
     anime      flat cel bands and an inverted-hull ink outline

   Faces are rigged (jaw, smile, frown, wide, snarl, brows, furrow, cheeks, blink, squint, gaze, pupils) and
   blend between expression presets. Fast limbs smear like hand-drawn smear frames: every vertex knows
   where it was one frame earlier, and the side trailing the motion stretches back along it.

   style 'hero'  : the young shinobi (teal tunic, red knit scarf, back scroll, fingerless gloves)
   style 'rival' : the rogue (long silver hair, charcoal long coat, violet sash, scratched headband)
   Local space: feet at the origin, +Y up, facing +Z, metres. */
window.buildHero = function ({ U, COMMON, scene, groundAt, style = 'hero' }) {
  const RIVAL = style === 'rival';
  const V3 = THREE.Vector3;
  const mix = (a, b, t) => a + (b - a) * t;
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
  const sstep = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
  const gs = (x, s) => Math.exp(-(x / s) * (x / s));
  function rng(seed) { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
  if (!U.uCharReal) U.uCharReal = { value: 1 };

  /* ---------------------------------------------------------------- face constants (shared by the sculpt and the shaders) */
  const HEAD = { rx: 0.0755, ry: 0.118, rz: 0.097 };
  const HW = 128, HH = 96, HS = 68;                                    // sphere grid; the lips part between rows HS and HS+1
  const MY = HEAD.ry * (Math.cos(HS / HH * Math.PI) + Math.cos((HS + 1) / HH * Math.PI)) / 2;
  const JPY = -0.02, JPZ = 0.0;                                         // jaw hinge
  const HLF = RIVAL ? 0.46 : 0.40;                                      // hairline height at the forehead
  const f = (x) => x.toFixed(5);
  const HAIRLINE_GLSL = /* glsl */`
float hairAt(vec3 d){
  float hl = mix(-0.62, ${f(HLF)}, smoothstep(-0.55, 0.72, d.z)) + 0.24*smoothstep(0.6, 0.88, abs(d.x))*(1.0 - smoothstep(0.0, 0.45, abs(d.z)));
  return d.y - hl;
}`;
  const hairAt = (d) => d.y - (mix(-0.62, HLF, sstep(-0.55, 0.72, d.z)) + 0.24 * sstep(0.6, 0.88, Math.abs(d.x)) * (1 - sstep(0, 0.45, Math.abs(d.z))));

  /* ---------------------------------------------------------------- shaders */
  // per-character uniforms, shared by every material of this rig
  const RU = {
    uPrevM: { value: new THREE.Matrix4() }, uInvDt: { value: 0 }, uSmearOn: { value: 1 },
    uRootVel: { value: new V3() }, uRig: { value: new THREE.Vector2() }, uSway: { value: new V3() },
  };
  const VS = COMMON + /* glsl */`
uniform float uCharReal, uInvDt, uSmearOn, uSmearK; uniform vec3 uRootVel, uSway; uniform vec2 uRig; uniform mat4 uPrevM;
varying vec3 vWp, vNw, vObj; varying float vSm, vEnv;
float g2(vec2 d, vec2 s){ d /= s; return exp(-dot(d, d)); }
#if KIND == 6
attribute vec4 aFace; uniform vec4 uFA, uFB, uFC; varying vec4 vFace; varying vec3 vMouth;
// facial muscles as analytic offsets in the head's rest space: (side of the lips, mouth taper, jaw weight)
vec3 faceDeform(vec3 p, out vec3 mouth){
  float fr = smoothstep(0.03, 0.07, p.z), ax = abs(p.x), sd = p.x < 0.0 ? -1.0 : 1.0;
  vec3 q = p;
  float ang = uFA.x*0.25*aFace.z;                                   // jaw drops around the hinge
  vec3 r = q - vec3(0.0, ${f(JPY)}, ${f(JPZ)}); float c = cos(ang), s = sin(ang);
  q = vec3(0.0, ${f(JPY)}, ${f(JPZ)}) + vec3(r.x, r.y*c - r.z*s, r.y*s + r.z*c);
  float sm = p.x > 0.0 ? uFA.y : uFA.z;
  float cw = g2(vec2(ax - 0.024, p.y - ${f(MY)}), vec2(0.012, 0.011))*fr;   // corners: smile up and back, frown down
  q.y += cw*(sm*0.0055 - uFB.y*0.0045);
  q.x += sd*cw*(sm*0.0028 + uFA.w*0.002);
  q.z -= cw*(sm*0.0025 + uFA.w*0.001);
  float mw = g2(vec2(p.x, p.y - ${f(MY)}), vec2(0.032, 0.016))*fr;          // stretched wide
  q.x += p.x*mw*uFA.w*0.2;
  float ul = step(aFace.x, 0.0)*g2(vec2(p.x, p.y - ${f(MY)} - 0.003), vec2(0.021, 0.0075))*fr;   // snarl: lips peel off the teeth
  float ll = step(0.0, aFace.x)*g2(vec2(p.x, p.y - ${f(MY)} + 0.004), vec2(0.02, 0.0075))*fr;
  q.y += ul*uFB.x*0.0048 - ll*uFB.x*0.0036; q.z += ul*uFB.x*0.0012;
  q.y += g2(vec2(ax - 0.011, p.y + 0.045), vec2(0.008, 0.01))*fr*uFB.x*0.0018;      // nose wrinkles with it
  float ck = g2(vec2(ax - 0.037, p.y + 0.03), vec2(0.016, 0.014))*fr;               // cheeks rise
  q.y += ck*(uFC.y*0.0028 + max(sm, 0.0)*0.0022); q.z += ck*(uFC.y*0.0014 + max(sm, 0.0)*0.001);
  float bi = g2(vec2(ax - 0.014, p.y - 0.021), vec2(0.012, 0.012))*fr;               // brows
  float bo = g2(vec2(ax - 0.046, p.y - 0.022), vec2(0.014, 0.012))*fr;
  q.y += bi*(uFB.z*0.0055 - uFC.x*0.0042) + bo*(uFB.w*0.005 - uFC.x*0.0015);
  q.x -= sd*bi*uFC.x*0.0028; q.z += bi*uFC.x*0.0016;
  float tw = pow(max(aFace.y, 0.0), 0.6), lipU = g2(vec2(p.x, 0.0), vec2(0.021, 1.0));
  mouth = vec3(q.y - p.y, uFA.x*0.0233*tw + uFB.x*0.0084*lipU, uFA.x*0.0233);   // (lip offset, opening here, jaw drop)
  return q;
}
#endif
#if KIND == 4
attribute vec3 aT; attribute vec2 aV; varying vec3 vTw; varying vec2 vHair;
#endif
void main(){
  vec3 p = position, n = normal;
#if KIND == 6
  vec3 mo; p = faceDeform(p, mo); vMouth = mo; vFace = aFace;
#endif
#if KIND == 4
  p += uSway*pow(aV.x, 1.5); vHair = aV;
  n = normalize(mix(n, normalize(position), 0.45));                 // shade the hair as a volume, not as separate tubes
  vTw = normalize(mat3(modelMatrix)*aT);
#endif
  vObj = position;
  vec4 wp = modelMatrix*vec4(p, 1.0);
  vNw = normalize((vec4(normalMatrix*n, 0.0)*viewMatrix).xyz);
  vSm = 0.0;
  if (uSmearOn*uSmearK > 0.5 && uInvDt > 0.0) {                     // smear frame: trailing side stretches back along the motion
    vec3 v = (wp.xyz - (uPrevM*vec4(p, 1.0)).xyz)*uInvDt - uRootVel*0.7;
    float sp = length(v);
    if (sp > 2.6) { vec3 d = v/sp; vSm = smoothstep(2.6, 7.5, sp)*smoothstep(0.2, -0.6, dot(vNw, d)); wp.xyz -= d*min(sp*0.042, 0.5)*vSm; }
  }
  vEnv = bakedShade(uRig)*treeShadow(uRig)*cloudShadow(uRig);
#ifdef INK
  if (uCharReal > 0.5) { gl_Position = vec4(0.0, 0.0, 2.0, 1.0); return; }
  wp.xyz += vNw*min(0.0055 + 0.0021*distance(wp.xyz, cameraPosition), 0.05);
#endif
  vWp = wp.xyz;
  gl_Position = projectionMatrix*viewMatrix*wp;
}`;
  const FS = COMMON + HAIRLINE_GLSL + /* glsl */`
uniform vec3 uCol, uSkyZ, uSkyH, uHairCol; uniform float uAlpha, uRough, uPatS, uCharReal; uniform vec4 uP4;
varying vec3 vWp, vNw, vObj; varying float vSm, vEnv;
#if KIND == 6
varying vec4 vFace; varying vec3 vMouth;
#endif
#if KIND == 4
varying vec3 vTw; varying vec2 vHair;
#endif
const float PI = 3.14159265;
float g2(vec2 d, vec2 s){ d /= s; return exp(-dot(d, d)); }
vec3 bumpN(vec3 N, float h){                                        // derivative bump mapping (no tangents needed)
  vec3 dpx = dFdx(vWp), dpy = dFdy(vWp); float hx = dFdx(h), hy = dFdy(h);
  vec3 r1 = cross(dpy, N), r2 = cross(N, dpx); float det = dot(dpx, r1);
  if (abs(det) < 1e-16) return N;
  return normalize(abs(det)*N - sign(det)*(hx*r1 + hy*r2));
}
float aa(vec2 c){ vec2 w = fwidth(c); return 1.0 - smoothstep(0.3, 0.8, max(w.x, w.y)); }   // fade detail finer than a pixel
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
  vec3 amb = skyAmb(N)*0.78*ao*mix(vec3(1.0), vec3(1.06, 0.97, 0.92), sss.r);
  vec3 fill = uSunCol*0.13*max(dot(N, V), 0.0)*ao;                  // a soft fill from the lens, as on a film set
  vec3 col = alb*(1.0 - metal)*(dif*sun + amb + fill);
  col += D*Vis*F*lam*sun*PI*min(sh*1.5, 1.0);
  vec3 Fe = f0 + (max(vec3(1.0 - rough), f0) - f0)*pow(1.0 - nv, 5.0);
  col += envSpec(reflect(-V, N), rough)*Fe*ao*0.85;
  col += sheen*alb*pow(1.0 - nv, 3.0)*(skyAmb(N)*0.5 + sun*lam*0.6);
  return col;
}
void main(){
  if (uClip > 0.5 && vWp.y < -0.02) discard;
  vec3 N = normalize(vNw); if (!gl_FrontFacing) N = -N;
  vec3 V = normalize(cameraPosition - vWp);
  vec3 o = vObj, alb = uCol, sss = vec3(0.0);
  float rough = uRough, metal = 0.0, spec = 1.0, wrap = 0.0, sheen = 0.0, ao = 1.0, h = 0.0, ax = abs(o.x);
  float ang = atan(o.x, o.z);
#if KIND == 0 || KIND == 6 || KIND == 7
  wrap = 0.5; sss = vec3(1.0, 0.45, 0.3); spec = 0.75;               // skin: light bleeds red past the terminator
  h += (vnoise(o.xy*2600.0 + o.z*1900.0) - 0.5)*0.00005*aa(o.xy*2600.0);
  alb *= 0.95 + 0.1*vnoise(o.xy*80.0 + o.z*61.0);
  rough = mix(0.34, 0.52, vnoise(o.yz*260.0 + 3.0));
#endif
#if KIND == 1 || KIND == 8
  sheen = 0.55; spec = 0.5;
#endif
#if PAT == 1                                                        // woven cloth
  { vec2 c = vec2(o.x + o.z, o.y)*uPatS; float fa = aa(c);
    h += (sin(c.x*6.2832)*sin(c.y*6.2832))*0.00012*fa;
    alb *= 0.88 + 0.2*vnoise(o.xy*21.0 + o.z*17.0) + 0.05*(vnoise(c*0.5) - 0.5)*fa; }
#elif PAT == 2                                                      // bandage wraps: a spiral of overlapping strips
  { float t = o.y*uPatS + ang/6.2832*1.15, b = fract(t);
    float groove = smoothstep(0.0, 0.07, b)*(1.0 - smoothstep(0.88, 1.0, b));
    h += groove*0.0012 + b*0.0007;
    vec2 c = vec2(ang*0.04, o.y)*1100.0;
    alb *= mix(0.62, 1.0, groove)*(0.93 + 0.07*sin(c.x*6.28 + c.y*6.28)*aa(c));
    alb *= mix(vec3(0.82, 0.76, 0.66), vec3(1.0), 0.55 + 0.45*vnoise(o.xy*34.0 + o.z*23.0)); ao *= mix(0.75, 1.0, groove); }
#elif PAT == 3                                                      // heavy coat wool with a front placket
  { vec2 c = vec2(o.x + o.z, o.y)*uPatS; float fa = aa(c);
    h += vnoise(c)*0.00015*fa;
    alb *= 0.86 + 0.24*vnoise(o.xy*14.0 + o.z*11.0);
    float seam = 1.0 - smoothstep(0.0012, 0.0028, abs(o.x - 0.012));
    alb *= 1.0 - 0.45*seam*step(0.0, o.z); h -= seam*0.0008*step(0.0, o.z); }
#elif PAT == 4                                                      // leather grain and wear
  { vec2 c = o.xy*1500.0 + o.z*900.0;
    h += vnoise(c)*0.00009*aa(c);
    float w = vnoise(o.xy*45.0 + o.z*37.0);
    alb *= 0.8 + 0.32*w; rough = mix(0.32, 0.62, w); spec = 0.9; sheen = 0.1; }
#elif PAT == 5                                                      // chunky knit
  { float a2 = atan(o.z, o.x), ra = length(o.xz) - ${f(0.08)}, b = atan(o.y, ra);
    vec2 c = vec2(a2*uPatS, b*4.0);
    float col = fract(c.x), row = fract(c.y + abs(col - 0.5));
    h += (sin(row*6.2832)*0.5 + 0.5)*smoothstep(0.0, 0.18, col)*smoothstep(1.0, 0.82, col)*0.0022*aa(c*2.0);
    alb *= 0.78 + 0.3*smoothstep(0.1, 0.5, row)*(1.0 - smoothstep(0.6, 1.0, row)); sheen = 0.8; ao *= 0.85 + 0.15*smoothstep(0.0, 0.2, col); }
#elif PAT == 6 || PAT == 7                                           // brushed steel plate with an engraved emblem
  { metal = 1.0; spec = 1.0;
    vec2 c = vec2(o.x*60.0, o.y*5000.0);
    h += vnoise(c)*0.00002*aa(c);
    rough = 0.22 + 0.12*vnoise(vec2(o.x*300.0, o.y*40.0));
    vec2 e = vec2(o.x, o.y - uP4.x);
    float tri = max(abs(e.x)*1.4 + e.y*0.9, -e.y - 0.009);               // a mountain peak
    float tri2 = max(abs(e.x - 0.009)*1.4 + (e.y + 0.003)*0.9, -e.y - 0.009);
    float eng = 1.0 - smoothstep(0.0006, 0.0013, abs(min(tri, tri2) - 0.0085));
    eng = max(eng, 1.0 - smoothstep(0.0006, 0.0012, abs(e.y + 0.0105))*step(abs(e.x), 0.017));
#if PAT == 7
    float sc = abs(e.y - (e.x*0.55 + 0.001));                           // a deliberate slash through it
    eng = max(eng*0.7, (1.0 - smoothstep(0.0004, 0.0011, sc))*step(abs(e.x), 0.03));
    rough += 0.15*vnoise(o.xy*900.0);
#endif
    h -= eng*0.0006; alb *= 1.0 - 0.55*eng; rough = mix(rough, 0.5, eng);
    float rv = 0.0; for (int i = 0; i < 4; i++) { vec2 rp = vec2(i < 2 ? -0.03 : 0.03, mod(float(i), 2.0) < 0.5 ? -0.011 : 0.011); rv = max(rv, 1.0 - smoothstep(0.0012, 0.0019, length(e - rp))); }
    h += rv*0.0006; }
#elif PAT == 8                                                      // paper
  { alb *= 0.9 + 0.12*vnoise(o.xz*400.0 + o.y*30.0); sheen = 0.2; rough = 0.8; }
#endif
#if KIND == 3
  metal = 1.0;
#endif
#if KIND == 6                                                       // the face: painted detail that rides on the sculpt
  {
    vec3 d = normalize(o);
    float scalp = smoothstep(-0.02, 0.06, hairAt(d));
    float by = 0.0185 + 0.0065*sin(clamp((ax - 0.009)/0.05, 0.0, 1.0)*3.0);
    float bt = mix(0.0034, 0.0017, clamp((ax - 0.01)/0.045, 0.0, 1.0));
    float brow = (1.0 - smoothstep(bt*0.45, bt, abs(o.y - by)))*smoothstep(0.0065, 0.011, ax)*(1.0 - smoothstep(0.05, 0.063, ax))*step(0.05, o.z);
    brow *= 0.55 + 0.45*vnoise(vec2(o.x*2200.0 - o.y*800.0, o.y*600.0));
    alb *= mix(vec3(1.0), vec3(1.0, 0.86, 0.84), g2(vec2(ax - 0.04, o.y + 0.035), vec2(0.018, 0.016))*0.55);   // cheeks
    alb *= mix(vec3(1.0), vec3(1.0, 0.86, 0.84), g2(vec2(o.x, o.y + 0.046), vec2(0.008, 0.008))*0.45);         // nose tip
    alb *= 1.0 - 0.12*g2(vec2(ax - 0.032, o.y + 0.017), vec2(0.012, 0.005));                                     // under the eyes
    ao *= 1.0 - 0.38*g2(vec2(ax - 0.031, o.y + 0.002), vec2(0.018, 0.013));
    float lipM = smoothstep(0.35, 0.62, g2(vec2(o.x, (o.y - ${f(MY)})*(o.y > ${f(MY)} ? 1.3 : 0.95)), vec2(0.0235, 0.0068)))*step(0.05, o.z);
    alb = mix(alb, alb*vec3(0.9, 0.58, 0.58), lipM*0.8); rough = mix(rough, 0.28, lipM);
    float nos = g2(vec2(ax - 0.0062, o.y + 0.051), vec2(0.0026, 0.0016))*step(0.088, o.z);
    alb *= 1.0 - 0.85*nos; ao *= 1.0 - 0.6*nos;
#ifdef SCAR
    float sc = abs((o.y + 0.03) + (o.x - 0.045)*0.9);
    float scar = (1.0 - smoothstep(0.0004, 0.0012, sc))*step(0.028, o.x)*step(o.x, 0.062);
    alb = mix(alb, alb*vec3(1.05, 0.78, 0.76), scar); h += scar*0.0002;
#endif
    alb = mix(alb, uHairCol*0.9, brow*0.92);
    alb = mix(alb, uHairCol*mix(0.55, 0.9, smoothstep(0.1, 0.5, dot(uHairCol, vec3(0.33)))), scalp); sss *= 1.0 - scalp; wrap *= 1.0 - scalp; rough = mix(rough, 0.7, max(scalp, brow));
    // the mouth: the band between the lips opens to show teeth, tongue and the dark inside
    if (abs(vFace.x) < 0.995 && vFace.y > 0.02) {
      float yy = vMouth.x, op = vMouth.y, jd = vMouth.z;
      float tw = 1.0 - smoothstep(0.0165, 0.0205, ax);
      float upT = step(-0.0025, yy), loT = step(yy, -jd - 0.0015)*step(-jd - 0.011, yy);
      float teeth = max(upT, loT)*tw*smoothstep(0.0012, 0.0032, op);
      float gap = abs(fract(o.x/0.0042 + 0.5) - 0.5);
      vec3 tc = vec3(0.84, 0.81, 0.74)*mix(0.55, 1.0, smoothstep(0.03, 0.12, gap))*mix(1.0, 0.62, smoothstep(0.007, 0.018, ax));
      tc *= mix(1.0, 0.7, (1.0 - upT)*smoothstep(-jd - 0.002, -jd - 0.009, yy) + upT*smoothstep(-0.0025, 0.004, yy));
      vec3 cav = mix(vec3(0.22, 0.06, 0.07), vec3(0.05, 0.012, 0.02), smoothstep(0.0, 0.012, op)*(1.0 - smoothstep(0.0, 0.022, ax)));
      float tongue = step(yy, -jd + 0.004)*(1.0 - smoothstep(0.009, 0.016, ax))*smoothstep(0.006, 0.012, op)*(1.0 - loT);
      cav = mix(cav, vec3(0.45, 0.14, 0.14), tongue*0.85);
      alb = mix(cav, tc, teeth); sss = vec3(0.0); wrap = 0.0; ao = mix(0.3, 0.75, teeth); rough = 0.3; spec = mix(0.4, 1.2, teeth); h = 0.0;
    }
  }
#endif
#if KIND == 5                                                       // eyeball: sclera, iris fibres, limbal ring, pupil, wet cornea
  {
    vec3 q = normalize(o); float r = length(q.xy), fr = step(0.0, q.z);
    float iris = (1.0 - smoothstep(0.462, 0.492, r))*fr, pr = 0.155*uP4.x;
    float pupil = (1.0 - smoothstep(pr - 0.006, pr + 0.014, r))*fr, an = atan(q.y, q.x);
    float fib = vnoise(vec2(an*26.0, r*8.0))*0.6 + vnoise(vec2(an*63.0, r*3.0 + 5.0))*0.4;
    vec3 ic = uCol*mix(0.42, 1.25, fib)*mix(1.35, 0.72, smoothstep(pr, 0.46, r));
    ic = mix(ic, uCol*0.16, smoothstep(0.39, 0.49, r));
    vec3 scl = mix(vec3(0.80, 0.77, 0.74), vec3(0.78, 0.6, 0.57), smoothstep(0.55, 1.0, r)*0.5 + vnoise(vec2(an*14.0, r*34.0))*0.1*smoothstep(0.55, 0.9, r));
    alb = mix(scl, ic, iris); alb = mix(alb, vec3(0.01), pupil);
    ao = mix(1.0, 0.5, smoothstep(0.0, 0.7, q.y))*mix(1.0, 0.72, smoothstep(0.55, 0.95, abs(q.x)));
    rough = 0.05; spec = 2.2; wrap = 0.35; sss = vec3(0.5, 0.3, 0.25);
  }
#endif
#if KIND == 7                                                       // eyelid: a dark lash line along the margin
  {
    vec3 q = normalize(o); float el = asin(clamp(q.y, -1.0, 1.0));
    float dE = (el - uP4.x)*uP4.y;
    alb = mix(alb, vec3(0.035, 0.028, 0.03), (1.0 - smoothstep(0.0, 0.1, dE))*mix(0.9, 0.45, step(uP4.y, 0.0)));
    ao *= mix(0.78, 1.0, smoothstep(0.0, 0.3, dE));
  }
#endif
  if (h != 0.0) N = bumpN(N, h);
  float sh = charShadowMap(vWp + N*0.03 + uSunDir*0.02)*vEnv;
  vec3 col;
  if (uCharReal < 0.5) {                                            // anime: two flat bands and a rim
    float ndl = dot(N, uSunDir);
    float lit = smoothstep(-0.02, 0.03, ndl + 0.14)*vEnv*smoothstep(0.3, 0.6, sh);
    col = mix(pow(alb, vec3(1.6))*mix(uSunCol*0.9, uShCol*1.3, 0.5), alb*uSunCol, lit);
    col += alb*uSunCol*smoothstep(0.62, 0.68, 1.0 - max(dot(N, V), 0.0))*smoothstep(0.0, 0.25, ndl)*vEnv*0.22;
    col = mix(col, alb*vec3(0.34, 0.40, 0.62), uNight*0.35);
  } else {
#if KIND == 4                                                       // Kajiya-Kay strands: two shifted highlights along the hair
    vec3 T = normalize(vTw), L = uSunDir, H = normalize(L + V);
    float sd = fract(sin(vHair.y*91.7)*43758.5);
    alb *= mix(0.55, 1.1, pow(vHair.x, 0.5))*(0.82 + 0.36*sd);
    float s0 = (sd - 0.5)*0.16;
    vec3 T1 = normalize(T + N*(0.12 + s0)), T2 = normalize(T + N*(-0.18 + s0));
    float t1 = dot(T1, H), t2 = dot(T2, H);
    float sp1 = pow(sqrt(max(1.0 - t1*t1, 0.0)), 160.0), sp2 = pow(sqrt(max(1.0 - t2*t2, 0.0)), 30.0);
    float nl = dot(N, L), aoH = mix(0.35, 1.0, smoothstep(0.0, 0.6, vHair.x));
    float shH = mix(1.0, sh, 0.75);
    vec3 sun = uSunCol*shH*0.92;
    col = alb*(clamp(nl*0.55 + 0.45, 0.0, 1.0)*sun + (skyAmb(N)*0.78 + uSunCol*0.13*max(dot(N, V), 0.0))*aoH);
    col += (sp1*vec3(0.22) + sp2*alb*0.55)*sun*smoothstep(-0.15, 0.3, nl)*aoH;
    col += envSpec(reflect(-V, N), 0.45)*0.05*aoH;
#else
    col = shadePBR(alb, N, V, rough, metal, spec, wrap, sss, sheen, ao, sh);
#endif
#if KIND == 5
    vec3 R = reflect(-V, N);                                         // cornea: a sharp sun glint and a soft window of sky
    col += uSunCol*pow(max(dot(R, uSunDir), 0.0), 900.0)*3.0*sh;
    col += mix(uSkyH, uSkyZ, 0.4)*smoothstep(0.55, 0.9, R.y)*0.16;
#endif
    col += alb*vec3(0.04, 0.05, 0.09)*uNight;                         // keep a figure readable by moonlight
  }
  col = mix(col, alb*mix(uShCol, uSunCol, 0.65)*0.85, vSm*0.5);       // smears read as soft streaks of colour
  gl_FragColor = vec4(applyFog(col, vWp), uAlpha);
}`;
  const INK_FS = COMMON + /* glsl */`
varying vec3 vWp;
void main(){ if (uClip > 0.5 && vWp.y < -0.02) discard; gl_FragColor = vec4(applyFog(vec3(0.07, 0.06, 0.15)*mix(vec3(1.0), uShCol*1.6, 0.5), vWp), 0.5); }`;

  const SKIN = 0, CLOTH = 1, LEATHER = 2, METAL = 3, HAIR = 4, EYE = 5, FACE = 6, LID = 7, PAPER = 8;
  const mats = new Map();
  function mat(kind, col, o = {}) {
    const key = [kind, col.join(), o.pat || 0, o.patS || 0, o.double ? 1 : 0, o.alpha ? 1 : 0, o.rough || 0, o.smear === false ? 0 : 1, o.p4 ? o.p4.join() : ''].join('|');
    if (!o.unique && mats.has(key)) return mats.get(key);
    const m = new THREE.ShaderMaterial({
      uniforms: {
        ...U, ...RU, uCol: { value: new V3(col[0], col[1], col[2]) }, uAlpha: { value: o.alpha ? 0.95 : 0.5 }, uRough: { value: o.rough || 0.6 },
        uPatS: { value: o.patS || 1 }, uP4: { value: new THREE.Vector4(...(o.p4 || [0, 0, 0, 0])) }, uSmearK: { value: o.smear === false ? 0 : 1 },
        uHairCol: { value: new V3(...C.hair) }, ...(o.uniforms || {}),
      },
      defines: { KIND: kind, PAT: o.pat || 0, ...(o.defines || {}) },
      vertexShader: VS, fragmentShader: FS, side: o.double ? THREE.DoubleSide : THREE.FrontSide, extensions: { derivatives: true },
    });
    if (!o.unique) mats.set(key, m);
    return m;
  }
  const inks = new Map();
  function inkFor(m) {
    const kind = m.defines.KIND, key = kind === FACE ? 'face' : kind === HAIR ? 'hair' : 'any';
    if (!inks.has(key)) inks.set(key, new THREE.ShaderMaterial({ uniforms: { ...m.uniforms }, defines: { KIND: kind === FACE || kind === HAIR ? kind : 0, PAT: 0, INK: 1 }, vertexShader: VS, fragmentShader: INK_FS, side: THREE.BackSide }));
    return inks.get(key);
  }

  /* ---------------------------------------------------------------- palette */
  const C = RIVAL ? {
    skin: [0.83, 0.69, 0.62], hair: [0.6, 0.62, 0.68], coat: [0.13, 0.13, 0.155], trim: [0.24, 0.22, 0.3], pants: [0.085, 0.085, 0.11],
    sash: [0.42, 0.2, 0.72], leather: [0.12, 0.1, 0.1], strap: [0.2, 0.15, 0.12], steel: [0.62, 0.64, 0.68], eye: [0.62, 0.36, 0.95], band: [0.1, 0.1, 0.13],
    lash: [0.05, 0.05, 0.06],
  } : {
    skin: [0.88, 0.66, 0.52], hair: [0.065, 0.07, 0.11], tunic: [0.07, 0.36, 0.38], pants: [0.1, 0.12, 0.22], wrap: [0.86, 0.82, 0.72],
    scarf: [0.66, 0.11, 0.1], leather: [0.2, 0.12, 0.07], strap: [0.16, 0.1, 0.07], steel: [0.72, 0.74, 0.78], eye: [0.82, 0.48, 0.12], band: [0.09, 0.11, 0.2],
    scroll: [0.86, 0.8, 0.64], lacquer: [0.5, 0.07, 0.06], lash: [0.03, 0.03, 0.04],
  };
  const M = {
    skin: mat(SKIN, C.skin), ear: mat(SKIN, C.skin.map((v, i) => v * [1.0, 0.93, 0.92][i])),
    pants: mat(CLOTH, C.pants, { pat: 1, patS: 700, rough: 0.85 }), leather: mat(LEATHER, C.leather, { pat: 4, rough: 0.45 }),
    strap: mat(LEATHER, C.strap, { pat: 4, rough: 0.5 }), steel: mat(METAL, C.steel, { rough: 0.25 }), band: mat(CLOTH, C.band, { pat: 1, patS: 900, rough: 0.85 }),
    lash: mat(CLOTH, C.lash, { double: true, rough: 0.6 }),
  };
  if (RIVAL) Object.assign(M, {
    coat: mat(CLOTH, C.coat, { pat: 3, patS: 500, rough: 0.9 }), coatD: mat(CLOTH, C.coat, { pat: 3, patS: 500, rough: 0.9, double: true }),
    trim: mat(CLOTH, C.trim, { pat: 1, patS: 600, rough: 0.8 }), sash: mat(CLOTH, C.sash, { pat: 1, patS: 650, rough: 0.7 }),
    glove: mat(LEATHER, C.leather, { pat: 4, rough: 0.4 }),
  });
  else Object.assign(M, {
    tunic: mat(CLOTH, C.tunic, { pat: 1, patS: 650, rough: 0.82 }), tunicD: mat(CLOTH, C.tunic, { pat: 1, patS: 650, rough: 0.82, double: true }),
    wrap: mat(CLOTH, C.wrap, { pat: 2, patS: 42, rough: 0.9 }), scarf: mat(CLOTH, C.scarf, { pat: 5, patS: 7, rough: 0.9 }),
    scroll: mat(PAPER, C.scroll, { pat: 8, rough: 0.8 }), lacquer: mat(LEATHER, C.lacquer, { rough: 0.3 }),
    glove: mat(LEATHER, C.leather, { pat: 4, rough: 0.45 }),
  });

  /* ---------------------------------------------------------------- geometry builders */
  // loft: closed (or open-sector) tube through elliptical cross-sections [y, rx, rzFront, rzBack, cz, folds]
  function loft(secs, o = {}) {
    const n = o.n || 22, open = o.a0 !== undefined, a0 = open ? o.a0 : -Math.PI, a1 = open ? o.a1 : Math.PI;
    const cols = open ? n + 1 : n, R = rng(o.seed || 7), pw = 1 / (1 + (o.sq || 0)), fn = o.foldN || 7;
    const ph = secs.map(() => R() * 6.283), pos = [], idx = [];
    secs.forEach(([y, rx, rf, rb, cz = 0, fold = 0], i) => {
      for (let j = 0; j < cols; j++) {
        const a = a0 + (a1 - a0) * j / n, s = Math.sin(a), c = Math.cos(a);
        const sx = Math.sign(s) * Math.pow(Math.abs(s), pw), sc = Math.sign(c) * Math.pow(Math.abs(c), pw);
        const k = 1 + fold * (0.6 * Math.sin(a * fn + ph[i]) + 0.4 * Math.sin(a * (fn * 2 - 1) + ph[i] * 2.3));
        pos.push(rx * sx * k, y, cz + (c > 0 ? rf : rb) * sc * k);
      }
    });
    const down = secs[0][0] > secs[secs.length - 1][0];
    for (let i = 0; i < secs.length - 1; i++) for (let j = 0; j < n; j++) {
      const a = i * cols + j, b = i * cols + (open ? j + 1 : (j + 1) % n), c = a + cols, d = b + cols;
      if (down) idx.push(a, c, b, b, c, d); else idx.push(a, b, c, b, d, c);
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals();
    return g;
  }
  const SPH = new THREE.SphereGeometry(1, 24, 18);
  const cap = (r, len) => new THREE.CapsuleGeometry(r, Math.max(len, 0.001), 4, 10);
  const ringBand = (y0, y1, rx, rf, rb, cz = 0, n = 32) => loft([[y1, rx, rf, rb, cz], [y0, rx, rf, rb, cz]], { n });

  const smearList = [];
  function onBR(r, s, c, g, material) { RU.uPrevM.value.copy(this.userData.prev); material.uniformsNeedUpdate = true; }
  function prep(m, ink) { m.userData.prev = new THREE.Matrix4(); m.onBeforeRender = onBR; m.frustumCulled = false; if (!ink) m.layers.enable(1); smearList.push(m); return m; }
  function part(parent, geo, material, x = 0, y = 0, z = 0, o = {}) {
    const m = prep(new THREE.Mesh(geo, material));
    m.position.set(x, y, z);
    if (o.s) { if (o.s.length) m.scale.set(o.s[0], o.s[1], o.s[2]); else m.scale.setScalar(o.s); }
    if (o.r) m.rotation.set(o.r[0], o.r[1], o.r[2]);
    if (o.ink !== false) m.add(prep(new THREE.Mesh(geo, inkFor(material)), true));
    parent.add(m); return m;
  }
  function mirrorX(geo) {                                              // a true mirror image (negative scale would turn faces inside out)
    const g = geo.clone(); g.scale(-1, 1, 1); const ix = g.index.array;
    for (let i = 0; i < ix.length; i += 3) { const t = ix[i + 1]; ix[i + 1] = ix[i + 2]; ix[i + 2] = t; }
    g.computeVertexNormals(); return g;
  }
  const joint = (parent, x, y, z) => { const g = new THREE.Group(); g.position.set(x, y, z); parent.add(g); return g; };

  /* ---------------------------------------------------------------- the head: one sculpted surface */
  const ZF = [[-0.03, 0.0938], [-0.055, 0.0905], [-0.074, 0.0895], [-0.09, 0.0845], [-0.104, 0.0845], [-0.112, 0.077], [-0.118, 0.058]];
  const zf = (y) => { if (y >= ZF[0][0]) return ZF[0][1]; for (let i = 1; i < ZF.length; i++) if (y >= ZF[i][0]) { const t = (y - ZF[i - 1][0]) / (ZF[i][0] - ZF[i - 1][0]); return mix(ZF[i - 1][1], ZF[i][1], t * t * (3 - 2 * t)); } return ZF[ZF.length - 1][1]; };
  const zc = (y) => HEAD.rz * Math.sqrt(Math.max(1 - (y / HEAD.ry) ** 2, 0.0004));
  function sculpt(x, y, z, d) {
    const back = sstep(0.25, -0.6, d.z) * sstep(-0.45, 0.35, d.y);
    x *= 1 + 0.05 * back; z *= 1 + 0.08 * back;                              // fuller cranium
    let wx = mix(1, 0.9, sstep(-0.012, -0.07, y)); wx = mix(wx, 0.5, Math.pow(sstep(-0.07, -0.123, y), 1.2));
    x *= wx;                                                                  // square jaw narrowing to the chin
    if (z > 0 && y < -0.025) z *= mix(1, Math.min(zf(y) / zc(y), 3.0), sstep(-0.025, -0.045, y) * (1 - sstep(-0.108, -0.1175, y)));   // lower face profile
    const front = sstep(0.3, 0.8, d.z), ax = Math.abs(x);
    let dz = 0;
    dz += 0.0045 * gs(y - 0.019, 0.008) * sstep(0.066, 0.02, ax);              // brow ridge
    dz -= 0.0135 * gs(ax - 0.029, 0.018) * gs(y + 0.003, 0.0115);              // eye sockets
    const t = clamp((-0.002 - y) / 0.046, 0, 1);
    const nh = y > -0.002 ? 0.0025 * gs(y + 0.002, 0.006) : y > -0.048 ? 0.0025 + 0.0135 * Math.pow(t, 1.4) : 0.016 * gs(y + 0.048, 0.0058);
    dz += nh * gs(x, mix(0.0072, 0.0125, t));                                 // nose
    dz += 0.0048 * gs(ax - 0.0122, 0.0045) * gs(y + 0.047, 0.006);             // nostril wings
    dz += 0.0042 * gs(ax - 0.046, 0.016) * gs(y + 0.028, 0.013);              // cheekbones
    dz -= 0.003 * gs(ax - 0.045, 0.014) * gs(y + 0.064, 0.014);               // hollow of the cheek
    dz += 0.0042 * gs(x, 0.03) * gs(y - MY, 0.02);                            // muzzle
    dz += 0.0027 * gs(x, 0.0205) * gs(y - (MY + 0.0045), 0.0035);             // upper lip
    dz += 0.0031 * gs(x, 0.019) * gs(y - (MY - 0.0055), 0.0042);              // lower lip
    dz -= 0.0012 * gs(x, 0.0035) * gs(y - (MY + 0.0115), 0.0048);             // philtrum
    dz -= 0.0024 * gs(ax - 0.0255, 0.005) * gs(y - MY, 0.005);                // corners of the mouth
    dz -= 0.0018 * gs(x, 0.016) * gs(y - (MY - 0.0135), 0.004);               // groove under the lip
    dz += 0.0032 * gs(x, 0.024) * gs(y + 0.104, 0.014);                        // chin
    z += dz * front;
    x -= Math.sign(x) * 0.0045 * gs(y - 0.03, 0.02) * gs(z - 0.045, 0.025);     // temples
    return [x, y, z];
  }
  function headGeo() {
    const g = new THREE.SphereGeometry(1, HW, HH, -Math.PI / 2), P = g.attributes.position, face = new Float32Array(P.count * 4), d = new V3();
    for (let iy = 0; iy <= HH; iy++) for (let ix = 0; ix <= HW; ix++) {
      const i = iy * (HW + 1) + ix;
      d.set(P.getX(i), P.getY(i), P.getZ(i));
      const x = d.x * HEAD.rx, z = d.z * HEAD.rz, frontD = sstep(0.45, 0.8, d.z);
      let y = d.y * HEAD.ry;
      if (iy === HS || iy === HS + 1) y = mix(y, MY + (iy === HS ? 0.00035 : -0.00035), sstep(0.036, 0.024, Math.abs(x)) * frontD);   // lips meet
      const s = sculpt(x, y, z, d);
      P.setXYZ(i, s[0], s[1], s[2]);
      const taper = frontD * clamp(1 - (x / 0.026) ** 2, 0, 1);
      const jaw = iy > HS ? Math.max(Math.pow(taper, 0.6), sstep(MY, MY - 0.035, y)) * sstep(-0.03, 0.035, z) : 0;
      face.set([iy <= HS ? -1 : 1, taper, jaw, 0], i * 4);
    }
    g.setAttribute('aFace', new THREE.BufferAttribute(face, 4));
    g.computeVertexNormals();
    return g;
  }
  const surfZ = (geo, x, y) => { const P = geo.attributes.position; let best = -1, bz = 0; for (let i = 0; i < P.count; i++) { const dx = P.getX(i) - x, dy = P.getY(i) - y; const dd = dx * dx + dy * dy; if (P.getZ(i) > 0 && (best < 0 || dd < best)) { best = dd; bz = P.getZ(i); } } return bz; };

  /* ---------------------------------------------------------------- hair: tapered clumps grown from the scalp */
  const SCALP = new V3(0.079, 0.123, 0.105);
  function hairGeo(clumps) {
    const SID = 5, pos = [], nor = [], tan = [], av = [], idx = [];
    const side = new V3(), up = new V3(), Tn = new V3(), out = new V3(), nn = new V3();
    for (const c of clumps) {
      const SEG = c.seg || 6, p = c.p.clone(), d = c.d.clone().normalize(), pts = [];
      for (let i = 0; i <= SEG; i++) {
        pts.push(p.clone());
        const step = c.len / SEG, t = (i + 1) / SEG;
        d.addScaledVector(c.g, step).normalize();
        // hair lies along the scalp while it is on the skull, lifting a little toward the tips
        const onSkull = (c.hug || 0) * sstep(-0.075, -0.02, p.y + Math.max(p.z, 0) * 0.6);
        if (onSkull > 0) { nn.set(p.x / (SCALP.x * SCALP.x), p.y / (SCALP.y * SCALP.y), p.z / (SCALP.z * SCALP.z)).normalize(); d.addScaledVector(nn, -d.dot(nn) * onSkull * 0.85).normalize(); }
        p.addScaledVector(d, step);
        const k = Math.hypot(p.x / SCALP.x, p.y / SCALP.y, p.z / SCALP.z), target = 1 + (c.lift || 0) * t;
        if (onSkull > 0) p.multiplyScalar(mix(1, target / k, onSkull)); else if (k < 1) p.multiplyScalar(1 / k);
        if (c.body && p.z > -0.01 && p.y < 0.075) { d.z = Math.min(d.z, -0.35); d.x *= 0.5; d.normalize(); }
        if (c.body && p.y < -0.03) { const zm = mix(-0.075, -0.125, sstep(-0.03, -0.13, p.y)); if (p.z > zm) p.z = zm; p.x = clamp(p.x, -0.13, 0.13); }
        if (c.face) { if (Math.abs(p.x) < 0.074 && p.z > -0.02) p.x = Math.sign(p.x) * 0.074; }
      }
      const base = pos.length / 3;
      for (let i = 0; i <= SEG; i++) {
        const t = i / SEG, P = pts[i];
        Tn.copy(i < SEG ? pts[i + 1] : P).sub(i < SEG ? P : pts[i - 1]).normalize();
        out.copy(P).normalize();
        side.crossVectors(Tn, out); if (side.lengthSq() < 1e-8) side.set(1, 0, 0); side.normalize();
        up.crossVectors(side, Tn).normalize();
        const w = c.w * Math.pow(1 - t, c.taper || 0.75);
        for (let k = 0; k < SID; k++) {
          const a = k / SID * Math.PI * 2, ca = Math.cos(a), sa = Math.sin(a);
          pos.push(P.x + (side.x * ca + up.x * sa * c.f) * w, P.y + (side.y * ca + up.y * sa * c.f) * w, P.z + (side.z * ca + up.z * sa * c.f) * w);
          nn.copy(side).multiplyScalar(ca * c.f).addScaledVector(up, sa).normalize();
          nor.push(nn.x, nn.y, nn.z); tan.push(Tn.x, Tn.y, Tn.z); av.push(t, c.seed);
        }
      }
      for (let i = 0; i < SEG; i++) for (let k = 0; k < SID; k++) {
        const a = base + i * SID + k, b = base + i * SID + (k + 1) % SID;
        idx.push(a, a + SID, b, b, a + SID, b + SID);
      }
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
    g.setAttribute('aT', new THREE.Float32BufferAttribute(tan, 3)); g.setAttribute('aV', new THREE.Float32BufferAttribute(av, 2)); g.setIndex(idx);
    return g;
  }
  function randDir(R) { const u = R() * 2 - 1, ph = R() * Math.PI * 2, s = Math.sqrt(1 - u * u); return new V3(s * Math.cos(ph), u, s * Math.sin(ph)); }
  function heroHair() {
    const R = rng(77), cl = [], jit = () => new V3(R() - 0.5, R() - 0.5, R() - 0.5);
    const whorl = new V3(-0.15, 0.75, -0.65).normalize();                                     // hair grows away from a whorl on the crown
    for (let i = 0; i < 2400 && cl.length < 620; i++) {
      const d = randDir(R); if (hairAt(d) < 0.03) continue;
      const p = new V3(d.x * 0.071, d.y * 0.113, d.z * 0.095);
      const fringe = d.z > 0.45 && d.y < 0.8;
      let flow = d.clone().sub(whorl); flow.addScaledVector(d, -flow.dot(d)); if (flow.lengthSq() < 1e-4) flow.set(0, 0, 1); flow.normalize();
      if (fringe) flow.lerp(new V3(d.x * 0.4, -0.75, 0.35), 0.5).normalize();
      const crown = sstep(0.3, 0.95, d.y), spiky = R() < 0.3 ? 1 : 0;
      const dir = flow.addScaledVector(d, fringe ? 0.1 : 0.25 + 0.3 * crown * spiky).add(jit().multiplyScalar(0.35));
      const len = fringe ? 0.055 + 0.03 * R() : mix(0.03, 0.06, sstep(-0.4, 0.6, d.y)) * (0.8 + 0.45 * R());
      cl.push({ p, d: dir, len, w: 0.0062 + 0.0032 * R(), f: 0.36, g: new V3(0, fringe ? -7 : -2.5, 0), hug: fringe ? 0.35 : 0.9, lift: fringe ? 0.05 : 0.1 + 0.22 * crown * spiky, taper: 0.85, seed: R() });
    }
    return cl;
  }
  function rivalHair() {
    const R = rng(91), cl = [], jit = () => new V3(R() - 0.5, R() - 0.5, R() - 0.5);
    for (let i = 0; i < 3200 && cl.length < 820; i++) {
      const d = randDir(R); if (hairAt(d) < 0.03) continue;
      const p = new V3(d.x * 0.071, d.y * 0.113, d.z * 0.095);
      const flow = new V3(d.x * 0.3, -0.15 - 1.4 * sstep(0.15, -0.45, d.y) * sstep(0.1, -0.4, d.z), -1); flow.addScaledVector(d, -flow.dot(d)).normalize();   // back and nape hair falls, never wraps forward
      const len = (d.z > 0.2 ? 0.32 : d.y > 0.2 ? 0.34 : 0.28) * (0.85 + 0.3 * R());
      cl.push({ p, d: flow.add(jit().multiplyScalar(0.06)), len, w: 0.006 + 0.004 * R(), f: 0.32, g: new V3(0, -3.5, -0.4), seg: 10, body: true, hug: 1, lift: 0.04 + 0.05 * R(), taper: 0.6, seed: R() });
    }
    for (const sx of [1, -1]) for (let k = 0; k < 5; k++) {                                    // locks framing the face
      cl.push({ p: new V3(sx * (0.058 + 0.003 * k), 0.058 - 0.007 * k, 0.06 - 0.007 * k), d: new V3(sx * 0.15, -1, -0.1), len: 0.13 - 0.01 * k, w: 0.0065, f: 0.4, g: new V3(0, -2, -0.6), seg: 8, face: true, hug: 0.6, lift: 0.08, taper: 0.7, seed: R() });
    }
    return cl;
  }

  /* ---------------------------------------------------------------- skeleton and body */
  const HIP = 0.95, LEGK = 1.18;                                        // LEGK: crouch offsets scale with the longer legs
  const root = new THREE.Group();
  const body = joint(root, 0, HIP, 0);
  const spine = joint(body, 0, 0.06, 0);
  const head = joint(spine, 0, 0.51, -0.005);
  const HY = 0.07, ZC = 0.012;
  const skull = joint(head, 0, HY, ZC);
  if (RIVAL) skull.scale.set(0.985, 1.025, 1.0);

  // torso (spine space) and pelvis (body space)
  const TORSO = [[-0.09, 0.148, 0.103, 0.1, 0, 0], [-0.02, 0.142, 0.1, 0.095, 0, 0.01], [0.06, 0.138, 0.102, 0.092, 0, 0.014], [0.15, 0.15, 0.112, 0.095, 0.006, 0.01],
    [0.24, 0.165, 0.12, 0.1, 0.01, 0.006], [0.31, 0.172, 0.112, 0.102, 0.006, 0], [0.37, 0.168, 0.088, 0.096, -0.004, 0], [0.415, 0.125, 0.07, 0.082, -0.01, 0], [0.445, 0.07, 0.058, 0.062, -0.006, 0], [0.455, 0, 0, 0, -0.006, 0]];
  const grow = (secs, k, add = 0) => secs.map(([y, rx, rf, rb, cz, fo]) => [y, rx > 0 ? rx * k + add : 0, rf > 0 ? rf * k + add : 0, rb > 0 ? rb * k + add : 0, cz, fo]);
  part(spine, loft(RIVAL ? grow(TORSO, 1.06, 0.004) : TORSO, { n: 30, seed: 3, foldN: 9 }), RIVAL ? M.coat : M.tunic);
  part(body, loft([[0.12, 0.142, 0.1, 0.096], [0.04, 0.152, 0.104, 0.104, 0, 0.01], [-0.04, 0.16, 0.104, 0.114, -0.004, 0.012], [-0.1, 0.152, 0.092, 0.104, -0.004, 0.01], [-0.15, 0.11, 0.07, 0.08], [-0.175, 0, 0, 0]], { n: 28, seed: 4 }), M.pants);
  part(spine, loft([[0.37, 0.056, 0.058, 0.06, -0.004], [0.45, 0.052, 0.056, 0.058, 0.0], [0.53, 0.05, 0.054, 0.056, 0.004]], { n: 20 }), M.skin);          // neck
  part(head, loft([[-0.075, 0.051, 0.055, 0.057, 0.002], [0.0, 0.05, 0.052, 0.055, 0.004], [0.04, 0.046, 0.05, 0.052, 0.004]], { n: 20 }), M.skin);
  for (const sx of [1, -1]) part(spine, SPH, RIVAL ? M.coat : M.tunic, sx * 0.152, 0.36, -0.004, { s: [0.056, 0.04, 0.058] });   // shoulder caps (deltoid, under the trapezius slope)

  // belt, pouches and costume
  part(body, ringBand(0.052, 0.098, 0.153, 0.11, 0.104), M.leather, 0, 0, 0, { ink: false });
  part(body, new THREE.BoxGeometry(0.044, 0.036, 0.008), M.steel, 0, 0.075, 0.113, { ink: false });
  part(body, new THREE.BoxGeometry(0.026, 0.018, 0.009), M.leather, 0, 0.075, 0.116, { ink: false });
  const pouch = loft([[0.04, 0.0, 0, 0], [0.038, 0.032, 0.02, 0.018], [-0.028, 0.032, 0.022, 0.018], [-0.038, 0.0, 0, 0]], { n: 16, sq: 0.7 });
  for (const sx of [1, -1]) part(body, pouch, M.strap, sx * 0.112, 0.06, -0.082, { r: [0, sx * 0.62, 0] });
  if (RIVAL) {
    part(body, loft([[0.11, 0.158, 0.116, 0.11, 0, 0.01], [0.03, 0.162, 0.12, 0.114, 0, 0.014]], { n: 32, seed: 9 }), M.sash);               // violet sash over the coat
    part(body, SPH, M.sash, 0.11, 0.07, 0.09, { s: [0.035, 0.03, 0.025] });
    part(spine, loft([[0.38, 0.092, 0.078, 0.097, -0.006], [0.44, 0.094, 0.082, 0.1, -0.008], [0.5, 0.1, 0.088, 0.106, -0.012]], { n: 28, a0: 0.55, a1: 2 * Math.PI - 0.55 }), M.coatD);   // stand collar, open at the throat
  } else {
    const sc = new THREE.TorusGeometry(0.08, 0.03, 12, 32); sc.rotateX(Math.PI / 2);
    part(spine, sc, M.scarf, 0, 0.408, -0.004, { s: [1.04, 1, 0.9] });
    part(spine, sc, M.scarf, 0.004, 0.44, -0.002, { s: [0.88, 0.8, 0.82], r: [0.12, 0, 0.05] });
    const scrollG = joint(spine, 0, 0.2, -0.14); scrollG.rotation.z = 0.42;                                         // big scroll across the back
    const cyl = new THREE.CylinderGeometry(1, 1, 1, 24); cyl.rotateZ(Math.PI / 2);
    part(scrollG, cyl, M.scroll, 0, 0, 0, { s: [0.38, 0.048, 0.048] });
    for (const e of [1, -1]) part(scrollG, cyl, M.lacquer, e * 0.2, 0, 0, { s: [0.035, 0.056, 0.056] });
    part(scrollG, cyl, M.strap, 0, 0, 0, { s: [0.05, 0.051, 0.051] });
  }
  // hem panels: four flaps that follow the thighs so long cloth never cuts through the legs
  const HEM = RIVAL ? [[0, 0.158, 0.114, 0.11], [-0.15, 0.175, 0.13, 0.13, 0, 0.02], [-0.35, 0.195, 0.15, 0.15, 0, 0.04], [-0.54, 0.21, 0.165, 0.165, 0, 0.05]]
    : [[0, 0.152, 0.11, 0.106], [-0.1, 0.165, 0.122, 0.118, 0, 0.02], [-0.25, 0.18, 0.135, 0.13, 0, 0.035]];
  const panels = [];
  for (const [a0, a1, leg, front] of [[0.06, 1.75, 0, true], [1.4, 3.08, 0, false], [-1.75, -0.06, 1, true], [-3.08, -1.4, 1, false]]) {
    const j = joint(body, 0, 0.035, 0);
    part(j, loft(front ? HEM : grow(HEM, 1.012), { n: 14, a0, a1, seed: 11 + leg * 2 + (front ? 0 : 1), foldN: 5 }), RIVAL ? M.coatD : M.tunicD);
    panels.push({ j, leg, front });
  }

  // the head
  const hg = headGeo();
  const headMat = mat(FACE, C.skin, { unique: true, uniforms: { uFA: { value: new THREE.Vector4() }, uFB: { value: new THREE.Vector4() }, uFC: { value: new THREE.Vector4() } }, defines: RIVAL ? { SCAR: 1 } : {} });
  part(skull, hg, headMat);
  const EYE_R = 0.0122, LID_R = 0.0131, EYE_X = 0.0315, EYE_Y = -0.003, UP_EDGE = 0.36, LO_EDGE = -0.38;
  const EYE_Z = surfZ(hg, EYE_X, EYE_Y) - EYE_R + 0.0052;
  const eyes = [];
  const eyeMat = mat(EYE, C.eye, { p4: [1, 0, 0, 0], unique: true, rough: 0.05 });
  const upLid = new THREE.SphereGeometry(LID_R, 28, 14, 0, Math.PI, 0, Math.PI / 2 - UP_EDGE);
  const loLid = new THREE.SphereGeometry(LID_R, 28, 8, 0, Math.PI, Math.PI / 2 - LO_EDGE, Math.PI / 2 + LO_EDGE);
  const lashGeo = (() => {                                              // a fringe of lashes along the upper lid margin
    const pos = [], idx = [], n = 16;
    for (let i = 0; i <= n; i++) {
      const az = mix(-1.25, 1.25, i / n), ce = Math.cos(UP_EDGE), p = new V3(ce * Math.sin(az), Math.sin(UP_EDGE), ce * Math.cos(az)).multiplyScalar(LID_R * 1.01);
      const len = 0.0042 * (0.45 + 0.55 * Math.sin(Math.PI * (i / n * 0.85 + 0.15))), dir = p.clone().normalize().multiplyScalar(0.55).add(new V3(0, 0.45, 0.35)).normalize();
      pos.push(p.x, p.y, p.z, p.x + dir.x * len, p.y + dir.y * len, p.z + dir.z * len);
      if (i < n) idx.push(i * 2, i * 2 + 2, i * 2 + 1, i * 2 + 1, i * 2 + 2, i * 2 + 3);
    }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals(); return g;
  })();
  for (const sx of [1, -1]) {
    const c = joint(skull, sx * EYE_X, EYE_Y, EYE_Z);
    const ball = joint(c, 0, 0, 0);
    part(ball, SPH, eyeMat, 0, 0, 0, { s: EYE_R, ink: false });
    const ul = joint(c, 0, 0, 0), lo = joint(c, 0, 0, 0);
    part(ul, upLid, mat(LID, C.skin, { p4: [UP_EDGE, 1, 0, 0] }), 0, 0, 0, { ink: false });
    part(ul, lashGeo, M.lash, 0, 0, 0, { ink: false });
    part(lo, loLid, mat(LID, C.skin, { p4: [LO_EDGE, -1, 0, 0] }), 0, 0, 0, { ink: false });
    c.rotation.y = sx * 0.06;
    eyes.push({ c, ball, ul, lo, sx });
    // ears
    const ear = joint(skull, sx * 0.0725, -0.014, -0.006); ear.rotation.set(0, sx * 1.35, -sx * 0.12);
    const helix = new THREE.TorusGeometry(0.0128, 0.0034, 8, 20, Math.PI * 1.55); helix.rotateZ(-Math.PI * 0.27); helix.scale(1, 1.55, 1);
    part(ear, sx > 0 ? helix : mirrorX(helix), M.ear);
    part(ear, SPH, M.ear, -sx * 0.001, -0.001, -0.003, { s: [0.0105, 0.018, 0.005] });
    part(ear, SPH, M.ear, -sx * 0.002, -0.024, -0.001, { s: [0.0065, 0.008, 0.0055] });
  }
  // hair, headband
  const hairMat = mat(HAIR, C.hair, { rough: 0.5 });
  part(skull, hairGeo(RIVAL ? rivalHair() : heroHair()), hairMat);
  part(skull, ringBand(0.028, 0.058, 0.0752, 0.0952, 0.1012, 0, 40), M.band, 0, 0, 0, { r: [-0.1, 0, 0] });
  const plate = loft([[0.06, 0.0782, 0.0985, 0.1, 0], [0.026, 0.0782, 0.0985, 0.1, 0]], { n: 16, a0: -0.6, a1: 0.6 });
  part(skull, plate, mat(METAL, C.steel, { pat: RIVAL ? 7 : 6, rough: 0.25, p4: [0.043, 0, 0, 0], double: true }), 0, 0, 0, { r: [-0.1, 0, 0], ink: false });
  if (!RIVAL) for (const sx of [1, -1]) part(skull, loft([[0, 0.011, 0.0015, 0.0015], [-0.06, 0.012, 0.0015, 0.0015, 0, 0.1], [-0.12, 0.01, 0.0015, 0.0015, 0, 0.1]], { n: 6 }), M.band, sx * 0.012, 0.03, -0.106, { r: [0.35, sx * 0.3, sx * 0.25], ink: false });   // the knot's tails

  // arms and hands
  const arms = [], legs = [];
  const FING = [[0.026, 0.042, 0.043, 0.0088], [0.009, 0.046, 0.047, 0.0092], [-0.008, 0.043, 0.044, 0.0086], [-0.024, 0.034, 0.034, 0.0076]];
  const UPPER = [[0.036, 0, 0, 0], [0.024, 0.044, 0.046, 0.046], [-0.02, 0.054, 0.055, 0.052], [-0.08, 0.05, 0.057, 0.05], [-0.15, 0.046, 0.052, 0.046], [-0.23, 0.04, 0.042, 0.042], [-0.29, 0.038, 0.04, 0.04], [-0.31, 0, 0, 0]];
  const FORE = [[0.02, 0, 0, 0], [0.01, 0.04, 0.041, 0.041], [-0.04, 0.045, 0.046, 0.043], [-0.1, 0.042, 0.042, 0.038], [-0.18, 0.031, 0.031, 0.029], [-0.235, 0.019, 0.026, 0.024], [-0.255, 0, 0, 0]];
  const palmG = loft([[0.012, 0, 0, 0], [0.0, 0.018, 0.026, 0.024], [-0.03, 0.017, 0.038, 0.036], [-0.07, 0.0145, 0.041, 0.039], [-0.088, 0.012, 0.039, 0.037], [-0.097, 0, 0, 0]], { n: 18, sq: 0.5 });
  for (const sx of [1, -1]) {
    const sh = joint(spine, sx * 0.172, 0.372, 0);
    part(sh, loft(UPPER, { n: 18 }), RIVAL ? M.coat : M.skin);
    if (RIVAL) part(sh, loft([[0.042, 0, 0, 0], [0.034, 0.036, 0.04, 0.04], [0.012, 0.052, 0.055, 0.055], [-0.05, 0.053, 0.056, 0.054, 0, 0.03], [-0.2, 0.048, 0.051, 0.048, 0, 0.05], [-0.31, 0.045, 0.047, 0.045, 0, 0.04]], { n: 18, seed: 21 }), M.coat);
    else part(sh, loft([[0.043, 0, 0, 0], [0.035, 0.037, 0.04, 0.04], [0.014, 0.053, 0.055, 0.055], [-0.03, 0.055, 0.058, 0.055, 0, 0.03], [-0.09, 0.053, 0.056, 0.051, 0, 0.05], [-0.13, 0.051, 0.054, 0.049, 0, 0.04]], { n: 18, seed: 22 }), M.tunicD);   // short sleeve
    const el = joint(sh, 0, -0.29, 0);
    part(el, SPH, RIVAL ? M.coat : M.skin, 0, 0, 0, { s: RIVAL ? 0.05 : 0.041 });
    part(el, loft(FORE, { n: 18 }), RIVAL ? M.coat : M.skin);
    if (RIVAL) {
      part(el, loft([[0.03, 0.055, 0.056, 0.056], [-0.08, 0.052, 0.054, 0.05, 0, 0.04], [-0.2, 0.042, 0.044, 0.04, 0, 0.05], [-0.225, 0.038, 0.04, 0.036]], { n: 18, seed: 23 }), M.coat);
      part(el, loft([[-0.09, 0.05, 0.052, 0.048], [-0.21, 0.039, 0.041, 0.037]], { n: 18, sq: 0.3 }), M.glove, 0, 0, 0, { ink: false });   // bracer
    } else {
      part(el, loft([[-0.03, 0.049, 0.05, 0.047], [-0.1, 0.046, 0.046, 0.042], [-0.18, 0.035, 0.035, 0.033], [-0.232, 0.025, 0.031, 0.029]], { n: 20 }), M.wrap, 0, 0, 0, { ink: false });
    }
    const wr = joint(el, 0, -0.25, 0);
    const handM = RIVAL ? M.glove : M.skin;
    part(wr, palmG, RIVAL ? M.glove : M.glove);
    if (!RIVAL) part(wr, new THREE.BoxGeometry(0.004, 0.045, 0.05), M.steel, sx * 0.016, -0.045, 0.002, { ink: false });   // plate on the back of the glove
    const fingers = [];
    FING.forEach(([z, l1, l2, r], k) => {
      const f1 = joint(wr, 0, -0.085, z);
      part(f1, cap(r, l1 - 2 * r), RIVAL ? M.glove : (k < 4 ? M.glove : handM), 0, -l1 / 2, 0, { ink: false });
      const f2 = joint(f1, 0, -l1 + r * 0.6, 0);
      part(f2, cap(r * 0.9, l2 - 2 * r), handM, 0, -l2 / 2, 0, { ink: false });
      fingers.push({ f1, f2, k });
    });
    const t1 = joint(wr, -sx * 0.006, -0.02, 0.026);
    part(t1, cap(0.0105, 0.022), handM, 0, -0.02, 0, { ink: false });
    const t2 = joint(t1, 0, -0.038, 0);
    part(t2, cap(0.0095, 0.018), handM, 0, -0.016, 0, { ink: false });
    arms.push({ sh, el, wr, fingers, t1, t2, sx });
  }
  // legs and feet
  const THIGH = [[0.07, 0, 0, 0], [0.05, 0.07, 0.075, 0.075], [0.0, 0.088, 0.09, 0.088, 0, 0.012], [-0.1, 0.085, 0.088, 0.083, 0, 0.018], [-0.22, 0.075, 0.078, 0.072, 0, 0.022], [-0.34, 0.063, 0.064, 0.06, 0, 0.03], [-0.43, 0.056, 0.057, 0.055, 0, 0.03], [-0.46, 0, 0, 0]];
  const SHIN = [[0.03, 0, 0, 0], [0.02, 0.052, 0.055, 0.052], [-0.05, 0.05, 0.051, 0.058, 0, 0.02], [-0.13, 0.05, 0.046, 0.064, 0, 0.02], [-0.24, 0.043, 0.04, 0.05, 0, 0.025], [-0.34, 0.036, 0.036, 0.038], [-0.41, 0.032, 0.034, 0.034], [-0.43, 0, 0, 0]];
  const footG = loft([[-0.078, 0, 0, 0, 0], [-0.068, 0.03, 0.03, 0.036, 0], [-0.03, 0.038, 0.034, 0.05, 0], [0.03, 0.043, 0.034, 0.046, 0.004], [0.1, 0.047, 0.03, 0.03, 0.008], [0.16, 0.045, 0.025, 0.02, 0.01], [0.2, 0.031, 0.018, 0.013, 0.01], [0.214, 0, 0, 0, 0.01]], { n: 20, sq: 0.25 });
  footG.rotateX(Math.PI / 2);
  for (const sx of [1, -1]) {
    const hip = joint(body, sx * 0.088, -0.035, 0);
    part(hip, loft(THIGH, { n: 22, seed: 31 + sx }), M.pants);
    const kn = joint(hip, 0, -0.44, 0);
    part(kn, SPH, M.pants, 0, 0, 0.004, { s: [0.056, 0.058, 0.06] });
    part(kn, loft(SHIN, { n: 22, seed: 33 + sx }), M.pants);
    const ft = joint(kn, 0, -0.42, 0);
    if (RIVAL) {
      part(kn, loft([[-0.07, 0.056, 0.058, 0.066], [-0.14, 0.055, 0.052, 0.068, 0, 0.012], [-0.26, 0.048, 0.046, 0.054, 0, 0.012], [-0.37, 0.043, 0.044, 0.044], [-0.43, 0.04, 0.042, 0.042]], { n: 22 }), M.leather);   // boot shaft
      part(kn, loft([[-0.09, 0.04, 0.062, 0.0], [-0.33, 0.032, 0.05, 0.0]], { n: 10, a0: -1.0, a1: 1.0 }), M.steel, 0, 0, 0.004, { ink: false });   // shin guard
      for (const y of [-0.16, -0.3]) part(kn, ringBand(y - 0.008, y + 0.008, 0.056, 0.055, 0.064), M.strap, 0, 0, 0, { ink: false });
      part(ft, footG, M.leather, 0, -0.03, 0);
    } else {
      part(kn, loft([[-0.13, 0.054, 0.05, 0.068], [-0.24, 0.047, 0.044, 0.054], [-0.34, 0.04, 0.04, 0.042], [-0.405, 0.036, 0.038, 0.038]], { n: 22 }), M.wrap, 0, 0, 0, { ink: false });
      part(ft, footG, M.band, 0, -0.03, 0);
      if (sx < 0) {                                                                                        // kunai holster on the right thigh
        part(hip, loft([[-0.12, 0.022, 0.035, 0.03], [-0.2, 0.022, 0.034, 0.03], [-0.24, 0.0, 0, 0]], { n: 14, sq: 0.6 }), M.strap, sx * 0.088, 0, 0.012, { ink: false });
        for (const y of [-0.13, -0.2]) part(hip, ringBand(y - 0.007, y + 0.007, 0.09, 0.093, 0.088), M.strap, 0, 0, 0, { ink: false });
      }
    }
    legs.push({ hip, kn, ft, sx });
  }
  scene.add(root);
  root.updateMatrixWorld(true);

  /* ---------------------------------------------------------------- cloth tails (a tiny rope sim, drawn as ribbons) */
  const tailMat = RIVAL ? mat(CLOTH, C.sash, { pat: 1, patS: 650, rough: 0.7, double: true, alpha: true, smear: false })
    : mat(CLOTH, C.scarf, { rough: 0.9, double: true, alpha: true, smear: false });
  const tails = (RIVAL ? [{ n: 8, seg: 0.1, ax: 0.05, w: 0.045, ay: 0.05, az: -0.125 }, { n: 7, seg: 0.1, ax: -0.05, w: 0.04, ay: 0.05, az: -0.125 }]
    : [{ n: 9, seg: 0.105, ax: 0.035, w: 0.05, ay: 0.45, az: -0.09 }, { n: 7, seg: 0.1, ax: -0.04, w: 0.043, ay: 0.45, az: -0.09 }]).map((t) => {
    const g = new THREE.BufferGeometry(), idx = [];
    g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(t.n * 6), 3));
    g.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(t.n * 6), 3));
    for (let i = 0; i < t.n - 1; i++) idx.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2);
    g.setIndex(idx);
    const mesh = new THREE.Mesh(g, tailMat); mesh.frustumCulled = false; mesh.layers.enable(1); scene.add(mesh);
    return { ...t, g, mesh, p: Array.from({ length: t.n }, () => new V3()), q: Array.from({ length: t.n }, () => new V3()), anchor: new V3(t.ax, t.ay, t.az) };
  });
  const a = new V3(), d = new V3(), right = new V3(), sideV = new V3();
  function simTails(h, dt, time, settle) {
    const fx = Math.sin(h.facing), fz = Math.cos(h.facing);
    right.set(fz, 0, -fx);
    for (const t of tails) {
      a.copy(t.anchor); spine.localToWorld(a);
      if (settle) for (let i = 0; i < t.n; i++) { t.p[i].set(a.x - fx * 0.04 * i, a.y - t.seg * i, a.z - fz * 0.04 * i); t.q[i].copy(t.p[i]); }
      t.p[0].copy(a);
      const dd = dt * dt;
      for (let i = 1; i < t.n; i++) {
        const p = t.p[i], q = t.q[i];
        d.copy(p).sub(q).multiplyScalar(0.9); q.copy(p); p.add(d);
        p.x += (1.6 + 1.6 * Math.sin(time * 1.3 + i * 0.6)) * dd; p.z += (0.9 * Math.cos(time * 0.9 + i * 0.4)) * dd;
        const gust = clamp(Math.max(h.speed / 6, h.wind || 0), 0.12, 1.6);
        p.y += (-7.5 + 5.0 * Math.sin(time * 7.0 + i * 1.1 + t.ax * 40) * gust) * dd;
        if (h.wind) { p.x += (h.windX || 0) * h.wind * 9 * dd; p.z += (h.windZ || 0) * h.wind * 9 * dd; p.y += h.wind * 4 * dd; }
      }
      for (let it = 0; it < 3; it++) for (let i = 1; i < t.n; i++) {
        const p = t.p[i]; d.copy(p).sub(t.p[i - 1]); const l = d.length() || 1e-4; p.copy(t.p[i - 1]).addScaledVector(d, t.seg / l);
        const rx = p.x - h.x, rz = p.z - h.z, rr = Math.hypot(rx, rz);                    // stay off the back
        if (rr < 0.2 && p.y < h.y + (RIVAL ? 1.0 : 1.45)) { if (rr < 1e-3) { p.x = h.x - fx * 0.2; p.z = h.z - fz * 0.2; } else { p.x = h.x + rx / rr * 0.2; p.z = h.z + rz / rr * 0.2; } }
        const floor = Math.max(groundAt(p.x, p.z), 0) + 0.03; if (p.y < floor) p.y = floor;
      }
      const pos = t.g.attributes.position.array;
      for (let i = 0; i < t.n; i++) {
        d.copy(t.p[Math.min(i + 1, t.n - 1)]).sub(t.p[Math.max(i - 1, 0)]).normalize();
        sideV.copy(right).addScaledVector(d, -right.dot(d)); if (sideV.lengthSq() < 1e-4) sideV.set(0, 1, 0); sideV.normalize();
        const w = t.w * (1 - 0.45 * i / (t.n - 1)) * (i === t.n - 1 ? 0.35 : 1);
        pos[i * 6] = t.p[i].x - sideV.x * w; pos[i * 6 + 1] = t.p[i].y - sideV.y * w; pos[i * 6 + 2] = t.p[i].z - sideV.z * w;
        pos[i * 6 + 3] = t.p[i].x + sideV.x * w; pos[i * 6 + 4] = t.p[i].y + sideV.y * w; pos[i * 6 + 5] = t.p[i].z + sideV.z * w;
      }
      t.g.attributes.position.needsUpdate = true; t.g.computeVertexNormals();
    }
  }

  /* ---------------------------------------------------------------- procedural animation
     A pose is a flat array of joint angles:
       0 body height offset  1 lean  2 twist  3 roll   4-6 spine xyz   7-9 head xyz
       10-13 left arm [shoulder x, y, z, elbow]   14-17 right arm
       18-21 left leg [hip x (from vertical), hip z, knee, foot offset]   22-25 right leg
       26-27 left hand [finger curl 0 open..1 fist, wrist flex]   28-29 right hand
     Arm x < 0 swings forward, elbow < 0 bends forward; left arm z > 0 / right arm z < 0 lift outward.
     h: { x, y, z, facing, speed, phase, air, act?, shout?, wind?, expr?, look? }.  Locomotion (idle, jog,
     sprint, jump) is computed first; h.act = { a, b, k, w, mask } then blends toward named poses a→b.
     The result drives the joints through a critically damped spring, so every change of pose is smooth. */
  const NP = 30;
  const mk = (o) => {
    const a = new Float32Array(NP);
    [o.y, o.lean, o.twist, o.roll, o.spX, o.spY, o.spZ, o.hX, o.hY, o.hZ].forEach((v, i) => { a[i] = v || 0; });
    a.set(o.aL || [0.03, 0, 0.13, -0.12], 10); a.set(o.aR || [0.03, 0, -0.13, -0.12], 14);
    a.set(o.lL || [0, 0.03, 0.06, 0], 18); a.set(o.lR || [0, -0.03, 0.06, 0], 22);
    a.set(o.hL || [0.35, 0], 26); a.set(o.hR || [0.35, 0], 28);
    return a;
  };
  const POSES = {
    idle: mk({}),
    guard: mk({ y: -0.1, lean: 0.12, twist: 0.45, spY: -0.2, hY: -0.25, aL: [-1.0, 0, 0.2, -1.3], aR: [-0.6, 0, -0.35, -2.0], lL: [-0.45, 0.15, 0.75, 0], lR: [0.4, -0.15, 0.55, 0], hL: [0.92, 0.1], hR: [0.95, 0.1] }),
    cross: mk({ hX: -0.08, aL: [-0.5, 0, -0.75, -2.15], aR: [-0.42, 0, 0.75, -2.15], lL: [0, 0.1, 0.05, 0], lR: [0, -0.1, 0.05, 0], hL: [0.5, 0], hR: [0.5, 0] }),
    sign: mk({ y: -0.03, hX: 0.12, aL: [-1.0, 0, -0.42, -1.75], aR: [-1.0, 0, 0.42, -1.75], lL: [-0.1, 0.13, 0.2, 0], lR: [0.1, -0.13, 0.2, 0], hL: [0.12, 0], hR: [0.12, 0] }),
    chargeR: mk({ y: -0.2, lean: 0.25, twist: 0.35, hY: -0.35, aR: [-1.1, 0, -0.05, -0.15], aL: [-0.95, 0, -0.55, -1.2], lL: [-0.6, 0.22, 1.05, 0], lR: [0.55, -0.2, 0.65, 0], hR: [0.05, -0.5], hL: [0.3, 0] }),
    chargeLow: mk({ y: -0.14, lean: 0.16, twist: -0.25, hY: 0.25, hX: 0.05, aR: [0.3, 0, -0.62, -0.15], aL: [-0.7, 0, 0.25, -1.6], lL: [-0.5, 0.2, 0.8, 0], lR: [0.45, -0.2, 0.6, 0], hR: [0.0, 0], hL: [0.55, 0] }),
    runOrb: mk({ hX: -0.35, aR: [-0.85, 0, -0.12, -0.3], aL: [1.15, 0, 0.3, -0.1], hR: [0.25, -0.55], hL: [0.6, 0] }),
    runBolt: mk({ hX: -0.35, aR: [0.95, 0, -0.45, -0.1], aL: [1.15, 0, 0.3, -0.1], hR: [0.0, 0], hL: [0.6, 0] }),
    thrustR: mk({ y: -0.22, lean: 0.5, twist: 0.7, spY: 0.1, hY: -0.6, aR: [-1.6, 0, -0.08, -0.05], aL: [0.5, 0, 0.35, -0.9], lL: [-1.0, 0.1, 1.15, 0], lR: [0.85, -0.1, 0.15, 0.2], hR: [0.08, -1.05], hL: [0.7, 0] }),
    strikeR: mk({ y: -0.15, lean: 0.35, twist: 0.6, hY: -0.5, aR: [-1.55, 0, -0.1, -0.05], aL: [0.3, 0, 0.3, -1.8], lL: [-0.8, 0.08, 0.95, 0], lR: [0.65, -0.08, 0.25, 0.15], hR: [1.0, 0.05], hL: [0.95, 0.1] }),
    strikeL: mk({ y: -0.15, lean: 0.35, twist: -0.6, hY: 0.5, aL: [-1.55, 0, 0.1, -0.05], aR: [0.3, 0, -0.3, -1.8], lL: [0.65, 0.08, 0.25, 0.15], lR: [-0.8, -0.08, 0.95, 0], hL: [1.0, 0.05], hR: [0.95, 0.1] }),
    kickR: mk({ lean: -0.4, twist: -0.9, roll: 0.25, hY: 0.8, lR: [-1.75, -0.35, 0.15, 0.3], lL: [0.15, 0.1, 0.3, 0], aL: [-0.3, 0, 0.9, -0.6], aR: [0.4, 0, -0.7, -0.8], hL: [0.85, 0], hR: [0.85, 0] }),
    block: mk({ y: -0.1, lean: 0.15, hX: 0.15, aL: [-1.45, 0, -0.55, -1.75], aR: [-1.45, 0, 0.55, -1.75], lL: [-0.4, 0.15, 0.6, 0], lR: [0.35, -0.15, 0.5, 0], hL: [0.8, 0], hR: [0.8, 0] }),
    hit: mk({ y: -0.05, lean: -0.55, hX: -0.45, aL: [-0.7, 0, 0.9, -0.3], aR: [-0.5, 0, -1.0, -0.5], lL: [-0.55, 0.1, 0.7, 0], lR: [-0.25, -0.1, 0.4, 0], hL: [0.15, -0.3], hR: [0.2, -0.3] }),
    land: mk({ y: -0.43, lean: 0.75, hX: -0.55, aR: [-1.1, 0, -0.15, -0.05], aL: [0.7, 0, 0.6, -0.4], lL: [-1.35, 0.25, 2.1, 0], lR: [0.35, -0.3, 2.0, 0.6], hR: [0.15, -0.9], hL: [0.4, 0] }),
    slash: mk({ y: -0.32, lean: 0.5, twist: -0.35, hY: 0.2, aR: [0.95, 0, -0.75, -0.05], aL: [-0.6, 0, 0.5, -1.4], lL: [-1.0, 0.3, 1.3, 0], lR: [0.9, -0.3, 0.6, 0.2], hR: [0.0, 0], hL: [0.5, 0] }),
    kneel: mk({ y: -0.44, lean: 0.45, hX: 0.5, aL: [-0.6, 0, 0.1, -0.9], aR: [0.1, 0, -0.2, -0.3], lL: [-1.3, 0.12, 1.4, 0], lR: [0.3, -0.12, 2.25, 0.7], hL: [0.5, 0], hR: [0.3, 0] }),
    tired: mk({ y: -0.06, lean: 0.22, hX: 0.18, aL: [-0.15, 0, 0.2, -0.3], aR: [-0.15, 0, -0.2, -0.3], lL: [-0.12, 0.14, 0.25, 0], lR: [0.12, -0.14, 0.25, 0], hL: [0.45, 0], hR: [0.45, 0] }),
  };
  const isUpper = (i) => (i >= 4 && i <= 17) || i >= 26;
  const P = new Float32Array(NP), T = new Float32Array(NP), PS = new Float32Array(NP), PV = new Float32Array(NP);
  function locomotion(h, time, out) {
    const w = clamp(h.speed / 3.2, 0, 1), r = sstep(4.4, 7.6, h.speed), air = h.air || 0;
    const s = Math.sin(h.phase), c = Math.cos(h.phase), br = Math.sin(time * 1.9);
    const A = mix(0.55, 1.02, r) * w, B = mix(0.95, 1.75, r) * w;
    const lean = mix(0.05 * w, 0.58, r) - 0.12 * air;
    out[0] = mix(0.022, 0.05, r) * w * Math.cos(2 * h.phase) - 0.05 * r + 0.005 * br * (1 - w);
    out[1] = lean; out[2] = -0.12 * w * (1 - r) * s; out[3] = 0.03 * w * s * r;
    out[4] = 0.03 * br * (1 - w); out[5] = 0.22 * w * (1 - r) * s; out[6] = 0;
    out[7] = -lean * 0.8 + 0.03 * (1 - w); out[8] = 0.28 * Math.sin(time * 0.45) * (1 - w); out[9] = 0;
    legs.forEach((L, i) => {
      const sg = L.sx, ls = sg * s, lc = sg * c, o = 18 + i * 4;
      let th = -A * ls + 0.12 * r * w, kn = B * Math.max(0, lc) + 0.1 * w;
      th = mix(th, sg > 0 ? -1.15 : -0.3, air); kn = mix(kn, sg > 0 ? 1.8 : 1.0, air);
      out[o] = th + 0.1 * lean; out[o + 1] = sg * 0.03; out[o + 2] = kn;
      out[o + 3] = clamp(-(th + kn) * 0.55 + lean * 0.3, -0.7, 0.5) + 0.5 * air;
    });
    arms.forEach((Arm, i) => {
      const sg = Arm.sx, as = sg * s, o = 10 + i * 4;
      let sx = mix(0.03 * br, 0.62 * as, w), el = mix(-0.12, -(0.55 + 0.35 * Math.max(0, -as)), w), sz = sg * mix(0.13, 0.1, w);
      sx = mix(sx, 1.18 + 0.07 * Math.sin(2 * h.phase + sg), r); el = mix(el, -0.1, r); sz = mix(sz, sg * 0.3, r);
      sx = mix(sx, -0.5, air); sz = mix(sz, sg * 0.95, air); el = mix(el, -0.5, air);
      out[o] = sx - lean * 0.2; out[o + 1] = 0; out[o + 2] = sz; out[o + 3] = el;
      out[26 + i * 2] = mix(0.35, 0.7, r); out[27 + i * 2] = 0;
    });
  }
  function blendAct(act, out) {
    const w = clamp(act.w === undefined ? 1 : act.w, 0, 1); if (w <= 0) return;
    const A = POSES[act.a] || POSES.idle, B = POSES[act.b || act.a] || A, k = clamp(act.k || 0, 0, 1);
    for (let i = 0; i < NP; i++) T[i] = mix(A[i], B[i], k);
    for (const o of [21, 25]) T[o] = clamp(-(T[o - 3] + T[o - 1]), -1, 1) + T[o];                // keep feet flat on the floor
    for (let i = 0; i < NP; i++) if (act.mask !== 'upper' || isUpper(i)) out[i] = mix(out[i], T[i], w);
  }
  function apply(Q, h) {
    root.position.set(h.x, h.y, h.z); root.rotation.y = h.facing;
    body.position.y = HIP + Q[0] * LEGK;
    body.rotation.set(Q[1], Q[2], Q[3]);
    spine.rotation.set(Q[4], Q[5], Q[6]);
    head.rotation.set(Q[7], Q[8], Q[9]);
    arms.forEach((Arm, i) => {
      const o = 10 + i * 4, sx = Arm.sx, curl = clamp(Q[26 + i * 2], 0, 1.1), wrist = Q[27 + i * 2];
      Arm.sh.rotation.set(Q[o], Q[o + 1], Q[o + 2]); Arm.el.rotation.x = Q[o + 3];
      Arm.wr.rotation.set(0, 0, -sx * wrist);
      for (const F of Arm.fingers) { F.f1.rotation.set((1.5 - F.k) * (1 - curl) * 0.07, 0, -sx * curl * 1.45); F.f2.rotation.z = -sx * curl * 1.65; }
      Arm.t1.rotation.set(-0.5 - curl * 0.45, 0, -sx * (0.4 + curl * 0.55)); Arm.t2.rotation.z = -sx * curl * 0.9;
    });
    legs.forEach((L, i) => { const o = 18 + i * 4; L.hip.rotation.set(Q[o] - Q[1], 0, Q[o + 1]); L.kn.rotation.x = Q[o + 2]; L.ft.rotation.x = Q[o + 3]; });
    for (const pn of panels) {
      const o = 18 + pn.leg * 4, th = Q[o] - Q[1];
      pn.j.rotation.set(pn.front ? Math.min(th, 0) * 0.9 + Math.max(th, 0) * 0.18 : Math.max(th, 0) * 0.9 + Math.min(th, 0) * 0.18, 0, Q[o + 1] * 0.8);
    }
  }

  /* ---------------------------------------------------------------- the face rig */
  const FK = ['jaw', 'smileL', 'smileR', 'wide', 'snarl', 'frown', 'browIn', 'browOut', 'furrow', 'squint', 'lid', 'pupil'];
  const EXPR = {
    neutral: {},
    calm: { lid: -0.12, smileL: 0.06, smileR: 0.06 },
    focus: { furrow: 0.45, squint: 0.3, lid: -0.18, frown: 0.12 },
    fierce: { furrow: 0.95, squint: 0.55, lid: -0.12, snarl: 0.22, frown: 0.3 },
    shout: { jaw: 0.95, wide: 0.55, snarl: 0.75, furrow: 1.0, squint: 0.55, lid: 0.08 },
    strain: { jaw: 0.06, snarl: 0.95, wide: 0.65, furrow: 1.0, squint: 0.75, lid: -0.25 },
    pain: { jaw: 0.25, snarl: 0.9, wide: 0.55, furrow: 0.6, browIn: 0.95, squint: 1.0, lid: -0.82, frown: 0.45 },
    shock: { jaw: 0.6, browIn: 0.85, browOut: 0.9, lid: 0.6, pupil: -0.45, frown: 0.25 },
    smirk: { smileL: 0.7, smileR: 0.1, squint: 0.25, lid: -0.22, browOut: 0.12 },
    smile: { smileL: 0.5, smileR: 0.5, squint: 0.35, lid: -0.15 },
    tired: { jaw: 0.3, browIn: 0.45, lid: -0.42, frown: 0.25 },
    closed: { lid: -1.0, browIn: 0.1, frown: 0.05 },
  };
  const FT = {}, FS_ = {}, FV = {};
  FK.forEach((k) => { FT[k] = FS_[k] = FV[k] = 0; });
  const seedB = RIVAL ? 7.31 : 2.17, hsh = (n) => { const s = Math.sin(n * 12.9898 + seedB * 78.233) * 43758.5453; return s - Math.floor(s); };
  const BP = RIVAL ? 3.7 : 3.1;
  function blinkAt(t) {
    const i = Math.floor(t / BP); let b = 0;
    for (const j of [i - 1, i]) { const t0 = j * BP + hsh(j) * (BP - 0.35), x = (t - t0) / 0.18; if (x > 0 && x < 1) b = Math.max(b, x < 0.35 ? sstep(0, 0.35, x) : 1 - sstep(0.35, 1, x)); }
    return b;
  }
  const lookL = new V3(), eyeW = new V3();
  function addExpr(e, w) { const p = EXPR[e] || EXPR.neutral; for (const k in p) FT[k] += p[k] * w; }
  function face(h, time, dt, snapF) {
    FK.forEach((k) => { FT[k] = 0; });
    const e = h.expr || (RIVAL ? 'smirk' : 'calm');
    if (typeof e === 'string') addExpr(e, 1); else { addExpr(e.a, 1 - clamp(e.k || 0, 0, 1)); addExpr(e.b || e.a, clamp(e.k || 0, 0, 1)); }
    const sh = clamp(h.shout || 0, 0, 1);
    if (sh > 0) FK.forEach((k) => { FT[k] = mix(FT[k], EXPR.shout[k] || 0, sh); });
    FT.jaw += 0.025 * (0.5 + 0.5 * Math.sin(time * 1.9));                                         // breathing
    if (snapF) FK.forEach((k) => { FS_[k] = FT[k]; FV[k] = 0; });
    else if (dt > 0) {
      const w = 24, n = Math.ceil(dt * 240), hdt = dt / n;
      for (let s = 0; s < n; s++) for (const k of FK) { FV[k] += (w * w * (FT[k] - FS_[k]) - 2 * w * FV[k]) * hdt; FS_[k] += FV[k] * hdt; }
    }
    const F = FS_, U4 = headMat.uniforms;
    U4.uFA.value.set(clamp(F.jaw, 0, 1.1), F.smileL, F.smileR, clamp(F.wide, 0, 1));
    U4.uFB.value.set(clamp(F.snarl, 0, 1), F.frown, F.browIn, F.browOut);
    U4.uFC.value.set(clamp(F.furrow, 0, 1.2), clamp(F.squint, 0, 1), 0, 0);
    eyeMat.uniforms.uP4.value.x = clamp(1 + F.pupil, 0.45, 1.6);
    // gaze: at the target if there is one, otherwise ahead with small saccades
    const blink = blinkAt(time), lidV = mix(clamp(F.lid, -1, 1), -1, blink);
    const sq = clamp(F.squint, 0, 1), loRaise = sq * 0.2 + Math.max(F.smileL + F.smileR, 0) * 0.04;
    for (const E of eyes) {
      let yaw = 0.035 * Math.sin(time * 0.7 + E.sx) + 0.03 * (hsh(Math.floor(time * 1.3)) - 0.5), pitch = 0.02 * (hsh(Math.floor(time * 1.3) + 17) - 0.5);
      if (h.look) {
        E.c.updateMatrixWorld(true);
        lookL.set(h.look.x, h.look.y, h.look.z); E.c.worldToLocal(lookL);
        yaw = clamp(Math.atan2(lookL.x, lookL.z), -0.55, 0.55); pitch = clamp(Math.atan2(lookL.y, Math.hypot(lookL.x, lookL.z)), -0.35, 0.35);
        if (lookL.z < 0) { yaw = Math.sign(lookL.x) * 0.55; }
      }
      E.ball.rotation.set(-pitch, yaw, 0, 'YXZ');
      const close = UP_EDGE - LO_EDGE - loRaise;
      E.ul.rotation.x = clamp((lidV < 0 ? -lidV * close : -lidV * 0.24) + sq * 0.1 - pitch * 0.6, -0.3, close);
      E.lo.rotation.x = -loRaise - pitch * 0.25;
    }
  }
  // secondary motion of the hair: a spring on the skull's world motion, plus the wind
  const hp = new V3(), hpP = new V3(), hv = new V3(), hvP = new V3(), acc = new V3(), so = new V3(), sv = new V3(), sw = new V3(), qInv = new THREE.Quaternion();
  const HK = RIVAL ? 70 : 320, HC = RIVAL ? 7 : 26, HMAX = RIVAL ? 0.06 : 0.016;
  function hairSpring(h, dt, time, snapH) {
    skull.getWorldPosition(hp);
    if (snapH) { hpP.copy(hp); hvP.set(0, 0, 0); so.set(0, 0, 0); sv.set(0, 0, 0); }
    else if (dt > 0) {
      hv.copy(hp).sub(hpP).divideScalar(dt); acc.copy(hv).sub(hvP).divideScalar(dt); if (acc.length() > 60) acc.setLength(60);
      hpP.copy(hp); hvP.copy(hv);
      const wind = (h.wind || 0.15) + h.speed * 0.05;
      sw.set(0.6 + (h.windX || 0), 0.1, 0.3 + (h.windZ || 0)).multiplyScalar(wind * (RIVAL ? 0.03 : 0.008) * (0.75 + 0.25 * Math.sin(time * 2.3)));
      const n = Math.ceil(dt * 240), hdt = dt / n;
      for (let s = 0; s < n; s++) { sv.addScaledVector(so.clone().sub(sw).multiplyScalar(-HK).addScaledVector(sv, -HC).addScaledVector(acc, -1), hdt); so.addScaledVector(sv, hdt); }
      if (so.length() > HMAX) so.setLength(HMAX);
    }
    skull.getWorldQuaternion(qInv).invert();
    RU.uSway.value.copy(so).applyQuaternion(qInv).divide(skull.scale);
  }

  const prevRoot = new V3();
  let fresh = true;
  function pose(h, time, dt) {
    locomotion(h, time, P);
    if (h.act) { if (Array.isArray(h.act)) h.act.forEach((x) => blendAct(x, P)); else blendAct(h.act, P); }
    if (fresh) { PS.set(P); PV.fill(0); }
    else if (dt > 0) {
      const w = 60, n = Math.ceil(dt * 240), hdt = dt / n;
      for (let s = 0; s < n; s++) for (let i = 0; i < NP; i++) { PV[i] += (w * w * (P[i] - PS[i]) - 2 * w * PV[i]) * hdt; PS[i] += PV[i] * hdt; }
    }
    apply(PS, h);
    root.updateMatrixWorld(true);
    RU.uRig.value.set(h.x, h.z);
    face(h, time, dt, fresh);
    hairSpring(h, dt, time, fresh);
    root.updateMatrixWorld(true);
    fresh = false;
  }

  return {
    root,
    update(h, dt, time) {
      for (const m of smearList) m.userData.prev.copy(m.matrixWorld);
      prevRoot.copy(root.position);
      pose(h, time, dt);
      RU.uInvDt.value = dt > 0 ? 1 / dt : 0;
      RU.uRootVel.value.copy(root.position).sub(prevRoot).multiplyScalar(RU.uInvDt.value);
      if (dt <= 0) return;                                                              // hit-stop: everything holds still
      const n = dt > 1 / 45 ? 2 : 1;
      for (let i = 0; i < n; i++) simTails(h, Math.min(dt, 1 / 20) / n, time, false);
    },
    reset(h, time = 0) {
      fresh = true; pose(h, time, 0);
      for (const m of smearList) m.userData.prev.copy(m.matrixWorld);
      RU.uInvDt.value = 0;
      simTails(h, 1 / 60, time, true); for (let i = 0; i < 50; i++) simTails(h, 1 / 60, time + i / 60, false);
    },
    setVisible(v) { root.visible = v; tails.forEach((t) => { t.mesh.visible = v; }); },
    setSmear(on) { RU.uSmearOn.value = on ? 1 : 0; },
    snap() { fresh = true; },
    // world-space anchors for effects (call after update)
    handPos(side, out = new V3()) { return arms[side === 'L' ? 0 : 1].wr.localToWorld(out.set(0, -0.06, 0)); },
    headPos(out = new V3()) { return skull.localToWorld(out.set(0, -0.003, 0.06)); },
    chestPos(out = new V3()) { return spine.localToWorld(out.set(0, 0.26, 0.02)); },
    poses: Object.keys(POSES), expressions: Object.keys(EXPR),
  };
};
