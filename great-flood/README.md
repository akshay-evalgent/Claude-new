# The Cosmic Egg

A 76-second vertical short (1080×1920, 30 fps): the world hatched from an egg. The Chinese telling (Pangu) is the spine,
with the Finnish (Kalevala) and Indian (Rigveda, Chandogya Upanishad) tellings, and Greece and Egypt on the map.
Part 2 of 10. Part 1, The Earth-Diver, is in `../earth-diver`, and this project is built from its code.

Everything here is made with free, open-source tools and runs on a CPU. No paid services, no API keys.

| Layer | How it is made |
|---|---|
| Photoreal keyframes | Generated locally with [RealVisXL V5 Lightning](https://huggingface.co/SG161222/RealVisXL_V5.0_Lightning) (an SDXL fine-tune, OpenRAIL++ licence) through `diffusers`. About one minute per frame on 4 cores. |
| Performance | Each keyframe is brought to life with [LTX-Video 2B distilled](https://huggingface.co/Lightricks/LTX-Video) (open weights, image-to-video) on the CPU, about two minutes a clip: the animals breathe, blink, look away, swim. The clip is retimed to the shot with optical flow, and the fine texture of the high-resolution keyframe is carried along the motion and laid back over it, so it stays sharp. Shots with no clip fall back to the still, with shader-driven breathing and blinks. |
| Camera | Each frame gets an AI depth map ([Depth Anything V2 Small](https://huggingface.co/depth-anything/Depth-Anything-V2-Small-hf), Apache-2.0) and is staged in **Three.js** as a displaced mesh, so the camera can dolly, truck, crane and roll with true parallax. The shader adds rack focus, light shafts, glow, and (on stills) living water and moon glitter, plus 3D particles (mist, bubbles, embers, pollen) that pass behind foreground subjects. |
| Keeping a face | The close-ups of Pangu are generated with [IP-Adapter Plus Face](https://huggingface.co/h94/IP-Adapter) (Apache-2.0) conditioned on one chosen face, so he stays the same man from shot to shot, young and old. |
| Full-3D shots | The globe and the closing sky are rendered live in Three.js. The globe uses NASA Blue Marble imagery (public domain). The closing sky (`shell.ts`) is a procedural star field whose cracks of light reveal it as the inside of a shell. |
| Edit | **Remotion**. The picture is cut to the narration: every shot boundary is derived from the voice-over cue sheet. |
| Voice | [Kokoro](https://github.com/thewh1teagle/kokoro-onnx) (Apache-2.0), a local neural TTS, one line at a time so the edit owns the pauses. |
| Score and sound | Synthesised in Python (`numpy`/`scipy`): pads, felt piano, frame drum, bells, ocean, wind, splashes, bubbles, dawn birds. No samples. |

## Layout

```
audio/make_vo.py        narration → build/vo_dry.wav + src/timeline.json (the cue sheet)
audio/make_mix.py       score + sound design + mix → public/audio/mix.mp3
gen/make_stills.py      photoreal takes for every shot → build/gen/<shot>_<seed>.jpg
gen/prep_stills.py      chosen takes → public/stills/<shot>.jpg (+ depth and masks)
gen/make_clips.py       keyframe → image-to-video take → build/clips/<shot>/s<seed>/
gen/prep_clips.py       chosen takes → public/clips/<shot>.mp4 (+ depth), retimed to the shot and re-sharpened
src/shots.json          the shot list: timing (as cue expressions), image prompts, motion prompts
src/film/direction.ts   the director's markup: camera move, focus, light and air for each shot
src/film/stillstage.ts  the Three.js stage that turns a keyframe into a 3D scene
src/film/globe.ts       the globe sequence
src/film/shell.ts       the closing sky: stars, then cracks of light
src/film/engine.ts      shot switching, bloom, grade (grain, vignette, lens fringing)
src/overlays/           captions, title, map labels, end card
```

## Rebuild

```bash
npm install
```

```bash
python gen/prep_clips.py --unpack
```

```bash
npm run render
```

The first command unpacks the motion clips in `public/clips` into frames (it needs `ffmpeg`; nothing else).
The render uses software GL by default so it works on any machine. On a computer with a GPU it is much faster with:

```bash
FILM_GL=angle npm run render
```

To preview and scrub the edit:

```bash
npm run studio
```

### Regenerating picture or sound (optional)

Python 3.10+ with `pip install kokoro-onnx soundfile numpy scipy torch diffusers transformers accelerate pillow sentencepiece protobuf opencv-python-headless`,
plus the two Kokoro model files from the kokoro-onnx releases page.

```bash
python audio/make_vo.py kokoro-v1.0.onnx voices-v1.0.bin
```

```bash
python audio/make_mix.py
```

```bash
python gen/make_stills.py --only crack --takes 4 --seed0 10
```

```bash
python gen/make_stills.py --only aged,die --ref public/stills/sleep_face.jpg --ref-scale 0.55
```

```bash
python gen/prep_stills.py crack=12
```

```bash
python gen/make_clips.py --only crack --seed 8
```

```bash
python gen/prep_clips.py crack=8
```

Change a line of narration or a pause in `audio/make_vo.py` and every shot boundary moves with it.
Change a prompt in `src/shots.json` to reshoot a frame; change its `motion` line to re-perform it; change `src/film/direction.ts` to re-direct it.

## Notes

- **Sources.** Pangu: Xu Zheng's *Sanwu Liji* and *Wuyun Linianji* (3rd century CE): heaven and earth in chaos like a hen's egg, Pangu
  born inside it; after 18,000 years the clear (yang) rose as sky and the murky (yin) sank as earth; sky and earth grew apart
  by one *zhang* (about ten feet) a day and Pangu grew with them for another 18,000 years; at his death his breath became wind
  and cloud, his voice thunder, his left eye the sun and right eye the moon, his blood rivers, his hair and beard the stars.
  "He cracked it open" and "so they would never close again" follow popular retellings (the axe is a later, Ming-era detail).
  Finland: *Kalevala*, runo 1, a duck nests on the knee of Ilmatar, daughter of the air, floating in the sea; the eggs break,
  the yolk becomes the sun. India: Rigveda 10.121 (Hiranyagarbha, the golden embryo); Chandogya Upanishad 3.19, the egg splits,
  one half silver (the earth), one half gold (the sky). Greece: the Orphic egg. Egypt: the egg of Hermopolis.
- **No threads on the globe.** Part 1 drew migration paths because the Earth-Diver story is thought to have travelled with
  people out of North Asia. The cosmic egg is not one story spreading, so the globe only lights the places.
- **Pangu** is shown as a primordial giant. The image model has no real knowledge of Chinese iconography; worth a look from
  someone who knows it before this goes out widely.
- **Clip length.** The video model is kept to one-second segments (chained for longer shots) and played in slow motion; past that it breaks dark, flat areas into blocks.
- **Reversed takes.** The video model opened the sleeping eye the wrong way round and woke the dying man, so `eye_open` and `die` play their takes backwards (`"clip": {"reverse": true}` in `src/shots.json`). The sun-and-moon take broke its sky into blocks, so that shot plays the still on the 3D stage, and the sun is a stage light.
- **Remotion** is free for individuals and for companies of up to three people; larger companies need a licence (see remotion.dev/license).
