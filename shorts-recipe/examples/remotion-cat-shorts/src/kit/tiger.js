// Repaint the rigged cat as a tiger. The coat is computed in the shader from each vertex's rest position in the cat's own
// space (cm, facing +x, ground at y = 0) and its rest normal, so it wraps the body like a real coat:
//  - deep orange on the back, a lighter tawny low on the flanks; white on the belly, the chest underside, the muzzle,
//    chin and cheeks (where the photo coat is white)
//  - stripes that run from the spine down the flanks, thick at the top and tapering to points, leaning back, some split
//    in two, broken here and there; rings on the legs; thin lines over the forehead and down the cheeks
// The photo coat's light and shade is kept, so the fur detail survives.
import * as THREE from 'three';

const coat = (nose) => `
  float tH(vec3 p){ return fract(sin(dot(p, vec3(127.1, 311.7, 74.7))) * 43758.5453); }
  float tN(vec3 p){ vec3 i = floor(p), f = fract(p); f = f*f*(3.0-2.0*f);
    return mix(mix(mix(tH(i), tH(i+vec3(1,0,0)), f.x), mix(tH(i+vec3(0,1,0)), tH(i+vec3(1,1,0)), f.x), f.y),
               mix(mix(tH(i+vec3(0,0,1)), tH(i+vec3(1,0,1)), f.x), mix(tH(i+vec3(0,1,1)), tH(i+vec3(1,1,1)), f.x), f.y), f.z); }
  const vec3 NOSE = vec3(${nose.map((x) => x.toFixed(2)).join(', ')});
  float band(float s, float thr){ return smoothstep(thr, thr + 0.07, s); }
  float tigerStripes(vec3 p, vec3 nr){
    float w = 2.0 * tN(p * 0.08) + 0.8 * tN(p * 0.25 + 5.0) + 0.2 * tN(p * 0.8 + 9.0);
    float headK = smoothstep(NOSE.x - 9.0, NOSE.x - 6.5, p.x);
    float legK = (1.0 - smoothstep(6.0, 11.0, p.y)) * (1.0 - headK);
    // the body: bands from the spine down the flanks, leaning back as they go down
    float top = smoothstep(-0.35, 0.85, nr.y);
    float thr = mix(0.93, 0.36, top) + 0.16 * (tN(p * 0.35 + 3.0) - 0.5);
    float sB = sin(p.x * 2.9 + (p.y - 18.0) * 0.6 + abs(p.z) * 0.2 + w * 2.4);
    float stB = band(sB, thr);
    float split = smoothstep(0.55, 0.7, tN(p * 0.13 + 21.0));                       // some stripes split into two thin ones
    float inner = min(thr + 0.2, 0.93);
    stB *= 1.0 - split * band(sB, inner);
    stB *= smoothstep(0.2, 0.32, tN(vec3(p.x * 0.55, p.y * 0.3, p.z * 0.3) + 11.0));   // breaks along each stripe
    // the legs: rings, thinner toward the paws
    float sL = sin(p.y * 2.1 + w * 1.6 + p.x * 0.2);
    float stL = band(sL, 0.8 + 0.12 * (1.0 - smoothstep(1.0, 8.0, p.y))) * smoothstep(1.2, 4.0, p.y) * smoothstep(0.3, 0.42, tN(p * 0.45 + 4.0));
    // the head: thin lines across the crown, and a few down the cheeks behind the eyes
    float crown = smoothstep(0.15, 0.6, nr.y) * band(sin(p.x * 3.4 + p.z * 0.4 + w * 1.4), 0.84);
    float cheek = smoothstep(0.35, 0.7, abs(nr.z)) * step(p.x, NOSE.x - 3.2) * band(sin((p.y + 0.55 * p.x) * 2.6 + w * 1.2), 0.86);
    float stH = max(crown, cheek) * smoothstep(0.25, 0.4, tN(p * 0.6 + 2.0));
    return mix(mix(stB, stL, legK), stH, headK);
  }
  vec3 tigerCoat(vec3 base, vec3 p, vec3 nr){
    float l = dot(base, vec3(0.3, 0.59, 0.11));
    float sat = max(max(base.r, base.g), base.b) - min(min(base.r, base.g), base.b);
    float photoWhite = smoothstep(0.4, 0.58, l) * (1.0 - smoothstep(0.09, 0.2, sat));
    float headK = smoothstep(NOSE.x - 9.0, NOSE.x - 6.5, p.x);
    float under = smoothstep(-0.2, -0.6, nr.y) * smoothstep(4.0, 8.0, p.y) * (1.0 - headK);   // belly and under the chest
    float face = headK * photoWhite * smoothstep(NOSE.y + 2.5, NOSE.y - 0.5, p.y);           // muzzle, chin, cheeks
    float white = clamp(max(under, face), 0.0, 1.0);
    float side = smoothstep(0.75, -0.25, nr.y);
    // (linear colours: sRGB ~ (0.80, 0.38, 0.06) on the back, (0.90, 0.55, 0.25) low on the flanks, (0.95, 0.92, 0.85) white)
    vec3 orange = mix(vec3(0.60, 0.12, 0.005), vec3(0.79, 0.26, 0.05), side * 0.55);
    vec3 col = mix(orange, vec3(0.89, 0.83, 0.69), white);
    float shade = clamp(l / mix(0.47, 0.8, photoWhite), 0.55, 1.2);                     // the photo's light and shade
    float st = tigerStripes(p, nr) * (1.0 - face * 0.85);                             // no stripes on the white muzzle
    return mix(col, vec3(0.004, 0.003, 0.0025), st) * shade;
  }`;

