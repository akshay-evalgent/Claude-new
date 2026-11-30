/**
 * BUILD-02 "How to make ice in the desert" (yakhchal) — 2.5D explainer in the same engine as BUILD-01.
 */
import React from 'react';
import * as THREE from 'three';
import {AbsoluteFill, Audio, Sequence, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import timing from './yakhchal-timing.json';
import {Stage, Cam} from '../three/Stage';
import {GEO, V3, basic, mat, rbox} from '../three/core';
import {clamp, ease, kf, lerp, pop, prog, rand} from '../lib/anim';
import {Billboard, Expr, Icon, Pose2, heroTex, iconTex, signTex} from './Sprites';

const W = 1080;
const H = 1920;
export const YAKH_DURATION = Math.ceil((timing.duration + 1.8) * 30) / 30;
const L = timing.lineStarts as number[];
type Word = {w: string; line: number; start: number; end: number};
const WORDS = timing.words as Word[];
const norm = (s: string) => s.toLowerCase().replace(/[^a-z0-9]/g, '');
const at = (word: string, after = 0) => WORDS.find((w) => norm(w.w) === norm(word) && w.start >= after)?.start ?? after;
const T = {
  july: at('july'),
  pour: at('pour'),
  sky: at('sky'),
  freezes: at('freezes'),
  melts: at('melts'),
  wall: at('wall'),
  shade: at('shade'),
  cut: at('cut', L[3]),
  drag: at('drag'),
  pit: at('pit', L[3]),
  dome: at('dome'),
  five: at('five-story'),
  hot: at('hot', L[4]),
  cold: at('cold', L[4]),
  cracks: at('cracks'),
  sand: at('sand', L[5]),
  clay: at('clay'),
  lime: at('lime'),
  ash: at('ash'),
  goat: at('goat'),
  egg: at('egg'),
  sarooj: at('sarooj'),
  meters: at('meters'),
  tunnel: at('tunnel'),
  mountains: at('mountains'),
  qanat: at('qanat'),
  mistake: at('mistake'),
  runs: at('runs'),
  night2: at('night', L[7]),
  straw: at('straw'),
  noodles: at('noodles'),
  congrats: at('congratulations'),
};

// ---------------------------------------------------------------- textures
const tcache = new Map<string, THREE.Texture>();
const ctex = (key: string, w: number, h: number, draw: (c: CanvasRenderingContext2D) => void, rep?: number) => {
  let t = tcache.get(key);
  if (t) return t;
  const el = document.createElement('canvas');
  el.width = w;
  el.height = h;
  draw(el.getContext('2d')!);
  t = new THREE.CanvasTexture(el);
  t.colorSpace = THREE.SRGBColorSpace;
  if (rep) {
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.repeat.set(rep, rep);
  }
  tcache.set(key, t);
  return t;
};
type SkyK = 'day' | 'night' | 'dawn' | 'gold';
const skyTex = (k: SkyK) =>
  ctex(`dsky-${k}`, 64, 512, (c) => {
    const s = {day: ['#6fb3e8', '#cfe6f2', '#f7ead2'], night: ['#040816', '#0c1a3c', '#1f2f5a'], dawn: ['#3a4f8f', '#f3a27a', '#ffd9a0'], gold: ['#4a7fc0', '#f5c98a', '#ffb066']}[k];
    const g = c.createLinearGradient(0, 0, 0, 512);
    g.addColorStop(0, s[0]);
    g.addColorStop(0.62, s[1]);
    g.addColorStop(1, s[2]);
    c.fillStyle = g;
    c.fillRect(0, 0, 64, 512);
  });
const sandTex = () =>
  ctex(
    'sand',
    256,
    256,
    (c) => {
      c.fillStyle = '#e6c38e';
      c.fillRect(0, 0, 256, 256);
      for (let i = 0; i < 40; i++) {
        c.strokeStyle = `rgba(170,120,70,${0.08 + rand(i) * 0.08})`;
        c.lineWidth = 2;
        c.beginPath();
        const y = rand(i * 3) * 256;
        c.moveTo(0, y);
        c.bezierCurveTo(80, y - 6, 170, y + 6, 256, y);
        c.stroke();
      }
      for (let i = 0; i < 900; i++) {
        c.fillStyle = `rgba(120,80,40,${rand(i * 7) * 0.12})`;
        c.fillRect(rand(i * 5) * 256, rand(i * 11) * 256, 2, 2);
      }
    },
    26,
  );
const brickTex = () =>
  ctex(
    'mudbrick',
    256,
    256,
    (c) => {
      c.fillStyle = '#d9cbb8';
      c.fillRect(0, 0, 256, 256);
      for (let r = 0; r < 8; r++)
        for (let k = 0; k < 4; k++) {
          c.fillStyle = `rgb(${236 + rand(r * 9 + k) * 19},${226 + rand(r * 3 + k) * 20},${208 + rand(r * 5 + k) * 20})`;
          c.fillRect(k * 64 + (r % 2) * 32 + 3, r * 32 + 3, 58, 26);
        }
    },
    4,
  );
const glowTex = () =>
  ctex('dglow', 64, 64, (c) => {
    const g = c.createRadialGradient(32, 32, 0, 32, 32, 32);
    g.addColorStop(0, 'rgba(255,255,255,1)');
    g.addColorStop(1, 'rgba(255,255,255,0)');
    c.fillStyle = g;
    c.fillRect(0, 0, 64, 64);
  });

const mix = (a: string, b: string, p: number) => '#' + new THREE.Color(a).lerp(new THREE.Color(b), clamp(p)).getHexString();

// ---------------------------------------------------------------- layout
const D: V3 = [-3.2, 0, -1.5]; // pit + dome centre
const PIT_R = 1.5;
const PIT_D = 2.6;
const POOL = {x0: 0.8, x1: 6.0, z0: 1.8, z1: 3.6};
const RINGS = 10;
const ringGeo = (() => {
  const cache = new Map<string, THREE.LatheGeometry>();
  return (i: number, cut: boolean) => {
    const k = `${i}-${cut}`;
    let g = cache.get(k);
    if (!g) {
      const h = 0.56;
      const y0 = i * h;
      const ro = 2.7 * (1 - (i / RINGS) * 0.84);
      const ro1 = 2.7 * (1 - ((i + 1) / RINGS) * 0.84) + 0.1;
      const th = 0.85 * (1 - i / RINGS) + 0.2;
      const pts = [new THREE.Vector2(ro - th, y0), new THREE.Vector2(ro, y0), new THREE.Vector2(ro1, y0 + h), new THREE.Vector2(ro1 - th * 0.9, y0 + h), new THREE.Vector2(ro - th, y0)];
      g = cut ? new THREE.LatheGeometry(pts, 48, Math.PI / 2, Math.PI) : new THREE.LatheGeometry(pts, 48);
      cache.set(k, g);
    }
    return g;
  };
})();
const PIT_WALL = new THREE.CylinderGeometry(PIT_R, PIT_R, PIT_D, 40, 1, true);
const DITCH = new THREE.RingGeometry(PIT_R - 0.38, PIT_R - 0.08, 40);
const SHAFT = new THREE.TorusGeometry(0.42, 0.18, 8, 20);
const groundGeo = (() => {
  const s = new THREE.Shape();
  s.moveTo(-70, -70);
  s.lineTo(70, -70);
  s.lineTo(70, 70);
  s.lineTo(-70, 70);
  s.lineTo(-70, -70);
  const hole = new THREE.Path();
  hole.absarc(D[0], -D[2], PIT_R, 0, Math.PI * 2, true);
  s.holes.push(hole);
  const g = new THREE.ShapeGeometry(s, 48);
  const uv = g.attributes.uv;
  for (let i = 0; i < uv.count; i++) uv.setXY(i, (uv.getX(i) + 70) / 140, (uv.getY(i) + 70) / 140);
  return g;
})();
const QANAT: V3[] = Array.from({length: 10}).map((_, i) => {
  const p = i / 9;
  return [lerp(14, 6.4, p), 0, lerp(-34, 3.2, p)];
});
const ICE_SLOTS: V3[] = Array.from({length: 8}).map((_, i) => [lerp(POOL.x0 + 0.6, POOL.x1 - 0.6, (i % 4) / 3), 0.18, i < 4 ? 2.3 : 3.1]);
const PIT_SLOTS: V3[] = Array.from({length: 8}).map((_, i) => [D[0] + ((i % 3) - 1) * 0.62, -PIT_D + 0.2 + Math.floor(i / 3) * 0.38, D[2] + ((Math.floor(i / 3) % 2) - 0.5) * 0.5]);

// ---------------------------------------------------------------- camera
type Key = {t: number; pos: V3; tgt: V3};
const KEYS: Key[] = [
  {t: 0, pos: [-3, 10, 20], tgt: [2, 1, 0]},
  {t: 2.6, pos: [3.8, 1.7, 8.0], tgt: [3.3, 1.0, 3.6]},
  {t: L[1] + 0.8, pos: [3.4, 4.2, 9.2], tgt: [3.4, 0.3, 2.6]},
  {t: L[2] + 0.8, pos: [9.0, 3.2, 8.0], tgt: [3.4, 1.0, 2.2]},
  {t: L[3] + 0.8, pos: [1.6, 4.6, 8.0], tgt: [-0.9, 0.0, 0.8]},
  {t: T.dome + 0.5, pos: [2.2, 4.0, 11.5], tgt: [-2.6, 2.4, -1.2]},
  {t: T.hot + 0.3, pos: [-3.2, 3.0, 8.2], tgt: [-3.2, 1.0, -1.5]},
  {t: L[5] + 0.7, pos: [0.6, 2.0, 7.4], tgt: [-0.6, 1.1, 2.0]},
  {t: T.sarooj + 0.2, pos: [-0.8, 3.4, 9.6], tgt: [-3.0, 2.0, -1.4]},
  {t: L[6] + 1.0, pos: [10, 15, 17], tgt: [6, 0, -9]},
  {t: L[7] + 0.8, pos: [-3.2, 6.2, 2.2], tgt: [-3.2, -2.2, -1.5]},
  {t: L[8] + 0.6, pos: [0.4, 2.2, 8.4], tgt: [-1.0, 1.5, 1.4]},
];
const camAt = (t: number): Cam => {
  let i = KEYS.findIndex((k) => k.t > t);
  if (i < 0) {
    const s = t - KEYS[KEYS.length - 1].t;
    const a = 0.22 - s * 0.025;
    const r = 9.5 + s * 0.3;
    return {pos: [-1.4 + Math.sin(a) * r, 2.6 + s * 0.15, 0.4 + Math.cos(a) * r], target: [-1.3, 1.9, 0.6], fov: 40};
  }
  if (i === 0) i = 1;
  const a = KEYS[i - 1];
  const b = KEYS[i];
  const dur = Math.min(b.t - a.t, 1.7);
  const p = ease('inOut', clamp((t - (b.t - dur)) / dur));
  const drift = Math.sin(t * 0.35) * 0.16;
  return {
    pos: [lerp(a.pos[0], b.pos[0], p) + drift, lerp(a.pos[1], b.pos[1], p), lerp(a.pos[2], b.pos[2], p) + drift * 0.5],
    target: [lerp(a.tgt[0], b.tgt[0], p), lerp(a.tgt[1], b.tgt[1], p), lerp(a.tgt[2], b.tgt[2], p)],
    fov: 40,
  };
};

// ---------------------------------------------------------------- time of day
const daylight = (t: number) => {
  const night = Math.max(kf(t, [[L[1] + 0.2, 0], [L[1] + 1.4, 1], [L[2] - 0.2, 1], [L[2] + 1.4, 0]]), kf(t, [[L[7] - 0.4, 0], [L[7] + 0.6, 1], [L[8] - 0.2, 1], [L[8] + 1.0, 0]]));
  const dawn = kf(t, [[L[2] - 0.2, 0], [L[2] + 1.0, 1], [L[2] + 3.4, 1], [L[3] + 0.4, 0]]);
  const gold = kf(t, [[L[8] - 0.2, 0], [L[8] + 1.4, 1]]);
  return {night, dawn: dawn * (1 - night), gold: gold * (1 - night)};
};

// ---------------------------------------------------------------- pieces
const Dots: React.FC<{n: number; seed: number; fn: (i: number) => V3 | null; size?: number; color?: string; opacity?: number}> = ({n, seed, fn, size = 0.08, color = '#ffffff', opacity = 0.9}) => (
  <>
    {Array.from({length: n}).map((_, i) => {
      const p = fn(i + seed * 1000);
      if (!p) return null;
      return <mesh key={i} geometry={GEO.sphereLo} material={basic(color, {transparent: true, opacity})} position={p} scale={size * (0.6 + rand(i + seed) * 0.8)} />;
    })}
  </>
);

const Pool: React.FC<{t: number}> = ({t}) => {
  const fill = prog(t, T.pour, T.pour + 1.2);
  const freeze = Math.max(prog(t, T.freezes - 0.2, T.freezes + 1.0) - prog(t, T.melts, T.melts + 1.0), 0);
  const empty = prog(t, T.drag, T.drag + 0.8);
  const rim = mat('#b98a5c', {map: brickTex(), rough: 0.9});
  const cx = (POOL.x0 + POOL.x1) / 2;
  const cz = (POOL.z0 + POOL.z1) / 2;
  const w = POOL.x1 - POOL.x0;
  const d = POOL.z1 - POOL.z0;
  return (
    <group>
      <mesh geometry={GEO.box} material={mat('#a77a4f', {rough: 1})} position={[cx, 0.01, cz]} scale={[w, 0.02, d]} receiveShadow />
      {[[cx, POOL.z0, w + 0.3, 0.15], [cx, POOL.z1, w + 0.3, 0.15]].map(([x, z, sx, sz], i) => (
        <mesh key={i} geometry={GEO.box} material={rim} position={[x, 0.14, z]} scale={[sx, 0.28, sz]} castShadow receiveShadow />
      ))}
      {[POOL.x0, POOL.x1].map((x, i) => (
        <mesh key={`e${i}`} geometry={GEO.box} material={rim} position={[x, 0.14, cz]} scale={[0.15, 0.28, d]} castShadow receiveShadow />
      ))}
      {fill > 0 && empty < 1 && (
        <mesh geometry={GEO.box} material={mat(mix('#3d8fd6', '#e4f5ff', freeze), {rough: 0.15 + freeze * 0.25, metal: 0.05, transparent: true, opacity: 0.92})} position={[cx, 0.04 + 0.1 * fill, cz]} scale={[w - 0.1, 0.2 * fill * (1 - empty), d - 0.1]} receiveShadow />
      )}
      {freeze > 0.6 && t < T.melts && (
        <Dots n={14} seed={5} size={0.06} color="#ffffff" fn={(i) => [POOL.x0 + rand(i) * w, 0.25 + Math.abs(Math.sin(t * 3 + i)) * 0.08, POOL.z0 + rand(i * 3) * d]} />
      )}
    </group>
  );
};

const ShadeWall: React.FC<{t: number}> = ({t}) => {
  const up = prog(t, T.wall, T.wall + 1.4, 'out');
  if (up <= 0) return null;
  return <mesh geometry={GEO.box} material={mat('#c99a6a', {map: brickTex(), rough: 0.95})} position={[(POOL.x0 + POOL.x1) / 2, 1.7 * up, POOL.z0 - 0.55]} scale={[POOL.x1 - POOL.x0 + 0.6, 3.4 * up, 0.5]} castShadow receiveShadow />;
};

const IceBlocks: React.FC<{t: number}> = ({t}) => {
  if (t < T.cut - 0.2) return null;
  const m = mat('#e8f7ff', {rough: 0.2, metal: 0.05});
  return (
    <>
      {ICE_SLOTS.map((s, i) => {
        const lift = prog(t, T.cut + i * 0.08, T.cut + 0.4 + i * 0.08, 'out');
        const go = prog(t, T.drag + i * 0.12, T.drag + 1.4 + i * 0.12, 'inOut');
        const drop = prog(t, T.drag + 1.4 + i * 0.12, T.drag + 1.8 + i * 0.12, 'in');
        const edge: V3 = [D[0] + PIT_R + 0.3, 0.2, D[2] + 0.4];
        const p = PIT_SLOTS[i];
        const x = go < 1 ? lerp(s[0], edge[0], go) : lerp(edge[0], p[0], drop);
        const y = go < 1 ? s[1] + lift * 0.18 : lerp(edge[1], p[1], drop);
        const z = go < 1 ? lerp(s[2], edge[2], go) : lerp(edge[2], p[2], drop);
        return <mesh key={i} geometry={rbox(0.55, 0.36, 0.5, 0.04)} material={m} position={[x, y, z]} castShadow />;
      })}
    </>
  );
};

const PitAndDome: React.FC<{t: number}> = ({t}) => {
  const ringsUp = t < T.dome ? 0 : kf(t, [[T.dome, 0], [T.dome + 3.2, RINGS, 'linear']]);
  const cut = Math.max(kf(t, [[T.hot - 0.1, 0], [T.hot + 0.2, 1], [L[5] - 0.2, 1], [L[5] + 0.1, 0]]), kf(t, [[T.meters - 0.1, 0], [T.meters + 0.2, 1], [L[6] - 0.2, 1], [L[6] + 0.1, 0]]), kf(t, [[L[7] - 0.2, 0], [L[7] + 0.1, 1], [L[8] - 0.2, 1], [L[8] + 0.1, 0]]));
  const sar = prog(t, T.sarooj - 0.3, T.sarooj + 0.6);
  const glow = kf(t, [[T.sarooj - 0.1, 0], [T.sarooj + 0.2, 1], [T.sarooj + 1.5, 1], [T.sarooj + 2.1, 0]]);
  const cracks = kf(t, [[T.cracks - 0.1, 0], [T.cracks + 0.15, 1], [T.sarooj - 0.4, 1], [T.sarooj + 0.2, 0]]);
  const ditchGlow = kf(t, [[T.mistake - 0.1, 0], [T.mistake + 0.2, 1], [T.runs + 0.4, 1], [T.runs + 1.0, 0]]);
  const ditchWater = prog(t, T.runs, T.runs + 0.8);
  const ditchIce = prog(t, T.night2, T.night2 + 1.0);
  const straw = prog(t, T.straw - 0.2, T.straw + 0.6);
  const domeMat = mat(mix('#e0b98c', '#f0c4a4', sar), {rough: 0.92, side: THREE.DoubleSide, map: brickTex(), emissive: '#ffd84a', ei: 0.07 * glow});
  return (
    <group position={D}>
      <mesh geometry={PIT_WALL} material={mat('#9c7650', {rough: 1, side: THREE.BackSide})} position={[0, -PIT_D / 2, 0]} />
      <mesh geometry={GEO.circle} material={mat('#8a6644', {rough: 1})} position={[0, -PIT_D + 0.01, 0]} rotation={[-Math.PI / 2, 0, 0]} scale={PIT_R} receiveShadow />
      {t > T.runs - 0.2 && (
        <mesh geometry={DITCH} material={mat(mix(mix('#8a6644', '#3d8fd6', ditchWater), '#e4f5ff', ditchIce), {rough: 0.3, emissive: '#ffd84a', ei: 0.5 * ditchGlow})} position={[0, -PIT_D + 0.03, 0]} rotation={[-Math.PI / 2, 0, 0]} />
      )}
      {straw > 0 &&
        [0, 1].map((k) => <mesh key={k} geometry={GEO.box} material={mat('#e8c25a', {rough: 1})} position={[0, -PIT_D + 0.4 + k * 0.38, 0]} scale={[1.8 * straw, 0.04, 1.2 * straw]} />)}
      {Array.from({length: Math.floor(ringsUp)}).map((_, i) => (
        <mesh key={i} geometry={ringGeo(i, cut > 0.5)} material={domeMat} castShadow receiveShadow />
      ))}
      {ringsUp % 1 > 0 && ringsUp < RINGS && <mesh geometry={ringGeo(Math.floor(ringsUp), cut > 0.5)} material={domeMat} scale={[1, ringsUp % 1, 1]} position={[0, (Math.floor(ringsUp) * 0.56) * (1 - (ringsUp % 1)), 0]} castShadow />}
      {cracks > 0 &&
        Array.from({length: 9}).map((_, i) => {
          const a = 0.2 + i * 0.32;
          const ring = 1 + (i % 5);
          const r = 2.7 * (1 - (ring / RINGS) * 0.84) - 0.06;
          return <mesh key={`c${i}`} geometry={GEO.box} material={basic('#3a2414', {transparent: true, opacity: cracks})} position={[Math.sin(a) * r, ring * 0.56 + 0.28, Math.cos(a) * r]} rotation={[0, a, 0.5 + rand(i) * 0.6]} scale={[0.04, 0.6, 0.04]} />;
        })}
    </group>
  );
};

/** Hot air out of the top, cold air sinking onto the ice. */
const DomeAir: React.FC<{t: number}> = ({t}) => {
  if (t < T.hot - 0.2 || t > L[5]) return null;
  return (
    <group position={D}>
      <Dots n={20} seed={3} size={0.1} color="#ff8a4a" fn={(i) => {
        const s = ((t - T.hot) * 0.45 + rand(i)) % 1;
        return [(rand(i * 3) - 0.5) * 1.4 * (1 - s), 0.3 + s * 6.4, (rand(i * 5) - 0.5) * 1.4 * (1 - s)];
      }} />
      <Dots n={20} seed={4} size={0.1} color="#7fc8ff" fn={(i) => {
        const s = clamp((t - T.cold) * 0.7 - rand(i) * 0.5);
        if (t < T.cold) return null;
        return [(rand(i * 3) - 0.5) * 2.4, lerp(1.6, -PIT_D + 0.4 + rand(i * 7) * 0.5, s), (rand(i * 5) - 0.5) * 1.6];
      }} />
    </group>
  );
};

const Qanat: React.FC<{t: number}> = ({t}) => {
  const show = prog(t, T.tunnel - 0.3, T.tunnel + 1.2);
  if (show <= 0) return null;
  const glow = kf(t, [[T.qanat - 0.1, 0], [T.qanat + 0.2, 1], [L[7] - 0.6, 1], [L[7], 0.4]]);
  const n = QANAT.length;
  return (
    <>
      {QANAT.map((p, i) => (i / n <= show ? (
        <group key={i} position={p}>
          <mesh geometry={SHAFT} material={mat('#b98a5c', {rough: 1})} rotation={[-Math.PI / 2, 0, 0]} scale={[1, 1, 0.6]} castShadow />
          <mesh geometry={GEO.circle} material={basic('#2a1a10')} rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.03, 0]} scale={0.34} />
        </group>
      ) : null))}
      {QANAT.slice(1).map((p, i) => {
        const a = QANAT[i];
        const mid: V3 = [(a[0] + p[0]) / 2, 0.06, (a[2] + p[2]) / 2];
        const len = Math.hypot(p[0] - a[0], p[2] - a[2]);
        return (i + 1) / n <= show ? <mesh key={`l${i}`} geometry={GEO.box} material={basic('#5ec8ff', {transparent: true, opacity: 0.35 + 0.5 * glow})} position={mid} rotation={[0, Math.atan2(p[0] - a[0], p[2] - a[2]), 0]} scale={[0.22, 0.02, len]} /> : null;
      })}
      {show >= 1 &&
        Array.from({length: 26}).map((_, i) => {
          const s = ((t * 0.18 + i / 26) % 1) * (n - 1);
          const k = Math.floor(s);
          const f = s - k;
          const a = QANAT[k];
          const b = QANAT[Math.min(n - 1, k + 1)];
          return <mesh key={`b${i}`} geometry={GEO.sphereLo} material={basic('#bfefff')} position={[lerp(a[0], b[0], f), 0.12, lerp(a[2], b[2], f)]} scale={0.14} />;
        })}
    </>
  );
};

