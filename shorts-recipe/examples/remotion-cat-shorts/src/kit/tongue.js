// A cat's tongue, two ways:
//  - addLickTongue / setTongue: a tongue on the rig's jaw bone that slides out of the mouth, curls its tip down and licks
//  - papillaGeo / makeTongueField: the macro view, a patch of wet tongue covered in backward-pointing keratin hooks, each
//    with a hollow scoop at the tip (Noel & Hu 2018, PNAS: about 290 "cavo papillae", rear-facing, scoop-shaped tips that
//    wick saliva), with saliva drops that fill the scoops
import * as THREE from 'three';

const sm = (a, b, x) => { const k = Math.min(1, Math.max(0, (x - a) / (b - a))); return k * k * (3 - 2 * k); };
function rnd(seed) { return () => ((seed = (seed * 16807) % 2147483647) / 2147483647); }

// a tileable texture of the tongue's surface: pink, with small pale hooks pointing to -u (toward the throat)
function tongueTex(size = 512) {
  const cv = document.createElement('canvas'); cv.width = cv.height = size; const g = cv.getContext('2d');
  const bc = document.createElement('canvas'); bc.width = bc.height = size; const bg = bc.getContext('2d');
  g.fillStyle = '#c86f7a'; g.fillRect(0, 0, size, size); bg.fillStyle = '#404040'; bg.fillRect(0, 0, size, size);
  const r = rnd(7);
  for (let i = 0; i < 900; i++) { const x = r() * size, y = r() * size, s = 5 + 5 * r();
    for (const [dx, dy] of [[0, 0], [-size, 0], [size, 0], [0, -size], [0, size]]) {
      const X = x + dx, Y = y + dy;
      g.fillStyle = `rgba(255,${215 + 30 * r()},${210 + 30 * r()},${0.35 + 0.3 * r()})`; g.beginPath(); g.moveTo(X - s, Y - s * 0.45); g.lineTo(X + s * 0.6, Y); g.lineTo(X - s, Y + s * 0.45); g.closePath(); g.fill();
      bg.fillStyle = `rgba(255,255,255,${0.5 + 0.4 * r()})`; bg.beginPath(); bg.moveTo(X - s, Y - s * 0.45); bg.lineTo(X + s * 0.6, Y); bg.lineTo(X - s, Y + s * 0.45); bg.closePath(); bg.fill();
    } }
  const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8;
  const b = new THREE.CanvasTexture(bc); b.wrapS = b.wrapT = THREE.RepeatWrapping;
  return { map: t, bump: b };
}

