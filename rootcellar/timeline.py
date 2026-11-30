"""Shot timeline for "How A Hole In Your Yard Becomes A Fridge" (pure Python, shared by the Blender scene
and the sound). Shots are cut to the narration line timings in $QS_SCRATCH/vo_timing.json (written by
voiceover.py), in the same format as ../snowshelter/timeline.py.

view: "ext" = the yard above ground; "cut" = cutaway, the near half of the ground removed so the cellar
reads in section (the channel's convention)."""
import json, os

FPS = 24
TIMING = json.load(open(os.path.join(os.environ["QS_SCRATCH"], "vo_timing.json")))
LN = TIMING["lines"]
END = TIMING["total"] - 1.0


def f(t):
    return int(round(t * FPS)) + 1


def s(i):
    return LN[i]["start"]


def e(i):
    return LN[i]["end"]


def w(i, frac):
    return LN[i]["start"] + (LN[i]["end"] - LN[i]["start"]) * frac


C = 0.1
# (name, t0, t1, view)
SHOTS = [
    ("hook", 0.0, w(0, 0.45), "cut"),          # "Your fridge needs power."
    ("yard", w(0, 0.45), s(1) - C, "ext"),     # "A hole in your yard doesn't."
    ("dig", s(1) - C, s(2) - C, "cut"),        # "Dig a pit, 2.5 meters deep."
    ("ten", s(2) - C, w(2, 0.62), "cut"),      # "Down there, the ground stays around 10°C,"
    ("seasons", w(2, 0.62), s(3) - C, "cut"),  # "summer and winter."
    ("stone", s(3) - C, s(4) - C, "cut"),      # "Line the walls with stone, so the soil doesn't cave in."
    ("logs", s(4) - C, s(5) - C, "ext"),       # "Roof it with logs,"
    ("bury", s(5) - C, s(6) - C, "cut"),       # "and bury it under 0.5 meters of soil."
    ("pipes", s(6) - C, s(7) - C, "cut"),      # "Add two pipes. Cold air sinks in through the low one,"
    ("rise", s(7) - C, s(8) - C, "cut"),       # "and warm air rises out the high one."
    ("floor", s(8) - C, s(9) - C, "cut"),      # "Leave the floor bare earth, so the air stays damp."
    ("shelves", s(9) - C, s(10) - C, "cut"),   # "Build shelves, and fill them up."
    ("hot", s(10) - C, s(11) - 0.05, "ext"),   # "Outside, it's 35°C."
    ("cool", s(11) - 0.05, s(12) - C, "cut"),  # "Down here, it's 10°C."
    ("months", s(12) - C, s(13) - C, "cut"),   # "Potatoes, carrots and cabbage stay fresh for months."
    ("apples", s(13) - C, s(14) - C, "cut"),   # "Just keep the apples away from the potatoes..."
    ("sprout", s(14) - C, END, "cut"),         # "or your potatoes start to sprout."
]
SHOT = {n: (t0, t1, v) for n, t0, t1, v in SHOTS}
CUT_FRAMES = sorted({f(t0) for _, t0, _, _ in SHOTS})

if __name__ == "__main__":
    for n, t0, t1, v in SHOTS:
        print(f"{n:10s} {t0:6.2f} {t1:6.2f} {t1 - t0:5.2f}s  f{f(t0):04d}-f{f(t1) - 1:04d}  {v}")
