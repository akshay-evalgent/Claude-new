import React, { useLayoutEffect, useRef } from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { SHOTS, lightning } from "../cut";

/**
 * Rain over the frame, in three layers (far fine streaks, mid, near fat drops that blur past), each a pure
 * function of time so every render matches. Lightning lights the drops. Shots ask for it in src/shots.json.
 */
const LAYERS = [
  { n: 520, len: 26, w: 1.0, speed: 2600, alpha: 0.16, drift: 0.6 },
  { n: 240, len: 48, w: 1.6, speed: 3600, alpha: 0.2, drift: 1.0 },
  { n: 60, len: 110, w: 2.6, speed: 5200, alpha: 0.18, drift: 1.5 },
];
const hash = (i: number, k: number) => { const x = Math.sin(i * 127.1 + k * 311.7) * 43758.5453; return x - Math.floor(x); };

export const Rain: React.FC = () => {
  const frame = useCurrentFrame(); const { fps, width, height } = useVideoConfig(); const t = frame / fps;
  const ref = useRef<HTMLCanvasElement>(null);
  const s = SHOTS.find((x) => t >= x.start && t < x.end);
  // ease the rain in and out at the cuts it spans, so neighbouring rainy shots join up
  const amount = s?.rain ? s.rain.amount * Math.min(1, (t - s.start) / 0.12 + 0.6, (s.end - t) / 0.12 + 0.6) : 0;
  useLayoutEffect(() => {
    const c = ref.current; if (!c) return;
    const g = c.getContext("2d")!; g.clearRect(0, 0, width, height);
    if (!s?.rain || amount <= 0) return;
    const ang = (s.rain.angle * Math.PI) / 180, dx = Math.sin(ang), dy = Math.cos(ang);
    const L = Math.min(1, lightning(t));
    g.lineCap = "round";
    LAYERS.forEach((ly, li) => {
      const n = Math.round(ly.n * amount);
      g.strokeStyle = `rgba(${200 + 55 * L}, ${215 + 40 * L}, 255, ${Math.min(0.85, ly.alpha * (1 + 2.5 * L))})`;
      g.lineWidth = ly.w * (width / 1080);
      g.beginPath();
      for (let i = 0; i < n; i++) {
        const span = height + ly.len * 2;
        const ph = hash(i, li) * span + t * ly.speed * (0.85 + 0.3 * hash(i, li + 7));
        const y = (ph % span) - ly.len;
        const x0 = hash(i, li + 3) * (width + 400) - 200 + y * dx / dy * ly.drift * 0.4;
        const len = ly.len * (0.7 + 0.6 * hash(i, li + 11)) * (width / 1080);
        g.moveTo(x0, y); g.lineTo(x0 + dx * len, y + dy * len);
      }
      g.stroke();
    });
  }, [frame, width, height, amount, s?.id]);
  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      <canvas ref={ref} width={width} height={height} style={{ width: "100%", height: "100%" }} />
    </AbsoluteFill>
  );
};