function fleshTex(size = 1024) {
  const cv = document.createElement('canvas'); cv.width = cv.height = size; const g = cv.getContext('2d');
  g.fillStyle = '#b4505e'; g.fillRect(0, 0, size, size); const r = rnd(19);
  for (let i = 0; i < 2600; i++) { const x = r() * size, y = r() * size, rr = 2 + 10 * r(); const gr = g.createRadialGradient(x, y, 0, x, y, rr);
    const lt = r() < 0.6; gr.addColorStop(0, lt ? 'rgba(235,150,160,0.55)' : 'rgba(110,25,40,0.45)'); gr.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = gr; g.fillRect(x - rr, y - rr, rr * 2, rr * 2); }
  for (let i = 0; i < 60; i++) { g.strokeStyle = 'rgba(90,15,30,0.35)'; g.lineWidth = 1 + 2 * r(); g.beginPath(); let x = r() * size, y = r() * size; g.moveTo(x, y);
    for (let k = 0; k < 6; k++) { x += (r() - 0.5) * 120; y += (r() - 0.5) * 120; g.lineTo(x, y); } g.stroke(); }
  const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(2, 2); t.anisotropy = 8; return t;
}
// ---------------------------------------------------------------- the rig's tongue
// u runs from the base (deep in the mouth) to the tip; the cross-section is a flattened ellipse with a groove on top
export function addLickTongue(cat, { L0 = 3.0, ext = 3.6, W = 1.5, T = 0.36, nu = 56, nv = 22 } = {}) {
  const nose = new THREE.Vector3().fromArray(cat.faceInfo.nose);
  const mouthY = (x) => nose.y - 1.25 - (nose.x - x) * 0.16;
  const base = new THREE.Vector3(nose.x - 3.7, mouthY(nose.x - 3.7) - 0.45, 0);
  const geo = new THREE.BufferGeometry(); const n = (nu + 1) * (nv + 1);
  const pos = new Float32Array(n * 3), uv = new Float32Array(n * 2), idx = [];
  for (let i = 0; i <= nu; i++) for (let j = 0; j <= nv; j++) { const k = i * (nv + 1) + j; uv[k * 2] = i / nu; uv[k * 2 + 1] = j / nv; }
  for (let i = 0; i < nu; i++) for (let j = 0; j < nv; j++) { const a = i * (nv + 1) + j, b = a + nv + 1; idx.push(a, b, a + 1, b, b + 1, a + 1); }
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3)); geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); geo.setIndex(idx);
  const tx = tongueTex();
  const mat = new THREE.MeshPhysicalMaterial({ map: tx.map, bumpMap: tx.bump, bumpScale: 1.2, roughness: 0.42, clearcoat: 0.7, clearcoatRoughness: 0.22, sheen: 0.4, sheenColor: new THREE.Color(0xffc8cc), side: THREE.DoubleSide });
  const mesh = new THREE.Mesh(geo, mat); mesh.castShadow = false; mesh.frustumCulled = false;
  cat.root.updateMatrixWorld(true); cat.root.add(mesh); mesh.position.copy(base); cat.root.updateMatrixWorld(true); cat.jaw.attach(mesh);
  cat.lick = { mesh, geo, L0, ext, W, T, nu, nv, tx };
  if (cat.tongue0) cat.tongue0.visible = false;
  setTongue(cat, { out: 0 });
  return mesh;
}
// out 0..1 (how far it sticks out), curl (tip bends down, + = scoop), lift (the whole tongue pitches up, rad), side (sway, rad)
export function setTongue(cat, { out = 0, curl = 0.3, lift = 0, side = 0, wide = 1 } = {}) {
  const T = cat.lick; if (!T) return; const { geo, L0, ext, W, nu, nv } = T; const P = geo.attributes.position.array;
  const L = L0 + ext * out; const mm = T.mesh.material; if (mm.map) mm.map.repeat.set(L / 0.9, 1); if (mm.bumpMap) mm.bumpMap.repeat.set(L / 0.9, 1);
  let x = 0, y = 0, th = -0.12 + lift; const du = 1 / nu; const cx = [], cy = [], ct = [];
  for (let i = 0; i <= nu; i++) { const u = i / nu; cx.push(x); cy.push(y); ct.push(th);
    th -= (curl * 2.6 * sm(0.45, 1.0, u) + 0.1) * du; x += Math.cos(th) * L * du; y += Math.sin(th) * L * du; }
  for (let i = 0; i <= nu; i++) { const u = i / nu;
    let hw = 0.5 * W * wide * (0.62 + 0.38 * sm(0.0, 0.45, u)); if (u > 0.82) hw *= Math.sqrt(Math.max(0, 1 - ((u - 0.82) / 0.18) ** 2));
    let ht = 0.5 * T.T * (1.0 - 0.45 * u); if (u > 0.9) ht *= Math.sqrt(Math.max(0, 1 - ((u - 0.9) / 0.1) ** 2)) * 0.7 + 0.3;
    const c = Math.cos(ct[i]), s = Math.sin(ct[i]);
    for (let j = 0; j <= nv; j++) { const a = (j / nv) * Math.PI * 2; let ly = Math.sin(a) * ht, lz = Math.cos(a) * hw;
      if (ly > 0) ly -= 0.1 * ht * Math.exp(-((lz / (0.22 * hw + 1e-3)) ** 2));             // the groove along the top
      const k = (i * (nv + 1) + j) * 3; const ox = -s * ly, oy = c * ly;
      const sz = Math.sin(side * u * 1.5);
      P[k] = cx[i] + ox; P[k + 1] = cy[i] + oy; P[k + 2] = lz + sz * u * L * 0.35; } }
  geo.attributes.position.needsUpdate = true; geo.computeVertexNormals(); geo.computeBoundingSphere();
}

