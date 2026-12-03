// #45 "Play video games with your mind": Yale researchers (Busch, Fincke, Lajoie, Krishnaswamy & Turk-Browne, Nature
// Neuroscience 2026) let healthy adults steer an avatar in a virtual arena with real-time fMRI (a new brain image every
// 2 seconds). Earlier fMRI brain-computer interfaces were hard to learn (about a third of people never gained control); the
// Yale decoder was aligned with patterns the brain already produces ("well-worn routes"), and players learned it in under an hour.
// Models (CC BY): a DualSense controller, a mechanical keyboard, a monitor, a human brain, an MRI machine; Smithsonian sneakers
// (CC0). Poly Haven HDRIs and ambientCG textures (CC0). The game arena is drawn in code. Units: cm.
import { useMemo } from 'react';
import * as THREE from 'three';
import { Environment } from '@react-three/drei';
import { makeShort, useTick } from '../engine/Stage.jsx';
import { keys, whip } from '../engine/cam.js';
import { Tag, Label, Flash } from '../engine/ui.jsx';
import { V, E, clamp, lerp, loadHDR, loadACG, pbrMat, noise3, h3 } from '../kit/kit.js';
import { makeMotes, sampleSurface } from '../engine/fx.js';
import { loadModel, DOT, textTex, Spot } from '../n3/common.jsx';

export const MG_FRAMES = 1014; const END = MG_FRAMES / 30;

async function load() {
  const [room, hosp, pan, studio] = await Promise.all(['small_empty_room_3_4k.hdr', 'hospital_room_2_4k.hdr', 'aarfontein_pan_4k.hdr', 'studio_small_08_2k.hdr'].map(loadHDR));
  const [wood, tiles, plaster, grass, ground, denim] = await Promise.all(['WoodFloor051', 'Tiles107', 'Plaster001', 'Grass004', 'Ground037', 'Fabric061'].map(loadACG));
  const ps5 = await loadModel('n3/ps5.glb', { len: 16 });
  const kbd = await loadModel('n3/keyboard.glb', { len: 36 });
  const mon = await loadModel('n3/monitor.glb', { len: 62 });
  const brain = await loadModel('n3/brain_pt.glb', { len: 16 });
  const mri = await loadModel('n3/mri2.glb', { len: 300 });
  const shoes = await loadModel('si/sneakers.glb', { len: 30 });
  const info = (m) => JSON.stringify(m.userData.size.toArray().map((x) => +x.toFixed(1)));
  console.log('INFO sizes ps5', info(ps5), 'kbd', info(kbd), 'mon', info(mon), 'brain', info(brain), 'mri', info(mri), 'shoes', info(shoes));
  const pts = sampleSurface(brain, 1400, () => true, 5);
  return { room, hosp, pan, studio, wood, tiles, plaster, grass, ground, denim, ps5, kbd, mon, brain, mri, shoes, pts };
}

