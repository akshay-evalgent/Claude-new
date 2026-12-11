// #49 "Why cats hate aluminium foil". Cats hear from about 48 Hz to 85 kHz, among the broadest ranges of any mammal; people top
// out around 20 kHz (Heffner & Heffner 1985, Hearing Research 19). Crumpling sheet makes sound as a burst of sharp clicks, each
// one a facet snapping (Houle & Sethna 1996, Phys. Rev. E 54). Pet-care vets list three reasons cats avoid foil: the crinkle,
// the strange feel under their paws, and the flashing reflections; foil on counters is a common way to keep cats off them.
// Models: the rigged real cat (CC BY), a house mouse (CC BY), a cutting board, a bowl and a plant (Poly Haven, CC0). The kitchen
// and the foil are built here. Textures: Poly Haven and ambientCG (CC0). Units: cm.
import { useMemo, useLayoutEffect } from 'react';
import { useThree } from '@react-three/fiber';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import { Environment } from '@react-three/drei';
import * as THREE from 'three';
import { makeShort, useTick } from '../engine/Stage.jsx';
import { keys, whip } from '../engine/cam.js';
import { Tag, Label, Pin } from '../engine/ui.jsx';
import { V, E, clamp, lerp, rng, noise3, loadHDR, loadACG, loadTex, pbrMat, makeRealCat, poseCat } from '../kit/kit.js';
import { loadModel, DOT } from '../n3/common.jsx';

export const AF_FRAMES = 970; const END = AF_FRAMES / 30;
const TOP = 93;                        // the worktop's height
const FOIL_AT = V(0, TOP + 0.3, -28);  // the foil sheet on the worktop
let EYE = V(0, 120, 0);
let PAW_UP = null;   // where the raised paw is in the 'pads' shot (it holds still there), found when the cat loads

async function load() {
  const [room, studio] = await Promise.all(['kiara_interior_4k.hdr', 'studio_small_08_2k.hdr'].map(loadHDR));
  const ph = async (id) => { const b = `pht/${id}/${id}_`; const [map, nor, rough] = await Promise.all([loadTex(b + 'diff_2k.jpg'), loadTex(b + 'nor_gl_2k.jpg', false), loadTex(b + 'rough_2k.jpg', false)]); return { map, nor, rough }; };
  const [marble, kwood] = await Promise.all(['marble_01', 'kitchen_wood'].map(ph));
  const [floor, tiles, plaster, foilScan] = await Promise.all(['WoodFloor043', 'Tiles107', 'Plaster001', 'Foil001'].map(loadACG));
  const cat = await makeRealCat({ furOpts: { shells: 16 } }); poseCat(cat, floorCat(0, 0)); cat.root.updateMatrixWorld(true);
  { const es = []; cat.head.traverse((x) => { if (x.isMesh && x.material?.map === cat.eye.tex) es.push(x.getWorldPosition(V(0, 0, 0))); }); EYE = es.length ? es.reduce((a, b) => a.add(b), V(0, 0, 0)).multiplyScalar(1 / es.length) : cat.head.getWorldPosition(V(0, 0, 0)); }
  console.log('INFO af eye', JSON.stringify(EYE.toArray().map(Math.round)));
  poseCat(cat, pawUp(0, 0, 0)); cat.root.updateMatrixWorld(true); PAW_UP = cat.legs[0].b[3].getWorldPosition(V(0, 0, 0)); poseCat(cat, floorCat(0, 0));
  console.log('INFO af paw', JSON.stringify(PAW_UP.toArray().map(Math.round)));
  const mouse = await loadModel('yc/mouse.glb', { len: 17 });
  const P = async (f, len) => loadModel(f, { len });
  const board = await P('ph/wooden_cutting_board/wooden_cutting_board_1k.gltf', 40), bowl = await P('ph/wooden_bowl_01/wooden_bowl_01_1k.gltf', 26), plant = await P('ph/potted_plant_04/potted_plant_04_1k.gltf', 34);
  return { room, studio, marble, kwood, floor, tiles, plaster, foilScan, cat, mouse, board, bowl, plant };
}

const phMat = (s, { rep = [1, 1], color = 0xffffff, rough = 1 } = {}) => { const c = (t) => { const x = t.clone(); x.repeat.set(...rep); x.needsUpdate = true; return x; };
  return new THREE.MeshStandardMaterial({ map: c(s.map), normalMap: c(s.nor), roughnessMap: c(s.rough), roughness: rough, color }); };