// ---------------------------------------------------------------- the macro view
// one papilla, base at the origin: a thick, rose-thorn-like hook that rises and curls back toward -x (the throat), ending in a
// spoon: an open bowl (half an ellipsoid shell) whose hollow faces up and forward
function mergeG(list) {
  let n = 0; list.forEach((g) => (n += g.attributes.position.count));
  const pos = new Float32Array(n * 3), nor = new Float32Array(n * 3), idx = []; let o = 0;
  list.forEach((g) => { const gi = g.index ? g : g; const P = gi.attributes.position, N = gi.attributes.normal;
    pos.set(P.array, o * 3); nor.set(N.array, o * 3); const I = gi.index ? gi.index.array : [...Array(P.count).keys()]; for (const i of I) idx.push(i + o); o += P.count; });
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.BufferAttribute(nor, 3)); g.setIndex(idx); return g;
}
export function papillaGeo({ len = 1, r0 = 0.24, seg = 16, rad = 10, shaft = 0.8, hi = false } = {}) {
  const P0 = new THREE.Vector3(0, 0, 0), P1 = new THREE.Vector3(0.02 * len, 0.62 * len, 0), P2 = new THREE.Vector3(-0.78 * len, 0.74 * len, 0);
  const C = (t) => { const m = 1 - t; return P0.clone().multiplyScalar(m * m).add(P1.clone().multiplyScalar(2 * m * t)).add(P2.clone().multiplyScalar(t * t)); };
  const D = (t) => C(Math.min(1, t + 0.005)).sub(C(Math.max(0, t - 0.005))).normalize();
  const pos = [], idx = []; const side = new THREE.Vector3(0, 0, 1);
  const rAt = (t) => r0 * (0.38 + 0.62 * Math.pow(1 - t, 1.6)) * (1 + 0.9 * Math.max(0, 0.08 - t) / 0.08);
  for (let i = 0; i <= seg; i++) { const t = (i / seg) * shaft; const p = C(t), tg = D(t), nm = new THREE.Vector3().crossVectors(side, tg).normalize(); const r = rAt(t);
    for (let j = 0; j <= rad; j++) { const a = (j / rad) * Math.PI * 2; const off = nm.clone().multiplyScalar(Math.cos(a) * r).add(side.clone().multiplyScalar(Math.sin(a) * r)); pos.push(p.x + off.x, p.y + off.y, p.z + off.z); } }
  for (let i = 0; i < seg; i++) for (let j = 0; j < rad; j++) { const a = i * (rad + 1) + j, b = a + rad + 1; idx.push(a, b, a + 1, b, b + 1, a + 1); }
  const shaftG = new THREE.BufferGeometry(); shaftG.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); shaftG.setIndex(idx); shaftG.computeVertexNormals();
  // the spoon: the lower half of a sphere, scaled into a long bowl along the tip's direction, a little wider than the shaft
  const t1 = shaft, pT = C(t1), tT = D(t1), nT = new THREE.Vector3().crossVectors(side, tT).normalize(); const rT = rAt(t1);
  const bowl = new THREE.SphereGeometry(1, hi ? 28 : 14, hi ? 14 : 7, 0, Math.PI * 2, Math.PI / 2, Math.PI / 2);   // y <= 0: a bowl, open at y = 0
  const inner = bowl.clone(); inner.scale(0.86, 0.8, 0.86); { const I = inner.index.array; for (let i = 0; i < I.length; i += 3) { const tmp = I[i]; inner.index.array[i] = I[i + 1]; inner.index.array[i + 1] = tmp; } } inner.computeVertexNormals();
  const rim = new THREE.TorusGeometry(0.93, 0.05, hi ? 8 : 4, hi ? 40 : 20); rim.rotateX(Math.PI / 2);
  const spoon = mergeG([bowl, inner, rim]);
  // bowl axes: long axis (local x) along the tip direction, open side (local +y) facing the curve's outer normal (up and forward)
  const L = 2.1 * rT, Wd = 1.05 * rT, Dp = 1.05 * rT;
  spoon.scale(L, Dp, Wd); spoon.translate(L * 0.82, 0, 0);
  const up = nT.clone().negate();
  const basis = new THREE.Matrix4().makeBasis(tT, up, new THREE.Vector3().crossVectors(tT, up).normalize());
  spoon.applyMatrix4(basis); spoon.translate(pT.x, pT.y, pT.z);
  const g = mergeG([shaftG, spoon]);
  const cen = new THREE.Vector3(L * 0.82, -0.25 * Dp, 0).applyMatrix4(basis).add(pT);
  g.userData.scoopAt = cen.toArray(); g.userData.scoopUp = up.toArray(); g.userData.scoopR = Math.min(L, Wd) * 0.75;
  return g;
}
export const keratinMat = (trans = 0) => new THREE.MeshPhysicalMaterial({ color: 0xd9bb93, roughness: 0.34, clearcoat: 0.9, clearcoatRoughness: 0.12, transmission: trans, thickness: 0.6, emissive: 0x2a140a, emissiveIntensity: trans ? 0 : 0.6,
  attenuationColor: new THREE.Color(0xc89a6a), attenuationDistance: 1.2, sheen: 0.5, sheenColor: new THREE.Color(0xfff0d8), side: THREE.DoubleSide });
export const salivaMat = (trans = false) => trans ? new THREE.MeshPhysicalMaterial({ color: 0xffffff, roughness: 0.03, transmission: 0.92, thickness: 0.4, ior: 1.34, clearcoat: 1, clearcoatRoughness: 0.02, envMapIntensity: 1.6 })
  : new THREE.MeshPhysicalMaterial({ color: 0xeaf4ff, roughness: 0.02, transparent: true, opacity: 0.55, clearcoat: 1, clearcoatRoughness: 0.02, envMapIntensity: 2.2, specularIntensity: 1 });

