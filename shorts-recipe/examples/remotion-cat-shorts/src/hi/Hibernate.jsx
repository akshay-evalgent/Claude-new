// #44 "What if humans could hibernate?" Black bears: heart from about 55 beats a minute down to as few as 9, about one breath
// a minute, up to seven months without eating, drinking or urinating (Tøien et al., Science 2011; bear.org). The fat-tailed dwarf
// lemur, the first primate found to hibernate, sleeps about seven months in tree holes on fat stored in its tail (Dausmann et al.,
// Nature 2004). The European Space Agency is studying hibernating astronauts for Mars missions, at about a quarter of normal energy.
// Models (CC BY unless noted): a messy bed, a grizzly (darkened, posed lying down), a human heart, a ring-tailed lemur as a
// stand-in, a hollow tree trunk, an astronaut, NASA's Mars (CC0). Poly Haven HDRIs and ambientCG textures (CC0). Units: cm.
import { useMemo } from 'react';
import * as THREE from 'three';
import { Environment } from '@react-three/drei';
import { clone as skClone } from 'three/examples/jsm/utils/SkeletonUtils.js';
import { makeShort, useTick } from '../engine/Stage.jsx';
import { keys, whip } from '../engine/cam.js';
import { Tag, Label, Pin, Flash } from '../engine/ui.jsx';
import { V, E, clamp, lerp, loadHDR, loadACG, pbrMat, noise3, h3, loadGLB } from '../kit/kit.js';
import { frostTex } from '../engine/fx.js';
import { loadModel, DOT, textTex, Spot } from '../n3/common.jsx';

const D = Math.PI / 180;
export const HI_FRAMES = 987; const END = HI_FRAMES / 30;

// ------------------------------------------------------------------ posing skinned models (degrees, added to the rest pose)
function pose(root, P) { root.traverse((o) => { const r = P[o.name]; if (o.isBone && r) { o.rotation.x += r[0] * D; o.rotation.y += r[1] * D; o.rotation.z += r[2] * D; } }); root.updateMatrixWorld(true); }
function bone(root, name) { let b = null; root.traverse((o) => { if (o.name === name) b = o; }); return b; }
// size a skinned scene: longest side = len, sitting on y = 0, centred in x/z (after posing)
function fit(root, len, { tint = null, sink = 0, rough = null } = {}) {
  root.updateMatrixWorld(true); let b = new THREE.Box3().setFromObject(root, true); const k = len / Math.max(...b.getSize(V(0, 0, 0)).toArray());
  root.scale.multiplyScalar(k); root.updateMatrixWorld(true); b = new THREE.Box3().setFromObject(root, true); const c = b.getCenter(V(0, 0, 0));
  root.position.x -= c.x; root.position.z -= c.z; root.position.y -= b.min.y + sink; root.updateMatrixWorld(true);
  root.traverse((o) => { if (o.isMesh) { o.castShadow = o.receiveShadow = true; o.frustumCulled = false; for (const m of [].concat(o.material)) { if (tint) m.color.multiply(new THREE.Color(tint)); if (rough != null) { m.roughness = Math.max(m.roughness ?? 0, rough); m.metalness = 0; } }
    if (rough != null) { const conv = (m) => { if (!m.isMeshStandardMaterial || m.isMeshPhysicalMaterial) return m; const p = new THREE.MeshPhysicalMaterial(); THREE.MeshStandardMaterial.prototype.copy.call(p, m); p.defines = { STANDARD: '', PHYSICAL: '' }; p.specularIntensity = 0.3; return p; };
      o.material = Array.isArray(o.material) ? o.material.map(conv) : conv(o.material); } } });
  const g = new THREE.Group(); g.add(root); g.userData.size = new THREE.Box3().setFromObject(root, true).getSize(V(0, 0, 0)); return g;
}
// head down, forelegs reaching forward; the bear is then sunk into its bed of leaves so it lies on its belly
export const BEAR_POSE = { Neck_07: [0, 0, 22], Head_09: [0, 0, 6], LeftArm_045: [0, 0, -40], RightArm_059: [0, 0, -40], LeftForeArm_046: [0, 0, 30], RightForeArm_060: [0, 0, 30] };
export const ASTRO_POSE = { L_Arm10_13: [0, 0, -72], R_Arm44_47: [0, 0, -72] };

async function load() {
  const H = ['hotel_room_4k.hdr', 'forest_cave_4k.hdr', 'snowy_forest_path_01_2k.hdr', 'dikhololo_night_4k.hdr', 'studio_small_08_2k.hdr'];
  const [room, cave, snowy, night, studio] = await Promise.all(H.map(loadHDR));
  const [floor, plaster, rock, ground, snow, bark, cotton] = await Promise.all(['WoodFloor051', 'Plaster001', 'Rock030', 'Ground037', 'Snow006', 'Bark007', 'Fabric061'].map(loadACG));
  const bed = await loadModel('n3/bed_messy.glb', { len: 205 });
  const heart = await loadModel('n3/heart2.glb', { len: 13 });
  const lemur = fatTail(await loadModel('n3/lemur.glb', { len: 44 }));
  const trunk = await loadModel('n3/trunk.glb', { len: 160 });
  const mars = await loadModel('n3/mars.glb', { len: 2 });
  const bearG = await loadGLB('n3/bear_grz.glb'); pose(bearG.scene, BEAR_POSE); const bear = fit(bearG.scene, 165, { tint: 0x8c7a6a, sink: 26, rough: 0.85 }); bear.rotation.y = Math.PI / 2;
  const astroG = await loadGLB('n3/astro.glb'); const astros = [0, 1, 2].map(() => { const s = skClone(astroG.scene); pose(s, ASTRO_POSE); return fit(s, 178); });
  console.log('INFO sizes bed', JSON.stringify(bed.userData.size.toArray().map((x) => +x.toFixed(0))), 'bear', JSON.stringify(bear.userData.size.toArray().map((x) => +x.toFixed(0))),
    'lemur', JSON.stringify(lemur.userData.size.toArray().map((x) => +x.toFixed(0))), 'trunk', JSON.stringify(trunk.userData.size.toArray().map((x) => +x.toFixed(0))), 'astro', JSON.stringify(astros[0].userData.size.toArray().map((x) => +x.toFixed(0))));
  TAIL_AT = V(...LEMUR_AT).add(lemur.userData.tailAt);
  return { room, cave, snowy, night, studio, floor, plaster, rock, ground, snow, bark, cotton, bed, heart, lemur, trunk, mars, bear, astros, frost: frostTex(512, 640, 7) };
}