// ------------------------------------------------------------------ foil: a crumpled metal sheet, its crinkles a pure function of time
function foilNormalTex(seed = 3) {
  // crumpled-then-flattened foil: a mosaic of small flat facets, each tilted its own way, with sharp creases between them
  const n = 512, c = document.createElement('canvas'); c.width = c.height = n; const g = c.getContext('2d'); const r = rng(seed); const im = g.createImageData(n, n);
  const G = 26, cell = n / G, pts = [];   // jittered seeds on a grid (wraps, so the map tiles)
  for (let j = 0; j < G; j++) for (let i = 0; i < G; i++) { const a = r() * Math.PI * 2, tilt = 0.04 + 0.5 * r() * r();
    pts.push({ x: (i + 0.15 + 0.7 * r()) * cell, y: (j + 0.15 + 0.7 * r()) * cell, nx: Math.cos(a) * tilt, ny: Math.sin(a) * tilt }); }
  const h = new Float32Array(n * n);   // a few long creases on top, as a height field
  for (let k = 0; k < 26; k++) { const a = r() * Math.PI, ox = r() * n, oy = r() * n, s = (r() - 0.5) * 1.4, w = 1.5 + r() * 5;
    const ca = Math.cos(a), sa = Math.sin(a); for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { const d = (x - ox) * ca + (y - oy) * sa; h[y * n + x] += s * Math.max(0, 1 - Math.abs(d) / w); } }
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { const gi = Math.floor(x / cell), gj = Math.floor(y / cell); let b1 = 1e9, b2 = 1e9, best = null;
    for (let dj = -1; dj <= 1; dj++) for (let di = -1; di <= 1; di++) { const ii = (gi + di + G) % G, jj = (gj + dj + G) % G, p = pts[jj * G + ii];
      const px = p.x + (gi + di - ii) * cell, py = p.y + (gj + dj - jj) * cell; const d = (x - px) ** 2 + (y - py) ** 2; if (d < b1) { b2 = b1; b1 = d; best = p; } else if (d < b2) b2 = d; }
    const edge = clamp(1 - (Math.sqrt(b2) - Math.sqrt(b1)) / 1.6);   // a thin crease where two facets meet
    const i = y * n + x; const dx = h[y * n + ((x + 1) % n)] - h[i], dy = h[((y + 1) % n) * n + x] - h[i];
    const v = V(best.nx * (1 - 0.6 * edge) - dx * 1.6 + 0.5 * edge * best.ny, best.ny * (1 - 0.6 * edge) - dy * 1.6 - 0.5 * edge * best.nx, 1).normalize();
    im.data[4 * i] = 128 + 127 * v.x; im.data[4 * i + 1] = 128 + 127 * v.y; im.data[4 * i + 2] = 128 + 127 * v.z; im.data[4 * i + 3] = 255; }
  g.putImageData(im, 0, 0); const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; return t;
}
function makeFoil({ w = 62, d = 42, seed = 3, env = null, scan = null } = {}) {
  const geo = new THREE.PlaneGeometry(w, d, 96, 64); geo.rotateX(-Math.PI / 2); const P = geo.attributes.position; const base = P.array.slice();
  const tx = (t) => { const k = t.clone(); k.wrapS = k.wrapT = THREE.RepeatWrapping; k.repeat.set(w / 34, d / 34); k.offset.set((seed * 0.37) % 1, (seed * 0.61) % 1); k.needsUpdate = true; return k; };
  const nt = scan ? tx(scan.normalMap) : foilNormalTex(seed), rt = scan ? tx(scan.roughnessMap) : null; if (!scan) nt.repeat.set(w / 30, d / 30);
  // its own neutral studio reflection, so it reads as silver foil rather than a mirror of a warm room
  const m = new THREE.MeshPhysicalMaterial({ color: 0xe4e6e9, metalness: 1, roughness: scan ? 1.6 : 0.13, roughnessMap: rt, normalMap: nt, normalScale: new THREE.Vector2(1.0, 1.0), envMap: env, envMapIntensity: 1.0, side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 });
  const mesh = new THREE.Mesh(geo, m); mesh.receiveShadow = true; mesh.castShadow = true;
  // crumple(u): 0 = laid flat with old creases, 1 = being crushed; dents: [{x, z, depth, r}] in local cm
  mesh.userData.set = (crumple = 0, dents = [], t = 0) => { for (let i = 0; i < P.count; i++) { const x = base[3 * i], z = base[3 * i + 2];
      let y = 0.9 + 0.35 * (noise3(x * 0.09, z * 0.09, seed) - 0.5) + 0.12 * Math.sin(x * 0.7 + z * 0.4);
      y += crumple * (1.2 + 6 * (noise3(x * 0.07, z * 0.07, seed + t * 0.6) - 0.5) + 2.4 * (noise3(x * 0.2, z * 0.2, seed + 3 + t) - 0.5));
      for (const dn of dents) { const q = Math.hypot(x - dn.x, z - dn.z) / dn.r; if (q < 1) y -= dn.depth * (1 - q * q) * (1 - q * q); }
      P.setY(i, Math.max(0.35, y)); } P.needsUpdate = true; geo.computeVertexNormals(); };
  mesh.userData.set(0); return mesh;
}

