// #27 "Why your cat makes that face after smelling your shoes" — the flehmen response.
// A rigged real cat (CC BY) with a jaw and lip added; a pair of sneakers scanned by the Smithsonian (CC0); a real cat skull
// scan (CC BY) shown as an x-ray with the vomeronasal organ glowing inside; the same cat repainted as a tiger;
// Poly Haven HDRIs and ambientCG textures. Units: cm.
import { useMemo, useLayoutEffect } from 'react';
import { useThree } from '@react-three/fiber';
import { Environment, ContactShadows } from '@react-three/drei';
import * as THREE from 'three';
import { makeShort, useTick } from '../engine/Stage.jsx';
import { keys, orbit, whip } from '../engine/cam.js';
import { makeMotes } from '../engine/fx.js';
import { Tag, Pin, Label, project } from '../engine/ui.jsx';
import { V, E, clamp, lerp, seg, smooth, h3, loadHDR, loadACG, pbrMat, loadGLB, makeRealCat, poseCat, mkCanvas } from '../kit/kit.js';
import { addJaw, setFace, tagEyes } from '../kit/face.js';
import { tigerize } from '../kit/tiger.js';

// ------------------------------------------------------------------ assets
async function load() {
  const [hall, street, pan] = await Promise.all(['entrance_hall_4k.hdr', 'palermo_sidewalk_4k.hdr', 'aarfontein_pan_4k.hdr'].map(loadHDR));
  const [wood, mat, paving, paper] = await Promise.all(['WoodFloor043', 'Carpet012', 'PavingStones138', 'Paper005'].map(loadACG));
  const sn = await loadGLB('si/sneakers.glb'); const skull = await loadGLB('fx/skull_risd.glb');
  const cat = await makeRealCat({ furOpts: { shells: 16 } }); poseCat(cat, {}); addJaw(cat); tagEyes(cat);
  const tiger = await makeRealCat({ furOpts: { shells: 14, len: 0.6 } }); poseCat(tiger, {}); addJaw(tiger); tagEyes(tiger); tigerize(tiger); tiger.root.scale.setScalar(3.1);
  // the sneaker pair: 1 unit = 1 m -> cm; split into left and right shoes (two separate pieces)
  const pair = sn.scene; pair.scale.setScalar(100); pair.updateMatrixWorld(true);
  const box = new THREE.Box3().setFromObject(pair); const c = box.getCenter(new THREE.Vector3());
  pair.position.set(-c.x, -box.min.y, -c.z); const shoes = new THREE.Group(); shoes.add(pair);
  // the skull: mm -> cm, centred, sitting on y = 0
  const sk = skull.scene; sk.scale.setScalar(0.1); sk.updateMatrixWorld(true);
  const sb = new THREE.Box3().setFromObject(sk); const sc = sb.getCenter(new THREE.Vector3()); sk.position.set(-sc.x, -sb.min.y, -sc.z);
  const skullG = new THREE.Group(); skullG.add(sk); skullG.updateMatrixWorld(true);
  const skullBox = new THREE.Box3().setFromObject(skullG);
  sk.traverse((o) => { if (o.isMesh) { o.material.roughness = 0.75; o.castShadow = o.receiveShadow = true; } });
  console.log('INFO shoes', JSON.stringify(new THREE.Box3().setFromObject(shoes).max.toArray().map((x) => +x.toFixed(1))), 'skull', JSON.stringify([skullBox.min.toArray().map((x) => +x.toFixed(1)), skullBox.max.toArray().map((x) => +x.toFixed(1))]));
  return { hall, street, pan, wood, mat, paving, paper, shoes, skull: skullG, skullBox, cat, tiger };
}