// ------------------------------------------------------------------ the lemur stand-in
// The only free scan is a ring-tailed lemur. The fat-tailed dwarf lemur has a thick, plain grey-brown tail (its fat store), so the
// scan's upright banded tail is cut off at the rump and a thick tail is grown from the stub, curled round the body on the floor.
function fatTail(lm) {
  const H = lm.userData.size.y; const cutY = 0.34 * H; let cx = 0, cz = 0, n = 0;
  for (const m of lm.children) { const P = m.geometry.attributes.position; for (let i = 0; i < P.count; i++) { const y = P.getY(i); if (y > 0.42 * H && y < 0.52 * H) { cx += P.getX(i); cz += P.getZ(i); n++; } } }
  cx /= Math.max(1, n); cz /= Math.max(1, n);
  for (const m of lm.children) { const P = m.geometry.attributes.position; const idx = []; for (let t = 0; t < P.count; t += 3) { const lo = Math.min(P.getY(t), P.getY(t + 1), P.getY(t + 2)); const d = Math.hypot(P.getX(t) - cx, P.getZ(t) - cz); if (!(lo > cutY && d < 0.12 * H)) idx.push(t, t + 1, t + 2); } m.geometry.setIndex(idx); }
  const box = new THREE.Box3().setFromObject(lm); const c = box.getCenter(V(0, 0, 0)); const out = V(cx - c.x, 0, cz - c.z).normalize(); const side = V(-out.z, 0, out.x);
  const R = Math.max(box.max.x - box.min.x, box.max.z - box.min.z) / 2;
  const pts = [V(cx, cutY - 1.2, cz), V(cx, cutY * 0.55, cz).addScaledVector(out, 3), V(c.x, 2.6, c.z).addScaledVector(out, R * 0.9).addScaledVector(side, R * 0.35),
    V(c.x, 2.4, c.z).addScaledVector(side, R * 0.75), V(c.x, 2.2, c.z).addScaledVector(out, -R * 0.75).addScaledVector(side, R * 0.55)];
  const curve = new THREE.CatmullRomCurve3(pts); const geo = new THREE.TubeGeometry(curve, 80, 1, 20, false); const P = geo.attributes.position;
  // taper: 3.6 cm at the base (it covers the scan's tail stub), carrot-shaped, 1.15 cm at the tip
  const frames = curve.computeFrenetFrames(80, false);
  for (let i = 0; i < P.count; i++) { const seg = Math.floor(i / 21); const u = seg / 80; const p0 = curve.getPointAt(Math.min(1, u)); const r = 3.6 * (1 - 0.68 * u ** 1.3);
    const v = V(P.getX(i), P.getY(i), P.getZ(i)).sub(p0); P.setXYZ(i, p0.x + v.x * r, p0.y + v.y * r, p0.z + v.z * r); }
  geo.computeVertexNormals();
  // fur coloured like the scan's own rump: average the lemur's texture at the vertices just below the cut
  let base = [150, 104, 70];
  const lmM = lm.children.map((m) => m.material).find((m) => m && m.map && m.map.image);
  if (lmM) { const cv = document.createElement('canvas'); cv.width = cv.height = 256; const g2 = cv.getContext('2d'); g2.drawImage(lmM.map.image, 0, 0, 256, 256); const D = g2.getImageData(0, 0, 256, 256).data;
    const acc = [0, 0, 0]; let na = 0;
    for (const m of lm.children) { if (m.material !== lmM || !m.geometry.attributes.uv) continue; const MP = m.geometry.attributes.position, UV = m.geometry.attributes.uv;
      for (let i = 0; i < MP.count; i++) { const y = MP.getY(i); if (y < cutY && y > cutY - 0.12 * H && Math.hypot(MP.getX(i) - cx, MP.getZ(i) - cz) < 0.16 * H) {
        const uu = ((UV.getX(i) % 1) + 1) % 1, vv = ((UV.getY(i) % 1) + 1) % 1; const px = Math.floor(uu * 255), py = Math.floor((lmM.map.flipY ? 1 - vv : vv) * 255); const q = (py * 256 + px) * 4;
        acc[0] += D[q]; acc[1] += D[q + 1]; acc[2] += D[q + 2]; na++; } } }
    if (na > 20) base = acc.map((x) => x / na); console.log('INFO lemur rump colour', na, JSON.stringify(base.map(Math.round))); }
  const col = (k) => `rgb(${Math.min(255, base[0] * k) | 0},${Math.min(255, base[1] * k) | 0},${Math.min(255, base[2] * k) | 0})`;
  // hairs laid along the tail (texture x runs along it), dark at the roots and lighter at the tips; one tile covers ~25 cm of
  // tail, so a texel is about a pixel on screen
  const L = curve.getLength(); const TW = 1024, TH = 512;
  const hairs = (g, w, h, n, seed, colour) => { for (let k = 0; k < n; k++) { const x = h3(k, 1, seed) * w, y = h3(k, 2, seed) * h, l = 7 + 15 * h3(k, 3, seed), a = 0.22 * (h3(k, 5, seed) - 0.5);
    g.strokeStyle = colour(k); g.lineWidth = 0.8 + 0.9 * h3(k, 6, seed); g.lineCap = 'round';
    for (const dx of [0, -w]) for (const dy of [0, -h, h]) { if ((dx && x + l < w) || (dy < 0 && y < h - 6) || (dy > 0 && y > 6)) continue;
      g.beginPath(); g.moveTo(x + dx, y + dy); g.lineTo(x + dx + l * Math.cos(a), y + dy + l * Math.sin(a)); g.stroke(); } } };
  const fur = textTex(TW, TH, (g, w, h) => { g.fillStyle = col(0.5); g.fillRect(0, 0, w, h); hairs(g, w, h, 70000, 9, (k) => { const v = 0.55 + 0.75 * h3(k, 4, 9); return col(v); }); });
  fur.wrapS = fur.wrapT = THREE.RepeatWrapping; fur.repeat.set(Math.max(1, Math.round(L / 25)), 1); fur.anisotropy = 8;
  const furM = new THREE.MeshPhysicalMaterial({ map: fur, bumpMap: fur, bumpScale: 2.5, roughness: 1, specularIntensity: 0.25, color: 0xffffff });
  const tail = new THREE.Mesh(geo, furM); tail.castShadow = tail.receiveShadow = true; lm.add(tail);
  const R0 = 3.6, R1 = 1.15;
  for (const [u, r] of [[0, R0], [1, R1]]) { const cap = new THREE.Mesh(new THREE.SphereGeometry(r, 24, 16), furM); cap.position.copy(curve.getPointAt(u)); cap.castShadow = true; lm.add(cap); }
  // shell fur for a soft outline: six slightly larger copies, each keeping only the hairs that reach that far out. The alpha
  // texture has no mipmaps so the hairs stay crisp instead of averaging into a smooth skin.
  const NS = 6, FL = 0.45;
  const strands = textTex(TW, TH, (g, w, h) => { g.fillStyle = '#000'; g.fillRect(0, 0, w, h); hairs(g, w, h, 16000, 21, (k) => { const v = Math.floor(255 * (0.2 + 0.8 * h3(k, 7, 21))); return `rgb(${v},${v},${v})`; }); });
  strands.wrapS = strands.wrapT = THREE.RepeatWrapping; strands.repeat.copy(fur.repeat); strands.generateMipmaps = false; strands.minFilter = THREE.LinearFilter; strands.colorSpace = THREE.NoColorSpace; strands.needsUpdate = true;
  const nrm = geo.attributes.normal;
  for (let k = 0; k < NS; k++) { const d = (k + 1) / NS * FL; const sg = geo.clone(); const SP = sg.attributes.position;
    for (let i = 0; i < SP.count; i++) SP.setXYZ(i, SP.getX(i) + nrm.getX(i) * d, SP.getY(i) + nrm.getY(i) * d, SP.getZ(i) + nrm.getZ(i) * d);
    const sm = new THREE.MeshPhysicalMaterial({ map: fur, color: new THREE.Color(1, 1, 1).multiplyScalar(0.8 + 0.35 * (k + 1) / NS), alphaMap: strands, alphaTest: 0.12 + 0.8 * (k + 1) / (NS + 1), roughness: 1, specularIntensity: 0.2 });
    const sh = new THREE.Mesh(sg, sm); sh.receiveShadow = true; lm.add(sh);
    for (const [u, r] of [[0, R0], [1, R1]]) { const cs = new THREE.Mesh(new THREE.SphereGeometry(r + d, 24, 16), sm); cs.position.copy(curve.getPointAt(u)); cs.receiveShadow = true; lm.add(cs); } }
  lm.userData.tailAt = curve.getPointAt(0.45);
  return lm;
}

