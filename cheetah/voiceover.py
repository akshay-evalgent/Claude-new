"""How A Man Can Train His Body To Run Like A Cheetah: narration line by line with Kokoro (Apache-2.0 neural TTS),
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
    ("A cheetah hits a hundred kilometers an hour.", "A cheetah hits 100 km/h.", 0.2),
    ("Here's how close you can get.", None, 0.3),
    ("Sprint up a hill, ten seconds, all out.", "Sprint up a hill, 10 seconds, all out.", 0.25),
    ("Short bursts build fast-twitch muscle,", None, 0.1),
    ("the same kind that powers a cheetah.", None, 0.25),
    ("Jump and bound, so your tendons snap back like springs.", None, 0.25),
    ("Pump your arms hard. Your legs follow.", None, 0.25),
    ("Land under your hips, not in front, so you never hit the brakes.", None, 0.25),
    ("Rest two days between sessions. Speed grows while you recover.", "Rest 2 days between sessions. Speed grows while you recover.", 0.3),
    ("After years of this, your foot touches the ground for under a tenth of a second.", None, 0.2),
    ("Each step stretches to two and a half meters.", "Each step stretches to 2.5 meters.", 0.3),
    ("The fastest human ever hit forty four kilometers an hour.", "The fastest human ever hit 44 km/h.", 0.3),
    ("The cheetah is still twice as fast...", None, 0.15),
    ("but only for about thirty seconds. Then it has to stop.", "but only for about 30 seconds. Then it has to stop.", 0.3),
    ("You can keep running for hours.", None, 0.35),
    ("So if a cheetah ever chases you...", None, 0.15),
    ("just survive the first thirty seconds.", "just survive the first 30 seconds.", 0.0),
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
