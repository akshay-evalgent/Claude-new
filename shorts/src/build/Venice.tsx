/**
 * BUILD-03 "How to build a city on water" (Venice) — 2.5D explainer, same engine as BUILD-01/02.
 */
import React from 'react';
import * as THREE from 'three';
import {AbsoluteFill, Audio, Sequence, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import timing from './venice-timing.json';
import {Stage, Cam} from '../three/Stage';
import {GEO, V3, basic, mat, rbox} from '../three/core';
import {clamp, ease, kf, lerp, pop, prog, rand} from '../lib/anim';
import {Billboard, Expr, Pose2, heroTex, invaderTex, signTex} from './Sprites';

const W = 1080;
const H = 1920;
export const VENICE_DURATION = Math.ceil((timing.duration + 2.0) * 30) / 30;
const L = timing.lineStarts as number[];
type Word = {w: string; line: number; start: number; end: number};
const WORDS = timing.words as Word[];
const norm = (s: string) => s.toLowerCase().replace(/[^a-z0-9]/g, '');
const at = (word: string, after = 0) => WORDS.find((w) => norm(w.w) === norm(word) && w.start >= after)?.start ?? after;
const T = {
  invaders: at('invaders'),
  safe: at('safe'),
  cant: at("can't"),
  hammer: at('hammer'),
  clay: at('clay'),
  piles: at('piles'),
  rots: at('rots'),
  oxygen: at('oxygen'),
  stone: at('stone', L[2]),
  church: at('church'),
  pack: at('pack'),
  million: at('million'),
  planks: at('planks'),
  white: at('white'),
  istrian: at('istrian'),
  brick: at('brick'),
  next: at('next'),
  hundred: at('hundred'),
  water6: at('water', L[6]),
  canals: at('canals'),
  poles: at('poles', L[7]),
  mistake: at('mistake'),
  parking: at('parking'),
  bridges: at('bridges'),
  gondola: at('gondola'),
  congrats: at('congratulations'),
};

// ---------------------------------------------------------------- textures
const tcache = new Map<string, THREE.Texture>();
const ctex = (key: string, w: number, h: number, draw: (c: CanvasRenderingContext2D) => void, rep?: [number, number]) => {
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
    t.repeat.set(...rep);
  }
  tcache.set(key, t);
  return t;
};
const skyTex = (k: 'day' | 'gold') =>
  ctex(`vsky-${k}`, 64, 512, (c) => {
    const s = k === 'day' ? ['#5aa9e6', '#bfe1f7', '#f3f6f0'] : ['#4a6fb0', '#f3b98a', '#ffcf8a'];
    const g = c.createLinearGradient(0, 0, 0, 512);
    g.addColorStop(0, s[0]);
    g.addColorStop(0.6, s[1]);
    g.addColorStop(1, s[2]);
    c.fillStyle = g;
    c.fillRect(0, 0, 64, 512);
  });
const waterTex = () =>
  ctex(
    'lagoon',
    256,
    256,
    (c) => {
      c.fillStyle = '#4c98bd';
      c.fillRect(0, 0, 256, 256);
      for (let i = 0; i < 70; i++) {
        c.strokeStyle = `rgba(255,255,255,${0.12 + rand(i) * 0.18})`;
        c.lineWidth = 2;
        c.beginPath();
        const x = rand(i * 3) * 256;
        const y = rand(i * 5) * 256;
        c.moveTo(x, y);
        c.quadraticCurveTo(x + 10, y - 4, x + 20, y);
        c.stroke();
      }
    },
    [14, 14],
  );
const brickTex = () =>
  ctex(
    'vbrick',
    256,
    256,
    (c) => {
      c.fillStyle = '#d8cbbd';
      c.fillRect(0, 0, 256, 256);
      for (let r = 0; r < 8; r++)
        for (let k = 0; k < 4; k++) {
          c.fillStyle = `rgb(${232 + rand(r * 9 + k) * 22},${196 + rand(r * 3 + k) * 30},${170 + rand(r * 5 + k) * 25})`;
          c.fillRect(k * 64 + (r % 2) * 32 + 3, r * 32 + 3, 58, 26);
        }
    },
    [3, 3],
  );
