// Eye kit for #48 "Why reindeer eyes turn blue in winter". Units: cm.
// - reindeerEye: a macro eye: fibrous brown iris, a horizontal pupil, a wet cornea, lids and lashes, fur around it; the pupil
//   glows with the tapetum's reflection (eyeshine) in any colour, gold in summer, blue in winter
// - eyeSection: the eye cut in half: sclera, choroid, the tapetum (the mirror), the retina, the lens; light rays that pass
//   through the retina, hit the mirror and come back
import * as THREE from 'three';
import { V, clamp, rng } from '../kit/kit.js';

export const GOLD = new THREE.Color(1.0, 0.72, 0.22), BLUE = new THREE.Color(0.22, 0.55, 1.0);
export const shineCol = (k) => GOLD.clone().lerp(BLUE, clamp(k));   // 0 = summer gold, 1 = winter blue

function irisTex(size = 1024, seed = 3) {
  const c = document.createElement('canvas'); c.width = c.height = size; const g = c.getContext('2d'); const r = rng(seed); const C = size / 2;
  g.fillStyle = '#1a120c'; g.fillRect(0, 0, size, size);
  // iris: dark brown with radial fibres and a lighter ring
  for (let i = 0; i < 2600; i++) { const a = r() * Math.PI * 2, r0 = C * (0.16 + r() * 0.1), r1 = C * (0.55 + r() * 0.42); const v = 22 + r() * 40;
    g.strokeStyle = `rgba(${v + 22},${v + 6},${v * 0.5},${0.18 + r() * 0.25})`; g.lineWidth = 1 + r() * 2.5; g.beginPath(); g.moveTo(C + Math.cos(a) * r0, C + Math.sin(a) * r0 * 0.92);
    g.quadraticCurveTo(C + Math.cos(a + 0.05) * (r0 + r1) / 2, C + Math.sin(a + 0.05) * (r0 + r1) / 2 * 0.92, C + Math.cos(a) * r1, C + Math.sin(a) * r1 * 0.92); g.stroke(); }
  const rim = g.createRadialGradient(C, C, C * 0.7, C, C, C); rim.addColorStop(0, 'rgba(0,0,0,0)'); rim.addColorStop(1, 'rgba(5,3,2,0.95)'); g.fillStyle = rim; g.fillRect(0, 0, size, size);
  // the pupil: a horizontal rounded bar (as in deer and reindeer)
  g.fillStyle = '#020101'; const pw = C * 0.62, ph = C * 0.2; g.beginPath(); g.ellipse(C, C, pw, ph, 0, 0, Math.PI * 2); g.fill();
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  // the glow map: white only inside the pupil
  const c2 = document.createElement('canvas'); c2.width = c2.height = size / 2; const g2 = c2.getContext('2d'); g2.fillStyle = '#000'; g2.fillRect(0, 0, size / 2, size / 2);
  const gr = g2.createRadialGradient(C / 2, C / 2, 0, C / 2, C / 2, pw / 2); gr.addColorStop(0, '#fff'); gr.addColorStop(0.75, '#ddd'); gr.addColorStop(1, '#000');
  g2.save(); g2.translate(C / 2, C / 2); g2.scale(1, ph / pw); g2.translate(-C / 2, -C / 2); g2.fillStyle = gr; g2.beginPath(); g2.arc(C / 2, C / 2, pw / 2, 0, Math.PI * 2); g2.fill(); g2.restore();
  const t2 = new THREE.CanvasTexture(c2);
  return { map: t, glow: t2 };
}
// a strand texture for shell fur (white dots on black; alpha cut)
function strandTex(n = 256, density = 0.55, seed = 9) {
  const c = document.createElement('canvas'); c.width = c.height = n; const g = c.getContext('2d'); const r = rng(seed); const im = g.createImageData(n, n);
  for (let i = 0; i < n * n; i++) { const on = r() < density ? 255 : 0; im.data[4 * i] = im.data[4 * i + 1] = im.data[4 * i + 2] = 255; im.data[4 * i + 3] = on; }
  g.putImageData(im, 0, 0); const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.NearestFilter; t.minFilter = THREE.NearestFilter; return t;
}

