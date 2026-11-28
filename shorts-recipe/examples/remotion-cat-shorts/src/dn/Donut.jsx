// #30 "Why cats sleep curled up like a donut" — real photogrammetry scans of three sleeping tabbies, a cold room with snow
// outside, a warm lounge and a hot veranda (Poly Haven HDRIs), ambientCG floors and fabrics, a thermal-camera look.
// Units: centimetres. Every shot is ~2 s with a fast camera move.
import { useMemo, useLayoutEffect } from 'react';
import { useThree } from '@react-three/fiber';
import { Environment, ContactShadows } from '@react-three/drei';
import * as THREE from 'three';
import { makeShort, useTick, clock } from '../engine/Stage.jsx';
import { keys, orbit, whip } from '../engine/cam.js';
import { makeMotes, sampleSurface, portalMat, frostTex, makeThermostat, thermalScanMat } from '../engine/fx.js';
import { Tag, Pin, ThermalHUD, project, Label } from '../engine/ui.jsx';
import { getInputProps } from 'remotion';
import { V, E, clamp, lerp, seg, h3, loadHDR, loadACG, pbrMat, loadScan, asset, thermalMat, shadowSun, envK } from '../kit/kit.js';

const RULE_TABLE = (r, g, b, h, s, l) => (l > 0.5 && s < 0.22) || (l > 0.62 && s < 0.3);
async function load() {
  const [cold, warm, hot, snow] = await Promise.all(['small_empty_room_3_4k.hdr', 'wooden_lounge_4k.hdr', 'veranda_4k.hdr', 'snowy_forest_path_01_2k.hdr'].map(loadHDR));
  const [wood, tiles, plaster, rug] = await Promise.all(['WoodFloor051', 'Tiles107', 'Plaster001', 'Carpet016'].map(loadACG));
  const tight = await loadScan(asset('cats/scan_other.glb'), { scale: 70, keep: 'all' });      // tabby curled in a tight ball on a fleece
  const loose = await loadScan(asset('cats/scan_bed.glb'), { scale: 100, keep: 'all' });       // tabby loosely curled on a blanket
  const flat = await loadScan(asset('cats/scan_table.glb'), { scale: 100, keep: 'all' });   // tabby stretched out on a white board, legs over the edge
  for (const s of [tight, loose, flat]) s.traverse((o) => { if (o.isMesh) { o.material.roughness = 0.92; o.material.envMapIntensity = 0.9; } });
  // where the heat leaves from: points on the cats' fur (not the blankets under them)
  const heatTight = sampleSurface(tight, 260, (p) => p.y > 4 && Math.hypot(p.x, p.z) < 26);
  const heatLoose = sampleSurface(loose, 520, (p) => p.y > 3);
  return { cold, warm, hot, snow, wood, tiles, plaster, rug, tight, loose, flat, heatTight, heatLoose };
}

// ------------------------------------------------------------------ positions (cm)
const TIGHT = V(0, 0, 0), LOOSE = V(-78, 0, 16);
const NOSE = V(4, 4, 27);                   // the tight cat's face, tucked down beside its paws (scan space)
const TAIL = V(-6, 12, 17), PAWS = V(-13, 4, 30);
const WALL_Z = -150, WIN = { x0: -62, x1: 62, y0: 78, y1: 228 }, STAT = V(112, 142, WALL_Z + 0.2);

