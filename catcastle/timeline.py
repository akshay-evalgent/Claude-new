"""Shot timeline for the cat castle short (pure Python, shared by the Blender scene and the sound).
Shots are cut to the narration line timings in $QS_SCRATCH/vo_timing.json.

view: "ext" = the room as it is; "cut" = cutaway, the front panels of the main tower removed so the
cat can be seen climbing up inside it."""
import json, os

FPS = 24
TIMING = json.load(open(os.path.join(os.environ["QS_SCRATCH"], "vo_timing.json")))
LN = TIMING["lines"]
END = TIMING["total"]


def f(t):
    return int(round(t * FPS)) + 1


def s(i):  # start of narration line i
    return LN[i]["start"]


def e(i):  # end of narration line i
    return LN[i]["end"]


def w(i, frac):
    """Time at a fraction of line i (to land a cut on a word)."""
    return LN[i]["start"] + (LN[i]["end"] - LN[i]["start"]) * frac


# (name, t0, t1, view)
SHOTS = [
    ("bed", 0.0, s(1) - 0.1, "ext"),             # "Your cat ignores the $50 bed you bought it."
    ("box", s(1) - 0.1, s(2) - 0.1, "ext"),      # "But it loves the box the bed came in."
    ("start", s(2) - 0.1, s(3) - 0.06, "ext"),   # "So start with that box."
    ("cut", s(3) - 0.06, s(4) - 0.1, "ext"),     # "Cut a door, and a window."
    ("high", s(4) - 0.1, s(5) - 0.06, "ext"),    # "But cats like to be up high."
    ("stack", s(5) - 0.06, w(5, 0.55), "cut"),   # "So stack another box on top,"
    ("hole", w(5, 0.55), s(6) - 0.06, "cut"),    # "and cut a hole between them."
    ("another", s(6) - 0.06, s(7) - 0.08, "cut"),  # "Then another. And another."
    ("wobble", s(7) - 0.08, s(8) - 0.06, "ext"),   # "But towers wobble."
    ("tape", s(8) - 0.06, w(8, 0.5), "ext"),       # "So tape every seam,"
    ("tubes", w(8, 0.5), s(9) - 0.06, "ext"),      # "and brace it with cardboard tubes."
    ("ramp", s(9) - 0.06, w(9, 0.55), "ext"),      # "Add a ramp, a lookout, a hammock,"
    ("tunnel", w(9, 0.55), s(10) - 0.08, "ext"),   # "and a tunnel to the sofa."
    ("castle", s(10) - 0.08, s(11) - 0.14, "ext"), # "30 boxes later, it's a castle."
    ("gate", s(11) - 0.14, s(12) - 0.06, "ext"),   # "Your cat walks through the gate..."
    ("tower", s(12) - 0.06, s(13) - 0.06, "ext"),  # "past the tower..."
    ("rampup", s(13) - 0.06, s(14) - 0.1, "ext"),  # "up the ramp..."
    ("tiny", s(14) - 0.1, s(15) - 0.1, "ext"),     # "and sits in the tiny box the tape came in."
    ("ofcourse", s(15) - 0.1, END, "ext"),         # "Of course it does."
]
SHOT = {n: (t0, t1, v) for n, t0, t1, v in SHOTS}
CUT_FRAMES = sorted({f(t0) for _, t0, _, _ in SHOTS})

if __name__ == "__main__":
    for n, t0, t1, v in SHOTS:
        print(f"{n:10s} {t0:6.2f} {t1:6.2f} {t1 - t0:5.2f}s  f{f(t0):04d}-f{f(t1) - 1:04d}  {v}")
