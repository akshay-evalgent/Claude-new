import * as THREE from "three";
import { NOISE_GLSL } from "./rig";

/**
 * A photoreal keyframe staged in 3D.
 * The frame is projected onto a mesh pushed out along each camera ray by its AI depth map, so that from the
 * "rest" camera it is pixel-identical to the still, and any camera move produces true parallax.
 * The shader adds the things a still lacks: rack focus, living water, light shafts, a practical glow.
 */
export const BASE_FOV = 40;
const TAN = Math.tan((BASE_FOV * Math.PI) / 360);
export const ASPECT = 9 / 16;

export type Look = {
  near: number; far: number;          // scene depth range in world units
  focus: number; aperture: number;    // focus plane in depth units (0 far .. 1 near); aperture 0 = everything sharp
  water: number;                      // ripple distortion on the water mask
  sparkle: number;                    // moon glitter on water
  wobble: number;                     // whole-frame underwater refraction
  bob: number;                        // near things ride the swell
  rayPos: [number, number]; ray: number; rayColor: [number, number, number];   // light shafts from a screen point
  glowPos: [number, number]; glow: number; glowR: number; glowColor: [number, number, number];
  exposure: number; tint: [number, number, number];
  skyDrift: number;                   // slow drift in the sky mask (cloud / star shimmer)
  breathPos: [number, number]; breathR: number; breath: number;   // the subject's chest rises and falls
  eyeA: [number, number, number]; eyeB: [number, number, number]; blink: number;   // eyes (u, v, radius); blink 0..1 closes the lids
};
export const defaultLook = (): Look => ({
  near: 4, far: 12, focus: 0.6, aperture: 0, water: 0, sparkle: 0, wobble: 0, bob: 0,
  rayPos: [0.5, 1.1], ray: 0, rayColor: [1, 0.85, 0.6], glowPos: [0.5, 0.5], glow: 0, glowR: 0.2, glowColor: [1, 0.7, 0.35],
  exposure: 1, tint: [1, 1, 1], skyDrift: 0,
  breathPos: [0.5, 0.4], breathR: 0.3, breath: 0, eyeA: [0, 0, 0], eyeB: [0, 0, 0], blink: 0,
});

export type ParticleLook = {
  count: number;                      // 0..MAXP
  vel: [number, number, number];      // drift, world units / s
  size: number; alpha: number; color: [number, number, number];
  twinkle: number; ring: number;      // ring = 1 draws bubbles
  wander: number;
  zNear: number; zFar: number;
};
export const noParticles = (): ParticleLook => ({ count: 0, vel: [0, 0, 0], size: 1, alpha: 0, color: [1, 1, 1], twinkle: 0, ring: 0, wander: 0.3, zNear: 2, zFar: 12 });
const MAXP = 500;

