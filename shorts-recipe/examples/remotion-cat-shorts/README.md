# Remotion cat shorts: the shared project

One Remotion project renders thirteen shorts:
- `Donut`: [Why Cats Sleep Curled Up Like A Donut](../why-cats-sleep-curled-up-like-a-donut/)
- `Flehmen`: [Why Cats Make That Face At Your Shoes](../why-cats-make-that-face-at-your-shoes/)
- `Boxes`: [Why Cats Sit In Boxes](../why-cats-sit-in-boxes/)
- `Tongue`: [Why A Cat's Tongue Feels Like Sandpaper](../why-a-cats-tongue-feels-like-sandpaper/)
- `Headbutt`: [Why Cats Headbutt You](../why-cats-headbutt-you/)
- `Pupils`: [Why Cats' Pupils Are Slits](../why-cats-pupils-are-slits/)
- `Ice`: [Why Ice Is Slippery](../why-ice-is-slippery/)
- `Hibernate`: [What If Humans Could Hibernate](../what-if-humans-could-hibernate/)
- `Mind`: [Play Video Games With Your Mind](../play-video-games-with-your-mind/)
- `Tree`: [Why Cats Attack Christmas Trees](../why-cats-attack-christmas-trees/)
- `Yule`: [The Yule Cat](../the-yule-cat/)
- `Reindeer`: [Why Reindeer Eyes Turn Blue in Winter](../why-reindeer-eyes-turn-blue/)
- `Foil`: [Why Cats Hate Aluminium Foil](../why-cats-hate-aluminium-foil/)

## Stack

| Piece | Used for |
|---|---|
| Remotion 4 | the timeline, per-frame rendering in headless Chrome, and the HTML/CSS labels on top of the 3D |
| three.js 0.186 + @react-three/fiber 9 | the scenes |
| @react-three/drei 10 | HDRI environments and backgrounds (`<Environment>`), contact shadows |
| @react-three/postprocessing 3 | depth of field driven by each shot's camera, bloom, ACES tone mapping, chromatic aberration, vignette, grain |
| Poly Haven | HDRIs (CC0) |
| ambientCG | PBR texture sets: colour, normal, roughness (CC0); for #49 a scanned sheet of crumpled aluminium foil (Foil001) |
| Smithsonian 3D | the sneakers (CC0, Open Access) |
| Poly Haven models | #46–#47: a scanned fir sapling (three variants nested into one full Christmas tree), a sofa, an armchair, a side table, a wicker basket, a spinning wheel, an oil lamp, a painted cabinet and bench, a candlestick and street lamps; #49: a cutting board, a wooden bowl and a potted plant (CC0) |
| Poly Haven textures | #47: plank siding and wall panelling, old floor planks, withered grass, snow, knitted fleece, mossy stone; #49: a marble worktop and kitchen cabinet wood (CC0) |
| Sketchfab via the Objaverse mirror on Hugging Face | cat scans, the rigged cat, the cat skull; for the last three shorts a boot scan, a skate, a bear, a heart, a lemur, a tree trunk, astronauts, a game controller, a keyboard, a monitor, an MRI scanner and a brain; for #48 a reindeer, a white wolf and Santa's sleigh (CC BY 4.0), and NASA's Mars (CC0). Each short's README credits its models. |

Versions are pinned in `package.json`.

Built in code for #46–#47 (`src/xm/`):

- **Christmas tree decorations** (`deco.js`), hung on the scan's real twigs: baubles with a pendulum swing, fairy lights, tinsel, a star, presents in painted wrapping paper, falling snow.
- **Iceland** (`iceland.js`):
  - turf houses with a triplanar snow/grass/stone material
  - a valley with mountains, an aurora and vent smoke
  - a 6,500-bulb light sculpture sampled from the posed cat
- **A reindeer's eye** (`eye.js`, #48): a macro eye (iris fibres, a horizontal pupil glowing with the tapetum's colour, a wet cornea, lashes, fur) and a cut-away with the lens, retina and mirror, light rays and pressure arrows.

Built in code for #48–#49 (`src/rd/`, `src/af/`):

- **#48:** the reindeer model is split into body and antlers in code, by its connected parts, so an antler can fall; a UV view swaps every material.
- **#49:** a kitchen worktop, cabinets and splashback; sheets of foil whose crumples and dents are a function of time, lit by a neutral studio-room reflection (three.js `RoomEnvironment`); light patches thrown by the foil.

For more free sources and tools, see [`../../ASSETS.md`](../../ASSETS.md).

## How a frame is made (`src/engine/Stage.jsx`)

1. The composition finds the shot that owns the frame. A shot is a React component (JSX plus imperative three.js objects) with a camera function `cam(u)` that returns position, target, fov, roll and focus.
2. R3F runs with `frameloop="never"`. The **Driver** waits until the assets and the post-processing composer are ready. It then calls R3F's `advance()` several times inside the frame's shutter (180°), and averages the results into a 2D canvas. That gives real motion blur. The number of sub-frames (2–7) comes from how far the image moves in that frame, so fast whips get more.
3. Depth of field takes its focus distance from the shot's camera each sub-frame.
4. Labels, pins and HUDs are HTML on top. They're positioned by projecting 3D points through the same `cam(u)`, so they stick to the scene.

Camera moves (`src/engine/cam.js`):
- keyframes with ease curves (mostly a fast-in, long-glide "zoom" ease)
- orbits
- whips: a fast sideways swing at a shot's start or end, which the motion blur smears

## Render

```bash
npm ci
export CHROME=/path/to/chrome-headless-shell        # software WebGL; scripts/chrome.sh adds --enable-unsafe-swiftshader
python3 scripts/fetch_assets.py                     # downloads everything into public/
node scripts/stills.mjs Donut stills 30 300 600     # a few stills
node scripts/render.mjs Donut frames 60 3           # all frames, in resumable chunks, 3 tabs
# faster: software WebGL draws on one core per browser, so run one worker per core on its own range
for r in "0 249" "250 499" "500 749" "750 999"; do node scripts/render.mjs Yule frames 20 1 $r & done; wait
# or a shared queue: each worker claims the next free chunk of 20 frames, so no worker sits idle at the end
for k in 1 2 3 4; do node scripts/render.mjs Foil frames 20 1 queue & sleep 15; done; wait
scripts/finish.sh yc frames work vo sounds      # #46-#49: mix, master and encode into the example folder (xt|yc|rd|af)
```

Each short's `build.sh` runs the whole pipeline: sounds, assets, voice, frames, mix, encode (`build_short.sh`).

## Licence note

Remotion is free for individuals and for companies of up to 3 people. Larger companies need a Remotion company license (remotion.dev/license). three.js, R3F, drei and postprocessing are MIT.
