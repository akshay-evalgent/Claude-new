/* 2.5D cutouts: flat cartoon sprites drawn on canvas, shown as camera-facing cards in a 3D world. */
import React from 'react';
import * as THREE from 'three';
import {GEO, V3, basic} from '../three/core';

const cache = new Map<string, THREE.Texture>();
const cv = (key: string, w: number, h: number, draw: (c: CanvasRenderingContext2D) => void) => {
  let t = cache.get(key);
  if (t) return t;
  const el = document.createElement('canvas');
  el.width = w;
  el.height = h;
  draw(el.getContext('2d')!);
  t = new THREE.CanvasTexture(el);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  cache.set(key, t);
  return t;
};

const INK = '#1d1520';
export type Expr = 'neutral' | 'happy' | 'shock' | 'cold' | 'sleep' | 'proud' | 'worried';
export type Pose2 = 'idle' | 'knife' | 'scoop' | 'wave' | 'crawl' | 'mallet';

const outline = (c: CanvasRenderingContext2D, w = 10) => {
  c.lineWidth = w;
  c.strokeStyle = INK;
  c.lineJoin = 'round';
  c.lineCap = 'round';
};
const ell = (c: CanvasRenderingContext2D, x: number, y: number, rx: number, ry: number, fill: string, stroke = true, rot = 0) => {
  c.beginPath();
  c.ellipse(x, y, rx, ry, rot, 0, Math.PI * 2);
  c.fillStyle = fill;
  c.fill();
  if (stroke) c.stroke();
};

