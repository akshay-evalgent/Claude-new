// #43 "Why ice is slippery" — the textbook answers (pressure melting: you'd have to weigh thousands of kilograms;
// friction heating: ice is slippery before you move) fall short. A 2025 computer simulation (Atila, Sukhomlinov & Müser,
// Physical Review Letters 135, 066204) found that the molecular dipoles of the sole tug on the dipoles of the ice's top
// layers and scramble the crystal into an amorphous, liquid-like film, even at 10 K (−263 °C). Still debated.
// A real boot scan (CC BY) and a hockey skate (CC BY) on a frozen lake (Poly Haven HDRI, ambientCG ice/snow/denim);
// the molecules are built in code (hexagonal ice Ih). Units: cm on the lake, ångström in the molecule scenes.
import { useMemo } from 'react';
import { MeshReflectorMaterial } from '@react-three/drei';
import * as THREE from 'three';
import { makeShort, useTick } from '../engine/Stage.jsx';
import { keys, whip } from '../engine/cam.js';
import { Tag, Label, Pin, Flash } from '../engine/ui.jsx';
import { V, E, clamp, lerp, seg, loadHDR, loadACG, pbrMat, noise3, h3 } from '../kit/kit.js';
import { Env, Sun, loadModel, makeBurst, DOT } from '../n3/common.jsx';

async function load() {
  const [lake, studio] = await Promise.all(['frozen_lake_4k.hdr', 'studio_small_08_2k.hdr'].map(loadHDR));
  const [ice, snow, denim] = await Promise.all(['Ice003', 'Snow006', 'Fabric069'].map(loadACG));
  const boot = await loadModel('n3/boot_columbia.glb', { len: 30, cut: 0.62, cutAny: true, flat: 1.0, keepLargest: true });
  const skate = await loadModel('n3/skate.glb', { len: 50 });
  console.log('INFO boot', JSON.stringify(boot.userData.size.toArray().map((x) => +x.toFixed(1))), 'skate', JSON.stringify(skate.userData.size.toArray().map((x) => +x.toFixed(1))));
  return { lake, studio, ice, snow, denim, boot, skate, lattice: makeLattice(), mol: makeWater(2.2), mol2: makeWater(2.2), sole: makeSole() };
}

