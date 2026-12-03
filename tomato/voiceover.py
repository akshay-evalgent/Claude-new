"""Tomato-thief short: generate the narration line by line with Kokoro (Apache-2.0 neural TTS) and write
vo.wav plus vo_timing.json (start/end of every line), which drives the shot timing. Each line also
carries the caption text shown on screen.

The script is a chain: every night someone takes a bite out of your tomatoes; a fence is not enough, so
you add a scarecrow, motion lights and sprinklers, then a moat, a wall, a bank-vault door and lasers.
Every morning there is another bite, so you set up a night camera... and the thief is you, sleepwalking.

usage: <venv>/bin/python voiceover.py   (needs $QS_SCRATCH/tts/kokoro-v1.0.onnx + voices-v1.0.bin)
"""
import json, os
import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro

SCRATCH = os.environ["QS_SCRATCH"]
VOICE = os.environ.get("QS_VOICE", "am_michael")
SPEED = float(os.environ.get("QS_SPEED", "1.06"))
LEAD = 0.12          # silence before the first word
TAIL = 2.9           # room for the final gag after the last word

LINES = [  # spoken text, caption text (None = same), pause after (s)
    ("Every night, someone takes a bite out of your tomatoes.", None, 0.36),
    ("So you build a fence.", None, 0.3),
    ("But they still get in.", None, 0.34),
    ("So you add a scarecrow. Motion lights. Sprinklers.", None, 0.3),
    ("They get in anyway.", None, 0.34),
    ("So you dig a moat around the garden...", None, 0.1),
    ("build a wall...", None, 0.1),
    ("and lock it behind a bank-vault door.", None, 0.2),
    ("With lasers.", None, 0.42),
    ("But every morning... another bite.", None, 0.36),
    ("So you set up a night camera...", None, 0.2),
    ("and finally, there's the thief.", None, 0.55),
    ("It's you. Sleepwalking.", None, 0.0),
]


def trim(a, sr, thr=0.012, pad=0.02):
    idx = np.where(np.abs(a) > thr)[0]
    if len(idx) == 0:
        return a
    s = max(0, idx[0] - int(pad * sr)); e = min(len(a), idx[-1] + int(pad * sr))
    return a[s:e]


def main():
    k = Kokoro(os.path.join(SCRATCH, "tts", "kokoro-v1.0.onnx"), os.path.join(SCRATCH, "tts", "voices-v1.0.bin"))
    out, timing, sr0 = [], [], None
    t = LEAD
    for i, (text, cap, pause) in enumerate(LINES):
        a, sr = k.create(text, voice=VOICE, speed=SPEED, lang="en-us")
        sr0 = sr0 or sr
        a = trim(np.asarray(a, dtype=np.float32), sr)
        timing.append({"i": i, "text": text, "caption": cap or text, "start": round(t, 3), "end": round(t + len(a) / sr, 3)})
        out.append(a); t += len(a) / sr
        out.append(np.zeros(int(pause * sr), np.float32)); t += pause
        print(f"{i:2d} {timing[-1]['start']:6.2f}-{timing[-1]['end']:6.2f}  {text}")
    audio = np.concatenate([np.zeros(int(LEAD * sr0), np.float32)] + out + [np.zeros(int(TAIL * sr0), np.float32)])
    audio = audio / max(1e-6, np.abs(audio).max()) * 0.89
    sf.write(os.path.join(SCRATCH, "vo.wav"), audio, sr0)
    total = len(audio) / sr0
    json.dump({"sr": sr0, "total": total, "lines": timing}, open(os.path.join(SCRATCH, "vo_timing.json"), "w"), indent=1)
    print("total", round(total, 2), "s")


if __name__ == "__main__":
    main()