const PEAK = new THREE.ConeGeometry(1, 1, 6, 1);
const Scenery: React.FC = () => (
  <>
    {[[-16, -44, 12, 10], [-2, -48, 15, 12], [14, -44, 13, 10], [28, -38, 10, 8], [-30, -36, 9, 8]].map(([x, z, h, r], i) => (
      <group key={i} position={[x, h / 2 - 0.5, z]} rotation={[0, i * 0.8, 0]}>
        <mesh geometry={PEAK} material={mat(i % 2 ? '#d4ae86' : '#c9a27a', {rough: 0.95, flat: true})} scale={[r, h, r]} />
        <mesh geometry={PEAK} material={mat('#f7fbff', {rough: 0.8, flat: true})} position={[0, h * 0.3, 0]} scale={[r * 0.4, h * 0.4, r * 0.4]} />
      </group>
    ))}
    {[[-14, -16, 5], [10, -18, 6], [20, -6, 4], [-20, -4, 4.5], [4, 14, 3]].map(([x, z, r], i) => (
      <mesh key={`d${i}`} geometry={GEO.sphere} material={mat('#e2bb84', {rough: 1})} position={[x, -r * 0.62, z]} scale={[r * 2.2, r, r * 1.5]} receiveShadow />
    ))}
  </>
);

