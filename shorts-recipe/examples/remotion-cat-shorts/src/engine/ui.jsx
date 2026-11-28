// HTML overlays: labels that pop in, labels pinned to a 3D point, the thermal-camera HUD.
import { camAt } from './Stage.jsx';
import { clamp } from '../kit/kit.js';

const W = 1080, H = 1920;
export const project = (shot, t, p) => { const { cam } = camAt(shot, t, W / H); const v = p.clone().project(cam); return { x: (v.x * 0.5 + 0.5) * W, y: (-v.y * 0.5 + 0.5) * H, ok: v.z < 1 }; };
// pop: 0 -> 1 with a small overshoot
export const pop = (x) => { x = clamp(x); const c1 = 1.70158, c3 = c1 + 1; return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2); };

// a big headline label (uppercase), centred at (x, y)
export function Label({ text, x = W / 2, y = 420, u, a = 0, b = 99, size = 92, color = '#fff', accent = null, sub = null, align = 'center' }) {
  const kIn = clamp((u - a) / 0.22), kOut = clamp((b - u) / 0.15); if (kIn <= 0 || kOut <= 0) return null;
  const s = 0.6 + 0.4 * pop(kIn), o = Math.min(kIn * 2, kOut);
  return (
    <div style={{ position: 'absolute', left: x, top: y, transform: `translate(-50%, -50%) scale(${s})`, opacity: o, textAlign: align, whiteSpace: 'nowrap' }}>
      <div style={{ fontFamily: 'Nunito', fontWeight: 800, fontSize: size, color, letterSpacing: 1, lineHeight: 1.0, textShadow: '0 4px 14px rgba(0,0,0,0.55), 0 0 3px rgba(0,0,0,0.6)', WebkitTextStroke: accent ? `3px ${accent}` : undefined, paintOrder: 'stroke fill' }}>{text}</div>
      {sub && <div style={{ fontFamily: 'Nunito', fontWeight: 800, fontSize: size * 0.42, color: '#fff', opacity: 0.92, marginTop: 10, textShadow: '0 3px 10px rgba(0,0,0,0.6)' }}>{sub}</div>}
    </div>
  );
}
// a rounded tag (e.g. a temperature), centred at (x, y)
export function Tag({ text, x, y, u, a = 0, b = 99, bg = 'rgba(20,24,30,0.72)', color = '#fff', size = 64, border = null }) {
  const kIn = clamp((u - a) / 0.2), kOut = clamp((b - u) / 0.15); if (kIn <= 0 || kOut <= 0) return null;
  const s = 0.5 + 0.5 * pop(kIn);
  return (
    <div style={{ position: 'absolute', left: x, top: y, transform: `translate(-50%, -50%) scale(${s})`, opacity: Math.min(1, kIn * 2, kOut), background: bg, color, borderRadius: 999, padding: `${size * 0.18}px ${size * 0.45}px`, fontFamily: 'Nunito', fontWeight: 800, fontSize: size, lineHeight: 1, whiteSpace: 'nowrap', border: border ? `5px solid ${border}` : undefined, boxShadow: '0 8px 30px rgba(0,0,0,0.35)' }}>{text}</div>
  );
}
// a label pinned to a world point: a dot on the point and the label offset from it
export function Pin({ shot, t, at, text, u, a = 0, b = 99, dx = 0, dy = -170, size = 60, color = '#fff', dot = '#ffcf4a' }) {
  const kIn = clamp((u - a) / 0.22), kOut = clamp((b - u) / 0.15); if (kIn <= 0 || kOut <= 0) return null;
  const p = project(shot, t, typeof at === 'function' ? at(u) : at); if (!p.ok) return null;
  const k = pop(kIn), lx = p.x + dx, ly = p.y + dy * clamp(kIn * 1.4);
  return (
    <>
      <svg style={{ position: 'absolute', left: 0, top: 0 }} width={W} height={H}>
        <line x1={p.x} y1={p.y} x2={lx} y2={ly + (dy < 0 ? size * 0.55 : -size * 0.55)} stroke="#fff" strokeWidth={5} opacity={Math.min(1, kIn * 2, kOut)} strokeLinecap="round" />
        <circle cx={p.x} cy={p.y} r={14 * k} fill={dot} stroke="#fff" strokeWidth={5} opacity={Math.min(1, kOut)} />
      </svg>
      <div style={{ position: 'absolute', left: lx, top: ly, transform: `translate(-50%, -50%) scale(${0.6 + 0.4 * k})`, opacity: Math.min(1, kIn * 2, kOut), fontFamily: 'Nunito', fontWeight: 800, fontSize: size, color, whiteSpace: 'nowrap', textShadow: '0 4px 14px rgba(0,0,0,0.6), 0 0 3px rgba(0,0,0,0.7)' }}>{text}</div>
    </>
  );
}
// thermal camera HUD: REC dot + "THERMAL", an ironbow scale with ticks, an optional crosshair with a reading
export function ThermalHUD({ u, lo = 18, hi = 40, cross = null, reading = null }) {
  const ticks = [hi, (hi + lo) / 2, lo].map((v) => Math.round(v));
  return (
    <>
      <div style={{ position: 'absolute', left: 70, top: 120, fontFamily: 'Nunito', fontWeight: 800, fontSize: 44, color: '#fff', textShadow: '0 2px 8px #000', display: 'flex', alignItems: 'center', gap: 16 }}>
        <span style={{ width: 26, height: 26, borderRadius: 13, background: '#ff2a2a', opacity: Math.floor(u * 2.5) % 2 ? 0.25 : 1 }} />THERMAL
      </div>
      <div style={{ position: 'absolute', right: 70, top: 260, width: 26, height: 760, borderRadius: 13, border: '3px solid rgba(255,255,255,0.85)', background: 'linear-gradient(to top, #000008, #210061, #8c058c, #eb381f, #ff9400, #ffe040, #ffffd8)' }} />
      {ticks.map((v, i) => (<div key={i} style={{ position: 'absolute', right: 112, top: 240 + i * 380, fontFamily: 'Nunito', fontWeight: 800, fontSize: 38, color: '#fff', textShadow: '0 2px 8px #000' }}>{v}°</div>))}
      {cross && (
        <svg style={{ position: 'absolute', left: 0, top: 0 }} width={W} height={H}>
          <g stroke="#fff" strokeWidth={5} opacity={0.9}><line x1={cross.x - 60} y1={cross.y} x2={cross.x - 18} y2={cross.y} /><line x1={cross.x + 18} y1={cross.y} x2={cross.x + 60} y2={cross.y} /><line x1={cross.x} y1={cross.y - 60} x2={cross.x} y2={cross.y - 18} /><line x1={cross.x} y1={cross.y + 18} x2={cross.x} y2={cross.y + 60} /></g>
        </svg>
      )}
      {cross && reading && (<div style={{ position: 'absolute', left: cross.x + 50, top: cross.y - 110, fontFamily: 'Nunito', fontWeight: 800, fontSize: 64, color: '#fff', textShadow: '0 3px 10px #000' }}>{reading}</div>)}
    </>
  );
}
// a full-frame flash (white), e.g. on a cut
export const Flash = ({ u, at = 0, dur = 0.12, color = '#fff', max = 0.85 }) => { const k = 1 - clamp(Math.abs(u - at) / dur); return k > 0 ? <div style={{ position: 'absolute', inset: 0, background: color, opacity: max * k * k }} /> : null; };