// ------------------------------------------------------------------ helpers
// falling snow: positions are a pure function of time
function makeSnow(n, { x = [-300, 300], y = [0, 400], z = [-900, -200], speed = 55, size = 1.6, color = 0xeef4ff, opacity = 0.9, seed = 1 } = {}) {
  const geo = new THREE.BufferGeometry(); const pos = new Float32Array(n * 3); geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  const S = Array.from({ length: n }, (_, i) => [h3(i, seed, 1), h3(i, seed, 2), h3(i, seed, 3), 0.6 + 0.8 * h3(i, seed, 4)]);
  const mat = new THREE.PointsMaterial({ size, map: DOT, color, transparent: true, opacity, depthWrite: false, sizeAttenuation: true });
  const p = new THREE.Points(geo, mat); p.frustumCulled = false;
  p.userData.set = (t) => { for (let i = 0; i < n; i++) { const [a, b, c, v] = S[i]; const H = y[1] - y[0];
    pos[3 * i] = x[0] + (x[1] - x[0]) * a + 12 * Math.sin(t * 0.7 + 9 * c); pos[3 * i + 1] = y[0] + ((((b * H - speed * v * t) % H) + H) % H); pos[3 * i + 2] = z[0] + (z[1] - z[0]) * c; }
    geo.attributes.position.needsUpdate = true; };
  return p;
}
const box = (w, h, d, mat, x, y, z) => { const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat); m.position.set(x, y, z); m.castShadow = m.receiveShadow = true; return m; };

// ------------------------------------------------------------------ the bedroom (night, snow outside)
const MONTHS = [['NOVEMBER', 2026, 0, 30], ['DECEMBER', 2026, 2, 31], ['JANUARY', 2027, 5, 31], ['FEBRUARY', 2027, 1, 28], ['MARCH', 2027, 1, 31], ['APRIL', 2027, 4, 30]];
const FLIPS = [2.45, 2.72, 2.99, 3.26, 3.53];
function calPage([name, yr, start, days], i) {
  return textTex(512, 700, (g, w, h) => {
    g.fillStyle = '#f4f1ea'; g.fillRect(0, 0, w, h);
    const gr = g.createLinearGradient(0, 0, 0, 300); const hue = [210, 200, 220, 205, 120, 95][i]; gr.addColorStop(0, `hsl(${hue},35%,62%)`); gr.addColorStop(1, `hsl(${hue},30%,38%)`);
    g.fillStyle = gr; g.fillRect(24, 24, w - 48, 280);
    g.fillStyle = 'rgba(255,255,255,0.85)'; for (let k = 0; k < 40; k++) { g.beginPath(); g.arc(30 + h3(k, i, 1) * (w - 60), 30 + h3(k, i, 2) * 270, 1 + 2 * h3(k, i, 3), 0, 7); g.fill(); }
    g.fillStyle = '#b3261e'; g.font = '800 64px Nunito, sans-serif'; g.textAlign = 'center'; g.fillText(name, w / 2, 380);
    g.fillStyle = '#555'; g.font = '700 26px Nunito, sans-serif'; g.fillText(String(yr), w / 2, 416);
    g.font = '700 22px Nunito, sans-serif'; ['M', 'T', 'W', 'T', 'F', 'S', 'S'].forEach((d, k) => { g.fillStyle = k > 4 ? '#b3261e' : '#333'; g.fillText(d, 52 + k * 68, 456); });
    g.font = '600 24px Nunito, sans-serif';
    for (let d = 0; d < days; d++) { const c = (start + d) % 7, r = Math.floor((start + d) / 7); g.fillStyle = c > 4 ? '#b3261e' : '#222'; g.fillText(String(d + 1), 52 + c * 68, 498 + r * 40); }
    g.strokeStyle = 'rgba(0,0,0,0.08)'; g.lineWidth = 2; g.strokeRect(1, 1, w - 2, h - 2);
  });
}
// a duvet over someone curled up on their side, asleep (it rises and falls with their breathing)
function makeDuvet(A, mb) {
  const W = mb.max.x - mb.min.x, Lm = mb.max.z - mb.min.z, top = mb.max.y; const z0 = mb.min.z + 0.2 * Lm; const DL = mb.max.z - z0 + 24, DW = W + 60;
  const geo = new THREE.PlaneGeometry(DW, DL, 150, 190); geo.rotateX(-Math.PI / 2); const base = geo.attributes.position.array.slice(); const P = geo.attributes.position;
  const body = [[-4, 3, 15, 14, 17], [0, 42, 25, 30, 24], [8, 90, 24, 27, 22], [17, 124, 17, 20, 16], [6, 158, 13, 17, 10]];
  const m = new THREE.Mesh(geo, pbrMat(A.cotton, { rep: [13, 15], color: 0xeef1f5, rough: 0.95, normal: 0.45, side: THREE.DoubleSide })); m.castShadow = m.receiveShadow = true;
  m.position.set((mb.min.x + mb.max.x) / 2, top, z0 + DL / 2);
  m.userData.set = (t) => { const br = 1 + 0.05 * Math.sin((t * 2 * Math.PI) / 4.2);
    for (let i = 0; i < P.count; i++) { const x = base[3 * i], z = base[3 * i + 2]; const zz = z + DL / 2; let sum = 0;
      for (let b = 0; b < body.length; b++) { const [bx, bz, rx, rz, bh] = body[b]; sum += Math.exp(((b === 1 ? br : 1) * bh * Math.exp(-(((x - bx) / rx) ** 2 + ((zz - bz) / rz) ** 2))) / 4); }
      let y = 5 + 4 * Math.log(Math.max(1, sum - (body.length - 1))) + 2.2 * noise3(x * 0.05, zz * 0.05, 1) + 1.0 * noise3(x * 0.14, zz * 0.14, 2);
      y = Math.max(y, 6.5 + 1.5 * noise3(x * 0.1, zz * 0.1, 3));
      const ex = Math.abs(x) - W / 2; if (ex > 0) y -= Math.min(34, ex * 1.6 + ex * ex * 0.04);
      const ez = zz - (mb.max.z - z0); if (ez > 0) y -= Math.min(34, ez * 1.6 + ez * ez * 0.04);
      if (zz < 7) y += 2.5 * (1 - zz / 7);
      P.setY(i, y); }
    P.needsUpdate = true; geo.computeVertexNormals(); };
  m.userData.set(0); return m;
}
function makeBedroom(A) {
  const g = new THREE.Group();
  const wallM = pbrMat(A.plaster, { rep: [3, 2], color: 0xd9d2c6, rough: 0.9, normal: 0.6 });
  const floorM = pbrMat(A.floor, { rep: [3, 3], color: 0xb09a86, rough: 0.6, normal: 0.8 });
  const woodM = pbrMat(A.floor, { rep: [0.6, 0.6], color: 0x6e5444, rough: 0.55 });
  const frameM = new THREE.MeshStandardMaterial({ color: 0xf2f0ea, roughness: 0.45 });
  const fl = new THREE.Mesh(new THREE.PlaneGeometry(700, 700), floorM); fl.rotation.x = -Math.PI / 2; fl.receiveShadow = true; g.add(fl);
  // back wall (z = -160) with a window opening x ∈ [-62, 62], y ∈ [105, 215]
  const WZ = -166;
  g.add(box(250, 280, 12, wallM, -187, 140, WZ), box(250, 280, 12, wallM, 187, 140, WZ), box(124, 105, 12, wallM, 0, 52.5, WZ), box(124, 65, 12, wallM, 0, 247.5, WZ));
  g.add(box(12, 280, 700, wallM, -218, 140, 180), box(700, 10, 700, wallM, 0, 285, 180));
  // window frame, mullions, sill, glass
  g.add(box(136, 7, 16, frameM, 0, 103, WZ + 3), box(136, 7, 14, frameM, 0, 217, WZ), box(7, 118, 14, frameM, -65, 160, WZ), box(7, 118, 14, frameM, 65, 160, WZ), box(5, 110, 6, frameM, 0, 160, WZ), box(124, 5, 6, frameM, 0, 168, WZ));
  g.add(box(150, 4, 26, frameM, 0, 101, WZ + 12));
  const glass = new THREE.Mesh(new THREE.PlaneGeometry(124, 110), new THREE.MeshStandardMaterial({ color: 0xbfd2ff, transparent: true, opacity: 0.1, roughness: 0.04, metalness: 0.2, envMapIntensity: 2 })); glass.position.set(0, 160, WZ - 1); g.add(glass);
  // snow piling on the outside sill
  const snowM = pbrMat(A.snow, { rep: [1, 0.3], color: 0xe6eeff, rough: 0.8 });
  const sill = new THREE.Mesh(new THREE.CapsuleGeometry(8, 110, 8, 24), snowM); sill.rotation.z = Math.PI / 2; sill.position.set(0, 104, WZ - 12); sill.scale.set(0.3, 1, 1); g.add(sill);
  const snowfall = makeSnow(900, { x: [-260, 260], y: [-50, 420], z: [-900, -190], size: 1.4 }); g.add(snowfall);
  // nightstand + lamp
  g.add(box(48, 52, 40, woodM, 132, 26, -120));
  const lampBase = new THREE.Mesh(new THREE.CylinderGeometry(4, 7, 28, 24), new THREE.MeshStandardMaterial({ color: 0x8a7a68, roughness: 0.4, metalness: 0.3 })); lampBase.position.set(132, 66, -122); g.add(lampBase);
  const shade = new THREE.Mesh(new THREE.CylinderGeometry(11, 17, 22, 32, 1, true), new THREE.MeshStandardMaterial({ color: 0xf3e2c4, emissive: 0xffb56a, emissiveIntensity: 0.9, side: THREE.DoubleSide, roughness: 0.9 })); shade.position.set(132, 90, -122); g.add(shade);
  // the bed against the back wall; its duvet breathes
  const bed = A.bed; bed.position.set(-40, 0, WZ + 6 + bed.userData.size.z / 2); g.add(bed);
  bed.updateMatrixWorld(true); let mattress = null;
  bed.traverse((o) => { if (!o.isMesh) return; const nm = [].concat(o.material).map((m) => m.name).join(' '); if (/duvet/i.test(nm)) o.visible = false; if (/matress|mattress/i.test(nm)) mattress = o; });
  const mb = mattress ? new THREE.Box3().setFromObject(mattress) : new THREE.Box3(V(-45, 0, -100), V(45, 50, 100));
  const duvet = makeDuvet(A, mb); g.add(duvet);
  // calendar on the wall, right of the window
  const pages = MONTHS.map((m, i) => { const piv = new THREE.Group(); piv.position.set(136, 186, WZ + 7 + (6 - i) * 0.05);
    const p = new THREE.Mesh(new THREE.PlaneGeometry(36, 49), new THREE.MeshStandardMaterial({ map: calPage(m, i), roughness: 0.85, side: THREE.DoubleSide })); p.position.y = -24.5; p.castShadow = true; piv.add(p); g.add(piv); return piv; });
  const nail = new THREE.Mesh(new THREE.SphereGeometry(0.8, 12, 8), new THREE.MeshStandardMaterial({ color: 0x777777, metalness: 0.8, roughness: 0.3 })); nail.position.set(136, 187.5, WZ + 7.5); g.add(nail);
  g.userData.set = (t, o) => {
    snowfall.userData.set(t);
    const n = FLIPS.filter((f) => t > f + 0.22).length; const late = t > 20; // the loop shot (end of the video) shows November again
    pages.forEach((p, i) => { const k = late ? 0 : E.io(clamp((t - (FLIPS[i] ?? 99)) / 0.24)); p.rotation.x = i < 5 ? -k * Math.PI * 0.96 : 0; p.visible = !(i < 5 && k >= 1); });
    sill.scale.x = late ? 0.3 : 0.3 + 0.17 * n; sill.position.y = 104 + 8 * sill.scale.x - 2.4;
    duvet.userData.set(t);
  };
  return g;
}
function Bedroom({ A, shot }) {
  const R = useMemo(() => makeBedroom(A), []);
  useTick((t) => R.userData.set(t, shot.opts || {}));
  return (
    <>
      <Environment map={A.snowy} background="only" backgroundIntensity={0.07} backgroundRotation={[0, 0.8, 0]} />
      <Environment map={A.room} environmentIntensity={0.1} />
      <color attach="background" args={[0x000000]} />
      <primitive object={R} />
      <directionalLight castShadow position={[140, 420, -900]} intensity={1.3} color={0x9db8ff} shadow-mapSize={[2048, 2048]} shadow-bias={-0.0004} shadow-normalBias={0.6}
        shadow-camera-left={-300} shadow-camera-right={300} shadow-camera-top={300} shadow-camera-bottom={-300} shadow-camera-far={2400} />
      <pointLight position={[132, 92, -118]} intensity={2.2} decay={0} distance={420} color={0xffa860} />
      <pointLight position={[-30, 230, 120]} intensity={0.18} decay={0} distance={600} color={0x7f9cff} />
    </>
  );
}

