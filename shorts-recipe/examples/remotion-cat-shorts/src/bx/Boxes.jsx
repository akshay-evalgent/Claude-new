// #33 "Why cats sit in boxes, even fake ones" — the 2021 illusory-square study (Smith, Chouinard & Byosiere),
// the 2014 shelter hiding-box study (Vinke et al.), and cardboard's warmth.
// The rigged real cat (CC BY), a cardboard box built from ambientCG cardboard, paper shapes on an oak floor, Poly Haven HDRIs.
import { useMemo, useLayoutEffect } from 'react';
import { useThree } from '@react-three/fiber';
import { Environment, ContactShadows } from '@react-three/drei';
import * as THREE from 'three';
import { makeShort, useTick } from '../engine/Stage.jsx';
import { keys, orbit, whip } from '../engine/cam.js';
import { thermalScanMat } from '../engine/fx.js';
import { Tag, Pin, Label, ThermalHUD } from '../engine/ui.jsx';
import { V, E, clamp, lerp, seg, h3, loadHDR, loadACG, pbrMat, makeRealCat, poseCat, loadScan, asset, thermalMat, mkCanvas } from '../kit/kit.js';

async function load() {
  const [room, cool] = await Promise.all(['kiara_interior_4k.hdr', 'small_empty_room_3_4k.hdr'].map(loadHDR));
  const [wood, card, tape, fabric, concrete] = await Promise.all(['WoodFloor051', 'Cardboard004', 'Paper005', 'Fabric061', 'Concrete031'].map(loadACG));
  const cat = await makeRealCat({ furOpts: { shells: 16 } }); poseCat(cat, {});
  const nap = await loadScan(asset('cats/scan_other.glb'), { scale: 62, keep: 'all' });   // a tabby curled on a fleece (sleeping in a box)
  nap.traverse((o) => { if (o.isMesh) { o.material.roughness = 0.92; } });
  return { room, cool, wood, card, tape, fabric, concrete, cat, nap };
}

