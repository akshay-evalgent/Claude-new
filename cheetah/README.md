# How A Man Can Train His Body To Run Like A Cheetah: a "how you can become X" explainer short

A 47-second vertical short (9:16) in the style of How Building Explained. The second-person narration
gives one training instruction per shot, each with its reason or its number. Big numbers float in the
frame, the muscles glow when the script names them, and the ending turns the comparison around. The
script is original.

Built entirely from code with Blender (`bpy`), free CC0 assets and a free neural voice, on the same
pipeline as `../rootcellar`, `../snowshelter`, `../nobody3d` and `../votedout`. No CC0 cheetah model
exists, so the cheetah is procedural too.

- `cheetah_captions.mp4`: the short with burned-in one-word captions (upload this one)
- `cheetah.mp4`: the same without captions

## Script

> A cheetah hits 100 km/h. Here's how close you can get. Sprint up a hill, 10 seconds, all out. Short
> bursts build fast-twitch muscle, the same kind that powers a cheetah. Jump and bound, so your tendons
> snap back like springs. Pump your arms hard. Your legs follow. Land under your hips, not in front, so
> you never hit the brakes. Rest 2 days between sessions. Speed grows while you recover. After years of
> this, your foot touches the ground for under a tenth of a second. Each step stretches to 2.5 meters.
> The fastest human ever hit 44 km/h. The cheetah is still twice as fast... but only for about 30
> seconds. Then it has to stop. You can keep running for hours. So if a cheetah ever chases you... just
> survive the first 30 seconds.

**The facts.** Cheetahs reach roughly 100–110 km/h but only in bursts of about 20–30 seconds before
they overheat and must rest. The fastest measured human speed is about 44.7 km/h (Usain Bolt's 2009
100 m world record, between 60 and 80 m). Short, maximal hill sprints and plyometric bounding are
standard sprint training; they train fast-twitch (type II) fibres and the stiffness of the Achilles
tendon, which stores and returns energy like a spring. Elite sprinters' ground contact is about
0.08–0.1 s per step and their steps reach about 2.5–2.7 m. A foot landing well in front of the hips
brakes the body. Humans are among the best endurance runners of all animals, and the plan in the last
line is a joke.

## Shots (16, cut to the narration)

The cheetah at full gallop across the savanna ("100 km/h"); the runner sprinting at the camera on a
stadium track; sprinting up a grassy hill ("10 SEC"); a close tracking shot as his thighs and calves
light up with glowing fibres ("FAST-TWITCH"); the same glow in the galloping cheetah; leaping bounds,
his calves flashing at each landing while a spring squashes on screen; front-on, his arms glowing,
then his legs; reaching out in front with a red line down from his hips ("BRAKES"), then landing under
it in green ("UNDER HIPS"); resting on a bench ("48 HRS", "+ SPEED"); slow motion at foot level, a ring
flashing as the foot touches ("0.09 s"); a wide shot with a bar measuring one step ("2.5 m"); the speed
counting up to "44 km/h"; the cheetah overtaking him in the next lane ("2X"); the cheetah slowing,
then flopping down panting ("30 SEC"); jogging into the sunset ("HOURS"); and the chase, where the
cheetah gives up and lies down while he runs on into the distance ("30 SEC").

## How it's built

**The cheetah** (`cat.py`) is an edge skeleton with a radius per joint, turned into a smooth body by
the Skin modifier and a subdivision surface, then frozen to a mesh. An armature with one bone per
skeleton edge is built to match, weighted by distance to the nearest bones. The coat shader reads the
rest position (stored as an attribute so the spots don't swim as the body bends): tawny fur, Voronoi
spots, and per-vertex attributes for the pale underside (from the normals), the tail rings and the
tear lines. Poses are forward kinematics in the cat's side plane, with every bone's pose matrix
computed directly. `gallop()` is a rotary gallop (spine flexing and extending, hind legs reaching past
the fore legs), plus `trot()`, `lie()` (panting) and `blend()`.

**The runner** is a generic MakeHuman character (`cast_ch.py`) in a plain tee, dark shorts and plain
trainers. The shoes05 mesh is used with its own textures replaced by a flat material, so nothing he
wears carries a logo. `poses_ch.sprint()` keys the run cycle by IK: during stance each ankle moves back
relative to the hips at exactly the body's speed, so planted feet don't slide. Parameter sets give the
sprint, hill sprint, bounding, long stride, overstride, landing under the hips and jog. Glowing muscle
fibres are emission on the skin, masked by attributes built from the rig's vertex weights (legs,
calves, arms) and keyed per shot.

**The places** (`places.py`) are four Poly Haven HDRIs in one world (the method of `../votedout`).
Each has a ground that fades into the photograph: dry ground with scattered golden grass clumps
(geometry nodes) for the savanna and the plains at sunset, a procedural eight-lane track for the
stadium, and a 12° grassy slope for the hill. The sun is matched to each image's brightest pixel.

| File | Job |
|---|---|
| `voiceover.py` | Narration with Kokoro (`am_michael`, speed 1.12), plus `vo_timing.json` |
| `timeline.py` | The 16-shot list, cut to the narration (sav / track / hill / dusk) |
| `cat.py` | The procedural cheetah: skin-modifier body, armature, spotted coat and muscle glow, gallop / trot / lie poses |
| `cast_ch.py` | The runner, his plain trainers, the effort and puff expressions, the muscle glow channels |
| `poses_ch.py` | The planted-foot run cycle and its parameter sets, sitting on the bench |
| `places.py` | The four-HDRI world and sun, the grounds, the track, the hill, the grass scatter |
| `shots_ch.py` | The performance per shot, the glows, the spring, hip lines, contact rings, stride bar, screen callouts, one camera per shot |
| `scene.py` | Builds and keys everything; stills / preview / render / save, `--from-blend` |
| `sound.py` | Savanna, stadium, hill and dusk ambiences, footsteps on the actual foot plants, cheetah footfalls, whooshes, boings, the slow-motion impact, ticks, panting, pops, music |
| `fetch_assets.py` | Poly Haven HDRIs, textures and the grass model |
| `test_cat.py`, `test_run.py`, `test_places.py` | Check renders of the cheetah's poses, the run cycle and the places |

## Run it

```bash
export QS_SCRATCH=/path/to/work/dir      # with dl/ (MakeHuman data + CC0 packs) and tts/ (Kokoro), as for ../quicksand
python3 -I fetch_assets.py
ttsenv/bin/python voiceover.py
python3 sound.py
python3 -I scene.py stills --res 216 384 --samples 8
python3 -I scene.py save
python3 -I scene.py render 1080 1920 32 --from-blend
python3 -I ../quicksand/assemble.py cheetah_captions.mp4 --captions --words 1 --cap-y 0.62 --cap-size 0.085
```

The delivered cut was rendered at 432x768 with 12 samples and motion blur on 4 CPU cores (no GPU here)
and assembled with `--upscale 1080 1920`.

## Licences

- MakeHuman character data and asset packs: CC0
- Poly Haven HDRIs (countrytrax_midday, orlando_stadium, rolling_hills, plains_sunset), textures
  (dry_ground_01, grass_path_2) and model (grass_medium_01): CC0
- Kokoro TTS: Apache-2.0
- Sound and music: synthesised in `sound.py`
- Fonts: Open Sans (callouts and captions, SIL OFL)