export class StillStage {
  scene = new THREE.Scene();
  mesh: THREE.Mesh; points: THREE.Points;
  u: Record<string, { value: any }>;
  pu: Record<string, { value: any }>;
  constructor() {
    this.u = {
      tImg: { value: null }, tAux: { value: null }, uTime: { value: 0 },
      uNear: { value: 4 }, uFar: { value: 12 }, uTan: { value: TAN }, uAspect: { value: ASPECT },
      uFocus: { value: 0.6 }, uAperture: { value: 0 }, uWater: { value: 0 }, uSparkle: { value: 0 }, uWobble: { value: 0 }, uBob: { value: 0 },
      uRayPos: { value: new THREE.Vector2() }, uRay: { value: 0 }, uRayColor: { value: new THREE.Vector3() },
      uGlowPos: { value: new THREE.Vector2() }, uGlow: { value: 0 }, uGlowR: { value: 0.2 }, uGlowColor: { value: new THREE.Vector3() },
      uExposure: { value: 1 }, uTint: { value: new THREE.Vector3(1, 1, 1) }, uSkyDrift: { value: 0 },
      uBreathPos: { value: new THREE.Vector2() }, uBreathR: { value: 0.3 }, uBreath: { value: 0 },
      uEyeA: { value: new THREE.Vector3() }, uEyeB: { value: new THREE.Vector3() }, uBlink: { value: 0 },
    };
    const geo = new THREE.PlaneGeometry(2, 2, 180, 320);
    this.mesh = new THREE.Mesh(geo, new THREE.ShaderMaterial({
      uniforms: this.u,
      vertexShader: /* glsl */ `
        uniform sampler2D tAux; uniform float uNear, uFar, uTan, uAspect, uTime, uBob;
        varying vec2 vUv; varying float vDepth;
        void main(){
          vUv = uv;
          float d = texture2D(tAux, uv).r;
          vDepth = d;
          float z = 1.0 / mix(1.0 / uFar, 1.0 / uNear, d);
          vec3 p = vec3(position.x * uTan * uAspect, position.y * uTan, -1.0) * z;
          p.y += sin(uTime * 1.25 + position.x * 2.0) * uBob * d * d * 0.05;
          gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0);
        }`,
      fragmentShader: /* glsl */ `
        uniform sampler2D tImg; uniform sampler2D tAux;
        uniform float uTime, uFocus, uAperture, uWater, uSparkle, uWobble, uRay, uGlow, uGlowR, uExposure, uSkyDrift, uAspect;
        uniform vec2 uRayPos, uGlowPos, uBreathPos; uniform vec3 uRayColor, uGlowColor, uTint, uEyeA, uEyeB;
        uniform float uBreathR, uBreath, uBlink;
        varying vec2 vUv; varying float vDepth;
        ${NOISE_GLSL}
        vec3 img(vec2 uv){ return texture2D(tImg, clamp(uv, 0.001, 0.999)).rgb; }
        // a lid closing: the fur above the eye is drawn down over it
        vec2 lid(vec2 uv, vec3 eye){
          vec2 d = (uv - eye.xy) * vec2(uAspect, 1.0) / max(eye.z, 1e-4);
          float f = clamp(1.0 - dot(d, d), 0.0, 1.0);
          return uv + vec2(0.0, eye.z * 1.25 * uBlink * f * f);
        }
        void main(){
          vec3 aux = texture2D(tAux, vUv).rgb;
          vec2 uv = vUv;
          if (uBreath != 0.0) {
            vec2 bd = (uv - uBreathPos) * vec2(uAspect, 1.0);
            uv -= (uv - uBreathPos) * uBreath * exp(-dot(bd, bd) / (uBreathR * uBreathR));
          }
          if (uBlink > 0.0) { uv = lid(uv, uEyeA); uv = lid(uv, uEyeB); }
          // living water: small refraction ripples, finer toward the horizon
          if (uWater > 0.0) {
            float k = mix(240.0, 70.0, aux.r);
            vec2 w = vec2(sin(uv.y * k + uTime * 2.3 + sin(uv.x * 37.0 + uTime * 0.9) * 1.7),
                          sin(uv.y * k * 0.63 - uTime * 1.7 + uv.x * 23.0));
            uv += w * vec2(0.0016, 0.0009) * uWater * aux.g * mix(0.5, 1.4, aux.r);
          }
          if (uSkyDrift > 0.0) uv += (vec2(fbm(uv * 3.0 + uTime * 0.05), fbm(uv * 3.0 - uTime * 0.04 + 7.0)) - 0.5) * 0.006 * uSkyDrift * aux.b;
          if (uWobble > 0.0) uv += vec2(sin(uv.y * 19.0 + uTime * 1.6), sin(uv.x * 15.0 + uTime * 1.3)) * 0.0028 * uWobble;
          // rack focus: blur grows with distance from the focus plane
          vec3 c;
          float coc = clamp(abs(aux.r - uFocus) - 0.06, 0.0, 1.0) * uAperture;
          if (coc > 0.0004) {
            vec3 acc = vec3(0.0); float wsum = 0.0;
            for (int i = 0; i < 16; i++) {
              float a = float(i) * 2.39996; float r = sqrt((float(i) + 0.5) / 16.0);
              vec2 o = vec2(cos(a), sin(a) * uAspect) * r * coc;
              vec3 s = img(uv + o); float wgt = 1.0 + dot(s, vec3(0.5)) * 2.0;       // bright points bloom into bokeh
              acc += s * wgt; wsum += wgt;
            }
            c = acc / wsum;
          } else c = img(uv);
          // moon glitter
          if (uSparkle > 0.0) {
            vec2 g = floor(vUv * vec2(260.0, 460.0) + vec2(0.0, uTime * 0.6));
            float tw = step(0.965, hash21(g + floor(uTime * 7.0) * 0.37));
            c += vec3(0.85, 0.95, 1.0) * tw * aux.g * uSparkle * smoothstep(0.08, 0.4, dot(c, vec3(0.333)));
          }
          // light shafts: march toward the light, gather what is bright, break it into moving streaks
          if (uRay > 0.0) {
            vec2 dir = uRayPos - vUv; float ang = atan(dir.y, dir.x * uAspect);
            vec3 acc = vec3(0.0);
            for (int i = 1; i <= 18; i++) {
              vec3 s = img(vUv + dir * (float(i) / 18.0) * 0.85);
              acc += max(s - 0.55, 0.0) * (1.0 - float(i) / 22.0);
            }
            float streak = 0.55 + 0.9 * fbm(vec2(ang * 9.0, uTime * 0.22)) * fbm(vec2(ang * 23.0 + 4.0, -uTime * 0.15));
            c += acc / 18.0 * uRayColor * uRay * 3.2 * streak;
          }
          if (uGlow > 0.0) {
            vec2 gd = (vUv - uGlowPos) * vec2(uAspect, 1.0);
            c += uGlowColor * uGlow * exp(-dot(gd, gd) / (uGlowR * uGlowR));
          }
          c *= uExposure * uTint;
          gl_FragColor = vec4(c, 1.0);
        }`,
    }));
    this.mesh.frustumCulled = false;
    this.scene.add(this.mesh);

    // atmosphere: motes, mist, marine snow, bubbles — real 3D points, occluded by the depth mesh
    const seeds = new Float32Array(MAXP * 4);
    let s = 1234567;
    const rnd = () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; };
    for (let i = 0; i < MAXP * 4; i++) seeds[i] = rnd();
    const pg = new THREE.BufferGeometry();
    pg.setAttribute("position", new THREE.BufferAttribute(new Float32Array(MAXP * 3), 3));
    pg.setAttribute("aSeed", new THREE.BufferAttribute(seeds, 4));
    this.pu = {
      uTime: { value: 0 }, uVel: { value: new THREE.Vector3() }, uSize: { value: 1 }, uAlpha: { value: 0 }, uColor: { value: new THREE.Vector3(1, 1, 1) },
      uTwinkle: { value: 0 }, uRing: { value: 0 }, uWander: { value: 0.3 }, uZ: { value: new THREE.Vector2(2, 12) }, uTan: { value: TAN }, uAspect: { value: ASPECT },
      uCount: { value: 0 }, uRes: { value: 1920 },
    };
    this.points = new THREE.Points(pg, new THREE.ShaderMaterial({
      uniforms: this.pu, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      vertexShader: /* glsl */ `
        attribute vec4 aSeed;
        uniform float uTime, uSize, uTwinkle, uWander, uTan, uAspect, uCount, uRes; uniform vec3 uVel; uniform vec2 uZ;
        varying float vA;
        void main(){
          float idx = float(gl_VertexID);
          // a box in "frustum space" (x,y in -1.3..1.3, z in uZ), wrapped so drift never empties it
          vec3 q = vec3(aSeed.x, aSeed.y, aSeed.z);
          float zr = uZ.y - uZ.x;
          vec3 box = vec3(2.6, 2.6, zr);
          vec3 p = q * box + uVel * uTime * (0.6 + 0.8 * aSeed.w);
          p.x += sin(uTime * (0.4 + aSeed.w) + aSeed.y * 40.0) * uWander;
          p.y += cos(uTime * (0.3 + aSeed.z) + aSeed.x * 40.0) * uWander * 0.6;
          p = mod(p, box);
          float z = uZ.x + p.z;
          vec3 w = vec3((p.x - 1.3) * uTan * uAspect * z, (p.y - 1.3) * uTan * z, -z);
          vec4 mv = viewMatrix * vec4(w, 1.0);
          gl_Position = projectionMatrix * mv;
          float tw = 1.0 - uTwinkle * (0.5 + 0.5 * sin(uTime * (2.0 + aSeed.w * 5.0) + aSeed.x * 60.0));
          vA = (idx < uCount ? 1.0 : 0.0) * tw * (0.35 + 0.65 * aSeed.w);
          gl_PointSize = uSize * (0.5 + aSeed.z) * uRes / 1920.0 * 28.0 / max(0.4, -mv.z);
        }`,
      fragmentShader: /* glsl */ `
        uniform float uAlpha, uRing; uniform vec3 uColor; varying float vA;
        void main(){
          vec2 p = gl_PointCoord * 2.0 - 1.0; float r = length(p);
          float soft = smoothstep(1.0, 0.0, r); soft *= soft;
          float ring = smoothstep(0.55, 0.85, r) * smoothstep(1.0, 0.88, r) + soft * 0.12 + smoothstep(0.25, 0.0, length(p - vec2(-0.35, -0.35))) * 0.8;
          float a = mix(soft, ring, uRing) * uAlpha * vA;
          gl_FragColor = vec4(uColor * a, a);
        }`,
    }));
    this.points.frustumCulled = false;
    this.scene.add(this.points);
  }

  apply(img: THREE.Texture, aux: THREE.Texture, look: Look, p: ParticleLook, t: number, renderHeight: number) {
    const u = this.u;
    u.tImg.value = img; u.tAux.value = aux; u.uTime.value = t;
    u.uNear.value = look.near; u.uFar.value = look.far; u.uFocus.value = look.focus; u.uAperture.value = look.aperture;
    u.uWater.value = look.water; u.uSparkle.value = look.sparkle; u.uWobble.value = look.wobble; u.uBob.value = look.bob;
    u.uRayPos.value.set(...look.rayPos); u.uRay.value = look.ray; u.uRayColor.value.set(...look.rayColor);
    u.uGlowPos.value.set(...look.glowPos); u.uGlow.value = look.glow; u.uGlowR.value = look.glowR; u.uGlowColor.value.set(...look.glowColor);
    u.uExposure.value = look.exposure; u.uTint.value.set(...look.tint); u.uSkyDrift.value = look.skyDrift;
    u.uBreathPos.value.set(...look.breathPos); u.uBreathR.value = look.breathR; u.uBreath.value = look.breath;
    u.uEyeA.value.set(...look.eyeA); u.uEyeB.value.set(...look.eyeB); u.uBlink.value = look.blink;
    const q = this.pu;
    q.uTime.value = t; q.uVel.value.set(...p.vel); q.uSize.value = p.size; q.uAlpha.value = p.alpha; q.uColor.value.set(...p.color);
    q.uTwinkle.value = p.twinkle; q.uRing.value = p.ring; q.uWander.value = p.wander; q.uZ.value.set(p.zNear, p.zFar);
    q.uCount.value = Math.min(MAXP, p.count); q.uRes.value = renderHeight;
    this.points.visible = p.count > 0 && p.alpha > 0;
  }
}