/** Nuka: round face in a fur-trimmed parka hood. Canvas 512 x 640, feet at the bottom centre. */
export type Outfit = 'arctic' | 'desert' | 'venice';
export const heroTex = (expr: Expr, pose: Pose2, outfit: Outfit = 'arctic') =>
  cv(`hero-${expr}-${pose}-${outfit}`, 512, 640, (c) => {
    outline(c);
    const venice = outfit === 'venice';
    const desert = outfit === 'desert' || venice; // both drop the parka hood
    const parka = venice ? '#f7f4ee' : desert ? '#efe3c8' : '#2a9d8f';
    const trim = desert ? '#c0392b' : '#f4efe6';
    // boots
    ell(c, 200, 606, 54, 26, '#3b2a22');
    ell(c, 312, 606, 54, 26, '#3b2a22');
    // body (parka)
    c.beginPath();
    c.moveTo(150, 600);
    c.quadraticCurveTo(120, 420, 190, 330);
    c.lineTo(322, 330);
    c.quadraticCurveTo(392, 420, 362, 600);
    c.closePath();
    c.fillStyle = parka;
    c.fill();
    c.stroke();
    c.fillStyle = trim;
    c.fillRect(156, 556, 200, 30);
    c.strokeRect(156, 556, 200, 30);
    c.beginPath();
    c.moveTo(256, 340);
    c.lineTo(256, 552);
    c.strokeStyle = desert ? '#c9b48c' : '#1f7a6f';
    c.lineWidth = 6;
    c.stroke();
    if (venice) {
      c.save();
      c.beginPath();
      c.moveTo(150, 600);
      c.quadraticCurveTo(120, 420, 190, 330);
      c.lineTo(322, 330);
      c.quadraticCurveTo(392, 420, 362, 600);
      c.closePath();
      c.clip();
      c.fillStyle = '#1f3f7a';
      for (let y = 350; y < 556; y += 40) c.fillRect(100, y, 320, 18);
      c.restore();
      c.lineWidth = 10;
      c.strokeStyle = INK;
      c.beginPath();
      c.moveTo(150, 600);
      c.quadraticCurveTo(120, 420, 190, 330);
      c.lineTo(322, 330);
      c.quadraticCurveTo(392, 420, 362, 600);
      c.closePath();
      c.stroke();
    }
    outline(c);
    // arms
    const arm = (x0: number, y0: number, x1: number, y1: number) => {
      c.beginPath();
      c.moveTo(x0, y0);
      c.lineTo(x1, y1);
      c.lineWidth = 46;
      c.strokeStyle = INK;
      c.stroke();
      c.lineWidth = 34;
      c.strokeStyle = parka;
      c.stroke();
      outline(c);
      ell(c, x1, y1, 26, 26, desert ? '#c98d5c' : '#d9483b');
    };
    if (pose === 'mallet') {
      arm(330, 380, 410, 230);
      c.save();
      c.translate(410, 230);
      c.rotate(-0.4);
      c.fillStyle = '#8a5a3c';
      c.fillRect(-8, -110, 16, 120);
      c.strokeRect(-8, -110, 16, 120);
      c.fillStyle = '#6b4b3a';
      c.fillRect(-46, -150, 92, 48);
      c.strokeRect(-46, -150, 92, 48);
      c.restore();
      arm(180, 380, 130, 500);
    } else if (pose === 'knife') {
      arm(330, 380, 430, 250);
      c.save();
      c.translate(430, 250);
      c.rotate(-0.5);
      c.beginPath();
      c.moveTo(0, -10);
      c.quadraticCurveTo(70, -40, 120, -10);
      c.lineTo(0, 10);
      c.closePath();
      c.fillStyle = '#efe6d2';
      c.fill();
      c.stroke();
      c.restore();
      arm(180, 380, 130, 500);
    } else if (pose === 'scoop') {
      arm(330, 380, 420, 440);
      arm(180, 380, 100, 440);
      ell(c, 260, 450, 70, 34, '#ffffff');
    } else if (pose === 'wave') {
      arm(330, 380, 440, 220);
      arm(180, 380, 130, 500);
    } else {
      arm(330, 380, 380, 510);
      arm(180, 380, 130, 510);
    }
    if (!desert) {
      // hood with fur trim
      ell(c, 256, 210, 160, 160, parka);
      c.beginPath();
      for (let i = 0; i < 28; i++) {
        const a = (i / 28) * Math.PI * 2;
        const r = 122 + (i % 2 ? 12 : -2);
        const x = 256 + Math.cos(a) * r;
        const y = 214 + Math.sin(a) * r;
        if (i === 0) c.moveTo(x, y);
        else c.lineTo(x, y);
      }
      c.closePath();
      c.fillStyle = '#c99a66';
      c.fill();
      c.stroke();
    }
    // face
    ell(c, 256, 216, 104, 100, venice ? '#f0c8a0' : desert ? '#d9a77a' : '#f6d2b0');
    if (venice) {
      c.beginPath();
      c.arc(256, 196, 108, Math.PI * 1.02, Math.PI * 1.98);
      c.fillStyle = '#5a3a22';
      c.fill();
      c.stroke();
      ell(c, 256, 128, 150, 26, '#e8c25a');
      c.fillStyle = '#e8c25a';
      c.beginPath();
      c.rect(176, 70, 160, 58);
      c.fill();
      c.stroke();
      c.fillStyle = '#c0392b';
      c.fillRect(176, 104, 160, 18);
      c.strokeRect(176, 104, 160, 18);
    } else if (desert) {
      c.beginPath();
      c.arc(256, 196, 108, Math.PI * 1.02, Math.PI * 1.98);
      c.fillStyle = '#2b1b14';
      c.fill();
      c.stroke();
      c.beginPath();
      c.ellipse(256, 120, 86, 40, 0, Math.PI, 0);
      c.fillStyle = '#2f6fa8';
      c.fill();
      c.stroke();
      c.fillStyle = '#f2b230';
      for (let i = 0; i < 5; i++) { c.beginPath(); c.arc(196 + i * 30, 108, 6, 0, Math.PI * 2); c.fill(); }
    }
    ell(c, 200, 252, 20, 12, '#ff8f8f', false);
    ell(c, 312, 252, 20, 12, '#ff8f8f', false);
    // eyes
    c.fillStyle = INK;
    const eye = (x: number) => {
      if (expr === 'sleep' || expr === 'happy' || expr === 'proud') {
        c.beginPath();
        if (expr === 'sleep') c.arc(x, 200, 18, 0.15 * Math.PI, 0.85 * Math.PI);
        else c.arc(x, 214, 18, 1.15 * Math.PI, 1.85 * Math.PI);
        c.lineWidth = 9;
        c.stroke();
        return;
      }
      if (expr === 'cold') {
        c.beginPath();
        c.moveTo(x - 18, 196);
        c.lineTo(x + 18, 208);
        c.lineTo(x - 18, 220);
        c.lineWidth = 8;
        c.stroke();
        return;
      }
      const big = expr === 'shock' ? 1.35 : 1;
      ell(c, x, 205, 24 * big, 30 * big, '#ffffff');
      ell(c, x + 3, 210, 12 * big, 15 * big, INK, false);
      ell(c, x + 8, 200, 5, 5, '#ffffff', false);
    };
    outline(c, 6);
    eye(214);
    eye(298);
    // brows
    c.lineWidth = 9;
    c.beginPath();
    if (expr === 'worried' || expr === 'cold') {
      c.moveTo(190, 160);
      c.lineTo(234, 170);
      c.moveTo(322, 160);
      c.lineTo(278, 170);
    } else if (expr === 'shock') {
      c.moveTo(190, 146);
      c.quadraticCurveTo(214, 134, 238, 146);
      c.moveTo(274, 146);
      c.quadraticCurveTo(298, 134, 322, 146);
    } else if (expr === 'proud') {
      c.moveTo(192, 168);
      c.lineTo(236, 160);
      c.moveTo(320, 168);
      c.lineTo(276, 160);
    }
    c.stroke();
    // mouth
    c.beginPath();
    if (expr === 'happy' || expr === 'proud') {
      c.moveTo(226, 262);
      c.quadraticCurveTo(256, 296, 286, 262);
      c.closePath();
      c.fillStyle = '#8a2a2a';
      c.fill();
      c.stroke();
    } else if (expr === 'shock') {
      ell(c, 256, 278, 18, 24, '#8a2a2a');
    } else if (expr === 'cold') {
      c.rect(226, 262, 60, 20);
      c.fillStyle = '#ffffff';
      c.fill();
      c.stroke();
      c.beginPath();
      for (let i = 1; i < 4; i++) {
        c.moveTo(226 + i * 15, 262);
        c.lineTo(226 + i * 15, 282);
      }
      c.lineWidth = 4;
      c.stroke();
    } else if (expr === 'sleep') {
      ell(c, 256, 272, 10, 8, '#8a2a2a');
    } else if (expr === 'worried') {
      c.moveTo(232, 278);
      c.quadraticCurveTo(256, 262, 280, 278);
      c.stroke();
    } else {
      c.moveTo(236, 266);
      c.quadraticCurveTo(256, 280, 276, 266);
      c.stroke();
    }
  });