// ------------------------------------------------------------------ the game (a top-down arena, also shown on the monitor)
// avatar path: smooth loops round the arena; 'stuck' keeps bumping into a wall
const avatar = (t, mode = 'smooth') => {
  if (mode === 'stuck') { const k = clamp((t % 3) / 1.2); return V(lerp(-40, 150, E.out(k)) - 6 * Math.abs(Math.sin(t * 9)) * (k >= 1 ? 1 : 0), 0, -30 + 10 * Math.sin(t * 3)); }
  return V(130 * Math.sin(t * 0.8), 0, 95 * Math.sin(t * 1.25 + 0.6));
};
const TARGETS = Array.from({ length: 7 }, (_, i) => { const tt = 0.7 + i * 0.95; return { p: avatar(tt), t: tt }; });
function drawGame(g, w, h, t, mode) {
  g.fillStyle = '#08101e'; g.fillRect(0, 0, w, h);
  const S = h / 420, cx = w / 2, cy = h / 2; const X = (x) => cx + x * S, Y = (z) => cy + z * S;
  g.strokeStyle = 'rgba(90,180,255,0.4)'; g.lineWidth = 3; for (let x = -200; x <= 200; x += 25) { g.beginPath(); g.moveTo(X(x), Y(-200)); g.lineTo(X(x), Y(200)); g.stroke(); g.beginPath(); g.moveTo(X(-200), Y(x)); g.lineTo(X(200), Y(x)); g.stroke(); }
  g.strokeStyle = '#4fb6ff'; g.lineWidth = 6; g.strokeRect(X(-200), Y(-200), 400 * S, 400 * S);
  for (const tg of TARGETS) { const on = mode !== 'smooth' || (t % 6.65) < tg.t; if (!on) continue; g.fillStyle = '#ffd34a'; g.beginPath(); g.arc(X(tg.p.x), Y(tg.p.z), 13 * S, 0, 7); g.fill(); }
  g.strokeStyle = 'rgba(110,255,180,0.5)'; g.lineWidth = 5; g.beginPath(); for (let k = 0; k <= 30; k++) { const p = avatar(t - 1.2 + k * 0.04, mode); k ? g.lineTo(X(p.x), Y(p.z)) : g.moveTo(X(p.x), Y(p.z)); } g.stroke();
  const p = avatar(t, mode); g.fillStyle = '#6dffa8'; g.shadowColor = '#6dffa8'; g.shadowBlur = 30; g.beginPath(); g.arc(X(p.x), Y(p.z), 18 * S, 0, 7); g.fill(); g.shadowBlur = 0;
}
function makeArena() {
  const g = new THREE.Group();
  const gridT = textTex(1024, 1024, (c, w, h) => { c.fillStyle = '#070a12'; c.fillRect(0, 0, w, h); c.strokeStyle = 'rgba(80,170,255,0.55)'; c.lineWidth = 3; for (let i = 0; i <= 16; i++) { const x = (i * w) / 16; c.beginPath(); c.moveTo(x, 0); c.lineTo(x, h); c.stroke(); c.beginPath(); c.moveTo(0, x); c.lineTo(w, x); c.stroke(); } });
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(400, 400), new THREE.MeshStandardMaterial({ map: gridT, emissiveMap: gridT, emissive: 0xffffff, emissiveIntensity: 0.6, roughness: 0.35, metalness: 0.4 })); floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; g.add(floor);
  const wallM = new THREE.MeshStandardMaterial({ color: 0x10182a, roughness: 0.4, metalness: 0.5 }); const edgeM = new THREE.MeshBasicMaterial({ color: 0x4fb6ff, toneMapped: false });
  for (const [x, z, w, d] of [[0, -200, 400, 6], [0, 200, 400, 6], [-200, 0, 6, 400], [200, 0, 6, 400]]) { const m = new THREE.Mesh(new THREE.BoxGeometry(w, 30, d), wallM); m.position.set(x, 15, z); m.castShadow = true; g.add(m); const e = new THREE.Mesh(new THREE.BoxGeometry(w + 1, 1.2, d + 1), edgeM); e.position.set(x, 30.5, z); g.add(e); }
  const orbs = TARGETS.map((tg) => { const o = new THREE.Mesh(new THREE.SphereGeometry(7, 24, 16), new THREE.MeshStandardMaterial({ color: 0xffd34a, emissive: 0xffb020, emissiveIntensity: 1.6 })); o.position.copy(tg.p).setY(14); g.add(o); return o; });
  // the avatar: a smooth capsule body, a head, a glowing visor
  const av = new THREE.Group(); const bodyM = new THREE.MeshStandardMaterial({ color: 0xe9eef5, roughness: 0.35, metalness: 0.1 });
  const body = new THREE.Mesh(new THREE.CapsuleGeometry(8, 16, 8, 24), bodyM); body.position.y = 18; body.castShadow = true; av.add(body);
  const head = new THREE.Mesh(new THREE.SphereGeometry(7.5, 32, 20), bodyM); head.position.y = 40; head.castShadow = true; av.add(head);
  const visor = new THREE.Mesh(new THREE.SphereGeometry(7.6, 32, 20, -0.9, 1.8, 1.1, 0.7), new THREE.MeshBasicMaterial({ color: 0x6dffa8, toneMapped: false })); visor.position.y = 40; visor.rotation.y = Math.PI / 2; av.add(visor);
  const glow = new THREE.PointLight(0x6dffa8, 1.2, 120, 0); glow.position.y = 30; av.add(glow); g.add(av);
  const trail = makeMotes(160, { color: 0x6dffa8, size: 5 }); g.add(trail);
  g.userData.set = (t, mode) => {
    const p = avatar(t, mode), q = avatar(t + 0.05, mode); av.position.copy(p); av.rotation.y = Math.atan2(q.x - p.x, q.z - p.z) - Math.PI / 2; av.position.y = 1.5 * Math.abs(Math.sin(t * 9));
    orbs.forEach((o, i) => { const gone = mode === 'smooth' && (t % 6.65) > TARGETS[i].t; o.visible = !gone; o.position.y = 14 + 2 * Math.sin(t * 3 + i); });
    const { pa, aa, n } = trail.userData; for (let i = 0; i < n; i++) { const tp = avatar(t - i * 0.012, mode); pa[3 * i] = tp.x; pa[3 * i + 1] = 6 + 4 * h3(i, 1, 1); pa[3 * i + 2] = tp.z; aa[i] = 0.5 * (1 - i / n); } trail.commit();
  };
  return g;
}
function Arena({ A, shot }) {
  const o = shot.opts || {};
  const G = useMemo(() => makeArena(), []);
  useTick((t) => G.userData.set(t, o.mode || 'smooth'));
  return (
    <>
      <Environment map={A.studio} environmentIntensity={0.25} />
      <color attach="background" args={[0x03050a]} />
      <fog attach="fog" args={[0x03050a, 300, 900]} />
      <directionalLight position={[-150, 300, 200]} intensity={1.4} castShadow shadow-mapSize={[2048, 2048]} shadow-camera-left={-250} shadow-camera-right={250} shadow-camera-top={250} shadow-camera-bottom={-250} />
      <primitive object={G} />
    </>
  );
}

