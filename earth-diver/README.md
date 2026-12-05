# The Earth-Diver

An 82-second vertical short (1080×1920, 30 fps) telling the Earth-Diver creation story, Haudenosaunee version as the spine.
Part 1 of 10.

Everything here is made with free, open-source tools and runs on a CPU. No paid services, no API keys.

| Layer | How it is made |
|---|---|
| Photoreal keyframes | Generated locally with [RealVisXL V5 Lightning](https://huggingface.co/SG161222/RealVisXL_V5.0_Lightning) (an SDXL fine-tune, OpenRAIL++ licence) through `diffusers`. About one minute per frame on 4 cores. |
| Performance | Each keyframe is brought to life with [LTX-Video 2B distilled](https://huggingface.co/Lightricks/LTX-Video) (open weights, image-to-video) on the CPU, about two minutes a clip: the animals breathe, blink, look away, swim. The clip is retimed to the shot with optical flow, and the fine texture of the high-resolution keyframe is carried along the motion and laid back over it, so it stays sharp. Shots with no clip fall back to the still, with shader-driven breathing and blinks. |
| Camera | Each frame gets an AI depth map ([Depth Anything V2 Small](https://huggingface.co/depth-anything/Depth-Anything-V2-Small-hf), Apache-2.0) and is staged in **Three.js** as a displaced mesh, so the camera can dolly, truck, crane and roll with true parallax. The shader adds rack focus, light shafts, glow, and (on stills) living water and moon glitter, plus 3D particles (mist, bubbles, embers, pollen) that pass behind foreground subjects. |
| Full-3D shots | The globe, the final descent and the end card are rendered live in Three.js. The globe uses NASA Blue Marble imagery (public domain). A procedural ocean (`ocean.ts`) stands in for the opening and the silence if their keyframes are missing. |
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
src/film/ocean.ts       procedural ocean and sky; deep.ts is the water below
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
EARTH_DIVER_GL=angle npm run render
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
python gen/make_stills.py --only paw_mud --takes 4 --seed0 10
```

```bash
python gen/prep_stills.py paw_mud=12
```

```bash
python gen/make_clips.py --only paw_mud --seed 8
```

```bash
python gen/prep_clips.py paw_mud=8
```

Change a line of narration or a pause in `audio/make_vo.py` and every shot boundary moves with it.
Change a prompt in `src/shots.json` to reshoot a frame; change its `motion` line to re-perform it; change `src/film/direction.ts` to re-direct it.

## Notes

- **Runtime.** The script's own markers add up to 60 s, but its 188 words take about 53 s to speak at a natural pace. With the pauses the story needs, including the held silence after "they think he's dead", the cut runs 82 s.
- **Sky Woman** is shown mostly from behind, in silhouette or at a distance. The image model is told to avoid costume stereotypes, but it has no real knowledge of Haudenosaunee dress. If this goes out publicly it is worth having someone from that community look at those shots.
- **Clip length.** The video model is kept to one-second segments (chained for longer shots) and played in slow motion. Past that length it breaks dark, flat areas into blocks, and this film is mostly night.
- **Remotion** is free for individuals and for companies of up to three people; larger companies need a licence (see remotion.dev/license).