// ------------------------------------------------------------------ layout (cm)
const SHOE = V(-4, 0.6, 2);                 // the sneakers on the doormat
const CAT_AT = V(-44, 0, 6);               // the cat stands left of the shoes, facing +x
const SNIFF = V(-12, 9, 3);                // where its nose goes when it sniffs the heel opening
const UP = V(40, 70, 6);                   // where it looks during the face
// the cat's pose over time: k = 0 standing, sniff 0..1, face 0..1 (head up, mouth open, lip curled, eyes narrowed)
function catPose(cat, { sniff = 0, face = 0, t = 0, at = CAT_AT, yaw = 0, tail = 0.2 }) {
  const look = SNIFF.clone().lerp(UP, face); look.y += 2 * Math.sin(t * 9) * sniff * (1 - face);
  poseCat(cat, { pos: at, yaw, height: -3 * sniff * (1 - face) + 1.5 * face, pitch: -0.12 * sniff * (1 - face) + 0.1 * face, look, lookK: Math.max(sniff, face, 0.3),
    tail: { up: tail, curl: 0.3, tip: 0.6, sway: 0.25, phase: t * 2 }, pupil: 0.3 });
  setFace(cat, { open: 0.62 * E.out(face), curl: 1.0 * E.out(clamp(face * 1.3)), squint: 0.78 * face });
}

// ------------------------------------------------------------------ sets
const Env = ({ map, bg = 0.8, env = 1, rot = 0, blur = 0 }) => <Environment map={map} background backgroundIntensity={bg} environmentIntensity={env} backgroundRotation={[0, rot, 0]} environmentRotation={[0, rot, 0]} backgroundBlurriness={blur} />;
function Sun({ pos = [160, 220, 120], I = 3, color = 0xfff0dc, r = 120 }) {
  return <directionalLight castShadow position={pos} intensity={I} color={color} shadow-mapSize={[2048, 2048]} shadow-bias={-0.0004} shadow-normalBias={0.5} shadow-radius={5}
    shadow-camera-left={-r} shadow-camera-right={r} shadow-camera-top={r} shadow-camera-bottom={-r} shadow-camera-far={1500} />;
}
// scent: motes drifting out of the shoe toward the cat's nose / mouth
function Scent({ from, to, amt = 1, n = 260, color = 0xbfe86a }) {
  const m = useMemo(() => makeMotes(n, { color, size: 0.9 }), []);
  useTick((t) => {
    const { pa, aa, sa, seeds } = m.userData; const tg = typeof to === 'function' ? to(t) : to;
    seeds.forEach((s, i) => { const u = ((t * (0.45 + 0.3 * s[0]) + s[1]) % 1 + 1) % 1; const p = from.clone().lerp(tg, E.io(u));
      p.y += Math.sin(u * Math.PI) * (6 + 6 * s[2]); p.x += Math.sin(t * 3 + s[3] * 9) * 1.5 * (1 - u); p.z += Math.cos(t * 2.4 + s[0] * 9) * 2.5 * Math.sin(u * Math.PI);
      pa[i * 3] = p.x; pa[i * 3 + 1] = p.y; pa[i * 3 + 2] = p.z; aa[i] = amt * 0.55 * Math.sin(Math.PI * u) * (0.5 + s[2]); sa[i] = 0.5 + 0.9 * s[3]; });
    m.commit();
  });
  return <primitive object={m} />;
}
function Entry({ A, shot }) {
  const o = shot.opts || {};
  const mat = useMemo(() => pbrMat(A.mat, { rep: [1.5, 1], rough: 1, color: 0xb8b0a4 }), []);
  useTick((t) => { const u = t - shot.t0; catPose(A.cat, { sniff: o.sniff ? o.sniff(u) : 0, face: o.face ? o.face(u) : 0, t }); });
  return (
    <>
      <Env map={A.hall} bg={0.75} env={0.9} rot={o.rot ?? 2.6} />
      <Sun pos={[120, 260, 180]} I={2.6} color={0xffead2} />
      <mesh rotation-x={-Math.PI / 2} receiveShadow material={useMemo(() => pbrMat(A.wood, { rep: [6, 6], rough: 0.7 }), [])}><planeGeometry args={[1400, 1400]} /></mesh>
      <mesh rotation-x={-Math.PI / 2} position={[-6, 0.5, 2]} receiveShadow material={mat}><planeGeometry args={[110, 70]} /></mesh>
      <primitive object={A.shoes} position={SHOE} rotation-y={o.shoeYaw ?? 0.35} />
      <primitive object={A.cat.root} />
      <ContactShadows position={[0, 0.7, 0]} scale={220} blur={2} opacity={0.45} far={40} resolution={1024} />
      {o.scent && <Scent from={V(-4, 8, 0)} to={(t) => A.cat.head.localToWorld(V(0.4, -0.25, 0)).clone()} amt={o.scent} />}
    </>
  );
}
// ------------------------------------------------------------------ the skull "lab": x-ray skull with the vomeronasal organ
const xray = () => new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, toneMapped: false,
  uniforms: { col: { value: new THREE.Color(0.55, 0.8, 1.0) }, k: { value: 1 } },
  vertexShader: `varying vec3 vN; varying vec3 vV; void main(){ vec4 w = modelMatrix * vec4(position, 1.0); vN = normalize(mat3(modelMatrix) * normal); vV = normalize(cameraPosition - w.xyz); gl_Position = projectionMatrix * viewMatrix * w; }`,
  fragmentShader: `uniform vec3 col; uniform float k; varying vec3 vN; varying vec3 vV; void main(){ float f = 1.0 - abs(dot(normalize(vN), normalize(vV))); f = pow(f, 2.2); gl_FragColor = vec4(col * (0.04 + 0.75 * f) * k, 1.0); }` });
