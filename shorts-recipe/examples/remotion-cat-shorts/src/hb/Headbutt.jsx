// #31 "Why cats headbutt you" — bunting: scent glands on the cheeks, chin and forehead rub a chemical message onto you;
// cats that live together rub on each other into one shared group smell, so it's a sign of trust; you wash it off, so
// they top it up. Scent is invisible: in the "if you could see it" shots it is drawn as a warm glow (an illustration).
// The rigged real cat (CC BY), a second copy recoloured as a silver tabby, a scanned hand and forearm (CC BY),
// a pair of sneakers scanned by the Smithsonian (CC0), a Poly Haven chair (CC0), Poly Haven HDRIs and ambientCG textures. Units: cm.
import { useMemo, useLayoutEffect } from 'react';
import { useThree } from '@react-three/fiber';
import { Environment, ContactShadows } from '@react-three/drei';
import * as THREE from 'three';
import { makeShort, useTick } from '../engine/Stage.jsx';
import { keys, orbit, whip } from '../engine/cam.js';
import { Tag, Pin, Label } from '../engine/ui.jsx';
import { V, E, clamp, lerp, seg, smooth, loadHDR, loadACG, pbrMat, loadGLB, makeRealCat, poseCat, recolorCat, silverTabby, glowMotes } from '../kit/kit.js';
import { addJaw, setFace, tagEyes } from '../kit/face.js';
import { makeScent, addScentGlow, addGlands, setGlands, glandAt } from '../kit/glow.js';

async function load() {
  const [lounge, hall] = await Promise.all(['wooden_lounge_4k.hdr', 'entrance_hall_4k.hdr'].map(loadHDR));
  const [wood, tiles] = await Promise.all(['WoodFloor051', 'Tiles107'].map(loadACG));
  const cat = await makeRealCat({ furOpts: { shells: 16 } }); poseCat(cat, {}); addJaw(cat); tagEyes(cat); addGlands(cat, makeScent(0xffa236));
  const cat2 = await makeRealCat({ furOpts: { shells: 14 } }); poseCat(cat2, {}); addJaw(cat2); tagEyes(cat2); recolorCat(cat2, silverTabby); addGlands(cat2, makeScent(0xffa236));
  const hg = await loadGLB('new/hand_bc.glb'); const hand = new THREE.Group(); const hs = hg.scene; hs.scale.setScalar(0.1); hs.updateMatrixWorld(true);
  const hb = new THREE.Box3().setFromObject(hs); const hc = hb.getCenter(new THREE.Vector3()); hs.position.set(-hc.x, -hb.min.y, -hc.z); hand.add(hs);
  const handScent = makeScent(0xffa236);
  hs.traverse((o) => { if (o.isMesh) { o.material.roughness = 0.55; o.castShadow = o.receiveShadow = true; addScentGlow(o.material, handScent, 'hand'); } });
  const ch = await loadGLB('dining_chair_02/dining_chair_02_1k.gltf'); const chair = ch.scene; chair.scale.setScalar(100);
  const chairScent = makeScent(0xffa236); chair.traverse((o) => { if (o.isMesh) addScentGlow(o.material, chairScent, 'chair'); });
  const sn = await loadGLB('si/sneakers.glb'); const pair = sn.scene; pair.scale.setScalar(100); pair.updateMatrixWorld(true);
  const sb = new THREE.Box3().setFromObject(pair); const scn = sb.getCenter(new THREE.Vector3()); pair.position.set(-scn.x, -sb.min.y, -scn.z); const shoes = new THREE.Group(); shoes.add(pair);
  return { lounge, hall, wood, tiles, cat, cat2, hand, handScent, chair, chairScent, shoes };
}

