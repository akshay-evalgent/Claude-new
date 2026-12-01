// Scent made visible: a warm emissive glow added to a material near a list of points (world space, w = radius).
// Used for the scent glands on a cat's cheeks, chin and forehead, and for the smears a cat's face leaves on a hand.
// Works on standard, physical and skinned materials (and the fur shells, which are standard materials with extra chunks).
import * as THREE from 'three';

export const MAXP = 24;
export function makeScent(color = 0xffa236, n = MAXP) {
  return { n, pts: Array.from({ length: n }, () => new THREE.Vector4(0, -1e5, 0, 1)), k: { value: 0 }, col: { value: new THREE.Color(color) } };
}
// attach a scent (shared uniforms) to a material; chains any existing onBeforeCompile
export function addScentGlow(mat, sc, tag = 'scent') {
  if (mat.userData.scent) return mat;   // a material shared by several meshes gets it once
  mat.userData.scent = sc;
  const prev = mat.onBeforeCompile, key = mat.customProgramCacheKey ? mat.customProgramCacheKey() : '';
  mat.onBeforeCompile = (sh, r) => {
    if (prev) prev(sh, r);
    sh.uniforms.sPts = { value: sc.pts }; sh.uniforms.sK = sc.k; sh.uniforms.sCol = sc.col;
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vSW;')
      .replace('#include <project_vertex>', '#include <project_vertex>\nvSW = (modelMatrix * vec4(transformed, 1.0)).xyz;');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
      varying vec3 vSW; uniform vec4 sPts[${sc.n}]; uniform float sK; uniform vec3 sCol;
      float scentAt(vec3 p){ float g = 0.0; for (int i = 0; i < ${sc.n}; i++) { vec4 q = sPts[i]; vec3 d = p - q.xyz; g += exp(-dot(d, d) / (q.w * q.w)); } return g; }`)
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
      if (sK > 0.0) { float g = scentAt(vSW); float n = 0.75 + 0.25 * sin(vSW.x * 3.1 + vSW.z * 2.3) * sin(vSW.y * 2.7);
        totalEmissiveRadiance += sCol * clamp(g * n, 0.0, 1.6) * sK; }`);
  };
  mat.customProgramCacheKey = () => key + '|' + tag;
  mat.needsUpdate = true;
  return mat;
}
// put the cat's glands in: cheeks (both sides), chin and forehead, in head-bone space so they follow the head
export function addGlands(cat, sc) {
  const nose = new THREE.Vector3().fromArray(cat.faceInfo.nose);
  cat.root.updateMatrixWorld(true);
  const toHead = (p) => cat.head.worldToLocal(cat.root.localToWorld(p.clone()));
  cat.glands = {
    cheekL: { p: toHead(new THREE.Vector3(nose.x - 3.4, nose.y - 1.2, 2.9)), r: 1.6 },
    cheekR: { p: toHead(new THREE.Vector3(nose.x - 3.4, nose.y - 1.2, -2.9)), r: 1.6 },
    chin: { p: toHead(new THREE.Vector3(nose.x - 1.6, nose.y - 3.0, 0)), r: 1.3 },
    forehead: { p: toHead(new THREE.Vector3(nose.x - 4.6, nose.y + 3.3, 0)), r: 1.9 },
  };
  [cat.R.body.material, ...(cat.fur ? cat.fur.shells.map((m) => m.material) : [])].forEach((m) => addScentGlow(m, sc, 'glands'));
  cat.scent = sc;
  return cat;
}
// each frame: move the gland points to where the head is; k = { cheek, chin, forehead } brightness 0..1
const _w = new THREE.Vector3();
export function setGlands(cat, k = {}) {
  const G = cat.glands, P = cat.scent.pts; cat.head.updateMatrixWorld(true);   // 4 points: two cheeks, chin, forehead
  const put = (i, g, on) => { cat.head.localToWorld(_w.copy(g.p)); P[i].set(_w.x, on > 0.01 ? _w.y : -1e5, _w.z, g.r * (0.4 + 0.6 * on)); };
  put(0, G.cheekL, k.cheek ?? 0); put(1, G.cheekR, k.cheek ?? 0); put(2, G.chin, k.chin ?? 0); put(3, G.forehead, k.forehead ?? 0);
  cat.scent.k.value = Math.max(k.cheek ?? 0, k.chin ?? 0, k.forehead ?? 0) > 0 ? (k.k ?? 1.6) : 0;
}
// a gland point in world space (for labels)
export function glandAt(cat, name) { cat.head.updateMatrixWorld(true); return cat.head.localToWorld(cat.glands[name].p.clone()); }