const GLINT = (() => { const n = 128, c = document.createElement('canvas'); c.width = c.height = n; const g = c.getContext('2d'); const r = rng(5);
  g.globalCompositeOperation = 'lighter';
  for (let i = 0; i < 9; i++) { const x = n / 2 + (r() - 0.5) * 44, y = n / 2 + (r() - 0.5) * 30, rad = 12 + r() * 26; const gr = g.createRadialGradient(x, y, 0, x, y, rad);
    gr.addColorStop(0, 'rgba(255,255,255,0.35)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = gr; g.fillRect(0, 0, n, n); }
  g.strokeStyle = 'rgba(255,255,255,0.5)'; g.lineWidth = 1.6;
  for (let i = 0; i < 7; i++) { g.beginPath(); const x0 = 30 + r() * 68, y0 = 34 + r() * 60; g.moveTo(x0, y0); g.quadraticCurveTo(x0 + (r() - 0.5) * 50, y0 + (r() - 0.5) * 40, x0 + (r() - 0.5) * 60, y0 + (r() - 0.5) * 30); g.stroke(); }
  const fade = g.createRadialGradient(n / 2, n / 2, n * 0.25, n / 2, n / 2, n / 2); fade.addColorStop(0, 'rgba(0,0,0,0)'); fade.addColorStop(1, 'rgba(0,0,0,1)');
  g.globalCompositeOperation = 'destination-out'; g.fillStyle = fade; g.fillRect(0, 0, n, n); const t = new THREE.CanvasTexture(c); return t; })();

// ------------------------------------------------------------------ the kitchen
function makeKitchen(A) {
  const g = new THREE.Group();
  const fl = new THREE.Mesh(new THREE.PlaneGeometry(900, 900), pbrMat(A.floor, { rep: [5, 5], color: 0xcfb08e })); fl.rotation.x = -Math.PI / 2; fl.receiveShadow = true; g.add(fl);
  const wall = new THREE.Mesh(new THREE.PlaneGeometry(900, 300), pbrMat(A.plaster, { rep: [3, 1], color: 0xe9e2d6, rough: 1 })); wall.position.set(0, 150, -62); wall.receiveShadow = true; g.add(wall);
  const sp = new THREE.Mesh(new THREE.PlaneGeometry(420, 58), pbrMat(A.tiles, { rep: [5, 0.7], color: 0xf2efe8, rough: 0.5 })); sp.position.set(0, TOP + 29, -61.5); sp.receiveShadow = true; g.add(sp);
  const cab = phMat(A.kwood, { rep: [1, 1], color: 0xb08a66, rough: 0.8 });
  const body = new THREE.Mesh(new THREE.BoxGeometry(420, TOP - 10, 58), cab); body.position.set(0, (TOP - 10) / 2 + 10, -33); body.castShadow = body.receiveShadow = true; g.add(body);
  const plinth = new THREE.Mesh(new THREE.BoxGeometry(420, 10, 52), new THREE.MeshStandardMaterial({ color: 0x2a2420, roughness: 0.8 })); plinth.position.set(0, 5, -36); g.add(plinth);
  const handle = new THREE.MeshStandardMaterial({ color: 0x8a8a8a, metalness: 1, roughness: 0.3 });
  for (let i = -3; i <= 3; i++) { const door = new THREE.Mesh(new THREE.BoxGeometry(58, TOP - 16, 1.2), cab); door.position.set(i * 60, (TOP - 16) / 2 + 12, -3.4); door.castShadow = door.receiveShadow = true; g.add(door);
    const h = new THREE.Mesh(new THREE.CylinderGeometry(0.6, 0.6, 14, 8), handle); h.position.set(i * 60 + 22, TOP - 20, -2); g.add(h); }
  const top = new THREE.Mesh(new THREE.BoxGeometry(424, 3, 64), phMat(A.marble, { rep: [3, 0.5], color: 0xffffff, rough: 0.35 })); top.position.set(0, TOP - 1.5, -30); top.castShadow = top.receiveShadow = true; g.add(top);
  A.board.position.set(-120, TOP, -42); A.board.rotation.y = 0.2; g.add(A.board); A.bowl.position.set(110, TOP, -40); g.add(A.bowl); A.plant.position.set(170, TOP, -45); g.add(A.plant);
  return g;
}

// ------------------------------------------------------------------ the cat's poses
const tailOf = (t, k = 1) => ({ up: 0.2, curl: 0.4, tip: 0.8, sway: 0.25 * k, phase: t * 1.6 });
const ON_TOP = V(-6, TOP, -24);
const ALIVE_CAT = V(10, 0, 52);   // light thrown down from the foil skitters over the floor in front of the cat
const floorGlint = (i, t) => V(ALIVE_CAT.x - 30 + 60 * (0.5 + 0.5 * Math.sin(t * (1.3 + 0.23 * i) + i * 1.7)), 0.3 + 0.01 * i, ALIVE_CAT.z + 8 + 26 * (0.5 + 0.5 * Math.sin(t * (0.9 + 0.17 * i) + i * 2.3)));   // the cat on the foil, on the worktop
const FLOOR = V(10, 0, 70);        // the cat on the floor, looking up at the worktop
function Kitchen({ A, shot }) {
  const o = shot.opts || {}; const gl = useThree((s) => s.gl);
  const S = useMemo(() => {
    if (!A.foilEnv) { const pm = new THREE.PMREMGenerator(gl); A.foilEnv = pm.fromScene(new RoomEnvironment(), 0.03).texture; pm.dispose(); }
    const k = makeKitchen(A); const foil = makeFoil({ seed: 3, env: A.foilEnv, scan: A.foilScan }); foil.position.copy(FOIL_AT); const foil2 = makeFoil({ seed: 7, w: 56, env: A.foilEnv, scan: A.foilScan }); foil2.position.set(-75, TOP + 0.3, -30); foil2.rotation.y = 0.12;
    const foil3 = makeFoil({ seed: 11, w: 60, env: A.foilEnv, scan: A.foilScan }); foil3.position.set(72, TOP + 0.3, -28); foil3.rotation.y = -0.08;
    // glints thrown by the foil: soft bright spots on the splashback and the cabinets
    const gm = new THREE.MeshBasicMaterial({ map: GLINT, color: new THREE.Color(1.5, 1.45, 1.35), transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false });
    const glints = Array.from({ length: 9 }, (_, i) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), gm); m.userData.ph = i * 1.7; return m; });
    return { k, foil, foil2, foil3, glints };
  }, []);
  useTick((t) => {
    const u = t - shot.t0;
    const f = o.foil ? o.foil(u, t) : { crumple: 0, dents: [] }; S.foil.userData.set(f.crumple || 0, f.dents || [], t);
    S.foil2.visible = S.foil3.visible = !!o.allFoil;
    const c = o.cat ? o.cat(u, t) : null; A.cat.root.visible = !!c; if (c) poseCat(A.cat, c);
    const mo = o.mouse ? o.mouse(u, t) : null; A.mouse.visible = !!mo; if (mo) { A.mouse.position.copy(mo.pos); A.mouse.rotation.set(0, mo.yaw, 0); }
    const gk = o.glints ? o.glints(u) : 0; S.glints.forEach((m, i) => { m.visible = gk > 0; if (!gk) return; const ph = m.userData.ph;
      if (o.floorGlints && i % 3 !== 2) { const p = floorGlint(i, t); m.position.copy(p); m.rotation.set(-Math.PI / 2, 0, 0.4 * Math.sin(t * 2 + ph)); const s = (9 + 7 * (0.5 + 0.5 * Math.sin(t * 5 + ph))) * gk; m.scale.set(s * 1.4, s * 0.8, 1); return; }
      const onWall = i % 3 !== 2; const x = onWall ? -40 + 80 * (0.5 + 0.5 * Math.sin(t * (1.6 + 0.2 * i) + ph)) : -70 + 70 * (0.5 + 0.5 * Math.sin(t * (1.6 + 0.2 * i) + ph)), y = onWall ? TOP + 12 + 40 * (0.5 + 0.5 * Math.sin(t * 2.1 + ph * 1.3)) : 16 + 44 * (0.5 + 0.5 * Math.sin(t * 1.7 + ph));
      if (onWall) { m.position.set(x, y, -61); m.rotation.set(0, 0, 0); } else { m.position.set(o.floorGlints ? x + 50 : x, y, -2.6); m.rotation.set(0, 0, 0); }
      const s = (onWall ? 6 + 6 * (0.5 + 0.5 * Math.sin(t * 5 + ph)) : 12 + 10 * (0.5 + 0.5 * Math.sin(t * 5 + ph))) * gk; m.scale.set(s * 1.4, s * 0.8, 1); m.rotation.z = 0.3 * Math.sin(t * 2 + ph); });
  });
  return (
    <>
      <Environment map={A.room} environmentIntensity={0.55} background backgroundBlurriness={0.35} backgroundIntensity={0.45} />
      <primitive object={S.k} />
      <primitive object={S.foil} />
      <primitive object={S.foil2} />
      <primitive object={S.foil3} />
      {S.glints.map((m, i) => <primitive key={i} object={m} />)}
      <primitive object={A.cat.root} />
      <primitive object={A.mouse} />
      <directionalLight castShadow position={[180, 320, 260]} intensity={2.4} color={0xfff1e0} shadow-mapSize={[2048, 2048]} shadow-bias={-0.0004} shadow-normalBias={0.5} shadow-camera-left={-250} shadow-camera-right={250} shadow-camera-top={250} shadow-camera-bottom={-250} shadow-camera-far={1500} />
      <pointLight position={[0, 210, 40]} intensity={14000} decay={2} color={0xfff4e6} />
      {o.fill ? <pointLight position={[60, 70, 190]} intensity={o.fill} decay={2} color={0xffeedd} /> : null}
    </>
  );
}