// ------------------------------------------------------------------ helpers
const Env = ({ map, bg = 0.8, env = 1, blur = 0.0, rot = 0 }) => <Environment map={map} background backgroundIntensity={bg} environmentIntensity={env} backgroundBlurriness={blur} backgroundRotation={[0, rot, 0]} environmentRotation={[0, rot, 0]} />;
function useThermal(src, rule) { return useMemo(() => { const c = src.clone(); c.traverse((o) => { if (o.isMesh) { o.material = thermalScanMat(o.material.map, rule(o)); o.castShadow = false; } }); return c; }, []); }
function Floor({ set, rep = 7, size = 1400, y = 0, thermal = null, ...p }) {
  const m = useMemo(() => (thermal ? thermalMat(thermal) : pbrMat(set, { rep: [rep, rep], rough: 0.85 })), []);
  return <mesh rotation-x={-Math.PI / 2} position-y={y} receiveShadow material={m} {...p}><planeGeometry args={[size, size]} /></mesh>;
}
// heat leaving a cat's fur: wisps rising from points on the coat
function HeatWisps({ pts, at, rate = 1, color = 0xff8a36, size = 4.2 }) {
  const m = useMemo(() => makeMotes(pts.length, { color, size }), []);
  useTick((t) => {
    const { pa, aa, sa, seeds } = m.userData;
    pts.forEach((q, i) => { const s = seeds[i]; const age = ((t * 0.55 + s[0]) % 1 + 1) % 1;
      const p = q.p.clone().addScaledVector(q.n, 2 + age * 7); p.y += age * age * 26; p.x += Math.sin(t * 2 + s[1] * 9) * 1.5 * age; p.z += Math.cos(t * 1.7 + s[2] * 9) * 1.5 * age;
      pa[i * 3] = p.x; pa[i * 3 + 1] = p.y; pa[i * 3 + 2] = p.z; aa[i] = rate * 0.75 * Math.sin(Math.PI * age) * (0.5 + s[3]); sa[i] = size * (0.8 + 1.1 * age); });
    m.commit();
  });
  return <primitive object={m} position={at} />;
}
// cold air sliding across the floor and around the tight cat
function ColdAir({ amt = 1 }) {
  const m = useMemo(() => makeMotes(1100, { color: 0xcfe6ff, size: 1.4 }), []);
  useTick((t) => {
    const { pa, aa, sa, seeds } = m.userData;
    seeds.forEach((s, i) => { let x = -220 + (((t * 55 + s[0] * 440) % 440) + 440) % 440, y = 1 + s[1] * s[1] * 22, z = -70 + s[2] * 140;
      const d = Math.hypot(x, z), R = 34 + y * 0.3; if (d < R + 14) { const k = (R + 14 - d) / 14; z += Math.sign(z || 1) * k * 16; y += k * 6; }
      pa[i * 3] = x; pa[i * 3 + 1] = y; pa[i * 3 + 2] = z; aa[i] = amt * 0.6 * clamp((x + 220) / 60) * clamp((220 - x) / 60) * (0.4 + s[3]); sa[i] = 0.9 + 1.4 * s[3]; });
    m.commit();
  });
  return <primitive object={m} />;
}
// warm breath circling in the pocket between the nose and the tail
function Breath({ amt = 1 }) {
  const m = useMemo(() => makeMotes(160, { color: 0xffa24a, size: 0.9 }), []);
  useTick((t) => {
    const { pa, aa, sa, seeds } = m.userData;
    seeds.forEach((s, i) => { const a = t * (1.2 + s[0]) + s[1] * 6.28, r = 1.5 + 3.5 * s[2], br = 0.5 + 0.5 * Math.sin(t * 2.4);
      pa[i * 3] = NOSE.x + Math.cos(a) * r * 1.6; pa[i * 3 + 1] = NOSE.y + 3 + Math.sin(a * 0.7 + s[3] * 6) * 2.5; pa[i * 3 + 2] = NOSE.z - 2 + Math.sin(a) * r * 0.9;
      aa[i] = amt * (0.5 + 0.5 * br) * (0.4 + s[3]); sa[i] = 0.9 + 1.2 * s[0]; });
    m.commit();
  });
  return <primitive object={m} />;
}
// snow falling outside the window
function Snow() {
  const m = useMemo(() => makeMotes(500, { color: 0xffffff, size: 1.1, additive: false }), []);
  useTick((t) => {
    const { pa, aa, sa, seeds } = m.userData;
    seeds.forEach((s, i) => { pa[i * 3] = WIN.x0 - 20 + s[0] * (WIN.x1 - WIN.x0 + 40) + Math.sin(t * 0.8 + s[2] * 9) * 4; pa[i * 3 + 1] = WIN.y1 + 10 - (((t * (14 + 10 * s[1]) + s[3] * 200) % 170) + 170) % 170; pa[i * 3 + 2] = WALL_Z - 8 - s[2] * 30; aa[i] = 0.9; sa[i] = 0.6 + 1.0 * s[1]; });
    m.commit();
  });
  return <primitive object={m} />;
}

