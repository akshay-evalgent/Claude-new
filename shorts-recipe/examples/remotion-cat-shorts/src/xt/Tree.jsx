// #46 "Why cats attack Christmas trees". Vets: curious cats treat new shiny things as toys, and small moving things at paw
// height set off the hunting sequence (crouch, wiggle, pounce); cats climb because they feel safe up high and the tree is the
// tallest perch in the room; swallowed tinsel can act as a linear foreign body and cut through the intestine (PetMD); tree
// water can hold fertilizers, pine oils and bacteria, and the tree should be secured so it can't fall (VCA Hospitals).
// Models: a scanned fir sapling, a sofa, an armchair, a side table and a wicker basket (Poly Haven, CC0); the rigged real cat
// "Fripouille" and a cat skull (CC BY, via Sketchfab/Objaverse). Decorations are built here (src/xm/deco.js). Units: cm.
import { useMemo, useLayoutEffect } from 'react';
import { useThree } from '@react-three/fiber';
import { Environment } from '@react-three/drei';
import * as THREE from 'three';
import { makeShort, useTick } from '../engine/Stage.jsx';
import { keys, whip } from '../engine/cam.js';
import { Tag, Label, Pin, project } from '../engine/ui.jsx';
import { V, E, clamp, lerp, rng, loadHDR, loadACG, loadTex, pbrMat, gltfL, asset, makeRealCat, poseCat } from '../kit/kit.js';
import { loadModel, DOT } from '../n3/common.jsx';
import { treeShell, spread, makeBauble, BAUBLE_COLS, swing, makeLights, makeHalos, makeTinsel, makeStar, makeGift } from '../xm/deco.js';

export const XT_FRAMES = 968; const END = XT_FRAMES / 30;
const STAND_H = 22;         // the tree stand
const CAT0 = V(10, 0, 128);   // the cat, crouched in front of the tree, facing it (-z)
const YAW0 = Math.PI / 2;
let HERO = V(0, 60, 40);    // the hook of the bauble the cat goes for (found on the real twigs at load)
let TOP = V(0, 200, 0);     // the tree's top
let HEAD0 = V(10, 27, 104);   // the cat's head in the hook pose
let TINSEL0 = V(20, 70, 40);
let EYE0 = V(10, 25, 102);
const TIN_LOOK = V(0, 0, 0);   // between the cat's eyes in the hook pose

// ------------------------------------------------------------------ the tree
async function loadFir() {
  // A cut Christmas tree is far denser than one wild sapling, so the three scanned variants are nested on one trunk,
  // turned and scaled so their branches interleave into a full cone.
  const g = await gltfL.loadAsync(asset('ph/fir_sapling_medium/fir_sapling_medium_1k.gltf'));
  const nodes = []; g.scene.traverse((o) => { if (/^fir_sapling_medium_[abc]_LOD0$/.test(o.name)) nodes.push(o); });
  const root = new THREE.Group(); const v = new THREE.Vector3();
  const VAR = { a: [1.0, 0.0, 1.0], b: [0.93, 2.2, 1.12], c: [0.86, 4.1, 1.18] };   // [height scale, turn, width scale]
  for (const node of nodes) {
    const key = node.name.split('_')[3]; const [hs, rot, ws] = VAR[key];
    node.parent.remove(node); node.position.set(0, 0, 0); node.updateMatrixWorld(true);
    const b = new THREE.Box3().setFromObject(node); let sx = 0, sz = 0, n = 0;
    node.traverse((o) => { if (!o.isMesh) return; const P = o.geometry.attributes.position; for (let i = 0; i < P.count; i += 7) { v.fromBufferAttribute(P, i).applyMatrix4(o.matrixWorld); if (v.y < b.min.y + 0.05 * (b.max.y - b.min.y)) { sx += v.x; sz += v.z; n++; } } });
    const k = 186 * hs / (b.max.y - b.min.y);
    const holder = new THREE.Group(); const inner = new THREE.Group(); inner.add(node); node.position.set(-sx / n, -b.min.y, -sz / n);
    holder.add(inner); holder.scale.set(k * ws, k, k * ws); holder.rotation.y = rot; root.add(holder);
  }
  root.position.set(0, STAND_H - 6, 0); root.updateMatrixWorld(true);
  // the needles are alpha-cut cards: Poly Haven ships their cut-out as a separate alpha map (the glTF's JPG colour has none)
  const T = 'ph/fir_sapling_medium/textures/fir_sapling_medium_twigs_';
  const [alpha, diff, nor] = await Promise.all([loadTex(T + 'alpha_2k.jpg', false), loadTex(T + 'diff_2k.jpg'), loadTex(T + 'nor_gl_2k.jpg', false)]);
  for (const t of [alpha, diff, nor]) { t.flipY = false; t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping; t.needsUpdate = true; }
  root.traverse((o) => { if (!o.isMesh) return; o.castShadow = o.receiveShadow = true; for (const m of [].concat(o.material)) {
    m.side = THREE.DoubleSide; m.metalness = 0; m.envMapIntensity = 0.7;
    if (/twigs/.test(m.name)) { m.map = diff; m.normalMap = nor; m.alphaMap = alpha; m.alphaTest = 0.42; m.transparent = false; m.depthWrite = true; m.color.setRGB(1.55, 1.8, 1.5); m.roughness = 0.55; }
    else { m.color.multiply(new THREE.Color(/dead/.test(m.name) ? 0x6a5a4a : 0x9a8a78)); m.roughness = 0.85; }
    m.needsUpdate = true; } });
  return root;
}

