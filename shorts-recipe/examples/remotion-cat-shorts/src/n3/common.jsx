// Shared helpers for the ice, hibernation and mind-game shorts (#43-#45). Units: cm unless noted.
import { useMemo } from 'react';
import { Environment } from '@react-three/drei';
import * as THREE from 'three';
import { gltfL, asset, V, clamp, rng, h3 } from '../kit/kit.js';
import { useTick } from '../engine/Stage.jsx';

export const Env = ({ map, bg = 0.8, env = 1, rot = 0, blur = 0 }) => <Environment map={map} background={bg > 0} backgroundIntensity={bg} environmentIntensity={env} backgroundRotation={[0, rot, 0]} environmentRotation={[0, rot, 0]} backgroundBlurriness={blur} />;
export function Sun({ pos = [180, 260, 140], I = 3, color = 0xfff0dc, r = 140, map = 2048 }) {
  return <directionalLight castShadow position={pos} intensity={I} color={color} shadow-mapSize={[map, map]} shadow-bias={-0.0004} shadow-normalBias={0.5} shadow-radius={5}
    shadow-camera-left={-r} shadow-camera-right={r} shadow-camera-top={r} shadow-camera-bottom={-r} shadow-camera-far={3000} />;
}

// Load a glTF, bake it to one group at a given size (longest side = len cm, or a fixed scale), sitting on y = 0 and centred in x/z.
// cut: drop triangles whose three corners all lie within `cut` cm of the bottom (a scan's base plate), then keep the largest piece.
// cutAny: drop a triangle if ANY corner is that low (removes the 'teeth' that join a scan to its base); flat: then press every vertex
// lower than `flat` cm onto that height, so the bottom edge is a clean flat line.
export async function loadModel(path, { len = null, scale = null, cut = 0, cutAny = false, flat = 0, keepLargest = false, rot = null, center = true } = {}) {
  const g = await gltfL.loadAsync(asset(path)); const root = g.scene;
  if (rot) root.rotation.set(...rot);
  root.updateMatrixWorld(true);
  const b0 = new THREE.Box3().setFromObject(root); const sz = b0.getSize(new THREE.Vector3());
  const k = scale ?? (len ? len / Math.max(sz.x, sz.y, sz.z) : 1);
  const group = new THREE.Group(); const meshes = []; root.traverse((o) => { if (o.isMesh) meshes.push(o); });
  const minY = b0.min.y * k;
  for (const o of meshes) {
    let geo = o.geometry.clone(); if (geo.index) geo = geo.toNonIndexed();
    geo.applyMatrix4(new THREE.Matrix4().makeScale(k, k, k).multiply(o.matrixWorld));
    if (cut > 0 || keepLargest) geo = filterTris(geo, cut > 0 ? (y0, y1, y2) => (cutAny ? Math.min(y0, y1, y2) : Math.max(y0, y1, y2)) < minY + cut : null, keepLargest);
    if (flat > 0) { const P = geo.attributes.position; for (let i = 0; i < P.count; i++) if (P.getY(i) < minY + flat) P.setY(i, minY + flat); }
    if (!geo.attributes.normal) geo.computeVertexNormals();
    const m = new THREE.Mesh(geo, o.material); m.castShadow = m.receiveShadow = true;
    for (const mm of [].concat(o.material)) { if (mm.map) mm.map.anisotropy = 8; }
    group.add(m);
  }
  if (center) { const b = new THREE.Box3().setFromObject(group); const c = b.getCenter(new THREE.Vector3()); for (const m of group.children) m.geometry.translate(-c.x, -b.min.y, -c.z); }
  const b = new THREE.Box3().setFromObject(group);
  group.userData.box = b; group.userData.size = b.getSize(new THREE.Vector3());
  return group;
}
function filterTris(geo, dropFn, keepLargest) {
  const P = geo.attributes.position, n = P.count; const keep = new Uint8Array(n / 3).fill(1);
  if (dropFn) for (let t = 0; t < n / 3; t++) if (dropFn(P.getY(3 * t), P.getY(3 * t + 1), P.getY(3 * t + 2))) keep[t] = 0;
  if (keepLargest) {
    const key = (i) => `${Math.round(P.getX(i) * 50)},${Math.round(P.getY(i) * 50)},${Math.round(P.getZ(i) * 50)}`;
    const id = new Map(), par = []; const find = (a) => { while (par[a] !== a) a = par[a] = par[par[a]]; return a; };
    const vid = new Int32Array(n); for (let i = 0; i < n; i++) { const k = key(i); if (!id.has(k)) { id.set(k, par.length); par.push(par.length); } vid[i] = id.get(k); }
    for (let t = 0; t < n / 3; t++) if (keep[t]) { const a = find(vid[3 * t]), b = find(vid[3 * t + 1]), c = find(vid[3 * t + 2]); par[b] = a; par[find(c)] = a; }
    const cnt = new Map(); for (let t = 0; t < n / 3; t++) if (keep[t]) { const r = find(vid[3 * t]); cnt.set(r, (cnt.get(r) || 0) + 1); }
    let best = -1, bc = 0; cnt.forEach((c, r) => { if (c > bc) { bc = c; best = r; } });
    for (let t = 0; t < n / 3; t++) if (keep[t] && find(vid[3 * t]) !== best) keep[t] = 0;
  }
  const kept = keep.reduce((a, b) => a + b, 0); const out = new THREE.BufferGeometry();
  for (const [nm, a] of Object.entries(geo.attributes)) { const sz = a.itemSize, arr = new Float32Array(kept * 3 * sz); let o2 = 0;
    for (let t = 0; t < n / 3; t++) if (keep[t]) for (let q = 0; q < 3; q++) { for (let c = 0; c < sz; c++) arr[o2 * sz + c] = a.array[(3 * t + q) * sz + c]; o2++; }
    out.setAttribute(nm, new THREE.BufferAttribute(arr, sz)); }
  return out;
}
// a soft round sprite texture
export const DOT = (() => { const c = document.createElement('canvas'); c.width = c.height = 64; const g = c.getContext('2d'); const gr = g.createRadialGradient(32, 32, 0, 32, 32, 32);
  gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.5, 'rgba(255,255,255,0.6)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = gr; g.fillRect(0, 0, 64, 64); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; })();

// A burst of particles: positions are a pure function of time (deterministic for any frame).
// emit(i) -> { t0, pos, vel } ; gravity in cm/s^2 ; life in s
export function makeBurst(n, emit, { size = 0.6, color = 0xffffff, gravity = -400, life = 0.8, additive = false, opacity = 0.9, drag = 1.5 } = {}) {
  const geo = new THREE.BufferGeometry(); const pos = new Float32Array(n * 3), al = new Float32Array(n);
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3)); geo.setAttribute('alpha', new THREE.BufferAttribute(al, 1));
  const E = Array.from({ length: n }, (_, i) => emit(i));
  const mat = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: additive ? THREE.AdditiveBlending : THREE.NormalBlending,
    uniforms: { map: { value: DOT }, col: { value: new THREE.Color(color) }, size: { value: size }, op: { value: opacity } },
    vertexShader: `attribute float alpha; varying float vA; uniform float size; void main(){ vA = alpha; vec4 mv = modelViewMatrix * vec4(position,1.0); gl_Position = projectionMatrix * mv; gl_PointSize = size * 900.0 / -mv.z; }`,
    fragmentShader: `uniform sampler2D map; uniform vec3 col; uniform float op; varying float vA; void main(){ vec4 t = texture2D(map, gl_PointCoord); if (vA <= 0.0) discard; gl_FragColor = vec4(col, t.a * vA * op); }` });
  const pts = new THREE.Points(geo, mat); pts.frustumCulled = false;
  pts.userData.set = (t) => {
    for (let i = 0; i < n; i++) { const e = E[i]; const a = t - e.t0;
      if (a < 0 || a > (e.life ?? life)) { al[i] = 0; pos[3 * i + 1] = -1e5; continue; }
      const d = (1 - Math.exp(-drag * a)) / drag;
      pos[3 * i] = e.pos.x + e.vel.x * d; pos[3 * i + 1] = Math.max(e.floor ?? -1e9, e.pos.y + e.vel.y * d + 0.5 * gravity * a * a); pos[3 * i + 2] = e.pos.z + e.vel.z * d;
      al[i] = 1 - a / (e.life ?? life); }
    geo.attributes.position.needsUpdate = true; geo.attributes.alpha.needsUpdate = true; };
  return pts;
}
export function useBurst(pts, fn) { useTick((t) => pts.userData.set(fn ? fn(t) : t)); }