// ------------------------------------------------------------------ the gamer's desk at night
function makeDesk(A) {
  const g = new THREE.Group();
  const top = new THREE.Mesh(new THREE.BoxGeometry(170, 4, 80), pbrMat(A.wood, { rep: [1.5, 0.7], color: 0x5a4436, rough: 0.5 })); top.position.set(0, 73, 0); top.castShadow = top.receiveShadow = true; g.add(top);
  const wall = new THREE.Mesh(new THREE.PlaneGeometry(600, 300), pbrMat(A.plaster, { rep: [3, 1.5], color: 0x3a3c48, rough: 0.9 })); wall.position.set(0, 150, -60); wall.receiveShadow = true; g.add(wall);
  const fl = new THREE.Mesh(new THREE.PlaneGeometry(600, 600), pbrMat(A.wood, { rep: [4, 4], color: 0x6a5a50, rough: 0.6 })); fl.rotation.x = -Math.PI / 2; fl.receiveShadow = true; g.add(fl);
  const led = new THREE.Mesh(new THREE.BoxGeometry(160, 1.2, 1.2), new THREE.MeshBasicMaterial({ color: 0xb06cff, toneMapped: false })); led.position.set(0, 150, -59); g.add(led);
  const mon = A.mon; mon.position.set(0, 75, -30); g.add(mon);
  const screenT = textTex(1024, 576, (c, w, h) => drawGame(c, w, h, 0, 'smooth'));
  const S = A.mon.userData.size; const screen = new THREE.Mesh(new THREE.PlaneGeometry(S.x * 0.94, S.x * 0.94 * 9 / 16), new THREE.MeshBasicMaterial({ map: screenT, toneMapped: false }));
  screen.position.set(0, 75 + 28.5, -30 + 7.9); g.add(screen);
  const kbd = A.kbd; kbd.position.set(-6, 75, 10); g.add(kbd);
  const ps5 = A.ps5; ps5.position.set(48, 75, 14); ps5.rotation.y = -0.35; g.add(ps5);
  g.userData = { kbd, ps5, screenT, screen };
  return g;
}
function Desk({ A, shot }) {
  const o = shot.opts || {};
  const G = useMemo(() => makeDesk(A), []);
  useTick((t) => { const u = t - shot.t0; const { kbd, ps5, screenT } = G.userData;
    screenT.userData.redraw((c, w, h) => drawGame(c, w, h, t, 'smooth'));
    const kc = o.ctrl ? o.ctrl(u) : 0; ps5.position.set(48 + 160 * E.in(kc), 75 + 30 * Math.sin(Math.PI * kc) * kc, 14 + 40 * kc); ps5.rotation.set(0, -0.35 - 2.5 * kc, 1.2 * kc);
    const kk = o.kbd ? o.kbd(u) : 0; kbd.position.set(-6 - 200 * E.in(kk), 75 + 40 * Math.sin(Math.PI * kk) * kk, 10 + 30 * kk); kbd.rotation.set(0.6 * kk, 0.9 * kk, -0.8 * kk); });
  return (
    <>
      <Environment map={A.room} environmentIntensity={0.18} />
      <color attach="background" args={[0x000000]} />
      <primitive object={G} />
      <pointLight position={[0, 110, -10]} intensity={1.1} decay={0} distance={260} color={0x7fb8ff} />
      <pointLight position={[-70, 150, -50]} intensity={0.9} decay={0} distance={240} color={0xb06cff} />
      <Spot position={[60, 220, 120]} target={[20, 75, 0]} intensity={2.4} angle={0.45} penumbra={0.8} color={0xffe2c4} castShadow />
    </>
  );
}