// ------------------------------------------------------------------ the den (inside a rock hollow, snow light at the entrance)
const ENT = V(0, -0.18, -1).normalize();
function makeDen(A) {
  const g = new THREE.Group(); const C = V(0, 70, 0);
  const geo = new THREE.SphereGeometry(1, 160, 100); const P = geo.attributes.position;
  for (let i = 0; i < P.count; i++) { const n = V(P.getX(i), P.getY(i), P.getZ(i)); const r = 240 * (1 + 0.14 * noise3(n.x * 1.7, n.y * 1.7, n.z * 1.7) + 0.06 * noise3(n.x * 5, n.y * 5, n.z * 5) + 0.025 * noise3(n.x * 13, n.y * 13, n.z * 13)) * (1 - 0.28 * THREE.MathUtils.smoothstep(n.y, 0, 0.45));
    const p = C.clone().addScaledVector(n, r); p.y = Math.max(p.y, 0); P.setXYZ(i, p.x, p.y, p.z); }
  // the cave mouth: cut per pixel (a smooth, ragged rim) instead of dropping whole triangles (which leaves stair steps)
  const cut = new Float32Array(P.count); for (let i = 0; i < P.count; i++) { const d = V(P.getX(i), P.getY(i), P.getZ(i)).sub(C).normalize();
    cut[i] = d.dot(ENT) + 0.035 * noise3(d.x * 6, d.y * 6, d.z * 6) + 0.012 * noise3(d.x * 19, d.y * 19, d.z * 19); }
  geo.setAttribute('aCut', new THREE.BufferAttribute(cut, 1)); geo.computeVertexNormals();
  const rockM = pbrMat(A.rock, { rep: [7, 4], color: 0x8a7f74, rough: 0.95, normal: 1.4, side: THREE.BackSide, phys: true, specularIntensity: 0.25 });
  rockM.onBeforeCompile = (sh) => { sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute float aCut; varying float vCut;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvCut = aCut;');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vCut;').replace('#include <clipping_planes_fragment>', '#include <clipping_planes_fragment>\nif (vCut > 0.925) discard;'); };
  const shell = new THREE.Mesh(geo, rockM); shell.receiveShadow = true; g.add(shell);
  // floor and a bed of dry grass and leaves around the bear
  const groundM = pbrMat(A.ground, { rep: [5, 5], color: 0x75705a, rough: 0.95, normal: 1.2, phys: true, specularIntensity: 0.15 });
  const fl = new THREE.Mesh(new THREE.CircleGeometry(330, 64), groundM); fl.rotation.x = -Math.PI / 2; fl.position.y = 0.4; fl.receiveShadow = true; g.add(fl);
  const nest = new THREE.Mesh(new THREE.CircleGeometry(1, 96, 0), pbrMat(A.ground, { rep: [3, 3], color: 0xa48556, rough: 1, normal: 1.6, phys: true, specularIntensity: 0.15 }));
  { const NP = nest.geometry.attributes.position; for (let i = 0; i < NP.count; i++) { const x = NP.getX(i), y = NP.getY(i); const r = Math.hypot(x, y); const a = Math.atan2(y, x);
    const z = 16 * Math.max(0, 1 - r) ** 0.6 * (0.6 + 0.4 * noise3(x * 3, y * 3, 1)) + 3 * noise3(x * 11, y * 11, 4) * (1 - r); NP.setXYZ(i, x * 120 * (1 + 0.1 * Math.sin(a * 5)), y * 80, Math.max(0, z)); }
    nest.geometry.computeVertexNormals(); nest.rotation.x = -Math.PI / 2; nest.position.y = 0.5; nest.receiveShadow = true; g.add(nest); }
  const bear = A.bear; g.add(bear);
  // snow drifting into the entrance (grows during the months shot)
  const drift = new THREE.Mesh(new THREE.SphereGeometry(1, 64, 32, 0, Math.PI * 2, 0, Math.PI / 2), pbrMat(A.snow, { rep: [2, 2], color: 0xeef3ff, rough: 0.8 }));
  drift.position.copy(C).addScaledVector(ENT, 225).setY(0); drift.scale.set(140, 1, 60); g.add(drift);
  // breath: a soft puff from the nose
  const puffs = Array.from({ length: 14 }, (_, i) => { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: DOT, color: 0xdfe8f2, transparent: true, opacity: 0, depthWrite: false })); g.add(s); return s; });
  const nose = bone(bear, 'Nose_026') || bone(bear, 'Head_09');
  g.updateMatrixWorld(true); { const np = V(0, 0, 0); if (nose) nose.getWorldPosition(np); const bb = new THREE.Box3().setFromObject(bear); console.log('INFO den nose', JSON.stringify(np.toArray().map(Math.round)), 'bear', JSON.stringify(bb.min.toArray().map(Math.round)), JSON.stringify(bb.max.toArray().map(Math.round))); }
  g.userData = { bear, drift, puffs, nose };
  return g;
}
function Den({ A, shot }) {
  const o = shot.opts || {};
  const G = useMemo(() => makeDen(A), []);
  const spot = useMemo(() => { const s = new THREE.SpotLight(0xdbe6ff, 5.5, 0, 0.6, 0.85, 0); s.position.copy(V(0, 70, 0).addScaledVector(ENT, 330)).setY(95); s.castShadow = true; s.shadow.mapSize.set(2048, 2048); s.shadow.bias = -0.0004; s.shadow.normalBias = 0.8; s.target.position.set(20, 30, 0); return s; }, []);
  useTick((t) => {
    const u = t - shot.t0; const { drift, puffs, nose } = G.userData;
    const k = o.drift ? o.drift(u) : 0; drift.scale.y = 8 + 150 * k; drift.scale.x = 140 + 40 * k; spot.intensity = 5.5 * (1 - 0.8 * k);
    const np = V(0, 0, 0); if (nose) nose.getWorldPosition(np);
    puffs.forEach((p, i) => { const a = (o.puff !== undefined ? u - o.puff : -1) - i * 0.05; const life = 2.4;
      if (a < 0 || a > life) { p.material.opacity = 0; return; } const f = a / life;
      p.position.copy(np).add(V(8 + 40 * f + 6 * h3(i, 1, 1), 6 + 18 * f * f + 4 * h3(i, 2, 1), (h3(i, 3, 1) - 0.5) * 14 * f)); p.scale.setScalar(6 + 34 * f);
      p.material.opacity = 0.22 * Math.sin(Math.PI * Math.min(1, f * 1.4)) * (1 - f); });
  });
  return (
    <>
      <Environment map={A.snowy} background="only" backgroundIntensity={0.9} backgroundRotation={[0, 2.2, 0]} />
      <Environment map={A.cave} environmentIntensity={0.16} />
      <primitive object={G} />
      <primitive object={spot} /><primitive object={spot.target} />
      <hemisphereLight args={[0xb8c4d8, 0x4a3a28, 0.5]} />
      <pointLight position={[170, 110, 130]} intensity={0.9} decay={0} distance={520} color={0xcfdcf2} />
      <pointLight position={[-60, 60, -150]} intensity={1.2} decay={0} distance={300} color={0xe4ecff} />
    </>
  );
}