function SkullLab({ A, shot }) {
  const o = shot.opts || {};
  const { scene } = useThree();
  const B = A.skullBox; const L = B.max.x - B.min.x;
  // landmarks measured on the scan (cm, snout toward +x): the incisive openings on the palate, the organ above them
  const P = useMemo(() => ({ inc: V(2.9, 3.45, 0), vnoA: V(2.85, 3.85, 0), vnoB: V(1.45, 4.15, 0) }), []);
  const parts = useMemo(() => {
    const g = new THREE.Group();
    const ghost = A.skull.clone(); ghost.traverse((m) => { if (m.isMesh) { m.material = xray(); m.castShadow = false; } });
    const solid = A.skull;
    // the vomeronasal organ: a pair of slim glowing tubes on the floor of the nose; the ducts: short curves down to the palate
    const vmat = new THREE.MeshBasicMaterial({ color: 0xff5ec4, toneMapped: false, transparent: true, opacity: 1 });
    const dmat = new THREE.MeshBasicMaterial({ color: 0xffd35a, toneMapped: false, transparent: true, opacity: 1 });
    for (const s of [1, -1]) {
      const vno = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3([P.vnoA.clone().add(V(0, 0, s * 0.18)), P.vnoA.clone().lerp(P.vnoB, 0.5).add(V(0, 0.08, s * 0.2)), P.vnoB.clone().add(V(0, 0, s * 0.16))]), 24, 0.16, 12), vmat); g.add(vno);
      const duct = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3([P.inc.clone().add(V(0, -0.05, s * 0.22)), P.inc.clone().lerp(P.vnoA, 0.5).add(V(0.12, 0, s * 0.2)), P.vnoA.clone().add(V(0, 0, s * 0.18))]), 16, 0.07, 8), dmat); g.add(duct);
      const hole = new THREE.Mesh(new THREE.CircleGeometry(0.09, 20), new THREE.MeshBasicMaterial({ color: 0xffd35a, toneMapped: false })); hole.position.copy(P.inc.clone().add(V(0, -0.12, s * 0.22))); hole.rotation.x = Math.PI / 2; g.add(hole);
    }
    g.userData = { ghost, solid, vmat, dmat };
    return g;
  }, []);
  const motes = useMemo(() => makeMotes(220, { color: 0xbfe86a, size: 0.22 }), []);
  useLayoutEffect(() => { scene.background = new THREE.Color(0x05070c); }, []);
  useTick((t) => {
    const u = t - shot.t0, glow = o.glow ? o.glow(u) : 1; parts.userData.vmat.opacity = glow; parts.userData.dmat.opacity = o.duct ? o.duct(u) : 1;
    const { pa, aa, sa, seeds } = motes.userData; const flow = o.flow ? o.flow(u) : 0;
    seeds.forEach((s, i) => { const k = ((t * 0.7 + s[0]) % 1 + 1) % 1; const side = s[1] < 0.5 ? 1 : -1;
      const a = P.inc.clone().add(V(0.8 - 0.3 * s[2], -1.2, side * 0.22)), b = P.inc.clone().add(V(0, 0, side * 0.22)), c = P.vnoA.clone().lerp(P.vnoB, 0.6).add(V(0, 0, side * 0.18));
      const p = k < 0.4 ? a.clone().lerp(b, k / 0.4) : b.clone().lerp(c, (k - 0.4) / 0.6);
      pa[i * 3] = p.x + (s[3] - 0.5) * 0.1; pa[i * 3 + 1] = p.y; pa[i * 3 + 2] = p.z; aa[i] = flow * 0.9 * Math.sin(Math.PI * k); sa[i] = 0.18 + 0.2 * s[2]; });
    motes.commit();
  });
  return (
    <>
      <Environment map={A.hall} environmentIntensity={0.35} />
      <directionalLight position={[-40, 60, 80]} intensity={2.2} color={0xe6f0ff} />
      <directionalLight position={[60, 20, -80]} intensity={1.6} color={0x88aaff} />
      {o.solid ? <primitive object={parts.userData.solid} /> : <primitive object={parts.userData.ghost} />}
      <primitive object={parts} />
      <primitive object={motes} />
    </>
  );
}
// ------------------------------------------------------------------ the tiger on a dry pan at golden hour
function Tiger({ A, shot }) {
  useTick((t) => { const u = t - shot.t0; const f = E.io(seg(u, 0.2, 1.0));
    poseCat(A.tiger, { pos: V(0, 0, 0), yaw: 0.0, look: V(120, 210 + 30 * f, 0), lookK: 0.6 + 0.4 * f, height: 4 * f, tail: { up: 0.1, curl: 0.2, tip: 0.6, sway: 0.2, phase: t }, pupil: 0.2 });
    setFace(A.tiger, { open: 0.6 * f, curl: 1.0 * f, squint: 0.8 * f }); });
  return (
    <>
      <Env map={A.pan} bg={0.8} env={0.55} rot={2.4} />
      <Sun pos={[300, 240, 260]} I={2.2} color={0xffd8a8} r={260} />
      <mesh rotation-x={-Math.PI / 2} receiveShadow><planeGeometry args={[3000, 3000]} /><meshStandardMaterial color={0xb69a72} roughness={1} /></mesh>
      <primitive object={A.tiger.root} />
    </>
  );
}
// ------------------------------------------------------------------ the street: the sneakers, paw prints of other cats, a newspaper of smells
const pawTex = (() => { let t = null; return () => t || (t = (() => { const [c, g] = mkCanvas(256, 256); g.fillStyle = '#fff';
  g.beginPath(); g.ellipse(128, 160, 52, 44, 0, 0, Math.PI * 2); g.fill(); [[70, 92], [108, 64], [150, 64], [188, 92]].forEach(([x, y]) => { g.beginPath(); g.ellipse(x, y, 20, 26, 0, 0, Math.PI * 2); g.fill(); });
  const tx = new THREE.CanvasTexture(c); tx.colorSpace = THREE.SRGBColorSpace; return tx; })()); })();