// ------------------------------------------------------------------ the brain: sparks of activity, scans, routes
function pathsOnSurface(pts, n, len, seed) {
  const out = []; let s = seed; const rnd = () => ((s = (s * 16807) % 2147483647) / 2147483647);
  for (let k = 0; k < n; k++) { let cur = pts[Math.floor(rnd() * pts.length)]; const used = new Set([cur]); const line = [cur.p.clone().addScaledVector(cur.n, 0.15)]; let dir = null;
    for (let j = 0; j < len; j++) { let best = null, bs = 1e9;
      for (const q of pts) { if (used.has(q)) continue; const d = q.p.distanceTo(cur.p); if (d < 0.35 || d > 1.3) continue; const turn = dir ? 1 - dir.dot(q.p.clone().sub(cur.p).normalize()) : 0; const sc = d + 3 * turn; if (sc < bs) { bs = sc; best = q; } }
      if (!best) break; dir = best.p.clone().sub(cur.p).normalize(); used.add(best); cur = best; line.push(cur.p.clone().addScaledVector(cur.n, 0.15)); }
    if (line.length > 6) out.push(line); }
  return out;
}
const flowTex = (() => { const c = document.createElement('canvas'); c.width = 256; c.height = 4; const g = c.getContext('2d'); const gr = g.createLinearGradient(0, 0, 256, 0);
  gr.addColorStop(0, 'rgba(255,255,255,0)'); gr.addColorStop(0.7, 'rgba(255,255,255,0.25)'); gr.addColorStop(0.92, 'rgba(255,255,255,1)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = gr; g.fillRect(0, 0, 256, 4);
  const t = new THREE.CanvasTexture(c); t.wrapS = THREE.RepeatWrapping; return t; })();
// forced patterns: a solid line with a brighter pulse running along it
const jagTex = (() => { const c = document.createElement('canvas'); c.width = 256; c.height = 4; const g = c.getContext('2d'); const gr = g.createLinearGradient(0, 0, 256, 0);
  gr.addColorStop(0, 'rgba(255,90,40,0.75)'); gr.addColorStop(0.75, 'rgba(255,90,40,0.75)'); gr.addColorStop(0.92, 'rgba(255,255,200,1)'); gr.addColorStop(1, 'rgba(255,90,40,0.75)'); g.fillStyle = gr; g.fillRect(0, 0, 256, 4);
  const t = new THREE.CanvasTexture(c); t.wrapS = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace; return t; })();
function makeBrainRig(A) {
  const g = new THREE.Group(); const b = A.brain; const c = b.userData.size.y / 2; b.position.y = -c; g.add(b);
  const pts = A.pts.map((q) => ({ p: q.p.clone().add(V(0, -c, 0)), n: q.n }));
  const sparks = makeMotes(pts.length, { color: 0x8fe4ff, size: 0.55 }); g.add(sparks);
  const mk = (lines, color, r, jag) => lines.map((L) => { const curve = jag ? new THREE.CatmullRomCurve3(L, false, 'catmullrom', 0) : new THREE.CatmullRomCurve3(L);
    const tex = (jag ? jagTex : flowTex).clone(); tex.needsUpdate = true; tex.repeat.set(jag ? 1 : 2, 1);
    const m = new THREE.Mesh(new THREE.TubeGeometry(curve, L.length * 4, r, 6, false), new THREE.MeshBasicMaterial({ map: tex, color, transparent: true, blending: jag ? THREE.NormalBlending : THREE.AdditiveBlending, depthWrite: false, toneMapped: false, opacity: 0 })); g.add(m); return m; });
  const routes = mk(pathsOnSurface(pts, 22, 26, 11), 0x6dfff0, 0.09, false);
  let s = 5; const rnd = () => ((s = (s * 16807) % 2147483647) / 2147483647);
  const snap = (q) => { let best = pts[0], bd = 1e9; for (const s2 of pts) { const d = s2.p.distanceToSquared(q); if (d < bd) { bd = d; best = s2; } } return best.p.clone().addScaledVector(best.n, 0.4); };
  const forced = mk(Array.from({ length: 12 }, () => { const a = pts[Math.floor(rnd() * pts.length)].p, b2 = pts[Math.floor(rnd() * pts.length)].p;
    return Array.from({ length: 9 }, (_, k) => snap(a.clone().lerp(b2, k / 8).add(V(rnd() - 0.5, rnd() - 0.5, rnd() - 0.5).multiplyScalar(k % 8 ? 2.5 : 0)))); }), 0xffd23a, 0.16, true);
  const scan = new THREE.Mesh(new THREE.BoxGeometry(24, 0.12, 24), new THREE.MeshBasicMaterial({ color: 0x8fe4ff, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false })); g.add(scan);
  g.userData.set = (t, o) => {
    const { pa, aa, sa, n } = sparks.userData; const act = o.spark ?? 1;
    for (let i = 0; i < n; i++) { pa[3 * i] = pts[i].p.x; pa[3 * i + 1] = pts[i].p.y; pa[3 * i + 2] = pts[i].p.z; const f = Math.max(0, noise3(i * 0.37, t * 2.2, 3)); aa[i] = act * f * f * 2.2; sa[i] = 0.35 + 0.5 * f; }
    sparks.commit();
    routes.forEach((m, i) => { m.material.opacity = o.routes ? o.routes * (0.6 + 0.4 * Math.sin(t * 3 + i)) : 0; m.material.map.offset.x = -t * 0.8 - i * 0.37; });
    forced.forEach((m, i) => { m.material.opacity = o.forced ? o.forced * (0.8 + 0.2 * Math.sin(t * 17 + i * 2.1)) : 0; m.material.map.offset.x = -t * 2.2 - i * 0.5; });
    if (o.scan) { const ph = ((t - 12.38) % 2 + 2) % 2; const k = clamp(ph / 0.6); scan.material.opacity = k < 1 ? 0.6 * (1 - k * 0.3) : 0; scan.position.y = lerp(-9, 9, k); } else scan.material.opacity = 0;
  };
  return g;
}
function BrainScene({ A, shot }) {
  const o = shot.opts || {};
  const G = useMemo(() => { const rig = makeBrainRig(A); if (!o.three) return rig;
    // three brains side by side (the right one never learned): clones share geometry
    const grp = new THREE.Group(); grp.add(rig); rig.position.x = -13;
    for (const [x, dim] of [[0, false], [13, true]]) { const c = A.brain.clone(); c.position.set(x, -A.brain.userData.size.y / 2, 0);
      if (dim) c.traverse((m) => { if (m.isMesh) m.material = [].concat(m.material).map((mm) => { const k = mm.clone(); k.color = new THREE.Color(0x4a4a4a); k.map = null; return k; })[0]; });
      grp.add(c); }
    grp.userData.set = rig.userData.set; return grp; }, []);
  useTick((t) => { const u = t - shot.t0; G.userData.set(t, { spark: o.spark ? o.spark(u) : 1, routes: o.routes ? o.routes(u) : 0, forced: o.forced ? o.forced(u) : 0, scan: o.scan });
    if (!o.three) G.rotation.y = (o.spin ?? 0.25) * u + (o.yaw ?? -0.6); });
  return (
    <>
      <Environment map={A.studio} environmentIntensity={0.45} />
      <color attach="background" args={[0x04060c]} />
      <fog attach="fog" args={[0x04060c, 60, 160]} />
      <directionalLight position={[-20, 30, 40]} intensity={2.0} color={0xfff1e8} />
      <pointLight position={[20, 6, -20]} intensity={1.6} decay={0} distance={90} color={0x4aa8ff} />
      <primitive object={G} />
    </>
  );
}

// ------------------------------------------------------------------ the MRI room
// a hospital sheet draped over a patient lying on the MRI table. The model's table is a cantilevered slab, turned about 6°
// from the z axis, that stops short of the ring; rays cast down onto the real model find its centre line, its dished top
// and where it ends, and a sliding cradle (in the table's own material) carries on from there into the bore, as on a real
// scanner. The sheet is a height field over table and cradle: two tapered legs with raised knees, hips, and a torso that
// goes on into the bore, with soft wrinkles; past the edges it hangs down a little.
const tableAxis = (z) => 3 + 0.099 * (97 - z);   // x of the table's (and the bore's) centre line at depth z
function sheetAndCradle(A, mri) {
  const ray = new THREE.Raycaster(); mri.updateMatrixWorld(true);
  let zEnd = 104, sum = 0, n = 0;
  for (let z = 104; z >= -20; z -= 2) { ray.set(V(tableAxis(z), 200, z), V(0, -1, 0)); const h = ray.intersectObject(mri, true).find((q) => q.point.y > 80 && q.point.y < 100);
    if (!h) break; zEnd = z; sum += h.point.y; n++; }
  const T0 = n ? sum / n : 89;
  console.log('INFO table centre top', T0.toFixed(2), 'ends at z', zEnd);
  const Z0 = -76, Z1 = 104, ZC = -80;
  // the cradle: from under the end of the table into the bore (the bore narrows to a radius of about 26 around y≈94), in the
  // table's cream (a plain material: the model's own uses a texture atlas that a box would sample wrongly)
  const cz0 = zEnd + 8, len = cz0 - ZC, th = 4.5, chw = 19;
  const cr = new THREE.Mesh(new THREE.BoxGeometry(2 * chw, th, len), new THREE.MeshStandardMaterial({ color: 0xdcd8c6, roughness: 0.5 }));
  const zm = (cz0 + ZC) / 2; cr.position.set(tableAxis(zm), T0 - 0.25 - th / 2, zm); cr.rotation.y = -Math.atan(0.099); cr.castShadow = cr.receiveShadow = true;
  const sstep = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
  const NX = 120, NZ = 260, W = 44; const geo = new THREE.PlaneGeometry(W, Z1 - Z0, NX, NZ); geo.rotateX(-Math.PI / 2); geo.translate(0, 0, (Z0 + Z1) / 2);
  const P = geo.attributes.position; const H = new Float32Array(P.count);
  for (let i = 0; i < P.count; i++) { const x = P.getX(i), z = P.getZ(i), ax = Math.abs(x);
    const onTable = sstep(zEnd - 2, zEnd + 4, z);                                   // 1 on the table, 0 on the cradle
    const hw = lerp(18.5, 21, onTable), T = T0 + 0.35 - 0.25 * (1 - onTable);
    const top = T + onTable * 3.8 * sstep(8, 21, Math.min(ax, hw));                // the table's top is dished, rising to a rim at the edges
    const base = top - Math.min(7, 2.6 * Math.max(0, ax - hw)) * (1 - sstep(90, 99, z));   // a short overhang at the sides (none where the rail ends at the foot)
    const zc = clamp(z / 95, 0, 1); const r = lerp(8.2, 4.6, zc); const c = 9 + 1.6 * zc; const h = 2 * r + 3.2 * Math.exp(-(((z - 50) / 17) ** 2));
    const g1 = h * Math.exp(-(((x - c) / (1.05 * r)) ** 2)), g2 = h * Math.exp(-(((x + c) / (1.05 * r)) ** 2));
    const legs = Math.max(g1, g2) + 0.45 * Math.min(g1, g2);
    const torso = 18 * Math.exp(-((x / 17) ** 4)); const body = lerp(legs, torso, sstep(-4, -32, z));
    const wr = 0.45 * noise3(x * 0.11, z * 0.05, 1.3) + 0.22 * noise3(x * 0.33, z * 0.17, 4.1);
    const foot = 2.4 * Math.max(0, z - 98), head = 2.4 * Math.max(0, Z0 + 6 - z);           // the ends fold down onto the table, not below it
    H[i] = Math.max(base, T + body + wr * clamp(body / 4, 0, 1) - foot) - head; }
  // soften the folds at the edges (a few passes of a small blur across the sheet)
  for (let pass = 0; pass < 3; pass++) for (let j = 0; j <= NZ; j++) { const row = j * (NX + 1); const tmp = H.slice(row, row + NX + 1);
    for (let k = 1; k < NX; k++) H[row + k] = 0.25 * tmp[k - 1] + 0.5 * tmp[k] + 0.25 * tmp[k + 1]; }
  for (let i = 0; i < P.count; i++) { P.setY(i, H[i]); P.setX(i, P.getX(i) + tableAxis(P.getZ(i))); }   // lay it along the table's centre line
  geo.computeVertexNormals();
  const m = new THREE.Mesh(geo, pbrMat(A.denim, { rep: [5, 18], color: 0xdbe6ee, rough: 0.92 })); m.material.side = THREE.DoubleSide; m.castShadow = m.receiveShadow = true;
  return { sheet: m, cradle: cr }; }
function makeMRI(A) {
  const g = new THREE.Group();
  const fl = new THREE.Mesh(new THREE.PlaneGeometry(1200, 1200), pbrMat(A.tiles, { rep: [10, 10], color: 0xd8dde2, rough: 0.35 })); fl.rotation.x = -Math.PI / 2; fl.receiveShadow = true; g.add(fl);
  const wm = pbrMat(A.plaster, { rep: [4, 2], color: 0xdfe6ea, rough: 0.9 });
  const back = new THREE.Mesh(new THREE.PlaneGeometry(1200, 340), wm); back.position.set(0, 170, -260); g.add(back);
  const side = new THREE.Mesh(new THREE.PlaneGeometry(1200, 340), wm); side.position.set(-420, 170, 0); side.rotation.y = Math.PI / 2; g.add(side);
  const mri = A.mri; mri.rotation.y = 0.468; mri.position.x = 26; g.add(mri);
  // a patient lying on the table, feet out of the bore: legs under a hospital sheet, sneakers sticking out
  const SC = sheetAndCradle(A, mri); g.add(SC.cradle); const P = new THREE.Group(); P.add(SC.sheet);
  const sh = A.shoes; sh.rotation.set(-Math.PI / 2, 0, 0); sh.position.set(tableAxis(113), 95.5 + 14.6, 113); P.add(sh); g.add(P);
  g.userData = { mri, patient: P };
  return g;
}
function MRIRoom({ A, shot }) {
  const o = shot.opts || {};
  const G = useMemo(() => makeMRI(A), []);
  useTick(() => { if (o.patientAt) G.userData.patient.position.set(...o.patientAt); });
  return (
    <>
      <Environment map={A.hosp} environmentIntensity={0.8} />
      <color attach="background" args={[0xc9d2d8]} />
      <primitive object={G} />
      <directionalLight position={[200, 400, 250]} intensity={1.6} castShadow shadow-mapSize={[2048, 2048]} shadow-camera-left={-400} shadow-camera-right={400} shadow-camera-top={400} shadow-camera-bottom={-400} shadow-camera-far={1500} />
      <pointLight position={[0, 300, 100]} intensity={0.6} decay={0} distance={800} />
    </>
  );
}

// ------------------------------------------------------------------ a desire path worn through a lawn
const PATH = (z) => 55 * Math.sin(z * 0.006) + 20 * Math.sin(z * 0.017 + 1);
function makeGrass(n, area, keepOut) {
  const g = new THREE.PlaneGeometry(1, 1, 1, 6); g.translate(0, 0.5, 0); const P = g.attributes.position, col = [];
  for (let i = 0; i < P.count; i++) { const y = P.getY(i); P.setX(i, P.getX(i) * (1 - 0.92 * y)); P.setZ(i, 0.25 * y * y); const c = new THREE.Color(0x2f4a16).lerp(new THREE.Color(0x9fb04a), y); col.push(c.r, c.g, c.b); }
  g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3)); g.computeVertexNormals();
  const im = new THREE.InstancedMesh(g, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.6, side: THREE.DoubleSide }), n); let sd = 13; const r = () => ((sd = (sd * 16807) % 2147483647) / 2147483647);
  const M = new THREE.Matrix4(), q = new THREE.Quaternion();
  for (let i = 0; i < n; i++) { let x, z, k; do { x = (r() - 0.5) * area; z = (r() - 0.5) * area * 2 - area * 0.6; k = keepOut(x, z); } while (r() < k);
    q.setFromEuler(new THREE.Euler((r() - 0.5) * 0.5, r() * 6.28, (r() - 0.5) * 0.5)); const h = (4 + 8 * r()) * (1 - 0.8 * k); M.compose(V(x, 0, z), q, new THREE.Vector3(0.45 + 0.4 * r(), h, 1)); im.setMatrixAt(i, M); }
  im.receiveShadow = true; return im;
}
function Lawn({ A, shot }) {
  const G = useMemo(() => { const g = new THREE.Group(); const worn = (x, z) => clamp(1 - Math.abs(x - PATH(z)) / 26);
    const ground = new THREE.Mesh(new THREE.PlaneGeometry(1600, 2400), pbrMat(A.grass, { rep: [24, 36], color: 0xb4c08c, rough: 0.95 })); ground.rotation.x = -Math.PI / 2; ground.receiveShadow = true; g.add(ground);
    // the worn strip: dirt along PATH(z), fading out at its edges
    const fade = textTex(64, 4, (c, w, h) => { const gr = c.createLinearGradient(0, 0, w, 0); gr.addColorStop(0, 'rgba(0,0,0,1)'); gr.addColorStop(0.3, 'rgba(255,255,255,1)'); gr.addColorStop(0.7, 'rgba(255,255,255,1)'); gr.addColorStop(1, 'rgba(0,0,0,1)'); c.fillStyle = gr; c.fillRect(0, 0, w, h); });
    fade.colorSpace = THREE.NoColorSpace;
    const sg = new THREE.PlaneGeometry(1, 1, 1, 240); const SP = sg.attributes.position;
    for (let i = 0; i < SP.count; i++) { const z = 600 - (SP.getY(i) + 0.5) * 1800; SP.setXYZ(i, PATH(z) + SP.getX(i) * 50, 0.3, z); }
    sg.computeVertexNormals();
    const strip = new THREE.Mesh(sg, pbrMat(A.ground, { rep: [1, 30], color: 0xa08e72, rough: 1, transparent: true, alphaMap: fade, depthWrite: false })); strip.receiveShadow = true; g.add(strip);
    g.add(makeGrass(150000, 520, worn)); return g; }, []);
  return (
    <>
      <Environment map={A.pan} background backgroundIntensity={0.9} environmentIntensity={1} backgroundRotation={[0, 1.8, 0]} environmentRotation={[0, 1.8, 0]} />
      <directionalLight position={[300, 360, -200]} intensity={3.4} color={0xfff2dc} castShadow shadow-mapSize={[2048, 2048]} shadow-camera-left={-300} shadow-camera-right={300} shadow-camera-top={300} shadow-camera-bottom={-300} shadow-camera-far={1500} />
      <primitive object={G} />
    </>
  );
}