// ------------------------------------------------------------------ sets
// the cold room: a wood floor, a plaster wall with a frosted window onto a snowy forest, a thermostat
function WallAndWindow({ A, thermal }) {
  const parts = useMemo(() => {
    const wm = thermal ? thermalMat({ t0: 15, nz: 0.3 }) : pbrMat(A.plaster, { rep: [3, 3], rough: 0.9, color: 0xe9ecf0 });
    const fm = thermal ? thermalMat({ t0: 9 }) : new THREE.MeshStandardMaterial({ color: 0xf4f4f2, roughness: 0.45 });
    const box = (w, h, d, x, y, z, m) => { const b = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m); b.position.set(x, y, z); b.receiveShadow = true; return b; };
    const T = 14, g = new THREE.Group();
    g.add(box(600, WIN.y0, T, 0, WIN.y0 / 2, WALL_Z - T / 2, wm), box(600, 320 - WIN.y1, T, 0, (320 + WIN.y1) / 2, WALL_Z - T / 2, wm));
    g.add(box(300 + WIN.x0, WIN.y1 - WIN.y0, T, (-300 + WIN.x0) / 2, (WIN.y0 + WIN.y1) / 2, WALL_Z - T / 2, wm), box(300 - WIN.x1, WIN.y1 - WIN.y0, T, (300 + WIN.x1) / 2, (WIN.y0 + WIN.y1) / 2, WALL_Z - T / 2, wm));
    const cx = (WIN.x0 + WIN.x1) / 2, cy = (WIN.y0 + WIN.y1) / 2, ww = WIN.x1 - WIN.x0, hh = WIN.y1 - WIN.y0;
    for (const [w, h, x, y] of [[ww + 8, 7, cx, WIN.y0], [ww + 8, 7, cx, WIN.y1], [7, hh, WIN.x0, cy], [7, hh, WIN.x1, cy], [4, hh, cx, cy], [ww, 4, cx, cy + 10]]) g.add(box(w, h, 6, x, y, WALL_Z - 5, fm));
    g.add(box(ww + 24, 5, 16, cx, WIN.y0 - 3, WALL_Z + 4, fm));                         // sill
    if (!thermal) {
      const portal = new THREE.Mesh(new THREE.PlaneGeometry(ww + 120, hh + 120), portalMat(A.snow, { gain: 1.25, rot: 0.12, tint: new THREE.Color(0.92, 0.97, 1.08) })); portal.position.set(cx, cy, WALL_Z - 60); g.add(portal);
      const glass = new THREE.Mesh(new THREE.PlaneGeometry(ww, hh), new THREE.MeshPhysicalMaterial({ color: 0xffffff, roughness: 0.04, transparent: true, opacity: 0.08, envMapIntensity: 1.5 })); glass.position.set(cx, cy, WALL_Z - 4); g.add(glass);
      const frost = new THREE.Mesh(new THREE.PlaneGeometry(ww, hh), new THREE.MeshStandardMaterial({ map: frostTex(), transparent: true, roughness: 0.6, depthWrite: false })); frost.position.set(cx, cy, WALL_Z - 3.5); g.add(frost);
    } else {
      const pane = new THREE.Mesh(new THREE.PlaneGeometry(ww, hh), thermalMat({ t0: 4, nz: 0.5 })); pane.position.set(cx, cy, WALL_Z - 4); g.add(pane);
    }
    const stat = makeThermostat(); stat.position.copy(STAT); stat.scale.setScalar(1.3); g.add(stat); g.userData.stat = stat;
    if (thermal) stat.traverse((o) => { if (o.isMesh) o.material = thermalMat({ t0: 22 }); });
    return g;
  }, []);
  return <primitive object={parts} />;
}
function Cold({ A, shot }) {
  const o = shot.opts || {}, th = !!o.thermal;
  const tightT = useThermal(A.tight, () => ({ tCat: 31, tHot: 36.5, hot: V(0, 8, 4), r: 18, tBg: 20.5, warmBg: 6, kind: 'blue' }));
  const looseT = useThermal(A.loose, () => ({ tCat: 30, tHot: 34.5, hot: V(LOOSE.x, 6, LOOSE.z), r: 22, tBg: 20.5, warmBg: 5, kind: 'white' }));
  const { scene } = useThree();
  useLayoutEffect(() => { if (th) { scene.background = new THREE.Color(0x0b0418); scene.environment = null; } }, []);
  const statRef = useMemo(() => ({ g: null }), []);
  useTick((t) => { const u = t - shot.t0; const s = scene.getObjectByName('wall')?.children[0]?.userData.stat; if (s && o.stat) { const [a, b, t0, t1] = o.stat; s.userData.set(lerp(a, b, E.io(seg(u, t0, t1))), b > a ? E.io(seg(u, t0, t1)) : 0); } });
  return (
    <>
      {!th && <Env map={A.cold} bg={0.55} env={0.75} rot={1.2} />}
      {!th && <directionalLight castShadow position={[60, 330, -320]} intensity={2.4} color={0xd8e6ff} shadow-mapSize={[2048, 2048]} shadow-bias={-0.0004} shadow-normalBias={0.5} shadow-radius={6}
        shadow-camera-left={-160} shadow-camera-right={160} shadow-camera-top={160} shadow-camera-bottom={-160} shadow-camera-far={1200} />}
      {!th && <directionalLight position={[-200, 140, 260]} intensity={0.55} color={0xb9cdf0} />}
      <Floor set={A.wood} thermal={th ? { t0: 19.2, nz: 0.35 } : null} />
      <group name="wall"><WallAndWindow A={A} thermal={th} /></group>
      {(o.cats || ['tight']).includes('tight') && <primitive object={th ? tightT : A.tight} position={TIGHT} rotation-y={0} />}
      {(o.cats || []).includes('loose') && <primitive object={th ? looseT : A.loose} position={LOOSE} rotation-y={0.5} />}
      {!th && <ContactShadows position={[0, 0.2, 0]} scale={260} blur={2.4} opacity={0.45} far={40} resolution={1024} frames={1} />}
      {!th && <Snow />}
      {o.heat && <HeatWisps pts={A.heatLoose} at={LOOSE} rate={o.heat} />}
      {o.heat && <HeatWisps pts={A.heatTight} at={TIGHT} rate={o.heat * 0.45} />}
      {o.coldAir && <ColdAir amt={o.coldAir} />}
      {o.breath && <Breath amt={o.breath} />}
    </>
  );
}
// the warm lounge: the loosely curled tabby on a rug, low golden sun
function Warm({ A, shot }) {
  return (
    <>
      <Env map={A.warm} bg={0.9} env={1.0} rot={2.2} />
      <directionalLight castShadow position={[220, 160, 140]} intensity={3.4} color={0xffcf8f} shadow-mapSize={[2048, 2048]} shadow-bias={-0.0004} shadow-normalBias={0.5} shadow-radius={5}
        shadow-camera-left={-140} shadow-camera-right={140} shadow-camera-top={140} shadow-camera-bottom={-140} shadow-camera-far={1200} />
      <Floor set={A.wood} />
      <mesh rotation-x={-Math.PI / 2} position-y={0.3} receiveShadow material={useMemo(() => pbrMat(A.rug, { rep: [2, 1.4], rough: 1, color: 0xf3e4cf }), [])}><planeGeometry args={[220, 150]} /></mesh>
      <primitive object={A.loose} position={[0, 0.6, 0]} rotation-y={0.5} />
      <ContactShadows position={[0, 0.7, 0]} scale={200} blur={2.2} opacity={0.4} far={30} resolution={1024} frames={1} />
    </>
  );
}
// the hot day: the stretched-out tabby on the edge of a cool tiled step on a sunny veranda
const STEP_H = 34;
function Hot({ A, shot }) {
  const o = shot.opts || {}, th = !!o.thermal;
  const flatT = useThermal(A.flat, () => ({ tCat: 33, tHot: 37, hot: V(0, STEP_H + 6, 0), r: 22, tBg: 23, warmBg: 9, kind: 'white', planeY: STEP_H + 0.4, planeTol: 1.6 }));
  const { scene } = useThree();
  const stepMat = useMemo(() => th ? null : pbrMat(A.tiles, { rep: [1.6, 0.8], rough: 0.35, color: 0xf2f2f0 }), []);
  const stepTh = useMemo(() => th ? thermalMat({ t0: 24.5, hot2: V(10, STEP_H, 0), r2: 26, t2: 0, nz: 0.0 }) : null, []);
  useLayoutEffect(() => { if (th) { scene.background = new THREE.Color(0x0b0418); scene.environment = null; } }, []);
  useTick((t) => { if (stepTh) stepTh.uniforms.t2.value = 11 * E.out(seg(t - shot.t0, 0.1, 1.6)); });
  return (
    <>
      {!th && <Env map={A.hot} bg={1.0} env={1.1} rot={getInputProps().hotRot ?? 1.6} />}
      {!th && <directionalLight castShadow position={[180, 300, 160]} intensity={4.6} color={0xfff1dc} shadow-mapSize={[2048, 2048]} shadow-bias={-0.0004} shadow-normalBias={0.5} shadow-radius={3}
        shadow-camera-left={-160} shadow-camera-right={160} shadow-camera-top={160} shadow-camera-bottom={-160} shadow-camera-far={1200} />}
      {th ? <mesh rotation-x={-Math.PI / 2}><planeGeometry args={[1400, 1400]} /><meshBasicMaterial color={new THREE.Color(0.2, 0.015, 0.42)} toneMapped={false} /></mesh> : <Floor set={A.tiles} rep={9} />}
      <mesh position={[62, STEP_H / 2, 0]} castShadow receiveShadow material={th ? stepTh : stepMat}><boxGeometry args={[160, STEP_H, 150]} /></mesh>
      <primitive object={th ? flatT : A.flat} position={[0, STEP_H - 20.6, 0]} />
    </>
  );
}