/** Husky, sitting. Canvas 384 x 384. */
export const huskyTex = () =>
  cv('husky', 384, 384, (c) => {
    outline(c, 8);
    ell(c, 200, 270, 110, 90, '#8b97a8');
    ell(c, 200, 290, 70, 70, '#ffffff', false);
    ell(c, 300, 300, 40, 22, '#8b97a8', true, 0.6);
    ell(c, 160, 340, 34, 20, '#ffffff');
    ell(c, 240, 340, 34, 20, '#ffffff');
    ell(c, 200, 150, 90, 80, '#8b97a8');
    ell(c, 200, 176, 60, 50, '#ffffff', false);
    c.beginPath();
    c.moveTo(130, 110);
    c.lineTo(140, 40);
    c.lineTo(178, 92);
    c.moveTo(270, 110);
    c.lineTo(260, 40);
    c.lineTo(222, 92);
    c.fillStyle = '#8b97a8';
    c.fill();
    c.stroke();
    ell(c, 170, 146, 12, 14, '#7ec8ff');
    ell(c, 230, 146, 12, 14, '#7ec8ff');
    ell(c, 200, 186, 16, 11, INK, false);
    c.beginPath();
    c.moveTo(186, 204);
    c.quadraticCurveTo(200, 220, 214, 204);
    c.stroke();
    ell(c, 200, 224, 12, 16, '#ff8fa3');
  });