async function load() {
  const [lounge, snowy] = await Promise.all(['wooden_lounge_4k.hdr', 'snowy_forest_path_01_2k.hdr'].map(loadHDR));
  const [floor, plaster, felt] = await Promise.all(['WoodFloor043', 'Plaster001', 'Fabric061'].map(loadACG));
  const fir = await loadFir();
  const shell = treeShell(fir, { keep: 0.7, step: 2 });
  TOP = V(shell.c.x, shell.y1, shell.c.z);
  // decorations on the real twigs
  const front = (p) => p.z - shell.c.z;
  const baubPts = spread(shell.outer, 52, 15, 11, (p) => p.y > STAND_H + 30 && p.y < shell.y1 - 22 && Math.hypot(p.x - shell.c.x, p.z - shell.c.z) > 0.86 * shell.env(p.y));
  // the hero: paw height, on the side facing the room
  let hero = null, best = -1e9; for (const p of shell.outer) { if (p.y < 56 || p.y > 68) continue; const s = front(p) - 2 * Math.abs(p.x - shell.c.x - 6); if (s > best) { best = s; hero = p; } }
  HERO = hero.clone().add(V(0, 0, 2));
  const baubles = baubPts.filter((p) => p.distanceTo(HERO) > 16).map((p, i) => { const [c, m, r] = BAUBLE_COLS[i % BAUBLE_COLS.length]; const b = makeBauble({ r: 3.4 + (i % 3) * 0.7, col: c, metal: m, rough: r, matte: i % 7 === 3 }); b.position.copy(p); b.userData.seed = i; return b; });
  const heroB = makeBauble({ r: 4.2, col: 0x8a0d12, metal: 0.9, rough: 0.08 }); heroB.position.copy(HERO);
  const lightPts = spread(shell.outer, 340, 5.2, 5, (p) => p.y > STAND_H + 8 && p.y < shell.y1 - 6);
  const lights = makeLights(lightPts.map((p) => p.clone().add(V(p.x - shell.c.x, 0, p.z - shell.c.z).normalize().multiplyScalar(0.6))));
  const halos = makeHalos(lights.userData.points);
  const tinAnch = spread(shell.outer, 22, 22, 8, (p) => p.y > STAND_H + 20 && p.y < shell.y1 - 30);
  const tinsel = makeTinsel(tinAnch, { len: 15, w: 0.2, per: 5 });
  { let bt = null, bs = -1e9; for (const p of shell.outer) { if (p.y < 40 || p.y > 50) continue; const sc = front(p) - Math.abs(p.x - shell.c.x - 30); if (sc > bs) { bs = sc; bt = p; } } TINSEL0 = bt.clone(); }
  const tinselHero = makeTinsel([0, 1, 2, 3, 4, 5].map((i) => TINSEL0.clone().add(V(Math.cos(i) * 5, (i % 3) * 1.5, Math.sin(i * 2) * 4))), { len: 22, w: 0.3, per: 9, seed: 5 });
  const star = makeStar(); star.position.set(shell.c.x, shell.y1 + 6, shell.c.z);
  // presents on a velvet tree skirt
  const gifts = new THREE.Group();
  [[{ w: 34, h: 22, d: 28, paper: 'red', ribbon: 0xd9b25a }, -44, 50, 0.3], [{ w: 26, h: 30, d: 26, paper: 'plaid', ribbon: 0xb0141c }, -26, 74, -0.4], [{ w: 44, h: 14, d: 30, paper: 'kraft', ribbon: 0xf2ece2 }, -72, 34, 0.05],
   [{ w: 22, h: 18, d: 22, paper: 'gold', ribbon: 0x8a0d12, shiny: true }, 54, -6, 0.9], [{ w: 30, h: 24, d: 30, paper: 'stripe', ribbon: 0x14432c }, -58, -4, -0.7], [{ w: 18, h: 12, d: 18, paper: 'red', ribbon: 0xf2ece2, seed: 4 }, 44, -44, 0.6]]
    .forEach(([o, x, z, ry], i) => { const g = makeGift({ ...o, seed: o.seed ?? i + 1 }); g.position.set(shell.c.x + x, 0.8, shell.c.z + z); g.rotation.y = ry; gifts.add(g); });
  const cat = await makeRealCat({ furOpts: { shells: 16 } });
  poseCat(cat, catHook(0)); cat.root.updateMatrixWorld(true); HEAD0 = cat.head.getWorldPosition(V(0, 0, 0));
  { const es = []; cat.head.traverse((x) => { if (x.isMesh && x.material?.map === cat.eye.tex) es.push(x.getWorldPosition(V(0, 0, 0))); }); if (es.length) EYE0 = es.reduce((a, b) => a.add(b), V(0, 0, 0)).multiplyScalar(1 / es.length); }
  const xcat = await makeRealCat({ fur: false });
  const skull = await loadModel('fx/skull_risd.glb', { len: 9.2 });
  const furn = {};
  for (const [k, f, len] of [['sofa', 'ph/sofa_02/sofa_02_1k.gltf', 181], ['arm', 'ph/ArmChair_01/ArmChair_01_1k.gltf', 95], ['side', 'ph/side_table_01/side_table_01_1k.gltf', 55], ['basket', 'ph/wicker_basket_01/wicker_basket_01_1k.gltf', 42]])
    furn[k] = await loadModel(f, { len });
  console.log('INFO tree', JSON.stringify({ eye: EYE0.toArray().map(Math.round), head: HEAD0.toArray().map(Math.round), top: TOP.toArray().map(Math.round), hero: HERO.toArray().map(Math.round), env60: Math.round(shell.env(60)), env120: Math.round(shell.env(120)), lights: lightPts.length, baubles: baubles.length }));
  return { lounge, snowy, floor, plaster, felt, fir, shell, baubles, heroB, lights, halos, tinsel, tinselHero, star, gifts, cat, xcat, skull, furn };
}

// ------------------------------------------------------------------ the cat's poses
const tailOf = (t, k = 1) => ({ up: 0.1, curl: 0.35, tip: 0.9 + 0.3 * Math.sin(t * 7), sway: 0.25 * k, phase: t * 2.2 });
function catHook(t, { pupil = 0.35 } = {}) { return { pos: CAT0, yaw: YAW0, height: -5, pitch: 0.06, look: HERO, lookK: 0.9, tail: tailOf(t), pupil }; }

