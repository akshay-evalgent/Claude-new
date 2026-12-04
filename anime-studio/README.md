# Anime Studio

A code-only pipeline for anime-style scenes: worlds, characters, effects, camera direction, compositing and sound are all written in code on top of three.js and Web Audio, and rendered to video with Playwright and ffmpeg. Everything is procedural or open source, so there are no paid assets or licences to track.

## Worlds

| World | What it is |
| --- | --- |
| [`worlds/mountain-lake`](worlds/mountain-lake) | A Dolomite-style lake valley repainted from a reference photo, explored with a cel-shaded shinobi. 360°, with day, golden hour and night. A rival waits on the water, and a fully directed 35-second duel plays out on the lake. |

Open `worlds/mountain-lake/index.html` in a browser. Drag to orbit the camera, `W A S D` to move, `Shift` for the ninja run, `Space` to jump, scroll to zoom, `V` for first person, `F` to start the duel, `H` to hide the controls. On a phone, the left thumb moves (push far to sprint) and the right thumb turns the camera.

## How a world is put together

- **Shape**: one height function defines the valley, the pond, the terraced hill and the peak. A dense grid covers the walkable area and stretches out to the far ranges.
- **Look**: every surface uses a banded cel shader with hand-picked light and shadow colours, so a time of day is just a palette plus a sun direction. Long shadows are baked on the CPU when the mood changes.
- **Life**: pines, boulders, grass, flowers and drifting seeds (fireflies at night) are instanced. The grass is a single tile that wraps around the camera.
- **Hero** (`hero.js`): an original young shinobi built from capsules, lathed limbs and cones, with an inverted-hull ink outline. Idle, jog, sprint and jump are procedural poses blended by speed; the scarf tails are a small rope simulation. The design borrows shonen-ninja conventions (headband, scarf, back scroll, arms-back sprint) without copying any existing character.
- **Rival** (`hero.js`, `style: 'rival'`): the same rig with a different silhouette (swept silver hair, long charcoal coat, violet sash, scratched headband). Both rigs share a library of fight poses (guard, strikes, kick, block, hit, hand sign, charge, thrust, slash, kneel) blended on top of locomotion.
- **Lens**: a planar reflection for the lake, then an HDR compositor (see below).

## The duel: anime fight compositing in code

`fight.js` directs the fight; `fx.js` draws the effects; `sfx.js` makes the sound; the compositor in `world.js` finishes the frame. Everything is a pure function of the fight clock, so the sequence can be played, scrubbed or rendered frame by frame with identical results.

- **Timing like key animation**: screen time is remapped to story time with hit-stops (the whole world freezes on contact) and slow motion. Limbs update on twos (12 poses a second) while the camera and effects run at full rate, the way TV anime is drawn.
- **Choreography**: a standoff, a dash across the water, a slow-motion first clash, a 12-move flurry, a knockback, two charged techniques (the rival's violet lightning spear 紫電槍, the hero's hurricane palm 颶風掌), a head-on collision, and a flash step (一閃) that ends it.
- **Effects** (`fx.js`): stateless GPU particles (spray, cel smoke, sparks, motes, leaves, foam), water crowns, shock rings, light domes, energy orbs, a wind vortex, seeded lightning that re-draws on twos, slash arcs and speed trails. Energy lights tint the characters and the lake, and footsteps and impacts send ring waves across the water.
- **Camera**: 27 directed shots: crane moves, eye close-ups, tracking dashes, orbits around the flurry, low angles, an aerial for the collision, and a crane out at the end. Shake, zoom punches and lens choice are part of each shot.
- **Compositor**: HDR bloom in two levels, god rays, depth of field on close-ups, chromatic aberration, screen-space shockwaves, radial and parallel speed lines, impact frames (ink silhouettes on paper, negative, red), flash frames, a 2.39:1 letterbox, paper grain and a highlight roll-off so energy burns to white instead of clipping.
- **Sound** (`sfx.js`): whooshes, impacts, splashes, crackling lightning, wind, charge-ups, a booming collision and a closing sting, all synthesized with Web Audio. The same event list plays live and renders offline for the video.

In the browser: press **Watch the duel** (or `F` while walking). `Space` pauses, the arrow keys step a frame, `Esc` leaves the fight.

### Render the duel to MP4

```bash
node tools/render-fight.mjs duel.mp4
```

Options: `--size 1920x1080`, `--fps 24`, `--mood dusk`, `--from 18 --to 24` for a section, `--swiftshader` on machines without a GPU, `--three path/to/three.min.js` to serve three.js locally. Needs Playwright and ffmpeg.

## Driving a world from a renderer

Each world exposes `window.animeWorld` so a frame-accurate renderer can take over the camera and the clock:

```js
animeWorld.freeze();                                   // stop the realtime loop
animeWorld.setMood('dusk');                            // 'day' | 'dusk' | 'night'
animeWorld.setHero({ x: -30, z: 20, facing: 1.57, speed: 8.6, phase: 1.3 });   // speed picks idle / jog / sprint
animeWorld.followCamera({ yaw: 0.5, pitch: -0.08, dist: 3 });                  // orbit the hero, or:
animeWorld.setCamera({ x: 0, z: -6.5, yaw: -0.13, pitch: 0.07 });              // a free camera
animeWorld.render(frame / 30);                         // draw the frame for this timestamp

animeWorld.fight.enter({ autoplay: false });           // the duel, frame-exact
animeWorld.fight.renderAt(12.5);                       // draw the fight at 12.5 s of screen time
await animeWorld.fight.renderWav();                    // its soundtrack as a base64 WAV
```

## Single-file build

```bash
node tools/bundle.mjs worlds/mountain-lake mountain-lake.html
```

This inlines the world's scripts into one HTML fragment that can be published as a single page.

## Next

1. Faces: blinks, gritted teeth and sweat drops for close-ups; smear frames on the fastest strikes.
2. A shot editor: move the `SHOTS` and `MOVES` tables into JSON so fights can be cut without touching code.
3. More backgrounds from reference photos, sharing the same shaders, palette system and fight engine.
