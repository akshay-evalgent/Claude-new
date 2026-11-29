"""Shot timeline for the Christmas lights short (pure Python, shared by the Blender scene and the sound).
Shots are cut to the narration line timings in $QS_SCRATCH/vo_timing.json.

view: "lit" = the street before the blackout; "dark" = after it (only the moon and one battery string),
which gets more exposure."""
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
    ("one", 0.0, s(1) - 0.1, "lit"),                # "Your neighbor hangs one string of Christmas lights."
    ("roof", s(1) - 0.1, s(2) - 0.1, "lit"),        # "So you cover your whole roof."
    ("reindeer", s(2) - 0.1, s(3) - 0.06, "lit"),   # "But then he adds a glowing reindeer."
    ("herd", s(3) - 0.06, s(4) - 0.1, "lit"),       # "So you get eight. And a sleigh."
    ("tree", s(4) - 0.1, s(5) - 0.06, "lit"),       # "He wraps his tree."
    ("trees", s(5) - 0.06, w(5, 0.47), "lit"),      # "You wrap every tree,"
    ("fence", w(5, 0.47), w(5, 0.7), "lit"),        # "the fence,"
    ("mailbox", w(5, 0.7), s(6) - 0.1, "lit"),      # "and the mailbox."
    ("snowman", s(6) - 0.1, s(7) - 0.08, "lit"),    # "Then you build a snowman, twenty feet tall."
    ("arch", s(7) - 0.08, w(7, 0.5), "lit"),        # "An arch over the driveway."
    ("tunnel", w(7, 0.5), s(8) - 0.08, "lit"),      # "Then ten more."
    ("car", s(8) - 0.08, s(9) - 0.06, "lit"),       # "You even wrap the car."
    ("sync", s(9) - 0.06, s(10) - 0.12, "lit"),     # "And sync it all to music."
    ("bulbs", s(10) - 0.12, w(10, 0.42), "lit"),    # "Fifty thousand bulbs later,"
    ("plug", w(10, 0.42), s(11) - 0.06, "lit"),     # "you plug in the last one..."
    ("dark", s(11) - 0.06, s(12) - 0.1, "dark"),    # "and the whole street goes dark."
    ("except", s(12) - 0.1, s(13) - 0.12, "dark"),  # "Every house... except one."
    ("battery", s(13) - 0.12, END, "dark"),         # "His lights run on batteries."
]
SHOT = {n: (t0, t1, v) for n, t0, t1, v in SHOTS}
CUT_FRAMES = sorted({f(t0) for _, t0, _, _ in SHOTS})

# story beats (seconds)
NB_ON = w(0, 0.8)                 # the neighbour's string lights on "lights"
SYNC_T = (s(9) + 0.2, s(10) - 0.12)
BLACKOUT = w(11, 0.78)            # on "dark"

if __name__ == "__main__":
    for n, t0, t1, v in SHOTS:
        print(f"{n:10s} {t0:6.2f} {t1:6.2f} {t1 - t0:5.2f}s  f{f(t0):04d}-f{f(t1) - 1:04d}  {v}")
    print("blackout", BLACKOUT, f(BLACKOUT))
