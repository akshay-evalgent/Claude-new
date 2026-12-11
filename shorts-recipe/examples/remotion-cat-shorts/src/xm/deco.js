// Christmas kit for shorts #46-#47 (the cat and the tree, the Yule Cat). Units: cm. Everything is deterministic in time.
// - treeShell: where the outside of a scanned fir is (for hanging decorations on its real twigs)
// - baubles (glossy glass-and-metal balls that swing as pendulums), fairy lights, icicle tinsel, a star topper
// - presents wrapped in procedural paper with satin ribbon and bows
// - falling snow
import * as THREE from 'three';
import { V, clamp, rng } from '../kit/kit.js';
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';

// ------------------------------------------------------------------ the tree's outside
// mesh: the scanned fir, already sized and placed (world matrices up to date). Returns points on its outer twigs.
export function treeShell(root, { bins = 40, keep = 0.82, step = 3 } = {}) {
  const pts = []; const v = new THREE.Vector3();
  root.updateMatrixWorld(true);
  root.traverse((o) => { if (!o.isMesh) return; const P = o.geometry.attributes.position; for (let i = 0; i < P.count; i += step) { v.fromBufferAttribute(P, i).applyMatrix4(o.matrixWorld); pts.push(v.clone()); } });
  const box = new THREE.Box3().setFromPoints(pts); const c = box.getCenter(V(0, 0, 0)); const y0 = box.min.y, y1 = box.max.y;
  const env = new Float32Array(bins).fill(0);
  const bi = (y) => clamp(Math.floor((y - y0) / (y1 - y0) * bins), 0, bins - 1);
  for (const p of pts) { const r = Math.hypot(p.x - c.x, p.z - c.z); const b = bi(p.y); if (r > env[b]) env[b] = r; }
  // smooth the envelope a little
  const envS = Array.from(env, (_, i) => Math.max(env[i], 0.5 * ((env[i - 1] ?? env[i]) + (env[i + 1] ?? env[i]))));
  const outer = pts.filter((p) => Math.hypot(p.x - c.x, p.z - c.z) > keep * envS[bi(p.y)]);
  return { pts, outer, c, y0, y1, env: (y) => envS[bi(y)] };
}
// pick n points from a list, at least `gap` apart, in a seeded order; filter(p) can reject
export function spread(list, n, gap, seed = 1, filter = () => true) {
  const r = rng(seed); const idx = list.map((_, i) => i); for (let i = idx.length - 1; i > 0; i--) { const j = Math.floor(r() * (i + 1)); [idx[i], idx[j]] = [idx[j], idx[i]]; }
  const out = []; const g2 = gap * gap;
  for (const i of idx) { const p = list[i]; if (!filter(p)) continue; if (out.every((q) => q.distanceToSquared(p) > g2)) out.push(p); if (out.length >= n) break; }
  return out;
}

