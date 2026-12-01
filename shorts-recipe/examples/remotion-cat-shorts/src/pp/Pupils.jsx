// #34 "Why cats' pupils are slits" — a cat's slit pupil changes its area about 135-fold, a human's round one about 15-fold;
// a slit can close far tighter, so a predator active day and night isn't dazzled in daylight; a vertical slit keeps
// vertical contours sharp, which helps an ambush predator judge distance; slits go with small ambush hunters low to the
// ground (82% of those with vertical pupils are under 42 cm at the shoulder), while lions and tigers have round pupils
// (Banks et al. 2015, Science Advances).
// The rigged real cat (CC BY) with eyes drawn in the shader; the same cat repainted as a tiger; loose eyeballs built in
// code; Poly Haven HDRIs; ambientCG textures. Units: cm.
import { useMemo, useLayoutEffect } from 'react';
import { useThree } from '@react-three/fiber';
import { Environment, ContactShadows } from '@react-three/drei';
import * as THREE from 'three';
import { makeShort, useTick } from '../engine/Stage.jsx';
import { keys, orbit, whip } from '../engine/cam.js';
import { Tag, Pin, Label } from '../engine/ui.jsx';
import { V, E, clamp, lerp, seg, loadHDR, loadACG, pbrMat, makeRealCat, poseCat } from '../kit/kit.js';
import { addJaw, setFace, tagEyes } from '../kit/face.js';
import { tigerize } from '../kit/tiger.js';
import { shaderEyes, setPupil, makeEyeball } from '../kit/eye.js';

async function load() {
  const [lounge, pan, studio, room] = await Promise.all(['wooden_lounge_4k.hdr', 'aarfontein_pan_4k.hdr', 'studio_small_08_2k.hdr', 'small_empty_room_3_4k.hdr'].map(loadHDR));
  const [wood, grass, ground] = await Promise.all(['WoodFloor051', 'Grass004', 'Ground037'].map(loadACG));
  const cat = await makeRealCat({ furOpts: { shells: 24, round: true } }); poseCat(cat, {}); addJaw(cat); tagEyes(cat); const eye = shaderEyes(cat, 'cat');
  const tiger = await makeRealCat({ furOpts: { shells: 14, len: 0.6, round: true } }); poseCat(tiger, {}); addJaw(tiger); tagEyes(tiger); tigerize(tiger); const teye = shaderEyes(tiger, 'tiger'); setPupil(teye, 0.3, 0.3);
  tiger.root.scale.setScalar(3.4);
  const catBall = makeEyeball('cat', 10), humanBall = makeEyeball('human', 10);
  const nose = new THREE.Vector3().fromArray(cat.faceInfo.nose);
  cat.root.updateMatrixWorld(true); console.log('INFO eyes', JSON.stringify(cat.head.children.filter((c) => c.userData.isEye).map((g) => g.getWorldPosition(new THREE.Vector3()).toArray().map((x) => +x.toFixed(2)))), 'nose', JSON.stringify(cat.faceInfo.nose));
  return { lounge, pan, studio, room, wood, grass, ground, cat, eye, tiger, teye, catBall, humanBall, nose };
}

