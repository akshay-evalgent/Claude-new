"""How A Hole In Your Yard Becomes A Fridge: narration line by line with Kokoro (Apache-2.0 neural TTS),
written to $QS_SCRATCH/vo.wav plus vo_timing.json (start/end of every line), which drives the shot timing.
Same generator as ../doghouse/voiceover.py; only the script differs.

A "how X becomes Y" build explainer in the second person: the situation, then one short instruction
per step, each with its reason and its number, the payoff, and a last-line warning.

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
    ("Your fridge needs power. A hole in your yard doesn't.", None, 0.3),
    ("Dig a pit, two and a half meters deep.", "Dig a pit, 2.5 meters deep.", 0.25),
    ("Down there, the ground stays around ten degrees, summer and winter.",
     "Down there, the ground stays around 10°C, summer and winter.", 0.3),
    ("Line the walls with stone, so the soil doesn't cave in.", None, 0.25),
    ("Roof it with logs,", None, 0.1),
    ("and bury it under half a meter of soil.", "and bury it under 0.5 meters of soil.", 0.3),
    ("Add two pipes. Cold air sinks in through the low one,", None, 0.1),
    ("and warm air rises out the high one.", None, 0.25),
    ("Leave the floor bare earth, so the air stays damp.", None, 0.25),
    ("Build shelves, and fill them up.", None, 0.35),
    ("Outside, it's thirty five degrees.", "Outside, it's 35°C.", 0.15),
    ("Down here, it's ten.", "Down here, it's 10°C.", 0.3),
    ("Potatoes, carrots and cabbage stay fresh for months.", None, 0.3),
    ("Just keep the apples away from the potatoes...", None, 0.15),
    ("or your potatoes start to sprout.", None, 0.0),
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