// ------------------------------------------------------------------ baubles
// Real baubles are blown glass, silvered inside and lacquered: a mirror under a coloured clear coat. Here: metal underneath,
// a clear coat on top, a brushed brass cap and a wire hook.
export const BAUBLE_COLS = [[0x8a0d12, 0.9, 0.12], [0xb08a3e, 1, 0.08], [0xd6d8dc, 1, 0.05], [0x0f2a5a, 0.85, 0.14], [0x6e0a10, 0.7, 0.35], [0xc9a24d, 1, 0.3]];
export function makeBauble({ r = 4, col = 0x8a0d12, metal = 0.9, rough = 0.1, matte = false, glitter = false } = {}) {
  const g = new THREE.Group(); // pivot at the hook
  const mat = new THREE.MeshPhysicalMaterial({ color: col, metalness: metal, roughness: matte ? 0.42 : rough, clearcoat: matte ? 0.2 : 1, clearcoatRoughness: 0.04, envMapIntensity: 1.4 });
  if (glitter) { mat.sheen = 1; mat.sheenColor = new THREE.Color(0xfff0c0); mat.sheenRoughness = 0.3; }
  const ball = new THREE.Mesh(new THREE.SphereGeometry(r, 48, 32), mat); ball.position.y = -(r + 1.6); ball.castShadow = true;
  const capM = new THREE.MeshStandardMaterial({ color: 0xc8a25a, metalness: 1, roughness: 0.35 });
  const cap = new THREE.Mesh(new THREE.CylinderGeometry(0.42 * r * 0.55, 0.5 * r * 0.55, 1.0, 20), capM); cap.position.y = -1.3 - 0.0;
  const ring = new THREE.Mesh(new THREE.TorusGeometry(0.32, 0.07, 6, 16), capM); ring.position.y = -0.6;
  const wire = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.05, 0.9, 5), new THREE.MeshStandardMaterial({ color: 0x9a9a9a, metalness: 1, roughness: 0.3 })); wire.position.y = -0.2;
  g.add(ball, cap, ring, wire); g.userData = { ball, r, mat };
  return g;
}
// a pendulum: angle after a push of size a0 at t0 (decays), plus a tiny idle sway
export function swing(t, t0, a0, { L = 8, damp = 0.9, idle = 0.02, seed = 0 } = {}) {
  const w = Math.sqrt(981 / L); const u = t - t0;
  const push = u > 0 ? a0 * Math.exp(-damp * u) * Math.sin(w * u) : 0;
  return push + idle * Math.sin(1.3 * t + seed * 2.1);
}

// ------------------------------------------------------------------ fairy lights: warm LED bulbs on a dark wire
export function makeLights(points, { r = 0.55, col = 0xffb35c, glow = 4.2 } = {}) {
  const n = points.length;
  const bulb = new THREE.InstancedMesh(new THREE.SphereGeometry(r, 10, 8), new THREE.MeshBasicMaterial({ color: new THREE.Color(col).multiplyScalar(glow), toneMapped: false }), n);
  const m = new THREE.Matrix4(); points.forEach((p, i) => { m.makeTranslation(p.x, p.y, p.z); bulb.setMatrixAt(i, m); });
  bulb.frustumCulled = false; bulb.userData.points = points;
  return bulb;
}
// soft halos around bulbs (the glow you see through a lens), as additive sprites
export function makeHalos(points, { size = 9, col = 0xffa64d, opacity = 0.32 } = {}) {
  const geo = new THREE.BufferGeometry().setFromPoints(points);
  const c = document.createElement('canvas'); c.width = c.height = 64; const g = c.getContext('2d'); const gr = g.createRadialGradient(32, 32, 0, 32, 32, 32);
  gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.2, 'rgba(255,255,255,0.5)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = gr; g.fillRect(0, 0, 64, 64);
  const tex = new THREE.CanvasTexture(c);
  const mat = new THREE.PointsMaterial({ size, map: tex, color: col, transparent: true, opacity, depthWrite: false, blending: THREE.AdditiveBlending, sizeAttenuation: true });
  const p = new THREE.Points(geo, mat); p.frustumCulled = false; return p;
}

// ------------------------------------------------------------------ icicle tinsel: thin metal-foil strips hanging from twigs
export function makeTinsel(anchors, { len = 26, w = 0.32, col = 0xe8e8ee, seed = 4, per = 9 } = {}) { const n = anchors.length * per; const r = rng(seed);
  const geo = new THREE.PlaneGeometry(w, 1, 1, 6); geo.translate(0, -0.5, 0);
  const mat = new THREE.MeshStandardMaterial({ color: col, metalness: 1, roughness: 0.16, side: THREE.DoubleSide, envMapIntensity: 1.6 });
  const mesh = new THREE.InstancedMesh(geo, mat, n); const m = new THREE.Matrix4(), q = new THREE.Quaternion(), s = new THREE.Vector3();
  const data = [];
  anchors.forEach((a, k) => { for (let j = 0; j < per; j++) { const L = len * (0.6 + 0.6 * r()); const p = a.clone().add(V((r() - 0.5) * 6, (r() - 0.5) * 2, (r() - 0.5) * 6));
    data.push({ p, L, yaw: r() * Math.PI, tilt: (r() - 0.5) * 0.08, ph: r() * 6 }); } });
  mesh.userData.set = (t, wind = 0) => { data.forEach((d, i) => { q.setFromEuler(new THREE.Euler(d.tilt + wind * Math.sin(2.3 * t + d.ph) * 0.1, d.yaw + 0.25 * Math.sin(0.7 * t + d.ph), 0)); s.set(1, d.L, 1); m.compose(d.p, q, s); mesh.setMatrixAt(i, m); }); mesh.instanceMatrix.needsUpdate = true; };
  mesh.userData.set(0); mesh.frustumCulled = false; mesh.castShadow = false;
  return mesh;
}

