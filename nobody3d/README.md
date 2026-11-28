# They Named Me Nobody: a 3D story short with a twist

A 32-second vertical short (9:16) in the narrated-3D-story style: in this town the crowd picks your
name on your tenth birthday. His friend gets "Brave", his sister gets "Clever", and someone in the back
yells "Nobody!". Years later the mayor's gold disappears, and when the guards ask who went near the
vault, the whole town gives the same answer. Built entirely from code with Blender (`bpy`), free CC0
assets and a free neural voice, reusing the character pipeline from `../quicksand`, `../pool`,
`../apple` and `../doghouse`.

- `nobody_captions.mp4`: the short with burned-in one-word captions (upload this one)
- `nobody.mp4`: the same without captions

## Script

> In my town, you don't choose your name. The crowd chooses it for you. On your tenth birthday, you
> walk onto the stage, and the whole town shouts one word. My best friend got Brave. My sister got
> Clever. Then it was my turn. Someone in the back yelled, Nobody! And the crowd loved it. The mayor
> laughed so hard he cried. For years, I was Nobody. Then one night, the mayor's gold disappeared. The
> guards asked who went near the vault. And the whole town gave the same answer. Nobody. Best name I
> ever got.

## Shots (17, cut to the narration)

An establishing crane-down over the crowd to the stage, a truck across the crowd's faces, a low
angle as the boy climbs the steps toward the camera, over his shoulder as the square erupts, his
friend cheering ("Brave"), his sister tapping her temple ("Clever"), a slow push into him, a whip-pan
to the man in the back row with his hands cupped, a whip-zoom into the boy's shocked face, the crowd
in hysterics, the mayor in his red suit and gold chain laughing until he wipes a tear, the grown-up
alone on the empty stage at dusk, the treasure chest thrown open in the cellar, two guards with
spears and lanterns facing the night crowd, the whole crowd shrugging, a whip-zoom into the shrug,
and the reveal: him walking out of the cellar with a sack of gold, and a look into the lens.

## Files

| File | Job |
|---|---|
| `voiceover.py` | Narration with Kokoro (`am_michael`, speed 1.12) line by line, plus `vo_timing.json` (same generator as `../doghouse`) |
| `timeline.py` | The 17-shot list, cut to the narration; each shot is day / dusk / night in the square, or the vault |
| `cast.py` | The people via `human.build_human()`: the boy, the grown-up, the friend and sister (MakeHuman child targets), the mayor (chain of office modelled and parented to the spine), the yeller, two guards (steel helmets from `people.hard_hat`), ten crowd variants; props: spears, lanterns, the gold sack. Adds `laugh` and `yell` expressions |
| `actor.py` | `Actor`, `stand()`, keying helpers from `../doghouse/shots.py`, `render_settings()` from `../doghouse/scene.py`, plus this film's poses: idle, walk (feet on steps), cheer, laugh, laugh-cry, tap-head, yell, shrug, sit on a ledge, guard, carry |
| `square.py` | The town square (stage, steps, velvet banner with a gold sun crest, podium, bunting, bleachers, torches) and the cellar vault (chest with the lid open, coins, crates); one world mixing the piazza and cellar HDRIs, keyed per shot |
| `shots.py` | The performance per shot (IK poses + faces), the crowd moods, props in hands, lights per shot, and a moving camera per shot (pushes, trucks, over-the-shoulder, whip-pans and whip-zooms on a spring, Cycles depth of field) |
| `scene.py` | Builds everything, keys visibility and exposure; renders stills, a preview or the frames; `save` writes a .blend and `--from-blend` renders from it |
| `sound.py` | Synthesised ambience, crowd murmur, cheers and laughter, whooshes, music bed, mixed under the narration |
| `fetch_assets.py` | Downloads the Poly Haven HDRIs, textures and models |
| `test_cast.py`, `test_sets.py` | Check renders of the cast and the sets |

**The crowd.** Ten full MakeHuman characters are posed through the whole film (idle, cheering,
laughing, shrugging, with faces), each in its own collection. About 130 collection instances place
them on the ground and the bleachers. The source collections are excluded from the view layer, so only
the instances render.

## Run it

```bash
export QS_SCRATCH=/path/to/work/dir      # with dl/ (MakeHuman data + CC0 packs) and tts/ (Kokoro), as for ../quicksand
python3 -I fetch_assets.py
ttsenv/bin/python voiceover.py
python3 sound.py
python3 -I scene.py stills --res 270 480 --samples 10          # one still per shot: check these first
python3 -I scene.py save                                         # build once (about 4 min)
python3 -I scene.py render 1080 1920 32 --from-blend             # the frames (restartable)
python3 -I ../quicksand/assemble.py nobody_captions.mp4 --captions --words 1 --cap-y 0.62 --cap-size 0.085
```

This sandbox has no GPU, so the delivered cut was rendered at 432x768 with 12 samples (767 frames in
1 h 42 min on 4 CPU cores, about 8 s per frame) and assembled with `--upscale 1080 1920`. On a machine
with a GPU, render at 1080x1920 directly.

## Licences

- MakeHuman character data and asset packs: CC0
- Poly Haven HDRIs (piazza_bologni, castle_zavelstein_cellar), textures and models: CC0
- Kokoro TTS: Apache-2.0
- Sound and music: synthesised in `sound.py`
- Captions font: Open Sans (SIL OFL)