// ------------------------------------------------------------------ the boot + a jeans leg, slipping
// s: slip time. s<0: the step down (end of the video); s=0 is the first frame; s>0 the slide and fall.
function slip(s) {
  const z = s < -1 ? -10 * E.io(clamp((-1 - s) / 0.93)) : s < 1 ? 3 * (s + 1) ** 2 : 12 + 12 * (s - 1) + 30 * (s - 1) ** 2;
  const y = s < -1 ? 14 * E.in(clamp((-1 - s) / 0.93)) : 0;
  const pitch = s < -1 ? THREE.MathUtils.degToRad(10) * clamp((-1 - s) / 0.93) : THREE.MathUtils.degToRad(34) * E.io(clamp((s - 0.4) / 2.6));
  const roll = s > 1.2 ? THREE.MathUtils.degToRad(10) * E.io(clamp((s - 1.2) / 2)) : 0;
  const hipDrop = 58 * E.in(clamp((s - 1.0) / 3.0));
  return { z, y, pitch, roll, hip: V(-2, 88 - hipDrop, Math.max(-6, z - 60) - 10 * clamp(s - 1)) };
}
function Leg({ A, s }) {
  const g = useMemo(() => {
    const grp = new THREE.Group(); const pivot = new THREE.Group(); grp.add(pivot);
    const b = A.boot; const L = b.userData.size.z; b.position.set(0, 0, L / 2); pivot.add(b);
    const den = denimMat(A);
    const shin = new THREE.Mesh(jeansGeo(9.0, 7.6, 1), den); const thigh = new THREE.Mesh(jeansGeo(7.8, 9.6, 0.35, 5), den);
    for (const m of [shin, thigh]) { m.castShadow = true; grp.add(m); }
    const knee = new THREE.Mesh(new THREE.SphereGeometry(8.0, 32, 16), den); knee.castShadow = true; grp.add(knee);
    const blob = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ map: SHADOW, transparent: true, depthWrite: false, color: 0x000000, opacity: 0.6 }));
    blob.rotation.x = -Math.PI / 2; blob.scale.set(b.userData.size.x * 1.5, b.userData.size.z * 1.35, 1); blob.renderOrder = 2; grp.add(blob);
    grp.userData = { pivot, shin, thigh, knee, blob, L, H: b.userData.size.y };
    return grp;
  }, []);
  useTick((t) => setLeg(g, slip(s(t))));
  return <primitive object={g} />;
}
const _up = V(0, 1, 0);
// soft dark ellipse for contact shadows
const SHADOW = (() => { const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d'); const gr = g.createRadialGradient(64, 64, 8, 64, 64, 64);
  gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.55, 'rgba(255,255,255,0.55)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = gr; g.fillRect(0, 0, 128, 128); return new THREE.CanvasTexture(c); })();
// a trouser leg: an open tube (unit height, scaled to length later) with soft folds that bunch up near the bottom hem
function jeansGeo(rb, rt, folds = 1, seed = 1) {
  const g = new THREE.CylinderGeometry(1, 1, 1, 72, 48, true); g.rotateY(-0.75 * Math.PI); const P = g.attributes.position;
  for (let i = 0; i < P.count; i++) {
    const x = P.getX(i), y = P.getY(i), z = P.getZ(i); const v = y + 0.5; const a = Math.atan2(z, x); const ca = Math.cos(a), sa = Math.sin(a);
    const bunch = Math.max(0, 1 - v / 0.5) ** 1.5;
    const ridge = Math.abs(Math.sin(v * 34 + 2.4 * noise3(ca * 0.9 + seed, sa * 0.9, v * 1.5)));
    const n = 0.035 * noise3(ca * 1.2 + seed, sa * 1.2, v * 2.5) + folds * bunch * (0.075 * ridge - 0.03) + 0.012 * noise3(ca * 4, sa * 4 + seed, v * 9);
    const r = lerp(rb, rt, v) * (1 + n); P.setXYZ(i, ca * r, y, sa * r);
  }
  g.computeVertexNormals(); return g;
}
// no normal map on the denim: its derivative-based tangent frame gave the odd NaN pixel on the stretched tubes
const denimMat = (A, color = 0x8d929e) => { const m = pbrMat(A.denim, { rep: [6, 8], color, rough: 0.97 }); m.normalMap = null; return m; };
function cyl(m, a, b) { const d = b.clone().sub(a); const len = d.length(); m.position.copy(a).addScaledVector(d, 0.5); m.quaternion.setFromUnitVectors(_up, d.normalize()); m.scale.set(1, len, 1); }
function setLeg(g, st) {
  const { pivot, shin, thigh, knee, blob, L, H } = g.userData;
  pivot.position.set(0, st.y, st.z - L / 2); pivot.rotation.set(-st.pitch, 0, st.roll); pivot.updateMatrixWorld(true);
  blob.position.set(0, 0.06, st.z - L / 2 + L * 0.5 * Math.cos(st.pitch)); blob.material.opacity = 0.6 * clamp(1 - (st.y + L * Math.sin(st.pitch) * 0.5) / 14);
  const ankle = pivot.localToWorld(V(0, H * 0.9, L * 0.36));
  let hip = st.hip.clone(); const Ls = 47, Lt = 45; let d = hip.distanceTo(ankle);
  if (d > Ls + Lt - 1) { hip = ankle.clone().add(hip.clone().sub(ankle).setLength(Ls + Lt - 1)); d = Ls + Lt - 1; }
  const dir = hip.clone().sub(ankle).normalize(); const a = (Ls * Ls - Lt * Lt + d * d) / (2 * d), h = Math.sqrt(Math.max(0, Ls * Ls - a * a));
  const fwd = V(0, 0, 1); const perp = fwd.sub(dir.clone().multiplyScalar(fwd.dot(dir))).normalize();
  const kn = ankle.clone().addScaledVector(dir, a).addScaledVector(perp, h);
  cyl(shin, ankle.clone().addScaledVector(dir, -2), kn); cyl(thigh, kn, hip); knee.position.copy(kn);
}

// ------------------------------------------------------------------ the frozen lake
// lake ice that really reflects what stands on it (a mirror pass, blurred more the further the reflected thing is from the ice)
function IceFloor({ A, r = 40000, tile = 90, color = '#a3b2ba', mix = 2.6 }) {
  const t = useMemo(() => { const c = (x) => { const k = x.clone(); k.wrapS = k.wrapT = THREE.RepeatWrapping; k.repeat.set((2 * r) / tile, (2 * r) / tile); k.anisotropy = 8; k.needsUpdate = true; return k; };
    return { map: c(A.ice.map), normalMap: c(A.ice.normalMap) }; }, []);
  return (
    <mesh rotation-x={-Math.PI / 2} receiveShadow>
      <circleGeometry args={[r, 64]} />
      <MeshReflectorMaterial map={t.map} normalMap={t.normalMap} normalScale={[0.2, 0.2]} color={color} roughness={0.14} metalness={0} envMapIntensity={0.22}
        resolution={1024} blur={[500, 160]} mixBlur={1.2} mixStrength={mix} mixContrast={1} mirror={1} depthScale={1.4} minDepthThreshold={0.3} maxDepthThreshold={1.25} />
    </mesh>
  );
}
function Lake({ A, shot }) {
  const o = shot.opts || {};
  const spray = useMemo(() => makeBurst(360, (i) => { const r = (k) => h3(i * 1.7, k * 3.1, 0.7);
    const t0 = 0.3 + 3.6 * r(1); const st = slip(t0); return { t0, pos: V(-8 + 16 * r(2), 0.4, st.z + 30 * r(3) - 2), vel: V((r(4) - 0.5) * 90, 40 + 120 * r(5), 60 + 140 * r(6)), life: 0.5 + 0.5 * r(7), floor: 0.15 }; },
  { size: 0.32, color: 0xf4f8ff, gravity: -980, opacity: 0.95, drag: 2.2 }), []);
  useTick((t) => { if (o.s) spray.userData.set(o.s(t)); });
  return (
    <>
      <Env map={A.lake} bg={o.bg ?? 0.85} env={1} rot={o.rot ?? 0.6} />
      <Sun pos={[-260, 160, -200]} I={2.6} color={0xffe2c2} r={160} />
      <hemisphereLight args={[0xcfe0ff, 0x2a3440, 0.35]} />
      <IceFloor A={A} />
      {o.leg !== false && <Leg A={A} s={o.s} />}
      {o.s && <primitive object={spray} />}
      {o.film && <Film o={o} />}
      {o.cracks && <Cracks o={o} />}
    </>
  );
}
// a thin wet sheen right under the sole edge (the pressure-melting idea, drawn)
function Film({ o }) {
  const m = useMemo(() => new THREE.MeshStandardMaterial({ color: 0x9fc6e0, roughness: 0.03, metalness: 0.1, transparent: true, opacity: 0, envMapIntensity: 2.2 }), []);
  useTick((t) => { m.opacity = 0.55 * o.film(t); });
  return <mesh rotation-x={-Math.PI / 2} position={[0, 0.08, -2]} material={m}><circleGeometry args={[19, 48]} /></mesh>;
}
// cracks radiating out from under the boot (drawn into a canvas, grown over time)
function Cracks({ o }) {
  const { tex, lines } = useMemo(() => {
    const c = document.createElement('canvas'); c.width = c.height = 2048; const tex = new THREE.CanvasTexture(c); tex.anisotropy = 8;
    const lines = []; let sd = 7; const r = () => ((sd = (sd * 16807) % 2147483647) / 2147483647);
    for (let i = 0; i < 26; i++) { let x = 512, y = 512, a = (i / 26) * Math.PI * 2 + r() * 0.3; const pts = [[x, y]];
      for (let k = 0; k < 14; k++) { a += (r() - 0.5) * 0.7; const st = 14 + 30 * r(); x += Math.cos(a) * st; y += Math.sin(a) * st; pts.push([x, y]); } lines.push(pts); }
    return { tex, lines };
  }, []);
  const m = useMemo(() => new THREE.MeshBasicMaterial({ map: tex, transparent: true, depthWrite: false, opacity: 0.9 }), []);
  useTick((t) => { const k = o.cracks(t); const g = tex.image.getContext('2d'); g.setTransform(2, 0, 0, 2, 0, 0); g.clearRect(0, 0, 1024, 1024);
    g.lineCap = 'round'; for (const pts of lines) { const n = Math.floor(k * (pts.length - 1)); if (n < 1) continue;
      for (const [w, a] of [[2.2, 0.07], [0.7, 0.5]]) { g.strokeStyle = `rgba(225,238,250,${a})`; g.lineWidth = w; g.beginPath(); g.moveTo(...pts[0]); for (let i = 1; i <= n; i++) g.lineTo(...pts[i]); g.stroke(); } }
    tex.needsUpdate = true; });
  return <mesh rotation-x={-Math.PI / 2} position={[0, 0.05, 0]} material={m}><planeGeometry args={[220, 220]} /></mesh>;
}
// the hockey skate carving past, with spray and a warm streak (friction heat, drawn)
function Rink({ A, shot }) {
  const o = shot.opts || {};
  const g = useMemo(() => { const p = new THREE.Group(); const s = A.skate; s.rotation.y = o.skRot ?? -Math.PI / 2; p.add(s); return p; }, []);
  const X = (t) => 140 - 260 * (t - o.t0) / 2.65;   // skate moves -x
  const heat = useMemo(() => { const c = document.createElement('canvas'); c.width = 512; c.height = 16; const gg = c.getContext('2d'); const gr = gg.createLinearGradient(0, 0, 512, 0);
    gr.addColorStop(0, 'rgba(255,170,60,1)'); gr.addColorStop(0.15, 'rgba(255,90,20,0.7)'); gr.addColorStop(1, 'rgba(255,40,0,0)'); gg.fillStyle = gr; gg.fillRect(0, 0, 512, 16); const tx = new THREE.CanvasTexture(c);
    return new THREE.MeshBasicMaterial({ map: tx, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false }); }, []);
  const trail = useMemo(() => { const m = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), heat); m.rotation.x = -Math.PI / 2; return m; }, []);
  const spray = useMemo(() => makeBurst(500, (i) => { const r = (k) => h3(i * 2.3, k * 1.9, 0.2); const t0 = o.t0 + 2.6 * r(1);
    return { t0, pos: V(X(t0) + 4, 0.5, 2 * (r(2) - 0.5)), vel: V(40 + 160 * r(3), 40 + 150 * r(4), 60 + 160 * r(5)), life: 0.45 + 0.4 * r(6), floor: 0.15 }; },
  { size: 0.28, color: 0xf6f9ff, gravity: -980, drag: 2.5 }), []);
  useTick((t) => { const x = X(t); g.position.set(x, 0, 0); g.rotation.z = 0.08 * Math.sin(t * 9) * 0; const len = Math.max(1, 140 - x);
    trail.scale.set(len, 2.6, 1); trail.position.set(x + len / 2 + 6, 0.06, 0); spray.userData.set(t); });
  return (
    <>
      <Env map={A.lake} bg={0.85} env={1} rot={o.rot ?? 2.2} />
      <Sun pos={[-200, 140, 220]} I={2.8} color={0xffe2c2} r={200} />
      <IceFloor A={A} />
      <primitive object={g} /><primitive object={trail} /><primitive object={spray} />
    </>
  );
}