// ------------------------------------------------------------------ props
// an open cardboard box with four flaps folded out; w x d x h (cm)
function makeBox(set, { w = 58, d = 42, h = 26, flap = 0.9 } = {}) {
  const g = new THREE.Group();
  const out = pbrMat(set, { rep: [1, 0.6], rough: 0.85, color: 0xd8b48a }), inn = pbrMat(set, { rep: [1, 0.6], rough: 0.95, color: 0xb08a62 });
  const T = 0.5;
  const wall = (W, H, x, z, ry) => { const m = new THREE.Mesh(new THREE.BoxGeometry(W, H, T), [out, out, out, out, out, inn]); m.position.set(x, H / 2, z); m.rotation.y = ry; m.castShadow = m.receiveShadow = true; g.add(m); return m; };
  wall(w, h, 0, d / 2, 0); wall(w, h, 0, -d / 2, Math.PI); wall(d, h, w / 2, 0, Math.PI / 2); wall(d, h, -w / 2, 0, -Math.PI / 2);
  const bottom = new THREE.Mesh(new THREE.BoxGeometry(w, T, d), inn); bottom.position.y = T / 2; bottom.receiveShadow = true; g.add(bottom);
  // flaps: hinged on the top edges, folded outward and down
  const fl = (W, L, x, z, ry) => { const piv = new THREE.Group(); piv.position.set(x, h, z); piv.rotation.y = ry; const m = new THREE.Mesh(new THREE.BoxGeometry(W, T, L), [out, out, inn, out, out, out]); m.position.z = L / 2; m.castShadow = m.receiveShadow = true; piv.add(m); piv.rotation.x = flap * 1.9 - Math.PI / 2 + 0.25; g.add(piv); return piv; };
  fl(w, d * 0.48, 0, d / 2, 0); fl(w, d * 0.48, 0, -d / 2, Math.PI); fl(d, w * 0.3, w / 2, 0, Math.PI / 2); fl(d, w * 0.3, -w / 2, 0, -Math.PI / 2);
  // packing tape stripe across the side
  const tp = new THREE.Mesh(new THREE.PlaneGeometry(6, h * 0.55), new THREE.MeshStandardMaterial({ color: 0xc9a66b, roughness: 0.35, transparent: true, opacity: 0.85 })); tp.position.set(0, h * 0.72, d / 2 + T / 2 + 0.05); g.add(tp);
  return g;
}
// paper shapes on the floor: 'kanizsa' (four pac-men that suggest a square), 'control' (the same, turned out), 'square' (tape outline)
function makeShape(kind, { s = 86, r = 14 } = {}) {
  const g = new THREE.Group(); const ink = new THREE.MeshStandardMaterial({ color: 0x151515, roughness: 0.9 });
  if (kind === 'square') {
    const tm = new THREE.MeshStandardMaterial({ color: 0xe8d9b5, roughness: 0.6 });
    for (const [x, z, w, d] of [[0, s / 2, s + 5, 5], [0, -s / 2, s + 5, 5], [s / 2, 0, 5, s + 5], [-s / 2, 0, 5, s + 5]]) { const m = new THREE.Mesh(new THREE.BoxGeometry(w, 0.15, d), tm); m.position.set(x, 0.08, z); m.receiveShadow = true; g.add(m); }
    return g;
  }
  const corners = [[1, 1], [-1, 1], [-1, -1], [1, -1]];
  corners.forEach(([sx, sz]) => {
    // the missing quarter faces the centre (kanizsa) or away from it (control)
    const toC = Math.atan2(-sz, -sx), start = (kind === 'kanizsa' ? toC : toC + Math.PI) + Math.PI / 4;
    const m = new THREE.Mesh(new THREE.CircleGeometry(r, 48, start, Math.PI * 1.5), ink); m.rotation.x = -Math.PI / 2; m.position.set(sx * s / 2, 0.12, sz * s / 2); m.receiveShadow = true; g.add(m);
  });
  return g;
}
// the illusory edges your brain fills in (drawn faintly when we point them out)
function makeIllusoryEdges(s = 86) {
  const [c, g] = mkCanvas(256, 16); g.fillStyle = '#fff'; for (let x = 0; x < 256; x += 64) g.fillRect(x, 0, 40, 16);
  const tex = new THREE.CanvasTexture(c); tex.wrapS = THREE.RepeatWrapping; tex.repeat.set(s / 16, 1);
  const m = new THREE.MeshBasicMaterial({ map: tex, color: new THREE.Color(1.6, 1.5, 0.9), transparent: true, opacity: 0, depthWrite: false, toneMapped: false });
  const grp = new THREE.Group(); grp.material = m;
  for (const [x, z, ry] of [[0, s / 2, 0], [0, -s / 2, 0], [s / 2, 0, Math.PI / 2], [-s / 2, 0, Math.PI / 2]]) { const q = new THREE.Mesh(new THREE.PlaneGeometry(s - 22, 1.6), m); q.rotation.set(-Math.PI / 2, 0, ry); q.position.set(x, 0.35, z); grp.add(q); }
  return grp;
}
// a felt toy mouse
function makeMouse() { const g = new THREE.Group(); const felt = new THREE.MeshStandardMaterial({ color: 0x8c8a86, roughness: 1 });
  const body = new THREE.Mesh(new THREE.SphereGeometry(1, 24, 16), felt); body.scale.set(5, 3, 3.2); body.position.y = 2.8; body.castShadow = true; g.add(body);
  for (const s of [1, -1]) { const ear = new THREE.Mesh(new THREE.CircleGeometry(1.4, 20), new THREE.MeshStandardMaterial({ color: 0xd99aa0, roughness: 1, side: THREE.DoubleSide })); ear.position.set(2.6, 5.2, s * 1.6); ear.rotation.y = Math.PI / 2 - s * 0.3; g.add(ear); }
  const nose = new THREE.Mesh(new THREE.SphereGeometry(0.5, 12, 8), new THREE.MeshStandardMaterial({ color: 0xd06a7a })); nose.position.set(5, 2.9, 0); g.add(nose);
  const tail = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3([V(-4.8, 2.4, 0), V(-9, 1.2, 1.5), V(-13, 0.6, -1), V(-17, 0.4, 1)]), 30, 0.25, 6), new THREE.MeshStandardMaterial({ color: 0x5a554e, roughness: 0.9 })); g.add(tail);
  return g; }
