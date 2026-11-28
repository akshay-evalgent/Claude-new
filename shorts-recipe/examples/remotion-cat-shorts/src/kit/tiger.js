// Repaint the rigged cat as a tiger: a deep orange coat with black stripes. The stripes are computed in the shader from
// each vertex's rest position, so they wrap the body like a real coat (bands across the body, rings on the legs and tail).
import * as THREE from 'three';
import { recolorCat } from './kit.js';

const STRIPES = `
  float tH(vec3 p){ return fract(sin(dot(p, vec3(127.1, 311.7, 74.7))) * 43758.5453); }
  float tN(vec3 p){ vec3 i = floor(p), f = fract(p); f = f*f*(3.0-2.0*f);
    return mix(mix(mix(tH(i), tH(i+vec3(1,0,0)), f.x), mix(tH(i+vec3(0,1,0)), tH(i+vec3(1,1,0)), f.x), f.y),
               mix(mix(tH(i+vec3(0,0,1)), tH(i+vec3(1,0,1)), f.x), mix(tH(i+vec3(0,1,1)), tH(i+vec3(1,1,1)), f.x), f.y), f.z); }
  float tigerStripe(vec3 p){
    float w = 0.9 * tN(p * 2.0) + 0.35 * tN(p * 6.1 + 7.0);
    float a = sin(p.x * 21.0 + w * 2.6 + abs(p.z) * 3.0 + p.y * 2.0);   // bands across the body
    float legs = smoothstep(0.9, 0.2, p.y);                          // low down: rings around the legs
    float b = sin(p.y * 15.0 + w * 1.6);
    float s = mix(a, b, legs * 0.85);
    float thin = 0.68 + 0.2 * tN(p * 3.7 + 3.0);                     // stripes thin out and break up
    return smoothstep(thin, thin + 0.08, s) * smoothstep(0.25, 0.45, tN(p * 1.7 + 11.0));
  }`;
function inject(mat) {
  const prev = mat.onBeforeCompile;
  mat.onBeforeCompile = (sh, r) => {
    if (prev) prev(sh, r);
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vBP;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvBP = position;');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vBP;\n' + STRIPES)
      .replace('#include <map_fragment>', '#include <map_fragment>\n{ float st = tigerStripe(vBP); float wh = smoothstep(0.55, 0.75, dot(diffuseColor.rgb, vec3(0.33))); diffuseColor.rgb *= mix(1.0, mix(0.06, 0.4, wh), st); }');
  };
  const key = mat.customProgramCacheKey ? mat.customProgramCacheKey() : '';
  mat.customProgramCacheKey = () => key + '|tiger';
  mat.needsUpdate = true;
}
export function tigerize(cat) {
  // ginger -> a deep tiger orange; the white bib and belly stay white
  recolorCat(cat, (r, g, b) => { const l = 0.3 * r + 0.59 * g + 0.11 * b, sat = Math.max(r, g, b) - Math.min(r, g, b);
    const k = Math.min(1, sat * 3); const w = l > 0.55 && sat < 0.14 ? 1 : 0;
    const d = 0.75 + 0.5 * l;                                          // keep the photo's light and shade
    if (w && l > 0.8) return [0.93 * d, 0.74 * d, 0.5 * d];               // the brightest white -> pale cream
    return [0.86 * d, 0.40 * d, 0.07 * d]; });                           // everything else -> tiger orange
  [cat.R.body.material, ...(cat.fur ? cat.fur.shells.map((m) => m.material) : [])].forEach(inject);
  return cat;
}