/** Wooden sign with up to two lines of text. */
export const signTex = (l1: string, l2 = '', color = '#1d1520') =>
  cv(`sign-${l1}-${l2}-${color}`, 512, 320, (c) => {
    outline(c, 8);
    c.fillStyle = '#8a5a3c';
    c.fillRect(236, 180, 40, 140);
    c.strokeRect(236, 180, 40, 140);
    c.beginPath();
    c.roundRect(30, 20, 452, 200, 20);
    c.fillStyle = '#c99a66';
    c.fill();
    c.stroke();
    c.fillStyle = color;
    c.textAlign = 'center';
    c.font = `800 ${l2 ? 70 : 88}px Inter, sans-serif`;
    c.fillText(l1, 256, l2 ? 105 : 150);
    if (l2) {
      c.font = '800 70px Inter, sans-serif';
      c.fillText(l2, 256, 190);
    }
  });

export const zzzTex = () =>
  cv('zzz', 256, 256, (c) => {
    c.fillStyle = '#ffffff';
    c.strokeStyle = INK;
    c.lineWidth = 10;
    c.font = '900 110px Inter, sans-serif';
    c.strokeText('Z', 60, 200);
    c.fillText('Z', 60, 200);
    c.font = '900 70px Inter, sans-serif';
    c.strokeText('z', 160, 110);
    c.fillText('z', 160, 110);
  });

/** Camera-facing card (rotates around Y toward the camera). Origin at its bottom centre. */
export const Billboard: React.FC<{p: V3; h: number; aspect: number; tex: THREE.Texture; cam: V3; tilt?: number; flip?: boolean; opacity?: number; lie?: boolean}> = ({p, h, aspect, tex, cam, tilt = 0, flip, opacity = 1, lie}) => {
  const yaw = Math.atan2(cam[0] - p[0], cam[2] - p[2]);
  const pitch = Math.atan2(cam[1] - p[1] - h / 2, Math.hypot(cam[0] - p[0], cam[2] - p[2]));
  const w = h * aspect;
  return (
    <group position={p} rotation={new THREE.Euler(lie ? 0 : -Math.max(0, pitch) * 0.85, yaw, 0, 'YXZ')}>
      <group rotation={[0, 0, lie ? Math.PI / 2 : tilt]}>
        <mesh geometry={GEO.plane} position={[0, h / 2, 0]} scale={[flip ? -w : w, h, 1]} material={basic('#ffffff', {map: tex, transparent: true, opacity})} renderOrder={5} />
      </group>
    </group>
  );
};