// ------------------------------------------------------------------ helpers
const Env = ({ map, bg = 0.8, env = 1, rot = 0 }) => <Environment map={map} background={bg > 0} backgroundIntensity={bg} environmentIntensity={env} backgroundRotation={[0, rot, 0]} environmentRotation={[0, rot, 0]} />;
function Sun({ pos = [180, 260, 140], I = 3, color = 0xfff0dc, r = 140 }) {
  return <directionalLight castShadow position={pos} intensity={I} color={color} shadow-mapSize={[2048, 2048]} shadow-bias={-0.0004} shadow-normalBias={0.5} shadow-radius={5}
    shadow-camera-left={-r} shadow-camera-right={r} shadow-camera-top={r} shadow-camera-bottom={-r} shadow-camera-far={1500} />;
}
// the cat's eye in world space (the left eye, facing the camera side +z)
function eyeAt(cat) { const g = cat.head.children.find((c) => c.userData.isEye && c.getWorldPosition(new THREE.Vector3()).z > cat.root.position.z) || cat.head.children.find((c) => c.userData.isEye); return g.getWorldPosition(new THREE.Vector3()); }
// pupil: 0 = a hairline slit, 1 = a big round black circle (width grows; height grows a little)
const PUPIL = (k) => [lerp(0.03, 0.8, k), lerp(0.8, 0.86, k)];
function catPose(A, t, c) {
  poseCat(A.cat, { pos: c.at || V(0, 0, 0), yaw: c.yaw ?? 0, look: c.look, lookK: c.lookK ?? 0.8, height: c.height ?? 0, pitch: c.pitch ?? 0, feet: c.feet, tail: { up: c.tailUp ?? 0.2, curl: 0.4, tip: 0.5, sway: 0.2, phase: t * 1.4 } });
  A.cat.fur.set({ density: c.furD ?? 22 });   // finer strands for the close-ups
  setFace(A.cat, { squint: c.squint ?? 0 }); const [pw, ph] = PUPIL(c.pupil ?? 0.3); setPupil(A.eye, pw, ph); A.eye.userData.U.uGlow.value = c.glow ?? 0;
}
// grass: tapered curved blades, instanced
function makeGrass(n = 5000, area = 360, h0 = 18, h1 = 42, keepOut = null) {
  const g = new THREE.PlaneGeometry(1, 1, 1, 6); g.translate(0, 0.5, 0); const P = g.attributes.position, col = [];
  for (let i = 0; i < P.count; i++) { const y = P.getY(i); P.setX(i, P.getX(i) * (1 - 0.92 * y)); P.setZ(i, 0.25 * y * y); const c = new THREE.Color(0x2f4a16).lerp(new THREE.Color(0x9fb04a), y); col.push(c.r, c.g, c.b); }
  g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3)); g.computeVertexNormals();
  const m = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.6, side: THREE.DoubleSide });
  const im = new THREE.InstancedMesh(g, m, n); let sd = 13; const r = () => ((sd = (sd * 16807) % 2147483647) / 2147483647);
  const M = new THREE.Matrix4(), q = new THREE.Quaternion();
  for (let i = 0; i < n; i++) { let x, z; do { x = (r() - 0.5) * area; z = (r() - 0.5) * area; } while (keepOut && keepOut(x, z));
    q.setFromEuler(new THREE.Euler((r() - 0.5) * 0.5, r() * 6.28, (r() - 0.5) * 0.5)); const h = h0 + (h1 - h0) * r(); M.compose(V(x, 0, z), q, new THREE.Vector3(0.9 + 0.8 * r(), h, 1)); im.setMatrixAt(i, M); }
  im.receiveShadow = true; return im;
}
function makeMouse() { const g = new THREE.Group(); const felt = new THREE.MeshStandardMaterial({ color: 0x8c8a86, roughness: 1 });
  const body = new THREE.Mesh(new THREE.SphereGeometry(1, 24, 16), felt); body.scale.set(5, 3, 3.2); body.position.y = 2.8; body.castShadow = true; g.add(body);
  for (const s of [1, -1]) { const ear = new THREE.Mesh(new THREE.CircleGeometry(1.4, 20), new THREE.MeshStandardMaterial({ color: 0xd99aa0, roughness: 1, side: THREE.DoubleSide })); ear.position.set(2.6, 5.2, s * 1.6); ear.rotation.y = Math.PI / 2 - s * 0.3; g.add(ear); }
  const nose = new THREE.Mesh(new THREE.SphereGeometry(0.5, 12, 8), new THREE.MeshStandardMaterial({ color: 0xd06a7a })); nose.position.set(5, 2.9, 0); g.add(nose);
  const tail = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3([V(-4.8, 2.4, 0), V(-9, 1.2, 1.5), V(-13, 0.6, -1), V(-17, 0.4, 1)]), 30, 0.25, 6), new THREE.MeshStandardMaterial({ color: 0x5a554e, roughness: 0.9 })); g.add(tail);
  return g; }

