import React, { useMemo } from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { CUES } from "../cut";

type Word = { text: string; start: number; end: number };
type Chunk = { words: Word[]; start: number; end: number };

/** Split each narration line into short caption cards, timing words by their share of the line. */
function buildChunks(): Chunk[] {
  const chunks: Chunk[] = [];
  for (const c of CUES) {
    const words = c.text.split(/\s+/);
    // spoken length ≈ letters, plus a breath for punctuation
    const weight = (w: string) => w.replace(/[^A-Za-z']/g, "").length + 1.2 + (/[,:]$/.test(w) ? 2.2 : 0) + (/[.]$/.test(w) ? 1 : 0);
    const total = words.reduce((s, w) => s + weight(w), 0);
    let t = c.start;
    const timed: Word[] = words.map((w) => { const d = ((c.end - c.start) * weight(w)) / total; const o = { text: w, start: t, end: t + d }; t += d; return o; });
    let cur: Word[] = [];
    const flush = () => { if (cur.length) chunks.push({ words: cur, start: cur[0].start, end: cur[cur.length - 1].end }); cur = []; };
    for (const w of timed) {
      cur.push(w);
      const len = cur.map((x) => x.text).join(" ").length;
      if (/[,.:]$/.test(w.text) || len > 17 || cur.length >= 4) flush();
    }
    flush();
  }
  // a card stays up until the next one, unless there is a real pause
  for (let i = 0; i < chunks.length - 1; i++) chunks[i].end = Math.min(chunks[i + 1].start, chunks[i].end + 0.35);
  chunks[chunks.length - 1].end += 0.5;
  return chunks;
}

export const Captions: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps, width } = useVideoConfig();
  const t = frame / fps;
  const chunks = useMemo(buildChunks, []);
  const k = width / 1080;
  const ch = chunks.find((c) => t >= c.start - 0.04 && t < c.end);
  if (!ch) return null;
  const age = t - ch.start;
  const pop = Math.min(1, Math.max(0, (age + 0.04) / 0.12));
  return (
    <AbsoluteFill style={{ justifyContent: "flex-start", alignItems: "center", pointerEvents: "none" }}>
      <div style={{
        marginTop: 1310 * k, maxWidth: 900 * k, textAlign: "center", fontFamily: "Inter, sans-serif", fontWeight: 700, fontSize: 62 * k,
        lineHeight: 1.15, letterSpacing: -0.5 * k, color: "#fff", opacity: pop, transform: `translateY(${(1 - pop) * 14 * k}px) scale(${0.97 + 0.03 * pop})`,
        textShadow: `0 ${2 * k}px ${5 * k}px rgba(0,0,0,0.95), 0 0 ${26 * k}px rgba(0,0,0,0.75), 0 0 ${60 * k}px rgba(0,0,0,0.5)`,
      }}>
        {ch.words.map((w, i) => {
          const on = t >= w.start - 0.03;
          const now = on && t < w.end + 0.02;
          return (
            <span key={i} style={{ color: now ? "#ffd27a" : on ? "#ffffff" : "rgba(255,255,255,0.55)", marginRight: i < ch.words.length - 1 ? "0.26em" : 0, display: "inline-block",
              transform: `translateY(${now ? -3 * k : 0}px)` }}>{w.text}</span>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};
