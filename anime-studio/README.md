# Anime Studio

A code-only pipeline for anime-style scenes: worlds, characters, effects, camera direction, compositing and sound are all written in code on top of three.js and Web Audio, and rendered to video with Playwright and ffmpeg. Everything is procedural or open source, so there are no paid assets or licences to track.

## Worlds

| World | What it is |
| --- | --- |
| [`worlds/mountain-lake`](worlds/mountain-lake) | A Dolomite-style lake valley repainted from a reference photo, explored with a shinobi who can be shown in a realistic style or a cel-shaded anime style. 360°, with day, golden hour and night. A rival waits on the water, a chestnut horse and a red retriever roam the meadow, and a fully directed 35-second duel plays out on the lake. |

Open `worlds/mountain-lake/index.html` in a browser. Drag to orbit the camera, `W A S D` to move, `Shift` for the ninja run, `Space` to jump, scroll to zoom, `V` for first person, `F` to start the duel, `C` to switch between playing the shinobi, the horse and the dog, `H` to hide the controls. The **Realistic / Anime** button switches the character look. On a phone, the left thumb moves (push far to sprint) and the right thumb turns the camera.

## How a world is put together

- **Shape**: one height function defines the valley, the pond, the terraced hill and the peak. A dense grid covers the walkable area and stretches out to the far ranges.
- **Look**: every surface uses a banded cel shader with hand-picked light and shadow colours, so a time of day is just a palette plus a sun direction. Long shadows are baked on the CPU when the mood changes.
- **Life**: pines, boulders, grass, flowers and drifting seeds (fireflies at night) are instanced. The grass is a single tile that wraps around the camera.
- **Hero** (`hero.js`): an original young shinobi with realistic proportions, built from lofted cross-sections (torso, limbs, hands with jointed fingers and thumbs, boots) instead of primitives. The design borrows shonen-ninja conventions (headband, scarf, back scroll, arms-back sprint) without copying any existing character.
  - *Materials*: physically based shading (GGX specular, Smith visibility, Fresnel) with wrapped subsurface light for skin, cloth sheen, and procedural detail bump-mapped in the shader: knit scarf, woven tunic, bandage wraps, stitched leather, engraved steel plates, paper scroll.
  - *Head*: a sculpted head mesh (eye sockets, nose, lips, jaw, chin), eyeballs with iris fibres, a limbal ring, a reacting pupil and a corneal glint, eyelids, lashes and ears. The hair is hundreds of tapered strand clumps that follow the scalp and grow from a crown whorl, lit with two-lobe Kajiya-Kay highlights and swinging on a spring.
  - *Face rig*: jaw, smile, snarl, frown, brows, furrow and squint deform the face in the vertex shader, with teeth, tongue and mouth cavity drawn inside the open mouth. Twelve expressions (neutral, calm, focus, fierce, shout, strain, pain, shock, smirk, smile, tired, closed) blend into each other, with breathing, blinks, and gaze that tracks a target with small saccades.
  - *Motion*: every pose goes through a critically damped spring sampled at 240 Hz, so blends between poses ease in and out instead of snapping; hit-stops hold the spring and scene cuts reset it.
  - *Shadows*: each character has its own shadow map, which shades the ground, grass, water and the character itself with soft edges.
  - *Anime look*: the same rig switches to banded cel shading with an inverted-hull ink outline (`animeWorld.setLook('anime')`).
