// #48 "Why reindeer eyes turn blue in winter". Stokkan et al. (2013), "Shifting mirrors", Proc. R. Soc. B 280: the tapetum
// lucidum of Arctic reindeer is golden in summer and deep blue in winter, with markedly higher retinal sensitivity; its colour
// depends on the spacing of its collagen fibres, which winter pressure inside the eye is thought to squeeze closer. Hogg et
// al. (2011), J. Exp. Biol.: reindeer see ultraviolet; snow reflects UV and a wolf's fur absorbs it, so a white wolf looks
// dark. Antlers (Alaska Dept. of Fish & Game, Snopes): mature bulls drop theirs in late autumn / early winter; pregnant cows
// keep theirs until calving in spring. Models: a reindeer (CC BY, Sketchfab/Objaverse; its antlers are split off in code),
// a white wolf and a sleigh (CC BY). Skies: Poly Haven (CC0). The eye and its cut-away are built here (src/xm/eye.js). Units: cm.
import { useMemo, useLayoutEffect } from 'react';
import { useThree } from '@react-three/fiber';
import { Environment } from '@react-three/drei';
import * as THREE from 'three';
import { makeShort, useTick } from '../engine/Stage.jsx';
import { keys, whip } from '../engine/cam.js';
import { Tag, Label, Pin, project } from '../engine/ui.jsx';
import { V, E, clamp, lerp, rng, loadHDR, loadACG, loadTex, gltfL, asset } from '../kit/kit.js';
import { loadModel, DOT } from '../n3/common.jsx';
import { makeSnow } from '../xm/deco.js';
import { landMat, makeValley, groundY, makeAurora } from '../xm/iceland.js';
import { reindeerEye, eyeSection, shineCol, GOLD, BLUE } from '../xm/eye.js';

export const RD_FRAMES = 1090; const END = RD_FRAMES / 30;
const MOON = V(0.784, 0.239, 0.574);
const SUN = V(-0.62, 0.16, -0.77);   // a low summer sun (midnight sun) to the north-west

// ------------------------------------------------------------------ the reindeer: split into body and antlers
async function loadDeer() {
  const g = await gltfL.loadAsync(asset('rd/reindeer.glb')); let mesh = null; g.scene.traverse((o) => { if (o.isMesh) mesh = o; }); g.scene.updateMatrixWorld(true);
  let geo = mesh.geometry.clone(); geo.applyMatrix4(mesh.matrixWorld); if (geo.index) geo = geo.toNonIndexed();
  const P = geo.attributes.position, n = P.count; const key = (i) => `${Math.round(P.getX(i) * 2000)},${Math.round(P.getY(i) * 2000)},${Math.round(P.getZ(i) * 2000)}`;
  const id = new Map(), par = []; const find = (a) => { while (par[a] !== a) a = par[a] = par[par[a]]; return a; };
  const vid = new Int32Array(n); for (let i = 0; i < n; i++) { const k = key(i); if (!id.has(k)) { id.set(k, par.length); par.push(par.length); } vid[i] = id.get(k); }
  for (let t = 0; t < n / 3; t++) { const a = find(vid[3 * t]); par[find(vid[3 * t + 1])] = a; par[find(vid[3 * t + 2])] = a; }
  const box = new Map(); for (let i = 0; i < n; i++) { const r = find(vid[i]); const b = box.get(r) || { x0: 1e9, x1: -1e9, y0: 1e9, y1: -1e9, z0: 1e9, z1: -1e9 };
    b.x0 = Math.min(b.x0, P.getX(i)); b.x1 = Math.max(b.x1, P.getX(i)); b.y0 = Math.min(b.y0, P.getY(i)); b.y1 = Math.max(b.y1, P.getY(i)); b.z0 = Math.min(b.z0, P.getZ(i)); b.z1 = Math.max(b.z1, P.getZ(i)); box.set(r, b); }
  const isAnt = (b) => b.y0 > 0.25 && b.y1 > 0.6;
  const sub = (keep) => { const out = new THREE.BufferGeometry(); const tris = []; for (let t = 0; t < n / 3; t++) if (keep(box.get(find(vid[3 * t])))) tris.push(t);
    for (const [nm, a] of Object.entries(geo.attributes)) { const sz = a.itemSize, arr = new Float32Array(tris.length * 3 * sz); let o = 0; for (const t of tris) for (let q = 0; q < 3; q++) { for (let c = 0; c < sz; c++) arr[o * sz + c] = a.array[(3 * t + q) * sz + c]; o++; } out.setAttribute(nm, new THREE.BufferAttribute(arr, sz)); }
    out.scale(100, 100, 100); out.translate(0, 70.9, 0); out.computeBoundingSphere(); return out; };
  const body = sub((b) => !isAnt(b)), ant = sub(isAnt);
  // the head: the part with the front-most point (the nose), not the antlers
  let head = null; box.forEach((b) => { if (!isAnt(b) && b.y0 > -0.1 && (!head || b.x0 < head.x0)) head = b; });
  const eye = V(100 * (head.x0 + 0.44 * (head.x1 - head.x0)), 100 * (head.y0 + 0.74 * (head.y1 - head.y0)) + 70.9, 100 * head.z1 + 1.5);   // on the surface
  const mat = mesh.material.clone(); mat.roughness = 0.9; mat.metalness = 0; if (mat.map) mat.map.anisotropy = 8;
  return { body, ant, mat, eye };
}
function makeDeer(D, { antlers = true, shine = true } = {}) {
  const g = new THREE.Group(); const b = new THREE.Mesh(D.body, D.mat); b.castShadow = b.receiveShadow = true; g.add(b);
  const a = new THREE.Mesh(D.ant, D.mat); a.castShadow = true; a.visible = antlers; g.add(a);
  const sm = new THREE.SpriteMaterial({ map: DOT, color: BLUE.clone(), transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, opacity: 1 });
  const eyes = [1, -1].map((s) => { const sp = new THREE.Sprite(sm); sp.position.set(D.eye.x - 1, D.eye.y, s * D.eye.z); sp.scale.setScalar(22); sp.visible = shine; g.add(sp); return sp; });
  g.userData = { antler: a, eyes, sm };
  return g;
}

