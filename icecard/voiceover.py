"""Ice-card short: generate the narration line by line with Kokoro (Apache-2.0 neural TTS) and write vo.wav
plus vo_timing.json (start/end of every line), which drives the shot timing. Each line also carries the
caption text shown on screen.

Topic: Google Trends, trending now, United States, past 7 days, Business and Finance: "fed rate decision"
at 200K+ searches, up 600%, with "interest rates" (+300%) and "mortgage rates today" rising alongside it.

Same format as the other shorts here: you, one escalating chain of "so..." answers, a twist at the end, with
finance-news phrases taken literally all the way down: the Fed raises rates, so you're fed up; you freeze your
assets (the card, in ice); make the plan concrete (a mixer truck); build wealth on top (a shed); lock in your
rate (a padlock); breaking news (a jackhammer); you hit rock bottom (the bottom of the pit). The math doesn't
math (a 400% loan to get at a 30% card), and the last word runs straight back into the first line ("...because"
/ "The Fed raised rates again."), so the Short loops.

usage: <venv>/bin/python voiceover.py   (needs $QS_SCRATCH/tts/kokoro-v1.0.onnx + voices-v1.0.bin)
"""
import json, os
import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro

SCRATCH = os.environ["QS_SCRATCH"]
VOICE = os.environ.get("QS_VOICE", "am_michael")
SPEED = float(os.environ.get("QS_SPEED", "1.04"))
LEAD = 0.12          # silence before the first word
TAIL = 0.55          # short: the last word ("Because...") runs straight into the loop

LINES = [  # spoken text, caption text (None = same), pause after (s)
    ("The Fed raised rates again.", None, 0.3),
    ("So you're fed up.", None, 0.45),
    ("Your card's interest hits thirty percent,", "Your card's interest hits 30%,", 0.12),
    ("so you freeze your assets.", None, 0.4),
    ("But you can still see them.", None, 0.36),
    ("So you bury them.", None, 0.18),
    ("Make the plan concrete.", None, 0.2),
    ("Build wealth on top.", None, 0.2),
    ("Lock in your rate.", None, 0.45),
    ("Then the holiday sales hit.", None, 0.3),
    ("So you take a payday loan at four hundred percent...", "So you take a payday loan at 400%...", 0.1),
    ("for a jackhammer.", None, 0.3),
    ("Breaking news.", None, 0.4),
    ("Three days later, you hit rock bottom.", None, 0.4),
    ("The card? Expired.", None, 0.5),
    ("And the new one? Even higher.", None, 0.25),
    ("Because...", None, 0.0),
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
