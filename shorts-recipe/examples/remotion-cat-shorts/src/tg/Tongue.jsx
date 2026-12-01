// #28 "Why a cat's tongue feels like sandpaper" — about 290 rear-facing keratin papillae with hollow, scoop-shaped tips
// that wick saliva and comb it down through the fur to the skin; grooming takes up to 24% of a cat's waking time, and the
// saliva cools the cat as it evaporates (Noel & Hu 2018, PNAS).
// The rigged real cat (CC BY) with a tongue that licks; a scanned human hand and forearm (CC BY); the macro tongue, its
// papillae and a cross-section of fur built in code; Poly Haven HDRIs and ambientCG textures.
// Units: cm on the cat sets; the macro sets have their own scale (a papilla is about 2.6 units long).
import { useMemo, useLayoutEffect } from 'react';
import { useThree } from '@react-three/fiber';
import { Environment, ContactShadows } from '@react-three/drei';
import * as THREE from 'three';
import { makeShort, useTick } from '../engine/Stage.jsx';
import { keys, orbit, whip } from '../engine/cam.js';
import { Tag, Pin, Label, ThermalHUD } from '../engine/ui.jsx';
import { V, E, clamp, lerp, loadHDR, loadACG, pbrMat, loadGLB, makeRealCat, poseCat, thermalMat } from '../kit/kit.js';
import { addJaw, setFace, tagEyes } from '../kit/face.js';
import { addLickTongue, setTongue, makeTongueField, papillaGeo, keratinMat, salivaMat } from '../kit/tongue.js';

async function load() {
  const [studio, lounge] = await Promise.all(['studio_small_08_2k.hdr', 'wooden_lounge_4k.hdr'].map(loadHDR));
  const [wood] = await Promise.all(['WoodFloor051'].map(loadACG));
  const cat = await makeRealCat({ furOpts: { shells: 16 } }); poseCat(cat, {}); addJaw(cat); tagEyes(cat); addLickTongue(cat);
  // a second, bare copy of the cat for the thermal camera (no fur shells: the thermal shader colours the body by temperature)
  const hot = await makeRealCat({ fur: false }); poseCat(hot, {}); addJaw(hot); tagEyes(hot); addLickTongue(hot);
  const hotMats = [];
  hot.root.traverse((o) => { if (o.isMesh) { const m = thermalMat({ t0: 28.5, t1: 34.5, hot: V(0, -1e5, 0), r: 9, nz: 0.25, edge: 3, hot2: V(0, -1e5, 0), r2: 6, t2: 0 }); o.material = m; o.castShadow = false; hotMats.push(m); } });
  const hg = await loadGLB('new/hand_bc.glb'); const hand = new THREE.Group(); const hs = hg.scene; hs.scale.setScalar(0.1); hs.updateMatrixWorld(true);
  const hb = new THREE.Box3().setFromObject(hs); const hc = hb.getCenter(new THREE.Vector3()); hs.position.set(-hc.x, -hb.min.y, -hc.z); hand.add(hs);
  hs.traverse((o) => { if (o.isMesh) { o.material.roughness = 0.55; o.castShadow = o.receiveShadow = true; } });
  return { studio, lounge, wood, cat, hot, hotMats, hand };
}

// ------------------------------------------------------------------ helpers
const near = (cam, n = 0.1) => (u, t) => ({ ...cam(u, t), near: n });
const Env = ({ map, bg = 0.8, env = 1, rot = 0 }) => <Environment map={map} background={bg > 0} backgroundIntensity={bg} environmentIntensity={env} backgroundRotation={[0, rot, 0]} environmentRotation={[0, rot, 0]} />;
function Sun({ pos = [180, 260, 140], I = 3, color = 0xfff0dc, r = 140 }) {
  return <directionalLight castShadow position={pos} intensity={I} color={color} shadow-mapSize={[2048, 2048]} shadow-bias={-0.0004} shadow-normalBias={0.5} shadow-radius={5}
    shadow-camera-left={-r} shadow-camera-right={r} shadow-camera-top={r} shadow-camera-bottom={-r} shadow-camera-far={1500} />;
}
const Fog = ({ color = 0x2a0a10, d = 0.012 }) => { const { scene } = useThree(); useLayoutEffect(() => { scene.fog = new THREE.FogExp2(color, d); return () => { scene.fog = null; }; }, []); return null; };