// ------------------------------------------------------------------ shots (times follow the narration)
const S = [];
const add = (id, t0, t1, Scene, cam, extra = {}) => S.push({ id, t0, t1, Scene, cam, ...extra });
// the loop frame: high over the tight donut, turning
const HOOK = orbit({ c: V(2, 6, 4), r0: 20, r1: 46, a0: -70, a1: 10, h0: 330, h1: 178, fov0: 32, fov1: 34, dur: 2.55, en: 'zoom', roll0: -18, roll1: 0 });
add('hook', 0, 2.55, Cold, whip(HOOK, { outDur: 0.18, outAng: -40, dur: 2.55 }), { minSamples: 3 });
add('thermal', 2.55, 4.2, Cold, whip(keys([[0, { pos: V(150, 190, 170), target: V(0, 8, 4), fov: 36 }], [1.65, { pos: V(78, 78, 112), target: V(0, 8, 4), fov: 34 }, 'zoom']]), { inDur: 0.2, inAng: 35 }),
  { opts: { thermal: true, cats: ['tight'] }, Overlay: ({ u, t, shot }) => <ThermalHUD u={u} cross={project(shot, t, V(0, 10, 4))} reading="34°" /> });
add('window', 4.2, 5.4, Cold, whip(keys([[0, { pos: V(-40, 150, -20), target: V(-5, 150, WALL_Z), fov: 40 }], [1.2, { pos: V(70, 146, -62), target: V(112, 142, WALL_Z), fov: 30 }, 'zoom']]), { inDur: 0.18, inAng: -30 }),
  { opts: { stat: [19, 16, 0.2, 1.0] } });