async function load() {
  const [winter, summer, studio] = await Promise.all(['qwantani_moonrise_puresky_4k.hdr', 'qwantani_sunset_puresky_4k.hdr', 'studio_small_08_2k.hdr'].map(loadHDR));
  const ph = async (id) => { const b = `pht/${id}/${id}_`; const [map, nor, rough] = await Promise.all([loadTex(b + 'diff_2k.jpg'), loadTex(b + 'nor_gl_2k.jpg', false), loadTex(b + 'rough_2k.jpg', false)]); return { map, nor, rough }; };
  const [snow, grass, stone] = await Promise.all(['snow_02', 'withered_grass', 'mossy_stone_wall'].map(ph));
  const winterLand = landMat({ snow: snow.map, grass: stone.map, stone: stone.map }, { snowK: 0.55, snowRep: 1 / 400, grassRep: 1 / 900, stoneRep: 1 / 900, stoneTop: -1e5, snowTint: [1.35, 1.4, 1.5] });
  const summerLand = landMat({ snow: snow.map, grass: grass.map, stone: stone.map }, { snowK: 3.0, grassRep: 1 / 260, stoneRep: 1 / 700, stoneTop: -1e5, tintGrass: [0.72, 0.8, 0.5] });
  const valleyW = makeValley(winterLand, { seg: 360 }); valleyW.position.y = -40;
  const valleyS = makeValley(summerLand, { seg: 360 }); valleyS.position.y = -40;
  const nearGeo = new THREE.PlaneGeometry(16000, 16000, 280, 280); nearGeo.rotateX(-Math.PI / 2); { const Pg = nearGeo.attributes.position; for (let i = 0; i < Pg.count; i++) Pg.setY(i, groundY(Pg.getX(i), Pg.getZ(i))); nearGeo.computeVertexNormals(); }
  const snowMat = (() => { const c = (t) => { const x = t.clone(); x.repeat.set(40, 40); x.needsUpdate = true; return x; }; return new THREE.MeshStandardMaterial({ map: c(snow.map), normalMap: c(snow.nor), roughnessMap: c(snow.rough), color: 0xdde6f4, roughness: 0.9 }); })();
  const grassMat = (() => { const c = (t) => { const x = t.clone(); x.repeat.set(60, 60); x.needsUpdate = true; return x; }; return new THREE.MeshStandardMaterial({ map: c(grass.map), normalMap: c(grass.nor), roughnessMap: c(grass.rough), color: 0xa8b878, roughness: 1 }); })();
  const groundW = new THREE.Mesh(nearGeo, snowMat), groundS = new THREE.Mesh(nearGeo, grassMat); groundW.receiveShadow = groundS.receiveShadow = true;
  const D = await loadDeer();
  const wolf = await loadModel('rd/wolf_white.glb', { len: 150 }); wolf.traverse((o) => { if (o.isMesh) { const m = o.material.clone(); m.roughness = 0.9; m.onBeforeCompile = (sh) => { sh.fragmentShader = sh.fragmentShader.replace('#include <map_fragment>', '#include <map_fragment>\nfloat lw = dot(diffuseColor.rgb, vec3(0.3, 0.59, 0.11)); diffuseColor.rgb = vec3(0.55 + 0.65 * lw) * vec3(0.97, 0.98, 1.0);'); }; m.customProgramCacheKey = () => 'whitewolf'; o.material = m; } });
  const sleigh = await loadModel('rd/sleigh.glb', { len: 300 });
  for (const m of [groundW, groundS, valleyW, valleyS]) m.userData.m0 = m.material; wolf.traverse((x) => { if (x.isMesh) x.userData.m0 = x.material; });
  console.log('INFO rd', JSON.stringify({ eye: D.eye.toArray().map(Math.round), wolf: wolf.userData.size.toArray().map(Math.round), sleigh: sleigh.userData.size.toArray().map(Math.round) }));
  return { winter, summer, studio, valleyW, valleyS, groundW, groundS, D, wolf, sleigh, snowTex: snow };
}

