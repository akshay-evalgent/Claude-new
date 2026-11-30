"""Shot timeline for "How A Pile Of Snow Becomes A Shelter" (pure Python, shared by the Blender scene
and the sound). Shots are cut to the narration line timings in $QS_SCRATCH/vo_timing.json (written by
voiceover.py), in the same format as ../doghouse/timeline.py.

view: "ext" = the snowfield in the storm; "cut" = cutaway, the near half of the mound removed so the
cave reads in section (the doghouse short's convention)."""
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
    ("storm", 0.0, w(0, 0.5), "ext"),          # "Stuck in a blizzard with no tent?"
    ("pile", w(0, 0.5), s(1) - C, "ext"),      # "A pile of snow can save your life."
    ("mound", s(1) - C, s(2) - C, "ext"),      # "Shovel snow into a mound, 2 meters high."
    ("wait", s(2) - C, s(3) - C, "ext"),       # "Wait 2 hours, so the snow settles and hardens."
    ("sticks", s(3) - C, s(4) - C, "ext"),     # "Push in sticks, all 30 cm deep."
    ("tunnel", s(4) - C, s(5) - C, "ext"),     # "Dig a small tunnel, on the side away from the wind,"
    ("hollow", s(5) - C, s(6) - C, "cut"),     # "and hollow it out from inside."
    ("hit", s(6) - C, w(6, 0.42), "cut"),      # "When you hit the end of a stick, stop."
    ("walls", w(6, 0.42), s(7) - C, "cut"),    # "Your walls are the perfect thickness."
    ("bench", s(7) - C, s(8) - C, "cut"),      # "Shape a bench at the back, because cold air sinks to the floor."
    ("vent", s(8) - C, s(9) - C, "cut"),       # "Poke a hole in the roof, so you don't run out of air."
    ("door", s(9) - C, s(10) - C, "cut"),      # "Block the door with your backpack."
    ("outside", s(10) - C, s(11) - 0.05, "ext"),  # "Outside, it's -20°C."
    ("inside", s(11) - 0.05, s(12) - C, "cut"),   # "Inside, your body heat keeps it close to 0°C."
    ("candle", s(12) - C, s(13) - C, "cut"),   # "One candle makes it even warmer."
    ("melt", s(13) - C, END, "cut"),           # "Just not too warm... or your roof starts to melt."
]
SHOT = {n: (t0, t1, v) for n, t0, t1, v in SHOTS}
CUT_FRAMES = sorted({f(t0) for _, t0, _, _ in SHOTS})

if __name__ == "__main__":
    for n, t0, t1, v in SHOTS:
        print(f"{n:10s} {t0:6.2f} {t1:6.2f} {t1 - t0:5.2f}s  f{f(t0):04d}-f{f(t1) - 1:04d}  {v}")
