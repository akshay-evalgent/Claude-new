// #47 "The Yule Cat" (Jólakötturinn). Icelandic folklore: a huge cat that prowls the snowy countryside at Christmas and eats
// people who got no new clothes before Christmas Eve (first written down by Jón Árnason, 1862). Jóhannes úr Kötlum's 1932 poem
// says everyone knew it hunted people but didn't care for mice. A common explanation: an incentive for farm workers to finish
// the autumn wool before Christmas; those who did got new clothes (Wikipedia, "Yule cat"). Reykjavík has put up a Yule Cat of
// 6,500 LED lights, about 5 m tall and 6 m wide, on Lækjartorg every December since 2018 (City of Reykjavík).
// Sky: a real photographed moonlit night (Poly Haven, CC0). Models: the rigged real cat (CC BY), a spinning wheel, an oil lamp,
// furniture and street lamps (Poly Haven, CC0), a house mouse and a ball of yarn (CC BY, via Sketchfab/Objaverse). The socks and the
// sweater are built here; their knit relief is Poly Haven's knitted fleece (CC0).
// The turf houses, the valley, the aurora and the light sculpture are built here (src/xm/iceland.js). Units: cm.
import { useMemo, useLayoutEffect } from 'react';
import { useThree } from '@react-three/fiber';
import { Environment } from '@react-three/drei';
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';
import { makeShort, useTick } from '../engine/Stage.jsx';
import { keys, whip } from '../engine/cam.js';
import { Tag, Label } from '../engine/ui.jsx';
import { V, E, clamp, lerp, rng, loadHDR, loadACG, loadTex, pbrMat, gltfL, asset, makeRealCat, poseCat, recolorCat } from '../kit/kit.js';
import { addJaw, setFace, tagEyes } from '../kit/face.js';
import { loadModel, DOT, makeBurst } from '../n3/common.jsx';
import { makeSnow, makeHalos } from '../xm/deco.js';
import { landMat, turfHouse, makeValley, groundY, makeAurora, makeSmoke, bulbsOn } from '../xm/iceland.js';

export const YC_FRAMES = 1035; const END = YC_FRAMES / 30;
const GIANT = 26;                          // the Yule Cat: a real cat's body scaled 26 times (about 8 m to the top of its head)
const MOON = V(0.784, 0.239, 0.574);       // the moon's direction in the sky photo (found from its brightest pixel)
const HOUSES = [{ x: -1230, w: 420, d: 820, ridge: 360, seed: 1 }, { x: -610, w: 460, d: 980, ridge: 405, seed: 2, win: [[0, 120, 60, 60], [-130, 105, 52, 52]] },
  { x: 0, w: 480, d: 1060, ridge: 425, seed: 3 }, { x: 610, w: 400, d: 860, ridge: 365, seed: 4, paint: 0x3a3a3a }];
let PAW_LAND = V(800, 0, 800);             // where the giant paw comes down in front of the houses (the cat's own front-foot spot, found at load)
let GEYE = V(1500, 600, -300);             // the giant's eyes in the hook pose (found at load)
const CAT_HOOK = V(1900, 0, -800), YAW_HOOK = -2.21;   // beside the farm, facing the camera
const CAT_PAW = V(1250, 0, 820);

// ------------------------------------------------------------------ textures
async function phSet(id, { rep = 1 } = {}) {
  const b = `pht/${id}/${id}_`; const [map, nor, rough] = await Promise.all([loadTex(b + 'diff_2k.jpg'), loadTex(b + 'nor_gl_2k.jpg', false), loadTex(b + 'rough_2k.jpg', false)]);
  return { map, nor, rough };
}
const phMat = (s, { rep = [1, 1], color = 0xffffff, rough = 1, normal = 1, side = THREE.FrontSide } = {}) => {
  const c = (t) => { const x = t.clone(); x.repeat.set(...rep); x.needsUpdate = true; return x; };
  return new THREE.MeshStandardMaterial({ map: c(s.map), normalMap: c(s.nor), roughnessMap: c(s.rough), roughness: rough, normalScale: new THREE.Vector2(normal, normal), color, side });
};