// ------------------------------------------------------------------ overlays
// a ring that fills every 2 seconds, with a flash at each new scan
function ScanTimer({ t, u }) {
  const ph = ((t - 12.38) % 2 + 2) % 2; const k = ph / 2; const R = 70, C = 2 * Math.PI * R; const o = clamp(u / 0.25);
  return (<div style={{ position: 'absolute', inset: 0, opacity: o }}>
    <div style={{ position: 'absolute', inset: 0, background: '#bfefff', opacity: 0.55 * Math.max(0, 1 - ph / 0.18) }} />
    <svg width={1080} height={1920} style={{ position: 'absolute', left: 0, top: 0 }}>
      <circle cx={540} cy={430} r={R} fill="rgba(5,15,25,0.55)" stroke="rgba(143,228,255,0.25)" strokeWidth={14} />
      <circle cx={540} cy={430} r={R} fill="none" stroke="#8fe4ff" strokeWidth={14} strokeDasharray={`${C * k} ${C}`} transform="rotate(-90 540 430)" strokeLinecap="round" />
    </svg>
    <div style={{ position: 'absolute', left: 0, right: 0, top: 395, textAlign: 'center', fontFamily: 'Nunito', fontWeight: 800, fontSize: 60, color: '#fff' }}>2s</div>
    <div style={{ position: 'absolute', left: 0, right: 0, top: 530, textAlign: 'center', fontFamily: 'Nunito', fontWeight: 800, fontSize: 52, color: '#fff', textShadow: '0 4px 14px rgba(0,0,0,0.6)' }}>NEW BRAIN SCAN</div>
  </div>);
}
function Clock({ u }) {
  const k = clamp((u - 0.2) / 1.6); const mins = Math.round(lerp(0, 55, E.out(k))); const o = clamp(u / 0.2);
  return (<div style={{ position: 'absolute', left: 0, right: 0, top: 220, textAlign: 'center', opacity: o, fontFamily: 'Nunito', fontWeight: 800, color: '#fff', textShadow: '0 4px 14px rgba(0,0,0,0.7)' }}>
    <div style={{ fontSize: 150 }}>{`0:${String(mins).padStart(2, '0')}`}</div><div style={{ fontSize: 56, color: '#6dffa8' }}>LEARNED IN UNDER AN HOUR</div></div>);
}

