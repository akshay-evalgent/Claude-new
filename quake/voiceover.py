"""Quake-house short: generate the narration line by line with Kokoro (Apache-2.0 neural TTS) and write vo.wav
plus vo_timing.json (start/end of every line), which drives the shot timing. Each line also carries the
caption text shown on screen.

Topic: Google Trends, trending now, United States, past 7 days: "earthquake san francisco" up 1000%
("sf earthquake just now", "was there an earthquake just now" rising alongside it).

Same format as the other shorts here: you, one escalating chain of "so..." answers, a twist at the end.
A tiny earthquake knocks your TV over, so you bolt everything down; but the house is bolted to the ground,
so you put the house on springs, then shock absorbers and ball bearings (real "base isolation"). The next
quake is even smaller: nothing inside moves... except the house, which rolls down the hill into the
neighbours' living room. The last line runs straight back into the first ("They think it's just..." /
"A tiny earthquake."), so the Short loops.

usage: <venv>/bin/python voiceover.py   (needs $QS_SCRATCH/tts/kokoro-v1.0.onnx + voices-v1.0.bin)
"""
import json, os
import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro

SCRATCH = os.environ["QS_SCRATCH"]
VOICE = os.environ.get("QS_VOICE", "am_michael")
SPEED = float(os.environ.get("QS_SPEED", "1.08"))
LEAD = 0.12          # silence before the first word
TAIL = 0.5           # short: the last words ("They think it's just...") run straight into the loop

LINES = [  # spoken text, caption text (None = same), pause after (s)
    ("A tiny earthquake.", None, 0.3),
    ("Your TV doesn't survive.", None, 0.4),
    ("So you bolt everything down.", None, 0.22),
    ("Shelves.", None, 0.14),
    ("Fridge.", None, 0.14),
    ("Even the plant.", None, 0.4),
    ("But the house is bolted to the ground.", None, 0.35),
    ("So you put the house on springs.", None, 0.3),
    ("Now it bounces when a truck goes by.", None, 0.4),
    ("So you add shock absorbers.", None, 0.14),
    ("And giant ball bearings.", None, 0.36),
    ("Engineers call it base isolation.", None, 0.45),
    ("The next quake is even smaller.", None, 0.3),
    ("Nothing falls. Nothing moves.", None, 0.35),
    ("Except the house.", None, 0.25),
    ("It rolls all the way down the hill,", None, 0.06),
    ("into your neighbors' living room.", None, 0.35),
    ("They think it's just...", None, 0.0),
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