async function load() {
  const [sky, lounge] = await Promise.all(['qwantani_moonrise_puresky_4k.hdr', 'wooden_lounge_4k.hdr'].map(loadHDR));
  const [siding, plankWall, floorP, grass, snow, knit, stone] = await Promise.all(['weathered_plank_siding', 'raw_plank_wall', 'old_planks_02', 'withered_grass', 'snow_02', 'knitted_fleece', 'mossy_stone_wall'].map((i) => phSet(i)));
  const [paving] = await Promise.all(['PavingStones138'].map(loadACG));
  const land = landMat({ snow: snow.map, grass: grass.map, stone: stone.map }, { snowK: 0.5, snowTint: [1.35, 1.4, 1.5] });
  const T = { plank: phMat(siding, { color: 0xffffff, rough: 1 }), land };
  const houses = HOUSES.map((h) => { const g = turfHouse(T, { w: h.w, d: h.d, ridge: h.ridge, seed: h.seed, win: h.win, paint: h.paint ?? 0xe9e6de }); g.position.set(h.x, groundY(h.x, 0) - 6, 0); return g; });
  const far = turfHouse(T, { w: 380, d: 700, ridge: 340, seed: 6, door: false }); far.position.set(2300, groundY(2300, -1300) - 6, -1300); far.rotation.y = -0.5;
  const snowGround = phMat(snow, { rep: [1, 1] });
  const valleyMat = landMat({ snow: snow.map, grass: stone.map, stone: stone.map }, { snowK: 0.62, snowRep: 1 / 400, grassRep: 1 / 900, stoneRep: 1 / 900, stoneTop: -1e5, snowTint: [1.35, 1.4, 1.5] });
  const valley = makeValley(valleyMat, { seg: 400 }); valley.position.y = -40;
  const nearGround = (() => { const geo = new THREE.PlaneGeometry(16000, 16000, 320, 320); geo.rotateX(-Math.PI / 2); const Pg = geo.attributes.position; for (let i = 0; i < Pg.count; i++) Pg.setY(i, groundY(Pg.getX(i), Pg.getZ(i)));
    geo.computeVertexNormals(); const m = new THREE.Mesh(geo, phMat(snow, { rep: [40, 40], color: 0xdde6f4, rough: 0.9 })); m.receiveShadow = true; return m; })();
  // the giant: the rigged real cat, its coat repainted near-black, eyes that catch the light
  const giant = await makeRealCat({ furOpts: { shells: 16 } }); recolorCat(giant, (r, g, b) => { const l = 0.3 * r + 0.59 * g + 0.11 * b; return [0.09 + 0.16 * l, 0.09 + 0.16 * l, 0.1 + 0.18 * l]; });
  poseCat(giant, {}); addJaw(giant); tagEyes(giant); giant.root.scale.setScalar(GIANT);
  giant.head.traverse((x) => { if (x.isMesh && x.material?.map === giant.eye.tex) { x.material = x.material.clone(); x.material.emissiveIntensity = 2.6; x.material.emissive = new THREE.Color(1.0, 0.82, 0.35); } });
  poseCat(giant, { pos: CAT_PAW, yaw: Math.PI }); giant.root.updateMatrixWorld(true); PAW_LAND = giant.root.localToWorld(giant.legs[0].foot.clone()); PAW_LAND.y = groundY(PAW_LAND.x, PAW_LAND.z);
  poseCat(giant, hookCat(0)); giant.root.updateMatrixWorld(true); { const es = []; giant.head.traverse((x) => { if (x.isMesh && x.material?.emissiveIntensity > 2) es.push(x.getWorldPosition(V(0, 0, 0))); }); GEYE = es.reduce((a, b) => a.add(b), V(0, 0, 0)).multiplyScalar(1 / es.length); }
  console.log('INFO giant', JSON.stringify({ paw: PAW_LAND.toArray().map(Math.round), eye: GEYE.toArray().map(Math.round) }));
  // the light sculpture in Reykjavík: 6,500 bulbs on the surface of a cat with an arched back
  const ledCat = await makeRealCat({ fur: false }); poseCat(ledCat, { arch: 1, tail: { up: 1.2, curl: 0.9, tip: 0.6 }, look: V(60, 40, 40), lookK: 0.8 });
  const lb = new THREE.Box3().setFromObject(ledCat.R.body, true); ledCat.root.scale.setScalar(500 / (lb.max.y - lb.min.y)); ledCat.root.updateMatrixWorld(true); ledCat.R.skel?.update?.();
  ledCat.R.body.skeleton.update(); const bulbs = bulbsOn([ledCat.R.body], 6500, { r: 3.2 });
  { const bb = new THREE.Box3().setFromPoints(bulbs.userData.points); console.log('INFO led cat', JSON.stringify(bb.getSize(V(0, 0, 0)).toArray().map(Math.round))); }
  // interior props
  const P = async (f, len) => loadModel(f, { len });
  const wheel = await P('ph/spinning_wheel_01/spinning_wheel_01_1k.gltf', 102), lamp = await P('ph/vintage_oil_lamp/vintage_oil_lamp_1k.gltf', 42), cabinet = await P('ph/painted_wooden_cabinet/painted_wooden_cabinet_1k.gltf', 119),
    bench = await P('ph/painted_wooden_bench/painted_wooden_bench_1k.gltf', 116), basket = await P('ph/wicker_basket_01/wicker_basket_01_1k.gltf', 44), candle = await P('ph/wooden_candlestick/wooden_candlestick_1k.gltf', 24),
    streetLamp = await P('ph/street_lamp_01/street_lamp_01_1k.gltf', 387);
  lamp.traverse((o) => { if (o.isMesh && /flame/.test(o.material.name)) { o.material = new THREE.MeshBasicMaterial({ color: new THREE.Color(3, 1.6, 0.6), toneMapped: false }); } });
  const mouse = await loadModel('yc/mouse.glb', { len: 17 });
  const kn = knit.nor.clone(); kn.repeat.set(6, 6); kn.needsUpdate = true;
  const knitM = new THREE.MeshPhysicalMaterial({ color: 0xe9e1d2, normalMap: kn, normalScale: new THREE.Vector2(1.4, 1.4), roughness: 1, sheen: 1, sheenRoughness: 0.9, sheenColor: new THREE.Color(0xf4eee4) });
  const yarn = await loadModel('yc/yarn.glb', { len: 9 });
  yarn.traverse((o) => { if (o.isMesh) { o.material = o.material.clone(); o.material.onBeforeCompile = (sh) => { sh.fragmentShader = sh.fragmentShader.replace('#include <map_fragment>', '#include <map_fragment>\nfloat lw = dot(diffuseColor.rgb, vec3(0.3, 0.59, 0.11)); diffuseColor.rgb = vec3(lw) * vec3(1.25, 1.18, 1.05);'); }; } });
  console.log('INFO yule loaded', JSON.stringify({ giant: giant.size.toArray().map(Math.round), mouse: mouse.userData.size.toArray().map(Math.round) }));
  return { sky, lounge, T, houses, far, snowGround, valley, nearGround, giant, bulbs, ledCat, wheel, lamp, cabinet, bench, basket, candle, streetLamp, mouse, yarn, knit, plankWall, floorP, paving, knitM };
}

// ------------------------------------------------------------------ helpers
function Backdrop({ map, I = 1, rot = 0 }) {
  const { scene } = useThree();
  useLayoutEffect(() => { scene.background = map; scene.backgroundIntensity = I; scene.backgroundRotation.set(0, rot, 0); return () => { scene.background = null; }; }, [map, I, rot]);
  return null;
}
const tailT = (t, k = 1) => ({ up: 0.25, curl: 0.5, tip: 0.7, sway: 0.3 * k, phase: t * 1.4 });
// place the giant so a given point of its body (its eyes, by default) lands on `at`
function placeGiant(cat, P, at = null, one = false) {
  poseCat(cat, P);
  if (!at) return;
  const es = []; cat.head.traverse((x) => { if (x.isMesh && x.material?.emissiveIntensity > 2) es.push(x.getWorldPosition(V(0, 0, 0))); });
  if (!es.length) return; const e = one ? es.sort((a, b) => b.z - a.z)[0] : es.reduce((a, b) => a.add(b), V(0, 0, 0)).multiplyScalar(1 / es.length);
  cat.root.position.add(at.clone().sub(e)); cat.root.updateMatrixWorld(true);
}

