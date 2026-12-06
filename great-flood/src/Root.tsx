import React from "react";
import { Composition } from "remotion";
import { Film } from "./Film";
import timeline from "./timeline.json";

export const Root: React.FC = () => (
  <Composition
    id="GreatFlood"
    component={Film}
    width={1080}
    height={1920}
    fps={timeline.fps}
    durationInFrames={timeline.durationInFrames}
  />
);