add('tight', 5.4, 6.95, Cold, orbit({ c: V(2, 6, 6), r0: 150, r1: 96, a0: 150, a1: 105, h0: 60, h1: 92, fov0: 36, fov1: 34, dur: 1.55, en: 'zoom' }),
  { Overlay: ({ u }) => <Tag text="16 °C" x={540} y={380} u={u} a={0.15} bg="rgba(30,90,200,0.85)" size={78} /> });
add('compare', 6.95, 9.4, Cold, keys([[0, { pos: V(-170, 120, 150), target: V(-70, 8, 14), fov: 36 }], [2.45, { pos: V(-40, 110, 165), target: V(-34, 8, 10), fov: 38 }, 'zoom']]),
  { opts: { cats: ['loose', 'tight'], heat: 1 }, minSamples: 2,
    Overlay: ({ u, t, shot }) => <><Pin shot={shot} t={t} u={u} a={0.25} at={V(-78, 14, 16)} text="LOOSE" dy={-210} /><Pin shot={shot} t={t} u={u} a={1.3} at={V(0, 20, 4)} text="TIGHT" dy={-210} /></> });
add('coldair', 9.4, 11.0, Cold, keys([[0, { pos: V(-160, 14, 40), target: V(0, 10, 0), fov: 30 }], [1.6, { pos: V(-95, 22, 58), target: V(0, 10, 4), fov: 28 }, 'zoom']]),
  { opts: { coldAir: 1 }, minSamples: 2 });
