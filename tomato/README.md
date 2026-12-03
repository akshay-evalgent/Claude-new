# Tomato thief: a 3D build story with a twist

A 28-second vertical short (9:16): who keeps eating your tomatoes? The script is a chain, each step
answered with a bigger one: every night someone takes a bite out of your tomatoes, so you build a fence;
they still get in, so you add a scarecrow, motion lights and sprinklers; they get in anyway, so you dig a
moat round the garden, build a wall and lock it behind a bank-vault door, with lasers. Every morning,
another bite. So you set up a night camera... and finally there's the thief. It's you. Sleepwalking.
(The clues are there from the first shot: the hand in the leaves wears a striped pyjama sleeve, and the
slippers you wear in the mornings are caked in mud.) Built entirely from code with Blender (`bpy`), free
CC0 assets and a free neural voice.

- `tomato_captions.mp4`: the short with burned-in one-word captions (upload this one)
- `tomato.mp4`: the same without captions
- `thumbnail.jpg`, `poster.jpg`, `UPLOAD_KIT.md`: thumbnail, stills, title, tags and pinned comment

## Script

> Every night, someone takes a bite out of your tomatoes. So you build a fence. But they still get in.
> So you add a scarecrow. Motion lights. Sprinklers. They get in anyway. So you dig a moat around the
> garden... build a wall... and lock it behind a bank-vault door. With lasers. But every morning...
> another bite. So you set up a night camera... and finally, there's the thief. It's you. Sleepwalking.

## Shots (17, cut to the narration)

A striped sleeve reaching into the moonlit tomato plants, pulling a tomato out of frame (crunch) and
letting it swing back with a bite out of it; the morning after, seen from inside the bush past the
bitten tomato, you looking down at it with your coffee; the white picket fence popping up round the
beds, you smug with the hammer; a bitten tomato seen through a gap in the pickets; the scarecrow
dropping in; the motion light clicking on at dusk; the oscillating sprinkler sweeping over the beds;
you glaring at the scarecrow with another bitten tomato; a crane up from you digging to the moat
filling with water round the garden; the cinder-block wall going up course by course; the bank-vault
door swinging shut in the wall and you punching in the code (the light goes red); red lasers switching
on one by one across the garden at night; another morning, another bite, the mug dropped on the grass;
you up a ladder fixing a security camera to the light post at dusk; then the night-camera footage
(infrared, timestamped): the gate swings open and a figure shuffles in, arms out; on CAM 2 it zooms in
on the face, mid-bite: you, asleep; and the next morning at the patio table, watching it on the laptop,
you find a half-eaten tomato in your pyjama pocket.

## How it's built

- The yard: a lawn with a back patio and a house (siding, windows, a back door and deck), neighbours'
  houses, a privacy fence and trees, and in the middle two raised beds of caged tomato plants.
- The tomato plants (`plants.py`): grown from code, a main stem with side shoots, compound leaves of
  serrated leaflets, trusses of tomatoes ripening from green to red with star-shaped calyxes, and a wire
  cage round each plant. The tomatoes people bite are on their own truss, hooked to a pivot so the hand
  can pull one out of frame and let it spring back; the bite is a boolean of a hollow and tooth marks.
- The defences (`defend.py`): the picket fence and every cinder block pop up as Geometry Nodes instances
  carrying the frame they appear on; the scarecrow, the motion light, two oscillating sprinklers (each
  drop a streak flying its own ballistic arc, the fan sweeping side to side), the moat (the turf over it
  dug away, then the water rising), the wall, a bank-vault door with its portal, wheel and keypad, nine
  laser beams with their emitters, and two security cameras.
- The night camera: the footage shots are rendered under the cameras' own infrared lamps and graded in
  `postfx.py`: mono, soft low-res optics, grain, vignette, scanlines, the odd horizontal tear, and the
  CCTV overlay (camera name, date, a running clock, a blinking REC dot, the digital zoom read-out).
- Light: moonlight, a low gold morning sun, afternoon sun and dusk, each from a Poly Haven sky mixed by
  keyed factors in one world, with soft fill lights on the close-ups.
- The cast: one MakeHuman body dressed twice (t-shirt, cargo pants and boots by day; striped pyjamas
  with a chest pocket and muddy slippers by night), posed with IK, with expressions for sleeping,
  chewing, glaring and finding out.

## Files

| File | Job |
|---|---|
| `voiceover.py` | Narration with Kokoro (Apache-2.0 TTS) line by line, plus `vo_timing.json` |
| `timeline.py` | The 17-shot list cut to the narration (and to the words in "a scarecrow. Motion lights. Sprinklers.") |
| `yard.py` | The lawn, patio, house, neighbours, fences, trees, the raised beds and the moat's trench |
| `plants.py` | The tomato plants, their fruit (whole and bitten) and the cages |
| `defend.py` | The fence, scarecrow, motion light, sprinklers, wall, vault door, lasers and security cameras |
| `cast.py` | You by day and by night, and the hand props (mug, hammer, spade, ladder, laptop) |
| `shots.py` | The performance per shot and a moving camera per shot |
| `scene.py` | Builds everything, stages each shot, the light per shot, renders |
| `postfx.py` | The night camera's look and overlay |
| `sound.py` | Synthesised sound design and music, mixed under the narration |
| `fetch_assets.py` | Downloads the Poly Haven textures, skies and models |

Shared with `../pool` and `../lightning`: the sound toolkit; with `../quicksand`: the MakeHuman
character builder, posing, material helpers, `assemble.py` and `thumbnail.py`.

## Run it

```bash
export QS_SCRATCH=/path/to/work/dir      # with dl/ (MakeHuman data) and tts/ (Kokoro model) as for ../quicksand
python3 fetch_assets.py
ttsenv/bin/python voiceover.py
ttsenv/bin/python sound.py
python3 -I scene.py preview 216 384 6 2
python3 -I scene.py render 720 1280 10        # two processes can share the range (placeholders)
python3 -I postfx.py $QS_SCRATCH/frames $QS_SCRATCH/graded
python3 ../quicksand/assemble.py tomato_captions.mp4 --frames $QS_SCRATCH/graded --upscale 1080 1920 --captions --words 1 --cap-y 0.6 --cap-size 0.085
```

## Licences

- Poly Haven textures, models (sprinkler, security light, ladder, patio set, hammer, spade, shrubs) and skies: CC0
- MakeHuman character data: CC0
- Kokoro TTS: Apache-2.0
- Sound and music: synthesised in `sound.py`
- Fonts: Open Sans (captions, SIL OFL), DejaVu Sans Mono (the camera overlay, Bitstream Vera licence)