export function reindeerEye({ R = 1.6 } = {}) {
  const g = new THREE.Group(); const T = irisTex();
  // the eyeball: iris facing +z (uv mapped by direction)
  const geo = new THREE.SphereGeometry(R, 64, 48); { const p = geo.attributes.position, uv = geo.attributes.uv; for (let i = 0; i < p.count; i++) uv.setXY(i, 0.5 + 0.5 * p.getX(i) / R, 0.5 + 0.5 * p.getY(i) / R); }
  const eyeM = new THREE.MeshPhysicalMaterial({ map: T.map, emissiveMap: T.glow, emissive: GOLD.clone(), emissiveIntensity: 0, roughness: 0.35, clearcoat: 0.8, clearcoatRoughness: 0.04, envMapIntensity: 0.6 });
  const ball = new THREE.Mesh(geo, eyeM); g.add(ball);
  // the cornea: a clear, slightly larger cap in front, very glossy
  const cor = new THREE.Mesh(new THREE.SphereGeometry(R * 1.04, 48, 32, 0, Math.PI * 2, 0, Math.PI * 0.42), new THREE.MeshPhysicalMaterial({ color: 0xffffff, roughness: 0.0, transparent: true, opacity: 0.05, clearcoat: 1, envMapIntensity: 1.6, depthWrite: false }));
  cor.rotation.x = Math.PI / 2; g.add(cor);
  // lids: dark skin rings, upper and lower, and lashes along the upper lid
  const skin = new THREE.MeshStandardMaterial({ color: 0x1e1612, roughness: 0.6 });
  { const lid = new THREE.Mesh(new THREE.TorusGeometry(R * 1.0, R * 0.075, 16, 96), skin); lid.position.z = R * 0.5; lid.scale.set(1.14, 0.8, 1); g.add(lid); }
  const lm = new THREE.MeshStandardMaterial({ color: 0x0c0907, roughness: 0.5 }); const r = rng(4);
  for (let i = 0; i < 34; i++) { const a = 0.35 + 2.45 * i / 33; const len = R * (0.18 + 0.2 * Math.sin(Math.PI * i / 33)) * (0.8 + 0.4 * r());
    const l = new THREE.Mesh(new THREE.ConeGeometry(R * 0.008, len, 4), lm); const base = V(Math.cos(a) * R * 1.12, Math.sin(a) * R * 0.86, R * 0.52);
    l.position.copy(base).add(V(Math.cos(a) * len * 0.45, Math.sin(a) * len * 0.45 + len * 0.1, len * 0.3)); l.lookAt(base.clone().add(V(Math.cos(a), Math.sin(a) + 0.4, 0.9))); l.rotateX(Math.PI / 2); g.add(l); }
  // the face around it, with shell fur (short, dense, grey-brown)
  const face = new THREE.SphereGeometry(R * 7, 96, 64, 0, Math.PI * 2, 0, Math.PI * 0.32); face.rotateX(Math.PI / 2); face.translate(0, 0, -R * 7 + R * 0.6);
  { const p = face.attributes.position; for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i), d = Math.hypot(x / 1.12, y / 0.8); if (d < R * 1.25) { const k = 1 - d / (R * 1.25); p.setZ(i, p.getZ(i) - R * 0.9 * k * k); } } face.computeVertexNormals(); }
  const skinM = new THREE.MeshStandardMaterial({ color: 0x1c1612, roughness: 0.95 }); g.add(new THREE.Mesh(face, skinM));
  const ST = strandTex(256, 0.45); const shells = 26, flen = R * 0.55;
  for (let k = 1; k <= shells; k++) { const h = k / shells;
    const m = new THREE.MeshStandardMaterial({ color: new THREE.Color(0.09 + 0.2 * h, 0.075 + 0.16 * h, 0.06 + 0.12 * h), roughness: 1, alphaMap: ST, alphaTest: 0.5 + 0.0 * h, transparent: false, side: THREE.DoubleSide });
    m.alphaMap = ST.clone(); m.alphaMap.repeat.set(16, 5); m.alphaMap.needsUpdate = true;
    const sh = new THREE.Mesh(face, m); sh.onBeforeRender = () => {};
    // grow outward along the normal (vertex shader), leaning back from the eye
    m.onBeforeCompile = (s2) => { s2.vertexShader = s2.vertexShader.replace('#include <begin_vertex>', `#include <begin_vertex>
      float rr = length(position.xy); float near = smoothstep(${(R * 1.2).toFixed(3)}, ${(R * 1.9).toFixed(3)}, rr);
      transformed += normal * ${(flen * h).toFixed(4)} * near + vec3(normalize(position.xy + 1e-4) * ${(flen * 0.5 * h * h).toFixed(4)} * near, 0.0);`); };
    m.customProgramCacheKey = () => 'fur' + k;
    // fewer strands toward the tips
    m.alphaTest = 0.15 + 0.7 * h; g.add(sh); }
  g.userData = { setShine: (col, k) => { eyeM.emissive.copy(col); eyeM.emissiveIntensity = k; } };
  return g;
}

