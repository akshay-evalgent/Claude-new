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
LINES = [
    ("hook1",   "Before there was land, there was only water.",                 0.98, 1.30),
    ("hook2",   "And the world was saved by the smallest animal in it.",        0.98, 0.35),
    ("map1",    "This story was told in Siberia.",                              1.04, 1.00),
    ("map2",    "In India.",                                                    1.04, 0.22),
    ("map3",    "In Romania.",                                                  1.04, 0.22),
    ("map4",    "Across North America.",                                        1.04, 0.22),
    ("map5",    "By people separated by oceans, and thousands of years.",       1.02, 0.35),
    ("sky1",    "Here's one version.",                                          1.00, 1.00),
    ("sky2",    "A woman falls from a hole in the sky.",                        0.98, 0.45),
    ("sky3",    "Below her, nothing but ocean.",                                0.96, 0.50),
    ("sky4",    "Birds catch her, and set her down on the back of a giant turtle.", 1.00, 0.50),
    ("dive1",   "But she needs land to live.",                                  1.00, 0.90),
    ("dive2",   "So the animals dive for the bottom.",                          1.02, 0.30),
    ("otter1",  "The otter dives.",                                             1.02, 0.45),
    ("otter2",  "Comes up empty.",                                              0.98, 1.20),
    ("beaver1", "The beaver dives.",                                            1.04, 0.45),
    ("beaver2", "Empty.",                                                       0.95, 1.00),
    ("fail",    "The strongest swimmers all fail.",                             0.97, 0.60),
    ("musk1",   "Then the muskrat goes.",                                       0.96, 1.20),
    ("musk2",   "The one nobody believed in.",                                  0.94, 0.60),
    ("musk3",   "He's gone so long, they think he's dead.",                     0.92, 1.20),
    # --- the held silence lives in this gap ---
    ("musk4",   "He floats back up, barely breathing.",                         0.92, 2.90),
    ("musk5",   "And in his tiny paw, is a pinch of mud.",                      0.90, 0.80),
    ("grow1",   "They spread it on the turtle's back.",                         1.00, 1.30),
    ("grow2",   "It grows.",                                                    0.95, 0.50),
    ("grow3",   "And grows.",                                                   0.93, 0.65),
    ("grow4",   "Until it becomes the ground you're standing on, right now.",   0.96, 0.70),
    ("alt1",    "Some tell it with a duck.",                                    1.04, 1.20),
    ("alt2",    "Some with a leech.",                                           1.04, 0.28),
    ("alt3",    "Some with the Devil himself.",                                 1.00, 0.28),
    ("end1",    "But the ending never changes.",                                0.96, 0.70),
    ("end2",    "The world began with whoever was brave enough, to go all the way down.", 0.92, 0.40),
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
        cues.append({"id": cid, "text": text, "start": round(t, 3), "end": round(t + dur, 3)})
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
