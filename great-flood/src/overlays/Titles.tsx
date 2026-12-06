import React, { useMemo } from "react";
import * as THREE from "three";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { cs, ce, shot, SHOTS, DURATION } from "../cut";
import { SITES, siteOn, llToVec, globeView } from "../film/globe";
import have from "../stills.json";

const clamp01 = (x: number) => Math.min(1, Math.max(0, x));
const ease = (x: number) => { x = clamp01(x); return x * x * (3 - 2 * x); };
const SERIF = '"Cormorant Garamond", Georgia, serif';
const SANS = "Inter, sans-serif";
const SHADOW = "0 2px 6px rgba(0,0,0,0.9), 0 0 40px rgba(0,0,0,0.7)";

/** "The flood before Noah." Set in the storm sky above the boat, as the hook lands. */
export const Title: React.FC = () => {
  const frame = useCurrentFrame(); const { fps, width } = useVideoConfig(); const t = frame / fps; const k = width / 1080;
  const s = shot("hook_sea");
  const t0 = cs("hook2") - 0.15, t1 = s.end - 0.25;
  if (t < t0 || t > s.end) return null;
  const out = ease((t - t1) / 0.25);
  const words = ["The", "flood", "before", "Noah."];
  return (
    <AbsoluteFill style={{ alignItems: "center", pointerEvents: "none" }}>
      <div style={{ marginTop: 250 * k, width: 880 * k, textAlign: "center", fontFamily: SERIF, fontWeight: 600, fontSize: 118 * k, lineHeight: 1.02, color: "#f4efe6",
        letterSpacing: -1 * k, textShadow: SHADOW, opacity: 1 - out, transform: `scale(${1 + (t - t0) * 0.012})` }}>
        {words.map((w, i) => {
          const a = ease((t - t0 - i * 0.16) / 0.5);
          const last = i === words.length - 1;
          return <span key={i} style={{ display: "inline-block", marginRight: "0.24em", opacity: a, transform: `translateY(${(1 - a) * 22 * k}px)`, filter: `blur(${(1 - a) * 8 * k}px)`,
            color: last ? "#ffd27a" : undefined, fontStyle: last ? "italic" : undefined, fontWeight: last ? 500 : 600 }}>{w}</span>;
        })}
      </div>
    </AbsoluteFill>
  );
};

/** Place names pinned to the globe, projected with the same camera the 3D shot uses. */
export const MapLabels: React.FC = () => {
  const frame = useCurrentFrame(); const { fps, width, height } = useVideoConfig(); const t = frame / fps; const k = width / 1080;
  const cam = useMemo(() => new THREE.PerspectiveCamera(30, 9 / 16, 0.05, 100), []);
  const g = shot("globe");
  if (t < g.start || t >= g.end) return null;
  const v = globeView(t);
  cam.position.copy(v.pos); cam.up.set(0, 1, 0); cam.lookAt(v.target); cam.fov = v.fov; cam.aspect = width / height; cam.updateProjectionMatrix(); cam.updateMatrixWorld(true);
  const out = 1 - ease((t - (g.end - 0.5)) / 0.4);
  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      {SITES.map((s, i) => {
        const p = llToVec(s.lat, s.lon, 1.02);
        const facing = p.clone().normalize().dot(v.pos.clone().normalize());
        const q = p.clone().project(cam);
        // names fade as the globe pulls away (the beacons stay), so the far ones never pile up on the limb
        const a = ease((t - siteOn(i)) / 0.35) * ease((facing - 0.3) / 0.25) * ease((4.7 - v.pos.length()) / 0.6) * out;
        if (a <= 0.001) return null;
        const x = (q.x * 0.5 + 0.5) * width, y = (1 - (q.y * 0.5 + 0.5)) * height;
        const leftSide = x > width * 0.52;
        return (
          <div key={s.id} style={{ position: "absolute", left: x, top: y, opacity: a, transform: `translate(${leftSide ? "-100%" : "0"}, -50%)` }}>
            <div style={{ display: "flex", flexDirection: leftSide ? "row-reverse" : "row", alignItems: "center", gap: 16 * k }}>
              <div style={{ width: 54 * k * a, height: 2 * k, background: "linear-gradient(90deg, #ffd27a, rgba(255,210,122,0.2))", transform: leftSide ? "scaleX(-1)" : undefined }} />
              <div style={{ textAlign: leftSide ? "right" : "left" }}>
                <div style={{ fontFamily: SANS, fontWeight: 700, fontSize: 40 * k, letterSpacing: 5 * k, color: "#fff", textShadow: SHADOW, whiteSpace: "nowrap" }}>{s.label}</div>
                <div style={{ fontFamily: SERIF, fontStyle: "italic", fontWeight: 500, fontSize: 30 * k, color: "#ffd27a", textShadow: SHADOW, whiteSpace: "nowrap", marginTop: 2 * k }}>{s.sub}</div>
              </div>
            </div>
          </div>
        );
      })}
    </AbsoluteFill>
  );
};