// ------------------------------------------------------------------ helpers
const Env = ({ map, bg = 0.8, env = 1, rot = 0 }) => <Environment map={map} background={bg > 0} backgroundIntensity={bg} environmentIntensity={env} backgroundRotation={[0, rot, 0]} environmentRotation={[0, rot, 0]} />;
function Sun({ pos = [180, 260, 140], I = 3, color = 0xfff0dc, r = 140 }) {
  return <directionalLight castShadow position={pos} intensity={I} color={color} shadow-mapSize={[2048, 2048]} shadow-bias={-0.0004} shadow-normalBias={0.5} shadow-radius={5}
    shadow-camera-left={-r} shadow-camera-right={r} shadow-camera-top={r} shadow-camera-bottom={-r} shadow-camera-far={1500} />;
}
// the hand: palm down, fingers pointing back at the cat (-x), at cat-head height
const HAND_AT = V(61.5, 22.5, 0.5);
const HAND_ROT = new THREE.Euler(-Math.PI / 2, Math.PI / 2, 0, 'YXZ');
// where a cat's face leaves scent on the hand: the back of the fingers and the knuckles (a smear, revealed in order)
const SMEAR = [];
for (let i = 0; i < 18; i++) { const a = i / 17; SMEAR.push(V(HAND_AT.x - 29 + 14 * a, HAND_AT.y + 1.6 + 0.6 * Math.sin(a * 3), -4.5 + 9 * ((i * 7) % 18) / 17)); }
function setSmear(sc, amount, k) { sc.pts.forEach((p, i) => { const on = i < SMEAR.length ? clamp(amount * SMEAR.length - i) : 0; const q = SMEAR[i] || V(0, -1e5, 0); p.set(q.x, on > 0 ? q.y : -1e5, q.z, 1.2 + 1.6 * on); }); sc.k.value = k; }
// the chair leg the cat has rubbed
const CHAIR_AT = V(-30, 0, -40);
function setChair(sc, k) { const L = [V(-30 + 19, 12, -40 + 19), V(-30 + 19, 20, -40 + 19), V(-30 + 19, 28, -40 + 19), V(-30 - 19, 16, -40 + 19), V(-30 - 19, 24, -40 + 19)];
  sc.pts.forEach((p, i) => { const q = L[i]; if (q) p.set(q.x, q.y, q.z, 3.2); else p.set(0, -1e5, 0, 1); }); sc.k.value = k; }

// a bunt: push forward and up into the hand, then turn the cheek along it. x = phase 0..1 of one bump
function bunt(x) {
  const rise = E.out(clamp(x / 0.3)), fall = E.io(clamp((x - 0.72) / 0.28));
  const push = rise * (1 - fall), rub = Math.sin(clamp((x - 0.25) / 0.5) * Math.PI);
  return { push, rub };
}
// scent vision: the room goes dark and cold, the scent glows. sv 0..1
function Lights({ sv = 0, sun = [120, 220, 160] }) {
  return (<>
    <Sun pos={sun} I={2.6 * (1 - 0.9 * sv)} color={0xffe8d0} r={120} />
    <ambientLight intensity={0.6 * sv} color={0x3050a0} />
    <pointLight position={[40, 60, 60]} intensity={9000 * sv} color={0x5070ff} distance={300} />
  </>);
}

