"""Christmas lights short: generate the narration line by line with Kokoro (Apache-2.0 neural TTS) and
write vo.wav plus vo_timing.json (start/end of every line), which drives the shot timing. Each line
also carries the caption text shown on screen (digits where the voice says the numbers).

The script is a chain: the neighbour hangs one string of lights, and every step he takes is answered
with a bigger one, until the last plug blacks out the street and only his one string is still lit.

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
    ("Your neighbor hangs one string of Christmas lights.", None, 0.3),
    ("So you cover your whole roof.", None, 0.36),
    ("But then he adds a glowing reindeer.", None, 0.22),
    ("So you get eight. And a sleigh.", "So you get 8. And a sleigh.", 0.36),
    ("He wraps his tree.", None, 0.16),
    ("You wrap every tree, the fence, and the mailbox.", None, 0.3),
    ("Then you build a snowman, twenty feet tall.", "Then you build a snowman, 20 feet tall.", 0.3),
    ("An arch over the driveway. Then ten more.", "An arch over the driveway. Then 10 more.", 0.26),
    ("You even wrap the car.", None, 0.24),
    ("And sync it all to music.", None, 0.5),
    ("Fifty thousand bulbs later, you plug in the last one...", "50,000 bulbs later, you plug in the last one...", 0.32),
    ("and the whole street goes dark.", None, 0.9),
    ("Every house... except one.", None, 0.5),
    ("His lights run on batteries.", None, 0.0),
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
