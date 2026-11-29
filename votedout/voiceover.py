"""They Voted Me Out: narration line by line with Kokoro (Apache-2.0 neural TTS), written to
$QS_SCRATCH/vo.wav plus vo_timing.json (start/end of every line), which drives the shot timing.
Same generator as ../doghouse/voiceover.py; only the script differs.

First person, deadpan: a strange town rule, two examples, his turn, the walk, the reveal, a last-line
twist.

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
    ("In my town, once a year, we vote someone out.", None, 0.25),
    ("The whole town gathers in the square,", None, 0.1),
    ("the mayor reads every name,", None, 0.1),
    ("and you raise your hand for the person you want gone.", None, 0.35),
    ("Last year, it was the baker. He burned everything.", None, 0.3),
    ("The year before, a man who never stopped whistling.", None, 0.4),
    ("This year, the mayor read my name,", None, 0.15),
    ("and every single hand went up.", None, 0.3),
    ("Even my mother's.", None, 0.5),
    ("So I packed a bag, and walked out the gate.", None, 0.25),
    ("I walked all night.", None, 0.35),
    ("And in the morning, I found another town.", None, 0.35),
    ("The baker was there. So was the whistler.", None, 0.2),
    ("Every person we had ever voted out.", None, 0.3),
    ("They threw me a party.", None, 0.45),
    ("This year, I hope they vote out my mom.", None, 0.0),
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
