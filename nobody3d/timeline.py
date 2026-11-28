"""Shot timeline for "They Named Me Nobody" (pure Python, shared by the Blender scene and the sound).
Shots are cut to the narration line timings in $QS_SCRATCH/vo_timing.json (written by voiceover.py),
in the same format as ../doghouse/timeline.py.

view: "day" / "dusk" / "night" = the town square in that light; "vault" = the castle cellar."""
import json, os

FPS = 24
TIMING = json.load(open(os.path.join(os.environ["QS_SCRATCH"], "vo_timing.json")))
LN = TIMING["lines"]
END = TIMING["total"] - 1.2        # hold about a second after the last word


def f(t):
    return int(round(t * FPS)) + 1


def s(i):  # start of narration line i
    return LN[i]["start"]


def e(i):  # end of narration line i
    return LN[i]["end"]


def w(i, frac):
    """Time at a fraction of line i (to land a cut on a word)."""
    return LN[i]["start"] + (LN[i]["end"] - LN[i]["start"]) * frac


C = 0.1   # cut this long before the line starts
# (name, t0, t1, view)
SHOTS = [
    ("rule", 0.0, s(1) - C, "day"),             # "In my town, you don't choose your name."  establishing crane-down
    ("crowd", s(1) - C, s(2) - C, "day"),       # "The crowd chooses it for you."  truck across the crowd
    ("stage", s(2) - C, s(3) - C, "day"),       # "On your tenth birthday, you walk onto the stage,"  low angle, he climbs
    ("shout", s(3) - C, s(4) - C, "day"),       # "and the whole town shouts one word."  over his shoulder, crowd erupts
    ("brave", s(4) - C, s(5) - C, "day"),       # "My best friend got Brave."
    ("clever", s(5) - C, s(6) - C, "day"),      # "My sister got Clever."
    ("turn", s(6) - C, s(7) - C, "day"),        # "Then it was my turn."  slow push in
    ("yell", s(7) - C, s(8) - 0.06, "day"),     # "Someone in the back yelled,"  whip-pan to the back row
    ("nobody", s(8) - 0.06, s(9) - C, "day"),   # "Nobody!"  whip-zoom into his face
    ("loved", s(9) - C, s(10) - C, "day"),      # "And the crowd loved it."
    ("mayor", s(10) - C, s(11) - C, "day"),     # "The mayor laughed so hard he cried."
    ("years", s(11) - C, s(12) - C, "dusk"),    # "For years, I was Nobody."  alone on the empty stage
    ("gold", s(12) - C, s(13) - C, "vault"),    # "Then one night, the mayor's gold disappeared."
    ("guards", s(13) - C, s(14) - C, "night"),  # "The guards asked who went near the vault."
    ("answer", s(14) - C, s(15) - 0.06, "night"),  # "And the whole town gave the same answer."
    ("nobody2", s(15) - 0.06, s(16) - C, "night"),  # "Nobody."  whip-zoom, the crowd shrugs
    ("best", s(16) - C, END, "vault"),          # "Best name I ever got."  he walks out with the gold
]
SHOT = {n: (t0, t1, v) for n, t0, t1, v in SHOTS}
CUT_FRAMES = sorted({f(t0) for _, t0, _, _ in SHOTS})

if __name__ == "__main__":
    for n, t0, t1, v in SHOTS:
        print(f"{n:10s} {t0:6.2f} {t1:6.2f} {t1 - t0:5.2f}s  f{f(t0):04d}-f{f(t1) - 1:04d}  {v}")