// ------------------------------------------------------------------ a beating heart (55 beats a minute, slowing to 9)
export const bpm = (t) => 55 - 46 * E.io(clamp((t - 9.25) / 1.0));
const BEATS = (() => { const out = []; let ph = 0.75; for (let t = 4; t < 14; t += 1 / 240) { ph += bpm(t) / 60 / 240; if (ph >= 1) { ph -= 1; out.push(t); } } return out; })();
const sinceBeat = (t) => { let b = -99; for (const x of BEATS) if (x <= t) b = x; return t - b; };
const pulse = (dt) => Math.exp(-(((dt - 0.06) / 0.06) ** 2)) + 0.55 * Math.exp(-(((dt - 0.32) / 0.07) ** 2));
function HeartScene({ A, shot }) {
  const g = useMemo(() => { const p = new THREE.Group(); const h = A.heart; h.position.y = -h.userData.size.y / 2; p.add(h); return p; }, []);
  useTick((t) => { const u = t - shot.t0; const s = 1 + 0.055 * pulse(sinceBeat(t)); g.scale.set(s, s * 1.02, s); g.rotation.set(0.15, 0.4 + 0.18 * u, -0.1); });
  return (
    <>
      <Environment map={A.studio} environmentIntensity={0.35} />
      <color attach="background" args={[0x080203]} />
      <fog attach="fog" args={[0x080203, 40, 120]} />
      <directionalLight position={[-30, 40, 50]} intensity={2.2} color={0xfff1e6} />
      <pointLight position={[25, 10, -30]} intensity={2.6} decay={0} distance={120} color={0xff3a2a} />
      <pointLight position={[-20, -25, 10]} intensity={0.5} decay={0} distance={100} color={0x5a7aff} />
      <primitive object={g} />
    </>
  );
}
// the monitor trace drawn over the heart shots
function ECG({ t, u }) {
  const W = 900, H = 230, X0 = 90, Y0 = 250, win = 3.2, N = 360;
  const ecg = (dt) => { const p = 0.12 * Math.exp(-(((dt + 0.17) / 0.04) ** 2)); const q = -0.12 * Math.exp(-(((dt + 0.025) / 0.012) ** 2)); const r = Math.exp(-((dt / 0.014) ** 2)); const s = -0.25 * Math.exp(-(((dt - 0.03) / 0.014) ** 2)); const tw = 0.28 * Math.exp(-(((dt - 0.26) / 0.06) ** 2)); return p + q + r + s + tw; };
  const val = (tt) => { let v = 0; for (const b of BEATS) { const d = tt - b; if (d > -0.4 && d < 0.6) v += ecg(d); } return v; };
  let d = ''; for (let i = 0; i <= N; i++) { const tt = t - win + (win * i) / N; const x = X0 + (W * i) / N, y = Y0 + H * 0.62 - val(tt) * H * 0.5; d += (i ? 'L' : 'M') + x.toFixed(1) + ' ' + y.toFixed(1); }
  const n = Math.round(bpm(t)); const k = clamp(u / 0.25);
  return (
    <div style={{ position: 'absolute', inset: 0, opacity: k }}>
      <svg width={1080} height={1920} style={{ position: 'absolute', left: 0, top: 0 }}>
        <rect x={X0 - 20} y={Y0 - 20} width={W + 40} height={H + 40} rx={26} fill="rgba(4,12,8,0.55)" stroke="rgba(120,255,170,0.25)" strokeWidth={2} />
        {Array.from({ length: 10 }, (_, i) => <line key={i} x1={X0 + (W * i) / 9} y1={Y0} x2={X0 + (W * i) / 9} y2={Y0 + H} stroke="rgba(120,255,170,0.09)" strokeWidth={2} />)}
        <path d={d} fill="none" stroke="#6dffa8" strokeWidth={6} strokeLinejoin="round" style={{ filter: 'drop-shadow(0 0 8px rgba(80,255,150,0.8))' }} />
      </svg>
      <div style={{ position: 'absolute', left: 0, right: 0, top: Y0 + H + 40, textAlign: 'center', fontFamily: 'Nunito', fontWeight: 800, color: '#fff', textShadow: '0 4px 14px rgba(0,0,0,0.7)' }}>
        <span style={{ fontSize: 150 }}>{n}</span><span style={{ fontSize: 58, marginLeft: 16, color: '#9dffc4' }}>BPM</span>
      </div>
    </div>
  );
}