// ------------------------------------------------------------------ molecules (units: ångström)
// hexagonal ice Ih: oxygens on a wurtzite lattice (a = 4.52, c = 7.36, u = 3/8, c axis up), two hydrogens per oxygen
// placed along two of its four O–O bonds so that every bond carries exactly one hydrogen where possible.
function makeLattice({ nx = 7, nz = 6, ny = 3 } = {}) {
  const a = 4.52, c = 7.36, u = 3 / 8; const a1 = V(a, 0, 0), a2 = V(-a / 2, 0, a * Math.sqrt(3) / 2);
  const basis = [[1 / 3, 2 / 3, 0], [2 / 3, 1 / 3, 0.5], [1 / 3, 2 / 3, u], [2 / 3, 1 / 3, 0.5 + u]];
  const O = [];
  for (let i = 0; i < nx; i++) for (let j = 0; j < nz; j++) for (let k = 0; k < ny; k++) for (const [f1, f2, f3] of basis) {
    const p = a1.clone().multiplyScalar(i + f1).add(a2.clone().multiplyScalar(j + f2)); p.y = (k + f3) * c; O.push(p); }
  // centre in x/z, top at y = 0
  const bb = new THREE.Box3().setFromPoints(O); const cx = (bb.min.x + bb.max.x) / 2, cz = (bb.min.z + bb.max.z) / 2; for (const p of O) { p.x -= cx; p.z -= cz; p.y -= bb.max.y; }
  const bonds = []; for (let i = 0; i < O.length; i++) for (let j = i + 1; j < O.length; j++) if (O[i].distanceToSquared(O[j]) < 2.9 * 2.9) bonds.push([i, j]);
  const nH = new Array(O.length).fill(0); const Hof = []; let sd = 11; const r = () => ((sd = (sd * 16807) % 2147483647) / 2147483647);
  const order = bonds.map((b, i) => [r(), i]).sort((x, y) => x[0] - y[0]).map((x) => x[1]);
  for (const bi of order) { const [i, j] = bonds[bi]; let w = r() < 0.5 ? i : j; if (nH[w] >= 2) w = w === i ? j : i; if (nH[w] >= 2) continue; nH[w]++; Hof.push([w, w === i ? j : i]); }
  for (let i = 0; i < O.length; i++) while (nH[i] < 2) { const ang = r() * 6.28; Hof.push([i, -1, ang]); nH[i]++; }   // dangling at the surface
  const depth = O.map((p) => -p.y);   // 0 at the top
  const sphere = new THREE.SphereGeometry(1, 20, 14), stick = new THREE.CylinderGeometry(1, 1, 1, 10, 1, true);
  const mO = new THREE.MeshStandardMaterial({ color: 0xd9302a, roughness: 0.3, metalness: 0 });
  const mH = new THREE.MeshStandardMaterial({ color: 0xf1f3f6, roughness: 0.35, metalness: 0 });
  const mB = new THREE.MeshStandardMaterial({ color: 0xdfe6ee, roughness: 0.4 });
  const mHB = new THREE.MeshBasicMaterial({ color: 0x7fc4ff, transparent: true, opacity: 0.45, depthWrite: false, toneMapped: false });
  const iO = new THREE.InstancedMesh(sphere, mO, O.length), iH = new THREE.InstancedMesh(sphere, mH, Hof.length), iB = new THREE.InstancedMesh(stick, mB, Hof.length), iHB = new THREE.InstancedMesh(stick, mHB, Hof.length);
  for (const m of [iO, iH, iB]) { m.castShadow = m.receiveShadow = true; m.frustumCulled = false; } iHB.frustumCulled = false;
  const grp = new THREE.Group(); grp.add(iO, iH, iB, iHB);
  grp.userData = { O, Hof, depth, iO, iH, iB, iHB, mO, mH, mHB, n: O.length };
  return grp;
}
const _m = new THREE.Matrix4(), _q = new THREE.Quaternion(), _s = new THREE.Vector3(), _p = new THREE.Vector3(), _d = new THREE.Vector3();
// k: disorder 0..1 in the top layers; slide: drift of the top layers (Å); t: time; tug: lean of the top layer toward +y
function setLattice(L, { k = 0, slide = 0, t = 0, tug = 0, freeze = 1 } = {}) {
  const { O, Hof, depth, iO, iH, iB, iHB } = L.userData; const P = [];
  for (let i = 0; i < O.length; i++) {
    const d = depth[i]; const w = Math.exp(-d / 3.2); const amp = k * w * 1.25 + 0.05; const tt = t * 1.6 * freeze;
    const p = O[i].clone(); p.x += amp * noise3(tt + i * 0.37, i * 1.1, 1) * 1.6 + slide * w * w; p.y += amp * noise3(tt + i * 0.29, i * 0.7, 5) * 1.2 + tug * w * 0.9; p.z += amp * noise3(tt + i * 0.41, i * 0.9, 9) * 1.6;
    P.push(p); _m.compose(p, _q.identity(), _s.setScalar(0.6)); iO.setMatrixAt(i, _m);
  }
  for (let h = 0; h < Hof.length; h++) {
    const [i, j, ang] = Hof[h]; const p = P[i]; const w = Math.exp(-depth[i] / 3.2) * k;
    if (j >= 0) _d.copy(P[j]).sub(p).normalize(); else _d.set(Math.cos(ang) * 0.94, 0.33, Math.sin(ang) * 0.94).normalize();
    if (w > 0.01) { _d.x += w * 1.2 * noise3(t * 2 * freeze + h, h * 0.3, 2); _d.y += w * 1.2 * noise3(t * 2 * freeze + h, h * 0.3, 7); _d.z += w * 1.2 * noise3(t * 2 * freeze + h, h * 0.3, 11); _d.normalize(); }
    const hp = _p.copy(p).addScaledVector(_d, 0.98); _m.compose(hp, _q.identity(), _s.setScalar(0.33)); iH.setMatrixAt(h, _m);
    stickAt(iB, h, p, hp, 0.13);
    if (j >= 0) { const len = P[j].distanceTo(hp); const vis = clamp((2.6 - len) / 0.7) * (1 - clamp(w * 1.4)); stickAt(iHB, h, hp, P[j], 0.055 * vis); } else stickAt(iHB, h, p, p, 0);
  }
  for (const m of [iO, iH, iB, iHB]) m.instanceMatrix.needsUpdate = true;
  return P;
}
function stickAt(im, i, a, b, r) { _d.copy(b).sub(a); const len = _d.length(); if (len < 1e-4 || r <= 0) { _m.makeScale(0, 0, 0); im.setMatrixAt(i, _m); return; }
  _q.setFromUnitVectors(_up, _d.normalize()); _m.compose(_p.copy(a).lerp(b, 0.5), _q, _s.set(r, len, r)); im.setMatrixAt(i, _m); }