// ------------------------------------------------------------------ shots (times follow the narration)
const S = [];
const add = (id, t0, t1, Scene, cam, extra = {}) => S.push({ id, t0, t1, Scene, cam, ...extra });
const crinkle = (u, t, at = 0.15) => ({ crumple: 0, dents: [] });
// 1. Most cats freak out over foil: on the worktop, on the foil, back arched and tail puffed
const startle = (u, t) => {   // sniffs the foil, it crackles, a straight-up leap with the back arched and the tail puffed
  const j = clamp((u - 0.6) / 0.5), k = E.out(clamp((u - 0.6) / 0.22)); const up = 24 * Math.sin(Math.PI * j);
  return { pos: ON_TOP.clone().add(V(-4 + 20 * E.io(j), up, 0)), yaw: Math.PI, height: -1.2 * (1 - k) - 1.6 * k, arch: 0.7 * k, pitch: -0.1 * (1 - k) - 0.05 * k,
    look: k > 0.01 ? V(-90, 150, 120) : V(-34, TOP, -22), lookK: 0.85, pupil: 0.4 + 0.55 * k,
    tail: { up: 0.25 + 0.7 * k, curl: 0.4 * (1 - k) + 0.1, tip: 0.8 - 0.6 * k, sway: 0.25 * (1 - k) + 0.05, phase: t * 1.6 }, puff: { tail: k, back: 0.8 * k } }; };
