// Small effects shared by the shorts: soft particle sprites, a window "portal" that shows an HDR view outside,
// frost, a round wall thermostat with a live screen, and surface sampling for particles.
import * as THREE from 'three';
import { V, clamp, h3, mkCanvas, lerp } from '../kit/kit.js';

// ---------- soft particles: per-point alpha and size, additive or normal blending
export function makeMotes(n, { color = 0xffa040, size = 3, additive = true, depthTest = true } = {}) {
  const g = new THREE.BufferGeometry();
  const pa = new Float32Array(n * 3), aa = new Float32Array(n), sa = new Float32Array(n).fill(size);
  g.setAttribute('position', new THREE.BufferAttribute(pa, 3)); g.setAttribute('aA', new THREE.BufferAttribute(aa, 1)); g.setAttribute('aS', new THREE.BufferAttribute(sa, 1));
  const m = new THREE.ShaderMaterial({
    uniforms: { uColor: { value: new THREE.Color(color) }, uScale: { value: 1000 }, uGain: { value: 1 } },
    vertexShader: `attribute float aA; attribute float aS; varying float vA; uniform float uScale;
      void main(){ vec4 mv = modelViewMatrix * vec4(position, 1.0); gl_Position = projectionMatrix * mv; gl_PointSize = aS * uScale / max(1.0, -mv.z); vA = aA; }`,
    fragmentShader: `uniform vec3 uColor; uniform float uGain; varying float vA;
      void main(){ vec2 d = gl_PointCoord - 0.5; float r = dot(d, d) * 4.0; float a = exp(-r * 3.0) * vA; if (a < 0.003) discard; gl_FragColor = vec4(uColor * uGain * a, ${additive ? 'a' : 'a'}); }`,
    transparent: true, depthWrite: false, depthTest, blending: additive ? THREE.AdditiveBlending : THREE.NormalBlending, toneMapped: false,
  });
  const p = new THREE.Points(g, m); p.frustumCulled = false;
  p.onBeforeRender = (r, s, cam) => { m.uniforms.uScale.value = r.getSize(new THREE.Vector2()).y / (2 * Math.tan(THREE.MathUtils.degToRad(cam.fov) / 2)); };
  p.userData = { n, pa, aa, sa, seeds: Array.from({ length: n }, (_, i) => [h3(i, 1, 2), h3(i, 3, 4), h3(i, 5, 6), h3(i, 7, 8)]) };
  p.commit = () => { g.attributes.position.needsUpdate = true; g.attributes.aA.needsUpdate = true; g.attributes.aS.needsUpdate = true; };
  return p;
}
// sample points (and normals) on a mesh group's surfaces, area-weighted, in the group's local space; keep(p) filters
export function sampleSurface(group, n, keep = () => true, seed = 3) {
  const tris = []; let total = 0; const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3();
  group.updateMatrixWorld(true); const inv = group.matrixWorld.clone().invert();
  group.traverse((o) => { if (!o.isMesh) return; const P = o.geometry.attributes.position, I = o.geometry.index; const M = inv.clone().multiply(o.matrixWorld);
    const cnt = I ? I.count / 3 : P.count / 3;
    for (let t = 0; t < cnt; t += 1) { const i0 = I ? I.getX(3 * t) : 3 * t, i1 = I ? I.getX(3 * t + 1) : 3 * t + 1, i2 = I ? I.getX(3 * t + 2) : 3 * t + 2;
      a.fromBufferAttribute(P, i0).applyMatrix4(M); b.fromBufferAttribute(P, i1).applyMatrix4(M); c.fromBufferAttribute(P, i2).applyMatrix4(M);
      const ar = new THREE.Vector3().crossVectors(b.clone().sub(a), c.clone().sub(a)); const A = ar.length() / 2; if (A <= 0) continue;
      const cen = a.clone().add(b).add(c).divideScalar(3); if (!keep(cen, ar.clone().normalize())) continue;
      total += A; tris.push([a.clone(), b.clone(), c.clone(), ar.normalize(), total]); } });
  const out = []; let s = seed;
  const rnd = () => ((s = (s * 16807) % 2147483647) / 2147483647);
  for (let i = 0; i < n && tris.length; i++) { const r = rnd() * total; let lo = 0, hi = tris.length - 1; while (lo < hi) { const m = (lo + hi) >> 1; if (tris[m][4] < r) lo = m + 1; else hi = m; }
    const [A, B, C, N] = tris[lo]; let u = rnd(), v = rnd(); if (u + v > 1) { u = 1 - u; v = 1 - v; }
    out.push({ p: A.clone().addScaledVector(B.clone().sub(A), u).addScaledVector(C.clone().sub(A), v), n: N.clone() }); }
  return out;
}
// ---------- a window that shows an HDR panorama outside (correct parallax for any camera)
export function portalMat(tex, { gain = 1, rot = 0, tint = new THREE.Color(1, 1, 1) } = {}) {
  return new THREE.ShaderMaterial({
    uniforms: { map: { value: tex }, gain: { value: gain }, rot: { value: rot }, tint: { value: tint } },
    vertexShader: `varying vec3 vW; void main(){ vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`,
    fragmentShader: `uniform sampler2D map; uniform float gain, rot; uniform vec3 tint; varying vec3 vW;
      void main(){ vec3 d = normalize(vW - cameraPosition); float u = atan(d.z, d.x) / 6.2831853 + 0.5 + rot; float v = asin(clamp(d.y, -1.0, 1.0)) / 3.1415927 + 0.5;
        gl_FragColor = vec4(texture2D(map, vec2(u, v)).rgb * gain * tint, 1.0); }`,
  });
}
// frost on a pane: white crystals thick at the edges, clear in the middle
export function frostTex(w = 512, h = 640, seed = 5) {
  const [c, g] = mkCanvas(w, h); const im = g.createImageData(w, h); let s = seed; const rnd = () => ((s = (s * 16807) % 2147483647) / 2147483647);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const ex = Math.min(x, w - x) / w, ey = Math.min(y, h - y) / h, e = Math.min(ex * 1.25, ey) ; const edge = clamp(1 - e / 0.22);
    const n = 0.5 * Math.sin(x * 0.11 + Math.sin(y * 0.05) * 3) * Math.sin(y * 0.13 + Math.sin(x * 0.07) * 2) + 0.5;
    const a = clamp(edge * edge * (0.55 + 0.6 * n) + (rnd() < 0.002 ? 0.6 : 0) + 0.04 * rnd()) * (y > h * 0.6 ? 1.15 : 1);
    const i = (y * w + x) * 4; im.data[i] = 235; im.data[i + 1] = 244; im.data[i + 2] = 255; im.data[i + 3] = Math.min(255, a * 255);
  }
  g.putImageData(im, 0, 0);
  // fern-like crystal strokes from the edges
  g.strokeStyle = 'rgba(245,250,255,0.55)'; g.lineWidth = 1.2;
  for (let k = 0; k < 160; k++) { let x = rnd() < 0.5 ? (rnd() < 0.5 ? 0 : w) : rnd() * w, y = x === 0 || x === w ? rnd() * h : (rnd() < 0.5 ? h : 0); let ang = Math.atan2(h / 2 - y, w / 2 - x) + (rnd() - 0.5) * 1.4, len = 30 + 90 * rnd();
    g.beginPath(); g.moveTo(x, y); for (let j = 0; j < 8; j++) { const nx = x + Math.cos(ang) * len / 8, ny = y + Math.sin(ang) * len / 8; g.lineTo(nx, ny); g.moveTo(nx, ny); const b = ang + (j % 2 ? 0.8 : -0.8); g.lineTo(nx + Math.cos(b) * len / 10, ny + Math.sin(b) * len / 10); g.moveTo(nx, ny); x = nx; y = ny; ang += (rnd() - 0.5) * 0.3; } g.stroke(); }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}
