"""Tornado-watch short: generate the narration line by line with Kokoro (Apache-2.0 neural TTS) and write
vo.wav plus vo_timing.json (start/end of every line), which drives the shot timing. Each line also carries
the caption text shown on screen.

The topic comes from Google Trends (trending now, United States, past 7 days): "tornado watch" at 1M+
searches, up 1000%, with "tornado warning" and "tornado watch vs warning" rising alongside it.

The script is a chain: there's a tornado watch, so you watch. It turns into a warning, so you hide in the
bathtub; but what if the whole house goes? So you bolt it to the ground, chain it down, pour concrete.
Then it hits: it takes the trampoline, the mailbox, the neighbor's shed. But your house doesn't budge... so it
takes the whole yard, with you still in the tub. Should've just watched.

usage: <venv>/bin/python voiceover.py   (needs $QS_SCRATCH/tts/kokoro-v1.0.onnx + voices-v1.0.bin)
"""
import json, os
import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro

SCRATCH = os.environ["QS_SCRATCH"]
VOICE = os.environ.get("QS_VOICE", "am_michael")
SPEED = float(os.environ.get("QS_SPEED", "1.02"))
LEAD = 0.12          # silence before the first word
TAIL = 2.6           # room for the last image after the last word

LINES = [  # spoken text, caption text (None = same), pause after (s)
    ("There's a tornado watch.", None, 0.4),
    ("So you watch.", None, 0.55),
    ("Then it turns into a warning.", None, 0.36),
    ("So you hide in the bathtub.", None, 0.34),
    ("But what if the whole house goes?", None, 0.34),
    ("So you bolt it to the ground.", None, 0.2),
    ("Chain it down.", None, 0.2),
    ("Pour concrete.", None, 0.5),
    ("Then it hits.", None, 0.45),
    ("It takes the trampoline. The mailbox. The neighbor's shed.", None, 0.4),
    ("But your house doesn't budge...", None, 0.3),
    ("so it takes the whole yard.", None, 0.45),
    ("With you still in the tub.", None, 0.55),
    ("Should've just watched.", None, 0.0),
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