function Prints({ amt = 1, t0 }) {
  const g = useMemo(() => {
    const grp = new THREE.Group(); const cols = [0xff6a3d, 0x5ad1ff, 0xd8ff5a];
    const paths = [[V(-120, 0, 70), V(-20, 0, 24), V(60, 0, -40), V(150, 0, -80)], [V(-130, 0, -60), V(-40, 0, -30), V(30, 0, 30), V(90, 0, 110)], [V(-20, 0, 150), V(10, 0, 40), V(-10, 0, -60), V(30, 0, -160)]];
    paths.forEach((pp, ci) => { const cur = new THREE.CatmullRomCurve3(pp); for (let k = 0; k < 16; k++) { const u = k / 15, p = cur.getPointAt(u), d = cur.getTangentAt(u);
      const m = new THREE.Mesh(new THREE.PlaneGeometry(11, 11), new THREE.MeshBasicMaterial({ map: pawTex(), color: cols[ci], transparent: true, opacity: 0, depthWrite: false, toneMapped: false, blending: THREE.AdditiveBlending }));
      m.rotation.x = -Math.PI / 2; m.rotation.z = -Math.atan2(d.z, d.x) - Math.PI / 2; const side = k % 2 ? 1 : -1; m.position.copy(p).add(V(-d.z * side * 4, 0.3, d.x * side * 4));
      m.userData = { ci, u }; grp.add(m); } });
    return grp;
  }, []);
  useTick((t) => { const u = t - t0; g.children.forEach((m) => { const k = clamp((u * 1.1 - m.userData.ci * 0.25 - m.userData.u * 0.9) * 4); m.material.opacity = amt * k; m.material.color.setHex([0xff6a3d, 0x5ad1ff, 0xd8ff5a][m.userData.ci]).multiplyScalar(1.35); }); });
  return <primitive object={g} />;
}
const HEAD = ['DOG WALKED BY', 'TOMCAT WAS HERE', 'PIZZA ON 5TH', 'NEW CAT IN TOWN', 'RAIN AT NOON', 'MOUSE?'];
const newsTex = (i) => { const [c, g] = mkCanvas(512, 640); g.fillStyle = '#efe9dc'; g.fillRect(0, 0, 512, 640);
  g.fillStyle = '#1b1b1b'; g.font = '800 46px Nunito, serif'; g.textAlign = 'center'; g.fillText('THE DAILY SNIFF', 256, 66); g.fillRect(24, 84, 464, 5);
  g.font = '800 52px Nunito, sans-serif'; const words = HEAD[i % HEAD.length].split(' '); let line = '', y = 160; for (const w of words) { if ((line + ' ' + w).length > 12) { g.fillText(line, 256, y); y += 58; line = w; } else line = (line ? line + ' ' : '') + w; } g.fillText(line, 256, y);
  g.fillStyle = 'rgba(30,30,30,0.55)'; for (let r = 0; r < 14; r++) for (let col = 0; col < 3; col++) g.fillRect(28 + col * 158, y + 40 + r * 24, 140 * (0.6 + 0.4 * h3(r, col, i)), 9);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; };