const facadeTex = (hue: string) =>
  ctex(`facade-${hue}`, 256, 256, (c) => {
    c.fillStyle = hue;
    c.fillRect(0, 0, 256, 256);
    for (let r = 0; r < 3; r++)
      for (let k = 0; k < 3; k++) {
        const x = 30 + k * 76;
        const y = 34 + r * 76;
        c.fillStyle = '#ffffff';
        c.fillRect(x - 6, y - 6, 48, 64);
        c.fillStyle = '#2b3b55';
        c.beginPath();
        c.moveTo(x, y + 52);
        c.lineTo(x, y + 14);
        c.quadraticCurveTo(x + 18, y - 6, x + 36, y + 14);
        c.lineTo(x + 36, y + 52);
        c.fill();
      }
  });
const stripeTex = (col: string) =>
  ctex(
    `stripe-${col}`,
    32,
    128,
    (c) => {
      for (let i = 0; i < 8; i++) {
        c.fillStyle = i % 2 ? '#ffffff' : col;
        c.fillRect(0, i * 16, 32, 16);
      }
    },
    [1, 1],
  );
const mix = (a: string, b: string, p: number) => '#' + new THREE.Color(a).lerp(new THREE.Color(b), clamp(p)).getHexString();

// ---------------------------------------------------------------- layout
const ISL = {x0: -3.3, x1: 3.3, z0: -3.0, z1: 2.2, top: 0.12, mud: -2.2, clay: -3.4};
const FRONT_PILES = Array.from({length: 9}).map((_, i) => lerp(-2.8, 2.8, i / 8));
const BRUSH: [number, number][] = [];
for (let i = 0; i < 13; i++) for (let j = 0; j < 8; j++) BRUSH.push([lerp(-3.0, 3.0, i / 12), lerp(-2.8, -0.15, j / 7)]);
const PILE = new THREE.CylinderGeometry(0.1, 0.08, 1, 10);
const PILE_THIN = new THREE.CylinderGeometry(0.07, 0.07, 1, 8);
const ARCH = new THREE.TorusGeometry(0.85, 0.16, 8, 20, Math.PI);
type Isle = {cx: number; cz: number; order: number; seed: number};
const ISLES: Isle[] = [];
for (let i = -2; i <= 2; i++)
  for (let j = -2; j <= 0; j++) {
    if (i === 0 && j === 0) continue;
    ISLES.push({cx: i * 8.2, cz: -0.4 + j * 6.6, order: Math.abs(i) + Math.abs(j) + rand(i * 7 + j) * 0.5, seed: i * 31 + j * 7});
  }
ISLES.sort((a, b) => a.order - b.order);
const HUES = ['#e8a87c', '#d97b66', '#f2d0a4', '#c98f6a', '#e6c07a', '#b9806a'];