// ------------------------------------------------------------------ sets
function Backdrop({ map, I = 1, rot = 0 }) {
  const { scene } = useThree();
  useLayoutEffect(() => { scene.background = map; scene.backgroundIntensity = I; scene.backgroundRotation.set(0, rot, 0); return () => { scene.background = null; }; }, [map, I, rot]);
  return null;
}
// the room: wood floor, plaster walls (a window in the back wall), skirting boards
function makeRoom(A) {
  const g = new THREE.Group();
  const fl = new THREE.Mesh(new THREE.PlaneGeometry(900, 900), pbrMat(A.floor, { rep: [5, 5], color: 0xd2b59a })); fl.rotation.x = -Math.PI / 2; fl.receiveShadow = true; g.add(fl);
  const wallM = pbrMat(A.plaster, { rep: [3, 2], color: 0xd9cbb7, rough: 1 });
  const BZ = -110, WX0 = 92, WX1 = 212, WY0 = 78, WY1 = 228, LX = -190;
  const sh = new THREE.Shape([V(-200, 0), V(500, 0), V(500, 300), V(-200, 300)].map((p) => new THREE.Vector2(p.x, p.y)));
  sh.holes.push(new THREE.Path([new THREE.Vector2(WX0, WY0), new THREE.Vector2(WX1, WY0), new THREE.Vector2(WX1, WY1), new THREE.Vector2(WX0, WY1)]));
  const back = new THREE.Mesh(new THREE.ShapeGeometry(sh), wallM); back.position.z = BZ; back.castShadow = back.receiveShadow = true; g.add(back);
  // a thick wall behind (so the opening has a reveal and blocks light except through the window)
  const backO = back.clone(); backO.position.z = BZ - 18; backO.material = new THREE.MeshStandardMaterial({ color: 0x777777, side: THREE.DoubleSide }); g.add(backO);
  for (const [w, h, x, y, z] of [[WX1 - WX0, 2, (WX0 + WX1) / 2, WY0, BZ - 9], [WX1 - WX0, 2, (WX0 + WX1) / 2, WY1, BZ - 9], [2, WY1 - WY0, WX0, (WY0 + WY1) / 2, BZ - 9], [2, WY1 - WY0, WX1, (WY0 + WY1) / 2, BZ - 9]]) {
    const r = new THREE.Mesh(new THREE.BoxGeometry(w || 2, h || 2, 18), wallM); r.position.set(x, y, z); r.castShadow = r.receiveShadow = true; g.add(r); }
  const left = new THREE.Mesh(new THREE.PlaneGeometry(900, 300), wallM); left.rotation.y = Math.PI / 2; left.position.set(LX, 150, 300); left.receiveShadow = true; g.add(left);
  // window: white painted frame, muntins, a sill, and dark night glass
  const wood = new THREE.MeshStandardMaterial({ color: 0xf2efe8, roughness: 0.45 });
  const bar = (w, h, d, x, y, z) => { const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), wood); m.position.set(x, y, z); m.castShadow = m.receiveShadow = true; g.add(m); };
  const cx = (WX0 + WX1) / 2, cy = (WY0 + WY1) / 2, W = WX1 - WX0, H = WY1 - WY0, z = BZ - 12;
  bar(W + 12, 7, 6, cx, WY1 + 1, z); bar(W + 12, 7, 6, cx, WY0 - 1, z); bar(7, H, 6, WX0 - 1, cy, z); bar(7, H, 6, WX1 + 1, cy, z);
  bar(3.5, H, 4, cx, cy, z); bar(W, 3.5, 4, cx, cy + H / 6, z); bar(W, 3.5, 4, cx, cy - H / 4, z);
  bar(W + 26, 3, 22, cx, WY0 - 4, BZ + 2);
  const glass = new THREE.Mesh(new THREE.PlaneGeometry(W, H), new THREE.MeshPhysicalMaterial({ color: 0x9fb4c8, roughness: 0.04, metalness: 0, transparent: true, opacity: 0.12, envMapIntensity: 0.8 })); glass.position.set(cx, cy, z - 1); g.add(glass);
  // curtains: heavy linen with deep folds, either side of the window
  const cm = pbrMat(A.felt, { rep: [1.5, 3], color: 0x6e2a24, rough: 1 }); cm.side = THREE.DoubleSide;
  for (const sx of [-1, 1]) { const cg = new THREE.PlaneGeometry(46, 250, 46, 1); const P = cg.attributes.position; for (let i = 0; i < P.count; i++) { const x = P.getX(i); P.setZ(i, 3.2 * Math.sin(x * 0.55) + 1.2 * Math.sin(x * 1.3 + 1)); } cg.computeVertexNormals();
    const cu = new THREE.Mesh(cg, cm); cu.position.set(cx + sx * (W / 2 + 26), 130, BZ + 6); cu.castShadow = cu.receiveShadow = true; g.add(cu); }
  const rod = new THREE.Mesh(new THREE.CylinderGeometry(1.2, 1.2, W + 130, 12), new THREE.MeshStandardMaterial({ color: 0x3a2c20, metalness: 0.6, roughness: 0.4 })); rod.rotation.z = Math.PI / 2; rod.position.set(cx, 256, BZ + 6); g.add(rod);
  // skirting
  const sk = new THREE.Mesh(new THREE.BoxGeometry(700, 12, 2), wood); sk.position.set(150, 6, BZ + 1); g.add(sk);
  const sk2 = new THREE.Mesh(new THREE.BoxGeometry(2, 12, 900), wood); sk2.position.set(LX + 1, 6, 300); g.add(sk2);
  // a wall hook and the cord that anchors the tree (shown in the 'anchor' shot)
  const hook = new THREE.Mesh(new THREE.TorusGeometry(1.4, 0.35, 8, 20), new THREE.MeshStandardMaterial({ color: 0xc0c0c0, metalness: 1, roughness: 0.3 })); hook.position.set(-30, 158, BZ + 1.5); g.add(hook);
  g.userData.hookAt = V(-30, 157, BZ + 2);
  return g;
}
// tree stand: a red enamel bowl with water, and a velvet skirt
function makeStand(A, c) {
  const g = new THREE.Group();
  const enamel = new THREE.MeshPhysicalMaterial({ color: 0x7a1115, roughness: 0.3, clearcoat: 0.8, metalness: 0.2 });
  const bowl = new THREE.Mesh(new THREE.CylinderGeometry(20, 16, STAND_H, 48, 1, true), enamel); bowl.position.set(c.x, STAND_H / 2, c.z); bowl.castShadow = true; g.add(bowl);
  const rim = new THREE.Mesh(new THREE.TorusGeometry(20, 0.8, 10, 48), enamel); rim.rotation.x = Math.PI / 2; rim.position.set(c.x, STAND_H, c.z); g.add(rim);
  const water = new THREE.Mesh(new THREE.CircleGeometry(19.4, 48), new THREE.MeshPhysicalMaterial({ color: 0x3a3524, roughness: 0.03, metalness: 0.1, clearcoat: 1, envMapIntensity: 1.2 }));
  water.rotation.x = -Math.PI / 2; water.position.set(c.x, STAND_H - 3, c.z); g.add(water);
  const trunk = new THREE.Mesh(new THREE.CylinderGeometry(3.2, 3.6, 30, 16), new THREE.MeshStandardMaterial({ color: 0x5a4030, roughness: 0.9 })); trunk.position.set(c.x, STAND_H + 4, c.z); g.add(trunk);
  const skirt = new THREE.Mesh(new THREE.RingGeometry(21, 78, 64, 2), pbrMat(A.felt, { rep: [3, 3], color: 0xa01820, rough: 1 })); skirt.rotation.x = -Math.PI / 2; skirt.position.set(c.x, 0.5, c.z); skirt.receiveShadow = true; g.add(skirt);
  g.userData.water = V(c.x, STAND_H - 3, c.z);
  return g;
}
// glass shards: pieces of the bauble's shell, thrown out on impact and sliding to a stop
function makeShards(mat, at, n = 26, seed = 9) {
  const r = rng(seed); const g = new THREE.Group(); const D = [];
  for (let i = 0; i < n; i++) { const p0 = r() * Math.PI, t0 = r() * Math.PI * 2; const geo = new THREE.SphereGeometry(4.2, 4, 3, t0, 0.5 + r() * 0.6, p0, 0.4 + r() * 0.5);
    const m = new THREE.Mesh(geo, mat); m.castShadow = true; g.add(m); const a = r() * 6.28, s = 60 + r() * 160;
    D.push({ m, v: V(Math.cos(a) * s, 80 + r() * 170, Math.sin(a) * s), w: V(r() * 20 - 10, r() * 20 - 10, r() * 20 - 10) }); }
  g.userData.set = (u) => { D.forEach(({ m, v, w }) => { const tt = Math.max(0, u); const tFloor = (v.y + Math.sqrt(v.y * v.y + 2 * 981 * 4)) / 981; const ta = Math.min(tt, tFloor);
    const slide = Math.max(0, tt - tFloor); const k = 1 - Math.exp(-4 * slide);
    m.position.set(at.x + v.x * ta + v.x * 0.18 * k, Math.max(0.4, at.y + v.y * ta - 490 * ta * ta), at.z + v.z * ta + v.z * 0.18 * k);
    m.rotation.set(w.x * ta, w.y * ta, w.z * ta); m.visible = u >= 0; }); };
  return g;
}

