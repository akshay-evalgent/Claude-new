# How A Hole In Your Yard Becomes A Fridge: a "how X becomes Y" build short

A 38-second vertical short (9:16) in the style of How Building Explained. A worker in blue overalls
builds the thing step by step. The second-person narration gives one instruction per shot, with its
reason or its number. Cutaways show the inside, big numbers float in the frame, and the last line is
a warning. The script is original: a root cellar, the underground pantry that keeps food cold with no
power at all.

Built entirely from code with Blender (`bpy`), free CC0 assets and a free neural voice, on the same
pipeline as `../snowshelter` (whose cutter-and-cutaway method this reuses), `../doghouse`, `../nobody3d`
and `../votedout`.

- `rootcellar_captions.mp4`: the short with burned-in one-word captions (upload this one)
- `rootcellar.mp4`: the same without captions

## Script

> Your fridge needs power. A hole in your yard doesn't. Dig a pit, two and a half meters deep. Down
> there, the ground stays around ten degrees, summer and winter. Line the walls with stone, so the soil
> doesn't cave in. Roof it with logs, and bury it under half a meter of soil. Add two pipes. Cold air
> sinks in through the low one, and warm air rises out the high one. Leave the floor bare earth, so the
> air stays damp. Build shelves, and fill them up. Outside, it's thirty five degrees. Down here, it's
> ten. Potatoes, carrots and cabbage stay fresh for months. Just keep the apples away from the
> potatoes... or your potatoes start to sprout.

**The facts.** A couple of metres down, soil temperature barely moves with the seasons. It sits near
the local yearly average, around 10°C in much of the temperate world. A root cellar uses this with
thick earth cover, two vents (a low intake and a high exhaust, so cool air flows in and warm air
rises out) and an earth or gravel floor that keeps the humidity high (85–95%), which stops roots and
cabbages drying out. Potatoes and carrots keep for 4–6 months this way. Apples give off ethylene gas,
which makes potatoes sprout, so the two are stored apart.

## Shots (17, cut to the narration)

The finished cellar in section; the spade biting into the lawn; the cutaway as the pit deepens, with a
depth bar ("2.5 m"); the camera sinking to the bottom ("10°C"); summer flipping to winter above, with
"30°C" becoming "-10°C" while the "10°C" below doesn't change; the stone lining rising course by course
as he sets stones; the logs dropping across the pit; the soil heaped on top ("0.5 m"); the two pipes
sliding in, with blue air falling in at the low end and orange air rising out of the high one; kneeling
on the bare earth floor; the shelves and food popping in; outside in the sun ("35°C"); inside, arms
crossed ("10°C"); along the shelves ("6 MONTHS"); the apple basket set down beside the potatoes,
ethylene drifting across; and the potatoes sprouting.

## How it's built

The ground is a solid soil block whose shader colours faces by where they are: grass on the top face,
soil strata (dark topsoil over lighter subsoil) on vertical faces, and bare earth on floors and stair
treads. So whatever a boolean cut reveals is coloured correctly. The pit, the stair trench and the
cutaway are boolean cutters keyed per shot (Manifold solver, as in `../snowshelter`). The pit cutter's
depth is keyed while he digs. The stone lining is four wall slabs behind a mask cutter that rises one
course at a time. Each log has its origin at its back end, so the cutaway shortens it to the section
plane and its end grain shows. A boolean on the logs gave their cap faces holes. The world mixes a
summer and a winter Poly Haven HDRI. The winter one is keyed in for the flip, along with snow on the
lawn and the geometry-nodes snowfall from `../snowshelter`.

| File | Job |
|---|---|
| `voiceover.py` | Narration with Kokoro (`am_michael`, speed 1.12), plus `vo_timing.json` |
| `timeline.py` | The 17-shot list, cut to the narration (yard / cutaway) |
| `yard.py` | Summer/winter world (sun placed behind the cutaway camera), the soil block and its ground shader, the lawn, the pit/stairs/section cutters, the stone lining and its mask, the door frame, the roof logs, the soil cover, the vent pipes, the shelves, procedural potatoes, carrots, cabbages, jars and crates, the apple basket, the lantern, the air motes and the callouts |
| `cast_rc.py` | The builder (`../snowshelter/cast_sn.py`), plus a `hot` expression |
| `poses_rc.py` | Holding a stone or basket, wiping the brow, hands on hips, arms crossed, touching the floor; digging and kneeling from `../snowshelter/poses_sn.py` |
| `shots_rc.py` | The build (cutter depths, wall courses, falling logs, the cover, pipes, pop-ins), the season flip, the performance and faces, the air paths, the sprouts, one camera per shot |
| `scene.py` | Builds and keys everything; stills / preview / render / save, `--from-blend` |
| `sound.py` | Synthesised yard (birds, breeze, far mower), cellar hush, winter gust, digging, stones, logs, soil, pipes, air whooshes, pops, music |
| `fetch_assets.py` | Poly Haven HDRIs, textures and models |
| `test_set.py` | Check renders of the set (summer cutaway, outside, winter cutaway) |

## Run it

```bash
export QS_SCRATCH=/path/to/work/dir      # with dl/ (MakeHuman data + CC0 packs) and tts/ (Kokoro), as for ../quicksand
python3 -I fetch_assets.py
ttsenv/bin/python voiceover.py
python3 sound.py
python3 -I scene.py stills --res 270 480 --samples 10
python3 -I scene.py save
python3 -I scene.py render 1080 1920 32 --from-blend
python3 -I ../quicksand/assemble.py rootcellar_captions.mp4 --captions --words 1 --cap-y 0.62 --cap-size 0.085
```

The delivered cut was rendered at 432x768 with 12 samples on 4 CPU cores (no GPU here) and assembled
with `--upscale 1080 1920`.

## Licences

- MakeHuman character data and asset packs: CC0
- Poly Haven HDRIs (suburban_garden, snowy_park_01), textures (stone_wall, excavated_soil_wall,
  brown_mud_dry, bark_brown_02, brown_planks_07) and models (rusted_spade_01, wicker_basket_01,
  food_apple_01, Lantern_01): CC0
- Kokoro TTS: Apache-2.0
- Sound and music: synthesised in `sound.py`
- Fonts: Open Sans (callouts and captions, SIL OFL)
