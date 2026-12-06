# Don't Look Outside: a 3D build story with a twist

A 30-second vertical short (9:16) on the premise asked for: something outside drives anyone who sees
it mad. The script is a chain, each failure answered with something bigger. You board up the windows,
but you still need food, so you go out blindfolded on a rope; the blindfold slips, so you build a
tunnel to the car, wrap the house in foil, add spikes, floodlights and sirens. Every night something
still knocks at the door. So you send a drone up the chimney... and finally you see it: the whole
street is wearing blindfolds. Because of your house. (The knock was the neighbour with a letter, and
the thing nobody can bear to look at is the foil-wrapped, floodlit, wailing fortress you built.)
Built entirely from code with Blender (`bpy`), free CC0 assets and a free neural voice.

- `outside_captions.mp4`: the short with burned-in one-word captions (upload this one)
- `outside.mp4`: the same without captions
- `thumbnail.jpg`, `poster.jpg`, `UPLOAD_KIT.md`: thumbnail, stills, title, tags and pinned comment

## Script

> Something is out there. Anyone who sees it goes mad. So you board up the windows. But you still need
> food. So you go out blindfolded... on a rope. But the blindfold slips. So you build a tunnel to the
> car. Wrap the house in foil. Add spikes. Floodlights. Sirens. But every night... something knocks at
> the door. So you send out a camera... and finally, you see it. The whole street is wearing
> blindfolds. Because of your house.

## Shots (16, cut to the narration)

You on the sofa at night, the TV flashing a "DON'T LOOK" alert; at the window, a figure shuffles past
outside with its arms out and you yank the curtains shut; hammering planks across the front windows;
seen from inside a near-empty fridge, you slumping at the one jar of pickles; out on the lawn in a
blindfold, feeling along a rope from the porch to the mailbox with the grocery bags; the blindfold
slipping off one eye in daylight and your hand slapping over it; a tarp tunnel springing up segment by
segment from the front door to the car; foil sweeping up the walls to the roof; spikes along the eaves
at dusk; floodlights thunking on one by one; rotating sirens on the roof; the front hall at night,
floodlight blazing round the barred door, you frozen on the stairs at three slow knocks; the morning
after, a drone climbing out of the chimney in a puff of soot; then the drone's feed: the neighbour
standing at your door with a letter, turning her blindfolded face up to the camera; the feed swings
round over the street: the mail carrier feeling for your mailbox, a jogger running down the middle of the
road with her arms out and a man mowing his lawn opposite, all blindfolded too;
and from across the street, the whole fortress, a "DON'T LOOK" sign on the lawn.

## How it's built

- The street (`street.py`): asphalt with kerbs, sidewalks and driveways, lawns, street lamps, a
  hydrant, bins, shrubs and trees, your mailbox, and the neighbours' houses opposite and beside.
- The house (`house.py`): a two-storey house with siding, trim, windows, porch, garage and chimney,
  and inside the living room (sofa, TV, curtains on a rail), the kitchen with a working fridge (door
  on a hinge, its lamp, the jar) and the front hall with its staircase.
- The fortress (`fort.py`): planks nailed over every window, the rope and its stakes, the tarp tunnel to
  the car, the foil (a world-height wipe that turns every exterior material into crumpled foil from the
  ground up), spikes on every eave, six floodlights, rotating siren beacons, the bar across the door,
  the drone and its puff of soot, and the sign. Planks, tunnel segments and spikes pop in as Geometry
  Nodes instances carrying the frame they appear on.
- The blindfolds (`cast.py`): each band is fitted to its wearer's head by ray-casting out from inside
  the skull, pressed into the hair and knotted at the back, and hangs from a pivot on the head bone so
  it can slip.
- The drone feed: the "see" and "street" shots are graded in `postfx.py`: a cool, crunchy video
  look with grain, vignette and edge fringing, a few frames of broken signal as the link comes up, and
  the pilot's display (REC clock, battery, signal, height, distance and speed, reticle, a low-battery
  warning).
- Light: a night room lit by the TV and a street light, slits of daylight in the boarded kitchen,
  afternoon sun, dusk, night under floodlights and sirens, and a low morning sun, each from a Poly
  Haven sky mixed by keyed factors in one world, with soft fills on the close-ups.
- The cast: five MakeHuman characters (you, the neighbour, the mail carrier, a jogger and a man
  mowing), posed with IK, with expressions for dread, fright, wincing and calm.

## Files

| File | Job |
|---|---|
| `voiceover.py` | Narration with Kokoro (Apache-2.0 TTS) line by line, plus `vo_timing.json` |
| `timeline.py` | The 16-shot list cut to the narration (and to the words in "Add spikes. Floodlights. Sirens.") |
| `street.py` | The street, lawns, sidewalks, lamps, the neighbours' houses and your mailbox |
| `house.py` | Your house, outside and in: living room, kitchen and fridge, hall and stairs |
| `fort.py` | Boards, rope, tunnel, foil, spikes, floodlights, sirens, door bar, drone, soot, sign, props |
| `geo.py` | Geometry Nodes pop-in instancing and the foil wipe |
| `cast.py` | The five characters, their outfits, expressions and fitted blindfolds |
| `shots.py` | The performance per shot and a moving camera per shot |
| `scene.py` | Builds everything, stages each shot, the light per shot, renders |
| `postfx.py` | The drone feed's look and display |
| `sound.py` | Synthesised sound design and music, mixed under the narration |
| `test_set.py` | Quick look-dev renders of the set |
| `fetch_assets.py` | Downloads the Poly Haven textures, skies and models |

Shared with `../tomato`, `../pool` and `../lightning`: the sound toolkit, the trees and lawn, and the
car; with
`../quicksand`: the MakeHuman character builder, posing, material helpers, `assemble.py` and
`thumbnail.py`.

## Run it

```bash
export QS_SCRATCH=/path/to/work/dir      # with dl/ (MakeHuman data) and tts/ (Kokoro model) as for ../quicksand
python3 fetch_assets.py
ttsenv/bin/python voiceover.py
ttsenv/bin/python sound.py
python3 -I scene.py preview 360 640 5 2
python3 -I scene.py render 720 1280 10        # two processes can share the range (placeholders)
python3 -I postfx.py $QS_SCRATCH/frames $QS_SCRATCH/graded
python3 ../quicksand/assemble.py outside_captions.mp4 --frames $QS_SCRATCH/graded --upscale 1080 1920 --captions --words 1 --cap-y 0.6 --cap-size 0.085
```

## Licences

- Poly Haven textures, models (sofa, coffee table, side table, potted plant, street lamps, hydrant,
  bins, shrubs, hammer, floodlights) and skies: CC0
- MakeHuman character data: CC0
- Kokoro TTS: Apache-2.0
- Sound and music: synthesised in `sound.py`
- Fonts: Open Sans (captions, SIL OFL), DejaVu Sans (the TV, the sign and the drone display, Bitstream
  Vera licence)