// ------------------------------------------------------------------ the lemur's tree hollow (Madagascar, night)
const LEMUR_AT = [0, 60, 0]; let TAIL_AT = V(0, 80, 0);
function Hollow({ A, shot }) {
  const o = shot.opts || {};
  const G = useMemo(() => {
    const g = new THREE.Group(); const tr = A.trunk; g.add(tr);
    const ground = new THREE.Mesh(new THREE.CircleGeometry(900, 48), pbrMat(A.ground, { rep: [14, 14], color: 0x6d5a40, rough: 1 })); ground.rotation.x = -Math.PI / 2; ground.receiveShadow = true; g.add(ground);
    const lm = A.lemur; lm.position.set(...LEMUR_AT); lm.rotation.y = o.lemurRot ?? 0; g.add(lm);
    return g; }, []);
  return (
    <>
      <Environment map={A.night} background backgroundIntensity={0.5} environmentIntensity={0.35} backgroundRotation={[0, 1.2, 0]} environmentRotation={[0, 1.2, 0]} />
      <primitive object={G} />
      <directionalLight position={[-300, 500, 200]} intensity={0.45} color={0x9fb6ff} castShadow shadow-mapSize={[2048, 2048]} shadow-camera-left={-250} shadow-camera-right={250} shadow-camera-top={250} shadow-camera-bottom={-250} />
      <Spot position={o.torch || [120, 150, 260]} target={[0, 75, 0]} intensity={o.torchI ?? 5} angle={0.2} penumbra={0.9} color={0xffe0b8} castShadow />
      <pointLight position={[40, 90, 90]} intensity={0.35} decay={0} distance={160} color={0xffd2a0} />
    </>
  );
}