// ---------------------------------------------------------------- hero
type HeroState = {p: V3; expr: Expr; pose: Pose2; tilt: number; bowl?: boolean};
const heroState = (t: number): HeroState => {
  const s = (p: V3, expr: Expr, pose: Pose2 = 'idle', extra: Partial<HeroState> = {}): HeroState => ({p, expr, pose, tilt: 0, ...extra});
  if (t < L[1]) return s([3.3, 0, 4.0], t > T.july ? 'worried' : 'neutral', 'idle', {tilt: Math.sin(t * 3) * 0.03});
  if (t < L[2]) return s([1.4, 0, 4.0], t > T.freezes ? 'happy' : 'neutral', t > T.pour && t < T.sky ? 'scoop' : 'idle');
  if (t < L[3]) return s([6.9, 0, 3.8], t > T.shade ? 'proud' : t > T.melts ? 'shock' : 'neutral');
  if (t < L[4]) {
    const go = prog(t, T.drag, T.drag + 1.6);
    return s([lerp(1.2, 0.0, go), 0, lerp(1.5, 0.9, go)], 'proud', t < T.drag ? 'knife' : 'scoop');
  }
  if (t < L[5]) return s([-0.1, 0, 1.8], t > T.five ? 'shock' : 'proud');
  if (t < L[6]) return s([-0.2, 0, 3.0], t > T.sarooj ? 'proud' : t > T.cracks && t < T.sand ? 'worried' : 'happy', t > T.sand && t < T.sarooj ? 'scoop' : 'idle');
  if (t < L[7]) return s([5.8, 0, 4.4], 'proud', 'wave');
  if (t < L[8]) return s([D[0] + 1.8, 0, D[2] + 0.4], t > T.night2 ? 'happy' : 'neutral');
  return s([-0.4, 0, 2.6], 'happy', t > T.congrats ? 'wave' : 'idle', {bowl: t > T.noodles - 0.2});
};

