"""Generate the narration with Kokoro (local neural TTS) and lay it on the film timeline.

Each line is synthesised on its own so the edit, not the TTS engine, owns the pauses.
Outputs:
  build/vo/<id>.wav       raw per-line takes (24 kHz)
  build/vo_dry.wav        narration laid out on the timeline (48 kHz mono)
  src/timeline.json       cue sheet the picture is cut to (seconds)

Usage: python audio/make_vo.py <kokoro-v1.0.onnx> <voices-v1.0.bin>
"""
import json, os, sys
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly
from kokoro_onnx import Kokoro

SR = 48000
VOICE = "af_heart"

# id, text, speed, gap before the line (s). The gaps are the direction.
# The spoken text can be spelled for the voice; SHOW gives the caption spelling.
SHOW = {"Oot-na-pish-tim.": "Utnapishtim."}
LINES = [
    ("hook1",   "Nearly four thousand years ago, someone pressed this story into clay.", 1.00, 1.00),
    ("hook2",   "The whole world drowned. One man built a boat.",               0.96, 0.45),
    ("map1",    "It's told in Iraq.",                                           1.06, 0.80),
    ("map2",    "Israel.",                                                      1.06, 0.18),
    ("map3",    "India.",                                                       1.06, 0.18),
    ("map4",    "Greece.",                                                      1.06, 0.18),
    ("map5",    "Mexico.",                                                      1.06, 0.18),
    ("map6",    "Thousands of miles apart, the same flood.",                    1.02, 0.30),
    ("mes1",    "Here's the oldest version, from Mesopotamia.",                 1.04, 0.80),
    ("mes2",    "The gods were tired of us. Too many. Too loud.",               1.00, 0.35),
    ("mes3",    "So they agreed to drown everyone.",                            0.98, 0.25),
    ("warn1",   "But one god whispered a warning, through the reed wall of a man's house.", 1.02, 0.70),
    ("warn2",   "Oot-na-pish-tim.",                                             0.88, 0.40),
    ("warn3",   "Tear down your house. Build a boat.",                          0.96, 0.30),
    ("warn4",   "Leave everything. Save life.",                                 0.92, 0.25),
    ("ark1",    "It wasn't shaped like a ship. It was a cube, seven decks high.", 1.02, 0.70),
    ("ark2",    "He loaded his family, and the animals of the field.",          1.00, 0.40),
    ("storm1",  "Then the storm came.",                                         0.96, 0.75),
    ("storm2",  "Even the gods were afraid. They cowered like dogs.",           1.00, 0.45),
    ("storm3",  "Six days, and seven nights.",                                  0.92, 0.50),
    ("calm1",   "On the seventh day, the sea went still.",                      0.94, 1.10),
    ("calm2",   "And all of humanity had turned to clay.",                      0.90, 0.95),
    ("win1",    "He opened a window, and wept.",                                0.90, 0.95),
    ("bird1",   "He sent out a dove. It came back.",                            1.00, 0.85),
    ("bird3",   "Then a raven. It never returned.",                             0.96, 0.40),
    ("bird4",   "It had found land.",                                           0.94, 0.35),
    ("alt1",    "In the Bible, it's Noah, and the dove brings back an olive leaf.", 1.04, 0.85),
    ("alt2",    "In India, a fish warns a man named Manu, and tows his boat to safety.", 1.04, 0.50),
    ("end1",    "And the goddess Ishtar swore, by the jewels at her throat, she would never forget.", 0.96, 0.85),
    ("end2",    "Neither did we.",                                              0.88, 0.70),
]
TAIL = 4.0  # end card + ring-out

def main():
    model, voices = sys.argv[1], sys.argv[2]
    k = Kokoro(model, voices)
    os.makedirs("build/vo", exist_ok=True)
    t = 0.0
    cues, clips = [], []
    for cid, text, speed, gap in LINES:
        s, sr = k.create(text, voice=VOICE, speed=speed, lang="en-us")
        s = np.asarray(s, dtype=np.float32)
        # trim silence precisely so cue times mean "first sound"
        env = np.abs(s)
        idx = np.where(env > 0.012)[0]
        s = s[max(0, idx[0] - int(0.02 * sr)): min(len(s), idx[-1] + int(0.10 * sr))]
        sf.write(f"build/vo/{cid}.wav", s, sr)
        s48 = resample_poly(s, SR, sr).astype(np.float32)
        t += gap
        dur = len(s48) / SR
        cues.append({"id": cid, "text": SHOW.get(text, text), "start": round(t, 3), "end": round(t + dur, 3)})
        clips.append((t, s48))
        t += dur
    total = t + TAIL
    out = np.zeros(int(total * SR) + 1, dtype=np.float32)
    for start, s in clips:
        i = int(start * SR)
        f = int(0.008 * SR)
        s = s.copy(); s[:f] *= np.linspace(0, 1, f); s[-f:] *= np.linspace(1, 0, f)
        out[i:i + len(s)] += s
    sf.write("build/vo_dry.wav", out, SR)
    fps = 30
    frames = int(np.ceil(total * fps))
    json.dump({"fps": fps, "durationInFrames": frames, "duration": round(frames / fps, 3), "cues": cues},
              open("src/timeline.json", "w"), indent=1)
    for c in cues:
        print(f'{c["start"]:6.2f} {c["end"]:6.2f}  {c["id"]:8s} {c["text"]}')
    print("total", frames / fps)

if __name__ == "__main__":
    main()