// ------------------------------------------------------------------ sets
// indoors by a sunny window: the opening (and loop) close-ups
function Window({ A, shot }) {
  const o = shot.opts || {};
  const floor = useMemo(() => pbrMat(A.wood, { rep: [6, 6], rough: 0.55 }), []);
  useTick((t) => { const u = t - shot.t0; catPose(A, t, o.cat(u, t)); });
  return (
    <>
      <Env map={A.lounge} bg={0.8} env={0.95} rot={o.rot ?? 2.4} />
      <Sun pos={[160, 120, 120]} I={3.4} color={0xfff0dc} r={120} />
      <mesh rotation-x={-Math.PI / 2} receiveShadow material={floor}><planeGeometry args={[1400, 1400]} /></mesh>
      <primitive object={A.cat.root} />
    </>
  );
}
// outdoors: bright sun or night; grass; the toy mouse; the 42 cm line; the tiger
function Garden({ A, shot }) {
  const o = shot.opts || {};
  const ground = useMemo(() => pbrMat(A.ground, { rep: [14, 14], rough: 0.95 }), []);
  const grass = useMemo(() => o.thick ? makeGrass(5200, 420, 14, 40, null) : makeGrass(9000, 420, 4, 11, null), []);
  const mouse = useMemo(() => makeMouse(), []);
  useTick((t) => { const u = t - shot.t0; if (o.cat) catPose(A, t, o.cat(u, t));
    if (o.mouse) { const p = o.mouse(u); mouse.position.copy(p.pos); mouse.rotation.y = p.yaw ?? Math.PI; }
    if (o.tiger) { const c = o.tiger(u, t); poseCat(A.tiger, { pos: c.at, yaw: c.yaw ?? 0, walk: c.walk, look: c.look, lookK: 0.6, tail: { up: 0.1, curl: 0.4, sway: 0.2, phase: t } }); setPupil(A.teye, 0.3, 0.3); } });
  const night = !!o.night;
  return (
    <>
      <Env map={night ? A.room : A.pan} bg={night ? 0.02 : 0.9} env={night ? 0.06 : 1} rot={o.rot ?? 0} />
      {night && <color attach="background" args={[0x04070f]} />}
      <Sun pos={night ? [-200, 260, 120] : [220, 300, 140]} I={night ? 2.6 : 4.2} color={night ? 0x9ab6ff : 0xfff2dc} r={200} />
      {night && <ambientLight intensity={0.35} color={0x4a68b0} />}
      <mesh rotation-x={-Math.PI / 2} receiveShadow material={ground}><planeGeometry args={[2400, 2400]} /></mesh>
      <primitive object={grass} />
      {o.cat && <primitive object={A.cat.root} />}
      {o.mouse && <primitive object={mouse} />}
      {o.tiger && <primitive object={A.tiger.root} />}
      {o.line && <Line42 />}
      <ContactShadows position={[0, 0.2, 0]} scale={500} blur={2} opacity={0.4} far={60} resolution={1024} />
    </>
  );
}
// a measuring line at 42 cm above the ground
function Line42() {
  const g = useMemo(() => { const grp = new THREE.Group(); const m = new THREE.MeshBasicMaterial({ color: 0xffd34a, toneMapped: false });
    for (let i = 0; i < 40; i++) { const d = new THREE.Mesh(new THREE.BoxGeometry(5, 0.5, 0.5), m); d.position.set(-100 + i * 8, 42, 16); grp.add(d); } return grp; }, []);
  return <primitive object={g} />;
}
// the night room: dark, moonlight; the cat's pupils wide
function Night({ A, shot }) {
  const o = shot.opts || {};
  const floor = useMemo(() => pbrMat(A.wood, { rep: [6, 6], rough: 0.55 }), []);
  useTick((t) => { const u = t - shot.t0; catPose(A, t, o.cat(u, t)); });
  return (
    <>
      <Env map={A.room} bg={0.03} env={0.08} rot={1.2} />
      <color attach="background" args={[0x03050c]} />
      <directionalLight position={[120, 120, 140]} intensity={2.2} color={0x8aa8ff} />
      <pointLight position={[60, 32, 20]} intensity={900} color={0x7f96d8} distance={200} />
      <ambientLight intensity={0.2} color={0x3a50a0} />
      <mesh rotation-x={-Math.PI / 2} receiveShadow material={floor}><planeGeometry args={[1400, 1400]} /></mesh>
      <primitive object={A.cat.root} />
    </>
  );
}
// two loose eyeballs, cat and human, side by side in a dark studio
function Eyes({ A, shot }) {
  const o = shot.opts || {};
  useTick((t) => { const u = t - shot.t0; const c = o.cat ? o.cat(u) : 0.3, h = o.human ? o.human(u) : 0.4;
    const [pw, ph] = PUPIL(c); setPupil(A.catBall.userData.mat, pw, ph); setPupil(A.humanBall.userData.mat, h, h);
    A.catBall.rotation.y = -0.15 + 0.05 * Math.sin(t * 0.7); A.humanBall.rotation.y = 0.15 + 0.05 * Math.sin(t * 0.6 + 1); });
  return (
    <>
      <Env map={A.studio} bg={0} env={0.35} />
      <color attach="background" args={[0x07080b]} />
      <directionalLight position={[-30, 40, 60]} intensity={2.2} color={0xffffff} />
      <pointLight position={[30, -10, 40]} intensity={400} color={0xbfd4ff} distance={120} />
      <primitive object={A.catBall} position={[0, 12, 0]} />
      <primitive object={A.humanBall} position={[0, -12, 0]} />
    </>
  );
}