// ------------------------------------------------------------------ macro sets
// the wet pink landscape of hooks; o.fill(u) fills the scoops with saliva
function Macro({ A, shot }) {
  const o = shot.opts || {};
  const F = useMemo(() => makeTongueField({ n: 900, w: 70, h: 45, len: 2.6 }), []);
  useTick((t) => { const u = t - shot.t0; F.set({ fill: o.fill ? o.fill(u) : 0, t }); });
  return (
    <>
      <Fog color={0xb8404e} d={o.fog ?? 0.016} />
      <Env map={A.studio} bg={0} env={0.55} rot={o.rot ?? 0} />
      <color attach="background" args={[0xb8404e]} />
      <Sun pos={[-30, 40, 25]} I={1.3} color={0xfff2e8} r={50} />
      <pointLight position={[-14, 6, -6]} intensity={500} color={0xffb090} distance={60} />
      <pointLight position={[18, 10, 10]} intensity={500} color={0xffd8e0} distance={60} />
      <primitive object={F.grp} />
    </>
  );
}
// the whole tongue from above: a flat, rounded pink tongue with 290 papillae on its middle
function tongueBody() {
  const nu = 120, nv = 60, Lx = 60, grp = new THREE.Group();
  const hw = (x) => { const u = (x + Lx / 2) / Lx; let w = 15 * (0.78 + 0.22 * Math.sin(Math.PI * Math.min(1, u * 1.3))); if (u > 0.8) w *= Math.sqrt(Math.max(0, 1 - ((u - 0.8) / 0.2) ** 2)); return w; };
  const top = (x, z) => { const w = hw(x); if (w <= 0) return 0; const k = Math.min(1, Math.abs(z) / w); return 4.2 * Math.sqrt(Math.max(0, 1 - k * k)) - 0.9 * Math.exp(-((z / 2.2) ** 2)) * Math.min(1, (x + Lx / 2) / 12); };
  const g = new THREE.PlaneGeometry(Lx, 34, nu, nv); g.rotateX(-Math.PI / 2); const P = g.attributes.position;
  for (let i = 0; i < P.count; i++) { const x = P.getX(i), z = P.getZ(i); const w = hw(x); const zz = Math.max(-w, Math.min(w, z)); P.setZ(i, zz); P.setY(i, top(x, zz)); }
  g.computeVertexNormals();
  const m = new THREE.MeshPhysicalMaterial({ color: 0xc25a68, roughness: 0.33, clearcoat: 1, clearcoatRoughness: 0.1, sheen: 0.6, sheenColor: new THREE.Color(0xff9aa8) });
  const body = new THREE.Mesh(g, m); body.receiveShadow = true; grp.add(body);
  const pg = papillaGeo({ len: 2.6 }); const im = new THREE.InstancedMesh(pg, keratinMat(), 290); im.castShadow = true;
  const M = new THREE.Matrix4(), q = new THREE.Quaternion(); let k = 0, sd = 5; const r = () => ((sd = (sd * 16807) % 2147483647) / 2147483647);
  const pts = []; while (pts.length < 290) { const x = -22 + 40 * r(), z = (r() - 0.5) * 2; const w = hw(x) * 0.62; if (w <= 2) continue; pts.push([x, z * w]); }
  pts.sort((a, b) => b[0] - a[0]);   // from the tip back, so they appear front to back as they're counted
  for (const [x, z] of pts) { q.setFromEuler(new THREE.Euler(0, (r() - 0.5) * 0.5, 0.35)); M.compose(V(x, top(x, z) - 0.1, z), q, new THREE.Vector3().setScalar(0.8 + 0.4 * r())); im.setMatrixAt(k++, M); }
  grp.add(im);
  return { grp, im };
}
function Whole({ A, shot }) {
  const T = useMemo(() => tongueBody(), []);
  useTick((t) => { const u = t - shot.t0; T.im.count = Math.max(1, Math.min(290, Math.round(290 * E.out(clamp((u - 0.1) / 0.9))))); });
  return (
    <>
      <Env map={A.studio} bg={0} env={0.6} />
      <color attach="background" args={[0x5a1820]} />
      <Sun pos={[-40, 80, 30]} I={1.8} r={50} />
      <pointLight position={[30, 20, -20]} intensity={1500} color={0xffc0c8} distance={120} />
      <primitive object={T.grp} />
    </>
  );
}
// one papilla, big, turning about its spoon
function Single({ A, shot }) {
  const o = shot.opts || {};
  const g = useMemo(() => { const G = papillaGeo({ len: 10, r0: 2.4, seg: 34, rad: 20, hi: true }); const c = G.userData.scoopAt; G.translate(-c[0], -c[1], -c[2]); G.userData.base = [-c[0], -c[1], -c[2]]; G.userData.scoopAt = [0, 0, 0]; return G; }, []);
  const m = useMemo(() => keratinMat(0.35), []);
  const drop = useMemo(() => new THREE.Mesh(new THREE.SphereGeometry(1, 32, 24), salivaMat(true)), []);
  const grp = useMemo(() => { const G = new THREE.Group(); const p = new THREE.Mesh(g, m); p.castShadow = true; G.add(p); G.add(drop); return G; }, []);
  useTick((t) => { const u = t - shot.t0; grp.rotation.y = (o.spin ?? 0.5) * u + (o.yaw0 ?? 0); const f = o.fill ? o.fill(u) : 0;
    drop.scale.set(1.25, 0.7, 1).multiplyScalar(0.001 + g.userData.scoopR * f); drop.visible = f > 0.01; });
  return (
    <>
      <Env map={A.studio} bg={0} env={1} />
      <color attach="background" args={[0xb8404e]} />
      <Fog color={0xb8404e} d={0.012} />
      <Sun pos={[-20, 40, 30]} I={2.2} r={30} />
      <pointLight position={[12, 8, -10]} intensity={500} color={0xffc0c8} distance={60} />
      <primitive object={grp} />
      <mesh rotation-x={-Math.PI / 2} position={[0, g.userData.base[1] - 0.2, 0]}><circleGeometry args={[60, 48]} /><meshPhysicalMaterial color={0x8a2c3a} roughness={0.35} clearcoat={0.9} /></mesh>
    </>
  );
}
// a cross-section of fur: skin, hairs leaning back, and a slab of tongue (upside down, hooks pointing down) pressing through
// them to the skin and raking along, leaving drops of saliva behind. o.x(u) = the slab's leading edge; o.press(u) 0..1
const HX = 70, NH = 4200, HAIR = 5.2, Z0 = -12, Z1 = 6, SLAB = 36;
function hairGeo() {
  const pts = []; for (let i = 0; i <= 10; i++) { const t = i / 10; pts.push(V(0.35 * t * t, HAIR * t, 0.08 * Math.sin(t * 3))); }
  const g = new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 10, 0.035, 5, false); const P = g.attributes.position, col = [];
  for (let i = 0; i < P.count; i++) { const t = Math.min(1, Math.max(0, P.getY(i) / HAIR)); const cx = 0.35 * t * t;
    P.setX(i, cx + (P.getX(i) - cx) * (1 - 0.85 * t)); P.setZ(i, P.getZ(i) * (1 - 0.85 * t));
    const a = new THREE.Color(0x4a2a18), b = new THREE.Color(0xd8823c), w = new THREE.Color(0xf6e6cc); const cc = t < 0.55 ? a.lerp(b, t / 0.55) : b.lerp(w, ((t - 0.55) / 0.45) * 0.6); col.push(cc.r, cc.g, cc.b); }
  g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3)); g.computeVertexNormals(); return g;
}
function FurSection({ A, shot }) {
  const o = shot.opts || {};
  const S0 = useMemo(() => {
    let sd = 9; const r = () => ((sd = (sd * 16807) % 2147483647) / 2147483647);
    const hm = new THREE.InstancedMesh(hairGeo(), new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.45, metalness: 0 }), NH); hm.castShadow = true; hm.receiveShadow = true;
    const hairs = []; for (let i = 0; i < NH; i++) hairs.push({ x: (r() - 0.5) * HX, z: Z0 + (Z1 - Z0) * r(), yaw: (r() - 0.5) * 0.7, lean: 0.3 + 0.3 * r(), s: 0.75 + 0.45 * r() });
    const skinG = new THREE.PlaneGeometry(HX + 20, Z1 - Z0 + 1, 220, 40); skinG.rotateX(-Math.PI / 2); skinG.translate(0, 0, (Z0 + Z1) / 2 - 0.5); const P = skinG.attributes.position;
    for (let i = 0; i < P.count; i++) P.setY(i, 0.08 * Math.sin(P.getX(i) * 1.3) * Math.sin(P.getZ(i) * 1.7) + 0.05 * Math.sin(P.getX(i) * 4.1 + P.getZ(i) * 2.3));
    skinG.computeVertexNormals();
    const skin = new THREE.Mesh(skinG, new THREE.MeshPhysicalMaterial({ color: 0xe0b0a0, roughness: 0.5, clearcoat: 0.3, sheen: 0.4, sheenColor: new THREE.Color(0xffd0c0) })); skin.receiveShadow = true;
    // the cut face of the skin (a thin block under the front edge)
    const cut = new THREE.Mesh(new THREE.BoxGeometry(HX + 20, 2.5, 0.6), new THREE.MeshStandardMaterial({ color: 0xc8857a, roughness: 0.7 })); cut.position.set(0, -1.25, Z1 + 0.2);
    const F = makeTongueField({ n: 230, w: SLAB, h: Z1 - Z0 - 2, len: 2.6, seed: 11, pad: [1.06, 1.12] }); F.grp.rotation.x = Math.PI; F.surf.material = F.surf.material.clone(); F.surf.material.side = THREE.DoubleSide;
    const slab = new THREE.Group(); F.grp.position.z = -(Z0 + Z1) / 2; slab.add(F.grp);
    const drops = new THREE.InstancedMesh(new THREE.SphereGeometry(1, 14, 10), salivaMat(), 420); const dropAt = []; for (let i = 0; i < 420; i++) dropAt.push({ x: (r() - 0.5) * HX, z: Z0 + (Z1 - Z0) * r(), s: 0.18 + 0.2 * r() });
    return { hm, hairs, skin, cut, F, slab, drops, dropAt };
  }, []);
  const M = new THREE.Matrix4(), q = new THREE.Quaternion(), sc = new THREE.Vector3();
  useTick((t) => { const u = t - shot.t0; const lead = o.x ? o.x(u) : 0, tail = lead - SLAB; const press = o.press ? o.press(u) : 1;
    S0.slab.position.set(lead - SLAB / 2, 2.3 + (1 - press) * 7, 0); S0.F.set({ fill: o.fill ? o.fill(u) : 0.8, t });
    S0.hairs.forEach((h, i) => { let lean = h.lean;
      if (h.x < lead + 0.5 && h.x > tail) lean = lerp(h.lean, 1.12, press);
      else if (h.x >= lead + 0.5 && h.x < lead + 6) lean = lerp(h.lean, 1.0, press * (1 - (h.x - lead - 0.5) / 5.5));
      else if (h.x <= tail) lean = h.lean + 0.22 * clamp((tail - h.x) / 3);   // combed: flatter, wet
      q.setFromEuler(new THREE.Euler(0, h.yaw, -lean, 'YXZ')); sc.setScalar(h.s); M.compose(V(h.x, 0, h.z), q, sc); S0.hm.setMatrixAt(i, M); });
    S0.hm.instanceMatrix.needsUpdate = true;
    S0.dropAt.forEach((d, i) => { const passed = d.x < lead - 2 ? clamp((lead - 2 - d.x) / 5) : 0; const k = (o.dry ? 1 - o.dry(u) : 1);
      M.compose(V(d.x, 0.12, d.z), q.identity(), new THREE.Vector3(1.4, 0.5, 1.4).multiplyScalar(0.001 + d.s * passed * k)); S0.drops.setMatrixAt(i, M); });
    S0.drops.instanceMatrix.needsUpdate = true;
  });
  return (
    <>
      <Fog color={0x2a1410} d={o.fog ?? 0.008} />
      <Env map={A.studio} bg={0} env={0.65} />
      <color attach="background" args={[0x2a1410]} />
      <Sun pos={[-15, 45, 35]} I={2.0} color={0xfff0e0} r={60} />
      <pointLight position={[-30, 10, -14]} intensity={1400} color={0xffa070} distance={90} />
      <pointLight position={[20, 6, 24]} intensity={500} color={0xffe0d0} distance={70} />
      <primitive object={S0.skin} />
      <primitive object={S0.cut} />
      <primitive object={S0.hm} />
      <primitive object={S0.slab} />
      <primitive object={S0.drops} />
    </>
  );
}

