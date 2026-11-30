"""Word timings for a narration: align Whisper word timestamps to the script's words.
usage: python3 scripts/build/align.py script.txt voice.wav out.json"""
import json, re, subprocess, sys
import numpy as np
from faster_whisper import WhisperModel

script, wav, out = sys.argv[1:4]
lines = [l.strip() for l in open(script) if l.strip()]
words = []
for li, l in enumerate(lines):
    for w in l.split():
        words.append({"w": w, "line": li})
raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", wav, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True).stdout
audio = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
segs, _ = WhisperModel("base.en", device="cpu", compute_type="int8").transcribe(audio, word_timestamps=True, initial_prompt=" ".join(lines))
hw = [w for s in segs for w in (s.words or [])]
norm = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())
# greedy monotonic alignment with a small look-ahead
j = 0
for w in words:
    target = norm(w["w"])
    for k in range(j, min(j + 6, len(hw))):
        if norm(hw[k].word) == target or (target and norm(hw[k].word).startswith(target[:4])):
            w["start"], w["end"] = round(hw[k].start, 3), round(hw[k].end, 3)
            j = k + 1
            break
# interpolate misses
for i, w in enumerate(words):
    if "start" not in w:
        prev = next((words[k]["end"] for k in range(i - 1, -1, -1) if "end" in words[k]), 0.0)
        nxt = next((words[k]["start"] for k in range(i + 1, len(words)) if "start" in words[k]), prev + 0.3)
        w["start"], w["end"] = round(prev, 3), round(max(prev + 0.05, nxt), 3)
line_starts = [next(w["start"] for w in words if w["line"] == li) for li in range(len(lines))]
json.dump({"duration": len(audio) / 16000, "lines": lines, "lineStarts": line_starts, "words": words}, open(out, "w"), indent=1)
print(f"{len(words)} words, matched {sum(1 for w in words if 'start' in w)}; lines at", [round(x, 1) for x in line_starts])