const HOOK = keys([[0, { pos: V(-74, 130, 150), target: V(-12, 108, -24), fov: 46 }], [2.6, { pos: V(-62, 126, 122), target: V(-10, 110, -24), fov: 46 }, 'zoom']]);
add('hook', 0, 2.6, Kitchen, HOOK, { opts: { cat: startle, foil: (u) => ({ crumple: 0, dents: [{ x: -6, z: 4, depth: 0.8, r: 6 }] }) } });
// 2. and there are three reasons: from the floor, looking up at the foil
const floorCat = (u, t, look = V(0, 110, -30)) => ({ pos: FLOOR, yaw: Math.PI / 2, height: -2, look, lookK: 0.9, pupil: 0.5, tail: tailOf(t) });
add('reasons', 2.6, 3.76, Kitchen, whip(keys([[0, { pos: V(64, 132, 214), target: V(0, 64, -10), fov: 48 }], [1.16, { pos: V(54, 126, 186), target: V(0, 64, -10), fov: 48 }, 'zoom']]), { inDur: 0.16, inAng: 28 }),
  { opts: { cat: floorCat, allFoil: true, fill: 5000 }, Overlay: ({ u }) => <Label text="3 REASONS" y={400} u={u} a={0.1} size={100} /> });
// 3. First, the sound: foil, close, crumpling
add('sound', 3.76, 5.12, Kitchen, whip(keys([[0, { pos: V(10, TOP + 40, 30), target: V(0, TOP, -28), fov: 34 }], [1.36, { pos: V(6, TOP + 30, 12), target: V(0, TOP, -28), fov: 34 }, 'zoom']]), { inDur: 0.18, inAng: -30 }),
  { look: { farDof: true }, opts: { foil: (u, t) => ({ crumple: 0.35 + 0.25 * Math.sin(t * 3), dents: [] }) }, Overlay: ({ u }) => <Label text="1. THE SOUND" y={400} u={u} a={0.05} size={92} /> });
