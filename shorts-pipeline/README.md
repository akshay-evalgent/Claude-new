# shortgen: narrated cartoon shorts from a storyboard file

Turns one JSON storyboard into a finished 9:16 short: spoken narration with character voices, a new
picture every two seconds or so, camera moves, whip-pan and zoom transitions, word-synced yellow
captions, title cards, sound effects and a quiet backing bed.

Everything it uses is free and open. The full-quality pictures and animation run either on your own GPU
or, with a free Hugging Face account, on the model authors' public Spaces (no GPU needed here).

It was built from a shot-by-shot breakdown of a 100-second history short (68 shots, 1.5 s average,
three voices, 106 caption events, 38 effect hits). The format rules it follows come from that breakdown.

## What does each job

| Stage | Tool | Licence | Needs |
|---|---|---|---|
| Script and storyboard | any local model through Ollama, or any chat model, using `shortgen/storyboard_prompt.md` | your model's | CPU or GPU |
| Voices and word timing | Kokoro-82M | Apache-2.0 | CPU |
| Key frames, preview quality | Stable Diffusion 1.5 LCM (`SimianLuo/LCM_Dreamshaper_v7`) | MIT | CPU, about 40 s a picture |
| Key frames, full quality | FLUX.2 [klein] 4B, drawn from a reference sheet per character and a plate per place | Apache-2.0 | CPU with bf16 support and 16 GB RAM, 2 to 3 minutes a picture (`cpu-klein`), a free Hugging Face Space (`hf-klein`) or a GPU with about 13 GB (`flux2-klein`) |
| Motion, preview quality | built-in virtual camera over each still | this repo | CPU |
| Motion, cinematic on a CPU | a camera that moves through each still's depth (`--motion depth`): Depth Anything V2 Small depth maps, parallax, depth of field, haze | Apache-2.0; this repo | CPU, about 0.3 s a frame |
| Film finish | bloom, light rays, filmic grade, vignette, grain (`--look film`, on with `--motion depth`) | this repo | CPU, about 0.14 s a frame |
| Motion, full quality | Wan 2.2 first-and-last-frame model on a free Space (`hf-wan`), or Wan 2.1 FLF2V 14B on your GPU (`wan`) | Apache-2.0 | free Hugging Face Space, or GPU, 24 GB class |
| Upscaling to 1080x1920 | Real-ESRGAN `realesr-animevideov3` (made for cartoons) | BSD-3-Clause | CPU, about 7 s a picture, 3 s a video frame |
| Captions and title cards | ASS subtitles burned in by ffmpeg (libass); Poppins and DM Serif Display fonts | LGPL/GPL; OFL | CPU |
| Sound effects and bed | synthesised in `shortgen/audio.py` | this repo | CPU |
| Assembly and loudness | ffmpeg (x264, AAC, loudnorm to -14 LUFS) | LGPL/GPL | CPU |

## Quick start (no GPU)

Needs Python 3.10 to 3.12 and ffmpeg on the PATH.

```bash
python3.12 -m venv .venv
```

```bash
.venv/bin/pip install -r requirements.txt --extra-index-url https://download.pytorch.org/whl/cpu
```

```bash
.venv/bin/python -m spacy download en_core_web_sm
```

Check the example storyboard, then render it with placeholder cards to see timing, captions and sound
(about one minute):

```bash
.venv/bin/python -m shortgen check examples/ice-king/storyboard.json
```

```bash
.venv/bin/python -m shortgen make examples/ice-king/storyboard.json --images placeholder
```

Render it with generated pictures on the CPU (about 20 minutes for the 25 pictures):

```bash
.venv/bin/python -m shortgen make examples/ice-king/storyboard.json --images sd-cpu
```

The video lands in `build/ice-king/ice-king.mp4`. Models and fonts download on first use.

## Full quality on Kaggle's free GPUs (recommended)

Kaggle gives a verified account about 30 GPU hours a week on two 16 GB T4 cards. shortgen sends the
picture and animation stages to a private Kaggle notebook, waits, and downloads the results; the voice,
captions, sound and final render run on your machine.

Once:
1. Make a Kaggle account and verify your phone number (Kaggle needs it for GPUs and internet access).
2. Create an API token under kaggle.com > Settings > API, and put it in `KAGGLE_API_TOKEN`
   (or save `kaggle.json` in `~/.kaggle`).
3. `pip install kaggle`

```bash
.venv/bin/python -m shortgen make examples/ice-king/storyboard.json --images kaggle-klein --motion kaggle-wan
```

- `kaggle-klein` runs FLUX.2 [klein] 4B in the notebook, with the same character sheets, place plates,
  reference-guided shots, `then` edits and Real-ESRGAN upscaling as `hf-klein`.