// a canvas texture with text (for screens, calendars, HUDs inside the 3D scene)
export function textTex(w, h, draw) { const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d'); draw(g, w, h); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; t.userData.redraw = (fn) => { fn(g, w, h); t.needsUpdate = true; }; return t; }

// deterministic random helpers
export const R = (seed) => rng(seed);
export const hash = (i, k = 0) => h3(i * 1.37 + 0.11, k * 7.13 + 0.3, 2.9);

// A spotlight that really aims at `target`. (In R3F, <spotLight target-position> moves a target object that is not in the
// scene, so its matrix never updates and the light keeps pointing at the origin.)
export function Spot({ position, target = [0, 0, 0], color = 0xffffff, intensity = 1, angle = 0.5, penumbra = 0.5, castShadow = false, bias = -0.0004, map = 2048 }) {
  const s = useMemo(() => { const l = new THREE.SpotLight(color, intensity, 0, angle, penumbra, 0); l.position.set(...position); l.target.position.set(...target);
    if (castShadow) { l.castShadow = true; l.shadow.mapSize.set(map, map); l.shadow.bias = bias; l.shadow.normalBias = 0.6; l.shadow.camera.far = 6000; }
    return l; }, [position.join(','), target.join(',')]);
  s.intensity = intensity;
  return <><primitive object={s} /><primitive object={s.target} /></>;
}