// ------------------------------------------------------------------ the farm at night
function Farm({ A, shot }) {
  const o = shot.opts || {};
  const S = useMemo(() => {
    const snow = makeSnow(1800, { box: [-2400, 0, -2400, 2400, 2000, 2600], fall: 90, size: 7, sway: 40, seed: 5, opacity: 0.9, wind: [-30, 0] });
    const aurora = makeAurora({ k: 0.55 });
    const smoke = A.houses.slice(1, 3).map((h, i) => makeSmoke(h.position.clone().add(h.userData.vent), { seed: 4 + i, col: 0xc8d0e0, size: 200 }));
    const halos = makeHalos(A.houses.flatMap((h) => h.userData.lights.map((p) => h.localToWorld(p.clone().setZ(14)))), { size: 160, col: 0xffa64d, opacity: 0.22 });
    const burst = makeBurst(160, (i) => { const r = rng(i + 3); const a = r() * 6.28, s = 200 + r() * 600; return { t0: 0, pos: PAW_LAND.clone().add(V(0, 20, 0)), vel: V(Math.cos(a) * s, 150 + r() * 450, Math.sin(a) * s), life: 1.4, floor: 0 }; },
      { size: 8, color: 0xf0f4ff, gravity: -600, life: 1.4, opacity: 0.8, drag: 1.2 });
    const prints = new THREE.Group(); { const m = new THREE.MeshBasicMaterial({ color: 0x1a2440, transparent: true, opacity: 0.32, depthWrite: false });
      [[900, 520], [1500, 470], [2100, 540], [2700, 480]].forEach(([x, z], i) => { const p = new THREE.Mesh(new THREE.CircleGeometry(70, 24), m); p.rotation.x = -Math.PI / 2; p.scale.set(1, 1.25, 1); p.position.set(x, groundY(x, z) + 3, z); prints.add(p); }); }
    return { snow, aurora, smoke, halos, burst, prints };
  }, []);
  useTick((t) => {
    const u = t - shot.t0;
    S.snow.userData.set(t); S.aurora.userData.set(t); S.smoke.forEach((s) => s.userData.set(t));
    S.burst.visible = !!o.burst; if (o.burst) S.burst.userData.set(o.burst(u));
    const lit = o.lit ? o.lit(u) : 1; A.houses.forEach((h, i) => { h.userData.glassM.emissiveIntensity = 1.6 * (i === 2 ? lit : 1) * (0.94 + 0.06 * Math.sin(t * 7 + i * 2)); });
    const G = A.giant; G.root.visible = !!o.cat; if (o.cat) { const c = o.cat(u, t); placeGiant(G, c, c.eyesAt); setFace(G, { open: c.open || 0 }); }
    const m = A.mouse; m.visible = !!o.mouse; if (o.mouse) { const q = o.mouse(u, t); m.position.copy(q.pos); m.rotation.set(0, q.yaw, 0);  }
  });
  return (
    <>
      <Backdrop map={A.sky} I={o.skyI ?? 0.3} />
      <Environment map={A.sky} environmentIntensity={0.18} />
      <fogExp2 attach="fog" args={[0x1c2740, 5.2e-6]} />
      <primitive object={A.valley} />
      <primitive object={A.nearGround} />
      {A.houses.map((h, i) => <primitive key={i} object={h} />)}
      <primitive object={A.far} />
      <primitive object={A.giant.root} />
      <primitive object={A.mouse} />
      <primitive object={S.snow} />
      <primitive object={S.aurora} />
      {S.smoke.map((s, i) => <primitive key={i} object={s} />)}
      <primitive object={S.halos} />
      <primitive object={S.burst} />
      <primitive object={S.prints} />
      {/* moonlight: cold, low, from the moon in the photo */}
      <directionalLight castShadow position={MOON.clone().multiplyScalar(300000).toArray()} intensity={o.moonI ?? 2.0} color={0xbfd2ff} shadow-mapSize={[2048, 2048]} shadow-bias={-0.0004} shadow-normalBias={2}
        shadow-camera-left={-4000} shadow-camera-right={4000} shadow-camera-top={4000} shadow-camera-bottom={-4000} shadow-camera-near={1000} shadow-camera-far={700000} />
      {/* warm light from the windows onto the snow */}
      {A.houses.map((h, i) => <pointLight key={i} position={h.localToWorld(V(0, 110, 90)).toArray()} color={0xffa050} intensity={(o.winI ?? 90000) * (i === 2 && o.lit ? o.lit(0) : 1)} decay={2} />)}
      <hemisphereLight args={[0x3a4a70, 0x101418, 0.35]} />
    </>
  );
}