/** Small ingredient / prop icons for 2D pop-ups. */
export type Icon = 'sand' | 'clay' | 'lime' | 'ash' | 'goat' | 'egg' | 'bowl' | 'sun' | 'bowlmix';
export const iconTex = (k: Icon) =>
  cv(`icon-${k}`, 256, 256, (c) => {
    outline(c, 8);
    const pile = (col: string) => {
      c.beginPath();
      c.moveTo(40, 200);
      c.quadraticCurveTo(128, 40, 216, 200);
      c.closePath();
      c.fillStyle = col;
      c.fill();
      c.stroke();
    };
    if (k === 'sand') pile('#e7c48f');
    if (k === 'clay') pile('#b5654a');
    if (k === 'lime') pile('#f4f1ea');
    if (k === 'ash') pile('#8f8f99');
    if (k === 'egg') {
      ell(c, 100, 140, 50, 64, '#fffaf0');
      ell(c, 170, 150, 46, 58, '#fffaf0');
    }
    if (k === 'goat') {
      c.lineWidth = 16;
      c.beginPath();
      c.moveTo(80, 170); c.lineTo(76, 236); c.moveTo(120, 176); c.lineTo(118, 238); c.moveTo(160, 176); c.lineTo(162, 238); c.moveTo(192, 168); c.lineTo(196, 234);
      c.stroke();
      outline(c, 8);
      ell(c, 136, 150, 92, 52, '#f4f1ea');
      ell(c, 210, 104, 40, 34, '#f4f1ea');
      c.beginPath();
      c.moveTo(196, 76); c.quadraticCurveTo(170, 40, 186, 22); c.moveTo(222, 76); c.quadraticCurveTo(230, 40, 250, 30);
      c.lineWidth = 12; c.stroke();
      outline(c, 8);
      c.beginPath(); c.moveTo(226, 132); c.lineTo(220, 168); c.lineTo(236, 136); c.fillStyle = '#d9d2c4'; c.fill(); c.stroke();
      ell(c, 216, 100, 7, 7, INK, false);
      ell(c, 176, 98, 18, 10, '#f4f1ea', true, -0.4);
    }
    if (k === 'sun') {
      for (let i = 0; i < 12; i++) {
        const a = (i / 12) * Math.PI * 2;
        c.beginPath(); c.moveTo(128 + Math.cos(a) * 70, 128 + Math.sin(a) * 70); c.lineTo(128 + Math.cos(a) * 110, 128 + Math.sin(a) * 110);
        c.strokeStyle = '#f5a623'; c.lineWidth = 12; c.stroke();
      }
      outline(c, 8);
      ell(c, 128, 128, 62, 62, '#ffd34d');
    }
    if (k === 'bowl' || k === 'bowlmix') {
      c.beginPath();
      c.moveTo(36, 120); c.quadraticCurveTo(128, 260, 220, 120); c.closePath();
      c.fillStyle = '#2f6fa8'; c.fill(); c.stroke();
      if (k === 'bowl') {
        for (let i = 0; i < 9; i++) { c.beginPath(); c.moveTo(60 + i * 16, 122); c.quadraticCurveTo(70 + i * 16, 70, 90 + i * 14, 110); c.strokeStyle = '#fffaf0'; c.lineWidth = 7; c.stroke(); }
        ell(c, 150, 100, 18, 12, '#e2445c', false);
      } else {
        ell(c, 128, 122, 92, 18, '#c99a66');
      }
    }
  });

/** A helmeted invader with a spear. Canvas 320 x 512. */
export const invaderTex = (mad = false) =>
  cv(`invader-${mad}`, 320, 512, (c) => {
    outline(c, 9);
    c.beginPath(); c.moveTo(250, 470); c.lineTo(270, 40); c.lineWidth = 12; c.stroke();
    c.beginPath(); c.moveTo(250, 30); c.lineTo(270, -10 + 40); c.lineTo(290, 30); c.closePath(); c.fillStyle = '#b8c0cc'; c.fill(); outline(c, 9); c.stroke();
    ell(c, 120, 490, 44, 20, '#3b2a22');
    ell(c, 200, 490, 44, 20, '#3b2a22');
    c.beginPath(); c.moveTo(80, 480); c.quadraticCurveTo(60, 330, 110, 260); c.lineTo(210, 260); c.quadraticCurveTo(260, 330, 240, 480); c.closePath();
    c.fillStyle = '#8b2f2f'; c.fill(); c.stroke();
    ell(c, 160, 190, 80, 78, '#f0c8a0');
    c.beginPath(); c.arc(160, 178, 86, Math.PI, 0); c.closePath(); c.fillStyle = '#9aa3b0'; c.fill(); c.stroke();
    c.beginPath(); c.moveTo(156, 92); c.lineTo(160, 40); c.lineTo(168, 92); c.fillStyle = '#c0392b'; c.fill(); c.stroke();
    c.lineWidth = 8; c.beginPath();
    c.moveTo(118, mad ? 170 : 176); c.lineTo(146, mad ? 182 : 176); c.moveTo(202, mad ? 170 : 176); c.lineTo(174, mad ? 182 : 176); c.stroke();
    ell(c, 132, 198, 9, 11, INK, false); ell(c, 188, 198, 9, 11, INK, false);
    c.beginPath(); c.moveTo(140, 236); c.quadraticCurveTo(160, mad ? 224 : 244, 180, 236); c.stroke();
    c.beginPath(); c.moveTo(210, 300); c.lineTo(252, 300); c.lineWidth = 30; c.strokeStyle = INK; c.stroke(); c.lineWidth = 20; c.strokeStyle = '#8b2f2f'; c.stroke();
  });