function LivingRoom({ A, shot }) {
  const o = shot.opts || {};
  const S = useMemo(() => {
    const room = makeRoom(A), stand = makeStand(A, A.shell.c);
    const heroMat = A.heroB.userData.mat; const shards = makeShards(heroMat, V(HERO.x, 4, HERO.z + 6));
    const strand = new THREE.Mesh(new THREE.BoxGeometry(0.3, 1, 0.04), new THREE.MeshStandardMaterial({ color: 0xe8e8ee, metalness: 1, roughness: 0.15, side: THREE.DoubleSide }));
    const cord = new THREE.Mesh(new THREE.CylinderGeometry(0.3, 0.3, 1, 6), new THREE.MeshStandardMaterial({ color: 0xf2eee4, roughness: 0.6 }));
    const motes = (() => { const r = rng(4); const pts = []; for (let i = 0; i < 260; i++) pts.push(V(80 + r() * 160, 10 + r() * 220, -100 + r() * 220)); const geo = new THREE.BufferGeometry().setFromPoints(pts);
      return new THREE.Points(geo, new THREE.PointsMaterial({ size: 0.45, map: DOT, transparent: true, opacity: 0.5, depthWrite: false, color: 0xc8d6ff, blending: THREE.AdditiveBlending })); })();
    return { room, stand, shards, cord, strand, motes, motes0: motes.geometry.attributes.position.array.slice() };
  }, []);
  useTick((t) => {
    const u = t - shot.t0;
    A.baubles.forEach((b) => { const s = b.userData.seed; b.rotation.set(swing(t, 0, 0, { seed: s }), 0, swing(t, 0, 0, { seed: s + 3 })); });
    // the hero bauble
    const h = o.hero ? o.hero(u, t) : { a: 0 };
    const hb = A.heroB; hb.visible = !h.gone;
    if (h.fall != null) { const f = Math.max(0, h.fall); hb.position.set(HERO.x + 30 * f, Math.max(4.6, HERO.y - 490 * f * f), HERO.z + 70 * f); hb.rotation.set(5 * f, 0, 3 * f); }
    else { hb.position.copy(HERO); hb.rotation.set(h.a || swing(t, 0, 0, { seed: 77 }), 0, (h.az || 0)); }
    S.shards.visible = h.shatter != null; if (h.shatter != null) S.shards.userData.set(h.shatter);
    A.tinsel.userData.set(t, o.wind ? o.wind(u) : 0.2); A.tinselHero.visible = !!o.tinselHero; if (o.tinselHero) A.tinselHero.userData.set(t, 1.2);
    if (o.cat) { const P = o.cat(u, t); A.cat.root.visible = !P.hide; if (!P.hide) poseCat(A.cat, P); }
    else A.cat.root.visible = false;
    S.strand.visible = !!o.strand && A.cat.root.visible; if (S.strand.visible) { const hd = A.cat.head.getWorldPosition(V(0, 0, 0)); const lk = o.strand.look.clone().sub(hd).normalize(); const mouth = hd.addScaledVector(lk, 6.5).add(V(0, -2.2, 0));
      const a = TINSEL0.clone().add(V(0, -1, 0)); const d = mouth.clone().sub(a); S.strand.position.copy(a).add(mouth).multiplyScalar(0.5); S.strand.scale.set(1, d.length(), 1); S.strand.quaternion.setFromUnitVectors(V(0, 1, 0), d.normalize()); }
    // the tree trembles while the cat climbs
    const sh = o.shake ? o.shake(u) : 0; A.fir.rotation.set(0.012 * sh * Math.sin(t * 23), 0, 0.012 * sh * Math.sin(t * 19 + 1));
    // the cord to the wall hook
    S.cord.visible = !!o.cord; if (o.cord) { const a = S.room.userData.hookAt, b = V(A.shell.c.x, 150, A.shell.c.z); const d = b.clone().sub(a); S.cord.position.copy(a).add(b).multiplyScalar(0.5); S.cord.scale.set(1, d.length(), 1); S.cord.quaternion.setFromUnitVectors(V(0, 1, 0), d.normalize()); }
    const M = S.motes.geometry.attributes.position.array; for (let i = 0; i < M.length; i += 3) { M[i] = S.motes0[i] + 6 * Math.sin(0.3 * t + i); M[i + 1] = S.motes0[i + 1] + 4 * Math.sin(0.2 * t + i * 0.7); } S.motes.geometry.attributes.position.needsUpdate = true;
  });
  const c = A.shell.c;
  return (
    <>
      <Environment map={A.lounge} environmentIntensity={o.env ?? 0.22} environmentRotation={[0, 1.2, 0]} />
      <Backdrop map={A.snowy} I={0.09} rot={0.6} />
      <fogExp2 attach="fog" args={[0x0d0d14, o.fog ?? 0.0007]} />
      <primitive object={S.room} />
      <primitive object={S.stand} />
      <primitive object={A.fir} />
      {A.baubles.map((b, i) => <primitive key={i} object={b} />)}
      <primitive object={A.heroB} />
      <primitive object={S.shards} />
      <primitive object={A.lights} />
      <primitive object={A.halos} />
      <primitive object={A.tinsel} />
      <primitive object={A.tinselHero} />
      <primitive object={S.strand} />
      <primitive object={A.star} />
      <primitive object={A.gifts} />
      <primitive object={A.cat.root} />
      <primitive object={S.cord} />
      <primitive object={S.motes} />
      <primitive object={A.furn.sofa} position={[250, 0, 190]} rotation-y={-Math.PI / 2 - 0.25} />
      <primitive object={A.furn.arm} position={[205, 0, -35]} rotation-y={-0.75} />
      <primitive object={A.furn.side} position={[-150, 0, -50]} />
      <primitive object={A.furn.basket} position={[-110, 0, -70]} rotation-y={0.4} />
      {/* the tree's own light: warm, from inside the branches */}
      {[[0, 45, 26], [12, 85, 24], [-10, 125, 18], [4, 165, 12]].map(([x, y, r], i) => <pointLight key={i} position={[c.x + x, y, c.z + r]} color={0xffa24a} intensity={o.treeI ?? 2600} decay={2} castShadow={i === 1} shadow-mapSize={[1024, 1024]} shadow-bias={-0.002} />)}
      {/* a reading lamp by the armchair */}
      <pointLight position={[-150, 135, -50]} color={0xffb46e} intensity={o.lampI ?? 9000} decay={2} />
      <mesh position={[-150, 128, -50]}><cylinderGeometry args={[14, 19, 22, 32, 1, true]} /><meshStandardMaterial color={0xfff0d8} emissive={0xffc58a} emissiveIntensity={1.6} side={THREE.DoubleSide} /></mesh>
      <mesh position={[-150, 62, -50]}><cylinderGeometry args={[0.9, 0.9, 120, 8]} /><meshStandardMaterial color={0x2a2622} metalness={0.8} roughness={0.4} /></mesh>
      {/* moonlight through the window */}
      <directionalLight castShadow position={[520, 420, -720]} intensity={o.moonI ?? 1.1} color={0x8fb0ff} shadow-mapSize={[2048, 2048]} shadow-bias={-0.0004} shadow-normalBias={0.5}
        shadow-camera-left={-420} shadow-camera-right={420} shadow-camera-top={420} shadow-camera-bottom={-420} shadow-camera-far={2500} />
      <ambientLight intensity={0.02} color={0x9aa8c8} />
    </>
  );
}

