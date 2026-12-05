import React from "react";
import { Composition } from "remotion";
import { EarthDiver } from "./EarthDiver";
import timeline from "./timeline.json";

export const Root: React.FC = () => (
  <Composition
    id="EarthDiver"
    component={EarthDiver}
    width={1080}
    height={1920}
    fps={timeline.fps}
    durationInFrames={timeline.durationInFrames}
  />
);