// the pod read-out, big enough to read on a phone
function EnergyCard({ u, k }) {
  const v = Math.round(lerp(100, 25, k)); const o = clamp(u / 0.25);
  return (<div style={{ position: 'absolute', left: 90, right: 90, top: 300, opacity: o, padding: '34px 44px', borderRadius: 28, background: 'rgba(6,18,28,0.78)', border: '3px solid rgba(95,208,255,0.6)', fontFamily: 'Nunito', color: '#fff' }}>
    <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 46, fontWeight: 800 }}><span style={{ color: '#9fe6ff' }}>ENERGY USE</span><span>{v}%</span></div>
    <div style={{ marginTop: 22, height: 54, borderRadius: 14, background: 'rgba(95,208,255,0.18)', overflow: 'hidden' }}><div style={{ width: `${v}%`, height: '100%', background: '#5fd0ff', boxShadow: '0 0 24px #5fd0ff' }} /></div>
    <div style={{ marginTop: 26, fontSize: 64, fontWeight: 800, textAlign: 'center', opacity: clamp((u - 1.4) / 0.25) }}>¼ OF THE ENERGY</div>
  </div>);
}
// ------------------------------------------------------------------ hibernation pods on the way to Mars
function halfCapsule(r, len, top, sy = 0.62) {
  let geo = new THREE.CapsuleGeometry(r, len, 16, 48).toNonIndexed(); geo.rotateX(Math.PI / 2); geo.scale(1, sy, 1);
  const P = geo.attributes.position; const keep = [];
  for (let t = 0; t < P.count; t += 3) { const cy = (P.getY(t) + P.getY(t + 1) + P.getY(t + 2)) / 3; if (top ? cy > -0.01 : cy < 0.01) keep.push(t); }
  const out = new THREE.BufferGeometry(); for (const [nm, a] of Object.entries(geo.attributes)) { const arr = new Float32Array(keep.length * 3 * a.itemSize); let o2 = 0;
    for (const t of keep) for (let q = 0; q < 3; q++) for (let c = 0; c < a.itemSize; c++) arr[o2++] = a.array[(t + q) * a.itemSize + c]; out.setAttribute(nm, new THREE.BufferAttribute(arr, a.itemSize)); }
  out.computeVertexNormals(); return out;
}
function panelTex() {
  return textTex(1024, 1024, (g, w, h) => { g.fillStyle = '#c9ced4'; g.fillRect(0, 0, w, h);
    for (let y = 0; y < 4; y++) for (let x = 0; x < 4; x++) { const X = x * 256, Y = y * 256; const sh = 196 + 14 * h3(x, y, 1); g.fillStyle = `rgb(${sh},${sh + 4},${sh + 9})`; g.fillRect(X + 6, Y + 6, 244, 244);
      g.strokeStyle = 'rgba(40,46,56,0.55)'; g.lineWidth = 4; g.strokeRect(X + 6, Y + 6, 244, 244); g.fillStyle = 'rgba(60,66,76,0.7)'; for (const [a, b] of [[18, 18], [232, 18], [18, 232], [232, 232]]) { g.beginPath(); g.arc(X + a, Y + b, 4, 0, 7); g.fill(); }
      if (h3(x, y, 2) > 0.6) { g.fillStyle = '#2a3038'; g.fillRect(X + 60, Y + 90, 130, 60); g.fillStyle = h3(x, y, 3) > 0.5 ? '#5fd0ff' : '#7dff9e'; for (let k = 0; k < 4; k++) g.fillRect(X + 72 + k * 28, Y + 112, 12, 12); } } });
}
function podHud(g, w, h, k) {
  g.clearRect(0, 0, w, h); g.fillStyle = 'rgba(8,20,30,0.92)'; g.fillRect(0, 0, w, h); g.strokeStyle = '#5fd0ff'; g.lineWidth = 4; g.strokeRect(6, 6, w - 12, h - 12);
  g.fillStyle = '#9fe6ff'; g.font = '800 34px Nunito, sans-serif'; g.textAlign = 'left'; g.fillText('TORPOR', 28, 54); g.textAlign = 'right'; g.fillStyle = '#7dff9e'; g.fillText('● STABLE', w - 28, 54);
  g.textAlign = 'left'; g.fillStyle = '#cfefff'; g.font = '700 26px Nunito, sans-serif'; g.fillText('ENERGY USE', 28, 112);
  const v = Math.round(lerp(100, 25, k)); g.fillStyle = 'rgba(95,208,255,0.18)'; g.fillRect(28, 128, w - 56, 46); g.fillStyle = '#5fd0ff'; g.fillRect(28, 128, (w - 56) * v / 100, 46);
  g.textAlign = 'right'; g.fillStyle = '#fff'; g.font = '800 40px Nunito, sans-serif'; g.fillText(v + '%', w - 28, 112);
}
function makeShip(A) {
  const g = new THREE.Group(); const L = 1400;
  const pt = panelTex(); pt.wrapS = pt.wrapT = THREE.RepeatWrapping; pt.repeat.set(10, 3);
  const hull = new THREE.Mesh(new THREE.CylinderGeometry(190, 190, L, 64, 1, true), new THREE.MeshStandardMaterial({ map: pt, roughness: 0.55, metalness: 0.35, side: THREE.BackSide })); hull.rotation.x = Math.PI / 2; hull.position.z = -L / 2 + 300; hull.receiveShadow = true; g.add(hull);
  const deck = new THREE.Mesh(new THREE.PlaneGeometry(260, L), new THREE.MeshStandardMaterial({ color: 0x3a3f46, roughness: 0.5, metalness: 0.6 })); deck.rotation.x = -Math.PI / 2; deck.position.set(0, -120, -L / 2 + 300); deck.receiveShadow = true; g.add(deck);
  const strip = new THREE.Mesh(new THREE.BoxGeometry(24, 2, L), new THREE.MeshStandardMaterial({ color: 0xffffff, emissive: 0xdfefff, emissiveIntensity: 2.2 })); strip.position.set(0, 186, -L / 2 + 300); g.add(strip);
  // a round window at the far end, Mars beyond
  const endR = new THREE.Mesh(new THREE.RingGeometry(80, 192, 64), new THREE.MeshStandardMaterial({ map: pt, roughness: 0.55, metalness: 0.35 })); endR.position.z = -L + 300; g.add(endR);
  const rim = new THREE.Mesh(new THREE.TorusGeometry(80, 6, 16, 64), new THREE.MeshStandardMaterial({ color: 0x8a9099, roughness: 0.3, metalness: 0.9 })); rim.position.z = -L + 302; g.add(rim);
  const mars = A.mars; mars.scale.setScalar(900); mars.position.set(380, -260, -L - 4200); g.add(mars);
  const stars = new THREE.Points(new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(Array.from({ length: 3000 }, (_, i) => { const k = i % 3; const a = h3(Math.floor(i / 3), 1, 1) * 6.28, b = h3(Math.floor(i / 3), 2, 1) * 2 - 1; const r = 20000;
    return k === 0 ? r * Math.sqrt(1 - b * b) * Math.cos(a) : k === 1 ? r * b : -Math.abs(r * Math.sqrt(1 - b * b) * Math.sin(a)) - 2000; }), 3)), new THREE.PointsMaterial({ color: 0xffffff, size: 30, map: DOT, transparent: true, depthWrite: false }));
  g.add(stars);
  // three pods down each side
  const shellM = new THREE.MeshStandardMaterial({ color: 0xeef1f4, roughness: 0.32, metalness: 0.05 });
  const glassM = new THREE.MeshStandardMaterial({ color: 0xcfe6ff, transparent: true, opacity: 0.1, roughness: 0.1, metalness: 0.1, envMapIntensity: 1.2, depthWrite: false });
  const frostM = new THREE.MeshBasicMaterial({ map: A.frost, transparent: true, opacity: 0.32, depthWrite: false, side: THREE.DoubleSide });
  const shellG = halfCapsule(48, 170, false), glassG = halfCapsule(46.5, 168, true), frostG = halfCapsule(46.8, 168.5, true);
  const pods = []; const hudTex = textTex(512, 200, (gg, w, h) => podHud(gg, w, h, 0));
  [[-100, -60, -40], [100, -60, -40], [-100, -60, -330], [100, -60, -330], [-100, -60, -620], [100, -60, -620]].forEach(([x, y, z], i) => {
    const p = new THREE.Group(); p.position.set(x, y, z); g.add(p);
    const sh = new THREE.Mesh(shellG, shellM); sh.castShadow = sh.receiveShadow = true; p.add(sh);
    const gl = new THREE.Mesh(glassG, glassM); gl.renderOrder = 3; p.add(gl); const fr = new THREE.Mesh(frostG, frostM); fr.renderOrder = 4; p.add(fr);
    const ped = box(70, 36, 150, new THREE.MeshStandardMaterial({ color: 0x7c838c, roughness: 0.4, metalness: 0.6 }), 0, -44, 0); p.add(ped);
    const glow = new THREE.Mesh(new THREE.BoxGeometry(2, 1.5, 200), new THREE.MeshBasicMaterial({ color: 0x5fd0ff, toneMapped: false })); glow.position.set(x > 0 ? -50 : 50, 0.5, 0); p.add(glow);
    if (i < 3) { const a = A.astros[i]; a.rotation.set(-Math.PI / 2, 0, 0); a.position.set(0, -8, 85); p.add(a); }
    const hud = new THREE.Mesh(new THREE.PlaneGeometry(52, 20), new THREE.MeshBasicMaterial({ map: hudTex, toneMapped: false })); hud.position.set(x > 0 ? -40 : 40, -40, 70); hud.rotation.y = x > 0 ? -Math.PI / 2 : Math.PI / 2; p.add(hud);
    const lt = new THREE.PointLight(0x6fd6ff, 0.8, 140, 0); lt.position.set(0, 18, 0); if (i < 2) p.add(lt);
    pods.push(p); });
  g.userData = { pods, hudTex };
  return g;
}
function Ship({ A, shot }) {
  const o = shot.opts || {};
  const G = useMemo(() => makeShip(A), []);
  useTick((t) => { const u = t - shot.t0; const k = o.energy ? o.energy(u) : 0; G.userData.hudTex.userData.redraw((g, w, h) => podHud(g, w, h, k)); });
  return (
    <>
      <Environment map={A.studio} environmentIntensity={0.25} />
      <color attach="background" args={[0x000000]} />
      <primitive object={G} />
      <directionalLight position={[3000, 800, -9000]} intensity={2.4} color={0xfff1e0} />
      <pointLight position={[0, 170, -40]} intensity={0.7} decay={0} distance={420} color={0xdfefff} castShadow shadow-mapSize={[1024, 1024]} />
      <pointLight position={[0, 170, -400]} intensity={0.6} decay={0} distance={420} color={0xdfefff} />
    </>
  );
}