// ------------------------------------------------------------------ the X-ray: what swallowed tinsel does
const XRAY = (col = [0.55, 0.85, 1.0], base = 0.03, gain = 0.6) => { const m = new THREE.MeshStandardMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending });
  m.onBeforeCompile = (sh) => { sh.fragmentShader = sh.fragmentShader.replace('#include <dithering_fragment>', `float fr = pow(1.0 - abs(dot(normalize(normal), normalize(vViewPosition))), 2.2);
    gl_FragColor = vec4(vec3(${col.join(',')}) * (${base.toFixed(2)} + ${gain.toFixed(2)} * fr), 1.0);`); }; return m; };
function XRayCat({ A, shot }) {
  const o = shot.opts || {};
  const S = useMemo(() => {
    const cat = A.xcat; cat.R.meshes.forEach((m) => { m.material = XRAY(); }); if (cat.face) cat.face.visible = false;
    cat.root.traverse((x) => { if (x.isMesh && !cat.R.meshes.includes(x)) x.visible = false; });
    poseCat(cat, { pos: V(0, 0, 0), yaw: 0, height: -1, tail: { up: 0.2, curl: 0.4, tip: 0.6 } }); cat.root.updateMatrixWorld(true);
    const P = (b) => b.getWorldPosition(V(0, 0, 0));
    const bones = new THREE.Group(); const boneM = XRAY([0.85, 0.95, 1.0], 0.1, 0.55);
    const rod = (a, b, r) => { const d = b.clone().sub(a); const m = new THREE.Mesh(new THREE.CylinderGeometry(r, r * 0.85, d.length(), 10), boneM); m.position.copy(a).add(b).multiplyScalar(0.5); m.quaternion.setFromUnitVectors(V(0, 1, 0), d.normalize()); bones.add(m); };
    const spine = [cat.pel, cat.spine, cat.che, cat.neck].map(P); for (let i = 0; i < spine.length - 1; i++) { const a = spine[i], b = spine[i + 1]; for (let k = 0; k < 5; k++) { const p = a.clone().lerp(b, k / 5); const v = new THREE.Mesh(new THREE.SphereGeometry(0.75, 10, 8), boneM); v.position.copy(p); v.scale.set(1.2, 0.9, 0.9); bones.add(v); } }
    for (const L of cat.legs) { const js = L.b.map(P); for (let i = 0; i < js.length - 1; i++) rod(js[i], js[i + 1], 0.7); }
    cat.tail.map(P).forEach((p, i, arr) => { if (i) rod(arr[i - 1], p, 0.45); });
    const sk = A.skull.clone(); sk.traverse((x) => { if (x.isMesh) x.material = boneM; }); const hp = P(cat.head); sk.position.copy(hp).add(V(4.5, -2.5, 0)); sk.rotation.y = -Math.PI / 2; bones.add(sk);
    // the gut: a loose coil in the belly, and the tinsel thread inside it
    const a = P(cat.che).add(V(-3, -6, 0)), b = P(cat.pel).add(V(4, -4, 0)); const pts = [];
    for (let i = 0; i <= 90; i++) { const k = i / 90; const p = a.clone().lerp(b, k); p.y -= 2.6 + 1.6 * Math.sin(k * Math.PI); p.z += 1.9 * Math.sin(k * 8 * Math.PI); p.y += 1.1 * Math.cos(k * 8 * Math.PI); pts.push(p); }
    const curve = new THREE.CatmullRomCurve3(pts);
    const gut = new THREE.Mesh(new THREE.TubeGeometry(curve, 240, 0.75, 12, false), XRAY([1.0, 0.6, 0.65], 0.05, 0.7));
    const thread = new THREE.Mesh(new THREE.TubeGeometry(curve, 240, 0.16, 6, false), new THREE.MeshBasicMaterial({ color: new THREE.Color(2.4, 2.4, 2.6), toneMapped: false }));
    thread.geometry.setDrawRange(0, 0);
    const hurt = new THREE.Mesh(new THREE.SphereGeometry(2.2, 16, 12), new THREE.MeshBasicMaterial({ color: new THREE.Color(3, 0.25, 0.2), transparent: true, opacity: 0.0, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false }));
    hurt.position.copy(curve.getPoint(0.62));
    return { bones, gut, thread, hurt, curve };
  }, []);
  useTick((t) => { const u = t - shot.t0; const k = o.thread ? o.thread(u) : 1; const n = S.thread.geometry.index.count; S.thread.geometry.setDrawRange(0, Math.floor(n * k) - (Math.floor(n * k) % 3));
    S.hurt.material.opacity = o.hurt ? o.hurt(u) * (0.55 + 0.45 * Math.sin(t * 14)) : 0; });
  return (
    <>
      <color attach="background" args={[0x02060c]} />
      <primitive object={A.xcat.root} />
      <primitive object={S.bones} />
      <primitive object={S.gut} />
      <primitive object={S.thread} />
      <primitive object={S.hurt} />
    </>
  );
}
export const GUT_AT = () => V(0, 12, 0);