// ------------------------------------------------------------------ a star topper (extruded, gold)
export function makeStar({ R = 9, r = 3.8, depth = 2.2 } = {}) {
  const sh = new THREE.Shape(); for (let i = 0; i <= 10; i++) { const a = Math.PI / 2 + i * Math.PI / 5, rr = i % 2 ? r : R; const x = Math.cos(a) * rr, y = Math.sin(a) * rr; i ? sh.lineTo(x, y) : sh.moveTo(x, y); }
  const geo = new THREE.ExtrudeGeometry(sh, { depth, bevelEnabled: true, bevelThickness: 0.9, bevelSize: 0.7, bevelSegments: 3 }); geo.center();
  const m = new THREE.Mesh(geo, new THREE.MeshPhysicalMaterial({ color: 0xd9b25a, metalness: 1, roughness: 0.18, clearcoat: 0.6, emissive: 0x5a3a10, emissiveIntensity: 0.25 }));
  m.castShadow = true; return m;
}

// ------------------------------------------------------------------ wrapping paper (canvas) and presents
export function wrapTex(kind, seed = 1) {
  const c = document.createElement('canvas'); c.width = c.height = 512; const g = c.getContext('2d'); const r = rng(seed);
  const fill = (col) => { g.fillStyle = col; g.fillRect(0, 0, 512, 512); };
  if (kind === 'red') { fill('#8e1118'); g.fillStyle = 'rgba(255,248,235,0.92)';
    for (let i = 0; i < 26; i++) { const x = r() * 512, y = r() * 512, s = 10 + r() * 14; g.save(); g.translate(x, y); g.strokeStyle = 'rgba(255,248,235,0.92)'; g.lineWidth = 2.2;
      for (let k = 0; k < 6; k++) { g.rotate(Math.PI / 3); g.beginPath(); g.moveTo(0, 0); g.lineTo(0, s); g.moveTo(0, s * 0.55); g.lineTo(s * 0.25, s * 0.75); g.moveTo(0, s * 0.55); g.lineTo(-s * 0.25, s * 0.75); g.stroke(); } g.restore(); } }
  else if (kind === 'plaid') { fill('#14432c'); for (let i = 0; i < 512; i += 64) { g.fillStyle = 'rgba(160,20,30,0.55)'; g.fillRect(i, 0, 18, 512); g.fillRect(0, i, 512, 18); g.fillStyle = 'rgba(230,200,120,0.5)'; g.fillRect(i + 30, 0, 3, 512); g.fillRect(0, i + 30, 512, 3); } }
  else if (kind === 'kraft') { fill('#a77d52'); for (let i = 0; i < 9000; i++) { g.fillStyle = `rgba(${60 + r() * 60},${40 + r() * 40},20,${0.05 + r() * 0.08})`; g.fillRect(r() * 512, r() * 512, 1 + r() * 3, 1); } }
  else if (kind === 'gold') { fill('#b38a3a'); for (let i = 0; i < 512; i += 32) for (let j = 0; j < 512; j += 32) { g.fillStyle = 'rgba(255,240,200,0.5)'; g.beginPath(); g.arc(i + ((j / 32) % 2) * 16, j, 3, 0, 7); g.fill(); } }
  else if (kind === 'stripe') { fill('#f2ece2'); g.save(); g.rotate(-0.6); for (let i = -900; i < 900; i += 40) { g.fillStyle = '#a3141c'; g.fillRect(i, -200, 16, 1400); } g.restore(); }
  // paper creases: soft light/dark diagonal bands
  for (let i = 0; i < 6; i++) { const y = r() * 512; const gr = g.createLinearGradient(0, y - 30, 0, y + 30); gr.addColorStop(0, 'rgba(0,0,0,0)'); gr.addColorStop(0.5, `rgba(${r() < 0.5 ? '255,255,255' : '0,0,0'},0.06)`); gr.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = gr; g.fillRect(0, y - 30, 512, 60); }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; return t;
}
export function makeGift({ w = 30, h = 20, d = 24, paper = 'red', ribbon = 0xd9b25a, seed = 1, shiny = false } = {}) {
  const g = new THREE.Group(); const tex = wrapTex(paper, seed); tex.repeat.set(w / 40, h / 40);
  const box = new THREE.Mesh(new RoundedBoxGeometry(w, h, d, 3, 0.7), new THREE.MeshPhysicalMaterial({ map: tex, roughness: shiny ? 0.25 : 0.62, metalness: paper === 'gold' ? 0.6 : 0, clearcoat: shiny ? 0.5 : 0.05 }));
  box.position.y = h / 2; box.castShadow = box.receiveShadow = true; g.add(box);
  const rm = new THREE.MeshPhysicalMaterial({ color: ribbon, roughness: 0.32, sheen: 1, sheenRoughness: 0.35, sheenColor: new THREE.Color(ribbon).multiplyScalar(1.3) });
  const rw = Math.min(w, d) * 0.12;
  const b1 = new THREE.Mesh(new THREE.BoxGeometry(w + 0.3, h + 0.3, rw), rm); b1.position.y = h / 2; g.add(b1);
  const b2 = new THREE.Mesh(new THREE.BoxGeometry(rw, h + 0.3, d + 0.3), rm); b2.position.y = h / 2; g.add(b2);
  for (const s of [-1, 1]) { const loop = new THREE.Mesh(new THREE.TorusGeometry(rw * 0.9, rw * 0.28, 8, 24), rm); loop.scale.set(1, 0.7, 0.45); loop.position.set(s * rw * 0.8, h + rw * 0.55, 0); loop.rotation.set(0, Math.PI / 2, s * 0.5); loop.castShadow = true; g.add(loop); }
  return g;
}