// 4. Every crinkle is a burst of sharp little clicks: the foil crushing, clicks shown as rings
add('clicks', 5.12, 7.9, Kitchen, whip(keys([[0, { pos: V(-14, TOP + 26, 14), target: V(0, TOP + 2, -28), fov: 32 }], [2.78, { pos: V(-8, TOP + 20, 0), target: V(0, TOP + 2, -28), fov: 32 }, 'zoom']]), { inDur: 0.16, inAng: 28 }),
  { look: { farDof: true }, opts: { foil: (u, t) => ({ crumple: 0.2 + 0.7 * E.io(clamp(u / 2.2)), dents: [{ x: 6 * Math.sin(t), z: 4, depth: 3 * E.io(clamp(u / 1.4)), r: 14 }] }) }, Overlay: ({ u }) => <Clicks u={u} /> });
// 5. and cats hear sounds four times higher than we can, up to 85,000 hertz: the cat's head, ears up; the hearing chart
add('hear', 7.9, 13.0, Kitchen, whip(keys([[0, { pos: () => EYE.clone().add(V(-46, 2, -6)), target: () => EYE.clone().add(V(0, -6, 2)), fov: 34 }], [5.1, { pos: () => EYE.clone().add(V(-36, 1, -4)), target: () => EYE.clone().add(V(0, -6, 2)), fov: 34 }, 'zoom']]), { inDur: 0.18, inAng: -30 }),
  { look: { farDof: true }, opts: { cat: (u, t) => floorCat(u, t, V(-40, 100 + 15 * Math.sin(t * 1.3), -40)), allFoil: true, fill: 6000 }, Overlay: ({ u }) => <Hearing u={u} /> });
// 6. Their hearing is tuned for the squeaks of mice: a mouse by the cabinets; the cat locks on
const MOUSE_AT = V(-60, 0, 20);
add('mice', 13.0, 15.92, Kitchen, whip(keys([[0, { pos: V(-40, 14, 110), target: V(-55, 6, 20), fov: 34 }], [2.92, { pos: V(-44, 12, 90), target: V(-56, 6, 20), fov: 34 }, 'zoom']]), { inDur: 0.16, inAng: 28 }),
  { look: { farDof: true }, opts: { mouse: (u, t) => ({ pos: MOUSE_AT.clone().add(V(8 * Math.sin(u), 0, 0)), yaw: 0.5 + 0.4 * Math.sin(t * 2) }), cat: (u, t) => ({ ...floorCat(u, t, MOUSE_AT.clone().add(V(0, 4, 0))), pos: V(40, 0, 80), height: -6, pupil: 0.9 }), fill: 6000 },
    Overlay: ({ u }) => <Tag text="TUNED FOR MOUSE SQUEAKS" x={540} y={400} u={u} a={0.4} size={58} /> });
