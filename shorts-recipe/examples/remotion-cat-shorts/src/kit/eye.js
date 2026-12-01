// Eyes for close-ups: an iris drawn in the shader (radial fibres, crypts, a dark limbal ring), so it stays sharp at any
// distance, with a pupil that is an ellipse: a cat's vertical slit (narrow and tall) opening into a big round black
// circle, or a round pupil (human, tiger) that grows and shrinks. A clear cornea sits over it for the wet highlights.
// UVs: the eye sphere maps x, y straight onto the texture (uv = 0.5 + 0.5 * xy), +z is the front of the eye.
import * as THREE from 'three';

const IRIS = {
  cat: { c0: 0xd9b23c, c1: 0xa6b43e, c2: 0x5f7d2a, rim: 0x1d2a0c, sclera: 0xf2eee4, R: 0.98 },     // gold-green, almost all iris
  tiger: { c0: 0xf0c14a, c1: 0xd99a2a, c2: 0x9c5c18, rim: 0x2a1606, sclera: 0xf0ece2, R: 0.94 },
  human: { c0: 0x9a7448, c1: 0x5f86a8, c2: 0x3f6488, rim: 0x101c2a, sclera: 0xf4f1ec, R: 0.52 },    // blue-grey with a brown collarette
};
export function eyeMaterial(kind = 'cat') {
  const P = IRIS[kind];
  const U = { uPW: { value: 0.1 }, uPH: { value: 0.8 }, uR: { value: P.R }, uC0: { value: new THREE.Color(P.c0) }, uC1: { value: new THREE.Color(P.c1) }, uC2: { value: new THREE.Color(P.c2) },
    uRim: { value: new THREE.Color(P.rim) }, uSc: { value: new THREE.Color(P.sclera) }, uGlow: { value: 0 } };
  const m = new THREE.MeshPhysicalMaterial({ color: 0xffffff, roughness: 0.35, clearcoat: 1, clearcoatRoughness: 0.03, envMapIntensity: 1.2 });
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, U);
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vEyeP;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvEyeP = position;');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
      varying vec3 vEyeP; uniform float uPW, uPH, uR, uGlow; uniform vec3 uC0, uC1, uC2, uRim, uSc;
      float eh(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
      float en(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(eh(i), eh(i + vec2(1, 0)), f.x), mix(eh(i + vec2(0, 1)), eh(i + vec2(1, 1)), f.x), f.y); }
      float efb(vec2 p){ return 0.5 * en(p) + 0.25 * en(p * 2.03 + 7.0) + 0.125 * en(p * 4.1 + 3.0) + 0.0625 * en(p * 8.3 + 11.0); }`)
      .replace('#include <map_fragment>', `
      {
        vec2 q = vEyeP.xy; float r = length(q); float a = atan(q.y, q.x);
        float front = smoothstep(-0.1, 0.25, vEyeP.z);
        // the pupil: an ellipse, half-width uPW * uR, half-height uPH * uR, with a soft edge
        float pe = length(vec2(q.x / max(uPW * uR, 1e-3), q.y / max(uPH * uR, 1e-3)));
        float ri = r / uR;
        // fibres and crypts
        float fib = efb(vec2(a * 9.0, ri * 3.0)) * 0.6 + efb(vec2(a * 31.0, ri * 9.0)) * 0.4;
        float crypt = smoothstep(0.62, 0.8, efb(vec2(a * 6.0 + 3.0, ri * 6.0)));
        vec3 col = mix(uC0, uC1, smoothstep(0.15, 0.55, ri + 0.15 * (fib - 0.5)));
        col = mix(col, uC2, smoothstep(0.55, 0.95, ri + 0.1 * (fib - 0.5)));
        col *= 0.72 + 0.5 * fib; col *= 1.0 - 0.35 * crypt;
        col = mix(col, uRim, smoothstep(0.86, 1.0, ri));                                          // the dark limbal ring
        col = mix(col, uSc, smoothstep(1.0, 1.04, ri));                                           // the white of the eye
        col = mix(col, col * 0.55, smoothstep(0.0, 0.2, 1.0 - pe) * 0.0);
        float pupil = 1.0 - smoothstep(0.9, 1.05, pe);
        col = mix(col, vec3(0.008, 0.006, 0.005) + uGlow * vec3(0.25, 0.42, 0.12), pupil * front);
        col *= mix(0.35, 1.0, front);
        diffuseColor.rgb = col;
      }`);
  };
  m.customProgramCacheKey = () => 'eye-' + kind;
  m.userData.U = U;
  return m;
}
export function setPupil(m, pw, ph = 0.8) { m.userData.U.uPW.value = pw; m.userData.U.uPH.value = ph; }

// put the shader eye onto the rig's eyes (keeps their placement); returns the material so shots can drive the pupil
export function shaderEyes(cat, kind = 'cat') {
  const m = eyeMaterial(kind); cat.eyeMat = m;
  cat.head.children.forEach((g) => { if (g.userData.isEye || (g.isGroup && g.children[0]?.geometry?.type === 'SphereGeometry')) g.children[0].material = m; });
  cat.eye = { set() {} };   // poseCat's pupil call no longer drives the old canvas eye
  return m;
}

// a loose eyeball for the comparison shots: sclera with veins, the shader iris, a clear bulging cornea
function scleraTex() {
  const cv = document.createElement('canvas'); cv.width = cv.height = 512; const g = cv.getContext('2d');
  g.fillStyle = '#f2ece6'; g.fillRect(0, 0, 512, 512);
  let sd = 7; const r = () => ((sd = (sd * 16807) % 2147483647) / 2147483647);
  for (let i = 0; i < 40; i++) { g.strokeStyle = `rgba(190,40,40,${0.25 + 0.35 * r()})`; g.lineWidth = 0.6 + 1.6 * r(); g.beginPath(); let x = r() < 0.5 ? r() * 512 : (r() < 0.5 ? 0 : 512), y = r() * 512; g.moveTo(x, y);
    for (let k = 0; k < 9; k++) { x += (r() - 0.5) * 60; y += (r() - 0.5) * 60; g.lineTo(x, y); } g.stroke(); }
  const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; return t;
}
export function makeEyeball(kind = 'cat', R = 10) {
  const grp = new THREE.Group();
  const sclera = new THREE.Mesh(new THREE.SphereGeometry(R, 64, 48), new THREE.MeshPhysicalMaterial({ map: scleraTex(), roughness: 0.3, clearcoat: 1, clearcoatRoughness: 0.05, sheen: 0.3 }));
  grp.add(sclera);
  // the iris: a slightly flattened front cap drawn with the eye shader (uv from x, y)
  const capG = new THREE.SphereGeometry(R * 1.002, 96, 48, 0, Math.PI * 2, 0, Math.PI * 0.42); capG.rotateX(Math.PI / 2);
  const P = capG.attributes.position; for (let i = 0; i < P.count; i++) { P.setX(i, P.getX(i) / R); P.setY(i, P.getY(i) / R); P.setZ(i, P.getZ(i) / R); }
  const m = eyeMaterial(kind); m.envMapIntensity = 0.45; m.clearcoatRoughness = 0.12; const iris = new THREE.Mesh(capG, m); iris.scale.setScalar(R); grp.add(iris);
  const cornea = new THREE.Mesh(new THREE.SphereGeometry(R * 0.75, 64, 32, 0, Math.PI * 2, 0, Math.PI * 0.26), new THREE.MeshPhysicalMaterial({ color: 0xffffff, roughness: 0.02, transparent: true, opacity: 0.05, clearcoat: 1, envMapIntensity: 0.3, depthWrite: false }));
  cornea.rotation.x = Math.PI / 2; cornea.position.z = R * 0.33; grp.add(cornea);
  grp.userData.mat = m;
  return grp;
}