- `kaggle-wan` animates each shot from its opening picture to its closing one with Wan 2.2's image-to-video
  model, distilled to 4 steps by LightX2V (Apache-2.0). On T4s it runs as a 5-bit GGUF (about 11 GB per
  half, one half per card), in fp16. Clips are made at 480x832 and upscaled to 1080x1920 in the notebook.
- The first run of each stage downloads the models inside the notebook (about 8 GB for pictures, 35 GB
  for animation); expect a few minutes before work starts.
- Measured on Kaggle's 2x T4: loading the animation models takes about 5 minutes, then a 2-second clip
  (33 frames) about 5 minutes and a 2.6-second clip (41 frames) about 7, peaking at 13.6 GB per card.
  A 60-second short with every shot animated is about 2.5 hours of the weekly 30;
  `--animate then` (only the shots whose acting changes) is about 40 minutes.
- The pictures for `examples/ice-king` (29 shots, 11 sheets and plates) took 27 minutes in one notebook.

How shortgen works around Kaggle's limits (all automatic; worth knowing when a run seems slow):
- An account may have two GPU notebooks queued or running at once, counting notebooks from other
  projects. When both are taken, shortgen tries again every 10 minutes.
- A notebook's script is capped at about 1 MB, and the clips' pictures travel inside it. So the clips are
  split over several notebooks (three clips each for the example), pictures go as WebP, and two run at once.
- Kaggle sometimes leaves a GPU notebook queued for hours while a fresh copy of it starts within a
  minute. A clip notebook still queued after 15 minutes is deleted and sent again.
- Attaching another notebook's output or a dataset to a GPU notebook kept it queued indefinitely in our
  runs, so the GPU notebooks download their models from the internet each time instead.
- Clip notebooks are named after the clips they make. If shortgen is stopped, run the same command again:
  it collects notebooks that finished meanwhile, picks up those still running, and makes only what is
  missing.
- A clip that runs out of GPU memory is retried 16 frames shorter (and stretched to its shot afterwards).

## Full quality on free hosted GPUs (Hugging Face Spaces)

```bash
export HF_TOKEN=hf_...   # a free Hugging Face access token (read access is enough)
```

```bash
.venv/bin/python -m shortgen make examples/ice-king/storyboard.json --images hf-klein --motion hf-wan
```

- `hf-klein` calls the public FLUX.2 [klein] 4B Space. It first draws a model sheet for each character
  (front, three-quarter, head close-up) and a plate for each place, then draws every shot with those
  sheets and plates as reference images, so faces, clothes and settings stay the same from shot to shot.
  A shot with a `then` end state gets a second picture made by editing the first: same framing, new face.
- `hf-wan` calls the public Wan 2.2 first-and-last-frame Space, which animates from each shot's opening
  picture to its closing one (the `then` picture when there is one). Clips come back at 480x848 and are
  upscaled with Real-ESRGAN.
- **The free allowance is small.** A free Hugging Face account gets 5 GPU minutes a day, reset 24 hours
  after first use; PRO gets 40. One picture costs about 10 seconds of it and one clip about 40, so a
  60-second short (about 30 pictures, 25 clips) takes several days on a free account or one day on PRO.
  Everything finished is kept: when the allowance runs out the command stops (pictures) or falls back to
  camera moves (clips), and running the same command later carries on where it stopped.
- `--animate then` animates only the shots whose acting changes and uses camera moves for the rest,
  which fits a free account far better. `--animate characters` animates every shot with a character.

## Full quality (your own GPU)

```bash
.venv/bin/pip install -r requirements-gpu.txt
```

```bash
.venv/bin/python -m shortgen make examples/ice-king/storyboard.json --images flux2-klein --motion wan
```

- `flux2-klein` does the same as `hf-klein` with the model loaded locally.
- `wan` gives the video model the camera's opening and closing framing of each shot and lets it animate
  what happens between them. A shot with `"out": "chain"` ends on the next shot's opening frame, which
  is how the reference short moves from scene to scene without a cut.
- `--image-model` and `--video-model` swap in other model ids that load with the same diffusers classes.

No GPU of your own: free notebook services such as Kaggle and Google Colab have offered 16 GB cards.
FLUX.2 [klein] 4B is documented at about 13 GB, so it should fit there. The 14B Wan model will not, so on
those keep `--motion camera`. Neither was tried for this project.

## Fast camera moves (CPU)

For high-energy Shorts, the camera can move the way fast-paced animated channels do: each move lands in the first
fifth of the shot and then drifts, so every cut arrives with a jolt. All of it is drawn from the still on the CPU:

| `camera` | What it does |
|---|---|
| `snap_in`, `snap_out` | zooms in or out in about a fifth of a second, then drifts |
| `crash_zoom` | a deeper snap that lands with a jolt and a low hit |
| `punch_in` | two jump zooms, no travel |
| `rush_left`, `rush_right` | rushes across the picture, then settles |
| `impact` | a hit that shakes out; `shake` wobbles like a handheld camera throughout |
| `dutch_in` | a slow push that tilts the frame |

Fast frames get motion blur. `out: flash` is a white flash on the cut with a hit. Snaps bring a short swish and
crash zooms and impacts a hit, unless a transition sound already lands on that cut. `examples/secret-subway` uses them
throughout:

```bash
.venv/bin/python -m shortgen make examples/secret-subway/storyboard.json --images sd-cpu --speed 1.1
```

## Cinematic quality on a CPU only

No GPU, no hosted service: pictures with the look of a 3D animated film, and a camera that moves through them.

```bash
.venv/bin/python -m shortgen make examples/secret-subway/storyboard.json --images cpu-klein --motion depth --speed 1.1
```

- `cpu-klein` runs FLUX.2 [klein] 4B on the CPU in bfloat16. The text encoder and the image model do not fit in
  16 GB together, so every prompt is encoded first, the encoder is freed, and then the pictures are drawn. Each
  character gets a model sheet and each place an empty plate, and the shots are drawn from them, so faces and
  costumes stay the same from shot to shot. It needs a CPU with fast bfloat16 (Intel AMX or AVX512-BF16; on this
  4-core machine bf16 matrix maths ran four times faster than float32), about 11 GB of RAM and 15 GB of disk for
  the weights.
- `--motion depth` estimates a depth map for every still (Depth Anything V2 Small) and warps the picture through
  it as the camera moves: near things slide and grow faster than far ones, the subject stays sharp while the
  foreground and background soften, and the far distance fades into the scene's haze. The fast moves and their
  motion blur work the same way.
- `--look film` adds bloom around lights, soft rays from the brightest source, a filmic tone curve, a vignette and
  moving grain. `--look none` turns it off.

Measured on a 4-core Xeon (AMX, 15 GB RAM) for `examples/secret-subway` (35 pictures, 61 seconds of video):
prompts encoded in about 3.5 minutes, model sheets and plates 1.5 to 2.5 minutes each, shots 2 to 3.5 minutes
each (about 2 hours for all the pictures), then 13 minutes for voices, depth maps, frames and encoding.

Write the lighting into every shot (key light, rim light, beams, haze) and put it in `style` too: it is most of
what makes the pictures read as a film. Check the contact sheet before the render. The model likes to give
vehicles and objects faces: describe a train from the side with its windows and passengers, not head-on, and call
it an ordinary vehicle. Delete a picture from `<build>/images` and run again to redraw only that one.

## Working in stages

Every stage caches its output in the build folder, so a rerun only redoes what changed.

- `--stop-after voice` speaks the lines and writes `timeline.json` (every cut, word and graphic with its time).
- `--stop-after images` also makes the pictures and `contact_sheet.jpg`.
- Any file at `build/<name>/images/<shot id>.png` is kept. Delete a picture to regenerate it, or drop in
  one made elsewhere. Character sheets are in `images/characters/` and place plates in `images/places/`:
  redraw a sheet you do not like and delete the shots that use it. The same holds for clips in
  `build/<name>/clips/`.
- `--music track.mp3` loops your own track quietly under the voice. `--bed none` removes the built-in bed.
  `--sfx 0` removes the effects; `--sfx 2` doubles the caption pops.

## The storyboard file

```json
{
  "title": "The man who sold ice to the tropics",
  "style": "flat vector cartoon illustration, thick black outlines, limited palette of teal, cream, coral and navy",
  "characters": {"tudor": {"look": "young man with wavy auburn hair, navy tailcoat, grey top hat"},
                 "sailor": {"look": "old sailor, white beard, red knit cap", "voice": "am_fenrir"}},
  "voices": {"narrator": "am_michael"},
  "beats": [
    {"text": "He is loading a ship with frozen pond water.",
     "shots": [
       {"image": "Extreme close-up of a confident young man smiling", "cast": ["tudor"],
        "camera": "pull_out", "out": "zoom", "until": "loading a ship"},
       {"image": "Dock workers carrying blocks of ice onto a brig", "camera": "pan_right", "out": "cut"}
     ]},
    {"who": "sailor", "text": "Sir, it's ice. It melts!",
     "shots": [{"image": "Close-up of an old sailor shouting", "cast": ["sailor"], "camera": "push_in"}]}
  ]
}
```

