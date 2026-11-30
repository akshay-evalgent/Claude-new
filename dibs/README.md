# Parking spot: a 3D build story with a twist

A 32-second vertical short (9:16): how a parking spot becomes an ice fortress. The script is a chain,
each step answered with a bigger one: after a blizzard you dig out your parking spot and save it with a
lawn chair; someone moves the chair and parks there anyway, so you add a cone, a table, your couch; they
move all of it, so you build a wall of snow around the spot, then a gate and a watchtower, and spray it
every night until it's an ice fortress nobody touches all winter. Then spring comes, the fortress melts...
and reveals a fire hydrant. It was never a parking spot. (The hydrant's cap is in the first shot, and the
shovelful you throw on the bank is what buries it.) Built entirely from code with Blender (`bpy`), free
CC0 assets and a free neural voice.

- `dibs_captions.mp4`: the short with burned-in one-word captions (upload this one)
- `dibs.mp4`: the same without captions
- `thumbnail.jpg`, `poster.jpg`, `UPLOAD_KIT.md`: thumbnail, stills, title, tags and pinned comment

## Script

> After a blizzard, you dig out your parking spot. So you save it with a lawn chair. But someone moves
> the chair and parks there anyway. So you add a cone. A table. Your couch. They move all of it. So you
> build a wall of snow around the spot. Then a gate. And a watchtower. Every night, you spray it with
> water... until it's an ice fortress. Nobody touches your spot all winter. Then spring comes, and the
> fortress finally melts... revealing a fire hydrant. It was never a parking spot.

## Shots (16, cut to the narration)

You shovelling your snowed-in car out of the spot (a shovelful lands on the hydrant cap poking out of the
bank), setting the white plastic lawn chair down in the empty spot, the stranger tossing it onto the bank
beside his silver car, the cone, the table and the couch landing on the cut (you on the couch with your
arms crossed), all of it dumped on the parkway with the stranger smug in front, the snow-block walls
going up block by block, the gate slamming shut on its painted DIBS board, the watchtower rising with the
lawn chair on top, you hosing it all down at night under the street lamp, the morning the ice fortress
gleams with you in the chair on the tower, a time-lapse of a winter of days and nights in which the
block's cars come and go and nobody parks in yours, the spring melt (walls slumping, the gate falling,
snow and banks shrinking, buds on the trees), the last chunk of ice slumping off the hydrant on its red
curb, and you reading the ticket: PARKING VIOLATION, FIRE HYDRANT, WITHIN 15 FT, FINE $150.

## How it's built

- The block: brick three-flats (angled bays, limestone sills and lintels, sheet-metal cornices, stoops
  with iron rails, front-yard fences), parkways with bare street trees, street lamps, plowed banks, and
  snowy parked cars (linked copies of the shared sedan, each with a blanket of snow made from the car's
  own upward-facing surfaces, thick on the roof and thinning to nothing down the sides).
- The fortress: every snow block is a Geometry Nodes instance carrying the frame it appears on, so the
  walls and the watchtower build themselves block by block; the walls' material glazes from packed snow
  to blue ice as you spray them.
- The melt: everything snowy (banks, snow cover, sills, roofs, car caps, walls, icicles) carries one
  "Melt" Geometry Nodes modifier that squashes it to its floor over the spring, unevenly (a noise decides
  what goes first) and rounding it off as it goes; the snow blocks take the noise in plan only, so each
  column of blocks sinks as one and nothing is left hanging in the air. One keyed "season" value turns
  the road from packed snow and slush to wet asphalt with puddles and wets the snow. The chunk round the
  hydrant melts last.
- Light: an overcast sky after the blizzard, a night sky with street lamps and lit windows, a low
  winter sun for the fortress, a time-lapse of days and nights, a spring morning; each from a Poly Haven
  sky, mixed by keyed factors in one world.
- The cast: MakeHuman characters posed with IK, in a knitted beanie (fitted to the head by ray casting,
  with a pompom) and a chunky scarf made in `gear.py`.

## Files

| File | Job |
|---|---|
| `voiceover.py` | Narration with Kokoro (Apache-2.0 TTS) line by line, plus `vo_timing.json` |
| `timeline.py` | The 16-shot list cut to the narration (and to the words in "a cone. A table. Your couch.") |
| `city.py` | The block: ground, snow cover, banks, the walk-ups, fences, trees, materials, the Melt modifier |
| `cars.py` | Your car, the stranger's car and the parked cars, with their snow |
| `fort.py` | The spot: banks over the hydrant, the props, the snow-block walls, gate, tower, ice, icicles, flag, hose spray, ticket |
| `gear.py` | The beanie and scarf |
| `shots.py` | The cast's performance per shot and a moving camera per shot |
| `scene.py` | Builds everything, stages each shot, the light per shot, renders |
| `sound.py` | Synthesised sound design and music, mixed under the narration |
| `fetch_assets.py` | Downloads the Poly Haven textures, skies and models |
| `test_city.py`, `test_cast.py` | Check renders of the block and the cast |

Shared with `../lightning`: the car (`car.py`), keying helpers and the base sound toolkit; with `../pool`:
the sound toolkit; with `../apple`: the cast helpers (body mix); with `../quicksand`: the MakeHuman
character builder, posing, material helpers, `assemble.py` and `thumbnail.py`.

## Run it

```bash
export QS_SCRATCH=/path/to/work/dir      # with dl/ (MakeHuman data) and tts/ (Kokoro model) as for ../quicksand
python3 fetch_assets.py
ttsenv/bin/python voiceover.py
ttsenv/bin/python sound.py
python3 -I scene.py preview 216 384 6 2
python3 -I scene.py render 720 1280 10        # two processes can share the range (placeholders)
python3 ../quicksand/assemble.py dibs_captions.mp4 --upscale 1080 1920 --captions --words 1 --cap-y 0.6 --cap-size 0.085
```

## Licences

- Poly Haven textures, models (lawn chair, sofa, table, hydrant, street lamp) and skies: CC0
- MakeHuman character data: CC0
- Kokoro TTS: Apache-2.0
- Sound and music: synthesised in `sound.py`
- Fonts: Open Sans (captions, the DIBS board and the ticket, SIL OFL)
