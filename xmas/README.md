# Christmas lights: a 3D build story with a twist

A 34-second vertical short (9:16): how one string of Christmas lights becomes a blackout. The script
is a chain, each of the neighbour's steps answered by a bigger one: he hangs one string, so you cover
your whole roof; he adds a glowing reindeer, so you get eight and a sleigh; he wraps his tree, so you
wrap every tree, the fence and the mailbox; then a 20-foot snowman, an arch over the driveway and ten
more, the car, and the whole display synced to music. Fifty thousand bulbs later you plug in the last
one... and the whole street goes dark. Every house except one: his lights run on batteries (the
battery box has been on his porch post since the first shot). Built entirely from code with Blender
(`bpy`), free CC0 assets and a free neural voice.

- `xmas_captions.mp4`: the short with burned-in one-word captions (upload this one)
- `xmas.mp4`: the same without captions
- `thumbnail.jpg`, `poster.jpg`, `UPLOAD_KIT.md`: thumbnail, stills, title, tags and pinned comment

## Script

> Your neighbor hangs one string of Christmas lights. So you cover your whole roof. But then he adds a
> glowing reindeer. So you get eight. And a sleigh. He wraps his tree. You wrap every tree, the fence,
> and the mailbox. Then you build a snowman, twenty feet tall. An arch over the driveway. Then ten
> more. You even wrap the car. And sync it all to music. Fifty thousand bulbs later, you plug in the
> last one... and the whole street goes dark. Every house... except one. His lights run on batteries.

## Shots (18, cut to the narration)

The neighbour switching on his one porch string at a little box on the post, your roof filling row by
row, his wire reindeer (he crosses his arms), your eight lighting one by one and the sleigh, his fir
spiralling up, your firs and shrubs, the picket fence, the mailbox, the wire snowman building from the
ground to its hat with you at its foot, one arch over the driveway, ten more as the camera flies
through them, the car, the whole display flashing to the music while he shields his eyes, a drone shot
down the street, the last plug going into the last socket on a tote of daisy-chained power strips, the
street from across the road as everything flickers and dies house by house, the dark block with one
string still glowing, and the neighbour on his porch with a mug of cocoa beside the box: "BATTERY 4 x AA".

## How the lights work

Every bulb is a few faces of one mesh per display, and carries its own timing in vertex attributes
(`on`, `off`, `ph`, `sync`, `bc`): one shared material compares them with a keyed clock (the current
frame), so thousands of bulbs light in sequence, chase to the music and black out in a wave from your
house without a keyframe per bulb. The bulbs are real emitters: a Light Path switch keeps them gentle
and colourful to the camera while they cast nine times as much light onto the snow, the walls and the
car. The glow is the compositor's bloom. The falling snow is Geometry Nodes too: 26,000 points keyed
by scene time, so any process renders any frame the same, and flakes shrink as they near the lens.

## Files

| File | Job |
|---|---|
| `voiceover.py` | Narration with Kokoro (Apache-2.0 TTS) line by line, plus `vo_timing.json` |
| `timeline.py` | The 18-shot list cut to the narration, and the story beats (the neighbour's switch, the show, the blackout) |
| `bulbs.py` | Light strings: bulbs along polylines with timing attributes, the clocked bulb material |
| `street.py` | The snowy street: road, sidewalks, lawns, snowbanks, the houses (siding, snowy roofs, glowing windows, porch, garage), street lamps, firs, shrubs, the night sky, falling snow (Geometry Nodes) |
| `displays.py` | Every display: the neighbour's string and battery box, wire reindeer, sleigh, tree spirals, shrub nets, picket fence, mailbox, the snowman, the arches, the car wrap, the tote of power strips, the mug |
| `shots.py` | The cast's poses per shot, what is visible when, and a moving camera per shot |
| `scene.py` | Builds everything (and the two characters), keys visibility, lamps and exposure, bloom, renders |
| `sound.py` | Synthesised sound design and music, mixed under the narration |
| `fetch_assets.py` | Downloads the Poly Haven textures and models |
| `test_street.py` | Check renders of the street and the displays |

Shared with `../lightning`: the car (`car.py`), keying helpers and the base sound toolkit; with
`../pool`: the sound toolkit; with `../apple`: the cast helpers (glasses, body mix); with
`../quicksand`: the MakeHuman character builder, posing, material helpers, `assemble.py` and
`thumbnail.py`.

## Run it

```bash
export QS_SCRATCH=/path/to/work/dir      # with dl/ (MakeHuman data) and tts/ (Kokoro model) as for ../quicksand
python3 fetch_assets.py
ttsenv/bin/python voiceover.py
ttsenv/bin/python sound.py
python3 -I scene.py preview 216 384 6 2
python3 -I scene.py render 720 1280 10        # two processes can share the range (placeholders)
python3 ../quicksand/assemble.py xmas_captions.mp4 --upscale 1080 1920 --captions --words 1 --cap-y 0.6 --cap-size 0.085
```

## Licences

- Poly Haven textures, models and sky: CC0
- MakeHuman character data: CC0
- Kokoro TTS: Apache-2.0
- Sound and music: synthesised in `sound.py` (melodies: "Shchedryk", Leontovych 1916, and "Silent
  Night", Gruber 1818, both public domain)
- Fonts: Open Sans (captions, SIL OFL), Liberation Sans (printed marks, SIL OFL)