// ------------------------------------------------------------------ the cat sets (cm)
const HAND_AT = V(52.5, 17, 1);
// grooming: the left front paw lifted to the mouth, the head down to it, the tongue going
const FRONT_L = 0;
function grooming(cat, t, { k = 1, lickRate = 5.5 } = {}) {
  const nose = new THREE.Vector3().fromArray(cat.faceInfo.nose);
  const paw = V(nose.x - 4.2, 17.8 + 0.5 * Math.sin(t * lickRate), 1.6);
  const feet = cat.legs.map((l) => cat.root.localToWorld(l.foot.clone()));
  feet[FRONT_L] = feet[FRONT_L].clone().lerp(cat.root.localToWorld(paw.clone()), k);
  const lk = 0.5 + 0.5 * Math.sin(t * lickRate);
  return { feet, look: cat.root.localToWorld(paw.clone().add(V(-1, 1, 0))), lookK: 1, open: 0.35 * k, tongue: { out: k * (0.15 + 0.45 * lk), curl: 0.6, lift: 0.1 } };
}
function Room({ A, shot }) {
  const o = shot.opts || {};
  const floor = useMemo(() => pbrMat(A.wood, { rep: [6, 6], rough: 0.55 }), []);
  useTick((t) => { const u = t - shot.t0; const c = o.cat(u, t, A.cat);
    poseCat(A.cat, { pos: c.at || V(0, 0, 0), yaw: c.yaw ?? 0, look: c.look, lookK: c.lookK ?? 0.9, height: c.height ?? 0, pitch: c.pitch ?? 0, feet: c.feet, tail: { up: 0.15, curl: 0.5, sway: 0.25, phase: t * 1.3 }, pupil: 0.3 });
    setFace(A.cat, { open: c.open ?? 0, squint: c.squint ?? 0.2 }); setTongue(A.cat, c.tongue || { out: 0 }); });
  return (
    <>
      <Env map={A.lounge} bg={0.75} env={0.95} rot={o.rot ?? 0.6} />
      <Sun pos={[120, 220, 160]} I={2.6} color={0xffe8d0} r={120} />
      <mesh rotation-x={-Math.PI / 2} receiveShadow material={floor}><planeGeometry args={[1400, 1400]} /></mesh>
      <primitive object={A.cat.root} />
      {o.hand && <primitive object={A.hand} position={HAND_AT.toArray()} rotation={new THREE.Euler(-Math.PI / 2, Math.PI / 2, 0, 'YXZ')} />}
      <ContactShadows position={[0, 0.2, 0]} scale={300} blur={2} opacity={0.4} far={40} resolution={1024} />
    </>
  );
}
// the thermal camera: the bare cat in false colour, warm all over, with a cool patch where it has just licked
const PATCH = V(8, 17, 6.5);
function Thermal({ A, shot }) {
  const o = shot.opts || {};
  const floor = useMemo(() => thermalMat({ t0: 21.5, nz: 0.3 }), []);
  const { scene } = useThree();
  useLayoutEffect(() => { scene.background = new THREE.Color(0x0b0418); scene.environment = null; return () => { scene.background = null; }; }, []);
  useTick((t) => { const u = t - shot.t0; const c = grooming(A.hot, t, { k: 1 });
    poseCat(A.hot, { pos: V(0, 0, 0), feet: c.feet, look: c.look, lookK: 1, tail: { up: 0.15, curl: 0.5, sway: 0.25, phase: t * 1.3 } }); setFace(A.hot, { open: c.open, squint: 0.3 }); setTongue(A.hot, c.tongue);
    const hp = new THREE.Vector3(); A.hot.head.getWorldPosition(hp); const patch = A.hot.root.localToWorld(PATCH.clone());
    const cool = o.cool ? o.cool(u) : 0;
    A.hotMats.forEach((m) => { m.uniforms.hot.value.copy(hp); m.uniforms.hot2.value.copy(patch); m.uniforms.t2.value = -2.6 * cool; m.uniforms.r2.value = 8; }); });
  return (
    <>
      <mesh rotation-x={-Math.PI / 2} material={floor}><planeGeometry args={[1400, 1400]} /></mesh>
      <primitive object={A.hot.root} />
    </>
  );
}

