# shortgen: narrated cartoon shorts from a storyboard file

Turns one JSON storyboard into a finished 9:16 short: spoken narration with character voices, a new
picture every two seconds or so, camera moves, whip-pan and zoom transitions, word-synced yellow
captions, title cards, sound effects and a quiet backing bed.

Everything it uses is free and open: no accounts, no API keys, no paid tiers.

It was built from a shot-by-shot breakdown of a 100-second history short (68 shots, 1.5 s average,
three voices, 106 caption events, 38 effect hits). The format rules it follows come from that breakdown.

## What does each job

| Stage | Tool | Licence | Needs |
|---|---|---|---|
| Script and storyboard | any local model through Ollama, or any chat model, using `shortgen/storyboard_prompt.md` | your model's | CPU or GPU |
| Voices and word timing | Kokoro-82M | Apache-2.0 | CPU |
| Key frames, preview quality | Stable Diffusion 1.5 LCM (`SimianLuo/LCM_Dreamshaper_v7`) | MIT | CPU, about 40 s a picture |
| Key frames, full quality | FLUX.2 [klein] 4B, with a reference sheet per character | Apache-2.0 | GPU, about 13 GB |
| Motion, preview quality | built-in virtual camera over each still | this repo | CPU |
| Motion, full quality | Wan 2.1 first-and-last-frame model (`Wan-AI/Wan2.1-FLF2V-14B-720P-diffusers`) | Apache-2.0 | GPU, 24 GB class |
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

## Full quality (GPU)

```bash
.venv/bin/pip install -r requirements-gpu.txt
```

```bash
.venv/bin/python -m shortgen make examples/ice-king/storyboard.json --images flux2-klein --motion wan
```

- `flux2-klein` first draws one reference sheet per entry in `characters`, then passes those sheets
  with every shot that lists the character in `cast`, so faces and clothes stay the same.
- `wan` gives the video model the camera's opening and closing framing of each shot and lets it animate
  what happens between them. A shot with `"out": "chain"` ends on the next shot's opening frame, which
  is how the reference short moves from scene to scene without a cut.
- `--image-model` and `--video-model` swap in other model ids that load with the same diffusers classes.

No GPU of your own: free notebook services such as Kaggle and Google Colab have offered 16 GB cards.
FLUX.2 [klein] 4B is documented at about 13 GB, so it should fit there. The 14B Wan model will not, so on
those keep `--motion camera`. Neither was tried for this project.

## Working in stages

Every stage caches its output in the build folder, so a rerun only redoes what changed.

- `--stop-after voice` speaks the lines and writes `timeline.json` (every cut, word and graphic with its time).
- `--stop-after images` also makes the pictures and `contact_sheet.jpg`.
- Any file at `build/<name>/images/<shot id>.png` is kept. Delete a picture to regenerate it, or drop in
  one made elsewhere. The same holds for `build/<name>/clips/<shot id>.mp4` with `--motion wan`.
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
- `motion` (optional, used by `--motion wan`): what moves in the shot, when it differs from `image`.
- `style` goes on every picture. Keep it under about 25 words: the CPU image model reads 77 tokens in all.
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

Run end to end on a 4-core CPU with no GPU: voices, word timing, timeline, placeholder and `sd-cpu`
pictures, camera motion, transitions, captions, effects, mix and encode. `tests/` covers the storyboard
rules, timing, captions, effects and mixing (`pytest`).

Not run, because the build machine had no GPU and no Ollama: `--images flux2-klein`, `--motion wan` and
`shortgen write`. They follow the current diffusers and Ollama documentation, and the model ids and
licences were checked on Hugging Face, but expect to fix small things on first use.

Nobody has listened to the output. Levels were set by measurement (-14 LUFS, bed about 12 dB under the
voice); judge the voices, the effects and the built-in bed by ear before publishing.

## Limits

- `--motion camera` moves a camera over still pictures. Characters do not move; that needs `--motion wan`.
- `sd-cpu` pictures are generated at 432x768 and enlarged, and the model has no character reference,
  so a character's face changes between shots. It is a preview path.
- The video model makes at most five seconds a clip; a longer shot is slowed to fit. Keep shots under five seconds.
- Kokoro reads plainly. It does not shout, laugh or act; write character lines that work when read straight.