// ------------------------------------------------------------------ the tree water under a microscope
function Germs({ A, shot }) {
  const S = useMemo(() => {
    const g = new THREE.Group(); const r = rng(12);
    const bm = new THREE.MeshPhysicalMaterial({ color: 0x2e3a14, roughness: 0.4, transparent: true, opacity: 0.86, clearcoat: 0.6 });
    const bugs = []; for (let i = 0; i < 150; i++) { const m = new THREE.Mesh(new THREE.CapsuleGeometry(0.7, 2.6 + r() * 1.8, 6, 12), bm); m.position.set((r() - 0.5) * 50, (r() - 0.5) * 70, 18 - r() * 60); m.rotation.set(r() * 6, r() * 6, r() * 6); g.add(m); bugs.push({ m, p: m.position.clone(), w: V(r() - 0.5, r() - 0.5, r() - 0.5), ph: r() * 6 }); }
    const pm = new THREE.MeshPhysicalMaterial({ color: 0xe8f0ff, roughness: 0.2, clearcoat: 1 }); const prills = [];
    for (let i = 0; i < 16; i++) { const m = new THREE.Mesh(new THREE.SphereGeometry(1.2 + r() * 0.8, 20, 14), i % 3 ? pm : new THREE.MeshPhysicalMaterial({ color: 0x5aa0e8, roughness: 0.25, clearcoat: 1 })); m.position.set((r() - 0.5) * 50, (r() - 0.5) * 70, -10 - r() * 40); g.add(m); prills.push({ m, p: m.position.clone(), s: 3 + r() * 4 }); }
    const needle = new THREE.MeshStandardMaterial({ color: 0x3e5a2a, roughness: 0.7 }); for (let i = 0; i < 6; i++) { const m = new THREE.Mesh(new THREE.CapsuleGeometry(0.35, 10, 4, 8), needle); m.position.set((r() - 0.5) * 60, 30 + r() * 10, -r() * 40); m.rotation.set(Math.PI / 2, 0, r() * 6); g.add(m); }
    const motes = (() => { const pts = []; for (let i = 0; i < 400; i++) pts.push(V((r() - 0.5) * 120, (r() - 0.5) * 140, -r() * 90)); return new THREE.Points(new THREE.BufferGeometry().setFromPoints(pts), new THREE.PointsMaterial({ size: 0.35, map: DOT, transparent: true, opacity: 0.4, color: 0xd8e8b0, depthWrite: false })); })();
    g.add(motes); return { g, bugs, prills };
  }, []);
  useTick((t) => { S.bugs.forEach((b) => { b.m.position.set(b.p.x + 2 * Math.sin(0.5 * t + b.ph), b.p.y + 2 * Math.cos(0.4 * t + b.ph), b.p.z); b.m.rotation.set(b.w.x * t, b.w.y * t, b.w.z * t); });
    S.prills.forEach((p) => { p.m.position.y = p.p.y - p.s * t; }); });
  return (
    <>
      <color attach="background" args={[0xc9c29a]} />
      <fogExp2 attach="fog" args={[0xc9c29a, 0.016]} />
      <primitive object={S.g} />
      <Environment map={A.lounge} environmentIntensity={0.4} />
      <directionalLight position={[20, 120, 40]} intensity={2.6} color={0xfff2c8} /><ambientLight intensity={0.8} color={0xfff4d8} />
      <pointLight position={[-30, -20, 30]} intensity={1.2} decay={0} distance={200} color={0xffa24a} />
    </>
  );
}

// ------------------------------------------------------------------ shots (times follow the narration)
const S = [];
const add = (id, t0, t1, Scene, cam, extra = {}) => S.push({ id, t0, t1, Scene, cam, ...extra });
const A0 = () => V(0, 0, 0);   // the trunk (the tree is placed with its trunk on the origin)
// the hook: low behind the crouched cat, the lit tree filling the frame; a slow push
const HOOK = keys([[0, { pos: V(32, 24, 236), target: V(-6, 62, 40), fov: 44 }], [2.3, { pos: V(26, 22, 208), target: V(-6, 60, 40), fov: 44 }, 'zoom']]);
const hookCat = (u, t) => catHook(t);
add('hook', 0, 2.3, LivingRoom, HOOK, { opts: { cat: hookCat } });
// its eyes: the pupils open wide (a hunting cat's pupils dilate)
add('eyes', 2.3, 3.26, LivingRoom, whip((u) => { const h = HEAD0; const k = E.out(clamp(u / 0.9)); const e = EYE0; return { pos: e.clone().add(V(-30 + 5 * k, 3, -14 + 3 * k)), target: e.clone().add(V(0, -0.5, 0)), fov: 22, near: 0.5, focus: 32, range: 8, bokeh: 4 }; }, { inDur: 0.16, inAng: 26 }),
  { opts: { cat: (u, t) => catHook(t, { pupil: 0.3 + 0.62 * E.io(clamp((u - 0.15) / 0.5)) }), env: 0.3 }, look: { farDof: true } });
// a tree indoors: up and over the room
add('indoors', 3.26, 4.95, LivingRoom, whip(keys([[0, { pos: V(260, 120, 330), target: V(0, 100, 0), fov: 44 }], [1.7, { pos: V(210, 150, 260), target: V(0, 110, -10), fov: 44 }, 'zoom']]), { inDur: 0.18, inAng: -30 }),
  { opts: { cat: hookCat } });
// shiny things that swing when touched: past the baubles, then a paw taps the red one
add('shiny', 4.95, 7.2, LivingRoom, whip(keys([[0, { pos: () => HERO.clone().add(V(-40, 30, 44)), target: () => HERO.clone().add(V(10, 12, -10)), fov: 30 }], [2.25, { pos: () => HERO.clone().add(V(-16, 8, 34)), target: () => HERO.clone().add(V(0, -2, 0)), fov: 30 }, 'zoom']]), { inDur: 0.16, inAng: 28 }),
  { opts: { hero: (u, t) => ({ a: swing(t, 6.25 - 4.95 + 0, 0.5, { seed: 77 }) + (u > 1.3 ? 0 : 0) }), cat: (u, t) => ({ ...catHook(t), height: -2, pitch: 0.35, feet: u > 1.1 && u < 1.6 ? [HERO.clone().add(V(-2, -8 + 4 * Math.sin((u - 1.1) / 0.5 * Math.PI), 5)), null, null, null] : null }) }, look: { farDof: true } });
// to a cat, small things moving at paw height look like prey: the cat's-eye view, with the reticle on the bauble
add('prey', 7.2, 9.9, LivingRoom, whip(keys([[0, { pos: () => HEAD0.clone().add(V(0, 2, 6)), target: () => HERO.clone().add(V(0, -6, 0)), fov: 34 }], [2.7, { pos: () => HEAD0.clone().add(V(-2, 0, -8)), target: () => HERO.clone().add(V(0, -6, 0)), fov: 30 }, 'zoom']]), { inDur: 0.18, inAng: -30 }),
  { opts: { hero: (u, t) => ({ a: swing(t, 6.25, 0.5, { seed: 77 }) }), cat: () => ({ hide: true }) }, Overlay: ({ u, t, shot }) => <PreyHUD shot={shot} t={t} u={u} /> });
