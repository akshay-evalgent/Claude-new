/* The shinobi: an original cel-shaded character built from primitives and animated procedurally.
   No model files: body parts are capsules, spheres and cones with an inverted-hull ink outline.
   Local space: feet at the origin, +Y up, facing +Z. */
window.buildHero = function ({ U, COMMON, scene, groundAt }) {
  const mix = (a, b, t) => a + (b - a) * t;
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
  const sstep = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };

  /* ---------------------------------------------------------------- materials */
  const TOON_VS = COMMON + /* glsl */`
varying vec3 vN; varying vec3 vWp; varying vec3 vVn; varying float vEnv;
void main(){
  vec4 wp = modelMatrix*vec4(position, 1.0); vWp = wp.xyz;
  vVn = normalize(normalMatrix*normal);
  vN = normalize((vec4(vVn, 0.0)*viewMatrix).xyz);
  vEnv = bakedShade(uChar.xy)*treeShadow(uChar.xy)*cloudShadow(uChar.xy);
  gl_Position = projectionMatrix*viewMatrix*wp;
}`;
  const TOON_FS = COMMON + /* glsl */`
uniform vec3 uCol; uniform float uAlpha;
varying vec3 vN; varying vec3 vWp; varying vec3 vVn; varying float vEnv;
void main(){
  if (uClip > 0.5 && vWp.y < -0.02) discard;
  vec3 n = normalize(vN); if (!gl_FrontFacing) n = -n;
  float ndl = dot(n, uSunDir);
  float lit = smoothstep(-0.02, 0.03, ndl + 0.14)*vEnv;
  vec3 col = mix(pow(uCol, vec3(1.6))*mix(uSunCol*0.9, uShCol*1.3, 0.5), uCol*uSunCol, lit);
  float rim = smoothstep(0.62, 0.68, 1.0 - abs(normalize(vVn).z))*smoothstep(0.0, 0.25, ndl)*vEnv;
  col += uCol*uSunCol*rim*0.22;
  col = mix(col, uCol*vec3(0.34, 0.40, 0.62), uNight*0.35);          // keep the figure readable at night
  gl_FragColor = vec4(applyFog(col, vWp), uAlpha);
}`;
  const mats = new Map();
  const toon = (c, double, alpha) => {
    const key = c.join() + (double ? 'd' : '') + (alpha ? 'a' : '');
    if (!mats.has(key)) mats.set(key, new THREE.ShaderMaterial({ uniforms: { ...U, uCol: { value: new THREE.Vector3(c[0], c[1], c[2]) }, uAlpha: { value: alpha ? 1 : 0 } }, vertexShader: TOON_VS, fragmentShader: TOON_FS, side: double ? THREE.DoubleSide : THREE.FrontSide }));
    return mats.get(key);
  };
  const inkMat = new THREE.ShaderMaterial({
    uniforms: { ...U }, side: THREE.BackSide,
    vertexShader: COMMON + /* glsl */`
varying vec3 vWp;
void main(){
  vWp = (modelMatrix*vec4(position, 1.0)).xyz;
  vec4 mv = modelViewMatrix*vec4(position, 1.0);
  mv.xyz += normalize(normalMatrix*normal)*min(0.0065 + 0.0023*(-mv.z), 0.06);
  gl_Position = projectionMatrix*mv;
}`,
    fragmentShader: COMMON + /* glsl */`
varying vec3 vWp;
void main(){ if (uClip > 0.5 && vWp.y < -0.02) discard; gl_FragColor = vec4(applyFog(vec3(0.07, 0.06, 0.15)*mix(vec3(1.0), uShCol*1.6, 0.5), vWp), 0.0); }`,
  });

  /* ---------------------------------------------------------------- parts */
  const SPH = new THREE.SphereGeometry(1, 18, 14), CYL = new THREE.CylinderGeometry(1, 1, 1, 16), CONE = new THREE.ConeGeometry(1, 1, 7), TRI = new THREE.ConeGeometry(1, 1, 3);
  const cap = (r, len) => new THREE.CapsuleGeometry(r, len, 5, 12);
  const lathe = (pts) => new THREE.LatheGeometry((pts[0][1] > pts[pts.length - 1][1] ? pts.slice().reverse() : pts).map((p) => new THREE.Vector2(p[0], p[1])), 16);   // profile runs bottom to top so faces point outward
  const C = {
    skin: [0.99, 0.80, 0.66], hair: [0.17, 0.18, 0.36], vest: [0.08, 0.47, 0.50], navy: [0.13, 0.17, 0.35], wrap: [0.95, 0.91, 0.81],
    scarf: [0.92, 0.22, 0.19], steel: [0.74, 0.80, 0.88], eye: [0.98, 0.62, 0.14], white: [1, 1, 1], dark: [0.10, 0.09, 0.17], scroll: [0.94, 0.87, 0.68], gold: [0.99, 0.78, 0.24],
  };
  const part = (parent, geo, col, x, y, z, o = {}) => {
    const m = new THREE.Mesh(geo, toon(col));
    m.position.set(x, y, z);
    if (o.s) { if (o.s.length) m.scale.set(o.s[0], o.s[1], o.s[2]); else m.scale.setScalar(o.s); }
    if (o.r) m.rotation.set(o.r[0], o.r[1], o.r[2]);
    if (o.ink !== false) m.add(new THREE.Mesh(geo, inkMat));
    parent.add(m); return m;
  };
  const joint = (parent, x, y, z) => { const g = new THREE.Group(); g.position.set(x, y, z); parent.add(g); return g; };

  const HIP = 0.835;
  const root = new THREE.Group();
  const body = joint(root, 0, HIP, 0);
  part(body, SPH, C.navy, 0, -0.01, 0, { s: [0.14, 0.11, 0.112] });
  const hem = part(body, lathe([[0.112, 0.07], [0.135, -0.02], [0.158, -0.115]]), C.vest, 0, 0, 0, { s: [1.12, 1, 0.86] });   // tunic skirt
  hem.material = toon(C.vest, true);
  part(body, cap(0.03, 0.05), C.navy, -0.165, -0.03, 0.02, { s: [1, 1, 1.5] });          // tool pouch
  const spine = joint(body, 0, 0.04, 0);
  part(spine, lathe([[0, -0.02], [0.106, 0.0], [0.108, 0.05], [0.099, 0.12], [0.116, 0.22], [0.128, 0.31], [0.118, 0.375], [0.07, 0.42], [0, 0.44]]), C.vest, 0, 0, 0, { s: [1.2, 1, 0.84] });
  part(spine, CYL, C.wrap, 0, 0.04, 0, { s: [0.133, 0.05, 0.096] });                    // sash
  part(spine, SPH, C.gold, 0.05, 0.04, 0.092, { s: 0.028 });
  part(spine, CYL, C.skin, 0, 0.45, 0, { s: [0.042, 0.07, 0.042] });                    // neck
  part(spine, new THREE.TorusGeometry(0.078, 0.04, 8, 18), C.scarf, 0, 0.435, 0.004, { r: [Math.PI / 2, 0, 0], s: [1, 1, 0.85] });
  const scrollG = joint(spine, 0, 0.17, -0.135); scrollG.rotation.z = 0.42;             // big scroll across the back
  part(scrollG, CYL, C.scroll, 0, 0, 0, { s: [0.05, 0.36, 0.05], r: [0, 0, Math.PI / 2] });
  part(scrollG, CYL, C.scarf, 0.19, 0, 0, { s: [0.058, 0.035, 0.058], r: [0, 0, Math.PI / 2] });
  part(scrollG, CYL, C.scarf, -0.19, 0, 0, { s: [0.058, 0.035, 0.058], r: [0, 0, Math.PI / 2] });
  part(scrollG, CYL, C.navy, 0, 0, 0, { s: [0.053, 0.05, 0.053], r: [0, 0, Math.PI / 2] });

  const head = joint(spine, 0, 0.47, 0), HY = 0.135;
  part(head, SPH, C.skin, 0, HY, 0.008, { s: [0.132, 0.14, 0.135] });
  part(head, SPH, C.hair, 0, HY + 0.03, -0.024, { s: 0.147 });
  const up = new THREE.Vector3(0, 1, 0), dir = new THREE.Vector3();
  const spike = (dx, dy, dz, len, r, ox = 0, oy = HY + 0.03, oz = -0.024, off = 0.1) => {
    dir.set(dx, dy, dz).normalize();
    const m = part(head, CONE, C.hair, ox + dir.x * (off + len * 0.5), oy + dir.y * (off + len * 0.5), oz + dir.z * (off + len * 0.5), { s: [r, len, r] });
    m.quaternion.setFromUnitVectors(up, dir);
  };
  [[0, 1, -0.15, 0.17, 0.06], [0.55, 0.85, -0.1, 0.16, 0.055], [-0.55, 0.85, -0.1, 0.16, 0.055], [0.95, 0.4, -0.2, 0.15, 0.055], [-0.95, 0.4, -0.2, 0.15, 0.055],
    [0.55, 0.5, -0.8, 0.18, 0.06], [-0.55, 0.5, -0.8, 0.18, 0.06], [0, 0.7, -0.8, 0.2, 0.065], [0, 0.1, -1, 0.2, 0.06], [0.7, -0.05, -0.75, 0.15, 0.05], [-0.7, -0.05, -0.75, 0.15, 0.05],
    [0.3, 0.95, 0.35, 0.14, 0.055], [-0.3, 0.95, 0.35, 0.14, 0.055]].forEach((s) => spike(s[0], s[1], s[2], s[3], s[4]));
  spike(0.1, -1, 0.3, 0.1, 0.034, 0.0, HY + 0.135, 0.105, 0);                            // fringe over the headband
  spike(0.45, -1, 0.2, 0.085, 0.03, 0.062, HY + 0.125, 0.092, 0);
  spike(-0.4, -1, 0.2, 0.09, 0.03, -0.06, HY + 0.125, 0.094, 0);
  part(head, CYL, C.navy, 0, HY + 0.058, 0.006, { s: [0.137, 0.042, 0.141], r: [-0.06, 0, 0] });   // headband
  part(head, new THREE.BoxGeometry(0.1, 0.036, 0.012), C.steel, 0, HY + 0.056, 0.146, { ink: false });
  part(head, TRI, C.dark, 0, HY + 0.056, 0.153, { s: [0.013, 0.018, 0.003], ink: false });           // peak emblem
  for (const sx of [1, -1]) {
    part(head, SPH, C.white, sx * 0.051, HY - 0.012, 0.116, { s: [0.034, 0.042, 0.014], r: [0, sx * 0.36, 0] });
    part(head, SPH, C.eye, sx * 0.052, HY - 0.016, 0.127, { s: [0.02, 0.03, 0.008], r: [0, sx * 0.36, 0], ink: false });
    part(head, SPH, C.dark, sx * 0.053, HY - 0.016, 0.132, { s: [0.01, 0.017, 0.005], r: [0, sx * 0.36, 0], ink: false });
    part(head, SPH, C.white, sx * 0.053 + 0.009, HY - 0.002, 0.135, { s: 0.006, ink: false });
    part(head, cap(0.006, 0.045), C.dark, sx * 0.052, HY + 0.031, 0.126, { r: [0, sx * 0.3, Math.PI / 2 + sx * 0.22], ink: false });
    part(head, SPH, C.skin, sx * 0.131, HY - 0.012, 0.0, { s: [0.018, 0.034, 0.024] });
  }
  part(head, cap(0.0035, 0.02), C.dark, 0.004, HY - 0.078, 0.127, { r: [0, 0, Math.PI / 2 + 0.12], ink: false });

  const arms = [], legs = [];
  const G = {
    sleeve: lathe([[0, 0.066], [0.05, 0.046], [0.067, -0.01], [0.064, -0.075], [0.048, -0.08]]),
    upper: lathe([[0, 0.03], [0.044, 0.0], [0.046, -0.08], [0.04, -0.2], [0.036, -0.24], [0, -0.25]]),
    fore: lathe([[0, 0.02], [0.039, 0.0], [0.045, -0.07], [0.038, -0.17], [0.034, -0.19], [0, -0.2]]),
    thigh: lathe([[0, 0.045], [0.07, 0.0], [0.08, -0.1], [0.073, -0.28], [0.062, -0.37], [0, -0.395]]),
    shin: lathe([[0, 0.035], [0.064, 0.0], [0.075, -0.08], [0.068, -0.165], [0.042, -0.2], [0, -0.2]]),
    wrap: lathe([[0, -0.15], [0.041, -0.17], [0.043, -0.2], [0.038, -0.335], [0, -0.35]]),
  };
  for (const sx of [1, -1]) {
    const sh = joint(spine, sx * 0.17, 0.375, 0);
    part(sh, G.upper, C.skin, 0, 0, 0);
    part(sh, G.sleeve, C.vest, 0, 0, 0);
    const el = joint(sh, 0, -0.235, 0);
    part(el, G.fore, C.wrap, 0, 0, 0);
    part(el, CYL, C.navy, 0, -0.168, 0, { s: [0.041, 0.04, 0.041] });
    part(el, SPH, C.skin, 0, -0.228, 0.004, { s: [0.042, 0.052, 0.046] });
    arms.push({ sh, el, sx });
    const hip = joint(body, sx * 0.076, -0.03, 0);
    part(hip, G.thigh, C.navy, 0, 0, 0);
    const kn = joint(hip, 0, -0.37, 0);
    part(kn, G.shin, C.navy, 0, 0, 0);
    part(kn, G.wrap, C.wrap, 0, 0, 0);
    const ft = joint(kn, 0, -0.36, 0);
    part(ft, cap(0.046, 0.12), C.navy, 0, -0.03, 0.045, { r: [Math.PI / 2, 0, 0], s: [1.05, 1, 0.85] });
    part(ft, SPH, C.skin, 0, -0.04, 0.135, { s: [0.038, 0.03, 0.03] });
    legs.push({ hip, kn, ft, sx });
  }
  scene.add(root);

  /* ---------------------------------------------------------------- scarf tails (a tiny rope sim, drawn as ribbons) */
  const tails = [{ n: 9, seg: 0.105, ax: 0.035, w: 0.052 }, { n: 7, seg: 0.1, ax: -0.04, w: 0.045 }].map((t) => {
    const g = new THREE.BufferGeometry(), idx = [];
    g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(t.n * 6), 3));
    g.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(t.n * 6), 3));
    for (let i = 0; i < t.n - 1; i++) idx.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2);
    g.setIndex(idx);
    const mesh = new THREE.Mesh(g, toon(C.scarf, true, true)); mesh.frustumCulled = false; scene.add(mesh);
    return { ...t, g, mesh, p: Array.from({ length: t.n }, () => new THREE.Vector3()), q: Array.from({ length: t.n }, () => new THREE.Vector3()), anchor: new THREE.Vector3(t.ax, 0.44, -0.095) };
  });
  const a = new THREE.Vector3(), d = new THREE.Vector3(), right = new THREE.Vector3(), side = new THREE.Vector3();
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
        p.y += (-7.5 + 5.0 * Math.sin(time * 7.0 + i * 1.1 + t.ax * 40) * clamp(h.speed / 6, 0.12, 1)) * dd;
      }
      for (let it = 0; it < 3; it++) for (let i = 1; i < t.n; i++) {
        const p = t.p[i]; d.copy(p).sub(t.p[i - 1]); const l = d.length() || 1e-4; p.copy(t.p[i - 1]).addScaledVector(d, t.seg / l);
        const rx = p.x - h.x, rz = p.z - h.z, rr = Math.hypot(rx, rz);                    // stay off the back
        if (rr < 0.19 && p.y < h.y + 1.3) { if (rr < 1e-3) { p.x = h.x - fx * 0.19; p.z = h.z - fz * 0.19; } else { p.x = h.x + rx / rr * 0.19; p.z = h.z + rz / rr * 0.19; } }
        const floor = Math.max(groundAt(p.x, p.z), 0) + 0.03; if (p.y < floor) p.y = floor;
      }
      const pos = t.g.attributes.position.array;
      for (let i = 0; i < t.n; i++) {
        d.copy(t.p[Math.min(i + 1, t.n - 1)]).sub(t.p[Math.max(i - 1, 0)]).normalize();
        side.copy(right).addScaledVector(d, -right.dot(d)); if (side.lengthSq() < 1e-4) side.set(0, 1, 0); side.normalize();
        const w = t.w * (1 - 0.45 * i / (t.n - 1)) * (i === t.n - 1 ? 0.35 : 1);
        pos[i * 6] = t.p[i].x - side.x * w; pos[i * 6 + 1] = t.p[i].y - side.y * w; pos[i * 6 + 2] = t.p[i].z - side.z * w;
        pos[i * 6 + 3] = t.p[i].x + side.x * w; pos[i * 6 + 4] = t.p[i].y + side.y * w; pos[i * 6 + 5] = t.p[i].z + side.z * w;
      }
      t.g.attributes.position.needsUpdate = true; t.g.computeVertexNormals();
    }
  }

  /* ---------------------------------------------------------------- procedural animation
     h: { x, y, z, facing, speed, phase, air }.  Idle breathes, a jog swings the limbs, and a sprint
     tips the body forward with both arms trailing behind. */
  function pose(h, time) {
    const w = clamp(h.speed / 3.2, 0, 1), r = sstep(4.4, 7.6, h.speed), air = h.air;
    const s = Math.sin(h.phase), c = Math.cos(h.phase), br = Math.sin(time * 1.9);
    const A = mix(0.55, 1.02, r) * w, B = mix(0.95, 1.75, r) * w;
    const lean = mix(0.05 * w, 0.58, r) - 0.12 * air;
    root.position.set(h.x, h.y, h.z); root.rotation.y = h.facing;
    body.position.y = HIP + mix(0.022, 0.05, r) * w * Math.cos(2 * h.phase) - 0.05 * r + 0.005 * br * (1 - w);
    body.rotation.set(lean, -0.12 * w * (1 - r) * s, 0.03 * w * s * r);
    spine.rotation.set(0.03 * br * (1 - w), 0.22 * w * (1 - r) * s, 0);
    head.rotation.set(-lean * 0.8 + 0.03 * (1 - w), 0.28 * Math.sin(time * 0.45) * (1 - w), 0);
    for (const L of legs) {
      const sg = L.sx, ls = sg * s, lc = sg * c;
      let th = -A * ls + 0.12 * r * w, kn = B * Math.max(0, lc) + 0.1 * w;
      th = mix(th, sg > 0 ? -1.15 : -0.3, air); kn = mix(kn, sg > 0 ? 1.8 : 1.0, air);
      L.hip.rotation.set(th - lean * 0.9, 0, sg * 0.03);
      L.kn.rotation.x = kn;
      L.ft.rotation.x = clamp(-(th + kn) * 0.55 + lean * 0.3, -0.7, 0.5) + 0.5 * air;
    }
    for (const Arm of arms) {
      const sg = Arm.sx, as = sg * s;
      let sx = mix(0.03 * br, 0.62 * as, w), el = mix(-0.12, -(0.55 + 0.35 * Math.max(0, -as)), w), sz = sg * mix(0.13, 0.1, w);
      sx = mix(sx, 1.18 + 0.07 * Math.sin(2 * h.phase + sg), r); el = mix(el, -0.1, r); sz = mix(sz, sg * 0.3, r);
      sx = mix(sx, -0.5, air); sz = mix(sz, sg * 0.95, air); el = mix(el, -0.5, air);
      Arm.sh.rotation.set(sx - lean * 0.2, 0, sz);
      Arm.el.rotation.x = el;
    }
    root.updateMatrixWorld(true);
  }

  return {
    root,
    update(h, dt, time) {
      pose(h, time);
      const n = dt > 1 / 45 ? 2 : 1;
      for (let i = 0; i < n; i++) simTails(h, Math.min(dt, 1 / 20) / n, time, false);
    },
    reset(h, time = 0) { pose(h, time); simTails(h, 1 / 60, time, true); for (let i = 0; i < 50; i++) simTails(h, 1 / 60, time + i / 60, false); },
    setVisible(v) { root.visible = v; tails.forEach((t) => { t.mesh.visible = v; }); },
  };
};