// ------------------------------------------------------------------ helpers
function Backdrop({ map, I = 1, rot = 0, color = null }) {
  const { scene } = useThree();
  useLayoutEffect(() => { scene.background = color ? new THREE.Color(color) : map; scene.backgroundIntensity = I; scene.backgroundRotation.set(0, rot, 0); return () => { scene.background = null; }; }, [map, I, rot, color]);
  return null;
}
// the herd: positions, headings and a speed (cm/s), all deterministic
const HERD = Array.from({ length: 11 }, (_, i) => { const r = rng(i + 7); return { p: V(-450 + r() * 900, 0, -500 + r() * 900 - i * 20), yaw: 0.25 + (r() - 0.5) * 0.25, s: 0.92 + r() * 0.16, v: 260 + r() * 80, ph: r() * 6 }; });

// ------------------------------------------------------------------ the Arctic: winter night or summer, the herd, the wolf, the sleigh
function Arctic({ A, shot }) {
  const o = shot.opts || {}; const summer = o.season === 'summer'; const { scene } = useThree();
  const S = useMemo(() => {
    const herd = HERD.map((h) => { const d = makeDeer(A.D, { shine: !summer }); d.scale.setScalar(h.s); return d; });
    const solo = makeDeer(A.D, { shine: false });
    const ag = A.D.ant.clone(); ag.computeBoundingBox(); const ac = ag.boundingBox.getCenter(V(0, 0, 0)); ag.translate(-ac.x, -ac.y, -ac.z); const fallen = new THREE.Mesh(ag, A.D.mat); fallen.castShadow = true; fallen.userData.c = ac;
    const team = new THREE.Group(); const sl = A.sleigh.clone(); sl.rotation.y = -Math.PI / 2; sl.position.set(420, 0, 0); team.add(sl);
    const deer = []; for (let i = 0; i < 8; i++) { const d = makeDeer(A.D, { shine: false }); d.position.set(-(Math.floor(i / 2)) * 210, 0, (i % 2 ? 1 : -1) * 70); team.add(d); deer.push(d); }
    const lm = new THREE.MeshStandardMaterial({ color: 0x3a2a20, roughness: 0.8 }); for (const s of [-1, 1]) { const l = new THREE.Mesh(new THREE.CylinderGeometry(1.2, 1.2, 1100, 6), lm); l.rotation.z = Math.PI / 2; l.position.set(-200, 95, s * 70); team.add(l); }
    const snow = makeSnow(1500, { box: [-2000, 0, -2000, 2000, 1600, 2000], fall: 60, size: 6, sway: 30, seed: 6, opacity: 0.85 });
    const aurora = makeAurora({ k: 0.75 });
    const uvGround = new THREE.MeshBasicMaterial({ color: 0xd9ccff }), uvDark = new THREE.MeshBasicMaterial({ color: 0x0b0814 }); const uvSky = new THREE.Color(0x2a1850);
    return { herd, solo, fallen, team, deer, snow, aurora, uvGround, uvDark, uvSky };
  }, []);
  const ground = summer ? A.groundS : A.groundW, valley = summer ? A.valleyS : A.valleyW;
  useTick((t) => {
    const u = t - shot.t0; const uv = o.uv ? o.uv(u) : 0;
    S.snow.userData.set(t); S.aurora.userData.set(t); S.snow.visible = !summer && !uv; S.aurora.visible = !summer && !uv;
    // the herd runs across the snow (a gentle bound in each stride)
    S.herd.forEach((d, i) => { const h = HERD[i]; const on = o.herd ? 1 : 0; d.visible = !!on; if (!on) return; const tt = t;
      const dir = V(-Math.cos(h.yaw), 0, Math.sin(h.yaw)); const p = h.p.clone().addScaledVector(dir, h.v * (u - 1) * (o.herdSpeed ?? 1));
      d.position.set(p.x, groundY(p.x, p.z) + 6 * Math.abs(Math.sin(tt * 5.5 + h.ph)), p.z); d.rotation.set(0, h.yaw, 0.05 * Math.sin(tt * 5.5 + h.ph));
      d.userData.sm.color.copy(shineCol(o.shineK ?? 1)); d.userData.sm.opacity = o.shine ?? (summer ? 0 : 1); });
    // one reindeer, close: the antlers come off (male) or stay (female)
    const so = o.solo ? o.solo(u, t) : null; S.solo.visible = !!so; S.fallen.visible = false;
    if (so) { S.solo.position.copy(so.pos); S.solo.rotation.set(0, so.yaw, 0); const a = S.solo.userData.antler; a.visible = !so.drop;
      if (so.drop != null && so.drop >= 0) { S.solo.updateMatrixWorld(true); const c0 = S.solo.localToWorld(S.fallen.userData.c.clone()); const tF = Math.sqrt(2 * (c0.y - so.pos.y - 8) / 981); const f = Math.min(so.drop, tF);
        S.fallen.visible = true; S.fallen.position.set(c0.x + 15 * f, c0.y - 490 * f * f, c0.z + 45 * f); S.fallen.rotation.set(2.2 * f, so.yaw + 0.6 * f, -1.6 * f); } }
    // the wolf
    A.wolf.visible = !!o.wolf; if (o.wolf) { const w = o.wolf(u, t); A.wolf.position.copy(w.pos); A.wolf.rotation.set(0, w.yaw, 0); }
    S.team.visible = !!o.team; if (o.team) { const k = o.team(u, t); S.team.position.set(k.x, groundY(k.x, k.z), k.z); S.team.rotation.y = k.yaw ?? 0; S.deer.forEach((d, i) => { d.position.y = 5 * Math.abs(Math.sin(t * 5.5 + i)); }); }
    // ultraviolet view: snow and sky glow, fur that absorbs UV goes dark
    ground.material = uv ? S.uvGround : ground.userData.m0; valley.material = uv ? S.uvGround : valley.userData.m0;
    A.wolf.traverse((x) => { if (x.isMesh) x.material = uv ? S.uvDark : x.userData.m0; });
    if (o.uv) { scene.background = uv ? S.uvSky : A.winter; scene.backgroundIntensity = uv ? 1 : (o.skyI ?? 0.28); }
    S.herd.forEach((d) => d.traverse((x) => { if (x.isMesh) { x.userData.m0 ??= x.material; x.material = uv ? S.uvDark : x.userData.m0; } }));
  });
  return (
    <>
      {summer ? <Backdrop map={A.summer} I={0.55} rot={1.2} /> : <Backdrop map={A.winter} I={o.skyI ?? 0.28} />}
      <Environment map={summer ? A.summer : A.winter} environmentIntensity={summer ? 0.45 : 0.2} environmentRotation={[0, summer ? 1.2 : 0, 0]} />
      <fogExp2 attach="fog" args={[summer ? 0xc8a070 : 0x1c2740, summer ? 3.5e-6 : 5e-6]} />
      <primitive object={valley} />
      <primitive object={ground} />
      {S.herd.map((d, i) => <primitive key={i} object={d} />)}
      <primitive object={S.solo} />
      <primitive object={S.fallen} />
      <primitive object={A.wolf} />
      <primitive object={S.team} />
      <primitive object={S.snow} />
      <primitive object={S.aurora} />
      {summer ? <directionalLight castShadow position={SUN.clone().multiplyScalar(300000).toArray()} intensity={3.2} color={0xffc070} shadow-mapSize={[2048, 2048]} shadow-bias={-0.0004} shadow-normalBias={2} shadow-camera-left={-3000} shadow-camera-right={3000} shadow-camera-top={3000} shadow-camera-bottom={-3000} shadow-camera-near={1000} shadow-camera-far={700000} />
        : <directionalLight castShadow position={MOON.clone().multiplyScalar(300000).toArray()} intensity={o.moonI ?? 1.9} color={0xbfd2ff} shadow-mapSize={[2048, 2048]} shadow-bias={-0.0004} shadow-normalBias={2} shadow-camera-left={-3000} shadow-camera-right={3000} shadow-camera-top={3000} shadow-camera-bottom={-3000} shadow-camera-near={1000} shadow-camera-far={700000} />}
      <hemisphereLight args={summer ? [0xffe0b0, 0x40381c, 0.5] : [0x3a4a70, 0x101418, 0.35]} />
    </>
  );
}