// ------------------------------------------------------------------ falling snow (pure function of time, so any frame renders alike)
export function makeSnow(n, { box = [-600, 0, -600, 600, 600, 600], fall = 55, size = 1.2, sway = 18, seed = 3, opacity = 0.85, wind = [0, 0] } = {}) {
  const r = rng(seed); const [x0, y0, z0, x1, y1, z1] = box; const H = y1 - y0;
  const base = Array.from({ length: n }, () => [x0 + r() * (x1 - x0), r() * H, z0 + r() * (z1 - z0), 0.6 + r() * 0.8, r() * 6.28]);
  const geo = new THREE.BufferGeometry(); const pos = new Float32Array(n * 3); geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  const c = document.createElement('canvas'); c.width = c.height = 32; const g = c.getContext('2d'); const gr = g.createRadialGradient(16, 16, 0, 16, 16, 16);
  gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.45, 'rgba(255,255,255,0.7)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = gr; g.fillRect(0, 0, 32, 32);
  const mat = new THREE.PointsMaterial({ size, map: new THREE.CanvasTexture(c), transparent: true, opacity, depthWrite: false, sizeAttenuation: true, color: 0xf4f7ff });
  const pts = new THREE.Points(geo, mat); pts.frustumCulled = false;
  pts.userData.set = (t) => { base.forEach(([x, yb, z, sp, ph], i) => { const y = ((yb - fall * sp * t) % H + H) % H; pos[3 * i] = x + sway * Math.sin(0.6 * t * sp + ph) + wind[0] * t; pos[3 * i + 1] = y0 + y; pos[3 * i + 2] = z + 0.6 * sway * Math.cos(0.5 * t * sp + ph) + wind[1] * t; }); geo.attributes.position.needsUpdate = true; };
  pts.userData.set(0); return pts;
}
