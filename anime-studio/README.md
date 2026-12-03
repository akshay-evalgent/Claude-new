# Anime Studio

A code-only pipeline for anime-style scenes: worlds are built in three.js, shots will be cut and rendered with Remotion. Everything is procedural or open source, so there are no paid assets or licences to track.

## Worlds

| World | What it is |
| --- | --- |
| [`worlds/mountain-lake`](worlds/mountain-lake) | A Dolomite-style lake valley repainted from a reference photo. Walkable, 360°, with day, golden hour and night. |

Open `worlds/mountain-lake/index.html` in a browser. Drag to look, `W A S D` to walk, arrow keys to turn, `Shift` to run, `H` to hide the controls. On a phone, the left thumb walks and the right thumb looks.

## How a world is put together

- **Shape**: one height function defines the valley, the pond, the terraced hill and the peak. A dense grid covers the walkable area and stretches out to the far ranges.
- **Look**: every surface uses a banded cel shader with hand-picked light and shadow colours, so a time of day is just a palette plus a sun direction. Long shadows are baked on the CPU when the mood changes.
- **Life**: pines, boulders, grass, flowers and drifting seeds (fireflies at night) are instanced. The grass is a single tile that wraps around the camera.
- **Lens**: a planar reflection for the lake, then a post pass that adds soft bloom, ink outlines from the depth buffer and paper grain.

## Driving a world from a renderer

Each world exposes `window.animeWorld` so a frame-accurate renderer can take over the camera and the clock:

```js
animeWorld.freeze();                                   // stop the realtime loop
animeWorld.setMood('dusk');                            // 'day' | 'dusk' | 'night'
animeWorld.setCamera({ x: 0, z: -6.5, yaw: -0.13, pitch: 0.07 });
animeWorld.render(frame / 30);                         // draw the frame for this timestamp
```

## Single-file build

```bash
node tools/bundle.mjs worlds/mountain-lake mountain-lake.html
```

This inlines the world's scripts into one HTML fragment that can be published as a single page.

## Next

1. Characters: cel-shaded rigs with outline shells and a small animation set (idle, walk, run, hand signs).
2. Shots: a Remotion project that drives `animeWorld` for camera moves, speed lines, impact frames and cuts.
3. More backgrounds from reference photos, sharing the same shaders and palette system.