// ------------------------------------------------------------------ sets
// the living room: the cat, the hand, a chair; o.cat(u, t, cat) -> pose; o.sv(u) scent vision; o.mark(u) the smear on the hand
function Room({ A, shot }) {
  const o = shot.opts || {};
  const floor = useMemo(() => pbrMat(A.wood, { rep: [6, 6], rough: 0.55 }), []);
  useTick((t) => { const u = t - shot.t0; const sv = o.sv ? o.sv(u) : 0;
    const c = o.cat ? o.cat(u, t, A.cat) : { at: V(-300, 0, 0) };
    poseCat(A.cat, { pos: c.at || V(0, 0, 0), yaw: c.yaw ?? 0, look: c.look, lookK: c.lookK ?? 0.9, headTilt: c.tilt ?? 0, height: c.height ?? 0, walk: c.walk, tail: { up: 0.75, curl: 0.25, tip: 0.6, sway: 0.15, phase: t * 1.3 }, pupil: c.pupil ?? 0.35 });
    setFace(A.cat, { open: 0, squint: c.squint ?? 0.25 }); setGlands(A.cat, { ...(c.glands || {}), k: o.glandK ?? lerp(1.2, 2.6, sv) });
    setSmear(A.handScent, o.mark ? o.mark(u) : 0, lerp(0.9, 3.2, sv) * (o.fade ? 1 - o.fade(u) : 1));
    setChair(A.chairScent, o.chair ? lerp(0, 3, sv) : 0);
    if (o.hand) { const h = o.hand(u, t); A.hand.position.copy(HAND_AT).add(h.off || V(0, 0, 0)); A.hand.rotation.copy(HAND_ROT); }
  });
  const sv0 = o.sv ? o.sv(0.5) : 0;
  return (
    <>
      <Env map={A.lounge} bg={0.75 * (1 - 0.92 * sv0)} env={0.95 * (1 - 0.85 * sv0)} rot={o.rot ?? 0.6} />
      <Lights sv={sv0} />
      <mesh rotation-x={-Math.PI / 2} receiveShadow material={floor}><planeGeometry args={[1400, 1400]} /></mesh>
      <primitive object={A.cat.root} />
      {o.hand && <primitive object={A.hand} />}
      {o.chair && <primitive object={A.chair} position={CHAIR_AT.toArray()} rotation-y={0.4} />}
      {o.water && <Water u0={shot.t0} />}
      <ContactShadows position={[0, 0.2, 0]} scale={300} blur={2} opacity={0.4} far={40} resolution={1024} />
    </>
  );
}
// water falling on the back of the hand (washing)
function Water({ u0 }) {
  const D = useMemo(() => { const n = 160; const m = new THREE.InstancedMesh(new THREE.SphereGeometry(1, 10, 8), new THREE.MeshPhysicalMaterial({ color: 0xbfe4ff, roughness: 0.05, transmission: 0.8, thickness: 0.3, ior: 1.33, emissive: 0x3060a0, emissiveIntensity: 0.6 }), n);
    const it = []; let sd = 3; const r = () => ((sd = (sd * 16807) % 2147483647) / 2147483647); for (let i = 0; i < n; i++) it.push({ x: HAND_AT.x - 22 + 6 * (r() - 0.5), z: 0.5 + 6 * (r() - 0.5), ph: r(), s: 0.25 + 0.3 * r() });
    const stream = new THREE.Mesh(new THREE.CylinderGeometry(0.7, 0.9, 60, 16, 1, true), new THREE.MeshPhysicalMaterial({ color: 0xd8f0ff, roughness: 0.02, transmission: 0.9, thickness: 0.5, ior: 1.33, transparent: true, opacity: 0.85, emissive: 0x2a5aa0, emissiveIntensity: 0.5 }));
    stream.visible = false; return { m, it, stream }; }, []);
  const M = new THREE.Matrix4(), q = new THREE.Quaternion();
  useTick((t) => { D.it.forEach((p, i) => { const k = ((t * 2.2 + p.ph) % 1); const y = HAND_AT.y + 2.4 + 40 * (1 - k); M.compose(V(p.x + 4 * (p.ph - 0.5), y, p.z), q, new THREE.Vector3(0.35, 2.4, 0.35).multiplyScalar(p.s * 1.4)); D.m.setMatrixAt(i, M); }); D.m.instanceMatrix.needsUpdate = true; });
  return <><primitive object={D.m} /><primitive object={D.stream} /></>;
}
// two cats rubbing heads (allorubbing): the orange cat and the silver tabby, side by side, facing opposite ways
function Pair({ A, shot }) {
  const o = shot.opts || {};
  const floor = useMemo(() => pbrMat(A.wood, { rep: [6, 6], rough: 0.55 }), []);
  const motes = useMemo(() => { const m = glowMotes(160, 0xffb050, 1.1); m.material.opacity = 0.9; return m; }, []);
  useTick((t) => { const u = t - shot.t0; const sv = o.sv ? o.sv(u) : 0; const w = Math.sin(t * 2.4);
    const hA = new THREE.Vector3(), hB = new THREE.Vector3();
    poseCat(A.cat, { pos: V(0 + 1.2 * w, 0, -3.8), yaw: 0.06, look: V(30, 24 + 2 * w, 6), lookK: 0.7, headTilt: 0.3 * w, tail: { up: 0.8, curl: 0.2, tip: 0.6, sway: 0.2, phase: t * 1.5 }, pupil: 0.35 });
    poseCat(A.cat2, { pos: V(50 - 1.2 * w, 0, 3.8), yaw: Math.PI + 0.06, look: V(20, 24 - 2 * w, -6), lookK: 0.7, headTilt: -0.3 * w, tail: { up: 0.8, curl: 0.2, tip: 0.6, sway: 0.2, phase: t * 1.6 + 1 }, pupil: 0.35 });
    setFace(A.cat, { squint: 0.55 }); setFace(A.cat2, { squint: 0.55 });
    const gk = { cheek: 1, chin: 0.6, forehead: 0.8, k: lerp(0.6, 2.6, sv) }; setGlands(A.cat, gk); setGlands(A.cat2, gk);
    A.cat.head.getWorldPosition(hA); A.cat2.head.getWorldPosition(hB); const mid = hA.clone().lerp(hB, 0.5); const pa = motes.userData.pa;
    motes.userData.seeds.forEach(([a, b, c], i) => { const ph = t * (0.6 + 0.8 * a) + 6.28 * b; const R = 4 + 14 * c; pa[i * 3] = mid.x + R * Math.cos(ph) * 1.4; pa[i * 3 + 1] = mid.y - 4 + 10 * ((a * 7 + t * 0.15) % 1); pa[i * 3 + 2] = mid.z + R * Math.sin(ph); });
    motes.geometry.attributes.position.needsUpdate = true; motes.visible = sv > 0.2;
  });
  const sv0 = o.sv ? o.sv(0.5) : 0;
  return (
    <>
      <Env map={A.lounge} bg={0.75 * (1 - 0.92 * sv0)} env={0.95 * (1 - 0.85 * sv0)} rot={o.rot ?? 2.2} />
      <Lights sv={sv0} />
      <mesh rotation-x={-Math.PI / 2} receiveShadow material={floor}><planeGeometry args={[1400, 1400]} /></mesh>
      <primitive object={A.cat.root} />
      <primitive object={A.cat2.root} />
      <primitive object={motes} />
      <ContactShadows position={[0, 0.2, 0]} scale={300} blur={2} opacity={0.4} far={40} resolution={1024} />
    </>
  );
}
// the front door: your shoes land on the tiles and the cat comes running down the hall
function Home({ A, shot }) {
  const o = shot.opts || {};
  const floor = useMemo(() => pbrMat(A.tiles, { rep: [5, 5], rough: 0.4 }), []);
  const path = (s) => ({ pos: V(-160 + s, 0, 0), yaw: 0 });
  useTick((t) => { const u = t - shot.t0; const s = o.s(u);
    poseCat(A.cat, { walk: { s, at: path, stride: 44, duty: 0.5, lift: 4 }, look: V(80, 18, 0), lookK: 0.5, tail: { up: 0.9, curl: 0.15, tip: 0.5, sway: 0.15, phase: t * 3 }, pupil: 0.5 });
    setFace(A.cat, { squint: 0 }); setGlands(A.cat, {});
    const k = E.out(clamp(u / 0.35)); A.shoes.position.set(18, 26 * (1 - k) * (1 - k), 30); A.shoes.rotation.set(0.5 * (1 - k), 0.6 + 0.4 * (1 - k), 0.3 * (1 - k)); });
  return (
    <>
      <Env map={A.hall} bg={0.8} env={1} rot={o.rot ?? 1.2} />
      <Sun pos={[-120, 220, 160]} I={2.2} color={0xfff0dc} r={160} />
      <mesh rotation-x={-Math.PI / 2} receiveShadow material={floor}><planeGeometry args={[1400, 1400]} /></mesh>
      <primitive object={A.cat.root} />
      <primitive object={A.shoes} />
      <ContactShadows position={[0, 0.2, 0]} scale={400} blur={2} opacity={0.45} far={40} resolution={1024} />
    </>
  );
}

