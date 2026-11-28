# Cat castle: a 3D build story with a twist

A 37-second vertical short (9:16): how a cardboard box becomes a cat castle. The script is a chain,
each step solving a problem until the next "But..." opens a new one: your cat ignores the $50 bed but
loves the box it came in, so start with that box and cut a door and a window; but cats like to be up
high, so stack another box and cut a hole between them, then another, and another; but towers
wobble, so tape every seam and brace it with cardboard tubes; add a ramp, a lookout, a hammock and a
tunnel to the sofa, and thirty boxes later it's a castle. The cat walks through the gate, past the
tower, up the ramp... and sits in the tiny box the tape came in. Built entirely from code with
Blender (`bpy`), free CC0 assets and a free neural voice. The cat is procedural (a skin-modifier body,
a sculpted head, particle fur coloured as a grey mackerel tabby); the holes are actually cut on
screen (boolean cutters) and the climb up the tower is shown in cutaway.

- `catcastle_captions.mp4`: the short with burned-in one-word captions (upload this one)
- `catcastle.mp4`: the same without captions
- `thumbnail.jpg`, `poster.jpg`, `UPLOAD_KIT.md`: thumbnail, stills, title, tags and pinned comment

## Script

> Your cat ignores the fifty-dollar bed you bought it. But it loves the box the bed came in. So start
> with that box. Cut a door, and a window. But cats like to be up high. So stack another box on top,
> and cut a hole between them. Then another. And another. But towers wobble. So tape every seam, and
> brace it with cardboard tubes. Add a ramp, a lookout, a hammock, and a tunnel to the sofa. Thirty
> boxes later, it's a castle. Your cat walks through the gate... past the tower... up the ramp... and
> sits in the tiny box the tape came in. Of course it does.

## Shots (19, cut to the narration)

The cat strolling past a plush bed with a $50 tag, a loaf inside the bed's open box, the owner
kneeling with a box cutter, the cat's head out of the new door as the cut-out falls flat, the cat on
top of the bookshelf, then in cutaway: a box dropping onto the first, the hole cut and the leap up,
two more boxes and two more leaps, the tower wobbling with the cat's ears flat, tape screeching along
every seam, tubes bracing it, the right tower and the ramp, the left tower and its lookout, the
hammock, a row of boxes to the sofa, the whole castle landing box by box behind the cat, the walk in
through the gate, past the tower and up the ramp, the squeeze into the tiny tape box, and the owner's
facepalm.

## Files

| File | Job |
|---|---|
| `voiceover.py` | Narration with Kokoro (Apache-2.0 TTS) line by line, plus `vo_timing.json` |
| `timeline.py` | The 19-shot list, cut to the narration; each shot is the room as it is or a cutaway |
| `catmodel.py` | The procedural cat: body, head, ears, eyes, whiskers, tabby fur, armature with leg IK, and its poses and walk cycle |
| `castle.py` | The living room, the cardboard boxes (panels with boolean holes, battlements, tape), the castle layout, the tubes, ramp, hammock, flags, printed marks, the $50 bed and the tiny tape box |
| `shots.py` | The build (cutters, drops, pops, the wobble), the cat's and owner's performance, and a moving camera per shot |
| `scene.py` | Builds everything, keys per-shot visibility (the cutaway hides the front panels), renders stills, a preview or the frames |
| `sound.py` | Synthesised sound design and music, mixed under the narration |
| `fetch_assets.py` | Downloads the Poly Haven textures and models |
| `test_cat.py`, `test_castle.py` | Check renders of the cat and the set |

Shared with `../pool`: the sound toolkit; with `../apple`: prop primitives (`props.py`) and the cast
helpers; with `../lightning`: keying helpers and the base sound toolkit; with `../quicksand`: the
MakeHuman character builder, posing, material helpers, `assemble.py` and `thumbnail.py`.

## Run it

```bash
export QS_SCRATCH=/path/to/work/dir      # with dl/ (MakeHuman data) and tts/ (Kokoro model) as for ../quicksand
python3 fetch_assets.py
ttsenv/bin/python voiceover.py
ttsenv/bin/python sound.py
python3 -I scene.py preview 216 384 4 2 --nofur
python3 -I scene.py render 720 1280 12
python3 ../quicksand/assemble.py catcastle_captions.mp4 --upscale 1080 1920 --captions --words 1 --cap-y 0.6 --cap-size 0.085
```

Frames are rendered at 720x1280 (the fur is costly on a CPU) and scaled to 1080x1920 when the video is
assembled.

## Licences

- Poly Haven textures and models: CC0
- MakeHuman character data: CC0
- Kokoro TTS: Apache-2.0
- Sound and music: synthesised in `sound.py`
- Fonts: Open Sans (captions, SIL OFL), Liberation Sans (printed marks, SIL OFL)
