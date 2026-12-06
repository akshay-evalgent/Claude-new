import * as THREE from "three";
import { LightRig, RIG_PARS, NOISE_GLSL } from "./rig";

/** Big swell components shared by the GPU water and the CPU buoyancy: [dirX, dirZ, wavelength, amplitude, speed] */
const WAVES: [number, number, number, number, number][] = [
  [0.86, 0.5, 23.0, 0.16, 0.55],
  [-0.38, 0.92, 15.0, 0.10, 0.7],
  [0.6, -0.8, 9.5, 0.055, 0.95],
  [-0.9, -0.42, 6.2, 0.03, 1.3],
];
export function waveHeight(x: number, z: number, t: number, swell = 1): number {
  let h = 0;
  for (const [dx, dz, L, a, s] of WAVES) {
    const k = (Math.PI * 2) / L;
    h += a * Math.sin(k * (dx * x + dz * z) + s * t * k * 3.0);
  }
  return h * swell;
}

const SKY_FN = /* glsl */ `
uniform vec3 uZenith; uniform vec3 uHorizon; uniform float uSkyCurve;
uniform vec3 uMoonDir; uniform vec3 uMoonColor; uniform float uMoonSize;
uniform vec3 uSunDir; uniform vec3 uSunColor;
vec3 skyBase(vec3 d){
  float h = clamp(d.y, 0.0, 1.0);
  vec3 c = mix(uHorizon, uZenith, pow(h, uSkyCurve));
  float sd = max(dot(d, uSunDir), 0.0);
  c += uSunColor * (pow(sd, 6.0) * 0.35 + pow(sd, 40.0) * 0.6);
  float md = max(dot(d, uMoonDir), 0.0);
  c += uMoonColor * (pow(md, 24.0) * 0.06 + pow(md, 300.0) * 0.25);
  return c;
}`;

export class Sky {
  mesh: THREE.Mesh;
  u = {
    uTime: { value: 0 },
    uZenith: { value: new THREE.Color(0x02040b) },
    uHorizon: { value: new THREE.Color(0x0b1a2e) },
    uSkyCurve: { value: 0.45 },
    uMoonDir: { value: new THREE.Vector3(0.2, 0.5, -1).normalize() },
    uMoonColor: { value: new THREE.Color(0.8, 0.9, 1.0) },
    uMoonSize: { value: 0.03 },
    uSunDir: { value: new THREE.Vector3(0, -1, 0) },
    uSunColor: { value: new THREE.Color(0, 0, 0) },
    uStars: { value: 1 },
    uClouds: { value: 0.3 },
    uCloudColor: { value: new THREE.Color(0.2, 0.26, 0.4) },
    uAurora: { value: 0 },
  };
  constructor() {
    this.mesh = new THREE.Mesh(
      new THREE.SphereGeometry(900, 48, 32),
      new THREE.ShaderMaterial({
        uniforms: this.u, side: THREE.BackSide, depthWrite: false, fog: false,
        vertexShader: /* glsl */ `varying vec3 vDir; void main(){ vDir = position; vec4 p = projectionMatrix * viewMatrix * vec4(position + cameraPosition, 1.0); gl_Position = p.xyww; }`,
        fragmentShader: /* glsl */ `
          uniform float uTime; uniform float uStars; uniform float uClouds; uniform vec3 uCloudColor; uniform float uAurora;
          ${SKY_FN}
          ${NOISE_GLSL}
          varying vec3 vDir;
          void main(){
            vec3 d = normalize(vDir);
            vec3 c = skyBase(d);
            // stars: jittered points in a 3D grid on the unit sphere
            float st = 0.0;
            for (int i = 0; i < 2; i++) {
              float sc = i == 0 ? 90.0 : 170.0;
              vec3 p = d * sc; vec3 ip = floor(p); vec3 fp = fract(p) - 0.5;
              float r = hash31(ip + float(i) * 7.0);
              vec3 off = (vec3(hash31(ip + 1.3), hash31(ip + 2.7), hash31(ip + 4.1)) - 0.5) * 0.6;
              float tw = 0.7 + 0.3 * sin(uTime * (1.0 + r * 3.0) + r * 40.0);
              st += step(0.93, r) * smoothstep(0.16, 0.0, length(fp - off)) * tw * (i == 0 ? 1.4 : 0.7) * (0.4 + r);
            }
            c += vec3(0.8, 0.9, 1.0) * st * uStars * smoothstep(0.02, 0.25, d.y);
            // moon disc
            float md = dot(d, uMoonDir);
            float disc = smoothstep(cos(uMoonSize), cos(uMoonSize * 0.85), md);
            c += uMoonColor * disc * 2.2;
            // sun disc
            float sd = dot(d, uSunDir);
            c += uSunColor * smoothstep(cos(0.035), cos(0.028), sd) * 6.0;
            // thin high cloud
            vec2 cp = d.xz / (abs(d.y) + 0.22);
            float cl = fbm(cp * 1.4 + vec2(uTime * 0.012, 0.0));
            cl = smoothstep(0.45, 0.85, cl) * smoothstep(0.0, 0.2, d.y);
            c = mix(c, c + uCloudColor, cl * uClouds);
            // soft aurora veil (used sparingly)
            float au = fbm(vec2(d.x * 3.0 + uTime * 0.03, d.z * 3.0)) * smoothstep(0.1, 0.5, d.y) * smoothstep(0.9, 0.5, d.y);
            c += vec3(0.1, 0.5, 0.4) * au * uAurora;
            gl_FragColor = vec4(c, 1.0);
          }`,
      }),
    );
    this.mesh.frustumCulled = false;
    this.mesh.renderOrder = -10;
  }
}

