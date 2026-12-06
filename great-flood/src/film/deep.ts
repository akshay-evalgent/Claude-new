import * as THREE from "three";
import { NOISE_GLSL } from "./rig";

/** Open water below the surface: a gradient into the abyss, moonlight shafts, marine snow. */
export class Deep {
  scene = new THREE.Scene();
  u = { uTime: { value: 0 }, uDepth: { value: 0 }, uRays: { value: 1 }, uWarm: { value: 0 } };
  constructor() {
    const back = new THREE.Mesh(new THREE.SphereGeometry(500, 48, 32), new THREE.ShaderMaterial({
      uniforms: this.u, side: THREE.BackSide, depthWrite: false,
      vertexShader: /* glsl */ `varying vec3 vD; void main(){ vD = position; gl_Position = (projectionMatrix * viewMatrix * vec4(position + cameraPosition, 1.0)).xyww; }`,
      fragmentShader: /* glsl */ `uniform float uTime, uDepth, uRays, uWarm; varying vec3 vD; ${NOISE_GLSL}
        void main(){
          vec3 d = normalize(vD); float k = uDepth;
          vec3 surfCol = mix(vec3(0.06, 0.24, 0.30), vec3(0.20, 0.30, 0.26), uWarm);
          vec3 top = mix(surfCol, vec3(0.0, 0.012, 0.02), k);
          vec3 mid = mix(mix(vec3(0.008, 0.06, 0.09), vec3(0.03, 0.06, 0.07), uWarm), vec3(0.0, 0.003, 0.006), k);
          vec3 c = d.y > 0.0 ? mix(mid, top, pow(d.y, 0.8)) : mix(mid, vec3(0.0), pow(-d.y, 0.45));
          // the bright, restless window of the surface overhead
          float w = smoothstep(0.55, 0.98, d.y + (fbm(d.xz * 5.0 + uTime * 0.25) - 0.5) * 0.25);
          c += mix(vec3(0.55, 0.9, 1.0), vec3(1.0, 0.8, 0.5), uWarm) * w * 0.6 * pow(1.0 - k, 2.0);
          // shafts, as streaks in angle around the vertical
          float ang = atan(d.z, d.x);
          float sh = fbm(vec2(ang * 5.0 + uTime * 0.05, 1.0)) * fbm(vec2(ang * 13.0 - uTime * 0.08, 4.0));
          c += mix(vec3(0.3, 0.75, 0.9), vec3(1.0, 0.75, 0.45), uWarm) * sh * 0.55 * smoothstep(-0.25, 0.75, d.y) * uRays * pow(1.0 - k, 1.5);
          gl_FragColor = vec4(c, 1.0);
        }`,
    }));
    back.frustumCulled = false; this.scene.add(back);
    const n = 700, pos = new Float32Array(n * 3);
    let s = 4242; const rnd = () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; };
    for (let i = 0; i < n * 3; i++) pos[i] = rnd();
    const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    const snow = new THREE.Points(g, new THREE.ShaderMaterial({
      uniforms: this.u, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      vertexShader: /* glsl */ `uniform float uTime, uDepth; varying float vA;
        void main(){
          vec3 box = vec3(14.0, 22.0, 14.0);
          vec3 p = position * box + vec3(sin(uTime * 0.3 + position.y * 30.0) * 0.3, uTime * 0.12, 0.0);
          p = mod(p - cameraPosition, box) - box * 0.5 + cameraPosition;
          vec4 mv = viewMatrix * vec4(p, 1.0);
          gl_Position = projectionMatrix * mv;
          gl_PointSize = (2.0 + position.x * 5.0) * 9.0 / max(0.5, -mv.z);
          vA = (0.3 + 0.7 * position.z) * smoothstep(0.3, 1.5, -mv.z) * (1.0 - uDepth * 0.75);
        }`,
      fragmentShader: /* glsl */ `varying float vA; void main(){ float d = length(gl_PointCoord - 0.5); float a = smoothstep(0.5, 0.0, d); gl_FragColor = vec4(vec3(0.6, 0.85, 0.95) * a * a * vA * 0.55, 1.0); }`,
    }));
    snow.frustumCulled = false; this.scene.add(snow);
  }
}