add('lessheat', 11.0, 13.1, Cold, whip(orbit({ c: V(-38, 6, 8), r0: 70, r1: 40, a0: 60, a1: 20, h0: 330, h1: 270, fov0: 36, fov1: 34, dur: 2.1, en: 'zoom', roll0: 70, roll1: 90 }), { inDur: 0.2, inAng: 40 }),
  { opts: { thermal: true, cats: ['loose', 'tight'] }, Overlay: ({ u, t, shot }) => <><ThermalHUD u={u} /><Pin shot={shot} t={t} u={u} a={0.6} at={V(0, 18, 4)} text="LESS HEAT LOST" dx={-40} dy={-260} dot="#7fd0ff" /></> });
add('nose', 13.1, 14.65, Cold, keys([[0, { pos: V(55, 95, 120), target: V(2, 5, 24), fov: 38, bokeh: 3 }], [1.55, { pos: V(20, 44, 64), target: V(2, 5, 24), fov: 34, bokeh: 4 }, 'zoom']]),
  { Overlay: ({ u, t, shot }) => <><Pin shot={shot} t={t} u={u} a={0.45} at={NOSE} text="NOSE" dx={150} dy={210} /><Pin shot={shot} t={t} u={u} a={0.8} at={TAIL} text="TAIL" dx={-120} dy={-230} /></> });
add('breath', 14.65, 16.85, Cold, orbit({ c: V(2, 5, 26), r0: 46, r1: 36, a0: -10, a1: 40, h0: 38, h1: 30, fov0: 34, fov1: 32, dur: 2.2, en: 'io' }),
  { opts: { breath: 1 }, Overlay: ({ u, t, shot }) => <Pin shot={shot} t={t} u={u} a={0.5} at={V(4, 6, 28)} text="WARM AIR" dy={-260} dot="#ff9a3c" /> });
