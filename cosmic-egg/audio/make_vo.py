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
    ("hook1",   "Before there was a sky, or ground, or light,",                 0.96, 1.40),
    ("hook2",   "there was an egg.",                                            0.92, 0.30),
    ("map1",    "They tell it in China.",                                       1.04, 1.00),
    ("map2",    "In Finland.",                                                  1.04, 0.22),
    ("map3",    "In India.",                                                    1.04, 0.22),
    ("map4",    "In Greece, and Egypt.",                                        1.04, 0.22),
    ("map5",    "Thousands of miles apart, the same beginning.",                1.00, 0.35),
    ("pan1",    "Here's how China tells it.",                                   1.00, 1.00),
    ("pan2",    "In the dark inside the egg, a giant slept.",                   0.96, 0.45),
    ("pan3",    "For eighteen thousand years.",                                 0.92, 0.35),
    ("pan4",    "His name was Pangu.",                                          0.96, 0.55),
    ("crack1",  "When he woke, he cracked it open.",                            0.98, 0.95),
    ("crack2",  "Everything light rose, and became the sky.",                   0.98, 0.75),
    ("crack3",  "Everything heavy sank, and became the earth.",                 0.98, 0.35),
    ("push1",   "So they would never close again, Pangu stood between them, and pushed.", 0.98, 0.95),
    ("push2",   "Every day the sky rose ten feet, and he grew ten feet taller.", 1.00, 0.55),
    ("push3",   "For eighteen thousand more years.",                            0.92, 0.35),
    ("die1",    "Then he lay down.",                                            0.92, 1.10),
    ("die2",    "And he died.",                                                 0.86, 0.70),
    # --- the held silence lives in this gap ---
    ("body1",   "His breath became the wind.",                                  0.96, 2.60),
    ("body2",   "His voice, the thunder.",                                      0.96, 0.45),
    ("body3",   "His eyes, the sun and the moon.",                              0.96, 0.45),
    ("body4",   "His hair, the stars.",                                         0.90, 0.55),
    ("alt1",    "In Finland, a duck laid the egg, on a goddess's knee.",        1.02, 1.20),
    ("alt2",    "Its yolk became the sun.",                                     0.98, 0.30),
    ("alt3",    "In India, a golden egg split in two.",                         1.02, 0.65),
    ("alt4",    "Silver for the earth. Gold for the sky.",                      0.96, 0.30),
    ("end1",    "So tonight, when you look up,",                                0.94, 1.00),
    ("end2",    "you're looking at the inside of the shell.",                   0.90, 0.30),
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