// ------------------------------------------------------------------ shots (times follow the narration)
const S = [];
const add = (id, t0, t1, Scene, cam, extra = {}) => S.push({ id, t0, t1, Scene, cam, ...extra });
const END = 995 / 30;
// the loop frame: low over the hooks, looking back toward the throat
const FIELD = keys([[0, { pos: V(12, 6.5, 6), target: V(0, 0.8, 0), fov: 34, near: 0.1 }], [2.98, { pos: V(7.5, 4.6, 3.5), target: V(-1.5, 0.8, 0), fov: 32, near: 0.1 }, 'zoom']]);
add('field', 0, 2.98, Macro, whip(FIELD, { outDur: 0.16, outAng: 32, dur: 2.98 }), { minSamples: 2 });
add('count', 2.98, 4.42, Whole, near(whip(keys([[0, { pos: V(0, 112, 26), target: V(-1, 0, 0), fov: 34, roll: -1.5708 }], [1.44, { pos: V(0, 96, 21), target: V(-1, 0, 0), fov: 34, roll: -1.5708 }, 'zoom']]), { inDur: 0.18, inAng: -30 }), 0.5),
  { Overlay: ({ u }) => <Label text={String(Math.min(290, Math.round(290 * E.out(clamp((u - 0.1) / 0.9)))))} y={330} u={u} a={0.05} size={190} sub="HOOKS" /> });