// ---------- a round wall thermostat: brushed ring, black glass face, a coloured arc and the set temperature
export function makeThermostat({ r = 5.5 } = {}) {
  const g = new THREE.Group();
  const ring = new THREE.Mesh(new THREE.CylinderGeometry(r, r, 2.6, 96, 1, true), new THREE.MeshPhysicalMaterial({ color: 0xcfd2d6, metalness: 1, roughness: 0.28, clearcoat: 0.3 }));
  ring.rotation.x = Math.PI / 2; ring.position.z = 1.3; g.add(ring);
  const back = new THREE.Mesh(new THREE.CylinderGeometry(r * 1.02, r * 1.02, 0.4, 96), new THREE.MeshStandardMaterial({ color: 0xe8e6e2, roughness: 0.6 })); back.rotation.x = Math.PI / 2; back.position.z = 0.2; g.add(back);
  const [cv, cx] = mkCanvas(512, 512); const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace;
  const face = new THREE.Mesh(new THREE.CircleGeometry(r * 0.93, 96), new THREE.MeshPhysicalMaterial({ color: 0x050505, roughness: 0.06, clearcoat: 1, clearcoatRoughness: 0.03, emissive: 0xffffff, emissiveMap: tex, emissiveIntensity: 1.6 }));
  face.position.z = 2.62; g.add(face);
  let last = null;
  const draw = (temp, heat) => {
    const key = temp.toFixed(1) + '|' + heat.toFixed(2); if (key === last) return; last = key;
    cx.fillStyle = '#000'; cx.fillRect(0, 0, 512, 512);
    const col = new THREE.Color().lerpColors(new THREE.Color(0x2f8cff), new THREE.Color(0xff7a1a), clamp(heat));
    const cs = `rgb(${col.r * 255 | 0},${col.g * 255 | 0},${col.b * 255 | 0})`;
    // tick marks around the dial, lit up to the set point
    for (let i = 0; i < 120; i++) { const a = Math.PI * (0.75 + 1.5 * i / 119), on = i / 119 <= clamp((temp - 10) / 20);
      cx.strokeStyle = on ? cs : 'rgba(255,255,255,0.18)'; cx.lineWidth = on ? 5 : 3; const r0 = 205, r1 = on ? 238 : 228;
      cx.beginPath(); cx.moveTo(256 + Math.cos(a) * r0, 256 + Math.sin(a) * r0); cx.lineTo(256 + Math.cos(a) * r1, 256 + Math.sin(a) * r1); cx.stroke(); }
    cx.fillStyle = '#fff'; cx.textAlign = 'center'; cx.textBaseline = 'middle'; cx.font = '800 170px Nunito, sans-serif'; cx.fillText(String(Math.round(temp)), 246, 262);
    cx.font = '800 64px Nunito, sans-serif'; cx.fillText('°C', 256 + 128, 200);
    cx.fillStyle = cs; cx.font = '800 46px Nunito, sans-serif'; cx.fillText(heat > 0.5 ? 'HEATING' : 'COLD', 256, 380);
    tex.needsUpdate = true;
  };
  draw(16, 0);
  g.userData.set = draw;
  return g;
}
// a classic panel radiator (for warm rooms)
export function makeRadiator({ w = 90, h = 55, n = 14 } = {}) {
  const g = new THREE.Group(); const m = new THREE.MeshPhysicalMaterial({ color: 0xf2f0ea, roughness: 0.35, clearcoat: 0.6 });
  for (let i = 0; i < n; i++) { const col = new THREE.Mesh(new THREE.BoxGeometry(w / n * 0.82, h, 7), m); col.position.set(-w / 2 + (i + 0.5) * w / n, h / 2, 0); col.castShadow = col.receiveShadow = true; g.add(col); }
  for (const y of [5, h - 5]) { const bar = new THREE.Mesh(new THREE.CylinderGeometry(1.6, 1.6, w, 16), m); bar.rotation.z = Math.PI / 2; bar.position.set(0, y, -2); g.add(bar); }
  return g;
}
// ---------- thermal look for a photogrammetry scan: fur glows warm, the blanket/board it lies on stays cool
// kind: 'blue' (a blue-grey fleece), 'white' (a white board or a white checked blanket)
import { IRONBOW } from '../kit/kit.js';
export function thermalScanMat(map, { tCat = 31, tHot = 36, hot = new THREE.Vector3(), r = 20, tBg = 22, kind = 'white', warmBg = 3, edge = 3, planeY = -1e5, planeTol = 1.5, clip = null } = {}) {   // clip: [hx, hz] keeps only |x| < hx, |z| < hz (world)
  return new THREE.ShaderMaterial({
    uniforms: { map: { value: map }, tCat: { value: tCat }, tHot: { value: tHot }, hot: { value: hot }, r: { value: r }, tBg: { value: tBg }, warmBg: { value: warmBg }, edge: { value: edge }, planeY: { value: planeY }, planeTol: { value: planeTol }, clipXZ: { value: new THREE.Vector2(...(clip || [1e5, 1e5])) } },
    vertexShader: `varying vec2 vUv; varying vec3 vW; varying vec3 vN; void main(){ vUv = uv; vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xyz; vN = normalize(mat3(modelMatrix) * normal); gl_Position = projectionMatrix * viewMatrix * w; }`,
    fragmentShader: `uniform sampler2D map; uniform float tCat, tHot, r, tBg, warmBg, edge, planeY, planeTol; uniform vec3 hot; uniform vec2 clipXZ; varying vec2 vUv; varying vec3 vW; varying vec3 vN; ${IRONBOW}
      float hsh(vec3 p){ return fract(sin(dot(p, vec3(12.9898,78.233,37.719))) * 43758.5453); }
      void main(){ if (abs(vW.x) > clipXZ.x || abs(vW.z) > clipXZ.y) discard; vec3 c = pow(texture2D(map, vUv).rgb, vec3(1.0/2.2)); float mx = max(c.r, max(c.g, c.b)), mn = min(c.r, min(c.g, c.b)); float l = 0.5*(mx+mn); float s = (mx-mn) / max(1e-3, 1.0 - abs(2.0*l - 1.0));
        float bg = ${kind === 'blue' ? 'smoothstep(0.02, 0.09, c.b - c.r) * smoothstep(0.05, 0.14, s)' : 'smoothstep(0.5, 0.62, l) * (1.0 - smoothstep(0.18, 0.3, s))'};
        bg = max(bg, 1.0 - smoothstep(planeTol, planeTol + 0.6, abs(vW.y - planeY)));
        vec3 d = vW - hot; float k = exp(-dot(d, d) / (r * r));
        float Tc = tCat + (tHot - tCat) * k; vec3 v = normalize(cameraPosition - vW); float f = 1.0 - abs(dot(normalize(vN), v)); Tc -= edge * f * f;
        float Tb = tBg + warmBg * k;
        float T = mix(Tc, Tb, bg) + 0.5 * (hsh(floor(vW * 1.7)) - 0.5);
        gl_FragColor = vec4(ironbow((T - 18.0) / 22.0) * 1.55, 1.0); }`,
    side: THREE.DoubleSide, toneMapped: false });
}