function News({ t0 }) {
  const pages = useMemo(() => Array.from({ length: 6 }, (_, i) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(17, 21, 8, 8), new THREE.MeshStandardMaterial({ map: newsTex(i), side: THREE.DoubleSide, roughness: 0.85 })); m.castShadow = true; m.userData.i = i; return m; }), []);
  useTick((t) => { const u = t - t0; pages.forEach((m) => { const i = m.userData.i, a = i / 6 * Math.PI * 2 + u * 1.1, r = 30 + 5 * Math.sin(u * 2 + i), k = E.out(clamp(u * 1.6 - i * 0.12));
    m.position.set(Math.cos(a) * r * k, 22 + 14 * Math.sin(a * 1.3 + i) * k + 4, Math.sin(a) * r * k); m.rotation.set(0.4 * Math.sin(u * 3 + i), -a + Math.PI / 2, 0.3 * Math.cos(u * 2.6 + i)); m.scale.setScalar(Math.max(0.01, k)); }); });
  return <>{pages.map((p, i) => <primitive key={i} object={p} />)}</>;
}
function Street({ A, shot }) {
  const o = shot.opts || {};
  const ground = useMemo(() => pbrMat(A.paving, { rep: [10, 10], rough: 0.9, color: 0xdedad2 }), []);
  return (
    <>
      <Env map={A.street} bg={0.95} env={1.0} rot={o.rot ?? 0} />
      <Sun pos={[200, 300, 150]} I={3.4} color={0xfff2dc} r={200} />
      <mesh rotation-x={-Math.PI / 2} receiveShadow material={ground}><planeGeometry args={[2000, 2000]} /></mesh>
      <primitive object={A.shoes} position={[0, 0, 0]} rotation-y={0.35} />
      {o.prints && <Prints t0={shot.t0} />}
      {o.news && <News t0={shot.t0} />}
      {o.scent && <Scent from={V(0, 4, 0)} to={V(0, 60, 0)} amt={o.scent} n={200} color={0xd8ff8a} />}
    </>
  );
}