const ICONS: {k: Icon; t: number; dx: number; dy: number}[] = [
  {k: 'sand', t: T.sand, dx: -1.1, dy: 1.9},
  {k: 'clay', t: T.clay, dx: -0.4, dy: 2.3},
  {k: 'lime', t: T.lime, dx: 0.4, dy: 2.3},
  {k: 'ash', t: T.ash, dx: 1.1, dy: 1.9},
  {k: 'goat', t: T.goat, dx: -0.8, dy: 1.25},
  {k: 'egg', t: T.egg, dx: 0.85, dy: 1.25},
];

// ---------------------------------------------------------------- world
const World: React.FC<{t: number; cam: Cam}> = ({t, cam}) => {
  const {night, dawn, gold} = daylight(t);
  const sunI = 2.8 * (1 - night * 0.88) * (1 - dawn * 0.3);
  const sunPos: V3 = dawn > 0.3 ? [9, 2.5, -14] : gold > 0.3 ? [-10, 4.5, -8] : [2, 10, -10];
  const hero = heroState(t);
  const camPos = cam.pos;
  return (
    <>
      <hemisphereLight args={[night > 0.5 ? '#4a64a8' : '#cfe6ff', '#e8c896', 0.85 - night * 0.3]} />
      {night > 0 && <directionalLight position={[-6, 9, 6]} color="#9fb8ff" intensity={1.1 * night} />}
      {night > 0 && t > L[7] - 0.5 && <pointLight position={[D[0], -0.6, D[2] + 0.8]} color="#bcd8ff" intensity={6 * night} distance={6} decay={1.4} />}
      <directionalLight position={sunPos} color={dawn > 0.3 ? '#ffb07a' : gold > 0.3 ? '#ffc477' : '#fff2d8'} intensity={sunI} castShadow shadow-mapSize={[2048, 2048]} shadow-bias={-0.0004} shadow-normalBias={0.03} shadow-camera-left={-12} shadow-camera-right={12} shadow-camera-top={12} shadow-camera-bottom={-12} shadow-camera-far={60} />
      <directionalLight position={[4, 6, 12]} color="#bcd4ff" intensity={0.3 + night * 0.3} />
      <mesh geometry={GEO.sphere} material={basic('#ffffff', {map: skyTex('day'), side: THREE.BackSide})} scale={70} renderOrder={-10} />
      {dawn > 0 && <mesh geometry={GEO.sphere} material={basic('#ffffff', {map: skyTex('dawn'), side: THREE.BackSide, transparent: true, opacity: dawn})} scale={69} renderOrder={-9} />}
      {gold > 0 && <mesh geometry={GEO.sphere} material={basic('#ffffff', {map: skyTex('gold'), side: THREE.BackSide, transparent: true, opacity: gold})} scale={68.5} renderOrder={-9} />}
      {night > 0 && <mesh geometry={GEO.sphere} material={basic('#ffffff', {map: skyTex('night'), side: THREE.BackSide, transparent: true, opacity: night})} scale={68} renderOrder={-8} />}
      {night > 0 && <Dots n={90} seed={9} size={0.16} opacity={night} fn={(i) => [-50 + rand(i) * 100, 8 + rand(i * 3) * 30, -55 + rand(i * 7) * 10]} />}
      {night > 0 && <mesh geometry={GEO.sphere} material={basic('#fff6d0', {transparent: true, opacity: night})} position={[-18, 22, -50]} scale={2.2} />}
      <mesh geometry={GEO.sphere} material={basic('#fff3b0', {transparent: true, opacity: 1 - night})} position={[sunPos[0] * 4, Math.max(4, sunPos[1] * 3), -55]} scale={3} />
      <mesh geometry={groundGeo} material={mat('#ffffff', {map: sandTex(), rough: 1})} rotation={[-Math.PI / 2, 0, 0]} receiveShadow />
      <Scenery />
      <Pool t={t} />
      <ShadeWall t={t} />
      <IceBlocks t={t} />
      <PitAndDome t={t} />
      <DomeAir t={t} />
      <Qanat t={t} />
      {/* heat rising off the pool into the night sky */}
      {t > T.sky - 0.4 && t < L[2] - 0.2 && (
        <Dots n={22} seed={7} size={0.09} color="#ffb06a" fn={(i) => {
          const s = ((t - T.sky) * 0.4 + rand(i)) % 1;
          return [POOL.x0 + rand(i * 3) * (POOL.x1 - POOL.x0), 0.3 + s * 6, POOL.z0 + rand(i * 5) * (POOL.z1 - POOL.z0)];
        }} />
      )}
      {/* daytime heat shimmer */}
      {t < L[1] + 0.3 && <Dots n={18} seed={2} size={0.07} color="#ffd9a0" opacity={0.6} fn={(i) => [1 + rand(i) * 6, 0.2 + ((t * 0.6 + rand(i * 3)) % 1) * 2.2, 2.5 + rand(i * 5) * 2.5]} />}
      {/* cutouts */}
      <Billboard p={hero.p} h={1.45} aspect={512 / 640} tex={heroTex(hero.expr, hero.pose, 'desert')} cam={camPos} tilt={hero.tilt} />
      <mesh geometry={GEO.circle} material={basic('#000000', {transparent: true, opacity: 0.18})} position={[hero.p[0], 0.012, hero.p[2]]} rotation={[-Math.PI / 2, 0, 0]} scale={[0.45, 0.3, 1]} />
      {hero.bowl && <Billboard p={[hero.p[0] + 0.45, 0.55, hero.p[2] + 0.15]} h={0.5 * pop(t, T.noodles - 0.2, 0.4)} aspect={1} tex={iconTex('bowl')} cam={camPos} />}
      {t > L[0] + 1.0 && t < L[1] + 0.4 && <Billboard p={[2.3, 0, 4.5]} h={0.9 * pop(t, T.july, 0.4)} aspect={1.6} tex={signTex('JULY', '45°C', '#c2541b')} cam={camPos} />}
      {t > T.freezes - 0.3 && t < L[2] + 0.5 && <Billboard p={[4.5, 0, 4.4]} h={0.9 * pop(t, T.freezes - 0.3, 0.4)} aspect={1.6} tex={signTex('AIR', '+3°C', '#1f5fa8')} cam={camPos} />}
      {t > T.five && t < T.hot + 0.2 && <Billboard p={[0.9, 0, 1.0]} h={1.0 * pop(t, T.five, 0.4)} aspect={1.6} tex={signTex('5 STORIES', '≈ 18 m')} cam={camPos} />}
      {t > T.meters && t < L[6] && <Billboard p={[-0.6, 0, 1.4]} h={0.9 * pop(t, T.meters, 0.4)} aspect={1.6} tex={signTex('2 m', 'THICK')} cam={camPos} />}
      {t > T.sand - 0.1 && t < T.sarooj + 0.6 &&
        ICONS.map((ic) => (t > ic.t - 0.05 ? <Billboard key={ic.k} p={[hero.p[0] + ic.dx, ic.dy - 0.3, hero.p[2] + 0.3]} h={0.6 * pop(t, ic.t - 0.05, 0.35) * (1 - prog(t, T.sarooj, T.sarooj + 0.6))} aspect={1} tex={iconTex(ic.k)} cam={camPos} /> : null))}
      {t > T.sand - 0.1 && t < T.sarooj + 0.6 && <Billboard p={[hero.p[0] + 0.1, 0, hero.p[2] + 0.55]} h={0.55} aspect={1} tex={iconTex('bowlmix')} cam={camPos} />}
    </>
  );
};