// ---------------------------------------------------------------- camera
type Key = {t: number; pos: V3; tgt: V3};
const KEYS: Key[] = [
  {t: 0, pos: [10, 12, 22], tgt: [-3, 0, -2]},
  {t: 2.6, pos: [1.6, 2.6, 9.0], tgt: [-1.6, 0.9, -4.0]},
  {t: L[1] + 0.7, pos: [1.0, 0.8, 8.8], tgt: [0, -1.0, -0.2]},
  {t: L[2] + 0.7, pos: [1.6, -0.2, 6.0], tgt: [0.4, -1.4, 0]},
  {t: L[3] + 0.7, pos: [2.6, 6.4, 6.8], tgt: [0, 0.2, -1.4]},
  {t: L[4] + 0.7, pos: [6.2, 3.0, 8.8], tgt: [0, 1.0, -1.2]},
  {t: L[5] + 0.8, pos: [5, 24, 24], tgt: [0, 0, -3]},
  {t: L[6] + 0.7, pos: [4.1, 3.4, 11.5], tgt: [4.1, 0.4, -2]},
  {t: L[7] + 0.6, pos: [2.6, 2.4, 9.0], tgt: [0.6, 0.8, 2.6]},
  {t: L[8] + 0.6, pos: [6.6, 3.6, 11.0], tgt: [1.0, 0.8, 1.5]},
];
const camAt = (t: number): Cam => {
  let i = KEYS.findIndex((k) => k.t > t);
  if (i < 0) {
    const s = t - KEYS[KEYS.length - 1].t;
    const a = 0.53 - s * 0.04;
    const r = 11 + s * 0.35;
    return {pos: [1.0 + Math.sin(a) * r, 3.6 + s * 0.2, 1.5 + Math.cos(a) * r], target: [1.0, 0.8, 1.5], fov: 40};
  }
  if (i === 0) i = 1;
  const a = KEYS[i - 1];
  const b = KEYS[i];
  const dur = Math.min(b.t - a.t, 1.7);
  const p = ease('inOut', clamp((t - (b.t - dur)) / dur));
  const drift = Math.sin(t * 0.35) * 0.15;
  return {
    pos: [lerp(a.pos[0], b.pos[0], p) + drift, lerp(a.pos[1], b.pos[1], p), lerp(a.pos[2], b.pos[2], p) + drift * 0.5],
    target: [lerp(a.tgt[0], b.tgt[0], p), lerp(a.tgt[1], b.tgt[1], p), lerp(a.tgt[2], b.tgt[2], p)],
    fov: 40,
  };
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

/** The main island, cut open like a diorama until the city spreads out. */
const MainIsland: React.FC<{t: number}> = ({t}) => {
  const closed = t > L[5] + 0.3;
  const zFront = closed ? ISL.z1 : 0;
  const clayGlow = kf(t, [[T.clay - 0.1, 0], [T.clay + 0.2, 1], [T.piles + 0.6, 1], [T.piles + 1.2, 0]]);
  const mud = mat('#7a5a3e', {rough: 1});
  const clay = mat('#8f8f9e', {rough: 1, emissive: '#ffd84a', ei: 0.35 * clayGlow});
  const depth = zFront - ISL.z0;
  const cz = (zFront + ISL.z0) / 2;
  const w = ISL.x1 - ISL.x0;
  const petrify = prog(t, T.stone - 0.4, T.stone + 0.8);
  const wood = mix('#8a5a3c', '#a3a3ad', petrify);
  const brushN = t < T.pack ? 0 : Math.floor(kf(t, [[T.pack, 0], [T.pack + 1.6, BRUSH.length, 'linear']]));
  const planks = prog(t, T.planks - 0.1, T.planks + 0.6, 'out');
  const istr = prog(t, T.white - 0.1, T.white + 0.6, 'out');
  const istrGlow = kf(t, [[T.istrian - 0.1, 0], [T.istrian + 0.2, 1], [T.brick - 0.2, 1], [T.brick + 0.3, 0]]);
  const walls = prog(t, T.brick, T.brick + 1.6, 'out');
  return (
    <group>
      <mesh geometry={GEO.box} material={mud} position={[0, (ISL.top + ISL.mud) / 2, cz]} scale={[w, ISL.top - ISL.mud, depth]} receiveShadow />
      <mesh geometry={GEO.box} material={clay} position={[0, (ISL.mud + ISL.clay) / 2, cz]} scale={[w, ISL.mud - ISL.clay, depth]} receiveShadow />
      <mesh geometry={GEO.box} material={mat('#9c7b56', {rough: 1})} position={[0, ISL.top + 0.01, cz]} scale={[w, 0.02, depth]} receiveShadow />
      {/* front row of piles on the cut face */}
      {!closed &&
        FRONT_PILES.map((x, i) => {
          const s = t < T.hammer ? 0 : prog(t, T.hammer + i * 0.22, T.hammer + 0.5 + i * 0.22, 'in');
          const len = 2.75;
          const top = lerp(ISL.top + 2.9, ISL.top + 0.15, s);
          if (t < T.hammer - 0.3) return null;
          return <mesh key={i} geometry={PILE} material={mat(wood, {rough: 0.9})} position={[x, top - len / 2, 0.11]} scale={[1, len, 1]} castShadow />;
        })}
      {/* hairbrush of pile tops */}
      {BRUSH.slice(0, brushN).map(([x, z], i) => (
        <mesh key={`b${i}`} geometry={PILE_THIN} material={mat(wood, {rough: 0.9})} position={[x, ISL.top + 0.08 - (planks > 0 ? 0.05 : 0), z]} scale={[1, 0.18, 1]} />
      ))}
      {planks > 0 &&
        Array.from({length: 7}).map((_, i) => (
          <mesh key={`p${i}`} geometry={rbox(6.4, 0.06, 0.36, 0.02)} material={mat('#a0704b', {rough: 0.8})} position={[0, ISL.top + 0.2 + (1 - planks) * 1.2, lerp(-2.75, -0.25, i / 6)]} castShadow />
        ))}
      {istr > 0 && <mesh geometry={GEO.box} material={mat('#f4f2ec', {rough: 0.5, emissive: '#ffd84a', ei: 0.4 * istrGlow})} position={[0, ISL.top + 0.38, -1.5]} scale={[6.1 * istr, 0.3, 2.7]} castShadow receiveShadow />}
      {walls > 0 && (
        <group position={[0, ISL.top + 0.53, -1.6]}>
          <mesh geometry={GEO.box} material={mat('#ffffff', {map: brickTex(), rough: 0.9})} position={[0, 1.35 * walls, 0]} scale={[4.6, 2.7 * walls, 2.0]} castShadow receiveShadow />
          {walls > 0.95 && <mesh geometry={GEO.plane} material={mat('#ffffff', {map: facadeTex('#e8a87c'), rough: 0.9})} position={[0, 1.35, 1.01]} scale={[4.6, 2.7, 1]} />}
          {walls > 0.95 && <mesh geometry={GEO.box} material={mat('#b5523b', {rough: 0.8})} position={[0, 2.78, 0]} scale={[4.8, 0.16, 2.2]} castShadow />}
        </group>
      )}
    </group>
  );
};

const SinkingHouse: React.FC<{t: number}> = ({t}) => {
  if (t < L[1] || t > T.hammer + 0.2) return null;
  const sink = prog(t, T.cant, T.cant + 1.2, 'in');
  const o = 1 - prog(t, T.hammer - 0.2, T.hammer + 0.2);
  return (
    <group position={[0.4, ISL.top - sink * 0.7, -1.4]} rotation={[0, 0, sink * 0.35]} scale={pop(t, L[1] + 0.1, 0.4) * o}>
      <mesh geometry={GEO.box} material={mat('#e8a87c', {rough: 0.9})} position={[0, 0.5, 0]} scale={[1.2, 1.0, 1.0]} castShadow />
      <mesh geometry={GEO.cone} material={mat('#b5523b', {rough: 0.8})} position={[0, 1.25, 0]} rotation={[0, Math.PI / 4, 0]} scale={[1.0, 0.5, 1.0]} castShadow />
    </group>
  );
};

const SinkingChurch: React.FC<{t: number}> = ({t}) => {
  if (t < T.church - 0.1 || t > T.pack + 0.4) return null;
  const tip = prog(t, T.church + 0.5, T.church + 1.4, 'in');
  const o = 1 - prog(t, T.pack, T.pack + 0.4);
  return (
    <group position={[0, ISL.top - tip * 0.5, -1.4]} rotation={[tip * 0.25, 0, -tip * 0.5]} scale={pop(t, T.church - 0.1, 0.4) * o}>
      <mesh geometry={PILE} material={mat('#8a5a3c')} position={[0, -0.5, 0]} scale={[1, 1, 1]} />
      <mesh geometry={GEO.box} material={mat('#f4f2ec', {rough: 0.7})} position={[0, 0.6, 0]} scale={[1.6, 1.2, 1.6]} castShadow />
      <mesh geometry={GEO.cylC} material={mat('#f4f2ec', {rough: 0.7})} position={[0, 1.45, 0]} scale={[0.6, 0.5, 0.6]} castShadow />
      <mesh geometry={GEO.sphere} material={mat('#9fb6c8', {rough: 0.5})} position={[0, 1.7, 0]} scale={[0.6, 0.55, 0.6]} castShadow />
    </group>
  );
};

const City: React.FC<{t: number}> = ({t}) => {
  if (t < T.next - 0.2) return null;
  const span = Math.max(1.5, T.hundred + 1.2 - T.next);
  return (
    <>
      {ISLES.map((is, k) => {
        const s = pop(t, T.next + (k / ISLES.length) * span, 0.45);
        if (s <= 0) return null;
        const nB = 2 + Math.floor(rand(is.seed) * 3);
        return (
          <group key={k} position={[is.cx, 0, is.cz]} scale={[1, s, 1]}>
            <mesh geometry={GEO.box} material={mat('#9c7b56', {rough: 1})} position={[0, ISL.top / 2 - 0.4, 0]} scale={[6.6, ISL.top + 0.8, 5.2]} receiveShadow />
            <mesh geometry={GEO.box} material={mat('#f4f2ec', {rough: 0.6})} position={[0, ISL.top + 0.15, 0]} scale={[6.4, 0.3, 5.0]} receiveShadow />
            {Array.from({length: nB}).map((_, b) => {
              const hgt = 1.6 + rand(is.seed + b) * 1.6;
              const bx = lerp(-2.0, 2.0, nB === 1 ? 0.5 : b / (nB - 1));
              const hue = HUES[(is.seed + b * 3 + 60) % HUES.length];
              return (
                <group key={b} position={[bx, ISL.top + 0.3, -0.3 + (b % 2) * 0.6]}>
                  <mesh geometry={GEO.box} material={mat(hue, {rough: 0.9})} position={[0, hgt / 2, 0]} scale={[1.8, hgt, 2.6]} castShadow receiveShadow />
                  <mesh geometry={GEO.plane} material={mat('#ffffff', {map: facadeTex(hue), rough: 0.9})} position={[0, hgt / 2, 1.31]} scale={[1.8, hgt, 1]} />
                  <mesh geometry={GEO.box} material={mat('#b5523b', {rough: 0.8})} position={[0, hgt + 0.08, 0]} scale={[1.9, 0.16, 2.7]} castShadow />
                </group>
              );
            })}
            {rand(is.seed * 3) > 0.7 && (
              <group position={[2.4, ISL.top + 0.3, 1.6]}>
                <mesh geometry={GEO.box} material={mat('#e6c07a', {rough: 0.8})} position={[0, 1.8, 0]} scale={[0.6, 3.6, 0.6]} castShadow />
                <mesh geometry={GEO.cone} material={mat('#5d7f5a', {rough: 0.7})} position={[0, 4.0, 0]} scale={[0.5, 0.8, 0.5]} />
              </group>
            )}
          </group>
        );
      })}
    </>
  );
};

const CanalGlow: React.FC<{t: number}> = ({t}) => {
  const g = kf(t, [[T.canals - 0.1, 0], [T.canals + 0.2, 1], [L[7] - 0.2, 1], [L[7] + 0.4, 0]]);
  if (g <= 0) return null;
  const m = basic('#ffd84a', {transparent: true, opacity: 0.4 * g});
  return (
    <>
      {[-12.3, -4.1, 4.1, 12.3].map((x) => (
        <mesh key={`x${x}`} geometry={GEO.plane} material={m} position={[x, 0.03, -3.7]} rotation={[-Math.PI / 2, 0, 0]} scale={[1.4, 26, 1]} />
      ))}
      {[-10.1, -3.5, 2.9].map((z) => (
        <mesh key={`z${z}`} geometry={GEO.plane} material={m} position={[0, 0.03, z]} rotation={[-Math.PI / 2, 0, 0]} scale={[42, 1.2, 1]} />
      ))}
    </>
  );
};

const Gondola: React.FC<{p: V3; yaw: number; cam: V3; hero?: boolean; t: number}> = ({p, yaw, cam, hero, t}) => (
  <group position={p}>
    <group rotation={[0, yaw, 0]}>
      <mesh geometry={GEO.sphere} material={mat('#1b1b22', {rough: 0.3})} position={[0, 0.12, 0]} scale={[0.32, 0.16, 1.9]} castShadow />
      <mesh geometry={GEO.box} material={mat('#c9a24a', {rough: 0.4, metal: 0.5})} position={[0, 0.42, 1.75]} rotation={[0.5, 0, 0]} scale={[0.05, 0.4, 0.05]} />
    </group>
    {hero && <Billboard p={[0, 0.2, 0]} h={1.3} aspect={512 / 640} tex={heroTex('happy', t > T.congrats ? 'wave' : 'idle', 'venice')} cam={cam} />}
  </group>
);

const MooringPoles: React.FC<{t: number}> = ({t}) => {
  if (t < L[7] - 0.4) return null;
  const glow = kf(t, [[T.mistake - 0.1, 0], [T.mistake + 0.2, 1], [T.parking + 0.8, 1], [T.parking + 1.4, 0]]);
  const poles: [number, number, string][] = [[-1.8, 2.75, '#c0392b'], [-1.2, 2.75, '#c0392b'], [0.4, 2.8, '#2f6fa8'], [1.0, 2.8, '#2f6fa8'], [2.4, 2.75, '#c0392b']];
  return (
    <>
      {poles.map(([x, z, c], i) => (
        <group key={i} position={[x, 0, z]} scale={[1, pop(t, L[7] - 0.4 + i * 0.1, 0.4), 1]}>
          <mesh geometry={PILE} material={mat('#ffffff', {map: stripeTex(c), rough: 0.6, emissive: '#ffd84a', ei: 0.4 * glow})} position={[0, 0.6, 0]} scale={[1.1, 2.0, 1.1]} castShadow />
          <mesh geometry={GEO.sphere} material={mat(c, {rough: 0.4})} position={[0, 1.62, 0]} scale={0.12} />
        </group>
      ))}
      {t > T.parking - 0.2 &&
        [[-1.5, 3.2], [0.7, 3.25]].map(([x, z], i) => (
          <group key={`bt${i}`} position={[x, 0, z]} scale={pop(t, T.parking - 0.2 + i * 0.2, 0.4)}>
            <mesh geometry={GEO.sphere} material={mat(i ? '#2f6fa8' : '#f4f2ec', {rough: 0.5})} position={[0, 0.1, 0]} scale={[0.7, 0.15, 0.28]} castShadow />
          </group>
        ))}
    </>
  );
};

const Bridges: React.FC<{t: number}> = ({t}) => {
  if (t < T.bridges - 0.1) return null;
  const spots: [number, number, number][] = [[4.1, -0.4, Math.PI / 2], [-4.1, -0.4, Math.PI / 2], [0, 2.9, 0], [8.2, 2.9, 0], [-8.2, -3.5, 0], [4.1, -7.0, Math.PI / 2]];
  return (
    <>
      {spots.map(([x, z, r], i) => (
        <group key={i} position={[x, 0.15, z]} rotation={[0, r, 0]} scale={pop(t, T.bridges + i * 0.12, 0.4)}>
          <mesh geometry={ARCH} material={mat('#f4f2ec', {rough: 0.6})} scale={[1, 0.7, 2.2]} castShadow />
          <mesh geometry={GEO.box} material={mat('#e8e2d6', {rough: 0.7})} position={[0, 0.62, 0]} scale={[1.9, 0.08, 1.1]} castShadow />
        </group>
      ))}
    </>
  );
};

// ---------------------------------------------------------------- hero
type HeroState = {p: V3; expr: Expr; pose: Pose2; tilt: number; show: boolean};
const heroState = (t: number): HeroState => {
  const s = (p: V3, expr: Expr, pose: Pose2 = 'idle', tilt = 0, show = true): HeroState => ({p, expr, pose, tilt, show});
  if (t < L[1]) return s([0.2, ISL.top, -1.2], t > T.safe ? 'proud' : 'worried', t > T.safe ? 'wave' : 'idle');
  if (t < L[2]) return s([-2.6, ISL.top, -0.5], t > T.hammer ? 'proud' : 'shock', t > T.hammer ? 'mallet' : 'idle', t > T.hammer ? Math.sin(t * 9) * 0.12 : 0);
  if (t < L[3]) return s([-2.5, ISL.top, -0.8], t > T.stone ? 'proud' : t > T.rots ? 'worried' : 'neutral');
  if (t < L[4]) return s([-2.7, ISL.top, -1.6], t > T.pack ? 'happy' : t > T.church ? 'shock' : 'neutral');
  if (t < L[5]) return s([2.95, ISL.top, -0.5], 'proud');
  if (t < L[7]) return s([0, 0, 0], 'happy', 'idle', 0, false);
  if (t < L[8]) return s([1.7, ISL.top, 1.8], t > T.parking ? 'happy' : 'neutral', 'wave');
  return s([0, 0, 0], 'happy', 'idle', 0, false);
};

// ---------------------------------------------------------------- world
const World: React.FC<{t: number; cam: Cam}> = ({t, cam}) => {
  const gold = kf(t, [[L[8] - 0.2, 0], [L[8] + 1.6, 1]]);
  const camPos = cam.pos;
  const hero = heroState(t);
  const wt = waterTex();
  wt.offset.set(t * 0.01, t * 0.006);
  const gondolaA: V3 = [4.1, 0, lerp(-14, 10, prog(t, L[6], L[7] + 0.6, 'linear'))];
  const gondolaB: V3 = [lerp(-9, 7, prog(t, L[8], VENICE_DURATION, 'linear')), 0, 2.95];
  return (
    <>
      <hemisphereLight args={['#cfe6ff', '#6a8a7a', 0.85]} />
      <directionalLight position={gold > 0.5 ? [-12, 6, 6] : [-7, 11, 8]} color={gold > 0.5 ? '#ffc477' : '#fff4e2'} intensity={2.7} castShadow shadow-mapSize={[2048, 2048]} shadow-bias={-0.0004} shadow-normalBias={0.03} shadow-camera-left={-16} shadow-camera-right={16} shadow-camera-top={16} shadow-camera-bottom={-16} shadow-camera-far={70} />
      <directionalLight position={[5, 6, 12]} color="#bcd4ff" intensity={0.35} />
      <mesh geometry={GEO.sphere} material={basic('#ffffff', {map: skyTex('day'), side: THREE.BackSide})} scale={90} renderOrder={-10} />
      {gold > 0 && <mesh geometry={GEO.sphere} material={basic('#ffffff', {map: skyTex('gold'), side: THREE.BackSide, transparent: true, opacity: gold})} scale={89} renderOrder={-9} />}
      {/* seabed + water */}
      <mesh geometry={GEO.plane} material={mat('#5d7f6a', {rough: 1})} rotation={[-Math.PI / 2, 0, 0]} position={[0, ISL.clay, 0]} scale={[200, 200, 1]} />
      <mesh geometry={GEO.plane} material={mat('#ffffff', {map: wt, rough: 0.25, metal: 0.1, transparent: true, opacity: 0.5})} rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, 0]} scale={[200, 200, 1]} receiveShadow renderOrder={2} />
      {/* mainland with the invaders */}
      {t < T.next && <mesh geometry={GEO.box} material={mat('#7fa65a', {rough: 1})} position={[-4, 0.25, -15]} scale={[30, 0.5, 6]} receiveShadow />}
      {t < T.next && [0, 1, 2].map((i) => (
        <Billboard key={i} p={[-5.2 + i * 1.3, 0.5, -12.4]} h={1.9} aspect={320 / 512} tex={invaderTex(t > T.safe)} cam={camPos} tilt={Math.sin(t * 8 + i) * (t > T.safe ? 0.12 : 0.03)} />
      ))}
      <MainIsland t={t} />
      <SinkingHouse t={t} />
      <SinkingChurch t={t} />
      <City t={t} />
      <CanalGlow t={t} />
      <MooringPoles t={t} />
      <Bridges t={t} />
      {/* bubbles in the open water, none in the mud */}
      {t > T.oxygen - 0.5 && t < L[3] && <Dots n={24} seed={4} size={0.07} color="#e8f6ff" fn={(i) => [lerp(-2.8, 2.8, rand(i)), -3.2 + ((t * 0.6 + rand(i * 3)) % 1) * 3.1, 0.6 + rand(i * 5) * 1.4]} />}
      {t > L[6] - 0.3 && t < L[8] && <Gondola p={gondolaA} yaw={0} cam={camPos} hero t={t} />}
      {t > T.gondola - 0.3 && <Gondola p={gondolaB} yaw={Math.PI / 2} cam={camPos} hero t={t} />}
      {hero.show && <Billboard p={hero.p} h={1.45} aspect={512 / 640} tex={heroTex(hero.expr, hero.pose, 'venice')} cam={camPos} tilt={hero.tilt} />}
      {hero.show && <mesh geometry={GEO.circle} material={basic('#000000', {transparent: true, opacity: 0.18})} position={[hero.p[0], hero.p[1] + 0.03, hero.p[2]]} rotation={[-Math.PI / 2, 0, 0]} scale={[0.45, 0.3, 1]} />}
      {t > T.oxygen - 0.1 && t < L[3] + 0.3 && <Billboard p={[2.0, -1.9, 0.6]} h={0.95 * pop(t, T.oxygen - 0.1, 0.4)} aspect={1.6} tex={signTex('NO', 'OXYGEN', '#1f5fa8')} cam={camPos} />}
      {t > T.million - 0.1 && t < L[4] + 0.3 && <Billboard p={[2.6, ISL.top, -0.6]} h={1.0 * pop(t, T.million - 0.1, 0.4)} aspect={1.6} tex={signTex('1,000,000+', 'PILES')} cam={camPos} />}
      {t > T.hundred - 0.1 && t < L[6] + 0.3 && <Billboard p={[0, 4.2, -1.6]} h={2.6 * pop(t, T.hundred - 0.1, 0.4)} aspect={1.6} tex={signTex('118', 'ISLANDS')} cam={camPos} />}
    </>
  );
};