// ------------------------------------------------------------------ shots (times follow the narration)
const S = [];
const add = (id, t0, t1, Scene, cam, extra = {}) => S.push({ id, t0, t1, Scene, cam, ...extra });
const END = 1057 / 30;
// close on the cat's face: eye level, the cat looking into the lens
const EYE = V(25.12, 26.22, 1.55);   // the left eye of the cat at rest (logged at load)
const STAND = (look) => (u, t) => ({ at: V(0, 0, 0), look: look || V(80, 27, 30), lookK: 0.85 });
const HOOK = keys([[0, { pos: V(42.98, 27.06, 7.97), target: EYE, fov: 30, near: 0.3 }], [2.55, { pos: V(37.95, 26.75, 5.72), target: EYE, fov: 28, near: 0.3 }, 'io']]);   // starts at rest, like the stare ends
const AHEAD = { look: null, lookK: 0 };
add('hook', 0, 2.55, Window, whip(HOOK, { outDur: 0.16, outAng: 32, dur: 2.55 }),
  { opts: { cat: (u, t) => ({ at: V(0, 0, 0), ...AHEAD, furD: 50, pupil: u < 0.9 ? 0.05 : 0.05 + 0.95 * E.out(clamp((u - 0.9) / 0.35)) }) }, minSamples: 2 });
add('sun', 2.55, 5.2, Garden, whip(keys([[0, { pos: V(70, 30, 40), target: V(24, 25, 0), fov: 28 }], [2.65, { pos: V(55, 28, 26), target: V(25, 25.5, 1), fov: 26 }, 'zoom']]), { inDur: 0.2, inAng: -35 }),
  { opts: { rot: 0.6, cat: (u, t) => ({ ...STAND(V(90, 30, 40))(u, t), squint: 0.25, pupil: 0.5 - 0.5 * E.io(clamp((u - 1.0) / 0.8)) }) },
    Overlay: ({ u }) => <Tag text="☀ SLIT" x={540} y={420} u={u} a={1.7} size={66} /> });
add('dark', 5.2, 8.15, Night, whip(keys([[0, { pos: V(50, 27, 16), target: V(25, 25.5, 0), fov: 28 }], [2.95, { pos: V(40, 26.6, 9), target: V(25, 26, 0.5), fov: 26 }, 'zoom']]), { inDur: 0.2, inAng: 35 }),
  { opts: { cat: (u, t) => ({ at: V(0, 0, 0), look: V(80, 27, 20), lookK: 0.3, pupil: 0.35 + 0.65 * E.out(clamp((u - 0.75) / 0.6)), glow: 0.3 }) },
    Overlay: ({ u }) => <Tag text="☾ CIRCLE" x={540} y={420} u={u} a={1.3} size={66} /> });