add('back', 4.42, 5.52, Macro, keys([[0, { pos: V(-2, 2.6, 16), target: V(-4, 1.0, 0), fov: 30, near: 0.1 }], [1.1, { pos: V(-4, 2.3, 13), target: V(-6, 1.0, 0), fov: 28, near: 0.1 }, 'zoom']]),
  { Overlay: ({ u }) => <Tag text="← TO THE THROAT" x={540} y={420} u={u} a={0.1} size={64} /> });
add('keratin', 5.52, 8.1, Single, whip(keys([[0, { pos: V(10, 2, 32), target: V(4, -2.5, 0), fov: 32, near: 0.1 }], [2.58, { pos: V(4, 4, 24), target: V(3, -2, 0), fov: 32, near: 0.1 }, 'zoom']]), { inDur: 0.18, inAng: 30 }),
  { opts: { spin: 0.3, yaw0: 0 }, Overlay: ({ u }) => <><Label text="KERATIN" y={360} u={u} a={0.15} size={110} /><Label text="like your fingernails" y={470} u={u} a={1.2} size={58} /></> });
add('tip', 8.1, 11.05, Single, whip(keys([[0, { pos: V(16, 6, 12), target: V(0, 0, 0), fov: 32, near: 0.1 }], [0.9, { pos: V(10, 12, 9), target: V(0, 0, 0), fov: 30, near: 0.1 }, 'io'], [2.95, { pos: V(6, 11, 6), target: V(0, -0.5, 0), fov: 30, near: 0.1 }, 'zoom']]), { inDur: 0.2, inAng: -35 }),
  { opts: { spin: 0.35, yaw0: 0.3, fill: (u) => clamp((u - 1.9) / 0.8) }, Overlay: ({ u }) => <Label text="HOLLOW" y={360} u={u} a={0.8} b={2.0} size={110} /> });