/** Camera for a still: x/y truck, z dolly (positive = push in), pan/tilt/roll in radians, zoom ≥ 1 hides the frame edge. */
export type Move = { x: number; y: number; z: number; pan: number; tilt: number; roll: number; zoom: number };
export const move = (m: Partial<Move> = {}): Move => ({ x: 0, y: 0, z: 0, pan: 0, tilt: 0, roll: 0, zoom: 1.1, ...m });
export function lerpMove(a: Move, b: Move, k: number): Move {
  const L = (p: number, q: number) => p + (q - p) * k;
  return { x: L(a.x, b.x), y: L(a.y, b.y), z: L(a.z, b.z), pan: L(a.pan, b.pan), tilt: L(a.tilt, b.tilt), roll: L(a.roll, b.roll), zoom: L(a.zoom, b.zoom) };
}
export function applyMove(cam: THREE.PerspectiveCamera, m: Move) {
  cam.position.set(m.x, m.y, -m.z);
  cam.rotation.set(m.tilt, m.pan, m.roll, "YXZ");
  cam.fov = (2 * Math.atan(TAN / m.zoom) * 180) / Math.PI;
  cam.near = 0.05; cam.far = 2000;
  cam.updateProjectionMatrix(); cam.updateMatrixWorld(true);
}