// one big water molecule: oxygen + two hydrogens at 104.5°, with charge glows (− on the oxygen side, + on the hydrogens)
function makeWater(r = 2) {
  const g = new THREE.Group(); const sphere = new THREE.SphereGeometry(1, 48, 32);
  const o = new THREE.Mesh(sphere, new THREE.MeshStandardMaterial({ color: 0xd9302a, roughness: 0.28, metalness: 0 })); o.scale.setScalar(r * 0.74); g.add(o);
  const hs = []; for (const s of [1, -1]) { const a = THREE.MathUtils.degToRad(104.5 / 2) * s; const h = new THREE.Mesh(sphere, new THREE.MeshStandardMaterial({ color: 0xf1f3f6, roughness: 0.33, metalness: 0 })); h.scale.setScalar(r * 0.42);
    h.position.set(Math.sin(a) * r * 1.0, -Math.cos(a) * r * 1.0, 0); g.add(h); hs.push(h);
    const st = new THREE.Mesh(new THREE.CylinderGeometry(r * 0.17, r * 0.17, r * 1.0, 16), new THREE.MeshStandardMaterial({ color: 0xdfe6ee, roughness: 0.4 })); st.position.copy(h.position).multiplyScalar(0.5); st.quaternion.setFromUnitVectors(_up, h.position.clone().normalize()); g.add(st); }
  const glow = (col, pos, sc) => { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: DOT, color: col, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, opacity: 0 })); s.position.copy(pos); s.scale.setScalar(sc); g.add(s); return s; };
  const gm = glow(0xff4a6a, V(0, r * 0.85, 0), r * 2.3), gp = glow(0x4aa8ff, V(0, -r * 0.95, 0), r * 2.3);
  g.userData = { gm, gp, r };
  return g;
}
// the sole: rubber chains (carbon spheres with hydrogens), a little dipole on each repeat unit
function makeSole() {
  const g = new THREE.Group(); const sphere = new THREE.SphereGeometry(1, 16, 12);
  const mC = new THREE.MeshStandardMaterial({ color: 0x2d2f35, roughness: 0.38, metalness: 0 }), mHh = new THREE.MeshStandardMaterial({ color: 0xbfc4cc, roughness: 0.4 });
  const pts = []; for (let ch = 0; ch < 7; ch++) for (let k = 0; k < 2; k++) for (let i = 0; i < 26; i++) pts.push([V(-30 + i * 2.5, k * 2.6 + (i % 2) * 0.9, -13 + ch * 4.3 + k * 2.1), ch]);
  const iC = new THREE.InstancedMesh(sphere, mC, pts.length), iHh = new THREE.InstancedMesh(sphere, mHh, pts.length);
  pts.forEach(([p], i) => { _m.compose(p, _q.identity(), _s.setScalar(0.85)); iC.setMatrixAt(i, _m); _m.compose(_p.copy(p).add(V(0.3, 1.2, 0.4)), _q.identity(), _s.setScalar(0.42)); iHh.setMatrixAt(i, _m); });
  iC.castShadow = iHh.castShadow = true; g.add(iC, iHh); g.userData = { pts };
  return g;
}
// pulses of attraction between the sole and the top layer (thin glowing threads)
function makeThreads(n = 60) {
  const m = new THREE.MeshBasicMaterial({ color: 0x9fd4ff, transparent: true, opacity: 0.8, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false });
  const im = new THREE.InstancedMesh(new THREE.CylinderGeometry(1, 1, 1, 6, 1, true), m, n); im.frustumCulled = false; return im;
}
function Molecules({ A, shot }) {
  const o = shot.opts || {};
  const L = A.lattice, sole = A.sole;
  const threads = useMemo(() => makeThreads(), []);
  const box = useMemo(() => { const b = new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.BoxGeometry(34, 22, 26)), new THREE.LineBasicMaterial({ color: 0x6fb4ff, transparent: true, opacity: 0.35 })); b.position.y = -11; return b; }, []);
  const frost = useMemo(() => makeBurst(220, (i) => { const r = (k) => h3(i * 3.3, k * 1.3, 4.4); return { t0: -100, pos: V((r(1) - 0.5) * 60, -20 + 34 * r(2), (r(3) - 0.5) * 50), vel: V(0, 0, 0), life: 1e9 }; }, { size: 0.12, color: 0xbfe4ff, gravity: 0, additive: true, opacity: 0.8 }), []);
  useTick((t) => {
    const u = t - shot.t0; const st = o.state ? o.state(u) : {}; const P = setLattice(L, { t, ...st });
    if (o.sole) { const sx = o.sole(u); sole.position.set(sx.x, sx.y, 0); sole.visible = true;
      const tw = st.tug ?? 0; let n = 0; const top = P.map((p, i) => [p, i]).filter(([p, i]) => L.userData.depth[i] < 1);
      for (let i = 0; i < threads.count; i++) { const [sp] = sole.userData.pts[(i * 37) % sole.userData.pts.length]; const a = sp.clone().add(sole.position); let best = null, bd = 1e9;
        for (const [p] of top) { const dd = (p.x - a.x) ** 2 + (p.z - a.z) ** 2; if (dd < bd) { bd = dd; best = p; } }
        const on = tw * clamp(1.6 - Math.sqrt(bd) / 2.5) * (0.5 + 0.5 * Math.sin(t * 9 + i * 1.7)); if (best && on > 0.02) { stickAt(threads, n++, a, best, 0.06 * on); } }
      for (let i = n; i < threads.count; i++) { _m.makeScale(0, 0, 0); threads.setMatrixAt(i, _m); } threads.instanceMatrix.needsUpdate = true;
    } else sole.visible = false;
  });
  return (
    <>
      <Env map={A.studio} bg={0} env={o.cold ? 0.25 : 0.45} />
      <color attach="background" args={[o.cold ? 0x020611 : 0x04070d]} />
      <fog attach="fog" args={[o.cold ? 0x020611 : 0x04070d, 110, 300]} />
      <directionalLight position={[-30, 60, 40]} intensity={2.4} color={o.cold ? 0xbfd8ff : 0xffffff} castShadow shadow-mapSize={[2048, 2048]} shadow-camera-left={-40} shadow-camera-right={40} shadow-camera-top={40} shadow-camera-bottom={-40} />
      <pointLight position={[30, 8, 30]} intensity={o.cold ? 900 : 600} color={0x7fb8ff} distance={140} />
      <pointLight position={[-20, -20, -30]} intensity={300} color={0xff8a6a} distance={120} />
      <primitive object={L} />
      <primitive object={sole} />
      <primitive object={threads} />
      {o.box && <primitive object={box} />}
      {o.cold && <primitive object={frost} />}
    </>
  );
}
// one water molecule (then a second one snapping to it like a magnet)
function Water({ A, shot }) {
  const m1 = A.mol, m2 = A.mol2;
  const pair = useMemo(() => { const g = new THREE.Group(); g.add(m1, m2); return g; }, []);
  // m1's right hydrogen points along (sin 52°, −cos 52°); m2's oxygen sits 4.1 further along that line, turned so its negative end faces that hydrogen
  const hDir = V(Math.sin(0.912), -Math.cos(0.912), 0); const hPos = hDir.clone().multiplyScalar(2.2); const o2 = hPos.clone().addScaledVector(hDir, 4.1);
  useTick((t) => { const u = t - shot.t0;
    pair.rotation.set(0.1 * Math.sin(u * 0.7), -0.3 + 0.22 * Math.sin(u * 0.55), 0.05 * Math.sin(u * 0.4)); m1.position.set(0, 0, 0); m1.rotation.set(0, 0, 0);
    const k = E.out(clamp((u - 1.5) / 0.45)); const glow = clamp((u - 0.3) / 0.5);
    m1.userData.gm.material.opacity = 0.42 * glow; m1.userData.gp.material.opacity = 0.42 * glow;
    m2.visible = u > 1.1; m2.position.copy(o2).add(V(7 * (1 - k), -6 * (1 - k), 5 * (1 - k))); m2.rotation.set(0, 1.4 * (1 - k), 0.912 + 1.6 * (1 - k));
    m2.userData.gm.material.opacity = 0.3 * glow * k; m2.userData.gp.material.opacity = 0.3 * glow * k; });
  return (
    <>
      <Env map={A.studio} bg={0} env={0.5} />
      <color attach="background" args={[0x04070d]} />
      <directionalLight position={[-20, 30, 40]} intensity={2.4} />
      <pointLight position={[20, -5, 25]} intensity={400} color={0x7fb8ff} distance={120} />
      <primitive object={pair} />
    </>
  );
}

