"""They Named Me Nobody: narration line by line with Kokoro (Apache-2.0 neural TTS), written to
$QS_SCRATCH/vo.wav plus vo_timing.json (start/end of every line), which drives the shot timing.
Same generator as ../doghouse/voiceover.py; only the script differs.

First person, deadpan, short lines; a rule, a humiliation, years of it, then the twist.

usage: <venv>/bin/python voiceover.py   (needs $QS_SCRATCH/tts/kokoro-v1.0.onnx + voices-v1.0.bin)
"""
import json, os
import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro

SCRATCH = os.environ["QS_SCRATCH"]
VOICE = os.environ.get("QS_VOICE", "am_michael")
SPEED = float(os.environ.get("QS_SPEED", "1.12"))
LEAD = 0.12          # silence before the first word
TAIL = 2.0           # room for the final beat after the last word

LINES = [  # spoken text, caption text (None = same), pause after (s)
    ("In my town, you don't choose your name.", None, 0.16),
    ("The crowd chooses it for you.", None, 0.3),
    ("On your tenth birthday, you walk onto the stage,", None, 0.1),
    ("and the whole town shouts one word.", None, 0.36),
    ("My best friend got Brave.", None, 0.22),
    ("My sister got Clever.", None, 0.3),
    ("Then it was my turn.", None, 0.36),
    ("Someone in the back yelled,", None, 0.22),
    ("Nobody!", None, 0.45),
    ("And the crowd loved it.", None, 0.16),
    ("The mayor laughed so hard he cried.", None, 0.42),
    ("For years, I was Nobody.", None, 0.5),
    ("Then one night, the mayor's gold disappeared.", None, 0.3),
    ("The guards asked who went near the vault.", None, 0.2),
    ("And the whole town gave the same answer.", None, 0.36),
    ("Nobody.", None, 0.6),
    ("Best name I ever got.", None, 0.0),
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