// 7. Second, the feel: a paw over the foil
const pawUp = (u, t, k) => { const c = startle(0, t); const paw = ON_TOP.clone().add(V(-20, 6 * (1 - k) + 0.6, 10)); return { ...c, pos: ON_TOP.clone().add(V(14, 0, 0)), arch: 0, puff: { tail: 0, back: 0 }, height: 0, pitch: 0.12, pupil: 0.6, look: paw, lookK: 0.8, tail: tailOf(t), feet: [paw, null, null, null] }; };
add('feel', 15.92, 17.42, Kitchen, whip(keys([[0, { pos: V(-60, TOP + 20, 50), target: V(-14, TOP + 12, -18), fov: 34 }], [1.5, { pos: V(-50, TOP + 16, 38), target: V(-14, TOP + 10, -18), fov: 34 }, 'zoom']]), { inDur: 0.18, inAng: -30 }),
  { look: { farDof: true }, opts: { cat: (u, t) => pawUp(u, t, 0), foil: crinkle }, Overlay: ({ u }) => <Label text="2. THE FEEL" y={400} u={u} a={0.05} size={92} /> });
// 8. Paw pads are packed with sensitive nerves
add('pads', 17.42, 19.42, Kitchen, whip(keys([[0, { pos: V(-44, TOP + 4, 22), target: V(-24, TOP + 6, -14), fov: 30 }], [2.0, { pos: V(-38, TOP + 3, 12), target: V(-24, TOP + 6, -14), fov: 30 }, 'zoom']]), { inDur: 0.16, inAng: 28 }),
  { look: { farDof: true }, opts: { cat: (u, t) => pawUp(u, t, 0), foil: crinkle }, Overlay: ({ u, t, shot }) => <Pin shot={shot} t={t} at={() => (PAW_UP || ON_TOP).clone().add(V(3, -2, 1.7))} text="PAW PADS: PACKED WITH NERVES" u={u} a={0.3} dx={-380} dy={-240} size={50} /> });
// 9. and foil shifts and crackles under every step: the paw comes down, the foil dents, the paw flies back
add('step', 19.42, 22.68, Kitchen, whip(keys([[0, { pos: V(-70, TOP + 24, 56), target: V(-16, TOP + 6, -16), fov: 34 }], [3.26, { pos: V(-58, TOP + 20, 44), target: V(-16, TOP + 6, -16), fov: 34 }, 'zoom']]), { inDur: 0.18, inAng: -30 }),
  { look: { farDof: true }, opts: { cat: (u, t) => { const k = u < 0.9 ? E.io(u / 0.9) : u < 1.5 ? 1 - E.out((u - 0.9) / 0.25) : 0; return pawUp(u, t, k); },
    foil: (u) => ({ crumple: 0.05, dents: u > 0.8 && u < 1.6 ? [{ x: -20 + 6, z: 10 + 28 - 28, depth: 1.6, r: 7 }] : [] }) } });
// 10. Third, the flash
add('flash', 22.68, 23.92, Kitchen, whip(keys([[0, { pos: V(40, TOP + 30, 60), target: V(0, TOP + 4, -28), fov: 36 }], [1.24, { pos: V(34, TOP + 26, 48), target: V(0, TOP + 4, -28), fov: 36 }, 'zoom']]), { inDur: 0.16, inAng: 28 }),
  { look: { bloom: 0.8, bloomThreshold: 0.75 }, opts: { foil: (u, t) => ({ crumple: 0.3 + 0.2 * Math.sin(t * 4), dents: [] }), glints: () => 1 }, Overlay: ({ u }) => <Label text="3. THE FLASH" y={400} u={u} a={0.05} size={92} /> });
// 11. Every move throws light around, like something alive: glints race over the cabinets; the cat's eyes follow
add('alive', 23.92, 26.46, Kitchen, whip(keys([[0, { pos: V(22, 24, 156), target: V(10, 17, 54), fov: 38 }], [2.54, { pos: V(20, 21, 134), target: V(10, 17, 54), fov: 38 }, 'zoom']]), { inDur: 0.18, inAng: -30 }),
  { look: { bloom: 0.8, bloomThreshold: 0.75 }, opts: { glints: () => 1, floorGlints: true, foil: (u, t) => ({ crumple: 0.3 + 0.2 * Math.sin(t * 4), dents: [] }),
    cat: (u, t) => ({ ...floorCat(u, t, floorGlint(0, t)), pos: ALIVE_CAT, yaw: -Math.PI / 2, height: -3, pupil: 0.95 }), allFoil: true, fill: 7000 },
    Overlay: ({ u }) => <Tag text="LIKE SOMETHING ALIVE" x={540} y={400} u={u} a={0.5} size={60} /> });