// ------------------------------------------------------------------ shots (times follow the narration)
const S = [];
const add = (id, t0, t1, Scene, cam, extra = {}) => S.push({ id, t0, t1, Scene, cam, ...extra });
export const IC_FRAMES = 1048; const END = IC_FRAMES / 30;
// a camera that follows the boot (offsets from the boot's toe area)
const follow = (sOf, off0, off1, tgtOff = V(0, 7, 12), fov0 = 34, fov1 = fov0, dur = 2, en = 'zoom', roll = 0) => (u, t) => {
  const st = slip(sOf(u)); const k = (en === 'lin' ? (x) => x : E.out)(clamp(u / dur)); const tg = V(0, st.y, st.z).add(tgtOff);
  return { pos: tg.clone().add(off0.clone().lerp(off1, k)), target: tg, fov: lerp(fov0, fov1, k), roll: roll * k, near: 0.5 };
};
const HOOK = follow((u) => u, V(80, 20, 118), V(64, 16, 95), V(0, 17, 6), 30, 28, 2.0);
add('hook', 0, 2.0, Lake, HOOK, { opts: { s: (t) => t, rot: 0.6 }, minSamples: 2 });
add('slip', 2.0, 4.05, Lake, whip(follow((u) => 2 + u, V(-70, 18, 88), V(-86, 28, 122), V(0, 14, 14), 34, 38, 2.05, 'zoom', -0.22), { inDur: 0.18, inAng: -30 }), { opts: { s: (t) => t, rot: 0.9 } });
const STILL = (sz) => () => sz;
add('press', 4.05, 6.6, Lake, whip(keys([[0, { pos: V(44, 28, 34), target: V(6, 1, 4), fov: 30, near: 0.3 }], [2.55, { pos: V(35, 21, 27), target: V(6, 1, 3), fov: 28, near: 0.3 }, 'zoom']]), { inDur: 0.18, inAng: 32 }),
  { opts: { s: STILL(-0.9), film: (t) => clamp((t - 4.9) / 0.8), rot: 0.6 }, Overlay: ({ u }) => <Tag text="PRESSURE?" x={540} y={420} u={u} a={0.35} size={70} /> });
