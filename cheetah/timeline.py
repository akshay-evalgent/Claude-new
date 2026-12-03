"""Shot timeline for "How A Man Can Train His Body To Run Like A Cheetah" (pure Python, shared by the
Blender scene and the sound). Shots are cut to the narration line timings in $QS_SCRATCH/vo_timing.json
(written by voiceover.py), in the same format as ../rootcellar/timeline.py.

view = the place: "sav" the savanna at midday, "track" the stadium track, "hill" the hill path,
"dusk" the savanna at sunset."""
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
    ("cheetah", 0.0, s(1) - C, "sav"),          # "A cheetah hits 100 km/h."
    ("you", s(1) - C, s(2) - C, "track"),       # "Here's how close you can get."
    ("hill", s(2) - C, s(3) - C, "hill"),       # "Sprint up a hill, 10 seconds, all out."
    ("fibres", s(3) - C, s(4) - C, "track"),    # "Short bursts build fast-twitch muscle,"
    ("cat", s(4) - C, s(5) - C, "sav"),         # "the same kind that powers a cheetah."
    ("bound", s(5) - C, s(6) - C, "track"),     # "Jump and bound, so your tendons snap back like springs."
    ("arms", s(6) - C, s(7) - C, "track"),      # "Pump your arms hard. Your legs follow."
    ("land", s(7) - C, s(8) - C, "track"),      # "Land under your hips, not in front, so you never hit the brakes."
    ("rest", s(8) - C, s(9) - C, "track"),      # "Rest 2 days between sessions. Speed grows while you recover."
    ("contact", s(9) - C, s(10) - C, "track"),  # "After years of this, your foot touches the ground for under a tenth of a second."
    ("stride", s(10) - C, s(11) - C, "track"),  # "Each step stretches to 2.5 meters."
    ("record", s(11) - C, s(12) - C, "track"),  # "The fastest human ever hit 44 km/h."
    ("twice", s(12) - C, s(13) - C, "track"),   # "The cheetah is still twice as fast..."
    ("thirty", s(13) - C, s(14) - C, "sav"),    # "but only for about 30 seconds. Then it has to stop."
    ("hours", s(14) - C, s(15) - C, "dusk"),    # "You can keep running for hours."
    ("chase", s(15) - C, END, "dusk"),          # "So if a cheetah ever chases you... just survive the first 30 seconds."
]
SHOT = {n: (t0, t1, v) for n, t0, t1, v in SHOTS}
CUT_FRAMES = sorted({f(t0) for _, t0, _, _ in SHOTS})

if __name__ == "__main__":
    for n, t0, t1, v in SHOTS:
        print(f"{n:10s} {t0:6.2f} {t1:6.2f} {t1 - t0:5.2f}s  f{f(t0):04d}-f{f(t1) - 1:04d}  {v}")