// ------------------------------------------------------------------ shots (times follow the narration)
const S = [];
const add = (id, t0, t1, Scene, cam, extra = {}) => S.push({ id, t0, t1, Scene, cam, ...extra });
const END = 936 / 30;
// the bunt into the hand: a bump every 1.5 s; the hand gives a little
const BUNT = (period = 1.5, ph = 0) => (u, t, cat) => { const { push, rub } = bunt(((u + ph) / period) % 1);
  return { at: V(-1 + 3.2 * push, 0, 0.3 * rub), look: V(34, 25 + 3 * push, 0.5 + 1.5 * rub), lookK: 1, tilt: -0.45 * rub, squint: 0.35 + 0.4 * push, glands: { cheek: 0.6 * rub, forehead: 0.6 * push, chin: 0 } }; };
const HAND_GIVE = (period = 1.5, ph = 0) => (u) => { const { push } = bunt(((u + ph) / period) % 1); return { off: V(1.2 * push, 0.6 * push, 0) }; };
const HOOK = keys([[0, { pos: V(34, 29, 46), target: V(30, 24.5, 0), fov: 30 }], [2.9, { pos: V(36, 28, 38), target: V(30.5, 24.5, 0), fov: 28 }, 'zoom']]);
add('hook', 0, 2.9, Room, whip(HOOK, { outDur: 0.16, outAng: 30, dur: 2.9 }), { opts: { hand: HAND_GIVE(), cat: BUNT(), mark: () => 0 }, minSamples: 2 });
add('mark', 2.9, 4.25, Room, whip(keys([[0, { pos: V(46, 40, 26), target: V(41, 24, 0), fov: 30 }], [1.35, { pos: V(44, 36, 20), target: V(40, 24, 0), fov: 28 }, 'zoom']]), { inDur: 0.18, inAng: -30 }),
  { opts: { hand: HAND_GIVE(1.5, 0.75), cat: BUNT(1.5, 0.75), mark: (u) => 0.3 + 0.7 * clamp(u / 0.9), sv: () => 0.85 }, Overlay: ({ u }) => <Tag text="MARKED" x={540} y={420} u={u} a={0.35} size={70} bg="rgba(255,150,40,0.85)" /> });