// a patch of tongue, w x h (scene units), with n papillae on it in staggered rows; the throat is toward -x
export function makeTongueField({ w = 40, h = 26, n = 290, len = 2.2, seed = 3, flesh = 0xc0606c, pad = [3, 4] } = {}) {
  const grp = new THREE.Group();
  const pg = new THREE.PlaneGeometry(w * pad[0], h * pad[1], Math.round(66 * pad[0]), Math.round(40 * pad[1])); pg.rotateX(-Math.PI / 2);
  const P = pg.attributes.position; const r = rnd(seed);
  const bumps = []; for (let i = 0; i < 700; i++) bumps.push([(r() - 0.5) * w * 3, (r() - 0.5) * h * 4, 0.35 + 0.6 * r(), 0.1 + 0.15 * r()]);
  const surfY = (x, z) => { let y = -0.0025 * (z * z) + 0.25 * Math.sin(x * 0.35 + z * 0.2) * Math.sin(z * 0.41); for (const [bx, bz, br, bh] of bumps) { const d2 = ((x - bx) ** 2 + (z - bz) ** 2) / (br * br); if (d2 < 9) y += bh * Math.exp(-d2); } return y; };
  for (let i = 0; i < P.count; i++) P.setY(i, surfY(P.getX(i), P.getZ(i)));
  pg.computeVertexNormals();
  const tx = tongueTex(); tx.map.repeat.set(6, 4); tx.bump.repeat.set(6, 4);
  const flesh_m = new THREE.MeshPhysicalMaterial({ map: fleshTex(), color: 0xffffff, roughness: 0.3, clearcoat: 1, clearcoatRoughness: 0.08, sheen: 0.6, sheenColor: new THREE.Color(0xff9aa8), bumpMap: tx.bump, bumpScale: 0.6 });
  const surf = new THREE.Mesh(pg, flesh_m); surf.receiveShadow = true; grp.add(surf);
  const g = papillaGeo({ len }); const km = keratinMat();
  const im = new THREE.InstancedMesh(g, km, n); im.castShadow = true; im.receiveShadow = true;
  const drops = new THREE.InstancedMesh(new THREE.SphereGeometry(1, 16, 12), salivaMat(), n);
  const items = [];
  const cols = Math.round(Math.sqrt(n * w / h)), rows = Math.ceil(n / cols);
  const M = new THREE.Matrix4(), q = new THREE.Quaternion(), s = new THREE.Vector3(), up = new THREE.Vector3(0, 1, 0);
  for (let k = 0; k < n; k++) { const c = k % cols, ro = Math.floor(k / cols);
    const x = ((c + 0.5 + (ro % 2) * 0.5) / cols - 0.5) * w + (r() - 0.5) * 0.8 * w / cols, z = ((ro + 0.5) / rows - 0.5) * h + (r() - 0.5) * 0.8 * h / rows;
    const y = surfY(x, z) - 0.08; const sc = 0.7 + 0.5 * r(); const yaw = (r() - 0.5) * 0.6 + 0.03 * z;
    items.push({ x, y, z, sc, yaw, ph: r() * 6.28 }); }
  const tip = new THREE.Vector3().fromArray(g.userData.scoopAt);
  const setAll = ({ fill = 0, bend = 0, sway = 0, t = 0 } = {}) => {
    items.forEach((it, k) => { q.setFromEuler(new THREE.Euler(0, it.yaw, 0.32 + bend * 0.9 + sway * Math.sin(t * 3 + it.ph) * 0.05, 'YXZ')); s.setScalar(it.sc);
      M.compose(new THREE.Vector3(it.x, it.y, it.z), q, s); im.setMatrixAt(k, M);
      const d = tip.clone().multiplyScalar(it.sc).applyQuaternion(q).add(new THREE.Vector3(it.x, it.y, it.z));
      const f = Math.min(1, Math.max(0, fill * 1.4 - (it.x / w + 0.5) * 0.4));
      M.compose(d, q, new THREE.Vector3(1.25, 0.7, 1).multiplyScalar(0.001 + f * g.userData.scoopR * it.sc)); drops.setMatrixAt(k, M); });
    im.instanceMatrix.needsUpdate = true; drops.instanceMatrix.needsUpdate = true; };
  setAll({});
  grp.add(im); grp.add(drops);
  return { grp, surf, papillae: im, drops, items, set: setAll, surfY, geo: g };
}