function inject(mat, nose) {
  const prev = mat.onBeforeCompile;
  mat.onBeforeCompile = (sh, r) => {
    if (prev) prev(sh, r);
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute vec3 aRP; attribute vec3 aRN; varying vec3 vRP; varying vec3 vRN;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvRP = aRP; vRN = aRN;');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vRP; varying vec3 vRN;\n' + coat(nose))
      .replace('#include <map_fragment>', '#include <map_fragment>\ndiffuseColor.rgb = tigerCoat(diffuseColor.rgb, vRP, normalize(vRN));');
  };
  const key = mat.customProgramCacheKey ? mat.customProgramCacheKey() : '';
  mat.customProgramCacheKey = () => key + '|tiger2';
  mat.needsUpdate = true;
}

export function tigerize(cat) {
  const body = cat.R.body, geo = body.geometry, P = geo.attributes.position, N = geo.attributes.normal, n = P.count;
  cat.root.updateMatrixWorld(true);
  const toRoot = cat.R.top.matrixWorld.clone().premultiply(cat.root.matrixWorld.clone().invert());
  const nm = new THREE.Matrix3().getNormalMatrix(toRoot);
  const rp = new Float32Array(n * 3), rn = new Float32Array(n * 3), v = new THREE.Vector3(), bb = new THREE.Box3();
  for (let i = 0; i < n; i++) {
    v.fromBufferAttribute(P, i).applyMatrix4(toRoot); rp.set([v.x, v.y, v.z], i * 3); bb.expandByPoint(v);
    v.fromBufferAttribute(N, i).applyMatrix3(nm).normalize(); rn.set([v.x, v.y, v.z], i * 3);
  }
  // the file's normals may point inward (the model is wound inside out): orient them away from the body's centre line
  { const c = new THREE.Vector3(); bb.getCenter(c); let dot = 0;
    for (let i = 0; i < n; i++) dot += (rp[i * 3 + 1] - c.y) * rn[i * 3 + 1] + rp[i * 3 + 2] * rn[i * 3 + 2];
    if (dot < 0) for (let i = 0; i < n * 3; i++) rn[i] = -rn[i];
    console.log('INFO tiger normals', dot < 0 ? 'flipped' : 'kept'); }
  const aRP = new THREE.BufferAttribute(rp, 3), aRN = new THREE.BufferAttribute(rn, 3);
  geo.setAttribute('aRP', aRP); geo.setAttribute('aRN', aRN);
  console.log('INFO tiger rest box', JSON.stringify([bb.min.toArray().map((x) => +x.toFixed(1)), bb.max.toArray().map((x) => +x.toFixed(1))]));
  const nose = cat.faceInfo.nose;
  [body.material, ...(cat.fur ? cat.fur.shells.map((m) => m.material) : [])].forEach((m) => inject(m, nose));
  return cat;
}
