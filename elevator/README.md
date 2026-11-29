# The Falling Elevator: a 3D "what would you do" short

A 39-second vertical short (9:16) in the survival-explainer style: you're alone in an elevator forty
floors up when a cable snaps. Most people think you should jump right before impact, but at 170 km/h a
jump takes off about ten, so lie flat and cover your head instead. Then the turn: elevators hang from
several cables (one can usually hold the car), and if they all went, the safety brakes would clamp the
rails and stop you within a few metres. The real danger is the stairs, and on the way out he finds that
out first-hand. Built entirely from code with Blender (`bpy`), free CC0 assets and a free neural voice,
on the same pipeline as `../nobody3d` (characters from `../quicksand`, cast helpers from `../pool`).

- `elevator_captions.mp4`: the short with burned-in one-word captions (upload this one)
- `elevator.mp4`: the same without captions

## Script

> You're alone in an elevator, forty floors up. Then you hear a snap. And the car drops. Most people
> think you should jump, right before it hits. But you'd be falling at a hundred and seventy kilometers
> an hour. Your best jump takes off about ten. So lie flat on the floor instead, spread the impact, and
> cover your head. But here's the thing. Elevators hang from several steel cables, and just one can
> usually hold the whole car. And if every cable snapped, the safety brakes would clamp onto the rails,
> and stop you within a few meters. The real danger is the stairs. In America alone, they send over a
> million people to the hospital every year.

**The numbers.** Forty floors is about 120 m, and free fall from 120 m ends at about 48 m/s, roughly
175 km/h (a little less with air resistance). A standing jump leaves the floor at 2 to 3 m/s, around
10 km/h. Safety gear is tripped by an overspeed governor at slightly above rated speed, so the car is
only doing a few metres per second when the wedges bite, and it stops within a metre or two (the clamp
shot decelerates from 4.6 m/s at 0.9 g). The stairs figure is US emergency-department data: about a
million stair-related injuries treated each year (Blazewicz et al., 2017, 1990 to 2012 average).

## Shots (16, cut to the narration)

The doors close on him after he presses 40; looking up the shaft as a rope parts at the sheave in a
burst of sparks; the cutaway as the car drops and he floats off the floor; crouched for the big jump;
the shaft streaming past at speed; the feeble hop; top-down as he lies flat; arms over his head; the
car hanging still again ("But here's the thing"); up the six ropes; all but one vanish and the car still
hangs; every rope snaps; the safety wedge biting the rail in a shower of sparks; he opens his eyes on
the floor; out of the lift, very pleased, toward the stairs; the trip, the dive, the landing, a feeble
thumbs-up.

## How it's built

**The car never moves.** It sits at the world origin with its floor at z = 0. The shaft (walls, rails,
stencilled floor numbers, landing doors, the machine, the 40th-floor lobby and stairwell) hangs from
one empty, and `shots.car_z(frame)` keys that empty every frame. A fall is the shaft rushing up past the
car under real gravity. Cameras that ride with the car need no tracking, and the actor inside is posed
in plain world coordinates.

| File | Job |
|---|---|
| `voiceover.py` | Narration with Kokoro (`am_michael`, speed 1.12), plus `vo_timing.json` |
| `timeline.py` | The 16-shot list, cut to the narration (lobby / car / shaft views) |
| `cast.py` | The office worker, via `human.build_human()` |
| `poses.py` | Press the button, crouch, mid-jump, weightless float, lie flat (arms spread or over the head), stumble, dive, sprawl and thumbs-up, all on `../nobody3d/actor.py` |
| `shaft.py` | The shaft in cutaway, the T rails, the counterweight, pit springs, the traction machine, the car (steel interior, handrail, button panel, indicator, sliding doors, frame, ropes, safety-gear wedges) and the lobby with its stairwell |
| `shots.py` | The fall (gravity, the brake stop), rope snaps and slack, spark bursts, doors, light flicker, the performance, and one camera per shot with a shake that follows the action |
| `scene.py` | Builds and keys everything; stills / preview / render / save, `--from-blend` (as `../nobody3d`), Cycles motion blur on |
| `sound.py` | Synthesised ambience, ding and doors, the rope crack, the wind of the fall, the brake screech, footsteps and the tumble, music |
| `fetch_assets.py` | Poly Haven textures and the studio HDRI (for reflections) |
| `test_sets.py` | Check renders of the sets |

## Run it

```bash
export QS_SCRATCH=/path/to/work/dir      # with dl/ (MakeHuman data + CC0 packs) and tts/ (Kokoro), as for ../quicksand
python3 -I fetch_assets.py
ttsenv/bin/python voiceover.py
python3 sound.py
python3 -I scene.py stills --res 270 480 --samples 10          # one still per shot: check these first
python3 -I scene.py save
python3 -I scene.py render 1080 1920 32 --from-blend
python3 -I ../quicksand/assemble.py elevator_captions.mp4 --captions --words 1 --cap-y 0.62 --cap-size 0.085
```

The delivered cut was rendered at 432x768 with 12 samples on 4 CPU cores (no GPU here) and assembled
with `--upscale 1080 1920`.

## Licences

- MakeHuman character data and asset packs: CC0
- Poly Haven textures and HDRI: CC0
- Kokoro TTS: Apache-2.0
- Sound and music: synthesised in `sound.py`
- Captions font: Open Sans (SIL OFL)
