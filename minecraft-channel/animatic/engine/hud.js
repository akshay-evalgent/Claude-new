// Game-style HUD layers (used by EP02): wanted stars, speedometer, FPS counter, speed lines,
// button prompt, breaking-news chyron, mission banner and the "GRAND BLOCK AUTO 6" title logo.
// All original designs. Nothing here copies a real game's UI.
import { evalStep, EASE } from './dsl.js';
import { rng } from './textures.js';

function since(steps, t) { let s = null; for (const x of steps) if (x.t <= t) s = x; else break; return s; }

function starPath(g, cx, cy, r) {
  g.beginPath();
  for (let i = 0; i < 10; i++) { const a = -Math.PI / 2 + (i * Math.PI) / 5, rr = i % 2 ? r * 0.45 : r; g.lineTo(cx + Math.cos(a) * rr, cy + Math.sin(a) * rr); }
  g.closePath();
}

export function drawGameHUD(g, t, Wd, Ht, k, E) {
  const G = E.g;
  const P = Ht > Wd;   // vertical (Shorts) layout keeps clear of the app's top bar, right rail and bottom title
  // wanted stars, top-right
  const st = since(G.stars, t);
  const n = st ? st.v : 0;
  if (n > 0) {
    const age = t - st.t, flash = age < 0.9 && Math.floor(age * 8) % 2 === 0;
    for (let i = 0; i < 5; i++) {
      const cx = Wd - ((P ? 150 : 64) + (4 - i) * 64) * k, cy = (P ? 250 : 64) * k;
      const r = 27 * k * (i === n - 1 && age < 0.25 ? 1 + 0.5 * (1 - age / 0.25) : 1);
      starPath(g, cx, cy, r + 5 * k); g.fillStyle = '#000'; g.fill();
      starPath(g, cx, cy, r);
      g.fillStyle = i < n ? (flash && i === n - 1 ? '#ff3b3b' : '#ffffff') : 'rgba(255,255,255,0.25)';
      g.fill();
    }
  }
  // speedometer, bottom-right (kept clear of the watermark)
  const sp = since(G.speedo, t);
  if (sp && sp.v) {
    const [num, unit] = String(sp.v).split(' ');
    g.save(); g.textAlign = 'right'; g.textBaseline = 'alphabetic'; g.lineJoin = 'round';
    g.font = `900 ${84 * k}px Montserrat`; g.lineWidth = 14 * k; g.strokeStyle = '#000';
    const sy = P ? Ht * 0.6 : Ht - 100 * k, sx = P ? Wd - 120 * k : Wd - 48 * k;
    g.strokeText(num, sx - 102 * k, sy); g.fillStyle = '#ffe14a'; g.fillText(num, sx - 102 * k, sy);
    g.font = `${24 * k}px "Press Start 2P"`; g.lineWidth = 8 * k; g.strokeText(unit ?? '', sx, sy - 4 * k); g.fillStyle = '#fff'; g.fillText(unit ?? '', sx, sy - 4 * k);
    g.restore();
  }
  // FPS counter while the "lag" gag is on
  const cap = evalStep(G.fps, t, null);
  if (cap) {
    g.save(); g.font = `${30 * k}px "Press Start 2P"`; g.textAlign = 'left'; g.textBaseline = 'alphabetic'; g.lineWidth = 8 * k; g.strokeStyle = '#000';
    const txt = `FPS: ${cap}`;
    const fy = (P ? 360 : 160) * k;
    g.strokeText(txt, 48 * k, fy); g.fillStyle = Math.floor(t * 4) % 2 ? '#ff3b3b' : '#ffe14a'; g.fillText(txt, 48 * k, fy); g.restore();
  }
  // speed lines
  if (evalStep(G.speedlines, t, false)) {
    const R = rng(Math.floor(t * 30) * 7919 + 13);
    g.save(); g.strokeStyle = 'rgba(255,255,255,0.6)';
    for (let i = 0; i < 46; i++) {
      const a = R() * Math.PI * 2, r0 = (0.4 + R() * 0.2) * Wd, r1 = r0 + (0.15 + R() * 0.3) * Wd;
      g.lineWidth = (2 + R() * 7) * k; g.beginPath();
      g.moveTo(Wd / 2 + Math.cos(a) * r0, Ht / 2 + Math.sin(a) * r0 * 0.6); g.lineTo(Wd / 2 + Math.cos(a) * r1, Ht / 2 + Math.sin(a) * r1 * 0.6); g.stroke();
    }
    g.restore();
  }
  // button prompt
  const pr = since(G.prompt, t);
  if (pr && pr.v) {
    g.save(); g.font = `${24 * k}px "Press Start 2P"`; g.textAlign = 'center'; g.textBaseline = 'middle';
    const tw = g.measureText(pr.v).width;
    const py = P ? Ht * 0.55 : Ht * 0.6;
    g.fillStyle = 'rgba(0,0,0,0.72)'; g.fillRect(Wd / 2 - tw / 2 - 26 * k, py - 32 * k, tw + 52 * k, 64 * k);
    g.fillStyle = '#ffffff'; g.fillText(pr.v, Wd / 2, py); g.restore();
  }
  // breaking-news chyron (sits above the caption zone)
  const nw = since(G.news, t);
  if (nw && nw.v) {
    const a = Math.min(1, (t - nw.t) / 0.2), y = P ? Ht * 0.56 : Ht * 0.655, x0 = 48 * k - (1 - EASE.out(a)) * 700 * k;
    const tagW = (P ? 250 : 330) * k, barW = P ? Wd - 96 * k - tagW : 990 * k;
    g.save(); g.textBaseline = 'middle'; g.textAlign = 'left';
    g.fillStyle = '#d81e1e'; g.fillRect(x0, y, tagW, 64 * k);
    g.fillStyle = '#ffffff'; g.font = `${(P ? 17 : 22) * k}px "Press Start 2P"`; g.fillText('BREAKING', x0 + 18 * k, y + 33 * k);
    g.fillStyle = 'rgba(255,255,255,0.96)'; g.fillRect(x0 + tagW, y, barW, 64 * k);
    g.fillStyle = '#111'; g.font = `900 ${(P ? 28 : 36) * k}px Montserrat`; g.fillText(String(nw.v).toUpperCase(), x0 + tagW + 18 * k, y + 34 * k, barW - 30 * k);
    g.fillStyle = '#d81e1e'; g.fillRect(x0, y + 64 * k, tagW + barW, 8 * k);
    const ly = (P ? 230 : 44) * k;
    g.fillStyle = '#d81e1e'; g.fillRect(48 * k, ly, 196 * k, 56 * k);
    g.fillStyle = '#fff'; g.font = `${20 * k}px "Press Start 2P"`; g.fillText('● LIVE', 64 * k, ly + 29 * k);
    g.fillStyle = 'rgba(0,0,0,0.6)'; g.fillRect(244 * k, ly, 176 * k, 56 * k); g.fillStyle = '#fff'; g.fillText('NEWS 6', 258 * k, ly + 29 * k);
    g.restore();
  }
  // mission banner
  const ms = since(G.mission, t);
  if (ms && ms.v) {
    const age = t - ms.t, a = Math.min(1, age / 0.25), sc = 0.8 + 0.2 * EASE.back(Math.min(1, age / 0.3));
    g.save(); g.globalAlpha = a; g.translate(Wd / 2, Ht * 0.36); g.scale(sc * (P ? 0.82 : 1), sc * (P ? 0.82 : 1));
    const band = g.createLinearGradient(-Wd / 2, 0, Wd / 2, 0);
    band.addColorStop(0, 'rgba(0,0,0,0)'); band.addColorStop(0.2, 'rgba(0,0,0,0.65)'); band.addColorStop(0.8, 'rgba(0,0,0,0.65)'); band.addColorStop(1, 'rgba(0,0,0,0)');
    g.fillStyle = band; g.fillRect(-Wd / 2, -95 * k, Wd, 190 * k);
    g.textAlign = 'center'; g.textBaseline = 'alphabetic';
    g.font = `${26 * k}px "Press Start 2P"`; g.fillStyle = ms.v.color ?? '#ffe14a'; g.fillText(ms.v.sub ?? 'MISSION', 0, -38 * k);
    g.font = `900 ${96 * k}px Montserrat`; g.lineJoin = 'round'; g.lineWidth = 16 * k; g.strokeStyle = '#000'; g.strokeText(ms.v.title, 0, 62 * k);
    const gr = g.createLinearGradient(0, -10 * k, 0, 62 * k); gr.addColorStop(0, '#ffffff'); gr.addColorStop(1, ms.v.color ?? '#ffe14a');
    g.fillStyle = gr; g.fillText(ms.v.title, 0, 62 * k);
    g.restore();
  }
  // title logo
  const lg = since(G.logo, t);
  if (lg && lg.v) {
    const age = t - lg.t, sc = 0.6 + 0.4 * EASE.back(Math.min(1, age / 0.35));
    g.save(); g.translate(Wd / 2 - (P ? 40 : 60) * k, Ht * (P ? 0.36 : 0.4)); g.scale(sc * (P ? 0.78 : 1), sc * (P ? 0.78 : 1)); g.rotate(-0.04); g.textAlign = 'center'; g.textBaseline = 'alphabetic'; g.lineJoin = 'round';
    const line = (txt, size, y, cols) => {
      g.font = `900 ${size * k}px Montserrat`; g.lineWidth = size * 0.22 * k; g.strokeStyle = '#000'; g.strokeText(txt, 0, y * k);
      const gr = g.createLinearGradient(0, (y - size) * k, 0, y * k); cols.forEach((c, i) => gr.addColorStop(i / (cols.length - 1), c));
      g.fillStyle = gr; g.fillText(txt, 0, y * k);
    };
    line('GRAND BLOCK', 110, -40, ['#ffe9a8', '#ff9a3c']);
    line('AUTO', 150, 120, ['#ff8bd1', '#a23cff']);
    g.font = `900 ${300 * k}px Montserrat`; g.lineWidth = 50 * k; g.strokeStyle = '#000'; g.strokeText('6', 420 * k, 150 * k);
    const g6 = g.createLinearGradient(0, -150 * k, 0, 150 * k); g6.addColorStop(0, '#ffe14a'); g6.addColorStop(1, '#ff3d7a');
    g.fillStyle = g6; g.fillText('6', 420 * k, 150 * k);
    g.restore();
  }
}