// ------------------------------------------------------------------ shots (times follow the narration)
const S = [];
const add = (id, t0, t1, Scene, cam, extra = {}) => S.push({ id, t0, t1, Scene, cam, ...extra });
const HOOK = keys([[0, { pos: V(78, 118, 190), target: V(-20, 72, -95), fov: 36 }], [2.1, { pos: V(52, 98, 122), target: V(-26, 66, -100), fov: 36 }, 'zoom']]);
add('hook', 0, 2.1, Bedroom, HOOK, { minSamples: 2 });
add('cal', 2.1, 4.5, Bedroom, whip(keys([[0, { pos: V(150, 168, -40), target: V(136, 162, -160), fov: 34 }], [2.4, { pos: V(142, 164, -78), target: V(136, 162, -160), fov: 34 }, 'zoom']]), { inDur: 0.18, inAng: 30 }),
  { Overlay: ({ u }) => <Tag text="NOV → APR" x={540} y={420} u={u} a={1.3} size={70} /> });
const BEARC = V(0, 40, 0);
add('bear', 4.5, 5.9, Den, whip(keys([[0, { pos: V(150, 66, 122), target: V(30, 38, -40), fov: 42 }], [1.4, { pos: V(130, 58, 104), target: V(30, 38, -40), fov: 40 }, 'zoom']]), { inDur: 0.2, inAng: -34 }),
  { Overlay: ({ u }) => <Label text="BEARS ALREADY DO" y={400} u={u} a={0.1} size={84} />, exposure: 1.35 });
add('heart', 5.9, 8.4, HeartScene, whip(keys([[0, { pos: V(0, 2, 44), target: V(0, 0, 0), fov: 30, near: 1 }], [2.5, { pos: V(4, 0, 34), target: V(0, 0, 0), fov: 30, near: 1 }, 'zoom']]), { inDur: 0.18, inAng: 30 }),
  { Overlay: ({ u, t }) => <ECG u={u} t={t} /> });
add('heart9', 8.4, 11.1, HeartScene, whip(keys([[0, { pos: V(-10, 4, 36), target: V(0, 0, 0), fov: 30, near: 1 }], [2.7, { pos: V(-6, 2, 27), target: V(0, 0, 0), fov: 30, near: 1 }, 'zoom']]), { inDur: 0.16, inAng: -28 }),
  { Overlay: ({ u, t }) => <ECG u={u + 1} t={t} /> });
add('breath', 11.1, 13.4, Den, whip(keys([[0, { pos: V(165, 44, 96), target: V(70, 20, 0), fov: 30 }], [2.3, { pos: V(142, 38, 78), target: V(72, 20, 0), fov: 30 }, 'zoom']]), { inDur: 0.18, inAng: 30 }),
  { exposure: 1.4, opts: { puff: 0.55 }, Overlay: ({ u }) => <Tag text="1 BREATH / MIN" x={540} y={420} u={u} a={0.6} size={70} /> });
add('months', 13.4, 14.5, Den, whip(keys([[0, { pos: V(40, 90, 200), target: V(0, 60, -200), fov: 36 }], [1.1, { pos: V(30, 80, 170), target: V(0, 55, -200), fov: 36 }, 'lin']]), { inDur: 0.16, inAng: -30 }),
  { exposure: 1.3, opts: { drift: (u) => E.io(clamp(u / 1.05)) }, Overlay: ({ u }) => <Label text={`MONTH ${1 + Math.min(6, Math.floor(clamp(u / 1.0) * 7))}`} sub="7 MONTHS ASLEEP" y={400} u={u} a={0} size={110} /> });
add('nofood', 14.5, 16.85, Den, whip(keys([[0, { pos: V(240, 340, 14), target: V(0, 18, 0), fov: 34 }], [2.35, { pos: V(200, 285, 10), target: V(4, 18, 0), fov: 34 }, 'zoom']]), { inDur: 0.18, inAng: 30 }),
  { exposure: 1.4, opts: { drift: () => 1 }, Overlay: ({ u }) => <><Tag text="✕ NO FOOD" x={540} y={360} u={u} a={0.05} size={64} bg="rgba(150,30,30,0.8)" /><Tag text="✕ NO WATER" x={540} y={460} u={u} a={0.72} size={64} bg="rgba(150,30,30,0.8)" /><Tag text="✕ NO PEEING" x={540} y={560} u={u} a={1.36} size={64} bg="rgba(150,30,30,0.8)" /></> });
add('lemur', 16.85, 19.6, Hollow, whip(keys([[0, { pos: V(260, 160, 420), target: V(0, 120, 0), fov: 34 }], [2.75, { pos: V(90, 120, 170), target: V(0, 100, 0), fov: 34 }, 'zoom']]), { inDur: 0.18, inAng: -30 }),
  { Overlay: ({ u }) => <Label text="MADAGASCAR" sub="the first primate found to hibernate" y={400} u={u} a={0.9} size={96} /> });
add('tail', 19.6, 23.1, Hollow, whip(keys([[0, { pos: V(44, 98, 150), target: V(0, 80, 0), fov: 28 }], [3.5, { pos: V(26, 90, 112), target: V(0, 78, 0), fov: 28 }, 'zoom']]), { inDur: 0.16, inAng: 28 }),
  { opts: { torch: [70, 130, 200], torchI: 6 }, Overlay: ({ u, t, shot }) => <><Label text="FAT-TAILED DWARF LEMUR" y={360} u={u} a={0.1} b={1.6} size={62} /><Pin shot={shot} t={t} at={TAIL_AT} text="FAT STORE" u={u} a={1.7} dx={-170} dy={190} size={58} /></> });
add('esa', 23.1, 25.7, Ship, whip(keys([[0, { pos: V(0, 40, 340), target: V(0, -10, -300), fov: 38 }], [2.6, { pos: V(0, 20, 230), target: V(0, -20, -300), fov: 38 }, 'zoom']]), { inDur: 0.2, inAng: -32 }),
  { Overlay: ({ u }) => <Label text="EUROPEAN SPACE AGENCY" sub="studying human hibernation" y={380} u={u} a={0.35} size={70} /> });
add('pods', 25.7, 28.2, Ship, whip(keys([[0, { pos: V(-58, 12, 190), target: V(-96, -52, -150), fov: 34 }], [2.5, { pos: V(-64, 0, 150), target: V(-98, -56, -150), fov: 34 }, 'zoom']]), { inDur: 0.18, inAng: 30 }),
  { Overlay: ({ u }) => <Tag text="NEXT STOP: MARS" x={540} y={420} u={u} a={1.7} size={66} /> });
add('quarter', 28.2, 30.6, Ship, whip(keys([[0, { pos: V(20, 30, 60), target: V(-100, -50, -110), fov: 32 }], [2.4, { pos: V(0, 14, 30), target: V(-100, -54, -110), fov: 32 }, 'zoom']]), { inDur: 0.16, inAng: -28 }),
  { opts: { energy: (u) => E.io(clamp((u - 0.1) / 1.4)) }, Overlay: ({ u }) => <EnergyCard u={u} k={E.io(clamp((u - 0.1) / 1.4))} /> });
// back to the bedroom; ends exactly on the opening frame
const LOOP_D = END - 30.6;
add('loop', 30.6, END, Bedroom, (u, t) => { const k = E.quart(clamp(u / LOOP_D)); const a = HOOK(0); return { ...a, pos: a.pos.clone().add(V(-60 * (1 - k), 50 * (1 - k), -150 * (1 - k))), target: a.target.clone().add(V(20 * (1 - k), 90 * (1 - k), -60 * (1 - k))) }; },
  { minSamples: 2 });

export const Hibernate = makeShort({ key: 'hi', shots: S, load, look: { bloom: 0.35, grain: 0.18, farDof: true } });