// 12. That's why people lay foil on counters to keep cats off: the worktop covered, the cat stays down
add('counter', 26.46, 30.36, Kitchen, whip(keys([[0, { pos: V(160, 150, 260), target: V(0, 80, -20), fov: 42 }], [3.9, { pos: V(130, 140, 220), target: V(0, 80, -20), fov: 42 }, 'zoom']]), { inDur: 0.16, inAng: 28 }),
  { opts: { allFoil: true, fill: 6000, cat: (u, t) => floorCat(u, t, V(0, TOP + 10, -30)) }, Overlay: ({ u }) => <Tag text="FOIL ON THE COUNTER" x={540} y={400} u={u} a={0.9} size={62} /> });
// 13. So if your cat won't go near it, now you know: back to the worktop, the opening frame
const LOOP_D = END - 30.36;
add('loop', 30.36, END, Kitchen, (u) => { const k = E.quart(clamp(u / LOOP_D)); const a = HOOK(0); return { ...a, pos: a.pos.clone().add(V(-80 * (1 - k), 40 * (1 - k), 120 * (1 - k))) }; },
  { opts: { cat: (u, t) => startle(0, t), foil: (u) => ({ crumple: 0, dents: [{ x: -6, z: 4, depth: 0.8, r: 6 }] }) } });

// overlays
function Clicks({ u }) {   // each click as a quick expanding ring
  const rings = []; for (let i = 0; i < 12; i++) { const t0 = 0.15 + i * 0.21 + 0.07 * Math.sin(i * 7); const a = u - t0; if (a < 0 || a > 0.5) continue; const k = a / 0.5;
    const x = 540 + 260 * Math.sin(i * 2.3), y = 1150 + 180 * Math.cos(i * 1.7); rings.push(<div key={i} style={{ position: 'absolute', left: x - 30 - 140 * k, top: y - 30 - 140 * k, width: 60 + 280 * k, height: 60 + 280 * k, borderRadius: '50%', border: `${6 * (1 - k) + 1}px solid rgba(255,255,255,${0.85 * (1 - k)})` }} />); }
  return <>{rings}<Tag text="SHARP CLICKS" x={540} y={400} u={u} a={0.3} size={62} /></>;
}
function Hearing({ u }) {   // human vs cat hearing range, on one scale (kHz)
  const k = E.out(clamp((u - 0.3) / 1.0)), k2 = E.out(clamp((u - 1.0) / 1.8)); const W = 800, X0 = 140, Y0 = 1150;
  const bar = (y, w, col, label, val) => (<div style={{ position: 'absolute', left: X0, top: y, width: W, height: 120 }}>
    <div style={{ position: 'absolute', left: 0, top: 0, color: '#fff', fontFamily: 'Nunito', fontSize: 46, textShadow: '0 3px 8px rgba(0,0,0,0.7)' }}>{label}</div>
    <div style={{ position: 'absolute', left: 0, top: 62, width: W, height: 34, borderRadius: 17, background: 'rgba(0,0,0,0.45)' }} />
    <div style={{ position: 'absolute', left: 0, top: 62, width: w, height: 34, borderRadius: 17, background: col }} />
    <div style={{ position: 'absolute', ...(w + 16 + 250 > W ? { right: 0, top: 0 } : { left: w + 16, top: 50 }), whiteSpace: 'nowrap', color: '#fff', fontFamily: 'Nunito', fontSize: 50, textShadow: '0 3px 8px rgba(0,0,0,0.7)' }}>{val}</div></div>);
  return (<>{bar(Y0, W * (20 / 85) * k, '#7fb2ff', 'YOU', k > 0.5 ? '20,000 Hz' : '')}{bar(Y0 + 150, W * k2, '#ffb347', 'YOUR CAT', k2 > 0.6 ? '85,000 Hz' : '')}
    <Tag text="4× HIGHER" x={540} y={400} u={u} a={2.4} size={70} /></>);
}

export const Foil = makeShort({ key: 'af', shots: S, load, look: { bloom: 0.45, bloomThreshold: 0.85, grain: 0.15, farDof: true, exposure: 1.0, vignette: 0.42 } });