// ------------------------------------------------------------------ the eye, close
function EyeMacro({ A, shot }) {
  const o = shot.opts || {};
  const S = useMemo(() => { const e = reindeerEye(); return { e }; }, []);
  useTick((t) => { const u = t - shot.t0; const k = o.shineK ? o.shineK(u) : 1; const I = o.shineI ? o.shineI(u) : 2.2; S.e.userData.setShine(shineCol(k), I); });
  const summer = o.season === 'summer';
  return (
    <>
      <Backdrop map={summer ? A.summer : A.winter} I={summer ? 0.22 : 0.05} color={summer ? null : 0x030509} />
      <Environment map={summer ? A.summer : A.winter} environmentIntensity={summer ? 0.35 : 0.12} />
      <primitive object={S.e} />
      <directionalLight position={summer ? [-30, 40, -20] : [20, 40, -30]} intensity={summer ? 3.2 : 1.6} color={summer ? 0xffc070 : 0x9ab8ff} />
      <directionalLight position={[10, 6, 40]} intensity={summer ? 0.5 : 0.25} color={0xffffff} />
    </>
  );
}

// ------------------------------------------------------------------ the cut-away eye; the fibres
function Section({ A, shot }) {
  const o = shot.opts || {};
  const S = useMemo(() => { const s = eyeSection(); const arrows = new THREE.Group(); const am = new THREE.MeshBasicMaterial({ color: new THREE.Color(2.2, 0.5, 0.3), toneMapped: false });
    for (let i = 0; i < 10; i++) { const a = (i / 10) * Math.PI * 2; const c = new THREE.Mesh(new THREE.ConeGeometry(0.12, 0.34, 12), am); const d = V(0, Math.cos(a), Math.sin(a)); c.position.copy(d.clone().multiplyScalar(2.15)); c.quaternion.setFromUnitVectors(V(0, 1, 0), d.clone().negate()); arrows.add(c); }
    return { s, arrows }; }, []);
  useTick((t) => { const u = t - shot.t0; const k = o.colorK ? o.colorK(u) : 0; S.s.userData.setColor(shineCol(k)); S.s.userData.setRays(o.rays ? o.rays(u) : 0);
    const pr = o.pressure ? o.pressure(u) : 0; S.arrows.visible = pr > 0; S.arrows.children.forEach((c, i) => { const d = c.position.clone().normalize(); c.position.copy(d.multiplyScalar(2.15 - 0.18 * pr * (0.5 + 0.5 * Math.sin(t * 6 + i)))); });
    S.s.scale.setScalar(1 + 0.02 * pr); });
  return (
    <>
      <Backdrop map={A.studio} color={0x0a0d12} />
      <Environment map={A.studio} environmentIntensity={0.7} />
      <primitive object={S.s} />
      <primitive object={S.arrows} />
      <directionalLight position={[-6, 4, 5]} intensity={2.2} />
      <pointLight position={[-3, 0.5, 2]} intensity={6} decay={2} />
    </>
  );
}
// ------------------------------------------------------------------ shots (times follow the narration)
const S = [];
const add = (id, t0, t1, Scene, cam, extra = {}) => S.push({ id, t0, t1, Scene, cam, ...extra });
const FAR = { near: 8, far: 900000 }; const MACRO = { near: 0.05, far: 2000 };
// 1. Santa's reindeer have blue eyes: a herd at night, eyes shining blue in the light
const HOOK = keys([[0, { pos: V(220, 85, 820), target: V(-120, 95, 0), fov: 40, ...FAR }], [1.76, { pos: V(170, 80, 660), target: V(-140, 95, 0), fov: 40, ...FAR }, 'zoom']]);
add('hook', 0, 1.76, Arctic, HOOK, { opts: { herd: true, shineK: 1 } });
// 2. but only in winter: crash zoom into one eye, glowing blue
add('winter', 1.76, 3.4, EyeMacro, whip(keys([[0, { pos: V(1.2, 0.6, 19), target: V(0, 0, 0), fov: 30, ...MACRO }], [1.64, { pos: V(0.8, 0.4, 13.5), target: V(0, 0, 0), fov: 30, ...MACRO }, 'zoom']]), { inDur: 0.18, inAng: 26 }),
  { look: { farDof: false }, opts: { shineK: () => 1, shineI: (u) => 2.6 }, Overlay: ({ u }) => <Label text="WINTER" y={400} u={u} a={0.25} size={96} color="#9cc4ff" /> });
