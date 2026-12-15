# Earthquake-Proofing on a Hill: a 3D build story

A 31-second vertical short (9:16) in the same format as the other shorts here: you, one escalating chain
of "so..." answers, and a twist at the end. A tiny earthquake knocks your TV over, so you bolt everything
down; the house goes on springs, then shock absorbers, then giant ball bearings ("base isolation"). The
next quake is even smaller and nothing inside moves... except the house, which rolls down the hill into
the neighbours' living room. For them, it's just a tiny earthquake: the Short loops.

**Topic.** It comes from Google Trends ("Trending now", United States, past 7 days, read on 14 December
2026): **"earthquake san francisco" up 1000%**, with "sf earthquake just now" and "was there an earthquake
just now" rising alongside it. The film names no city and shows no real damage: it is a comedy about
over-preparing.

**Recipe.** Same as the other shorts:
- **Hook:** a shock in the first 2 s that reads with the sound off (the room shakes, the TV says MINOR
  EARTHQUAKE, NO DAMAGE REPORTED, and falls over).
- **Chain:** "so / but" beats, a new one every 1–2 s, each bigger than the last.
- **Twist:** the system backfires: the one thing that is free to move is the house, on a hill.
- **Ending:** it loops back into the first line, and the last shot is framed like the first.
- **Comments:** the question goes in the pinned comment, not in the voice.

Built entirely from code with Blender (`bpy`), free CC0 assets and a free neural voice.

- `quake_captions.mp4`: the short with burned-in one-word captions (upload this one)
- `quake.mp4`: the same without captions
- `thumbnail.jpg`, `poster.jpg`, `UPLOAD_KIT.md`: thumbnail, stills, title, tags and pinned comment

## Script

> A tiny earthquake. Your TV doesn't survive. So you bolt everything down. Shelves. Fridge. Even the plant.
> But the house is bolted to the ground. So you put the house on springs. Now it bounces when a truck goes
> by. So you add shock absorbers. And giant ball bearings. Engineers call it base isolation. The next quake
> is even smaller. Nothing falls. Nothing moves. Except the house. It rolls all the way down the hill, into
> your neighbors' living room. They think it's just...

"They think it's just..." runs straight back into "A tiny earthquake.": the last shot is the neighbours'
TV, wobbling, framed exactly like yours at the start.

## Shots (19, cut to the narration)

1. **Quake:** your living room shakes; the TV on its stand, "MINOR EARTHQUAKE, MAGNITUDE 2.1, NO DAMAGE
   REPORTED", rocks; the frames and the lamp swing.
2. **TV:** it tips over and lands face down on the floor.
3. **Bolt:** you drill an anchor into the wall by the bookshelf.
4. **Shelves:** brackets into the wall, orange straps across the books.
5. **Fridge:** a ratchet strap round it, anchored to the walls.
6. **Plant:** a steel collar round the pot and three tie-downs to floor bolts.
7. **Bolted to the ground:** from the bottom of the hill, the steep street up to your house at the top,
   shuddering.
8. **Springs:** the house boings up onto six giant yellow coil springs; you present it.
9. **Truck:** a box truck wipes past and the house bounces after it.
10. **Shocks:** down on a knee, a wrench on a shock absorber.
11. **Ball bearings:** steel balls in dishes under the springs.
12. **Base isolation:** you in a hard hat holding up the blueprint.
13. **The next quake:** the cracked TV, now bolted to the wall, "AFTERSHOCK, EVEN SMALLER, MAGNITUDE 1.4";
    a whip pan to you on the sofa with a coffee.
14. **Nothing moves:** a close-up of you sipping, smug; behind you, the street starts to slide.
15. **Except the house:** it slides off its foundation, drops, and rolls into the street.
16. **Down the hill:** from the bottom, the house comes down the hill at you.
17. **Inside:** you on the sofa, sipping, as the neighbours' house fills the window.
18. **Crash:** into their front, debris and dust.
19. **Just...:** their TV, wobbling, back to the start.

## How it's built

- **The hill (`hill.py`):**
  - a 15-degree street, rounded over the crest and at the bottom, with curbs, sidewalks, a double yellow
    line and crosswalks; flat cross streets at the top and the bottom
  - row houses down both sides, generated: garages at street level on the low end, steps up to the door on
    the high end, box bays on the upper floors, cornices; siding, stucco and brick in a pastel range
  - power poles with sagging wires, lamps, a hydrant, parked cars under covers, stop signs, street trees
  - the city falling away below to a bay and hills across the water, hazed with distance
- **The house (`house.py`):** a two-storey painted wood house with a gable to the street, a stacked bay
  window, a stoop and a portico, hung from one empty so it can be lifted, slide, roll and crash. Under the
  floor a steel frame; the foundation's stem walls stay behind on the lot. Inside, the living room: the bay
  with the sofa backed into it, a TV on a stand, a bookshelf full of books, a fridge, a plant, a ceiling lamp.
  The neighbours' house at the bottom is the same house turned round, with the same living room.
