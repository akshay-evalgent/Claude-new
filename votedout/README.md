# They Voted Me Out: a 3D story short with a twist

A 34-second vertical short (9:16), written in the style of AMK Animations' first-person shorts ("They
Gave Me The Worst Name", "My City Pays to Breathe Air"): a strange town rule told deadpan, a public
humiliation, and a twist in the last line. The script is original. Once a year, the town votes someone
out. This year every hand goes up for him, even his mother's. He walks out the gate, walks all night,
and at sunrise finds another town made of everyone they ever voted out. They throw him a party.
"This year, I hope they vote out my mom."

Built entirely from code with Blender (`bpy`), free CC0 assets and a free neural voice. It reuses the
town square, the mayor, the ten crowd variants, the Actor and the poses from `../nobody3d`, the
characters from `../quicksand`, and the sound toolkits from `../pool` and `../lightning`.

- `votedout_captions.mp4`: the short with burned-in one-word captions (upload this one)
- `votedout.mp4`: the same without captions

## Script

> In my town, once a year, we vote someone out. The whole town gathers in the square, the mayor reads
> every name, and you raise your hand for the person you want gone. Last year, it was the baker. He
> burned everything. The year before, a man who never stopped whistling. This year, the mayor read my
> name, and every single hand went up. Even my mother's. So I packed a bag, and walked out the gate. I
> walked all night. And in the morning, I found another town. The baker was there. So was the whistler.
> Every person we had ever voted out. They threw me a party. This year, I hope they vote out my mom.

## Shots (16, cut to the narration)

The crane down over the square, a truck across the crowd, the mayor reading his list, hands going up
one after another, the baker holding out a charcoal loaf, the whistler on stage with his hands in his
pockets, the mayor looking up over the list at him, over his shoulder as every hand goes up, his mother
raising hers and looking away, walking out down a path into the sunset with his bag, walking under the
stars with a lantern, reaching the crest at sunrise with a town in the valley below, the baker and the
whistler waving, the whole crowd welcoming him in, laughing at his own party, and the last look.

## Files

| File | Job |
|---|---|
| `voiceover.py` | Narration with Kokoro (`am_michael`, speed 1.12), plus `vo_timing.json` |
| `timeline.py` | The 16-shot list, cut to the narration (home / road / night / hill / town) |
| `sets_vo.py` | One world mixing five Poly Haven HDRIs (keyed per shot, sun aimed at each HDRI's brightest pixel), textured ground discs that fade into each photograph, the home square from `../nobody3d/square.py`, and the other town's party (bunting, a long table of bread) |
| `people_vo.py` | Him, his mother, the baker, the whistler (`human.build_human()`), extra `whistle` and `sad` expressions; props: the mayor's list, the burnt loaf, the bag |
| `poses_vo.py` | Vote (hand up, with a turn of the head), reading a list, holding out the loaf, whistling with hands in pockets, a wave, open arms |
| `shots_vo.py` | Per-shot performance and faces, crowd moods (hands going up one after another, waves, cheers), the crowds placed in both towns, props in hands, lights, one camera per shot |
| `scene.py` | Builds and keys everything; stills / preview / render / save, `--from-blend` |
| `sound.py` | Synthesised murmur, rustle, whistled tune, crickets, birds, cheers and laughter, music |
| `fetch_assets.py` | Poly Haven HDRIs, textures and the square's models |
| `test_sets.py` | Check renders of the four outdoor places |

## Run it

```bash
export QS_SCRATCH=/path/to/work/dir      # with dl/ (MakeHuman data + CC0 packs) and tts/ (Kokoro), as for ../quicksand
python3 -I fetch_assets.py
ttsenv/bin/python voiceover.py
python3 sound.py
python3 -I scene.py stills --res 270 480 --samples 10
python3 -I scene.py save
python3 -I scene.py render 1080 1920 32 --from-blend
python3 -I ../quicksand/assemble.py votedout_captions.mp4 --captions --words 1 --cap-y 0.62 --cap-size 0.085
```

The delivered cut was rendered at 432x768 with 12 samples on 4 CPU cores (no GPU here) and assembled
with `--upscale 1080 1920`.

## Licences

- MakeHuman character data and asset packs: CC0
- Poly Haven HDRIs (piazza_bologni, sunset_meadow_path, qwantani_night, blaubeuren_hillside,
  cobblestone_parish_road), textures and models: CC0
- Kokoro TTS: Apache-2.0
- Sound and music: synthesised in `sound.py`
- Captions font: Open Sans (SIL OFL)