// the crouch: low, from the side; the bottom wiggles
add('crouch', 9.9, 11.9, LivingRoom, whip(keys([[0, { pos: V(118, 14, 196), target: V(6, 18, 118), fov: 34 }], [2.0, { pos: V(96, 12, 176), target: V(6, 20, 116), fov: 34 }, 'zoom']]), { inDur: 0.16, inAng: 30 }),
  { opts: { hero: (u, t) => ({ a: swing(t, 6.25, 0.5, { seed: 77 }) }), cat: (u, t) => ({ ...catHook(t), height: -11, pitch: 0.14, chestYaw: 0.12 * Math.sin(t * 18) * clamp((u - 0.8) / 0.4), pupil: 0.95, tail: { ...tailOf(t), sway: 0.5 } }) } });
// the pounce: up onto the back legs, paws out, the bauble flies off and shatters on the floor
const LEAP = (u) => { const k = clamp(u / 0.55); return { k, pos: CAT0.clone().lerp(V(HERO.x + 6, 0, HERO.z + 40), E.out(k)), h: 34 * Math.sin(Math.PI * clamp(u / 0.75)) }; };
add('pounce', 11.9, 13.0, LivingRoom, keys([[0, { pos: V(190, 46, 96), target: V(-8, 44, 84), fov: 46 }], [1.1, { pos: V(170, 50, 88), target: V(-10, 46, 78), fov: 46 }, 'lin']]),
  { shutter: 0.75, maxSamples: 7, opts: { hero: (u, t) => (u < 0.42 ? { a: swing(t, 6.25, 0.5, { seed: 77 }) } : u < 0.74 ? { fall: u - 0.42 } : { gone: true, shatter: u - 0.74 }),
    cat: (u, t) => { const L = LEAP(u); return { pos: L.pos, yaw: YAW0, height: L.h - 2, pitch: 0.75 * Math.sin(Math.PI * clamp(u / 0.8)), look: HERO, lookK: 1, pupil: 1, tail: { up: 0.5, curl: 0.2, tip: 0.4, sway: 0.1, phase: t },
      feet: L.k > 0.25 ? [HERO.clone().add(V(-3, -6 + 10 * clamp(u - 0.3), 10)), HERO.clone().add(V(4, -8 + 10 * clamp(u - 0.3), 10)), null, null] : null }; } } });
// then it climbs: from inside the branches, looking up
const CLIMB = (u) => clamp(u / 1.6);
add('climb', 13.0, 14.6, LivingRoom, whip(keys([[0, { pos: () => V(A0().x + 14, 62, A0().z + 40), target: () => V(A0().x, 120, A0().z + 8), fov: 46 }], [1.6, { pos: () => V(A0().x + 12, 74, A0().z + 36), target: () => V(A0().x, 130, A0().z + 6), fov: 46 }, 'zoom']]), { inDur: 0.18, inAng: -28 }),
  { opts: { shake: () => 1, hero: () => ({ gone: true }), cat: (u, t) => { const y = 78 + 34 * E.io(CLIMB(u)); const p = V(A0().x + 4, y, A0().z + 22); return { pos: p, yaw: YAW0, pitch: 1.15, height: 0, look: p.clone().add(V(0, 60, -4)), lookK: 0.8, pupil: 0.8,
    tail: { up: -0.6, curl: 0.1, tip: 0.3, sway: 0.3, phase: t * 3 }, feet: [p.clone().add(V(-4, 30 + 4 * Math.sin(t * 12), -6)), p.clone().add(V(6, 26 + 4 * Math.sin(t * 12 + 2), -6)), p.clone().add(V(-4, -6, 4)), p.clone().add(V(6, -4, 4))] }; } }, look: { farDof: true } });
// cats feel safest up high: at the top, looking down at us
const PERCH = () => V(TOP.x + 2, TOP.y - 44, TOP.z + 16);
const perchCat = (u, t) => { const p = PERCH(); return { pos: p, yaw: YAW0 + 0.9, height: -2, pitch: -0.25, look: V(60, 40, 200), lookK: 0.7, pupil: 0.45, tail: { up: -0.9, curl: 0.05, tip: 0.2, sway: 0.12, phase: t } }; };
add('high', 14.6, 16.1, LivingRoom, whip(keys([[0, { pos: () => PERCH().add(V(60, -90, 120)), target: () => PERCH().add(V(0, 6, 0)), fov: 36 }], [1.5, { pos: () => PERCH().add(V(44, -40, 90)), target: () => PERCH().add(V(0, 8, 0)), fov: 36 }, 'zoom']]), { inDur: 0.16, inAng: 28 }),
  { opts: { shake: () => 0.3, hero: () => ({ gone: true }), cat: perchCat } });
// the tallest perch in the house: wide, with a height line
add('tallest', 16.1, 18.4, LivingRoom, whip(keys([[0, { pos: V(-120, 110, 330), target: V(10, 110, -20), fov: 46 }], [2.3, { pos: V(-90, 120, 290), target: V(10, 112, -20), fov: 46 }, 'zoom']]), { inDur: 0.18, inAng: -30 }),
  { opts: { hero: () => ({ gone: true }), cat: perchCat }, Overlay: ({ u, t, shot }) => <><HeightLine shot={shot} t={t} u={u} /><Tag text="TALLEST PERCH IN THE HOUSE" x={540} y={380} u={u} a={0.3} size={58} /></> });
// tinsel: the cat paws a strand and takes it in its mouth
add('tinsel', 18.4, 20.95, LivingRoom, whip(keys([[0, { pos: () => TINSEL0.clone().add(V(22, -12, 62)), target: () => TINSEL0.clone().add(V(6, -14, 2)), fov: 30 }], [2.55, { pos: () => TINSEL0.clone().add(V(18, -13, 48)), target: () => TINSEL0.clone().add(V(6, -15, 2)), fov: 30 }, 'zoom']]), { inDur: 0.16, inAng: 30 }),
  { opts: { tinselHero: true, strand: { look: TIN_LOOK }, hero: () => ({ gone: true }), cat: (u, t) => { const p = V(TINSEL0.x + 32, 0, TINSEL0.z + 4); const look = TINSEL0.clone().add(V(0, -17, 0)); TIN_LOOK.copy(look);
    return { pos: p, yaw: Math.PI, height: 1, pitch: 0.16, look, lookK: 1, pupil: 0.85, tail: tailOf(t), feet: u > 0.4 && u < 1.6 ? [TINSEL0.clone().add(V(6, -22 + 5 * Math.sin(t * 9), 2)), null, null, null] : null }; } }, look: { farDof: true },
    Overlay: ({ u }) => <Tag text="⚠ TINSEL" x={540} y={400} u={u} a={0.9} size={72} bg="rgba(160,24,24,0.85)" /> });