add('scarf', 16.85, 19.2, Cold, whip(orbit({ c: V(-4, 8, 18), r0: 95, r1: 66, a0: -40, a1: 10, h0: 85, h1: 62, fov0: 34, fov1: 32, dur: 2.35, en: 'zoom' }), { inDur: 0.2, inAng: -40 }),
  { opts: { breath: 0.6 }, Overlay: ({ u, t, shot }) => <Pin shot={shot} t={t} u={u} a={0.55} at={TAIL} text="SCARF" dy={-260} /> });
add('statup', 19.2, 20.3, Cold, keys([[0, { pos: V(150, 150, -40), target: V(112, 142, WALL_Z), fov: 34, roll: 0.25 }], [1.1, { pos: V(112, 142, -92), target: V(112, 142, WALL_Z), fov: 26, roll: 0 }, 'zoom']]),
  { opts: { stat: [16, 22, 0.05, 0.9] }, minSamples: 3 });
add('warm', 20.3, 21.95, Warm, whip(orbit({ c: V(0, 6, 0), r0: 150, r1: 96, a0: 160, a1: 210, h0: 95, h1: 60, fov0: 34, fov1: 32, dur: 1.65, en: 'zoom' }), { inDur: 0.2, inAng: 35 }),
  { Overlay: ({ u }) => <Tag text="22 °C" x={540} y={380} u={u} a={0.2} bg="rgba(235,130,30,0.9)" size={78} /> });
add('hot', 21.95, 23.85, Hot, keys([[0, { pos: V(-170, 34, 140), target: V(-6, STEP_H + 4, 0), fov: 32 }], [1.9, { pos: V(-60, 58, 120), target: V(-6, STEP_H + 4, 0), fov: 32 }, 'zoom']]),
  { Overlay: ({ u }) => <Tag text="30 °C" x={540} y={380} u={u} a={0.25} bg="rgba(220,50,40,0.9)" size={78} /> });
add('dump', 23.85, 25.95, Hot, keys([[0, { pos: V(40, 230, 170), target: V(10, STEP_H, 10), fov: 36 }], [2.1, { pos: V(-10, 150, 130), target: V(8, STEP_H, 8), fov: 34 }, 'zoom']]),
  { opts: { thermal: true }, Overlay: ({ u, t, shot }) => <><ThermalHUD u={u} /><Pin shot={shot} t={t} u={u} a={0.9} at={V(40, STEP_H, 70)} text="COOL STONE" dy={220} dot="#7fd0ff" /></> });
add('again', 25.95, 28.3, Cold, whip(orbit({ c: V(2, 6, 4), r0: 130, r1: 80, a0: 230, a1: 290, h0: 190, h1: 150, fov0: 36, fov1: 34, dur: 2.35, en: 'zoom' }), { inDur: 0.2, inAng: 40 }),
  { Overlay: ({ u }) => <Tag text="16 °C" x={540} y={380} u={u} a={0.3} bg="rgba(30,90,200,0.85)" size={78} /> });
add('turnup', 28.3, 29.05, Cold, keys([[0, { pos: V(112, 142, -70), target: V(112, 142, WALL_Z), fov: 30, roll: -0.2 }], [0.75, { pos: V(112, 142, -100), target: V(112, 142, WALL_Z), fov: 24, roll: 0.15 }, 'zoom']]),
  { opts: { stat: [16, 24, 0.0, 0.55] }, minSamples: 3 });
// back to the hook frame: arrive on exactly the pose the video opens on
const END = 893 / 30;
add('loop', 29.05, END, Cold, (u) => { const k = E.quart(clamp(u / (END - 29.05))); const a = HOOK(0); const pos = a.pos.clone().add(V(0, 120 * (1 - k), 0)); const tg = a.target.clone().add(V(60 * (1 - k), 0, 0)); return { ...a, pos, target: tg, roll: a.roll + 0.5 * (1 - k) }; }, { minSamples: 3 });

export const DONUT_FRAMES = 893;
export const Donut = makeShort({ key: 'dn', shots: S, load, look: { bloom: 0.3, grain: 0.2 } });