// ------------------------------------------------------------------ shots (times follow the narration)
const S = [];
const add = (id, t0, t1, Scene, cam, extra = {}) => S.push({ id, t0, t1, Scene, cam, ...extra });
const FACE_ON = () => 1;
// the loop frame: close on the face, the sneakers soft in front
const HOOK = keys([[0, { pos: V(78, 16, 34), target: V(-16, 25, 6), fov: 32, bokeh: 3, focus: 95 }], [2.05, { pos: V(54, 18, 26), target: V(-16, 26, 6), fov: 30, bokeh: 3, focus: 72 }, 'zoom']]);
add('hook', 0, 2.05, Entry, HOOK, { opts: { face: FACE_ON }, minSamples: 2 });
add('sniff', 2.05, 3.8, Entry, whip(keys([[0, { pos: V(50, 12, 90), target: V(-14, 10, 4), fov: 34 }], [1.75, { pos: V(28, 14, 72), target: V(-15, 14, 4), fov: 34 }, 'zoom']]), { inDur: 0.2, inAng: 38 }),
  { opts: { sniff: (u) => 1 - seg(u, 1.0, 1.4), face: (u) => E.io(seg(u, 1.05, 1.6)) }, Overlay: ({ u }) => <Label text="DISGUST?" y={420} u={u} a={0.55} color="#ff5a4a" size={100} /> });
add('taste', 3.8, 5.7, Entry, orbit({ c: V(-12, 17, 4), r0: 80, r1: 62, a0: 150, a1: 112, h0: 6, h1: 12, fov0: 34, fov1: 32, dur: 1.9, en: 'zoom' }),
  { opts: { face: FACE_ON, scent: 1, rot: 2.0 } });
const SK = (u) => u;   // (skull shots are relative to the skull box; framed in lookdev)
add('teeth', 5.7, 7.2, SkullLab, keys([[0, { pos: V(26, -6, 16), target: V(2.4, 3.6, 0), fov: 34 }], [1.5, { pos: V(9, -2.5, 5), target: V(2.6, 3.5, 0), fov: 32 }, 'zoom']]),
  { opts: { solid: true, glow: () => 0, duct: () => 0 } });
add('holes', 7.2, 8.75, SkullLab, keys([[0, { pos: V(6.5, -1.5, 3.5), target: V(2.9, 3.45, 0), fov: 30 }], [1.55, { pos: V(4.4, 0.2, 1.8), target: V(2.9, 3.45, 0), fov: 28 }, 'zoom']]),
  { opts: { solid: true, glow: () => 0, duct: (u) => 0.4 + 0.6 * Math.abs(Math.sin(u * 6)) }, Overlay: ({ u }) => <Label text="2 TINY OPENINGS" y={420} u={u} a={0.4} size={84} /> });
add('lead', 8.75, 10.45, SkullLab, whip(keys([[0, { pos: V(-4, 6, 26), target: V(1.5, 4.4, 0), fov: 34 }], [1.7, { pos: V(1, 4.6, 17), target: V(2.0, 4.1, 0), fov: 30 }, 'zoom']]), { inDur: 0.2, inAng: -40 }),
  { opts: { glow: (u) => E.out(seg(u, 0.4, 1.2)), duct: () => 1, flow: () => 0.6 } });
add('roof', 10.45, 12.1, SkullLab, orbit({ c: V(2.2, 3.9, 0), r0: 13, r1: 10, a0: 60, a1: 20, h0: 1.5, h1: 0.8, fov0: 30, fov1: 28, dur: 1.65, en: 'io' }),
  { opts: { glow: () => 1, duct: () => 1, flow: () => 0.6 } });
add('vno', 12.1, 13.8, SkullLab, keys([[0, { pos: V(4, 9, 14), target: V(2.2, 4.0, 0), fov: 30 }], [1.7, { pos: V(3, 6, 8), target: V(2.2, 4.0, 0), fov: 28 }, 'zoom']]),
  { opts: { glow: (u) => 0.7 + 0.3 * Math.sin(u * 8), duct: () => 1, flow: () => 0.4 }, Overlay: ({ u }) => <Label text="VOMERONASAL ORGAN" y={400} u={u} a={0.15} size={72} sub="the second nose" /> });
add('opens', 13.8, 15.35, Entry, whip(keys([[0, { pos: V(16, 32, 70), target: V(-16, 27, 7), fov: 30 }], [1.55, { pos: V(4, 30, 50), target: V(-16, 28, 7), fov: 28 }, 'zoom']]), { inDur: 0.2, inAng: 35 }),
  { opts: { face: (u) => 0.15 + 0.85 * E.io(seg(u, 0.2, 1.1)), rot: 1.2 } });
add('curl', 15.35, 16.4, Entry, keys([[0, { pos: V(2, 29, 42), target: V(-15, 29, 7), fov: 26 }], [1.05, { pos: V(-3, 29, 34), target: V(-15, 29.5, 7), fov: 24 }, 'zoom']]),
  { opts: { face: FACE_ON, rot: 1.2 } });