// a camera that chases the avatar round the arena
const chase = (off0, off1, fov = 36, dur = 2.5, mode = 'smooth') => (u, t) => { const p = avatar(t, mode).setY(18); const k = E.out(clamp(u / dur)); return { pos: p.clone().add(off0.clone().lerp(off1, k)), target: p, fov }; };
// ------------------------------------------------------------------ shots
const S = [];
const add = (id, t0, t1, Scene, cam, extra = {}) => S.push({ id, t0, t1, Scene, cam, ...extra });
const HOOK = keys([[0, { pos: V(78, 104, 70), target: V(42, 76, 12), fov: 32 }], [1.2, { pos: V(70, 98, 60), target: V(40, 76, 12), fov: 32 }, 'zoom']]);
add('ctrl', 0, 1.2, Desk, HOOK, { opts: { ctrl: (u) => clamp((u - 0.3) / 0.75) }, minSamples: 2 });
add('kbd', 1.2, 2.3, Desk, whip(keys([[0, { pos: V(-20, 118, 75), target: V(-6, 76, 8), fov: 34 }], [1.1, { pos: V(-24, 110, 66), target: V(-6, 76, 8), fov: 34 }, 'zoom']]), { inDur: 0.16, inAng: -30 }),
  { opts: { ctrl: () => 1, kbd: (u) => clamp((u - 0.25) / 0.75) } });