add('xray', 20.95, 24.5, XRayCat, whip(keys([[0, { pos: V(80, 40, 86), target: V(4, 15, 0), fov: 34, near: 1 }], [3.55, { pos: V(52, 28, 60), target: V(3, 13, 0), fov: 34, near: 1 }, 'zoom']]), { inDur: 0.18, inAng: -30 }),
  { look: { bloom: 0.5, bloomThreshold: 0.7 }, opts: { thread: (u) => E.io(clamp((u - 0.2) / 1.6)), hurt: (u) => clamp((u - 1.9) / 0.4) },
    Overlay: ({ u }) => <><Tag text="SWALLOWED TINSEL" x={540} y={380} u={u} a={0.3} size={60} /><Tag text="CAN CUT THE INTESTINES" x={540} y={1180} u={u} a={1.95} size={58} bg="rgba(160,24,24,0.85)" /></> });
// the tree water
add('water', 24.5, 26.6, LivingRoom, whip(keys([[0, { pos: V(46, 58, 74), target: V(0, 17, 10), fov: 34 }], [2.1, { pos: V(38, 50, 60), target: V(0, 17, 10), fov: 34 }, 'zoom']]), { inDur: 0.16, inAng: 28 }),
  { opts: { hero: () => ({ gone: true }), cat: (u, t) => { const p = V(6, 0, 46); return { pos: p, yaw: YAW0, height: -3, pitch: -0.34, look: V(0, STAND_H - 5, 12), lookK: 1, pupil: 0.4, tail: tailOf(t, 0.5) }; } },
    Overlay: ({ u }) => <Tag text="BLOCK THE TREE WATER" x={540} y={400} u={u} a={0.4} size={62} /> });
add('germs', 26.6, 28.25, Germs, whip(keys([[0, { pos: V(0, 0, 70), target: V(0, 0, 0), fov: 40, near: 1, focus: 62, range: 14, bokeh: 5 }], [1.65, { pos: V(4, -6, 46), target: V(0, -4, -10), fov: 40, near: 1, focus: 44, range: 12, bokeh: 5 }, 'zoom']]), { inDur: 0.18, inAng: -30 }),
  { look: { farDof: true, vignette: 0.2 }, Overlay: ({ u }) => <><div style={{ position: 'absolute', inset: 0, background: 'radial-gradient(circle 520px at 50% 50%, rgba(0,0,0,0) 0 488px, rgba(0,0,0,0.95) 530px)' }} />
      <Tag text="FERTILIZER" x={360} y={820} u={u} a={0.15} size={56} /><Tag text="BACTERIA" x={700} y={1100} u={u} a={0.7} size={56} bg="rgba(40,90,30,0.85)" /></> });
// anchor the tree
add('anchor', 28.25, 30.15, LivingRoom, whip(keys([[0, { pos: V(-150, 160, 150), target: V(-14, 148, -40), fov: 48 }], [1.9, { pos: V(-126, 158, 124), target: V(-16, 150, -46), fov: 48 }, 'zoom']]), { inDur: 0.16, inAng: 28 }),
  { opts: { cord: true, hero: () => ({ gone: true }), cat: () => ({ hide: true }) }, Overlay: ({ u }) => <Tag text="ANCHOR IT TO THE WALL" x={540} y={400} u={u} a={0.4} size={62} /> });
// glass up high: a tilt from the cat on the floor up to the glass at the top
add('glass', 30.15, 31.5, LivingRoom, whip(keys([[0, { pos: V(70, 60, 150), target: V(0, 70, 0), fov: 40 }], [1.35, { pos: V(64, 120, 140), target: V(0, 168, 0), fov: 40 }, 'zoom']]), { inDur: 0.18, inAng: -30 }),
  { opts: { cat: hookCat }, Overlay: ({ u }) => <Tag text="GLASS UP HIGH" x={540} y={400} u={u} a={0.25} size={66} /> });
// back to the opening frame for the loop
const LOOP_D = END - 31.5;
add('loop', 31.5, END, LivingRoom, (u) => { const k = E.quart(clamp(u / LOOP_D)); const a = HOOK(0); return { ...a, pos: a.pos.clone().add(V(-70 * (1 - k), 60 * (1 - k), 90 * (1 - k))), target: a.target.clone().add(V(0, 40 * (1 - k), 0)) }; },
  { opts: { cat: hookCat } });

// the cat's-eye reticle: it locks on to the swinging bauble
function PreyHUD({ shot, t, u }) {
  const a = swing(t, 6.25, 0.5, { seed: 77 }); const p = HERO.clone().add(V(0, -5.8 * Math.cos(a), 5.8 * Math.sin(a))); const q = project(shot, t, p);
  const k = E.out(clamp((u - 0.3) / 0.5)); if (k <= 0) return null; const r = 150 - 60 * k;
  return (<><svg width={1080} height={1920} style={{ position: 'absolute', left: 0, top: 0 }}>
    <circle cx={q.x} cy={q.y} r={r} fill="none" stroke="rgba(255,90,70,0.95)" strokeWidth={5} strokeDasharray="22 14" transform={`rotate(${u * 40} ${q.x} ${q.y})`} />
    {[0, 90, 180, 270].map((d) => <line key={d} x1={q.x + Math.cos(d * Math.PI / 180) * (r + 14)} y1={q.y + Math.sin(d * Math.PI / 180) * (r + 14)} x2={q.x + Math.cos(d * Math.PI / 180) * (r + 44)} y2={q.y + Math.sin(d * Math.PI / 180) * (r + 44)} stroke="rgba(255,90,70,0.95)" strokeWidth={6} />)}
  </svg><Tag text="MOVING · PAW HEIGHT" x={540} y={400} u={u} a={0.9} size={58} bg="rgba(150,30,24,0.85)" /></>);
}
// the height line on the tree (projected from the scene)
function HeightLine({ shot, t, u }) {
  const k = E.out(clamp((u - 0.2) / 0.9)); if (k <= 0) return null;
  const a = project(shot, t, V(TOP.x - 90, 0, TOP.z + 20)), b = project(shot, t, V(TOP.x - 90, TOP.y + 10, TOP.z + 20));
  const y = a.y + (b.y - a.y) * k;
  return (<svg width={1080} height={1920} style={{ position: 'absolute', left: 0, top: 0 }}>
    <line x1={a.x} y1={a.y} x2={b.x} y2={y} stroke="#fff" strokeWidth={6} strokeLinecap="round" />
    <line x1={a.x - 24} y1={a.y} x2={a.x + 24} y2={a.y} stroke="#fff" strokeWidth={6} />{k > 0.98 && <line x1={b.x - 24} y1={b.y} x2={b.x + 24} y2={b.y} stroke="#fff" strokeWidth={6} />}
    {k > 0.6 && <text x={b.x - 30} y={(a.y + b.y) / 2} textAnchor="end" fill="#fff" fontFamily="Nunito" fontSize={70} style={{ paintOrder: 'stroke', stroke: 'rgba(0,0,0,0.5)', strokeWidth: 8 }}>{(2.1).toFixed(1)} m</text>}
  </svg>);
}

export const Tree = makeShort({ key: 'xt', shots: S, load, look: { bloom: 0.55, bloomThreshold: 0.85, grain: 0.16, farDof: true, exposure: 1.0, vignette: 0.45 } });