export const EndCard: React.FC = () => {
  const frame = useCurrentFrame(); const { fps, width } = useVideoConfig(); const t = frame / fps; const k = width / 1080;
  const t0 = shot("end_card").start + 0.15;
  if (t < t0) return null;
  const a = ease((t - t0) / 0.9), b = ease((t - t0 - 0.7) / 0.8), out = 1 - ease((t - (DURATION - 0.45)) / 0.4);
  return (
    <AbsoluteFill style={{ alignItems: "center", justifyContent: "center", pointerEvents: "none", opacity: out }}>
      <div style={{ fontFamily: SANS, fontWeight: 600, fontSize: 26 * k, letterSpacing: 12 * k, color: "#ffd27a", opacity: b, marginBottom: 34 * k }}>PART 3 OF 10</div>
      <div style={{ fontFamily: SERIF, fontWeight: 600, fontSize: 132 * k, lineHeight: 0.98, color: "#f4efe6", textAlign: "center", opacity: a, letterSpacing: `${(1 - a) * 10 * k}px`,
        transform: `scale(${0.96 + 0.04 * a})` }}>The<br />Great Flood</div>
      <div style={{ width: 120 * k * b, height: 2 * k, background: "#ffd27a", margin: `${44 * k}px 0 ${36 * k}px` }} />
      <div style={{ fontFamily: SERIF, fontStyle: "italic", fontWeight: 500, fontSize: 44 * k, lineHeight: 1.25, color: "rgba(244,239,230,0.85)", textAlign: "center", width: 760 * k, opacity: b }}>
        One of the oldest stories on Earth.
      </div>
    </AbsoluteFill>
  );
};

/** Stand-in card for any shot whose keyframe has not been generated yet. */
export const Slate: React.FC = () => {
  const frame = useCurrentFrame(); const { fps, width } = useVideoConfig(); const t = frame / fps; const k = width / 1080;
  const s = SHOTS.find((x) => t >= x.start && t < x.end);
  if (!s || s.kind !== "still" || (have as string[]).includes(s.src ?? s.id)) return null;
  return (
    <AbsoluteFill style={{ background: "radial-gradient(ellipse at 50% 40%, #10202c 0%, #04070b 70%)", alignItems: "center", justifyContent: "center" }}>
      <div style={{ fontFamily: SANS, fontWeight: 600, fontSize: 24 * k, letterSpacing: 8 * k, color: "#ffd27a" }}>SHOT {String(s.index + 1).padStart(2, "0")} · KEYFRAME PENDING</div>
      <div style={{ fontFamily: SERIF, fontWeight: 600, fontSize: 84 * k, color: "#f4efe6", textAlign: "center", width: 860 * k, marginTop: 24 * k, lineHeight: 1.05 }}>{s.title}</div>
    </AbsoluteFill>
  );
};
