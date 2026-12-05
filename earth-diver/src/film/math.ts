import * as THREE from "three";

export const clamp = (x: number, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const mix = (a: number, b: number, t: number) => a + (b - a) * t;
export const sat = (x: number) => clamp(x, 0, 1);
/** 0..1 progress of x between a and b, clamped. */
export const prog = (x: number, a: number, b: number) => sat((x - a) / (b - a));
export const smooth = (x: number) => { x = sat(x); return x * x * (3 - 2 * x); };
export const smoother = (x: number) => { x = sat(x); return x * x * x * (x * (x * 6 - 15) + 10); };
/** smoothstep over a time window */
export const ss = (x: number, a: number, b: number) => smooth(prog(x, a, b));
export const easeIn = (x: number) => { x = sat(x); return x * x * x; };
export const easeOut = (x: number) => { x = sat(x); return 1 - Math.pow(1 - x, 3); };
export const easeInOut = (x: number) => { x = sat(x); return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; };
export const easeOutBack = (x: number, s = 1.70158) => { x = sat(x); return 1 + (s + 1) * Math.pow(x - 1, 3) + s * Math.pow(x - 1, 2); };
export const easeOutElastic = (x: number) => {
  x = sat(x);
  if (x === 0 || x === 1) return x;
  return Math.pow(2, -9 * x) * Math.sin((x * 8 - 0.75) * ((2 * Math.PI) / 3)) + 1;
};
/** bell: rises a→b, holds, falls c→d */
export const bell = (x: number, a: number, b: number, c: number, d: number) => ss(x, a, b) * (1 - ss(x, c, d));
/** a quick pulse centred on c with half-width w */
export const pulse = (x: number, c: number, w: number) => { const d = (x - c) / w; return Math.exp(-d * d); };

export type Ease = (x: number) => number;
/** Keyframe interpolation: keys are [time, value] pairs sorted by time. */
export function kf(t: number, keys: [number, number][], ease: Ease = smooth): number {
  if (t <= keys[0][0]) return keys[0][1];
  for (let i = 1; i < keys.length; i++) {
    if (t <= keys[i][0]) {
      const [t0, v0] = keys[i - 1];
      const [t1, v1] = keys[i];
      return mix(v0, v1, ease((t - t0) / Math.max(1e-6, t1 - t0)));
    }
  }
  return keys[keys.length - 1][1];
}
export function kf3(t: number, keys: [number, number, number, number][], ease: Ease = smooth, out = new THREE.Vector3()): THREE.Vector3 {
  out.set(
    kf(t, keys.map((k) => [k[0], k[1]] as [number, number]), ease),
    kf(t, keys.map((k) => [k[0], k[2]] as [number, number]), ease),
    kf(t, keys.map((k) => [k[0], k[3]] as [number, number]), ease),
  );
  return out;
}

// ---- deterministic noise (no Math.random at render time: every frame must be a pure function of t) ----
export function hash(n: number): number {
  const s = Math.sin(n * 127.1 + 311.7) * 43758.5453123;
  return s - Math.floor(s);
}
export function rng(seed: number) {
  let s = seed >>> 0;
  return () => {
    s = (s + 0x6d2b79f5) >>> 0;
    let t = s;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
/** smooth 1D value noise, range -1..1 */
export function noise1(x: number, seed = 0): number {
  const i = Math.floor(x);
  const f = x - i;
  const u = f * f * (3 - 2 * f);
  return mix(hash(i + seed * 57.3), hash(i + 1 + seed * 57.3), u) * 2 - 1;
}
/** two octaves, for organic hand-held drift */
export const drift = (t: number, seed = 0) => noise1(t, seed) * 0.65 + noise1(t * 2.3 + 11.1, seed + 3) * 0.35;

// ---- camera helpers ----
const _m = new THREE.Matrix4();
const _up = new THREE.Vector3(0, 1, 0);
export function aim(cam: THREE.PerspectiveCamera, pos: THREE.Vector3, target: THREE.Vector3, fov: number, roll = 0) {
  cam.position.copy(pos);
  cam.up.set(0, 1, 0);
  _m.lookAt(pos, target, _up);
  cam.quaternion.setFromRotationMatrix(_m);
  if (roll) cam.rotateZ(roll);
  if (cam.fov !== fov) { cam.fov = fov; }
  cam.updateProjectionMatrix();
  cam.updateMatrixWorld(true);
}
/** subtle operator breathing / hand-held energy, added on top of a move */
export function handheld(pos: THREE.Vector3, target: THREE.Vector3, t: number, amp: number, speed = 0.5, seed = 0) {
  pos.x += drift(t * speed, seed) * amp;
  pos.y += drift(t * speed, seed + 1) * amp * 0.7;
  target.x += drift(t * speed * 1.3, seed + 2) * amp * 0.6;
  target.y += drift(t * speed * 1.3, seed + 4) * amp * 0.6;
}
export const v3 = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
export function lerp3(a: THREE.Vector3, b: THREE.Vector3, t: number, out = new THREE.Vector3()) {
  return out.copy(a).lerp(b, t);
}
export function catmull(points: THREE.Vector3[], u: number, out = new THREE.Vector3()): THREE.Vector3 {
  const n = points.length - 1;
  const x = sat(u) * n;
  const i = Math.min(n - 1, Math.floor(x));
  const f = x - i;
  const p0 = points[Math.max(0, i - 1)], p1 = points[i], p2 = points[i + 1], p3 = points[Math.min(n, i + 2)];
  const f2 = f * f, f3 = f2 * f;
  const c = (a: number, b: number, cc: number, d: number) =>
    0.5 * (2 * b + (-a + cc) * f + (2 * a - 5 * b + 4 * cc - d) * f2 + (-a + 3 * b - 3 * cc + d) * f3);
  return out.set(c(p0.x, p1.x, p2.x, p3.x), c(p0.y, p1.y, p2.y, p3.y), c(p0.z, p1.z, p2.z, p3.z));
}
export const col = (hex: number | string) => new THREE.Color(hex as any);
export const TAU = Math.PI * 2;