const EYES_CAM = keys([[0, { pos: V(0, 14, 62), target: V(0, 12, 0), fov: 30 }], [3.3, { pos: V(0, 13, 48), target: V(0, 12, 0), fov: 30 }, 'zoom']]);
add('x135', 8.15, 11.5, Eyes, whip(EYES_CAM, { inDur: 0.2, inAng: -35 }),
  { opts: { cat: (u) => E.io(clamp((u - 1.0) / 1.6)), human: () => 0.25 },
    Overlay: ({ u }) => <Label text={'×' + Math.round(lerp(1, 135, E.io(clamp((u - 1.2) / 1.6))))} sub="bigger" y={330} u={u} a={1.15} size={170} /> });
add('x15', 11.5, 13.5, Eyes, keys([[0, { pos: V(0, 2, 62), target: V(0, 2, 0), fov: 30 }], [2.0, { pos: V(0, -11, 48), target: V(0, -12, 0), fov: 30 }, 'zoom']]),
  { opts: { cat: () => 1, human: (u) => lerp(0.17, 0.66, E.io(clamp((u - 0.45) / 1.2))) },
    Overlay: ({ u }) => <Label text="×15" sub="yours" y={330} u={u} a={0.9} size={170} /> });
add('tight', 13.5, 15.65, Eyes, whip(keys([[0, { pos: V(14, 4, 110), target: V(0, 0, 0), fov: 32 }], [2.15, { pos: V(8, 2, 96), target: V(0, 0, 0), fov: 32 }, 'zoom']]), { inDur: 0.2, inAng: 30 }),
  { opts: { cat: (u) => 0.6 * (1 - E.io(clamp((u - 0.3) / 1.0))), human: (u) => lerp(0.55, 0.17, E.io(clamp((u - 0.3) / 1.0))) },
    Overlay: ({ u }) => <><Tag text="SLIT" x={830} y={640} u={u} a={1.4} size={60} /><Tag text="CIRCLE" x={830} y={1290} u={u} a={1.4} size={60} /></> });
// out day and night: prowling at night, then noon glare
const prowl = (u) => ({ pos: V(-60 + 30 * u, 0, 0), yaw: 0 });
add('prowl', 15.65, 17.65, Garden, whip(keys([[0, { pos: V(10, 14, 80), target: V(-40, 14, 0), fov: 30 }], [2.0, { pos: V(30, 12, 62), target: V(-20, 14, 0), fov: 28 }, 'zoom']]), { inDur: 0.2, inAng: -30 }),
  { opts: { night: true, cat: (u, t) => ({ walkS: 0, at: V(-55 + 22 * u, 0, 0), look: V(80, 18, 20), lookK: 0.5, pupil: 1, glow: 0.8, height: -2 }), rot: 1.0 } });
add('noon', 17.65, 19.45, Garden, keys([[0, { pos: V(56, 26, 30), target: V(25, 25, 1), fov: 28 }], [1.8, { pos: V(48, 26, 22), target: V(25.5, 25.5, 1), fov: 26 }, 'zoom']]),
  { opts: { rot: 0.3, cat: (u, t) => ({ ...STAND(V(90, 40, 40))(u, t), squint: 0.35, pupil: 0.02 }) }, look: { bloom: 0.7, bloomThreshold: 0.75 },
    Overlay: ({ u }) => <Tag text="NOT DAZZLED" x={540} y={420} u={u} a={0.5} size={62} /> });
// the hunter in the grass
const CROUCH = (u, t, extra = {}) => ({ at: V(0, 0, 0), height: -7, pitch: -0.05, look: V(90, 6, 0), lookK: 0.9, pupil: 0.25, tailUp: -0.25, ...extra });
add('grass', 19.45, 22.45, Garden, whip(keys([[0, { pos: V(62, 19, 18), target: V(25, 19, 1), fov: 28 }], [3.0, { pos: V(46, 19.5, 10), target: V(25, 19.2, 1), fov: 24 }, 'zoom']]), { inDur: 0.2, inAng: 35 }),
  { opts: { thick: true, cat: (u, t) => CROUCH(u, t, { pupil: 0.08, look: V(90, 18, 10), lookK: 0.4 }), rot: 0.8 }, Overlay: ({ u }) => <Tag text="VERTICAL = SHARP" x={540} y={420} u={u} a={1.3} size={58} /> });