// ---------------------------------------------------------------- captions + audio
const KEYWORDS = ['january.', 'freezing.', 'shade', 'sarooj.', 'qanat.', 'mistake.', 'yakhchal.', 'congratulations!', 'five-story', 'dome'];
const Caption: React.FC<{t: number}> = ({t}) => {
  let idx = -1;
  for (let i = 0; i < WORDS.length; i++) if (WORDS[i].start <= t) idx = i;
  if (idx < 0) return null;
  const w = WORDS[idx];
  if (t > w.end + 0.6) return null;
  const s = pop(t, w.start, 0.22);
  const hot = KEYWORDS.includes(w.w.toLowerCase());
  return (
    <div style={{position: 'absolute', top: 1150, width: W, textAlign: 'center', transform: `scale(${0.85 + 0.15 * s})`}}>
      <span style={{fontFamily: "'Inter', sans-serif", fontWeight: 900, fontSize: 92, color: hot ? '#ffd84a' : '#ffffff', WebkitTextStroke: '14px #111', paintOrder: 'stroke fill'}}>{w.w.replace(/[,]/g, '')}</span>
    </div>
  );
};

const SFX = (at: number, src: string, vol = 0.6) => ({at, src, vol});
const CUES = [
  SFX(0.1, 'whoosh.wav', 0.5),
  ...L.slice(1).map((x) => SFX(x + 0.1, 'whoosh.wav', 0.25)),
  SFX(T.july, 'pop.wav', 0.5),
  SFX(T.pour, 'flutter.wav', 0.6),
  SFX(T.freezes, 'sparkle.wav', 0.6),
  SFX(T.freezes - 0.3, 'pop.wav', 0.4),
  SFX(T.melts, 'flutter.wav', 0.4),
  SFX(T.wall + 0.2, 'slam.wav', 0.7),
  SFX(T.cut, 'build/ice.wav', 0.6),
  ...Array.from({length: 8}).map((_, i) => SFX(T.drag + 1.8 + i * 0.12, 'bounce.wav', 0.35)),
  ...Array.from({length: RINGS}).map((_, i) => SFX(T.dome + (i * 3.2) / RINGS, 'bounce.wav', 0.3)),
  SFX(T.five, 'pop.wav', 0.5),
  SFX(T.cracks, 'build/ice.wav', 0.7),
  ...ICONS.map((ic) => SFX(ic.t, 'pop.wav', 0.4)),
  SFX(T.sarooj, 'sparkle.wav', 0.6),
  SFX(T.meters, 'pop.wav', 0.4),
  SFX(T.qanat, 'sparkle.wav', 0.5),
  SFX(T.mistake, 'sparkle.wav', 0.5),
  SFX(T.night2, 'sparkle.wav', 0.4),
  SFX(T.noodles, 'pop.wav', 0.5),
  SFX(T.congrats, 'ding.wav', 0.6),
];