export const MAX_RIPPLES = 8;

export class Water {
  mesh: THREE.Mesh;
  u: Record<string, { value: any }>;
  constructor(rig: LightRig, sky: Sky) {
    this.u = {
      uTime: rig.u.uTime,
      uFogColor: rig.u.uFogColor, uFogDensity: rig.u.uFogDensity,
      uPointPos: rig.u.uPointPos, uPointColor: rig.u.uPointColor, uPointRange: rig.u.uPointRange,
      uZenith: sky.u.uZenith, uHorizon: sky.u.uHorizon, uSkyCurve: sky.u.uSkyCurve,
      uMoonDir: sky.u.uMoonDir, uMoonColor: sky.u.uMoonColor, uMoonSize: sky.u.uMoonSize,
      uSunDir: sky.u.uSunDir, uSunColor: sky.u.uSunColor,
      uDeep: { value: new THREE.Color(0x010409) },
      uScatter: { value: new THREE.Color(0x06323a) },
      uSwell: { value: 1 },
      uChop: { value: 1 },
      uGlitter: { value: 1 },
      uWaterFog: { value: 0.012 },
      uRip: { value: Array.from({ length: MAX_RIPPLES }, () => new THREE.Vector4(0, 0, -100, 0)) },
      uShoreR: { value: 0 }, // radius of land around the origin (foam line), 0 = none
    };
    const geo = new THREE.PlaneGeometry(1600, 1600, 220, 220);
    geo.rotateX(-Math.PI / 2);
    // concentrate vertices near the centre where the action is
    const p = geo.attributes.position;
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i), z = p.getZ(i);
      const r = Math.max(Math.abs(x), Math.abs(z)) / 800;
      const k = Math.pow(r, 2.4) * 800 / Math.max(1e-5, r * 800);
      p.setX(i, x * k); p.setZ(i, z * k);
    }
    const waveDecl = WAVES.map(([dx, dz, L, a, s], i) =>
      `W(vec2(${dx.toFixed(3)}, ${dz.toFixed(3)}), ${L.toFixed(2)}, ${a.toFixed(4)}, ${s.toFixed(3)});`).join("\n");
    this.mesh = new THREE.Mesh(geo, new THREE.ShaderMaterial({
      uniforms: this.u,
      vertexShader: /* glsl */ `
        uniform float uTime; uniform float uSwell;
        varying vec3 vWorld;
        void main(){
          vec3 p = position;
          float h = 0.0;
          #define W(d, L, a, s) { float k = 6.2831853 / L; h += a * sin(k * dot(d, p.xz) + s * uTime * k * 3.0); }
          ${waveDecl}
          float far = smoothstep(500.0, 150.0, length(p.xz));
          p.y += h * uSwell * far;
          vWorld = p;
          gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0);
        }`,
      fragmentShader: /* glsl */ `
        uniform float uTime; uniform float uSwell; uniform float uChop; uniform float uGlitter; uniform float uWaterFog;
        uniform vec3 uDeep; uniform vec3 uScatter; uniform vec3 uFogColor; uniform float uFogDensity;
        uniform vec3 uPointPos; uniform vec3 uPointColor; uniform float uPointRange;
        uniform vec4 uRip[${MAX_RIPPLES}]; uniform float uShoreR;
        ${SKY_FN}
        ${NOISE_GLSL}
        varying vec3 vWorld;
        void main(){
          vec2 xz = vWorld.xz;
          float dist = length(cameraPosition - vWorld);
          // analytic slope of the swell
          vec2 g = vec2(0.0); float h = 0.0;
          #define W(d, L, a, s) { float k = 6.2831853 / L; float ph = k * dot(d, xz) + s * uTime * k * 3.0; h += a * sin(ph); g += d * (a * k * cos(ph)); }
          ${waveDecl}
          g *= uSwell; h *= uSwell;
          // chop: small directional ripples, faded with distance so they never alias
          float fade = 1.0 / (1.0 + dist * 0.05);
          vec2 cg = vec2(0.0);
          #define C(d, L, a, s) { float k = 6.2831853 / L; float ph = k * dot(d, xz) + s * uTime; cg += d * (a * k * cos(ph + 2.0 * sin(ph * 0.37))); }
          C(vec2(0.95, 0.31), 2.9, 0.022, 2.1)
          C(vec2(-0.52, 0.85), 1.9, 0.016, 2.6)
          C(vec2(0.2, -0.98), 1.3, 0.011, 3.1)
          C(vec2(-0.83, -0.56), 0.83, 0.007, 3.8)
          C(vec2(0.71, 0.70), 0.52, 0.0045, 4.6)
          C(vec2(-0.26, 0.97), 0.34, 0.003, 5.5)
          g += cg * uChop * fade;
          // interactive ripple rings
          float foam = 0.0;
          for (int i = 0; i < ${MAX_RIPPLES}; i++) {
            vec4 r = uRip[i];
            float age = uTime - r.z;
            if (age > 0.0 && age < 9.0 && r.w > 0.0) {
              vec2 dv = xz - r.xy; float d = length(dv) + 1e-4;
              float rad = age * 1.5 + 0.15;
              float env = exp(-pow((d - rad) / (0.5 + age * 0.22), 2.0)) * exp(-age * 0.55) * r.w;
              float ph = (d - rad) * 7.0;
              g += (dv / d) * cos(ph) * env * 0.5;
              foam += env * smoothstep(0.5, 1.0, sin(ph)) * smoothstep(1.5, 0.0, age) * 0.6;
            }
          }
          vec3 N = normalize(vec3(-g.x, 1.0, -g.y));
          vec3 V = normalize(cameraPosition - vWorld);
          float NdV = max(dot(N, V), 0.0);
          float fres = 0.025 + 0.975 * pow(1.0 - NdV, 5.0);
          vec3 R = reflect(-V, N); R.y = abs(R.y);
          vec3 refl = skyBase(R);
          // glitter path under the moon / sun
          float mg = max(dot(R, uMoonDir), 0.0);
          refl += uMoonColor * (pow(mg, 900.0) * 14.0 + pow(mg, 120.0) * 0.5) * uGlitter;
          float sg = max(dot(R, uSunDir), 0.0);
          refl += uSunColor * (pow(sg, 700.0) * 22.0 + pow(sg, 60.0) * 0.9) * uGlitter;
          // body colour: black deep water with a little light scattered through the wave crests
          vec3 body = uDeep + uScatter * (smoothstep(-0.15, 0.35, h) * 0.6 + 0.15) * (0.4 + 0.6 * NdV);
          vec3 c = mix(body, refl, fres);
          // warm local glow reflected in the water (mud, sky-hole)
          vec3 L = uPointPos - vWorld; float dl = length(L);
          c += uPointColor * (0.08 + 0.5 * pow(max(dot(R, L / dl), 0.0), 30.0)) / (1.0 + pow(dl / uPointRange, 2.0) * 4.0);
          c += vec3(0.75, 0.85, 0.9) * foam * (0.25 + length(uMoonColor + uSunColor) * 0.25);
          // shore foam around an island at the origin
          if (uShoreR > 0.0) {
            float sd = length(xz) - uShoreR;
            float lap = sin(sd * 2.2 - uTime * 1.4 + vnoise(xz * 0.7) * 5.0);
            float sf = smoothstep(2.4, 0.0, sd) * (0.35 + 0.65 * smoothstep(0.2, 0.9, lap) * vnoise(xz * 2.3 + uTime * 0.2));
            c = mix(c, vec3(0.85, 0.93, 0.95) * (0.3 + length(uSunColor + uMoonColor) * 0.4), clamp(sf, 0.0, 1.0) * 0.8);
            c = mix(c, c + uScatter * 2.0, smoothstep(14.0, 0.0, sd) * 0.5);
          }
          // the horizon dissolves: distance fog toward the sky's horizon colour
          float fog = 1.0 - exp(-pow(uWaterFog * dist, 1.6));
          c = mix(c, skyBase(normalize(vec3(-V.x, 0.015, -V.z))), clamp(fog, 0.0, 1.0));
          gl_FragColor = vec4(c, 1.0);
        }`,
    }));
    this.mesh.frustumCulled = false;
  }
  /** Register up to MAX_RIPPLES rings: [x, z, startTime, strength] */
  setRipples(list: [number, number, number, number][]) {
    const arr = this.u.uRip.value as THREE.Vector4[];
    for (let i = 0; i < MAX_RIPPLES; i++) {
      if (i < list.length) arr[i].set(...list[i]); else arr[i].set(0, 0, -100, 0);
    }
  }
}