// 3. At the back of a reindeer's eye is a mirror: the cut-away
add('mirror', 3.4, 5.7, Section, whip(keys([[0, { pos: V(-7.2, 1.4, 2.6), target: V(0.3, 0.2, 0), fov: 34, ...MACRO }], [2.3, { pos: V(-5.9, 1.1, 1.8), target: V(0.3, 0.3, -0.2), fov: 34, ...MACRO }, 'zoom']]), { inDur: 0.18, inAng: -30 }),
  { opts: { colorK: () => 0 }, Overlay: ({ u, t, shot }) => <Pin shot={shot} t={t} at={V(0.4, 0.95, -1.1)} text="A MIRROR" u={u} a={0.9} dx={170} dy={-220} size={60} /> });
// 4. that bounces light back through the retina
add('bounce', 5.7, 7.98, Section, whip(keys([[0, { pos: V(-6.8, 0.8, 2.2), target: V(0.3, 0.2, 0.2), fov: 34, ...MACRO }], [2.28, { pos: V(-5.8, 0.6, 1.6), target: V(0.3, 0.3, 0), fov: 34, ...MACRO }, 'zoom']]), { inDur: 0.16, inAng: 28 }),
  { look: { bloom: 0.8, bloomThreshold: 0.7 }, opts: { colorK: () => 0, rays: (u) => E.io(clamp((u - 0.1) / 1.6)) },
    Overlay: ({ u, t, shot }) => <><Pin shot={shot} t={t} at={V(0.4, -0.5, -1.2)} text="RETINA" u={u} a={0.3} dx={170} dy={200} size={54} /><Pin shot={shot} t={t} at={V(0.4, 0.95, -1.1)} text="MIRROR" u={u} a={0.9} dx={170} dy={-220} size={54} /></> });