add('weight', 6.6, 9.95, Lake, whip(keys([[0, { pos: V(95, 62, 110), target: V(0, 4, 2), fov: 32 }], [3.35, { pos: V(70, 44, 82), target: V(0, 5, 2), fov: 32 }, 'zoom']]), { inDur: 0.18, inAng: -30 }),
  { opts: { s: STILL(-0.9), cracks: (t) => E.out(clamp((t - 8.0) / 1.4)), rot: 0.6 }, Overlay: ({ u }) => <Label text="THOUSANDS OF KG" sub="to melt it with your weight" y={400} u={u} a={1.35} size={96} /> });
add('friction', 9.95, 12.6, Rink, whip(keys([[0, { pos: V(150, 5, 62), target: V(112, 9, 0), fov: 26, near: 0.5 }], [2.65, { pos: V(-58, 4, 56), target: V(-98, 8, 0), fov: 26, near: 0.5 }, 'lin']]), { inDur: 0.18, inAng: 32 }),
  { opts: { t0: 9.95, rot: 2.2 }, Overlay: ({ u }) => <Tag text="FRICTION?" x={540} y={420} u={u} a={0.1} size={70} /> });
add('still', 12.6, 15.3, Lake, whip(keys([[0, { pos: V(-96, 22, 94), target: V(0, 15, 2), fov: 30, near: 0.4 }], [2.7, { pos: V(-76, 17, 74), target: V(0, 14, 3), fov: 30, near: 0.4 }, 'zoom']]), { inDur: 0.18, inAng: -30 }),
  { opts: { s: (t) => -0.95 + 0.6 * E.in(clamp((t - 14.3) / 1.0)), rot: 1.4 }, Overlay: ({ u }) => <Tag text="0 km/h" x={540} y={420} u={u} a={0.9} size={70} /> });
