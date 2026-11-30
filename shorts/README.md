# Shorts pipeline (free / open-source tools only)

| Step | Tool | Licence |
|---|---|---|
| Voiceover + word timings | [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) TTS | Apache-2.0 |
| Photoreal 3D (The Why Side format) | Blender 4.2 LTS, Cycles CPU | GPL |
| Cartoon 3D (Timeless Momentz format) | three.js r160 in headless Chromium (Playwright) | MIT / Apache-2.0 |
| Captions, chips, audio mix (procedural music + SFX) | Python (Pillow, NumPy) | — |
| Fonts | Montserrat, Poppins (Google Fonts) | OFL |
| Encode | ffmpeg (libx264 / AAC) | LGPL/GPL |

## Layout
```
tools/tts.py          script.json -> voice.wav + timings.json (word-level)
tools/compose.py      frames + captions + audio -> <name>_final.mp4
tools/thumb_waterheater.py  water heater thumbnail from a rendered frame
waterheater/          The Why Side format: scene.py (Blender), script.json
ballast/              Timeless Momentz format: scene.js + render.js (three.js), script.json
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

python3 tools/compose.py waterheater
python3 tools/compose.py ballast
```

To make a new episode in either format, copy the folder, rewrite `script.json`, regenerate the voice, then edit the shot list (the `SH` dict in `scene.py`, or `SHOTS` in `scene.js`). Every shot is timed off the voice segments, so the edit stays in sync automatically.