// 5. In summer, it shines gold: golden tundra, then the eye
add('summer', 7.98, 9.0, Arctic, whip(keys([[0, { pos: V(-60, 80, 760), target: V(-150, 100, 0), fov: 40, ...FAR }], [1.02, { pos: V(-50, 76, 690), target: V(-160, 100, 0), fov: 40, ...FAR }, 'zoom']]), { inDur: 0.18, inAng: -30 }),
  { opts: { season: 'summer', herd: true }, Overlay: ({ u }) => <Label text="SUMMER" y={400} u={u} a={0.1} size={96} color="#ffd27a" /> });
add('gold', 9.0, 10.14, EyeMacro, keys([[0, { pos: V(-1.0, 0.4, 15), target: V(0, 0, 0), fov: 30, ...MACRO }], [1.14, { pos: V(-0.8, 0.4, 13), target: V(0, 0, 0), fov: 30, ...MACRO }, 'lin']]),
  { opts: { season: 'summer', shineK: () => 0, shineI: () => 2.0 }, Overlay: ({ u }) => <Label text="SUMMER" y={400} u={u} a={-1} size={96} color="#ffd27a" /> });
// 6. But in the long Arctic night: dark, the aurora
add('night', 10.14, 11.9, Arctic, whip(keys([[0, { pos: V(0, 160, 2200), target: V(0, 700, -6000), fov: 44, ...FAR }], [1.76, { pos: V(0, 150, 2050), target: V(0, 760, -6000), fov: 44, ...FAR }, 'zoom']]), { inDur: 0.16, inAng: 28 }),
  { opts: { herd: true, shine: 0, skyI: 0.22 }, Overlay: ({ u }) => <Tag text="WEEKS WITHOUT SUNRISE" x={540} y={400} u={u} a={0.3} size={60} /> });