// into the simulation
add('dive', 15.3, 18.95, Molecules, keys([[0, { pos: V(0.3, 140, 0.6), target: V(0, -6, 0), fov: 34, near: 0.3, range: 80 }], [1.7, { pos: V(0.8, 62, 2.5), target: V(0, -6, 0), fov: 34, near: 0.3, range: 50 }, 'zoom'], [3.65, { pos: V(12, 36, 30), target: V(0, -8, 0), fov: 34, near: 0.3, range: 40 }, 'io']]),
  { opts: { box: true, state: () => ({ k: 0 }) }, Overlay: ({ u }) => <><Flash u={u} at={0} dur={0.25} /><Tag text="COMPUTER SIMULATION · 2025" x={540} y={330} u={u} a={0.5} size={50} /></> });
add('magnet', 18.95, 22.4, Water, whip(keys([[0, { pos: V(1.5, 0.5, 24), target: V(1.8, -1.2, 0), fov: 34, near: 0.3 }], [1.4, { pos: V(2.2, -0.6, 30), target: V(2.4, -1.9, 0), fov: 34, near: 0.3 }, 'io'], [3.45, { pos: V(3.2, -1.4, 34), target: V(2.5, -2.0, 0), fov: 34, near: 0.3 }, 'io']]), { inDur: 0.18, inAng: 30 }),
  { Overlay: ({ u, t, shot }) => <><Pin shot={shot} t={t} at={() => A_pos(0, 2.6)} text="−" u={u} a={0.45} b={1.5} dx={-150} dy={-200} size={110} dot="#ff4a6a" /><Pin shot={shot} t={t} at={() => A_pos(0, -2.6)} text="+" u={u} a={0.6} b={1.5} dx={170} dy={160} size={110} dot="#4aa8ff" />
    <Label text="LIKE TINY MAGNETS" y={380} u={u} a={1.75} size={84} /></> });
