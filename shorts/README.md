# Shorts pipeline (free / open-source tools only)

| Step | Tool | Licence |
|---|---|---|
| Voiceover + word timings | [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) TTS | Apache-2.0 |
| Photoreal 3D (The Why Side format) | Blender 4.2 LTS, Cycles CPU | GPL |
| Cartoon 3D (Timeless Momentz format) v1 | three.js r160 in headless Chromium (Playwright) | MIT / Apache-2.0 |
| Cartoon 3D v2 (toon characters, harbor, ships) | Blender 4.2 + `toonkit/`, Poly Haven CC0 models/textures/HDRIs | GPL / CC0 |
| Captions, chips, audio mix (procedural music + SFX) | Python (Pillow, NumPy) | — |
| Fonts | Montserrat, Poppins (Google Fonts) | OFL |
| Encode | ffmpeg (libx264 / AAC) | LGPL/GPL |

## Layout
```
tools/tts.py          script.json -> voice.wav + timings.json (word-level)
tools/compose.py      frames + captions + audio -> <name>_final.mp4
tools/thumb_waterheater.py  water heater thumbnail from a rendered frame
waterheater/          The Why Side format: scene.py (Blender), script.json
ballast/              Timeless Momentz format v1: scene.js + render.js (three.js), script.json
ballast2/scene.py     Timeless Momentz format v2 in Blender (30 shots, reuses ballast/ voice + timings)
toonkit/              toon character kit: faces.py (expression atlas), toon.py (rig + poses), fetch_assets.py (Poly Haven CC0)
tools/thumb_ballast2.py  v2 thumbnail from a rendered still
kaggle/               Kaggle GPU/CPU render kernels (see note below)
deliver/              final videos, thumbnails, UPLOAD_KIT.md
```

## Rebuild
```bash
# voice (needs a Python 3.12 venv with kokoro + soundfile, and espeak-ng)
python tools/tts.py waterheater/script.json waterheater
python tools/tts.py ballast/script.json ballast

# Why Side format: Blender Cycles, ~8-10 s/frame on 4 CPU cores
blender -b -P waterheater/scene.py -- --preview --stills        # one still per shot
blender -b -P waterheater/scene.py -- --frames 1 1100           # full render (resumable)

# Timeless Momentz format: three.js, ~0.4 s/frame
cd ballast && npm install && node render.js frames && cd ..

# Timeless Momentz format v2: Blender. Cycles CPU at 720p (upscaled in compose), ~18-40 s/frame on 4 cores;
# EEVEE on an NVIDIA GPU, ~3-5 s/frame at 1080p
python3 toonkit/fetch_assets.py assets/ph
blender -b -P ballast2/scene.py -- --engine cycles --res 720 --samples 16 --stills          # one still per shot
blender -b -P ballast2/scene.py -- --engine cycles --res 720 --samples 16 --frames 0 1472   # full render (resumable)

python3 tools/compose.py waterheater
python3 tools/compose.py ballast
python3 tools/compose.py ballast2
```

**Kaggle note:** Blender EEVEE runs on Kaggle's free T4 GPU (see `kaggle/ballast2_render/run.py`, which installs the NVIDIA EGL libraries), and the stills test worked. But every full-length render, on GPU or CPU, was cancelled 1-3 minutes into sustained load, while a plain sleep kernel ran fine. That looks like Kaggle's automated abuse detection, so the v2 frames were rendered on CPU instead. Avoid repeated Blender runs on Kaggle so the account doesn't get flagged.

To make a new episode in either format, copy the folder, rewrite `script.json`, regenerate the voice, then edit the shot list (the `SH` dict in `scene.py`, or `SHOTS` in `scene.js`). Every shot is timed off the voice segments, so the edit stays in sync automatically.