- **Rival** (`hero.js`, `style: 'rival'`): the same rig with a different silhouette (long silver hair swept into a tail, charcoal coat with a stand collar, violet sash, steel shin guards, a scarred cheek, scratched headband). Both rigs share a library of fight poses (guard, strikes, kick, block, hit, hand sign, charge, thrust, slash, kneel) blended on top of locomotion.
- **Animals** (`animals.js`): a chestnut horse (white blaze, stockings, black snaffle bridle) and a red retriever (white chest, paws and tail tip), modelled on a reference photo.
  - *Bodies*: lofted, sculpted meshes skinned on the CPU to a skeleton of spine, neck, head, jaw, ears, four legs and a tail. The horse has a strand mane, forelock and tail lit with Kajiya-Kay highlights; the dog has shell fur, a tongue and a leather collar.
  - *Gaits*: walk, trot, canter and gallop blend by speed. Each leg has its own phase and duty factor, hooves and paws are placed on the terrain with two-bone IK, and the body bobs, pitches and flexes its spine (the dog's gallop is a rotary double-suspension gait). Tails are verlet chains that swish and wag.
  - *Behaviour*: the horse grazes, wanders and sometimes breaks into a gallop, and turns to watch you when you come close. The dog follows the horse, sits, runs laps around it, trots over to greet the shinobi, and now and then stands up on its hind legs against the horse's shoulder while the horse lowers its head to it, as in the photo.
  - *Play as an animal*: `C` (or the button next to the duel controls) hands the controls to the horse or the dog. `W A S D` trots, `Shift` gallops, and the camera follows at a distance that fits each animal. `V` gives the animal's own eye view.
  - *Shadows*: four shadow maps (shinobi, rival, horse, dog), each sized to its caster.
- **Lens**: a planar reflection for the lake, then an HDR compositor (see below).

## The duel: anime fight compositing in code

`fight.js` directs the fight; `fx.js` draws the effects; `sfx.js` makes the sound; the compositor in `world.js` finishes the frame. Everything is a pure function of the fight clock, so the sequence can be played, scrubbed or rendered frame by frame with identical results.

- **Timing like key animation**: screen time is remapped to story time with hit-stops (the whole world freezes on contact) and slow motion. Poses are evaluated every frame and smoothed by the pose spring.
- **Smear frames**: each mesh remembers its previous world matrix. When a part moves faster than about 2.6 m/s, the vertex shader drags its trailing side back along the motion and flattens its shading, the way animators draw smears on fast strikes, kicks and dashes.
- **Acting**: each character has an expression timeline that follows the beats: calm in the standoff, battle cries at the first clash, strain in the flurry, pain on hits, eyes closed while gathering a technique, shock and pain for the rival when the flash step lands, and a tired smile at the end. Close-ups cut to both faces for the finish.
- **Choreography**: a standoff, a dash across the water, a slow-motion first clash, a 12-move flurry, a knockback, two charged techniques (the rival's violet lightning spear 紫電槍, the hero's hurricane palm 颶風掌), a head-on collision, and a flash step (一閃) that ends it.
- **Effects** (`fx.js`): stateless GPU particles (spray, cel smoke, sparks, motes, leaves, foam), water crowns, shock rings, light domes, energy orbs, a wind vortex, seeded lightning that re-draws on twos, slash arcs and speed trails. Energy lights tint the characters and the lake, and footsteps and impacts send ring waves across the water.
- **Camera**: 27 directed shots: crane moves, eye close-ups, tracking dashes, orbits around the flurry, low angles, an aerial for the collision, face close-ups after the finishing blow, and a crane out at the end. Shake, zoom punches and lens choice are part of each shot.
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
animeWorld.setLook('anime');                           // 'real' | 'anime' character look
animeWorld.setHero({ x: -30, z: 20, facing: 1.57, speed: 8.6, phase: 1.3 });   // speed picks idle / jog / sprint
animeWorld.setHero({ x: 3, z: -10, facing: 0, act: 'guard', expr: 'fierce', look: { x: 0, y: 1.6, z: 0 } });
animeWorld.setRival({ x: -4, z: -14, facing: 3.1, expr: 'smirk' });               // pose and act the rival too
animeWorld.setAnimal('horse', { x: -8, z: -6, facing: 0.4, speed: 12, phase: 0.3 });   // pose the horse (or 'dog')
animeWorld.setAnimal('dog', { x: -7.6, z: -5.3, facing: 3.5, rear: 1 });           // the standing greet
animeWorld.setAnimal('horse', null);                   // back to its own behaviour
animeWorld.setControl('horse');                        // 'hero' | 'horse' | 'dog'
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

1. Scanned or sculpted characters: the realistic look is still procedural geometry. True film photorealism would need a scanned or sculpted, rigged model (for example a glTF made in Blender or MakeHuman) with baked texture maps, loaded into the same rig and shaders.
2. Saddle and riding: let the shinobi mount the horse.
3. Sweat drops, tears and wind-blown cloth for close-ups.
4. A shot editor: move the `SHOTS` and `MOVES` tables into JSON so fights can be cut without touching code.
5. More backgrounds from reference photos, sharing the same shaders, palette system and fight engine.
