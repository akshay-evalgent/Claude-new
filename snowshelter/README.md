# How A Pile Of Snow Becomes A Shelter: a "how X becomes Y" build short

A 41-second vertical short (9:16) in the style of How Building Explained ("How A Fallen Tree Becomes A
Shelter In A Storm", "How A Hole In Your Yard Becomes A Levee"). A worker in blue overalls builds the
thing step by step, the second-person narration gives one instruction per shot with its reason or its
number, cutaways show the inside, big numbers float in the frame, and the last line is a warning. The
script is original: a quinzhee, the snow shelter you can build in a blizzard with nothing but a shovel
and some sticks.

Built entirely from code with Blender (`bpy`), free CC0 assets and a free neural voice, on the same
pipeline as `../doghouse` (whose build-chain format this matches), `../nobody3d` and `../votedout`.

- `snowshelter_captions.mp4`: the short with burned-in one-word captions (upload this one)
- `snowshelter.mp4`: the same without captions

## Script

> Stuck in a blizzard with no tent? A pile of snow can save your life. Shovel snow into a mound, two
> meters high. Wait two hours, so the snow settles and hardens. Push in sticks, all thirty centimeters
> deep. Dig a small tunnel, on the side away from the wind, and hollow it out from inside. When you hit
> the end of a stick, stop. Your walls are the perfect thickness. Shape a bench at the back, because cold
> air sinks to the floor. Poke a hole in the roof, so you don't run out of air. Block the door with your
> backpack. Outside, it's minus twenty. Inside, your body heat keeps it close to zero. One candle makes
> it even warmer. Just not too warm... or your roof starts to melt.

**The facts.** This is the standard quinzhee method from winter-survival courses: heap mixed snow about
2 m high, let it sinter for a couple of hours, push in 30 cm guide sticks so you know when to stop
hollowing, dig the door on the leeward side, raise the sleeping bench above the entrance (cold air pools
low), poke a ventilation hole, and close the door. With people inside, a snow shelter usually sits near
0°C whatever the temperature outside. Keep it at or below freezing, or the ceiling softens and drips.

## Shots (16, cut to the narration)

Arriving cold in the storm; the first shovelfuls; the mound rising ("2 m"); sitting on a stump while it
sets ("2 HRS"); the sticks going in one by one ("30 cm"); kneeling to dig the entrance; the cutaway as he
hollows it; a stick tip appearing under his hand; the finished cave with every tip showing; the bench
patted up above a layer of cold air; the vent pushed through the roof; the pack dragged into the door;
outside in the storm ("-20°C"); lying on the bench inside ("0°C"); lighting the candle; a drip landing
on his face.

## How it's built

The mound is a solid half-ellipsoid. The cave is carved by boolean cutters whose sizes are keyed, as
`../doghouse` digs its shafts: the cavity, the tunnel and the vent, plus a section cutter that removes
the near half for the cutaway shots. The sticks are placed 30 cm into the surface along its normals, so
the hollowing reaches their tips exactly when the cavity is full size. Snowfall is a geometry-nodes point
cloud animated by scene time (deterministic per frame). The booleans use Blender's Manifold solver: the
Exact solver collapses the section cut on this mesh.

| File | Job |
|---|---|
| `voiceover.py` | Narration with Kokoro (`am_michael`, speed 1.12), plus `vo_timing.json` |
| `timeline.py` | The 16-shot list, cut to the narration (exterior / cutaway) |
| `field.py` | The snowfield (snowy_hillside HDRI, a fading snow disc), procedural packed-snow material, the mound and its cutters, the bench, the depth sticks, the snowfall, the spade, stump, pack, candle, drip, and the floating number callouts |
| `cast_sn.py` | The builder in navy overalls (`human.build_human()`), plus a `cold` expression |
| `poses_sn.py` | Shovelling (`dig()` and `tool_at()` from `../doghouse/shots.py`), hugging himself in the cold, pushing a stick, kneeling to dig, sitting, lying on the bench |
| `shots_sn.py` | The build (mound growth, cutter sizes, sticks, bench, vent), the performance and faces, the candle and the drip, one camera per shot |
| `scene.py` | Builds and keys everything; stills / preview / render / save, `--from-blend` |
| `sound.py` | Synthesised blizzard (muffled inside), crunches, scrapes, a match, the drip, music |
| `fetch_assets.py` | Poly Haven HDRI and models |
| `test_set.py` | Check renders of the set (outside, cutaway) |

## Run it

```bash
export QS_SCRATCH=/path/to/work/dir      # with dl/ (MakeHuman data + CC0 packs) and tts/ (Kokoro), as for ../quicksand
python3 -I fetch_assets.py
ttsenv/bin/python voiceover.py
python3 sound.py
python3 -I scene.py stills --res 270 480 --samples 10
python3 -I scene.py save
python3 -I scene.py render 1080 1920 32 --from-blend
python3 -I ../quicksand/assemble.py snowshelter_captions.mp4 --captions --words 1 --cap-y 0.62 --cap-size 0.085
```

The delivered cut was rendered at 432x768 with 12 samples on 4 CPU cores (no GPU here, about 3 hours)
and assembled with `--upscale 1080 1920`. Subsurface scattering on the snow is off: at this size it was
invisible and made the cave shots 2.4x slower.

## Licences

- MakeHuman character data and asset packs: CC0
- Poly Haven HDRI (snowy_hillside) and models (rusted_spade_01, tree_stump_01, wooden_candlestick): CC0
- Kokoro TTS: Apache-2.0
- Sound and music: synthesised in `sound.py`
- Fonts: Open Sans (callouts and captions, SIL OFL)
