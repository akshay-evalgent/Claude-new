# The Great Flood

An 85-second vertical short (1080×1920, 30 fps): the flood story older than Noah. The Mesopotamian telling
(Utnapishtim, from the Epic of Gilgamesh) is the spine, with the Bible and India at the end and five places on the map.
Part 3 of 10, built from the code of Part 2 (`../cosmic-egg`).

This part changes the picture pipeline. The 25 images are made in **Google Flow** from the prompts in `PROMPTS.md`.
Everything after that is free and open source and runs on a CPU: no AI video, and no paid services or API keys.

| Layer | How it is made |
|---|---|
| Images | Google Flow, from `PROMPTS.md` (768×1376 portrait). The originals are kept in `source/`. |
| Cleaning | `gen/unmark.py` takes off the visible Gemini marks. The corner sparkle is a white star blended in at about 30% opacity. Its opacity map is read off four flat-sky frames and the blend is reversed exactly; then the broad tone is matched to the surroundings and the star's thin outline filled. The grey "AI" pill on three frames is filled from neighbouring texture, or framed out. The invisible SynthID watermark is not touched. |
| Resolution | `gen/prep_flow.py` doubles each image with [Swin2SR lightweight x2](https://huggingface.co/caidas/swin2SR-lightweight-x2-64) (Apache-2.0), tiled, then fits it to 1152×2048. This is super-resolution, not repainting, so faces stay as Flow made them. |
| Camera | Each frame gets an AI depth map ([Depth Anything V2 Small](https://huggingface.co/depth-anything/Depth-Anything-V2-Small-hf), Apache-2.0) and water/sky masks (CLIPSeg). It is then staged in **Three.js** as a displaced mesh, so the camera can dolly, crane and roll with real parallax. The shader adds rack focus, moving water, light shafts, flickering lamp and fire glow, and underwater refraction. 3D particles (spray, embers, mist, rain, feathers, dust) pass behind foreground subjects. |
| Weather | Rain is a three-layer streak overlay (`src/overlays/Rain.tsx`). Lightning flashes the whole grade cold and bright. Both are set per shot in `src/shots.json`, and the mix reads the same lists, so every flash gets its thunder. |
| Full-3D shot | The globe (NASA Blue Marble, public domain) lights Iraq, Israel, India, Greece and Mexico. |
| Edit | **Remotion**. Every cut is derived from the narration cue sheet. |
| Voice | [Kokoro](https://github.com/thewh1teagle/kokoro-onnx) (Apache-2.0), local neural TTS, one line at a time. "Utnapishtim" is spelled for the voice and shown correctly in the captions. |
| Score and sound | Synthesised in Python (`numpy`/`scipy`), no samples. The score is in D Hijaz on a duduk-like reed, oud, frame drum and low choir, turning to D major when land is found. The sound design covers rain, thunder, waves, wind, a market crowd, a whisper through reeds, hammering, hooves on the ramp, timber creaking, a hatch, dove wings, a raven, a candle and lapis beads. |

## Layout

```
PROMPTS.md              the Google Flow prompts and the script
source/                 the Flow images as delivered, named NN_<shot>.png
gen/unmark.py           source/ → build/clean/ (visible marks removed)
gen/prep_flow.py        build/clean/ → public/stills/<shot>.jpg (Swin2SR x2, 1152×2048)
gen/prep_stills.py      --aux-only: depth + water/sky masks → public/stills/<shot>_aux.png
audio/make_vo.py        narration → build/vo_dry.wav + src/timeline.json (the cue sheet)
audio/make_mix.py       score + sound design + mix → public/audio/mix.mp3
src/shots.json          the shot list: timing as cue expressions, rain, lightning, second set-ups on one image (src)
src/film/direction.ts   the director's markup: camera move, focus, light and air for each shot
src/film/stillstage.ts  the Three.js stage that turns an image into a 3D scene
src/film/globe.ts       the globe sequence
src/overlays/           captions, title, map labels, rain, end card
```

## Rebuild

```bash
npm install
```

```bash
npm run render
```

The render uses software GL by default so it works on any machine. On a computer with a GPU it is much faster with:

```bash
FILM_GL=angle npm run render
```

### Rebuilding the pictures or sound (optional)

Python 3.10+ with `pip install kokoro-onnx soundfile numpy scipy torch transformers pillow opencv-python-headless`.

```bash
python gen/unmark.py
```

```bash
python gen/prep_flow.py
```

```bash
python gen/prep_stills.py --aux-only
```

```bash
python audio/make_vo.py kokoro-v1.0.onnx voices-v1.0.bin
```

```bash
python audio/make_mix.py
```

To replace a picture, drop the new Flow image into `source/` under the same name and run the three `gen/` steps again.
Change a line in `audio/make_vo.py` and every cut moves with it.

## Notes

- **Sources.** Epic of Gilgamesh, tablet XI: Utnapishtim of Shuruppak; Ea speaks to the reed wall ("tear down the house,
  build a boat, abandon wealth, seek life"); the boat is a cube, its sides equal, with seven decks; the gods are terrified
  and cower like dogs; six days and seven nights of storm; on the seventh day the sea goes still and "all mankind had
  returned to clay"; he opens a vent, light falls on his face, he sits and weeps; the dove and the swallow come back, the
  raven does not; Ishtar lifts her necklace of lapis "flies" and swears never to forget those days. The gods' complaint
  that humans were too many and too loud is from the older Atrahasis epic. The Bible: Genesis 6 to 8 (the dove and the olive
  leaf). India: Shatapatha Brahmana 1.8.1 (Manu and the fish, the boat tied to its horn). Greece: Deucalion and Pyrrha.
  Mexico: the Aztec Legend of the Suns (the fourth sun ends in a flood).
- **"Nearly four thousand years."** The Atrahasis tablets date to about 1700 BCE. The Gilgamesh flood tablet is later.
- **The swallow** is cut from the narration for time. Gilgamesh has all three birds.
- **AI disclosure.** The images are AI-generated and photoreal. The invisible SynthID mark is still in them; where a
  platform asks (YouTube's "altered or synthetic content" setting, for one), say so.
- **Remotion** is free for individuals and for companies of up to three people; larger companies need a licence (see remotion.dev/license).
