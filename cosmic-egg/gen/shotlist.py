"""The shot list with resolved times, mirroring src/cut.ts (cuts are pinned to narration cues)."""
import json, re

def load():
    tl = json.load(open("src/timeline.json")); data = json.load(open("src/shots.json"))
    fps = tl["fps"]; cues = {c["id"]: c for c in tl["cues"]}
    def at(expr):
        m = re.match(r"^(\w+)\.(start|end)([+-][\d.]+)?$", str(expr))
        if not m: return float(expr)
        return cues[m[1]][m[2]] + float(m[3] or 0)
    snap = lambda t: round(t * fps) / fps
    shots = data["shots"]
    for i, s in enumerate(shots):
        s["start"] = snap(at(s["at"]))
        s["end"] = snap(at(shots[i + 1]["at"])) if i + 1 < len(shots) else tl["duration"]
        s["dur"] = s["end"] - s["start"]
        s["nframes"] = round(s["dur"] * fps)
    return data, shots, fps