// the eye cut in half, seen from the side (front of the eye = +z)
export function eyeSection({ R = 1.6 } = {}) {
  const g = new THREE.Group();
  const half = (r, mat, t0 = 0, t1 = Math.PI) => new THREE.Mesh(new THREE.SphereGeometry(r, 96, 64, Math.PI / 2, Math.PI, t0, t1 - t0), mat);   // the x < 0 half
  const sclera = half(R, new THREE.MeshPhysicalMaterial({ color: 0xece4dc, roughness: 0.5, side: THREE.DoubleSide, clearcoat: 0.4 })); g.add(sclera);
  const choroid = half(R * 0.965, new THREE.MeshStandardMaterial({ color: 0x2a0d0d, roughness: 0.7, side: THREE.DoubleSide }), Math.PI * 0.28, Math.PI); choroid.rotation.x = Math.PI / 2; g.add(choroid);
  // the tapetum: on the upper back of the eye, iridescent; its colour is set per frame
  const tapM = new THREE.MeshPhysicalMaterial({ color: GOLD.clone(), metalness: 0.3, roughness: 0.18, iridescence: 1, iridescenceIOR: 1.6, iridescenceThicknessRange: [300, 520], emissive: GOLD.clone(), emissiveIntensity: 0.9, side: THREE.DoubleSide });
  // the upper back of the eye (where deer and reindeer have their tapetum): x >= 0 half, y >= 0, z < 0 after the turn
  const tap = new THREE.Mesh(new THREE.SphereGeometry(R * 0.955, 96, 48, Math.PI, Math.PI / 2, Math.PI * 0.55, Math.PI * 0.32), tapM); tap.rotation.x = Math.PI / 2; g.add(tap);
  const retM = new THREE.MeshPhysicalMaterial({ color: 0xe8a0a0, roughness: 0.5, transparent: true, opacity: 0.28, side: THREE.DoubleSide, depthWrite: false });
  const ret = half(R * 0.93, retM, Math.PI * 0.3, Math.PI); ret.rotation.x = Math.PI / 2; g.add(ret);
  // the cut face (a ring), the lens and the iris
  const cut = new THREE.Mesh(new THREE.RingGeometry(R * 0.93, R, 96), new THREE.MeshStandardMaterial({ color: 0xd8c0b8, roughness: 0.7, side: THREE.DoubleSide })); cut.rotation.y = Math.PI / 2; g.add(cut);
  const lens = new THREE.Mesh(new THREE.SphereGeometry(R * 0.36, 48, 32), new THREE.MeshPhysicalMaterial({ color: 0xfff6e0, roughness: 0.05, transparent: true, opacity: 0.55, clearcoat: 1 })); lens.scale.set(1, 1, 0.62); lens.position.z = R * 0.62; g.add(lens);
  const iris = new THREE.Mesh(new THREE.RingGeometry(R * 0.2, R * 0.55, 64), new THREE.MeshStandardMaterial({ color: 0x2a1a10, roughness: 0.6, side: THREE.DoubleSide })); iris.position.z = R * 0.8; g.add(iris);
  const cornea = half(R * 1.02, new THREE.MeshPhysicalMaterial({ color: 0xffffff, roughness: 0, transparent: true, opacity: 0.18, clearcoat: 1, side: THREE.DoubleSide, depthWrite: false }), 0, Math.PI * 0.27); cornea.rotation.x = Math.PI / 2; cornea.position.z = R * 0.08; g.add(cornea);
  // light rays: in through the pupil, through the retina, off the mirror and back out
  const rays = []; const rm = (c) => new THREE.MeshBasicMaterial({ color: c, toneMapped: false, transparent: true, opacity: 0.95 });
  for (let i = 0; i < 5; i++) { const y = (i - 2) * R * 0.08; const hit = V(-R * 0.05, R * 0.52 + y * 0.6, -R * 0.74);
    const pts = [V(-R * 0.05, y + R * 0.05, R * 2.6), V(-R * 0.05, y * 0.6, R * 0.82), hit, V(-R * 0.05, y * 0.4 - R * 0.05, R * 0.82), V(-R * 0.05, y * 0.2 - R * 0.35, R * 2.6)];
    const curve = new THREE.CatmullRomCurve3(pts, false, 'catmullrom', 0.05); const tube = new THREE.Mesh(new THREE.TubeGeometry(curve, 160, R * 0.012, 6, false), rm(new THREE.Color(2.4, 2.4, 2.2)));
    tube.geometry.setDrawRange(0, 0); g.add(tube); rays.push(tube); }
  g.userData = { tapM, rays, tap, setRays: (k, col) => { rays.forEach((t, i) => { const n = t.geometry.index.count; const kk = clamp(k * 1.1 - i * 0.025); t.geometry.setDrawRange(0, Math.floor(n * kk / 3) * 3); }); },
    setColor: (col) => { tapM.color.copy(col); tapM.emissive.copy(col); } };
  return g;
}
