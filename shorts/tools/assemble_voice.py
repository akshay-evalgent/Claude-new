# Assemble per-line Chatterbox clips into voice.wav + timings.json (word-level via faster-whisper).
#   fit  : keep the existing segment start times (video already rendered); speed a line up only if it overruns its slot
#   flow : lay lines back-to-back (video will be re-rendered to the new timings)
# Usage: python3 assemble_voice.py <dir> fit|flow [tempo]
import json, os, re, sys, subprocess, shutil, wave
import numpy as np
from faster_whisper import WhisperModel

D, MODE = sys.argv[1], sys.argv[2]
TEMPO = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
SR = 24000
old = json.load(open(os.path.join(D, "timings.json")))
if not os.path.exists(os.path.join(D, "timings_kokoro.json")):
    shutil.copy(os.path.join(D, "timings.json"), os.path.join(D, "timings_kokoro.json"))
    shutil.copy(os.path.join(D, "voice.wav"), os.path.join(D, "voice_kokoro.wav"))
old = json.load(open(os.path.join(D, "timings_kokoro.json")))
segs_old = old["segments"]

def read(fn):
    w = wave.open(fn); a = np.frombuffer(w.readframes(w.getnframes()), np.int16 if w.getsampwidth() == 2 else np.int32).astype(np.float32)
    return a / (32768.0 if w.getsampwidth() == 2 else 2147483648.0), w.getframerate()

def load_line(i, tempo):
    src = os.path.join(D, "cb", "lines", f"{i:02d}.wav"); tmp = os.path.join(D, "cb", f"_t{i:02d}.wav")
    flt = f"silenceremove=start_periods=1:start_threshold=-55dB,areverse,silenceremove=start_periods=1:start_threshold=-55dB,areverse"
    if abs(tempo - 1) > 0.005: flt += f",atempo={tempo:.4f}"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-af", flt, "-ar", str(SR), "-ac", "1", "-sample_fmt", "s16", tmp], check=True)
    a, _ = read(tmp); return a

wm = WhisperModel("small.en", device="cpu", compute_type="int8")
def words_of(a, offset):
    x = np.interp(np.linspace(0, len(a) - 1, int(len(a) * 16000 / SR)), np.arange(len(a)), a).astype(np.float32)
    segs, _ = wm.transcribe(x, word_timestamps=True, language="en")
    out = []
    for s in segs:
        for w in s.words: out.append({"w": w.word.strip(), "s": offset + w.start, "e": offset + w.end})
    return out
norm = lambda s: re.sub(r"[^a-z0-9 ]", "", s.lower().replace("-", " ")).split()
def wer(ref, hyp):
    r, h = norm(ref), norm(hyp); d = np.arange(len(h) + 1)
    for i in range(1, len(r) + 1):
        prev, d[0] = d.copy(), i
        for j in range(1, len(h) + 1): d[j] = min(prev[j] + 1, d[j - 1] + 1, prev[j - 1] + (r[i - 1] != h[j - 1]))
    return d[len(h)] / max(1, len(r))

clips, starts = [], []
n = len(segs_old)
t = 0.0
for i, so in enumerate(segs_old):
    a = load_line(i, TEMPO)
    if MODE == "fit":
        start = so["start"]
        slot = (segs_old[i + 1]["start"] - start - 0.12) if i + 1 < n else (old["duration"] + 0.6 - start)
        dur = len(a) / SR
        if dur > slot:
            a = load_line(i, TEMPO * min(1.35, dur / slot))
    else:
        start = t
    clips.append(a); starts.append(start); t = start + len(a) / SR + (0.12 if MODE == "flow" else 0)

total = max(s + len(c) / SR for s, c in zip(starts, clips))
dur_out = old["duration"] if MODE == "fit" else total
buf = np.zeros(int((max(total, dur_out) + 0.1) * SR), np.float32)
segs_new, report = [], []
for i, (so, s, c) in enumerate(zip(segs_old, starts, clips)):
    k = int(s * SR); buf[k:k + len(c)] += c
    ws = words_of(c, s); hyp = " ".join(w["w"] for w in ws)
    e = wer(so["text"], hyp); report.append((i, round(e, 2), so["text"][:40], hyp[:60]))
    segs_new.append({**so, "start": s, "end": s + len(c) / SR, "words": ws})
buf = buf / max(1e-6, np.abs(buf).max()) * 0.89
with wave.open(os.path.join(D, "voice.wav"), "w") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((buf * 32767).astype(np.int16).tobytes())
json.dump({"duration": dur_out, "segments": segs_new}, open(os.path.join(D, "timings.json"), "w"), indent=1)
print(D, MODE, "duration", round(dur_out, 2))
for r in report: print(("BAD " if r[1] > 0.15 else "ok  "), r)
