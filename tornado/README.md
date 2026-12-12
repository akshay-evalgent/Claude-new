# Tornado Watch: a 3D build story with a twist

A 28-second vertical short (9:16) on the topic picked from Google Trends. "Trending now" for the United
States, past 7 days (read on 12 December 2026), had **"tornado watch" at 1M+ searches, up 1000%**. It was
the biggest trend that was not a game, a match, politics or a death. Related searches were rising with it:
"tornado warning" (50K+, up 1000%), "tornado watch vs warning", "siloam springs tornado" (200K+) and
"tornado near me". The script plays on exactly that confusion: a watch is not a warning.

The script is a chain, each step answered with something bigger. There's a tornado watch, so you... watch,
from a lawn chair, with popcorn. Then it turns into a warning, so you hide in the bathtub. But what if the
whole house goes? So you bolt it to the ground, chain it down, pour concrete. Then it hits: it takes the
trampoline, the mailbox, the neighbour's shed. But your house doesn't budge... so it takes the whole yard,
with you still in the tub. Should've just watched. Built entirely from code with Blender (`bpy`), free CC0
assets and a free neural voice.

- `tornado_captions.mp4`: the short with burned-in one-word captions (upload this one)
- `tornado.mp4`: the same without captions
- `thumbnail.jpg`, `poster.jpg`, `UPLOAD_KIT.md`: thumbnail, stills, title, tags and pinned comment

## Script

> There's a tornado watch. So you watch. Then it turns into a warning. So you hide in the bathtub. But
> what if the whole house goes? So you bolt it to the ground. Chain it down. Pour concrete. Then it hits.
> It takes the trampoline. The mailbox. The neighbor's shed. But your house doesn't budge... so it takes
> the whole yard. With you still in the tub. Should've just watched.

## Shots (16, cut to the narration)

Your phone in your hand, a "TORNADO WATCH" emergency alert on the lock screen (your point of view); you
in a lawn chair on the front lawn with binoculars and a bowl of popcorn, the storm across the road; the
town siren on its pole as a funnel comes down out of the cloud, you on your feet; in the bathtub in a red
bike helmet, pulling a mattress over yourself; peeking out from under it as the ceiling lamp swings; out
at the corner of the house, still in the helmet, driving a giant bolt into the ground with a giant
impact driver; four chains thrown over the roof link by link; a mixer truck pouring a collar of concrete
round the house, the tornado on the horizon; the tornado arriving beside the house; the neighbour's
trampoline flipping up and away; your mailbox ripped out of the ground; the neighbour's shed spinning off
its floor; your house shuddering against its chains, the funnel looming behind; the whole fenced yard
tearing out of the ground, a clod of earth under it, leaving a pit; in the tub, peeking out, deadpan;
and the yard high up beside the funnel, house, chains, concrete, lawn chair and all.

## How it's built

- The plains (`plains.py`): winter prairie to the horizon, a gravel road, power poles and wires, a storm
  siren on a pole, far farms and a few trees; your fenced lot with a one-storey house (siding, porch,
  trim, gables, windows with blinds) and a real bathroom (tiles, a tub cut with a boolean, toilet,
  vanity, towel rail, a pendant lamp that swings); next door a house, a red shed and a trampoline. All of
  your lot hangs from one empty, so the tornado can take the whole yard; under the lawn is a clod of
  earth with roots, and under that the pit it leaves.
- The tornado (`twister.py`): a procedural volume in a cone-shaped hull: the funnel wall's radius flares
  with height, banded noise turns in a frame that twists with height and time, a ragged foot that can
  come down from the cloud ("Base"), a dusty skirt where it touches the ground, a lowered wall cloud, and
  900 bits of debris (boards, shingles, tin, leaves, clods) orbiting it in Geometry Nodes. The cloud deck
  is a lumpy emissive sheet; rain is streak planes in front of each camera.
- The props (`props.py`): giant hex bolts with brackets, chains as pop-in instances of a modelled link,
  a concrete collar that is poured (scaled up) and wet, a mixer truck with a turning drum and chute, the
  phone with its alert screen (drawn with PIL), a popcorn bowl, a mattress with ticking stripes, a bike
  helmet, a rubber duck, a giant impact driver.
- The cast (`cast.py`): you, a MakeHuman character in a check shirt and jeans, posed with IK, with
  expressions for calm, dread, fright, effort and a deadpan stare.
- Light (`storm_light.py`, `scene.py`): an overcast sky pushed towards a storm's green-grey, a low warm sun
  slanting in under the storm, per-shot strengths for the storm, the bathroom (its lamp flickering) and the
  tornado; bloom and a faint distance haze in the compositor.

## Files

| File | Job |
|---|---|
| `voiceover.py` | Narration with Kokoro (Apache-2.0 TTS) line by line, plus `vo_timing.json` |
| `timeline.py` | The 16-shot list cut to the narration (and to the words in "The trampoline. The mailbox. The neighbor's shed.") |
| `plains.py` | The plains, road, poles, siren, your lot and house and bathroom, the neighbour's place |
| `props.py` | Bolts, chains, concrete, mixer truck, phone, popcorn, mattress, helmet, duck, impact driver |
| `twister.py` | The funnel volume, cloud deck, orbiting debris, rain |
| `storm_light.py` | The storm sky and the low sun |
| `cast.py` | You: outfit and expressions |
| `shots.py` | The performance per shot, what moves, where the storm stands, a camera per shot |
| `scene.py` | Builds everything, stages each shot, light and haze per shot, renders |
| `sound.py` | Synthesised sound design and music, mixed under the narration |
| `test_set.py` | Quick look-dev renders of the set |
| `fetch_assets.py` | Downloads the Poly Haven textures, sky and models |

Shared with `../outside`, `../tomato`, `../pool` and `../lightning`: geometry helpers, the lawn and leaf
materials, and the sound toolkits; with `../quicksand`: the MakeHuman character builder, posing,
material helpers, `assemble.py` and `thumbnail.py`.

## Run it

```bash
export QS_SCRATCH=/path/to/work/dir      # with dl/ (MakeHuman data) and tts/ (Kokoro model) as for ../quicksand
python3 fetch_assets.py
ttsenv/bin/python voiceover.py
ttsenv/bin/python sound.py
python3 -I scene.py preview 216 384 4 2
python3 -I scene.py render 720 1280 10        # one process: a frame needs about 9.5 GB of memory
python3 ../quicksand/assemble.py tornado_captions.mp4 --frames $QS_SCRATCH/frames --upscale 1080 1920 --captions --words 1 --cap-y 0.6 --cap-size 0.085 --cap-y-span 1 45 0.86
```

## Licences

- Poly Haven textures, models (lawn chair, binoculars, rubber duck, wooden bowl, trash can, barrel,
  garden gnome, shrubs, small tree) and sky: CC0
- MakeHuman character data: CC0
- Kokoro TTS: Apache-2.0
- Sound and music: synthesised in `sound.py`
- Fonts: Open Sans (captions, SIL OFL), DejaVu Sans (the phone's alert screen, Bitstream Vera licence)
