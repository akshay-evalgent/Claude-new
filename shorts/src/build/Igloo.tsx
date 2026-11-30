/**
 * BUILD-01 "How to build an igloo" — 2.5D explainer: 3D Arctic set, flat cartoon cutouts, a camera that never stops,
 * one block at a time, word-by-word captions synced to the narration.
 */
import React from 'react';
import * as THREE from 'three';
import {AbsoluteFill, Audio, Sequence, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import timing from './igloo-timing.json';
import {Stage, Cam} from '../three/Stage';
import {GEO, V3, basic, mat, rbox} from '../three/core';
import {clamp, ease, kf, lerp, pop, prog, rand} from '../lib/anim';
import {Billboard, Expr, Pose2, heroTex, huskyTex, signTex, zzzTex} from './Sprites';

const W = 1080;
const H = 1920;
export const IGLOO_DURATION = Math.ceil((timing.duration + 1.6) * 30) / 30;
const L = timing.lineStarts as number[];
type Word = {w: string; line: number; start: number; end: number};
const WORDS = timing.words as Word[];
/** Start time of the n-th occurrence of a word (after time `after`). */
const at = (word: string, after = 0, n = 0) => {
  const norm = (s: string) => s.toLowerCase().replace(/[^a-z0-9]/g, '');
  const hits = WORDS.filter((w) => norm(w.w) === norm(word) && w.start >= after);
  return hits[Math.min(n, hits.length - 1)]?.start ?? after;
};
const T = {
  crumbles: at('crumbles'),
  shatters: at('shatters'),
  storm: at('storm'),
  falls: at('falls'),
  key: at('key'),
  whistles: at('whistles'),
  pack: at('pack'),
  crawl: at('crawl'),
  dig: at('dig', L[10] - 0.1),
  sinks: at('sinks'),
  trap: at('trap'),
  light: at('light'),
  melts: at('melts'),
  wind2: at('wind', L[11]),
  bench: at('bench'),
  rises: at('rises'),
  outside: at('outside', L[13]),
  inside: at('inside', L[13]),
  hole: at('hole', L[14]),
  never: at('never', L[14]),
  window: at('window'),
  furs: at('furs'),
  congrats: at('congratulations'),
  forty: at('forty'),
};

// ---------------------------------------------------------------- textures
const tcache = new Map<string, THREE.Texture>();
const ctex = (key: string, w: number, h: number, draw: (c: CanvasRenderingContext2D) => void) => {
  let t = tcache.get(key);
  if (t) return t;
  const el = document.createElement('canvas');
  el.width = w;
  el.height = h;
  draw(el.getContext('2d')!);
  t = new THREE.CanvasTexture(el);
  t.colorSpace = THREE.SRGBColorSpace;
  tcache.set(key, t);
  return t;
};
const skyTex = (kind: 'day' | 'dusk' | 'night') =>
  ctex(`sky-${kind}`, 64, 512, (c) => {
    const g = c.createLinearGradient(0, 0, 0, 512);
    const s = {day: ['#5aa9e6', '#bfe1f7', '#eef7fc'], dusk: ['#3b4a8a', '#c77daa', '#ffc39a'], night: ['#050a1e', '#0e1f45', '#203a6a']}[kind];
    g.addColorStop(0, s[0]);
    g.addColorStop(0.6, s[1]);
    g.addColorStop(1, s[2]);
    c.fillStyle = g;
    c.fillRect(0, 0, 64, 512);
  });
const auroraTex = () =>
  ctex('aurora', 512, 256, (c) => {
    for (let i = 0; i < 60; i++) {
      const x = (i / 60) * 512;
      const g = c.createLinearGradient(0, 0, 0, 256);
      g.addColorStop(0, 'rgba(120,255,190,0)');
      g.addColorStop(0.55, `rgba(90,255,170,${0.25 + 0.25 * Math.sin(i * 0.7) ** 2})`);
      g.addColorStop(0.8, 'rgba(160,120,255,0.18)');
      g.addColorStop(1, 'rgba(120,255,190,0)');
      c.fillStyle = g;
      c.fillRect(x, 40 + Math.sin(i * 0.35) * 40, 10, 200);
    }
  });
const flakeTex = () =>
  ctex('flake', 32, 32, (c) => {
    const g = c.createRadialGradient(16, 16, 0, 16, 16, 16);
    g.addColorStop(0, 'rgba(255,255,255,1)');
    g.addColorStop(1, 'rgba(255,255,255,0)');
    c.fillStyle = g;
    c.fillRect(0, 0, 32, 32);
  });
const snowTex = () => {
  const t = ctex('snowground', 256, 256, (c) => {
    c.fillStyle = '#f2f6fb';
    c.fillRect(0, 0, 256, 256);
    for (let i = 0; i < 1400; i++) {
      c.fillStyle = `rgba(150,180,215,${rand(i) * 0.12})`;
      c.fillRect(rand(i * 3) * 256, rand(i * 7) * 256, 2 + rand(i * 5) * 3, 2);
    }
  });
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.repeat.set(18, 18);
  return t;
};

// ---------------------------------------------------------------- igloo geometry
const R = 2.0;
const ROWS = 7;
type Blk = {pos: V3; q: THREE.Quaternion; row: number; th: number};
const BLOCKS: Blk[] = (() => {
  const out: Blk[] = [];
  const top = (Math.PI / 2) * 0.86;
  const dphi = top / ROWS;
  for (let k = 0; k < ROWS; k++) {
    const r = R * Math.cos(k * dphi + dphi / 2);
    const n = Math.max(5, Math.round((2 * Math.PI * r) / 0.64));
    for (let j = 0; j < n; j++) {
      const th = (j / n) * 2 * Math.PI + k * 0.37;
      const phi = k * dphi + dphi * (0.5 + j / n) - dphi * 0.5 + dphi / 2;
      const thn = Math.atan2(Math.sin(th), Math.cos(th));
      if (k < 2 && Math.abs(thn) < 0.42) continue; // the door faces +x
      const pos: V3 = [R * Math.cos(phi) * Math.cos(th), R * Math.sin(phi) + 0.02, R * Math.cos(phi) * Math.sin(th)];
      const o = new THREE.Object3D();
      o.position.set(...pos);
      o.lookAt(pos[0] * 2, pos[1] * 2 - 0.02, pos[2] * 2);
      out.push({pos, q: o.quaternion.clone(), row: k, th: thn});
    }
  }
  return out;
})();
const VENT = BLOCKS.reduce((best, b, i) => (b.row === ROWS - 1 && b.pos[2] > 0 && (best < 0 || b.pos[0] > BLOCKS[best].pos[0]) ? i : best), -1);
const WINDOW = BLOCKS.reduce((best, b, i) => (b.row === 3 && Math.abs(b.th - 0.9) < Math.abs((BLOCKS[best]?.th ?? 9) - 0.9) ? i : best), 0);
const BLK_GEO = rbox(0.6, 0.4, 0.34, 0.05);
const VENT_RING = new THREE.TorusGeometry(0.34, 0.04, 8, 24);
const TUNNEL_SEG = new THREE.CylinderGeometry(0.78, 0.78, 0.58, 16, 1, true, 0, Math.PI);
const PIT_RIM = new THREE.TorusGeometry(0.8, 0.14, 8, 28);

// ---------------------------------------------------------------- camera
type Key = {t: number; pos: V3; tgt: V3; fov?: number};
const KEYS: Key[] = [
  {t: 0, pos: [-2, 11, 22], tgt: [1.5, 0.5, 0]},
  {t: 2.6, pos: [4.6, 1.9, 7.4], tgt: [2.6, 0.9, 2.0]},
  {t: L[1] + 0.6, pos: [3.3, 1.3, 4.6], tgt: [2.6, 0.9, 2.0]},
  {t: L[2] + 0.4, pos: [6.4, 2.4, 5.4], tgt: [3.6, 0.6, 0.8]},
  {t: L[3] + 0.5, pos: [2.9, 1.7, 6.4], tgt: [2.8, 0.45, 2.6]},
  {t: L[4] + 0.6, pos: [5.0, 4.2, 8.4], tgt: [0, 0.6, 0]},
  {t: L[5] + 0.8, pos: [0.4, 10.5, 1.2], tgt: [0, 0, 0]},
  {t: L[6] - 0.4, pos: [5.5, 6.0, 7.5], tgt: [0, 1.4, 0]},
  {t: L[6] + 1.6, pos: [3.4, 3.6, 6.0], tgt: [0, 2.0, 0]},
  {t: L[7] + 0.6, pos: [3.2, 1.6, 4.8], tgt: [0.6, 1.0, 0.6]},
  {t: L[8] + 0.6, pos: [1.6, 1.1, 3.4], tgt: [0.9, 0.9, 1.7]},
  {t: L[9] + 0.6, pos: [0.6, 2.2, 7.2], tgt: [0.2, 0.8, 0]},
  {t: L[10] + 0.8, pos: [3.8, 1.8, 6.4], tgt: [1.4, 0.4, 0.2]},
  {t: L[11] + 0.6, pos: [0.0, 1.7, 4.6], tgt: [0, 0.9, -0.4]},
  {t: L[12] + 0.5, pos: [-0.4, 1.6, 3.6], tgt: [-0.4, 0.9, -0.8]},
  {t: L[13] + 0.8, pos: [0.5, 3.0, 10.5], tgt: [0.5, 1.0, 0]},
  {t: L[14] + 0.6, pos: [3.6, 5.6, 5.6], tgt: [0.6, 1.8, 0.4]},
  {t: L[15] + 0.6, pos: [0.6, 2.2, 8.0], tgt: [-0.2, 1.1, 1.0]},
];
const camAt = (t: number): Cam => {
  let i = KEYS.findIndex((k) => k.t > t);
  if (i < 0) {
    // closing orbit
    const s = t - KEYS[KEYS.length - 1].t;
    const a = -0.05 - s * 0.09;
    const r = 8.2 + s * 0.2;
    return {pos: [Math.sin(a) * r, 2.3 + s * 0.12, Math.cos(a) * r], target: [-0.2, 1.1, 1.0], fov: 40};
  }
  if (i === 0) i = 1;
  const a = KEYS[i - 1];
  const b = KEYS[i];
  const dur = Math.min(b.t - a.t, 1.6);
  const p = ease('inOut', clamp((t - (b.t - dur)) / dur)); // arrive exactly at b.t
  const drift = Math.sin(t * 0.35) * 0.18;
  const pos: V3 = [lerp(a.pos[0], b.pos[0], p) + drift, lerp(a.pos[1], b.pos[1], p), lerp(a.pos[2], b.pos[2], p) + drift * 0.5];
  const tgt: V3 = [lerp(a.tgt[0], b.tgt[0], p), lerp(a.tgt[1], b.tgt[1], p), lerp(a.tgt[2], b.tgt[2], p)];
  return {pos, target: tgt, fov: 40};
};

// ---------------------------------------------------------------- scene pieces
const Particles: React.FC<{n: number; seed: number; fn: (i: number) => V3 | null; size?: number; color?: string; opacity?: number}> = ({n, seed, fn, size = 0.08, color = '#ffffff', opacity = 0.9}) => (
  <>
    {Array.from({length: n}).map((_, i) => {
      const p = fn(i + seed * 1000);
      if (!p) return null;
      return <mesh key={i} geometry={GEO.sphereLo} material={basic(color, {transparent: true, opacity})} position={p} scale={size * (0.6 + rand(i + seed) * 0.8)} />;
    })}
  </>
);

const Snowfall: React.FC<{t: number; cam: V3; density: number}> = ({t, cam, density}) => {
  const n = Math.round(160 * density);
  return (
    <>
      {Array.from({length: n}).map((_, i) => {
        const x = cam[0] - 6 + rand(i) * 12 + Math.sin(t * 0.8 + i) * 0.3 + t * 0.4;
        const y = 7 - ((t * (0.7 + rand(i * 3) * 0.5) + rand(i * 5) * 8) % 8);
        const z = cam[2] - 9 + rand(i * 7) * 8;
        return <mesh key={i} geometry={GEO.plane} material={basic('#ffffff', {map: flakeTex(), transparent: true, opacity: 0.85})} position={[x - 6 * Math.floor((x - cam[0] + 6) / 12), y, z]} scale={0.07 + rand(i * 11) * 0.05} />;
      })}
    </>
  );
};

const WindStreaks: React.FC<{t: number; t0: number; t1: number; y?: number; z?: number}> = ({t, t0, t1, y = 1.2, z = 1.5}) => {
  if (t < t0 || t > t1) return null;
  const o = Math.min(1, (t - t0) / 0.3, (t1 - t) / 0.3);
  return (
    <>
      {Array.from({length: 14}).map((_, i) => {
        const x = -8 + ((t - t0) * 14 + rand(i) * 16) % 16;
        return <mesh key={i} geometry={GEO.box} material={basic('#ffffff', {transparent: true, opacity: 0.5 * o})} position={[x, y + rand(i * 3) * 1.6, z + rand(i * 5) * 2 - 1]} scale={[0.9 + rand(i * 7), 0.025, 0.025]} />;
      })}
    </>
  );
};

const Igloo: React.FC<{t: number}> = ({t}) => {
  const ringOn = t >= L[4] && t < L[5] + 0.4;
  const built = t < L[5] ? 0 : Math.floor(kf(t, [[L[5] + 0.2, 0], [L[6] - 0.3, BLOCKS.length, 'linear']]));
  const keyIn = t >= L[6];
  const cut = kf(t, [[L[9], 0], [L[9] + 0.4, 1], [L[13] + 0.2, 1], [L[13] + 0.8, 0]]);
  const chink = prog(t, T.pack, T.pack + 1.2);
  const glaze = prog(t, T.melts, T.melts + 1.6);
  const keyGlow = kf(t, [[T.key - 0.1, 0], [T.key + 0.2, 1], [T.key + 1.6, 1], [T.key + 2.2, 0]]);
  const ventGlow = kf(t, [[T.hole - 0.1, 0], [T.hole + 0.2, 1], [L[15] - 0.4, 1], [L[15], 0]]);
  const night = kf(t, [[L[15] - 0.2, 0], [L[15] + 1.8, 1]]);
  const winOn = t >= T.window;
  const snowMat = mat('#f4f8ff', {rough: 0.85});
  const glazeMat = mat('#e6f3ff', {rough: 0.22, metal: 0.05});
  const out: React.ReactNode[] = [];
  // failed ring
  if (ringOn) {
    const fall = prog(t, T.falls, T.falls + 0.6, 'in');
    const fade = 1 - prog(t, L[5], L[5] + 0.4);
    for (let i = 0; i < 12; i++) {
      for (let course = 0; course < 2; course++) {
        const th = (i / 12) * Math.PI * 2 + course * 0.26;
        const appear = pop(t, L[4] + 0.1 + (i + course * 12) * 0.05, 0.3);
        const o = new THREE.Object3D();
        o.position.set(Math.cos(th) * R, 0, Math.sin(th) * R);
        o.lookAt(Math.cos(th) * R * 2, 0, Math.sin(th) * R * 2);
        o.rotateX(fall * 1.25 * (1 + rand(i + course) * 0.3));
        out.push(
          <group key={`r${i}-${course}`} position={o.position} quaternion={o.quaternion} scale={appear * fade}>
            <mesh geometry={BLK_GEO} material={snowMat} position={[0, 0.21 + course * 0.42, 0]} castShadow receiveShadow />
          </group>,
        );
      }
    }
  }
  // spiral blocks
  BLOCKS.forEach((b, i) => {
    if (i >= built) return;
    if (cut > 0.5 && b.pos[2] > 0.15) return;
    if (i === VENT && t >= L[14] - 0.2) return; // the vent hole
    const age = t - (L[5] + 0.2 + (i / BLOCKS.length) * (L[6] - 0.5 - L[5]));
    const drop = Math.max(0, 0.5 - age * 3);
    const isWin = winOn && i === WINDOW;
    const m = isWin ? mat('#bfefff', {rough: 0.05, transparent: true, opacity: 0.45, emissive: '#ffb45a', ei: 0.6 * night}) : glaze > (b.th + Math.PI) / (2 * Math.PI) ? glazeMat : snowMat;
    out.push(
      <mesh key={i} geometry={BLK_GEO} material={m} position={[b.pos[0], b.pos[1] + drop, b.pos[2]]} quaternion={b.q} scale={1 + chink * 0.07} castShadow receiveShadow />,
    );
  });
  if (VENT >= 0 && t >= L[14] - 0.2) {
    const v = BLOCKS[VENT];
    out.push(<mesh key="ventring" geometry={VENT_RING} material={basic('#ffd84a', {transparent: true, opacity: ventGlow})} position={v.pos} quaternion={v.q} />);
    for (let i = 0; i < 8; i++) {
      const s = ((t * 0.5 + i / 8) % 1);
      out.push(<mesh key={`sm${i}`} geometry={GEO.sphereLo} material={basic('#d9d9e3', {transparent: true, opacity: 0.45 * (1 - s)})} position={[v.pos[0] * 1.1 + Math.sin(i + t) * 0.1, v.pos[1] + 0.2 + s * 1.6, v.pos[2] * 1.1]} scale={0.1 + s * 0.25} />);
    }
  }
  if (keyIn) {
    const drop = Math.max(0, 1.6 - (t - L[6]) * 6);
    out.push(
      <group key="keyblock" position={[0, R * 0.985 + drop, 0]}>
        <mesh geometry={GEO.cylC} material={glaze > 0.99 ? glazeMat : snowMat} scale={[0.5, 0.3, 0.5]} castShadow />
        {keyGlow > 0.01 && <mesh geometry={GEO.cylC} material={basic('#ffd84a', {transparent: true, opacity: 0.55 * keyGlow})} scale={[0.56, 0.34, 0.56]} />}
      </group>,
    );
  }
  // chinking puffs
  if (t > T.pack && t < T.pack + 1.6) {
    out.push(
      <Particles key="chink" n={24} seed={3} size={0.12} fn={(i) => {
        const b = BLOCKS[(i * 7) % BLOCKS.length];
        const s = clamp((t - T.pack - (i % 8) * 0.12) / 0.6);
        if (s <= 0 || s >= 1 || (cut > 0.5 && b.pos[2] > 0.15)) return null;
        return [b.pos[0] * (1.05 + s * 0.1), b.pos[1] + s * 0.2, b.pos[2] * (1.05 + s * 0.1)];
      }} />,
    );
  }
  return <>{out}</>;
};

// raised floor, tunnel, bench, lamp
const Interior: React.FC<{t: number}> = ({t}) => {
  const floor = prog(t, T.dig, T.dig + 0.6, 'out');
  const tunnel = prog(t, T.dig + 0.2, T.dig + 1.2, 'out');
  const trapGlow = kf(t, [[T.trap - 0.1, 0], [T.trap + 0.2, 1], [L[11] + 0.6, 1], [L[11] + 1.2, 0]]);
  const bench = prog(t, T.bench - 0.3, T.bench + 0.3, 'out');
  const lampOn = t >= T.light;
  const flick = lampOn ? 0.85 + 0.15 * Math.sin(t * 23) * Math.sin(t * 7.3) : 0;
  const snow = mat('#eef5fc', {rough: 0.9});
  return (
    <>
      {floor > 0 && <mesh geometry={GEO.cylC} material={snow} position={[0, 0.22 * floor, 0]} scale={[R * 0.9, 0.45 * floor, R * 0.9]} receiveShadow />}
      {tunnel > 0 && (
        <group position={[R * 0.9, 0, 0]}>
          {Array.from({length: 4}).map((_, i) => (
            <group key={i} position={[0.32 + i * 0.6, 0, 0]} scale={[1, Math.min(1, tunnel * 4 - i), 1]}>
              <mesh geometry={TUNNEL_SEG} material={mat('#f4f8ff', {rough: 0.85, side: THREE.DoubleSide})} rotation={[0, 0, Math.PI / 2]} position={[0, 0, 0]} castShadow receiveShadow />
            </group>
          ))}
          {trapGlow > 0.01 && <mesh geometry={GEO.box} material={basic('#ffd84a', {transparent: true, opacity: 0.35 * trapGlow})} position={[1.2, 0.35, 0]} scale={[2.6, 0.7, 1.6]} />}
        </group>
      )}
      {bench > 0 && (
        <group>
          <mesh geometry={GEO.box} material={snow} position={[-0.2, 0.47 + 0.25 * bench, -0.95]} scale={[2.6, 0.5 * bench, 1.1]} receiveShadow castShadow />
          {[[-1.0, -0.9], [-0.3, -1.0], [0.4, -0.85]].map(([x, z], i) => (
            <mesh key={i} geometry={GEO.sphere} material={mat(['#8a5a3c', '#a0704b', '#6b4b3a'][i], {rough: 1})} position={[x, 0.98, z]} scale={[0.55, 0.12 * bench, 0.45]} castShadow />
          ))}
        </group>
      )}
      {t >= L[11] - 0.6 && <group position={[0.75, 0.45, -0.55]} scale={pop(t, L[11] - 0.6, 0.4)}>
        <mesh geometry={GEO.sphere} material={mat('#7d7f88', {rough: 0.7})} scale={[0.26, 0.08, 0.16]} />
        {lampOn && (
          <>
            <mesh geometry={GEO.cone} material={basic('#ffb347')} position={[0, 0.12, 0]} scale={[0.05, 0.18 * flick, 0.05]} />
            <pointLight position={[0, 0.5, 0.2]} color="#ffb25a" intensity={9 * flick} distance={6} decay={1.5} />
            <mesh geometry={GEO.plane} material={basic('#ffb347', {map: flakeTex(), transparent: true, opacity: 0.5 * flick, additive: true})} position={[0, 0.16, 0.05]} scale={0.9} />
          </>
        )}
      </group>}
    </>
  );
};

/** Air shown as particles: cold (blue) rushing in and sinking into the tunnel; warm (orange) rising. */
const AirFX: React.FC<{t: number}> = ({t}) => {
  const out: React.ReactNode[] = [];
  if (t > T.crawl && t < L[10] + 0.5) {
    out.push(<Particles key="in" n={26} seed={7} size={0.09} color="#7fc8ff" fn={(i) => {
      const s = ((t - T.crawl) * 0.9 + rand(i) ) % 1;
      return [R + 1.4 - s * 3.2, 0.2 + rand(i * 3) * 0.9, (rand(i * 5) - 0.5) * 1.2];
    }} />);
  }
  if (t > T.sinks && t < L[11] + 1.0) {
    out.push(<Particles key="trap" n={30} seed={9} size={0.09} color="#7fc8ff" fn={(i) => {
      const s = clamp((t - T.sinks) * 0.8 - rand(i) * 0.6);
      const x = lerp(R * 0.7, R * 0.9 + 0.4 + rand(i * 3) * 1.8, s);
      const y = lerp(0.9, 0.1 + rand(i * 5) * 0.35, s);
      return [x, y, (rand(i * 7) - 0.5) * 1.0];
    }} />);
  }
  if (t > T.rises - 0.6 && t < L[13] + 0.6) {
    out.push(<Particles key="warm" n={22} seed={11} size={0.08} color="#ffb06a" fn={(i) => {
      const s = ((t - T.rises) * 0.35 + rand(i)) % 1;
      return [-1.4 + rand(i * 3) * 2.6, 0.6 + s * 2.2, -1.2 + rand(i * 5) * 1.4];
    }} />);
  }
  return <>{out}</>;
};

/** Snow-quality test blocks: crumbles / shatters / just right. */
const TestBlocks: React.FC<{t: number}> = ({t}) => {
  if (t < L[3] || t > L[4] + 0.3) return null;
  const fade = 1 - prog(t, L[4] - 0.2, L[4] + 0.3);
  const appear = (i: number) => pop(t, L[3] + 0.3 + i * 0.25, 0.35) * fade;
  const soft = prog(t, T.crumbles, T.crumbles + 0.5, 'in');
  const shatter = prog(t, T.shatters, T.shatters + 0.5, 'out');
  const good = kf(t, [[T.storm - 0.1, 0], [T.storm + 0.3, 1]]);
  const m = mat('#f4f8ff', {rough: 0.85});
  return (
    <group position={[2.0, 0, 2.6]}>
      <group position={[0, 0, 0]} scale={appear(0)}>
        <mesh geometry={BLK_GEO} material={m} position={[0, 0.2 * (1 - soft), 0]} scale={[1, 1 - soft * 0.9, 1]} castShadow />
        {soft > 0 && <Particles n={16} seed={1} size={0.07} fn={(i) => [Math.cos(i) * soft * 0.5, 0.05 + rand(i) * 0.3 * (1 - soft), Math.sin(i * 1.7) * soft * 0.4]} />}
      </group>
      <group position={[0.9, 0, 0]} scale={appear(1)}>
        {[[-1, 1], [1, 1], [-1, -1], [1, -1]].map(([a, b], i) => (
          <mesh key={i} geometry={rbox(0.29, 0.19, 0.33, 0.03)} material={m} position={[a * (0.15 + shatter * 0.35), 0.1 + (b > 0 ? 0.2 : 0) + shatter * 0.3 * (b > 0 ? 1 : 0.2) - shatter * shatter * 0.3, 0]} rotation={[0, 0, a * shatter * 0.9]} castShadow />
        ))}
      </group>
      <group position={[1.8, 0, 0]} scale={appear(2)}>
        <mesh geometry={BLK_GEO} material={good > 0.5 ? mat('#eafff2', {rough: 0.7, emissive: '#3dff9a', ei: 0.25 * good}) : m} position={[0, 0.2, 0]} castShadow />
      </group>
    </group>
  );
};

const Quarry: React.FC<{t: number}> = ({t}) => {
  if (t < L[2] || t > L[4] + 0.6) return null;
  const fade = 1 - prog(t, L[4], L[4] + 0.6);
  const m = mat('#f4f8ff', {rough: 0.85});
  return (
    <group position={[3.9, 0, 0.4]}>
      {[0, 1, 2].map((i) => {
        const rise = prog(t, L[2] + 0.3 + i * 0.5, L[2] + 0.7 + i * 0.5, 'out');
        return (
          <group key={i}>
            <mesh geometry={GEO.box} material={mat('#c9dbef', {rough: 1})} position={[i * 0.7 - 0.7, 0.004, 0.6]} scale={[0.62, 0.01, 0.36]} rotation={[0, 0, 0]} />
            <mesh geometry={BLK_GEO} material={m} position={[i * 0.7 - 0.7, -0.2 + rise * 0.45, 0.6 - rise * 0.2]} scale={fade} castShadow />
          </group>
        );
      })}
    </group>
  );
};

const PEAK = new THREE.ConeGeometry(1, 1, 6, 1);
const Mountains: React.FC = () => (
  <>
    {[[-18, -30, 9, 9], [-6, -34, 12, 11], [9, -32, 10, 8], [22, -28, 8, 9], [32, -20, 7, 6], [-28, -18, 7, 6], [2, -26, 6, 6]].map(([x, z, h, r], i) => (
      <group key={i} position={[x, h / 2 - 0.5, z]} rotation={[0, i * 0.7, 0]}>
        <mesh geometry={PEAK} material={mat(i % 2 ? '#b9cde6' : '#a9c0de', {rough: 0.9, flat: true})} scale={[r, h, r]} />
        <mesh geometry={PEAK} material={mat('#f7fbff', {rough: 0.8, flat: true})} position={[0, h * 0.28, 0]} scale={[r * 0.45, h * 0.45, r * 0.45]} />
      </group>
    ))}
    {[[-10, -14, 3], [6, -16, 2.4], [14, -10, 2], [-16, -8, 2.2]].map(([x, z, r], i) => (
      <mesh key={`d${i}`} geometry={GEO.sphere} material={mat('#eef4fb', {rough: 0.9})} position={[x, -r * 0.55, z]} scale={[r * 1.8, r, r * 1.4]} receiveShadow />
    ))}
  </>
);

// ---------------------------------------------------------------- the world
const World: React.FC<{t: number; cam: Cam}> = ({t, cam}) => {
  const dusk = kf(t, [[L[11] - 0.5, 0], [L[11] + 2.5, 1]]);
  const night = kf(t, [[L[15] - 0.2, 0], [L[15] + 1.8, 1]]);
  const sunI = 2.6 * (1 - dusk * 0.6) * (1 - night * 0.85);
  const sunC = dusk > 0.3 ? '#ffc79a' : '#fff4e2';
  const hero = heroState(t);
  const camPos = cam.pos;
  return (
    <>
      <hemisphereLight args={[night > 0.5 ? '#3a5a9a' : '#cfe6ff', '#f2f6fb', 0.9 - night * 0.45]} />
      <directionalLight position={[-9, 8 - dusk * 4, 6]} color={sunC} intensity={sunI} castShadow shadow-mapSize={[2048, 2048]} shadow-bias={-0.0004} shadow-normalBias={0.03} shadow-camera-left={-9} shadow-camera-right={9} shadow-camera-top={9} shadow-camera-bottom={-9} />
      <directionalLight position={[5, 6, 10]} color="#bcd4ff" intensity={0.35 + night * 0.35} />
      {/* sky shells */}
      <mesh geometry={GEO.sphere} material={basic('#ffffff', {map: skyTex('day'), side: THREE.BackSide})} scale={60} renderOrder={-10} />
      {dusk > 0 && <mesh geometry={GEO.sphere} material={basic('#ffffff', {map: skyTex('dusk'), side: THREE.BackSide, transparent: true, opacity: dusk * (1 - night)})} scale={59} renderOrder={-9} />}
      {night > 0 && <mesh geometry={GEO.sphere} material={basic('#ffffff', {map: skyTex('night'), side: THREE.BackSide, transparent: true, opacity: night})} scale={58} renderOrder={-8} />}
      {night > 0 &&
        [0, 1, 2].map((i) => (
          <mesh key={i} geometry={GEO.plane} material={basic('#ffffff', {map: auroraTex(), transparent: true, opacity: 0.75 * night, additive: true, side: THREE.DoubleSide})} position={[-12 + i * 12 + Math.sin(t * 0.3 + i) * 2, 9.5 + i * 0.8, -30]} rotation={[0.2, (i - 1) * 0.3, Math.sin(t * 0.2 + i) * 0.1]} scale={[34, 14, 1]} renderOrder={-5} />
        ))}
      {night > 0 && <Particles n={80} seed={21} size={0.12} opacity={night} fn={(i) => [-40 + rand(i) * 80, 12 + rand(i * 3) * 30, -50]} />}
      <mesh geometry={GEO.plane} material={mat('#ffffff', {map: snowTex(), rough: 0.9})} rotation={[-Math.PI / 2, 0, 0]} scale={[120, 120, 1]} receiveShadow />
      <Mountains />
      {/* the pit you start in */}
      {t < L[2] + 0.5 && (
        <group position={[2.6, 0.01, 2.0]} scale={1 - prog(t, L[2], L[2] + 0.5)}>
          <mesh geometry={GEO.circle} material={mat('#b9cde4', {rough: 1})} rotation={[-Math.PI / 2, 0, 0]} scale={0.75} />
          <mesh geometry={PIT_RIM} material={mat('#f4f8ff', {rough: 0.9})} rotation={[-Math.PI / 2, 0, 0]} />
        </group>
      )}
      <Igloo t={t} />
      <Interior t={t} />
      <AirFX t={t} />
      <TestBlocks t={t} />
      <Quarry t={t} />
      <WindStreaks t={t} t0={L[1] + 0.2} t1={L[2]} />
      <WindStreaks t={t} t0={T.whistles - 0.2} t1={T.pack} y={0.8} z={0.6} />
      <WindStreaks t={t} t0={T.wind2 - 0.2} t1={L[12]} y={1.4} z={2.6} />
      <Snowfall t={t} cam={camPos} density={t < L[2] ? 1.4 : night > 0 ? 0.5 : 0.8} />
      {/* characters + signs (flat cutouts) */}
      <Billboard p={hero.p} h={hero.lie ? 1.25 : 1.45} aspect={512 / 640} tex={heroTex(hero.expr, hero.pose)} cam={camPos} lie={hero.lie} tilt={hero.tilt} />
      <mesh geometry={GEO.circle} material={basic('#000000', {transparent: true, opacity: 0.18})} position={[hero.p[0], 0.012 + Math.max(0, hero.p[1]), hero.p[2]]} rotation={[-Math.PI / 2, 0, 0]} scale={[0.45, 0.3, 1]} />
      {hero.snowcap > 0 && <mesh geometry={GEO.sphere} material={mat('#ffffff', {rough: 0.8})} position={[hero.p[0], hero.p[1] + 1.38 + hero.snowcap * 0.06, hero.p[2]]} scale={[0.42 * hero.snowcap, 0.16 * hero.snowcap, 0.42 * hero.snowcap]} />}
      {hero.zzz && <Billboard p={[hero.p[0] + 0.5, hero.p[1] + 0.7 + Math.sin(t * 2) * 0.05, hero.p[2]]} h={0.5} aspect={1} tex={zzzTex()} cam={camPos} />}
      {t > T.forty && t < L[2] + 0.4 && <Billboard p={[4.1, 0, 2.2]} h={1.1 * pop(t, T.forty, 0.4)} aspect={1.6} tex={signTex('-40°C', '= -40°F')} cam={camPos} />}
      {t > L[8] + 0.3 && t < L[9] && <Billboard p={[2.2, 0, 2.0]} h={0.9 * pop(t, L[8] + 0.3, 0.4)} aspect={1.6} tex={signTex('~90%', 'AIR')} cam={camPos} />}
      {t > T.outside && t < T.inside && <Billboard p={[0.5, 0, 4.9]} h={0.95 * pop(t, T.outside, 0.4)} aspect={1.6} tex={signTex('OUTSIDE', '-40°', '#1f5fa8')} cam={camPos} />}
      {t > T.inside && t < L[14] && <Billboard p={[0.5, 0, 4.9]} h={0.95 * pop(t, T.inside, 0.4)} aspect={1.6} tex={signTex('INSIDE', 'ABOVE 0°', '#c2541b')} cam={camPos} />}
      {t > T.window && <Billboard p={[-0.25, 0, 3.6]} h={0.8 * pop(t, L[15] + 1.0, 0.5)} aspect={1} tex={huskyTex()} cam={camPos} />}
      {t > T.furs && (
        <group position={[R + 2.0 - prog(t, T.furs, T.furs + 1.2) * 1.0, 0.12, 0.2]} scale={pop(t, T.furs, 0.4)}>
          {[[-0.2, 0], [0.2, 0.1], [0, -0.15]].map(([x, z], i) => (
            <mesh key={i} geometry={GEO.sphere} material={mat(['#8a5a3c', '#a0704b', '#6b4b3a'][i], {rough: 1})} position={[x, i * 0.06, z]} scale={[0.4, 0.12, 0.32]} castShadow />
          ))}
        </group>
      )}
    </>
  );
};

type HeroState = {p: V3; expr: Expr; pose: Pose2; lie?: boolean; tilt: number; snowcap: number; zzz?: boolean};
const heroState = (t: number): HeroState => {
  const bob = (amp: number) => Math.abs(Math.sin(t * 9)) * amp;
  const base: HeroState = {p: [2.6, -0.45, 2.0], expr: 'happy', pose: 'wave', tilt: 0, snowcap: 0};
  if (t < L[1]) return {...base, p: [2.6, -0.45 + pop(t, 0.6, 0.5) * 0.1, 2.0]};
  if (t < L[2]) return {...base, expr: 'cold', pose: 'idle', snowcap: prog(t, L[1] + 0.4, L[2] - 0.5), tilt: Math.sin(t * 40) * 0.03};
  if (t < L[3]) {
    const s = prog(t, L[2], L[2] + 0.5);
    return {...base, p: [lerp(2.6, 3.0, s), lerp(-0.45, 0, s) + bob(0.04), lerp(2.0, 1.5, s)], expr: 'proud', pose: 'knife'};
  }
  if (t < L[4]) return {p: [1.3, 0, 2.9], expr: t > T.storm ? 'happy' : t > T.crumbles ? 'worried' : 'neutral', pose: 'idle', tilt: 0, snowcap: 0};
  if (t < L[5]) return {p: [3.2, 0, 2.3], expr: t > T.falls ? 'shock' : 'proud', pose: 'idle', tilt: 0, snowcap: 0};
  if (t < L[7]) return {p: [2.3, 0, 1.5], expr: t > L[6] ? 'proud' : 'happy', pose: t < L[6] ? 'scoop' : 'idle', tilt: 0, snowcap: 0};
  if (t < L[8]) return {p: [2.7, 0, 1.7], expr: t < T.pack ? 'cold' : 'happy', pose: 'scoop', tilt: Math.sin(t * 6) * 0.04, snowcap: 0};
  if (t < L[9]) return {p: [2.9, 0, 2.2], expr: 'neutral', pose: 'idle', tilt: 0, snowcap: 0};
  if (t < L[10]) {
    const s = prog(t, T.crawl, T.crawl + 1.4);
    return {p: [lerp(3.6, 0.6, s), 0, lerp(0.4, 0.2, s)], expr: s > 0.8 ? 'cold' : 'neutral', pose: 'idle', tilt: Math.sin(t * 9) * 0.06 * (s < 1 ? 1 : 0), snowcap: 0};
  }
  if (t < L[12]) return {p: [-0.3, 0.45, 0.3], expr: t > T.light ? 'happy' : 'proud', pose: 'idle', tilt: 0, snowcap: 0};
  if (t < L[13]) return {p: [-0.25, 1.08, -0.45], expr: 'sleep', pose: 'idle', lie: true, tilt: 0, snowcap: 0, zzz: true};
  if (t < L[14]) return {p: [2.6, 0, 2.4], expr: 'proud', pose: 'idle', tilt: 0, snowcap: 0};
  if (t < L[15]) return {p: [2.4, 0, 2.2], expr: t > T.never ? 'shock' : 'neutral', pose: 'idle', tilt: 0, snowcap: 0};
  return {p: [-0.9, 0, 2.9], expr: 'happy', pose: 'wave', tilt: Math.sin(t * 5) * 0.05, snowcap: 0};
};

// ---------------------------------------------------------------- captions
const KEYWORDS = ['key', 'block.', 'cold', 'trap.', 'igloo.', 'forty.', 'spiral,', 'shelter!', 'congratulations!'];
const Caption: React.FC<{t: number}> = ({t}) => {
  let idx = -1;
  for (let i = 0; i < WORDS.length; i++) if (WORDS[i].start <= t) idx = i;
  if (idx < 0) return null;
  const w = WORDS[idx];
  if (t > w.end + 0.6) return null;
  const s = pop(t, w.start, 0.22);
  const hot = KEYWORDS.includes(w.w.toLowerCase()) || (w.w.toLowerCase() === 'block.' && WORDS[idx - 1]?.w.toLowerCase() === 'key');
  return (
    <div style={{position: 'absolute', top: 1150, width: W, textAlign: 'center', transform: `scale(${0.85 + 0.15 * s})`}}>
      <span style={{fontFamily: "'Inter', sans-serif", fontWeight: 900, fontSize: 92, color: hot ? '#ffd84a' : '#ffffff', WebkitTextStroke: '14px #111', paintOrder: 'stroke fill', letterSpacing: 0.5}}>{w.w.replace(/[,]/g, '')}</span>
    </div>
  );
};

/** "Trapped air" magnifier (2D overlay). */
const Magnifier: React.FC<{t: number}> = ({t}) => {
  if (t < L[8] || t > L[9] - 0.1) return null;
  const s = pop(t, L[8] + 0.15, 0.4);
  const o = Math.min(1, (L[9] - 0.1 - t) / 0.3);
  return (
    <div style={{position: 'absolute', left: 290, top: 380, width: 500, height: 500, borderRadius: '50%', border: '16px solid #2b2b36', background: '#eaf4ff', overflow: 'hidden', transform: `scale(${s})`, opacity: o, boxShadow: '0 20px 60px rgba(0,0,0,0.35)'}}>
      {Array.from({length: 26}).map((_, i) => (
        <div key={i} style={{position: 'absolute', left: rand(i) * 440, top: ((rand(i * 3) * 440 - (t - L[8]) * 30 * (1 + rand(i * 5))) % 460 + 460) % 460, width: 24 + rand(i * 7) * 50, height: 24 + rand(i * 7) * 50, borderRadius: '50%', border: '5px solid #7fb4e6', background: 'rgba(255,255,255,0.7)'}} />
      ))}
      <div style={{position: 'absolute', bottom: 40, width: '100%', textAlign: 'center', fontFamily: "'Inter', sans-serif", fontWeight: 900, fontSize: 48, color: '#1f5fa8'}}>AIR POCKETS</div>
    </div>
  );
};

const SFX = (at: number, src: string, vol = 0.6) => ({at, src, vol});
const CUES = [
  SFX(0.1, 'whoosh.wav', 0.5),
  ...L.slice(1).map((x) => SFX(x + 0.1, 'whoosh.wav', 0.25)),
  SFX(T.forty, 'pop.wav', 0.5),
  SFX(L[2] + 0.35, 'bounce.wav'), SFX(L[2] + 0.85, 'bounce.wav'), SFX(L[2] + 1.35, 'bounce.wav'),
  SFX(T.crumbles, 'flutter.wav', 0.7), SFX(T.shatters, 'ice.wav', 0.8), SFX(T.storm, 'ding.wav', 0.5),
  SFX(T.falls, 'slam.wav', 0.8),
  ...Array.from({length: 12}).map((_, i) => SFX(L[5] + 0.3 + i * ((L[6] - 0.6 - L[5]) / 12), 'bounce.wav', 0.35)),
  SFX(L[6] + 0.15, 'slam.wav', 0.6), SFX(T.key, 'sparkle.wav', 0.5),
  SFX(T.pack, 'flutter.wav', 0.5),
  SFX(T.trap, 'sparkle.wav', 0.5), SFX(T.light, 'click.wav', 0.6), SFX(T.melts, 'sparkle.wav', 0.4),
  SFX(T.outside, 'pop.wav', 0.5), SFX(T.inside, 'pop.wav', 0.5), SFX(T.window, 'pop.wav', 0.5),
  SFX(T.congrats, 'ding.wav', 0.6),
];

export const IglooBuild: React.FC<{music?: boolean}> = ({music = true}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  const cam = camAt(t);
  return (
    <AbsoluteFill style={{background: '#000'}}>
      <Stage cam={cam} w={W} h={H} far={140} bg="#bfe1f7">
        <World t={t} cam={cam} />
      </Stage>
      <Magnifier t={t} />
      <Caption t={t} />
      <Audio src={staticFile('audio/build/igloo-vo.wav')} volume={1} />
      {music && <Audio src={staticFile('audio/build/build-music.wav')} volume={0.16} />}
      <Audio src={staticFile('audio/build/wind.wav')} volume={0.12} />
      {CUES.map((c, i) => (
        <Sequence key={i} from={Math.round(c.at * fps)} layout="none">
          <Audio src={staticFile(`audio/${c.src.includes('/') ? c.src : (c.src === 'ice.wav' ? 'build/ice.wav' : c.src)}`)} volume={0.45 * c.vol} />
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};