// a plush round cat bed
function makeBed(set) { const g = new THREE.Group(); const m = pbrMat(set, { rep: [3, 1], rough: 1, color: 0xe8dccb });
  const rim = new THREE.Mesh(new THREE.TorusGeometry(24, 8, 24, 64), m); rim.rotation.x = Math.PI / 2; rim.position.y = 8; rim.scale.z = 1.3; rim.castShadow = rim.receiveShadow = true; g.add(rim);
  const pad = new THREE.Mesh(new THREE.CylinderGeometry(22, 23, 6, 64), pbrMat(set, { rep: [2, 2], rough: 1, color: 0xf3ece2 })); pad.position.y = 3; pad.receiveShadow = true; g.add(pad);
  return g; }
const priceTag = () => { const [c, g] = mkCanvas(256, 128); g.fillStyle = '#fff'; g.fillRect(0, 0, 256, 128); g.fillStyle = '#d62f2f'; g.font = '800 76px Nunito, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('$89', 128, 68); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; };

// ------------------------------------------------------------------ the cat
// mode: 'crouch' (low in a shape on the floor), 'box' (standing in the box, legs hidden), 'duck' (sinks down into the box)
function catDo(A, { at = V(0, 0, 0), yaw = 0, look = null, low = 0, t = 0, lookK = 0.8, pupil = 0.3 }) {
  poseCat(A.cat, { pos: at, yaw, height: -7 * low, pitch: -0.05 * low, look, lookK, tail: { up: -0.1, curl: 0.7, tip: 0.6, sway: 0.15, phase: t * 1.5 }, pupil });
}

// ------------------------------------------------------------------ sets
const Env = ({ map, bg = 0.8, env = 1, rot = 0 }) => <Environment map={map} background backgroundIntensity={bg} environmentIntensity={env} backgroundRotation={[0, rot, 0]} environmentRotation={[0, rot, 0]} />;
function Sun({ pos = [180, 260, 140], I = 3, color = 0xfff0dc, r = 140 }) {
  return <directionalLight castShadow position={pos} intensity={I} color={color} shadow-mapSize={[2048, 2048]} shadow-bias={-0.0004} shadow-normalBias={0.5} shadow-radius={5}
    shadow-camera-left={-r} shadow-camera-right={r} shadow-camera-top={r} shadow-camera-bottom={-r} shadow-camera-far={1500} />;
}
// the living-room floor with the paper shapes; o.shapes = [[kind, x, z]], o.cat = { at, low, look }
function Floor({ A, shot }) {
  const o = shot.opts || {};
  const floor = useMemo(() => pbrMat(A.wood, { rep: [7, 7], rough: 0.6 }), []);
  const shapes = useMemo(() => (o.shapes || []).map(([k, x, z]) => { const s = makeShape(k); s.position.set(x, 0, z); return s; }), []);
  const edges = useMemo(() => { const e = makeIllusoryEdges(); return e; }, []);
  useTick((t) => { const u = t - shot.t0; if (o.edges) edges.material.opacity = o.edges(u);
    if (o.drop) shapes.forEach((g, i) => { const k = E.out(clamp((u - 0.25 - i * 0.55) / 0.5)); g.position.y = 45 * (1 - k) * (1 - k); g.rotation.set(0.5 * (1 - k) * Math.sin(u * 9 + i), 0.6 * (1 - k), 0.4 * (1 - k)); g.visible = u > 0.2 + i * 0.55; });
    if (o.cat) { const c = typeof o.cat === 'function' ? o.cat(u, t) : o.cat; catDo(A, { ...c, t }); } });
  return (
    <>
      <Env map={A.room} bg={0.8} env={0.95} rot={o.rot ?? 0.8} />
      <Sun />
      <mesh rotation-x={-Math.PI / 2} receiveShadow material={floor}><planeGeometry args={[1400, 1400]} /></mesh>
      {shapes.map((s, i) => <primitive key={i} object={s} />)}
      {o.edges && <primitive object={edges} position={[(o.shapes?.[0]?.[1]) || 0, 0, (o.shapes?.[0]?.[2]) || 0]} />}
      {o.cat && <primitive object={A.cat.root} />}
      <ContactShadows position={[0, 0.2, 0]} scale={300} blur={2} opacity={0.4} far={40} resolution={1024} />
    </>
  );
}
// the box in the living room: the cat standing in it; a toy mouse; a big shadow passing; the cat bed with a price tag
function BoxSet({ A, shot }) {
  const o = shot.opts || {};
  const floor = useMemo(() => pbrMat(A.wood, { rep: [7, 7], rough: 0.6 }), []);
  const box = useMemo(() => makeBox(A.card), []);
  const mouse = useMemo(() => makeMouse(), []);
  const bed = useMemo(() => makeBed(A.fabric), []);
  const tag = useMemo(() => { const m = new THREE.Mesh(new THREE.PlaneGeometry(12, 6), new THREE.MeshStandardMaterial({ map: priceTag(), roughness: 0.6, side: THREE.DoubleSide })); return m; }, []);
  const shade = useMemo(() => { const m = new THREE.Mesh(new THREE.SphereGeometry(1, 24, 16), new THREE.MeshBasicMaterial({ colorWrite: false })); m.scale.set(95, 55, 45); m.castShadow = true; return m; }, []);
  useTick((t) => { const u = t - shot.t0;
    if (o.mouse) { const p = o.mouse(u); mouse.position.copy(p.pos); mouse.rotation.y = p.yaw; }
    if (o.shadow) { const k = o.shadow(u); shade.position.set(lerp(-200, 360, k), 120, 65); }
    if (o.cat) { const c = o.cat(u, t); catDo(A, { ...c, t }); } });
  const BOX_AT = o.boxAt || [0, 0, 0];
  return (
    <>
      <Env map={o.cool ? A.cool : A.room} bg={0.8} env={0.95} rot={o.rot ?? 0.8} />
      <Sun pos={o.sun || [180, 260, 140]} I={o.cool ? 2.2 : 3} color={o.cool ? 0xe2ecff : 0xfff0dc} />
      <mesh rotation-x={-Math.PI / 2} receiveShadow material={o.cool ? pbrMat(A.concrete, { rep: [6, 6], rough: 0.8, color: 0xcfd4d8 }) : floor}><planeGeometry args={[1400, 1400]} /></mesh>
      <primitive object={box} position={BOX_AT} rotation-y={o.boxYaw ?? 0} />
      {o.cat && <primitive object={A.cat.root} />}
      {o.mouse && <primitive object={mouse} />}
      {o.shadow && <primitive object={shade} />}
      {o.bed && <><primitive object={bed} position={o.bed} /><primitive object={tag} position={[o.bed[0] + 20, 17, o.bed[2] + 26]} rotation={[0, -0.3, 0.15]} /></>}
      {o.cage && <Cage />}
      <ContactShadows position={[0, 0.2, 0]} scale={300} blur={2} opacity={0.4} far={40} resolution={1024} />
    </>
  );
}
// a shelter kennel: wire mesh front and sides around the box
function Cage() {
  const g = useMemo(() => { const grp = new THREE.Group(); const m = new THREE.MeshStandardMaterial({ color: 0xb9bec4, metalness: 0.9, roughness: 0.35 });
    const W = 110, D = 80, H = 80;
    const bar = (a, b) => { const d = b.clone().sub(a); const c = new THREE.Mesh(new THREE.CylinderGeometry(0.35, 0.35, d.length(), 6), m); c.position.copy(a).add(b).multiplyScalar(0.5); c.quaternion.setFromUnitVectors(V(0, 1, 0), d.normalize()); c.castShadow = true; grp.add(c); };
    for (let x = -W / 2; x <= W / 2 + 0.1; x += 5) { bar(V(x, 0, D / 2), V(x, H, D / 2)); }
    for (let y = 0; y <= H + 0.1; y += 10) { bar(V(-W / 2, y, D / 2), V(W / 2, y, D / 2)); bar(V(-W / 2, y, -D / 2), V(-W / 2, y, D / 2)); bar(V(W / 2, y, -D / 2), V(W / 2, y, D / 2)); }
    for (let z = -D / 2; z <= D / 2 + 0.1; z += 5) { bar(V(-W / 2, 0, z), V(-W / 2, H, z)); bar(V(W / 2, 0, z), V(W / 2, H, z)); }
    for (let x = -W / 2; x <= W / 2 + 0.1; x += 5) bar(V(x, H, -D / 2), V(x, H, D / 2));
    const back = new THREE.Mesh(new THREE.PlaneGeometry(W, H), new THREE.MeshStandardMaterial({ color: 0xdfe3e6, roughness: 0.8 })); back.position.set(0, H / 2, -D / 2); back.receiveShadow = true; grp.add(back);
    return grp; }, []);
  return <primitive object={g} />;
}
// thermal: the box with a cat asleep inside, warm air held in by the cardboard (the scan's fleece is cropped to the box's floor)
function BoxThermal({ A, shot }) {
  const { scene } = useThree();
  const box = useMemo(() => { const b = makeBox(A.card); b.traverse((m) => { if (m.isMesh) { m.material = thermalMat({ t0: 25, t1: 31, hot: V(0, 8, 0), r: 26, nz: 0.08, edge: 2.5 }); m.castShadow = false; } }); return b; }, []);
  const nap = useMemo(() => { const c = A.nap.clone(); c.traverse((m) => { if (m.isMesh) m.material = thermalScanMat(m.material.map, { tCat: 29.5, tHot: 36.5, hot: V(0, 9, 0), r: 18, edge: 4.5, tBg: 22, warmBg: 6, kind: 'blue', clip: [26.5, 18.5] }); }); return c; }, []);
  const floor = useMemo(() => thermalMat({ t0: 21.5, nz: 0.08 }), []);
  useLayoutEffect(() => { scene.background = new THREE.Color(0x0b0418); scene.environment = null; }, []);
  return (
    <>
      <mesh rotation-x={-Math.PI / 2} material={floor}><planeGeometry args={[1400, 1400]} /></mesh>
      <primitive object={box} />
      <primitive object={nap} position={[0, 0.6, 0]} rotation-y={0.3} />
    </>
  );
}
function BoxNap({ A, shot }) {
  const box = useMemo(() => makeBox(A.card), []);
  const floor = useMemo(() => pbrMat(A.wood, { rep: [7, 7], rough: 0.6 }), []);
  return (
    <>
      <Env map={A.room} bg={0.8} env={0.95} rot={1.6} />
      <Sun pos={[120, 240, 200]} I={2.8} color={0xffe6c8} />
      <mesh rotation-x={-Math.PI / 2} receiveShadow material={floor}><planeGeometry args={[1400, 1400]} /></mesh>
      <primitive object={box} />
      <primitive object={A.nap} position={[0, 0.6, 0]} rotation-y={0.3} />
    </>
  );
}

// ------------------------------------------------------------------ shots (times follow the narration)
const S = [];
const add = (id, t0, t1, Scene, cam, extra = {}) => S.push({ id, t0, t1, Scene, cam, ...extra });
const KZ = [['kanizsa', 0, 0]];
const CROUCH = (u, t) => ({ at: V(-4, 0, 2), yaw: 0.75, low: 1, look: V(40, 4, -10), lookK: 0.5 });
// the loop frame: straight down on the cat crouched inside the illusory square, turning
const HOOK = orbit({ c: V(0, 4, 0), r0: 10, r1: 40, a0: -60, a1: 15, h0: 420, h1: 285, fov0: 34, fov1: 34, dur: 1.75, en: 'zoom', roll0: -20, roll1: 0 });
add('hook', 0, 1.75, Floor, whip(HOOK, { outDur: 0.15, outAng: 35, dur: 1.75 }), { opts: { shapes: KZ, cat: CROUCH }, minSamples: 2 });
add('notthere', 1.75, 3.9, Floor, keys([[0, { pos: V(190, 70, 190), target: V(0, 8, 0), fov: 32 }], [2.15, { pos: V(130, 85, 140), target: V(0, 8, 0), fov: 32 }, 'zoom']]),
  { opts: { shapes: KZ, cat: CROUCH, rot: 2.4 } });
add('study', 3.9, 6.0, Floor, whip(keys([[0, { pos: V(-60, 520, 140), target: V(0, 0, 20), fov: 36 }], [2.1, { pos: V(0, 600, 60), target: V(0, 0, 0), fov: 38 }, 'zoom']]), { inDur: 0.2, inAng: 40 }),
  { opts: { shapes: [['square', 0, -125], ['kanizsa', 0, 0], ['control', 0, 125]] }, Overlay: ({ u, t, shot }) => <><Label text="2021 STUDY" y={250} u={u} a={0.2} size={96} /><Pin shot={shot} t={t} u={u} a={0.8} at={V(43, 0, -125)} text="SQUARE" dx={150} dy={-60} size={46} /><Pin shot={shot} t={t} u={u} a={1.0} at={V(43, 0, 0)} text="ILLUSION" dx={150} dy={-60} size={46} /><Pin shot={shot} t={t} u={u} a={1.2} at={V(43, 0, 125)} text="CONTROL" dx={150} dy={-60} size={46} /></> });
add('paper', 6.0, 8.45, Floor, keys([[0, { pos: V(300, 210, 40), target: V(0, 0, 0), fov: 38 }], [2.45, { pos: V(250, 260, 20), target: V(0, 0, 0), fov: 40 }, 'zoom']]),
  { opts: { shapes: [['square', 0, -125], ['kanizsa', 0, 0], ['control', 0, 125]], drop: true, rot: 2.0 }, minSamples: 2 });
add('illusion', 8.45, 10.15, Floor, whip(orbit({ c: V(0, 0, 0), r0: 8, r1: 30, a0: 40, a1: 0, h0: 520, h1: 390, fov0: 34, fov1: 34, dur: 1.7, en: 'zoom' }), { inDur: 0.2, inAng: -40 }),
  { opts: { shapes: KZ }, Overlay: ({ u }) => <Label text="ILLUSION" y={330} u={u} a={0.2} size={100} /> });
add('trick', 10.15, 13.6, Floor, orbit({ c: V(0, 0, 0), r0: 30, r1: 8, a0: 0, a1: -40, h0: 390, h1: 345, fov0: 34, fov1: 34, dur: 3.45, en: 'io' }),
  { opts: { shapes: KZ, edges: (u) => clamp((u - 1.2) / 0.6) * (0.75 + 0.25 * Math.sin(u * 6)) }, minSamples: 2 });
add('satin', 13.6, 16.75, Floor, whip(keys([[0, { pos: V(-150, 130, 160), target: V(0, 8, 0), fov: 32 }], [3.15, { pos: V(110, 160, 170), target: V(0, 8, 0), fov: 32 }, 'io']]), { inDur: 0.2, inAng: 40 }),
  { opts: { shapes: KZ, cat: (u) => ({ at: V(-4, 0, 2), yaw: 0.75 + 0.1 * Math.sin(u), low: 1, look: V(-60 + 40 * u, 6, 40), lookK: 0.6 }) },
    Overlay: ({ u }) => <><Tag text="ILLUSION" x={300} y={330} u={u} a={0.6} bg="rgba(30,30,30,0.8)" size={56} /><Tag text="≈" x={540} y={330} u={u} a={1.0} bg="rgba(0,0,0,0)" size={70} /><Tag text="REAL SQUARE" x={800} y={330} u={u} a={1.3} bg="rgba(200,150,60,0.9)" size={56} /></> });
add('outline', 16.75, 19.75, Floor, orbit({ c: V(0, 6, 0), r0: 135, r1: 100, a0: 210, a1: 160, h0: 190, h1: 145, fov0: 32, fov1: 30, dur: 3.0, en: 'zoom' }),
  { opts: { shapes: [['square', 0, 0]], cat: (u) => ({ at: V(0, 0, 0), yaw: 1.2, low: 0.8, look: V(-80, 10, 60), lookK: 0.6 }), rot: 3.0 } });
const IN_BOX = (lookAt) => (u, t) => ({ at: V(0, 8, 0), yaw: 0, low: 0.3, look: lookAt(u), lookK: 0.9 });
add('ambush', 19.75, 22.25, BoxSet, whip(keys([[0, { pos: V(150, 16, 70), target: V(20, 30, 0), fov: 30 }], [2.5, { pos: V(95, 22, 52), target: V(22, 30, 0), fov: 28 }, 'zoom']]), { inDur: 0.2, inAng: -35 }),
  { opts: { cat: IN_BOX((u) => V(90, 0, 120 - 90 * u)), mouse: (u) => ({ pos: V(80, 0, 130 - 95 * u), yaw: Math.PI / 2 + 0.2 }) } });
add('bigger', 22.25, 23.95, BoxSet, keys([[0, { pos: V(110, 120, 120), target: V(0, 20, 0), fov: 34 }], [1.7, { pos: V(80, 90, 95), target: V(0, 16, 0), fov: 34 }, 'zoom']]),
  { opts: { cat: (u) => ({ at: V(0, 8 - 9 * E.io(seg(u, 0.5, 1.0)), 0), yaw: 0, low: 0.3 + 0.7 * E.io(seg(u, 0.5, 1.0)), look: V(40, 120, 0), lookK: 0.8 }), shadow: (u) => E.io(seg(u, 0.1, 1.5)) } });
add('shelter', 23.95, 27.4, BoxSet, whip(orbit({ c: V(0, 22, 0), r0: 190, r1: 140, a0: 25, a1: -10, h0: 60, h1: 48, fov0: 32, fov1: 30, dur: 3.45, en: 'zoom' }), { inDur: 0.2, inAng: 40 }),
  { opts: { cool: true, cage: true, cat: IN_BOX(() => V(200, 30, 200)), rot: 1.2 },
    Overlay: ({ u }) => { const k = clamp((u - 1.0) / 2.0); const lvl = 0.85 - 0.6 * E.io(k); return (<>
      <Label text="SHELTER STUDY" y={300} u={u} a={0.15} size={80} />
      <div style={{ position: 'absolute', left: 140, top: 1340, width: 800, height: 44, borderRadius: 22, background: 'rgba(0,0,0,0.45)', border: '4px solid #fff', opacity: clamp(u * 3) }}>
        <div style={{ width: `${lvl * 100}%`, height: '100%', borderRadius: 18, background: `hsl(${120 * (1 - lvl)}, 85%, 50%)` }} /></div>
      <div style={{ position: 'absolute', left: 140, top: 1280, fontFamily: 'Nunito', fontWeight: 800, fontSize: 46, color: '#fff', textShadow: '0 3px 10px #000', opacity: clamp(u * 3) }}>STRESS</div></>); } });
add('heat', 27.4, 29.3, BoxThermal, keys([[0, { pos: V(150, 250, 180), target: V(0, 6, 0), fov: 34 }], [1.9, { pos: V(112, 190, 136), target: V(0, 6, 0), fov: 34 }, 'zoom']]),
  { Overlay: ({ u }) => <ThermalHUD u={u} /> });
add('bed', 29.3, 31.3, BoxSet, whip(keys([[0, { pos: V(-240, 90, 200), target: V(-50, 12, 0), fov: 32 }], [2.0, { pos: V(-170, 85, 170), target: V(-45, 14, 0), fov: 32 }, 'zoom']]), { inDur: 0.2, inAng: -40 }),
  { opts: { bed: [-90, 0, 10], cat: IN_BOX((u) => V(-70, 10, 40)), rot: 2.2 } });
add('cameIn', 31.3, 32.9, BoxSet, keys([[0, { pos: V(-60, 60, 130), target: V(-20, 18, 0), fov: 32 }], [1.6, { pos: V(20, 52, 110), target: V(0, 24, 0), fov: 30 }, 'zoom']]),
  { opts: { bed: [-90, 0, 10], cat: IN_BOX((u) => V(80, 34, 120)), rot: 2.2 } });
const END = 1012 / 30;
add('loop', 32.9, END, Floor, (u) => { const k = E.quart(clamp(u / (END - 32.9))); const a = HOOK(0); return { ...a, pos: a.pos.clone().add(V(0, 140 * (1 - k), 0)), target: a.target.clone().add(V(-50 * (1 - k), 0, 0)), roll: a.roll - 0.6 * (1 - k) }; },
  { opts: { shapes: KZ, cat: CROUCH }, minSamples: 3 });

export const BX_FRAMES = 1012;
export const Boxes = makeShort({ key: 'bx', shots: S, load, look: { bloom: 0.3, grain: 0.2 } });