add('licks', 11.05, 12.02, Room, keys([[0, { pos: V(62, 30, 70), target: V(18, 18, 2), fov: 28 }], [0.97, { pos: V(54, 27, 58), target: V(19, 18, 2), fov: 26 }, 'zoom']]),
  { opts: { cat: (u, t, cat) => grooming(cat, t) } });
add('fill', 12.02, 14.13, Macro, whip(keys([[0, { pos: V(0.5, 8.0, 7.0), target: V(-3.5, 1.2, 0.5), fov: 30, near: 0.05 }], [2.11, { pos: V(-0.8, 6.6, 5.4), target: V(-3.8, 1.2, 0.5), fov: 28, near: 0.05 }, 'zoom']]), { inDur: 0.18, inAng: 30 }),
  { opts: { fill: (u) => clamp((u - 0.3) / 1.2) }, minSamples: 2 });
const LEAD = (u) => -6 + 10 * u;
add('rake', 14.13, 16.65, FurSection, whip((u) => { const L = LEAD(u); return { pos: V(L + 6, 2.8, 14 - 1.5 * u), target: V(L - 0.5, 1.3, 0), fov: 30, near: 0.1 }; }, { inDur: 0.2, inAng: -30 }),
  { opts: { x: LEAD, press: (u) => E.out(clamp((u - 0.15) / 0.7)) }, Overlay: ({ u, t, shot }) => <Pin shot={shot} t={t} u={u} a={1.7} at={V(LEAD(1.7) + 4, 0.1, 4)} text="SKIN" dx={140} dy={-230} size={56} /> });