add('brain', 2.3, 4.3, BrainScene, whip(keys([[0, { pos: V(0, 4, 70), target: V(0, 0, 0), fov: 30 }], [2.0, { pos: V(4, 2, 46), target: V(0, 0, 0), fov: 30 }, 'zoom']]), { inDur: 0.18, inAng: 30 }),
  { opts: { spark: (u) => clamp(u / 0.8) }, Overlay: ({ u }) => <Flash u={u} at={0.02} dur={0.25} color="#bfefff" /> });
add('yale', 4.3, 6.8, Desk, whip(keys([[0, { pos: V(40, 116, 112), target: V(2, 103, -22), fov: 30 }], [2.5, { pos: V(28, 110, 80), target: V(2, 103, -22), fov: 30 }, 'zoom']]), { inDur: 0.18, inAng: -30 }),
  { opts: { ctrl: () => 1, kbd: () => 1 }, Overlay: ({ u }) => <Label text="YALE" sub="Nature Neuroscience, 2026" y={380} u={u} a={0.1} size={120} /> });
add('game', 6.8, 9.38, Arena, whip(chase(V(0, 260, 200), V(60, 150, 140), 36, 2.58), { inDur: 0.18, inAng: 30 }),
  { Overlay: ({ u }) => <Tag text="STEERED BY THOUGHT" x={540} y={420} u={u} a={1.4} size={62} /> });
