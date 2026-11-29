"""Shot timeline for "They Voted Me Out" (pure Python, shared by the Blender scene and the sound).
Shots are cut to the narration line timings in $QS_SCRATCH/vo_timing.json (written by voiceover.py),
in the same format as ../doghouse/timeline.py.

view: "home" = the town square (../nobody3d's set); "road" = the path out of town at dusk;
"night" = walking all night; "hill" = the hilltop at sunrise; "town" = the other town's square."""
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
    ("rule", 0.0, s(1) - C, "home"),            # "In my town, once a year, we vote someone out."
    ("gather", s(1) - C, s(2) - C, "home"),     # "The whole town gathers in the square,"
    ("names", s(2) - C, s(3) - C, "home"),      # "the mayor reads every name,"
    ("raise", s(3) - C, s(4) - C, "home"),      # "and you raise your hand for the person you want gone."
    ("baker", s(4) - C, s(5) - C, "home"),      # "Last year, it was the baker. He burned everything."
    ("whistler", s(5) - C, s(6) - C, "home"),   # "The year before, a man who never stopped whistling."
    ("myname", s(6) - C, s(7) - C, "home"),     # "This year, the mayor read my name,"
    ("hands", s(7) - C, s(8) - C, "home"),      # "and every single hand went up."
    ("mother", s(8) - C, s(9) - C, "home"),     # "Even my mother's."
    ("gate", s(9) - C, s(10) - C, "road"),      # "So I packed a bag, and walked out the gate."
    ("night", s(10) - C, s(11) - C, "night"),   # "I walked all night."
    ("morning", s(11) - C, s(12) - C, "hill"),  # "And in the morning, I found another town."
    ("reunion", s(12) - C, s(13) - C, "town"),  # "The baker was there. So was the whistler."
    ("everyone", s(13) - C, s(14) - C, "town"), # "Every person we had ever voted out."
    ("party", s(14) - C, s(15) - C, "town"),    # "They threw me a party."
    ("mom", s(15) - C, END, "town"),            # "This year, I hope they vote out my mom."
]
SHOT = {n: (t0, t1, v) for n, t0, t1, v in SHOTS}
CUT_FRAMES = sorted({f(t0) for _, t0, _, _ in SHOTS})

if __name__ == "__main__":
    for n, t0, t1, v in SHOTS:
        print(f"{n:10s} {t0:6.2f} {t1:6.2f} {t1 - t0:5.2f}s  f{f(t0):04d}-f{f(t1) - 1:04d}  {v}")
