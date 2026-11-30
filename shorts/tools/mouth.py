# Per-frame mouth open/closed flags for lip-sync, from voice.wav loudness and the speaker of each segment.
import json, sys, wave, numpy as np
D = sys.argv[1]; FPS = 24
T = json.load(open(f"{D}/timings.json"))
w = wave.open(f"{D}/voice.wav"); sr = w.getframerate()
a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32); a /= max(1, np.abs(a).max())
N = int((T["duration"] + 1.0) * FPS) + 2; out = []
for f in range(N):
    t = f / FPS; sp = None
    for s in T["segments"]:
        if s["start"] <= t <= s["end"]: sp = s["speaker"]
    seg = a[int(t * sr): int(t * sr) + sr // FPS]; rms = float(np.sqrt((seg ** 2).mean())) if len(seg) else 0
    out.append({"sp": sp, "open": bool(rms > 0.06 and f % 3 != 2)})
json.dump(out, open(f"{D}/mouth.json", "w")); print("mouth frames", N)