// 7. scientists think pressure builds inside the eye
add('pressure', 11.9, 14.4, Section, whip(keys([[0, { pos: V(-7.6, 1.4, 3.0), target: V(0.3, 0.2, 0), fov: 34, ...MACRO }], [2.5, { pos: V(-6.4, 1.0, 2.2), target: V(0.3, 0.2, 0), fov: 34, ...MACRO }, 'zoom']]), { inDur: 0.18, inAng: -30 }),
  { opts: { colorK: () => 0, pressure: (u) => E.out(clamp((u - 0.2) / 0.8)) }, Overlay: ({ u }) => <Tag text="PRESSURE BUILDS" x={540} y={400} u={u} a={0.4} size={62} bg="rgba(150,40,30,0.85)" /> });
// 8. and squeezes that mirror until it reflects deep blue: the fibres pack tighter, the reflection turns blue
add('squeeze', 14.4, 16.92, Section, whip(keys([[0, { pos: V(-4.6, 1.3, 0.8), target: V(0.3, 0.75, -0.9), fov: 34, ...MACRO }], [2.52, { pos: V(-3.6, 1.1, 0.4), target: V(0.3, 0.8, -1.0), fov: 34, ...MACRO }, 'zoom']]), { inDur: 0.16, inAng: 28 }),
  { look: { bloom: 0.7, bloomThreshold: 0.7 }, opts: { colorK: (u) => E.io(clamp((u - 0.3) / 1.6)), pressure: () => 1, rays: () => 1 },
    Overlay: ({ u }) => <Tag text={u < 1.2 ? 'THE MIRROR GETS SQUEEZED' : 'IT REFLECTS DEEP BLUE'} x={540} y={400} u={u} a={0.2} size={58} bg={u < 1.2 ? 'rgba(20,24,30,0.72)' : 'rgba(30,70,160,0.85)'} /> });
// 9. making the eye far more sensitive in the dark: the blue eye, then the night brightens
add('sensitive', 16.92, 18.6, EyeMacro, whip(keys([[0, { pos: V(1.4, 0.8, 16), target: V(0, 0, 0), fov: 30, ...MACRO }], [1.68, { pos: V(1.0, 0.5, 12.5), target: V(0, 0, 0), fov: 30, ...MACRO }, 'zoom']]), { inDur: 0.18, inAng: -30 }),
  { opts: { shineK: () => 1, shineI: (u) => 1.2 + 1.8 * E.io(clamp(u / 1.2)) }, Overlay: ({ u }) => <Tag text="MORE SENSITIVE IN THE DARK" x={540} y={400} u={u} a={0.2} size={56} /> });
add('see', 18.6, 20.34, Arctic, whip(keys([[0, { pos: V(-380, 110, 900), target: V(-100, 110, 0), fov: 42, ...FAR }], [1.74, { pos: V(-350, 104, 820), target: V(-100, 110, 0), fov: 42, ...FAR }, 'zoom']]), { inDur: 0.16, inAng: 28 }),
  { opts: { herd: true, shine: 0, moonI: 1.0 }, exposure: 1.0, Overlay: ({ u }) => <NightVision u={u} /> });
// 10. They even see ultraviolet light: the view switches to UV
add('uv', 20.34, 22.16, Arctic, whip(keys([[0, { pos: V(320, 140, 1000), target: V(-60, 90, 0), fov: 42, ...FAR }], [1.82, { pos: V(280, 130, 900), target: V(-60, 90, 0), fov: 42, ...FAR }, 'zoom']]), { inDur: 0.18, inAng: -30 }),
  { opts: { herd: true, shine: 0, uv: (u) => (u > 0.9 ? 1 : 0) }, Overlay: ({ u }) => <><UVWipe u={u} at={0.9} /><Tag text="ULTRAVIOLET" x={540} y={400} u={u} a={1.0} size={64} bg="rgba(80,40,150,0.85)" /></> });