const A_pos = (x, y) => V(x, y, 0);
add('tug', 22.4, 25.0, Molecules, whip(keys([[0, { pos: V(10, 5, 125), target: V(0, -3, 0), fov: 16, near: 1 }], [2.6, { pos: V(3, 1, 110), target: V(0, -4, 0), fov: 16, near: 1 }, 'zoom']]), { inDur: 0.18, inAng: -30 }),
  { opts: { sole: (u) => ({ x: lerp(-16, 4, E.out(clamp(u / 2.6))), y: lerp(14, 4.6, E.out(clamp(u / 0.9))) }), state: (u) => ({ k: 0.12 * clamp((u - 1.0) / 1.5), tug: clamp((u - 0.6) / 0.8) }) },
    Overlay: ({ u }) => <><Label text="YOUR SHOE" y={360} u={u} a={0.3} b={1.6} size={84} /><Label text="TUGS ON THE TOP LAYERS" y={360} u={u} a={1.65} size={66} /></> });
add('scramble', 25.0, 28.0, Molecules, whip(keys([[0, { pos: V(-3, 0, 118), target: V(0, -4, 0), fov: 16, near: 1 }], [3.0, { pos: V(-7, -1, 100), target: V(0, -3, 0), fov: 16, near: 1 }, 'zoom']]), { inDur: 0.18, inAng: 30 }),
  { opts: { sole: (u) => ({ x: lerp(4, 22, u / 3), y: 4.6 }), state: (u) => ({ k: 0.15 + 0.85 * E.io(clamp((u - 0.1) / 1.4)), slide: 1.6 * clamp((u - 0.3) / 2.5), tug: 1 }) },
    Overlay: ({ u }) => <Label text="LIQUID-LIKE FILM" y={380} u={u} a={1.75} size={84} /> });
add('cold', 28.0, 30.9, Molecules, whip(keys([[0, { pos: V(9, 3, 122), target: V(0, -4, 0), fov: 16, near: 1 }], [2.9, { pos: V(13, 0, 104), target: V(0, -4, 0), fov: 16, near: 1 }, 'zoom']]), { inDur: 0.18, inAng: -30 }),
  { opts: { cold: true, sole: (u) => ({ x: lerp(22, 34, u / 3), y: 4.6 }), state: () => ({ k: 1, slide: 1.6, tug: 1, freeze: 0.5 }) }, look: { sat: -0.1 },
    Overlay: ({ u }) => <Tag text="−263 °C" x={540} y={420} u={u} a={0.4} size={84} bg="rgba(40,90,160,0.8)" /> });
add('debate', 30.9, 33.0, Lake, whip(keys([[0, { pos: V(84, 44, -74), target: V(0, 14, 0), fov: 30, near: 0.5 }], [2.1, { pos: V(66, 30, -58), target: V(0, 13, 2), fov: 30, near: 0.5 }, 'zoom']]), { inDur: 0.18, inAng: 30 }),
  { opts: { s: STILL(-0.9), rot: 2.6 }, Overlay: ({ u }) => <Label text="STILL DEBATED" y={400} u={u} a={0.35} size={100} /> });
// the step down onto the ice; ends exactly on the opening frame
const FALL_D = END - 33.0;
add('fall', 33.0, END, Lake, (u, t) => { const k = E.quart(clamp(u / FALL_D)); const a = HOOK(0, 0); return { ...a, pos: a.pos.clone().add(V(10 * (1 - k), 26 * (1 - k), 24 * (1 - k))), target: a.target.clone().add(V(0, 6 * (1 - k), -6 * (1 - k))), fov: a.fov }; },
  { opts: { s: (t) => t - END, rot: 0.6 }, minSamples: 2 });

export const Ice = makeShort({ key: 'ic', shots: S, load, look: { bloom: 0.3, grain: 0.16, farDof: true } });