export const YakhchalBuild: React.FC<{music?: boolean}> = ({music = true}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  const cam = camAt(t);
  return (
    <AbsoluteFill style={{background: '#000'}}>
      <Stage cam={cam} w={W} h={H} far={160} bg="#cfe6f2">
        <World t={t} cam={cam} />
      </Stage>
      <Caption t={t} />
      <Audio src={staticFile('audio/build/yakhchal-vo.wav')} volume={1} />
      {music && <Audio src={staticFile('audio/build/build-music.wav')} volume={0.15} />}
      <Audio src={staticFile('audio/build/wind.wav')} volume={0.08} />
      <Sequence from={Math.round((L[1] + 0.5) * fps)} durationInFrames={Math.round((L[2] - L[1]) * fps)} layout="none">
        <Audio src={staticFile('audio/crickets.wav')} volume={0.15} />
      </Sequence>
      <Sequence from={Math.round((L[7] - 0.2) * fps)} durationInFrames={Math.round((L[8] - L[7] + 0.4) * fps)} layout="none">
        <Audio src={staticFile('audio/crickets.wav')} volume={0.15} />
      </Sequence>
      {CUES.map((c, i) => (
        <Sequence key={i} from={Math.round(c.at * fps)} layout="none">
          <Audio src={staticFile(`audio/${c.src}`)} volume={0.45 * c.vol} />
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};
