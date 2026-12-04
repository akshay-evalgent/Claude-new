/* Anime VFX engine for the mountain lake world.
   Every effect is a pure function of time: a burst stores its birth time and launch parameters, and the
   shaders work out where each particle is at any moment. That makes the whole fight scrubbable and
   frame-exact for video export, and costs nothing on the CPU per particle.

   Layers
     particles  stateless GPU particles in two pools: cel (opaque, alpha-tested) and glow (additive HDR)
     meshes     shock rings, light domes, water crowns, energy orbs, lightning, slash arcs, wind vortices, speed trails
     lights     up to two energy lights that tint everything near them
     ripples    up to twelve ring-wave sources fed to the lake shader */
window.createFX = function ({ U, COMMON, scene }) {
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
  const mix = (a, b, t) => a + (b - a) * t;
  const sstep = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
  function rng(seed) { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
  const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);

  const FX_T = U.uFxT || { value: 0 };
  const shared = { ...U, uFxT: FX_T };
  const additive = (m) => Object.assign(m, {
    transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendEquation: THREE.AddEquation,
    blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor,
  });

  /* ================================================================ particles */
  const KIND = { spray: 0, smoke: 1, spark: 2, debris: 3, leaf: 4, mote: 5, glow: 6, foam: 7 };
  const P_VS = COMMON + /* glsl */`
attribute vec4 aP0, aV0, aPr, aCol, aEx;
varying vec2 vQ; varying vec4 vCol; varying float vU; varying float vKind; varying float vSeed; varying vec3 vWp; varying vec2 vScr;
void main(){
  float age = uFxT - aP0.w, life = aV0.w, kind = aPr.w;
  gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
  if (age < 0.0 || age > life) return;
  float k = aPr.y, g = aPr.z, u = age/life;
  vec3 p, v;
  if (kind > 4.5 && kind < 5.5) {                       // mote: spirals into its anchor
    float ang = u*aEx.z + aEx.x*6.283, c = cos(ang), s = sin(ang);
    vec3 off = aV0.xyz; off.xz = mat2(c, -s, s, c)*off.xz;
    float pull = pow(1.0 - u, 1.7);
    p = aP0.xyz + off*pull; v = -off*1.7/life;
  } else {
    float e = exp(-k*age);
    vec3 dp = k > 1e-3 ? aV0.xyz*(1.0 - e)/k : aV0.xyz*age;
    float gy = k > 1e-3 ? g/k*(age - (1.0 - e)/k) : 0.5*g*age*age;
    p = aP0.xyz + dp + vec3(0.0, gy, 0.0);
    v = aV0.xyz*(k > 1e-3 ? e : 1.0) + vec3(0.0, k > 1e-3 ? g/k*(1.0 - e) : g*age, 0.0);
    if (kind > 3.5 && kind < 4.5) { p.x += sin(age*2.3 + aEx.x*20.0)*0.5; p.z += cos(age*1.7 + aEx.x*13.0)*0.5; p.y += sin(age*3.1 + aEx.x*7.0)*0.15; }
  }
  if (p.y < aEx.y) {
    if (kind < 0.5 || (kind > 2.5 && kind < 3.5) || (kind > 1.5 && kind < 2.5)) return;   // droplets, sparks and chips vanish into the water
    p.y = aEx.y; v.y = 0.0;
  }
  float size = aPr.x*(1.0 + aEx.z*age*step(kind, 1.5)*step(0.5, kind) + aEx.z*age*step(5.5, kind)*step(kind, 6.5));
  if (kind > 0.5 && kind < 1.5) size *= smoothstep(0.0, 0.12, u)*0.6 + 0.4;
  vQ = position.xy; vCol = aCol; vU = u; vKind = kind; vSeed = aEx.x;
  if (kind > 6.5) {                                      // foam lies flat on the water
    float a = aEx.x*6.283, c = cos(a), s = sin(a);
    vec2 q = mat2(c, -s, s, c)*position.xy*size*(0.6 + 0.8*u);
    vWp = p + vec3(q.x, 0.02, q.y);
    gl_Position = projectionMatrix*viewMatrix*vec4(vWp, 1.0);
    return;
  }
  vWp = p;
  vec4 mv = viewMatrix*vec4(p, 1.0);
  vec2 vv = (viewMatrix*vec4(v, 0.0)).xy;
  float sp = length(vv);
  vec2 off;
  if (aEx.w > 0.0 && sp > 0.05) {
    vec2 d = vv/sp, n = vec2(-d.y, d.x);
    off = d*position.y*(size + sp*aEx.w) + n*position.x*size;
  } else {
    float a = aEx.x*6.283 + age*(kind > 2.5 && kind < 3.5 ? 6.0 : 0.3), c = cos(a), s = sin(a);
    off = mat2(c, -s, s, c)*position.xy*size;
  }
  mv.xy += off;
  gl_Position = projectionMatrix*mv;
  vScr = off;
}`;
  const P_FS_CEL = COMMON + /* glsl */`
uniform vec2 uSunScr;
varying vec2 vQ; varying vec4 vCol; varying float vU; varying float vKind; varying float vSeed; varying vec3 vWp; varying vec2 vScr;
void main(){
  if (uClip > 0.5 && vWp.y < -0.02) discard;
  float r = length(vQ);
  vec3 col;
  if (vKind < 0.5) {                                     // droplet: white body, blue rim, shrinks away
    if (r > 1.0 - smoothstep(0.55, 1.0, vU)*0.85) discard;
    float lit = step(-0.15, dot(normalize(vQ + 1e-4), normalize(uSunScr + 1e-4)));
    col = mix(vec3(0.62, 0.80, 0.95), vec3(1.0), smoothstep(0.75, 0.55, r));
    col *= mix(uShCol*1.25 + 0.1, uSunCol, mix(0.55, 1.0, lit));
  } else if (vKind < 1.5) {                              // cel smoke: two tones, noisy edge that erodes with age
    if (hash21(gl_FragCoord.xy) > smoothstep(0.6, 2.6, distance(vWp, cameraPosition))) discard;   // dissolve as the lens passes through
    float n = vnoise(vQ*1.9 + vSeed*40.0) + 0.5*vnoise(vQ*4.3 + vSeed*17.0);
    float edge = r + (n - 0.75)*0.42;
    if (edge > 1.0 - pow(vU, 1.4)*0.95) discard;
    float lit = step(0.0, dot(vQ, normalize(uSunScr + 1e-4)) + (n - 0.75)*0.6 + 0.25);
    vec3 base = vCol.rgb;
    col = mix(base*uShCol*1.15 + 0.04, base*uSunCol, lit);
    col = mix(col, uFogCol, 0.15);
  } else if (vKind < 3.5) {                              // chip of stone or a fleck of water
    if (max(abs(vQ.x), abs(vQ.y)) > 0.75) discard;
    col = vCol.rgb*mix(uShCol, uSunCol, step(0.0, vQ.x + vQ.y));
  } else if (vKind < 4.5) {                              // leaf
    if (length(vQ*vec2(1.0, 2.2)) > 1.0) discard;
    col = vCol.rgb*mix(uShCol*1.2, uSunCol, step(0.0, vQ.y));
  } else {                                               // foam patch on the water
    float n = vnoise(vQ*2.5 + vSeed*30.0);
    if (r + (n - 0.5)*0.6 > 1.0 - vU*0.9) discard;
    col = mix(vec3(0.78, 0.9, 0.98), vec3(1.0), step(0.5, n))*mix(uShCol*1.3, uSunCol, 0.8);
  }
  gl_FragColor = vec4(applyFog(col, vWp), 0.0);
}`;
  const P_FS_GLOW = COMMON + /* glsl */`
varying vec2 vQ; varying vec4 vCol; varying float vU; varying float vKind; varying float vSeed; varying vec3 vWp; varying vec2 vScr;
void main(){
  if (uClip > 0.5 && vWp.y < -0.02) discard;
  float r = length(vQ), a;
  vec3 col = vCol.rgb;
  if (vKind < 2.5) {                                     // spark streak with a white-hot core
    a = (1.0 - smoothstep(0.0, 1.0, abs(vQ.x)))*(1.0 - smoothstep(0.3, 1.0, abs(vQ.y)));
    col = mix(col, vec3(1.0), smoothstep(0.55, 0.95, a));
    a *= 1.0 - smoothstep(0.6, 1.0, vU);
  } else if (vKind < 5.5) {                              // mote
    a = exp(-r*r*5.0)*smoothstep(0.0, 0.15, vU);
    col = mix(col, vec3(1.0), exp(-r*r*20.0));
  } else {                                               // glow haze
    a = exp(-r*r*3.2)*(1.0 - smoothstep(0.2, 1.0, vU))*smoothstep(0.0, 0.05, vU);
  }
  gl_FragColor = vec4(col*vCol.a*a, 0.0);
}`;
  function makeLayer(max, glow) {
    const geo = new THREE.InstancedBufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3));
    geo.setIndex([0, 1, 2, 0, 2, 3]);
    const attrs = {};
    for (const n of ['aP0', 'aV0', 'aPr', 'aCol', 'aEx']) { const a = new THREE.InstancedBufferAttribute(new Float32Array(max * 4), 4); a.setUsage(THREE.DynamicDrawUsage); geo.setAttribute(n, a); attrs[n] = a; }
    geo.instanceCount = 0;
    const mat = new THREE.ShaderMaterial({ uniforms: { ...shared, uSunScr: { value: new THREE.Vector2(-0.6, 0.6) } }, vertexShader: P_VS, fragmentShader: glow ? P_FS_GLOW : P_FS_CEL });
    if (glow) additive(mat);
    const mesh = new THREE.Mesh(geo, mat); mesh.frustumCulled = false; mesh.renderOrder = glow ? 20 : 2;
    scene.add(mesh);
    return { geo, attrs, mesh, max, head: 0, count: 0, dirty: false };
  }
  const cel = makeLayer(70000, false), glow = makeLayer(36000, true);
  /* p: { pos, vel, t, life, size, drag, g, kind, col:[r,g,b], i (intensity), seed, floor, grow, stretch } */
  function emit(p) {
    const L = (p.kind === 'spark' || p.kind === 'mote' || p.kind === 'glow') ? glow : cel, i = L.head;
    L.head = (i + 1) % L.max; L.count = Math.min(L.count + 1, L.max); L.dirty = true;
    const A = L.attrs, o = i * 4, c = p.col || [1, 1, 1];
    A.aP0.array.set([p.pos.x, p.pos.y, p.pos.z, p.t], o);
    A.aV0.array.set([p.vel.x, p.vel.y, p.vel.z, p.life], o);
    A.aPr.array.set([p.size, p.drag || 0, p.g || 0, KIND[p.kind]], o);
    A.aCol.array.set([c[0], c[1], c[2], p.i === undefined ? 1 : p.i], o);
    A.aEx.array.set([p.seed === undefined ? Math.random() : p.seed, p.floor === undefined ? -0.02 : p.floor, p.grow || 0, p.stretch || 0], o);
  }
  function flush() {
    for (const L of [cel, glow]) if (L.dirty) { for (const a of Object.values(L.attrs)) a.needsUpdate = true; L.geo.instanceCount = L.count; L.dirty = false; }
  }

  /* ---------------------------------------------------------------- burst helpers (all deterministic given a seed) */
  const tmp = V(), tmp2 = V();
  const randDir = (R, out, upBias = 0) => { const z = R() * 2 - 1, a = R() * 6.283, s = Math.sqrt(1 - z * z); out.set(s * Math.cos(a), z, s * Math.sin(a)); out.y = Math.abs(out.y) * upBias + out.y * (1 - upBias); return out.normalize(); };
  const B = {
    /* water thrown up and out: crowns, footsteps, wakes */
    spray(t, pos, { n = 200, speed = [3, 10], up = [2, 8], spread = 1, size = [0.04, 0.11], seed = 1, dir = null, cone = 0.6, life = [0.8, 1.8], radius = 0.2 } = {}) {
      const R = rng(seed);
      for (let i = 0; i < n; i++) {
        let vx, vz;
        if (dir) { const a = Math.atan2(dir.z, dir.x) + (R() - 0.5) * 2 * cone; vx = Math.cos(a); vz = Math.sin(a); }
        else { const a = R() * 6.283; vx = Math.cos(a); vz = Math.sin(a); }
        const sp = mix(speed[0], speed[1], Math.pow(R(), 0.7)) * spread, uy = mix(up[0], up[1], R());
        emit({ kind: 'spray', t: t + R() * 0.04, pos: V(pos.x + vx * radius * R(), pos.y, pos.z + vz * radius * R()), vel: V(vx * sp, uy, vz * sp), life: mix(life[0], life[1], R()), size: mix(size[0], size[1], R()), drag: 0.6, g: -9.8, seed: R(), floor: -0.05, stretch: 0.03 });
      }
    },
    mist(t, pos, { n = 30, radius = 1, speed = [0.5, 2.5], up = [0.2, 1.2], size = [0.6, 1.4], life = [1.6, 3.2], grow = 0.6, col = [0.95, 0.97, 1.0], seed = 2, ring = false } = {}) {
      const R = rng(seed);
      for (let i = 0; i < n; i++) {
        const a = R() * 6.283, rr = ring ? radius : radius * Math.sqrt(R()), sp = mix(speed[0], speed[1], R());
        emit({ kind: 'smoke', t: t + R() * 0.06, pos: V(pos.x + Math.cos(a) * rr, pos.y + R() * 0.4, pos.z + Math.sin(a) * rr), vel: V(Math.cos(a) * sp, mix(up[0], up[1], R()), Math.sin(a) * sp), life: mix(life[0], life[1], R()), size: mix(size[0], size[1], R()), drag: 1.4, g: 0.25, col, seed: R(), floor: 0.05, grow });
      }
    },
    sparks(t, pos, { n = 60, speed = [6, 18], col = [1.0, 0.8, 0.45], i = 3, life = [0.18, 0.5], size = [0.02, 0.045], seed = 3, g = -6, stretch = 0.035, dir = null, cone = 3.14 } = {}) {
      const R = rng(seed);
      for (let k = 0; k < n; k++) {
        randDir(R, tmp, 0.2);
        if (dir) { tmp2.copy(dir).normalize(); if (tmp.dot(tmp2) < Math.cos(cone)) tmp.reflect(tmp2).negate(); }
        const sp = mix(speed[0], speed[1], R());
        emit({ kind: 'spark', t: t + R() * 0.02, pos: pos.clone(), vel: tmp.clone().multiplyScalar(sp), life: mix(life[0], life[1], R()), size: mix(size[0], size[1], R()), drag: 3, g, col, i, seed: R(), floor: -0.02, stretch });
      }
    },
    motes(t0, t1, anchor, { n = 120, radius = [0.8, 2.2], col = [0.5, 0.9, 1.0], i = 2.5, life = [0.5, 1.0], size = [0.02, 0.05], spin = 6, seed = 4, flat = 0.5 } = {}) {
      const R = rng(seed);
      for (let k = 0; k < n; k++) {
        const t = mix(t0, t1, k / n), at = typeof anchor === 'function' ? anchor(t) : anchor;
        randDir(R, tmp); tmp.y *= flat; tmp.normalize().multiplyScalar(mix(radius[0], radius[1], R()));
        emit({ kind: 'mote', t, pos: at.clone(), vel: tmp.clone(), life: mix(life[0], life[1], R()), size: mix(size[0], size[1], R()), col, i, seed: R(), grow: spin * (R() > 0.5 ? 1 : -1), floor: -10 });
      }
    },
    glowPuff(t, pos, { size = 2, life = 0.5, col = [1, 1, 1], i = 2, grow = 1.5 } = {}) {
      emit({ kind: 'glow', t, pos: pos.clone(), vel: V(), life, size, col, i, grow, seed: 0.5, floor: -10 });
    },
    debris(t, pos, { n = 30, speed = [4, 10], up = [4, 9], col = [0.4, 0.42, 0.5], size = [0.03, 0.08], seed = 5 } = {}) {
      const R = rng(seed);
      for (let k = 0; k < n; k++) { const a = R() * 6.283, sp = mix(speed[0], speed[1], R()); emit({ kind: 'debris', t, pos: pos.clone(), vel: V(Math.cos(a) * sp, mix(up[0], up[1], R()), Math.sin(a) * sp), life: 2.5, size: mix(size[0], size[1], R()), drag: 0.3, g: -12, col, seed: R(), floor: -0.05 }); }
    },
    foam(t, pos, { n = 20, radius = 1, size = [0.3, 0.8], life = [1.5, 3], speed = [0.2, 1.2], seed = 6 } = {}) {
      const R = rng(seed);
      for (let k = 0; k < n; k++) { const a = R() * 6.283, rr = radius * Math.sqrt(R()), sp = mix(speed[0], speed[1], R()); emit({ kind: 'foam', t: t + R() * 0.1, pos: V(pos.x + Math.cos(a) * rr, 0, pos.z + Math.sin(a) * rr), vel: V(Math.cos(a) * sp, 0, Math.sin(a) * sp), life: mix(life[0], life[1], R()), size: mix(size[0], size[1], R()), drag: 1.5, seed: R(), floor: 0 }); }
    },
    leaves(t0, t1, center, { n = 60, area = 30, wind = [2.5, 0.2, 1.2], seed = 7, col = [[0.42, 0.66, 0.28], [0.95, 0.70, 0.78], [0.98, 0.86, 0.5]] } = {}) {
      const R = rng(seed);
      for (let k = 0; k < n; k++) {
        const t = mix(t0, t1, R()), c = col[Math.floor(R() * col.length)];
        emit({ kind: 'leaf', t, pos: V(center.x + (R() - 0.5) * area - wind[0] * 3, center.y + 0.5 + R() * 6, center.z + (R() - 0.5) * area - wind[2] * 3), vel: V(wind[0] * (0.7 + 0.6 * R()), wind[1], wind[2] * (0.7 + 0.6 * R())), life: 7 + R() * 4, size: 0.07 + 0.05 * R(), drag: 0, g: -0.35, col: c, seed: R(), floor: 0.02 });
      }
    },
  };

  /* ================================================================ mesh effects */
  const records = [];
  const add = (type, t0, dur, p = {}) => { const r = { type, t0, dur, ...p }; records.push(r); return r; };
  const live = (t) => (r) => t >= r.t0 && t <= r.t0 + r.dur;

  /* shock ring on the water: foam (cel) or energy (glow) */
  const RING_FS = COMMON + /* glsl */`
uniform float uR, uW, uA, uSeed, uStyle; uniform vec3 uCol; varying vec2 vUv; varying vec3 vWp;
void main(){
  vec2 q = vUv*2.0 - 1.0; float d = length(q)*uR*1.25, ang = atan(q.y, q.x);
  float n = vnoise(vec2(ang*9.0 + uSeed*13.0, d*0.8)), x = (d - uR)/uW;
  if (uStyle < 0.5) {
    float band = 1.0 - smoothstep(0.0, 1.0, abs(x + (n - 0.5)*0.9));
    if (band < 0.5 + (1.0 - uA)*0.45 || x > 1.2) discard;
    vec3 col = mix(vec3(0.66, 0.84, 0.97), vec3(1.0), step(0.0, x + 0.2))*mix(uShCol*1.3, uSunCol, 0.85);
    gl_FragColor = vec4(applyFog(col, vWp), 0.0);
  } else {
    float band = exp(-x*x*2.0)*(0.6 + 0.6*n)*uA;
    gl_FragColor = vec4(uCol*band, 0.0);
  }
}`;
  const RING_VS = `varying vec2 vUv; varying vec3 vWp; void main(){ vUv = uv; vec4 w = modelMatrix*vec4(position, 1.0); vWp = w.xyz; gl_Position = projectionMatrix*viewMatrix*w; }`;
  const planeGeo = new THREE.PlaneGeometry(2, 2).rotateX(-Math.PI / 2);
  function pool(n, make) { const items = []; for (let i = 0; i < n; i++) { const m = make(i); m.visible = false; m.frustumCulled = false; scene.add(m); items.push(m); } return items; }
  const ringMat = (style) => { const m = new THREE.ShaderMaterial({ uniforms: { ...shared, uR: { value: 1 }, uW: { value: 0.3 }, uA: { value: 1 }, uSeed: { value: 0 }, uStyle: { value: style }, uCol: { value: V(1, 1, 1) } }, vertexShader: RING_VS, fragmentShader: RING_FS, side: THREE.DoubleSide }); if (style) additive(m); return m; };
  const foamRings = pool(6, () => new THREE.Mesh(planeGeo, ringMat(0)));
  const glowRings = pool(6, () => { const m = new THREE.Mesh(planeGeo, ringMat(1)); m.renderOrder = 21; return m; });

  /* light dome */
  const domeGeo = new THREE.SphereGeometry(1, 48, 24);
  const domes = pool(4, () => { const m = new THREE.Mesh(domeGeo, additive(new THREE.ShaderMaterial({
    uniforms: { ...shared, uA: { value: 1 }, uCol: { value: V(1, 1, 1) }, uCore: { value: 0 }, uSeed: { value: 0 } },
    vertexShader: `varying vec3 vN; varying vec3 vWp; varying vec3 vO; void main(){ vO = position; vec4 w = modelMatrix*vec4(position,1.0); vWp = w.xyz; vN = normalize(mat3(modelMatrix)*normal); gl_Position = projectionMatrix*viewMatrix*w; }`,
    fragmentShader: COMMON + /* glsl */`
uniform float uA, uCore, uSeed; uniform vec3 uCol; varying vec3 vN; varying vec3 vWp; varying vec3 vO;
void main(){
  if (vWp.y < -0.05) discard;
  vec3 v = normalize(cameraPosition - vWp); float f = 1.0 - abs(dot(normalize(vN), v));
  float n = fbm(vec2(atan(vO.z, vO.x)*3.0 + uSeed*10.0, vO.y*4.0 - uFxT*2.0));
  float rim = pow(f, 3.0)*(0.7 + 0.8*n) + uCore*pow(1.0 - f, 2.0);
  float bands = smoothstep(0.62, 0.66, n)*f*0.6;
  gl_FragColor = vec4(uCol*(rim + bands)*uA, 0.0);
}`, side: THREE.DoubleSide }))); m.renderOrder = 22; return m; });

  /* water crown: a wall of water thrown up in a ring */
  const crownGeo = new THREE.CylinderGeometry(1, 1, 1, 96, 8, true).translate(0, 0.5, 0);
  const crowns = pool(3, () => new THREE.Mesh(crownGeo, new THREE.ShaderMaterial({
    uniforms: { ...shared, uR: { value: 1 }, uH: { value: 1 }, uFlare: { value: 0.3 }, uA: { value: 1 }, uSeed: { value: 0 } }, side: THREE.DoubleSide,
    vertexShader: COMMON + /* glsl */`
uniform float uR, uH, uFlare, uSeed; varying vec3 vWp; varying vec2 vUv; varying float vY;
void main(){
  vec3 p = position; float ang = atan(p.z, p.x);
  float n = vnoise(vec2(ang*7.0 + uSeed*9.0, 0.5)), spikes = vnoise(vec2(ang*23.0 + uSeed*31.0, 1.5));
  float h = uH*(0.55 + 0.6*n + 0.5*spikes*spikes);
  float r = uR*(1.0 + uFlare*p.y*p.y) + (n - 0.5)*0.3*uR*0.1;
  vec4 w = modelMatrix*vec4(p.x*r, p.y*h, p.z*r, 1.0);
  vWp = w.xyz; vUv = vec2(ang, p.y); vY = p.y;
  gl_Position = projectionMatrix*viewMatrix*w;
}`,
    fragmentShader: COMMON + /* glsl */`
uniform float uA, uSeed; varying vec3 vWp; varying vec2 vUv; varying float vY;
void main(){
  if (uClip > 0.5 && vWp.y < -0.02) discard;
  float n = vnoise(vec2(vUv.x*18.0 + uSeed*5.0, vUv.y*5.0 - uFxT*1.5)) + 0.5*vnoise(vec2(vUv.x*55.0, vUv.y*14.0));
  if (n < (1.0 - uA)*1.4 + vY*vY*0.55) discard;
  vec3 v = normalize(cameraPosition - vWp);
  float lit = step(0.0, dot(normalize(vec3(vWp.x, 0.0, vWp.z) - vec3(cameraPosition.x, 0.0, cameraPosition.z)), -uSunDir) + (n - 0.8)*0.6);
  vec3 col = mix(vec3(0.55, 0.78, 0.92), vec3(1.0), smoothstep(0.15, 0.6, vY + (n - 0.75)*0.4));
  col *= mix(uShCol*1.35 + 0.05, uSunCol, 0.55 + 0.45*lit);
  gl_FragColor = vec4(applyFog(col, vWp), 0.0);
}`,
  })));

  /* energy orb: a swirling wind sphere or a crackling lightning core */
  const orbGeo = new THREE.SphereGeometry(1, 40, 24);
  const ORB_FS = COMMON + /* glsl */`
uniform float uA, uStyle, uSeed; uniform vec3 uCol; varying vec3 vN; varying vec3 vWp; varying vec3 vO;
void main(){
  vec3 v = normalize(cameraPosition - vWp); float f = abs(dot(normalize(vN), v));
  vec3 o = normalize(vO); float lat = asin(clamp(o.y, -1.0, 1.0)), lon = atan(o.z, o.x);
  vec3 col;
  if (uStyle < 0.5) {
    float sw = sin(lon*3.0 + lat*6.0 - uFxT*38.0) + 0.6*sin(lon*5.0 - lat*9.0 + uFxT*27.0);
    float streak = smoothstep(0.85, 1.35, sw + vnoise(vec2(lon*4.0, lat*6.0 + uFxT*20.0)));
    float core = pow(f, 2.5);
    col = uCol*(0.35 + 1.2*streak*(1.0 - f*0.5)) + mix(uCol, vec3(1.0), 0.55)*core*1.1 + uCol*pow(1.0 - f, 2.0)*1.4;
  } else {
    float fl = 0.75 + 0.25*sin(uFxT*80.0 + uSeed) + 0.2*vnoise(vec2(uFxT*30.0, 1.0));
    float n = fbm(vec2(lon*3.0, lat*4.0) + uFxT*vec2(9.0, -7.0));
    col = (uCol*(0.5 + 1.4*smoothstep(0.5, 0.8, n)) + mix(uCol, vec3(1.0), 0.5)*pow(f, 3.0)*1.2)*fl + uCol*pow(1.0 - f, 2.0)*1.6;
  }
  gl_FragColor = vec4(col*uA, 0.0);
}`;
  const orbs = pool(4, () => { const m = new THREE.Mesh(orbGeo, additive(new THREE.ShaderMaterial({ uniforms: { ...shared, uA: { value: 1 }, uStyle: { value: 0 }, uSeed: { value: 0 }, uCol: { value: V(1, 1, 1) } }, vertexShader: `varying vec3 vN; varying vec3 vWp; varying vec3 vO; void main(){ vO = position; vec4 w = modelMatrix*vec4(position,1.0); vWp = w.xyz; vN = normalize(mat3(modelMatrix)*normal); gl_Position = projectionMatrix*viewMatrix*w; }`, fragmentShader: ORB_FS }))); m.renderOrder = 23; return m; });
  const torusGeo = new THREE.TorusGeometry(1, 0.035, 6, 64);
  const orbRings = pool(12, () => { const m = new THREE.Mesh(torusGeo, additive(new THREE.ShaderMaterial({ uniforms: { ...shared, uA: { value: 1 }, uCol: { value: V(1, 1, 1) }, uPh: { value: 0 } }, vertexShader: `varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.0); }`, fragmentShader: `uniform float uA, uPh; uniform vec3 uCol; varying vec2 vUv; void main(){ float s = fract(vUv.x*2.0 - uPh); float a = smoothstep(0.0, 0.6, s)*(1.0 - smoothstep(0.6, 1.0, s)); gl_FragColor = vec4(mix(uCol, vec3(1.0), a*0.6)*a*uA*1.6, 0.0); }` }))); m.renderOrder = 23; return m; });

  /* wind vortex column */
  const vortexGeo = new THREE.CylinderGeometry(1.6, 0.9, 3.6, 64, 12, true).translate(0, 1.8, 0);
  const vortices = pool(2, () => { const m = new THREE.Mesh(vortexGeo, additive(new THREE.ShaderMaterial({
    uniforms: { ...shared, uA: { value: 1 }, uCol: { value: V(0.6, 0.95, 1.0) } }, side: THREE.DoubleSide,
    vertexShader: `varying vec2 vUv; varying vec3 vWp; void main(){ vUv = uv; vec4 w = modelMatrix*vec4(position,1.0); vWp = w.xyz; gl_Position = projectionMatrix*viewMatrix*w; }`,
    fragmentShader: COMMON + /* glsl */`
uniform float uA; uniform vec3 uCol; varying vec2 vUv; varying vec3 vWp;
void main(){
  if (uClip > 0.5 && vWp.y < -0.02) discard;
  float s = vUv.x*5.0 + vUv.y*1.6 - uFxT*3.2;
  float n = vnoise(vec2(s*2.0, vUv.y*3.0));
  float streak = smoothstep(0.82, 0.97, sin(s*6.283)*0.5 + 0.5)*smoothstep(0.35, 0.6, n);
  float fade = smoothstep(0.0, 0.15, vUv.y)*(1.0 - smoothstep(0.7, 1.0, vUv.y));
  gl_FragColor = vec4(mix(uCol, vec3(1.0), 0.5)*streak*fade*uA*1.3, 0.0);
}` }))); m.renderOrder = 21; return m; });

  /* slash arc: a crescent swept around an axis */
  const slashGeo = new THREE.RingGeometry(0.75, 1.0, 64, 1, 0, Math.PI * 1.25);
  const slashes = pool(4, () => { const m = new THREE.Mesh(slashGeo, additive(new THREE.ShaderMaterial({
    uniforms: { ...shared, uP: { value: 0 }, uA: { value: 1 }, uCol: { value: V(1, 1, 1) } }, side: THREE.DoubleSide,
    vertexShader: `varying vec2 vUv; varying vec3 vPos; void main(){ vPos = position; vUv = uv; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.0); }`,
    fragmentShader: /* glsl */`
uniform float uP, uA; uniform vec3 uCol; varying vec3 vPos;
void main(){
  float ang = atan(vPos.y, vPos.x); if (ang < 0.0) ang += 6.283;
  float a = ang/(3.14159*1.25), r = length(vPos.xy);
  float head = uP*1.3, tail = head - 0.75;
  float along = smoothstep(tail, head - 0.05, a)*(1.0 - smoothstep(head - 0.05, head, a));
  float thick = mix(0.25, 1.0, along);
  float across = 1.0 - smoothstep(0.0, 1.0, abs(r - 0.88)/(0.125*thick));
  float core = smoothstep(0.55, 0.9, across*along);
  gl_FragColor = vec4(mix(uCol, vec3(1.0), core)*across*along*uA*2.2, 0.0);
}` }))); m.renderOrder = 24; return m; });

  /* lightning: camera-facing ribbons rebuilt at 24 fps from a seeded midpoint displacement */
  const BOLTS = 48, BSEG = 18;
  const boltGeo = new THREE.BufferGeometry();
  const bPos = new Float32Array(BOLTS * BSEG * 2 * 3), bUv = new Float32Array(BOLTS * BSEG * 2 * 2), bCol = new Float32Array(BOLTS * BSEG * 2 * 4), bIdx = [];
  for (let b = 0; b < BOLTS; b++) for (let i = 0; i < BSEG - 1; i++) { const o = (b * BSEG + i) * 2; bIdx.push(o, o + 1, o + 2, o + 1, o + 3, o + 2); }
  boltGeo.setAttribute('position', new THREE.BufferAttribute(bPos, 3));
  boltGeo.setAttribute('uv', new THREE.BufferAttribute(bUv, 2));
  boltGeo.setAttribute('aCol', new THREE.BufferAttribute(bCol, 4));
  boltGeo.setIndex(bIdx);
  const boltMesh = new THREE.Mesh(boltGeo, additive(new THREE.ShaderMaterial({ uniforms: { ...shared },
    vertexShader: `attribute vec4 aCol; varying vec2 vUv; varying vec4 vCol; varying vec3 vWp; void main(){ vUv = uv; vCol = aCol; vWp = position; gl_Position = projectionMatrix*viewMatrix*vec4(position,1.0); }`,
    fragmentShader: `uniform float uClip; varying vec2 vUv; varying vec4 vCol; varying vec3 vWp; void main(){ if (uClip > 0.5 && vWp.y < -0.02) discard; float x = abs(vUv.y*2.0 - 1.0); float core = 1.0 - smoothstep(0.08, 0.22, x); float halo = exp(-x*x*5.0); gl_FragColor = vec4((vCol.rgb*halo*0.9 + vec3(1.0)*core*1.6)*vCol.a, 0.0); }`,
    side: THREE.DoubleSide })));
  boltMesh.frustumCulled = false; boltMesh.renderOrder = 25; scene.add(boltMesh);
  const pts = Array.from({ length: BSEG }, () => V());
  function boltPath(a, b, R, rough) {
    pts[0].copy(a); pts[BSEG - 1].copy(b);
    const L = a.distanceTo(b);
    (function sub(i0, i1, amp) {
      if (i1 - i0 < 2) return; const m = (i0 + i1) >> 1;
      pts[m].lerpVectors(pts[i0], pts[i1], 0.5).add(V((R() - 0.5) * amp, (R() - 0.5) * amp, (R() - 0.5) * amp));
      sub(i0, m, amp * 0.55); sub(m, i1, amp * 0.55);
    })(0, BSEG - 1, L * rough);
  }
  let boltN = 0; const camPos = V(), side = V(), tng = V();
  function writeBolt(width, col, alpha) {
    if (boltN >= BOLTS) return;
    const base = boltN * BSEG * 2;
    for (let i = 0; i < BSEG; i++) {
      tng.subVectors(pts[Math.min(i + 1, BSEG - 1)], pts[Math.max(i - 1, 0)]).normalize();
      side.subVectors(camPos, pts[i]).cross(tng).normalize();
      const w = width * (1 - 0.6 * i / BSEG), o = base + i * 2;
      bPos.set([pts[i].x - side.x * w, pts[i].y - side.y * w, pts[i].z - side.z * w, pts[i].x + side.x * w, pts[i].y + side.y * w, pts[i].z + side.z * w], o * 3);
      bUv.set([i / (BSEG - 1), 0, i / (BSEG - 1), 1], o * 2);
      bCol.set([col[0], col[1], col[2], alpha, col[0], col[1], col[2], alpha], o * 4);
    }
    boltN++;
  }

  /* speed trail: a ribbon along a moving point's recent path */
  const TSEG = 28;
  const trails = pool(4, () => {
    const g = new THREE.BufferGeometry(); const idx = [];
    g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(TSEG * 2 * 3), 3));
    g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(TSEG * 2 * 2), 2));
    for (let i = 0; i < TSEG - 1; i++) idx.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2);
    g.setIndex(idx);
    const m = new THREE.Mesh(g, additive(new THREE.ShaderMaterial({ uniforms: { ...shared, uA: { value: 1 }, uCol: { value: V(1, 1, 1) } }, side: THREE.DoubleSide,
      vertexShader: `varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix*viewMatrix*vec4(position,1.0); }`,
      fragmentShader: `uniform float uA; uniform vec3 uCol; varying vec2 vUv; void main(){ float x = abs(vUv.y*2.0 - 1.0); float a = (1.0 - vUv.x)*(1.0 - vUv.x)*(1.0 - smoothstep(0.2, 1.0, x)); gl_FragColor = vec4(mix(uCol, vec3(1.0), smoothstep(0.5, 1.0, a))*a*uA*1.5, 0.0); }` })));
    m.renderOrder = 19; return m;
  });

  /* ================================================================ lights + ripples (uniforms read by the world shaders) */
  const lights = [], ripples = [];
  const light = (t0, dur, p) => { const r = { t0, dur, ...p }; lights.push(r); return r; };
  const ripple = (t, x, z, amp = 1) => { ripples.push({ t, x, z, amp }); if (ripples.length > 4000) ripples.splice(0, 2000); };
  const prune = (t) => { for (let i = ripples.length - 1; i >= 0; i--) if (t - ripples[i].t > 4 || ripples[i].t > t + 60) ripples.splice(i, 1); };

  /* ================================================================ per-frame update */
  const sorted = (list) => list.slice().sort((a, b) => a.t0 - b.t0);
  const q = new THREE.Quaternion(), e = new THREE.Euler();
  function update(t, camera) {
    FX_T.value = t;
    flush();
    camPos.copy(camera.position);
    const sunScr = V().copy(U.uSunDir.value).transformDirection(camera.matrixWorldInverse);
    cel.mesh.material.uniforms.uSunScr.value.set(sunScr.x, sunScr.y);
    const act = records.filter(live(t));
    const assign = (type, items, fn) => {
      const list = act.filter((r) => r.type === type); let i = 0;
      for (const r of list) { if (i >= items.length) break; const m = items[i++]; m.visible = true; fn(m, r, clamp((t - r.t0) / r.dur, 0, 1)); }
      for (; i < items.length; i++) items[i].visible = false;
    };
    const posOf = (r, at = t) => (typeof r.pos === 'function' ? r.pos(at) : r.pos);
    assign('foamRing', foamRings, (m, r, u) => {
      const ease = 1 - Math.pow(1 - u, 2.4), R = Math.max(0.05, r.radius * ease), p = posOf(r);
      m.position.set(p.x, 0.035, p.z); m.scale.setScalar(R * 1.25);
      const un = m.material.uniforms; un.uR.value = R; un.uW.value = r.width * (1 + u); un.uA.value = 1 - sstep(0.5, 1, u); un.uSeed.value = r.seed || 0;
    });
    assign('glowRing', glowRings, (m, r, u) => {
      const ease = 1 - Math.pow(1 - u, 3), R = Math.max(0.05, r.radius * ease), p = posOf(r);
      m.position.set(p.x, (r.y === undefined ? 0.06 : (r.rot ? p.y : r.y)), p.z); m.scale.setScalar(R * 1.25);
      if (r.rot) m.rotation.set(r.rot[0], r.rot[1], r.rot[2], 'YXZ'); else m.rotation.set(0, 0, 0);
      const un = m.material.uniforms; un.uR.value = R; un.uW.value = r.width; un.uA.value = (1 - u) * (r.i || 2); un.uCol.value.fromArray(r.col || [1, 1, 1]); un.uSeed.value = r.seed || 0;
    });
    assign('dome', domes, (m, r, u) => {
      const ease = 1 - Math.pow(1 - u, 3), p = posOf(r);
      m.position.copy(p); m.scale.set(r.radius * ease, r.radius * ease * (r.squash || 0.8), r.radius * ease);
      const un = m.material.uniforms; un.uA.value = (1 - u) * (1 - u) * (r.i || 2); un.uCol.value.fromArray(r.col || [1, 1, 1]); un.uCore.value = r.core || 0; un.uSeed.value = r.seed || 0;
    });
    assign('crown', crowns, (m, r, u) => {
      const p = posOf(r), up = Math.sin(Math.PI * Math.min(u * 1.25, 1));
      m.position.set(p.x, -0.1, p.z); m.scale.set(1, 1, 1);
      const un = m.material.uniforms; un.uR.value = r.r0 + (r.r1 - r.r0) * (1 - Math.pow(1 - u, 2)); un.uH.value = Math.max(0.01, r.height * up); un.uFlare.value = r.flare || 0.35; un.uA.value = 1 - sstep(0.55, 1, u); un.uSeed.value = r.seed || 0;
    });
    let ri = 0;
    assign('orb', orbs, (m, r, u) => {
      const p = posOf(r), grow = sstep(0, r.growIn || 0.4, t - r.t0) * (1 - sstep(r.dur - (r.fadeOut || 0.08), r.dur, t - r.t0));
      const rad = r.radius * grow * (1 + 0.05 * Math.sin(t * 50));
      m.position.copy(p); m.scale.setScalar(Math.max(rad, 1e-3));
      const un = m.material.uniforms; un.uA.value = grow * (r.i || 1.5); un.uStyle.value = r.style === 'bolt' ? 1 : 0; un.uCol.value.fromArray(r.col); un.uSeed.value = r.seed || 0;
      if (r.style !== 'bolt') for (let k = 0; k < 3 && ri < orbRings.length; k++) {
        const ring = orbRings[ri++]; ring.visible = true; ring.position.copy(p); ring.scale.setScalar(Math.max(rad * (1.25 + 0.18 * k), 1e-3));
        e.set(t * (3 + k) + k * 1.1, t * (5 - k) + k * 2.0, k * 0.9); ring.quaternion.setFromEuler(e);
        ring.material.uniforms.uA.value = grow; ring.material.uniforms.uCol.value.fromArray(r.col); ring.material.uniforms.uPh.value = t * (4 + k);
      }
    });
    for (; ri < orbRings.length; ri++) orbRings[ri].visible = false;
    assign('vortex', vortices, (m, r, u) => {
      const p = posOf(r), grow = sstep(0, 0.5, t - r.t0) * (1 - sstep(r.dur - 0.3, r.dur, t - r.t0));
      m.position.set(p.x, 0, p.z); m.rotation.y = -t * 4; m.scale.set(r.scale * grow, r.scale * (0.6 + 0.4 * grow), r.scale * grow);
      m.material.uniforms.uA.value = grow * (r.i || 1); m.material.uniforms.uCol.value.fromArray(r.col || [0.6, 0.95, 1]);
    });
    assign('slash', slashes, (m, r, u) => {
      const p = posOf(r);
      m.position.copy(p); m.scale.setScalar(r.radius);
      e.set(r.rot[0], r.rot[1], r.rot[2], 'YXZ'); m.quaternion.setFromEuler(e);
      m.material.uniforms.uP.value = Math.min(1, u / (r.sweep || 0.35)); m.material.uniforms.uA.value = (1 - sstep(0.4, 1, u)) * (r.i || 1); m.material.uniforms.uCol.value.fromArray(r.col || [0.7, 0.95, 1]);
    });
    assign('trail', trails, (m, r, u) => {
      const pa = m.geometry.attributes.position.array, ua = m.geometry.attributes.uv.array, fade = 1 - sstep(r.dur - 0.2, r.dur, t - r.t0);
      for (let i = 0; i < TSEG; i++) {
        const tt = Math.max(r.t0, t - i * (r.len || 0.25) / TSEG), p = r.pos(tt), p2 = r.pos(Math.max(r.t0, tt - 0.01));
        tng.subVectors(p, p2); if (tng.lengthSq() < 1e-8) tng.set(1, 0, 0); tng.normalize();
        side.subVectors(camPos, p).cross(tng).normalize().multiplyScalar(r.width * (1 - i / TSEG * 0.5));
        pa.set([p.x - side.x, p.y - side.y, p.z - side.z, p.x + side.x, p.y + side.y, p.z + side.z], i * 6);
        ua.set([i / (TSEG - 1), 0, i / (TSEG - 1), 1], i * 4);
      }
      m.geometry.attributes.position.needsUpdate = true; m.geometry.attributes.uv.needsUpdate = true;
      m.material.uniforms.uA.value = fade * (r.i || 1); m.material.uniforms.uCol.value.fromArray(r.col);
    });
    // lightning
    boltN = 0;
    for (const r of act.filter((x) => x.type === 'bolts')) {
      const frame = Math.floor(t * 24), fade = sstep(0, 0.15, t - r.t0) * (1 - sstep(r.dur - 0.2, r.dur, t - r.t0));
      const c = posOf(r), R = rng((r.seed || 1) * 7919 + frame * 104729);
      const count = Math.round(r.count * (0.6 + 0.4 * R()));
      for (let k = 0; k < count; k++) {
        let a, b;
        if (r.mode === 'arc') { const ang = R() * 6.283, rr = mix(r.radius * 0.3, r.radius, Math.sqrt(R())); a = c.clone(); b = V(c.x + Math.cos(ang) * rr, 0.02, c.z + Math.sin(ang) * rr); }
        else if (r.mode === 'beam') { a = c.clone(); b = posOf({ pos: r.to }); }
        else { a = c.clone(); randDir(R, tmp); b = c.clone().addScaledVector(tmp, mix(r.radius * 0.4, r.radius, R())); }
        boltPath(a, b, R, r.rough || 0.35);
        writeBolt(r.width || 0.02, r.col, fade * (0.6 + 0.6 * R()) * (r.i || 2.5));
        if (r.branch && R() < r.branch) { const i0 = 3 + Math.floor(R() * 8); const s0 = pts[i0].clone(); randDir(R, tmp); boltPath(s0, s0.clone().addScaledVector(tmp, r.radius * 0.35), R, 0.4); writeBolt((r.width || 0.02) * 0.6, r.col, fade * (r.i || 2.5) * 0.6); }
      }
    }
    for (let k = boltN * BSEG * 2 * 4; k < bCol.length; k += 4) bCol[k + 3] = 0;
    boltGeo.setDrawRange(0, Math.max(boltN, 0) * (BSEG - 1) * 6);
    boltGeo.attributes.position.needsUpdate = boltGeo.attributes.uv.needsUpdate = boltGeo.attributes.aCol.needsUpdate = true;
    // energy lights: the two brightest active
    const lit = lights.filter(live(t)).map((r) => { const u = (t - r.t0) / r.dur; const I = r.i * (typeof r.curve === 'function' ? r.curve(t - r.t0, u) : sstep(0, 0.2, t - r.t0) * (1 - sstep(r.dur - 0.25, r.dur, t - r.t0))); return { r, I, p: posOf(r) }; })
      .filter((x) => x.I > 0.001).sort((a, b) => b.I - a.I);
    for (let k = 0; k < 2; k++) {
      const x = lit[k];
      if (x) { U.uFxL.value[k].set(x.p.x, x.p.y, x.p.z, x.I); U.uFxC.value[k].set(x.r.col[0], x.r.col[1], x.r.col[2], x.r.range || 6); }
      else U.uFxL.value[k].w = 0;
    }
    // ripples: the twelve most recent live ones
    const rip = ripples.filter((r) => t >= r.t && t - r.t < 4).sort((a, b) => b.t - a.t);
    for (let k = 0; k < 12; k++) { const r = rip[k]; if (r) U.uRip.value[k].set(r.x, r.z, r.t, r.amp); else U.uRip.value[k].w = 0; }
  }

  function clear() {
    records.length = 0; lights.length = 0; ripples.length = 0;
    for (const L of [cel, glow]) { L.head = 0; L.count = 0; L.geo.instanceCount = 0; }
  }

  return {
    ...B, add, light, ripple, prune, update, clear, emit,
    foamRing: (t, pos, o = {}) => add('foamRing', t, o.dur || 1.6, { pos, radius: o.radius || 6, width: o.width || 0.35, seed: o.seed || 0 }),
    glowRing: (t, pos, o = {}) => add('glowRing', t, o.dur || 0.6, { pos, radius: o.radius || 5, width: o.width || 0.4, col: o.col, i: o.i, y: o.y, rot: o.rot, seed: o.seed || 0 }),
    dome: (t, pos, o = {}) => add('dome', t, o.dur || 0.6, { pos, radius: o.radius || 4, col: o.col, i: o.i, core: o.core, squash: o.squash, seed: o.seed || 0 }),
    crown: (t, pos, o = {}) => add('crown', t, o.dur || 1.4, { pos, r0: o.r0 || 0.5, r1: o.r1 || 4, height: o.height || 2, flare: o.flare, seed: o.seed || 0 }),
    orb: (t, dur, pos, o = {}) => add('orb', t, dur, { pos, radius: o.radius || 0.3, col: o.col || [0.5, 0.9, 1], style: o.style || 'wind', i: o.i, growIn: o.growIn, fadeOut: o.fadeOut, seed: o.seed || 0 }),
    vortex: (t, dur, pos, o = {}) => add('vortex', t, dur, { pos, scale: o.scale || 1, col: o.col, i: o.i }),
    slash: (t, pos, o = {}) => add('slash', t, o.dur || 0.5, { pos, radius: o.radius || 1.2, rot: o.rot || [0, 0, 0], col: o.col, i: o.i, sweep: o.sweep }),
    bolts: (t, dur, pos, o = {}) => add('bolts', t, dur, { pos, mode: o.mode || 'crackle', count: o.count || 6, radius: o.radius || 0.8, col: o.col || [0.65, 0.45, 1], width: o.width, rough: o.rough, i: o.i, branch: o.branch, to: o.to, seed: o.seed || 1 }),
    trail: (t, dur, posFn, o = {}) => add('trail', t, dur, { pos: posFn, width: o.width || 0.25, col: o.col || [0.6, 0.95, 1], len: o.len, i: o.i }),
  };
};
