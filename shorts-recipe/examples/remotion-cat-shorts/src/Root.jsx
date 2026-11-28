import { Composition } from 'remotion';
import { Look } from './Look.jsx';
import { Donut, DONUT_FRAMES } from './dn/Donut.jsx';
import { Flehmen, FX_FRAMES } from './fx/Flehmen.jsx';
import { Boxes, BX_FRAMES } from './bx/Boxes.jsx';
export const Root = () => (<>
  <Composition id="Look" component={Look} durationInFrames={1} fps={30} width={1080} height={1080} />
  <Composition id="Donut" component={Donut} durationInFrames={DONUT_FRAMES} fps={30} width={1080} height={1920} />
  <Composition id="Flehmen" component={Flehmen} durationInFrames={FX_FRAMES} fps={30} width={1080} height={1920} />
  <Composition id="Boxes" component={Boxes} durationInFrames={BX_FRAMES} fps={30} width={1080} height={1920} />
</>);
