// Camera moves in the style of fast vertical explainers: every shot moves, most start fast and settle (expo ease-out),
// whips and crash-zooms link the shots, and a little handheld noise keeps locked-off moments alive.
import * as THREE from 'three';
import { E, V, clamp, noise3 } from '../kit/kit.js';

const EASE = { lin: (x) => x, io: E.io, out: E.out, expo: E.expo, quart: E.quart, sine: E.sine, in: E.in,
  // fast start, long glide (the signature move): mostly expo-out with a soft landing
  zoom: (x) => 1 - Math.pow(1 - x, 5), whip: (x) => (x < 0.5 ? 16 * x ** 5 : 1 - Math.pow(-2 * x + 2, 5) / 2) };
export const ease = (name) => (typeof name === 'function' ? name : EASE[name] || E.io);

// keyframes: [[u, { pos, target, fov, roll, focus, range, bokeh }, easeIntoThisKey], ...]
export function keys(list, { shake = 0, shakeF = 0.6, seed = 1 } = {}) {
  return (u) => {
    let i = 0; while (i < list.length - 1 && u > list[i + 1][0]) i++;
    const [ua, A] = list[i]; const [ub, B, en] = list[Math.min(i + 1, list.length - 1)];
    const k = ub > ua ? ease(en || 'io')(clamp((u - ua) / (ub - ua))) : 1;
    const L = (x, y) => (x === undefined ? y : y === undefined ? x : x + (y - x) * k);
    const R = (x) => (typeof x === 'function' ? x() : x);   // a key's pos/target may be a function (points found when the assets load)
    const pos = R(A.pos).clone().lerp(R(B.pos), k), target = R(A.target).clone().lerp(R(B.target), k);
    if (shake) { const s = shake; pos.x += s * noise3(u * shakeF, seed, 1); pos.y += s * noise3(u * shakeF, seed, 5); target.x += 0.6 * s * noise3(u * shakeF, seed, 9); target.y += 0.6 * s * noise3(u * shakeF, seed, 13); }
    return { pos, target, fov: L(A.fov ?? 40, B.fov ?? A.fov ?? 40), roll: L(A.roll ?? 0, B.roll ?? A.roll ?? 0), focus: A.focus === undefined && B.focus === undefined ? undefined : L(A.focus, B.focus), range: L(A.range, B.range), bokeh: L(A.bokeh, B.bokeh), near: A.near, far: A.far };
  };
}
// orbit around a centre: angle (deg) and height and radius all keyed by u in [0, dur]
export function orbit({ c, r0, r1 = r0, a0, a1, h0, h1 = h0, fov0 = 40, fov1 = fov0, dur, en = 'zoom', tgt = null, shake = 0, roll0 = 0, roll1 = roll0, focusOff = 0 }) {
  return (u) => {
    const k = ease(en)(clamp(u / dur)); const a = THREE.MathUtils.degToRad(a0 + (a1 - a0) * k), r = r0 + (r1 - r0) * k, h = h0 + (h1 - h0) * k;
    const pos = V(c.x + r * Math.sin(a), c.y + h, c.z + r * Math.cos(a));
    if (shake) { pos.x += shake * noise3(u * 0.7, 2, 1); pos.y += shake * noise3(u * 0.7, 2, 4); }
    const target = (tgt ? tgt(u, k) : c).clone();
    return { pos, target, fov: fov0 + (fov1 - fov0) * k, roll: THREE.MathUtils.degToRad(roll0 + (roll1 - roll0) * k), focus: pos.distanceTo(target) + focusOff };
  };
}
// wrap a camera with a whip at the start (arriving) and/or the end (leaving): the view swings fast sideways and blurs
export function whip(cam, { inDur = 0, inAng = 0, outDur = 0, outAng = 0, dur = 2, axis = 'y', push = 0 } = {}) {
  return (u, t) => {
    const c = cam(u, t); let ang = 0, dz = 0;
    if (inDur && u < inDur) { const k = 1 - u / inDur; ang += inAng * k * k * k; dz += push * k * k; }
    if (outDur && u > dur - outDur) { const k = (u - (dur - outDur)) / outDur; ang += outAng * k * k * k; dz -= push * k * k; }
    if (ang || dz) {
      const dir = c.target.clone().sub(c.pos); const len = dir.length(); dir.normalize();
      const up = V(0, 1, 0); const side = new THREE.Vector3().crossVectors(dir, up).normalize();
      const ax = axis === 'y' ? up : side;
      dir.applyAxisAngle(ax, THREE.MathUtils.degToRad(ang));
      const pos = c.pos.clone().addScaledVector(dir, dz);
      return { ...c, pos, target: pos.clone().addScaledVector(dir, len) };
    }
    return c;
  };
}