// ------------------------------------------------------------------ inside a turf house: a baðstofa (the farm's living room)
const ROOM = { w: 400, len: 640, wallH: 150, ridge: 300 };
const WIN = V(0, 150, -ROOM.len / 2);      // the small window in the gable end
function makeRoom(A) {
  const g = new THREE.Group(); const { w, len, wallH, ridge } = ROOM;
  const wall = phMat(A.plankWall, { rep: [2, 1], color: 0xd2b896, rough: 1, side: THREE.DoubleSide });
  const fl = new THREE.Mesh(new THREE.PlaneGeometry(w, len), phMat(A.floorP, { rep: [2, 3], color: 0xb89a7c })); fl.rotation.x = -Math.PI / 2; fl.receiveShadow = true; g.add(fl);
  for (const s of [-1, 1]) { const m = new THREE.Mesh(new THREE.PlaneGeometry(len, wallH), wall); m.position.set(s * w / 2, wallH / 2, 0); m.rotation.y = -s * Math.PI / 2; m.receiveShadow = true; g.add(m);
    const sl = Math.hypot(w / 2, ridge - wallH); const r = new THREE.Mesh(new THREE.PlaneGeometry(len, sl), wall); r.position.set(s * w / 4, (wallH + ridge) / 2, 0); r.rotation.set(0, -s * Math.PI / 2, 0); r.rotateX(-(Math.PI / 2 - Math.atan2(ridge - wallH, w / 2)) * -1); r.receiveShadow = true; g.add(r); }
  // gable ends: the back one has the window
  for (const zz of [-len / 2, len / 2]) { const sh = new THREE.Shape(); sh.moveTo(-w / 2, 0); sh.lineTo(w / 2, 0); sh.lineTo(w / 2, wallH); sh.lineTo(0, ridge); sh.lineTo(-w / 2, wallH); sh.closePath();
    if (zz < 0) { const p = new THREE.Path(); p.moveTo(WIN.x - 30, WIN.y - 30); p.lineTo(WIN.x + 30, WIN.y - 30); p.lineTo(WIN.x + 30, WIN.y + 30); p.lineTo(WIN.x - 30, WIN.y + 30); p.closePath(); sh.holes.push(p); }
    const geo = new THREE.ShapeGeometry(sh); const P = geo.attributes.position, UV = geo.attributes.uv; for (let i = 0; i < P.count; i++) UV.setXY(i, P.getX(i) / 200, P.getY(i) / 200);
    const m = new THREE.Mesh(geo, wall); m.position.z = zz; m.receiveShadow = true; g.add(m); }
  const trim = new THREE.MeshStandardMaterial({ color: 0xece6da, roughness: 0.6 });
  for (const [ww, hh, x, y] of [[70, 6, 0, 33], [70, 6, 0, -33], [6, 66, -33, 0], [6, 66, 33, 0], [3, 60, 0, 0], [60, 3, 0, 0]]) { const b = new THREE.Mesh(new THREE.BoxGeometry(ww, hh, 5), trim); b.position.set(WIN.x + x, WIN.y + y, WIN.z + 2); g.add(b); }
  const glass = new THREE.Mesh(new THREE.PlaneGeometry(60, 60), new THREE.MeshPhysicalMaterial({ color: 0xffffff, roughness: 0.03, metalness: 0, transparent: true, opacity: 0.07, envMapIntensity: 1.2 })); glass.position.set(WIN.x, WIN.y, WIN.z - 1); g.add(glass);
  // night outside the glass, a snowy sill
  const out = new THREE.Mesh(new THREE.PlaneGeometry(400, 300), new THREE.MeshBasicMaterial({ color: 0x0b1222 })); out.position.set(0, 150, WIN.z - 260); g.add(out);
  const sill = new THREE.Mesh(new THREE.BoxGeometry(90, 8, 30), new THREE.MeshStandardMaterial({ color: 0xe8eef8, roughness: 0.8 })); sill.position.set(WIN.x, WIN.y - 36, WIN.z - 18); g.add(sill);
  // box beds along the walls, wool blankets on them
  const wood = new THREE.MeshStandardMaterial({ color: 0x6a4a32, roughness: 0.7 });
  const blanket = phMat(A.knit, { rep: [4, 4], color: 0x8a7462, rough: 1 }); const blanket2 = phMat(A.knit, { rep: [4, 4], color: 0x5d6a78, rough: 1 });
  [[-1, -120, blanket], [1, -120, blanket2], [-1, 120, blanket2]].forEach(([s, z, bm]) => { const x = s * (w / 2 - 50);
    const fr = new THREE.Mesh(new THREE.BoxGeometry(96, 44, 190), wood); fr.position.set(x, 22, z); fr.castShadow = fr.receiveShadow = true; g.add(fr);
    const bl = new THREE.Mesh(new RoundedBoxGeometry(88, 14, 182, 4, 6), bm); bl.position.set(x, 50, z); bl.castShadow = bl.receiveShadow = true; g.add(bl); });
  return g;
}
// a folded sweater with a patterned yoke (the classic Icelandic lopapeysa look)
// a hand-knitted wool sock: a tube from the cuff down the leg, round the heel and along the foot to a closed toe
function makeSock(A, { col = '#e8e0d0', band = '#6a5444', seed = 1 } = {}) {
  const curve = new THREE.CatmullRomCurve3([V(0, 0, 0), V(0, -14, 0), V(0, -27, 0.5), V(0.5, -32.5, 3.5), V(0, -34.5, 9), V(0, -34.2, 16), V(0, -33.6, 22.5)]);
  const n = 90, rs = 18; const geo = new THREE.TubeGeometry(curve, n, 1, rs, false); const P = geo.attributes.position;
  const rad = (u) => u < 0.06 ? 4.7 : u < 0.55 ? 4.5 - 0.6 * (u - 0.06) : u < 0.7 ? 4.3 : u < 0.92 ? 4.1 : 4.1 * Math.sqrt(Math.max(0.02, (1 - u) / 0.08));
  for (let i = 0; i <= n; i++) { const u = i / n; const c = curve.getPointAt(u); for (let j = 0; j <= rs; j++) { const k = i * (rs + 1) + j; const v = V(P.getX(k), P.getY(k), P.getZ(k)).sub(c);
    const R = rad(u); v.multiplyScalar(R); v.x *= 0.78; P.setXYZ(k, c.x + v.x, c.y + v.y, c.z + v.z); } }
  geo.computeVertexNormals();
  const cv = document.createElement('canvas'); cv.width = 64; cv.height = 512; const g = cv.getContext('2d'); g.fillStyle = col; g.fillRect(0, 0, 64, 512); const r = rng(seed);
  for (let i = 0; i < 4000; i++) { const v = r() * 40 - 20; g.fillStyle = `rgba(${128 + v},${120 + v},${108 + v},0.25)`; g.fillRect(r() * 64, r() * 512, 1, 2); }
  g.fillStyle = band; for (const y of [10, 22, 34]) g.fillRect(0, y, 64, 6);
  const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; t.rotation = Math.PI / 2; t.center.set(0.5, 0.5);
  const nrm = A.knit.nor.clone(); nrm.repeat.set(6, 1.2); nrm.wrapS = nrm.wrapT = THREE.RepeatWrapping; nrm.needsUpdate = true;
  const m = new THREE.Mesh(geo, new THREE.MeshPhysicalMaterial({ map: t, normalMap: nrm, normalScale: new THREE.Vector2(1.4, 1.4), roughness: 1, sheen: 1, sheenRoughness: 0.9, sheenColor: new THREE.Color(0xf4eee4), side: THREE.DoubleSide }));
  m.castShadow = true; m.receiveShadow = true; return m;
}
// a lopapeysa laid flat: body, sleeves, a round patterned yoke at the neck, banded cuffs and hem (texture painted to the outline)
function makeSweater(A) {
  const O = [[-26, 0], [26, 0], [26, 44], [52, 30], [60, 40], [30, 62], [9, 64], [-9, 64], [-30, 62], [-60, 40], [-52, 30], [-26, 44]];
  const sh = new THREE.Shape(); O.forEach(([x, y], i) => (i ? sh.lineTo(x, y) : sh.moveTo(x, y))); sh.closePath();
  const geo = new THREE.ExtrudeGeometry(sh, { depth: 2.4, bevelEnabled: true, bevelThickness: 1.6, bevelSize: 1.6, bevelSegments: 4, curveSegments: 4 });
  { const P = geo.attributes.position, UV = geo.attributes.uv; for (let i = 0; i < P.count; i++) UV.setXY(i, (P.getX(i) + 64) / 128, (P.getY(i) + 64) / 128); }
  const c = document.createElement('canvas'); c.width = c.height = 1024; const g = c.getContext('2d'); const r = rng(5); const X = (x) => (x + 64) / 128 * 1024, Y = (y) => (1 - (y + 64) / 128) * 1024;
  g.fillStyle = '#86837d'; g.fillRect(0, 0, 1024, 1024); for (let i = 0; i < 60000; i++) { const v = 100 + r() * 70; g.fillStyle = `rgba(${v},${v - 3},${v - 9},0.3)`; g.fillRect(r() * 1024, r() * 1024, 2, 1); }
  // the yoke: rings around the neck (cream, brown triangles, grey dots)
  const cx = X(0), cy = Y(66);
  for (const [r0, r1, col] of [[300, 236, '#e4dac8'], [236, 222, '#5e4a3c'], [222, 150, '#e4dac8'], [150, 136, '#5e4a3c'], [136, 70, '#cfc4b0']]) { g.beginPath(); g.arc(cx, cy, r0, 0, Math.PI * 2); g.arc(cx, cy, r1, 0, Math.PI * 2, true); g.fillStyle = col; g.fill('evenodd'); }
  g.fillStyle = '#5e4a3c'; for (let a = 0; a < Math.PI * 2; a += Math.PI / 18) { g.beginPath(); g.moveTo(cx + Math.cos(a) * 230, cy + Math.sin(a) * 230); g.lineTo(cx + Math.cos(a + 0.087) * 262, cy + Math.sin(a + 0.087) * 262); g.lineTo(cx + Math.cos(a + 0.174) * 230, cy + Math.sin(a + 0.174) * 230); g.fill();
    g.beginPath(); g.arc(cx + Math.cos(a) * 186, cy + Math.sin(a) * 186, 9, 0, 7); g.fill(); }
  g.fillStyle = '#e4dac8'; g.fillRect(X(-27), Y(6), X(27) - X(-27), Y(0) - Y(6)); g.fillStyle = '#5e4a3c'; for (let x = -26; x < 26; x += 3) g.fillRect(X(x), Y(4.4), 10, 10);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  const nrm = A.knit.nor.clone(); nrm.repeat.set(9, 9); nrm.wrapS = nrm.wrapT = THREE.RepeatWrapping; nrm.needsUpdate = true;
  const m = new THREE.MeshPhysicalMaterial({ map: t, normalMap: nrm, normalScale: new THREE.Vector2(1.5, 1.5), roughness: 1, sheen: 1, sheenRoughness: 0.9, sheenColor: new THREE.Color(0xd8d0c4) });
  const mesh = new THREE.Mesh(geo, m); mesh.rotation.x = -Math.PI / 2; mesh.scale.setScalar(0.8); mesh.castShadow = true; mesh.receiveShadow = true;
  const grp = new THREE.Group(); grp.add(mesh); return grp;
}
function Room({ A, shot }) {
  const o = shot.opts || {};
  const { gl } = useThree();
  useLayoutEffect(() => {
    if (!o.eye) return; const G = A.giant; const plane = new THREE.Plane(V(0, 0, -1), WIN.z - 3); gl.localClippingEnabled = true;
    const mats = []; G.root.traverse((x) => { if (x.isMesh) [].concat(x.material).forEach((m) => { m.clippingPlanes = [plane]; m.needsUpdate = true; mats.push(m); }); });
    G.root.scale.setScalar(13);
    return () => { mats.forEach((m) => { m.clippingPlanes = null; m.needsUpdate = true; }); G.root.scale.setScalar(GIANT); };
  }, []);
  const S = useMemo(() => {
    const room = makeRoom(A); const sweater = makeSweater(A); sweater.position.set(-150, 58.5, -95); sweater.rotation.y = Math.PI + 0.25;
    const sockPair = new THREE.Group(); [[0, 0], [9, 0.12]].forEach(([x, ry], i) => { const k = makeSock(A, { seed: 3 + i, band: '#5d6a78' }); k.rotation.set(-Math.PI / 2, 0, ry); k.position.set(x, 4.6, 0); sockPair.add(k); }); sockPair.position.set(-118, 57, -150); sockPair.rotation.y = 0.4;
    const hang = new THREE.Group(); [[-9, 0.2, 1], [9, -0.15, 2]].forEach(([x, ry, sd]) => { const k = makeSock(A, { seed: sd }); k.position.set(x, 0, 0); k.rotation.y = Math.PI / 2 + ry; hang.add(k); }); hang.position.set(WIN.x - 4, WIN.y + 35, WIN.z + 30);
    const line = new THREE.Mesh(new THREE.CylinderGeometry(0.25, 0.25, 160, 5), new THREE.MeshStandardMaterial({ color: 0xd8d0c0 })); line.rotation.z = Math.PI / 2; line.position.set(WIN.x, WIN.y + 36, WIN.z + 30);
    // raw fleece and yarn in the basket
    const fleece = new THREE.Group(); const fm = new THREE.MeshPhysicalMaterial({ color: 0xe9e4da, roughness: 1, sheen: 1, sheenColor: new THREE.Color(0xffffff), sheenRoughness: 0.8 }); const r = rng(9);
    for (let i = 0; i < 9; i++) { const geo = new THREE.IcosahedronGeometry(7 + r() * 4, 3); const Pp = geo.attributes.position; for (let k = 0; k < Pp.count; k++) { const v = V(Pp.getX(k), Pp.getY(k), Pp.getZ(k)); v.multiplyScalar(1 + 0.25 * (Math.sin(v.x * 1.7 + i) * Math.sin(v.y * 2.1) + 0.5 * Math.sin(v.z * 3.3))); Pp.setXYZ(k, v.x, v.y, v.z); } geo.computeVertexNormals();
      const m = new THREE.Mesh(geo, fm); m.position.set((r() - 0.5) * 22, 30 + r() * 10, (r() - 0.5) * 22); m.scale.y = 0.6; fleece.add(m); }
    const yarns = [0, 1, 2, 3, 4, 5, 6].map((i) => { const y = A.yarn.clone(); y.position.set(-14 + (i % 4) * 9, (i > 3 ? 7 : 0), (i % 2) * 8 - 4 + (i > 3 ? 3 : 0)); y.rotation.set(i, i * 2, 0);
      y.traverse((m) => { if (m.isMesh) { const mm = m.material.clone(); const tint = new THREE.Color([0xfaf4e8, 0x9a9590, 0x6a5040, 0xd8ccb8][i % 4]);
        mm.onBeforeCompile = (sh) => { sh.uniforms.tint = { value: tint }; sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nuniform vec3 tint;').replace('#include <map_fragment>', '#include <map_fragment>\nfloat lw = dot(diffuseColor.rgb, vec3(0.3, 0.59, 0.11)); diffuseColor.rgb = vec3(lw) * 1.6 * tint;'); };
        mm.customProgramCacheKey = () => 'yarn' + i; m.material = mm; } }); return y; });
    const needles = new THREE.Group(); { const nm = new THREE.MeshStandardMaterial({ color: 0x8a6a40, roughness: 0.4 }); for (const s of [-1, 1]) { const n = new THREE.Mesh(new THREE.CylinderGeometry(0.35, 0.35, 34, 8), nm); n.rotation.set(0, 0, Math.PI / 2 + s * 0.35); needles.add(n); }
      const ball = A.yarn.clone(); ball.position.set(2, -5, 0); needles.add(ball); const sock = makeSock(A, { seed: 7 }); sock.rotation.set(-Math.PI / 2, 0, 0.6); sock.position.set(-14, -3, 14); needles.add(sock); }
    return { room, sweater, sockPair, hang, line, fleece, yarns, needles };
  }, []);
  useTick((t) => {
    const u = t - shot.t0; const G = A.giant; G.root.visible = !!o.eye;
    if (o.eye) { const k = o.eye(u); placeGiant(G, { pos: V(0, 0, -1500), yaw: -Math.PI / 2, height: 0, look: V(0, 150, 200), lookK: 1, pupil: 0.14 }, WIN.clone().add(V(-6, -4, -66 - 160 * (1 - k)))); }
  });
  const flick = (t) => 1 + 0.06 * Math.sin(t * 13) + 0.04 * Math.sin(t * 29 + 1);
  return (
    <>
      <color attach="background" args={[0x05070c]} />
      <Environment map={A.lounge} environmentIntensity={0.3} />
      <primitive object={S.room} />
      <primitive object={A.wheel} position={[95, 0, -175]} rotation-y={-2.2} />
      <primitive object={A.cabinet} position={[150, 0, 230]} rotation-y={-Math.PI / 2} />
      <primitive object={A.bench} position={[0, 0, 170]} rotation-y={Math.PI} />
      <group position={[55, 0, -95]}><primitive object={A.basket} />{S.yarns.map((y, i) => <primitive key={i} object={y} position={[y.position.x, 44, y.position.z]} />)}</group>
      <mesh position={[-60, 36, -215]} castShadow receiveShadow><boxGeometry args={[60, 72, 44]} /><meshStandardMaterial color={0x5a3e28} roughness={0.7} /></mesh>
      <primitive object={A.lamp} position={[-60, 72, -215]} />
      <primitive object={A.candle} position={[150, 57, -60]} />
      <mesh position={[150, 85, -60]}><coneGeometry args={[0.8, 3.2, 10]} /><meshBasicMaterial color={new THREE.Color(3, 1.7, 0.6)} toneMapped={false} /></mesh>
      <primitive object={S.sweater} />
      <primitive object={S.sockPair} />
      {o.hang && <><primitive object={S.hang} /><primitive object={S.line} /></>}
      <group position={[30, 58, -40]} rotation={[0, 0.5, 0]}><primitive object={S.needles} /></group>
      <mesh position={[30, 26, -40]} castShadow receiveShadow><boxGeometry args={[70, 52, 50]} /><meshStandardMaterial color={0x6a4a30} roughness={0.7} /></mesh>
      <primitive object={A.giant.root} />
      <pointLight position={[-60, 102, -205]} color={0xffa050} intensity={70000 * (o.lampK ?? 1)} decay={2} castShadow shadow-mapSize={[1024, 1024]} shadow-bias={-0.002} />
      <pointLight position={[-40, 200, 120]} color={0xffb878} intensity={30000 * (o.lampK ?? 1)} decay={2} />
      <pointLight position={[150, 90, -60]} color={0xffa458} intensity={5000} decay={2} />
      <directionalLight position={[0, 260, -900]} intensity={0.25} color={0x9ab4ff} />
    </>
  );
}

// ------------------------------------------------------------------ Reykjavík: the light sculpture on Lækjartorg
function facadeTex(seed, col) {
  const c = document.createElement('canvas'); c.width = 512; c.height = 512; const g = c.getContext('2d'); const r = rng(seed);
  g.fillStyle = col; g.fillRect(0, 0, 512, 512); for (let x = 0; x < 512; x += 6) { g.fillStyle = `rgba(0,0,0,${0.06 + 0.04 * (x % 12 ? 0 : 1)})`; g.fillRect(x, 0, 2, 512); }
  for (let fy = 0; fy < 3; fy++) for (let fx = 0; fx < 4; fx++) { const lit = r() < 0.6; g.fillStyle = '#f2efe8'; g.fillRect(40 + fx * 118, 60 + fy * 150, 70, 96); g.fillStyle = lit ? `rgb(255,${190 + r() * 40},${110 + r() * 50})` : '#1a2230'; g.fillRect(46 + fx * 118, 66 + fy * 150, 58, 84); }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}
function Square({ A, shot }) {
  const o = shot.opts || {};
  const S = useMemo(() => {
    const g = new THREE.Group();
    const pave = pbrMat(A.paving, { rep: [14, 14], color: 0x9a9aa2, rough: 0.55 }); const fl = new THREE.Mesh(new THREE.PlaneGeometry(4000, 4000), pave); fl.rotation.x = -Math.PI / 2; fl.receiveShadow = true; g.add(fl);
    const snowM = A.snowGround.clone(); snowM.transparent = true; snowM.opacity = 0.85;
    const r = rng(3); for (let i = 0; i < 14; i++) { const p = new THREE.Mesh(new THREE.CircleGeometry(120 + r() * 200, 20), snowM); p.rotation.x = -Math.PI / 2; p.scale.set(1, 0.5 + r() * 0.6, 1); p.position.set((r() - 0.5) * 2600, 0.6 + i * 0.01, (r() - 0.5) * 2600); g.add(p); }
    const cols = ['#b23a2e', '#e2c35a', '#3d5f86', '#efe9dc', '#5f7f5a', '#c8763a'];
    [[-1500, -1300, 0.15], [-500, -1500, 0], [600, -1450, -0.1], [1550, -1200, -0.35], [-1800, 100, 1.4], [1900, 0, -1.5]].forEach(([x, z, ry], i) => {
      const hgt = 900 + r() * 500, wd = 900 + r() * 300; const m = new THREE.Mesh(new THREE.BoxGeometry(wd, hgt, 900), new THREE.MeshStandardMaterial({ map: facadeTex(i + 1, cols[i % cols.length]), emissive: 0xffffff, emissiveMap: facadeTex(i + 1, '#000'), emissiveIntensity: 0.9, roughness: 0.8 }));
      m.position.set(x, hgt / 2, z); m.rotation.y = ry; g.add(m);
      const roof = new THREE.Mesh(new THREE.ConeGeometry(wd * 0.75, 280, 4), new THREE.MeshStandardMaterial({ color: 0x2e3438, roughness: 0.6 })); roof.rotation.y = Math.PI / 4 + ry; roof.position.set(x, hgt + 140, z); roof.scale.z = 0.7; g.add(roof); });
    const base = new THREE.Mesh(new THREE.CylinderGeometry(420, 440, 30, 48), new THREE.MeshStandardMaterial({ color: 0x2a2c30, roughness: 0.6 })); base.position.y = 15; g.add(base);
    const lamps = [[-700, 400], [700, 420], [-650, -600], [720, -560]].map(([x, z]) => { const l = A.streetLamp.clone(); l.position.set(x, 0, z); return l; });
    const snow = makeSnow(1200, { box: [-1800, 0, -1800, 1800, 1400, 1800], fall: 70, size: 5, sway: 30, seed: 8, opacity: 0.8 });
    return { g, lamps, snow };
  }, []);
  useTick((t) => S.snow.userData.set(t));
  return (
    <>
      <Backdrop map={A.sky} I={0.12} rot={2.2} />
      <Environment map={A.sky} environmentIntensity={0.12} />
      <fogExp2 attach="fog" args={[0x141a28, 1.6e-4]} />
      <primitive object={S.g} />
      {S.lamps.map((l, i) => <primitive key={i} object={l} />)}
      {[[-700, 400], [700, 420], [-650, -600], [720, -560]].map(([x, z], i) => <pointLight key={i} position={[x, 360, z]} color={0xffb46a} intensity={160000} decay={2} />)}
      <group position={[0, 30, 0]} rotation-y={0.5}><primitive object={A.bulbs} /></group>
      <pointLight position={[0, 260, 260]} color={0xfff0d0} intensity={120000} decay={2} />
      <primitive object={S.snow} />
      <hemisphereLight args={[0x2a3450, 0x0c0e12, 0.3]} />
    </>
  );
}

// ------------------------------------------------------------------ shots (times follow the narration)
const S = [];
const add = (id, t0, t1, Scene, cam, extra = {}) => S.push({ id, t0, t1, Scene, cam, ...extra });
const FAR = { near: 8, far: 900000 };
// 1. In Iceland, there's a giant cat: low among the houses, tilt up to the cat looming behind them
const HOOK = keys([[0, { pos: V(-420, 130, 2400), target: V(760, 320, -160), fov: 50, ...FAR }], [1.94, { pos: V(-380, 150, 2120), target: () => GEYE.clone().add(V(-500, -220, 0)), fov: 44, ...FAR }, 'zoom']]);
function hookCat(u, t = 0) { return { pos: CAT_HOOK, yaw: YAW_HOOK, height: -1, pitch: -0.06, look: V(-400, 150, 2300), lookK: 0.9, pupil: 0.3, tail: tailT(t) }; }
add('hook', 0, 1.94, Farm, HOOK, { opts: { cat: hookCat } });
// 2. and every Christmas it hunts people: a giant paw comes down in the snow in front of the houses
const pawCat = (u, t) => { const k = E.io(clamp((u - 0.2) / 0.65)); const lift = 260 * (1 - k);
  return { pos: CAT_PAW.clone().add(V(160 * (1 - k), 0, 0)), yaw: Math.PI, height: 0, pitch: -0.04, look: V(-600, 100, 2000), lookK: 0.6, pupil: 0.3, tail: tailT(t),
    feet: [PAW_LAND.clone().add(V(220 * (1 - k), lift, 0)), null, null, null] }; };
add('paw', 1.94, 4.18, Farm, whip(keys([[0, { pos: () => PAW_LAND.clone().add(V(-760, 60, 820)), target: () => PAW_LAND.clone().add(V(0, 120, 0)), fov: 36, ...FAR }], [2.24, { pos: () => PAW_LAND.clone().add(V(-640, 46, 690)), target: () => PAW_LAND.clone().add(V(0, 110, 0)), fov: 36, ...FAR }, 'zoom']]), { inDur: 0.18, inAng: 30 }),
  { opts: { cat: pawCat, burst: (u) => u - 0.85, burstAt: true } });
// 3. It's the Yule Cat: its face, eyes glowing, the aurora behind
const titleCat = (u, t) => ({ ...hookCat(u, t), look: V(-900, 300, 1400), lookK: 1, pupil: 0.28 });
add('title', 4.18, 5.72, Farm, whip(keys([[0, { pos: () => GEYE.clone().add(V(-900, -470, 1150)), target: () => GEYE.clone().add(V(0, -40, 0)), fov: 34, ...FAR }], [1.54, { pos: () => GEYE.clone().add(V(-700, -420, 900)), target: () => GEYE.clone().add(V(0, -40, 0)), fov: 34, ...FAR }, 'zoom']]), { inDur: 0.16, inAng: -28 }),
  { opts: { cat: titleCat }, Overlay: ({ u }) => <Label text="JÓLAKÖTTURINN" sub="THE YULE CAT" y={400} u={u} a={0.1} size={92} /> });
// 4. Legend says it prowls the snow on Christmas Eve: it walks past the farm, tracked from the side
const prowlAt = (s) => ({ pos: V(2600 - s, groundY(2600 - s, 900), 900), yaw: Math.PI });
add('prowl', 5.72, 8.96, Farm, whip((u) => { const k = u / 3.24; return { pos: V(2100 - 900 * k, 150, 2500), target: V(1700 - 900 * k, 330, 700), fov: 40, ...FAR }; }, { inDur: 0.18, inAng: 30 }),
  { opts: { cat: (u, t) => ({ walk: { s: 160 + 420 * u, at: prowlAt, stride: 34 * GIANT, lift: 3.2 * GIANT }, height: 0, pitch: -0.04, look: V(0, 100, 0), lookK: 0.5, pupil: 0.3, tail: tailT(t, 0.6) }) },
    Overlay: ({ u }) => <Tag text="24 DECEMBER" x={540} y={400} u={u} a={0.6} size={64} /> });
// 5. peeking into windows to see who got new clothes: inside, the giant eye arrives at the window
add('peek', 8.96, 12.14, Room, whip(keys([[0, { pos: V(-60, 110, 160), target: V(-40, 120, -320), fov: 40 }], [3.18, { pos: V(-30, 125, 40), target: V(0, 145, -320), fov: 40 }, 'zoom']]), { inDur: 0.18, inAng: -30 }),
  { opts: { eye: (u) => E.out(clamp((u - 0.9) / 1.0)) } });
// 6. Anyone who didn't gets eaten: the cat bends to a house, jaws open; the window goes dark
add('eaten', 12.14, 13.98, Farm, whip(keys([[0, { pos: V(-520, 200, 1700), target: V(260, 360, -150), fov: 40, ...FAR }], [1.84, { pos: V(-440, 180, 1480), target: V(240, 330, -150), fov: 40, ...FAR }, 'zoom']]), { inDur: 0.16, inAng: 28 }),
  { opts: { lit: (u) => 1 - clamp((u - 1.05) / 0.15), cat: (u, t) => ({ pos: V(1050, 0, -380), yaw: Math.PI + 0.12, height: -5 * E.io(clamp(u / 1.0)), pitch: -0.42 * E.io(clamp(u / 1.0)), look: V(0, 200, 0), lookK: 1, pupil: 0.6, open: E.out(clamp((u - 0.5) / 0.6)), tail: tailT(t) }) } });
// 7. One poem even says it hunted people, not mice: a mouse in the snow, a giant paw steps past it
const MOUSE_AT = V(-260, 0, 1500);
const MOUSE_G = () => MOUSE_AT.clone().setY(groundY(MOUSE_AT.x, MOUSE_AT.z));   // on the snow
add('mouse', 13.98, 17.36, Farm, whip(keys([[0, { pos: () => MOUSE_G().add(V(30, 9, 70)), target: () => MOUSE_G().add(V(0, 5, 0)), fov: 30, near: 1, far: 900000, focus: 70, range: 20, bokeh: 4 }],
  [3.38, { pos: () => MOUSE_G().add(V(20, 8, 52)), target: () => MOUSE_G().add(V(0, 6, 0)), fov: 30, near: 1, far: 900000, focus: 52, range: 16, bokeh: 4 }, 'zoom']]), { inDur: 0.18, inAng: -30 }),
  { look: { farDof: true }, opts: { skyI: 0.25, mouse: (u, t) => ({ pos: MOUSE_AT.clone().setY(groundY(MOUSE_AT.x, MOUSE_AT.z) + 0.5), yaw: 0.6 + 0.3 * Math.sin(t * 2) }),
    cat: (u, t) => { const k = E.io(clamp((u - 0.5) / 1.3)); const paw = MOUSE_AT.clone().add(V(-320 + 620 * k, 150 * Math.sin(Math.PI * k), -70)); paw.y += groundY(paw.x, paw.z);
      return { pos: V(paw.x - 330, 0, MOUSE_AT.z - 230), yaw: 0, height: 0, look: V(3000, 300, 0), lookK: 0.3, pupil: 0.3, tail: tailT(t), feet: [paw, null, null, null] }; } },
    Overlay: ({ u }) => <Label text="1932 POEM" sub="it hunted people, not mice" y={400} u={u} a={0.3} size={84} /> });
// 8. But it may have started as a farm trick: the lamp-lit room, the spinning wheel
add('trick', 17.36, 19.34, Room, whip(keys([[0, { pos: V(-150, 120, 120), target: V(80, 70, -170), fov: 40 }], [1.98, { pos: V(-120, 110, 60), target: V(90, 66, -170), fov: 40 }, 'zoom']]), { inDur: 0.16, inAng: 28 }),
  { Overlay: ({ u }) => <Label text="A FARM TRICK?" y={400} u={u} a={0.2} size={88} /> });
// 9. every autumn, families had to turn the wool into clothes: raw wool, then knitting
add('wool', 19.34, 21.3, Room, whip(keys([[0, { pos: V(10, 100, -30), target: V(55, 46, -95), fov: 34 }], [1.96, { pos: V(24, 88, -52), target: V(56, 44, -96), fov: 34 }, 'zoom']]), { inDur: 0.18, inAng: -30 }),
  { look: { farDof: true }, Overlay: ({ u }) => <Tag text="AUTUMN WOOL" x={540} y={400} u={u} a={0.2} size={66} /> });
add('knit', 21.3, 23.56, Room, whip(keys([[0, { pos: V(78, 96, 26), target: V(30, 62, -40), fov: 30 }], [2.26, { pos: V(64, 88, 6), target: V(30, 62, -40), fov: 30 }, 'zoom']]), { inDur: 0.16, inAng: 28 }),
  { look: { farDof: true }, Overlay: ({ u }) => <Tag text="→ CLOTHES BEFORE CHRISTMAS" x={540} y={400} u={u} a={0.3} size={56} /> });
// 10. Those who finished got something new to wear
add('finished', 23.56, 25.9, Room, whip(keys([[0, { pos: V(-30, 205, 50), target: V(-146, 58, -78), fov: 42 }], [2.34, { pos: V(-52, 180, 18), target: V(-148, 58, -80), fov: 42 }, 'zoom']]), { inDur: 0.18, inAng: -30 }),
  { look: { farDof: true }, Overlay: ({ u }) => <Tag text="✓ NEW CLOTHES" x={540} y={400} u={u} a={0.4} size={70} bg="rgba(30,110,60,0.85)" /> });
// 11. The lazy ones got the cat: the eye at the window, close
add('lazy', 25.9, 27.64, Room, whip(keys([[0, { pos: V(0, 146, -160), target: V(0, 150, -330), fov: 36 }], [1.74, { pos: V(0, 148, -220), target: V(0, 150, -330), fov: 36 }, 'zoom']]), { inDur: 0.16, inAng: 28 }),
  { opts: { lampK: 0.6, eye: (u) => E.out(clamp(u / 0.7)) } });
// 12. Today Reykjavík puts up a five meter Yule Cat lit with 6,500 lights
add('reyk', 27.64, 30.0, Square, whip(keys([[0, { pos: V(-200, 260, 2100), target: V(0, 260, 0), fov: 40, ...FAR }], [2.36, { pos: V(-150, 230, 1600), target: V(0, 260, 0), fov: 40, ...FAR }, 'zoom']]), { inDur: 0.18, inAng: -30 }),
  { look: { bloom: 0.8, bloomThreshold: 0.75 }, Overlay: ({ u }) => <Label text="REYKJAVÍK" sub="every December since 2018" y={400} u={u} a={0.2} size={96} /> });
add('lights', 30.0, 32.44, Square, whip(keys([[0, { pos: V(560, 120, 700), target: V(0, 280, 0), fov: 40, ...FAR }], [2.44, { pos: V(380, 110, 560), target: V(0, 290, 0), fov: 40, ...FAR }, 'zoom']]), { inDur: 0.16, inAng: 28 }),
  { look: { bloom: 0.8, bloomThreshold: 0.75 }, Overlay: ({ u }) => <Tag text="5 M TALL · 6,500 LIGHTS" x={540} y={400} u={u} a={0.4} size={62} /> });
// 13. So make sure everyone gets new socks, because...
add('socks', 32.44, 34.18, Room, whip(keys([[0, { pos: V(40, 168, -110), target: V(-4, 166, -300), fov: 38 }], [1.74, { pos: V(26, 166, -150), target: V(-4, 166, -300), fov: 38 }, 'zoom']]), { inDur: 0.18, inAng: -30 }),
  { look: { farDof: true }, opts: { hang: true } });
// 14. ...whip back outside to the opening frame
const LOOP_D = END - 34.18;
add('loop', 34.18, END, Farm, (u) => { const k = E.quart(clamp(u / LOOP_D)); const a = HOOK(0); const d = a.target.clone().sub(a.pos); d.applyAxisAngle(V(0, 1, 0), 0.9 * (1 - k) * (1 - k)); return { ...a, target: a.pos.clone().add(d) }; },
  { opts: { cat: hookCat } });

export const Yule = makeShort({ key: 'yc', shots: S, load, look: { bloom: 0.5, bloomThreshold: 0.85, grain: 0.18, farDof: true, exposure: 1.0, vignette: 0.5 } });