const GL = (u, t, cat) => ({ at: V(0, 0, 0), look: V(60, 26, 18), lookK: 0.55, tilt: 0.05 * Math.sin(t), squint: 0.3, glands: { cheek: clamp((u + 4.25 - 5.85) / 0.3), chin: clamp((u + 4.25 - 6.55) / 0.3), forehead: clamp((u + 4.25 - 7.15) / 0.3) } });
add('glands1', 4.25, 5.75, Room, whip(orbit({ c: V(25, 25, 0), r0: 46, r1: 38, a0: 60, a1: 75, h0: 4, h1: 3, fov0: 28, fov1: 26, dur: 1.5, en: 'zoom' }), { inDur: 0.18, inAng: 30 }),
  { opts: { cat: GL, sv: () => 0.3, glandK: 4 }, Overlay: ({ u }) => <Label text="SCENT GLANDS" y={360} u={u} a={0.4} size={100} /> });
add('glands2', 5.75, 8.15, Room, orbit({ c: V(25, 25, 1), r0: 34, r1: 30, a0: 80, a1: 120, h0: 5, h1: 3, fov0: 28, fov1: 26, dur: 2.4, en: 'io' }),
  { opts: { cat: GL, rot: 1.2, sv: () => 0.3, glandK: 4 }, Overlay: ({ u, t, shot, A }) => <>
    <Pin shot={shot} t={t} u={u} a={0.15} at={glandAt(A.cat, 'cheekL')} text="CHEEKS" dx={190} dy={150} size={56} dot="#ffa236" />
    <Pin shot={shot} t={t} u={u} a={0.85} at={glandAt(A.cat, 'chin')} text="CHIN" dx={-150} dy={190} size={56} dot="#ffa236" />
    <Pin shot={shot} t={t} u={u} a={1.45} at={glandAt(A.cat, 'forehead')} text="FOREHEAD" dx={-120} dy={-200} size={56} dot="#ffa236" /></> });
add('bump', 8.15, 10.9, Room, whip(keys([[0, { pos: V(40, 30, 26), target: V(33, 25, 1), fov: 28 }], [2.75, { pos: V(36, 29, 21), target: V(32, 25, 1), fov: 26 }, 'zoom']]), { inDur: 0.18, inAng: 30 }),
  { opts: { hand: HAND_GIVE(2.6), cat: BUNT(2.6), mark: (u) => clamp(u / 2.4), sv: () => 0.35 } });
add('see', 10.9, 13.85, Room, whip(keys([[0, { pos: V(44, 36, 18), target: V(44, 24, 0), fov: 30 }], [2.95, { pos: V(78, 70, 120), target: V(20, 18, -10), fov: 32 }, 'zoom']]), { inDur: 0.18, inAng: -30 }),
  { opts: { hand: () => ({}), cat: (u, t) => ({ at: V(-20, 0, 25), yaw: 0.3, look: V(40, 22, 0), lookK: 0.5, glands: { cheek: 1, chin: 1, forehead: 1 } }), mark: () => 1, chair: true, sv: (u) => E.out(clamp(u / 0.5)) } });
const PAIR_CAM = orbit({ c: V(25, 22, 0), r0: 72, r1: 58, a0: -25, a1: 15, h0: 38, h1: 30, fov0: 30, fov1: 28, dur: 3.5, en: 'zoom' });
add('two', 13.85, 17.35, Pair, whip(PAIR_CAM, { inDur: 0.2, inAng: 35 }), { opts: {} });
add('family', 17.35, 19.75, Pair, whip(orbit({ c: V(25, 22, 0), r0: 70, r1: 58, a0: 120, a1: 150, h0: 30, h1: 22, fov0: 30, fov1: 28, dur: 2.4, en: 'zoom' }), { inDur: 0.2, inAng: -35 }),
  { opts: { sv: () => 1, rot: 0.5 }, Overlay: ({ u }) => <Label text="FAMILY SMELL" y={360} u={u} a={1.25} size={100} color="#ffd9a0" /> });