add('skin', 16.65, 18.7, FurSection, keys([[0, { pos: V(-6, 3.5, 17), target: V(-10, 0.5, 0), fov: 30, near: 0.1 }], [2.05, { pos: V(-12, 2.8, 14), target: V(-15, 0.4, 0), fov: 28, near: 0.1 }, 'zoom']]),
  { opts: { x: (u) => 20 + 6 * u, press: () => 1 } });
add('both', 18.7, 21.87, Macro, near(whip(orbit({ c: V(-2, 1, 0), r0: 7, r1: 5, a0: 60, a1: 20, h0: 11, h1: 8.5, fov0: 32, fov1: 30, dur: 3.17, en: 'zoom' }), { inDur: 0.2, inAng: 35 }), 0.05),
  { opts: { fill: () => 1 }, Overlay: ({ u }) => <><Tag text="BRUSH" x={330} y={400} u={u} a={0.4} size={70} bg="rgba(30,30,30,0.8)" /><Tag text="+ SPONGE" x={720} y={400} u={u} a={1.3} size={70} bg="rgba(60,140,200,0.85)" /></> });
add('groom', 21.87, 25.35, Room, whip(orbit({ c: V(18, 19, 2), r0: 80, r1: 64, a0: 70, a1: 40, h0: 10, h1: 7, fov0: 28, fov1: 26, dur: 3.48, en: 'zoom' }), { inDur: 0.2, inAng: -35 }),
  { opts: { rot: 1.4, cat: (u, t, cat) => grooming(cat, t) }, Overlay: ({ u }) => <Label text="24%" sub="of its waking hours" y={360} u={u} a={1.25} size={170} /> });
add('thermal', 25.35, 27.7, Thermal, whip(orbit({ c: V(12, 17, 2), r0: 125, r1: 105, a0: 60, a1: 35, h0: 20, h1: 12, fov0: 30, fov1: 30, dur: 2.35, en: 'zoom' }), { inDur: 0.2, inAng: 35 }),
  { opts: { cool: (u) => clamp(u / 2) }, Overlay: ({ u }) => <ThermalHUD u={u} /> });
add('sweat', 27.7, 29.5, Thermal, keys([[0, { pos: V(52, 30, 62), target: V(10, 17, 4), fov: 30 }], [1.8, { pos: V(44, 26, 52), target: V(10, 17, 4), fov: 28 }, 'zoom']]),
  { opts: { cool: () => 1 }, Overlay: ({ u, t, shot }) => <><ThermalHUD u={u} /><Pin shot={shot} t={t} u={u} a={0.2} at={PATCH} text="COOLER" dx={170} dy={-200} size={56} dot="#58c6ff" /></> });
add('lickHand', 29.5, 31.65, Room, whip(keys([[0, { pos: V(22, 34, 78), target: V(30, 21, 1), fov: 28 }], [2.15, { pos: V(24, 29, 60), target: V(31, 21, 1), fov: 26 }, 'zoom']]), { inDur: 0.2, inAng: -30 }),
  { opts: { hand: true, cat: (u, t) => { const lk = 0.5 + 0.5 * Math.sin(t * 6.5); return { at: V(3, 0, 0), look: V(33, 18.5, 1), lookK: 1, open: 0.4, tongue: { out: 0.25 + 0.5 * lk, curl: 0.55, lift: 0.05 } }; } } });
// the loop: rush in over the hooks and land on the opening frame
add('loop', 31.65, END, Macro, (u) => { const k = E.quart(clamp(u / (END - 31.65))); const a = FIELD(0); return { ...a, pos: a.pos.clone().add(V(10 * (1 - k), 9 * (1 - k), 6 * (1 - k))), roll: -0.5 * (1 - k) }; },
  { minSamples: 3 });

export const TG_FRAMES = 995;
export const Tongue = makeShort({ key: 'tg', shots: S, load, look: { bloom: 0.3, grain: 0.18 } });