const MOUSE_AT = V(95, 0, 2);
add('aim', 22.45, 25.65, Garden, whip(keys([[0, { pos: V(-48, 32, 30), target: V(70, 4, -4), fov: 30 }], [2.3, { pos: V(-38, 28, 24), target: V(75, 4, -4), fov: 28 }, 'io'], [3.2, { pos: V(10, 26, 30), target: V(95, 4, 0), fov: 30 }, 'zoom']]), { inDur: 0.2, inAng: -35 }),
  { opts: { rot: 0.8, mouse: () => ({ pos: MOUSE_AT, yaw: Math.PI }),
    cat: (u, t) => { const j = clamp((u - 2.35) / 0.45), k = E.out(j); return CROUCH(u, t, { at: V(70 * k, 22 * Math.sin(Math.PI * j), 0), height: -7 * (1 - Math.min(1, j * 3)), pitch: -0.05 - 0.4 * Math.sin(Math.PI * j), look: MOUSE_AT, pupil: 0.15 + 0.7 * clamp((u - 2.0) / 0.4) }); } },
    Overlay: ({ u }) => <Label text="HOW FAR?" y={360} u={u} a={0.6} b={2.3} size={96} /> });
add('low', 25.65, 28.95, Garden, whip(keys([[0, { pos: V(10, 24, 150), target: V(10, 26, 0), fov: 30 }], [3.3, { pos: V(14, 26, 130), target: V(14, 28, 0), fov: 30 }, 'zoom']]), { inDur: 0.2, inAng: 30 }),
  { opts: { line: true, cat: (u, t) => CROUCH(u, t, { look: V(90, 8, 40) }), rot: 1.4 }, Overlay: ({ u }) => <><Tag text="42 cm" x={860} y={820} u={u} a={0.3} size={56} bg="rgba(255,190,40,0.9)" color="#1a1a1a" /><Label text="LOW TO THE GROUND" y={360} u={u} a={2.1} size={80} /></> });
add('tall', 28.95, 31.7, Garden, whip(keys([[0, { pos: V(30, 50, 290), target: V(30, 55, 0), fov: 32 }], [2.75, { pos: V(36, 55, 250), target: V(36, 58, 0), fov: 32 }, 'zoom']]), { inDur: 0.2, inAng: -30 }),
  { opts: { line: true, cat: (u, t) => CROUCH(u, t, { at: V(-40, 0, 6), look: V(60, 40, 40) }), tiger: (u, t) => ({ walk: { s: 60 + 40 * u, at: (s) => ({ pos: V(-120 + s, 0, -50), yaw: 0 }), stride: 120 }, look: V(300, 80, 100) }), rot: 1.4 },
    Overlay: ({ u }) => <><Tag text="42 cm" x={880} y={1060} u={u} a={0} size={56} bg="rgba(255,190,40,0.9)" color="#1a1a1a" /><Label text="TALLER" y={330} u={u} a={1.9} size={110} /></> });
add('round', 31.7, 32.45, Garden, keys([[0, { pos: V(118, 98, 32), target: V(88, 92, -50), fov: 26 }], [0.75, { pos: V(112, 96, 22), target: V(88, 92, -50), fov: 24 }, 'zoom']]),
  { opts: { tiger: (u, t) => ({ at: V(0, 0, -50), look: V(300, 95, 60) }), rot: 1.4 }, Overlay: ({ u }) => <Tag text="ROUND" x={540} y={420} u={u} a={0.1} size={66} /> });
// the stare: back at the window; push in, land on the opening frame
add('stare', 32.45, END, Window, (u, t) => { const k = E.quart(clamp(u / (END - 32.45))); const a = HOOK(0); return { ...a, pos: a.pos.clone().add(V(34 * (1 - k), 4 * (1 - k), 30 * (1 - k))), fov: 30 }; },
  { opts: { cat: (u, t) => ({ at: V(0, 0, 0), ...AHEAD, furD: 50, pupil: 0.05, squint: 0.15 * (1 - clamp(u / 2)) }) }, minSamples: 2 });

export const PP_FRAMES = 1057;
export const Pupils = makeShort({ key: 'pp', shots: S, load, look: { bloom: 0.35, grain: 0.18 } });