add('mri', 9.38, 12.3, MRIRoom, whip(keys([[0, { pos: V(220, 150, 380), target: V(0, 100, 0), fov: 34 }], [2.92, { pos: V(150, 120, 270), target: V(0, 95, 20), fov: 34 }, 'zoom']]), { inDur: 0.18, inAng: -30 }),
  { Overlay: ({ u }) => <Tag text="fMRI SCANNER" x={540} y={420} u={u} a={0.6} size={66} /> });
add('scan', 12.3, 15.05, BrainScene, whip(keys([[0, { pos: V(-30, 10, 40), target: V(0, 0, 0), fov: 30 }], [2.75, { pos: V(-24, 6, 32), target: V(0, 0, 0), fov: 30 }, 'zoom']]), { inDur: 0.16, inAng: 30 }),
  { opts: { scan: true, spin: 0.15, yaw: 0.6 }, Overlay: ({ u, t }) => <ScanTimer u={u} t={t} /> });
add('decode', 15.05, 18.0, Arena, whip(chase(V(-110, 70, 150), V(-70, 46, 110), 34, 2.95), { inDur: 0.16, inAng: -30 }),
  { Overlay: ({ u }) => <Tag text="BRAIN ACTIVITY → MOVEMENT" x={540} y={420} u={u} a={0.3} size={54} /> });
add('older', 18.0, 20.3, Arena, whip(keys([[0, { pos: V(220, 120, 60), target: V(150, 15, -30), fov: 32 }], [2.3, { pos: V(240, 90, 30), target: V(150, 15, -30), fov: 32 }, 'zoom']]), { inDur: 0.18, inAng: 30 }),
  { opts: { mode: 'stuck' }, look: { sat: -0.3 }, Overlay: ({ u }) => <Tag text="OLDER SYSTEMS" x={540} y={420} u={u} a={0.1} size={62} bg="rgba(120,30,30,0.8)" /> });
add('third', 20.3, 22.6, BrainScene, whip(keys([[0, { pos: V(0, 10, 150), target: V(0, -3, 0), fov: 30 }], [2.3, { pos: V(3, 6, 128), target: V(0, -3, 0), fov: 30 }, 'zoom']]), { inDur: 0.16, inAng: -30 }),
  { opts: { three: true }, Overlay: ({ u }) => <Label text="1 IN 3" sub="never learned to control them" y={400} u={u} a={0.1} size={150} /> });
add('trick', 22.6, 25.3, BrainScene, whip(keys([[0, { pos: V(20, 12, 46), target: V(0, 0, 0), fov: 30 }], [2.7, { pos: V(14, 8, 38), target: V(0, 0, 0), fov: 30 }, 'zoom']]), { inDur: 0.18, inAng: 30 }),
  { opts: { spark: () => 0.5, forced: (u) => clamp((u - 0.6) / 0.4) * (1 - clamp((u - 2.2) / 0.4)), yaw: 0.2 }, Overlay: ({ u }) => <Label text="YALE'S TRICK" y={380} u={u} a={0.05} b={1.0} size={96} /> });
add('grass', 25.3, 27.0, Lawn, whip(keys([[0, { pos: V(PATH(300) + 30, 150, 300), target: V(PATH(20), 0, 20), fov: 40 }], [1.7, { pos: V(PATH(240) + 20, 120, 240), target: V(PATH(-20), 0, -20), fov: 40 }, 'zoom']]), { inDur: 0.18, inAng: -30 }),
  { Overlay: ({ u }) => <Label text="WELL-WORN ROUTES" y={380} u={u} a={0.6} size={90} /> });
add('routes', 27.0, 28.85, BrainScene, whip(keys([[0, { pos: V(-26, 14, 36), target: V(0, 0, 0), fov: 30 }], [1.85, { pos: V(-20, 10, 30), target: V(0, 0, 0), fov: 30 }, 'zoom']]), { inDur: 0.16, inAng: 30 }),
  { opts: { spark: () => 0.4, routes: (u) => clamp(u / 0.5), yaw: -0.2 } });
add('hour', 28.85, 30.9, Arena, whip(chase(V(0, 230, 230), V(-40, 170, 170), 36, 2.05), { inDur: 0.18, inAng: -30 }),
  { Overlay: ({ u }) => <Clock u={u} /> });
add('giant', 30.9, 33.0, MRIRoom, whip(keys([[0, { pos: V(60, 90, 260), target: V(0, 110, 0), fov: 36 }], [2.1, { pos: V(380, 300, 640), target: V(0, 110, 0), fov: 36 }, 'zoom']]), { inDur: 0.18, inAng: 30 }));
// back to the desk; ends exactly on the opening frame
const LOOP_D = END - 33.0;
add('loop', 33.0, END, Desk, (u, t) => { const k = E.quart(clamp(u / LOOP_D)); const a = HOOK(0); return { ...a, pos: a.pos.clone().add(V(-60 * (1 - k), 40 * (1 - k), 90 * (1 - k))) }; }, { minSamples: 2 });

export const Mind = makeShort({ key: 'mg', shots: S, load, look: { bloom: 0.45, grain: 0.16, farDof: true } });