- **Props (`props.py`):**
  - everything bolted down: the cracked TV on the wall with angle brackets, the shelf brackets and straps,
    the fridge strap, the plant's collar and tie-downs, the lamp's guy wires
  - the isolation units: coil springs that stretch with the house, shock absorbers that telescope, steel
    balls in dishes that roll as it goes
  - the drill, a mug, the wrench, a hard hat, the blueprint, a box truck, the crash's debris and dust
- **The house's journey (`shots.py`):** worked out frame by frame: the boing onto the springs, the bounce
  after the truck, then (on its balls) the slide off the stem walls, the curb, the crest, the hill and the
  bottom, with the house resting on whichever balls touch the ground, pitched to the slope. Inside, you,
  your mug and the inside cameras ride along.
- **Screen art (`screens.py`):** drawn with PIL: the two news graphics (the second one cracked), the
  blueprint, the stop sign. All generic: no real channel.
- **Cast (`cast.py`):** you, a MakeHuman character in a green polo shirt, grey trousers and boots, posed
  with IK, with expressions for calm, shock, dismay, effort, smug and worried.
- **Light (`daylight.py`, `scene.py`):** a partly cloudy sky turned so the sun stands over the bay, with
  the sun clamped out of the picture and a sun lamp in its place; a warm room light and the ceiling lamp
  inside; bloom in the compositor.

## Files

| File | Job |
|---|---|
| `voiceover.py` | Narration with Kokoro (Apache-2.0 TTS) line by line, plus `vo_timing.json` |
| `timeline.py` | The 19-shot list cut to the narration |
| `hill.py` | The street, the row houses, the city below, poles, wires, lamps, cars, signs, trees |
| `house.py` | The house (shell, bay, roof, stoop, frame), its living room, its foundation |
| `props.py` | The bolted-down things, the isolation units, hand props, the truck, debris and dust |
| `screens.py` | The 2D art on the TV, the blueprint and the stop sign |
| `daylight.py` | The sky and the sun |
| `cast.py` | You: outfit and expressions |
| `shots.py` | The performance per shot, the house's journey, what moves, a camera per shot |
| `scene.py` | Builds everything, stages each shot, light per shot, renders |
| `sound.py` | Synthesised sound design and music, mixed under the narration |
| `test_set.py` | Quick look-dev renders of the set |
| `fetch_assets.py` | Downloads the Poly Haven textures, sky and models |

Shared code:
- `../outside`, `../tomato`, `../pool` and `../lightning`: geometry helpers, trees, the leaf and glass
  materials, and the sound toolkits.
- `../quicksand`: the MakeHuman character builder, posing, material helpers, `assemble.py` and
  `thumbnail.py`.

## Run it

```bash
export QS_SCRATCH=/path/to/work/dir      # with dl/ (MakeHuman data) and tts/ (Kokoro model) as for ../quicksand
python3 fetch_assets.py
ttsenv/bin/python voiceover.py
ttsenv/bin/python sound.py
python3 -I scene.py preview 216 384 4 2
python3 -I scene.py render 720 1280 10        # one process at a time
python3 -I ../quicksand/assemble.py quake_captions.mp4 --frames $QS_SCRATCH/frames --upscale 1080 1920 --captions --words 1 --cap-y 0.6 --cap-size 0.085 --cap-y-span 1 34 0.82 --cap-y-span 437 496 0.3 --cap-y-span 497 518 0.85 --cap-y-span 712 751 0.82
python3 -I ../quicksand/assemble.py quake.mp4 --frames $QS_SCRATCH/frames --upscale 1080 1920
python3 -I scene.py stills 664 --res 1080 1920 --samples 64
python3 -I ../quicksand/thumbnail.py $QS_SCRATCH/stills/0664_664.png 664 thumbnail.jpg --words 1 --cap-y 0.6 --cap-size 0.085
```

The `--cap-y-span` flags move the caption off the TV (opening and closing shots), above the blueprint
(engineer) and below the TV news (the aftershock shot).

## Licences

- **Poly Haven, CC0:** the textures, the sky, and the models (sofa, coffee table, bookshelf, potted plant,
  picture frames, ceiling lamp, street lamp, fire hydrant, covered car, utility box, side table, photo
  frame, toolbox, armchair, wall clock).
- **MakeHuman character data:** CC0.
- **Kokoro TTS:** Apache-2.0.
- **Sound and music:** synthesised in `sound.py`.
- **Fonts:** Open Sans for the captions (SIL OFL); DejaVu Sans for the screens, blueprint and sign
  (Bitstream Vera licence).