// 11. so a white wolf looks dark against glowing snow
const WOLF = (u) => ({ pos: V(-60 + 30 * u, groundY(-60, 300), 300), yaw: 0.4 });
add('wolf', 22.16, 25.58, Arctic, whip(keys([[0, { pos: V(220, 70, 820), target: V(-40, 60, 300), fov: 34, ...FAR }], [3.42, { pos: V(170, 64, 700), target: V(-30, 60, 300), fov: 34, ...FAR }, 'zoom']]), { inDur: 0.16, inAng: 28 }),
  { opts: { wolf: WOLF, uv: (u) => (u > 1.3 ? 1 : 0) }, Overlay: ({ u }) => <><UVWipe u={u} at={1.3} /><Tag text={u < 1.3 ? 'WHAT WE SEE' : 'WHAT A REINDEER SEES'} x={540} y={400} u={u} a={0.15} size={60} bg={u < 1.3 ? 'rgba(20,24,30,0.72)' : 'rgba(80,40,150,0.85)'} /></> });
// 12. big males drop their antlers by December
const SOLO_AT = V(-40, 0, 200);
add('male', 25.58, 28.8, Arctic, whip(keys([[0, { pos: V(130, 120, 440), target: V(-60, 85, 220), fov: 38, ...FAR }], [3.22, { pos: V(110, 112, 400), target: V(-60, 80, 220), fov: 38, ...FAR }, 'zoom']]), { inDur: 0.18, inAng: -30 }),
  { opts: { solo: (u) => ({ pos: SOLO_AT.clone().setY(groundY(SOLO_AT.x, SOLO_AT.z)), yaw: 0.6, drop: u > 1.0 ? (u - 1.0) : null }) },
    Overlay: ({ u }) => <Tag text="MALES: GONE BY DECEMBER" x={540} y={400} u={u} a={0.4} size={58} /> });
// 13. but pregnant females keep theirs until spring
add('female', 28.8, 32.38, Arctic, whip(keys([[0, { pos: V(-260, 150, 520), target: V(-60, 120, 200), fov: 34, ...FAR }], [3.58, { pos: V(-220, 140, 460), target: V(-60, 120, 200), fov: 34, ...FAR }, 'zoom']]), { inDur: 0.16, inAng: 28 }),
  { opts: { solo: () => ({ pos: SOLO_AT.clone().setY(groundY(SOLO_AT.x, SOLO_AT.z)), yaw: -0.5 }) }, Overlay: ({ u }) => <Tag text="FEMALES: KEEP THEM UNTIL SPRING" x={540} y={400} u={u} a={0.3} size={54} /> });
// 14. So the reindeer pulling the sleigh are probably girls: the team crosses the snow under the moon
add('sleigh', 32.38, 35.38, Arctic, whip(keys([[0, { pos: V(250, 50, 760), target: V(-60, 140, -300), fov: 42, ...FAR }], [3.0, { pos: V(200, 48, 680), target: V(-120, 140, -300), fov: 42, ...FAR }, 'zoom']]), { inDur: 0.18, inAng: -30 }),
  { opts: { team: (u) => ({ x: 700 - 420 * u, z: -300, yaw: 0 }), skyI: 0.3 }, Overlay: ({ u }) => <Label text="PROBABLY GIRLS" y={400} u={u} a={1.0} size={92} /> });
// 15. And remember: back to the opening frame
const LOOP_D = END - 35.38;
add('loop', 35.38, END, Arctic, (u) => { const k = E.quart(clamp(u / LOOP_D)); const a = HOOK(0); return { ...a, pos: a.pos.clone().add(V(180 * (1 - k), 60 * (1 - k), 300 * (1 - k))) }; }, { opts: { herd: true, shineK: 1 } });

// overlays: the night brightening as a reindeer sees it; a UV scan line
function NightVision({ u }) { const k = E.io(clamp((u - 0.3) / 0.9)); return <div style={{ position: 'absolute', inset: 0, background: `rgba(140,170,255,${0.16 * k})`, mixBlendMode: 'screen' }} />; }
function UVWipe({ u, at }) { const k = clamp((u - at + 0.25) / 0.25); if (k <= 0 || k >= 1) return null; const y = 1920 * k; return <div style={{ position: 'absolute', left: 0, top: y - 6, width: 1080, height: 12, background: 'rgba(200,170,255,0.95)', boxShadow: '0 0 40px 18px rgba(160,120,255,0.7)' }} />; }

export const Reindeer = makeShort({ key: 'rd', shots: S, load, look: { bloom: 0.55, bloomThreshold: 0.8, grain: 0.18, farDof: true, exposure: 1.0, vignette: 0.48 } });
