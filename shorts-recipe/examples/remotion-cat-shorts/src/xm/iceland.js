// Iceland kit for #47 "The Yule Cat". Units: cm. North is -z, east is +x.
// - turfHouse: an Icelandic turf house (torfbær) gable: a painted plank front with a lit window and a door, and a turf body
//   behind it whose material is chosen by the surface itself (snow settles where it is flat, withered grass on the steep
//   sides, stone at the foot), sampled triplanar in world space so no UVs are needed
// - valley: rolling snow with mountains that rise with distance (fog does the rest)
// - aurora: curtains to the north; smoke from the roof vents; a light sculpture made from points on a mesh
import * as THREE from 'three';
import { V, clamp, rng, noise3 } from '../kit/kit.js';

const fbm = (x, z, o = 4) => { let a = 0, f = 1, w = 0.5; for (let i = 0; i < o; i++) { a += w * noise3(x * f, 0.37 * i, z * f); f *= 2.03; w *= 0.5; } return a; };

// ------------------------------------------------------------------ a triplanar snow / turf / stone material
export function landMat(T, { snowRep = 1 / 220, grassRep = 1 / 160, stoneRep = 1 / 110, stoneTop = 60, snowK = 0.55, rough = 0.85, tintGrass = [0.9, 0.85, 0.75], snowTint = [1, 1, 1] } = {}) {
  const m = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: rough, metalness: 0 });
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, { tSnow: { value: T.snow }, tGrass: { value: T.grass }, tStone: { value: T.stone }, uRep: { value: new THREE.Vector3(snowRep, grassRep, stoneRep) },
      uStoneTop: { value: stoneTop }, uSnowK: { value: snowK }, uTint: { value: new THREE.Vector3(...tintGrass) }, uSnowTint: { value: new THREE.Vector3(...snowTint) } });
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWP; varying vec3 vWN;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvWP = (modelMatrix * vec4(transformed, 1.0)).xyz; vWN = normalize(mat3(modelMatrix) * objectNormal);');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
      varying vec3 vWP; varying vec3 vWN; uniform sampler2D tSnow, tGrass, tStone; uniform vec3 uRep; uniform float uStoneTop, uSnowK; uniform vec3 uTint, uSnowTint;
      vec3 tri(sampler2D t, vec3 p, vec3 b) { return texture2D(t, p.zy).rgb * b.x + texture2D(t, p.xz).rgb * b.y + texture2D(t, p.xy).rgb * b.z; }
      float hsh(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
      float vn(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(hsh(i), hsh(i + vec2(1, 0)), f.x), mix(hsh(i + vec2(0, 1)), hsh(i + vec2(1, 1)), f.x), f.y); }`)
      .replace('#include <map_fragment>', `
      vec3 nW = normalize(vWN); vec3 bw = pow(abs(nW), vec3(4.0)); bw /= (bw.x + bw.y + bw.z);
      vec3 cSnow = tri(tSnow, vWP * uRep.x, bw) * uSnowTint; vec3 cGrass = tri(tGrass, vWP * uRep.y, bw) * uTint; vec3 cStone = tri(tStone, vWP * uRep.z, bw);
      float nz = vn(vWP.xz * 0.012) * 0.6 + vn(vWP.xz * 0.05) * 0.4;
      float sk = smoothstep(uSnowK - 0.12, uSnowK + 0.12, nW.y + 0.35 * (nz - 0.5));
      vec3 cTurf = mix(cGrass, cStone, 1.0 - smoothstep(uStoneTop - 20.0, uStoneTop + 10.0, vWP.y + 30.0 * (nz - 0.5)));
      diffuseColor.rgb *= mix(cTurf, cSnow, sk);`)
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor = mix(0.95, 0.7, sk);');
  };
  return m;
}

// ------------------------------------------------------------------ a turf house: front gable + turf body
// facing +z, the front's centre at the origin, ground y = 0
export function turfHouse(T, { w = 440, d = 900, wallH = 170, ridge = 400, turf = 150, paint = 0xe9e6de, door = true, win = [[0, 110, 62, 62]], seed = 1, lit = 1 } = {}) {
  const g = new THREE.Group(); const r = rng(seed);
  // the plank front with holes for windows (and the door)
  const sh = new THREE.Shape(); sh.moveTo(-w / 2, 0); sh.lineTo(w / 2, 0); sh.lineTo(w / 2, wallH); sh.lineTo(0, ridge); sh.lineTo(-w / 2, wallH); sh.closePath();
  const holes = [];
  for (const [x, y, ww, hh] of win) { const p = new THREE.Path(); p.moveTo(x - ww / 2, y - hh / 2); p.lineTo(x + ww / 2, y - hh / 2); p.lineTo(x + ww / 2, y + hh / 2); p.lineTo(x - ww / 2, y + hh / 2); p.closePath(); sh.holes.push(p); holes.push([x, y, ww, hh, 'win']); }
  if (door) { const dx = win.length && Math.abs(win[0][0]) < 40 ? -w * 0.22 : 0; const p = new THREE.Path(); p.moveTo(dx - 42, 0.1); p.lineTo(dx + 42, 0.1); p.lineTo(dx + 42, 178); p.lineTo(dx - 42, 178); p.closePath(); sh.holes.push(p); holes.push([dx, 89, 84, 178, 'door']); }
  const fg = new THREE.ExtrudeGeometry(sh, { depth: 8, bevelEnabled: false });
  // planks run up the gable: uv from world x / y
  { const P = fg.attributes.position, UV = fg.attributes.uv; for (let i = 0; i < P.count; i++) UV.setXY(i, P.getY(i) / 240, P.getX(i) / 240 + 0.37 * seed); }
  const plank = T.plank.clone(); plank.color = new THREE.Color(paint);
  const front = new THREE.Mesh(fg, plank); front.castShadow = front.receiveShadow = true; g.add(front);
  const trim = new THREE.MeshStandardMaterial({ color: 0xf4f2ec, roughness: 0.55 });
  const bar = (ww, hh, x, y, z, dd = 6) => { const m = new THREE.Mesh(new THREE.BoxGeometry(ww, hh, dd), trim); m.position.set(x, y, z); m.castShadow = true; g.add(m); };
  // bargeboards along the roof line
  const ang = Math.atan2(ridge - wallH, w / 2), len = Math.hypot(w / 2, ridge - wallH);
  for (const s of [-1, 1]) { const m = new THREE.Mesh(new THREE.BoxGeometry(len + 30, 16, 10), trim); m.position.set(s * w / 4, (wallH + ridge) / 2 + 6, 10); m.rotation.z = -s * ang; m.castShadow = true; g.add(m); }
  const glassM = new THREE.MeshStandardMaterial({ color: 0x000000, emissive: new THREE.Color(1.0, 0.62, 0.3), emissiveIntensity: 1.6 * lit, roughness: 0.2 });
  const lights = [];
  for (const [x, y, ww, hh, kind] of holes) {
    if (kind === 'win') {
      bar(ww + 14, 7, x, y + hh / 2 + 3, 10); bar(ww + 14, 9, x, y - hh / 2 - 4, 12, 12); bar(7, hh, x - ww / 2 - 3, y, 10); bar(7, hh, x + ww / 2 + 3, y, 10);
      bar(4, hh, x, y, 6, 4); bar(ww, 4, x, y, 6, 4);
      const gl = new THREE.Mesh(new THREE.PlaneGeometry(ww, hh), glassM); gl.position.set(x, y, 2); g.add(gl); lights.push(V(x, y, 60));
    } else {
      const dm = new THREE.Mesh(new THREE.BoxGeometry(ww - 4, hh - 2, 5), new THREE.MeshStandardMaterial({ color: 0x5a1f1c, roughness: 0.6 })); dm.position.set(x, hh / 2, 2); dm.castShadow = true; g.add(dm);
      bar(ww + 12, 8, x, hh + 4, 10); bar(8, hh, x - ww / 2 - 4, hh / 2, 10); bar(8, hh, x + ww / 2 + 4, hh / 2, 10);
    }
  }
  // the turf body: a thick wall-and-roof profile pushed back, lumpy
  const W2 = w / 2 + turf;
  const prof = new THREE.Shape(); prof.moveTo(-W2, 0); prof.lineTo(-w / 2 - turf * 0.25, wallH + 18); prof.lineTo(0, ridge + 24); prof.lineTo(w / 2 + turf * 0.25, wallH + 18); prof.lineTo(W2, 0); prof.closePath();
  // no bevel (it would grow forward over the gable); the back is rounded off by tapering instead
  const bg = new THREE.ExtrudeGeometry(prof, { depth: d, steps: 30, bevelEnabled: false, curveSegments: 6 });
  bg.translate(0, 0, -d - 2);
  { const P = bg.attributes.position; for (let i = 0; i < P.count; i++) { let x = P.getX(i), y = P.getY(i); const z = P.getZ(i); const k = clamp(y / 40) * clamp((-z - 2) / 60);
      const kb = clamp((-z - 0.72 * d) / (0.28 * d)); x *= 1 - 0.3 * kb * kb; y *= 1 - 0.75 * kb * kb;
      P.setXYZ(i, x + 18 * k * (fbm(x * 0.004 + seed, z * 0.004) - 0.5), Math.max(0, y + 26 * k * (fbm(z * 0.005, x * 0.005 + seed) - 0.4)), z); } }
  bg.computeVertexNormals();
  const body = new THREE.Mesh(bg, T.land); body.castShadow = body.receiveShadow = true; g.add(body);
  g.userData = { lights, w, d, ridge, glassM, vent: V(0, ridge + 20, -d * 0.45) };
  return g;
}

// ------------------------------------------------------------------ the valley: rolling snow, mountains with distance
export function makeValley(mat, { size = 1.2e6, seg = 220, flat = 9000, height = 90000, seed = 2 } = {}) {
  const geo = new THREE.PlaneGeometry(size, size, seg, seg); geo.rotateX(-Math.PI / 2);
  const P = geo.attributes.position;
  for (let i = 0; i < P.count; i++) { const x = P.getX(i), z = P.getZ(i); const rr = Math.hypot(x, z * 1.2);
    const near = 60 * (fbm(x * 0.0004, z * 0.0004 + seed) - 0.5);
    const far = Math.pow(clamp((rr - flat) / 160000), 1.3) * height * (0.35 + 1.1 * fbm(x * 0.000012 + seed, z * 0.000012, 5));
    P.setY(i, near + far); }
  geo.computeVertexNormals();
  const m = new THREE.Mesh(geo, mat); m.receiveShadow = true; return m;
}
export const groundY = (x, z, seed = 2) => 60 * (fbm(x * 0.0004, z * 0.0004 + seed) - 0.5);

// ------------------------------------------------------------------ aurora: glowing curtains
export function makeAurora({ R = 520000, arc = 1.6, yaw = 0, y0 = 60000, h = 170000, k = 1 } = {}) {
  const n = 160; const geo = new THREE.PlaneGeometry(1, 1, n, 1); const P = geo.attributes.position; const UV = geo.attributes.uv;
  for (let i = 0; i < P.count; i++) { const u = UV.getX(i), v = UV.getY(i); const a = yaw - arc / 2 + arc * u; const wob = 1 + 0.06 * Math.sin(u * 17) + 0.04 * Math.sin(u * 41);
    P.setXYZ(i, Math.sin(a) * R * wob, y0 + v * h, -Math.cos(a) * R * wob); }
  const mat = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, fog: false,
    uniforms: { t: { value: 0 }, k: { value: k } },
    vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: `varying vec2 vUv; uniform float t, k;
      float h(float x){ return fract(sin(x * 91.7) * 43758.5); }
      float n1(float x){ float i = floor(x), f = fract(x); f = f * f * (3.0 - 2.0 * f); return mix(h(i), h(i + 1.0), f); }
      void main(){ float x = vUv.x, y = vUv.y;
        float fold = 0.5 + 0.5 * sin(x * 38.0 + 2.0 * sin(x * 9.0 + t * 0.25) + t * 0.15);
        float rays = n1(x * 420.0 + t * 1.5) * 0.6 + n1(x * 90.0 - t * 0.7) * 0.4;
        float base = smoothstep(0.0, 0.08, y - 0.05 * sin(x * 11.0 + t * 0.2)) * (1.0 - smoothstep(0.25, 1.0, y));
        float a = base * (0.35 + 0.65 * fold) * (0.45 + 0.55 * rays) * smoothstep(0.0, 0.12, x) * (1.0 - smoothstep(0.88, 1.0, x));
        vec3 c = mix(vec3(0.18, 1.0, 0.45), vec3(0.55, 0.25, 0.85), smoothstep(0.35, 0.95, y));
        gl_FragColor = vec4(c * a * k, 1.0); }` });
  const m = new THREE.Mesh(geo, mat); m.frustumCulled = false; m.renderOrder = -1; m.userData.set = (tt) => { mat.uniforms.t.value = tt; }; return m;
}

// ------------------------------------------------------------------ smoke from a vent: soft sprites that rise, spread and fade
export function makeSmoke(at, { n = 40, rise = 70, spread = 60, size = 260, seed = 4, col = 0x9aa3b4 } = {}) {
  const r = rng(seed); const geo = new THREE.BufferGeometry(); const pos = new Float32Array(n * 3); geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  const al = new Float32Array(n); geo.setAttribute('alpha', new THREE.BufferAttribute(al, 1)); const E = Array.from({ length: n }, () => [r() * 8, r() * 6.28, 0.6 + r() * 0.8]);
  const c = document.createElement('canvas'); c.width = c.height = 64; const g = c.getContext('2d'); const gr = g.createRadialGradient(32, 32, 0, 32, 32, 32); gr.addColorStop(0, 'rgba(255,255,255,0.8)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = gr; g.fillRect(0, 0, 64, 64);
  const mat = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { map: { value: new THREE.CanvasTexture(c) }, col: { value: new THREE.Color(col) }, size: { value: size } },
    vertexShader: 'attribute float alpha; varying float vA; uniform float size; void main(){ vA = alpha; vec4 mv = modelViewMatrix * vec4(position, 1.0); gl_Position = projectionMatrix * mv; gl_PointSize = size * (0.6 + 1.4 * (1.0 - alpha)) * 900.0 / -mv.z; }',
    fragmentShader: 'uniform sampler2D map; uniform vec3 col; varying float vA; void main(){ vec4 t = texture2D(map, gl_PointCoord); gl_FragColor = vec4(col, t.a * vA * 0.35); }' });
  const pts = new THREE.Points(geo, mat); pts.frustumCulled = false;
  pts.userData.set = (t) => { E.forEach(([t0, ph, sp], i) => { const a = ((t * sp + t0) % 8) / 8; pos[3 * i] = at.x + spread * a * Math.sin(ph) + 120 * a * a; pos[3 * i + 1] = at.y + rise * 8 * a; pos[3 * i + 2] = at.z + spread * a * Math.cos(ph); al[i] = Math.sin(Math.PI * a); });
    geo.attributes.position.needsUpdate = true; geo.attributes.alpha.needsUpdate = true; };
  pts.userData.set(0); return pts;
}

// ------------------------------------------------------------------ a light sculpture: n bulbs on the surface of a (skinned) mesh
export function bulbsOn(meshes, n, { seed = 7, r = 2.6, col = [1.0, 0.86, 0.62], gain = 5 } = {}) {
  const rnd = rng(seed); const pts = []; const v = new THREE.Vector3();
  const all = meshes.map((m) => ({ m, c: m.geometry.attributes.position.count })); const tot = all.reduce((a, b) => a + b.c, 0);
  while (pts.length < n) { let k = Math.floor(rnd() * tot); let e = all[0]; for (const x of all) { if (k < x.c) { e = x; break; } k -= x.c; }
    v.fromBufferAttribute(e.m.geometry.attributes.position, k); if (e.m.isSkinnedMesh) e.m.applyBoneTransform(k, v); v.applyMatrix4(e.m.matrixWorld); pts.push(v.clone()); }
  const mesh = new THREE.InstancedMesh(new THREE.SphereGeometry(r, 8, 6), new THREE.MeshBasicMaterial({ color: new THREE.Color(...col).multiplyScalar(gain), toneMapped: false }), n);
  const m4 = new THREE.Matrix4(); pts.forEach((p, i) => { m4.makeTranslation(p.x, p.y, p.z); mesh.setMatrixAt(i, m4); }); mesh.frustumCulled = false; mesh.userData.points = pts;
  return mesh;
}