const KEYWORDS = ['safe!', 'piles.', 'clay.', 'stone.', 'hairbrush.', 'million', 'istrian', 'canals.', 'mistake.', 'venice.', 'congratulations!'];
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
  SFX(T.safe, 'pop.wav', 0.5),
  SFX(T.cant + 0.3, 'flutter.wav', 0.5),
  ...FRONT_PILES.map((_, i) => SFX(T.hammer + 0.45 + i * 0.22, 'knock.wav', 0.25)),
  SFX(T.clay, 'sparkle.wav', 0.5),
  SFX(T.oxygen, 'pop.wav', 0.4),
  SFX(T.stone, 'sparkle.wav', 0.5),
  SFX(T.church + 0.6, 'slam.wav', 0.5),
  SFX(T.pack, 'counter.wav', 0.5),
  SFX(T.million, 'pop.wav', 0.5),
  SFX(T.planks, 'bounce.wav', 0.5),
  SFX(T.white, 'bounce.wav', 0.5),
  SFX(T.istrian, 'sparkle.wav', 0.5),
  SFX(T.brick, 'slam.wav', 0.4),
  ...Array.from({length: 8}).map((_, i) => SFX(T.next + i * 0.3, 'pop.wav', 0.25)),
  SFX(T.hundred, 'pop.wav', 0.5),
  SFX(T.canals, 'sparkle.wav', 0.5),
  SFX(T.mistake, 'sparkle.wav', 0.5),
  SFX(T.bridges, 'pop.wav', 0.4),
  SFX(T.congrats, 'ding.wav', 0.6),
];

export const VeniceBuild: React.FC<{music?: boolean}> = ({music = true}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  const cam = camAt(t);
  return (
    <AbsoluteFill style={{background: '#000'}}>
      <Stage cam={cam} w={W} h={H} far={220} bg="#bfe1f7">
        <World t={t} cam={cam} />
      </Stage>
      <Caption t={t} />
      <Audio src={staticFile('audio/build/venice-vo.wav')} volume={1} />
      {music && <Audio src={staticFile('audio/build/build-music.wav')} volume={0.15} />}
      <Audio src={staticFile('audio/build/wind.wav')} volume={0.05} />
      {CUES.map((c, i) => (
        <Sequence key={i} from={Math.round(c.at * fps)} layout="none">
          <Audio src={staticFile(`audio/${c.src}`)} volume={0.45 * c.vol} />
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};
