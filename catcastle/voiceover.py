"""Cat castle short: generate the narration line by line with Kokoro (Apache-2.0 neural TTS) and write
vo.wav plus vo_timing.json (start/end of every line), which drives the shot timing. Each line also
carries the caption text shown on screen (digits where the voice says the numbers).

The script is a chain: a cat that ignores the expensive bed but loves its box, then every step
of the castle answers a "But...", until the cat, offered thirty boxes, picks the smallest one.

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
TAIL = 2.2           # room for the final beat after the last word

LINES = [  # spoken text, caption text (None = same), pause after (s)
    ("Your cat ignores the fifty-dollar bed you bought it.", "Your cat ignores the $50 bed you bought it.", 0.28),
    ("But it loves the box the bed came in.", None, 0.4),
    ("So start with that box.", None, 0.12),
    ("Cut a door, and a window.", None, 0.34),
    ("But cats like to be up high.", None, 0.16),
    ("So stack another box on top, and cut a hole between them.", None, 0.2),
    ("Then another. And another.", None, 0.34),
    ("But towers wobble.", None, 0.16),
    ("So tape every seam, and brace it with cardboard tubes.", None, 0.24),
    ("Add a ramp, a lookout, a hammock, and a tunnel to the sofa.", None, 0.3),
    ("Thirty boxes later, it's a castle.", "30 boxes later, it's a castle.", 0.46),
    ("Your cat walks through the gate...", None, 0.22),
    ("past the tower...", None, 0.18),
    ("up the ramp...", None, 0.36),
    ("and sits in the tiny box the tape came in.", None, 0.7),
    ("Of course it does.", None, 0.0),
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
