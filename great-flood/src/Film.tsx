import React, { useEffect, useMemo, useRef, useState } from "react";
import { AbsoluteFill, Audio, staticFile, useCurrentFrame, useVideoConfig, delayRender, continueRender } from "remotion";
import { ThreeCanvas } from "@remotion/three";
import { useFrame, useThree } from "@react-three/fiber";
import "@fontsource/cormorant-garamond/500.css";
import "@fontsource/cormorant-garamond/600.css";
import "@fontsource/cormorant-garamond/500-italic.css";
import "@fontsource/inter/500.css";
import "@fontsource/inter/600.css";
import "@fontsource/inter/700.css";
import { buildFilm, Assets } from "./film/film";
import { loadAssets, loadClipFrame } from "./film/assets";
import { SHOTS } from "./cut";
import { Captions } from "./overlays/Captions";
import { Title, MapLabels, EndCard, Slate } from "./overlays/Titles";
import { Rain } from "./overlays/Rain";

/** Hands the canvas to the film engine: one deterministic render per Remotion frame. */
const Driver: React.FC<{ assets: Assets }> = ({ assets }) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const gl = useThree((s) => s.gl);
  const engine = useMemo(() => buildFilm(gl, width, height, assets), [gl, width, height, assets]);
  const tRef = useRef(0);
  tRef.current = frame / fps;
  // priority 1 = we own the render loop; ThreeCanvas advances it once per frame
  useFrame(() => engine.render(tRef.current), 1);

  // motion clips: fetch this frame's picture and depth, then draw again before Remotion takes the frame
  const advance = useThree((s) => s.advance);
  const clip = useMemo(() => SHOTS.filter((s) => assets.clips[s.id]).map((s) => ({ id: s.id, f0: Math.round(s.start * fps), f1: Math.round(s.end * fps), n: assets.clips[s.id] })), [assets, fps]);
  const cur = clip.find((c) => frame >= c.f0 && frame < c.f1);
  const k = cur ? Math.min(frame - cur.f0, cur.n - 1) : -1;
  useEffect(() => {
    if (!cur) return;
    const handle = delayRender(`clip ${cur.id} frame ${k}`);
    let live = true;
    loadClipFrame(cur.id, k).then((f) => {
      if (!live) { f.img.dispose(); f.aux.dispose(); return; }
      const old = assets.clipFrame;
      assets.clipFrame = f;
      old?.img.dispose(); old?.aux.dispose();
      advance(performance.now());
      continueRender(handle);
    }).catch((e) => { console.error(e); continueRender(handle); });
    return () => { live = false; continueRender(handle); };
  }, [cur?.id, k, assets, advance]);
  return null;
};

export const Film: React.FC<{ captions?: boolean }> = ({ captions = true }) => {
  const { width, height } = useVideoConfig();
  const [assets, setAssets] = useState<Assets | null>(null);
  const [handle] = useState(() => delayRender("Loading keyframes, depth maps, textures and fonts"));
  useEffect(() => {
    Promise.all([loadAssets(), document.fonts.ready.then(() => Promise.all([
      document.fonts.load('600 40px "Cormorant Garamond"'), document.fonts.load('italic 500 40px "Cormorant Garamond"'), document.fonts.load('700 40px "Inter"'),
    ]))]).then(([a]) => { setAssets(a); continueRender(handle); }).catch((e) => { console.error(e); throw e; });
  }, [handle]);
  return (
    <AbsoluteFill style={{ backgroundColor: "black" }}>
      {assets && (
        <ThreeCanvas width={width} height={height} dpr={1} gl={{ antialias: false, preserveDrawingBuffer: true, powerPreference: "high-performance" }}>
          <Driver assets={assets} />
        </ThreeCanvas>
      )}
      <Rain />
      <Slate />
      <MapLabels />
      <Title />
      <EndCard />
      {captions && <Captions />}
      <Audio src={staticFile("audio/mix.mp3")} />
    </AbsoluteFill>
  );
};