// POV: the forehead into the lens
const POV_CAT = (u, t) => { const k = E.io(clamp(u / 1.1)), b = Math.exp(-((u - 1.15) ** 2) / 0.03); return { at: V(-14 + 13 * k + 2 * b, 0, 0), look: V(60, 22 - 4 * b, 0), lookK: 0.8, tilt: 0.12 * b, squint: 0.3 + 0.5 * b, glands: { forehead: b, cheek: 0, chin: 0 } }; };
add('pov', 19.75, 21.95, Room, (u) => { const b = Math.exp(-((u - 1.15) ** 2) / 0.02); return { pos: V(40 + 1.2 * b, 27 + 0.6 * b * Math.sin(u * 60), 0.5), target: V(20, 25.5, 0), fov: 34, roll: 0.06 * b, near: 0.5 }; },
  { opts: { cat: POV_CAT, rot: 2.6 }, Overlay: ({ u }) => <Tag text="YOU'RE ONE OF US" x={540} y={420} u={u} a={1.25} size={66} bg="rgba(255,150,40,0.85)" /> });
add('trust', 21.95, 23.9, Room, whip(keys([[0, { pos: V(44, 26, 14), target: V(27, 25, 0), fov: 28 }], [1.95, { pos: V(40, 26, 9), target: V(27, 25.5, 0), fov: 26 }, 'zoom']]), { inDur: 0.18, inAng: 30 }),
  { opts: { rot: 2.6, cat: (u) => ({ at: V(0, 0, 0), look: V(60, 26, 6), lookK: 0.6, squint: 0.2 + 0.75 * Math.sin(clamp((u - 0.5) / 1.1) * Math.PI) }) }, Overlay: ({ u }) => <Label text="TRUST" y={360} u={u} a={1.1} size={120} /> });
add('wash', 23.9, 26.35, Room, whip(keys([[0, { pos: V(52, 44, 30), target: V(42, 24, 0), fov: 30 }], [2.45, { pos: V(48, 38, 24), target: V(41, 24, 0), fov: 28 }, 'zoom']]), { inDur: 0.18, inAng: -30 }),
  { opts: { hand: () => ({}), mark: () => 1, fade: (u) => E.io(clamp((u - 0.3) / 1.8)), sv: () => 0.9, water: true }, Overlay: ({ u }) => <Tag text="EVERY DAY" x={540} y={420} u={u} a={0.4} size={66} /> });
add('topup', 26.35, 27.45, Room, keys([[0, { pos: V(42, 32, 30), target: V(33, 24, 0), fov: 28 }], [1.1, { pos: V(40, 30, 26), target: V(33, 24, 0), fov: 27 }, 'zoom']]),
  { opts: { hand: HAND_GIVE(1.1, 0.1), cat: BUNT(1.1, 0.1), mark: (u) => clamp(u / 0.9), sv: () => 0.55 } });
add('home', 27.45, 30.05, Home, whip(keys([[0, { pos: V(46, 16, 58), target: V(-40, 12, 0), fov: 32 }], [2.6, { pos: V(38, 14, 46), target: V(-20, 13, 0), fov: 30 }, 'zoom']]), { inDur: 0.2, inAng: 35 }),
  { opts: { s: (u) => 40 + 95 * u, rot: 1.2 } });
// the loop: the cat arrives at the hand; land on the opening frame
add('loop', 30.05, END, Room, (u, t) => { const k = E.quart(clamp(u / (END - 30.05))); const a = HOOK(0); return { ...a, pos: a.pos.clone().add(V(14 * (1 - k), 8 * (1 - k), 22 * (1 - k))), roll: 0.4 * (1 - k) }; },
  { opts: { hand: () => ({}), cat: (u) => { const k = E.out(clamp(u / (END - 30.05))); return { at: V(-26 + 25 * k, 0, 0), look: V(34, 25, 0.5), lookK: 1, squint: 0.35 }; } }, minSamples: 3 });

export const HB_FRAMES = 936;
export const Headbutt = makeShort({ key: 'hb', shots: S, load, look: { bloom: 0.45, bloomThreshold: 0.8, grain: 0.2 } });