- A **beat** is one spoken line (`text`) and who says it (`who`, default `narrator`).
- A **shot** is one picture. It ends when the words in `until` have been spoken; the last shot of a beat
  runs to the end of the line. The voice sets all the timing, so there are no durations to type.
- `camera`: `static`, `push_in`, `pull_out`, `pan_left`, `pan_right`, `tilt_up`, `tilt_down`.
- `out` (how the shot hands over): `cut`, `whip`, `zoom`, `chain`.
- `graphic`: on-screen text for a shot. `{"text": "1806\nBOSTON", "style": "title"}` is a serif title card;
  `{"text": "$15", "style": "tag", "pos": [0.5, 0.3], "at": 1.0}` is a large tag at a position (fractions of
  the frame) that appears `at` seconds into the shot.
- `place` names an entry in `places`, a setting that recurs; its plate is a reference for every shot set there.
- `expression`: the acting, as text, or `{"tudor": "...", "barkeeper": "..."}` for two characters.
  Name the eyes, eyebrows, mouth and one body cue; see [EXPRESSIONS.md](EXPRESSIONS.md).
- `then`: what the face or action becomes part way through the shot, for anticipation and release:
  `{"expression": "screaming, huge round eyes with tiny pupils, mouth wide open", "at": 0.35}`.
  `at` is a fraction of the shot (0.15 to 0.85).
- A character with `"base": "tudor"` is the same person changed (older, in disguise); its sheet is drawn
  from the base character's sheet.
- `motion` (optional, used by the Wan backends): what moves in the shot, when it differs from `image`.
- `style` goes on every picture. With `sd-cpu` keep it under about 25 words (that model reads 77 tokens);
  the FLUX.2 backends read long prompts.
- Voices are Kokoro voice names: `am_michael`, `am_fenrir`, `am_puck`, `af_heart`, `af_bella`, `bm_george`, `bf_emma` and others.

## Writing a storyboard

With a local model:

```bash
ollama pull gemma3:12b
```

```bash
.venv/bin/python -m shortgen write "How Frederic Tudor sold ice to the tropics" -o my-story.json --model gemma3:12b
```

Or paste `shortgen/storyboard_prompt.md` and your topic into any chat model, save the JSON it returns, and
run `shortgen check` on it. Either way, read the result and check every fact before rendering: language
models invent dates, numbers and quotes.

## What has been run and what has not

Run end to end on a 4-core CPU with no GPU: voices, word timing, timeline, placeholder, `sd-cpu` and
`cpu-klein` pictures, camera and depth motion, the film look, transitions, captions, effects, mix and encode. `tests/` covers the storyboard
rules, timing, captions, effects, mixing, prompts and end-state swaps (`pytest`).

Run end to end on Kaggle: `examples/ice-king` with `--images kaggle-klein --motion kaggle-wan --animate all`,
58 seconds at 1080x1920 with all 25 shots animated. The clips took 92 minutes of wall time in the final pass
(about 3.5 hours in all, counting the queue problems the notes above now handle).

Tried one call at a time against the hosted Spaces: a character sheet, a close-up drawn from it, a `then`
edit of that close-up (smug grin to scream, same framing and face), a wide shot with the same character,
a Wan clip animating the grin into the scream, and Real-ESRGAN on pictures and clip frames. A complete
`hf-klein` + `hf-wan` render has not finished yet: the free allowance ran out partway through.

Not run, because the build machine had no GPU and no Ollama: `--images flux2-klein`, `--motion wan` and
`shortgen write`. They follow the current diffusers and Ollama documentation, and the model ids and
licences were checked on Hugging Face, but expect to fix small things on first use.

Nobody has listened to the output. Levels were set by measurement (-14 LUFS, bed about 12 dB under the
voice); judge the voices, the effects and the built-in bed by ear before publishing.

## Limits

- `--motion camera` and `--motion depth` move a camera over still pictures. Characters do not move, though a
  `then` end state snaps in part way through; real animation needs `--motion kaggle-wan`, `hf-wan` or `wan`.
  The depth camera is 2.5D: it cannot see behind things, so keep its moves short (the built-in ones are), or the
  edges of near objects stretch.
- Hosted Spaces can change their inputs or go offline; `shortgen/hosted.py` holds the two calls.
- `sd-cpu` pictures are generated at 432x768 and enlarged with Real-ESRGAN, and the model has no character
  reference, so a character's face changes between shots. Give characters a loud, simple look (one coat colour, one
  hat, one beard) so they read as the same person anyway.
- The video model makes at most five seconds a clip; a longer shot is slowed to fit. Keep shots under five seconds.
- Kokoro reads plainly. It does not shout, laugh or act; write character lines that work when read straight.
  The faces do the acting.