add('pump', 16.4, 18.3, SkullLab, whip(orbit({ c: V(2.2, 3.9, 0), r0: 18, r1: 13, a0: -20, a1: 25, h0: 4, h1: 2, fov0: 30, fov1: 30, dur: 1.9, en: 'zoom' }), { inDur: 0.2, inAng: 40 }),
  { opts: { glow: (u) => 0.6 + 0.4 * Math.abs(Math.sin(u * 5)), duct: () => 1, flow: () => 1 } });
add('name', 18.3, 19.8, Entry, keys([[0, { pos: V(-24, 32, 78), target: V(-20, 24, 6), fov: 32 }], [1.5, { pos: V(-22, 31, 62), target: V(-20, 25, 6), fov: 30 }, 'zoom']]),
  { opts: { face: FACE_ON, rot: 2.6 }, Overlay: ({ u }) => <Label text="FLEHMEN RESPONSE" y={400} u={u} a={0.1} size={80} /> });
add('tiger', 19.8, 21.9, Tiger, whip(keys([[0, { pos: V(330, 90, 260), target: V(70, 80, 0), fov: 30 }], [2.1, { pos: V(220, 85, 150), target: V(80, 86, 0), fov: 30 }, 'zoom']]), { inDur: 0.2, inAng: -40 }),
  { minSamples: 2 });
add('messages', 21.9, 24.35, SkullLab, keys([[0, { pos: V(-2, 7, 18), target: V(2.2, 4.0, 0), fov: 32 }], [2.45, { pos: V(0, 5, 11), target: V(2.2, 4.0, 0), fov: 30 }, 'zoom']]),
  { opts: { glow: (u) => 0.7 + 0.3 * Math.sin(u * 7), duct: () => 1, flow: () => 1 },
    Overlay: ({ u }) => <><Tag text="NEIGHBOR'S CAT" x={330} y={360} u={u} a={0.6} bg="rgba(255,106,61,0.9)" size={50} /><Tag text="STRAY TOMCAT" x={720} y={520} u={u} a={1.1} bg="rgba(90,209,255,0.9)" size={50} /><Tag text="NEW CAT IN TOWN" x={500} y={1300} u={u} a={1.6} bg="rgba(150,190,40,0.95)" size={50} /></> });
add('prints', 24.35, 26.05, Street, whip(orbit({ c: V(0, 0, 0), r0: 30, r1: 70, a0: -40, a1: 20, h0: 260, h1: 170, fov0: 36, fov1: 36, dur: 1.7, en: 'zoom', roll0: 30, roll1: 0 }), { inDur: 0.2, inAng: 40 }),
  { opts: { prints: true } });
add('news', 26.05, 28.5, Street, orbit({ c: V(0, 16, 0), r0: 150, r1: 105, a0: 30, a1: 80, h0: 40, h1: 48, fov0: 34, fov1: 32, dur: 2.45, en: 'zoom' }),
  { opts: { news: true, rot: 1.0 }, Overlay: ({ u }) => <Label text="A NEWSPAPER" y={380} u={u} a={0.6} size={84} /> });
add('walked', 28.5, 30.85, Street, keys([[0, { pos: V(-60, 14, 60), target: V(0, 8, 0), fov: 34 }], [2.35, { pos: V(30, 22, 90), target: V(0, 8, 0), fov: 30 }, 'zoom']]),
  { opts: { scent: 1, prints: true, rot: 2.2 } });
const END = 962 / 30;
add('loop', 30.85, END, Entry, (u) => { const k = E.quart(clamp(u / (END - 30.85))); const a = HOOK(0); return { ...a, pos: a.pos.clone().add(V(30 * (1 - k), 14 * (1 - k), 40 * (1 - k))), target: a.target.clone().add(V(4 * (1 - k), -6 * (1 - k), 0)) }; },
  { opts: { face: (u) => E.io(seg(u, 0.0, 0.8)), sniff: (u) => 1 - seg(u, 0, 0.5) }, minSamples: 2 });

export const FX_FRAMES = 962;
export const Flehmen = makeShort({ key: 'fx', shots: S, load, look: { bloom: 0.35, grain: 0.2 } });
