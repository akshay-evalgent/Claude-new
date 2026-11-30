"""How A Pile Of Snow Becomes A Shelter: narration line by line with Kokoro (Apache-2.0 neural TTS),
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
    ("Stuck in a blizzard with no tent? A pile of snow can save your life.", None, 0.3),
    ("Shovel snow into a mound, two meters high.", "Shovel snow into a mound, 2 meters high.", 0.25),
    ("Wait two hours, so the snow settles and hardens.", "Wait 2 hours, so the snow settles and hardens.", 0.25),
    ("Push in sticks, all thirty centimeters deep.", "Push in sticks, all 30 cm deep.", 0.25),
    ("Dig a small tunnel, on the side away from the wind,", None, 0.1),
    ("and hollow it out from inside.", None, 0.25),
    ("When you hit the end of a stick, stop. Your walls are the perfect thickness.", None, 0.3),
    ("Shape a bench at the back, because cold air sinks to the floor.", None, 0.25),
    ("Poke a hole in the roof, so you don't run out of air.", None, 0.25),
    ("Block the door with your backpack.", None, 0.35),
    ("Outside, it's minus twenty.", "Outside, it's -20°C.", 0.15),
    ("Inside, your body heat keeps it close to zero.", "Inside, your body heat keeps it close to 0°C.", 0.3),
    ("One candle makes it even warmer.", None, 0.3),
    ("Just not too warm... or your roof starts to melt.", None, 0.0),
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
